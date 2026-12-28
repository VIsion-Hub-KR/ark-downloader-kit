from pathlib import Path

import pytest

from tests.conftest import make_test_video
from ytdown.convert import compat_output, compat_transcode_args, pick_h264_encoder
from ytdown.jobs import Job, JobKind, JobQueue, JobStatus
from ytdown.settings import Settings


@pytest.mark.parametrize("text,plat,exp", [
    (" V....D h264_videotoolbox\n V....D libx264", "darwin", "h264_videotoolbox"),
    (" V....D h264_qsv\n V....D h264_nvenc", "win32", "h264_nvenc"),
    (" V....D libx264", "win32", "libx264"),
    (" V....D libx264", "darwin", "libx264"),
])
def test_pick_encoder(text, plat, exp):
    assert pick_h264_encoder(text, plat) == exp


def test_compat_output_name():
    assert compat_output(Path("/a/x (2160p).mp4")).name == "x (2160p) (편집 호환).mp4"


def test_compat_args_copy_audio_and_never_overwrite():
    a = compat_transcode_args(Path("/f"), Path("/i.mp4"), Path("/o.mp4"), "libx264")
    assert a[a.index("-c:a") + 1] == "copy" and a[a.index("-c:v") + 1] == "libx264" and "-n" in a
    assert a[a.index("-pix_fmt") + 1] == "yuv420p" and a[-1] == str(Path("/o.mp4"))


def run_video(qtbot, engine, tmp_path, height, compat):
    q = JobQueue(engine, Settings(save_dir=str(tmp_path), compat_transcode=compat))
    q.add(Job(kind=JobKind.VIDEO, title="t", url="U", height=height, out_dir=tmp_path))
    with qtbot.waitSignal(q.job_finished, timeout=10000):
        pass
    qtbot.wait(100)
    return q


def test_auto_compat_after_4k_when_enabled(qtbot, fake_engine, tmp_path):
    q = run_video(qtbot, fake_engine, tmp_path / "on", 2160, True)
    assert [j.kind for j in q.jobs()] == [JobKind.VIDEO, JobKind.COMPAT]


def test_no_auto_compat_when_disabled_or_1080(qtbot, fake_engine, tmp_path):
    assert len(run_video(qtbot, fake_engine, tmp_path / "off", 2160, False).jobs()) == 1
    assert len(run_video(qtbot, fake_engine, tmp_path / "hd", 1080, True).jobs()) == 1


def test_real_compat_transcode(qtbot, tmp_path, real_ffmpeg_engine):
    src = make_test_video(real_ffmpeg_engine.ffmpeg, tmp_path / "x (2160p).mp4")
    q = JobQueue(real_ffmpeg_engine, Settings(save_dir=str(tmp_path)))
    jid = q.add_compat(src)
    qtbot.waitUntil(lambda: q.get(jid).status in (JobStatus.DONE, JobStatus.FAILED), timeout=60000)
    assert q.get(jid).status is JobStatus.DONE, q.get(jid).error_text
    assert compat_output(src).stat().st_size > 1000


def test_hw_encoder_failure_falls_back_to_libx264(qtbot, tmp_path, real_ffmpeg_engine):
    src = make_test_video(real_ffmpeg_engine.ffmpeg, tmp_path / "y.mp4")
    q = JobQueue(real_ffmpeg_engine, Settings(save_dir=str(tmp_path)))
    q._encoder = "h264_nonexistent_hw"
    jid = q.add_compat(src)
    qtbot.waitUntil(lambda: q.get(jid).status in (JobStatus.DONE, JobStatus.FAILED), timeout=60000)
    assert q.get(jid).status is JobStatus.DONE and q.get(jid).encoder == "libx264"
