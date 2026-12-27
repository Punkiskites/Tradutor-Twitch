import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import load_config
from overlay import Overlay

import time
T0 = time.time()
ov = Overlay(load_config(), on_close=lambda: None)
_orig = ov.toggle_click_through
ov.toggle_click_through = lambda: (print('toggle em', round(time.time() - T0, 1), 's'), _orig())
import subprocess
send = lambda: subprocess.Popen(["powershell", "-NoProfile", "-Command", "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.SendKeys]::SendWait('^%t')"])
ov.root.after(500, lambda: print("status:", repr(ov.status_lbl.cget("text"))))
ov.root.after(700, send)
ov.root.after(4000, lambda: print("após 1º atalho: click_through =", ov.click_through))
ov.root.after(6000, send)
ov.root.after(12000, lambda: print("após 2º atalho: click_through =", ov.click_through))
ov.root.after(12500, ov.close)
ov.run()
