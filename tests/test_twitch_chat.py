import json

import pytest

from twitch_chat import TwitchSettings, build_irc_lines, load_settings


def write(tmp_path, data):
    p = tmp_path / "chat_config.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return str(p)


def test_missing_file_returns_none(tmp_path):
    assert load_settings(str(tmp_path / "nao_existe.json")) is None


def test_missing_field_returns_none(tmp_path):
    assert load_settings(write(tmp_path, {"username": "a", "token": "", "channel": "c"})) is None


def test_complete_file_loads(tmp_path):
    s = load_settings(write(tmp_path, {"username": "Fulano", "token": "abc", "channel": "Streamer"}))
    assert (s.username, s.token, s.channel) == ("Fulano", "abc", "Streamer")


def test_irc_lines_are_lowercase_and_well_formed():
    s = TwitchSettings(username="Fulano", token="abc", channel="Streamer")
    assert build_irc_lines(s, "hello") == [
        "PASS oauth:abc", "NICK fulano", "JOIN #streamer", "PRIVMSG #streamer :hello"]


def test_token_prefix_is_not_duplicated():
    s = TwitchSettings(username="c", token="oauth:abc", channel="s")
    assert build_irc_lines(s, "hi")[0] == "PASS oauth:abc"


def test_newlines_in_message_cannot_inject_commands():
    s = TwitchSettings(username="c", token="abc", channel="s")
    lines = build_irc_lines(s, "hi\r\nPART #s\nQUIT")
    assert len(lines) == 4
    assert all("\n" not in l and "\r" not in l for l in lines)
    assert lines[-1].startswith("PRIVMSG #s :hi")


def test_repr_never_contains_token():
    s = TwitchSettings(username="c", token="SEGREDO123", channel="s")
    assert "SEGREDO123" not in repr(s)
    assert "SEGREDO123" not in str(s)
