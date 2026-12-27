import ctypes
import tkinter.font as tkfont

from overlay import GWL_EXSTYLE, WS_EX_TRANSPARENT, Overlay


def exstyle(widget):
    hwnd = ctypes.windll.user32.GetParent(widget.winfo_id()) or widget.winfo_id()
    return ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)


def menu_labels(menu):
    out = []
    for i in range(menu.index("end") + 1):
        try:
            out.append(menu.entrycget(i, "label"))
        except Exception:
            pass
    return out


def test_window_and_text_opacity_are_independent(shared):
    shared.set_window_opacity(0.5)
    shared.set_text_opacity(0.8)
    assert abs(float(shared.backdrop.attributes("-alpha")) - 0.5) < 0.02
    assert abs(float(shared.root.attributes("-alpha")) - 0.8) < 0.02
    shared.set_window_opacity(0.3)
    assert abs(float(shared.root.attributes("-alpha")) - 0.8) < 0.02


def test_text_opacity_never_goes_fully_invisible(shared):
    shared.set_text_opacity(0.0)
    assert float(shared.root.attributes("-alpha")) >= 0.29


def test_backdrop_follows_root_geometry_and_ignores_clicks(shared):
    shared.root.geometry("560x300+120+140")
    shared.root.update()
    assert (shared.backdrop.winfo_width(), shared.backdrop.winfo_height()) == (560, 300)
    assert (shared.backdrop.winfo_x(), shared.backdrop.winfo_y()) == (120, 140)


def test_borders_visible_by_default(shared):
    shared.root.update()
    assert shared.chrome_visible is True
    assert shared.header.winfo_ismapped()


def test_auto_hide_hides_after_delay_and_shows_on_hover(shared):
    shared.set_auto_hide(True)
    shared.hover_polling = False
    shared._outside_since = None
    shared._update_chrome(hover=False, now=100.0)
    assert shared.chrome_visible is True  # ainda dentro do atraso
    shared._update_chrome(hover=False, now=100.0 + Overlay.HIDE_DELAY_S + 0.1)
    shared.root.update()
    assert shared.chrome_visible is False
    assert not shared.header.winfo_ismapped()
    shared._update_chrome(hover=True, now=200.0)
    shared.root.update()
    assert shared.chrome_visible is True
    assert shared.header.winfo_ismapped()
    shared.set_auto_hide(False)
    shared.hover_polling = True


def test_toggle_borders_hides_even_on_hover(shared):
    shared.toggle_borders()
    shared._update_chrome(hover=True, now=300.0)
    shared.root.update()
    assert shared.chrome_visible is False
    shared.toggle_borders()
    shared.root.update()
    assert shared.chrome_visible is True


def test_non_interactive_lets_every_click_pass_and_hides_borders(shared):
    shared.set_interactive(False)
    shared.root.update()
    assert exstyle(shared.root) & WS_EX_TRANSPARENT
    assert shared.chrome_visible is False
    shared.set_interactive(True)
    shared.root.update()
    assert not exstyle(shared.root) & WS_EX_TRANSPARENT
    assert shared.chrome_visible is True


def test_toggle_interactive_flips_state(shared):
    assert shared.interactive is True
    shared.toggle_interactive()
    assert shared.interactive is False
    shared.toggle_interactive()
    assert shared.interactive is True


def test_bring_to_top_keeps_window_topmost(shared):
    shared.root.attributes("-topmost", False)
    shared.bring_to_top()
    assert bool(shared.root.attributes("-topmost"))


def test_maximize_toggle_restores_previous_geometry(shared):
    shared.root.geometry("560x300+120+140")
    shared.root.update()
    shared.toggle_maximize()
    shared.root.update()
    assert shared.root.winfo_width() > 560 and shared.maximized is True
    shared.toggle_maximize()
    shared.root.update()
    assert (shared.root.winfo_width(), shared.root.winfo_height()) == (560, 300)
    assert shared.maximized is False


