"""Jewel Court - 90 s trailer score, synthesised from scratch with numpy.

Rendering model
---------------
A cue is a mono buffer built by a function ``cue(sr, k)`` where ``k`` is the
0..1 intensity taken from story.json.  Cues are peak-normalised, trimmed by a
per-cue mix table and added into a stereo dry bus and a shared reverb send at
absolute sample offsets, so picture and score cannot drift apart.  Every
shaping filter runs on a cue, not on the sum: the bus only needs a soft clip,
a mono fold below 110 Hz and the final normalise.

Run:  python trailer/score.py [--out path]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import wave
import zlib
from pathlib import Path

import numpy as np

# --- Constants ---
SR = 48000
DURATION = 90.0
BPM = 96.0
BEAT = 60.0 / BPM                 # 0.625 s
BAR = 4.0 * BEAT                  # 2.5 s
SEED = 0x4A43                     # "JC"
FADE = 0.8

HERE = Path(__file__).resolve().parent
STORY_PATH = HERE / "story.json"
DEFAULT_OUT = HERE / "out" / "score.wav"

PROG = ("Dm", "Bb", "F", "C")     # two bars each
CHORDS = {
    "Dm": ("D3", "F3", "A3", "D4"),
    "Bb": ("Bb2", "D3", "F3", "Bb3"),
    "F": ("F3", "A3", "C4", "F4"),
    "C": ("C3", "E3", "G3", "C4"),
    "D": ("D3", "F#3", "A3", "D4"),
}
ROOTS = {"Dm": "D2", "Bb": "Bb1", "F": "F2", "C": "C2", "D": "D2"}

# peak trim per cue type: braams are loud but must not swallow the percussion
TRIM = {
    "heartbeat": 0.18, "riser": 0.50, "whoosh_low": 0.52, "whoosh_mid": 0.42,
    "whoosh_high": 0.40, "taiko": 0.85, "braam": 0.95, "braam_soft": 0.62,
    "chime": 0.60, "sparkle": 0.36, "dice_roll": 0.50, "dice_land": 0.72,
    "footsteps": 0.50, "sword_draw": 0.50, "sword_swing": 0.46, "clash": 0.60,
    "shield_raise": 0.56, "bow_draw": 0.42, "bow_release": 0.55,
    "cast_fire": 0.72, "cast_frost": 0.60, "cast_shock": 0.66,
    "cast_venom": 0.62, "magic_fly": 0.46, "impact": 0.86, "impact_small": 0.52,
    "body_fall": 0.50, "heart_pulse": 0.76, "confetti": 0.40, "cheer": 0.42,
    "final_hit": 1.00, "pad_swell": 0.52,
}
SEND = 0.26                       # default reverb send per cue
WIDE = {"confetti", "cheer", "sparkle", "chime", "pad_swell", "final_hit"}

# --- Small primitives: pitch, oscillators, envelopes ---
_STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

def nsamp(dur, sr=SR):
    return max(1, int(round(dur * sr)))

def taxis(n, sr=SR):
    return np.arange(n) / float(sr)

def midi_of(name):
    s = name.strip()
    i = 1
    if len(s) > 1 and s[1] in "b#":
        i = 2
    acc = {"b": -1, "#": 1}.get(s[1:2], 0)
    return 12 * (int(s[i:]) + 1) + _STEP[s[0].upper()] + acc

def hz(midi):
    return 440.0 * 2.0 ** ((float(midi) - 69.0) / 12.0)

def note(name):
    """'D2', 'Bb1', 'F#3' -> frequency in Hz."""
    return hz(midi_of(name))

def sweep_phase(freq, sr=SR):
    return 2.0 * np.pi * np.cumsum(np.asarray(freq, dtype=float)) / float(sr)

def saw(freq, n, sr=SR, cents=0.0, max_hz=5000.0):
    """Band limited additive saw."""
    f = float(freq) * 2.0 ** (cents / 1200.0)
    t = taxis(n, sr)
    kmax = int(max(1, min(40, max_hz / max(f, 1e-3))))
    out = np.zeros(n)
    for k in range(1, kmax + 1):
        out += np.sin(2.0 * np.pi * f * k * t + 0.7 * k) / k
    return out * 0.55

def saw_ph(phase, hint, sr=SR, max_hz=4000.0):
    """Saw from a precomputed (possibly swept) phase, band limited to max_hz."""
    kmax = int(max(1, min(48, max_hz / max(float(hint), 1e-3))))
    out = np.zeros(len(phase))
    for k in range(1, kmax + 1):
        out += np.sin(k * phase + 0.7 * k) / k
    return out * 0.55

def detuned(freq, n, sr=SR, cents=(-7.0, 7.0), max_hz=3000.0):
    return 0.5 * (saw(freq, n, sr, cents[0], max_hz) + saw(freq, n, sr, cents[1], max_hz))

def noise(n, tag):
    """Deterministic white noise, seeded per tag so call order cannot matter."""
    rng = np.random.default_rng(SEED + (zlib.crc32(tag.encode()) % 100003))
    return rng.standard_normal(n)

def noise_rng(tag):
    return np.random.default_rng(SEED + (zlib.crc32(tag.encode()) % 100003))

def env(n, sr, pts):
    """Breakpoint envelope; pts = [(seconds, value), ...]."""
    t = taxis(n, sr)
    ts = np.array([p[0] for p in pts], dtype=float)
    vs = np.array([p[1] for p in pts], dtype=float)
    return np.interp(t, ts, vs)

def norm_peak(x, peak=1.0):
    m = float(np.max(np.abs(x))) if len(x) else 0.0
    return x * (peak / m) if m > 1e-9 else x

# --- Filters (zero phase FFT shaping + time varying band pass) ---
def _shape(x, sr, fn):
    n = len(x)
    m = 1 << int(np.ceil(np.log2(max(n + 4096, 8192))))
    spec = np.fft.rfft(x, m)
    f = np.fft.rfftfreq(m, 1.0 / sr)
    return np.fft.irfft(spec * fn(f), m)[:n]

def lowpass(x, sr, fc, order=2):
    return _shape(x, sr, lambda f: 1.0 / np.sqrt(1.0 + (f / max(fc, 1.0)) ** (2 * order)))

def highpass(x, sr, fc, order=2):
    return _shape(x, sr, lambda f: 1.0 / np.sqrt(1.0 + (max(fc, 1.0) / np.maximum(f, 1e-3)) ** (2 * order)))

def bandpass(x, sr, fc, oct_width=0.9):
    return _shape(x, sr, lambda f: np.exp(-0.5 * (np.log2(np.maximum(f, 1.0) / max(fc, 1.0)) / max(oct_width, 0.15)) ** 2))

def sweep_bp(x, sr, fc, oct_width=1.2, nfft=2048, hop=512):
    """Time varying gaussian band pass by overlap-add; fc is callable or scalar."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    win = np.hanning(nfft)
    xp = np.pad(x, (0, nfft))
    out = np.zeros(n + nfft)
    wsum = np.zeros(n + nfft)
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    for s in range(0, n, hop):
        centre = fc(s / float(sr)) if callable(fc) else fc
        centre = float(min(max(centre, 25.0), 0.45 * sr))
        mask = np.exp(-0.5 * (np.log2(np.maximum(freqs, 1.0) / centre) / max(oct_width, 0.2)) ** 2)
        seg = np.fft.irfft(np.fft.rfft(xp[s:s + nfft] * win) * mask, nfft)
        out[s:s + nfft] += seg * win
        wsum[s:s + nfft] += win * win
    return out[:n] / np.maximum(wsum[:n], 1e-9)

