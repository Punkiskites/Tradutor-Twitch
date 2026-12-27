import queue
import re
import threading
from dataclasses import dataclass
from typing import Callable

_LETTER = re.compile(r"[^\W\d_]")


@dataclass
class ChatLine:
    user: str
    en: str
    pt: str


def should_translate(text: str) -> bool:
    text = text.strip()
    if not text or text.startswith("!"):
        return False
    return len(_LETTER.findall(text)) >= 3


class ChatFeed:
    """Recebe mensagens do chat, traduz em segundo plano e entrega ChatLine."""

    def __init__(self, translator, on_line: Callable[[ChatLine], None], max_queue: int = 20):
        self.translator = translator
        self.on_line = on_line
        self._q: queue.Queue = queue.Queue(maxsize=max_queue)
        self._stop = threading.Event()
        self._thread = None

    def start(self) -> None:
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2.0)

    def submit(self, user: str, text: str) -> None:
        if not should_translate(text):
            return
        while True:
            try:
                self._q.put_nowait((user, text.strip()))
                return
            except queue.Full:
                try:
                    self._q.get_nowait()
                except queue.Empty:
                    pass

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                user, text = self._q.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                pt = self.translator.translate(text)
            except Exception:
                pt = ""
            self.on_line(ChatLine(user=user, en=text, pt=pt))
