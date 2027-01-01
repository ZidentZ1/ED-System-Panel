from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import (
    QMimeData,
    QPoint,
    QRect,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QDrag,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygon,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLayout,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from config_manager import (
    ACTIVITIES,
    ACTIVITY_LABELS,
    APP_NAME,
    set_windows_startup,
    PRIVACY_PRESETS,
    SLOT_LABELS,
    SLOTS,
    STYLE_PRESETS,
    TOKEN_CATEGORIES,
    TOKEN_LABELS,
    ConfigManager,
)
from journal_watcher import (
    GameState,
    JournalWatcher,
    format_duration,
    make_sample_state,
)
from renderer import build_rpc_payload
from rpc_client import RpcClient
from sound_manager import (
    BUILTIN_SOUNDS,
    DEFAULT_CHIME_PRESET,
    SOUND_EVENTS,
    SOUND_GROUPS,
    TRIGGER_GROUPS,
    SoundManager,
    describe_sound,
)
from update_checker import APP_VERSION, RELEASES_PAGE_URL, check_for_update, download_update, write_update_applier_script
from webhook_client import (
    build_arrived_embed,
    build_cancelled_embed,
    build_preparing_embed,
    WebhookRetryQueue,
    send_carrier_webhook_async,
)

# Warm Neutral Charcoal Design System — quiet hairline strokes, zero glare
QSS = """
QMainWindow, QWidget#root {
    background-color: #141416;
    color: #EAEAEF;
    font-family: "Segoe UI", "Roboto", "Arial", sans-serif;
    font-size: 14px;
    font-weight: 400;
}

QScrollArea {
    background: transparent;
    border: none;
}
QScrollArea > QWidget > QWidget {
    background: transparent;
}
QScrollBar:vertical {
    background: transparent;
    width: 6px;
    margin: 2px 0;
}
QScrollBar::handle:vertical {
    background: #2D2D33;
    border-radius: 3px;
    min-height: 28px;
}
QScrollBar::handle:vertical:hover {
    background: #3E3E46;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* Floating Left Sidebar */
QFrame#sidebar {
    background-color: #1A1A1E;
    border: 1px solid #242429;
    border-radius: 14px;
}

QLabel#navGroup {
    color: #8E8E9E;
    font-size: 12px;
    font-weight: 600;
    padding: 8px 10px 2px 10px;
}

QPushButton#navItem {
    background: transparent;
    border: none;
    border-radius: 8px;
    color: #ABABB5;
    font-size: 14px;
    font-weight: 600;
    text-align: left;
    padding: 7px 10px;
}
/* Top Horizontal Sub-tab Bar */
QFrame#subtabBar {
    background-color: #1A1A1E;
    border: 1px solid #26262D;
    border-radius: 10px;
}
QPushButton#subtabBtn {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    color: #A8A8B6;
    font-size: 13px;
    font-weight: 600;
    padding: 6px 14px;
}
QPushButton#subtabBtn:hover {
    background-color: #232329;
    color: #EAEAEF;
}
QPushButton#subtabBtn[active="true"] {
    background-color: #2B2419;
    border: 1px solid #59472C;
    color: #EFC476;
}
QCheckBox {
    color: #EAEAEF;
    font-size: 13px;
    font-weight: 500;
    spacing: 8px;
}
QLabel#muted {
    color: #A0A0AF;
    font-size: 13px;
    font-weight: 500;
}

QPushButton#navItem:hover {
    background-color: #232328;
    color: #EAEAEF;
}
QPushButton#navItem[active="true"] {
    background-color: #292930;
    color: #FFFFFF;
    font-weight: 600;
}

QFrame#profileCard {
    background-color: #141416;
    border: 1px solid #232329;
    border-radius: 10px;
}

/* Floating top status pill */
QFrame#topStatusPill {
    background-color: #1A1A1E;
    border: 1px solid #25252B;
    border-radius: 16px;
}
QFrame#updateBanner {
    background-color: #2B2419;
    border: 1px solid #59472C;
    border-radius: 10px;
}
QFrame#topNavBar {
    background-color: #1A1A1E;
    border: 1px solid #2C2C34;
    border-radius: 12px;
}
QPushButton#topNavBtn {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    color: #A0A0AF;
    font-size: 13px;
    font-weight: 600;
    padding: 6px 12px;
}
QPushButton#topNavBtn:hover {
    background-color: #232329;
    color: #EAEAEF;
}
QPushButton#topNavBtn[active="true"] {
    background-color: #292930;
    border-color: #383842;
    color: #FFFFFF;
}
QLabel#brandTitle {
    color: #EAEAEF;
    font-size: 14px;
    font-weight: 700;
}
QLabel#brandSub {
    color: #A0A0AF;
    font-size: 12px;
    font-weight: 500;
}
QLabel#topStatusText {
    color: #84848F;
    font-size: 12px;
    font-weight: 600;
}
QFrame#hSep {
    background-color: #2C2C34;
    border: none;
}
QCheckBox#quickToggle {
    color: #C4C4CE;
    font-size: 12px;
    font-weight: 500;
    padding: 3px 4px;
}
QCheckBox#quickToggle:hover {
    color: #EAEAEF;
}
QPushButton#sbActionBtn {
    background-color: #232329;
    border: 1px solid #2C2C34;
    border-radius: 7px;
    color: #C4C4CE;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 8px;
}
QPushButton#sbActionBtn:hover {
    background-color: #2C2C34;
    color: #EAEAEF;
}
QPushButton#quitBtn {
    background-color: #232329;
    border: 1px solid #2C2C34;
    border-radius: 7px;
    color: #C4C4CE;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 8px;
}
QPushButton#quitBtn:hover {
    background-color: #3A2224;
    border-color: #6B3336;
    color: #E06C6C;
}
QCheckBox:focus, QSlider:focus {
    outline: none;
}
QCheckBox::indicator:focus {
    border-color: #EFC476;
}
QPushButton:focus {
    outline: none;
    border-color: #4A4A56;
}
QFrame#vSep {
    background-color: #2C2C34;
    max-width: 1px;
    min-width: 1px;
}

/* Surfaces — quiet borders */
QFrame#card {
    background-color: #1B1B1F;
    border: 1px solid #232329;
    border-radius: 12px;
}
QFrame#innerSurface {
    background-color: #141416;
    border: 1px solid #232329;
    border-radius: 10px;
}
QFrame#lineRow {
    background-color: #141416;
    border: 1px solid #232329;
    border-radius: 9px;
}
QFrame#lineRow[active="true"] {
    background-color: #1E1C18;
    border: 1px solid #4A3E2D;
}

/* Typography */
QLabel#pageTitle {
    color: #FFFFFF;
    font-size: 22px;
    font-weight: 700;
}
QLabel#pageSub {
    color: #84848F;
    font-size: 12px;
}
QLabel#cardTitle {
    color: #8A8A95;
    font-size: 12px;
    font-weight: 600;
}
QLabel#muted {
    color: #84848F;
    font-size: 12px;
}
QLabel#valueText {
    color: #EAEAEF;
    font-size: 13px;
    font-weight: 600;
}

QLabel#badgeNeutral {
    background-color: #232329;
    border: none;
    border-radius: 6px;
    padding: 3px 8px;
    color: #C4C4CE;
    font-size: 12px;
    font-weight: 600;
}
QLabel#badgeAmber {
    background-color: #2A2317;
    border: none;
    border-radius: 6px;
    padding: 3px 8px;
    color: #E5B65C;
    font-size: 12px;
    font-weight: 600;
}

/* Buttons — flat neutral, soft fills on active */
QPushButton {
    background-color: #232329;
    border: 1px solid #2C2C33;
    border-radius: 7px;
    color: #DDDDE5;
    padding: 5px 12px;
    font-size: 13px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #2B2B32;
    border-color: #36363F;
}
QPushButton:pressed {
    background-color: #1E1E23;
}
QPushButton:disabled {
    color: #5C5C66;
    background-color: #19191D;
    border-color: #232329;
}

QPushButton#accentBtn {
    background-color: #D98F26;
    border: none;
    border-radius: 7px;
    color: #141416;
    font-weight: 700;
    padding: 6px 14px;
}
QPushButton#accentBtn:hover {
    background-color: #E59D34;
}

QPushButton#topPillBtn {
    background-color: #25252B;
    border: none;
    border-radius: 10px;
    color: #EAEAEF;
    font-size: 12px;
    font-weight: 600;
    padding: 4px 12px;
}
QPushButton#topPillBtn:hover {
    background-color: #2F2F37;
}
QPushButton#topPillBtn[running="true"] {
    background-color: #2E2517;
    color: #EAB95E;
}

QPushButton#linkBtn {
    background: transparent;
    border: none;
    color: #DFA94A;
    font-weight: 600;
    font-size: 12px;
    padding: 2px 4px;
}
QPushButton#linkBtn:hover {
    color: #EFC476;
}

QPushButton#pillBtn {
    background-color: #212127;
    border: 1px solid #2A2A31;
    border-radius: 7px;
    padding: 4px 10px;
    font-size: 12px;
    color: #B4B4BF;
}
QPushButton#pillBtn:hover {
    background-color: #292931;
    color: #EAEAEF;
}
QPushButton#pillBtn[active="true"] {
    background-color: #2F271A;
    border: 1px solid #59472C;
    color: #EFC476;
    font-weight: 600;
}

QPushButton#styleCard {
    background-color: #1F1F24;
    border: 1px solid #27272E;
    border-radius: 9px;
    padding: 9px 11px;
    text-align: left;
    color: #C8C8D2;
    font-size: 12px;
}
QPushButton#styleCard:hover {
    background-color: #26262D;
    border-color: #32323B;
}
QPushButton#styleCard[active="true"] {
    background-color: #2B2419;
    border: 1px solid #5A472C;
    color: #FFFFFF;
}

QPushButton#tokenBtn {
    background-color: #232329;
    border: 1px solid #2A2A32;
    border-radius: 6px;
    padding: 4px 9px;
    font-size: 12px;
    color: #CFCFD8;
}
QPushButton#tokenBtn:hover {
    background-color: #2B2B33;
    border-color: #3A3A44;
    color: #FFFFFF;
}

QPushButton#addTextBtn {
    background-color: #202026;
    border: 1px dashed #3A3A44;
    border-radius: 6px;
    padding: 4px 12px;
    font-size: 13px;
    font-weight: 500;
    color: #DFDFE7;
}
QPushButton#addTextBtn:hover {
    border-color: #5A472C;
    color: #EFC476;
}

QPushButton#previewLine {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 5px;
    text-align: left;
    padding: 3px 6px;
    font-size: 13px;
    font-weight: 600;
    color: #EAEAEF;
}
QPushButton#previewLine:hover {
    background-color: #232329;
}
QPushButton#previewLine[active="true"] {
    background-color: #2A241A;
    border: 1px solid #4F402A;
}
QPushButton#previewSubLine {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 5px;
    text-align: left;
    padding: 2px 6px;
    font-size: 12px;
    color: #9F9FAB;
}
QPushButton#previewSubLine:hover {
    background-color: #232329;
}
QPushButton#previewSubLine[active="true"] {
    background-color: #2A241A;
    border: 1px solid #4F402A;
    color: #EAEAEF;
}

QPushButton#bigImgBtn {
    background-color: #232329;
    border: 1px solid #2E2E36;
    border-radius: 10px;
    color: #84848F;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#bigImgBtn[hasKey="true"] {
    color: #E5B65C;
    border-color: #3E3A32;
}
QPushButton#bigImgBtn[active="true"] {
    border: 1px solid #5F4C2E;
}

QPushButton#smallImgBtn {
    background-color: #D98F26;
    border: 2px solid #141416;
    border-radius: 12px;
    color: #141416;
    font-size: 12px;
    font-weight: 700;
}

QPushButton#miniIcon {
    background: transparent;
    border: none;
    color: #84848F;
    padding: 0 3px;
    font-size: 12px;
    min-width: 16px;
}
QPushButton#miniIcon:hover {
    color: #FFFFFF;
}

QLineEdit, QComboBox, QPlainTextEdit {
    background-color: #141416;
    border: 1px solid #2C2C34;
    border-radius: 7px;
    padding: 5px 9px;
    color: #EAEAEF;
    selection-background-color: #D98F26;
    selection-color: #141416;
}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus {
    border-color: #D98F26;
}
QComboBox::drop-down {
    border: none;
    width: 22px;
}
QComboBox QAbstractItemView {
    background-color: #1B1B1F;
    border: 1px solid #2C2C34;
    color: #EAEAEF;
    selection-background-color: #2B2419;
    selection-color: #EFC476;
}

QCheckBox {
    spacing: 8px;
    color: #D2D2DA;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid #35353E;
    background-color: #141416;
}
QCheckBox::indicator:checked {
    background-color: #D98F26;
    border-color: #D98F26;
}

QSlider::groove:horizontal {
    height: 4px;
    background: #2A2A32;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #C98628;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #E2E2E8;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}
"""


# Responsive FlowLayout
class FlowLayout(QLayout):
    def __init__(self, parent: QWidget | None = None, margin: int = 0, h_spacing: int = 6, v_spacing: int = 6) -> None:
        super().__init__(parent)
        self._items: list[Any] = []
        self._h_space = h_spacing
        self._v_space = v_spacing
        self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item: Any) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> Any:
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int) -> Any:
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self) -> Qt.Orientation:
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        return size + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        m = self.contentsMargins()
        eff = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, line_h = eff.x(), eff.y(), 0
        for item in self._items:
            hint = item.sizeHint()
            next_x = x + hint.width() + self._h_space
            if next_x - self._h_space > eff.right() and line_h > 0:
                x = eff.x()
                y += line_h + self._v_space
                next_x = x + hint.width() + self._h_space
                line_h = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x
            line_h = max(line_h, hint.height())
        return y + line_h - rect.y() + m.bottom()


def create_ed_icon(bg_hex: str = "#D98F26", fg_hex: str = "#141416") -> QIcon:
    size = 64
    pix = QPixmap(size, size)
    pix.fill(QColor(0, 0, 0, 0))
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor(bg_hex))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(2, 2, size - 4, size - 4, 14, 14)

    pen = QPen(QColor(fg_hex), 4.5)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPolygon(QPolygon([QPoint(32, 13), QPoint(51, 32), QPoint(32, 51), QPoint(13, 32)]))
    p.setBrush(QColor(fg_hex))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QPoint(32, 32), 6, 6)
    p.end()
    return QIcon(pix)


# Draggable Token / Text Chip (soft flat fills, no bright border glare)
class DraggableChip(QFrame):
    MIME_TYPE = "application/x-ed-rpc-chip"

    def __init__(
        self,
        line_idx: int,
        chip_idx: int,
        chip: dict[str, str],
        total_in_line: int,
        on_move,
        on_remove,
        on_edit_text,
    ) -> None:
        super().__init__()
        self.line_idx = line_idx
        self.chip_idx = chip_idx
        self._drag_start = QPoint()

        is_token = chip.get("type", "text") == "token"
        val = str(chip.get("value", ""))
        display = TOKEN_LABELS.get(val, val) if is_token else f'"{val}"'

        if is_token:
            self.setStyleSheet(
                "QFrame { background-color: #2B2419; border: 1px solid #413728; border-radius: 6px; }"
            )
        else:
            self.setStyleSheet(
                "QFrame { background-color: #232329; border: 1px solid #2D2D36; border-radius: 6px; }"
            )

        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip("Drag to reorder" + ("" if is_token else " • Click text to edit"))

        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 3, 4, 3)
        lay.setSpacing(2)

        if is_token:
            lbl = QLabel(display)
            lbl.setStyleSheet("border: none; background: transparent; color: #EFC476; font-weight: 600; font-size: 12px;")
            lay.addWidget(lbl)
        else:
            b = QPushButton(display)
            b.setStyleSheet(
                "QPushButton { border: none; background: transparent; color: #DDDDE5; padding: 0 2px; font-size: 12px; }"
                "QPushButton:hover { color: #FFFFFF; }"
            )
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda: on_edit_text(line_idx, chip_idx))
            lay.addWidget(b)

        if chip_idx > 0:
            lb = QPushButton("◀")
            lb.setObjectName("miniIcon")
            lb.clicked.connect(lambda: on_move(line_idx, chip_idx, -1))
            lay.addWidget(lb)
        if chip_idx < total_in_line - 1:
            rb = QPushButton("▶")
            rb.setObjectName("miniIcon")
            rb.clicked.connect(lambda: on_move(line_idx, chip_idx, 1))
            lay.addWidget(rb)

        db = QPushButton("✕")
        db.setObjectName("miniIcon")
        db.setStyleSheet("QPushButton { border: none; background: transparent; color: #84848F; padding: 0 2px; } QPushButton:hover { color: #E58C8F; }")
        db.clicked.connect(lambda: on_remove(line_idx, chip_idx))
        lay.addWidget(db)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if not (event.buttons() & Qt.MouseButton.LeftButton):
            return
        if (event.position().toPoint() - self._drag_start).manhattanLength() < 8:
            return
        drag = QDrag(self)
        mime = QMimeData()
        mime.setData(self.MIME_TYPE, f"{self.line_idx}:{self.chip_idx}".encode("utf-8"))
        drag.setMimeData(mime)
        drag.setPixmap(self.grab())
        drag.exec(Qt.DropAction.MoveAction)


