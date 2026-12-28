"""단계 확인: 키트 폴더에서 `uv run --no-project --python 3.12 checks/run_check.py <단계>`

확인 키: 10-0(환경), 10-1 ~ 10-7(10번 프롬프트의 첫 제작), 12(진행률 막대), 13(to MP3 탭),
15(앱 파일로 묶기), all(= 15), network(인터넷이 필요한 확인만).
키마다 돌릴 테스트 파일 전체 목록이 stages.json에 있다.
마지막 줄은 항상 `CHECK_OK <단계>` 또는 `CHECK_FAIL <단계>`이다.
이 폴더(checks/)의 파일은 고치지 않는다. 확인 기준이 바뀌기 때문이다.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

CHECKS = Path(__file__).resolve().parent
KIT = CHECKS.parent
APP = KIT / "app"
STAGES = json.loads((CHECKS / "stages.json").read_text(encoding="utf-8"))


def find_uv() -> str | None:
    found = shutil.which("uv")
    if found:
        return found
    name = "uv.exe" if sys.platform == "win32" else "uv"
    for p in [Path.home() / ".local" / "bin" / name, Path("/opt/homebrew/bin/uv"), Path("/usr/local/bin/uv")]:
        if p.is_file():
            return str(p)
    return None


def files_for(key: str) -> list[str]:
    return [str(CHECKS / "tests" / f) for f in STAGES[key]]


def pytest_command(uv: str, stage: str) -> list[str]:
    base = [uv, "run", "--project", str(APP), "python", "-m", "pytest", "-c", str(CHECKS / "pytest.ini"),
            "--rootdir", str(CHECKS), "-p", "no:cacheprovider", "-q", "-rfE"]
    if stage == "network":
        return base + ["--run-network", "-m", "network", *files_for("15")]
    extra = ["--run-slow"] if stage == "15" else []
    return base + extra + files_for(stage)


def pytest_env() -> dict[str, str]:
    """확인 테스트의 환경 변수.

    UTF-8 모드(PYTHONUTF8)는 켜지 않는다. 실제 앱처럼 운영체제 기본 인코딩(한국어 Windows는 cp949)으로 시험해야
    `encoding="utf-8"`을 빠뜨린 파일 읽기·쓰기를 찾는다. 출력만 UTF-8로 내보낸다(PYTHONIOENCODING).
    """
    env = {**os.environ, "YTDOWN_APP_ROOT": str(APP), "QT_QPA_PLATFORM": "offscreen", "PYTHONIOENCODING": "utf-8"}
    env.pop("PYTHONUTF8", None)
    env.pop("VIRTUAL_ENV", None)
    return env


def run_tests(stage: str) -> bool:
    if not (APP / "pyproject.toml").is_file():
        print("app/pyproject.toml이 없습니다. 10-1(첫 화면)에서 app/ 폴더와 프로젝트를 먼저 만드세요.")
        return False
    uv = find_uv()
    if uv is None:
        print("uv를 찾지 못했습니다. 10-0(환경 확인)의 설치 안내를 따라 uv를 설치하세요.")
        return False
    print(f"[확인 {stage}] 테스트 파일 {len(files_for('15' if stage == 'network' else stage))}개를 실행합니다.",
          flush=True)
    return subprocess.run(pytest_command(uv, stage), cwd=APP, env=pytest_env()).returncode == 0


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # Windows에서 출력을 받아 읽는 쪽(Codex)이 한글을 깨뜨리지 않게
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    stage = argv[0] if argv else ""
    if stage == "all":
        stage = "15"
    if stage == "10-0":
        sys.path.insert(0, str(CHECKS))
        from check_env import main as check_env

        ok = check_env() == 0
    elif stage in STAGES or stage == "network":
        ok = run_tests(stage)
    else:
        print("사용법: uv run --no-project --python 3.12 checks/run_check.py <10-0~10-7|12|13|15|all|network>")
        return 2
    print(f"CHECK_OK {stage}" if ok else f"CHECK_FAIL {stage}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
