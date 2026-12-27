"""Ajustes para o programa instalado (.exe), que não tem console nem pasta de trabalho certa."""
import os
import sys


def use_app_dir() -> None:
    """Instalado, o programa guarda configurações e modelos na própria pasta."""
    if getattr(sys, "frozen", False):
        os.chdir(os.path.dirname(sys.executable))
        # os modelos vêm dentro do programa; o tradutor precisa saber disso antes de ser importado
        data = os.path.join(os.getcwd(), "data")
        os.environ["XDG_DATA_HOME"] = data
        os.environ["XDG_CACHE_HOME"] = os.path.join(data, "cache")
        os.environ["XDG_CONFIG_HOME"] = os.path.join(data, "config")


def whisper_source(name: str) -> str:
    """Pasta do modelo embutido, se existir; senão o nome, e o modelo é baixado da internet."""
    folder = os.path.join("data", f"whisper-{name}")
    return os.path.abspath(folder) if os.path.exists(os.path.join(folder, "model.bin")) else name


def ensure_streams() -> None:
    """Sem console, stdout/stderr são None e as barras de download quebrariam o programa."""
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
