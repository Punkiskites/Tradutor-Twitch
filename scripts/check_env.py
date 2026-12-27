import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from transcriber import _add_nvidia_dll_dirs

_add_nvidia_dll_dirs()
try:
    from faster_whisper import WhisperModel

    WhisperModel("tiny", device="cuda", compute_type="float16")
    print("CUDA OK")
except Exception as e:
    print("CUDA indisponível, usará CPU:", type(e).__name__, str(e)[:200])

try:
    import pyaudiowpatch as pa

    p = pa.PyAudio()
    dev = p.get_default_wasapi_loopback()
    print("Loopback:", dev["name"], int(dev["defaultSampleRate"]), "Hz,", dev["maxInputChannels"], "canais")
    p.terminate()
except Exception as e:
    print("Loopback indisponível:", type(e).__name__, e)
