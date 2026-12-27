import numpy as np

from config import Config
from segmenter import Segmenter

SR = 16000
BLOCK = SR // 10


def tone(seconds):
    t = np.arange(int(SR * seconds)) / SR
    return (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def silence(seconds):
    return np.zeros(int(SR * seconds), dtype=np.float32)


def run(signal, flush=False):
    seg = Segmenter(Config())
    out = []
    for i in range(0, len(signal), BLOCK):
        out += seg.feed(signal[i:i + BLOCK])
    if flush:
        out += seg.flush()
    return out


def dur(a):
    return len(a) / SR


def test_silence_only_yields_nothing():
    assert run(silence(10), flush=True) == []


def test_speech_then_pause_yields_one_segment():
    out = run(np.concatenate([tone(2), silence(1)]))
    assert len(out) == 1
    assert 2.0 <= dur(out[0]) <= 2.7


def test_continuous_speech_is_cut_at_max():
    out = run(tone(20), flush=True)
    assert all(dur(s) <= 8.0 + 1e-6 for s in out)
    assert sum(dur(s) for s in out) >= 19


def test_blip_shorter_than_min_is_dropped():
    assert run(np.concatenate([tone(0.2), silence(2)]), flush=True) == []


def test_flush_returns_pending_speech():
    out = run(tone(1), flush=True)
    assert len(out) == 1
