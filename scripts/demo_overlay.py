import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import load_config
from overlay import Overlay
from pipeline import Line

ov = Overlay(load_config(), on_close=lambda: print("fechou"))
frases = [("Okay chat, welcome back.", "Ok pessoal, bem-vindos de volta."),
          ("Today we try the boss with no damage.", "Hoje tentamos o chefe sem tomar dano."),
          ("Be careful, he is going to use the area attack!", "Cuidado, ele vai usar o ataque em área!")]
for i in range(8):
    en, pt = frases[i % 3]
    ov.root.after(600 * (i + 1), lambda en=en, pt=pt: ov.add_line(Line(en, pt, time.time())))
ov.root.after(5200, lambda: (ov.toggle_click_through(), print("click_through", ov.click_through)))
ov.root.after(5600, lambda: (ov.toggle_click_through(), print("click_through", ov.click_through)))
ov.root.after(6000, lambda: print("follow", ov.history.follow, "linhas", len(ov.history.items())))
ov.root.after(6500, ov.close)
ov.run()
