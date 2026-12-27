"""`TradutorTwitch.exe --autoteste resultado.txt`: confere se os modelos carregam neste computador."""
import traceback

import numpy as np


def run(out_path: str) -> int:
    lines = []
    try:
        from audio_capture import LoopbackCapture
        from config import load_config
        from music_gate import MusicGate
        from transcriber import Transcriber
        from translator import ArgosTranslator

        cfg = load_config()
        tr = Transcriber(cfg)
        tr.transcribe(np.zeros(cfg.sample_rate * 2, dtype=np.float32))
        lines.append(f"transcrição: ok ({tr.device})")
        lines.append(f"tradução: {ArgosTranslator('en', 'pb').translate('Hello everyone, welcome to the stream.')}")
        MusicGate().is_music(np.zeros(cfg.sample_rate * 2, dtype=np.float32))
        lines.append("música: ok")
        cap = LoopbackCapture(cfg)
        cap.start(lambda b: None)
        cap.stop()
        lines.append("áudio: ok")
        lines.append("OK")
        code = 0
    except Exception:
        lines.append(traceback.format_exc())
        code = 1
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return code
