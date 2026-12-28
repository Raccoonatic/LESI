# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    tooltips.py                                    ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/27 20:26:17 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/28 00:04:06 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QEvent, QObject, QPoint, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QGuiApplication,
    QPainter,
    QPainterPath,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget
from shiboken6 import isValid

from ui.theme import get_font_families


class _FogTooltipPopup(QWidget):
    """Frameless translucent purple fog-clump tooltip tightly sized to its text."""

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        _, sans, _ = get_font_families()
        self._font = QFont(sans, 11)
        self._text = ""
        self._pad_x = 18
        self._pad_y = 14
        self._max_text_w = 340

    def show_tip(self, text: str, global_pos: QPoint) -> None:
        cleaned = text.strip()
        if not cleaned:
            self.hide()
            return

        self._text = cleaned
        fm = QFontMetrics(self._font)
        flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap
        bounds = fm.boundingRect(0, 0, self._max_text_w, 600, int(flags), cleaned)

        w = bounds.width() + self._pad_x * 2 + 8
        h = bounds.height() + self._pad_y * 2 + 6
        self.resize(w, h)

        # Position slightly below/right of the cursor, clamped inside screen edges
        target_x = global_pos.x() + 14
        target_y = global_pos.y() + 18
        screen = QGuiApplication.screenAt(global_pos) or QGuiApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            if target_x + w > geo.right() - 8:
                target_x = max(geo.left() + 8, global_pos.x() - w - 12)
            if target_y + h > geo.bottom() - 8:
                target_y = max(geo.top() + 8, global_pos.y() - h - 12)

        self.move(target_x, target_y)
        self.show()
        self.raise_()
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        if not self._text:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect())
        inner = rect.adjusted(8.0, 7.0, -8.0, -7.0)
        r = min(16.0, inner.height() / 2.2)

        # Soft layered dark-purple fog halo (fades smoothly to 0 alpha — no hard edge or border)
        for expand, alpha in ((7.0, 26), (4.5, 52), (2.2, 88)):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(48, 18, 86, alpha))
            painter.drawRoundedRect(
                inner.adjusted(-expand, -expand, expand, expand),
                r + expand * 0.5,
                r + expand * 0.5,
            )

        # Core dark-purple translucent fog body
        body_path = QPainterPath()
        body_path.addRoundedRect(inner, r, r)
        painter.fillPath(body_path, QColor(36, 15, 66, 214))

        # Subtle luminous violet mist in the center of the cloud
        mist = QRadialGradient(inner.center(), max(inner.width(), inner.height()) * 0.65)
        mist.setColorAt(0.0, QColor(126, 44, 214, 52))
        mist.setColorAt(1.0, QColor(36, 15, 66, 0))
        painter.save()
        painter.setClipPath(body_path)
        painter.fillRect(inner, mist)
        painter.restore()

        # Crisp bright text tightly fitted inside
        painter.setFont(self._font)
        painter.setPen(QColor("#F7F2FF"))
        text_rect = inner.adjusted(10.0, 6.0, -10.0, -6.0)
        flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap
        painter.drawText(text_rect, int(flags), self._text)


class FogTooltipFilter(QObject):
    """App-wide event filter replacing Qt's native tooltip with our purple fog cloud."""

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._popup = _FogTooltipPopup()
        self._active_owner: Optional[QWidget] = None

    @staticmethod
    def _find_tooltip_owner(widget: Optional[QWidget]) -> tuple[Optional[QWidget], str]:
        cur = widget
        while cur is not None:
            tip = cur.toolTip().strip()
            if tip:
                return cur, tip
            cur = cur.parentWidget()
        return None, ""

    def shutdown(self) -> None:
        if isValid(self._popup):
            self._popup.hide()
            self._popup.close()
        self._active_owner = None

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # type: ignore[override]
        if not isValid(self._popup):
            return False
        etype = event.type()

        if etype == QEvent.Type.ToolTip and isinstance(watched, QWidget):
            owner, tip = self._find_tooltip_owner(watched)
            if tip:
                self._active_owner = owner
                global_pos = event.globalPos()  # type: ignore[attr-defined]
                self._popup.show_tip(tip, global_pos)
            else:
                self._popup.hide()
            return True  # Swallow Qt's broken native tooltip

        if self._popup.isVisible():
            if etype in (
                QEvent.Type.MouseButtonPress,
                QEvent.Type.Wheel,
                QEvent.Type.KeyPress,
                QEvent.Type.WindowDeactivate,
                QEvent.Type.ApplicationDeactivate,
            ):
                self._popup.hide()
                self._active_owner = None
            elif etype in (QEvent.Type.Leave, QEvent.Type.Hide) and watched is self._active_owner:
                self._popup.hide()
                self._active_owner = None

        return False
