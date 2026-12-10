"""Generate the Jewel Court score and one-shot SFX with numpy.

    python tools/gen_audio.py

Music: 53 s seamless loop, 72 BPM, A minor, pad + harp + bells + frame drum.
SFX: hop, select, capture, goal, roll, land, turn, win, ui, invalid.
"""

from __future__ import annotations

import math
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "audio"
SFX = OUT / "sfx"
TMP = ROOT / "tools" / "out" / "audio"
SR = 44100
rng = np.random.default_rng(7)


def midi(n: int) -> float:
    return 440.0 * 2 ** ((n - 69) / 12)


def env(n: int, attack: float, decay: float, curve: float = 2.0) -> np.ndarray:
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    d = np.exp(-t * curve / max(decay, 1e-4))
    return a * d


def add(buf: np.ndarray, sound: np.ndarray, at: float, pan: float = 0.0, gain: float = 1.0) -> None:
    start = int(at * SR)
    if start >= buf.shape[1]:
        return
    n = min(len(sound), buf.shape[1] - start)
    if n <= 0:
        return
    l = math.sqrt(0.5 * (1 - pan))
    r = math.sqrt(0.5 * (1 + pan))
    buf[0, start:start + n] += sound[:n] * gain * l
    buf[1, start:start + n] += sound[:n] * gain * r


def add_wrap(buf: np.ndarray, sound: np.ndarray, at: float, pan: float = 0.0, gain: float = 1.0) -> None:
    """Circular add, so tails fold over the loop point."""
    start = int(at * SR) % buf.shape[1]
    l = math.sqrt(0.5 * (1 - pan))
    r = math.sqrt(0.5 * (1 + pan))
    idx = (start + np.arange(len(sound))) % buf.shape[1]
    buf[0, idx] += sound * gain * l
    buf[1, idx] += sound * gain * r


