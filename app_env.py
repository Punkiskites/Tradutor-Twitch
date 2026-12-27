"""Ajustes para o programa instalado (.exe), que não tem console nem pasta de trabalho certa."""
import os
import sys


def use_app_dir() -> None:
    """Instalado, o programa guarda configurações e modelos na própria pasta."""
    if getattr(sys, "frozen", False):
        os.chdir(os.path.dirname(sys.executable))


def ensure_streams() -> None:
    """Sem console, stdout/stderr são None e as barras de download quebrariam o programa."""
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