def test_menu_has_the_main_actions(shared):
    labels = " | ".join(menu_labels(shared.menu))
    for expected in ("Bordas", "Interativo", "Trazer para frente", "Opacidade do fundo",
                     "Opacidade das letras", "Tamanho do texto"):
        assert expected in labels


def test_zoom_scales_the_text_fonts(shared):
    shared.set_zoom(1.5)
    font = tkfont.Font(root=shared.root, font=shared.text.tag_cget("last", "font"))
    assert abs(int(font.cget("size")) - 26) <= 1
    shared.set_zoom(1.0)


def test_toast_shows_message(shared):
    shared.toast("Interativo: desligado")
    assert shared.toast_lbl.cget("text") == "Interativo: desligado"


def test_minimize_then_restore_keeps_borderless_and_opacity(shared):
    shared.set_window_opacity(0.6)
    shared.set_text_opacity(0.9)
    shared.minimize()
    shared.root.update()
    assert shared.root.state() == "iconic"
    assert shared.backdrop.state() == "withdrawn"
    shared.restore()
    shared.root.update()
    assert shared.root.state() == "normal"
    assert shared.root.overrideredirect() in (True, 1)
    assert shared.backdrop.state() == "normal"
    assert abs(float(shared.root.attributes("-alpha")) - 0.9) < 0.02
    assert abs(float(shared.backdrop.attributes("-alpha")) - 0.6) < 0.02


def test_showing_borders_by_hotkey_keeps_them_even_with_mouse_outside(shared):
    import time
    shared.set_auto_hide(True)
    shared.hover_polling = False
    base = time.monotonic()
    shared._update_chrome(hover=False, now=base)
    shared.toggle_borders()  # oculta
    shared.toggle_borders()  # mostra de novo, mouse fora
    shared._update_chrome(hover=False, now=base + 10)
    shared.root.update()
    assert shared.chrome_visible is True
    shared.hover_polling = True


def test_turning_interactive_back_on_keeps_borders_with_mouse_outside(shared):
    import time
    shared.set_auto_hide(True)
    shared.hover_polling = False
    shared.set_interactive(False)
    shared.set_interactive(True)
    shared._update_chrome(hover=False, now=time.monotonic() + 10)
    shared._update_chrome(hover=False, now=time.monotonic() + 20)
    shared.root.update()
    assert shared.chrome_visible is True
    shared.hover_polling = True


def test_backdrop_catches_clicks_only_while_interactive(shared):
    # o fundo recebe a roda do mouse nas áreas transparentes; no modo não interativo tudo passa
    shared.set_interactive(True)
    shared.root.update()
    assert not exstyle(shared.backdrop) & WS_EX_TRANSPARENT
    shared.set_interactive(False)
    shared.root.update()
    assert exstyle(shared.backdrop) & WS_EX_TRANSPARENT
    shared.set_interactive(True)


def settle(ov, n=8):
    import time
    for _ in range(n):
        ov.root.update()
        time.sleep(0.06)


def test_wheel_over_transparent_area_scrolls_main_history(shared):
    import time
    from pipeline import Line
    for i in range(40):
        shared.add_line(Line(f"line {i}", f"linha {i}", time.time()))
    settle(shared)
    assert shared.text.yview()[1] >= 0.999
    x = shared.root.winfo_rootx() + 50
    shared._wheel(x, +120)  # para cima
    settle(shared)
    assert shared.text.yview()[1] < 0.999
    assert shared.history.follow is False
    shared._wheel(x, -120 * 50)
    settle(shared)
    assert shared.history.follow is True


def test_main_history_follows_new_lines(shared):
    import time
    from pipeline import Line
    settle(shared)
    shared.history.follow = True
    for i in range(60):
        shared.add_line(Line(f"x {i}", f"texto {i}", time.time()))
        if i % 10 == 0:
            settle(shared, 2)
    settle(shared)
    assert shared.history.follow is True
    assert shared.text.yview()[1] >= 0.999


