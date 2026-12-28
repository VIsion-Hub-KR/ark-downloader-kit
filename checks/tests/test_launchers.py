import os
from pathlib import Path

from tests.conftest import APP_ROOT

APP = APP_ROOT


def test_mac_launcher():
    cmd = (APP / "실행.command").read_text(encoding="utf-8")
    assert cmd.startswith("#!/bin/bash") and "\"$UV\" run python -m ytdown" in cmd
    assert os.access(APP / "실행.command", os.X_OK)


def test_windows_launcher():
    bat = (APP / "실행.bat").read_text(encoding="utf-8")
    assert "%~dp0" in bat and "uv run python -m ytdown" in bat and "chcp 65001" in bat
    assert "pause" in bat
