from dataclasses import dataclass


@dataclass
class Config:
    sample_rate: int = 16000
    max_segment_s: float = 8.0
    min_segment_s: float = 0.4
    silence_s: float = 0.6
    silence_rms: float = 0.01
    whisper_model: str = "small"
    show_english: bool = True
    opacity: float = 0.72
    text_opacity: float = 1.0
    hotkey_interact: str = "ctrl+alt+f10"
    hotkey_top: str = "ctrl+alt+f11"
    hotkey_borders: str = "ctrl+alt+f12"
    hotkey_type: str = "ctrl+alt+enter"
    hotkey_mic: str = "ctrl+alt+m"
    zoom: float = 1.0
    auto_hide_borders: bool = False
    history_max: int = 200


def load_config() -> Config:
    return Config()
