import threading
from dataclasses import replace
from typing import Callable, Optional

import numpy as np

from audio_capture import to_mono_16k
from config import Config


class SpeechCapture:
    """Junta a fala de uma frase: termina numa pausa depois de falar, ou no limite de tempo."""

    def __init__(self, cfg: Config, max_s: float = 20.0, pause_s: float = 1.2):
        from segmenter import Segmenter

        self._seg = Segmenter(replace(cfg, silence_s=pause_s, max_segment_s=max_s, silence_rms=0.008))

    def feed(self, block: np.ndarray) -> Optional[np.ndarray]:
        out = self._seg.feed(block)
        return out[0] if out else None

    def flush(self) -> Optional[np.ndarray]:
        out = self._seg.flush()
        return out[0] if out else None


class MicRecorder:
    """Grava o microfone padrão do Windows até uma pausa na fala (ou até `stop()`)."""

    def __init__(self, cfg: Config, on_audio: Callable[[Optional[np.ndarray]], None]):
        self.cfg = cfg
        self.on_audio = on_audio
        self._capture = SpeechCapture(cfg)
        self._pa = None
        self._stream = None
        self._lock = threading.Lock()
        self._done = False

    def start(self) -> None:
        import pyaudiowpatch as pyaudio

        self._pa = pa = pyaudio.PyAudio()
        try:
            dev = pa.get_default_input_device_info()
        except Exception as e:
            pa.terminate()
            self._pa = None
            raise RuntimeError("Nenhum microfone encontrado") from e
        rate = int(dev["defaultSampleRate"])
        channels = max(1, int(dev["maxInputChannels"]))
        sr = self.cfg.sample_rate

        def callback(in_data, frame_count, time_info, status):
            block = to_mono_16k(np.frombuffer(in_data, dtype=np.float32), channels, rate, sr)
            audio = self._capture.feed(block)
            if audio is not None:
                threading.Thread(target=self._finish, args=(audio,), daemon=True).start()
            return (None, pyaudio.paContinue)

        self._stream = pa.open(format=pyaudio.paFloat32, channels=channels, rate=rate, input=True,
                               input_device_index=dev["index"], frames_per_buffer=rate // 10,
                               stream_callback=callback)

    def stop(self) -> None:
        self._finish(self._capture.flush())

    def _finish(self, audio: Optional[np.ndarray]) -> None:
        with self._lock:
            if self._done:
                return
            self._done = True
        self._close()
        self.on_audio(audio)

    def _close(self) -> None:
        if self._stream is not None:
            try:
                self._stream.stop_stream()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
        if self._pa is not None:
            self._pa.terminate()
            self._pa = None


class VoiceInput:
    """Liga/desliga a gravação; ao terminar, transcreve (em português) e entrega o texto."""

    def __init__(self, recorder_factory, transcribe: Callable[[np.ndarray], str],
                 on_state: Callable[[bool], None], on_text: Callable[[str], None],
                 on_error: Callable[[str], None]):
        self._factory = recorder_factory
        self._transcribe = transcribe
        self.on_state = on_state
        self.on_text = on_text
        self.on_error = on_error
        self.recording = False
        self._rec = None
        self._lock = threading.Lock()

    def toggle(self) -> None:
        if self.recording:
            self.stop()
        else:
            self.start()

    def start(self) -> None:
        try:
            self._rec = self._factory(self._on_audio)
            self._rec.start()
        except Exception as e:
            self._rec = None
            self.on_error(str(e) or type(e).__name__)
            return
        self.recording = True
        self.on_state(True)

    def stop(self) -> None:
        rec = self._rec
        if rec is not None:
            rec.stop()

    def _on_audio(self, audio) -> None:
        with self._lock:
            if not self.recording:
                return
            self.recording = False
            self._rec = None
        self.on_state(False)
        threading.Thread(target=self._work, args=(audio,), daemon=True).start()

    def _work(self, audio) -> None:
        if audio is None:
            self.on_error("não ouvi nada")
            return
        try:
            text = (self._transcribe(audio) or "").strip()
        except Exception as e:
            self.on_error(f"erro ao transcrever: {type(e).__name__}")
            return
        if not text:
            self.on_error("não entendi o que você falou")
            return
        self.on_text(text)
