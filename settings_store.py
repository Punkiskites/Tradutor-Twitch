import json
import re

from languages import LIVE_LANGUAGES

_GEOMETRY = re.compile(r"^\d+x\d+\+-?\d+\+-?\d+$")
_RANGES = {"opacity": (0.0, 1.0), "text_opacity": (0.3, 1.0), "zoom": (0.5, 2.0)}
_BOOLS = ("auto_hide_borders", "show_english", "text_strip")


def _clean(raw: dict) -> dict:
    out = {}
    for key, (lo, hi) in _RANGES.items():
        v = raw.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            out[key] = min(hi, max(lo, float(v)))
    for key in _BOOLS:
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    if raw.get("language") in LIVE_LANGUAGES:
        out["language"] = raw["language"]
    g = raw.get("geometry")
    if isinstance(g, str) and _GEOMETRY.match(g):
        out["geometry"] = g
    return out


def load_ui_settings(path: str = "settings.json") -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    return _clean(raw) if isinstance(raw, dict) else {}


def save_ui_settings(data: dict, path: str = "settings.json") -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(_clean(data), f, indent=2)
    except OSError:
        pass


def safe_geometry(geometry: str, screen_w: int, screen_h: int):
    """Garante que a posição salva continue visível (o monitor pode ter mudado)."""
    m = re.match(r"^(\d+)x(\d+)\+(-?\d+)\+(-?\d+)$", geometry or "")
    if not m:
        return None
    w, h, x, y = (int(v) for v in m.groups())
    w, h = max(320, min(w, screen_w)), max(140, min(h, screen_h))
    if not (-w + 100 <= x <= screen_w - 100) or not (0 <= y <= screen_h - 60):
        x, y = 100, 200
    return f"{w}x{h}+{x}+{y}"
