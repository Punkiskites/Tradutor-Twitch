import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from audio_capture import LoopbackCapture
from config import load_config
from segmenter import Segmenter

cfg = load_config()
seg = Segmenter(cfg)
cap = LoopbackCapture(cfg)
rms, segs = [], []


def on_block(b):
    rms.append(float(np.sqrt(np.mean(b ** 2))) if len(b) else 0.0)
    segs.extend(seg.feed(b))


cap.start(on_block)
print("dispositivo:", cap.device_name)
time.sleep(float(sys.argv[1]))
cap.stop()
print("blocos:", len(rms), "RMS máx:", round(max(rms), 4), "RMS médio:", round(sum(rms) / len(rms), 4))
print("segmentos:", [round(len(s) / 16000, 1) for s in segs])
