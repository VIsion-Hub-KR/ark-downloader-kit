from tests.conftest import load_fixture
from ytdown.info_fetcher import InfoFetcher
from ytdown.jobs import JobKind, JobQueue
from ytdown.playlist import PlaylistEntry, parse_flat_playlist
from ytdown.settings import Settings
from ytdown.ui.main_window import MainWindow
from ytdown.ui.playlist_dialog import PlaylistDialog
from ytdown.errors import ErrorKind, classify


def test_parse_flat_playlist():
    es = parse_flat_playlist(load_fixture("playlist_flat.json"))
    assert len(es) == 10 and es[0].url.startswith("https://") and es[0].title


def test_private_entries_skipped_and_url_filled():
    d = {"entries": [{"id": "a", "title": "[Private video]"}, {"id": "b", "title": "ok"}]}
    es = parse_flat_playlist(d)
    assert [e.id for e in es] == ["b"] and es[0].url == "https://www.youtube.com/watch?v=b"


def test_fetcher_emits_playlist(qtbot, fake_engine):
    f = InfoFetcher(fake_engine)
    with qtbot.waitSignal(f.playlist_ready, timeout=10000) as sig:
        f.fetch("https://www.youtube.com/playlist?list=PLzMcBGfZo4-lp3jAExUCewBfMx3UZFkh5")
    assert len(sig.args[0]) == 10


def test_dialog_selected_entries(qtbot):
    es = [PlaylistEntry("a", "A", "https://x/a", 10), PlaylistEntry("b", "B", "https://x/b", 20)]
    d = PlaylistDialog(es)
    qtbot.addWidget(d)
    assert d.selected_entries() == es
    d.set_checked(1, False)
    assert d.selected_entries() == es[:1]


def test_window_adds_playlist_jobs_as_batch(qtbot, fake_engine, tmp_path, ok_status):
    s = Settings(save_dir=str(tmp_path))
    q = JobQueue(fake_engine, s, batch_gap=0)
    w = MainWindow(engine_status=ok_status, queue=q, settings=s, info_fetcher=InfoFetcher(fake_engine))
    qtbot.addWidget(w)
    es = parse_flat_playlist(load_fixture("playlist_flat.json"))[:3]
    w.presetCombo.setCurrentIndex(w.presetCombo.findData("mp3"))
    w.show_playlist(es)
    w.playlist_dialog.accept()
    jobs = q.jobs()
    assert len(jobs) == 3 and {j.kind for j in jobs} == {JobKind.MP3} and len({j.batch_id for j in jobs}) == 1


# 채널처럼 /playlist가 아닌 목록 링크는 받지 않는다(최종 검토)
def test_channel_like_result_is_rejected(qtbot, fake_engine, monkeypatch):
    monkeypatch.setenv("FAKE_INFO", "playlist_flat.json")
    f = InfoFetcher(fake_engine)
    with qtbot.waitSignal(f.failed, timeout=10000) as sig:
        f.fetch("https://www.youtube.com/@somechannel")
    assert classify(sig.args[0]) is ErrorKind.UNSUPPORTED_LINK and "--flat-playlist" in f.last_args