def test_side_chat_follows_new_messages(shared):
    from chat_feed import ChatLine
    if not shared.side_visible:
        shared.toggle_side()
    shared.root.update()
    for i in range(80):
        shared._append_chat(ChatLine(f"u{i}", f"en {i} " * 6, f"pt {i} " * 6))
        if i % 7 == 0:
            shared.root.update()
    shared.root.update()
    shared.root.update()
    assert shared.side_text.yview()[1] >= 0.999
    shared.toggle_side()


def test_letters_are_transparent_by_default_and_strip_is_optional(shared):
    from overlay import KEY
    for tag in ("old", "recent", "last", "en"):
        assert shared.text.tag_cget(tag, "background") == ""
    for tag in ("user", "pt", "en"):
        assert shared.side_text.tag_cget(tag, "background") == ""
    shared.set_text_strip(True)
    for tag in ("old", "recent", "last"):
        bg = shared.text.tag_cget(tag, "background")
        assert bg and bg != KEY
    assert shared.side_text.tag_cget("pt", "background") not in ("", KEY)
    assert shared.current_settings()["text_strip"] is True
    shared.set_text_strip(False)
    assert shared.text.tag_cget("last", "background") == ""


def all_widgets(w):
    out = [w]
    for c in w.winfo_children():
        out += all_widgets(c)
    return out


def test_no_scrollbar_anywhere(shared):
    import tkinter as tk
    if not shared.side_visible:
        shared.toggle_side()
    shared.root.update()
    assert not [w for w in all_widgets(shared.root) if isinstance(w, tk.Scrollbar)]
    shared.toggle_side()


def test_zero_window_opacity_still_receives_mouse(shared):
    shared.set_window_opacity(0.0)
    # alpha exatamente 0 faz o Windows ignorar a janela nos cliques/roda
    assert float(shared.backdrop.attributes("-alpha")) > 0.0
    assert float(shared.backdrop.attributes("-alpha")) <= 0.02
    shared.set_window_opacity(0.5)


def settle2(ov, n=4):
    import time
    for _ in range(n):
        ov.root.update()
        time.sleep(0.05)


def test_start_typing_shows_only_the_typing_bar_without_borders(shared):
    shared.borders_hidden = True
    shared._refresh_chrome()
    settle2(shared)
    assert not shared.composer.winfo_ismapped()
    shared.start_typing()
    settle2(shared)
    assert shared.composer.winfo_ismapped()
    assert not shared.header.winfo_ismapped()
    assert shared.chrome_visible is False
    assert shared.root.focus_get() is shared.entry
    shared.end_typing(restore_focus=False)
    settle2(shared)
    assert not shared.composer.winfo_ismapped()
    shared.borders_hidden = False
    shared._refresh_chrome()


def test_typing_does_not_bring_the_borders_back(shared):
    shared.set_auto_hide(True)
    shared.hover_polling = False
    shared.borders_hidden = True
    shared.start_typing()
    shared._update_chrome(hover=False, now=5000.0)
    shared._update_chrome(hover=False, now=5000.0 + Overlay.HIDE_DELAY_S + 5)
    settle2(shared)
    assert shared.chrome_visible is False
    assert not shared.header.winfo_ismapped()
    shared.end_typing(restore_focus=False)
    shared.borders_hidden = False
    shared.set_auto_hide(False)
    shared.hover_polling = True


def test_start_typing_works_when_not_interactive_and_restores_it_after(shared):
    shared.set_interactive(False)
    settle2(shared)
    assert exstyle(shared.root) & WS_EX_TRANSPARENT
    shared.start_typing()
    settle2(shared)
    assert not exstyle(shared.root) & WS_EX_TRANSPARENT
    assert shared.interactive is False
    shared.end_typing(restore_focus=False)
    settle2(shared)
    assert exstyle(shared.root) & WS_EX_TRANSPARENT
    shared.set_interactive(True)


