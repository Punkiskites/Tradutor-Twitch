import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from chat_feed import ChatFeed
from translator import ArgosTranslator
from twitch_reader import ChatReader

got, shown = [], []
feed = ChatFeed(ArgosTranslator("en", "pb"), on_line=lambda l: shown.append(l))
reader = ChatReader(sys.argv[1], on_message=lambda u, t: (got.append(1), feed.submit(u, t)),
                    on_status=lambda s: print("status:", s, flush=True))
feed.start()
reader.start()
time.sleep(float(sys.argv[2]))
reader.stop()
feed.stop()
print("mensagens recebidas:", len(got), "| traduzidas:", len(shown))
for l in shown[:3]:
    print(" -", l.en[:70], "=>", l.pt[:70])
