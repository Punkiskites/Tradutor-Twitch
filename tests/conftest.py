import pytest

from chat import ChatComposer
from config import Config
from overlay import Overlay


class _Fake:
    def translate(self, text):
        return "Good night!"


class FakeVoice:
    def __init__(self):
        self.toggles = 0

    def toggle(self):
        self.toggles += 1


class _UpperPb:
    def translate(self, text):
        return text.upper()


@pytest.fixture(scope="session")
def shared():
    """Uma única janela Tk para todos os testes de interface (várias seguidas fazem o Tk falhar)."""
    ov = Overlay(Config(hotkey_interact="ctrl+alt+f13", hotkey_top="ctrl+alt+f14", hotkey_borders="ctrl+alt+f15", hotkey_type="ctrl+alt+f19", hotkey_mic="ctrl+alt+f21"),
                 on_close=lambda: None, chat=ChatComposer(_Fake()), feed_translator=_UpperPb(), voice=FakeVoice())
    ov.root.update()
    yield ov
    ov.close()
