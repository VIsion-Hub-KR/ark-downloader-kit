from pathlib import Path

from ytdown.progress import Done, Progress, parse_line


def test_parse_progress_and_done():
    p = parse_line('YTDL {"status":"downloading","downloaded_bytes":50,"total_bytes":200,"eta":3,"speed":10.0}')
    assert isinstance(p, Progress) and p.percent == 25.0 and p.eta == 3 and not p.finished
    assert parse_line("YTDONE /out/a b.mp4") == Done(Path("/out/a b.mp4"))
    assert parse_line("[youtube] noise") is None


def test_estimate_and_finished():
    p = parse_line('YTDL {"status":"finished","downloaded_bytes":10,"total_bytes_estimate":40}')
    assert p.percent == 25.0 and p.finished and p.stage == "download"


def test_unknown_total_and_postprocess():
    p = parse_line('YTPP {"status":"started","postprocessor":"Merger"}')
    assert p.stage == "postprocess" and p.percent is None
    assert parse_line("YTDL not-json") is None
