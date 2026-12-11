"""Compose the four house loops for Jewel Court - original, synthesised, no samples.

    python tools/make_house_music.py

Each house gets its own key, tempo and band: Orc war drums under a low horn, an
Imperial marching snare and brass, a Thalmor string bed with glass bells, and
Stormcloak horns over a stomping hall. Everything is written to a whole number of
bars, every voice wraps around the loop point and the reverb tail is folded back into
the head, so the OGG files loop without a seam.

Writes assets/audio/music_emerald|ruby|amber|lapis.ogg (via ffmpeg) plus the WAVs in
tools/music/ for reference. Pure numpy + ffmpeg on PATH.
"""
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "assets" / "audio"
WORK = HERE / "music"
WORK.mkdir(exist_ok=True)


def midi(note: float) -> float:
    return 440.0 * 2.0 ** ((note - 69.0) / 12.0)


def envelope(n: int, attack: float, decay: float, sustain: float,
             release: float) -> np.ndarray:
    """Linear ADSR over n samples; attack/decay/release in seconds."""
    env = np.zeros(n)
    a = min(n, int(attack * SR))
    d = min(n - a, int(decay * SR))
    r = min(n - a - d, int(release * SR))
    s = n - a - d - r
    i = 0
    if a:
        env[i:i + a] = np.linspace(0.0, 1.0, a, endpoint=False)
        i += a
    if d:
        env[i:i + d] = np.linspace(1.0, sustain, d, endpoint=False)
        i += d
    if s:
        env[i:i + s] = sustain
        i += s
    if r:
        env[i:i + r] = np.linspace(sustain, 0.0, r)
    return env


