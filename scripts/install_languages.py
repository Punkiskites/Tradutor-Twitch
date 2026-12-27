"""Baixa os pacotes de tradução dos idiomas de live (origem -> inglês). O inglês -> português já existe."""
import os
import sys

os.environ.setdefault("ARGOS_CHUNK_TYPE", "MINISBD")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from translator import ArgosTranslator

for code in sys.argv[1:] or ["es", "ru", "fr", "de", "ja"]:
    ArgosTranslator(code, "en")
    print("ok", code, flush=True)
