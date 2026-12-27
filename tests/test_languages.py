import numpy as np
import pytest

from languages import LIVE_LANGUAGES, LanguageState, SwitchableTranslator
from transcriber import Transcriber


def test_supported_languages_are_the_expected_six():
    assert list(LIVE_LANGUAGES) == ["en", "es", "ru", "fr", "de", "ja"]
    assert LIVE_LANGUAGES["ja"] == "Japonês"


def test_language_state_validates_and_defaults_to_english():
    st = LanguageState()
    assert st.code == "en"
    st.set("es")
    assert st.code == "es"
    with pytest.raises(ValueError):
        st.set("xx")
    assert st.code == "es"


def test_switchable_translator_follows_the_language_and_caches_per_pair():
    made = []

    class Fake:
        def __init__(self, src, dst):
            made.append((src, dst)); self.src = src

        def translate(self, text):
            return f"{self.src}:{text}"

    st = LanguageState()
    tr = SwitchableTranslator(st, dst="pb", factory=Fake)
    assert tr.translate("a") == "en:a"
    st.set("ru")
    assert tr.translate("b") == "ru:b"
    st.set("en")
    assert tr.translate("c") == "en:c"
    assert made == [("en", "pb"), ("ru", "pb")]


def test_transcriber_uses_the_explicit_language_then_the_state_then_english():
    seen = []

    class FakeModel:
        def transcribe(self, audio, **kw):
            seen.append(kw["language"])
            return [], None

    tr = object.__new__(Transcriber)
    tr._model = FakeModel()
    tr.language_state = None
    import threading
    tr._lock = threading.Lock()
    audio = np.zeros(16000, dtype=np.float32)
    tr.transcribe(audio)
    tr.language_state = LanguageState("fr")
    tr.transcribe(audio)
    tr.transcribe(audio, language="pt")
    assert seen == ["en", "fr", "pt"]


def test_warm_up_translates_once_and_never_raises():
    from languages import warm_up

    calls = []

    class Fake:
        def translate(self, text):
            calls.append(text)
            raise RuntimeError("sem pacote")

    assert warm_up(Fake()) is False
    assert len(calls) == 1 and calls[0].strip()
