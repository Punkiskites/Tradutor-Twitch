"""Gera o programa (PyInstaller) e o instalador (Inno Setup). Uso: .venv\\Scripts\\python packaging\\build.py"""
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "TradutorTwitch"
# Vão dentro do instalador, para abrir sem baixar nada. Os outros idiomas baixam ao serem escolhidos.
BUNDLED_PAIRS = ("en_pb", "pb_en", "es_en")
# DLLs da NVIDIA que a transcrição não usa (compilador em tempo de execução e redes recorrentes).
UNUSED_DLLS = ("nvrtc", "cudnn_adv", "nvblas")


def bundle_models(app: Path) -> None:
    """Copia os modelos já baixados neste PC para dentro do programa."""
    argos = Path.home() / ".local" / "share" / "argos-translate"
    target = app / "data" / "argos-translate"
    for pair in BUNDLED_PAIRS:
        src = next((argos / "packages").glob(f"translate-{pair}-*"))
        shutil.copytree(src, target / "packages" / src.name)
    shutil.copytree(argos / "minisbd", target / "minisbd")
    hub = Path.home() / ".cache" / "huggingface" / "hub" / "models--Systran--faster-whisper-small" / "snapshots"
    snapshot = next(p for p in hub.iterdir() if (p / "model.bin").exists())
    shutil.copytree(snapshot, app / "data" / "whisper-small")  # segue os atalhos do cache


def main() -> None:
    os.chdir(ROOT)
    cmd = [sys.executable, "-m", "PyInstaller", "main.py", "--name", NAME, "--noconfirm", "--clean",
           "--windowed", "--contents-directory", ".", "--icon", "assets/icon.ico",
           "--distpath", "dist", "--workpath", "build_tmp", "--specpath", "build_tmp",
           "--hidden-import", "selftest", "--exclude-module", "pytest"]
    cmd[cmd.index("assets/icon.ico")] = str(ROOT / "assets" / "icon.ico")
    for pkg in ("argostranslate", "faster_whisper", "ctranslate2", "onnxruntime", "minisbd",
                "stanza", "spacy", "sentencepiece", "pyaudiowpatch"):
        cmd += ["--collect-all", pkg]
    for dll_dir in glob.glob(str(ROOT / ".venv" / "Lib" / "site-packages" / "nvidia" / "*" / "bin")):
        lib = Path(dll_dir).parent.name
        cmd += ["--add-binary", f"{dll_dir}{os.sep}*.dll{os.pathsep}nvidia/{lib}/bin"]
    subprocess.run(cmd, check=True)
    app = ROOT / "dist" / NAME
    shutil.copytree(ROOT / "assets", app / "assets", dirs_exist_ok=True)
    shutil.copytree(ROOT / "models" / "yamnet", app / "models" / "yamnet", dirs_exist_ok=True)
    for dll in (app / "nvidia").rglob("*.dll"):
        if dll.name.startswith(UNUSED_DLLS):
            dll.unlink()
    bundle_models(app)
    iscc = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Inno Setup 6" / "ISCC.exe"
    subprocess.run([str(iscc), str(ROOT / "packaging" / "installer.iss")], check=True)


if __name__ == "__main__":
    main()
