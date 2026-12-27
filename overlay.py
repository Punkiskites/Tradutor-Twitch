import ctypes
import ctypes.wintypes
import os
import queue
import threading
import time
import tkinter as tk
from typing import Callable

from chat_feed import ChatFeed, ChatLine
from config import Config
from history import History
from hotkey import GlobalHotkey
from languages import LIVE_LANGUAGES, LanguageState
from pipeline import Line
from settings_store import safe_geometry
from twitch_reader import ChatReader, valid_channel

BG = "#0f0f14"
KEY = BG  # cor que vira transparente na janela da frente (só as letras ficam)
STRIP_BG = "#101016"  # fundo escuro só atrás das letras (quase igual ao KEY, mas não transparente)
TITLE_BG = "#23232d"
GRIP_BG = "#2a2a36"
MIC_IDLE_BG = "#3b3b4a"
MIC_REC_BG = "#b3261e"
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE = 0x1, 0x2, 0x10
SPI_GETWORKAREA = 0x30

MAIN_FONTS = {"old": 11, "recent": 12, "last": 17, "en": 9}
SIDE_FONTS = {"user": 9, "pt": 11, "en": 8}


def _hwnd(widget) -> int:
    return ctypes.windll.user32.GetParent(widget.winfo_id()) or widget.winfo_id()


def _set_ex_flag(widget, flag: int, on: bool) -> None:
    user32 = ctypes.windll.user32
    hwnd = _hwnd(widget)
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    style = (style | flag | WS_EX_LAYERED) if on else (style & ~flag)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)


def _pretty(hotkey: str) -> str:
    return "+".join(p.upper() if (p.startswith("f") and p[1:].isdigit()) or len(p) == 1 else p.capitalize()
                    for p in hotkey.split("+"))


ICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon.ico")

