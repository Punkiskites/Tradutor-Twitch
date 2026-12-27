from collections import deque

import numpy as np

from config import Config

PREROLL_S = 0.2


class Segmenter:
    """Corta o áudio em trechos de fala usando pausas (RMS por bloco)."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self._preroll: deque = deque()
        self._preroll_len = 0
        self._reset()

    def _reset(self):
        self._buf: list = []
        self._buf_len = 0
        self._speech = 0
        self._silence = 0
        self._active = False

    def _close(self, keep_active=False) -> list:
        sr = self.cfg.sample_rate
        out = []
        if self._buf and self._speech >= self.cfg.min_segment_s * sr:
            out.append(np.concatenate(self._buf).astype(np.float32))
        self._reset()
        self._active = keep_active
        return out

    def feed(self, block: np.ndarray) -> list:
        sr = self.cfg.sample_rate
        n = len(block)
        if n == 0:
            return []
        rms = float(np.sqrt(np.mean(np.square(block))))
        loud = rms >= self.cfg.silence_rms
        out = []
        if loud:
            if not self._active:
                self._active = True
                for b in self._preroll:
                    self._buf.append(b)
                    self._buf_len += len(b)
                self._preroll.clear()
                self._preroll_len = 0
            self._buf.append(block)
            self._buf_len += n
            self._speech += n
            self._silence = 0
        elif self._active:
            self._buf.append(block)
            self._buf_len += n
            self._silence += n
            if self._silence >= self.cfg.silence_s * sr:
                out += self._close()
        else:
            self._preroll.append(block)
            self._preroll_len += n
            while self._preroll_len - len(self._preroll[0]) >= PREROLL_S * sr:
                self._preroll_len -= len(self._preroll.popleft())
        if self._active and self._buf_len >= self.cfg.max_segment_s * sr:
            out += self._close(keep_active=True)
        return out

    def flush(self) -> list:
        return self._close()
