from ytdown.errors import ErrorKind
from ytdown.jobs import Job, JobKind, JobQueue, JobStatus
from ytdown.settings import Settings
from ytdown.ui.main_window import MainWindow
from ytdown.ui.settings_dialog import SettingsDialog


def test_settings_dialog_roundtrip(qtbot):
    d = SettingsDialog(Settings(save_dir="/x"), platform="darwin")
    qtbot.addWidget(d)
    d.bitrateCombo.setCurrentText("320")
    d.concurrencySpin.setValue(5)
    d.compatCheck.setChecked(True)
    r = d.result_settings()
    assert (r.mp3_bitrate, r.concurrency, r.compat_transcode, r.save_dir) == (320, 5, True, "/x")


def test_keychain_note_on_mac_browser(qtbot):
    d = SettingsDialog(Settings(save_dir="/x"), platform="darwin")
    qtbot.addWidget(d)
    d.browserCombo.setCurrentIndex(d.browserCombo.findData("chrome"))
    assert d.keychainNote.isVisibleTo(d) and "키체인" in d.keychainNote.text()
    assert d.result_settings().cookie_browser == "chrome"


def test_retry_login_without_browser_opens_settings(qtbot, fake_engine, tmp_path, ok_status):
    s = Settings(save_dir=str(tmp_path))
    q = JobQueue(fake_engine, s)
    q.restore([Job(kind=JobKind.MP3, title="t", url="U", out_dir=tmp_path, status=JobStatus.FAILED,
                   error_kind=ErrorKind.BOT_CHECK)])
    w = MainWindow(engine_status=ok_status, queue=q, settings=s)
    qtbot.addWidget(w)
    w.jobTable.selectRow(0)
    w.retryLoginButton.click()
    assert w.settings_dialog is not None and len(q.jobs()) == 1


def test_retry_login_with_browser_adds_cookie_job(qtbot, fake_engine, tmp_path, ok_status):
    s = Settings(save_dir=str(tmp_path), cookie_browser="chrome")
    q = JobQueue(fake_engine, s)
    q.restore([Job(kind=JobKind.MP3, title="t", url="U", out_dir=tmp_path, status=JobStatus.FAILED,
                   error_kind=ErrorKind.BOT_CHECK)])
    w = MainWindow(engine_status=ok_status, queue=q, settings=s)
    qtbot.addWidget(w)
    w.jobTable.selectRow(0)
    w.retryLoginButton.click()
    assert len(q.jobs()) == 2 and q.jobs()[1].use_cookies
