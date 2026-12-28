import os
import subprocess
import sys
from pathlib import Path

from tests.conftest import APP_ROOT

import pytest

APP = APP_ROOT


def built_executable(app: Path) -> Path:
    if sys.platform == "darwin":
        return app / "dist" / "ArkDownloader.app" / "Contents" / "MacOS" / "ArkDownloader"
    return app / "dist" / "ArkDownloader" / "ArkDownloader.exe"


@pytest.mark.slow
def test_built_app_self_test(tmp_path):
    # 묶기 출력에는 키트 경로(한글일 수 있음)가 들어간다. UTF-8로 읽는다(Windows 기본 인코딩은 cp949).
    r = subprocess.run([sys.executable, "scripts/build_app.py"], cwd=APP, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=1800)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    exe = built_executable(APP)
    assert exe.exists()
    out_file = tmp_path / "self_test.txt"
    out = subprocess.run([str(exe), "--self-test"], capture_output=True, text=True, encoding="utf-8",
                         errors="replace", timeout=180,
                         env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "YTDOWN_SELF_TEST_FILE": str(out_file)})
    assert "SELF_TEST_OK" in out_file.read_text(encoding="utf-8"), out.stdout + out.stderr
    assert "deno=ok" in out_file.read_text(encoding="utf-8")


def test_needs_staging_for_glob_characters():
    sys.path.insert(0, str(APP / "scripts"))
    from build_app import needs_staging

    assert needs_staging(Path("/x/[Workspace]/app")) and needs_staging(Path("/x/a*b"))
    assert not needs_staging(Path("/Users/홍길동/바탕 화면/app"))
