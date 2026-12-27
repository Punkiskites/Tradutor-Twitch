import numpy as np

from audio_capture import ActiveSource

LOUD = np.full(1600, 0.1, dtype=np.float32)
QUIET = np.zeros(1600, dtype=np.float32)


def test_first_device_with_sound_is_accepted():
    s = ActiveSource()
    assert s.accept(19, LOUD, now=0.0)


def test_silent_block_from_unknown_device_is_rejected():
    s = ActiveSource()
    assert not s.accept(19, QUIET, now=0.0)


def test_other_device_is_ignored_while_current_has_sound():
    s = ActiveSource()
    s.accept(21, LOUD, now=0.0)
    assert not s.accept(19, LOUD, now=0.5)
    assert s.accept(21, LOUD, now=0.6)


def test_switches_to_other_device_after_current_goes_quiet():
    s = ActiveSource(hold_s=2.0)
    s.accept(21, LOUD, now=0.0)
    assert not s.accept(19, LOUD, now=1.0)
    assert s.accept(19, LOUD, now=3.0)
    assert not s.accept(21, LOUD, now=3.1)


def test_silence_from_current_device_is_still_forwarded():
    s = ActiveSource()
    s.accept(21, LOUD, now=0.0)
    assert s.accept(21, QUIET, now=0.1)
