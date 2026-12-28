import os
import subprocess
import sys


def test_self_test_prints_ok():
    # 출력은 UTF-8로 읽는다. 키트 확인은 PYTHONIOENCODING=utf-8로 돌고, Windows 기본 인코딩은 cp949다.
    r = subprocess.run([sys.executable, "-m", "ytdown", "--self-test"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
                       timeout=60)
    assert r.returncode == 0, r.stderr
    assert "SELF_TEST_OK" in r.stdout
