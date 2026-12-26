# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    notifications.py                               ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:30:40 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 21:16:02 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ui.theme import ThemeSpec, get_font_families
from ui.widgets import GlassCard, MagicButton


@dataclass
class NotificationItem:
    id: int
    title: str
    short_text: str
    full_text: str
    kind: Literal["info", "success", "warning", "error"] = "info"
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M"))
    read: bool = False


class NotificationStore:
    """In-memory, non-persistent notification store for the active session only."""

    def __init__(self) -> None:
        self._items: list[NotificationItem] = []
        self._next_id = 1

    def add(
        self,
        title: str,
        short_text: str,
        full_text: str,
        *,
        kind: Literal["info", "success", "warning", "error"] = "info",
    ) -> NotificationItem:
        item = NotificationItem(
            id=self._next_id,
            title=title,
            short_text=short_text,
            full_text=full_text,
            kind=kind,
        )
        self._next_id += 1
        self._items.insert(0, item)
        return item

    def dismiss(self, item_id: int) -> None:
        self._items = [item for item in self._items if item.id != item_id]

    def clear_all(self) -> None:
        self._items.clear()

    def mark_all_read(self) -> None:
        for item in self._items:
            item.read = True

    def has_unread(self) -> bool:
        return any(not item.read for item in self._items)

    def items(self) -> list[NotificationItem]:
        return list(self._items)


class _NotificationCard(GlassCard):
    dismissed = Signal(int)

    def __init__(self, item: NotificationItem, theme: ThemeSpec, parent: Optional[QWidget] = None) -> None:
        accent_map = {
            "info": theme.accent_blue_fire,
            "success": theme.status_safe,
            "warning": theme.status_warn,
            "error": theme.status_error,
        }
        accent = accent_map[item.kind]
        super().__init__(theme, radius=12, strong=False, border_override=accent, parent=parent)
        self._item = item
        self._expanded = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(5)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        title_lbl = QLabel(f"✦ {item.title}")
        title_lbl.setStyleSheet(f"color: {accent}; font-weight: 700; font-size: 12px; background: transparent;")
        top.addWidget(title_lbl, stretch=1)

        time_lbl = QLabel(item.timestamp)
        time_lbl.setStyleSheet(f"color: {theme.text_muted}; font-size: 10px; background: transparent;")
        top.addWidget(time_lbl)

        dismiss_btn = QPushButton("✕")
        dismiss_btn.setFixedSize(22, 22)
        dismiss_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        dismiss_btn.setToolTip("Dismiss notification")
        dismiss_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {theme.text_muted}; border: none; font-weight: bold; }}"
            f"QPushButton:hover {{ color: {theme.status_error}; }}"
        )
        dismiss_btn.clicked.connect(lambda: self.dismissed.emit(item.id))
        top.addWidget(dismiss_btn)
        layout.addLayout(top)

        self._body_lbl = QLabel(item.short_text)
        self._body_lbl.setWordWrap(True)
        self._body_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 12px; background: transparent;")
        layout.addWidget(self._body_lbl)

        if item.full_text.strip() and item.full_text.strip() != item.short_text.strip():
            self._toggle_btn = QPushButton("Show more ▾")
            self._toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._toggle_btn.setStyleSheet(
                f"QPushButton {{ background: transparent; color: {theme.accent_blue_fire}; "
                "border: none; text-align: left; font-size: 11px; padding: 0px; }}"
                f"QPushButton:hover {{ color: {theme.accent_ochre}; }}"
            )
            self._toggle_btn.clicked.connect(self._toggle_expand)
            layout.addWidget(self._toggle_btn, alignment=Qt.AlignmentFlag.AlignLeft)

    def _toggle_expand(self) -> None:
        self._expanded = not self._expanded
        self._body_lbl.setText(self._item.full_text if self._expanded else self._item.short_text)
        self._toggle_btn.setText("Show less ▴" if self._expanded else "Show more ▾")


class NotificationsDrawer(GlassCard):
    """Left-sliding frosted drawer displaying session-only alerts & run summaries."""

    closeRequested = Signal()
    unreadStateChanged = Signal(bool)

    def __init__(self, store: NotificationStore, theme: ThemeSpec, parent: Optional[QWidget] = None) -> None:
        super().__init__(theme, radius=18, strong=True, parent=parent)
        self._store = store
        self._theme = theme

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        serif, _, _ = get_font_families()
        head = QHBoxLayout()
        title = QLabel("✦ Lantern Logs")
        title_font = QFont(serif, 19)
        title_font.setWeight(QFont.Weight.Bold)
        title.setFont(title_font)
        title.setStyleSheet(f"color: {theme.accent_blue_fire}; background: transparent;")
        head.addWidget(title)
        head.addStretch(1)

        clear_btn = MagicButton("Clear All", theme, variant="subtle", height=28)
        clear_btn.setFixedWidth(88)
        clear_btn.clicked.connect(self._clear_all)
        head.addWidget(clear_btn)
        root.addLayout(head)

        sub = QLabel("Session alerts & run summaries. Cleared automatically when LESI closes.")
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color: {theme.text_muted}; font-size: 11px; background: transparent;")
        root.addWidget(sub)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._list_host = QWidget()
        self._list_host.setStyleSheet("background: transparent;")
        self._list_layout = QVBoxLayout(self._list_host)
        self._list_layout.setContentsMargins(0, 4, 4, 4)
        self._list_layout.setSpacing(10)
        self._list_layout.addStretch(1)
        scroll.setWidget(self._list_host)
        root.addWidget(scroll, stretch=1)

        self.refresh()

    def refresh(self) -> None:
        while self._list_layout.count() > 0:
            child = self._list_layout.takeAt(0)
            if child.widget() is not None:
                child.widget().deleteLater()

        items = self._store.items()
        if not items:
            empty = QLabel("All quiet in the archive.\nCompleted runs and alerts will appear here.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(f"color: {self._theme.text_muted}; font-size: 12px; padding: 28px; background: transparent;")
            self._list_layout.addWidget(empty)
        else:
            for item in items:
                card = _NotificationCard(item, self._theme)
                card.dismissed.connect(self._dismiss_item)
                self._list_layout.addWidget(card)

        self._list_layout.addStretch(1)
        self.unreadStateChanged.emit(self._store.has_unread())

    def _dismiss_item(self, item_id: int) -> None:
        self._store.dismiss(item_id)
        self.refresh()

    def _clear_all(self) -> None:
        self._store.clear_all()
        self.refresh()
