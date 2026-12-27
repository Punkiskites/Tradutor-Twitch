import pytest

from chat import ChatComposer


class Fake:
    def __init__(self, fn):
        self.fn = fn

    def translate(self, text):
        return self.fn(text)


def test_empty_input_returns_empty():
    c = ChatComposer(Fake(lambda t: "x"))
    assert c.prepare("") == ""
    assert c.prepare("   \n ") == ""


def test_returns_translation():
    c = ChatComposer(Fake(lambda t: "Good night, everyone!"))
    assert c.prepare("Boa noite, pessoal!") == "Good night, everyone!"


def test_translation_over_limit_raises():
    c = ChatComposer(Fake(lambda t: "a" * 501), max_chars=500)
    with pytest.raises(ValueError, match="Mensagem longa demais"):
        c.prepare("oi")


def test_translator_error_propagates():
    def boom(t):
        raise RuntimeError("falhou")

    with pytest.raises(RuntimeError):
        ChatComposer(Fake(boom)).prepare("oi")
