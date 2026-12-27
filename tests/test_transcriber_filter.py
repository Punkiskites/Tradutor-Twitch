from transcriber import is_plausible


def ok(text="Okay, watch out for the next attack.", lp=-0.3, ns=0.1):
    return is_plausible(text, lp, ns)


def test_normal_english_sentence_passes():
    assert ok() is True


def test_high_no_speech_probability_is_rejected():
    assert ok(ns=0.9) is False


def test_low_confidence_is_rejected():
    assert ok(lp=-1.5) is False


def test_empty_or_punctuation_only_is_rejected():
    assert ok(text="") is False
    assert ok(text="  ... ?! ") is False


def test_known_hallucination_with_some_silence_is_rejected():
    assert ok(text="Thanks for watching!", ns=0.5) is False
