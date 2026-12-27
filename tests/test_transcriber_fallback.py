import sys
import types

import numpy as np

from config import Config


def test_falls_back_to_cpu_when_cuda_fails(monkeypatch):
    calls = []

    class FakeModel:
        def __init__(self, name, device, compute_type):
            calls.append((device, compute_type))
            if device == "cuda":
                raise RuntimeError("cublas64_12.dll not found")

        def transcribe(self, audio, **kw):
            return iter(()), types.SimpleNamespace(language="en")

    monkeypatch.setitem(sys.modules, "faster_whisper", types.SimpleNamespace(WhisperModel=FakeModel))
    from transcriber import Transcriber

    t = Transcriber(Config())
    assert t.device == "cpu"
    assert calls == [("cuda", "float16"), ("cpu", "int8")]
    assert t.transcribe(np.zeros(16000, dtype=np.float32)) == ""