def additive(freq: float, dur: float, partials, vibrato: float = 0.0,
             vib_rate: float = 4.6, phase: float = 0.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    drift = 1.0 + vibrato * np.sin(2 * np.pi * vib_rate * t + phase)
    out = np.zeros(n)
    for ratio, gain in partials:
        out += gain * np.sin(2 * np.pi * freq * ratio * t * drift)
    return out


HORN = [(1.0, 0.55), (2.0, 0.28), (3.0, 0.16), (4.0, 0.09), (5.0, 0.05), (6.0, 0.03)]
BRASS = [(1.0, 0.5), (2.0, 0.3), (3.0, 0.2), (4.0, 0.12), (5.0, 0.08), (7.0, 0.04)]
STRING = [(1.0, 0.5), (2.0, 0.22), (3.0, 0.12), (4.0, 0.07), (5.0, 0.04)]
FLUTE = [(1.0, 0.6), (2.0, 0.12), (3.0, 0.05)]
BELL = [(1.0, 0.5), (2.76, 0.22), (5.4, 0.1), (8.93, 0.05)]


def horn(freq, dur, gain=0.30):
    sig = additive(freq, dur, HORN, vibrato=0.004, vib_rate=4.2)
    return sig * envelope(len(sig), 0.18, 0.25, 0.72, 0.45) * gain


def brass(freq, dur, gain=0.22):
    sig = additive(freq, dur, BRASS, vibrato=0.003, vib_rate=5.1)
    return sig * envelope(len(sig), 0.08, 0.18, 0.7, 0.35) * gain


def strings(freq, dur, gain=0.30):
    # two detuned voices: a slow, wide bed
    a = additive(freq * 0.9985, dur, STRING, vibrato=0.006, vib_rate=3.1)
    b = additive(freq * 1.0015, dur, STRING, vibrato=0.006, vib_rate=3.7, phase=1.1)
    sig = (a + b) * 0.5
    return sig * envelope(len(sig), 1.2, 1.0, 0.85, 1.6) * gain


def flute(freq, dur, gain=0.18):
    sig = additive(freq, dur, FLUTE, vibrato=0.008, vib_rate=5.5)
    return sig * envelope(len(sig), 0.09, 0.15, 0.6, 0.3) * gain


def bell(freq, dur, gain=0.20):
    sig = additive(freq, dur, BELL)
    return sig * envelope(len(sig), 0.004, dur * 0.5, 0.15, dur * 0.45) * gain


def pluck(freq, dur, gain=0.25):
    sig = additive(freq, dur, [(1.0, 0.6), (2.0, 0.2), (3.0, 0.08)])
    return sig * envelope(len(sig), 0.004, dur * 0.4, 0.1, dur * 0.55) * gain


def noise(dur, gain=1.0):
    n = int(dur * SR)
    return np.random.default_rng(7).standard_normal(n) * gain


def bandpass(sig: np.ndarray, low: float, high: float) -> np.ndarray:
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(len(sig), 1.0 / SR)
    # smooth shoulders so a burst does not ring at the band edges
    with np.errstate(over="ignore"):
        high_edge = 1.0 / (1.0 + np.exp(np.clip((freqs - high) / max(40.0, high * 0.06), -60, 60)))
        low_edge = 1.0 / (1.0 + np.exp(np.clip((low - freqs) / max(25.0, low * 0.10), -60, 60)))
    return np.fft.irfft(spec * low_edge * high_edge, len(sig))


def drum_kind(kind: str, gain=1.0) -> np.ndarray:
    if kind == "kick":
        dur = 0.42
        n = int(dur * SR)
        t = np.arange(n) / SR
        sweep = 118.0 * np.exp(-t * 16.0) + 44.0
        sig = np.sin(2 * np.pi * np.cumsum(sweep) / SR)
        return sig * np.exp(-t * 7.5) * gain
    if kind == "tom":
        dur = 0.34
        n = int(dur * SR)
        t = np.arange(n) / SR
        sig = np.sin(2 * np.pi * (92.0 - 26.0 * t / dur) * t)
        sig += 0.25 * np.sin(2 * np.pi * 138.0 * t)
        return sig * np.exp(-t * 11.0) * gain
    if kind == "snare":
        dur = 0.24
        body = np.zeros(int(dur * SR))
        t = np.arange(len(body)) / SR
        body += 0.35 * np.sin(2 * np.pi * 186.0 * t) * np.exp(-t * 22.0)
        body += bandpass(noise(dur), 900, 5200) * np.exp(-t * 17.0) * 0.8
        return body * gain
    if kind == "stomp":
        dur = 0.5
        n = int(dur * SR)
        t = np.arange(n) / SR
        sig = np.sin(2 * np.pi * (70.0 - 24.0 * t / dur) * t)
        sig += bandpass(noise(dur), 60, 420) * 0.6
        return sig * np.exp(-t * 9.0) * gain
    if kind == "clap":
        dur = 0.20
        t = np.arange(int(dur * SR)) / SR
        sig = bandpass(noise(dur), 700, 3400)
        return sig * (np.exp(-t * 26.0) + 0.5 * np.exp(-((t - 0.035) ** 2) / 0.0004)) * gain
    return np.zeros(1)


class Mix:
    def __init__(self, seconds: float):
        self.n = int(round(seconds * SR))
        self.left = np.zeros(self.n)
        self.right = np.zeros(self.n)

    def add(self, sig: np.ndarray, at: float, pan: float = 0.0, gain: float = 1.0):
        start = int(round(at * SR)) % self.n
        idx = (start + np.arange(len(sig))) % self.n
        np.add.at(self.left, idx, sig * gain * (1.0 - max(pan, 0.0) * 0.7))
        np.add.at(self.right, idx, sig * gain * (1.0 + min(pan, 0.0) * 0.7))

    def mixdown(self):
        stereo = np.stack([self.left, self.right])
        return reverb(stereo)


def reverb(stereo: np.ndarray, wet=0.22, length=1.7) -> np.ndarray:
    n = stereo.shape[1]
    t = np.arange(int(length * SR)) / SR
    rng = np.random.default_rng(11)
    out = np.empty_like(stereo)
    for ch in range(2):
        ir = rng.standard_normal(len(t)) * np.exp(-t * 3.1)
        ir[: int(0.018 * SR)] *= 0.25
        ir /= np.sqrt(np.sum(ir ** 2))
        full = np.zeros(n)
        full[:len(ir)] = ir
        spec = np.fft.rfft(stereo[ch])
        tail = np.fft.irfft(spec * np.fft.rfft(full), n)
        out[ch] = stereo[ch] + wet * tail
    return out


def normalise(stereo: np.ndarray, peak=0.82):
    top = np.max(np.abs(stereo))
    if top > 0:
        stereo *= peak / top
    return stereo


def write_wav(path: Path, stereo: np.ndarray):
    data = np.clip(stereo.T, -1.0, 1.0)
    pcm = (data * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as fh:
        fh.setnchannels(2)
        fh.setsampwidth(2)
        fh.setframerate(SR)
        fh.writeframes(pcm.tobytes())


def encode(wav: Path, ogg: Path):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav),
                    "-c:a", "libvorbis", "-q:a", "4", str(ogg)], check=True)


