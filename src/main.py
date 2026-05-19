"""Encoder Conversion — GUI на PySide6.

Запуск: python -m src.main  (из корня проекта)
"""

from __future__ import annotations

import os
import sys
import time
import urllib.parse
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import (
    QEvent,
    QModelIndex,
    QObject,
    QRect,
    QSettings,
    QSize,
    Qt,
    QThread,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QProgressDialog,
    QPushButton,
    QSpinBox,
    QSplitter,
    QStatusBar,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .converter import ConversionResult, convert_file
from .detector import DetectionResult, detect_file
from .encodings_list import (
    ENCODING_LABELS,
    SUPPORTED_ENCODINGS,
    encoding_color,
)
from .scanner import FilterSpec, scan


# ----------------------------- Style -----------------------------------------


# SVG-иконки для чекбоксов: чек и горизонтальная черта (для partially checked).
_CHECK_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'>"
    "<path d='M3 7.5l2.8 2.8L11 4.6' fill='none' stroke='white' "
    "stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/></svg>"
)
_DASH_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'>"
    "<path d='M3.5 7h7' fill='none' stroke='white' "
    "stroke-width='2.2' stroke-linecap='round'/></svg>"
)

def _data_url(svg: str) -> str:
    return "data:image/svg+xml;utf8," + urllib.parse.quote(svg, safe="")

_CHECK_URL = _data_url(_CHECK_SVG)
_DASH_URL = _data_url(_DASH_SVG)


_STYLESHEET_TEMPLATE = """
/* macOS Finder-style palette
   bg #ECECEC, sep #D2D2D7, primary text #1D1D1F, secondary #6E6E73,
   accent #007AFF (macOS Blue) */

QMainWindow, QWidget {
    background-color: #ECECEC;
    color: #1D1D1F;
    font-size: 13px;
}

QGroupBox {
    background-color: transparent;
    border: none;
    margin-top: 16px;
    padding: 6px 0 0 0;
    font-weight: 600;
    font-size: 11px;
    color: #6E6E73;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 0;
    padding: 0;
    background-color: transparent;
    color: #6E6E73;
}

QLabel { background-color: transparent; color: #1D1D1F; }

QLineEdit, QComboBox, QSpinBox {
    background-color: #FFFFFF;
    border: 1px solid #D2D2D7;
    border-radius: 6px;
    padding: 5px 9px;
    color: #1D1D1F;
    selection-background-color: #007AFF;
    selection-color: #FFFFFF;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #007AFF;
}
QComboBox::drop-down { border: none; width: 20px; }
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    border: 1px solid #D2D2D7;
    border-radius: 6px;
    selection-background-color: #007AFF;
    selection-color: #FFFFFF;
    color: #1D1D1F;
    outline: 0;
    padding: 4px 0;
}

QPushButton {
    background-color: #FFFFFF;
    border: 1px solid #D2D2D7;
    border-radius: 6px;
    padding: 5px 14px;
    color: #1D1D1F;
}
QPushButton:hover    { background-color: #F5F5F7; }
QPushButton:pressed  { background-color: #E5E5EA; }
QPushButton:disabled { color: #AEAEB2; background-color: #FFFFFF; }

QPushButton[primary="true"] {
    background-color: #007AFF;
    color: #FFFFFF;
    border: 1px solid #006FE6;
    font-weight: 500;
}
QPushButton[primary="true"]:hover    { background-color: #006FE6; }
QPushButton[primary="true"]:pressed  { background-color: #0062CC; }
QPushButton[primary="true"]:disabled {
    background-color: #B4D5F5; color: #FFFFFF; border-color: #B4D5F5;
}

QPushButton[danger="true"]:enabled {
    color: #FF3B30; background-color: #FFFFFF; border-color: #FFB3AE;
}
QPushButton[danger="true"]:enabled:hover { background-color: #FFF1EF; }
QPushButton[danger="true"]:enabled:pressed { background-color: #FFE0DC; }

QCheckBox { spacing: 6px; background-color: transparent; color: #1D1D1F; }

QCheckBox::indicator,
QTreeView::indicator {
    width: 14px; height: 14px;
    border: 1px solid #BFBFC3;
    border-radius: 3px;
    background: #FFFFFF;
}
QCheckBox::indicator:hover, QTreeView::indicator:hover {
    border-color: #8E8E93;
}
QCheckBox::indicator:checked,
QTreeView::indicator:checked {
    background-color: #007AFF;
    border-color: #007AFF;
    image: url("@CHECK@");
}
QCheckBox::indicator:indeterminate,
QTreeView::indicator:indeterminate {
    background-color: #007AFF;
    border-color: #007AFF;
    image: url("@DASH@");
}

QTreeWidget {
    background-color: #FFFFFF;
    border: 1px solid #D2D2D7;
    border-radius: 8px;
    selection-background-color: #007AFF;
    selection-color: #FFFFFF;
    alternate-background-color: #F9F9FB;
    outline: 0;
    color: #1D1D1F;
}
QTreeWidget::item { padding: 3px 0; }
QTreeWidget::item:selected { background-color: #007AFF; color: #FFFFFF; }

QHeaderView::section {
    background-color: #F5F5F7;
    border: none;
    border-bottom: 1px solid #D2D2D7;
    border-right: 1px solid #E5E5EA;
    padding: 6px 10px;
    font-weight: 500;
    color: #6E6E73;
    font-size: 12px;
}

QPlainTextEdit {
    background-color: #FFFFFF;
    border: 1px solid #D2D2D7;
    border-radius: 8px;
    padding: 8px;
    font-family: "Menlo", "Consolas", monospace;
    font-size: 12px;
    color: #1D1D1F;
    selection-background-color: #007AFF;
    selection-color: #FFFFFF;
}

QSplitter::handle { background-color: transparent; }

QStatusBar {
    background-color: #ECECEC;
    color: #6E6E73;
    border-top: 1px solid #D2D2D7;
}

QProgressBar {
    background-color: #E5E5EA;
    border: none;
    border-radius: 3px;
    text-align: center;
    color: #1D1D1F;
    height: 6px;
}
QProgressBar::chunk { background-color: #007AFF; border-radius: 3px; }

QLabel#stats {
    background-color: transparent;
    border: none;
    padding: 2px 2px 8px 2px;
    color: #1D1D1F;
    font-size: 13px;
}

QMenuBar { background-color: #ECECEC; color: #1D1D1F; }
QMenuBar::item:selected { background-color: #007AFF; color: #FFFFFF; }
QMenu {
    background-color: #FFFFFF;
    color: #1D1D1F;
    border: 1px solid #D2D2D7;
    border-radius: 6px;
    padding: 4px 0;
}
QMenu::item { padding: 5px 24px 5px 14px; }
QMenu::item:selected { background-color: #007AFF; color: #FFFFFF; }

QToolTip {
    background-color: #1D1D1F;
    color: #FFFFFF;
    border: none;
    padding: 4px 8px;
    border-radius: 4px;
}
"""

STYLESHEET = (
    _STYLESHEET_TEMPLATE
    .replace("@CHECK@", _CHECK_URL)
    .replace("@DASH@", _DASH_URL)
)


# ----------------------------- Button icons ----------------------------------


def _draw_icon_pixmap(draw_fn, color: str, size: int = 20, stroke_factor: float = 0.13) -> QPixmap:
    """Создать HiDPI QPixmap, вызвав draw_fn(painter, size_in_pts, color)."""
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.setDevicePixelRatio(float(dpr))
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color))
    pen.setWidthF(size * stroke_factor)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    draw_fn(p, size, QColor(color))
    p.end()
    return pm