def test_escape_in_the_entry_ends_typing(shared):
    shared.borders_hidden = True
    shared._refresh_chrome()
    shared.start_typing()
    settle2(shared)
    shared.entry.event_generate("<Escape>")
    settle2(shared)
    assert shared.typing is False
    assert not shared.composer.winfo_ismapped()
    shared.borders_hidden = False
    shared._refresh_chrome()


def test_enter_on_the_window_starts_typing_but_not_inside_the_entry(shared):
    class Ev:
        def __init__(self, w): self.widget = w
    shared._on_root_return(Ev(shared.entry))
    assert shared.typing is False
    shared._on_root_return(Ev(shared.text))
    assert shared.typing is True
    shared.end_typing(restore_focus=False)


def test_copy_keeps_typing_mode_for_the_next_message(shared):
    shared.start_typing()
    shared._english = "hello"
    shared.copy_english()
    assert shared.typing is True
    shared.end_typing(restore_focus=False)


def test_menu_lists_typing_action(shared):
    assert "Digitar no chat" in " | ".join(menu_labels(shared.menu))


def test_typing_ends_by_itself_when_the_window_loses_focus(shared, monkeypatch):
    shared.start_typing()
    monkeypatch.setattr(shared.root, "focus_get", lambda: None)
    shared._maybe_end_typing()
    assert shared.typing is False
    assert not exstyle(shared.root) & WS_EX_TRANSPARENT or shared.interactive is False


def test_typing_stays_while_focus_is_inside_the_window(shared):
    shared.start_typing()
    shared._maybe_end_typing()
    assert shared.typing is True
    shared.end_typing(restore_focus=False)


def test_language_menu_and_switch(shared):
    labels = " | ".join(menu_labels(shared.menu))
    assert "Idioma da live" in labels
    seen = []
    shared.on_language = seen.append
    shared.set_language("es")
    assert shared.language_state.code == "es"
    assert "Espanhol" in shared.title_lbl.cget("text")
    assert shared.current_settings()["language"] == "es"
    assert seen == ["es"]
    shared.set_language("en")
    assert "Inglês" in shared.title_lbl.cget("text")


def test_unknown_language_is_ignored(shared):
    shared.set_language("en")
    shared.set_language("xx")
    assert shared.language_state.code == "en"


def test_mic_button_calls_the_voice_controller(shared):
    before = shared.voice.toggles
    shared.mic_btn.invoke()
    assert shared.voice.toggles == before + 1


def test_mic_state_changes_the_button(shared):
    shared._apply_mic_state(True)
    assert "gravando" in shared.mic_btn.cget("text").lower() or shared.mic_btn.cget("bg") != "#3b3b4a"
    recording_bg = shared.mic_btn.cget("bg")
    shared._apply_mic_state(False)
    assert shared.mic_btn.cget("bg") != recording_bg


def test_voice_text_fills_the_entry_translates_and_shows_the_bar(shared):
    shared.borders_hidden = True
    shared._refresh_chrome()
    shared.set_voice_text("boa noite pessoal")
    settle2(shared, 12)
    assert shared.entry.get() == "boa noite pessoal"
    assert "Good night!" in shared.english_lbl.cget("text")
    assert shared.composer.winfo_ismapped()
    shared.end_typing(restore_focus=False)
    shared.borders_hidden = False
    shared._refresh_chrome()


def test_voice_error_is_shown_without_breaking(shared):
    shared.set_voice_error("não ouvi nada")
    settle2(shared, 6)
    assert "não ouvi nada" in shared.english_lbl.cget("text") or "não ouvi nada" in shared.status_lbl.cget("text")


def test_menu_lists_speak_action(shared):
    assert "Falar" in " | ".join(menu_labels(shared.menu))
