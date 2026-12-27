import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from chat import ChatComposer
from config import load_config
from overlay import Overlay


class Fake:
    def translate(self, t):
        return "Good night, everyone, I loved the stream!"


sent = []
ov = Overlay(load_config(), on_close=lambda: None, chat=ChatComposer(Fake()), sender=sent.append)
ov.entry.insert(0, "Boa noite, pessoal, adorei a live!")
ov.root.after(300, ov.submit_chat)
ov.root.after(1200, lambda: print("EN:", ov.english_lbl.cget("text")))
ov.root.after(1400, ov.copy_english)
ov.root.after(1600, lambda: print("clip:", ov.root.clipboard_get()))
ov.root.after(1800, ov.send_english)
ov.root.after(2600, lambda: print("enviado:", sent, "| campo vazio:", ov.entry.get() == ""))
ov.root.after(2900, ov.close)
ov.run()
