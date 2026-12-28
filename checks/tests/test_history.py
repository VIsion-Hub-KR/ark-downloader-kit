from pathlib import Path

from ytdown.history import HistoryEntry, entry_from_job, job_from_entry, load_history, save_history
from ytdown.jobs import Job, JobKind, JobQueue, JobStatus
from ytdown.settings import Settings
from ytdown.ui.job_model import JobTableModel


def entry(i):
    return HistoryEntry(job_id=str(i), kind="mp3", title=f"t{i}", url="U", height=None,
                        status="done", out_path=f"/o/{i}.mp3", created_at="2026-11-28T10:00:00")


def test_history_roundtrip_and_limit(tmp_path):
    save_history([entry(i) for i in range(600)], tmp_path / "h.json")
    got = load_history(tmp_path / "h.json")
    assert len(got) == 500 and got[-1].job_id == "599" and got[0].job_id == "100"


def test_history_corrupt_file_is_backed_up(tmp_path):
    p = tmp_path / "h.json"
    p.write_text("{oops")
    assert load_history(p) == [] and (tmp_path / "h.json.bak").exists()


def test_job_entry_conversion():
    j = Job(kind=JobKind.VIDEO, title="x", url="U", height=1080, out_dir=Path("/o"),
            out_path=Path("/o/x.mp4"), status=JobStatus.DONE)
    back = job_from_entry(entry_from_job(j))
    assert (back.kind, back.title, back.height, back.status, back.out_path, back.id) == (
        JobKind.VIDEO, "x", 1080, JobStatus.DONE, Path("/o/x.mp4"), j.id)


def test_restore_shows_rows_without_running(qtbot, fake_engine, tmp_path):
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path)))
    model = JobTableModel(q)
    q.restore([job_from_entry(entry(1)), job_from_entry(entry(2))])
    assert model.rowCount() == 2 and all(j.status is JobStatus.DONE for j in q.jobs())


def test_save_queue_history_keeps_terminal_and_updates_same_id(tmp_path):
    from ytdown.history import save_queue_history

    done = Job(kind=JobKind.MP3, title="a", url="U", status=JobStatus.DONE, out_path=Path("/o/a.mp3"))
    running = Job(kind=JobKind.MP3, title="b", url="U", status=JobStatus.RUNNING)
    prev = [entry(1)]
    got = save_queue_history([done, running], prev, tmp_path / "h.json")
    assert [e.job_id for e in got] == ["1", done.id]
    done.status = JobStatus.FAILED
    got = save_queue_history([done], got, tmp_path / "h.json")
    assert [e.status for e in got] == ["done", "failed"] and len(load_history(tmp_path / "h.json")) == 2


# 최종 검토에서 나온 문제를 막는 테스트
def test_history_keeps_out_dir_and_src(tmp_path):
    j = Job(kind=JobKind.CONVERT_MP3, title="x", src_path=tmp_path / "a.mp4", out_dir=tmp_path,
            status=JobStatus.FAILED)
    back = job_from_entry(entry_from_job(j))
    assert back.out_dir == tmp_path and back.src_path == tmp_path / "a.mp4"


def test_history_keeps_korean_and_emoji_title(tmp_path):
    # Windows 기본 인코딩(cp949)은 이모지를 쓰지 못한다. 기록 파일은 UTF-8로 읽고 쓴다.
    e = entry(1)
    e.title = "한글 제목 🎵"
    save_history([e], tmp_path / "h.json")
    assert load_history(tmp_path / "h.json")[0].title == "한글 제목 🎵"
    (tmp_path / "h.json").read_bytes().decode("utf-8")