def _icon_scan(color: str) -> QIcon:
    """3/4 кольцевая стрелка — символ «обновить/сканировать»."""
    import math
    from PySide6.QtCore import QPointF, QRectF

    def draw(p: QPainter, s: int, c: QColor) -> None:
        margin = s * 0.18
        rect = QRectF(margin, margin, s - 2 * margin, s - 2 * margin)
        # Дуга 270° (старт сверху, ход по часовой)
        p.drawArc(rect, 90 * 16, -270 * 16)
        # Стрелка-наконечник на конце дуги (внизу слева, под углом 180°)
        cx, cy = s / 2, s / 2
        r = (s - 2 * margin) / 2
        ang = math.radians(180)
        tip_x = cx + r * math.cos(ang)
        tip_y = cy - r * math.sin(ang)
        tail = s * 0.18
        for ang_offset in (math.radians(-45), math.radians(45)):
            ex = tip_x + tail * math.cos(ang + ang_offset)
            ey = tip_y - tail * math.sin(ang + ang_offset)
            p.drawLine(QPointF(tip_x, tip_y), QPointF(ex, ey))

    return QIcon(_draw_icon_pixmap(draw, color))


def _icon_stop(color: str) -> QIcon:
    """Закруглённый квадрат — символ «стоп»."""
    from PySide6.QtCore import QRectF

    def draw(p: QPainter, s: int, c: QColor) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        margin = s * 0.24
        rect = QRectF(margin, margin, s - 2 * margin, s - 2 * margin)
        p.drawRoundedRect(rect, s * 0.06, s * 0.06)

    return QIcon(_draw_icon_pixmap(draw, color))


def _icon_check_all(color: str) -> QIcon:
    """Галочка в квадратике — «выделить всё»."""
    from PySide6.QtCore import QPointF, QRectF

    def draw(p: QPainter, s: int, c: QColor) -> None:
        margin = s * 0.16
        box = QRectF(margin, margin, s - 2 * margin, s - 2 * margin)
        p.drawRoundedRect(box, s * 0.1, s * 0.1)
        # Галочка
        p.drawLine(QPointF(s * 0.32, s * 0.52), QPointF(s * 0.46, s * 0.66))
        p.drawLine(QPointF(s * 0.46, s * 0.66), QPointF(s * 0.72, s * 0.36))

    return QIcon(_draw_icon_pixmap(draw, color))


def _icon_uncheck_all(color: str) -> QIcon:
    """Пустой квадратик — «снять всё»."""
    from PySide6.QtCore import QRectF

    def draw(p: QPainter, s: int, c: QColor) -> None:
        margin = s * 0.16
        box = QRectF(margin, margin, s - 2 * margin, s - 2 * margin)
        p.drawRoundedRect(box, s * 0.1, s * 0.1)

    return QIcon(_draw_icon_pixmap(draw, color))


def _icon_convert(color: str) -> QIcon:
    """Две стрелки навстречу друг другу — символ конвертации."""
    from PySide6.QtCore import QPointF

    def draw(p: QPainter, s: int, c: QColor) -> None:
        # Верхняя стрелка вправо
        p.drawLine(QPointF(s * 0.18, s * 0.34), QPointF(s * 0.82, s * 0.34))
        p.drawLine(QPointF(s * 0.68, s * 0.20), QPointF(s * 0.84, s * 0.34))
        p.drawLine(QPointF(s * 0.68, s * 0.48), QPointF(s * 0.84, s * 0.34))
        # Нижняя стрелка влево
        p.drawLine(QPointF(s * 0.82, s * 0.66), QPointF(s * 0.18, s * 0.66))
        p.drawLine(QPointF(s * 0.32, s * 0.52), QPointF(s * 0.16, s * 0.66))
        p.drawLine(QPointF(s * 0.32, s * 0.80), QPointF(s * 0.16, s * 0.66))

    return QIcon(_draw_icon_pixmap(draw, color))


def _icon_folder(color: str) -> QIcon:
    """Простая иконка папки."""
    from PySide6.QtCore import QRectF

    def draw(p: QPainter, s: int, c: QColor) -> None:
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        # «Ярлычок» сверху
        tab = QRectF(s * 0.18, s * 0.24, s * 0.32, s * 0.10)
        p.drawRoundedRect(tab, s * 0.04, s * 0.04)
        # Корпус папки
        body = QRectF(s * 0.14, s * 0.30, s * 0.72, s * 0.48)
        p.drawRoundedRect(body, s * 0.08, s * 0.08)

    return QIcon(_draw_icon_pixmap(draw, color))


# ----------------------------- Data ------------------------------------------


@dataclass
class FileRow:
    path: Path
    detection: DetectionResult


# Кастомные роли для хранения данных в QTreeWidgetItem
ROLE_KIND = Qt.ItemDataRole.UserRole       # "file" | "folder"
ROLE_PATH = Qt.ItemDataRole.UserRole + 1   # Path как str


# ----------------------------- Workers ---------------------------------------