class LineDropRow(QFrame):
    def __init__(self, line_idx: int, is_active: bool, on_reorder, on_select) -> None:
        super().__init__()
        self.line_idx = line_idx
        self._on_reorder = on_reorder
        self._on_select = on_select
        self.setObjectName("lineRow")
        self.setProperty("active", "true" if is_active else "false")
        self.setAcceptDrops(True)

    def mousePressEvent(self, event) -> None:
        self._on_select(self.line_idx)
        super().mousePressEvent(event)

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasFormat(DraggableChip.MIME_TYPE):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        raw = bytes(event.mimeData().data(DraggableChip.MIME_TYPE)).decode("utf-8")
        try:
            src_line, src_idx = (int(x) for x in raw.split(":"))
        except Exception:
            return
        drop_x = event.position().x()
        target_idx = 0
        for ch in self.findChildren(DraggableChip):
            if drop_x > ch.x() + ch.width() / 2:
                target_idx = ch.chip_idx + 1
        self._on_reorder(src_line, src_idx, self.line_idx, target_idx)
        event.acceptProposedAction()


# Main Window — Discord RPC Focused, Elite Nexus visual reference only
class EDDiscordRPCWindow(QMainWindow):
    log_signal = Signal(str)
    rpc_status_signal = Signal(str, bool)
    update_check_signal = Signal(dict, bool)
    update_download_progress_signal = Signal(int, int)
    update_download_done_signal = Signal(str, str)

    PAGE_META = [
        ("Live Preview", "Real-time Discord Rich Presence card preview"),
        ("Editor", "Customize style presets, privacy, and lines per activity"),
        ("Art Assets", "Manage Discord Developer Portal image keys"),
        ("Sound Effects", "Configure alert sounds and per-event volume"),
        ("Alert Triggers", "Pick which events trigger Critical, Warning, and Notification alerts"),
        ("Carrier Webhook", "Discord embeds for Fleet Carrier jump notices"),
        ("Settings", "Connection, update interval, journal folder, and startup"),
    ]
    GROUP_SUBTABS = {
        0: [(0, "Live Preview"), (1, "Editor"), (2, "Art Assets")],
        1: [(3, "Sound Effects"), (4, "Alert Triggers"), (5, "Carrier Webhook")],
        2: [],
    }
    GROUP_DEFAULT_PAGE = {0: 0, 1: 3, 2: 6}
    PAGE_TO_GROUP = {0: 0, 1: 0, 2: 0, 3: 1, 4: 1, 5: 1, 6: 2}

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME}")
        self.resize(1100, 740)
        self.setMinimumSize(920, 620)
        self.config_mgr = ConfigManager()
        _icon_path = Path(os.path.dirname(os.path.abspath(__file__))) / "assets" / "app_icon.png"
        if not _icon_path.exists():
            _icon_path = self.config_mgr.path.parent / "assets" / "app_icon.png"
        self._app_icon = QIcon(str(_icon_path)) if _icon_path.exists() else create_ed_icon()
        self.setWindowIcon(self._app_icon)
        self.watcher = JournalWatcher(self.config_mgr.data.get("journal_dir", ""))
        self.rpc = RpcClient(
            on_status=lambda text, ok: self.rpc_status_signal.emit(text, ok),
            on_log=lambda msg: self.log_signal.emit(msg),
        )

        self.selected_activity = "every"
        self.selected_slot = "top"
        self.active_line_idx = 0
        self.preview_mode = "live"
        self.rotation_tick = 0
        self.live_state = GameState()
        self._rpc_status_text = "Stopped"
        self._rpc_connected = False
        self._state_lock = threading.Lock()
        self._poll_running = True
        self._ui_cache: dict[str, Any] = {}
        self._img_edits: dict[str, tuple[QLineEdit, QLineEdit]] = {}

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(300)
        self._save_timer.timeout.connect(self.config_mgr.save)

        self.log_signal.connect(self._append_log_ui)
        self.rpc_status_signal.connect(self._on_rpc_status_ui)
        self.update_check_signal.connect(self._on_update_check_result)
        self.update_download_progress_signal.connect(self._on_update_download_progress)
        self.update_download_done_signal.connect(self._on_update_download_done)
        self._latest_release_url = RELEASES_PAGE_URL
        self._latest_download_url = ""
        self._latest_asset_name = ""
        self._latest_asset_kind = ""
        self._latest_version_str = APP_VERSION
        self._downloading_update = False
        self._pending_update_path = ""
        self._pending_update_kind = ""

        # Shell: full-width top-nav layout (no left sidebar)
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        main_col = QVBoxLayout(root)
        main_col.setContentsMargins(14, 12, 14, 12)
        main_col.setSpacing(10)

        self._build_top_header(main_col)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_preview_page())
        self.stack.addWidget(self._build_editor_page())
        self.sound_mgr = SoundManager()
        self._wh_retry_queue = WebhookRetryQueue(self.config_mgr.path.parent)
        self._wh_last_retry_ts = 0.0
        self._sound_state_cache: dict[str, object] = {}
        self.stack.addWidget(self._build_images_page())
        self.stack.addWidget(self._build_sounds_page())
        self.stack.addWidget(self._build_triggers_page())
        self.stack.addWidget(self._build_webhook_page())
        self.stack.addWidget(self._build_settings_page())
        main_col.addWidget(self.stack, 1)

        self._setup_tray()
        self._append_log_ui(f"Loaded config from {self.config_mgr.path}")

        self._poll_thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._poll_thread.start()

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(900)
        self._tick_timer.timeout.connect(self._tick)
        self._tick_timer.start()

        self._user_stopped_rpc = False
        if (
            self.config_mgr.data.get("auto_start_rpc")
            and not self.config_mgr.data.get("only_when_game_running", False)
            and self.config_mgr.data.get("client_id")
        ):
            QTimer.singleShot(350, self._start_rpc)

        self._refresh_editor_ui()
        self._switch_page(0)
        QTimer.singleShot(2000, lambda: self._run_update_check(manual=False))

    # Full-width top navigation bar (no left sidebar)
    def _build_top_header(self, main_col: QVBoxLayout) -> None:
        nav_card = QFrame()
        nav_card.setObjectName("topNavBar")
        row1 = QHBoxLayout(nav_card)
        row1.setContentsMargins(12, 8, 10, 8)
        row1.setSpacing(12)

        # Brand
        brand = QHBoxLayout()
        brand.setSpacing(8)
        logo = QLabel()
        logo.setPixmap(self._app_icon.pixmap(26, 26))
        brand.addWidget(logo)
        bt = QLabel("ED System Panel")
        bt.setObjectName("brandTitle")
        bv = QLabel(f"v{APP_VERSION}")
        bv.setObjectName("brandSub")
        brand.addWidget(bt)
        brand.addWidget(bv)
        row1.addLayout(brand)

        vsep0 = QFrame()
        vsep0.setObjectName("vSep")
        vsep0.setFixedHeight(18)
        row1.addWidget(vsep0)

        # Primary 3-group navigation tabs
        self.nav_buttons: list[QPushButton] = []
        for gidx, label in enumerate(("Discord RPC", "Alerts && Events", "Settings")):
            b = QPushButton(label)
            b.setObjectName("topNavBtn")
            b.setAccessibleName(label)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            target_page = self.GROUP_DEFAULT_PAGE[gidx]
            b.clicked.connect(lambda _=False, i=target_page: self._switch_page(i))
            row1.addWidget(b)
            self.nav_buttons.append(b)

        row1.addStretch(1)

        # Status pill + Start RPC
        pill = QFrame()
        pill.setObjectName("topStatusPill")
        pl = QHBoxLayout(pill)
        pl.setContentsMargins(12, 4, 6, 4)
        pl.setSpacing(10)

        self.top_discord_lbl = QLabel("● Stopped")
        self.top_discord_lbl.setObjectName("topStatusText")
        pl.addWidget(self.top_discord_lbl)

        sep = QFrame()
        sep.setObjectName("vSep")
        sep.setFixedHeight(14)
        pl.addWidget(sep)

        self.top_live_lbl = QLabel("● Waiting")
        self.top_live_lbl.setObjectName("topStatusText")
        pl.addWidget(self.top_live_lbl)

        self.start_btn = QPushButton("Start RPC")
        self.start_btn.setObjectName("topPillBtn")
        self.start_btn.setAccessibleName("Start or stop Discord RPC")
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_btn.clicked.connect(self._toggle_rpc)
        pl.addWidget(self.start_btn)
        row1.addWidget(pill, 0, Qt.AlignmentFlag.AlignVCenter)

        # Direct Tray & Quit actions
        tray_btn = QPushButton("Tray")
        tray_btn.setObjectName("sbActionBtn")
        tray_btn.setAccessibleName("Hide to system tray")
        tray_btn.setToolTip("Hide to system tray")
        tray_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        tray_btn.clicked.connect(self._hide_to_tray)
        row1.addWidget(tray_btn)

        quit_btn = QPushButton("Quit")
        quit_btn.setObjectName("quitBtn")
        quit_btn.setAccessibleName("Quit ED System Panel")
        quit_btn.setToolTip("Stop RPC and exit immediately")
        quit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        quit_btn.clicked.connect(self._quit_app)
        row1.addWidget(quit_btn)

        main_col.addWidget(nav_card)

        # Hidden update notification banner (shown only when a newer GitHub release exists)
        self.update_banner = QFrame()
        self.update_banner.setObjectName("updateBanner")
        ubl = QHBoxLayout(self.update_banner)
        ubl.setContentsMargins(14, 7, 10, 7)
        ubl.setSpacing(10)
        self.update_banner_lbl = QLabel("")
        self.update_banner_lbl.setStyleSheet("color: #EFC476; font-size: 13px; font-weight: 600;")
        ubl.addWidget(self.update_banner_lbl, 1)
        self.ub_dl_btn = QPushButton("Download")
        self.ub_dl_btn.setObjectName("accentBtn")
        self.ub_dl_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ub_dl_btn.clicked.connect(self._start_update_download)
        ubl.addWidget(self.ub_dl_btn)
        ub_x = QPushButton("Dismiss")
        ub_x.setObjectName("sbActionBtn")
        ub_x.setCursor(Qt.CursorShape.PointingHandCursor)
        ub_x.clicked.connect(lambda: self.update_banner.setVisible(False))
        ubl.addWidget(ub_x)
        self.update_banner.setVisible(False)
        main_col.addWidget(self.update_banner)

        # Row 2: Contextual sub-tabs (left) + Quick Controls (right)
        sub_row_wrap = QFrame()
        sub_row_wrap.setObjectName("subtabBar")
        sub_row = QHBoxLayout(sub_row_wrap)
        sub_row.setContentsMargins(6, 5, 10, 5)
        sub_row.setSpacing(6)

        self.subtab_layout = QHBoxLayout()
        self.subtab_layout.setContentsMargins(0, 0, 0, 0)
        self.subtab_layout.setSpacing(4)
        self._subtab_group_loaded = -1
        self._subtab_buttons: dict[int, QPushButton] = {}
        sub_row.addLayout(self.subtab_layout)
        sub_row.addStretch(1)

        self.sb_mute_cb = QCheckBox("Mute Sounds")
        self.sb_mute_cb.setObjectName("quickToggle")
        self.sb_mute_cb.setAccessibleName("Mute Sounds")
        self.sb_mute_cb.setChecked(not bool(self.config_mgr.data.get("sounds", {}).get("enabled", True)))
        self.sb_mute_cb.toggled.connect(self._on_quick_mute_sounds)
        sub_row.addWidget(self.sb_mute_cb)

        self.sb_pause_wh_cb = QCheckBox("Pause Webhook")
        self.sb_pause_wh_cb.setObjectName("quickToggle")
        self.sb_pause_wh_cb.setAccessibleName("Pause Carrier Webhook")
        self.sb_pause_wh_cb.setChecked(not bool(self.config_mgr.data.get("carrier_webhook", {}).get("enabled", True)))
        self.sb_pause_wh_cb.toggled.connect(self._on_quick_pause_webhook)
        sub_row.addWidget(self.sb_pause_wh_cb)

        main_col.addWidget(sub_row_wrap)

        # Compact page title + subtitle line
        trow = QHBoxLayout()
        trow.setContentsMargins(4, 2, 4, 0)
        trow.setSpacing(10)
        self.page_title_lbl = QLabel("Live Preview")
        self.page_title_lbl.setObjectName("pageTitle")
        self.page_sub_lbl = QLabel("")
        self.page_sub_lbl.setObjectName("pageSub")
        trow.addWidget(self.page_title_lbl)
        trow.addWidget(self.page_sub_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
        trow.addStretch(1)
        main_col.addLayout(trow)

    def _rebuild_subtabs(self, group_idx: int) -> None:
        while self.subtab_layout.count():
            item = self.subtab_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._subtab_buttons.clear()
        tabs = self.GROUP_SUBTABS.get(group_idx, [])
        for pidx, label in tabs:
            b = QPushButton(label)
            b.setObjectName("subtabBtn")
            b.setAccessibleName(label)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, i=pidx: self._switch_page(i))
            self.subtab_layout.addWidget(b)
            self._subtab_buttons[pidx] = b
        self._subtab_group_loaded = group_idx

    def _switch_page(self, idx: int) -> None:
        self.stack.setCurrentIndex(idx)
        title, sub = self.PAGE_META[idx]
        self.page_title_lbl.setText(title)
        self.page_sub_lbl.setText(sub)
        group_idx = self.PAGE_TO_GROUP.get(idx, 0)
        for i, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", "true" if i == group_idx else "false")
            self._repolish(btn)
        if self._subtab_group_loaded != group_idx:
            self._rebuild_subtabs(group_idx)
        for pidx, sbtn in self._subtab_buttons.items():
            sbtn.setProperty("active", "true" if pidx == idx else "false")
            self._repolish(sbtn)
        if idx == 2:
            self._refresh_images_page()
        elif idx == 3:
            self._refresh_sounds_page()
        elif idx == 4:
            self._refresh_triggers_page()
        elif idx == 6:
            self._refresh_health_check()
        elif idx == 0:
            self._refresh_summary_card()

    # Page 0: Live Preview (100% Discord RPC focused)
    def _build_preview_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(2, 2, 4, 12)
        lay.setSpacing(12)

        row = QHBoxLayout()
        row.setSpacing(12)

        # Discord Activity Card Preview
        prev_card = QFrame()
        prev_card.setObjectName("card")
        pl = QVBoxLayout(prev_card)
        pl.setContentsMargins(18, 16, 18, 16)
        pl.setSpacing(12)

        ph = QHBoxLayout()
        pt = QLabel("Playing a game")
        pt.setObjectName("cardTitle")
        ph.addWidget(pt)
        ph.addStretch(1)

        self._preview_label_to_key = {"Live (from game)": "live"}
        self.preview_combo = QComboBox()
        self.preview_combo.addItem("Live (from game)")
        for key, label in ACTIVITIES:
            if key != "every":
                self._preview_label_to_key[label] = key
                self.preview_combo.addItem(label)
        self.preview_combo.setMinimumWidth(180)
        self.preview_combo.currentTextChanged.connect(self._on_preview_mode_change)
        ph.addWidget(self.preview_combo)
        pl.addLayout(ph)

        dc_card = QFrame()
        dc_card.setObjectName("innerSurface")
        dc_lay = QVBoxLayout(dc_card)
        dc_lay.setContentsMargins(16, 16, 16, 14)
        dc_lay.setSpacing(12)

        inner_row = QHBoxLayout()
        inner_row.setSpacing(14)

        img_wrap = QWidget()
        img_wrap.setFixedSize(82, 82)
        self.preview_big_img = QPushButton("NO\nIMG", img_wrap)
        self.preview_big_img.setObjectName("bigImgBtn")
        self.preview_big_img.setGeometry(0, 0, 74, 74)
        self.preview_big_img.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_big_img.clicked.connect(lambda: self._jump_edit_slot("large_text"))

        self.preview_small_img = QPushButton("·", img_wrap)
        self.preview_small_img.setObjectName("smallImgBtn")
        self.preview_small_img.setGeometry(56, 56, 24, 24)
        self.preview_small_img.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_small_img.clicked.connect(lambda: self._jump_edit_slot("small_text"))
        inner_row.addWidget(img_wrap, 0, Qt.AlignmentFlag.AlignTop)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        gt = QLabel("Elite Dangerous")
        gt.setStyleSheet("font-size: 14px; font-weight: 700; color: #FFFFFF; padding-left: 6px;")
        text_col.addWidget(gt)

        self.preview_top_btn = QPushButton("—")
        self.preview_top_btn.setObjectName("previewLine")
        self.preview_top_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_top_btn.clicked.connect(lambda: self._jump_edit_slot("top"))
        text_col.addWidget(self.preview_top_btn)

        self.preview_second_btn = QPushButton("—")
        self.preview_second_btn.setObjectName("previewSubLine")
        self.preview_second_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_second_btn.clicked.connect(lambda: self._jump_edit_slot("second"))
        text_col.addWidget(self.preview_second_btn)

        self.preview_elapsed_lbl = QLabel("Timer hidden")
        self.preview_elapsed_lbl.setStyleSheet("color: #9E9EAD; font-size: 12px; font-weight: 500; padding-left: 6px; padding-top: 2px;")
        text_col.addWidget(self.preview_elapsed_lbl)
        text_col.addStretch(1)
        inner_row.addLayout(text_col, 1)
        dc_lay.addLayout(inner_row)

        hover_col = QVBoxLayout()
        hover_col.setSpacing(3)
        self.preview_large_hover = QLabel("Big hover: —")
        self.preview_large_hover.setObjectName("muted")
        self.preview_large_hover.setWordWrap(True)
        hover_col.addWidget(self.preview_large_hover)
        self.preview_small_hover = QLabel("Small hover: —")
        self.preview_small_hover.setObjectName("muted")
        self.preview_small_hover.setWordWrap(True)
        hover_col.addWidget(self.preview_small_hover)
        dc_lay.addLayout(hover_col)
        pl.addWidget(dc_card)

        pf = QHBoxLayout()
        hint = QLabel("Click any line or picture to edit it.")
        hint.setObjectName("muted")
        pf.addWidget(hint)
        pf.addStretch(1)
        nxt = QPushButton("Next line")
        nxt.clicked.connect(self._advance_rotation)
        pf.addWidget(nxt)
        ed_btn = QPushButton("Open Editor")
        ed_btn.setObjectName("accentBtn")
        ed_btn.clicked.connect(lambda: self._switch_page(1))
        pf.addWidget(ed_btn)
        pl.addLayout(pf)
        row.addWidget(prev_card, 7)

        # Active RPC Configuration Summary card (purely RPC-related)
        sum_card = QFrame()
        sum_card.setObjectName("card")
        sl = QVBoxLayout(sum_card)
        sl.setContentsMargins(18, 16, 18, 16)
        sl.setSpacing(10)
        st = QLabel("Active setup")
        st.setObjectName("cardTitle")
        sl.addWidget(st)

        self.sum_style_lbl = self._make_kv_row(sl, "Style preset", "Default")
        self.sum_privacy_lbl = self._make_kv_row(sl, "Privacy", "Everything")
        self.sum_interval_lbl = self._make_kv_row(sl, "Update interval", "15s")
        self.sum_overrides_lbl = self._make_kv_row(sl, "Custom activities", "3")
        self.sum_assets_lbl = self._make_kv_row(sl, "Art assets set", "0")
        self.sum_client_lbl = self._make_kv_row(sl, "Client ID", "Not set")

        sl.addStretch(1)
        btn_row = QHBoxLayout()

        sl.addLayout(btn_row)
        row.addWidget(sum_card, 4)

        lay.addLayout(row)

        # Customized Activities overview card
        ov_card = QFrame()
        ov_card.setObjectName("card")
        ol = QVBoxLayout(ov_card)
        ol.setContentsMargins(18, 16, 18, 16)
        ol.setSpacing(10)
        ot = QLabel("Activities with custom rules or images")
        ot.setObjectName("cardTitle")
        ol.addWidget(ot)
        self.ov_wrap = QWidget()
        self.ov_flow = FlowLayout(self.ov_wrap, margin=0, h_spacing=6, v_spacing=6)
        ol.addWidget(self.ov_wrap)
        lay.addWidget(ov_card)

        lay.addStretch(1)
        scroll.setWidget(body)
        return scroll

    def _make_kv_row(self, parent_lay: QVBoxLayout, key: str, default_val: str) -> QLabel:
        r = QHBoxLayout()
        kl = QLabel(key)
        kl.setObjectName("muted")
        vl = QLabel(default_val)
        vl.setObjectName("valueText")
        r.addWidget(kl)
        r.addStretch(1)
        r.addWidget(vl)
        parent_lay.addLayout(r)
        return vl

    def _refresh_summary_card(self) -> None:
        style_key = self.config_mgr.data.get("style_preset", "default")
        self.sum_style_lbl.setText(STYLE_PRESETS.get(style_key, {}).get("label", "Default"))
        priv_key = self.config_mgr.data.get("privacy", {}).get("mode", "everything")
        self.sum_privacy_lbl.setText(PRIVACY_PRESETS.get(priv_key, {}).get("label", "Custom"))
        self.sum_interval_lbl.setText(f"{max(15, int(self.config_mgr.data.get('update_interval', 15)))}s")

        custom_acts = [
            k
            for k, _ in ACTIVITIES
            if k != "every"
            and (
                self.config_mgr.data.get("lines", {}).get(k)
                or self.config_mgr.get_image_key(k, "large_image")
                or self.config_mgr.get_image_key(k, "small_image")
            )
        ]
        self.sum_overrides_lbl.setText(str(len(custom_acts)))

        asset_count = sum(
            (1 if self.config_mgr.get_image_key(k, "large_image") else 0)
            + (1 if self.config_mgr.get_image_key(k, "small_image") else 0)
            for k, _ in ACTIVITIES
        )
        self.sum_assets_lbl.setText(str(asset_count))
        cid = self.config_mgr.data.get("client_id", "").strip()
        self.sum_client_lbl.setText("Configured" if cid else "Not set")

        self._clear_layout(self.ov_flow)
        if not custom_acts:
            lbl = QLabel("All activities currently inherit from 'Every activity'.")
            lbl.setObjectName("muted")
            self.ov_flow.addWidget(lbl)
        else:
            for k in custom_acts:
                b = QPushButton(ACTIVITY_LABELS[k])
                b.setObjectName("pillBtn")
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda _=False, key=k: self._jump_edit_activity(key))
                self.ov_flow.addWidget(b)

    def _jump_edit_activity(self, key: str) -> None:
        self.selected_activity = key
        self.active_line_idx = 0
        self._refresh_editor_ui()
        self._switch_page(1)

    def _jump_edit_slot(self, slot: str) -> None:
        self.selected_slot = slot
        self.active_line_idx = 0
        self._refresh_editor_ui()
        self._switch_page(1)

    # Page 1: Editor
    def _build_editor_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(2, 2, 4, 12)
        lay.setSpacing(12)

        top_card = QFrame()
        top_card.setObjectName("card")
        tl = QVBoxLayout(top_card)
        tl.setContentsMargins(16, 14, 16, 14)
        tl.setSpacing(10)

        st_lbl = QLabel("Style preset")
        st_lbl.setObjectName("cardTitle")
        tl.addWidget(st_lbl)

        grid = QGridLayout()
        grid.setSpacing(8)
        self.style_buttons: dict[str, QPushButton] = {}
        for idx, (pkey, pdata) in enumerate(STYLE_PRESETS.items()):
            r, c = divmod(idx, 4)
            btn = QPushButton(f"{pdata['label']}\n{pdata['subtitle']}")
            btn.setObjectName("styleCard")
            btn.setMinimumHeight(54)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, k=pkey: self._apply_style(k))
            grid.addWidget(btn, r, c)
            self.style_buttons[pkey] = btn
        tl.addLayout(grid)

        priv_row = QHBoxLayout()
        plbl = QLabel("Privacy")
        plbl.setObjectName("cardTitle")
        plbl.setFixedWidth(70)
        priv_row.addWidget(plbl)
        priv_wrap = QWidget()
        priv_flow = FlowLayout(priv_wrap, margin=0, h_spacing=6, v_spacing=6)
        self.privacy_buttons: dict[str, QPushButton] = {}
        for mkey, mdata in PRIVACY_PRESETS.items():
            btn = QPushButton(mdata["label"])
            btn.setObjectName("pillBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, k=mkey: self._apply_privacy(k))
            priv_flow.addWidget(btn)
            self.privacy_buttons[mkey] = btn
        priv_row.addWidget(priv_wrap, 1)
        tl.addLayout(priv_row)
        lay.addWidget(top_card)

        cust_card = QFrame()
        cust_card.setObjectName("card")
        cl = QVBoxLayout(cust_card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(10)

        a_lbl = QLabel("Activity")
        a_lbl.setObjectName("cardTitle")
        cl.addWidget(a_lbl)

        act_wrap = QWidget()
        act_flow = FlowLayout(act_wrap, margin=0, h_spacing=6, v_spacing=6)
        self.activity_buttons: dict[str, QPushButton] = {}
        for akey, alabel in ACTIVITIES:
            btn = QPushButton(alabel)
            btn.setObjectName("pillBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, k=akey: self._select_activity(k))
            act_flow.addWidget(btn)
            self.activity_buttons[akey] = btn
        cl.addWidget(act_wrap)

        slot_row = QHBoxLayout()
        slot_row.setSpacing(8)
        slbl = QLabel("Slot")
        slbl.setObjectName("cardTitle")
        slot_row.addWidget(slbl)
        self.slot_buttons: dict[str, QPushButton] = {}
        for skey, slabel in SLOTS:
            btn = QPushButton(slabel)
            btn.setObjectName("pillBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, k=skey: self._select_slot(k))
            slot_row.addWidget(btn)
            self.slot_buttons[skey] = btn
        slot_row.addStretch(1)
        self.reset_override_btn = QPushButton("Clear override")
        self.reset_override_btn.clicked.connect(self._reset_current_override)
        slot_row.addWidget(self.reset_override_btn)
        cl.addLayout(slot_row)

        self.image_key_box = QFrame()
        self.image_key_box.setObjectName("innerSurface")
        ik = QHBoxLayout(self.image_key_box)
        ik.setContentsMargins(12, 8, 12, 8)
        ik.setSpacing(8)
        self.image_key_lbl = QLabel("Image key:")
        self.image_key_lbl.setStyleSheet("font-weight: 600;")
        ik.addWidget(self.image_key_lbl)
        self.image_key_edit = QLineEdit()
        self.image_key_edit.setPlaceholderText("Leave empty, or enter Discord art asset key / https:// URL")
        self.image_key_edit.returnPressed.connect(self._save_image_key)
        self.image_key_edit.editingFinished.connect(self._save_image_key)
        ik.addWidget(self.image_key_edit, 1)
        save_k = QPushButton("Save key")
        save_k.setObjectName("accentBtn")
        save_k.clicked.connect(self._save_image_key)
        ik.addWidget(save_k)
        cl.addWidget(self.image_key_box)

        self.lines_container = QVBoxLayout()
        self.lines_container.setSpacing(8)
        cl.addLayout(self.lines_container)

        ar = QHBoxLayout()
        add_ln = QPushButton("+ Add rotating line")
        add_ln.setObjectName("linkBtn")
        add_ln.clicked.connect(self._add_rotating_line)
        ar.addWidget(add_ln)
        ar.addStretch(1)
        dh = QLabel("Drag chips to reorder, or use ◀ ▶")
        dh.setObjectName("muted")
        ar.addWidget(dh)
        cl.addLayout(ar)
        lay.addWidget(cust_card)

        pal_card = QFrame()
        pal_card.setObjectName("card")
        pl = QVBoxLayout(pal_card)
        pl.setContentsMargins(16, 14, 16, 14)
        pl.setSpacing(8)

        self.add_to_title = QLabel("Insert into Top line")
        self.add_to_title.setObjectName("cardTitle")
        pl.addWidget(self.add_to_title)

        for cat_name, items in TOKEN_CATEGORIES:
            r = QHBoxLayout()
            r.setSpacing(10)
            clbl = QLabel(cat_name.title())
            clbl.setObjectName("muted")
            clbl.setFixedWidth(100)
            r.addWidget(clbl, 0, Qt.AlignmentFlag.AlignTop)
            wrap = QWidget()
            flow = FlowLayout(wrap, margin=0, h_spacing=6, v_spacing=6)
            for tkey, tlabel in items:
                b = QPushButton(tlabel)
                b.setObjectName("tokenBtn")
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda _=False, k=tkey: self._append_chip({"type": "token", "value": k}))
                flow.addWidget(b)
            r.addWidget(wrap, 1)
            pl.addLayout(r)

        tr = QHBoxLayout()
        tr.addSpacing(110)
        add_t = QPushButton("+ Text / separator")
        add_t.setObjectName("addTextBtn")
        add_t.clicked.connect(self._prompt_add_text_chip)
        tr.addWidget(add_t)
        tr.addStretch(1)
        pl.addLayout(tr)
        lay.addWidget(pal_card)

        lay.addStretch(1)
        scroll.setWidget(body)
        return scroll

    # Page 2: Art Assets
    def _build_images_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(2, 2, 4, 12)
        lay.setSpacing(12)

        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(10)

        note = QLabel(
            "Discord Art Asset key or https:// image URL. "
            "Leave blank to fall back to 'Every activity', or omit the image if both are empty."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        cl.addWidget(note)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)
        for col, h in enumerate(("Activity", "Big picture key", "Small picture key")):
            hl = QLabel(h)
            hl.setObjectName("cardTitle")
            grid.addWidget(hl, 0, col)

        row_idx = 0
        for akey, alabel in ACTIVITIES:
            if akey == "multicrew":
                continue
            row_idx += 1
            al = QLabel(alabel)
            al.setStyleSheet("color: #EAEAEF; font-weight: 600;" if akey == "every" else "color: #D2D2DC; font-weight: 500;")
            big_e = QLineEdit(self.config_mgr.get_image_key(akey, "large_image"))
            big_e.setPlaceholderText("e.g. big_default" if akey == "every" else "Use default setting")
            sm_e = QLineEdit(self.config_mgr.get_image_key(akey, "small_image"))
            sm_e.setPlaceholderText("e.g. small_ed" if akey == "every" else "Use default setting")
            grid.addWidget(al, row_idx, 0)
            grid.addWidget(big_e, row_idx, 1)
            grid.addWidget(sm_e, row_idx, 2)
            self._img_edits[akey] = (big_e, sm_e)
        cl.addLayout(grid)

        ov_title = QLabel("Status overrides (Small picture)")
        ov_title.setObjectName("cardTitle")
        cl.addWidget(ov_title)
        ov_note = QLabel(
            "Overrides the small picture on top of any activity when you're in a Wing or Multicrew."
        )
        ov_note.setObjectName("muted")
        ov_note.setWordWrap(True)
        cl.addWidget(ov_note)

        ov_grid = QGridLayout()
        ov_grid.setHorizontalSpacing(12)
        ov_grid.setVerticalSpacing(8)
        self._wing_img_edit = QLineEdit(self.config_mgr.get_special_image_key("wing_small_image"))
        self._wing_img_edit.setPlaceholderText("e.g. small_wing")
        wing_lbl = QLabel("In a wing / team")
        wing_lbl.setStyleSheet("color: #EAEAEF; font-weight: 600;")
        ov_grid.addWidget(wing_lbl, 0, 0)
        ov_grid.addWidget(self._wing_img_edit, 0, 1)

        self._crew_img_edit = QLineEdit(self.config_mgr.get_special_image_key("crew_small_image"))
        self._crew_img_edit.setPlaceholderText("e.g. small_crew")
        crew_lbl = QLabel("In multicrew / telepresence")
        crew_lbl.setStyleSheet("color: #EAEAEF; font-weight: 600;")
        ov_grid.addWidget(crew_lbl, 1, 0)
        ov_grid.addWidget(self._crew_img_edit, 1, 1)
        ov_grid.setColumnStretch(1, 1)
        cl.addLayout(ov_grid)

        br = QHBoxLayout()
        self._img_save_status = QLabel("")
        self._img_save_status.setStyleSheet("color: #6CC98E; font-size: 13px; font-weight: 500;")
        br.addWidget(self._img_save_status)
        br.addStretch(1)
        self._save_all_img_btn = QPushButton("Save all image keys")
        self._save_all_img_btn.setObjectName("accentBtn")
        self._save_all_img_btn.clicked.connect(self._save_all_image_keys)
        br.addWidget(self._save_all_img_btn)
        cl.addLayout(br)
        lay.addWidget(card)
        lay.addStretch(1)
        scroll.setWidget(body)
        return scroll

    def _refresh_images_page(self) -> None:
        for akey, (big_e, sm_e) in self._img_edits.items():
            big_e.setText(self.config_mgr.get_image_key(akey, "large_image"))
            sm_e.setText(self.config_mgr.get_image_key(akey, "small_image"))
        if hasattr(self, "_wing_img_edit"):
            self._wing_img_edit.setText(self.config_mgr.get_special_image_key("wing_small_image"))
        if hasattr(self, "_crew_img_edit"):
            self._crew_img_edit.setText(self.config_mgr.get_special_image_key("crew_small_image"))

    def _save_all_image_keys(self) -> None:
        for akey, (big_e, sm_e) in self._img_edits.items():
            self.config_mgr.set_image_key(akey, "large_image", big_e.text())
            self.config_mgr.set_image_key(akey, "small_image", sm_e.text())
        if hasattr(self, "_wing_img_edit"):
            self.config_mgr.set_special_image_key("wing_small_image", self._wing_img_edit.text())
        if hasattr(self, "_crew_img_edit"):
            self.config_mgr.set_special_image_key("crew_small_image", self._crew_img_edit.text())
        self.config_mgr.save()
        stamp = datetime.now().strftime("%H:%M:%S")
        self._append_log_ui("Saved all Art Asset keys.")
        if hasattr(self, "_img_save_status"):
            self._img_save_status.setText(f"✓ Saved to config.json at {stamp}")
            QTimer.singleShot(4000, lambda: self._img_save_status.setText(""))
        if hasattr(self, "_save_all_img_btn"):
            self._save_all_img_btn.setText("Saved ✓")
            QTimer.singleShot(1800, lambda: self._save_all_img_btn.setText("Save all image keys"))
        self._refresh_preview()
        self._refresh_summary_card()

    # Page 3: Sounds
    def _build_sounds_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(2, 2, 4, 12)
        lay.setSpacing(12)

        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(10)

        top_row = QHBoxLayout()
        self.sounds_enabled_cb = QCheckBox("Enable activity sound effects")
        self.sounds_enabled_cb.setChecked(
            bool(self.config_mgr.data.get("sounds", {}).get("enabled", False))
        )
        top_row.addWidget(self.sounds_enabled_cb)
        top_row.addStretch(1)
        preset_btn = QPushButton("Fill default chimes")
        preset_btn.clicked.connect(self._apply_default_chimes)
        top_row.addWidget(preset_btn)
        clear_btn = QPushButton("Clear all")
        clear_btn.clicked.connect(self._clear_all_sounds)
        top_row.addWidget(clear_btn)
        cl.addLayout(top_row)

        note = QLabel(
            "Pick a built-in chime or browse any audio file (.wav, .mp3, .ogg, .m4a, .flac) "
            "to play automatically when your in-game activity changes."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        cl.addWidget(note)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(7)
        self._sound_combos: dict[str, QComboBox] = {}
        self._sound_labels: dict[str, QLabel] = {}
        self._sound_values: dict[str, str] = {}
        self._sound_vol_sliders: dict[str, QSlider] = {}
        self._sound_vol_labels: dict[str, QLabel] = {}

        row_idx = 0
        for group_name, items in SOUND_GROUPS:
            gh = QLabel(group_name)
            gh.setStyleSheet("color: #EFC476; font-size: 13px; font-weight: 700; padding-top: 8px;")
            grid.addWidget(gh, row_idx, 0, 1, 5)
            row_idx += 1
            for ekey, elabel in items:
                cur = self.config_mgr.get_sound_event(ekey)
                self._sound_values[ekey] = cur

                el = QLabel(elabel)
                el.setStyleSheet("color: #EAEAEF; font-weight: 500;")
                grid.addWidget(el, row_idx, 0)

                val_lbl = QLabel(describe_sound(cur))
                val_lbl.setStyleSheet("color: #A8A8B6; font-weight: 500;" if not cur else "color: #EFC476;")
                self._sound_labels[ekey] = val_lbl
                grid.addWidget(val_lbl, row_idx, 1)

                combo = QComboBox()
                combo.addItem("Off", "")
                for bkey, bname in BUILTIN_SOUNDS.items():
                    combo.addItem(bname, bkey)
                combo.addItem("Custom file…", "__custom__")
                idx = combo.findData(cur) if (not cur or cur in BUILTIN_SOUNDS) else combo.findData("__custom__")
                if idx >= 0:
                    combo.setCurrentIndex(idx)
                combo.currentIndexChanged.connect(
                    lambda _i, k=ekey, cb=combo: self._on_sound_combo(k, cb)
                )
                self._sound_combos[ekey] = combo
                grid.addWidget(combo, row_idx, 2)

                acts = QHBoxLayout()
                acts.setSpacing(6)
                browse_b = QPushButton("Browse…")
                browse_b.clicked.connect(lambda _=False, k=ekey: self._browse_sound_file(k))
                acts.addWidget(browse_b)
                test_b = QPushButton("▶")
                test_b.setFixedWidth(34)
                test_b.setToolTip("Test sound")
                test_b.clicked.connect(lambda _=False, k=ekey: self._test_sound_event(k))
                acts.addWidget(test_b)
                clr_b = QPushButton("✕")
                clr_b.setFixedWidth(30)
                clr_b.setToolTip("Clear")
                clr_b.clicked.connect(lambda _=False, k=ekey: self._set_sound_value(k, ""))
                acts.addWidget(clr_b)
                vwrap = QWidget()
                vlay = QHBoxLayout(vwrap)
                vlay.setContentsMargins(0, 0, 0, 0)
                vlay.setSpacing(6)
                vs = QSlider(Qt.Orientation.Horizontal)
                vs.setRange(0, 100)
                vs.setFixedWidth(84)
                cur_v = self.config_mgr.get_sound_volume(ekey)
                vs.setValue(cur_v)
                vl = QLabel(f"{cur_v}%")
                vl.setFixedWidth(36)
                vl.setStyleSheet("color: #EFC476; font-size: 12px; font-weight: 600;")
                vs.valueChanged.connect(lambda v, lbl=vl: lbl.setText(f"{v}%"))
                vlay.addWidget(vs)
                vlay.addWidget(vl)
                self._sound_vol_sliders[ekey] = vs
                self._sound_vol_labels[ekey] = vl
                grid.addWidget(vwrap, row_idx, 3)

                wrap = QWidget()
                wrap.setLayout(acts)
                grid.addWidget(wrap, row_idx, 4)
                row_idx += 1

        grid.setColumnStretch(1, 1)
        cl.addLayout(grid)

        br = QHBoxLayout()
        self._sound_save_status = QLabel("")
        self._sound_save_status.setStyleSheet("color: #6CC98E; font-size: 13px; font-weight: 500;")
        br.addWidget(self._sound_save_status)
        br.addStretch(1)
        self._save_sounds_btn = QPushButton("Save sound settings")
        self._save_sounds_btn.setObjectName("accentBtn")
        self._save_sounds_btn.clicked.connect(self._save_sound_settings)
        br.addWidget(self._save_sounds_btn)
        cl.addLayout(br)

        lay.addWidget(card)
        lay.addStretch(1)
        scroll.setWidget(body)
        return scroll

    def _set_sound_value(self, ekey: str, val: str) -> None:
        self._sound_values[ekey] = val
        lbl = self._sound_labels.get(ekey)
        if lbl is not None:
            lbl.setText(describe_sound(val))
            lbl.setStyleSheet("color: #A8A8B6; font-weight: 500;" if not val else "color: #EFC476;")
        cb = self._sound_combos.get(ekey)
        if cb is not None:
            cb.blockSignals(True)
            idx = cb.findData(val) if (not val or val in BUILTIN_SOUNDS) else cb.findData("__custom__")
            if idx >= 0:
                cb.setCurrentIndex(idx)
            cb.blockSignals(False)

    def _on_sound_combo(self, ekey: str, cb: QComboBox) -> None:
        data = cb.currentData()
        if data == "__custom__":
            self._browse_sound_file(ekey)
            return
        self._set_sound_value(ekey, str(data or ""))

    def _browse_sound_file(self, ekey: str) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose sound effect file",
            "",
            "Audio Files (*.wav *.mp3 *.ogg *.m4a *.flac *.wma);;All Files (*.*)",
        )
        if path:
            self._set_sound_value(ekey, path)
        else:
            self._set_sound_value(ekey, self._sound_values.get(ekey, ""))

    def _test_sound_event(self, ekey: str) -> None:
        val = self._sound_values.get(ekey, "")
        if val:
            vs = self._sound_vol_sliders.get(ekey)
            self.sound_mgr.play(val, event_key="", cooldown=0.0, volume=vs.value() if vs else 80)

    def _apply_default_chimes(self) -> None:
        for ekey, _ in SOUND_EVENTS:
            self._set_sound_value(ekey, DEFAULT_CHIME_PRESET.get(ekey, ""))
        self.sounds_enabled_cb.setChecked(True)

    def _clear_all_sounds(self) -> None:
        for ekey, _ in SOUND_EVENTS:
            self._set_sound_value(ekey, "")

    def _refresh_sounds_page(self) -> None:
        self.sounds_enabled_cb.setChecked(
            bool(self.config_mgr.data.get("sounds", {}).get("enabled", False))
        )
        for ekey, vs in self._sound_vol_sliders.items():
            v = self.config_mgr.get_sound_volume(ekey)
            vs.setValue(v)
            lbl = self._sound_vol_labels.get(ekey)
            if lbl is not None:
                lbl.setText(f"{v}%")
        for ekey, _ in SOUND_EVENTS:
            self._set_sound_value(ekey, self.config_mgr.get_sound_event(ekey))

    def _save_sound_settings(self) -> None:
        self.config_mgr.data.setdefault("sounds", {})["enabled"] = (
            self.sounds_enabled_cb.isChecked()
        )
        for ekey, _ in SOUND_EVENTS:
            self.config_mgr.set_sound_event(ekey, self._sound_values.get(ekey, ""))
            vs = self._sound_vol_sliders.get(ekey)
            if vs is not None:
                self.config_mgr.set_sound_volume(ekey, vs.value())
        self.config_mgr.save()
        stamp = datetime.now().strftime("%H:%M:%S")
        muted = not self.sounds_enabled_cb.isChecked()
        if hasattr(self, "_tray_mute_act"):
            self._tray_mute_act.setChecked(muted)
        if hasattr(self, "sb_mute_cb"):
            self.sb_mute_cb.blockSignals(True)
            self.sb_mute_cb.setChecked(muted)
            self.sb_mute_cb.blockSignals(False)
        self._append_log_ui("Saved sound settings.")
        self._sound_save_status.setText(f"✓ Saved to config.json at {stamp}")
        QTimer.singleShot(4000, lambda: self._sound_save_status.setText(""))
        self._save_sounds_btn.setText("Saved ✓")
        QTimer.singleShot(1800, lambda: self._save_sounds_btn.setText("Save sound settings"))

    def _show_toast(self, title: str, message: str, icon_type: QSystemTrayIcon.MessageIcon = QSystemTrayIcon.MessageIcon.Information) -> None:
        if not self.config_mgr.data.get("toast_notifications", True):
            return
        if hasattr(self, "tray") and self.tray.isSystemTrayAvailable():
            self.tray.showMessage(title, message, icon_type, 4500)

    def _process_journal_events(self, st: GameState) -> None:
        events = self.watcher.pop_events()
        if not events:
            return
        sounds_on = bool(self.config_mgr.data.get("sounds", {}).get("enabled", False))
        wh = self.config_mgr.data.get("carrier_webhook", {})
        wh_on = bool(wh.get("enabled", False))
        wh_url = str(wh.get("url", "")).strip()
        owner_override = str(wh.get("owner_override", "")).strip()

        for ev in events:
            kind = str(ev.get("kind", ""))
            if kind == "sound":
                trig = str(ev.get("trigger", "")).strip()
                if trig and not self.config_mgr.is_trigger_enabled(trig):
                    continue
                skey = str(ev.get("key", ""))
                toast_map = {
                    "crit_attacked": ("Critical Alert", "Your ship is under attack!", QSystemTrayIcon.MessageIcon.Critical),
                    "crit_shield_down": ("Critical Alert", "Shields are offline!", QSystemTrayIcon.MessageIcon.Critical),
                    "crit_hull_damage": ("Critical Alert", "Hull integrity taking damage!", QSystemTrayIcon.MessageIcon.Critical),
                    "crit_died": ("Critical Alert", "Ship destroyed.", QSystemTrayIcon.MessageIcon.Critical),
                    "crit_no_rebuy": ("Critical Alert", "Insufficient credits for rebuy!", QSystemTrayIcon.MessageIcon.Critical),
                    "crit_onfoot_danger": ("Critical Alert", "Suit emergency: low O₂, health, or extreme temp!", QSystemTrayIcon.MessageIcon.Critical),
                    "warn_non_scoopable": ("Warning", "Next star is non-scoopable and fuel is below 50%.", QSystemTrayIcon.MessageIcon.Warning),
                    "warn_low_fuel": ("Warning", "Fuel level is below 25%.", QSystemTrayIcon.MessageIcon.Warning),
                    "warn_heat": ("Warning", "Ship overheating!", QSystemTrayIcon.MessageIcon.Warning),
                    "warn_interdicted": ("Warning", "Interdiction detected!", QSystemTrayIcon.MessageIcon.Warning),
                    "warn_cargo_full": ("Warning", "Cargo hold is full.", QSystemTrayIcon.MessageIcon.Warning),
                    "notif_high_value_body": ("Discovery", "High-value planet scanned (ELW / WW / AW)!", QSystemTrayIcon.MessageIcon.Information),
                    "notif_motherlode": ("Mining", "Motherlode asteroid detected!", QSystemTrayIcon.MessageIcon.Information),
                }
                if trig in toast_map:
                    tt, tm, ti = toast_map[trig]
                    self._show_toast(tt, tm, ti)
                if sounds_on:
                    spec = self.config_mgr.get_sound_event(skey)
                    if spec:
                        vol = self.config_mgr.get_sound_volume(skey)
                        self.sound_mgr.play(spec, event_key=skey, volume=vol)
            elif kind == "carrier_jump_request":
                self._show_toast("Fleet Carrier", f"Jump scheduled to {ev.get('dest_system', 'destination')}.", QSystemTrayIcon.MessageIcon.Information)
                if not (wh_on and wh_url):
                    continue
                owner = owner_override or str(ev.get("owner", "") or st.commander)
                embed = build_preparing_embed(
                    carrier_name=str(ev.get("name", "") or st.carrier_name),
                    carrier_callsign=str(ev.get("callsign", "") or st.carrier_callsign),
                    depart_system=str(ev.get("depart_system", "") or st.system),
                    dest_system=str(ev.get("dest_system", "")),
                    departure_iso=str(ev.get("departure_iso", "")),
                    owner=owner,
                    color=str(wh.get("preparing_color", "#E59A24")),
                    custom_description=str(wh.get("preparing_description", "")),
                )
                send_carrier_webhook_async(
                    wh_url,
                    embed,
                    custom_image=str(wh.get("banner_image", "") or wh.get("preparing_image", "")),
                    default_image_name="carrier_default.jpg",
                    on_done=lambda ok, msg, u=wh_url, e=embed, ci=str(wh.get("banner_image", "")): (
                        self.log_signal.emit(f"Carrier preparing webhook: {'sent' if ok else 'queued for retry'} ({msg})"),
                        None if ok else self._wh_retry_queue.enqueue(u, e, ci, "carrier_default.jpg"),
                    ),
                )
            elif kind == "carrier_jump_arrived":
                self._show_toast("Fleet Carrier", f"Arrived in {ev.get('system', 'new system')}.", QSystemTrayIcon.MessageIcon.Information)
                if not (wh_on and wh_url):
                    continue
                owner = owner_override or str(ev.get("owner", "") or st.commander)
                fuel = ev.get("fuel_level")
                fuel_i = int(fuel) if isinstance(fuel, int) else None
                embed = build_arrived_embed(
                    carrier_name=str(ev.get("name", "") or st.carrier_name),
                    carrier_callsign=str(ev.get("callsign", "") or st.carrier_callsign),
                    system=str(ev.get("system", "") or st.system),
                    body=str(ev.get("body", "")),
                    fuel_level=fuel_i,
                    owner=owner,
                    color=str(wh.get("arrived_color", "#43B581")),
                    docking_access=str(ev.get("docking_access", "") or st.carrier_docking_access),
                    allow_notorious=ev.get("allow_notorious", st.carrier_allow_notorious),
                    custom_description=str(wh.get("arrived_description", "")),
                )
                send_carrier_webhook_async(
                    wh_url,
                    embed,
                    custom_image=str(wh.get("banner_image", "") or wh.get("arrived_image", "")),
                    default_image_name="carrier_default.jpg",
                    on_done=lambda ok, msg, u=wh_url, e=embed, ci=str(wh.get("banner_image", "")): (
                        self.log_signal.emit(f"Carrier arrival webhook: {'sent' if ok else 'queued for retry'} ({msg})"),
                        None if ok else self._wh_retry_queue.enqueue(u, e, ci, "carrier_default.jpg"),
                    ),
                )
            elif kind == "carrier_jump_cancelled" and wh_on and wh_url:
                owner = owner_override or str(ev.get("owner", "") or st.commander)
                embed = build_cancelled_embed(
                    carrier_name=str(ev.get("name", "") or st.carrier_name),
                    carrier_callsign=str(ev.get("callsign", "") or st.carrier_callsign),
                    system=str(ev.get("system", "") or st.system),
                    owner=owner,
                    color=str(wh.get("cancelled_color", "#E05252")),
                    custom_description=str(wh.get("cancelled_description", "")),
                )
                send_carrier_webhook_async(
                    wh_url,
                    embed,
                    on_done=lambda ok, msg, u=wh_url, e=embed: (
                        self.log_signal.emit(f"Carrier cancelled webhook: {'sent' if ok else 'queued for retry'} ({msg})"),
                        None if ok else self._wh_retry_queue.enqueue(u, e, "", ""),
                    ),
                )

    # Page 4: Alert Triggers (3-tier checklists)
    def _build_triggers_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(2, 2, 4, 12)
        lay.setSpacing(12)

        toast_card = QFrame()
        toast_card.setObjectName("card")
        tl = QVBoxLayout(toast_card)
        tl.setContentsMargins(16, 12, 16, 12)
        tl.setSpacing(4)
        self.toast_enabled_cb = QCheckBox("Show Windows desktop toast notifications")
        self.toast_enabled_cb.setChecked(bool(self.config_mgr.data.get("toast_notifications", True)))
        tl.addWidget(self.toast_enabled_cb)
        tnote = QLabel("Pop-up alerts in the bottom-right corner for critical warnings, non-scoopable stars, high-value scans, motherlodes, and Fleet Carrier jumps—even when sounds are muted.")
        tnote.setObjectName("muted")
        tnote.setWordWrap(True)
        tl.addWidget(tnote)
        lay.addWidget(toast_card)

        self._trigger_cbs: dict[str, QCheckBox] = {}
        accent_map = {
            "critical": "#E06C6C",
            "warning": "#EFC476",
            "notification": "#7AC79C",
        }
        for tier_key, tier_title, items in TRIGGER_GROUPS:
            card = QFrame()
            card.setObjectName("card")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(16, 14, 16, 14)
            cl.setSpacing(8)
            hdr = QLabel(tier_title)
            hdr.setStyleSheet(
                f"color: {accent_map.get(tier_key, '#EAEAEF')}; font-size: 14px; font-weight: 700;"
            )
            cl.addWidget(hdr)
            for tkey, tlabel, _def in items:
                cb = QCheckBox(tlabel)
                cb.setChecked(self.config_mgr.is_trigger_enabled(tkey))
                self._trigger_cbs[tkey] = cb
                cl.addWidget(cb)
            lay.addWidget(card)

        br = QHBoxLayout()
        self._trig_save_status = QLabel("")
        self._trig_save_status.setStyleSheet("color: #6CC98E; font-size: 13px; font-weight: 600;")
        br.addWidget(self._trig_save_status)
        br.addStretch(1)
        self._save_trig_btn = QPushButton("Save alert triggers")
        self._save_trig_btn.setObjectName("accentBtn")
        self._save_trig_btn.clicked.connect(self._save_trigger_settings)
        br.addWidget(self._save_trig_btn)
        lay.addLayout(br)
        lay.addStretch(1)
        scroll.setWidget(body)
        return scroll

    def _refresh_triggers_page(self) -> None:
        if hasattr(self, "toast_enabled_cb"):
            self.toast_enabled_cb.setChecked(bool(self.config_mgr.data.get("toast_notifications", True)))
        for tkey, cb in self._trigger_cbs.items():
            cb.setChecked(self.config_mgr.is_trigger_enabled(tkey))

    def _save_trigger_settings(self) -> None:
        if hasattr(self, "toast_enabled_cb"):
            self.config_mgr.data["toast_notifications"] = self.toast_enabled_cb.isChecked()
        for tkey, cb in self._trigger_cbs.items():
            self.config_mgr.set_trigger_enabled(tkey, cb.isChecked())
        self.config_mgr.save()
        stamp = datetime.now().strftime("%H:%M:%S")
        self._append_log_ui("Saved alert trigger settings.")
        self._trig_save_status.setText(f"✓ Saved to config.json at {stamp}")
        QTimer.singleShot(4000, lambda: self._trig_save_status.setText(""))
        self._save_trig_btn.setText("Saved ✓")
        QTimer.singleShot(1800, lambda: self._save_trig_btn.setText("Save alert triggers"))

    # Page 5: Fleet Carrier Webhook
    def _build_webhook_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(2, 2, 4, 12)
        lay.setSpacing(12)

        wh = self.config_mgr.data.get("carrier_webhook", {})

        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(10)

        self.wh_enabled_cb = QCheckBox("Enable Fleet Carrier jump webhook notifications")
        self.wh_enabled_cb.setChecked(bool(wh.get("enabled", False)))
        cl.addWidget(self.wh_enabled_cb)

        note = QLabel(
            "Automatically posts formal flight deck embeds to your Discord channel when your "
            "Fleet Carrier schedules a jump, arrives in a new system, or cancels a jump. "
            "Leave image fields blank to use the bundled default Fleet Carrier banners."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        cl.addWidget(note)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(9)

        grid.addWidget(QLabel("Discord Webhook URL"), 0, 0)
        self.wh_url_edit = QLineEdit(str(wh.get("url", "")))
        self.wh_url_edit.setPlaceholderText("https://discord.com/api/webhooks/...")
        grid.addWidget(self.wh_url_edit, 0, 1, 1, 2)

        grid.addWidget(QLabel("Owner CMDR (optional)"), 1, 0)
        self.wh_owner_edit = QLineEdit(str(wh.get("owner_override", "")))
        self.wh_owner_edit.setPlaceholderText("Auto-detected from Journal Commander name")
        grid.addWidget(self.wh_owner_edit, 1, 1, 1, 2)

        grid.addWidget(QLabel("Carrier banner"), 2, 0)
        self.wh_banner_img_edit = QLineEdit(
            str(wh.get("banner_image", "") or wh.get("preparing_image", "") or wh.get("arrived_image", ""))
        )
        self.wh_banner_img_edit.setPlaceholderText("Default: assets/carrier_default.jpg (or paste https:// URL)")
        grid.addWidget(self.wh_banner_img_edit, 2, 1)
        bp = QPushButton("Browse…")
        bp.clicked.connect(lambda: self._browse_webhook_image(self.wh_banner_img_edit))
        grid.addWidget(bp, 2, 2)

        grid.setColumnStretch(1, 1)
        cl.addLayout(grid)

        col_title = QLabel("Embed accent colors (left bar)")
        col_title.setObjectName("cardTitle")
        cl.addWidget(col_title)

        col_row = QHBoxLayout()
        col_row.setSpacing(12)

        def make_color_picker(label: str, default_hex: str) -> tuple[QLineEdit, QPushButton]:
            box = QHBoxLayout()
            box.setSpacing(6)
            lbl = QLabel(label)
            lbl.setStyleSheet("color: #D2D2DC;")
            box.addWidget(lbl)
            swatch = QPushButton("")
            swatch.setFixedSize(26, 26)
            swatch.setCursor(Qt.CursorShape.PointingHandCursor)
            swatch.setStyleSheet(f"background-color: {default_hex}; border: 1px solid #3A3A42; border-radius: 6px;")
            edit = QLineEdit(default_hex)
            edit.setFixedWidth(86)
            edit.setMaxLength(7)

            def sync_swatch() -> None:
                h = edit.text().strip()
                if len(h) == 7 and h.startswith("#"):
                    swatch.setStyleSheet(f"background-color: {h}; border: 1px solid #3A3A42; border-radius: 6px;")

            def pick() -> None:
                chosen = QColorDialog.getColor(QColor(edit.text().strip() or default_hex), self, f"Choose {label} color")
                if chosen.isValid():
                    edit.setText(chosen.name().upper())
                    sync_swatch()

            edit.textChanged.connect(lambda _t: sync_swatch())
            swatch.clicked.connect(pick)
            box.addWidget(swatch)
            box.addWidget(edit)
            col_row.addLayout(box)
            return edit, swatch

        self.wh_prep_color_edit, _ = make_color_picker("Preparing", str(wh.get("preparing_color", "#E59A24")))
        self.wh_arr_color_edit, _ = make_color_picker("Arrived", str(wh.get("arrived_color", "#43B581")))
        self.wh_can_color_edit, _ = make_color_picker("Cancelled", str(wh.get("cancelled_color", "#E05252")))
        col_row.addStretch(1)
        cl.addLayout(col_row)

        desc_title = QLabel("Custom embed descriptions (optional)")
        desc_title.setObjectName("cardTitle")
        cl.addWidget(desc_title)
        desc_note = QLabel("Leave blank for concise defaults. Placeholders: {name}, {code}, {system}, {depart}, {dest}, {body}, {owner}")
        desc_note.setObjectName("muted")
        desc_note.setWordWrap(True)
        cl.addWidget(desc_note)

        self.wh_prep_desc_edit = QLineEdit(str(wh.get("preparing_description", "")))
        self.wh_prep_desc_edit.setPlaceholderText("Preparing: **{name} ({code})** is preparing to jump...")
        cl.addWidget(self.wh_prep_desc_edit)

        self.wh_arr_desc_edit = QLineEdit(str(wh.get("arrived_description", "")))
        self.wh_arr_desc_edit.setPlaceholderText("Arrived: **{name} ({code})** has arrived in `{system}`.")
        cl.addWidget(self.wh_arr_desc_edit)

        self.wh_can_desc_edit = QLineEdit(str(wh.get("cancelled_description", "")))
        self.wh_can_desc_edit.setPlaceholderText("Cancelled: Jump cancelled for **{name} ({code})**.")
        cl.addWidget(self.wh_can_desc_edit)

        br = QHBoxLayout()
        self._wh_status_lbl = QLabel("")
        self._wh_status_lbl.setStyleSheet("color: #6CC98E; font-size: 13px; font-weight: 500;")
        br.addWidget(self._wh_status_lbl)
        br.addStretch(1)

        t_prep = QPushButton("Test Preparing")
        t_prep.clicked.connect(self._test_wh_preparing)
        br.addWidget(t_prep)

        t_arr = QPushButton("Test Arrived")
        t_arr.clicked.connect(self._test_wh_arrived)
        br.addWidget(t_arr)

        t_can = QPushButton("Test Cancelled")
        t_can.clicked.connect(self._test_wh_cancelled)
        br.addWidget(t_can)

        self._save_wh_btn = QPushButton("Save webhook settings")
        self._save_wh_btn.setObjectName("accentBtn")
        self._save_wh_btn.clicked.connect(self._save_webhook_settings)
        br.addWidget(self._save_wh_btn)
        cl.addLayout(br)

        lay.addWidget(card)
        lay.addStretch(1)
        scroll.setWidget(body)
        return scroll

    def _browse_webhook_image(self, target_edit: QLineEdit) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose Fleet Carrier banner image",
            "",
            "Images (*.png *.jpg *.jpeg *.webp);;All Files (*.*)",
        )
        if path:
            target_edit.setText(path)

    def _save_webhook_settings(self) -> None:
        self.config_mgr.data["carrier_webhook"] = {
            "enabled": self.wh_enabled_cb.isChecked(),
            "url": self.wh_url_edit.text().strip(),
            "owner_override": self.wh_owner_edit.text().strip(),
            "banner_image": self.wh_banner_img_edit.text().strip(),
            "preparing_color": self.wh_prep_color_edit.text().strip() or "#E59A24",
            "arrived_color": self.wh_arr_color_edit.text().strip() or "#43B581",
            "cancelled_color": self.wh_can_color_edit.text().strip() or "#E05252",
            "preparing_description": self.wh_prep_desc_edit.text().strip(),
            "arrived_description": self.wh_arr_desc_edit.text().strip(),
            "cancelled_description": self.wh_can_desc_edit.text().strip(),
        }
        self.config_mgr.save()
        stamp = datetime.now().strftime("%H:%M:%S")
        paused = not self.wh_enabled_cb.isChecked()
        if hasattr(self, "_tray_pause_wh_act"):
            self._tray_pause_wh_act.setChecked(paused)
        if hasattr(self, "sb_pause_wh_cb"):
            self.sb_pause_wh_cb.blockSignals(True)
            self.sb_pause_wh_cb.setChecked(paused)
            self.sb_pause_wh_cb.blockSignals(False)
        self._append_log_ui("Saved Fleet Carrier webhook settings.")
        self._wh_status_lbl.setStyleSheet("color: #6CC98E; font-size: 13px; font-weight: 500;")
        self._wh_status_lbl.setText(f"✓ Saved to config.json at {stamp}")
        QTimer.singleShot(4000, lambda: self._wh_status_lbl.setText(""))
        self._save_wh_btn.setText("Saved ✓")
        QTimer.singleShot(1800, lambda: self._save_wh_btn.setText("Save webhook settings"))

    def _test_wh_preparing(self) -> None:
        url = self.wh_url_edit.text().strip()
        if not url.startswith(("http://", "https://")):
            self._wh_status_lbl.setStyleSheet("color: #E06C6C; font-size: 13px; font-weight: 500;")
            self._wh_status_lbl.setText("Enter a valid Discord Webhook URL first.")
            return
        with self._state_lock:
            st = self.live_state
        owner = self.wh_owner_edit.text().strip() or st.commander or "Test Commander"
        dep_iso = datetime.fromtimestamp(time.time() + 900).astimezone().isoformat()
        embed = build_preparing_embed(
            carrier_name=st.carrier_name or "Aegis Vanguard",
            carrier_callsign=st.carrier_callsign or "Q1B-42Z",
            depart_system=st.system or "Shinrarta Dezhra",
            dest_system="Colonia",
            departure_iso=dep_iso,
            owner=owner,
            color=self.wh_prep_color_edit.text().strip(),
            custom_description=self.wh_prep_desc_edit.text().strip(),
        )
        self._wh_status_lbl.setStyleSheet("color: #EFC476; font-size: 13px; font-weight: 500;")
        self._wh_status_lbl.setText("Sending test preparing embed…")
        send_carrier_webhook_async(
            url,
            embed,
            custom_image=self.wh_banner_img_edit.text().strip(),
            default_image_name="carrier_default.jpg",
            on_done=lambda ok, msg: self.log_signal.emit(
                f"Test Preparing webhook: {'sent' if ok else 'failed'} ({msg})"
            ),
        )

    def _test_wh_arrived(self) -> None:
        url = self.wh_url_edit.text().strip()
        if not url.startswith(("http://", "https://")):
            self._wh_status_lbl.setStyleSheet("color: #E06C6C; font-size: 13px; font-weight: 500;")
            self._wh_status_lbl.setText("Enter a valid Discord Webhook URL first.")
            return
        with self._state_lock:
            st = self.live_state
        owner = self.wh_owner_edit.text().strip() or st.commander or "Test Commander"
        embed = build_arrived_embed(
            carrier_name=st.carrier_name or "Aegis Vanguard",
            carrier_callsign=st.carrier_callsign or "Q1B-42Z",
            system=st.system or "Colonia",
            body="Colonia 4",
            fuel_level=st.carrier_fuel if st.carrier_fuel >= 0 else 842,
            owner=owner,
            color=self.wh_arr_color_edit.text().strip(),
            docking_access=st.carrier_docking_access or "all",
            allow_notorious=st.carrier_allow_notorious,
            custom_description=self.wh_arr_desc_edit.text().strip(),
        )
        self._wh_status_lbl.setStyleSheet("color: #6CC98E; font-size: 13px; font-weight: 500;")
        self._wh_status_lbl.setText("Sending test arrival embed…")
        send_carrier_webhook_async(
            url,
            embed,
            custom_image=self.wh_banner_img_edit.text().strip(),
            default_image_name="carrier_default.jpg",
            on_done=lambda ok, msg: self.log_signal.emit(
                f"Test Arrived webhook: {'sent' if ok else 'failed'} ({msg})"
            ),
        )

    def _test_wh_cancelled(self) -> None:
        url = self.wh_url_edit.text().strip()
        if not url.startswith(("http://", "https://")):
            self._wh_status_lbl.setStyleSheet("color: #E06C6C; font-size: 13px; font-weight: 500;")
            self._wh_status_lbl.setText("Enter a valid Discord Webhook URL first.")
            return
        with self._state_lock:
            st = self.live_state
        owner = self.wh_owner_edit.text().strip() or st.commander or "Test Commander"
        embed = build_cancelled_embed(
            carrier_name=st.carrier_name or "Aegis Vanguard",
            carrier_callsign=st.carrier_callsign or "Q1B-42Z",
            system=st.system or "Shinrarta Dezhra",
            owner=owner,
            color=self.wh_can_color_edit.text().strip(),
            custom_description=self.wh_can_desc_edit.text().strip(),
        )
        self._wh_status_lbl.setStyleSheet("color: #E06C6C; font-size: 13px; font-weight: 500;")
        self._wh_status_lbl.setText("Sending test cancelled embed…")
        send_carrier_webhook_async(
            url,
            embed,
            on_done=lambda ok, msg: self.log_signal.emit(
                f"Test Cancelled webhook: {'sent' if ok else 'failed'} ({msg})"
            ),
        )

    # Page 6: Settings
    def _build_settings_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(2, 2, 4, 12)
        lay.setSpacing(12)

        dc = QFrame()
        dc.setObjectName("card")
        dcl = QVBoxLayout(dc)
        dcl.setContentsMargins(16, 14, 16, 14)
        dcl.setSpacing(10)
        t1 = QLabel("Discord application")
        t1.setObjectName("cardTitle")
        dcl.addWidget(t1)

        cr = QHBoxLayout()
        clbl = QLabel("Client ID")
        clbl.setFixedWidth(120)
        cr.addWidget(clbl)
        self.client_id_edit = QLineEdit(self.config_mgr.data.get("client_id", ""))
        self.client_id_edit.setPlaceholderText("Paste Discord Application Client ID")
        cr.addWidget(self.client_id_edit, 1)
        cb = QPushButton("Save && Connect")
        cb.setObjectName("accentBtn")
        cb.clicked.connect(self._save_and_reconnect)
        cr.addWidget(cb)
        dcl.addLayout(cr)

        ir = QHBoxLayout()
        il = QLabel("Update interval")
        il.setFixedWidth(120)
        ir.addWidget(il)
        cur_iv = max(15, int(self.config_mgr.data.get("update_interval", 15)))
        self.interval_slider = QSlider(Qt.Orientation.Horizontal)
        self.interval_slider.setRange(15, 120)
        self.interval_slider.setValue(cur_iv)
        self.interval_slider.setMaximumWidth(280)
        self.interval_slider.valueChanged.connect(self._on_interval_change)
        ir.addWidget(self.interval_slider)
        self.interval_val_lbl = QLabel(f"{cur_iv}s")
        self.interval_val_lbl.setFixedWidth(44)
        ir.addWidget(self.interval_val_lbl)
        inote = QLabel("Activity changes send instant updates (~5s cooldown).")
        inote.setObjectName("muted")
        ir.addWidget(inote)
        ir.addStretch(1)
        dcl.addLayout(ir)

        self.elapsed_cb = QCheckBox("Show elapsed play timer on Discord")
        self.elapsed_cb.setChecked(bool(self.config_mgr.data.get("show_elapsed", True)))
        self.elapsed_cb.stateChanged.connect(self._save_general_settings)
        dcl.addWidget(self.elapsed_cb)
        self.hide_btns_menu_cb = QCheckBox("Hide Discord profile buttons while in Main Menu")
        self.hide_btns_menu_cb.setChecked(bool(self.config_mgr.data.get("hide_buttons_in_menu", False)))
        self.hide_btns_menu_cb.stateChanged.connect(self._save_general_settings)
        dcl.addWidget(self.hide_btns_menu_cb)

        bt = QLabel("Optional Discord buttons (max 2, requires https:// URL)")
        bt.setObjectName("muted")
        dcl.addWidget(bt)
        self.btn_widgets: list[tuple[QCheckBox, QLineEdit, QLineEdit]] = []
        bcfg = self.config_mgr.data.get("buttons", [])
        for i in range(2):
            cfg = bcfg[i] if i < len(bcfg) else {"enabled": False, "label": "", "url": ""}
            br = QHBoxLayout()
            en = QCheckBox(f"Button {i + 1}")
            en.setChecked(bool(cfg.get("enabled", False)))
            en.setFixedWidth(84)
            en.stateChanged.connect(self._save_buttons)
            le = QLineEdit(str(cfg.get("label", "")))
            le.setPlaceholderText("Label")
            le.setMaximumWidth(170)
            ue = QLineEdit(str(cfg.get("url", "")))
            ue.setPlaceholderText("https://inara.cz/...")
            sb = QPushButton("Save")
            sb.clicked.connect(self._save_buttons)
            br.addWidget(en)
            br.addWidget(le)
            br.addWidget(ue, 1)
            br.addWidget(sb)
            dcl.addLayout(br)
            self.btn_widgets.append((en, le, ue))
        lay.addWidget(dc)

        mid_row = QHBoxLayout()
        mid_row.setSpacing(12)

        jp = QFrame()
        jp.setObjectName("card")
        jpl = QVBoxLayout(jp)
        jpl.setContentsMargins(16, 14, 16, 14)
        jpl.setSpacing(8)
        t2 = QLabel("Journal folder")
        t2.setObjectName("cardTitle")
        jpl.addWidget(t2)
        jr = QHBoxLayout()
        self.journal_edit = QLineEdit(self.config_mgr.data.get("journal_dir", ""))
        jr.addWidget(self.journal_edit, 1)
        brw = QPushButton("Browse…")
        brw.clicked.connect(self._browse_journal_dir)
        jr.addWidget(brw)
        apl = QPushButton("Apply")
        apl.clicked.connect(self._apply_journal_dir)
        jr.addWidget(apl)
        jpl.addLayout(jr)
        self.journal_status_lbl = QLabel("")
        self.journal_status_lbl.setObjectName("muted")
        self.journal_status_lbl.setWordWrap(True)
        jpl.addWidget(self.journal_status_lbl)
        jpl.addStretch(1)
        self._refresh_journal_status()
        mid_row.addWidget(jp, 6)

        tr = QFrame()
        tr.setObjectName("card")
        trl = QVBoxLayout(tr)
        trl.setContentsMargins(16, 14, 16, 14)
        trl.setSpacing(8)
        t3 = QLabel("Window & startup")
        t3.setObjectName("cardTitle")
        trl.addWidget(t3)
        self.close_tray_cb = QCheckBox("Closing window hides to system tray")
        self.close_tray_cb.setChecked(bool(self.config_mgr.data.get("close_to_tray", True)))
        self.close_tray_cb.stateChanged.connect(self._save_general_settings)
        trl.addWidget(self.close_tray_cb)
        self.start_min_cb = QCheckBox("Start minimized to system tray")
        self.start_min_cb.setChecked(bool(self.config_mgr.data.get("start_minimized", False)))
        self.start_min_cb.stateChanged.connect(self._save_general_settings)
        trl.addWidget(self.start_min_cb)
        self.auto_start_cb = QCheckBox("Auto-start Discord RPC on launch")
        self.auto_start_cb.setChecked(bool(self.config_mgr.data.get("auto_start_rpc", False)))
        self.auto_start_cb.stateChanged.connect(self._save_general_settings)
        trl.addWidget(self.auto_start_cb)
        self.only_game_cb = QCheckBox("Only connect RPC while Elite Dangerous is running")
        self.only_game_cb.setChecked(bool(self.config_mgr.data.get("only_when_game_running", False)))
        self.only_game_cb.stateChanged.connect(self._save_general_settings)
        trl.addWidget(self.only_game_cb)
        self.startup_win_cb = QCheckBox("Start with Windows")
        self.startup_win_cb.setChecked(bool(self.config_mgr.data.get("start_with_windows", False)))
        self.startup_win_cb.stateChanged.connect(self._on_toggle_windows_startup)
        trl.addWidget(self.startup_win_cb)
        mid_row.addWidget(tr, 4)
        lay.addLayout(mid_row)

        lg = QFrame()
        lg.setObjectName("card")
        lgl = QVBoxLayout(lg)
        lgl.setContentsMargins(16, 14, 16, 14)
        lgl.setSpacing(8)
        lh = QHBoxLayout()
        t4 = QLabel("Activity log")
        t4.setObjectName("cardTitle")
        lh.addWidget(t4)
        lh.addStretch(1)
        exp_b = QPushButton("Export config…")
        exp_b.clicked.connect(self._export_config)
        lh.addWidget(exp_b)
        imp_b = QPushButton("Import config…")
        imp_b.clicked.connect(self._import_config)
        lh.addWidget(imp_b)
        oc = QPushButton("Open config.json")
        oc.clicked.connect(self._open_config_file)
        lh.addWidget(oc)
        rs = QPushButton("Reset defaults")
        rs.clicked.connect(self._reset_defaults)
        lh.addWidget(rs)
        lgl.addLayout(lh)

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumBlockCount(100)
        self.log_box.setMinimumHeight(140)
        self.log_box.setStyleSheet("font-family: 'Cascadia Mono', 'Consolas', monospace; font-size: 12px;")
        lgl.addWidget(self.log_box)
        hc = QFrame()
        hc.setObjectName("card")
        hcl = QHBoxLayout(hc)
        hcl.setContentsMargins(16, 12, 16, 12)
        hcl.setSpacing(14)
        h_title = QLabel("Health check")
        h_title.setObjectName("cardTitle")
        hcl.addWidget(h_title)
        self._health_lbl = QLabel("Checking…")
        self._health_lbl.setStyleSheet("color: #A0A0AF; font-size: 13px; font-weight: 500;")
        self._health_lbl.setWordWrap(True)
        hcl.addWidget(self._health_lbl, 1)
        rechk_b = QPushButton("Re-check")
        rechk_b.clicked.connect(lambda: self._refresh_health_check(show_feedback=True))
        hcl.addWidget(rechk_b)
        lay.addWidget(hc)
        self._refresh_health_check()

        uc = QFrame()
        uc.setObjectName("card")
        ucl = QHBoxLayout(uc)
        ucl.setContentsMargins(16, 12, 16, 12)
        ucl.setSpacing(14)
        u_title = QLabel("Updates")
        u_title.setObjectName("cardTitle")
        ucl.addWidget(u_title)
        self._update_status_lbl = QLabel(f"Current version: v{APP_VERSION}")
        self._update_status_lbl.setStyleSheet("color: #A0A0AF; font-size: 13px; font-weight: 500;")
        ucl.addWidget(self._update_status_lbl, 1)
        self._update_dl_btn = QPushButton("Download Update")
        self._update_dl_btn.setObjectName("accentBtn")
        self._update_dl_btn.setVisible(False)
        self._update_dl_btn.clicked.connect(self._start_update_download)
        ucl.addWidget(self._update_dl_btn)
        uchk_b = QPushButton("Check for updates")
        uchk_b.clicked.connect(lambda: self._run_update_check(manual=True))
        ucl.addWidget(uchk_b)
        lay.addWidget(uc)

        lay.addWidget(lg)

        lay.addStretch(1)
        scroll.setWidget(body)
        return scroll

    # Native QSystemTrayIcon
    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(self._app_icon, self)
        self.tray.setToolTip("ED System Panel")
        menu = QMenu()
        a_open = QAction("Open Preview", self)
        a_open.triggered.connect(self._restore_window)
        a_tog = QAction("Start / Stop RPC", self)
        a_tog.triggered.connect(self._toggle_rpc)
        self._tray_mute_act = QAction("Mute Sounds", self)
        self._tray_mute_act.setCheckable(True)
        self._tray_mute_act.setChecked(not bool(self.config_mgr.data.get("sounds", {}).get("enabled", True)))
        self._tray_mute_act.triggered.connect(self._on_tray_mute_sounds)
        self._tray_pause_wh_act = QAction("Pause Carrier Webhook", self)
        self._tray_pause_wh_act.setCheckable(True)
        self._tray_pause_wh_act.setChecked(not bool(self.config_mgr.data.get("carrier_webhook", {}).get("enabled", True)))
        self._tray_pause_wh_act.triggered.connect(self._on_tray_pause_webhook)
        a_quit = QAction("Quit", self)
        a_quit.triggered.connect(self._quit_app)
        menu.addAction(a_open)
        menu.addAction(a_tog)
        menu.addSeparator()
        menu.addAction(self._tray_mute_act)
        menu.addAction(self._tray_pause_wh_act)
        menu.addSeparator()
        menu.addAction(a_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_toggle_windows_startup(self) -> None:
        enabled = self.startup_win_cb.isChecked()
        self.config_mgr.data["start_with_windows"] = enabled
        self.config_mgr.save()
        ok, msg = set_windows_startup(enabled)
        self._append_log_ui(f"Windows startup ({'on' if enabled else 'off'}): {msg}")

    def _on_quick_mute_sounds(self, checked: bool) -> None:
        self._on_tray_mute_sounds(checked, source="sidebar")

    def _on_quick_pause_webhook(self, checked: bool) -> None:
        self._on_tray_pause_webhook(checked, source="sidebar")

    def _on_tray_mute_sounds(self, checked: bool, source: str = "tray") -> None:
        enabled = not checked
        self.config_mgr.data.setdefault("sounds", {})["enabled"] = enabled
        self.config_mgr.save()
        if hasattr(self, "sounds_enabled_cb"):
            self.sounds_enabled_cb.blockSignals(True)
            self.sounds_enabled_cb.setChecked(enabled)
            self.sounds_enabled_cb.blockSignals(False)
        if hasattr(self, "sb_mute_cb"):
            self.sb_mute_cb.blockSignals(True)
            self.sb_mute_cb.setChecked(checked)
            self.sb_mute_cb.blockSignals(False)
        if hasattr(self, "_tray_mute_act"):
            self._tray_mute_act.setChecked(checked)
        self._append_log_ui(f"Sounds {'muted' if checked else 'unmuted'} via {source}.")

    def _on_tray_pause_webhook(self, checked: bool, source: str = "tray") -> None:
        enabled = not checked
        self.config_mgr.data.setdefault("carrier_webhook", {})["enabled"] = enabled
        self.config_mgr.save()
        if hasattr(self, "wh_enabled_cb"):
            self.wh_enabled_cb.blockSignals(True)
            self.wh_enabled_cb.setChecked(enabled)
            self.wh_enabled_cb.blockSignals(False)
        if hasattr(self, "sb_pause_wh_cb"):
            self.sb_pause_wh_cb.blockSignals(True)
            self.sb_pause_wh_cb.setChecked(checked)
            self.sb_pause_wh_cb.blockSignals(False)
        if hasattr(self, "_tray_pause_wh_act"):
            self._tray_pause_wh_act.setChecked(checked)
        self._append_log_ui(f"Carrier Webhook {'paused' if checked else 'resumed'} via {source}.")

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._restore_window()

    def _hide_to_tray(self) -> None:
        self.hide()
        self._append_log_ui("Minimized to system tray.")

    def _restore_window(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event) -> None:
        if self.config_mgr.data.get("close_to_tray", True) and self.tray.isVisible():
            event.ignore()
            self._hide_to_tray()
        else:
            self._cleanup()
            event.accept()

    def _quit_app(self) -> None:
        self._cleanup()
        QApplication.quit()

    def _cleanup(self) -> None:
        self._poll_running = False
        self._save_image_key()
        self.config_mgr.save()
        if self.rpc.is_running:
            self._user_stopped_rpc = True
            self.rpc.stop()
        self.tray.hide()

    # Editor Logic
    @staticmethod
    def _repolish(widget: QWidget) -> None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()

    def _current_lines(self) -> list[list[dict[str, str]]]:
        return self.config_mgr.get_slot_lines(self.selected_activity, self.selected_slot)

    def _select_activity(self, key: str) -> None:
        self._save_image_key()
        self.selected_activity = key
        self.active_line_idx = 0
        self._refresh_editor_ui()

    def _select_slot(self, slot: str) -> None:
        self._save_image_key()
        self.selected_slot = slot
        self.active_line_idx = 0
        self._refresh_editor_ui()

    def _apply_style(self, preset_key: str) -> None:
        self.config_mgr.apply_style_preset(preset_key)
        self.config_mgr.save()
        self.selected_activity = "every"
        self.active_line_idx = 0
        self._append_log_ui(f"Applied style preset: {STYLE_PRESETS[preset_key]['label']}")
        self._refresh_editor_ui()

    def _apply_privacy(self, mode: str) -> None:
        self.config_mgr.apply_privacy_preset(mode)
        self.config_mgr.save()
        self._append_log_ui(f"Privacy mode set: {PRIVACY_PRESETS[mode]['label']}")
        self._refresh_editor_ui()

    def _on_preview_mode_change(self, label: str) -> None:
        self.preview_mode = self._preview_label_to_key.get(label, "live")
        self._refresh_preview()

    def _advance_rotation(self) -> None:
        self.rotation_tick += 1
        self._refresh_preview()

    def _append_chip(self, chip: dict[str, str]) -> None:
        lines = list(self._current_lines())
        if not lines:
            lines = [[]]
            self.active_line_idx = 0
        idx = min(self.active_line_idx, len(lines) - 1)
        lines[idx] = list(lines[idx]) + [chip]
        self.config_mgr.set_slot_lines(self.selected_activity, self.selected_slot, lines)
        self.config_mgr.save()
        self._refresh_lines_builder()
        self._refresh_preview()

    def _prompt_add_text_chip(self) -> None:
        val, ok = QInputDialog.getText(
            self, "Add text chip", "Custom text or separator (e.g.  •  or  |  or  Docked):"
        )
        if ok and val != "":
            self._append_chip({"type": "text", "value": val})

    def _edit_text_chip(self, line_idx: int, chip_idx: int) -> None:
        lines = self._current_lines()
        if line_idx >= len(lines) or chip_idx >= len(lines[line_idx]):
            return
        cur = lines[line_idx][chip_idx]
        val, ok = QInputDialog.getText(
            self, "Edit text chip", "Edit text:", text=str(cur.get("value", ""))
        )
        if ok:
            cur["value"] = val
            self.config_mgr.set_slot_lines(self.selected_activity, self.selected_slot, lines)
            self.config_mgr.save()
            self._refresh_lines_builder()
            self._refresh_preview()

    def _move_chip(self, line_idx: int, chip_idx: int, direction: int) -> None:
        lines = self._current_lines()
        if line_idx >= len(lines):
            return
        row = lines[line_idx]
        new_idx = chip_idx + direction
        if 0 <= new_idx < len(row):
            row[chip_idx], row[new_idx] = row[new_idx], row[chip_idx]
            self.config_mgr.set_slot_lines(self.selected_activity, self.selected_slot, lines)
            self.config_mgr.save()
            self._refresh_lines_builder()
            self._refresh_preview()

    def _reorder_chip_dnd(self, src_line: int, src_idx: int, dst_line: int, dst_idx: int) -> None:
        lines = self._current_lines()
        if not (0 <= src_line < len(lines) and 0 <= dst_line < len(lines)):
            return
        if not (0 <= src_idx < len(lines[src_line])):
            return
        item = lines[src_line].pop(src_idx)
        if src_line == dst_line and dst_idx > src_idx:
            dst_idx -= 1
        dst_idx = max(0, min(dst_idx, len(lines[dst_line])))
        lines[dst_line].insert(dst_idx, item)
        self.active_line_idx = dst_line
        self.config_mgr.set_slot_lines(self.selected_activity, self.selected_slot, lines)
        self.config_mgr.save()
        self._refresh_lines_builder()
        self._refresh_preview()

    def _remove_chip(self, line_idx: int, chip_idx: int) -> None:
        lines = self._current_lines()
        if line_idx >= len(lines):
            return
        if 0 <= chip_idx < len(lines[line_idx]):
            lines[line_idx].pop(chip_idx)
            self.config_mgr.set_slot_lines(self.selected_activity, self.selected_slot, lines)
            self.config_mgr.save()
            self._refresh_lines_builder()
            self._refresh_preview()

    def _add_rotating_line(self) -> None:
        lines = list(self._current_lines())
        lines.append([])
        self.active_line_idx = len(lines) - 1
        self.config_mgr.set_slot_lines(self.selected_activity, self.selected_slot, lines)
        self.config_mgr.save()
        self._refresh_lines_builder()

    def _remove_line(self, line_idx: int) -> None:
        lines = list(self._current_lines())
        if 0 <= line_idx < len(lines):
            lines.pop(line_idx)
            self.active_line_idx = max(0, min(self.active_line_idx, len(lines) - 1))
            self.config_mgr.set_slot_lines(self.selected_activity, self.selected_slot, lines)
            self.config_mgr.save()
            self._refresh_lines_builder()
            self._refresh_preview()

    def _select_active_line(self, idx: int) -> None:
        self.active_line_idx = idx
        self._refresh_lines_builder()

    def _reset_current_override(self) -> None:
        self.config_mgr.clear_activity_slot(self.selected_activity, self.selected_slot)
        self.config_mgr.save()
        self._refresh_editor_ui()

    def _save_image_key(self) -> None:
        if self.selected_slot not in ("large_text", "small_text"):
            return
        which = "large_image" if self.selected_slot == "large_text" else "small_image"
        val = self.image_key_edit.text().strip()
        old = self.config_mgr.get_image_key(self.selected_activity, which)
        if val != old:
            self.config_mgr.set_image_key(self.selected_activity, which, val)
            self.config_mgr.save()
            self._append_log_ui(
                f"Saved {which} for '{ACTIVITY_LABELS[self.selected_activity]}': {val or '(empty)'}"
            )
            self._refresh_preview()

    # Refresh UI
    def _refresh_editor_ui(self) -> None:
        cur_style = self.config_mgr.data.get("style_preset", "default")
        for key, btn in self.style_buttons.items():
            btn.setProperty("active", "true" if key == cur_style else "false")
            self._repolish(btn)

        cur_priv = self.config_mgr.data.get("privacy", {}).get("mode", "everything")
        for key, btn in self.privacy_buttons.items():
            btn.setProperty("active", "true" if key == cur_priv else "false")
            self._repolish(btn)

        for key, btn in self.activity_buttons.items():
            has_ov = key != "every" and bool(
                self.config_mgr.data.get("lines", {}).get(key)
                or self.config_mgr.get_image_key(key, "large_image")
                or self.config_mgr.get_image_key(key, "small_image")
            )
            btn.setText(ACTIVITY_LABELS[key] + (" •" if has_ov else ""))
            btn.setProperty("active", "true" if key == self.selected_activity else "false")
            self._repolish(btn)

        for key, btn in self.slot_buttons.items():
            btn.setProperty("active", "true" if key == self.selected_slot else "false")
            self._repolish(btn)

        self.add_to_title.setText(f"Insert into {SLOT_LABELS[self.selected_slot]}")
        self.reset_override_btn.setEnabled(self.selected_activity != "every")
        self.reset_override_btn.setText("Base default" if self.selected_activity == "every" else "Clear override")

        if self.selected_slot in ("large_text", "small_text"):
            which = "large_image" if self.selected_slot == "large_text" else "small_image"
            self.image_key_lbl.setText("Big image key:" if which == "large_image" else "Small image key:")
            self.image_key_edit.setText(self.config_mgr.get_image_key(self.selected_activity, which))
            self.image_key_box.setVisible(True)
        else:
            self.image_key_box.setVisible(False)

        self._refresh_lines_builder()
        self._refresh_preview()
        self._refresh_summary_card()

    def _clear_layout(self, layout: QLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
            elif item.layout() is not None:
                self._clear_layout(item.layout())

    def _refresh_lines_builder(self) -> None:
        self._clear_layout(self.lines_container)
        lines = self._current_lines()

        if not lines:
            msg = (
                "Inheriting from 'Every activity'. Click any token below or '+ Text / separator' to override."
                if self.selected_activity != "every"
                else "Empty slot. Click any token below or '+ Text / separator' to add items."
            )
            box = QFrame()
            box.setObjectName("lineRow")
            el = QHBoxLayout(box)
            el.setContentsMargins(12, 12, 12, 12)
            lbl = QLabel(msg)
            lbl.setObjectName("muted")
            el.addWidget(lbl)
            self.lines_container.addWidget(box)
            return

        for l_idx, chips in enumerate(lines):
            is_active = l_idx == self.active_line_idx
            row_box = LineDropRow(l_idx, is_active, self._reorder_chip_dnd, self._select_active_line)
            rl = QHBoxLayout(row_box)
            rl.setContentsMargins(10, 8, 8, 8)
            rl.setSpacing(6)

            if len(lines) > 1:
                sel = QPushButton(f"L{l_idx + 1}")
                sel.setObjectName("pillBtn")
                sel.setProperty("active", "true" if is_active else "false")
                sel.setFixedWidth(40)
                sel.clicked.connect(lambda _=False, i=l_idx: self._select_active_line(i))
                rl.addWidget(sel)

            wrap = QWidget()
            flow = FlowLayout(wrap, margin=0, h_spacing=6, v_spacing=6)
            if not chips:
                ph = QLabel("(empty line — click tokens below)")
                ph.setObjectName("muted")
                flow.addWidget(ph)
            else:
                for c_idx, chip in enumerate(chips):
                    flow.addWidget(
                        DraggableChip(
                            l_idx,
                            c_idx,
                            chip,
                            len(chips),
                            on_move=self._move_chip,
                            on_remove=self._remove_chip,
                            on_edit_text=self._edit_text_chip,
                        )
                    )
            rl.addWidget(wrap, 1)

            dl = QPushButton("✕")
            dl.setFixedSize(26, 26)
            dl.setStyleSheet(
                "QPushButton { background: transparent; border: none; color: #84848F; }"
                "QPushButton:hover { color: #E58C8F; background: #2A1C1D; border-radius: 6px; }"
            )
            dl.clicked.connect(lambda _=False, i=l_idx: self._remove_line(i))
            rl.addWidget(dl)
            self.lines_container.addWidget(row_box)

    def _get_preview_state(self) -> GameState:
        if self.preview_mode == "live":
            with self._state_lock:
                return self.live_state
        return make_sample_state(self.preview_mode)

    def _load_preview_icon(self, key: str, size: int, radius: int) -> QIcon | None:
        if not key:
            return None
        assets_dir = self.config_mgr.path.parent / "assets"
        if not assets_dir.is_dir():
            return None
        img_path: Path | None = None
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            cand = assets_dir / f"{key}{ext}"
            if cand.exists() and cand.is_file():
                img_path = cand
                break
        if img_path is None:
            return None
        src = QPixmap(str(img_path))
        if src.isNull():
            return None
        scaled = src.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        # Center-crop to exact square
        cx = max(0, (scaled.width() - size) // 2)
        cy = max(0, (scaled.height() - size) // 2)
        cropped = scaled.copy(cx, cy, size, size)

        out = QPixmap(size, size)
        out.fill(Qt.GlobalColor.transparent)
        p = QPainter(out)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0, 0, size, size, radius, radius)
        p.setClipPath(path)
        p.drawPixmap(0, 0, cropped)
        p.end()
        return QIcon(out)

    def _refresh_preview(self) -> None:
        st = self._get_preview_state()
        payload = build_rpc_payload(self.config_mgr, st, self.rotation_tick)
        meta = payload.get("_preview", {})

        top_txt = payload.get("details", "(empty)")
        sec_txt = payload.get("state", "(empty)")
        if self._ui_cache.get("top") != (top_txt, self.selected_slot == "top"):
            self._ui_cache["top"] = (top_txt, self.selected_slot == "top")
            self.preview_top_btn.setText(top_txt)
            self.preview_top_btn.setProperty("active", "true" if self.selected_slot == "top" else "false")
            self._repolish(self.preview_top_btn)

        if self._ui_cache.get("sec") != (sec_txt, self.selected_slot == "second"):
            self._ui_cache["sec"] = (sec_txt, self.selected_slot == "second")
            self.preview_second_btn.setText(sec_txt)
            self.preview_second_btn.setProperty("active", "true" if self.selected_slot == "second" else "false")
            self._repolish(self.preview_second_btn)

        big_key = meta.get("large_image_raw", "")
        small_key = meta.get("small_image_raw", "")
        big_icon = self._load_preview_icon(big_key, 72, 10)
        if self._ui_cache.get("big") != (big_key, self.selected_slot == "large_text", big_icon is not None):
            self._ui_cache["big"] = (big_key, self.selected_slot == "large_text", big_icon is not None)
            if big_icon is not None:
                self.preview_big_img.setText("")
                self.preview_big_img.setIcon(big_icon)
                self.preview_big_img.setIconSize(QSize(72, 72))
            else:
                self.preview_big_img.setIcon(QIcon())
                if big_key:
                    parts = [p for p in big_key.replace("big_", "").split("_") if p]
                    disp = "\n".join(p[:10].upper() for p in parts[:2]) or big_key[:10].upper()
                else:
                    disp = "NO\nIMG"
                self.preview_big_img.setText(disp)
            self.preview_big_img.setProperty("hasKey", "true" if big_key else "false")
            self.preview_big_img.setProperty("active", "true" if self.selected_slot == "large_text" else "false")
            self._repolish(self.preview_big_img)

        small_icon = self._load_preview_icon(small_key, 22, 11)
        if self._ui_cache.get("small") != (small_key, self.selected_slot == "small_text", small_icon is not None):
            self._ui_cache["small"] = (small_key, self.selected_slot == "small_text", small_icon is not None)
            self.preview_small_img.setVisible(bool(small_key))
            if small_icon is not None:
                self.preview_small_img.setText("")
                self.preview_small_img.setIcon(small_icon)
                self.preview_small_img.setIconSize(QSize(22, 22))
            else:
                self.preview_small_img.setIcon(QIcon())
                if small_key:
                    short = small_key.replace("small_", "")
                    self.preview_small_img.setText(short[:1].upper())
            self._repolish(self.preview_small_img)

        lh_txt = f"Big hover: {meta.get('large_text_raw') or '—'}"
        sh_txt = f"Small hover: {meta.get('small_text_raw') or '—'}"
        if self._ui_cache.get("lh") != lh_txt:
            self._ui_cache["lh"] = lh_txt
            self.preview_large_hover.setText(lh_txt)
        if self._ui_cache.get("sh") != sh_txt:
            self._ui_cache["sh"] = sh_txt
            self.preview_small_hover.setText(sh_txt)

        el_txt = (
            f"{format_duration(time.time() - st.session_start)} elapsed"
            if (self.config_mgr.data.get("show_elapsed", True) and st.in_game)
            else "Timer hidden"
        )
        if self._ui_cache.get("elapsed") != el_txt:
            self._ui_cache["elapsed"] = el_txt
            self.preview_elapsed_lbl.setText(el_txt)

    # Settings Actions
    def _save_and_reconnect(self) -> None:
        self.config_mgr.data["client_id"] = self.client_id_edit.text().strip()
        self.config_mgr.save()
        if self.rpc.is_running:
            self.rpc.stop()
        self._start_rpc()
        self._refresh_summary_card()

    def _on_interval_change(self, val: int) -> None:
        iv = max(15, int(val))
        self.interval_val_lbl.setText(f"{iv}s")
        self.config_mgr.data["update_interval"] = iv
        self._save_timer.start()

    def _save_general_settings(self) -> None:
        self.config_mgr.data["show_elapsed"] = self.elapsed_cb.isChecked()
        if hasattr(self, "hide_btns_menu_cb"):
            self.config_mgr.data["hide_buttons_in_menu"] = self.hide_btns_menu_cb.isChecked()
        self.config_mgr.data["close_to_tray"] = self.close_tray_cb.isChecked()
        self.config_mgr.data["start_minimized"] = self.start_min_cb.isChecked()
        self.config_mgr.data["auto_start_rpc"] = self.auto_start_cb.isChecked()
        self.config_mgr.data["only_when_game_running"] = self.only_game_cb.isChecked()
        self.config_mgr.data["start_with_windows"] = self.startup_win_cb.isChecked()
        self.config_mgr.save()
        self._refresh_preview()

    def _save_buttons(self) -> None:
        self.config_mgr.data["buttons"] = [
            {"enabled": cb.isChecked(), "label": lbl.text().strip(), "url": url.text().strip()}
            for cb, lbl, url in self.btn_widgets
        ]
        self.config_mgr.save()
        self._append_log_ui("Saved optional Discord buttons.")

    def _browse_journal_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Select Elite Dangerous Journal Folder", self.journal_edit.text() or ""
        )
        if chosen:
            self.journal_edit.setText(chosen)
            self._apply_journal_dir()

    def _apply_journal_dir(self) -> None:
        path = self.journal_edit.text().strip()
        self.config_mgr.data["journal_dir"] = path
        self.config_mgr.save()
        self.watcher.set_journal_dir(path)
        self._refresh_journal_status()

    def _refresh_journal_status(self) -> None:
        if self.watcher.is_dir_valid():
            self.journal_status_lbl.setText("Folder found — reading Journal & Status.json")
            self.journal_status_lbl.setStyleSheet("color: #6CC98E; font-size: 12px;")
        else:
            self.journal_status_lbl.setText("Folder not found. Browse to Saved Games\\Frontier Developments\\Elite Dangerous.")
            self.journal_status_lbl.setStyleSheet("color: #EFC476; font-size: 12px;")

    def _export_config(self) -> None:
        dest, _ = QFileDialog.getSaveFileName(
            self,
            "Export config backup",
            "ed_system_panel_backup.json",
            "JSON Files (*.json);;All Files (*.*)",
        )
        if not dest:
            return
        try:
            self.config_mgr.save()
            shutil.copy2(self.config_mgr.path, dest)
            self._append_log_ui(f"Exported config backup to {dest}")
        except Exception as exc:
            QMessageBox.warning(self, "Export failed", str(exc))

    def _import_config(self) -> None:
        src, _ = QFileDialog.getOpenFileName(
            self,
            "Import config backup",
            "",
            "JSON Files (*.json);;All Files (*.*)",
        )
        if not src:
            return
        try:
            raw = json.loads(Path(src).read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("Invalid config JSON format.")
            self.config_mgr.save()
            shutil.copy2(src, self.config_mgr.path)
            self.config_mgr.data = self.config_mgr.load()
            self._refresh_editor_ui()
            self._refresh_images_page()
            self._refresh_sounds_page()
            self._refresh_triggers_page()
            self._refresh_preview()
            self._append_log_ui(f"Imported config from {src}")
            QMessageBox.information(self, "Import complete", "Config imported and applied. Restart the app if you changed Client ID or startup settings.")
        except Exception as exc:
            QMessageBox.warning(self, "Import failed", str(exc))

    def _run_update_check(self, manual: bool = False) -> None:
        if manual and hasattr(self, "_update_status_lbl"):
            self._update_status_lbl.setStyleSheet("color: #A0A0AF; font-size: 13px; font-weight: 500;")
            self._update_status_lbl.setText("Checking GitHub releases…")

        def worker() -> None:
            res = check_for_update(APP_VERSION)
            self.update_check_signal.emit(res, manual)

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_check_result(self, res: dict, manual: bool) -> None:
        ok = bool(res.get("ok"))
        avail = bool(res.get("update_available"))
        latest = str(res.get("latest_version", APP_VERSION))
        url = str(res.get("url", RELEASES_PAGE_URL))
        err = str(res.get("error", ""))
        self._latest_release_url = url
        self._latest_download_url = str(res.get("download_url", "") or "")
        self._latest_asset_name = str(res.get("asset_name", "") or "")
        self._latest_asset_kind = str(res.get("asset_kind", "") or "")
        self._latest_version_str = latest

        if ok and avail:
            self.update_banner_lbl.setText(f"New version available: v{latest}  (current: v{APP_VERSION})")
            self.update_banner.setVisible(True)
            if hasattr(self, "_update_status_lbl"):
                self._update_status_lbl.setStyleSheet("color: #EFC476; font-size: 13px; font-weight: 600;")
                self._update_status_lbl.setText(f"Update available: v{latest} (current: v{APP_VERSION})")
            if hasattr(self, "_update_dl_btn"):
                self._update_dl_btn.setVisible(True)
            self._append_log_ui(f"Update available: v{latest} -> {url}")
            if not manual and self.config_mgr.data.get("toast_notifications", True) and hasattr(self, "tray"):
                try:
                    self.tray.showMessage(
                        "ED System Panel update",
                        f"Version v{latest} is available on GitHub.",
                        QSystemTrayIcon.MessageIcon.Information,
                        5000,
                    )
                except Exception:
                    pass
        elif ok:
            if hasattr(self, "_update_status_lbl"):
                self._update_status_lbl.setStyleSheet("color: #6CC98E; font-size: 13px; font-weight: 600;")
                self._update_status_lbl.setText(f"✓ Up to date (v{APP_VERSION})")
            if hasattr(self, "_update_dl_btn"):
                self._update_dl_btn.setVisible(False)
            if manual:
                self._append_log_ui(f"Update check: up to date (v{APP_VERSION}).")
        elif manual:
            if hasattr(self, "_update_status_lbl"):
                self._update_status_lbl.setStyleSheet("color: #E06C6C; font-size: 13px; font-weight: 500;")
                self._update_status_lbl.setText(f"Could not check updates ({err or 'offline'})")
            self._append_log_ui(f"Update check failed: {err}")

    def _apply_pending_update(self) -> None:
        file_path = self._pending_update_path
        if not file_path or not Path(file_path).exists():
            self._pending_update_path = ""
            self._start_update_download()
            return
        kind = self._pending_update_kind
        if sys.platform != "win32":
            QMessageBox.information(
                self,
                "Update ready",
                f"Downloaded update to:\n{file_path}\n\nReplace your executable manually to complete the update.",
            )
            return
        if kind == "installer":
            try:
                self.update_banner_lbl.setText(f"Launching installer for v{self._latest_version_str}…")
                os.startfile(file_path)  # type: ignore[attr-defined]
                QTimer.singleShot(400, self._quit_app)
                return
            except Exception as exc:
                self._append_log_ui(f"Could not launch installer: {exc}")
                return
        if not getattr(sys, "frozen", False):
            QMessageBox.information(
                self,
                "Update downloaded (dev mode)",
                f"Running from Python source, so the executable won't be overwritten.\n\nDownloaded file:\n{file_path}",
            )
            return
        try:
            bat_path = write_update_applier_script(
                downloaded_exe=Path(file_path),
                target_exe=Path(sys.executable),
                pid=os.getpid(),
            )
            clean_env = os.environ.copy()
            for k in ("_MEIPASS2", "PYTHONHOME", "PYTHONPATH"):
                clean_env.pop(k, None)
            clean_env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
            subprocess.Popen(
                ["cmd.exe", "/c", str(bat_path)],
                env=clean_env,
                creationflags=flags,
                close_fds=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._append_log_ui(f"Restarting to apply v{self._latest_version_str}…")
            self.update_banner_lbl.setText(f"Restarting to apply v{self._latest_version_str}…")
            QTimer.singleShot(250, self._quit_app)
        except Exception as exc:
            self._append_log_ui(f"Failed to restart for update: {exc}")
            QMessageBox.warning(
                self,
                "Update restart failed",
                f"Could not start update helper:\n{exc}\n\nYou can manually replace ED_System_Panel.exe with:\n{file_path}",
            )

    def _start_update_download(self) -> None:
        if self._downloading_update:
            return
        if self._pending_update_path and Path(self._pending_update_path).exists():
            self._apply_pending_update()
            return
        if not self._latest_download_url:
            webbrowser.open(self._latest_release_url)
            return
        self._downloading_update = True
        if hasattr(self, "ub_dl_btn"):
            self.ub_dl_btn.setEnabled(False)
            self.ub_dl_btn.setText("Downloading…")
        if hasattr(self, "_update_dl_btn"):
            self._update_dl_btn.setEnabled(False)
            self._update_dl_btn.setText("Downloading…")
        self.update_banner_lbl.setText(f"Downloading v{self._latest_version_str}…")
        self.update_banner.setVisible(True)
        if hasattr(self, "_update_status_lbl"):
            self._update_status_lbl.setStyleSheet("color: #EFC476; font-size: 13px; font-weight: 600;")
            self._update_status_lbl.setText(f"Downloading v{self._latest_version_str}…")
        self._append_log_ui(f"Downloading update v{self._latest_version_str} from GitHub…")

        url = self._latest_download_url
        name = self._latest_asset_name

        def worker() -> None:
            try:
                path = download_update(
                    url,
                    name,
                    progress_cb=lambda done, total: self.update_download_progress_signal.emit(done, total),
                )
                self.update_download_done_signal.emit(str(path), "")
            except Exception as exc:
                self.update_download_done_signal.emit("", str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_download_progress(self, downloaded: int, total: int) -> None:
        if total > 0:
            pct = min(100, int(round(downloaded * 100 / total)))
            done_mb = downloaded / (1024 * 1024)
            total_mb = total / (1024 * 1024)
            msg = f"Downloading v{self._latest_version_str}… {pct}% ({done_mb:.1f} / {total_mb:.1f} MB)"
        else:
            done_mb = downloaded / (1024 * 1024)
            msg = f"Downloading v{self._latest_version_str}… ({done_mb:.1f} MB)"
        self.update_banner_lbl.setText(msg)
        if hasattr(self, "_update_status_lbl"):
            self._update_status_lbl.setText(msg)

    def _on_update_download_done(self, file_path: str, error: str) -> None:
        self._downloading_update = False
        if hasattr(self, "ub_dl_btn"):
            self.ub_dl_btn.setEnabled(True)
            self.ub_dl_btn.setText("Download")
        if hasattr(self, "_update_dl_btn"):
            self._update_dl_btn.setEnabled(True)
            self._update_dl_btn.setText("Download Update")

        if error or not file_path:
            msg = f"Download failed ({error or 'unknown error'}). Try again or check GitHub."
            self.update_banner_lbl.setText(msg)
            if hasattr(self, "_update_status_lbl"):
                self._update_status_lbl.setStyleSheet("color: #E06C6C; font-size: 13px; font-weight: 500;")
                self._update_status_lbl.setText(msg)
            self._append_log_ui(f"Update download failed: {error}")
            return

        self._pending_update_path = file_path
        self._pending_update_kind = self._latest_asset_kind or "exe"
        self._append_log_ui(f"Update v{self._latest_version_str} ready (restart to apply): {file_path}")
        msg = f"Update v{self._latest_version_str} downloaded — restart to apply"
        self.update_banner_lbl.setText(msg)
        self.update_banner.setVisible(True)
        if hasattr(self, "ub_dl_btn"):
            self.ub_dl_btn.setEnabled(True)
            self.ub_dl_btn.setText("Restart to Update")
        if hasattr(self, "_update_status_lbl"):
            self._update_status_lbl.setStyleSheet("color: #6CE0A0; font-size: 13px; font-weight: 600;")
            self._update_status_lbl.setText(msg)
        if hasattr(self, "_update_dl_btn"):
            self._update_dl_btn.setEnabled(True)
            self._update_dl_btn.setText("Restart to Update")
            self._update_dl_btn.setVisible(True)

    def _refresh_health_check(self, show_feedback: bool = False) -> None:
        jdir = self.watcher.journal_dir
        has_journal = jdir.is_dir() and any(jdir.glob("Journal.*.log"))
        has_status = (jdir / "Status.json").exists()
        has_route = (jdir / "NavRoute.json").exists()
        adir = self.config_mgr.path.parent / "assets"
        has_assets = adir.is_dir() and any(adir.iterdir())
        has_proc = self.watcher.is_game_process_running(force=show_feedback)

        def badge(ok: bool, name: str) -> str:
            return f"{'●' if ok else '○'} {name}"

        parts = [
            badge(has_journal, "Journal"),
            badge(has_status, "Status.json"),
            badge(has_route, "NavRoute.json"),
            badge(has_assets, "assets/"),
            badge(has_proc, "Game Running"),
        ]
        missing = []
        if not has_journal:
            missing.append("Journal")
        if not has_status:
            missing.append("Status.json")
        if not has_assets:
            missing.append("assets/")

        all_ok = not missing
        stamp = datetime.now().strftime("%H:%M:%S")
        text = "   ".join(parts)
        if missing:
            text += f"   (Missing: {', '.join(missing)})"
        if show_feedback:
            text += f"   • Checked {stamp}"
            self._append_log_ui(
                f"Health check at {stamp}: "
                + ("all required files found" if all_ok else f"missing {', '.join(missing)}")
                + f"; game {'running' if has_proc else 'not detected'}"
            )

        self._health_lbl.setStyleSheet(
            f"color: {'#6CC98E' if all_ok else '#EFC476'}; font-size: 13px; font-weight: 600;"
        )
        self._health_lbl.setText(text)

    def _open_config_file(self) -> None:
        path = str(self.config_mgr.path)
        try:
            if sys.platform == "win32":
                os.startfile(path)  # type: ignore
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as exc:
            self._append_log_ui(f"Could not open config.json: {exc}")

    def _reset_defaults(self) -> None:
        ans = QMessageBox.question(
            self,
            "Reset defaults",
            "Reset all lines, presets, and settings to defaults?\n(Client ID & Journal path will be kept.)",
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.config_mgr.reset_defaults()
            self.selected_activity = "every"
            self.active_line_idx = 0
            self._refresh_editor_ui()
            self._refresh_images_page()
            self._append_log_ui("Configuration reset to defaults.")

    # RPC & Background Polling
    def _build_live_payload_tuple(self) -> tuple[dict[str, Any], int]:
        interval = max(15, int(self.config_mgr.data.get("update_interval", 15)))
        with self._state_lock:
            st = self.live_state
        payload = build_rpc_payload(self.config_mgr, st, self.rotation_tick)
        self.rotation_tick += 1
        return payload, interval

    def _start_rpc(self) -> None:
        cid = self.config_mgr.data.get("client_id", "").strip()
        if not cid:
            self._switch_page(6)
            QMessageBox.information(
                self,
                "Discord Client ID needed",
                "Paste your Discord Application Client ID in Settings first.\n\nCreate one at https://discord.com/developers/applications",
            )
            return
        self._user_stopped_rpc = False
        self.rpc.start(cid, self._build_live_payload_tuple)
        self.start_btn.setText("Stop RPC")
        self.start_btn.setProperty("running", "true")
        self._repolish(self.start_btn)

    def _toggle_rpc(self) -> None:
        if self.rpc.is_running:
            self._user_stopped_rpc = True
            self.rpc.stop()
            self.start_btn.setText("Start RPC")
            self.start_btn.setProperty("running", "false")
            self._repolish(self.start_btn)
        else:
            self._start_rpc()

    def _on_rpc_status_ui(self, text: str, connected: bool) -> None:
        if not self.rpc.is_running and text in ("Reconnecting...", "Connected"):
            return
        self._rpc_status_text = text
        self._rpc_connected = connected

    def _append_log_ui(self, msg: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log_box.appendPlainText(f"[{stamp}] {msg}")

    def _poll_loop(self) -> None:
        while self._poll_running:
            try:
                polled = self.watcher.poll()
                with self._state_lock:
                    self.live_state = polled
            except Exception:
                pass
            time.sleep(0.5)

    def _tick(self) -> None:
        with self._state_lock:
            st = self.live_state
        act_key = st.resolve_activity()
        act_label = ACTIVITY_LABELS.get(act_key, act_key)

        dc_sig = (self._rpc_status_text, self._rpc_connected)
        if self._ui_cache.get("dc_top") != dc_sig:
            self._ui_cache["dc_top"] = dc_sig
            self.top_discord_lbl.setText(f"● {self._rpc_status_text}")
            col = "#6CC98E" if self._rpc_connected else "#84848F"
            self.top_discord_lbl.setStyleSheet(f"color: {col}; font-weight: 600; font-size: 12px;")

        if st.in_game and not st.in_main_menu:
            g_txt, g_col = "● Live", "#6CC98E"
        elif st.in_game:
            g_txt, g_col = "● Menu", "#EFC476"
        else:
            g_txt, g_col = "● Waiting", "#84848F"

        if self._ui_cache.get("live_top") != g_txt:
            self._ui_cache["live_top"] = g_txt
            self.top_live_lbl.setText(g_txt)
            self.top_live_lbl.setStyleSheet(f"color: {g_col}; font-weight: 600; font-size: 12px;")

        tip = f"ED System Panel — {self._rpc_status_text} | {act_label}"
        if self._ui_cache.get("tray_tip") != tip:
            self._ui_cache["tray_tip"] = tip
            self.tray.setToolTip(tip)

        self._process_journal_events(st)
        now_ts = time.time()
        if self._wh_retry_queue.pending_count() > 0 and (now_ts - self._wh_last_retry_ts) >= 30.0:
            self._wh_last_retry_ts = now_ts
            self._wh_retry_queue.flush(
                on_result=lambda ok, msg: self.log_signal.emit(
                    f"Webhook retry: {'sent' if ok else 'still offline'} ({msg})"
                )
            )

        if self.config_mgr.data.get("only_when_game_running", False):
            cid = str(self.config_mgr.data.get("client_id", "")).strip()
            if st.in_game:
                if not self.rpc.is_running and cid and not self._user_stopped_rpc:
                    self._append_log_ui("Game detected — auto-connecting Discord RPC.")
                    self._start_rpc()
            elif self.rpc.is_running:
                self.rpc.stop()
                self.start_btn.setText("Start RPC")
                self.start_btn.setProperty("running", "false")
                self._repolish(self.start_btn)
                self._append_log_ui("Game closed — cleared Discord RPC.")

        if self.preview_mode == "live":
            self._refresh_preview()


class EDDiscordRPCApp:
    def __init__(self) -> None:
        self.qt_app = QApplication.instance() or QApplication(sys.argv)
        app_font = QFont("Segoe UI", 10)
        app_font.setWeight(QFont.Weight.Normal)
        app_font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
        self.qt_app.setFont(app_font)
        self.qt_app.setApplicationName(APP_NAME)
        self.qt_app.setStyleSheet(QSS)
        self.window = EDDiscordRPCWindow()

    def mainloop(self) -> None:
        if not (
            self.window.config_mgr.data.get("start_minimized")
            and self.window.tray.isVisible()
        ):
            self.window.show()
        sys.exit(self.qt_app.exec())
