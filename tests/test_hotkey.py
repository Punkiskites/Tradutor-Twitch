import subprocess
import threading

import pytest

from hotkey import GlobalHotkey, parse_hotkey


def test_parse_ctrl_alt_t():
    mods, vk = parse_hotkey("ctrl+alt+t")
    assert mods == 0x2 | 0x1
    assert vk == ord("T")


def test_parse_is_case_and_space_insensitive():
    assert parse_hotkey(" Ctrl + SHIFT + F9 ") == (0x2 | 0x4, 0x78)


def test_parse_enter_and_escape():
    assert parse_hotkey("ctrl+alt+enter") == (0x3, 0x0D)
    assert parse_hotkey("ctrl+alt+space") == (0x3, 0x20)


def test_parse_rejects_unknown_key_and_missing_modifier():
    with pytest.raises(ValueError):
        parse_hotkey("ctrl+alt+banana")
    with pytest.raises(ValueError):
        parse_hotkey("t")


@pytest.mark.slow
def test_real_key_press_fires_callback():
    fired = threading.Event()
    hk = GlobalHotkey("ctrl+alt+f12", fired.set)
    assert hk.start() is True
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Add-Type -AssemblyName System.Windows.Forms; "
                        "[System.Windows.Forms.SendKeys]::SendWait('^%{F12}')"])
        assert fired.wait(3.0)
    finally:
        hk.stop()
