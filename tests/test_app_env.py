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


def test_installed_app_points_every_model_folder_inside_itself(tmp_path, monkeypatch):
    for var in ("XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "TradutorTwitch.exe"))
    monkeypatch.chdir(tmp_path)
    app_env.use_app_dir()
    data = os.path.join(os.getcwd(), "data")
    assert os.environ["XDG_DATA_HOME"] == data
    assert os.environ["XDG_CACHE_HOME"].startswith(data)
    assert os.environ["XDG_CONFIG_HOME"].startswith(data)


def test_bundled_whisper_is_used_when_present(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert app_env.whisper_source("small") == "small"
    folder = tmp_path / "data" / "whisper-small"
    folder.mkdir(parents=True)
    (folder / "model.bin").write_bytes(b"x")
    assert os.path.samefile(app_env.whisper_source("small"), folder)
