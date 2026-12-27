import threading
import time

from chat_feed import ChatFeed, ChatLine, should_translate
from twitch_reader import parse_privmsg


def test_parse_privmsg_basic():
    line = ":nick!nick@nick.tmi.twitch.tv PRIVMSG #chan :hello world"
    assert parse_privmsg(line) == ("nick", "hello world")


def test_parse_privmsg_keeps_colons_and_strips_action():
    assert parse_privmsg(":a!a@a.tmi.twitch.tv PRIVMSG #c :re: this: works") == ("a", "re: this: works")
    assert parse_privmsg(":a!a@a.tmi.twitch.tv PRIVMSG #c :\x01ACTION waves\x01") == ("a", "waves")


def test_parse_ignores_other_lines():
    assert parse_privmsg(":tmi.twitch.tv 001 justinfan1 :Welcome") is None
    assert parse_privmsg("PING :tmi.twitch.tv") is None


def test_should_translate_filters_noise():
    assert should_translate("that was an insane play") is True
    assert should_translate("!discord") is False
    assert should_translate("😂😂😂 :) ") is False
    assert should_translate("gg") is False
    assert should_translate("   ") is False


class Upper:
    def translate(self, text):
        return text.upper()


class Broken:
    def translate(self, text):
        raise RuntimeError("x")


def wait_for(cond, timeout=3.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.01)
    return False


def test_feed_translates_message():
    out = []
    feed = ChatFeed(Upper(), on_line=out.append)
    feed.start()
    feed.submit("bob", "this is great")
    assert wait_for(lambda: len(out) == 1)
    assert out[0] == ChatLine(user="bob", en="this is great", pt="THIS IS GREAT")
    feed.stop()


def test_feed_keeps_original_when_translation_fails():
    out = []
    feed = ChatFeed(Broken(), on_line=out.append)
    feed.start()
    feed.submit("bob", "this is great")
    assert wait_for(lambda: len(out) == 1)
    assert out[0].en == "this is great" and out[0].pt == ""
    feed.stop()


def test_busy_chat_drops_old_messages_but_keeps_latest():
    gate = threading.Event()

    class Slow:
        def translate(self, text):
            gate.wait(2)
            return text

    out = []
    feed = ChatFeed(Slow(), on_line=out.append, max_queue=5)
    feed.start()
    for i in range(40):
        feed.submit("u", f"message number {i}")
    gate.set()
    assert wait_for(lambda: any(l.en == "message number 39" for l in out))
    assert len(out) < 40
    feed.stop()
