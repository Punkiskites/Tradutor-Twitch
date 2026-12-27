import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from chat import ChatComposer
from chat_feed import ChatLine
from config import Config
from overlay import Overlay
from pipeline import Line


class Fake:
    def translate(self, t):
        return t


ov = Overlay(Config(hotkey_interact="ctrl+alt+f20", hotkey_top="ctrl+alt+f21", hotkey_borders="ctrl+alt+f22", opacity=0.45, text_opacity=1.0), on_close=lambda: None, chat=ChatComposer(Fake()),
             feed_translator=Fake(), default_channel="fuzzow")
ov.root.geometry("+40+60")
for _t, _p in [("Okay chat, welcome back.", "Ok pessoal, bem-vindos de volta."), ("Today we try the boss.", "Hoje tentamos o chefe.")]:
    ov.add_line(Line(_t, _p, time.time()))
ov.add_line(Line("Be careful now!", "Cuidado agora!", time.time()))
ov.toggle_side()
for u, e, p in [("ana", "that was insane", "isso foi insano"), ("leo", "no way he did that", "não acredito que ele fez isso"),
                ("mia", "let's gooo", "vamos lá")]:
    ov.add_chat_line(ChatLine(u, e, p))
ov.root.after(4000, ov.close)
ov.run()
