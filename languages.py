import logging
import threading

LIVE_LANGUAGES = {
    "en": "Inglês",
    "es": "Espanhol",
    "ru": "Russo",
    "fr": "Francês",
    "de": "Alemão",
    "ja": "Japonês",
}


class LanguageState:
    """Idioma falado na live (compartilhado entre a transcrição e os tradutores)."""

    def __init__(self, code: str = "en"):
        self._code = "en"
        self.set(code)

    @property
    def code(self) -> str:
        return self._code

    def set(self, code: str) -> None:
        if code not in LIVE_LANGUAGES:
            raise ValueError(f"idioma não suportado: {code}")
        self._code = code


def warm_up(translator) -> bool:
    """Carrega o tradutor antes da primeira legenda (a primeira tradução leva vários segundos)."""
    try:
        translator.translate("Hello.")
        return True
    except Exception:
        logging.getLogger("tradutor").exception("aquecimento do tradutor falhou")
        return False


class SwitchableTranslator:
    """Traduz do idioma atual da live para `dst`, criando cada par só na primeira vez que é usado."""

    def __init__(self, state: LanguageState, dst: str = "pb", factory=None):
        self.state = state
        self.dst = dst
        self._factory = factory
        self._cache: dict = {}
        self._lock = threading.Lock()

    def _make(self, src: str):
        if self._factory is not None:
            return self._factory(src, self.dst)
        from translator import ArgosTranslator
        return ArgosTranslator(src, self.dst)

    def translate(self, text: str) -> str:
        src = self.state.code
        with self._lock:
            if src not in self._cache:
                self._cache[src] = self._make(src)
            tr = self._cache[src]
        return tr.translate(text)
