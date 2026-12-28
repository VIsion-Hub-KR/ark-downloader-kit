import json
import time

from ytdown.jobs import PLAYLIST_GAP_SECONDS, Job, JobKind, JobQueue, JobStatus
from ytdown.settings import Settings
from ytdown.ui.main_window import MainWindow


def mp3(tmp_path, name, **kw):
    return Job(kind=JobKind.MP3, title=name, url="U", out_dir=tmp_path / name, **kw)


def test_concurrency_three(qtbot, fake_engine, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLEEP", "2")
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path)))
    ids = [q.add(mp3(tmp_path, str(i))) for i in range(5)]
    qtbot.wait(500)
    assert sum(q.get(i).status is JobStatus.RUNNING for i in ids) == 3


def test_set_concurrency_starts_more(qtbot, fake_engine, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLEEP", "2")
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path), concurrency=1))
    ids = [q.add(mp3(tmp_path, str(i))) for i in range(3)]
    q.set_concurrency(2)
    qtbot.wait(300)
    assert sum(q.get(i).status is JobStatus.RUNNING for i in ids) == 2


def test_cancel_marks_canceled_and_removes_part(qtbot, fake_engine, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLEEP", "5")
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path)))
    jid = q.add(mp3(tmp_path, "a"))
    qtbot.waitUntil(lambda: bool(list((tmp_path / "a").glob("*.part"))) and q.get(jid).percent > 0, timeout=5000)
    q.cancel(jid)
    assert q.get(jid).status is JobStatus.CANCELED and list((tmp_path / "a").glob("*.part")) == []


def test_cancel_queued_job(qtbot, fake_engine, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLEEP", "2")
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path), concurrency=1))
    q.add(mp3(tmp_path, "a"))
    second = q.add(mp3(tmp_path, "b"))
    q.cancel(second)
    assert q.get(second).status is JobStatus.CANCELED


def test_retry_creates_new_job_with_cookies(qtbot, fake_engine, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_FAIL", "bot")
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path), cookie_browser="chrome", cookie_profile="Default"))
    failed = q.add(mp3(tmp_path, "a"))
    with qtbot.waitSignal(q.job_finished, timeout=10000):
        pass
    monkeypatch.delenv("FAKE_FAIL")
    new = q.retry(failed, use_cookies=True)
    with qtbot.waitSignal(q.job_finished, timeout=10000):
        pass
    assert new != failed and q.get(new).use_cookies and q.get(new).status is JobStatus.DONE
    args = json.loads((tmp_path / "a" / "args.json").read_text(encoding="utf-8"))
    assert args[args.index("--cookies-from-browser") + 1] == "chrome:Default"


def test_playlist_batch_gap(qtbot, fake_engine, tmp_path):
    starts = {}
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path)), batch_gap=0.6)
    q.job_updated.connect(lambda jid: starts.setdefault(jid, time.monotonic())
                          if q.get(jid).status is JobStatus.RUNNING else None)
    ids = [q.add(mp3(tmp_path, str(i), batch_id="B")) for i in range(3)]
    qtbot.waitUntil(lambda: all(q.get(i).status is JobStatus.DONE for i in ids), timeout=15000)
    times = [starts[i] for i in ids]
    assert all(b - a >= 0.55 for a, b in zip(times, times[1:]))
    assert PLAYLIST_GAP_SECONDS == 5


class FakeNotifier:
    def __init__(self):
        self.calls = []

    def notify(self, title, body):
        self.calls.append((title, body))


def test_notification_on_finish(qtbot, fake_engine, tmp_path, ok_status):
    n = FakeNotifier()
    s = Settings(save_dir=str(tmp_path))
    q = JobQueue(fake_engine, s)
    w = MainWindow(engine_status=ok_status, queue=q, settings=s, notifier=n)
    qtbot.addWidget(w)
    q.add(mp3(tmp_path, "t"))
    with qtbot.waitSignal(q.job_finished, timeout=10000):
        pass
    assert n.calls == [("다운로드 완료", "t")]


# 최종 검토에서 나온 문제를 막는 테스트
def test_unwritable_save_dir_fails_only_that_job(qtbot, fake_engine, tmp_path):
    blocker = tmp_path / "file.txt"
    blocker.write_text("x")
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path)))
    bad = q.add(Job(kind=JobKind.MP3, title="bad", url="U", out_dir=blocker / "sub"))
    good = q.add(Job(kind=JobKind.MP3, title="good", url="U", out_dir=tmp_path / "ok"))
    qtbot.waitUntil(lambda: q.get(good).status is JobStatus.DONE, timeout=10000)
    assert q.get(bad).status is JobStatus.FAILED and "저장 폴더" in q.get(bad).error_text


def test_retry_without_out_dir_uses_save_dir(qtbot, fake_engine, tmp_path):
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path / "save")))
    old = Job(kind=JobKind.MP3, title="x", url="U", status=JobStatus.CANCELED)
    q.restore([old])
    new = q.retry(old.id)
    assert q.get(new).out_dir == tmp_path / "save"


def test_duplicate_active_job_ignored(qtbot, fake_engine, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLEEP", "1")
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path)))
    a = q.add(Job(kind=JobKind.VIDEO, title="t", url="U", height=1080, out_dir=tmp_path))
    b = q.add(Job(kind=JobKind.VIDEO, title="t", url="U", height=1080, out_dir=tmp_path))
    assert a == b and len(q.jobs()) == 1
