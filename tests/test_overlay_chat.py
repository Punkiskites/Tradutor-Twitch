import pytest

from chat import ChatComposer
from chat_feed import ChatLine
from config import Config
from overlay import Overlay


class Fake:
    def translate(self, text):
        return "Good night!"


class UpperPb:
    def translate(self, text):
        return text.upper()


def pump(ov, ms=400):
    ov.root.after(ms, ov.root.quit)
    ov.root.mainloop()


def test_copy_clears_typed_message_and_keeps_clipboard(shared):
    shared.entry.insert(0, "Boa noite!")
    shared.submit_chat()
    pump(shared)
    assert shared._english == "Good night!"
    shared.copy_english()
    assert shared.root.clipboard_get() == "Good night!"
    assert shared.entry.get() == ""
    assert shared._english == ""


def test_side_panel_shows_translated_chat_line(shared):
    assert shared.side_visible is False
    shared.toggle_side()
    assert shared.side_visible is True
    shared.add_chat_line(ChatLine(user="bob", en="nice play", pt="bela jogada"))
    pump(shared)
    shown = shared.side_text.get("1.0", "end")
    assert "bob" in shown and "bela jogada" in shown and "nice play" in shown
    shared.toggle_side()
    assert shared.side_visible is False


def test_invalid_channel_is_rejected_without_connecting(shared):
    shared.channel_entry.delete(0, "end")
    shared.channel_entry.insert(0, "canal inválido!")
    shared.connect_chat()
    pump(shared)
    assert shared._reader is None
    assert "inválido" in shared.status_lbl.cget("text")


def test_opening_side_panel_before_window_is_shown_keeps_width():
    """Roda em outro processo: uma segunda janela Tk no mesmo processo falha de forma intermitente."""
    import subprocess
    import sys

    code = (
        "from config import Config\n"
        "from overlay import Overlay\n"
        "ov = Overlay(Config(hotkey_interact='ctrl+alt+f16', hotkey_top='ctrl+alt+f17', hotkey_borders='ctrl+alt+f18', hotkey_type='ctrl+alt+f20', hotkey_mic='ctrl+alt+f22'), on_close=lambda: None, feed_translator=object())\n"
        "ov.toggle_side()\n"
        "ov.root.update()\n"
        "print('LARGURA', ov.root.winfo_width(), Overlay.SIDE_W)\n"
        "ov.close()\n"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr[-300:]
    _, width, side = out.stdout.split()[-3:]
    assert int(width) >= 680 + int(side) - 5
