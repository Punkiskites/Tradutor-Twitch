import os

os.environ.setdefault("ARGOS_CHUNK_TYPE", "MINISBD")  # evita o stanza (modelo antigo quebra no torch novo)

from typing import Protocol


class Translator(Protocol):
    def translate(self, text: str) -> str: ...


class ArgosTranslator:
    def __init__(self, src: str = "en", dst: str = "pb"):
        import argostranslate.package as package
        import argostranslate.translate as translate

        self.src, self.dst = src, dst
        if not self._installed(translate, src, dst):
            package.update_package_index()
            pkg = next(
                p for p in package.get_available_packages()
                if p.from_code == src and p.to_code == dst
            )
            package.install_from_path(pkg.download())
        self._translate = translate.translate

    @staticmethod
    def _installed(translate, src: str, dst: str) -> bool:
        for lang in translate.get_installed_languages():
            if lang.code == src:
                return any(t.to_lang.code == dst for t in lang.translations_from)
        return False

    def translate(self, text: str) -> str:
        if not text.strip():
            return ""
        return self._translate(text, self.src, self.dst)
