import numpy as np

from music_gate import is_music_scores, logmel_patches


def test_two_seconds_gives_patches_of_96x64():
    audio = (0.1 * np.random.default_rng(0).standard_normal(32000)).astype(np.float32)
    out = logmel_patches(audio)
    assert out.ndim == 4 and out.shape[1:] == (1, 96, 64)
    assert out.shape[0] >= 1
    assert out.dtype == np.float32


def test_short_audio_is_padded_to_one_patch():
    out = logmel_patches(np.ones(4000, dtype=np.float32) * 0.1)
    assert out.shape == (1, 1, 96, 64)


def test_music_without_speech_is_music():
    assert is_music_scores(speech=0.1, music=0.9) is True


def test_speech_over_music_is_not_skipped():
    assert is_music_scores(speech=0.9, music=0.9) is False


def test_quiet_scores_are_not_music():
    assert is_music_scores(speech=0.0, music=0.1) is False


def test_sigmoid_is_stable_for_extreme_logits():
    import warnings

    from music_gate import sigmoid

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = sigmoid(np.array([-1e4, 0.0, 1e4], dtype=np.float32))
    assert out[0] < 1e-6 and abs(out[1] - 0.5) < 1e-6 and out[2] > 1 - 1e-6
