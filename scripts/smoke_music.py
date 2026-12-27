import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from music_gate import MusicGate

SR = 16000


def load(path):
    w = wave.open(path)
    raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if w.getnchannels() > 1:
        raw = raw.reshape(-1, w.getnchannels()).mean(axis=1)
    pos = np.linspace(0, len(raw) - 1, int(len(raw) * SR / w.getframerate()))
    return np.interp(pos, np.arange(len(raw)), raw).astype(np.float32)


def note(freq, dur, amp=0.25):
    t = np.arange(int(SR * dur)) / SR
    y = sum(amp / (k + 1) * np.sin(2 * np.pi * freq * (k + 1) * t) for k in range(6))
    return (y * np.exp(-2.5 * t)).astype(np.float32)


def music(seconds=8):
    seq = [(261.6, 329.6, 392.0), (293.7, 349.2, 440.0), (329.6, 392.0, 493.9), (261.6, 329.6, 392.0)]
    out = []
    while sum(len(x) for x in out) < SR * seconds:
        for chord in seq:
            out.append(sum(note(f, 0.5) for f in chord))
    return np.concatenate(out)[: SR * seconds].astype(np.float32)


g = MusicGate()
speech = load(sys.argv[1])
cases = {"fala sintetizada": speech,
         "acordes sintéticos": music(),
         "ruído": (0.1 * np.random.default_rng(1).standard_normal(SR * 5)).astype(np.float32),
         "fala + música de fundo": speech[: len(music())] * 1.0 + 0.5 * music()[: len(speech)] if len(speech) < SR * 8 else speech}
n = min(len(speech), len(music()))
cases["fala + música baixa"] = speech[:n] + 0.1 * music()[:n]
cases["fala + música média"] = speech[:n] + 0.25 * music()[:n]
for name, a in cases.items():
    s, m = g.scores(a)
    print(f"{name}: fala={s:.2f} música={m:.2f} -> pular={g.is_music(a)}")
