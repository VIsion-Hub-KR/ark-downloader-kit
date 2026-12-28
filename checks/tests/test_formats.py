import pytest

from tests.conftest import load_fixture
from ytdown.formats import (
    MP3_SELECTOR,
    format_selector,
    is_playlist_url,
    parse_info,
    resolution_label,
)


def test_parse_info_bbb():
    v = parse_info(load_fixture("info_bbb.json"))
    assert v.heights[0] == 2160 and 1080 in v.heights and v.is_live is False and v.title
    assert v.heights == sorted(set(v.heights), reverse=True)


def test_parse_info_live_flag():
    assert parse_info(load_fixture("info_live.json")).is_live is True


def test_labels():
    assert resolution_label(1080) == "1080p"
    assert resolution_label(2160) == "2160p · 일부 편집 프로그램에서 안 열릴 수 있음"


def test_selector_1080_prefers_avc1_and_m4a():
    assert format_selector(1080).startswith("bv*[height=1080][vcodec^=avc1]+ba[ext=m4a]")


def test_selector_2160_prefers_av1_then_vp9():
    parts = format_selector(2160).split("/")
    assert "av01" in parts[0] and "vp09" in parts[1]


def test_selector_fallback_when_avc1_missing():
    assert "bv*[height<=1080]+ba[ext=m4a]" in format_selector(1080).split("/")


def test_mp3_selector():
    assert MP3_SELECTOR == "ba[ext=m4a]/ba"


@pytest.mark.parametrize("url,exp", [
    ("https://www.youtube.com/playlist?list=PLx", True),
    ("https://www.youtube.com/watch?v=abc&list=PLx", False),
    ("https://youtu.be/abc", False),
])
def test_is_playlist_url(url, exp):
    assert is_playlist_url(url) is exp


# 최종 검토에서 나온 문제를 막는 테스트
def test_high_selector_falls_back_to_h264_chain():
    parts = format_selector(2160).split("/")
    assert parts[:2] == ["bv*[height=2160][vcodec^=av01]+ba[ext=m4a]", "bv*[height=2160][vcodec^=vp09]+ba[ext=m4a]"]
    assert "[height>1080]" in parts[2] and parts[-4:] == format_selector(1080).split("/")
