# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    progress_window.py                             ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:35:31 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/27 22:30:30 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Optional

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ui.theme import ThemeSpec, get_font_families
from ui.widgets import GlassCard


@dataclass
class _Spark:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    radius: float
    is_gold: bool


class ArcaneProgressBar(QWidget):
    """Pulsing arcane-purple progress bar that emits subtle magical sparks as it advances."""

    def __init__(self, theme: ThemeSpec, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._theme = theme
        self._value = 0.0
        self._display_value = 0.0
        self._phase = 0.0
        self._sparks: list[_Spark] = []
        self.setFixedHeight(28)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        self._timer = QTimer(self)
        self._timer.setInterval(25)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_progress(self, fraction: float) -> None:
        self._value = max(0.0, min(1.0, fraction))

    def _tick(self) -> None:
        self._phase = (self._phase + 0.14) % (2 * math.pi)
        prev = self._display_value
        self._display_value += (self._value - self._display_value) * 0.22
        if abs(self._value - self._display_value) < 0.001:
            self._display_value = self._value

        bar_x = 6.0 + max(8.0, (self.width() - 12.0) * self._display_value)
        bar_cy = self.height() / 2.0

        advancing = (self._display_value - prev) > 0.0005
        spawn_chance = 0.72 if advancing else (0.28 if 0.02 < self._display_value < 0.99 else 0.08)
        if self._display_value > 0.01 and random.random() < spawn_chance:
            self._sparks.append(
                _Spark(
                    x=bar_x + random.uniform(-4.0, 2.0),
                    y=bar_cy + random.uniform(-5.5, 5.5),
                    vx=random.uniform(-1.3, 0.9),
                    vy=random.uniform(-0.95, 0.95),
                    life=1.0,
                    radius=random.uniform(1.3, 2.6),
                    is_gold=random.random() < 0.35,
                )
            )

        alive: list[_Spark] = []
        for sp in self._sparks:
            sp.x += sp.vx
            sp.y += sp.vy
            sp.life -= 0.045
            if sp.life > 0.0:
                alive.append(sp)
        self._sparks = alive[-40:]
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        track = QRectF(6.0, 7.0, self.width() - 12.0, 14.0)
        r = track.height() / 2.0

        painter.setPen(QPen(QColor(135, 155, 195, 70), 1.0))
        painter.setBrush(QColor(12, 16, 28, 225))
        painter.drawRoundedRect(track, r, r)

        fill_w = track.width() * self._display_value
        if fill_w > 2.0:
            fill_rect = QRectF(track.left(), track.top(), fill_w, track.height())
            pulse = 0.5 + 0.5 * math.sin(self._phase)

            glow_c = QColor(157, 0, 255, int(45 + 45 * pulse))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(glow_c)
            painter.drawRoundedRect(fill_rect.adjusted(-2.0, -2.5, 2.0, 2.5), r + 2.0, r + 2.0)

            grad = QLinearGradient(fill_rect.left(), fill_rect.top(), fill_rect.right(), fill_rect.top())
            shimmer_pos = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(self._phase * 0.7))
            grad.setColorAt(0.0, QColor("#5F15B8"))
            grad.setColorAt(max(0.05, min(0.95, shimmer_pos)), QColor("#B94CFF"))
            grad.setColorAt(1.0, QColor("#E3C2FF"))

            clip = QPainterPath()
            clip.addRoundedRect(track, r, r)
            painter.save()
            painter.setClipPath(clip)
            painter.fillRect(fill_rect, grad)
            painter.restore()

            orb_center = QPointF(fill_rect.right(), track.center().y())
            orb = QRadialGradient(orb_center, 10.0)
            orb.setColorAt(0.0, QColor(255, 245, 255, int(220 * (0.75 + 0.25 * pulse))))
            orb.setColorAt(0.5, QColor(186, 85, 255, 130))
            orb.setColorAt(1.0, QColor(157, 0, 255, 0))
            painter.setBrush(orb)
            painter.drawEllipse(orb_center, 10.0, 10.0)

        for sp in self._sparks:
            c = QColor("#F3D27A" if sp.is_gold else "#D8A6FF")
            c.setAlpha(int(240 * sp.life))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(c)
            painter.drawEllipse(QPointF(sp.x, sp.y), sp.radius * sp.life, sp.radius * sp.life)