# --- Stereo placement, reverb, master ---
def pan(p, n):
    p = np.asarray(p, dtype=float)
    if p.ndim == 0:
        p = np.full(n, float(p))
    a = (np.clip(p, -1.0, 1.0) + 1.0) * np.pi / 4.0
    return np.cos(a), np.sin(a)

def place(dry, wet, sig, t, sr=SR, gain=1.0, pos=0.0, send=SEND, wide=0.0):
    """Add a mono cue into the stereo dry bus and the shared reverb send."""
    sig = np.asarray(sig, dtype=float)
    i = int(round(t * sr))
    if i < 0:
        sig = sig[-i:]
        i = 0
    n = dry.shape[1]
    m = min(len(sig), n - i)
    if m <= 0:
        return
    sig = sig[:m]
    if isinstance(pos, (tuple, list)):
        x = np.linspace(0.0, 1.0, m)
        p = pos[0] + (pos[1] - pos[0]) * (0.5 - 0.5 * np.cos(np.pi * x))
    else:
        p = float(pos)
    lg, rg = pan(p, m)
    lch = sig
    rch = sig
    if wide > 0:
        d = min(int(wide * sr), m - 1)
        if d > 0:
            rch = 0.58 * sig + 0.42 * np.concatenate((np.zeros(d), sig[:m - d]))
    dry[0, i:i + m] += lch * lg * gain
    dry[1, i:i + m] += rch * rg * gain
    if wet is not None and send:
        wet[0, i:i + m] += lch * lg * gain * send
        wet[1, i:i + m] += rch * rg * gain * send

COMB_MS = (29.7, 37.1, 41.1, 43.7)
ALLPASS_MS = (5.0, 1.7)

def _comb(x, sr, delay_s, g, taps=30):
    n = len(x)
    d = max(1, int(delay_s * sr))
    y = np.zeros(n)
    for k in range(taps):
        a = g ** k
        if a < 1.5e-3 or k * d >= n:
            break
        y[k * d:] += a * x[:n - k * d]
    return y

def _allpass(x, sr, delay_s, g, taps=16):
    n = len(x)
    d = max(1, int(delay_s * sr))
    y = -g * x
    for k in range(1, taps):
        a = (1.0 - g * g) * g ** (k - 1)
        if a < 1.5e-3 or k * d >= n:
            break
        y[k * d:] += a * x[:n - k * d]
    return y

def reverb(send, sr=SR, decay=0.80, mix=0.85):
    """Small Schroeder reverb: 4 parallel combs into 2 series all passes."""
    n = send.shape[1]
    src = np.stack([lowpass(send[0], sr, 6000.0), lowpass(send[1], sr, 6000.0)])
    out = np.zeros((2, n))
    for ch in range(2):
        det = 1.06 if ch else 0.95
        acc = np.zeros(n)
        for ms in COMB_MS:
            acc += _comb(src[ch], sr, ms * det / 1000.0, decay)
        acc *= 0.25
        for ms in ALLPASS_MS:
            acc = _allpass(acc, sr, ms * det / 1000.0, 0.62)
        out[ch] = acc
    return out * mix

def mono_bass(bus, sr, fc=110.0):
    lo = np.stack([lowpass(bus[0], sr, fc), lowpass(bus[1], sr, fc)])
    mid = 0.5 * (lo[0] + lo[1])
    return bus - lo + np.stack([mid, mid])

def master(bus, sr=SR):
    """DC removal, soft clip, mono sub, 0.8 s tail fade, normalise to -1 dBFS."""
    bus = bus - bus.mean(axis=1, keepdims=True)
    bus = np.tanh(bus * 1.05)
    bus = mono_bass(bus, sr)
    f = nsamp(FADE, sr)
    bus[:, -f:] *= 0.5 * (1.0 + np.cos(np.pi * np.linspace(0.0, 1.0, f)))
    peak = float(np.max(np.abs(bus)))
    return bus * ((10.0 ** (-1.0 / 20.0)) / max(peak, 1e-9))