def bell(freq: float, dur: float, amp: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = (
        np.sin(2 * math.pi * freq * t) * 1.0
        + np.sin(2 * math.pi * freq * 2.01 * t) * 0.35 * np.exp(-t * 3)
        + np.sin(2 * math.pi * freq * 3.02 * t) * 0.12 * np.exp(-t * 5)
    )
    e = env(n, 0.004, dur * 0.55, 3.0)
    return s * e * amp


def harp(freq: float, dur: float, amp: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for k in range(1, 7):
        s += np.sin(2 * math.pi * freq * k * t + k * 0.4) / (k ** 1.6)
    e = env(n, 0.006, dur * 0.45, 4.0)
    return s * e * amp * 0.35


def pad_note(freq: float, dur: float, amp: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for det, g in ((0.997, 0.5), (1.0, 1.0), (1.004, 0.5), (0.5, 0.25)):
        s += np.sin(2 * math.pi * freq * det * t + det * 7) * g
    s /= 2.25
    attack = np.clip(t / 1.4, 0, 1)
    release = np.clip((dur - t) / 1.8, 0, 1)
    return s * attack * release * amp


def thump(freq: float, dur: float, amp: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (0.7 + 0.3 * np.exp(-t * 18))
    phase = 2 * math.pi * np.cumsum(f) / SR
    return np.sin(phase) * env(n, 0.002, dur * 0.5, 4.0) * amp


def noise_burst(dur: float, lo: float, hi: float, amp: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    x = rng.standard_normal(n)
    # crude band shaping with a first-difference high-pass and one-pole low-pass
    x = np.concatenate([[0.0], np.diff(x)])
    alpha = min(0.99, max(0.01, 2 * math.pi * hi / SR))
    y = np.zeros(n)
    acc = 0.0
    for i in range(n):
        acc += alpha * (x[i] - acc)
        y[i] = acc
    if lo > 0:
        beta = min(0.999, 2 * math.pi * lo / SR)
        z = np.zeros(n)
        acc = 0.0
        for i in range(n):
            acc += beta * (y[i] - acc)
            z[i] = y[i] - acc
        y = z
    return y * env(n, 0.002, dur * 0.4, 5.0) * amp


def reverb(buf: np.ndarray, mix: float = 0.28, decay: float = 2.4) -> np.ndarray:
    """Circular convolution with a synthetic hall impulse."""
    n = buf.shape[1]
    t = np.arange(int(decay * SR)) / SR
    ir = rng.standard_normal(len(t)) * np.exp(-t * 2.4)
    ir[0] *= 0.3
    ir = ir / np.sqrt(np.sum(ir ** 2))
    out = np.zeros_like(buf)
    for ch in range(2):
        spec = np.fft.rfft(buf[ch])
        irspec = np.fft.rfft(ir, n=n)
        wet = np.fft.irfft(spec * irspec, n=n)
        out[ch] = buf[ch] * (1 - mix) + wet * mix * 1.6
    return out


def music() -> None:
    bpm = 72.0
    beat = 60.0 / bpm
    bars = 16
    length = bars * 4 * beat
    n = int(length * SR)
    buf = np.zeros((2, n))
    prog = [
        (57, [57, 60, 64, 69]),  # Am
        (53, [53, 57, 60, 65]),  # F
        (48, [48, 55, 60, 64]),  # C
        (55, [55, 59, 62, 67]),  # G
        (57, [57, 60, 64, 69]),  # Am
        (52, [52, 55, 59, 64]),  # Em
        (53, [53, 57, 60, 65]),  # F
        (55, [55, 59, 62, 67]),  # G
    ]
    for ci, (root, notes) in enumerate(prog):
        start = ci * 2 * 4 * beat
        # pad for two bars
        for k, m in enumerate(notes[:3]):
            add_wrap(buf, pad_note(midi(m + 12), 8 * beat, 0.055), start, pan=(-0.25 + 0.25 * k))
        # bass: root at the start of each bar, fifth midway
        for b in (0, 1):
            add_wrap(buf, thump(midi(root - 12), 1.6, 0.20), start + b * 4 * beat, 0.0)
            add_wrap(buf, thump(midi(root - 5), 1.1, 0.09), start + (b * 4 + 2) * beat, 0.0)
        # harp arpeggio, eighths
        pattern = [0, 1, 2, 1, 3, 2, 1, 2]
        for b in range(8):
            m = notes[pattern[b] % len(notes)]
            add_wrap(buf, harp(midi(m + 12), 1.0, 0.10), start + b * beat * 2 if b < 4 else start + 4 * beat + (b - 4) * beat * 2, pan=(-0.35 if b % 2 else 0.35))
        # frame drum on the downbeats, shaker on eighths
        for b in range(8):
            at = start + b * beat * 2
            add_wrap(buf, thump(64, 0.28, 0.10), at, 0.0)
            add_wrap(buf, noise_burst(0.09, 2500, 7000, 0.035), at + beat, 0.2)
            add_wrap(buf, noise_burst(0.06, 2500, 7000, 0.02), at + beat * 2, -0.2)

    melody = [
        (3, 0.0, 69, 1.0), (3, 1.5, 72, 0.9), (3, 2.5, 74, 0.8), (3, 3.4, 72, 0.7),
        (5, 0.0, 76, 1.0), (5, 1.4, 79, 0.9), (5, 2.4, 76, 0.8), (5, 3.4, 74, 0.7),
        (7, 0.0, 74, 0.9), (7, 1.0, 71, 0.8), (7, 2.0, 67, 0.7), (7, 3.0, 69, 0.6),
        (11, 0.0, 71, 0.9), (11, 1.5, 76, 0.85), (11, 2.5, 74, 0.8), (11, 3.5, 71, 0.7),
        (13, 0.0, 72, 0.9), (13, 1.25, 69, 0.8), (13, 2.0, 72, 0.85), (13, 3.0, 74, 0.75),
        (15, 0.0, 71, 0.8), (15, 1.0, 74, 0.85), (15, 2.0, 76, 0.9), (15, 3.0, 74, 0.6),
    ]
    for bar, b, m, amp in melody:
        at = (bar - 1) * 4 * beat + b * beat
        add_wrap(buf, bell(midi(m), 2.6, 0.075 * amp), at, pan=0.18)
        add_wrap(buf, bell(midi(m + 12), 1.6, 0.020 * amp), at + 0.01, pan=-0.15)

    buf = reverb(buf, 0.26, 2.6)
    # gentle top-end air
    buf += rng.standard_normal(buf.shape) * 0.0006
    peak = np.max(np.abs(buf))
    buf = buf / peak * 0.82
    # 8 ms fade at the wrap point avoids a click if the player loops with a gap
    fade = int(0.008 * SR)
    ramp = np.linspace(0, 1, fade)
    buf[:, :fade] *= ramp
    buf[:, -fade:] *= ramp[::-1]
    TMP.mkdir(parents=True, exist_ok=True)
    wav = TMP / "music.wav"
    write_wav(wav, buf)
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav),
                    "-c:a", "libvorbis", "-q:a", "5", str(OUT / "music_court.ogg")], check=True)
    print("music", length, "s ->", OUT / "music_court.ogg")


def write_wav(path: Path, data: np.ndarray) -> None:
    data = np.clip(data, -1, 1)
    pcm = (data.T * 32767).astype("<i2")
    ch = data.shape[0]
    with wave.open(str(path), "wb") as f:
        f.setnchannels(ch)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(pcm.tobytes())


def stack(*parts: np.ndarray) -> np.ndarray:
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[:len(p)] += p
    return out


def mono(x: np.ndarray) -> np.ndarray:
    return np.stack([x, x])


def sfx(name: str, data: np.ndarray, gain: float = 0.9) -> None:
    data = data / max(1e-6, np.max(np.abs(data))) * gain
    nf = int(0.004 * SR)
    data[:nf] *= np.linspace(0, 1, nf)
    data[-nf:] *= np.linspace(1, 0, nf)
    SFX.mkdir(parents=True, exist_ok=True)
    write_wav(SFX / f"{name}.wav", mono(data))
    print("sfx", name, f"{len(data) / SR:.2f}s")


def make_sfx() -> None:
    # hop: a small wooden marimba step
    s = stack(bell(midi(76), 0.16, 0.5) * 0.5, thump(180, 0.10, 0.5))
    sfx("hop", s, 0.55)

    # select: glass tick
    t = np.arange(int(0.30 * SR)) / SR
    s = np.sin(2 * math.pi * 1180 * t) * np.exp(-t * 22) * 0.6
    s += np.sin(2 * math.pi * 1760 * t) * np.exp(-t * 26) * 0.25
    sfx("select", s, 0.5)

    # capture: shatter + low hit
    length = 0.9
    n = int(length * SR)
    out = np.zeros(n)
    hits = [0.0, 0.05, 0.09, 0.16, 0.26]
    for i, at in enumerate(hits):
        b = noise_burst(0.22, 1800, 9000, 0.28) * (1 - i * 0.13)
        start = int(at * SR)
        out[start:start + len(b)] += b[:n - start]
    boom = thump(70, 0.6, 0.9)
    out[:len(boom)] += boom * 0.8
    for f, at in ((1240, 0.02), (1680, 0.11), (2210, 0.19)):
        b = bell(f, 0.5, 0.12)
        start = int(at * SR)
        out[start:start + len(b)] += b[:n - start]
    sfx("capture", out, 0.9)

    # goal: an ascending blessing
    n = int(1.9 * SR)
    out = np.zeros(n)
    for i, m in enumerate((72, 76, 79, 84, 88)):
        b = bell(midi(m), 1.5, 0.4 - i * 0.03)
        at = int(i * 0.10 * SR)
        out[at:at + len(b)] += b[:n - at]
    sfx("goal", out, 0.7)

    # roll: dice rattling in a brass tray
    n = int(1.05 * SR)
    out = np.zeros(n)
    for i in range(9):
        at = rng.uniform(0.0, 0.82)
        click = stack(noise_burst(0.05, 900, 6000, 0.5), thump(rng.uniform(150, 260), 0.09, 0.5))
        start = int(at * SR)
        amp = 1.0 - at * 0.6
        out[start:start + len(click)] += click[:n - start] * amp
    sfx("roll", out, 0.8)

    # land: the die settling
    out = stack(noise_burst(0.16, 700, 5000, 0.35), thump(120, 0.22, 0.8))
    out[:40] *= np.linspace(0, 1, 40)
    sfx("land", out, 0.65)

    # turn: a quiet court bell
    sfx("turn", bell(midi(64), 1.2, 0.5), 0.5)

    # win: fanfare
    n = int(4.0 * SR)
    out = np.zeros(n)
    chord = [60, 64, 67, 72, 76, 79]
    for i, m in enumerate(chord):
        b = pad_note(midi(m), 3.8, 0.11)
        out[:len(b)] += b
    for i, m in enumerate((72, 76, 79, 84, 88, 91)):
        b = bell(midi(m), 2.2, 0.35)
        at = int(i * 0.16 * SR)
        out[at:at + len(b)] += b[:n - at]
    kick = thump(60, 1.0, 0.6)
    out[:len(kick)] += kick
    sfx("win", out, 0.85)

    # ui click
    s = stack(noise_burst(0.06, 1200, 7000, 0.3), bell(1500, 0.08, 0.2))
    sfx("ui", s, 0.4)

    # invalid: a muted knock
    s = stack(thump(110, 0.22, 0.5), noise_burst(0.08, 300, 1200, 0.12))
    sfx("invalid", s, 0.45)

    # extra turn sparkle
    n = int(1.0 * SR)
    out = np.zeros(n)
    for i, m in enumerate((88, 91, 96)):
        b = bell(midi(m), 0.8, 0.12)
        at = int(i * 0.06 * SR)
        out[at:at + len(b)] += b[:n - at]
    sfx("extra", out, 0.35)


if __name__ == "__main__":
    make_sfx()
    music()
