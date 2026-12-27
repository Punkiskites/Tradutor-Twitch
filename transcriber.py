import glob
import os
import re
import sys

import numpy as np

from app_env import whisper_source
from config import Config

HALLUCINATIONS = ("thanks for watching", "thank you for watching", "subscribe")


def is_plausible(text: str, avg_logprob: float, no_speech_prob: float) -> bool:
    if not re.search(r"\w", text or ""):
        return False
    if no_speech_prob >= 0.6 or avg_logprob <= -1.0:
        return False
    lowered = text.lower()
    if no_speech_prob > 0.3 and any(h in lowered for h in HALLUCINATIONS):
        return False
    return True


def _add_nvidia_dll_dirs() -> None:
    """Deixa o Windows achar as DLLs CUDA instaladas via pip (nvidia-*)."""
    for base in sys.path:
        for d in glob.glob(os.path.join(base, "nvidia", "*", "bin")):
            os.add_dll_directory(d)
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")


class Transcriber:
    def __init__(self, cfg: Config, language_state=None):
        import threading

        from faster_whisper import WhisperModel

        self.cfg = cfg
        self.language_state = language_state
        self._lock = threading.Lock()  # a live e o microfone usam o mesmo modelo
        _add_nvidia_dll_dirs()
        model = whisper_source(cfg.whisper_model)
        warmup = np.zeros(cfg.sample_rate, dtype=np.float32)
        try:
            self._model = WhisperModel(model, device="cuda", compute_type="float16")
            list(self._model.transcribe(warmup)[0])
            self.device = "cuda"
        except Exception:
            self._model = WhisperModel(model, device="cpu", compute_type="int8")
            self.device = "cpu"

    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        if language is None:
            language = self.language_state.code if self.language_state is not None else "en"
        with self._lock:
            segments, _info = self._model.transcribe(
                audio,
                language=language,
                vad_filter=True,
                condition_on_previous_text=False,
            )
            parts = [
                s.text.strip()
                for s in segments
                if is_plausible(s.text, s.avg_logprob, s.no_speech_prob)
            ]
        return " ".join(p for p in parts if p)
