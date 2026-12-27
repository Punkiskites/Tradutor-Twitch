import os
import sys

import app_env


def test_frozen_app_runs_from_its_own_folder(tmp_path, monkeypatch):
    exe = tmp_path / "app" / "TradutorTwitch.exe"
    exe.parent.mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe))
    app_env.use_app_dir()
    assert os.path.samefile(os.getcwd(), exe.parent)


def test_from_source_the_working_folder_is_kept(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    app_env.use_app_dir()
    assert os.path.samefile(os.getcwd(), tmp_path)


def test_missing_console_streams_accept_writes(monkeypatch):
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    app_env.ensure_streams()
    sys.stdout.write("barra de progresso ▇\n")
    sys.stderr.write("aviso\n")
