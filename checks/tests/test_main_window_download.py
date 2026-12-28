from pathlib import Path

from tests.conftest import load_fixture
from ytdown.formats import parse_info
from ytdown.jobs import JobKind, JobQueue
from ytdown.osutil import reveal_command
from ytdown.settings import Settings
from ytdown.ui.main_window import MainWindow
from tests.conftest import make_window
from ytdown.osutil import no_window_flags


def test_reveal_command():
    assert reveal_command(Path("/a/b.mp4"), "darwin") == ["open", "-R", str(Path("/a/b.mp4"))]
    assert reveal_command(Path(r"C:\a\b.mp4"), "win32").startswith('explorer /select,"')


def test_download_disabled_until_info(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    assert not w.downloadButton.isEnabled()


def test_download_disabled_for_live(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    w.show_info(parse_info(load_fixture("info_live.json")))
    assert not w.downloadButton.isEnabled() and "라이브" in w.titleLabel.text()


def test_download_button_adds_job_with_settings(qtbot, fake_engine, tmp_path, ok_status):
    s = Settings(save_dir=str(tmp_path))
    q = JobQueue(fake_engine, s)
    w = MainWindow(engine_status=ok_status, queue=q, settings=s)
    qtbot.addWidget(w)
    w.show_info(parse_info(load_fixture("info_bbb.json")))
    w.resolutionCombo.setCurrentIndex(w.resolutionCombo.findData(1080))
    assert w.downloadButton.isEnabled()
    w.downloadButton.click()
    j = q.jobs()[0]
    assert j.kind is JobKind.VIDEO and j.height == 1080 and j.out_dir == tmp_path
    assert w.jobTable.model().rowCount() == 1
    assert str(tmp_path) in w.saveDirLabel.text()


def test_mp3_preset_hides_resolution(qtbot, fake_engine, tmp_path, ok_status):
    s = Settings(save_dir=str(tmp_path))
    q = JobQueue(fake_engine, s)
    w = MainWindow(engine_status=ok_status, queue=q, settings=s)
    qtbot.addWidget(w)
    w.show_info(parse_info(load_fixture("info_bbb.json")))
    w.presetCombo.setCurrentIndex(w.presetCombo.findData("mp3"))
    assert not w.resolutionCombo.isEnabled()
    w.downloadButton.click()
    assert q.jobs()[0].kind is JobKind.MP3


# 최종 검토에서 나온 문제를 막는 테스트
def test_windows_reveal_is_raw_command_line():
    assert reveal_command(Path(r"C:\a b\x.mp4"), "win32") == 'explorer /select,"C:\\a b\\x.mp4"'


def test_no_window_flags():
    assert no_window_flags("win32") == 0x08000000 and no_window_flags("darwin") == 0


def test_new_fetch_clears_previous_info(qtbot, fake_engine, tmp_path, ok_status):
    w, _ = make_window(qtbot, fake_engine, tmp_path, ok_status)
    w.show_info(parse_info(load_fixture("info_bbb.json")))
    w.urlEdit.setText("https://www.youtube.com/watch?v=other")
    w.fetchButton.click()
    assert w.current_info is None and not w.downloadButton.isEnabled()
