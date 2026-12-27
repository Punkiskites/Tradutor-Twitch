import pytest

from translator import ArgosTranslator


@pytest.mark.slow
def test_translates_english_to_portuguese():
    tr = ArgosTranslator()
    assert "bom dia" in tr.translate("Good morning, everyone").lower()


@pytest.mark.slow
def test_empty_text_returns_empty():
    assert ArgosTranslator().translate("") == ""


@pytest.mark.slow
def test_portuguese_to_english_pair():
    tr = ArgosTranslator("pt", "en")
    assert "good" in tr.translate("Boa noite, pessoal").lower() or "evening" in tr.translate("Boa noite, pessoal").lower()


@pytest.mark.slow
def test_default_translation_is_brazilian_portuguese():
    out = ArgosTranslator().translate("What do you think?").lower()
    assert "você" in out and "achas" not in out


@pytest.mark.slow
def test_chat_direction_uses_brazilian_source():
    out = ArgosTranslator("pb", "en").translate("Cuidado, ele vai usar o ataque em área!").lower()
    assert "careful" in out or "caution" in out or "watch out" in out
