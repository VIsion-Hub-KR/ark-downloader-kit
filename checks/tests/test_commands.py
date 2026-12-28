import subprocess
from pathlib import Path

import pytest

from tests.conftest import BBB
from ytdown.commands import base_args, mp3_download_args, video_download_args, with_cookies
from ytdown.engine import EnginePaths
from ytdown.progress import Done, parse_line

ENG = EnginePaths(["/e/yt-dlp"], Path("/e/ffmpeg"), Path("/v/bin/deno"))


def flag_value(args, flag):
    return args[args.index(flag) + 1]


def test_base_args_engine_locations():
    a = base_args(ENG)
    assert a[:1] == ["--no-config"] and flag_value(a, "--js-runtimes") == f"deno:{Path('/v/bin/deno')}"
    assert flag_value(a, "--ffmpeg-location") == str(Path("/e")) and "--progress" in a


def test_video_args_core():
    a = video_download_args(ENG, "U", 1080, Path("/out"))
    assert a[0] == "/e/yt-dlp" and a[-1] == "U"
    assert flag_value(a, "--merge-output-format") == "mp4" and flag_value(a, "-P") == str(Path("/out"))
    assert flag_value(a, "-f").startswith("bv*[height=1080][vcodec^=avc1]")


def test_video_args_filename_safety():
    a = video_download_args(ENG, "U", 720, Path("/out"))
    assert "--windows-filenames" in a and "%(title).150B [%(id)s] (%(height)sp).%(ext)s" in a


def test_paths_with_spaces_and_korean_are_single_args():
    p = Path(r"C:\Users\홍길동\OneDrive\바탕 화면")
    a = mp3_download_args(ENG, "U", p, 192)
    assert str(p) in a


def test_mp3_args_bitrate():
    a = mp3_download_args(ENG, "U", Path("/o"), 320)
    assert flag_value(a, "--audio-quality") == "320K" and "-x" in a
    assert flag_value(a, "--audio-format") == "mp3" and "%(title).150B [%(id)s].%(ext)s" in a


def test_extra_args_go_before_url():
    a = video_download_args(ENG, "U", 1080, Path("/o"), extra=["--download-sections", "*0:00-0:05"])
    assert a[-3:] == ["--download-sections", "*0:00-0:05", "U"]


def test_with_cookies_inserts_before_url():
    assert with_cookies(["x", "U"], "chrome", "Profile 4") == ["x", "--cookies-from-browser", "chrome:Profile 4", "U"]
    assert with_cookies(["x", "U"], "firefox", None) == ["x", "--cookies-from-browser", "firefox", "U"]


@pytest.mark.network
def test_real_clip_parses_to_done(tmp_path, real_engine):
    a = video_download_args(real_engine, BBB, 1080, tmp_path, extra=["--download-sections", "*0:00-0:05"])
    # 엔진은 --encoding utf-8로 출력한다. Windows 기본 인코딩(cp949)이 아니라 UTF-8로 읽는다.
    out = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         timeout=300).stdout.splitlines()
    done = [parse_line(line) for line in out if line.startswith("YTDONE ")]
    assert done and done[-1].path.exists() and done[-1].path.suffix == ".mp4"
    assert any(line.startswith("YTDL ") for line in out)


# 최종 검토에서 나온 문제를 막는 테스트
def test_templates_include_video_id():
    assert any("[%(id)s]" in a for a in video_download_args(ENG, "U", 1080, Path("/o")))
    assert any("[%(id)s]" in a for a in mp3_download_args(ENG, "U", Path("/o"), 192))


def test_done_path_is_json_and_encoding_forced():
    a = video_download_args(ENG, "U", 1080, Path("/o"))
    assert "after_move:YTDONE %(filepath)j" in a and a[a.index("--encoding") + 1] == "utf-8"
    assert parse_line('YTDONE "/out/\\ud55c\\uae00 a.mp4"') == Done(Path("/out/한글 a.mp4"))


def test_download_args_never_follow_playlists():
    assert "--no-playlist" in video_download_args(ENG, "U", 1080, Path("/o"))
    assert "--no-playlist" in mp3_download_args(ENG, "U", Path("/o"), 192)
