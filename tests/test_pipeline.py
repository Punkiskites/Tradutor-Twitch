import threading
import time

import numpy as np

from pipeline import Line, Pipeline


class FakeCapture:
    def start(self, on_block):
        self.on_block = on_block

    def stop(self):
        pass


class OneToOneSegmenter:
    def feed(self, block):
        return [block]

    def flush(self):
        return []


class FakeTranscriber:
    def __init__(self, text="hello there", delay=0.0):
        self.text, self.delay = text, delay

    def transcribe(self, audio):
        time.sleep(self.delay)
        return self.text


class UpperTranslator:
    def translate(self, text):
        return text.upper()


class BrokenTranslator:
    def translate(self, text):
        raise RuntimeError("boom")


def make(transcriber, translator, lines, statuses):
    return Pipeline(FakeCapture(), OneToOneSegmenter(), transcriber, translator,
                    on_line=lines.append, on_status=statuses.append)


def wait_for(cond, timeout=3.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.01)
    return False


BLOCK = np.ones(1600, dtype=np.float32)


def test_segment_becomes_line():
    lines, statuses = [], []
    p = make(FakeTranscriber("hello there"), UpperTranslator(), lines, statuses)
    p.start()
    p.capture.on_block(BLOCK)
    assert wait_for(lambda: len(lines) == 1)
    assert isinstance(lines[0], Line)
    assert (lines[0].en, lines[0].pt) == ("hello there", "HELLO THERE")
    p.stop()


def test_empty_transcription_emits_nothing():
    lines, statuses = [], []
    p = make(FakeTranscriber(""), UpperTranslator(), lines, statuses)
    p.start()
    p.capture.on_block(BLOCK)
    time.sleep(0.4)
    p.stop()
    assert lines == []


def test_translator_error_still_emits_english():
    lines, statuses = [], []
    p = make(FakeTranscriber("hello there"), BrokenTranslator(), lines, statuses)
    p.start()
    p.capture.on_block(BLOCK)
    assert wait_for(lambda: len(lines) == 1)
    assert lines[0].en == "hello there"
    assert "[falha na tradução]" in lines[0].pt
    assert statuses
    p.stop()


def test_stop_is_clean_with_full_queue():
    lines, statuses = [], []
    p = make(FakeTranscriber("x", delay=0.3), UpperTranslator(), lines, statuses)
    p.start()
    for _ in range(20):
        p.capture.on_block(BLOCK)
    t0 = time.time()
    p.stop()
    assert time.time() - t0 < 2.0
    assert threading.active_count() <= 2 or wait_for(lambda: threading.active_count() <= 2, 1.0)


class FakeGate:
    def __init__(self, music):
        self.music = music

    def is_music(self, audio):
        return self.music


def test_music_segment_is_skipped_and_reported():
    lines, statuses = [], []
    tr = FakeTranscriber("la la la")
    p = Pipeline(FakeCapture(), OneToOneSegmenter(), tr, UpperTranslator(),
                 on_line=lines.append, on_status=statuses.append, music_gate=FakeGate(True))
    p.start()
    p.capture.on_block(BLOCK)
    assert wait_for(lambda: "♪ música — não traduzindo" in statuses)
    p.stop()
    assert lines == []


def test_speech_after_music_clears_status():
    lines, statuses = [], []
    gate = FakeGate(True)
    p = Pipeline(FakeCapture(), OneToOneSegmenter(), FakeTranscriber("hello"), UpperTranslator(),
                 on_line=lines.append, on_status=statuses.append, music_gate=gate)
    p.start()
    p.capture.on_block(BLOCK)
    assert wait_for(lambda: "♪ música — não traduzindo" in statuses)
    gate.music = False
    p.capture.on_block(BLOCK)
    assert wait_for(lambda: len(lines) == 1)
    assert statuses[-1] == ""
    p.stop()


class BrokenTranscriber:
    def transcribe(self, audio):
        raise ValueError("falhou de propósito")


def test_transcription_error_is_logged_with_traceback(caplog):
    import logging
    statuses = []
    p = Pipeline(FakeCapture(), OneToOneSegmenter(), BrokenTranscriber(), UpperTranslator(),
                 on_line=lambda l: None, on_status=statuses.append)
    p.start()
    try:
        with caplog.at_level(logging.ERROR, logger="tradutor"):
            p.capture.on_block(np.ones(1600, dtype=np.float32))
            deadline = time.time() + 3
            while time.time() < deadline and not caplog.records:
                time.sleep(0.05)
    finally:
        p.stop()
    assert any("transcri" in r.getMessage().lower() and r.exc_info for r in caplog.records)
