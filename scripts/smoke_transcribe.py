import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import load_config
from transcriber import Transcriber
from translator import ArgosTranslator

w = wave.open(sys.argv[1])
raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
if w.getnchannels() > 1:
    raw = raw.reshape(-1, w.getnchannels()).mean(axis=1)
idx = np.linspace(0, len(raw) - 1, int(len(raw) * 16000 / w.getframerate()))
audio = np.interp(idx, np.arange(len(raw)), raw).astype(np.float32)
t = Transcriber(load_config())
text = t.transcribe(audio)
print("device:", t.device)
print("EN:", text)
print("PT:", ArgosTranslator().translate(text))