def write_wav(path, bus, sr=SR):
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = np.clip(bus.T * 32767.0, -32768.0, 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as fh:
        fh.setnchannels(2)
        fh.setsampwidth(2)
        fh.setframerate(sr)
        fh.writeframes(frames.tobytes())

# --- Cues: impacts, drums, braams ---
def c_heartbeat(sr, k):
    n = nsamp(0.9, sr)
    out = np.zeros(n)
    rng = noise_rng("heartbeat")
    for off, amp in ((0.0, 1.0), (0.34, 0.6)):
        s = int(off * sr)
        m = n - s
        tt = taxis(m, sr)
        f = 44.0 + 24.0 * np.exp(-tt / 0.045)
        body = np.sin(sweep_phase(f, sr)) * np.exp(-tt / 0.10)
        thump = lowpass(rng.standard_normal(m), sr, 170.0) * np.exp(-tt / 0.016) * 0.35
        out[s:] += amp * (body + thump)
    return out * (0.6 + 0.4 * k)

def c_riser(sr, k):
    d = 3.0; n = nsamp(d, sr); t = taxis(n, sr)
    src = noise(n, "riser")
    air = sweep_bp(src, sr, lambda x: 260.0 * 28.0 ** ((x / d) ** 1.25), 1.1)
    tone = np.sin(sweep_phase(150.0 * 9.0 ** ((t / d) ** 1.5), sr))
    shape = env(n, sr, [(0, 0), (0.22, 0.18), (d * 0.6, 0.5), (d * 0.9, 0.9), (d, 1.0)])
    cut = nsamp(0.035, sr)
    shape[-cut:] *= np.linspace(1.0, 0.0, cut)
    return (0.8 * air + 0.45 * tone) * shape * (0.55 + 0.45 * k)

def _whoosh(sr, k, fc, width, d):
    n = nsamp(d, sr)
    bp = bandpass(noise(n, "whoosh%05.0f" % fc), sr, fc, width)
    bell = np.sin(np.pi * np.clip(taxis(n, sr) / d, 0.0, 1.0)) ** 1.6
    return bp * bell * (0.6 + 0.4 * k)

def c_whoosh_low(sr, k):
    return _whoosh(sr, k, 230.0, 1.0, 1.4)

def c_whoosh_mid(sr, k):
    return _whoosh(sr, k, 900.0, 0.9, 1.1)

def c_whoosh_high(sr, k):
    return _whoosh(sr, k, 3300.0, 0.8, 0.9)

def c_taiko(sr, k):
    n = nsamp(1.1, sr); t = taxis(n, sr)
    f = 48.0 + 78.0 * np.exp(-t / 0.055) + 6.0 * np.exp(-t / 0.3)
    body = np.sin(sweep_phase(f, sr)) * np.exp(-t / 0.26)
    shell = np.sin(sweep_phase(2.05 * f, sr)) * 0.18 * np.exp(-t / 0.07)
    skin = bandpass(noise(n, "taiko"), sr, 900.0, 1.1) * np.exp(-t / 0.022) * 0.75
    out = body + shell + skin
    d1 = int(0.013 * sr)
    out[d1:] += 0.16 * body[:n - d1]
    return norm_peak(out) * (0.75 + 0.25 * k)

def _braam(sr, k, base, dur, bright):
    n = nsamp(dur, sr); t = taxis(n, sr)
    f0 = note(base)
    drift = 1.0 - 0.24 * (1.0 - np.exp(-t / 0.55))
    phase = sweep_phase(f0 * drift, sr)
    out = np.zeros(n)
    for mult, g in ((0.5, 0.30), (1.0, 1.0), (2.0, 0.42)):
        for c in (-9.0, 9.0):
            out += g * saw_ph(phase * mult * 2.0 ** (c / 1200.0), f0 * mult, sr, 1700.0 * bright)
    out = lowpass(out, sr, 900.0 * bright, order=3)
    shape = env(n, sr, [(0, 0.0), (0.07, 1.0), (dur * 0.35, 0.55), (dur, 0.0)])
    return norm_peak(out * shape) * (0.7 + 0.3 * k)

def c_braam(sr, k):
    return _braam(sr, k, "D1", 3.4, 1.0)

def c_braam_soft(sr, k):
    return _braam(sr, k, "D2", 2.6, 0.72)

def c_final_hit(sr, k):
    d = 4.6; n = nsamp(d, sr); t = taxis(n, sr)
    f0 = note("D1")
    phase = sweep_phase(f0 * (1.0 - 0.3 * (1.0 - np.exp(-t / 0.7))), sr)
    body = np.zeros(n)
    for mult, g in ((1.0, 1.0), (2.0, 0.45), (4.0, 0.2)):
        body += g * saw_ph(phase * mult, f0 * mult, sr, 2200.0)
    body = lowpass(body, sr, 1400.0, order=3) * env(n, sr, [(0, 0), (0.06, 1.0), (d * 0.3, 0.5), (d, 0.0)])
    sub = np.sin(sweep_phase(58.0 * (0.5 + 0.5 * np.exp(-t / 0.5)), sr)) * np.exp(-t / 1.1) * 0.7
    hit = lowpass(noise(n, "final"), sr, 5000.0) * np.exp(-t / 0.09) * 0.5
    return norm_peak(body + sub + hit) * (0.75 + 0.25 * k)

def c_impact(sr, k):
    d = 1.9; n = nsamp(d, sr); t = taxis(n, sr)
    blast = lowpass(noise(n, "impact"), sr, 6000.0) * np.exp(-t / 0.06)
    sub = np.sin(sweep_phase(72.0 * (0.42 + 0.58 * np.exp(-t / 0.35)), sr)) * np.exp(-t / 0.55)
    metal = np.zeros(n)
    for ratio, amp, tau in ((1.0, 0.5, 0.18), (2.7, 0.3, 0.12), (5.4, 0.18, 0.08)):
        metal += amp * np.sin(2.0 * np.pi * 210.0 * ratio * t) * np.exp(-t / tau)
    return norm_peak(0.9 * blast + 1.0 * sub + 0.5 * metal) * (0.8 + 0.2 * k)

def c_impact_small(sr, k):
    d = 1.0; n = nsamp(d, sr); t = taxis(n, sr)
    blast = lowpass(noise(n, "impact_small"), sr, 4200.0) * np.exp(-t / 0.035)
    sub = np.sin(sweep_phase(90.0 * (0.55 + 0.45 * np.exp(-t / 0.2)), sr)) * np.exp(-t / 0.22)
    return norm_peak(0.8 * blast + 0.9 * sub) * (0.7 + 0.3 * k)

def c_body_fall(sr, k):
    d = 0.9; n = nsamp(d, sr); t = taxis(n, sr)
    thud = np.sin(sweep_phase(86.0 * (0.6 + 0.4 * np.exp(-t / 0.08)), sr)) * np.exp(-t / 0.13)
    dust = lowpass(noise(n, "body_fall"), sr, 700.0) * np.exp(-t / 0.05) * 0.4
    out = thud + dust
    rng = noise_rng("debris")
    for i in range(7):
        at = 0.06 + 0.32 * float(rng.random()) ** 1.3
        chip = bandpass(noise(nsamp(0.03, sr), "chip%d" % i), sr, 1800.0 + 2500.0 * rng.random(), 0.7)
        chip *= np.exp(-taxis(len(chip), sr) / 0.006) * (0.3 * np.exp(-i / 4.0))
        j = int(at * sr)
        m = min(len(chip), n - j)
        out[j:j + m] += chip[:m]
    return norm_peak(out) * (0.7 + 0.3 * k)

# --- Cues: bells, dice, weapons ---
def _bell(sr, base, d, taus, ratios=(1.0, 2.01, 3.02, 4.99, 7.1)):
    n = nsamp(d, sr); t = taxis(n, sr)
    out = np.zeros(n)
    for i, (ratio, tau) in enumerate(zip(ratios, taus)):
        f = base * ratio
        idx = 1.5 * np.exp(-t / 0.28)
        out += (0.62 ** i) * np.sin(2.0 * np.pi * f * t + idx * np.sin(2.0 * np.pi * f * 1.41 * t)) * np.exp(-t / tau)
    return out

def c_chime(sr, k):
    return norm_peak(_bell(sr, note("A5"), 2.6, (1.5, 1.0, 0.7, 0.45, 0.3))) * (0.55 + 0.45 * k)

def c_sparkle(sr, k):
    d = 1.2; n = nsamp(d, sr)
    out = np.zeros(n)
    rng = noise_rng("sparkle")
    for i in range(11):
        at = 0.05 + 0.75 * float(rng.random()) ** 1.2
        f = 2200.0 + 5200.0 * rng.random()
        m = nsamp(0.5, sr)
        tt = taxis(m, sr)
        blip = np.sin(2.0 * np.pi * f * tt + 0.9 * np.sin(2.0 * np.pi * f * 2.01 * tt)) * np.exp(-tt / 0.09)
        j = int(at * sr)
        mm = min(m, n - j)
        out[j:j + mm] += blip[:mm] * (0.4 + 0.6 * rng.random())
    return norm_peak(out) * (0.5 + 0.5 * k)

def c_dice_roll(sr, k):
    d = 1.9; n = nsamp(d, sr)
    out = np.zeros(n)
    rng = noise_rng("dice_roll")
    tcur = 0.0
    i = 0
    while tcur < d - 0.22:
        m = nsamp(0.05, sr)
        click = bandpass(noise(m, "dice%d" % i), sr, 2400.0 + 1600.0 * rng.random(), 0.8)
        click *= np.exp(-taxis(m, sr) / (0.004 + 0.006 * rng.random()))
        j = int(tcur * sr)
        mm = min(m, n - j)
        out[j:j + mm] += click[:mm] * (0.9 * np.exp(-i / 16.0)) * (0.6 + 0.4 * rng.random())
        tcur += 0.030 + 0.020 * i + 0.045 * rng.random()
        i += 1
    return norm_peak(out) * (0.6 + 0.4 * k)

def c_dice_land(sr, k):
    d = 0.6; n = nsamp(d, sr); t = taxis(n, sr)
    click = bandpass(noise(n, "dice_land"), sr, 3600.0, 0.7) * np.exp(-t / 0.004)
    wood = np.sin(sweep_phase(150.0 * (0.55 + 0.45 * np.exp(-t / 0.03)), sr)) * np.exp(-t / 0.075)
    rattle = np.zeros(n)
    for i, at in enumerate((0.07, 0.13)):
        m = nsamp(0.03, sr)
        tick = bandpass(noise(m, "land_tick%d" % i), sr, 2200.0, 0.8) * np.exp(-taxis(m, sr) / 0.005)
        j = int(at * sr)
        mm = min(m, n - j)
        rattle[j:j + mm] += 0.25 * tick[:mm]
    return norm_peak(click + 1.1 * wood + rattle) * (0.7 + 0.3 * k)

def c_footsteps(sr, k):
    d = 1.9; n = nsamp(d, sr)
    out = np.zeros(n)
    rng = noise_rng("footsteps")
    at = 0.0
    for i in range(5):
        m = nsamp(0.35, sr)
        tt = taxis(m, sr)
        thud = lowpass(noise(m, "step%d" % i), sr, 320.0) * np.exp(-tt / 0.045)
        body = np.sin(sweep_phase(78.0 * (0.6 + 0.4 * np.exp(-tt / 0.03)), sr)) * np.exp(-tt / 0.06)
        j = int(at * sr)
        mm = min(m, n - j)
        out[j:j + mm] += (thud + 0.7 * body)[:mm] * (0.9 - 0.1 * i)
        at += 0.30 + 0.06 * rng.random()
    return norm_peak(out) * (0.65 + 0.35 * k)

def c_sword_draw(sr, k):
    d = 1.5; n = nsamp(d, sr); t = taxis(n, sr)
    ring = np.zeros(n)
    for ratio, amp, tau in ((1.0, 1.0, 0.85), (2.76, 0.6, 0.55), (5.4, 0.35, 0.3), (8.93, 0.2, 0.18)):
        ring += amp * np.sin(2.0 * np.pi * 380.0 * ratio * t + ratio) * np.exp(-t / tau)
    scrape = bandpass(noise(n, "sword_draw"), sr, 2600.0, 0.8)
    scrape *= env(n, sr, [(0, 0), (0.03, 1.0), (0.18, 0.35), (0.3, 0.0)])
    return norm_peak(0.8 * ring + 0.45 * scrape) * (0.6 + 0.4 * k)

def c_sword_swing(sr, k):
    d = 0.6; n = nsamp(d, sr)
    whoosh = sweep_bp(noise(n, "sword_swing"), sr, lambda x: 3400.0 * (0.14 ** (x / d)), 1.0)
    shape = np.sin(np.pi * np.clip(taxis(n, sr) / d, 0.0, 1.0)) ** 1.3
    return norm_peak(whoosh * shape) * (0.6 + 0.4 * k)

def c_clash(sr, k):
    """Blade on armour: a plate being struck, not a bell being rung.

    The old version was five clean inharmonic sines at 620 Hz, which rings like a
    struck glass. A killing blow needs weight under it - a short falling sub, a
    damped plate, the crack of contact - and the metal has to die faster than the ear
    can call it a note.
    """
    d = 0.9; n = nsamp(d, sr); t = taxis(n, sr)
    # weight: the body behind the blow
    thump = np.sin(sweep_phase(150.0 * (0.34 + 0.66 * np.exp(-t / 0.035)), sr)) \
        * np.exp(-t / 0.13)
    # struck plate: inharmonic, and detuned upward for the first few milliseconds
    metal = np.zeros(n)
    for ratio, amp, tau in ((1.0, 0.85, 0.19), (2.32, 0.55, 0.11), (3.86, 0.34, 0.065),
                            (6.1, 0.2, 0.042), (9.4, 0.1, 0.026)):
        metal += amp * np.sin(2.0 * np.pi * 385.0 * ratio * t
                              * (1.0 + 0.06 * np.exp(-t / 0.05))) * np.exp(-t / tau)
    # the contact itself, and the grit of steel sliding off plate
    crack = highpass(noise(n, "clash"), sr, 1800.0) * np.exp(-t / 0.012)
    grit = bandpass(noise(n, "clash"), sr, 900.0, 1.4) * np.exp(-t / 0.07)
    return norm_peak(0.6 * thump + 0.9 * metal + 0.95 * crack + 0.45 * grit) * (0.7 + 0.3 * k)

def c_shield_raise(sr, k):
    d = 0.9; n = nsamp(d, sr); t = taxis(n, sr)
    thud = np.sin(sweep_phase(96.0 * (0.55 + 0.45 * np.exp(-t / 0.05)), sr)) * np.exp(-t / 0.11)
    dull = np.zeros(n)
    for ratio, amp, tau in ((1.0, 1.0, 0.3), (2.7, 0.5, 0.18), (4.6, 0.25, 0.1)):
        dull += amp * np.sin(2.0 * np.pi * 320.0 * ratio * t) * np.exp(-t / tau)
    scrape = bandpass(noise(n, "shield"), sr, 1400.0, 0.9) * np.exp(-t / 0.05) * 0.5
    return norm_peak(thud + 0.55 * dull + scrape) * (0.7 + 0.3 * k)

def c_bow_draw(sr, k):
    d = 1.0; n = nsamp(d, sr); t = taxis(n, sr)
    creak = sweep_bp(noise(n, "bow_draw"), sr, lambda x: 760.0 * (3.1 ** (x / d)), 0.55)
    grip = 0.35 + 0.65 * np.abs(np.sin(2.0 * np.pi * (11.0 + 9.0 * t / d) * t))
    grip = lowpass(grip, sr, 90.0)
    shape = env(n, sr, [(0, 0), (0.08, 0.8), (0.8, 1.0), (d, 0.0)])
    return norm_peak(creak * grip * shape) * (0.6 + 0.4 * k)

def c_bow_release(sr, k):
    d = 1.3; n = nsamp(d, sr); t = taxis(n, sr)
    twang = np.zeros(n)
    for mult, amp, tau in ((1.0, 1.0, 0.55), (2.0, 0.4, 0.3), (3.0, 0.2, 0.18)):
        bend = 1.0 - 0.25 * (1.0 - np.exp(-t / 0.12))
        twang += amp * np.sin(sweep_phase(148.0 * mult * bend, sr)) * np.exp(-t / tau)
    twang = bandpass(twang, sr, 420.0, 1.6)
    air = highpass(noise(n, "bow_air"), sr, 3000.0) * np.exp(-t / 0.05) * 0.35
    return norm_peak(twang + air) * (0.65 + 0.35 * k)

# --- Cues: magic, heart, crowd, pad ---
def c_cast_fire(sr, k):
    d = 1.6; n = nsamp(d, sr); t = taxis(n, sr)
    roar = sweep_bp(noise(n, "cast_fire"), sr, lambda x: 340.0 + 2100.0 * np.exp(-((x - 0.45) / 0.4) ** 2), 1.4)
    rumble = lowpass(noise(n, "fire_rumble"), sr, 140.0) * 0.6
    shape = env(n, sr, [(0, 0), (0.09, 1.0), (0.5, 0.8), (d, 0.0)])
    return norm_peak((roar + rumble) * shape) * (0.65 + 0.35 * k)

def c_cast_frost(sr, k):
    d = 1.3; n = nsamp(d, sr); t = taxis(n, sr)
    shiver = sweep_bp(noise(n, "cast_frost"), sr, lambda x: 6500.0 + 4000.0 * (x / d), 0.7)
    glass = np.zeros(n)
    for i, (f, tau) in enumerate(((2380.0, 0.5), (3170.0, 0.38), (4460.0, 0.28), (5620.0, 0.2))):
        glass += 0.5 ** i * np.sin(2.0 * np.pi * f * t) * np.exp(-t / tau)
    shape = env(n, sr, [(0, 0), (0.012, 1.0), (0.35, 0.5), (d, 0.0)])
    return norm_peak(0.8 * shiver + 0.6 * glass) * shape * (0.6 + 0.4 * k)

def c_cast_shock(sr, k):
    d = 1.1; n = nsamp(d, sr); t = taxis(n, sr)
    buzz = bandpass(noise(n, "cast_shock"), sr, 1400.0, 0.9)
    gate = 0.3 + 0.7 * (0.5 + 0.5 * np.sin(2.0 * np.pi * (46.0 + 24.0 * t / d) * t)) ** 3
    crack = highpass(noise(n, "shock_crack"), sr, 4000.0) * (noise_rng("shock_rand").random(n) > 0.985) * 1.6
    shape = env(n, sr, [(0, 0), (0.02, 1.0), (0.6, 0.7), (d, 0.0)])
    return norm_peak((buzz * gate + crack) * shape) * (0.6 + 0.4 * k)

def c_cast_venom(sr, k):
    d = 1.4; n = nsamp(d, sr); t = taxis(n, sr)
    wet = lowpass(noise(n, "cast_venom"), sr, 420.0, order=3)
    rng = noise_rng("venom_bubbles")
    out = wet * 0.8
    for i in range(9):
        at = 0.06 + 1.0 * float(rng.random()) ** 1.1
        m = nsamp(0.18, sr)
        tt = taxis(m, sr)
        blip = np.sin(sweep_phase(300.0 * (0.4 + 1.6 * np.exp(-tt / 0.05)), sr)) * np.exp(-tt / 0.05)
        j = int(at * sr)
        mm = min(m, n - j)
        out[j:j + mm] += blip[:mm] * (0.5 + 0.5 * rng.random())
    shape = env(n, sr, [(0, 0), (0.1, 1.0), (0.8, 0.8), (d, 0.0)])
    return norm_peak(out * shape) * (0.65 + 0.35 * k)

def c_magic_fly(sr, k):
    d = 1.6; n = nsamp(d, sr); t = taxis(n, sr)
    f = 1150.0 * (0.3 ** (t / d))
    tone = np.sin(sweep_phase(f, sr)) * 0.7 + np.sin(sweep_phase(2.01 * f, sr)) * 0.3
    tone = bandpass(tone, sr, 900.0, 1.4)
    air = sweep_bp(noise(n, "magic_fly"), sr, lambda x: f[min(n - 1, int(x * sr))] * 1.5, 0.9)
    shape = np.sin(np.pi * np.clip(taxis(n, sr) / d, 0.0, 1.0)) ** 1.2
    return norm_peak((tone + 0.35 * air) * shape) * (0.6 + 0.4 * k)

def c_heart_pulse(sr, k):
    d = 1.9; n = nsamp(d, sr); t = taxis(n, sr)
    pump = np.sin(sweep_phase(46.0 * (0.9 + 0.35 * np.exp(-t / 0.4)), sr))
    pump *= env(n, sr, [(0, 0), (0.18, 1.0), (0.9, 0.25), (d, 0.0)])
    shimmer = np.sin(2.0 * np.pi * 2340.0 * t + 0.8 * np.sin(2.0 * np.pi * 5.0 * t)) * np.exp(-t / 0.9) * 0.18
    shimmer += np.sin(2.0 * np.pi * 3510.0 * t) * np.exp(-t / 0.6) * 0.1
    return norm_peak(pump + shimmer) * (0.7 + 0.3 * k)

def c_confetti(sr, k):
    d = 1.7; n = nsamp(d, sr)
    out = np.zeros(n)
    rng = noise_rng("confetti")
    for i in range(46):
        at = 0.02 + 1.3 * float(rng.random()) ** 0.85
        f = 2600.0 + 6500.0 * rng.random()
        m = nsamp(0.03, sr)
        tt = taxis(m, sr)
        blip = np.sin(2.0 * np.pi * f * tt) * np.exp(-tt / (0.003 + 0.006 * rng.random()))
        j = int(at * sr)
        mm = min(m, n - j)
        out[j:j + mm] += blip[:mm] * (0.35 + 0.65 * rng.random())
    return norm_peak(out) * (0.5 + 0.5 * k)

def c_cheer(sr, k):
    d = 3.0; n = nsamp(d, sr); t = taxis(n, sr)
    src = noise(n, "cheer")
    out = np.zeros(n)
    for fc, oct_w, g in ((520.0, 1.1, 0.9), (1100.0, 0.9, 0.75), (2100.0, 0.8, 0.45), (3400.0, 0.7, 0.25)):
        slow = 0.75 + 0.25 * np.sin(2.0 * np.pi * (2.2 + 0.4 * g) * t + g * 3.0)
        out += g * bandpass(src, sr, fc, oct_w) * slow
    shape = env(n, sr, [(0, 0), (0.55, 0.8), (1.1, 1.0), (d * 0.6, 0.7), (d, 0.0)])
    return norm_peak(out * shape) * (0.55 + 0.45 * k)

def c_pad_swell(sr, k):
    d = 6.0; n = nsamp(d, sr); t = taxis(n, sr)
    out = np.zeros(n)
    for i, nm in enumerate(("F3", "A3", "C4", "F4", "E4")):
        f = note(nm)
        vib = 1.0 + 0.0028 * np.sin(2.0 * np.pi * (4.3 + 0.4 * i) * t + i)
        out += 0.8 ** i * np.sin(2.0 * np.pi * f * t * vib + 0.25 * np.sin(2.0 * np.pi * 0.7 * t + i))
    out = lowpass(out, sr, 1800.0)
    shape = env(n, sr, [(0, 0), (2.0, 0.55), (4.0, 0.9), (5.4, 1.0), (d, 0.0)])
    return norm_peak(out * shape) * (0.6 + 0.4 * k)

# --- Cue registry ---
CUES = {
    "heartbeat": c_heartbeat, "riser": c_riser,
    "whoosh_low": c_whoosh_low, "whoosh_mid": c_whoosh_mid, "whoosh_high": c_whoosh_high,
    "taiko": c_taiko, "braam": c_braam, "braam_soft": c_braam_soft,
    "chime": c_chime, "sparkle": c_sparkle,
    "dice_roll": c_dice_roll, "dice_land": c_dice_land, "footsteps": c_footsteps,
    "sword_draw": c_sword_draw, "sword_swing": c_sword_swing, "clash": c_clash,
    "shield_raise": c_shield_raise, "bow_draw": c_bow_draw, "bow_release": c_bow_release,
    "cast_fire": c_cast_fire, "cast_frost": c_cast_frost, "cast_shock": c_cast_shock,
    "cast_venom": c_cast_venom, "magic_fly": c_magic_fly,
    "impact": c_impact, "impact_small": c_impact_small, "body_fall": c_body_fall,
    "heart_pulse": c_heart_pulse, "confetti": c_confetti, "cheer": c_cheer,
    "final_hit": c_final_hit, "pad_swell": c_pad_swell,
}

# pan trajectories that are part of the sound design (start, end)
PAN_MOVE = {
    "whoosh_low": (0.8, -0.8), "whoosh_high": (-0.85, 0.85), "whoosh_mid": (-0.5, 0.5),
    "magic_fly": (-0.75, 0.7), "sword_swing": (0.6, -0.5), "cast_shock": (-0.3, 0.35),
    "confetti": (-0.35, 0.35),
}

# --- Story timeline ---
def read_story(path=STORY_PATH):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)

