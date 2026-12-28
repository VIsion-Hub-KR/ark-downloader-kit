"""10-0 환경 확인. 각 항목을 `OK`, `주의`, `실패` 한 줄로 보여 준다. 실패가 없으면 0을 반환한다."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
MIN_FREE_GB = 5
UV_INSTALL = {
    "darwin": 'curl -LsSf https://astral.sh/uv/install.sh | sh',
    "win32": 'powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"',
}


def check_os() -> tuple[str, str]:
    if sys.platform == "darwin":
        ver = platform.mac_ver()[0] or "0"
        major = int(ver.split(".")[0])
        state = "OK" if major >= 12 else "실패"
        return state, f"macOS {ver} ({platform.machine()})" + ("" if major >= 12 else " · macOS 12 이상이 필요합니다")
    if sys.platform == "win32":
        build = sys.getwindowsversion().build
        state = "OK" if build >= 17763 else "실패"
        return state, f"Windows 빌드 {build}" + ("" if build >= 17763 else " · Windows 10 1809(빌드 17763) 이상이 필요합니다")
    return "실패", f"{sys.platform}는 지원하지 않습니다. Mac 또는 Windows가 필요합니다"


def check_uv() -> tuple[str, str]:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from run_check import find_uv

    uv = find_uv()
    if uv is None:
        return "실패", "uv가 없습니다. 설치 명령: " + UV_INSTALL.get(sys.platform, UV_INSTALL["darwin"])
    out = subprocess.run([uv, "--version"], capture_output=True, text=True).stdout.strip()
    return "OK", out or uv


def check_url(url: str) -> tuple[str, str]:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=15):
            return "OK", f"{url} 연결됨"
    except Exception as e:  # 인증서·프록시·연결 오류를 모두 한 줄로 보여 준다
        return "실패", f"{url} 연결 안 됨 ({type(e).__name__}). 인터넷 연결을 확인하세요"


def check_space() -> tuple[str, str]:
    free = shutil.disk_usage(KIT).free / 1024**3
    state = "OK" if free >= MIN_FREE_GB else "실패"
    return state, f"남은 공간 {free:.0f}GB" + ("" if free >= MIN_FREE_GB else f" · {MIN_FREE_GB}GB 이상 비워 주세요")


def check_kit_path() -> tuple[str, str]:
    bad = [c for c in "[]*?" if c in str(KIT)]
    if bad:
        return "실패", f"키트 폴더 경로에 {' '.join(bad)} 문자가 있습니다. 15번(앱 파일로 묶기)의 앱 묶기가 실패합니다. 이런 문자가 없는 폴더로 옮기세요"
    return "OK", f"키트 폴더: {KIT}"


def windows_arm() -> bool:
    # x64 에뮬레이션 프로세스(예: SSH, x64 Python) 아래에서는 PROCESSOR_ARCHITECTURE가 AMD64로 보인다.
    # platform.machine()은 그때도 ARM64를 돌려준다(2026-11-28 Windows 11 ARM 가상 머신 확인).
    names = [platform.machine(), os.environ.get("PROCESSOR_ARCHITEW6432", ""), os.environ.get("PROCESSOR_ARCHITECTURE", "")]
    return any(n.upper() == "ARM64" for n in names)


def check_windows_extras() -> list[tuple[str, str]]:
    out = []
    if windows_arm():
        out.append(("주의", "ARM Windows입니다. 10-1 단계에서 x64 Python으로 환경을 만듭니다: "
                           "uv venv --python cpython-3.12-windows-x86_64-none"))
    name = os.environ.get("USERNAME", "")
    if not name.isascii() or not str(Path.home()).isascii():
        out.append(("주의", f"Windows 사용자 이름에 영어가 아닌 문자가 있습니다({name}). "
                           "스토어판 Codex가 실행되지 않는다는 보고가 있습니다. 문제가 생기면 영어 이름 계정을 쓰세요"))
    return out


def main() -> int:
    rows = [("운영체제", *check_os()), ("uv", *check_uv()), ("키트 위치", *check_kit_path()), ("저장 공간", *check_space()),
            ("인터넷", *check_url("https://github.com")), ("인터넷", *check_url("https://www.youtube.com"))]
    if sys.platform == "win32":
        rows += [("Windows", *r) for r in check_windows_extras()]
    for name, state, text in rows:
        print(f"{state:<3} {name}: {text}")
    return 1 if any(state == "실패" for _, state, _ in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
