from datetime import date
from pathlib import Path

from tests.test_engine import SCRIPT, posix_fake_engine, zip_fetch
from ytdown.engine import EngineStatus, find_engine
from ytdown.engine_worker import EngineWorker
from ytdown.errors import ErrorKind
from ytdown.jobs import Job, JobKind, JobQueue, JobStatus
from ytdown.settings import Settings
from ytdown.ui.main_window import MainWindow
from tests.conftest import BBB, make_window

OK = EngineStatus(Path("/y"), "2026.11.23", Path("/f"), Path("/d"), [])


def test_engine_missing_banner(qtbot, tmp_path):
    w = MainWindow(engine_status=find_engine(tmp_path))
    qtbot.addWidget(w)
    assert w.engineLabel.text().startswith("엔진 없음") and not w.downloadButton.isEnabled()
    assert not w.fetchButton.isEnabled()


def test_ok_label(qtbot, fake_engine):
    from ytdown.info_fetcher import InfoFetcher

    w = MainWindow(engine_status=OK, info_fetcher=InfoFetcher(fake_engine), today=date(2026, 11, 28))
    qtbot.addWidget(w)
    assert w.engineLabel.text() == "엔진: yt-dlp 2026.11.23 ✓" and w.fetchButton.isEnabled()


def test_outdated_label(qtbot):
    st = EngineStatus(Path("/y"), "2026.08.19", Path("/f"), Path("/d"), [])
    w = MainWindow(engine_status=st, today=date(2026, 11, 28))
    qtbot.addWidget(w)
    assert "업데이트 권장" in w.engineLabel.text()


def _failed_window(qtbot, fake_engine, tmp_path, monkeypatch, fail):
    monkeypatch.setenv("FAKE_FAIL", fail)
    s = Settings(save_dir=str(tmp_path))
    q = JobQueue(fake_engine, s)
    w = MainWindow(engine_status=OK, queue=q, settings=s)
    qtbot.addWidget(w)
    q.add(Job(kind=JobKind.MP3, title="t", url="U", out_dir=tmp_path))
    with qtbot.waitSignal(q.job_finished, timeout=10000):
        pass
    w.jobTable.selectRow(0)
    return w, q


def test_bot_check_enables_login_retry(qtbot, fake_engine, tmp_path, monkeypatch):
    w, q = _failed_window(qtbot, fake_engine, tmp_path, monkeypatch, "bot")
    assert q.jobs()[0].error_kind is ErrorKind.BOT_CHECK
    assert w.retryLoginButton.isEnabled() and "로그인 상태로 다시 시도" in w.statusBar().currentMessage()


def test_outdated_highlights_update_button(qtbot, fake_engine, tmp_path, monkeypatch):
    w, q = _failed_window(qtbot, fake_engine, tmp_path, monkeypatch, "outdated")
    assert not w.retryLoginButton.isEnabled() and w.engineUpdateButton.property("highlight") is True


@posix_fake_engine
def test_worker_prepare_installs_missing(qtbot, tmp_path):
    src = tmp_path / "ffsrc"
    src.write_bytes(b"x")
    wk = EngineWorker(tmp_path / "engine", fetch=zip_fetch(SCRIPT), ffmpeg_source=src)
    with qtbot.waitSignal(wk.status_changed, timeout=10000) as sig:
        wk.prepare()
    assert sig.args[0].ok


@posix_fake_engine
def test_worker_update_reinstalls(qtbot, tmp_path):
    src = tmp_path / "ffsrc"
    src.write_bytes(b"x")
    fetch = zip_fetch(b"#!/bin/sh\necho 2026.12.01\n")
    wk = EngineWorker(tmp_path / "engine", fetch=fetch, ffmpeg_source=src)
    with qtbot.waitSignal(wk.status_changed, timeout=10000) as sig:
        wk.update()
    assert sig.args[0].ytdlp_version == "2026.12.01"


def test_worker_reports_failure(qtbot, tmp_path):
    def broken(url, dest):
        raise OSError("no network")

    wk = EngineWorker(tmp_path / "engine", fetch=broken, ffmpeg_source=tmp_path / "none")
    with qtbot.waitSignal(wk.failed, timeout=10000):
        wk.update()


# 최종 검토에서 나온 문제를 막는 테스트
def test_fetch_outdated_highlights_update(qtbot, fake_engine, tmp_path, ok_status, monkeypatch):
    monkeypatch.setenv("FAKE_FAIL", "outdated")
    w, _ = make_window(qtbot, fake_engine, tmp_path, ok_status)
    w.urlEdit.setText(BBB)
    with qtbot.waitSignal(w.info_fetcher.failed, timeout=10000):
        w.fetchButton.click()
    assert w.engineUpdateButton.property("highlight") is True and "엔진 업데이트" in w.titleLabel.text()


def test_engine_update_disabled_while_running(qtbot, fake_engine, tmp_path, ok_status, monkeypatch):
    monkeypatch.setenv("FAKE_SLEEP", "2")
    w, q = make_window(qtbot, fake_engine, tmp_path, ok_status)
    jid = q.add(Job(kind=JobKind.MP3, title="t", url="U", out_dir=tmp_path))
    qtbot.waitUntil(lambda: q.get(jid).status is JobStatus.RUNNING, timeout=5000)
    assert not w.engineUpdateButton.isEnabled()
    qtbot.waitUntil(lambda: q.get(jid).status is JobStatus.DONE, timeout=10000)
    assert w.engineUpdateButton.isEnabled()
