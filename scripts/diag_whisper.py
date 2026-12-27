import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from audio_capture import LoopbackCapture
from config import load_config
from segmenter import Segmenter
from transcriber import Transcriber

cfg = load_config()
tr = Transcriber(cfg)
seg, segs = Segmenter(cfg), []
cap = LoopbackCapture(cfg)
cap.start(lambda b: segs.extend(seg.feed(b)))
time.sleep(float(sys.argv[1]))
cap.stop()
segs.extend(seg.flush())
for s in segs:
    print("segmento", round(len(s) / 16000, 1), "s, pico", round(float(np.abs(s).max()), 3))
    parts, info = tr._model.transcribe(s, language=None, vad_filter=True, condition_on_previous_text=False)
    print("  idioma", info.language, round(info.language_probability, 2))
    for p in parts:
        print("  ", repr(p.text), "logprob", round(p.avg_logprob, 2), "no_speech", round(p.no_speech_prob, 2))
