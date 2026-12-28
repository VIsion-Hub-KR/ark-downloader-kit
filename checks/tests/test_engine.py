import os
import re
import sys
import zipfile
from datetime import date

import pytest

from ytdown.engine import (
    YTDLP_URLS,
    EnginePaths,
    EngineStatus,
    ensure_ffmpeg,
    find_engine,
    install_ytdlp,
    is_outdated,
    ytdlp_filename,
    ytdlp_version,
)


def zip_fetch(script: bytes, exe: str = "yt-dlp_macos"):
    """yt-dlp 공식 zip과 같은 구조(<exe> + _internal/)를 만드는 가짜 받기 함수."""
    got = {}

    def fetch(url, dest):
        got["url"] = url
        with zipfile.ZipFile(dest, "w") as z:
            z.writestr(exe, script)
            z.writestr("_internal/lib.txt", "x")

    fetch.got = got
    return fetch


SCRIPT = b"#!/bin/sh\necho 2026.11.23\n"

# 가짜 엔진은 sh 스크립트라 Windows에서 실행되지 않는다. Windows는 test_real_install_and_version(네트워크)으로 확인한다.
posix_fake_engine = pytest.mark.skipif(sys.platform == "win32", reason="가짜 엔진(sh 스크립트)은 Windows에서 실행되지 않습니다")


def test_find_engine_empty_dir(tmp_path):
    s = find_engine(tmp_path)
    assert not s.ok and "yt-dlp" in s.missing and s.ytdlp is None


def test_install_ytdlp_unzips_onedir_build_and_marks_executable(tmp_path):
    fetch = zip_fetch(SCRIPT)
    p = install_ytdlp(tmp_path, "darwin", fetch=fetch)
    assert fetch.got["url"].endswith("/yt-dlp_macos.zip") and p.name == "yt-dlp_macos"
    assert os.access(p, os.X_OK) and (p.parent / "_internal" / "lib.txt").exists()


def test_reinstall_replaces_old_files(tmp_path):
    install_ytdlp(tmp_path, "darwin", fetch=zip_fetch(SCRIPT))
    stale = tmp_path / "ytdlp" / "_internal" / "old.txt"
    stale.write_text("old")
    install_ytdlp(tmp_path, "darwin", fetch=zip_fetch(SCRIPT))
    assert not stale.exists() and (tmp_path / "ytdlp" / "yt-dlp_macos").is_file()


def test_windows_filename_and_url():
    assert ytdlp_filename("win32") == "yt-dlp.exe" and YTDLP_URLS["win32"].endswith("/yt-dlp_win.zip")


def test_ensure_ffmpeg_copies_with_plain_name(tmp_path):
    src = tmp_path / "ffmpeg-macos-aarch64-v9.0"
    src.write_bytes(b"x" * 10)
    out = ensure_ffmpeg(tmp_path / "engine", source=src)
    assert out.name in ("ffmpeg", "ffmpeg.exe") and out.read_bytes() == b"x" * 10


@posix_fake_engine
def test_find_engine_complete_after_install(tmp_path):
    install_ytdlp(tmp_path, "darwin", fetch=zip_fetch(SCRIPT))
    src = tmp_path / "src-ffmpeg"
    src.write_bytes(b"x")
    ensure_ffmpeg(tmp_path, source=src, platform="darwin")
    s = find_engine(tmp_path, "darwin")
    assert s.ok and s.missing == [] and s.ytdlp_version == "2026.11.23"
    assert isinstance(s.paths(), EnginePaths) and s.paths().ytdlp_cmd == [str(s.ytdlp)]


@pytest.mark.parametrize("v,today,exp", [
    ("2026.11.23", date(2026, 11, 28), False),
    ("2026.08.19", date(2026, 11, 28), True),
    ("2026.11.23.1", date(2027, 3, 1), True),
    ("garbage", date(2026, 1, 1), False),
])
def test_is_outdated(v, today, exp):
    assert is_outdated(v, today) is exp


def test_engine_status_not_ok_has_no_paths():
    s = EngineStatus(None, None, None, None, ["yt-dlp", "ffmpeg", "deno"])
    with pytest.raises(RuntimeError):
        s.paths()


@pytest.mark.network
def test_real_install_and_version(tmp_path):
    p = install_ytdlp(tmp_path)
    assert re.match(r"^\d{4}\.\d{2}\.\d{2}", ytdlp_version([str(p)]))


@posix_fake_engine
def test_slow_version_check_still_counts_as_present(tmp_path):
    install_ytdlp(tmp_path, "darwin", fetch=zip_fetch(b"#!/bin/sh\nsleep 2\necho 2026.11.23\n"))
    s = find_engine(tmp_path, "darwin", version_timeout=0.5)
    assert s.ytdlp is not None and "yt-dlp" not in s.missing and s.ytdlp_version is None


def test_broken_ytdlp_counts_as_missing(tmp_path):
    install_ytdlp(tmp_path, "darwin", fetch=zip_fetch(b"#!/bin/sh\nexit 3\n"))
    assert "yt-dlp" in find_engine(tmp_path, "darwin").missing


def test_download_file_uses_os_trust_store(tmp_path, monkeypatch):
    # Windows 가상 머신(2026-11-28): 새 Windows는 인증서 저장소에 GitHub 루트 인증서가 아직 없어
    # 기본 SSL 확인이 CERTIFICATE_VERIFY_FAILED로 실패했다. 운영체제 방식(truststore)으로 확인한다.
    import io

    import truststore

    import ytdown.engine as engine

    seen = {}

    def fake_urlopen(url, timeout=None, context=None):
        seen["context"] = context
        return io.BytesIO(b"zip")

    monkeypatch.setattr(engine.urllib.request, "urlopen", fake_urlopen)
    engine.download_file("https://example.invalid/x.zip", tmp_path / "x.zip")
    assert isinstance(seen["context"], truststore.SSLContext) and (tmp_path / "x.zip").read_bytes() == b"zip"
