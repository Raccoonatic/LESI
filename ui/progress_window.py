# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    progress_window.py                             ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:35:31 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:37:15 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Optional

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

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

        self._timer = QTimer(self)
        self._timer.setInterval(25)  # 40 FPS organic pulse + sparks
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_progress(self, fraction: float) -> None:
        self._value = max(0.0, min(1.0, fraction))

    def _tick(self) -> None:
        self._phase = (self._phase + 0.14) % (2 * math.pi)
        # Smooth catch-up toward target value
        prev = self._display_value
        self._display_value += (self._value - self._display_value) * 0.22
        if abs(self._value - self._display_value) < 0.001:
            self._display_value = self._value

        bar_x = 6.0 + max(8.0, (self.width() - 12.0) * self._display_value)
        bar_cy = self.height() / 2.0

        # Emit sparks at the leading edge (more sparks while actively advancing)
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

        # Update & prune sparks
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

        # Deep frosted track
        painter.setPen(QPen(QColor(135, 155, 195, 70), 1.0))
        painter.setBrush(QColor(12, 16, 28, 225))
        painter.drawRoundedRect(track, r, r)

        fill_w = track.width() * self._display_value
        if fill_w > 2.0:
            fill_rect = QRectF(track.left(), track.top(), fill_w, track.height())
            pulse = 0.5 + 0.5 * math.sin(self._phase)

            # Outer pulsing glow around filled bar
            glow_c = QColor(157, 0, 255, int(45 + 45 * pulse))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(glow_c)
            painter.drawRoundedRect(fill_rect.adjusted(-2.0, -2.5, 2.0, 2.5), r + 2.0, r + 2.0)

            # Moving arcane purple gradient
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

            # Bright leading orb
            orb_center = QPointF(fill_rect.right(), track.center().y())
            orb = QRadialGradient(orb_center, 10.0)
            orb.setColorAt(0.0, QColor(255, 245, 255, int(220 * (0.75 + 0.25 * pulse))))
            orb.setColorAt(0.5, QColor(186, 85, 255, 130))
            orb.setColorAt(1.0, QColor(157, 0, 255, 0))
            painter.setBrush(orb)
            painter.drawEllipse(orb_center, 10.0, 10.0)

        # Render drifting arcane & gold sparks
        for sp in self._sparks:
            c = QColor("#F3D27A" if sp.is_gold else "#D8A6FF")
            c.setAlpha(int(240 * sp.life))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(c)
            painter.drawEllipse(QPointF(sp.x, sp.y), sp.radius * sp.life, sp.radius * sp.life)


class FloatingProgressWindow(QWidget):
    """
    Independent movable frosted progress window (not trapped inside LESI's bounds).
    Grab anywhere on the window to move it wherever convenient on screen.
    """

    def __init__(self, theme: ThemeSpec, title_text: str = "Weaving Archive…") -> None:
        super().__init__(
            None,
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(420, 128)
        self._drag_offset: Optional[QPoint] = None

        serif, _, mono = get_font_families()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)

        card = GlassCard(theme, radius=16, strong=True, border_override=theme.accent_purple_soft)
        outer.addWidget(card)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(6)

        top = QHBoxLayout()
        self._title_lbl = QLabel(f"✦  {title_text}")
        t_font = QFont(serif, 12)
        t_font.setWeight(QFont.Weight.Bold)
        self._title_lbl.setFont(t_font)
        self._title_lbl.setStyleSheet(f"color: {theme.accent_ochre}; background: transparent;")
        top.addWidget(self._title_lbl)

        top.addStretch(1)

        self._pct_lbl = QLabel("0%")
        self._pct_lbl.setStyleSheet(
            f"color: {theme.accent_purple_soft}; font-family: '{mono}'; font-size: 12px; font-weight: 700; background: transparent;"
        )
        top.addWidget(self._pct_lbl)
        lay.addLayout(top)

        self.bar = ArcaneProgressBar(theme)
        lay.addWidget(self.bar)

        self._detail_lbl = QLabel("Preparing…  (Drag anywhere to move this window)")
        self._detail_lbl.setStyleSheet(
            f"color: {theme.text_muted}; font-family: '{mono}'; font-size: 10px; background: transparent;"
        )
        lay.addWidget(self._detail_lbl)

    def update_progress(self, current: int, total: int, item_label: str) -> None:
        frac = (current / total) if total > 0 else 1.0
        self.bar.set_progress(frac)
        self._pct_lbl.setText(f"{int(frac * 100)}%")
        trimmed = item_label if len(item_label) <= 46 else "…" + item_label[-45:]
        self._detail_lbl.setText(f"{current}/{total}  •  {trimmed}")

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self._drag_offset = None
        super().mouseReleaseEvent(event)
