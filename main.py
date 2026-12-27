import ctypes
import logging
import os
import sys
import threading
import traceback

from app_env import ensure_streams, use_app_dir
from audio_capture import LoopbackCapture
from chat import ChatComposer
from config import load_config
from languages import LIVE_LANGUAGES, LanguageState, SwitchableTranslator, warm_up
from mic import MicRecorder, VoiceInput
from music_gate import MusicGate
from overlay import Overlay
from pipeline import Pipeline
from segmenter import Segmenter
from settings_store import load_ui_settings, save_ui_settings
from transcriber import Transcriber
from translator import ArgosTranslator
from twitch_chat import TwitchChatSender, load_settings


class LazyTranslator:
    """Só carrega o tradutor quando for usado pela primeira vez."""

    def __init__(self, src: str, dst: str):
        self._pair = (src, dst)
        self._tr = None
        self._lock = threading.Lock()

    def translate(self, text: str) -> str:
        with self._lock:
            if self._tr is None:
                self._tr = ArgosTranslator(*self._pair)
            return self._tr.translate(text)


CHANNEL_FILE = "ultimo_canal.txt"


def load_last_channel(default: str = "") -> str:
    try:
        with open(CHANNEL_FILE, encoding="utf-8") as f:
            return f.read().strip() or default
    except OSError:
        return default


def save_last_channel(channel: str) -> None:
    try:
        with open(CHANNEL_FILE, "w", encoding="utf-8") as f:
            f.write(channel)
    except OSError:
        pass


def set_app_id() -> None:
    """Faz a barra de tarefas usar o ícone do programa em vez do ícone do Python."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TradutorTwitch")
    except Exception:
        pass


def setup_logging() -> None:
    logging.basicConfig(filename="tradutor.log", filemode="w", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("tradutor").setLevel(logging.INFO)

    def hook(args):
        logging.getLogger("tradutor").error("thread %s morreu", args.thread.name if args.thread else "?",
                                            exc_info=(args.exc_type, args.exc_value, args.exc_traceback))

    threading.excepthook = hook


def main() -> None:
    set_app_id()
    setup_logging()
    cfg = load_config()
    state = {"pipeline": None, "capture": None}

    def on_close():
        if state["pipeline"]:
            state["pipeline"].stop()
        elif state["capture"]:
            state["capture"].stop()

    settings = load_settings()
    sender = TwitchChatSender(settings).send if settings else None
    ui = load_ui_settings()
    language = LanguageState(ui.get("language", "en"))
    holder = {"transcriber": None}

    def transcribe_pt(audio):
        tr = holder["transcriber"]
        if tr is None:
            raise RuntimeError("modelos ainda carregando")
        return tr.transcribe(audio, language="pt")

    ref = {}
    voice = VoiceInput(
        lambda on_audio: MicRecorder(cfg, on_audio), transcribe_pt,
        on_state=lambda s: ref["ov"].set_mic_state(s),
        on_text=lambda t: ref["ov"].set_voice_text(t),
        on_error=lambda m: ref["ov"].set_voice_error(m),
    )
    def on_language(code):
        """Baixa/carrega o tradutor do idioma escolhido avisando na barra, em vez de ficar mudo."""
        name = LIVE_LANGUAGES[code]
        ref["ov"].set_status(f"preparando o tradutor de {name}… (pode baixar da internet)")

        def work():
            ok = warm_up(SwitchableTranslator(LanguageState(code), "pb"))
            ref["ov"].set_status("" if ok else f"não consegui preparar o {name}: confira a internet")

        threading.Thread(target=work, daemon=True).start()

    overlay = Overlay(
        cfg, on_close=on_close,
        chat=ChatComposer(LazyTranslator("pb", "en")), sender=sender,
        feed_translator=SwitchableTranslator(language, "pb"),
        default_channel=load_last_channel(settings.channel if settings else ""),
        on_channel=save_last_channel,
        settings=ui, on_settings=save_ui_settings,
        language_state=language, on_language=on_language, voice=voice,
    )
    ref["ov"] = overlay
    overlay.set_status("carregando modelos… na primeira vez baixa da internet e demora alguns minutos")

    def boot():
        try:
            transcriber = Transcriber(cfg, language_state=language)
            holder["transcriber"] = transcriber
            translator = SwitchableTranslator(language, "pb")
            warm_up(translator)
            try:
                gate = MusicGate()
            except Exception:
                gate = None
                overlay.set_status("detector de música indisponível")
            capture = LoopbackCapture(cfg)
            state["capture"] = capture
            pipeline = Pipeline(capture, Segmenter(cfg), transcriber, translator,
                                on_line=overlay.add_line, on_status=overlay.set_status, music_gate=gate)
            pipeline.start()
            state["pipeline"] = pipeline
            if transcriber.device == "cpu":
                overlay.set_status("Sem GPU: rodando na CPU (mais lento)")
            else:
                overlay.set_status("")
        except Exception as e:
            logging.getLogger("tradutor").exception("erro ao iniciar")
            traceback.print_exc()
            overlay.set_status(f"erro ao iniciar: {e}")

    threading.Thread(target=boot, daemon=True).start()
    overlay.run()


if __name__ == "__main__":
    ensure_streams()
    if len(sys.argv) > 2 and sys.argv[1] == "--autoteste":
        target = os.path.abspath(sys.argv[2])
        use_app_dir()
        import selftest
        sys.exit(selftest.run(target))
    use_app_dir()
    try:
        main()
    except Exception:
        logging.getLogger("tradutor").exception("o programa fechou com erro")
        ctypes.windll.user32.MessageBoxW(
            None, "O Tradutor Twitch não conseguiu abrir.\n\nReinicie o computador e tente de novo. "
                  "Se continuar, instale o programa novamente.", "Tradutor Twitch", 0x10)
        sys.exit(1)