class Overlay:
    HIDE_DELAY_S = 0.8
    SIDE_W = 320

    def __init__(self, cfg: Config, on_close: Callable[[], None], chat=None,
                 sender: Callable[[str], None] | None = None, feed_translator=None,
                 default_channel: str = "", on_channel: Callable[[str], None] | None = None,
                 settings: dict | None = None, on_settings: Callable[[dict], None] | None = None,
                 language_state: LanguageState | None = None, on_language: Callable[[str], None] | None = None,
                 voice=None):
        self.cfg = cfg
        s = settings or {}
        self.on_close = on_close
        self.on_settings = on_settings
        self.on_language = on_language
        self.voice = voice
        self.language_state = language_state or LanguageState()
        if s.get("language"):
            self.language_state.set(s["language"])
        self.chat = chat
        self.sender = sender
        self.feed_translator = feed_translator
        self.default_channel = default_channel
        self.on_channel = on_channel
        self._english = ""
        self._feed = None
        self._reader = None
        self.side_visible = False
        self.side_follow = True
        self.typing = False
        self._prev_fg = 0
        self.history = History(cfg.history_max)
        self.cfg.show_english = s.get("show_english", cfg.show_english)
        self.zoom = s.get("zoom", cfg.zoom)
        self.text_strip = s.get("text_strip", False)
        self.auto_hide = s.get("auto_hide_borders", cfg.auto_hide_borders)
        self.borders_hidden = False
        self.interactive = True
        self.chrome_visible = True
        self.maximized = False
        self.hover_polling = True
        self._saved_geometry = None
        self._minimized = False
        self._closing = False
        self._outside_since = None
        self._last_hover = False
        self._toast_job = None
        self._hover_job = None
        self._hotkeys: list = []
        self._q: queue.Queue = queue.Queue()
        self._window_opacity = s.get("opacity", cfg.opacity)
        self._text_opacity = s.get("text_opacity", cfg.text_opacity)

        self.root = root = tk.Tk()
        root.title("Tradutor ao vivo")
        try:
            root.iconbitmap(default=ICON_PATH)
        except tk.TclError:
            pass
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(bg=KEY)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        default_geo = f"680x260+{(sw - 680) // 2}+{sh - 260 - 90}"
        root.geometry(safe_geometry(s.get("geometry", ""), sw, sh) or default_geo)
        root.minsize(320, 140)
        self.backdrop = tk.Toplevel(root)
        self.backdrop.overrideredirect(True)
        self.backdrop.configure(bg=BG)
        self.backdrop.attributes("-topmost", True)

        self._build_header()
        self._build_menu()
        self._build_composer()
        self._build_side()
        self._build_text()
        self._build_grip()
        self.toast_lbl = tk.Label(root, text="", bg=TITLE_BG, fg="white", font=("Segoe UI", 9), padx=10, pady=4)
        self.set_zoom(self.zoom)
        self._layout()

        root.update_idletasks()
        self.set_text_opacity(self._text_opacity)
        self.set_window_opacity(self._window_opacity)
        root.bind("<Configure>", lambda e: self._sync_backdrop() if e.widget is root else None, add="+")
        root.bind("<Map>", self._on_map, add="+")
        root.bind("<Return>", self._on_root_return, add="+")
        root.bind("<FocusOut>", lambda e: self.root.after(250, self._maybe_end_typing), add="+")
        self.backdrop.bind("<MouseWheel>", lambda e: self._wheel(e.x_root, e.delta))
        self.backdrop.bind("<ButtonPress>", lambda e: self.root.after(10, self._backdrop_below))
        self._sync_backdrop()
        root.after(100, self._poll)
        self._hover_job = root.after(100, self._hover_tick)
        self._register_hotkeys()

    # ---------- construção ----------
    def _build_header(self):
        self.header = tk.Frame(self.root, bg=TITLE_BG)
        bar = self.header

        def btn(text, cmd, side="left", **kw):
            b = tk.Button(bar, text=text, bg=TITLE_BG, fg="#c9c9d6", bd=0, command=cmd,
                          activebackground=kw.pop("hover", "#3b3b4a"), activeforeground="white", **kw)
            b.pack(side=side, padx=2)
            return b

        self.menu_btn = btn("≡", self._open_menu, font=("Segoe UI", 12))
        btn("⊘", self._auto_hide_from_button, font=("Segoe UI", 10))
        self.title_lbl = tk.Label(bar, text=self._title_text(), bg=TITLE_BG, fg="#c9c9d6",
                                  font=("Segoe UI", 9))
        self.title_lbl.pack(side="left", padx=8, pady=4)
        btn("✕", self.close, side="right", hover="#7a2a2a")
        btn("▢", self.toggle_maximize, side="right")
        btn("—", self.minimize, side="right")
        if self.feed_translator is not None:
            tk.Button(bar, text="chat ▸", bd=0, bg="#3b3b4a", fg="white", font=("Segoe UI", 8),
                      command=self.toggle_side).pack(side="right", padx=4)
        self.status_lbl = tk.Label(bar, text="", bg=TITLE_BG, fg="#e5c07b", font=("Segoe UI", 8))
        self.status_lbl.pack(side="right", padx=8)
        for w in (bar, self.title_lbl):
            w.bind("<ButtonPress-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)

    def _build_menu(self):
        c = self.cfg
        self.menu = m = tk.Menu(self.root, tearoff=0)
        self.auto_var = tk.BooleanVar(value=self.auto_hide)
        self.inter_var = tk.BooleanVar(value=True)
        self.english_var = tk.BooleanVar(value=c.show_english)
        self.strip_var = tk.BooleanVar(value=self.text_strip)
        self.bg_var = tk.IntVar(value=round(self._window_opacity * 100 / 10) * 10)
        self.tx_var = tk.IntVar(value=round(self._text_opacity * 100 / 10) * 10)
        self.zoom_var = tk.IntVar(value=round(self.zoom * 100))
        m.add_command(label=f"Bordas ({_pretty(c.hotkey_borders)})", command=self.toggle_borders)
        m.add_checkbutton(label="Bordas somem ao tirar o mouse", variable=self.auto_var,
                          command=lambda: self.set_auto_hide(self.auto_var.get()))
        m.add_checkbutton(label=f"Interativo ({_pretty(c.hotkey_interact)})", variable=self.inter_var,
                          command=lambda: self.set_interactive(self.inter_var.get()))
        m.add_command(label=f"Trazer para frente ({_pretty(c.hotkey_top)})", command=self.bring_to_top)
        if self.voice is not None:
            m.add_command(label=f"Falar em português ({_pretty(c.hotkey_mic)})", command=self.mic_toggle)
        m.add_command(label=f"Digitar no chat ({_pretty(c.hotkey_type)} ou Enter)", command=self.start_typing)
        m.add_separator()
        bg = tk.Menu(m, tearoff=0)
        for v in range(0, 101, 10):
            bg.add_radiobutton(label=f"{v}%", variable=self.bg_var, value=v,
                               command=lambda v=v: self.set_window_opacity(v / 100))
        m.add_cascade(label="Opacidade do fundo", menu=bg)
        tx = tk.Menu(m, tearoff=0)
        for v in range(30, 101, 10):
            tx.add_radiobutton(label=f"{v}%", variable=self.tx_var, value=v,
                               command=lambda v=v: self.set_text_opacity(v / 100))
        m.add_cascade(label="Opacidade das letras", menu=tx)
        lg = tk.Menu(m, tearoff=0)
        self.lang_var = tk.StringVar(value=self.language_state.code)
        for code, name in LIVE_LANGUAGES.items():
            lg.add_radiobutton(label=name, variable=self.lang_var, value=code,
                               command=lambda c=code: self.set_language(c))
        m.add_cascade(label="Idioma da live", menu=lg)
        zm = tk.Menu(m, tearoff=0)
        for v in (70, 85, 100, 120, 150):
            zm.add_radiobutton(label=f"{v}%", variable=self.zoom_var, value=v,
                               command=lambda v=v: self.set_zoom(v / 100))
        m.add_cascade(label="Tamanho do texto", menu=zm)
        m.add_checkbutton(label="Mostrar o inglês", variable=self.english_var,
                          command=lambda: self.set_show_english(self.english_var.get()))
        m.add_checkbutton(label="Fundo escuro atrás das letras", variable=self.strip_var,
                          command=lambda: self.set_text_strip(self.strip_var.get()))
        if self.feed_translator is not None:
            m.add_command(label="Chat lateral", command=self.toggle_side)
        m.add_separator()
        m.add_command(label="Fechar", command=self.close)

    def _open_menu(self):
        b = self.menu_btn
        try:
            self.menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())
        finally:
            self.menu.grab_release()

    def _build_composer(self):
        self.composer = None
        if self.chat is None:
            return
        box = self.composer = tk.Frame(self.root, bg=TITLE_BG)
        row = tk.Frame(box, bg=TITLE_BG)
        row.pack(fill="x", padx=8, pady=(6, 2))
        self.entry = tk.Entry(row, bg="#15151c", fg="white", insertbackground="white", bd=0,
                              font=("Segoe UI", 11))
        self.entry.pack(side="left", fill="x", expand=True, ipady=4)
        self.entry.bind("<Button-1>", lambda e: (self.root.focus_force(), self.entry.focus_set()))
        self.entry.bind("<Return>", lambda e: self.submit_chat())
        self.entry.bind("<Escape>", lambda e: self.end_typing())
        self.mic_btn = tk.Button(row, text="🎤", bd=0, bg=MIC_IDLE_BG, fg="white", command=self.mic_toggle)
        self.mic_btn.pack(side="left", padx=(6, 0))
        self.copy_btn = tk.Button(row, text="Copiar", bd=0, bg="#3b3b4a", fg="white", command=self.copy_english)
        self.copy_btn.pack(side="left", padx=(6, 0))
        if self.sender is not None:
            self.send_btn = tk.Button(row, text="Enviar", bd=0, bg="#2f5f3f", fg="white", command=self.send_english)
            self.send_btn.pack(side="left", padx=(6, 0))
        self.english_lbl = tk.Label(box, text="Escreva em português e tecle Enter para ver em inglês",
                                    bg=TITLE_BG, fg="#9a9aab", anchor="w", justify="left",
                                    wraplength=600, font=("Segoe UI", 10))
        self.english_lbl.pack(fill="x", padx=10, pady=(0, 6))
        self.root.bind("<Configure>", lambda e: self.english_lbl.config(
            wraplength=max(200, self.root.winfo_width() - 40)) if e.widget is self.root else None, add="+")

    def _build_side(self):
        self.side = tk.Frame(self.root, bg=KEY, width=self.SIDE_W)
        self.side.pack_propagate(False)
        self.side_head = head = tk.Frame(self.side, bg=TITLE_BG)
        tk.Label(head, text="canal", bg=TITLE_BG, fg="#9a9aab", font=("Segoe UI", 8)).pack(side="left", padx=(8, 4))
        self.channel_entry = tk.Entry(head, width=16, bg="#15151c", fg="white", insertbackground="white", bd=0)
        self.channel_entry.insert(0, self.default_channel)
        self.channel_entry.pack(side="left", ipady=3)
        self.channel_entry.bind("<Button-1>", lambda e: (self.root.focus_force(), self.channel_entry.focus_set()))
        self.channel_entry.bind("<Return>", lambda e: self.connect_chat())
        self.connect_btn = tk.Button(head, text="Conectar", bd=0, bg="#2f5f3f", fg="white", command=self.connect_chat)
        self.connect_btn.pack(side="left", padx=6, pady=3)
        self.side_body = tk.Frame(self.side, bg=KEY)
        self.side_body.pack(side="bottom", fill="both", expand=True)
        self.side_text = tk.Text(self.side_body, bg=KEY, fg="white", bd=0, highlightthickness=0, wrap="word",
                                 padx=8, pady=6, cursor="arrow", state="disabled")
        self.side_text.pack(fill="both", expand=True)
        self.side_follow = True
        self.side_text.tag_configure("user", foreground="#7aa2f7", background=self._strip_bg())
        self.side_text.tag_configure("pt", foreground="#ffffff", background=self._strip_bg())
        self.side_text.tag_configure("en", foreground="#9a9aa8", background=self._strip_bg())
        self.side_text.bind("<MouseWheel>", lambda e: (self._wheel(e.x_root, e.delta), "break")[1])

    def _build_text(self):
        self.text = tk.Text(self.root, bg=KEY, fg="white", bd=0, highlightthickness=0, wrap="word",
                            padx=14, pady=8, cursor="arrow", state="disabled")
        for tag, color in (("old", "#a4a4b0"), ("recent", "#d0d0d8"), ("last", "#ffffff"), ("en", "#9a9aa8")):
            self.text.tag_configure(tag, foreground=color, background=self._strip_bg())
        self.text.bind("<MouseWheel>", lambda e: (self._wheel(e.x_root, e.delta), "break")[1])
        self.text.bind("<ButtonRelease-1>", lambda e: self.root.after(50, self._sync_follow))

    def _build_grip(self):
        self.grip = tk.Label(self.root, text="◢", bg=GRIP_BG, fg="#9a9aab", cursor="size_nw_se")
        self.grip.bind("<ButtonPress-1>", self._resize_start)
        self.grip.bind("<B1-Motion>", self._resize_move)

    # ---------- layout e bordas ----------
    def _layout(self) -> None:
        widgets = [self.header, self.side, self.text]
        if self.composer is not None:
            widgets.append(self.composer)
        for w in widgets:
            w.pack_forget()
        chrome = self.chrome_visible
        if chrome:
            self.header.pack(side="top", fill="x")
        if self.composer is not None and (chrome or self.typing):
            self.composer.pack(side="bottom", fill="x")
        if self.side_visible:
            self.side.pack(side="right", fill="y")
            if chrome:
                self.side_head.pack(side="top", fill="x", before=self.side_body)
            else:
                self.side_head.pack_forget()
        if chrome:
            self.grip.place(relx=1.0, rely=1.0, anchor="se")
        else:
            self.grip.place_forget()
        self.text.pack(fill="both", expand=True)

    def _update_chrome(self, hover: bool, now: float) -> None:
        if self.borders_hidden or not self.interactive:
            want = False
        elif not self.auto_hide:
            want = True
        elif hover:
            self._outside_since = None
            want = True
        else:
            if self._outside_since is None:
                self._outside_since = now
            want = (now - self._outside_since) < self.HIDE_DELAY_S
        if want != self.chrome_visible:
            self.chrome_visible = want
            self._layout()

    def _refresh_chrome(self) -> None:
        self._update_chrome(self._last_hover, time.monotonic())

    def _cursor_pos(self) -> tuple:
        pt = ctypes.wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y

    def _hover_tick(self) -> None:
        if self.hover_polling:
            x, y = self._cursor_pos()
            r = self.root
            inside = (r.winfo_rootx() <= x < r.winfo_rootx() + r.winfo_width()
                      and r.winfo_rooty() <= y < r.winfo_rooty() + r.winfo_height())
            self._last_hover = inside
            self._update_chrome(self._last_hover, time.monotonic())
        self._hover_job = self.root.after(100, self._hover_tick)

    # ---------- idioma e microfone ----------
    def _title_text(self) -> str:
        return f"⠿ Tradutor ao vivo · {LIVE_LANGUAGES[self.language_state.code]} → Português"

    def set_language(self, code: str) -> None:
        if code not in LIVE_LANGUAGES:
            return
        self.language_state.set(code)
        self.lang_var.set(code)
        self.title_lbl.config(text=self._title_text())
        if self.on_language:
            self.on_language(code)
        self.toast(f"Idioma da live: {LIVE_LANGUAGES[code]}")
        self._save()

    def mic_toggle(self) -> None:
        if self.voice is not None:
            self.voice.toggle()

    def set_mic_state(self, recording: bool) -> None:
        self._q.put(("mic_state", recording))

    def set_voice_text(self, text: str) -> None:
        self._q.put(("voice_text", text))

    def set_voice_error(self, message: str) -> None:
        self._q.put(("voice_error", message))

    def _apply_mic_state(self, recording: bool) -> None:
        if self.composer is None:
            return
        self.mic_btn.config(bg=MIC_REC_BG if recording else MIC_IDLE_BG, text="⏺ gravando" if recording else "🎤")
        if recording:
            self.toast("Gravando… fale em português (clique de novo para parar)", 2500)

    def _apply_voice_text(self, text: str) -> None:
        if self.composer is None:
            return
        self.entry.config(state="normal")
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self.start_typing()  # mostra a caixa mesmo sem bordas
        self.submit_chat()

    def _apply_voice_error(self, message: str) -> None:
        self.status_lbl.config(text=message)
        if self.composer is not None:
            self.english_lbl.config(text=message, fg="#e06c75")
            self.start_typing()

    # ---------- modo digitar ----------
    def start_typing(self) -> None:
        """Leva o foco para a caixa de digitação, mesmo sem bordas e mesmo no modo não interativo."""
        if self.composer is None:
            return
        user32 = ctypes.windll.user32
        fg = user32.GetForegroundWindow()
        if fg and fg != _hwnd(self.root):
            self._prev_fg = fg
        self.typing = True
        _set_ex_flag(self.root, WS_EX_TRANSPARENT, False)
        self.entry.config(state="normal")
        self._layout()
        self.root.update_idletasks()
        user32.SetForegroundWindow(_hwnd(self.root))
        self.root.focus_force()
        self.entry.focus_set()

    def end_typing(self, restore_focus: bool = True) -> None:
        if not self.typing:
            return
        self.typing = False
        _set_ex_flag(self.root, WS_EX_TRANSPARENT, not self.interactive)
        if self.composer is not None:
            self.entry.config(state="normal" if self.interactive else "disabled")
        self._layout()
        if restore_focus and self._prev_fg:
            ctypes.windll.user32.SetForegroundWindow(self._prev_fg)

    def _maybe_end_typing(self) -> None:
        """Clicou em outro programa: sai do modo digitar para não prender os cliques."""
        if self.typing and self.root.focus_get() is None:
            self.end_typing(restore_focus=False)

    def _on_root_return(self, event) -> None:
        if event.widget is getattr(self, "entry", None) or event.widget is self.channel_entry:
            return
        self.start_typing()

    def toggle_borders(self) -> None:
        self.borders_hidden = not self.borders_hidden
        if not self.borders_hidden:
            self.set_auto_hide(False)  # pedido explícito de mostrar vale mais que "sumir sozinho"
        self._refresh_chrome()
        self.toast("Bordas: ocultas" if self.borders_hidden else "Bordas: visíveis")

    def set_auto_hide(self, on: bool) -> None:
        self.auto_hide = bool(on)
        self.auto_var.set(self.auto_hide)
        self._outside_since = None
        self._refresh_chrome()
        self._save()

    def _auto_hide_from_button(self) -> None:
        self.set_auto_hide(True)
        self.toast("Bordas somem ao tirar o mouse; passe o mouse para voltar")

    def set_interactive(self, on: bool) -> None:
        self.interactive = bool(on)
        self.inter_var.set(self.interactive)
        _set_ex_flag(self.root, WS_EX_TRANSPARENT, not self.interactive)
        _set_ex_flag(self.backdrop, WS_EX_TRANSPARENT, not self.interactive)
        if self.chat is not None:
            self.entry.config(state="normal" if self.interactive else "disabled")
        if self.interactive:
            self.set_auto_hide(False)
        self._refresh_chrome()
        if self.interactive:
            self.toast("Interativo: ligado")
        else:
            self.toast(f"Interativo: desligado — {_pretty(self.cfg.hotkey_interact)} para voltar", 3000)

    def toggle_interactive(self) -> None:
        self.set_interactive(not self.interactive)

    def bring_to_top(self) -> None:
        self.root.attributes("-topmost", False)
        self.root.attributes("-topmost", True)
        self.root.lift()
        self._backdrop_below()
        self.toast("Trazida para frente")

    def toggle_maximize(self) -> None:
        if not self.maximized:
            self.root.update_idletasks()
            self._saved_geometry = (f"{self.root.winfo_width()}x{self.root.winfo_height()}"
                                    f"+{self.root.winfo_x()}+{self.root.winfo_y()}")
            rect = ctypes.wintypes.RECT()
            ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
            self.root.geometry(f"{rect.right - rect.left}x{rect.bottom - rect.top}+{rect.left}+{rect.top}")
            self.maximized = True
        else:
            self.root.geometry(self._saved_geometry)
            self.maximized = False

    def toast(self, text: str, ms: int = 1800) -> None:
        self.toast_lbl.config(text=text)
        self.toast_lbl.place(relx=0.5, rely=1.0, anchor="s", y=-12)
        self.toast_lbl.lift()
        if self._toast_job is not None:
            self.root.after_cancel(self._toast_job)
        self._toast_job = self.root.after(ms, self.toast_lbl.place_forget)

    # ---------- opacidade, zoom, janela ----------
    def set_window_opacity(self, value: float) -> None:
        self._window_opacity = min(1.0, max(0.0, float(value)))
        self.backdrop.attributes("-alpha", self._backdrop_alpha())
        self.bg_var.set(round(self._window_opacity * 100 / 10) * 10)
        self._save()

    def _backdrop_alpha(self) -> float:
        # nunca 0 puro: o Windows ignora janelas totalmente transparentes nos cliques e na roda
        return max(0.01, self._window_opacity)

    def set_text_opacity(self, value: float) -> None:
        self._text_opacity = min(1.0, max(0.3, float(value)))
        self.root.attributes("-alpha", self._text_opacity)
        self.root.attributes("-transparentcolor", KEY)
        self.tx_var.set(round(self._text_opacity * 100 / 10) * 10)
        self._save()

    def _font_size(self, base: int) -> int:
        return max(6, round(base * self.zoom))

    def set_zoom(self, value: float) -> None:
        self.zoom = min(2.0, max(0.5, float(value)))
        self.zoom_var.set(round(self.zoom * 100))
        for tag, base in MAIN_FONTS.items():
            self.text.tag_configure(tag, font=("Segoe UI", self._font_size(base)))
        for tag, base in SIDE_FONTS.items():
            weight = "bold" if tag == "user" else "normal"
            self.side_text.tag_configure(tag, font=("Segoe UI", self._font_size(base), weight))
        self._save()

    def _strip_bg(self) -> str:
        return STRIP_BG if self.text_strip else ""

    def set_text_strip(self, on: bool) -> None:
        self.text_strip = bool(on)
        self.strip_var.set(self.text_strip)
        for tag in ("old", "recent", "last", "en"):
            self.text.tag_configure(tag, background=self._strip_bg())
        for tag in ("user", "pt", "en"):
            self.side_text.tag_configure(tag, background=self._strip_bg())
        self._save()

    def set_show_english(self, on: bool) -> None:
        self.cfg.show_english = bool(on)
        self.english_var.set(self.cfg.show_english)
        self._render()
        self._save()

    def _sync_backdrop(self) -> None:
        r = self.root
        self.backdrop.geometry(f"{r.winfo_width()}x{r.winfo_height()}+{r.winfo_x()}+{r.winfo_y()}")
        self._backdrop_below()

    def _backdrop_below(self) -> None:
        try:
            ctypes.windll.user32.SetWindowPos(_hwnd(self.backdrop), _hwnd(self.root), 0, 0, 0, 0,
                                              SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
        except Exception:
            pass

    def minimize(self) -> None:
        self._minimized = True
        self.backdrop.withdraw()
        self.root.overrideredirect(False)
        self.root.iconify()

    def restore(self) -> None:
        if not self._minimized:
            return
        self._minimized = False
        self.root.withdraw()
        self.root.overrideredirect(True)
        self.root.deiconify()
        self.root.attributes("-topmost", True)
        self.set_text_opacity(self._text_opacity)
        self.root.update_idletasks()
        self.backdrop.deiconify()
        self.backdrop.attributes("-alpha", self._backdrop_alpha())
        _set_ex_flag(self.backdrop, WS_EX_TRANSPARENT, not self.interactive)
        self._sync_backdrop()

    def _on_map(self, e) -> None:
        if e.widget is self.root and self._minimized and self.root.state() == "normal":
            self.root.after(30, self.restore)

    def toggle_side(self) -> None:
        self.side_visible = not self.side_visible
        self.root.update_idletasks()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        self._layout()
        if self.maximized:
            return
        if self.side_visible:
            self.root.geometry(f"{w + self.SIDE_W}x{h}")
        else:
            self.root.geometry(f"{max(320, w - self.SIDE_W)}x{h}")

    def _drag_start(self, e):
        self._dx, self._dy = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        self.root.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    def _resize_start(self, e):
        self._rx, self._ry = e.x_root, e.y_root
        self._rw, self._rh = self.root.winfo_width(), self.root.winfo_height()

    def _resize_move(self, e):
        w = max(320, self._rw + e.x_root - self._rx)
        h = max(140, self._rh + e.y_root - self._ry)
        self.root.geometry(f"{w}x{h}")

    @staticmethod
    def _at_bottom(widget) -> bool:
        """Está no fim se o fim da barra encosta no limite ou a última linha está visível."""
        return widget.yview()[1] >= 0.98 or widget.dlineinfo("end-1c") is not None

    def _sync_follow(self):
        self.history.set_scroll_position(at_bottom=self._at_bottom(self.text))
        if self.history.follow:
            self.text.yview_moveto(1.0)

    def _sync_side_follow(self):
        self.side_follow = self._at_bottom(self.side_text)
        if self.side_follow:
            self.side_text.yview_moveto(1.0)

    def _wheel(self, x_root: int, delta: int) -> None:
        """Roda do mouse em qualquer ponto da janela (inclusive nas áreas transparentes)."""
        r = self.root
        on_side = self.side_visible and x_root >= r.winfo_rootx() + r.winfo_width() - self.SIDE_W
        target = self.side_text if on_side else self.text
        steps = -int(delta / 120) * 3 or (-3 if delta > 0 else 3)
        target.yview_scroll(steps, "units")
        self.root.after(50, self._sync_side_follow if on_side else self._sync_follow)

    # ---------- configurações ----------
    def current_settings(self) -> dict:
        out = {"opacity": self._window_opacity, "text_opacity": self._text_opacity, "zoom": self.zoom,
               "auto_hide_borders": self.auto_hide, "show_english": self.cfg.show_english,
               "text_strip": self.text_strip, "language": self.language_state.code}
        if not self.maximized and not self._minimized and self.root.winfo_width() > 1:
            r = self.root
            out["geometry"] = f"{r.winfo_width()}x{r.winfo_height()}+{r.winfo_x()}+{r.winfo_y()}"
        return out

    def _save(self) -> None:
        if self.on_settings and not self._closing:
            try:
                self.on_settings(self.current_settings())
            except Exception:
                pass

    # ---------- atalhos globais ----------
    def _register_hotkeys(self) -> None:
        c = self.cfg
        failed = []
        for key, kind in ((c.hotkey_interact, "hk_interact"), (c.hotkey_top, "hk_top"),
                          (c.hotkey_borders, "hk_borders"), (c.hotkey_type, "hk_type"),
                          (c.hotkey_mic, "hk_mic")):
            try:
                hk = GlobalHotkey(key, lambda k=kind: self._q.put((k, None)))
                if hk.start():
                    self._hotkeys.append(hk)
                else:
                    failed.append(_pretty(key))
            except ValueError:
                failed.append(_pretty(key))
        if failed:
            self.set_status("atalho indisponível: " + ", ".join(failed))

    # ---------- chat PT→EN ----------
    def submit_chat(self) -> None:
        text = self.entry.get()
        self.english_lbl.config(text="traduzindo…", fg="#9a9aab")

        def work():
            try:
                self._q.put(("chat_ok", self.chat.prepare(text)))
            except Exception as e:
                self._q.put(("chat_err", str(e) or type(e).__name__))

        threading.Thread(target=work, daemon=True).start()

    def copy_english(self) -> None:
        if not self._english:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self._english)
        self.root.update()
        self.status_lbl.config(text="copiado")
        self.english_lbl.config(text=f"copiado: {self._english}", fg="#9a9aab")
        self._english = ""
        self.entry.delete(0, "end")
        self.entry.focus_set()

    def send_english(self) -> None:
        english = self._english
        if not english or self.sender is None:
            return
        self.status_lbl.config(text="enviando…")

        def work():
            try:
                self.sender(english)
                self._q.put(("chat_sent", english))
            except Exception as e:
                self._q.put(("status", f"falha ao enviar: {e}"))

        threading.Thread(target=work, daemon=True).start()

    # ---------- chat lateral ----------
    def connect_chat(self) -> None:
        self.disconnect_chat()
        channel = self.channel_entry.get().strip().lstrip("#")
        if not valid_channel(channel):
            self.set_status("nome de canal inválido")
            return
        self._feed = ChatFeed(self.feed_translator, on_line=self.add_chat_line)
        self._reader = ChatReader(channel, on_message=self._feed.submit, on_status=self.set_status)
        self._feed.start()
        self._reader.start()
        self.connect_btn.config(text="Parar", command=self.stop_chat)
        if self.on_channel:
            self.on_channel(channel)

    def disconnect_chat(self) -> None:
        if self._reader:
            self._reader.stop()
            self._reader = None
        if self._feed:
            self._feed.stop()
            self._feed = None

    def stop_chat(self) -> None:
        self.disconnect_chat()
        self.connect_btn.config(text="Conectar", command=self.connect_chat)
        self.set_status("chat parado")

    def add_chat_line(self, line: ChatLine) -> None:
        self._q.put(("chat_line", line))

    def _append_chat(self, line: ChatLine) -> None:
        t = self.side_text
        t.config(state="normal")
        t.insert("end", line.user, "user")
        t.insert("end", "\n")
        t.insert("end", line.pt or line.en, "pt")
        t.insert("end", "\n")
        if line.pt and line.pt.strip().lower() != line.en.strip().lower():
            t.insert("end", line.en, "en")
            t.insert("end", "\n")
        lines = int(t.index("end-1c").split(".")[0])
        if lines > 600:
            t.delete("1.0", f"{lines - 500}.0")
        t.config(state="disabled")
        if self.side_follow:
            t.see("end")
            t.after_idle(lambda: t.yview_moveto(1.0))

    # ---------- entrada de dados ----------
    def add_line(self, line: Line) -> None:
        self._q.put(("line", line))

    def set_status(self, text: str) -> None:
        self._q.put(("status", text))

    def _poll(self):
        dirty = False
        try:
            while True:
                kind, payload = self._q.get_nowait()
                if kind == "line":
                    self.history.add(payload)
                    dirty = True
                elif kind == "status":
                    self.status_lbl.config(text=payload)
                elif kind == "hk_interact":
                    self.toggle_interactive()
                elif kind == "hk_top":
                    self.bring_to_top()
                elif kind == "hk_borders":
                    self.toggle_borders()
                elif kind == "hk_type":
                    self.start_typing()
                elif kind == "hk_mic":
                    self.mic_toggle()
                elif kind == "mic_state":
                    self._apply_mic_state(payload)
                elif kind == "voice_text":
                    self._apply_voice_text(payload)
                elif kind == "voice_error":
                    self._apply_voice_error(payload)
                elif kind == "chat_line":
                    self._append_chat(payload)
                elif kind == "chat_ok":
                    self._english = payload
                    self.english_lbl.config(text=payload or "(vazio)", fg="#8fe3a0" if payload else "#9a9aab")
                elif kind == "chat_err":
                    self._english = ""
                    self.english_lbl.config(text=f"erro: {payload}", fg="#e06c75")
                elif kind == "chat_sent":
                    self.status_lbl.config(text="enviado")
                    self._english = ""
                    self.entry.delete(0, "end")
                    self.english_lbl.config(text="Mensagem enviada.", fg="#9a9aab")
        except queue.Empty:
            pass
        if dirty:
            self._render()
        self.root.after(100, self._poll)

    def _render(self):
        items = self.history.items()
        t = self.text
        t.config(state="normal")
        t.delete("1.0", "end")
        for i, line in enumerate(items):
            age = len(items) - 1 - i
            if age == 0:
                t.insert("end", line.pt, "last")
                t.insert("end", "\n")
                if self.cfg.show_english:
                    t.insert("end", line.en, "en")
                    t.insert("end", "\n")
            else:
                t.insert("end", line.pt, "recent" if age <= 2 else "old")
                t.insert("end", "\n")
        t.config(state="disabled")
        if self.history.follow:
            t.see("end")
            t.after_idle(lambda: t.yview_moveto(1.0))

    def run(self) -> None:
        self.root.mainloop()

    def close(self) -> None:
        if self._closing:
            return
        if self.on_settings:
            try:
                self.on_settings(self.current_settings())
            except Exception:
                pass
        self._closing = True
        self.disconnect_chat()
        for hk in self._hotkeys:
            hk.stop()
        try:
            self.on_close()
        finally:
            self.root.destroy()