def _default_workers() -> int:
    # Половина ядер с потолком 8 — на full-blast иногда зависает из-за I/O contention.
    cpu = os.cpu_count() or 4
    return max(2, min(8, cpu // 2))


class ScanWorker(QObject):
    """Стримит файлы: обход, пул, батчинг сигналов."""

    progress = Signal(int, int)      # done, submitted
    file_batch = Signal(list)        # list[FileRow]
    finished = Signal(int)
    failed = Signal(str)

    BATCH_SIZE = 100
    BATCH_INTERVAL = 0.1  # сек

    def __init__(self, root: Path, flt: FilterSpec, recursive: bool, workers: int):
        super().__init__()
        self.root = root
        self.flt = flt
        self.recursive = recursive
        self.workers = max(1, workers)
        self._stop = False
        self._buf: list[FileRow] = []
        self._last_flush = 0.0

    def stop(self) -> None:
        self._stop = True

    def _record(self, fut: Future, path: Path) -> None:
        try:
            det = fut.result()
        except Exception as e:  # noqa: BLE001
            det = DetectionResult(None, None, 0.0, False, False, error=str(e))
        self._buf.append(FileRow(path, det))

    def _maybe_flush(self, force: bool = False) -> None:
        if not self._buf:
            return
        now = time.monotonic()
        if force or len(self._buf) >= self.BATCH_SIZE or now - self._last_flush >= self.BATCH_INTERVAL:
            self.file_batch.emit(self._buf)
            self._buf = []
            self._last_flush = now

    def run(self) -> None:
        self._last_flush = time.monotonic()
        pool = ThreadPoolExecutor(max_workers=self.workers)
        futures: dict[Future, Path] = {}
        submitted = 0
        drained = 0
        try:
            try:
                for path in scan(self.root, self.flt, self.recursive):
                    if self._stop:
                        break
                    fut = pool.submit(detect_file, path)
                    futures[fut] = path
                    submitted += 1
                    done_now = [f for f in list(futures) if f.done()]
                    for f in done_now:
                        p = futures.pop(f)
                        self._record(f, p)
                        drained += 1
                    self._maybe_flush()
                    self.progress.emit(drained, submitted)
            except Exception as e:  # noqa: BLE001
                self.failed.emit(f"Ошибка обхода: {e}")
                return

            while futures and not self._stop:
                done_set, _ = wait(list(futures.keys()), timeout=0.1, return_when=FIRST_COMPLETED)
                for f in done_set:
                    p = futures.pop(f)
                    self._record(f, p)
                    drained += 1
                self._maybe_flush()
                self.progress.emit(drained, submitted)

            self._maybe_flush(force=True)
        finally:
            if self._stop:
                for f in list(futures.keys()):
                    f.cancel()
            pool.shutdown(wait=not self._stop, cancel_futures=self._stop)

        self.finished.emit(drained)


class ConvertWorker(QObject):
    progress = Signal(int, int)
    file_done = Signal(object)       # ConversionResult
    finished = Signal()
    failed = Signal(str)

    def __init__(self, jobs: list[tuple[Path, str]], target: str, make_backup: bool, workers: int):
        super().__init__()
        self.jobs = jobs
        self.target = target
        self.make_backup = make_backup
        self.workers = max(1, workers)
        self._stop = False

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        total = len(self.jobs)
        if total == 0:
            self.finished.emit()
            return

        done = 0
        pool = ThreadPoolExecutor(max_workers=self.workers)
        try:
            futures: dict[Future, tuple[Path, str]] = {}
            for path, source in self.jobs:
                fut = pool.submit(convert_file, path, source, self.target, self.make_backup)
                futures[fut] = (path, source)
            pending = set(futures)
            while pending:
                if self._stop:
                    for fut in pending:
                        fut.cancel()
                    break
                completed, pending = wait(pending, timeout=0.1, return_when=FIRST_COMPLETED)
                for fut in completed:
                    path, source = futures[fut]
                    try:
                        res = fut.result()
                    except Exception as e:  # noqa: BLE001
                        res = ConversionResult(path, source, self.target, False, error=str(e))
                    done += 1
                    self.file_done.emit(res)
                    self.progress.emit(done, total)
        finally:
            pool.shutdown(wait=not self._stop, cancel_futures=self._stop)
        self.finished.emit()


# ----------------------------- Chip widget ------------------------------------


class Chip(QLabel):
    """Скруглённый цветной бейдж. С `name` — кликабельный (фильтр)."""

    clicked = Signal(str)

    def __init__(
        self,
        text: str,
        color: str,
        *,
        name: str = "",
        active: bool = False,
        dim: bool = False,
        fg: str = "#FFFFFF",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(text, parent)
        self.name = name
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMargin(0)
        if name:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

        bg = color
        if dim:
            # «выключенный» вид: прозрачный фон, цветной текст и обводка
            bg = "transparent"
            fg = color
            border = f"1.5px solid {color}"
        else:
            border = "2px solid #1D1D1F" if active else "1px solid rgba(0,0,0,0.08)"

        self.setStyleSheet(
            f"background: {bg}; color: {fg};"
            f" padding: 3px 12px; border-radius: 11px;"
            f" border: {border};"
            f" font-weight: 600; font-size: 12px;"
        )

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if self.name and event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.name)
        super().mousePressEvent(event)


class StatsBar(QWidget):
    """Верхняя сводная панель: счётчики + кликабельные чипы кодировок."""

    chip_clicked = Signal(str)  # encoding name; "" — сброс

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("stats")

        v = QVBoxLayout(self)
        v.setContentsMargins(4, 6, 4, 8)
        v.setSpacing(8)

        head_row = QHBoxLayout()
        head_row.setContentsMargins(0, 0, 0, 0)
        self._header = QLabel("")
        self._header.setTextFormat(Qt.TextFormat.RichText)
        head_row.addWidget(self._header)
        head_row.addStretch(1)
        self._reset_link = QLabel(
            '<a href="all" style="color:#007AFF; text-decoration:none;">показать всё</a>'
        )
        self._reset_link.setTextFormat(Qt.TextFormat.RichText)
        self._reset_link.setVisible(False)
        self._reset_link.linkActivated.connect(lambda _u: self.chip_clicked.emit(""))
        head_row.addWidget(self._reset_link)
        v.addLayout(head_row)

        chips_widget = QWidget()
        self._chips_layout = QHBoxLayout(chips_widget)
        self._chips_layout.setContentsMargins(0, 0, 0, 0)
        self._chips_layout.setSpacing(8)
        self._chips_layout.addStretch(1)
        v.addWidget(chips_widget)

    def set_idle(self, message: str) -> None:
        self._header.setText(f'<span style="color:#6E6E73;">{message}</span>')
        self._reset_link.setVisible(False)
        self._clear_chips()

    def set_state(
        self,
        total: int,
        selected: int,
        enc_counts: dict[str, int],
        binary: int,
        unknown: int,
        active: str | None,
    ) -> None:
        self._header.setText(
            f'<b>Файлов:</b> {total} &nbsp;·&nbsp; '
            f'<b>выбрано:</b> {selected}'
        )
        self._reset_link.setVisible(active is not None)

        self._clear_chips()
        # Сначала кодировки в фиксированном порядке (как в палитре)
        for name in ENCODING_LABELS:
            n = enc_counts.get(name, 0)
            if n == 0:
                continue
            is_active = (active == name)
            is_dim = active is not None and not is_active
            chip = Chip(
                f"{name} · {n}",
                encoding_color(name),
                name=name,
                active=is_active,
                dim=is_dim,
            )
            chip.clicked.connect(self.chip_clicked)
            self._chips_layout.insertWidget(self._chips_layout.count() - 1, chip)
        if unknown:
            self._chips_layout.insertWidget(
                self._chips_layout.count() - 1,
                Chip(f"неизвестно · {unknown}", "#9ca3af"),
            )
        if binary:
            self._chips_layout.insertWidget(
                self._chips_layout.count() - 1,
                Chip(f"бинарных · {binary}", "#d1d5db", fg="#374151"),
            )

    def _clear_chips(self) -> None:
        # Снимаем все виджеты, оставляя только финальный stretch (он не виджет).
        for i in range(self._chips_layout.count() - 1, -1, -1):
            item = self._chips_layout.itemAt(i)
            w = item.widget()
            if w is not None:
                self._chips_layout.takeAt(i)
                w.deleteLater()


# ----------------------------- Delegate --------------------------------------


class EncodingDelegate(QStyledItemDelegate):
    """Рисует «чип» с цветной заливкой и хостит комбобокс при двойном клике."""

    def createEditor(self, parent: QWidget, option, index: QModelIndex) -> QWidget:
        combo = QComboBox(parent)
        for name in ENCODING_LABELS:
            combo.addItem(name, userData=name)
        return combo

    def setEditorData(self, editor: QComboBox, index: QModelIndex) -> None:
        current = index.data(Qt.ItemDataRole.DisplayRole)
        if current in ENCODING_LABELS:
            editor.setCurrentIndex(ENCODING_LABELS.index(current))
        else:
            editor.setCurrentIndex(ENCODING_LABELS.index("UTF-8"))

    def setModelData(self, editor: QComboBox, model, index: QModelIndex) -> None:
        model.setData(index, editor.currentData(), Qt.ItemDataRole.DisplayRole)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        text = index.data(Qt.ItemDataRole.DisplayRole) or ""
        # Фон строки (включая выделение/альтернацию) Qt отрисует сам
        opt = QStyleOptionViewItem(option)
        opt.text = ""
        widget = option.widget
        style = widget.style() if widget else QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)

        if text not in SUPPORTED_ENCODINGS:
            # Сырое имя или пусто — рисуем обычным текстом, серым курсивом
            if text:
                painter.save()
                f = QFont(option.font)
                f.setItalic(True)
                painter.setFont(f)
                painter.setPen(QColor("#9ca3af"))
                painter.drawText(
                    option.rect.adjusted(8, 0, -4, 0),
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                    text,
                )
                painter.restore()
            return

        # Цветной чип
        color = QColor(encoding_color(text))
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Чип занимает не всю ячейку, чтобы не сливался с соседями
        fm = painter.fontMetrics()
        text_w = fm.horizontalAdvance(text)
        chip_h = min(20, option.rect.height() - 6)
        chip_w = text_w + 18
        x = option.rect.left() + 6
        y = option.rect.top() + (option.rect.height() - chip_h) // 2
        chip_rect = QRect(x, y, chip_w, chip_h)

        painter.setBrush(QBrush(color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(chip_rect, 8, 8)
        painter.setPen(QColor("#ffffff"))
        painter.drawText(chip_rect, Qt.AlignmentFlag.AlignCenter, text)
        painter.restore()

    def sizeHint(self, option, index):
        sh = super().sizeHint(option, index)
        sh.setHeight(max(sh.height(), 26))
        sh.setWidth(sh.width() + 24)
        return sh


# ----------------------------- Main window -----------------------------------


class MainWindow(QMainWindow):
    # Колонки дерева
    COL_NAME = 0       # имя + чекбокс
    COL_DETECTED = 1   # исходная кодировка (комбо для файлов)
    COL_CONFIDENCE = 2
    COL_STATUS = 3

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Encoder Conversion")
        self.resize(1100, 720)

        self._root: Path | None = None
        self._folder_items: dict[Path, QTreeWidgetItem] = {}
        self._file_items: dict[Path, QTreeWidgetItem] = {}
        self._rows: dict[Path, FileRow] = {}

        self._scan_thread: QThread | None = None
        self._scan_worker: ScanWorker | None = None
        self._convert_thread: QThread | None = None
        self._convert_worker: ConvertWorker | None = None

        self._suppress_item_changed = False
        self._scan_dlg: QProgressDialog | None = None
        self._convert_dlg: QProgressDialog | None = None

        # debounce-таймер для обновления статистики
        self._stats_timer = QTimer(self)
        self._stats_timer.setInterval(150)
        self._stats_timer.setSingleShot(True)
        self._stats_timer.timeout.connect(self._update_stats)

        # Поиск: буфер запроса и таймер сброса
        self._search_buffer: str = ""
        self._search_reset_timer = QTimer(self)
        self._search_reset_timer.setInterval(2500)
        self._search_reset_timer.setSingleShot(True)
        self._search_reset_timer.timeout.connect(self._reset_search)

        # Фильтр-чип: «показать только эту кодировку», либо None для всего
        self._chip_filter: str | None = None

        # Настройки (recent folders)
        self._settings = QSettings("EncoderConversion", "EncoderConversion")
        self._recent: list[str] = self._settings.value("recent_folders", [], type=list) or []

        self.setAcceptDrops(True)  # drag-and-drop папок
        self._build_ui()
        self._refresh_recent_menu()
        self._install_shortcuts()

    # ---- UI ----

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(14, 12, 14, 10)
        layout.setSpacing(8)

        style = QApplication.style()
        self._icon_folder = style.standardIcon(QStyle.StandardPixmap.SP_DirIcon)
        self._icon_folder_open = style.standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon)
        self._icon_file = style.standardIcon(QStyle.StandardPixmap.SP_FileIcon)

        # ----- Toolbar row 1: путь, недавние, обзор, потоки, скан/стоп -----
        toolbar1 = QHBoxLayout()
        toolbar1.setSpacing(6)

        # Кнопка «недавние папки»
        self.btn_recent = QToolButton()
        self.btn_recent.setText("▾")
        self.btn_recent.setToolTip("Недавние папки")
        self.btn_recent.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_recent.setProperty("flat-tool", True)
        self._recent_menu = QMenu(self.btn_recent)
        self.btn_recent.setMenu(self._recent_menu)
        toolbar1.addWidget(self.btn_recent)

        self.folder_edit = QLineEdit()
        self.folder_edit.setPlaceholderText("Папка для сканирования — перетащите или нажмите «Обзор…»")
        self.folder_edit.setClearButtonEnabled(True)
        toolbar1.addWidget(self.folder_edit, 1)

        self.btn_browse = QPushButton("Обзор…")
        self.btn_browse.setIcon(_icon_folder("#1D1D1F"))
        self.btn_browse.setIconSize(QSize(16, 16))
        self.btn_browse.clicked.connect(self._on_browse)
        toolbar1.addWidget(self.btn_browse)

        # Маленький вертикальный разделитель
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.VLine)
        sep1.setProperty("toolbar-sep", True)
        toolbar1.addWidget(sep1)

        toolbar1.addWidget(QLabel("потоков:"))
        self.spin_workers = QSpinBox()
        self.spin_workers.setRange(1, 64)
        self.spin_workers.setValue(_default_workers())
        self.spin_workers.setToolTip("Количество параллельных потоков")
        toolbar1.addWidget(self.spin_workers)

        self.btn_scan = QPushButton("Сканировать")
        self.btn_scan.setProperty("primary", True)
        self.btn_scan.setIcon(_icon_scan("#FFFFFF"))
        self.btn_scan.setIconSize(QSize(15, 15))
        self.btn_scan.clicked.connect(self._on_scan)
        toolbar1.addWidget(self.btn_scan)
        self.btn_stop = QPushButton("Стоп")
        self.btn_stop.setProperty("danger", True)
        self.btn_stop.setIcon(_icon_stop("#FF3B30"))
        self.btn_stop.setIconSize(QSize(13, 13))
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._on_stop)
        toolbar1.addWidget(self.btn_stop)
        layout.addLayout(toolbar1)

        # ----- Toolbar row 2: маска и опции -----
        toolbar2 = QHBoxLayout()
        toolbar2.setSpacing(6)
        toolbar2.addWidget(QLabel("Маска:"))
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("txt, md, py — или регулярка")
        self.filter_edit.setClearButtonEnabled(True)
        toolbar2.addWidget(self.filter_edit, 1)
        self.chk_regex = QCheckBox("regex")
        toolbar2.addWidget(self.chk_regex)
        self.chk_recursive = QCheckBox("рекурсивно")
        self.chk_recursive.setChecked(True)
        toolbar2.addWidget(self.chk_recursive)
        layout.addLayout(toolbar2)

        # ----- Stats panel (под тулбарами) -----
        self.stats_bar = StatsBar()
        self.stats_bar.set_idle("Перетащите папку сюда или нажмите «Обзор…»")
        self.stats_bar.chip_clicked.connect(self._on_chip_clicked)
        layout.addWidget(self.stats_bar)

        # Splitter: tree on top, results log below
        splitter = QSplitter(Qt.Orientation.Vertical)
        layout.addWidget(splitter, 1)

        # Tree
        self.tree = QTreeWidget()
        self.tree.setColumnCount(4)
        self.tree.setHeaderLabels(
            ["Файл / папка", "Кодировка (двойной клик)", "Уверенность", "Статус"]
        )
        self.tree.setUniformRowHeights(True)
        self.tree.setAlternatingRowColors(True)
        self.tree.setSortingEnabled(False)
        self.tree.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
        # Никаких авто-триггеров — редактирование запускаем сами по двойному клику на нужной колонке
        self.tree.setEditTriggers(QTreeWidget.EditTrigger.NoEditTriggers)
        self._encoding_delegate = EncodingDelegate(self.tree)
        self.tree.setItemDelegateForColumn(self.COL_DETECTED, self._encoding_delegate)
        header = self.tree.header()
        header.setSectionResizeMode(self.COL_NAME, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(self.COL_DETECTED, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(self.COL_CONFIDENCE, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(self.COL_STATUS, QHeaderView.ResizeMode.Stretch)
        self.tree.itemChanged.connect(self._on_item_changed)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.tree.installEventFilter(self)  # Shift+Up/Down toggle
        splitter.addWidget(self.tree)

        # Results log
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText("Результаты конвертации появятся здесь…")
        splitter.addWidget(self.log)
        splitter.setSizes([520, 200])

        # ----- Bottom toolbar: actions -----
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(6)
        self.btn_select_all = QPushButton("Выделить всё")
        self.btn_select_all.setIcon(_icon_check_all("#1D1D1F"))
        self.btn_select_all.setIconSize(QSize(14, 14))
        self.btn_select_all.clicked.connect(lambda: self._set_all_checked(True))
        bottom_row.addWidget(self.btn_select_all)
        self.btn_deselect_all = QPushButton("Снять все")
        self.btn_deselect_all.setIcon(_icon_uncheck_all("#1D1D1F"))
        self.btn_deselect_all.setIconSize(QSize(14, 14))
        self.btn_deselect_all.clicked.connect(lambda: self._set_all_checked(False))
        bottom_row.addWidget(self.btn_deselect_all)

        bottom_row.addStretch(1)
        bottom_row.addWidget(QLabel("В кодировку:"))
        self.target_combo = QComboBox()
        for name in ENCODING_LABELS:
            label = SUPPORTED_ENCODINGS[name][2]
            self.target_combo.addItem(f"{name} — {label}", userData=name)
        self.target_combo.setCurrentIndex(ENCODING_LABELS.index("UTF-8"))
        self.target_combo.setMinimumWidth(220)
        bottom_row.addWidget(self.target_combo)

        self.chk_backup = QCheckBox(".bak")
        self.chk_backup.setChecked(True)
        self.chk_backup.setToolTip("Сохранять резервную копию оригинала рядом с файлом")
        bottom_row.addWidget(self.chk_backup)

        self.btn_convert = QPushButton("Конвертировать")
        self.btn_convert.setProperty("primary", True)
        self.btn_convert.setIcon(_icon_convert("#FFFFFF"))
        self.btn_convert.setIconSize(QSize(16, 16))
        self.btn_convert.clicked.connect(self._on_convert)
        bottom_row.addWidget(self.btn_convert)
        layout.addLayout(bottom_row)

        # Status bar
        self.progress = QProgressBar()
        self.progress.setMaximumWidth(280)
        self.progress.setVisible(False)
        self.setStatusBar(QStatusBar())
        self.statusBar().addPermanentWidget(self.progress)

        # Menu
        act_quit = QAction("Выход", self)
        act_quit.setShortcut("Ctrl+Q")
        act_quit.triggered.connect(self.close)
        file_menu = self.menuBar().addMenu("Файл")
        file_menu.addAction(act_quit)

    # ---- Drag & Drop ----

    def dragEnterEvent(self, event) -> None:
        mime = event.mimeData()
        if mime.hasUrls() and any(u.toLocalFile() and Path(u.toLocalFile()).is_dir()
                                  for u in mime.urls()):
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        for u in event.mimeData().urls():
            p = Path(u.toLocalFile())
            if p.is_dir():
                self.folder_edit.setText(str(p))
                event.acceptProposedAction()
                self._on_scan()
                return

    # ---- Recent folders ----

    def _refresh_recent_menu(self) -> None:
        self._recent_menu.clear()
        if not self._recent:
            act = self._recent_menu.addAction("Нет недавних папок")
            act.setEnabled(False)
            return
        for path in self._recent[:8]:
            act = self._recent_menu.addAction(path)
            act.triggered.connect(lambda _checked=False, p=path: self._open_recent(p))
        self._recent_menu.addSeparator()
        clear = self._recent_menu.addAction("Очистить список")
        clear.triggered.connect(self._clear_recent)

    def _open_recent(self, path: str) -> None:
        if Path(path).is_dir():
            self.folder_edit.setText(path)
            self._on_scan()
        else:
            QMessageBox.warning(self, "Encoder Conversion", f"Папка не найдена: {path}")

    def _remember_folder(self, path: str) -> None:
        # перемещаем в начало списка, дедуплицируем
        if path in self._recent:
            self._recent.remove(path)
        self._recent.insert(0, path)
        self._recent = self._recent[:16]
        self._settings.setValue("recent_folders", self._recent)
        self._refresh_recent_menu()

    def _clear_recent(self) -> None:
        self._recent = []
        self._settings.setValue("recent_folders", self._recent)
        self._refresh_recent_menu()

    # ---- Hotkeys ----

    def _install_shortcuts(self) -> None:
        bindings = (
            (QKeySequence(QKeySequence.StandardKey.Open),  self._on_browse),                 # Cmd+O
            (QKeySequence("Ctrl+R"),                       self._on_scan),                   # Cmd+R
            (QKeySequence("Ctrl+F"),                       lambda: self.filter_edit.setFocus()),  # Cmd+F
            (QKeySequence("Ctrl+A"),                       lambda: self._set_all_checked(True)),  # Cmd+A
            (QKeySequence("Ctrl+Shift+A"),                 lambda: self._set_all_checked(False)),
            (QKeySequence("Ctrl+Return"),                  self._on_convert),                # Cmd+Enter
            (QKeySequence("Ctrl+Enter"),                   self._on_convert),
            (QKeySequence("Ctrl+?"),                       self._show_shortcut_help),
        )
        for seq, slot in bindings:
            act = QAction(self)
            act.setShortcut(seq)
            act.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
            act.triggered.connect(slot)
            self.addAction(act)

    def _show_shortcut_help(self) -> None:
        items = [
            ("⌘ O", "Выбрать папку"),
            ("⌘ R", "Сканировать"),
            ("⌘ F", "Фокус на фильтр"),
            ("⌘ A", "Отметить все"),
            ("⌘ ⇧ A", "Снять выделение"),
            ("⌘ ⏎", "Конвертировать"),
            ("⇧ ↑/↓", "Переключить чекбокс + переход"),
            ("Просто печатать", "Поиск по дереву"),
            ("Esc", "Сбросить поиск"),
        ]
        html = '<table cellspacing="6" cellpadding="2">'
        for k, v in items:
            html += (
                f'<tr><td align="right" style="color:#6E6E73;'
                f'font-family:Menlo,Consolas,monospace;">{k}</td>'
                f'<td>{v}</td></tr>'
            )
        html += "</table>"
        QMessageBox.information(self, "Горячие клавиши", html)

    # ---- Encoding chip filter ----

    def _on_chip_clicked(self, name: str) -> None:
        if not name:
            self._chip_filter = None
        elif name == self._chip_filter:
            self._chip_filter = None  # повторный клик — сброс
        else:
            self._chip_filter = name
        self._apply_chip_filter()
        self._update_stats()

    def _apply_chip_filter(self) -> None:
        if self._chip_filter is None:
            # Показать всё
            for it in self._file_items.values():
                it.setHidden(False)
            for it in self._folder_items.values():
                it.setHidden(False)
            return
        # Скрываем файлы не той кодировки, потом скрываем папки без видимых детей
        for path, it in self._file_items.items():
            row = self._rows.get(path)
            keep = (row is not None and row.detection.encoding == self._chip_filter)
            it.setHidden(not keep)
        # Папки: видимы, если есть хоть один видимый потомок
        def has_visible_child(item: QTreeWidgetItem) -> bool:
            for i in range(item.childCount()):
                c = item.child(i)
                if c.data(0, ROLE_KIND) == "file" and not c.isHidden():
                    return True
                if c.data(0, ROLE_KIND) == "folder" and has_visible_child(c):
                    return True
            return False
        for path, it in self._folder_items.items():
            it.setHidden(not has_visible_child(it))

    # ---- Actions ----

    def _on_browse(self) -> None:
        start = self.folder_edit.text().strip() or str(Path.home())
        d = QFileDialog.getExistingDirectory(self, "Выберите папку", start)
        if d:
            self.folder_edit.setText(d)

    def _on_scan(self) -> None:
        if self._scan_thread is not None:
            return
        folder = self.folder_edit.text().strip()
        if not folder:
            QMessageBox.warning(self, "Encoder Conversion", "Сначала выберите папку.")
            return
        root = Path(folder).expanduser().resolve()
        if not root.is_dir():
            QMessageBox.warning(self, "Encoder Conversion", f"Папка не найдена: {root}")
            return

        flt = FilterSpec(self.filter_edit.text(), self.chk_regex.isChecked())
        try:
            flt.compile()
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "Encoder Conversion", f"Некорректный фильтр: {e}")
            return

        self._reset_tree(root)
        self.log.clear()
        self._set_busy(True, "Сканирование…", show_stop=True)
        self._open_scan_dialog(str(root))

        thread = QThread(self)
        worker = ScanWorker(root, flt, self.chk_recursive.isChecked(), self.spin_workers.value())
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.file_batch.connect(self._on_file_batch)
        worker.progress.connect(self._on_scan_progress)
        worker.finished.connect(self._on_scan_finished)
        worker.failed.connect(self._on_scan_failed)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._scan_cleanup)
        self._scan_thread = thread
        self._scan_worker = worker
        thread.start()

    def _open_scan_dialog(self, root_text: str) -> None:
        dlg = QProgressDialog("", "Отмена", 0, 0, self)
        dlg.setWindowTitle("Сканирование")
        dlg.setWindowModality(Qt.WindowModality.WindowModal)
        dlg.setMinimumDuration(0)
        dlg.setAutoClose(False)
        dlg.setAutoReset(False)
        # Фиксируем размер, чтобы цифры не «прыгали»
        dlg.setFixedSize(440, 150)
        label = dlg.findChild(QLabel)
        if label is not None:
            label.setFixedWidth(410)
            label.setTextFormat(Qt.TextFormat.RichText)
        dlg.canceled.connect(self._on_stop)
        self._scan_dlg = dlg
        self._scan_root_text = root_text
        self._render_scan_dialog(0, 0)
        dlg.show()

    def _render_scan_dialog(self, done: int, submitted: int) -> None:
        dlg = self._scan_dlg
        if dlg is None:
            return
        # Моно-табличный layout через HTML — числа справа, текст слева, ширина фиксирована.
        html = (
            f'<div style="font-size:13px;">'
            f'<div style="color:#1D1D1F; margin-bottom:8px;">Сканирование папки:</div>'
            f'<div style="color:#6E6E73; '
            f'font-family:Menlo,Consolas,monospace; font-size:12px;">{self._scan_root_text}</div>'
            f'<table width="100%" cellspacing="0" cellpadding="2" '
            f'style="margin-top:10px; font-family:Menlo,Consolas,monospace; font-size:13px;">'
            f'<tr><td style="color:#6E6E73;">Найдено:</td>'
            f'<td align="right" style="color:#1D1D1F;"><b>{submitted}</b></td></tr>'
            f'<tr><td style="color:#6E6E73;">Обработано:</td>'
            f'<td align="right" style="color:#1D1D1F;"><b>{done}</b></td></tr>'
            f'</table></div>'
        )
        dlg.setLabelText(html)

    def _close_scan_dialog(self) -> None:
        if self._scan_dlg is not None:
            self._scan_dlg.close()
            self._scan_dlg = None

    def _on_stop(self) -> None:
        if self._scan_worker is not None:
            self._scan_worker.stop()
        if self._convert_worker is not None:
            self._convert_worker.stop()
        self.statusBar().showMessage("Останавливаюсь…")

    def _scan_cleanup(self) -> None:
        self._scan_thread = None
        self._scan_worker = None

    def _reset_tree(self, root: Path) -> None:
        self._suppress_item_changed = True
        try:
            self.tree.clear()
        finally:
            self._suppress_item_changed = False
        self._root = root
        self._folder_items.clear()
        self._file_items.clear()
        self._rows.clear()

        # Корневой элемент дерева — сама папка
        root_item = QTreeWidgetItem([str(root), "", "", ""])
        root_item.setData(0, ROLE_KIND, "folder")
        root_item.setData(0, ROLE_PATH, str(root))
        root_item.setIcon(self.COL_NAME, self._icon_folder_open)
        root_item.setFlags(
            root_item.flags()
            | Qt.ItemFlag.ItemIsUserCheckable
            | Qt.ItemFlag.ItemIsAutoTristate
        )
        self._suppress_item_changed = True
        try:
            root_item.setCheckState(self.COL_NAME, Qt.CheckState.Unchecked)
        finally:
            self._suppress_item_changed = False
        self.tree.addTopLevelItem(root_item)
        root_item.setExpanded(True)
        self._folder_items[root] = root_item
        self._update_stats()

    def _get_or_create_folder(self, folder: Path) -> QTreeWidgetItem:
        if folder in self._folder_items:
            return self._folder_items[folder]
        # Рекурсивно убедимся, что родитель есть
        parent_item = self._get_or_create_folder(folder.parent)
        item = QTreeWidgetItem([folder.name, "", "", ""])
        item.setData(0, ROLE_KIND, "folder")
        item.setData(0, ROLE_PATH, str(folder))
        item.setIcon(self.COL_NAME, self._icon_folder)
        item.setFlags(
            item.flags()
            | Qt.ItemFlag.ItemIsUserCheckable
            | Qt.ItemFlag.ItemIsAutoTristate
        )
        self._suppress_item_changed = True
        try:
            item.setCheckState(self.COL_NAME, Qt.CheckState.Unchecked)
        finally:
            self._suppress_item_changed = False
        parent_item.addChild(item)
        self._folder_items[folder] = item
        return item

    def _on_file_batch(self, rows: list[FileRow]) -> None:
        """Вставляем сразу пачку, заглушив repaint."""
        if self._root is None or not rows:
            return
        self._suppress_item_changed = True
        self.tree.setUpdatesEnabled(False)
        try:
            for row in rows:
                self._add_file_item(row)
        finally:
            self.tree.setUpdatesEnabled(True)
            self._suppress_item_changed = False
        self._stats_timer.start()

    def _add_file_item(self, row: FileRow) -> None:
        self._rows[row.path] = row
        parent = self._get_or_create_folder(row.path.parent)

        det = row.detection

        # Текст исходной кодировки (без виджетов) — редактируется по двойному клику
        if det.is_binary:
            enc_text = ""
        elif det.encoding in SUPPORTED_ENCODINGS:
            enc_text = det.encoding
        else:
            enc_text = "UTF-8"

        # Статус
        if det.is_binary:
            conf_text = "—"
            status = "(бинарный)"
            color = QColor("#888888")
        elif det.error:
            conf_text = "—"
            status = det.error
            color = QColor("#c0392b")
        elif det.encoding not in SUPPORTED_ENCODINGS:
            conf_text = f"{det.confidence * 100:.0f}%"
            status = f"не маппится ({det.raw_encoding}) — задайте вручную"
            color = QColor("#b8860b")
        else:
            conf_text = f"{det.confidence * 100:.0f}%"
            status = "готов"
            color = None

        item = QTreeWidgetItem([row.path.name, enc_text, conf_text, status])
        item.setData(0, ROLE_KIND, "file")
        item.setData(0, ROLE_PATH, str(row.path))
        item.setIcon(self.COL_NAME, self._icon_file)
        flags = item.flags() | Qt.ItemFlag.ItemIsUserCheckable
        if not det.is_binary:
            flags |= Qt.ItemFlag.ItemIsEditable
        item.setFlags(flags)
        item.setCheckState(self.COL_NAME, Qt.CheckState.Unchecked)
        if color is not None:
            item.setForeground(self.COL_STATUS, color)

        parent.addChild(item)
        self._file_items[row.path] = item

    def eventFilter(self, obj, event):
        """Shift+стрелки: toggle. Просто печатать: incremental search."""
        if obj is self.tree and event.type() == QEvent.Type.KeyPress:
            mods = event.modifiers()
            key = event.key()

            # Cmd/Ctrl-комбинации не трогаем (для системных шорткатов)
            if mods & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier):
                return super().eventFilter(obj, event)

            # Shift+Up/Down — переключение чекбокса + переход
            if mods & Qt.KeyboardModifier.ShiftModifier and key in (
                Qt.Key.Key_Up, Qt.Key.Key_Down,
            ):
                self._toggle_and_move(key == Qt.Key.Key_Down)
                return True

            # Backspace — удалить из буфера (только если есть что удалять)
            if key == Qt.Key.Key_Backspace and self._search_buffer:
                self._search_buffer = self._search_buffer[:-1]
                self._do_search()
                return True

            # Escape — сбросить буфер
            if key == Qt.Key.Key_Escape and self._search_buffer:
                self._reset_search()
                return True

            # Любой печатный символ (включая Shift+буква, кириллицу) — в поиск
            text = event.text()
            if text and len(text) == 1 and text.isprintable() and not text.isspace():
                self._search_buffer += text
                self._do_search()
                return True
            # Пробел — только продолжение существующего запроса
            if key == Qt.Key.Key_Space and self._search_buffer:
                self._search_buffer += " "
                self._do_search()
                return True

        return super().eventFilter(obj, event)

    def _do_search(self) -> None:
        self._search_reset_timer.start()
        if not self._search_buffer:
            self.statusBar().clearMessage()
            return
        target = self._find_best_match(self._search_buffer)
        if target is not None:
            self.tree.setCurrentItem(target)
            self.tree.scrollToItem(target)
            self.statusBar().showMessage(f"🔍 «{self._search_buffer}» → {target.text(0)}")
        else:
            self.statusBar().showMessage(f"🔍 «{self._search_buffer}» — не найдено")

    def _reset_search(self) -> None:
        if self._search_buffer:
            self.statusBar().clearMessage()
        self._search_buffer = ""

    def _visible_items(self) -> list[QTreeWidgetItem]:
        """Все видимые (не свёрнутые) узлы дерева в визуальном порядке."""
        items: list[QTreeWidgetItem] = []
        if self.tree.topLevelItemCount() == 0:
            return items
        item = self.tree.topLevelItem(0)
        while item is not None:
            items.append(item)
            item = self.tree.itemBelow(item)
        return items

    def _find_best_match(self, query: str) -> QTreeWidgetItem | None:
        q = query.lower()
        best: QTreeWidgetItem | None = None
        # Чем больше кортеж — тем лучше совпадение.
        best_score: tuple = (-1, 0, 0)
        for it in self._visible_items():
            name = it.text(0).lower()
            if not name:
                continue
            if name.startswith(q):
                score = (3, -len(name), 0)               # префиксное совпадение лучше всего
            elif (idx := name.find(q)) >= 0:
                score = (2, -idx, -len(name))            # подстрока ближе к началу — лучше
            elif q in (it.data(0, ROLE_PATH) or "").lower():
                score = (1, 0, -len(name))               # совпадение в полном пути
            else:
                continue
            if score > best_score:
                best_score = score
                best = it
        return best

    def _toggle_and_move(self, down: bool) -> None:
        current = self.tree.currentItem()
        if current is None:
            return
        if current.flags() & Qt.ItemFlag.ItemIsUserCheckable:
            # Папки переключаются полностью: Unchecked/Partial → Checked → Unchecked.
            # Дальше _on_item_changed/AutoTristate сам пропагирует на детей.
            new_state = (
                Qt.CheckState.Unchecked
                if current.checkState(self.COL_NAME) == Qt.CheckState.Checked
                else Qt.CheckState.Checked
            )
            current.setCheckState(self.COL_NAME, new_state)

        # Следующий/предыдущий ВИДИМЫЙ узел в визуальном порядке (файл или папка).
        # Свёрнутые поддеревья пропускаются автоматически.
        target = self.tree.itemBelow(current) if down else self.tree.itemAbove(current)
        if target is not None:
            self.tree.setCurrentItem(target)
            self.tree.scrollToItem(target)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        if column != self.COL_DETECTED:
            return
        if item.data(0, ROLE_KIND) != "file":
            return
        if not (item.flags() & Qt.ItemFlag.ItemIsEditable):
            return
        self.tree.editItem(item, column)

    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if self._suppress_item_changed:
            return
        if column != self.COL_NAME:
            return
        kind = item.data(0, ROLE_KIND)
        if kind == "folder":
            state = item.checkState(self.COL_NAME)
            if state != Qt.CheckState.PartiallyChecked:
                self._propagate_check(item, state)
        # обновим статистику (выбрано/всего)
        self._stats_timer.start()

    def _propagate_check(self, item: QTreeWidgetItem, state: Qt.CheckState) -> None:
        self._suppress_item_changed = True
        try:
            for i in range(item.childCount()):
                child = item.child(i)
                child.setCheckState(self.COL_NAME, state)
                if child.childCount() > 0:
                    self._propagate_check(child, state)
        finally:
            self._suppress_item_changed = False

    def _set_all_checked(self, checked: bool) -> None:
        if not self._folder_items:
            return
        root = self._folder_items.get(self._root) if self._root else None
        if root is None:
            return
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        # Меняем корень, остальные подтянутся через _propagate_check
        root.setCheckState(self.COL_NAME, state)

    def _on_scan_progress(self, done: int, submitted: int) -> None:
        if submitted > 0:
            self.progress.setMaximum(submitted)
            self.progress.setValue(done)
            self.statusBar().showMessage(f"Сканирование… {done}/{submitted}")
        self._render_scan_dialog(done, submitted)

    def _on_scan_finished(self, total: int) -> None:
        self._close_scan_dialog()
        self._set_busy(False)
        self.statusBar().showMessage(f"Обработано файлов: {total}", 5000)
        if self._root and self._root in self._folder_items:
            self._folder_items[self._root].setExpanded(True)
            self._remember_folder(str(self._root))
        if self._chip_filter is not None:
            self._apply_chip_filter()

    def _on_scan_failed(self, err: str) -> None:
        self._close_scan_dialog()
        self._set_busy(False)
        QMessageBox.critical(self, "Encoder Conversion", err)

    def _on_convert(self) -> None:
        if self._convert_thread is not None:
            return
        target = self.target_combo.currentData()
        jobs: list[tuple[Path, str]] = []
        for path, item in self._file_items.items():
            if item.checkState(self.COL_NAME) != Qt.CheckState.Checked:
                continue
            row = self._rows.get(path)
            if row is None or row.detection.is_binary:
                self.log.appendPlainText(f"[пропуск] {path}: бинарный или не сканирован")
                continue
            source = item.text(self.COL_DETECTED)
            if not source or source not in SUPPORTED_ENCODINGS:
                self.log.appendPlainText(
                    f"[пропуск] {path}: исходная кодировка не задана/не поддерживается ({source!r})"
                )
                continue
            jobs.append((path, source))

        if not jobs:
            QMessageBox.information(
                self, "Encoder Conversion",
                "Не выбраны файлы с распознанной кодировкой.",
            )
            return

        # Preflight: смотрим, какие файлы НЕ выразимы в целевой кодировке.
        lossy = self._preflight_loss(jobs, target)
        if lossy:
            text_lines = []
            for path, info in list(lossy.items())[:10]:
                text_lines.append(f"• {path.name} — {info}")
            more = f"\n…и ещё {len(lossy) - 10}" if len(lossy) > 10 else ""
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle("Возможна потеря данных")
            box.setText(
                f"{len(lossy)} из {len(jobs)} файлов содержат символы, "
                f"которые нельзя выразить в «{target}»."
            )
            box.setInformativeText("\n".join(text_lines) + more)
            btn_skip = box.addButton("Конвертировать только безопасные",
                                     QMessageBox.ButtonRole.AcceptRole)
            btn_cancel = box.addButton("Отмена", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(btn_skip)
            box.exec()
            if box.clickedButton() is btn_cancel:
                return
            # Помечаем «потерянные» в дереве и убираем их из jobs
            for path, info in lossy.items():
                item = self._file_items.get(path)
                if item is not None:
                    item.setText(self.COL_STATUS, f"⚠ потеря: {info}")
                    item.setForeground(self.COL_STATUS, QColor("#b45309"))
            jobs = [(p, src) for (p, src) in jobs if p not in lossy]
            if not jobs:
                return

        self.log.appendPlainText(f"--- Конвертация в {target} (файлов: {len(jobs)}) ---")
        self._set_busy(True, "Конвертация…", show_stop=True)
        self._open_convert_dialog(target, len(jobs))

        thread = QThread(self)
        worker = ConvertWorker(jobs, target, self.chk_backup.isChecked(), self.spin_workers.value())
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.file_done.connect(self._on_convert_file_done)
        worker.progress.connect(self._on_convert_progress)
        worker.finished.connect(self._on_convert_finished)
        worker.finished.connect(thread.quit)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._convert_cleanup)
        self._convert_thread = thread
        self._convert_worker = worker
        thread.start()

    def _open_convert_dialog(self, target: str, total: int) -> None:
        dlg = QProgressDialog("", "Отмена", 0, total, self)
        dlg.setWindowTitle("Конвертация")
        dlg.setWindowModality(Qt.WindowModality.WindowModal)
        dlg.setMinimumDuration(0)
        dlg.setAutoClose(False)
        dlg.setAutoReset(False)
        dlg.setFixedSize(440, 150)
        label = dlg.findChild(QLabel)
        if label is not None:
            label.setFixedWidth(410)
            label.setTextFormat(Qt.TextFormat.RichText)
        dlg.canceled.connect(self._on_stop)
        self._convert_dlg = dlg
        self._convert_target_text = target
        self._convert_total = total
        self._render_convert_dialog(0)
        dlg.show()

    def _render_convert_dialog(self, done: int) -> None:
        dlg = self._convert_dlg
        if dlg is None:
            return
        total = self._convert_total
        html = (
            f'<div style="font-size:13px;">'
            f'<div style="color:#1D1D1F; margin-bottom:8px;">'
            f'Конвертация в <b>{self._convert_target_text}</b></div>'
            f'<table width="100%" cellspacing="0" cellpadding="2" '
            f'style="margin-top:10px; font-family:Menlo,Consolas,monospace; font-size:13px;">'
            f'<tr><td style="color:#6E6E73;">Всего:</td>'
            f'<td align="right" style="color:#1D1D1F;"><b>{total}</b></td></tr>'
            f'<tr><td style="color:#6E6E73;">Готово:</td>'
            f'<td align="right" style="color:#1D1D1F;"><b>{done}</b></td></tr>'
            f'</table></div>'
        )
        dlg.setLabelText(html)

    def _close_convert_dialog(self) -> None:
        if self._convert_dlg is not None:
            self._convert_dlg.close()
            self._convert_dlg = None

    def _on_convert_progress(self, done: int, total: int) -> None:
        if total > 0:
            self.progress.setMaximum(total)
            self.progress.setValue(done)
            self.statusBar().showMessage(f"Конвертация… {done}/{total}")
        self._render_convert_dialog(done)

    def _convert_cleanup(self) -> None:
        self._convert_thread = None
        self._convert_worker = None

    def _preflight_loss(
        self, jobs: list[tuple[Path, str]], target: str,
    ) -> dict[Path, str]:
        """Возвращает {path: 'символ «x» @ N'} для файлов с потерей в target."""
        tgt_codec = SUPPORTED_ENCODINGS[target][0]

        def check(path: Path, source: str) -> tuple[Path, str | None]:
            try:
                src_codec = SUPPORTED_ENCODINGS[source][0]
                raw = path.read_bytes()
                # стрипаем BOM-ы (как делает converter)
                from .converter import ALL_BOMS
                for bom in ALL_BOMS:
                    if raw.startswith(bom):
                        raw = raw[len(bom):]
                        break
                text = raw.decode(src_codec)
                text.encode(tgt_codec)
                return path, None
            except UnicodeEncodeError as e:
                bad = text[e.start] if 'text' in dir() and e.start < len(text) else "?"
                return path, f"«{bad}» на позиции {e.start}"
            except Exception:  # noqa: BLE001
                return path, None  # ошибка — пусть обычная конвертация её и обработает

        bad: dict[Path, str] = {}
        with ThreadPoolExecutor(max_workers=self.spin_workers.value()) as pool:
            futures = [pool.submit(check, p, s) for p, s in jobs]
            for fut in futures:
                path, info = fut.result()
                if info is not None:
                    bad[path] = info
        return bad

    def _on_convert_file_done(self, res: ConversionResult) -> None:
        item = self._file_items.get(res.path)
        if item is not None:
            if res.ok:
                item.setText(self.COL_STATUS, f"→ {res.target_encoding}")
                item.setForeground(self.COL_STATUS, QColor("#1e7e34"))
            else:
                item.setText(self.COL_STATUS, f"ошибка: {res.error}")
                item.setForeground(self.COL_STATUS, QColor("#c0392b"))

        if res.ok:
            bak_info = f" (бэкап: {res.backup_path.name})" if res.backup_path else ""
            self.log.appendPlainText(
                f"[OK]   {res.path}\n       {res.source_encoding} → {res.target_encoding}{bak_info}"
            )
        else:
            self.log.appendPlainText(
                f"[FAIL] {res.path}\n       {res.source_encoding} → {res.target_encoding}: {res.error}"
            )

    def _on_convert_finished(self) -> None:
        self._close_convert_dialog()
        self._set_busy(False)
        self.log.appendPlainText("--- Конвертация завершена ---")
        self.statusBar().showMessage("Готово", 5000)

    def _update_stats(self) -> None:
        """Перестроить верхнюю панель: счётчики + чипы-бейджи."""
        total = len(self._file_items)
        if total == 0:
            self.stats_bar.set_idle("Перетащите папку сюда или нажмите «Обзор…»")
            return

        selected = 0
        enc_counts: dict[str, int] = {}
        binary = 0
        unknown = 0
        for path, item in self._file_items.items():
            if item.checkState(self.COL_NAME) == Qt.CheckState.Checked:
                selected += 1
            det = self._rows[path].detection
            if det.is_binary:
                binary += 1
                continue
            if det.encoding in SUPPORTED_ENCODINGS:
                enc_counts[det.encoding] = enc_counts.get(det.encoding, 0) + 1
            else:
                unknown += 1

        self.stats_bar.set_state(
            total=total,
            selected=selected,
            enc_counts=enc_counts,
            binary=binary,
            unknown=unknown,
            active=self._chip_filter,
        )

    def _set_busy(self, busy: bool, status: str = "", show_stop: bool = False) -> None:
        for w in (self.btn_scan, self.btn_convert, self.btn_browse,
                  self.btn_select_all, self.btn_deselect_all):
            w.setEnabled(not busy)
        self.btn_stop.setEnabled(busy and show_stop)
        self.progress.setVisible(busy)
        if busy:
            self.progress.setMaximum(0)
            self.progress.setValue(0)
            self.statusBar().showMessage(status)
        else:
            self.statusBar().clearMessage()


def _load_app_icon() -> QIcon:
    """Найти иконку: рядом с .app (PyInstaller datas) либо в исходниках."""
    candidates = []
    # PyInstaller bundle (sys._MEIPASS)
    if hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "assets" / "icon_512x512.png")
    here = Path(__file__).resolve().parent.parent
    candidates.extend([
        here / "assets" / "icon.iconset" / "icon_512x512.png",
        here / "assets" / "icon_512x512.png",
    ])
    for p in candidates:
        if p.exists():
            return QIcon(str(p))
    return QIcon()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Encoder Conversion")
    app.setStyle("Fusion")  # стабильная нейтральная база под наш QSS

    icon = _load_app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    # Системный шрифт для Finder-like вида
    font = QFont()
    if sys.platform == "darwin":
        font.setFamily(".AppleSystemUIFont")
        font.setPointSize(13)
    else:
        font.setFamily("Segoe UI")
        font.setPointSize(9)
    app.setFont(font)

    app.setStyleSheet(STYLESHEET)
    win = MainWindow()
    if not icon.isNull():
        win.setWindowIcon(icon)
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
