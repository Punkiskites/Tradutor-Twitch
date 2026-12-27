import threading

import numpy as np

from config import Config
from mic import SpeechCapture, VoiceInput


def tone(seconds, amp=0.2, sr=16000):
    t = np.arange(int(seconds * sr)) / sr
    return (amp * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def silence(seconds, sr=16000):
    return np.zeros(int(seconds * sr), dtype=np.float32)


def blocks(audio, size=1600):
    return [audio[i:i + size] for i in range(0, len(audio), size)]


def test_capture_finishes_after_speech_followed_by_a_pause():
    cap = SpeechCapture(Config())
    done = None
    for b in blocks(np.concatenate([silence(0.3), tone(1.0), silence(1.5)])):
        done = cap.feed(b)
        if done is not None:
            break
    assert done is not None
    assert 1.0 <= len(done) / 16000 <= 2.8


def test_capture_ignores_leading_silence_and_never_finishes_on_silence_only():
    cap = SpeechCapture(Config())
    for b in blocks(silence(5.0)):
        assert cap.feed(b) is None
    assert cap.flush() is None


def test_capture_flush_returns_what_was_said_so_far():
    cap = SpeechCapture(Config())
    for b in blocks(tone(1.0)):
        cap.feed(b)
    out = cap.flush()
    assert out is not None and len(out) / 16000 >= 0.9


def test_capture_gives_up_after_the_time_limit():
    cap = SpeechCapture(Config(), max_s=3.0)
    out = None
    for b in blocks(tone(10.0)):
        out = cap.feed(b)
        if out is not None:
            break
    assert out is not None and len(out) / 16000 <= 3.5


class FakeRecorder:
    def __init__(self, on_audio):
        self.on_audio = on_audio
        self.started = False

    def start(self):
        self.started = True

    def stop(self):
        self.started = False
        self.on_audio(tone(1.0))


def make_voice(text="olá pessoal", fail=False):
    events, rec = [], {}

    def factory(on_audio):
        rec["r"] = FakeRecorder(on_audio)
        return rec["r"]

    def transcribe(audio):
        if fail:
            raise RuntimeError("boom")
        return text

    done = threading.Event()
    v = VoiceInput(factory, transcribe,
                   on_state=lambda s: events.append(("state", s)),
                   on_text=lambda t: (events.append(("text", t)), done.set()),
                   on_error=lambda m: (events.append(("error", m)), done.set()))
    return v, rec, events, done


def test_voice_toggle_starts_then_stops_and_delivers_the_text():
    v, rec, events, done = make_voice()
    v.toggle()
    assert rec["r"].started and v.recording
    v.toggle()
    assert done.wait(2)
    assert ("text", "olá pessoal") in events
    assert events[0] == ("state", True) and ("state", False) in events
    assert v.recording is False


def test_voice_reports_errors_and_resets_state():
    v, rec, events, done = make_voice(fail=True)
    v.toggle(); v.toggle()
    assert done.wait(2)
    assert any(e[0] == "error" for e in events)
    assert v.recording is False


def test_voice_ignores_empty_transcription():
    v, rec, events, done = make_voice(text="  ")
    v.toggle(); v.toggle()
    import time; time.sleep(0.3)
    assert not any(e[0] == "text" for e in events)
    assert any(e[0] == "error" for e in events)


def test_voice_start_failure_is_reported():
    events = []

    class Bad:
        def start(self): raise RuntimeError("sem microfone")
        def stop(self): pass

    v = VoiceInput(lambda cb: Bad(), lambda a: "x", on_state=lambda s: events.append(("state", s)),
                   on_text=lambda t: None, on_error=lambda m: events.append(("error", m)))
    v.toggle()
    assert v.recording is False
    assert any(e[0] == "error" and "sem microfone" in e[1] for e in events)
