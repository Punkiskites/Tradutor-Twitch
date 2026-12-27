import logging
import queue
import threading
import time
from dataclasses import dataclass
from typing import Callable

log = logging.getLogger("tradutor")


@dataclass
class Line:
    en: str
    pt: str
    ts: float


class Pipeline:
    """captura → segmentador → transcrição → tradução → on_line."""

    def __init__(self, capture, segmenter, transcriber, translator,
                 on_line: Callable[[Line], None], on_status: Callable[[str], None],
                 music_gate=None):
        self.capture = capture
        self.segmenter = segmenter
        self.transcriber = transcriber
        self.translator = translator
        self.on_line = on_line
        self.on_status = on_status
        self.music_gate = music_gate
        self._in_music = False
        self._blocks: queue.Queue = queue.Queue(maxsize=300)
        self._segments: queue.Queue = queue.Queue(maxsize=4)
        self._stop = threading.Event()
        self._threads: list = []
        self.n_blocks = 0
        self.n_segments = 0

    def start(self) -> None:
        self._stop.clear()
        self._threads = [
            threading.Thread(target=self._segment_loop, daemon=True),
            threading.Thread(target=self._transcribe_loop, daemon=True),
            threading.Thread(target=self._heartbeat_loop, daemon=True),
        ]
        for t in self._threads:
            t.start()
        self.capture.start(self._on_block)

    def stop(self) -> None:
        self._stop.set()
        self.capture.stop()
        for t in self._threads:
            t.join(timeout=1.5)

    def _on_block(self, block) -> None:
        self.n_blocks += 1
        self._put_drop_oldest(self._blocks, block)

    @staticmethod
    def _put_drop_oldest(q: queue.Queue, item) -> bool:
        dropped = False
        while True:
            try:
                q.put_nowait(item)
                return dropped
            except queue.Full:
                try:
                    q.get_nowait()
                    dropped = True
                except queue.Empty:
                    pass

    def _heartbeat_loop(self) -> None:
        last = (-1, -1)
        while not self._stop.wait(10):
            cur = (self.n_blocks, self.n_segments)
            log.info("batimento: blocos=%d (+%d) trechos=%d (+%d) threads=%s", cur[0], cur[0] - max(last[0], 0),
                     cur[1], cur[1] - max(last[1], 0), [t.is_alive() for t in self._threads])
            last = cur

    def _segment_loop(self) -> None:
        while not self._stop.is_set():
            try:
                block = self._blocks.get(timeout=0.1)
            except queue.Empty:
                continue
            for seg in self.segmenter.feed(block):
                self.n_segments += 1
                if self._put_drop_oldest(self._segments, seg):
                    self.on_status("atrasado, pulando trecho")

    def _transcribe_loop(self) -> None:
        while not self._stop.is_set():
            try:
                seg = self._segments.get(timeout=0.1)
            except queue.Empty:
                continue
            log.info("trecho de %.1fs", len(seg) / 16000)
            if self.music_gate is not None:
                try:
                    is_music = self.music_gate.is_music(seg)
                except Exception:
                    is_music = False
                if is_music:
                    if not self._in_music:
                        self._in_music = True
                    self.on_status("♪ música — não traduzindo")
                    continue
                if self._in_music:
                    self._in_music = False
                    self.on_status("")
            try:
                en = self.transcriber.transcribe(seg)
            except Exception as e:
                log.exception("erro na transcrição")
                self.on_status(f"erro na transcrição: {type(e).__name__}")
                continue
            log.info("transcrição: %r", en)
            if not en.strip():
                continue
            try:
                pt = self.translator.translate(en)
            except Exception as e:
                log.exception("erro na tradução")
                self.on_status(f"erro na tradução: {type(e).__name__}")
                pt = "[falha na tradução]"
            self.on_line(Line(en=en, pt=pt, ts=time.time()))
