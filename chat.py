from translator import Translator


class ChatComposer:
    """Traduz o que o usuário escreve em português para o inglês do chat."""

    def __init__(self, to_en: Translator, max_chars: int = 500):
        self.to_en = to_en
        self.max_chars = max_chars

    def prepare(self, text_pt: str) -> str:
        text = text_pt.strip()
        if not text:
            return ""
        english = self.to_en.translate(text).strip()
        if len(english) > self.max_chars:
            raise ValueError("Mensagem longa demais")
        return english
