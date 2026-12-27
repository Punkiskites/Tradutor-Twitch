from config import load_config


def test_defaults():
    cfg = load_config()
    assert cfg.sample_rate == 16000
    assert cfg.max_segment_s == 8.0
    assert cfg.hotkey_interact == "ctrl+alt+f10"
    assert cfg.hotkey_top == "ctrl+alt+f11"
    assert cfg.hotkey_borders == "ctrl+alt+f12"
    assert cfg.hotkey_type == "ctrl+alt+enter"
    assert cfg.hotkey_mic == "ctrl+alt+m"
    assert cfg.opacity == 0.72
