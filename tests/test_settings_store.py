import json

from settings_store import load_ui_settings, save_ui_settings


def test_missing_file_gives_empty_dict(tmp_path):
    assert load_ui_settings(str(tmp_path / "nada.json")) == {}


def test_roundtrip(tmp_path):
    p = str(tmp_path / "s.json")
    data = {"opacity": 0.4, "text_opacity": 0.9, "zoom": 1.2, "auto_hide_borders": True,
            "show_english": False, "text_strip": True, "language": "es", "geometry": "680x260+10+20"}
    save_ui_settings(data, p)
    assert load_ui_settings(p) == data


def test_corrupted_file_is_ignored(tmp_path):
    p = tmp_path / "s.json"
    p.write_text("{isso nao e json", encoding="utf-8")
    assert load_ui_settings(str(p)) == {}


def test_invalid_values_are_clamped_or_dropped(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"opacity": 5, "text_opacity": 0.0, "zoom": "grande",
                             "geometry": "rm -rf", "auto_hide_borders": "sim", "extra": 1}), encoding="utf-8")
    out = load_ui_settings(str(p))
    assert out == {"opacity": 1.0, "text_opacity": 0.3}


def test_safe_geometry_keeps_visible_positions_and_fixes_offscreen_ones():
    from settings_store import safe_geometry

    assert safe_geometry("680x260+100+200", 1366, 768) == "680x260+100+200"
    assert safe_geometry("680x260+5000+200", 1366, 768) == "680x260+100+200"
    assert safe_geometry("680x260+100+9000", 1366, 768) == "680x260+100+200"
    assert safe_geometry("10x10+0+0", 1366, 768).startswith("320x140")
    assert safe_geometry("lixo", 1366, 768) is None


def test_unknown_language_is_dropped(tmp_path):
    import json
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"language": "klingon", "zoom": 1.0}), encoding="utf-8")
    assert load_ui_settings(str(p)) == {"zoom": 1.0}
