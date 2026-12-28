from PySide6.QtWidgets import QPushButton

from tests.conftest import make_test_video
from ytdown.jobs import Job, JobKind, JobQueue, JobStatus
from ytdown.settings import Settings
from ytdown.ui.job_model import PROGRESS_COLUMN, ProgressDelegate
from ytdown.ui.main_window import MainWindow
from PySide6.QtCore import QMimeData, QUrl


def _window(qtbot, engine, status, tmp_path):
    s = Settings(save_dir=str(tmp_path))
    q = JobQueue(engine, s)
    w = MainWindow(engine_status=status, queue=q, settings=s)
    qtbot.addWidget(w)
    return w, q


def test_window_has_downloader_and_mp3_tabs(qtbot, fake_engine, ok_status, tmp_path):
    w, _ = _window(qtbot, fake_engine, ok_status, tmp_path)
    assert [w.mainTabs.tabText(i) for i in range(w.mainTabs.count())] == ["유튜브 다운로더", "to MP3"]
    assert w.mainTabs.widget(1) is w.mp3Tab
    assert w.findChild(QPushButton, "convertButton") is None
    for name in ("convertTable", "addFilesButton", "convertOpenFolderButton", "convertCancelButton"):
        assert w.mp3Tab.findChild(object, name) is not None, name
    assert w.mp3Tab.acceptDrops()
    assert isinstance(w.mp3Tab.convertTable.itemDelegateForColumn(PROGRESS_COLUMN), ProgressDelegate)


def test_each_tab_lists_only_its_jobs(qtbot, fake_engine, ok_status, tmp_path):
    w, q = _window(qtbot, fake_engine, ok_status, tmp_path)
    q.restore([Job(kind=JobKind.VIDEO, title="v", height=1080, status=JobStatus.DONE),
               Job(kind=JobKind.CONVERT_MP3, title="c.mp4", status=JobStatus.DONE)])
    assert w.jobTable.model().rowCount() == 1
    assert w.jobTable.model().job_at(0).title == "v"
    assert w.mp3Tab.convertTable.model().rowCount() == 1
    assert w.mp3Tab.convertTable.model().job_at(0).title == "c.mp4"


def test_mp3_tab_converts_many_videos_at_once(qtbot, tmp_path, real_ffmpeg_engine, ok_status):
    w, q = _window(qtbot, real_ffmpeg_engine, ok_status, tmp_path)
    videos = [make_test_video(real_ffmpeg_engine.ffmpeg, tmp_path / f"v{i}.mp4") for i in range(3)]
    w.mp3Tab.add_files(videos)
    assert w.mp3Tab.convertTable.model().rowCount() == 3
    assert w.jobTable.model().rowCount() == 0
    qtbot.waitUntil(lambda: all(j.status is JobStatus.DONE for j in q.jobs()), timeout=30000)
    assert all((tmp_path / f"v{i}.mp3").exists() for i in range(3))


def test_files_dropped_on_window_go_to_mp3_tab(qtbot, fake_engine, ok_status, tmp_path):
    w, q = _window(qtbot, fake_engine, ok_status, tmp_path)
    (tmp_path / "a.txt").write_text("x")
    w.add_files_for_conversion([tmp_path / "a.txt"])
    assert w.mainTabs.currentWidget() is w.mp3Tab
    assert w.mp3Tab.convertTable.model().rowCount() == 1


# 최종 검토에서 나온 문제를 막는 테스트
def test_internal_drop_is_ignored(qtbot, ok_status, tmp_path):
    w = MainWindow(engine_status=ok_status)
    qtbot.addWidget(w)
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(tmp_path / "a.mp4"))])
    assert w.accepts_drop(mime, source=None) and not w.accepts_drop(mime, source=w.mp3Tab.convertTable)