# --------------------------------------------------------------------------- houses
def emerald():
    """Orc warband: D minor, slow war drums, low horn, a bone flute answer."""
    bpm, bars = 84, 8
    beat = 60.0 / bpm
    mix = Mix(bars * 4 * beat)
    for bar in range(bars):
        t0 = bar * 4 * beat
        mix.add(drum_kind("kick", 0.55), t0, 0.0)
        mix.add(drum_kind("kick", 0.4), t0 + 2 * beat, 0.0)
        mix.add(drum_kind("kick", 0.3), t0 + 3.5 * beat, 0.0)
        mix.add(drum_kind("tom", 0.30), t0 + 1.5 * beat, 0.2)
        mix.add(drum_kind("tom", 0.26), t0 + 3.0 * beat, -0.2)
        if bar % 4 == 2:
            mix.add(drum_kind("stomp", 0.35), t0, 0.0)
    mix.add(strings(midi(38), 8 * 4 * beat, 0.24), 0.0, 0.0)      # D2 drone
    mix.add(strings(midi(45), 4 * 4 * beat, 0.16), 0.0, 0.15)     # A2
    motif = [(50, 2, 0), (53, 1, 0), (55, 1, 0),
             (53, 2, 1), (50, 1, 1), (48, 1, 1),
             (50, 3, 2), (55, 1, 2),
             (57, 2, 3), (55, 1, 3), (53, 1, 3)]
    for note, length, bar in motif:
        at = (bar * 4 + (0 if bar % 2 == 0 else 2)) * beat
        mix.add(horn(midi(note), length * beat * 0.95, 0.24), at, 0.25)
    answer = [(62, 1, 4), (60, 1, 4), (58, 2, 4),
              (57, 1, 5), (55, 1, 5), (53, 2, 5)]
    for note, length, bar in answer:
        at = (bar * 4 + (0 if bar % 2 == 0 else 2)) * beat
        mix.add(flute(midi(note), length * beat, 0.16), at, -0.3)
    mix.add(strings(midi(50), 2 * 4 * beat, 0.2), 6 * 4 * beat, 0.0)
    mix.add(strings(midi(57), 2 * 4 * beat, 0.14), 6 * 4 * beat, 0.1)
    return normalise(mix.mixdown())


def ruby():
    """Imperial cohort: G major, marching snare, brass, a trumpet line."""
    bpm, bars = 96, 8
    beat = 60.0 / bpm
    mix = Mix(bars * 4 * beat)
    for bar in range(bars):
        t0 = bar * 4 * beat
        for i in range(8):
            gain = 0.26 if i % 2 == 0 else 0.16
            mix.add(drum_kind("snare", gain), t0 + i * beat * 0.5, -0.1)
        mix.add(drum_kind("kick", 0.42), t0, 0.0)
        mix.add(drum_kind("kick", 0.32), t0 + 2.5 * beat, 0.0)
        if bar in (3, 7):
            for i in range(4):
                mix.add(drum_kind("snare", 0.2), t0 + 3 * beat + i * beat * 0.25, -0.1)
    mix.add(strings(midi(43), 4 * 4 * beat, 0.22), 0.0, 0.0)     # G2
    mix.add(strings(midi(50), 4 * 4 * beat, 0.18), 0.0, 0.12)    # D3
    mix.add(strings(midi(59), 4 * 4 * beat, 0.12), 2 * 4 * beat, -0.1)  # B3
    call = [(67, 1, 0), (69, 1, 0), (71, 2, 0),
            (74, 2, 1), (71, 1, 1), (69, 1, 1),
            (67, 3, 2), (64, 1, 2),
            (62, 2, 3), (64, 1, 3), (67, 1, 3)]
    for note, length, bar in call:
        at = bar * 4 * beat
        mix.add(brass(midi(note), length * beat * 0.9, 0.2), at, -0.18)
    reply = [(74, 2, 4), (76, 1, 4), (74, 1, 4),
             (71, 2, 5), (74, 2, 5),
             (72, 2, 6), (71, 2, 6),
             (69, 4, 7)]
    for note, length, bar in reply:
        mix.add(brass(midi(note), length * beat * 0.9, 0.18), bar * 4 * beat, 0.2)
    mix.add(horn(midi(43), 2 * 4 * beat, 0.18), 6 * 4 * beat, 0.0)
    return normalise(mix.mixdown())


