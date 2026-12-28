import shlex
import sys
from pathlib import Path

from tests.conftest import make_test_video
from ytdown.convert import (
    CONVERTIBLE_EXTS,
    media_duration_seconds,
    mp3_convert_args,
    mp3_target,
    parse_ffmpeg_progress,
    plan_batch,
)
from ytdown.jobs import JobKind, JobQueue, JobStatus
from ytdown.settings import Settings


def test_plan_batch_rules(tmp_path):
    a = tmp_path / "a.mp4"
    a.write_bytes(b"x")
    b = tmp_path / "b.mov"
    b.write_bytes(b"x")
    (tmp_path / "b.mp3").write_bytes(b"x")
    c = tmp_path / "c.txt"
    c.write_text("x")
    got = {i.src.name: i.action for i in plan_batch([a, b, c])}
    assert got == {"a.mp4": "convert", "b.mov": "skip_exists", "c.txt": "skip_unsupported"}


def test_plan_batch_duplicate_target_skipped(tmp_path):
    a = tmp_path / "x.mp4"
    b = tmp_path / "x.mkv"
    for p in (a, b):
        p.write_bytes(b"x")
    assert [i.action for i in plan_batch([a, b])] == ["convert", "skip_exists"]


def test_exts_and_target():
    assert CONVERTIBLE_EXTS == {".mp4", ".mov", ".m4v", ".mkv", ".webm"}
    assert mp3_target(Path("/i/a b (1080p).mp4")) == Path("/i/a b (1080p).mp3")


def test_mp3_convert_args_never_overwrite():
    a = mp3_convert_args(Path("/f/ffmpeg"), Path("/i/a b.mp4"), Path("/i/a b.mp3"), 192)
    assert a[0] == str(Path("/f/ffmpeg")) and "-n" in a and "192k" in a and a[-1] == str(Path("/i/a b.mp3"))
    assert a[a.index("-c:a") + 1] == "libmp3lame" and a[a.index("-progress") + 1] == "pipe:1"


def test_parse_ffmpeg_progress():
    assert parse_ffmpeg_progress("out_time_us=5000000", 10.0) == 50.0
    assert parse_ffmpeg_progress("out_time_ms=2500000", 10.0) == 25.0
    assert parse_ffmpeg_progress("speed=2x", 10.0) is None
    assert parse_ffmpeg_progress("out_time_us=5000000", None) is None


def _bytes_ffmpeg(tmp_path: Path, monkeypatch) -> Path:
    """fakes/fake_ffmpeg_bytes.py를 ffmpeg처럼 실행하는 파일을 만든다(Windows는 .bat)."""
    script = Path(__file__).resolve().parent / "fakes" / "fake_ffmpeg_bytes.py"
    if sys.platform == "win32":
        # 키트 경로에 한글이 있을 수 있다. .bat은 영어 글자만 쓰고 경로는 환경 변수(유니코드)로 넘긴다.
        monkeypatch.setenv("FAKE_FFMPEG_PY", sys.executable)
        monkeypatch.setenv("FAKE_FFMPEG_SCRIPT", str(script))
        exe = tmp_path / "ffmpeg.bat"
        exe.write_text('@"%FAKE_FFMPEG_PY%" "%FAKE_FFMPEG_SCRIPT%" %*\r\n', encoding="ascii")
    else:
        exe = tmp_path / "ffmpeg"
        exe.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(script))} "$@"\n',
                       encoding="utf-8")
        exe.chmod(0o755)
    return exe


def test_duration_survives_non_utf8_ffmpeg_output(tmp_path, monkeypatch):
    # Windows에서 한글 이름 영상이면 ffmpeg 출력을 기본 인코딩(cp949)으로 읽다 실패해
    # MP3 변환이 failed가 됐다(2026-11-29 Windows 시연). 읽을 수 없는 바이트가 섞여도 길이를 구해야 한다.
    src = tmp_path / "한글 영상.mp4"
    src.write_bytes(b"x")
    assert media_duration_seconds(_bytes_ffmpeg(tmp_path, monkeypatch), src) == 65.5


def test_duration_and_three_files_convert(qtbot, tmp_path, real_ffmpeg_engine):
    files = [make_test_video(real_ffmpeg_engine.ffmpeg, tmp_path / f"v{i}.mp4") for i in range(3)]
    assert 1.5 < media_duration_seconds(real_ffmpeg_engine.ffmpeg, files[0]) < 2.5
    q = JobQueue(real_ffmpeg_engine, Settings(save_dir=str(tmp_path)))
    ids = q.add_conversions(files)
    qtbot.waitUntil(lambda: all(q.get(i).status is JobStatus.DONE for i in ids), timeout=30000)
    for f, i in zip(files, ids):
        assert q.get(i).kind is JobKind.CONVERT_MP3 and f.with_suffix(".mp3").stat().st_size > 1000
        assert q.get(i).percent == 100.0


def test_skipped_items_become_rows(qtbot, tmp_path, real_ffmpeg_engine):
    (tmp_path / "a.mp4").write_bytes(b"x")
    (tmp_path / "a.mp3").write_bytes(b"x")
    (tmp_path / "n.txt").write_text("x")
    q = JobQueue(real_ffmpeg_engine, Settings(save_dir=str(tmp_path)))
    ids = q.add_conversions([tmp_path / "a.mp4", tmp_path / "n.txt"])
    assert [(q.get(i).status, q.get(i).error_text) for i in ids] == [
        (JobStatus.SKIPPED, "이미 있음"), (JobStatus.SKIPPED, "지원하지 않는 형식")]


def test_failed_conversion_removes_partial_output(qtbot, tmp_path, real_ffmpeg_engine):
    bad = tmp_path / "broken.mp4"
    bad.write_bytes(b"not a video")
    q = JobQueue(real_ffmpeg_engine, Settings(save_dir=str(tmp_path)))
    [jid] = q.add_conversions([bad])
    qtbot.waitUntil(lambda: q.get(jid).status is JobStatus.FAILED, timeout=15000)
    assert not (tmp_path / "broken.mp3").exists()


def test_retry_failed_conversion_converts_same_file(qtbot, tmp_path, real_ffmpeg_engine):
    # Mac 재현 시험(2026-11-28)에서 Codex가 재시도 때 출력 경로를 잃는 문제를 직접 찾았다. 키트 확인에 넣는다.
    src = tmp_path / "clip.mp4"
    src.write_bytes(b"not a video")
    q = JobQueue(real_ffmpeg_engine, Settings(save_dir=str(tmp_path / "save")))
    [first] = q.add_conversions([src])
    qtbot.waitUntil(lambda: q.get(first).status is JobStatus.FAILED, timeout=15000)
    make_test_video(real_ffmpeg_engine.ffmpeg, src)
    second = q.retry(first)
    assert q.get(second).kind is JobKind.CONVERT_MP3 and q.get(second).src_path == src
    qtbot.waitUntil(lambda: q.get(second).status is JobStatus.DONE, timeout=15000)
    assert q.get(second).out_path == src.with_suffix(".mp3") and src.with_suffix(".mp3").stat().st_size > 1000
