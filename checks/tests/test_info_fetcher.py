from ytdown.formats import VideoInfo
from ytdown.info_fetcher import InfoFetcher
from ytdown.ui.main_window import MainWindow


def test_fetch_emits_video_info(qtbot, fake_engine):
    f = InfoFetcher(fake_engine)
    with qtbot.waitSignal(f.info_ready, timeout=10000) as sig:
        f.fetch("https://www.youtube.com/watch?v=aqz-KE-bpKQ")
    info = sig.args[0]
    assert isinstance(info, VideoInfo) and info.heights[0] == 2160


def test_main_window_shows_info(qtbot, fake_engine, ok_status):
    w = MainWindow(engine_status=ok_status, info_fetcher=InfoFetcher(fake_engine))
    qtbot.addWidget(w)
    w.urlEdit.setText("https://www.youtube.com/watch?v=aqz-KE-bpKQ")
    with qtbot.waitSignal(w.info_fetcher.info_ready, timeout=10000):
        w.fetchButton.click()
    assert "Big Buck Bunny" in w.titleLabel.text()
    assert w.resolutionCombo.itemData(0) == 2160 and "일부 편집 프로그램" in w.resolutionCombo.itemText(0)
