from ytdown.ui.main_window import MainWindow

NAMES = ["urlEdit", "fetchButton", "titleLabel", "thumbLabel", "presetCombo", "resolutionCombo",
         "saveDirLabel", "saveDirButton", "downloadButton", "jobTable", "openFolderButton",
         "cancelButton", "retryButton", "retryLoginButton", "compatButton",
         "engineLabel", "engineUpdateButton", "settingsButton"]


def test_main_window_has_all_widgets(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    assert w.windowTitle() == "Ark Downloader"
    for n in NAMES:
        assert w.findChild(object, n) is not None, n
    assert [w.presetCombo.itemData(i) for i in range(w.presetCombo.count())] == ["video", "mp3"]
