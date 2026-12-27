import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from audio_capture import LoopbackCapture
from config import load_config
from music_gate import MusicGate
from pipeline import Pipeline
from segmenter import Segmenter
from transcriber import Transcriber
from translator import ArgosTranslator

cfg = load_config()
t0 = time.time()
tr, tl, gate = Transcriber(cfg), ArgosTranslator(), MusicGate()
print("modelos carregados em", round(time.time() - t0, 1), "s; device", tr.device, flush=True)


class SpyGate:
    def is_music(self, a):
        s, m = gate.scores(a)
        r = gate.is_music(a)
        print(f"  gate: fala={s:.2f} música={m:.2f} pular={r}", flush=True)
        return r


p = Pipeline(LoopbackCapture(cfg), Segmenter(cfg), tr, tl,
             on_line=lambda l: print("  LINHA:", l.en, "->", l.pt, flush=True),
             on_status=lambda s: print("  status:", s, flush=True), music_gate=SpyGate())
p.start()
time.sleep(float(sys.argv[1]))
p.stop()