def amber():
    """Thalmor retinue: A minor with a raised sixth, strings and glass bells, no drums."""
    bpm, bars = 66, 6
    beat = 60.0 / bpm
    mix = Mix(bars * 4 * beat)
    mix.add(strings(midi(45), bars * 4 * beat, 0.26), 0.0, 0.0)
    mix.add(strings(midi(52), bars * 4 * beat, 0.20), 0.0, -0.15)
    mix.add(strings(midi(57), bars * 4 * beat, 0.16), 0.0, 0.15)
    mix.add(strings(midi(61), bars * 4 * beat, 0.10), 0.0, 0.0)   # C#: lydian tinge
    for bar, notes in {0: [69, 76], 1: [72, 76], 2: [69, 74],
                       3: [64, 71], 4: [69, 76], 5: [72, 79]}.items():
        for i, note in enumerate(notes):
            mix.add(bell(midi(note), 2.6, 0.12), bar * 4 * beat + i * 2 * beat, 0.3 - i * 0.5)
    line = [(76, 2, 0), (74, 2, 1), (72, 2, 2), (74, 4, 3), (72, 2, 4), (69, 2, 5)]
    for note, length, bar in line:
        mix.add(flute(midi(note), length * beat, 0.10), bar * 4 * beat, 0.25)
    return normalise(mix.mixdown(), 0.74)


def lapis():
    """Stormcloaks: D dorian, a horn call over boots and claps."""
    bpm, bars = 88, 8
    beat = 60.0 / bpm
    mix = Mix(bars * 4 * beat)
    for bar in range(bars):
        t0 = bar * 4 * beat
        mix.add(drum_kind("stomp", 0.42), t0, 0.0)
        mix.add(drum_kind("stomp", 0.34), t0 + 2 * beat, 0.0)
        mix.add(drum_kind("clap", 0.24), t0 + beat, 0.2)
        mix.add(drum_kind("clap", 0.24), t0 + 3 * beat, -0.2)
        mix.add(drum_kind("tom", 0.22), t0 + 3.5 * beat, 0.0)
    mix.add(strings(midi(38), 4 * 4 * beat, 0.20), 0.0, 0.0)      # D2
    mix.add(strings(midi(45), 4 * 4 * beat, 0.15), 0.0, 0.1)      # A2
    call = [(50, 2, 0), (53, 2, 0), (57, 3, 1), (55, 1, 1),
            (53, 2, 2), (50, 2, 2), (48, 4, 3)]
    for note, length, bar in call:
        mix.add(horn(midi(note), length * beat * 0.95, 0.26), bar * 4 * beat, 0.1)
    answer = [(62, 1, 4), (60, 1, 4), (59, 2, 4),
              (57, 1, 5), (55, 1, 5), (53, 2, 5),
              (55, 2, 6), (53, 1, 6), (50, 1, 6),
              (48, 4, 7)]
    for note, length, bar in answer:
        mix.add(brass(midi(note), length * beat * 0.9, 0.17), bar * 4 * beat, -0.25)
    mix.add(horn(midi(38), 4 * 4 * beat, 0.18), 4 * 4 * beat, 0.0)
    return normalise(mix.mixdown())


HOUSES = {"emerald": emerald, "ruby": ruby, "amber": amber, "lapis": lapis}


def main():
    only = sys.argv[1:] or list(HOUSES)
    for name in only:
        make = HOUSES[name]
        stereo = make()
        wav = WORK / f"music_{name}.wav"
        write_wav(wav, stereo)
        ogg = OUT / f"music_{name}.ogg"
        encode(wav, ogg)
        print(f"{name:8s} {len(stereo[0]) / SR:6.2f}s  {ogg.stat().st_size / 1024:6.0f} KB")


if __name__ == "__main__":
    main()
