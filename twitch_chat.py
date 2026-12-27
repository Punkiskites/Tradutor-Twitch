import json
import os
import socket
import ssl
import time
from dataclasses import dataclass, field

HOST, PORT = "irc.chat.twitch.tv", 6697


@dataclass
class TwitchSettings:
    username: str
    token: str = field(repr=False)
    channel: str


def load_settings(path: str = "chat_config.json") -> "TwitchSettings | None":
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        username = str(data.get("username", "")).strip()
        token = str(data.get("token", "")).strip()
        channel = str(data.get("channel", "")).strip().lstrip("#")
    except (OSError, ValueError):
        return None
    if not (username and token and channel):
        return None
    return TwitchSettings(username=username, token=token, channel=channel)


def build_irc_lines(settings: TwitchSettings, message: str) -> list:
    token = settings.token
    if not token.lower().startswith("oauth:"):
        token = "oauth:" + token
    channel = settings.channel.lower().lstrip("#")
    clean = " ".join(message.replace("\r", " ").replace("\n", " ").split())
    return [
        f"PASS {token}",
        f"NICK {settings.username.lower()}",
        f"JOIN #{channel}",
        f"PRIVMSG #{channel} :{clean}",
    ]


class TwitchChatSender:
    def __init__(self, settings: TwitchSettings):
        self.settings = settings

    def send(self, message: str) -> None:
        lines = build_irc_lines(self.settings, message)
        ctx = ssl.create_default_context()
        with socket.create_connection((HOST, PORT), timeout=10) as raw:
            with ctx.wrap_socket(raw, server_hostname=HOST) as sock:
                sock.settimeout(10)
                for line in lines[:3]:
                    sock.sendall((line + "\r\n").encode("utf-8"))
                self._wait_login(sock)
                sock.sendall((lines[3] + "\r\n").encode("utf-8"))
                self._check_after_send(sock)
                sock.sendall(b"QUIT\r\n")

    def _read_lines(self, sock, seconds: float):
        end = time.time() + seconds
        buf = ""
        sock.settimeout(0.5)
        while time.time() < end:
            try:
                data = sock.recv(4096)
            except socket.timeout:
                continue
            if not data:
                return
            buf += data.decode("utf-8", errors="replace")
            while "\r\n" in buf:
                line, buf = buf.split("\r\n", 1)
                if line.startswith("PING"):
                    sock.sendall(("PONG" + line[4:] + "\r\n").encode("utf-8"))
                yield line

    def _wait_login(self, sock) -> None:
        for line in self._read_lines(sock, 8):
            if " 001 " in line:
                return
            if "NOTICE" in line and "authentication failed" in line.lower():
                raise RuntimeError("Falha de login na Twitch: verifique o token")
        raise RuntimeError("Sem resposta de login da Twitch")

    def _check_after_send(self, sock) -> None:
        for line in self._read_lines(sock, 1.5):
            if "NOTICE" in line:
                text = line.split(":", 2)[-1]
                raise RuntimeError(f"Twitch recusou a mensagem: {text}")
