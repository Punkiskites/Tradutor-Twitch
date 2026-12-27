import random
import re
import socket
import ssl
import threading
import time
from typing import Callable

HOST, PORT = "irc.chat.twitch.tv", 6697
_PRIVMSG = re.compile(r"^(?:@\S+ )?:(\w+)!\S+ PRIVMSG #\S+ :(.*)$")
_CHANNEL = re.compile(r"^[A-Za-z0-9_]{1,25}$")


def parse_privmsg(line: str):
    m = _PRIVMSG.match(line)
    if not m:
        return None
    user, text = m.group(1), m.group(2)
    if text.startswith("\x01ACTION ") and text.endswith("\x01"):
        text = text[len("\x01ACTION "):-1]
    return user, text


def valid_channel(name: str) -> bool:
    return bool(_CHANNEL.match(name or ""))


class ChatReader:
    """Lê o chat de um canal de forma anônima (somente leitura, sem login)."""

    def __init__(self, channel: str, on_message: Callable[[str, str], None],
                 on_status: Callable[[str], None]):
        if not valid_channel(channel):
            raise ValueError("Nome de canal inválido")
        self.channel = channel.lower()
        self.on_message = on_message
        self.on_status = on_status
        self._stop = threading.Event()
        self._thread = None
        self._sock = None

    def start(self) -> None:
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        try:
            if self._sock:
                self._sock.close()
        except OSError:
            pass
        if self._thread:
            self._thread.join(timeout=1.5)

    def _loop(self) -> None:
        delay = 2
        while not self._stop.is_set():
            try:
                self._session()
                delay = 2
            except Exception:
                pass
            if self._stop.is_set():
                return
            self.on_status("chat desconectado, tentando de novo…")
            self._stop.wait(delay)
            delay = min(delay * 2, 30)

    def _session(self) -> None:
        ctx = ssl.create_default_context()
        with socket.create_connection((HOST, PORT), timeout=10) as raw:
            with ctx.wrap_socket(raw, server_hostname=HOST) as sock:
                self._sock = sock
                for line in ("PASS SCHMOOPIIE", f"NICK justinfan{random.randint(10000, 99999)}",
                             f"JOIN #{self.channel}"):
                    sock.sendall((line + "\r\n").encode("utf-8"))
                sock.settimeout(1.0)
                buf = ""
                joined = False
                last = time.time()
                while not self._stop.is_set():
                    try:
                        data = sock.recv(4096)
                    except socket.timeout:
                        if time.time() - last > 300:
                            return
                        continue
                    if not data:
                        return
                    last = time.time()
                    buf += data.decode("utf-8", errors="replace")
                    while "\r\n" in buf:
                        line, buf = buf.split("\r\n", 1)
                        if line.startswith("PING"):
                            sock.sendall(("PONG" + line[4:] + "\r\n").encode("utf-8"))
                            continue
                        if not joined and " 366 " in line:
                            joined = True
                            self.on_status(f"chat de {self.channel} conectado")
                        parsed = parse_privmsg(line)
                        if parsed:
                            self.on_message(*parsed)
