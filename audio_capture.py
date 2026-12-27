from typing import Callable

import numpy as np

from config import Config


def to_mono_16k(data: np.ndarray, channels: int, src_rate: int, dst_rate: int = 16000) -> np.ndarray:
    """Converte áudio intercalado em mono float32 na taxa de destino."""
    if len(data) == 0:
        return np.zeros(0, dtype=np.float32)
    mono = data.reshape(-1, channels).mean(axis=1) if channels > 1 else data
    if src_rate != dst_rate:
        n_out = int(round(len(mono) * dst_rate / src_rate))
        pos = np.linspace(0, len(mono) - 1, n_out)
        mono = np.interp(pos, np.arange(len(mono)), mono)
    return mono.astype(np.float32)


class ActiveSource:
    """Escolhe qual dispositivo de saída está tocando, para seguir o som onde ele realmente sai."""

    def __init__(self, hold_s: float = 2.0, floor: float = 0.0005):
        self.hold_s = hold_s
        self.floor = floor
        self._current = None
        self._last_sound = 0.0

    def accept(self, dev, block: np.ndarray, now: float) -> bool:
        has_sound = len(block) > 0 and float(np.abs(block).max()) > self.floor
        if dev == self._current:
            if has_sound:
                self._last_sound = now
            return True
        if has_sound and (self._current is None or now - self._last_sound >= self.hold_s):
            self._current = dev
            self._last_sound = now
            return True
        return False


class LoopbackCapture:
    """Captura o áudio que sai do PC (WASAPI loopback) em blocos de ~0,1 s.

    Escuta todas as saídas de áudio ao mesmo tempo e segue a que estiver tocando,
    porque o som pode sair por um dispositivo diferente do padrão do Windows."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.device_name = ""
        self._pa = None
        self._streams: list = []

    def start(self, on_block: Callable[[np.ndarray], None]) -> None:
        import time

        import pyaudiowpatch as pyaudio

        self._pa = pa = pyaudio.PyAudio()
        devices = list(pa.get_loopback_device_info_generator())
        if not devices:
            pa.terminate()
            self._pa = None
            raise RuntimeError("Nenhum dispositivo de áudio de saída encontrado")
        try:
            self.device_name = pa.get_default_wasapi_loopback()["name"]
        except Exception:
            self.device_name = devices[0]["name"]
        source = ActiveSource()

        def make_cb(index: int, channels: int, rate: int):
            def callback(in_data, frame_count, time_info, status):
                block = to_mono_16k(np.frombuffer(in_data, dtype=np.float32), channels, rate, self.cfg.sample_rate)
                if source.accept(index, block, time.monotonic()):
                    on_block(block)
                return (None, pyaudio.paContinue)
            return callback

        for dev in devices:
            rate = int(dev["defaultSampleRate"])
            channels = int(dev["maxInputChannels"])
            try:
                self._streams.append(pa.open(
                    format=pyaudio.paFloat32, channels=channels, rate=rate, input=True,
                    input_device_index=dev["index"], frames_per_buffer=rate // 10,
                    stream_callback=make_cb(dev["index"], channels, rate)))
            except Exception:
                continue
        if not self._streams:
            pa.terminate()
            self._pa = None
            raise RuntimeError("Não consegui escutar nenhuma saída de áudio")

    def stop(self) -> None:
        for s in self._streams:
            try:
                s.stop_stream()
                s.close()
            except Exception:
                pass
        self._streams = []
        if self._pa is not None:
            self._pa.terminate()
            self._pa = None
