import ctypes
import threading
from ctypes import wintypes
from typing import Callable

MODS = {"alt": 0x1, "ctrl": 0x2, "shift": 0x4, "win": 0x8}
NAMED_KEYS = {"enter": 0x0D, "return": 0x0D, "space": 0x20, "esc": 0x1B, "escape": 0x1B}
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012


def parse_hotkey(text: str) -> tuple:
    parts = [p.strip().lower() for p in text.split("+") if p.strip()]
    if len(parts) < 2:
        raise ValueError("atalho precisa de ao menos um modificador e uma tecla")
    *mod_names, key = parts
    mods = 0
    for m in mod_names:
        if m not in MODS:
            raise ValueError(f"modificador desconhecido: {m}")
        mods |= MODS[m]
    if key in NAMED_KEYS:
        vk = NAMED_KEYS[key]
    elif len(key) == 1 and key.isalnum():
        vk = ord(key.upper())
    elif key.startswith("f") and key[1:].isdigit() and 1 <= int(key[1:]) <= 24:
        vk = 0x70 + int(key[1:]) - 1
    else:
        raise ValueError(f"tecla desconhecida: {key}")
    return mods, vk


class GlobalHotkey:
    """Atalho global do Windows (RegisterHotKey), sem hook de teclado nem admin."""

    def __init__(self, hotkey: str, callback: Callable[[], None]):
        self.mods, self.vk = parse_hotkey(hotkey)
        self.callback = callback
        self._thread = None
        self._tid = 0
        self._ready = threading.Event()
        self._ok = False

    def start(self) -> bool:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self._ready.wait(2.0)
        return self._ok

    def _run(self) -> None:
        user32 = ctypes.windll.user32
        self._tid = ctypes.windll.kernel32.GetCurrentThreadId()
        self._ok = bool(user32.RegisterHotKey(None, 1, self.mods | MOD_NOREPEAT, self.vk))
        self._ready.set()
        if not self._ok:
            return
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                self.callback()
        user32.UnregisterHotKey(None, 1)

    def stop(self) -> None:
        if self._tid:
            ctypes.windll.user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
        if self._thread:
            self._thread.join(timeout=1.0)
