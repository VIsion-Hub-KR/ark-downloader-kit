"""첫 제작(10번 프롬프트)의 진행률 열은 숫자입니다. 막대는 12번 프롬프트에서 만듭니다.

이 확인은 10-3 ~ 10-7에만 들어갑니다. 12부터는 빠집니다.
"""

from PySide6.QtWidgets import QStyledItemDelegate

from ytdown.jobs import JobQueue
from ytdown.settings import Settings
from ytdown.ui import job_model
from ytdown.ui.main_window import MainWindow


def test_progress_column_is_text_yet(qtbot, fake_engine, ok_status, tmp_path):
    s = Settings(save_dir=str(tmp_path))
    w = MainWindow(engine_status=ok_status, queue=JobQueue(fake_engine, s), settings=s)
    qtbot.addWidget(w)
    table = w.jobTable
    assert [table.itemDelegateForColumn(c) for c in range(table.model().columnCount())] == [None] * 4
    assert type(table.itemDelegate()) is QStyledItemDelegate
    assert not hasattr(job_model, "ProgressDelegate")
