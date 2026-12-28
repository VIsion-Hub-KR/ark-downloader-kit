from pathlib import Path

from tests.conftest import make_test_video
from ytdown.jobs import Job, JobKind, JobQueue, JobStatus
from ytdown.settings import Settings
from ytdown.ui.job_model import JobTableModel
from ytdown.ui.main_window import MainWindow
from PySide6.QtCore import Qt


def test_done_row_mime_has_file_url(qtbot, fake_engine, tmp_path):
    out = tmp_path / "a.mp4"
    out.write_bytes(b"x")
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path)))
    q.restore([Job(kind=JobKind.VIDEO, title="a", height=1080, out_path=out, status=JobStatus.DONE),
               Job(kind=JobKind.MP3, title="b", status=JobStatus.FAILED)])
    m = JobTableModel(q)
    assert m.flags(m.index(0, 0)) & Qt.ItemIsDragEnabled
    assert not m.flags(m.index(1, 0)) & Qt.ItemIsDragEnabled
    urls = m.mimeData([m.index(0, 0), m.index(0, 1)]).urls()
    assert [Path(u.toLocalFile()) for u in urls] == [out]


def test_dropped_files_become_conversions(qtbot, tmp_path, real_ffmpeg_engine, ok_status):
    v = make_test_video(real_ffmpeg_engine.ffmpeg, tmp_path / "drop.mp4")
    s = Settings(save_dir=str(tmp_path))
    q = JobQueue(real_ffmpeg_engine, s)
    w = MainWindow(engine_status=ok_status, queue=q, settings=s)
    qtbot.addWidget(w)
    assert w.acceptDrops()
    w.add_files_for_conversion([v])
    qtbot.waitUntil(lambda: q.jobs() and q.jobs()[0].status is JobStatus.DONE, timeout=20000)
    assert (tmp_path / "drop.mp3").exists()


def test_convert_button_uses_selected_done_videos(qtbot, tmp_path, real_ffmpeg_engine, ok_status):
    v = make_test_video(real_ffmpeg_engine.ffmpeg, tmp_path / "sel.mp4")
    s = Settings(save_dir=str(tmp_path))
    q = JobQueue(real_ffmpeg_engine, s)
    q.restore([Job(kind=JobKind.VIDEO, title="sel", height=1080, out_path=v, status=JobStatus.DONE)])
    w = MainWindow(engine_status=ok_status, queue=q, settings=s)
    qtbot.addWidget(w)
    w.jobTable.selectRow(0)
    assert w.convertButton.isEnabled()
    w.convertButton.click()
    qtbot.waitUntil(lambda: (tmp_path / "sel.mp3").exists() and q.jobs()[-1].status is JobStatus.DONE,
                    timeout=20000)
