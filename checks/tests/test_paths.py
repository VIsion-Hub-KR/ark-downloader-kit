from pathlib import Path

from ytdown.paths import app_data_dir, engine_dir, history_path, settings_path


def test_app_data_dir_darwin(tmp_path):
    assert app_data_dir("darwin", home=tmp_path, env={}) == tmp_path / "Library" / "Application Support" / "ArkDownloader"


def test_app_data_dir_win32(tmp_path):
    appdata = tmp_path / "AppData" / "Roaming"
    assert app_data_dir("win32", home=tmp_path, env={"APPDATA": str(appdata)}) == appdata / "ArkDownloader"


def test_children(tmp_path):
    base = app_data_dir("darwin", home=tmp_path, env={})
    assert engine_dir("darwin", home=tmp_path, env={}) == base / "engine"
    assert settings_path("darwin", home=tmp_path, env={}) == base / "settings.json"
    assert history_path("darwin", home=tmp_path, env={}) == base / "history.json"
