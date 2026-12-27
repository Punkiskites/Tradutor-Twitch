import numpy as np

from audio_capture import to_mono_16k


def test_stereo_48k_one_second_becomes_16000_float32():
    data = np.zeros((48000, 2), dtype=np.float32).reshape(-1)
    out = to_mono_16k(data, channels=2, src_rate=48000)
    assert abs(len(out) - 16000) <= 1
    assert out.dtype == np.float32


def test_amplitude_is_preserved():
    t = np.arange(48000) / 48000
    mono = (0.5 * np.sin(2 * np.pi * 200 * t)).astype(np.float32)
    stereo = np.stack([mono, mono], axis=1).reshape(-1)
    out = to_mono_16k(stereo, channels=2, src_rate=48000)
    assert abs(float(np.max(np.abs(out))) - 0.5) < 0.025


def test_empty_input_gives_empty_output():
    out = to_mono_16k(np.array([], dtype=np.float32), channels=2, src_rate=48000)
    assert len(out) == 0
