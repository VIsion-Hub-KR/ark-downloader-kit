from pathlib import Path

from ytdown.cookies import (
    chrome_local_state_path,
    chrome_profiles,
    firefox_profiles,
    firefox_profiles_ini,
    supported_browsers,
)
from tests.conftest import BBB, FIXTURES, make_window

FIX = Path(__file__).resolve().parent / "fixtures"


def test_chrome_profiles():
    assert chrome_profiles(FIX / "chrome_local_state.json") == [("Default", "개인"), ("Profile 1", "업무")]


def test_chrome_profiles_missing_file(tmp_path):
    assert chrome_profiles(tmp_path / "none") == []


def test_firefox_profiles():
    assert firefox_profiles(FIX / "firefox_profiles.ini") == [
        (str(FIX / "Profiles/abcd1234.default-release"), "default-release")]


def test_paths(tmp_path):
    assert chrome_local_state_path("darwin", tmp_path, {}) == tmp_path / "Library/Application Support/Google/Chrome/Local State"
    assert chrome_local_state_path("win32", tmp_path, {"LOCALAPPDATA": str(tmp_path / "L")}) == tmp_path / "L/Google/Chrome/User Data/Local State"
    assert firefox_profiles_ini("win32", tmp_path, {"APPDATA": str(tmp_path / "R")}) == tmp_path / "R/Mozilla/Firefox/profiles.ini"


def test_supported_browsers():
    assert supported_browsers("darwin") == ["chrome"] and supported_browsers("win32") == ["firefox"]


# 최종 검토에서 나온 문제를 막는 테스트
def test_fetch_bot_check_shows_reason_and_login_retry(qtbot, fake_engine, tmp_path, ok_status, monkeypatch):
    monkeypatch.setenv("FAKE_FAIL", "bot")
    w, q = make_window(qtbot, fake_engine, tmp_path, ok_status, cookie_browser="chrome", cookie_profile="Default")
    w.urlEdit.setText(BBB)
    with qtbot.waitSignal(w.info_fetcher.failed, timeout=10000):
        w.fetchButton.click()
    assert "봇 확인" in w.titleLabel.text() and w.retryLoginButton.isEnabled()
    monkeypatch.delenv("FAKE_FAIL")
    with qtbot.waitSignal(w.info_fetcher.info_ready, timeout=10000):
        w.retryLoginButton.click()
    assert "--cookies-from-browser" in w.info_fetcher.last_args
    w.downloadButton.click()
    assert q.jobs()[0].use_cookies


def test_firefox_relative_profile_becomes_absolute():
    [(path, name)] = firefox_profiles(FIXTURES / "firefox_profiles.ini")
    assert Path(path).is_absolute() and path.endswith("abcd1234.default-release") and name == "default-release"