class FloatingProgressWindow(QWidget):
    """
    Independent movable frosted progress window with native Wayland/X11/Windows dragging
    and a discrete '×' cancel button that safely stops and reverts progress so far.
    """

    cancelRequested = Signal()

    def __init__(
        self,
        theme: ThemeSpec,
        title_text: str = "Weaving Archive…",
        *,
        cancellable: bool = True,
    ) -> None:
        super().__init__(
            None,
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(440, 136)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self._drag_offset: Optional[QPoint] = None
        self._theme = theme
        self._cancelling = False

        serif, _, mono = get_font_families()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)

        card = GlassCard(theme, radius=16, strong=True, border_override=theme.accent_purple_soft)
        outer.addWidget(card)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 12, 14, 12)
        lay.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(8)

        self._title_lbl = QLabel(f"✦  {title_text}")
        t_font = QFont(serif, 13)
        t_font.setWeight(QFont.Weight.Bold)
        self._title_lbl.setFont(t_font)
        self._title_lbl.setStyleSheet(f"color: {theme.accent_gold}; background: transparent;")
        self._title_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        top.addWidget(self._title_lbl)

        top.addStretch(1)

        self._pct_lbl = QLabel("0%")
        self._pct_lbl.setStyleSheet(
            f"color: {theme.accent_purple_soft}; font-family: '{mono}'; font-size: 13px; font-weight: 700; background: transparent;"
        )
        self._pct_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        top.addWidget(self._pct_lbl)

        self._cancel_btn: Optional[QPushButton] = None
        if cancellable:
            btn = QPushButton("✕")
            btn.setFixedSize(24, 24)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setToolTip("Cancel transfer and safely undo what has been processed so far")
            btn.setStyleSheet(
                f"""
                QPushButton {{
                    background: transparent;
                    color: {theme.text_muted};
                    border: none;
                    border-radius: 12px;
                    font-size: 13px;
                    font-weight: 700;
                }}
                QPushButton:hover {{
                    background-color: rgba(239, 68, 68, 55);
                    color: #FCA5A5;
                }}
                QPushButton:disabled {{
                    color: rgba(140, 150, 175, 70);
                }}
                """
            )
            btn.clicked.connect(self._on_cancel_clicked)
            top.addWidget(btn)
            self._cancel_btn = btn

        lay.addLayout(top)

        self.bar = ArcaneProgressBar(theme)
        lay.addWidget(self.bar)

        self._detail_lbl = QLabel("Preparing…  (Drag anywhere to move)")
        self._detail_lbl.setStyleSheet(
            f"color: {theme.text_muted}; font-family: '{mono}'; font-size: 11px; background: transparent;"
        )
        self._detail_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay.addWidget(self._detail_lbl)

    def _on_cancel_clicked(self) -> None:
        if self._cancelling:
            return
        self._cancelling = True
        if self._cancel_btn is not None:
            self._cancel_btn.setEnabled(False)
        self.set_status("Cancelling…", "Finishing current file and safely reverting…")
        self.cancelRequested.emit()

    def set_status(self, title_text: str, detail_text: str) -> None:
        self._title_lbl.setText(f"✦  {title_text}")
        self._detail_lbl.setText(detail_text)

    def update_progress(self, current: int, total: int, item_label: str) -> None:
        if self._cancelling:
            return
        frac = (current / total) if total > 0 else 1.0
        self.bar.set_progress(frac)
        self._pct_lbl.setText(f"{int(frac * 100)}%")
        trimmed = item_label if len(item_label) <= 44 else "…" + item_label[-43:]
        self._detail_lbl.setText(f"{current}/{total}  •  {trimmed}")

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            # Native compositor drag — works cleanly on Wayland, X11, Windows, and macOS
            handle = self.windowHandle()
            if handle is not None and handle.startSystemMove():
                event.accept()
                return
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self._drag_offset = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().mouseReleaseEvent(event)
