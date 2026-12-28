import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest


def pytest_addoption(parser):
    parser.addoption("--run-network", action="store_true", help="인터넷이 필요한 테스트 실행")
    parser.addoption("--run-slow", action="store_true", help="오래 걸리는 테스트 실행")


def pytest_collection_modifyitems(config, items):
    for item in items:
        if "network" in item.keywords and not config.getoption("--run-network"):
            item.add_marker(pytest.mark.skip(reason="--run-network 필요"))
        if "slow" in item.keywords and not config.getoption("--run-slow"):
            item.add_marker(pytest.mark.skip(reason="--run-slow 필요"))


import json
import sys
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures"
FAKE_YTDLP = Path(__file__).resolve().parent / "fakes" / "fake_ytdlp.py"
# 앱 폴더. 키트의 확인 테스트는 app/ 밖(checks/tests)에 있어 run_check.py가 이 값을 넘긴다.
APP_ROOT = Path(os.environ.get("YTDOWN_APP_ROOT") or Path(__file__).resolve().parent.parent)


def load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def fake_engine():
    import imageio_ffmpeg

    from ytdown.engine import EnginePaths

    return EnginePaths([sys.executable, str(FAKE_YTDLP)], Path(imageio_ffmpeg.get_ffmpeg_exe()), Path("deno"))


BBB = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
ZOO = "https://www.youtube.com/watch?v=jNQXAC9IVRw"


@pytest.fixture(scope="session")
def real_engine():
    """실제 엔진. 앱 데이터 폴더의 엔진을 쓰고, 없으면 받는다(네트워크 테스트 전용)."""
    from ytdown.engine import ensure_ffmpeg, find_engine, install_ytdlp
    from ytdown.paths import engine_dir

    ed = engine_dir()
    status = find_engine(ed)
    if "yt-dlp" in status.missing:
        install_ytdlp(ed)
    ensure_ffmpeg(ed)
    return find_engine(ed).paths()



@pytest.fixture(autouse=True)
def _stop_queues():
    """테스트가 끝날 때 남은 엔진 프로세스를 멈춘다(지워진 대기열로 신호가 가지 않게)."""
    yield
    import gc

    try:
        from ytdown.jobs import JobQueue
    except ImportError:  # 키트 10-1·10-2에는 대기열이 아직 없다
        return

    for obj in gc.get_objects():
        if isinstance(obj, JobQueue):
            try:
                obj.shutdown()
            except RuntimeError:
                pass


@pytest.fixture
def ok_status():
    from ytdown.engine import EngineStatus

    return EngineStatus(Path("/y"), "2026.11.23", Path("/f"), Path("/d"), [])


@pytest.fixture(scope="session")
def real_ffmpeg_engine(tmp_path_factory):
    """인터넷 없이 쓰는 엔진: yt-dlp는 가짜, ffmpeg는 진짜(imageio-ffmpeg)."""
    from ytdown.engine import EnginePaths, ensure_ffmpeg

    ff = ensure_ffmpeg(tmp_path_factory.mktemp("engine"))
    return EnginePaths([sys.executable, str(FAKE_YTDLP)], ff, Path("deno"))


def make_test_video(ffmpeg: Path, dest: Path, seconds: int = 2) -> Path:
    import subprocess

    subprocess.run([str(ffmpeg), "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"testsrc=duration={seconds}:size=320x240:rate=25",
                    "-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}",
                    "-c:v", "libx264", "-c:a", "aac", "-shortest", str(dest)], check=True)
    return dest


def make_window(qtbot, engine, tmp_path, status, **settings):
    """대기열과 정보 조회가 연결된 창."""
    from ytdown.info_fetcher import InfoFetcher
    from ytdown.jobs import JobQueue
    from ytdown.settings import Settings
    from ytdown.ui.main_window import MainWindow

    s = Settings(save_dir=str(tmp_path), **settings)
    q = JobQueue(engine, s)
    w = MainWindow(engine_status=status, info_fetcher=InfoFetcher(engine), queue=q, settings=s)
    qtbot.addWidget(w)
    return w, q
