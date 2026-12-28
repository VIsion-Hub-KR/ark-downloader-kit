from PySide6.QtWidgets import QTabWidget

from ytdown.ui.main_window import MainWindow

NAMES = ["urlEdit", "fetchButton", "titleLabel", "thumbLabel", "presetCombo", "resolutionCombo",
         "saveDirLabel", "saveDirButton", "downloadButton", "jobTable", "openFolderButton",
         "cancelButton", "retryButton", "retryLoginButton", "compatButton", "convertButton",
         "engineLabel", "engineUpdateButton", "settingsButton"]


def test_main_window_has_all_widgets(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    assert w.windowTitle() == "Ark Downloader"
    for n in NAMES:
        assert w.findChild(object, n) is not None, n
    assert [w.presetCombo.itemData(i) for i in range(w.presetCombo.count())] == ["video", "mp3"]


def test_first_build_has_no_tabs_yet(qtbot):
    # 탭("유튜브 다운로더"·"to MP3")은 13번 프롬프트에서 만듭니다. 그 전에는 창이 탭 하나(탭 없음)입니다.
    w = MainWindow()
    qtbot.addWidget(w)
    assert w.findChild(QTabWidget) is None and w.findChild(object, "mainTabs") is None