def timeline(story):
    """[(id, start, dur, cues)] with cumulative starts, so picture cannot drift."""
    shots = []
    t = 0.0
    for shot in story["shots"]:
        dur = float(shot["dur"])
        shots.append((str(shot["id"]), t, dur, shot.get("cues", [])))
        t += dur
    return shots

def absolute_cues(shots):
    out = []
    for _, t0, _, cues in shots:
        for cue in cues:
            out.append((t0 + float(cue[0]), str(cue[1]), float(cue[2])))
    return out

def chord_at(t, win_t0):
    """Dm - Bb - F - C, two bars each; F major then D major for the win."""
    if t >= win_t0:
        return "F" if int((t - win_t0) / BAR) < 2 else "D"
    return PROG[(int(t / BAR) // 2) % len(PROG)]

# --- Ensemble voices (not cues: these build the arrangement) ---
def low_bed(sr, n):
    """Continuous room tone, about -30 dBFS RMS, mono in the middle."""
    t = taxis(n, sr)
    rumble = lowpass(noise(n, "bed"), sr, 85.0, order=2)
    hum = 0.5 * np.sin(2.0 * np.pi * 36.71 * t) + 0.22 * np.sin(2.0 * np.pi * 55.0 * t + 1.1)
    lfo = 0.85 + 0.15 * np.sin(2.0 * np.pi * 0.05 * t)
    return norm_peak((0.55 * rumble + 0.45 * hum) * lfo, 0.085)

def pad_arc(shots, sr, n):
    """Intensity automation for drone and pad, derived from the shot times."""
    sec = {sid: (t0, t0 + dur) for sid, t0, dur, _ in shots}
    impact = sec["kill"][0] + 1.5
    for sid, t0, _, cues in shots:
        for cue in cues:
            if sid == "kill" and cue[1] == "impact":
                impact = t0 + float(cue[0])
    pts = [
        (0.0, 0.0), (3.4, 0.0), (sec["reveal"][0] + 0.6, 0.24),
        (sec["reveal"][0] + 5.0, 0.38), (sec["die"][0], 0.40),
        (sec["die"][0] + 6.0, 0.52), (sec["kill"][0], 0.56),
        (impact - 0.55, 0.56), (impact - 0.04, 0.03), (impact + 0.02, 0.62),
        (sec["fire"][0], 0.54), (sec["fire"][0] + 4.0, 0.60),
        (sec["heart"][0], 0.40), (sec["race"][0], 0.50),
        (sec["win"][0], 0.70), (sec["title"][0], 0.64),
        (sec["title"][0] + 2.0, 0.46), (84.0, 0.30), (86.5, 0.20), (89.6, 0.0),
    ]
    return env(n, sr, pts)

def harmony(add, sr, n, arc, win_t0):
    """Low string drone and choir pad, one bar at a time with overlaps."""
    for b in range(int(np.ceil(DURATION / BAR))):
        t0 = b * BAR
        dur = min(BAR, DURATION - t0)
        if dur <= 0.1:
            continue
        g = float(arc[min(n - 1, int(t0 * sr))])
        if g < 0.02:
            continue
        ch = chord_at(t0, win_t0)
        root = note(ROOTS[ch])
        m = nsamp(dur + 0.7, sr)
        tt = taxis(m, sr)
        phase = 2.0 * np.pi * root * tt
        drone = saw_ph(phase, root, sr, 340.0) + 0.35 * saw_ph(phase * 2.004, root * 2.0, sr, 480.0)
        drone = lowpass(drone, sr, 240.0, order=2)
        de = env(m, sr, [(0, 0), (0.35, 1.0), (dur, 0.9), (dur + 0.7, 0.0)])
        add(drone * de, t0, 0.30 * g, 0.0, 0.10, 0.008)
        for i, nm in enumerate(CHORDS[ch]):
            f = note(nm)
            tone = np.sin(2.0 * np.pi * f * tt + 0.5 * np.sin(2.0 * np.pi * 4.7 * tt + i))
            tone += 0.32 * np.sin(4.0 * np.pi * f * tt + 0.4 * i) + 0.10 * np.sin(6.0 * np.pi * f * tt)
            tone = lowpass(tone, sr, 2100.0)
            pe = env(m, sr, [(0, 0), (0.5, 1.0), (dur, 0.85), (dur + 0.7, 0.0)])
            add(tone * pe, t0, 0.10 * g, (-0.5, -0.18, 0.18, 0.5)[i], 0.30, 0.011)

def strings(sr, midin, dur, bright=1500.0, k=1.0):
    n = nsamp(dur + 0.28, sr)
    body = detuned(hz(midin), n, sr, (-7.0, 7.0), bright)
    body = lowpass(body, sr, bright, order=2)
    shape = env(n, sr, [(0, 0), (0.012, 1.0), (dur * 0.7, 0.55), (dur + 0.28, 0.0)])
    return norm_peak(body * shape) * (0.6 + 0.4 * k)

def stab(sr, ch, k=1.0):
    n = nsamp(0.9, sr); t = taxis(n, sr)
    out = np.zeros(n)
    for nm in CHORDS[ch]:
        out += saw(note(nm), n, sr, 4.0, 2200.0)
    out = lowpass(out, sr, 1700.0, order=2)
    shape = env(n, sr, [(0, 0), (0.012, 1.0), (0.25, 0.35), (0.9, 0.0)])
    return norm_peak(out * shape) * (0.7 + 0.3 * k)

def lead(sr, midin, dur):
    n = nsamp(dur + 0.5, sr); t = taxis(n, sr)
    f = hz(midin)
    tone = np.sin(2.0 * np.pi * f * t + 0.45 * np.sin(2.0 * np.pi * 5.2 * t))
    tone += 0.28 * np.sin(4.0 * np.pi * f * t)
    tone = lowpass(tone, sr, 2800.0)
    shape = env(n, sr, [(0, 0), (0.06, 1.0), (dur * 0.85, 0.75), (dur + 0.5, 0.0)])
    return norm_peak(tone * shape)

def tick(sr, fc=7200.0):
    n = nsamp(0.09, sr)
    x = bandpass(noise(n, "tick%05.0f" % fc), sr, fc, 0.7) * np.exp(-taxis(n, sr) / 0.012)
    return norm_peak(x)

def pulse(add, sr, t0, t1, step, pattern, gain, bright, win_t0):
    """Staccato low strings on a global grid so sections stay in tempo."""
    i = 0
    t = np.ceil(t0 / step) * step
    while t < t1 - 1e-6:
        ch = chord_at(t, win_t0)
        pitch = midi_of(ROOTS[ch]) + pattern[i % len(pattern)]
        add(strings(sr, pitch, min(0.24, step * 1.3), bright), t, gain, 0.14 if i % 2 else -0.14, 0.20)
        i += 1
        t += step

# --- The score ---
def render(story, sr=SR, n=None):
    n = int(round(DURATION * sr)) if n is None else n
    shots = timeline(story)
    sec = {sid: (t0, t0 + dur) for sid, t0, dur, _ in shots}
    win_t0 = sec["win"][0]
    dry = np.zeros((2, n))
    wet = np.zeros((2, n))
    counts = {"story": 0, "music": 0}

    def add(sig, t, gain, pos=0.0, send=SEND, wide=0.0, story_cue=False):
        place(dry, wet, sig, t, sr, gain=gain, pos=pos, send=send, wide=wide)
        counts["story" if story_cue else "music"] += 1

    # room tone + harmonic bed
    add(low_bed(sr, n), 0.0, 1.0, 0.0, 0.05)
    harmony(add, sr, n, pad_arc(shots, sr, n), win_t0)

    # four weapon cards: staccato low strings, one accent per card
    for card in ("cast_sword", "cast_bow", "cast_mage", "cast_shield"):
        t0 = sec[card][0]
        add(stab(sr, chord_at(t0, win_t0), 0.85), t0, 0.26, 0.0, 0.35, 0.01)
        add(CUES["taiko"](sr, 0.85), t0, 0.34, 0.0, 0.18)
    pulse(add, sr, sec["cast_sword"][0], sec["cast_shield"][1], BEAT,
          (0, 0, 12, 0, 7, 0, 12, 0), 0.24, 1500.0, win_t0)

    # dice and running: percussion ostinato, taiko on the runs
    run0, run1 = sec["die"][0], sec["run"][1]
    pulse(add, sr, run0, run1, BEAT / 2, (0, 12, 0, 7, 0, 12, 0, 7), 0.18, 1700.0, win_t0)
    t = np.ceil(run0 / (BEAT / 2)) * (BEAT / 2)
    i = 0
    while t < run1 - 1e-6:
        add(tick(sr), t, 0.11 if i % 2 == 0 else 0.075, 0.32, 0.04)
        i += 1
        t += BEAT / 2

    # the kill: strip everything but a heartbeat, full braam on the impact
    kill0 = sec["kill"][0]
    impact_t = kill0 + 1.5
    for sid, t0, _, cues in shots:
        for cue in cues:
            if sid == "kill" and cue[1] == "impact":
                impact_t = t0 + float(cue[0])
    pulse(add, sr, kill0, impact_t - 0.55, BEAT / 2, (0, 0, 7, 0, 12, 0, 7, 0), 0.20, 1900.0, win_t0)
    add(CUES["heartbeat"](sr, 0.7), impact_t - 0.45, 0.22, 0.0, 0.12)
    add(CUES["taiko"](sr, 0.8), impact_t + 0.62, 0.34, -0.2, 0.26)
    add(CUES["taiko"](sr, 0.55), impact_t + 1.45, 0.20, 0.2, 0.26)

    # magic montage: fastest, driving eighths, one accent per spell
    pulse(add, sr, sec["fire"][0], sec["sword"][1], BEAT / 2,
          (0, 7, 12, 7, 0, 12, 7, 12), 0.22, 2200.0, win_t0)
    for spell in ("fire", "frost", "venom", "sword"):
        add(CUES["taiko"](sr, 0.8), sec[spell][0], 0.25, 0.28, 0.22)

    # heartstone: all air, harmony only
    # final race: doubled ostinato
    race0, race1 = sec["race"]
    pulse(add, sr, race0, race0 + 4.5, BEAT / 2, (0, 0, 12, 7), 0.22, 1900.0, win_t0)
    pulse(add, sr, race0 + 4.5, race1, BEAT / 4, (0, 12, 0, 7, 12, 0, 7, 12), 0.13, 2300.0, win_t0)
    for j in range(4):
        add(CUES["taiko"](sr, 0.85), race0 + j * BAR, 0.42 if j % 2 == 0 else 0.30, 0.0, 0.20)

    # victory: full theme, warm major lift
    win0 = sec["win"][0]
    add(stab(sr, "F", 0.9), win0, 0.26, 0.0, 0.40, 0.01)
    add(stab(sr, "D", 0.9), win0 + 5.0, 0.25, 0.0, 0.40, 0.01)
    for j, nm in enumerate(("F4", "A4", "C5", "A4", "Bb4", "A4", "G4", "F4")):
        add(lead(sr, midi_of(nm), 0.55), win0 + j * BEAT, 0.19, -0.08, 0.32)
    pulse(add, sr, win0, win0 + 6.0, BEAT, (0, 0, 7, 12), 0.18, 2000.0, win_t0)
    for j in range(4):
        add(CUES["taiko"](sr, 0.9), win0 + j * 2.0 * BEAT, 0.46 if j % 2 == 0 else 0.30, 0.0, 0.20)

    # story cues, from the JSON, never from a hardcoded list
    missing = []
    for when, name, gain in absolute_cues(shots):
        fn = CUES.get(name)
        if fn is None:
            if name not in missing:
                missing.append(name)
            continue
        sig = norm_peak(fn(sr, float(np.clip(gain, 0.0, 1.0))))
        add(sig, when, TRIM.get(name, 0.6) * gain, PAN_MOVE.get(name, 0.0),
            SEND, 0.011 if name in WIDE else 0.0, story_cue=True)

    bus = master(dry + reverb(wet, sr), sr)
    return bus, counts, missing

# --- Reporting ---
def dbfs(x):
    return 20.0 * np.log10(max(float(x), 1e-12))

def rms_table(bus, sr=SR, win=5.0):
    rows = []
    step = int(round(win * sr))
    for i in range(0, bus.shape[1], step):
        seg = bus[:, i:i + step]
        rows.append((i / sr, min(bus.shape[1], i + step) / sr, float(np.sqrt(np.mean(seg * seg)))))
    return rows

def main(argv=None):
    ap = argparse.ArgumentParser(description="Render the Jewel Court trailer score.")
    ap.add_argument("--out", default=None, help="output wav (default trailer/out/score.wav)")
    args = ap.parse_args(argv)
    started = time.time()

    story = read_story()
    bus, counts, missing = render(story)
    out = Path(args.out) if args.out else DEFAULT_OUT
    write_wav(out, bus)

    peak = dbfs(np.max(np.abs(bus)))
    print("shots: %d" % len(story["shots"]))
    print("cues mixed: %d story + %d arrangement = %d"
          % (counts["story"], counts["music"], counts["story"] + counts["music"]))
    print("missing cue names: %s" % (", ".join(missing) if missing else "none"))
    print("peak: %.2f dBFS" % peak)
    print("duration: %.3f s (%d frames)" % (bus.shape[1] / SR, bus.shape[1]))
    print("wall: %.2f s" % (time.time() - started))
    print("file: %s" % out)

    print("\nRMS per 5 s window")
    rows = rms_table(bus)
    med = float(np.median([r[2] for r in rows]))
    for a, b, r in rows:
        print("  %5.1f-%5.1f s  %7.1f dBFS  %+5.1f dB vs median" % (a, b, dbfs(r), dbfs(r) - dbfs(med)))
    loud = [dbfs(r) - dbfs(med) for _, _, r in rows]
    print("  median %.1f dBFS, loudest window %+.1f dB, quietest %+.1f dB, floor %.1f dBFS"
          % (dbfs(med), max(loud), min(loud), dbfs(min(r[2] for r in rows))))
    if missing:
        print("WARNING: unmapped cue names were skipped: %s" % ", ".join(missing))
    return 0

if __name__ == "__main__":
    sys.exit(main())

