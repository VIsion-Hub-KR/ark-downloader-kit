from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QStyleOptionViewItem

from ytdown.jobs import Job, JobKind, JobQueue, JobStatus
from ytdown.settings import Settings
from ytdown.ui.job_model import PROGRESS_COLUMN, PROGRESS_ROLE, STATUS_ROLE, JobTableModel, ProgressDelegate
from ytdown.ui.main_window import MainWindow


def test_model_gives_progress_as_whole_percent(qtbot, fake_engine, tmp_path):
    q = JobQueue(fake_engine, Settings(save_dir=str(tmp_path)))
    q.restore([Job(kind=JobKind.MP3, title="a", status=JobStatus.RUNNING, percent=42.6),
               Job(kind=JobKind.MP3, title="b", status=JobStatus.DONE, percent=100.0)])
    m = JobTableModel(q)
    assert m.data(m.index(0, PROGRESS_COLUMN), PROGRESS_ROLE) == 43
    assert m.data(m.index(0, PROGRESS_COLUMN), STATUS_ROLE) is JobStatus.RUNNING
    assert m.data(m.index(1, PROGRESS_COLUMN), PROGRESS_ROLE) == 100
    assert m.data(m.index(0, 0), PROGRESS_ROLE) is None


def test_job_table_draws_progress_column_as_bar(qtbot, fake_engine, ok_status, tmp_path):
    s = Settings(save_dir=str(tmp_path))
    w = MainWindow(engine_status=ok_status, queue=JobQueue(fake_engine, s), settings=s)
    qtbot.addWidget(w)
    assert isinstance(w.jobTable.itemDelegateForColumn(PROGRESS_COLUMN), ProgressDelegate)


def _paint(percent: int, status: JobStatus) -> QImage:
    model = QStandardItemModel(1, 1)
    item = QStandardItem(f"{percent}%")
    item.setData(percent, PROGRESS_ROLE)
    item.setData(status, STATUS_ROLE)
    model.setItem(0, 0, item)
    img = QImage(200, 24, QImage.Format_ARGB32)
    img.fill(QColor("white"))
    option = QStyleOptionViewItem()
    option.rect = QRect(0, 0, 200, 24)
    painter = QPainter(img)
    ProgressDelegate().paint(painter, option, model.index(0, 0))
    painter.end()
    return img


def test_bar_fill_follows_percent(qtbot):
    img = _paint(50, JobStatus.RUNNING)
    filled, empty = img.pixelColor(30, 12), img.pixelColor(170, 12)
    assert filled != empty
    assert _paint(0, JobStatus.RUNNING).pixelColor(30, 12) == empty
    assert _paint(100, JobStatus.RUNNING).pixelColor(170, 12) == filled


def test_bar_color_shows_status(qtbot):
    running = _paint(100, JobStatus.RUNNING).pixelColor(30, 12)
    done = _paint(100, JobStatus.DONE).pixelColor(30, 12)
    failed = _paint(100, JobStatus.FAILED).pixelColor(30, 12)
    assert len({running.name(), done.name(), failed.name()}) == 3
