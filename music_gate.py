import os

import numpy as np

SPEECH_LABELS = ("Speech", "Conversation", "Narration, monologue", "Babbling",
                 "Child speech, kid speaking")
MUSIC_LABELS = ("Music", "Singing")

WIN, HOP, NFFT, N_MEL = 400, 160, 512, 64
PATCH_FRAMES, PATCH_HOP = 96, 48
MIN_SAMPLES = WIN + (PATCH_FRAMES - 1) * HOP


def _mel_matrix(sr: int) -> np.ndarray:
    def hz_to_mel(f):
        return 1127.0 * np.log(1.0 + f / 700.0)

    bins = np.arange(NFFT // 2 + 1) * sr / NFFT
    edges = np.linspace(hz_to_mel(125.0), hz_to_mel(7500.0), N_MEL + 2)
    mel_bins = hz_to_mel(bins)
    m = np.zeros((NFFT // 2 + 1, N_MEL), dtype=np.float32)
    for i in range(N_MEL):
        lo, mid, hi = edges[i], edges[i + 1], edges[i + 2]
        up = (mel_bins - lo) / (mid - lo)
        down = (hi - mel_bins) / (hi - mid)
        m[:, i] = np.maximum(0.0, np.minimum(up, down))
    m[0, :] = 0.0
    return m


def logmel_patches(audio: np.ndarray, sr: int = 16000) -> np.ndarray:
    audio = np.asarray(audio, dtype=np.float32)
    if len(audio) < MIN_SAMPLES:
        audio = np.pad(audio, (0, MIN_SAMPLES - len(audio)))
    n_frames = 1 + (len(audio) - WIN) // HOP
    window = np.hanning(WIN + 1)[:-1].astype(np.float32)
    idx = np.arange(WIN)[None, :] + HOP * np.arange(n_frames)[:, None]
    spec = np.abs(np.fft.rfft(audio[idx] * window, n=NFFT, axis=1)).astype(np.float32)
    mel = np.log(spec @ _mel_matrix(sr) + 0.001).astype(np.float32)
    starts = range(0, n_frames - PATCH_FRAMES + 1, PATCH_HOP)
    patches = [mel[s:s + PATCH_FRAMES] for s in starts]
    return np.stack(patches)[:, None, :, :].astype(np.float32)


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -50.0, 50.0)))


def is_music_scores(speech: float, music: float) -> bool:
    return music >= 0.5 and speech < 0.3


class MusicGate:
    """Diz se um trecho de áudio é música sem fala (usa YAMNet em ONNX, na CPU)."""

    def __init__(self, model_dir: str = "models/yamnet"):
        import onnxruntime as ort

        self._session = ort.InferenceSession(
            os.path.join(model_dir, "yamnet.onnx"), providers=["CPUExecutionProvider"])
        with open(os.path.join(model_dir, "labels.txt"), encoding="utf-8") as f:
            labels = [line.strip() for line in f if line.strip()]
        self._speech_idx = [labels.index(n) for n in SPEECH_LABELS]
        self._music_idx = [labels.index(n) for n in MUSIC_LABELS]
        self._input = self._session.get_inputs()[0].name

    def scores(self, audio: np.ndarray) -> tuple:
        patches = logmel_patches(audio)
        out = np.stack([self._session.run(None, {self._input: p[None]})[0][0] for p in patches])
        mean = sigmoid(out).mean(axis=0)  # a saída do modelo são logits
        return float(mean[self._speech_idx].max()), float(mean[self._music_idx].max())

    def is_music(self, audio: np.ndarray) -> bool:
        speech, music = self.scores(audio)
        return is_music_scores(speech, music)
