from ytdown.errors import ErrorKind
from ytdown.jobs import Job, JobKind, JobQueue, JobStatus
from ytdown.settings import Settings


def run_one(qtbot, engine, tmp_path, kind=JobKind.VIDEO, **kw):
    q = JobQueue(engine, Settings(save_dir=str(tmp_path)))
    seen = []
    q.job_updated.connect(lambda jid: seen.append(q.get(jid).percent))
    jid = q.add(Job(kind=kind, title="t", url="U", height=1080 if kind is JobKind.VIDEO else None,
                    out_dir=tmp_path, **kw))
    with qtbot.waitSignal(q.job_finished, timeout=15000):
        pass
    return q.get(jid), seen


def test_video_job_runs_to_done(qtbot, fake_engine, tmp_path):
    j, _ = run_one(qtbot, fake_engine, tmp_path)
    assert j.status is JobStatus.DONE and j.percent == 100.0 and j.out_path.exists()


def test_video_progress_is_two_parts(qtbot, fake_engine, tmp_path):
    j, seen = run_one(qtbot, fake_engine, tmp_path)
    assert j.parts == 2 and any(abs(p - 50.0) <= 1 for p in seen) and any(abs(p - 75.0) <= 1 for p in seen)


def test_mp3_job_uses_bitrate(qtbot, fake_engine, tmp_path):
    j, _ = run_one(qtbot, fake_engine, tmp_path, kind=JobKind.MP3)
    import json
    args = json.loads((tmp_path / "args.json").read_text(encoding="utf-8"))
    assert j.status is JobStatus.DONE and j.out_path.suffix == ".mp3" and "192K" in args


def test_failed_job_classified(qtbot, fake_engine, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_FAIL", "bot")
    j, _ = run_one(qtbot, fake_engine, tmp_path)
    assert j.status is JobStatus.FAILED and j.error_kind is ErrorKind.BOT_CHECK and "not a bot" in j.error_text


def test_one_at_a_time(qtbot, fake_engine, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLEEP", "1")
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path), concurrency=1))
    ids = [q.add(Job(kind=JobKind.MP3, title=str(i), url="U", out_dir=tmp_path / str(i))) for i in range(2)]
    qtbot.wait(300)
    assert [q.get(i).status for i in ids] == [JobStatus.RUNNING, JobStatus.QUEUED]


def test_shutdown_kills_running(qtbot, fake_engine, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLEEP", "5")
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path)))
    jid = q.add(Job(kind=JobKind.MP3, title="t", url="U", out_dir=tmp_path))
    qtbot.wait(300)
    q.shutdown()
    assert q.get(jid).status is JobStatus.CANCELED and not q._procs


import pytest

from tests.conftest import ZOO
from pathlib import Path
from tests.conftest import BBB
from ytdown.engine import EnginePaths
from ytdown.errors import classify
from ytdown.info_fetcher import InfoFetcher


@pytest.mark.network
def test_real_mp3_job(qtbot, real_engine, tmp_path):
    q = JobQueue(real_engine, Settings(save_dir=str(tmp_path)))
    jid = q.add(Job(kind=JobKind.MP3, title="zoo", url=ZOO, out_dir=tmp_path))
    with qtbot.waitSignal(q.job_finished, timeout=120000):
        pass
    j = q.get(jid)
    assert j.status is JobStatus.DONE, j.error_text
    assert j.out_path.suffix == ".mp3" and j.out_path.stat().st_size > 100_000


# 최종 검토에서 나온 문제를 막는 테스트
def test_engine_failed_to_start_fails_job_and_fetch(qtbot, tmp_path, fake_engine):
    broken = EnginePaths([str(tmp_path / "no-such-yt-dlp")], fake_engine.ffmpeg, Path("deno"))
    q = JobQueue(broken, Settings(save_dir=str(tmp_path)))
    jid = q.add(Job(kind=JobKind.MP3, title="t", url="U", out_dir=tmp_path))
    qtbot.waitUntil(lambda: q.get(jid).status is JobStatus.FAILED, timeout=5000)
    assert q.get(jid).error_kind is ErrorKind.ENGINE_MISSING
    f = InfoFetcher(broken)
    with qtbot.waitSignal(f.failed, timeout=5000) as sig:
        f.fetch(BBB)
    assert classify(sig.args[0]) is ErrorKind.ENGINE_MISSING
