# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    widgets.py                                     ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:16:14 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/28 01:43:33 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import math
import random
import time
from typing import Literal, Optional

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPointF,
    QRectF,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from core.models import OperationMode
from ui.assets import AssetManager, MediaFilterMode
from ui.theme import ButtonPalette, ThemeSpec, get_font_families


def _lerp_color(a: QColor, b: QColor, t: float) -> QColor:
    t = max(0.0, min(1.0, t))
    return QColor(
        int(a.red() + (b.red() - a.red()) * t),
        int(a.green() + (b.green() - a.green()) * t),
        int(a.blue() + (b.blue() - a.blue()) * t),
        int(a.alpha() + (b.alpha() - a.alpha()) * t),
    )


class GlassCard(QFrame):
    """Unified matte frosted-glass panel matching Source/Destination across the whole app."""

    def __init__(
        self,
        theme: ThemeSpec,
        *,
        radius: int = 16,
        strong: bool = False,
        purple_tint: bool = False,
        border_override: Optional[str] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._theme = theme
        self._radius = radius
        self._strong = strong
        self._purple_tint = purple_tint
        self._border_override = border_override
        self._hover_t = 0.0
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(180)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_val)

    def _on_hover_val(self, val: float) -> None:
        self._hover_t = float(val)
        self.update()

    def enterEvent(self, event) -> None:  # type: ignore[override]
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()
        super().leaveEvent(event)

    def set_theme(self, theme: ThemeSpec) -> None:
        self._theme = theme
        self.update()

    def set_border_override(self, color: Optional[str]) -> None:
        self._border_override = color
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(2.0, 2.0, -2.0, -2.0)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)

        fill = QLinearGradient(rect.topLeft(), rect.bottomRight())
        if self._purple_tint:
            # Same clean matte frosted finish with subtle twilight-purple depth
            fill.setColorAt(0.0, QColor(31, 24, 54, 234))
            fill.setColorAt(1.0, QColor(19, 18, 40, 242))
        elif self._strong:
            fill.setColorAt(0.0, QColor(24, 33, 52, 232))
            fill.setColorAt(1.0, QColor(17, 22, 37, 240))
        else:
            # Exact match to Source & Destination cards
            fill.setColorAt(0.0, QColor(24, 33, 52, 174))
            fill.setColorAt(1.0, QColor(17, 22, 37, 192))
        painter.fillPath(path, fill)

        if self._purple_tint:
            painter.save()
            painter.setClipPath(path)
            neb = QRadialGradient(
                QPointF(rect.right() * 0.85, rect.bottom() * 0.82),
                max(rect.width(), rect.height()) * 0.72,
            )
            neb.setColorAt(0.0, QColor(148, 42, 235, 58))
            neb.setColorAt(1.0, QColor(148, 42, 235, 0))
            painter.fillRect(rect, neb)
            painter.restore()

        t = self._hover_t
        if self._border_override:
            rest_c = QColor(self._border_override)
            hover_c = QColor(rest_c).lighter(132)
            hover_c.setAlpha(245)
            border_width = 1.6 + 0.5 * t
        elif self._purple_tint:
            rest_c = QColor(176, 130, 238, 68)
            hover_c = QColor(214, 148, 255, 190)
            border_width = 1.0 + 0.6 * t
        else:
            rest_c = QColor(135, 154, 194, 58)
            hover_c = QColor(140, 186, 255, 175)
            border_width = 1.0 + 0.6 * t

        border_color = _lerp_color(rest_c, hover_c, t)
        painter.setPen(QPen(border_color, border_width))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)


class GlowingTitleLabel(QWidget):
    """Prevalent, shiny, eldritch-serif title with a seamless contour-hugging halo."""

    def __init__(
        self,
        text: str,
        *,
        color: str = "#F9F1B1",
        glow_color: str = "#C04DFF",
        font_size: int = 26,
        align_left: bool = True,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._text = text
        self._color = QColor(color)
        self._glow = QColor(glow_color)
        self._align_left = align_left

        serif, _, _ = get_font_families()
        self._font = QFont(serif, font_size)
        self._font.setWeight(QFont.Weight.Bold)
        self._font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.4)

        # Build the exact letter contour once so we can size the widget with safe halo padding
        self._text_path = QPainterPath()
        self._text_path.addText(0.0, 0.0, self._font, self._text)
        self._bounds = self._text_path.boundingRect()

        self._pad = 14.0  # Cushion larger than max halo spread (10 px) -> zero clipping
        self.setFixedHeight(int(math.ceil(self._bounds.height() + self._pad * 2.0)))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        br = self._bounds
        if self._align_left:
            dx = self._pad - br.left()
        else:
            dx = (self.width() - br.width()) / 2.0 - br.left()
        dy = (self.height() - br.height()) / 2.0 - br.top()

        painter.save()
        painter.translate(dx, dy)

        # Layered contour-hugging halo (widest & softest outer aura -> tightest inner shimmer)
        halo_layers = (
            (20.0, 10, 0.00),
            (15.5, 16, 0.15),
            (11.5, 24, 0.30),
            (8.0,  34, 0.50),
            (5.0,  46, 0.72),
            (2.6,  62, 0.90),
        )
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for stroke_w, alpha, mix in halo_layers:
            c = _lerp_color(self._glow, self._color, mix)
            c.setAlpha(alpha)
            pen = QPen(c, stroke_w)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawPath(self._text_path)

        # Subtle vertical sheen across the crisp letter faces (brighter top -> rich base color)
        face_grad = QLinearGradient(0.0, br.top(), 0.0, br.bottom())
        face_grad.setColorAt(0.0, _lerp_color(self._color, QColor("#FFFFFF"), 0.32))
        face_grad.setColorAt(0.55, self._color)
        face_grad.setColorAt(1.0, self._color.darker(112))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(face_grad)
        painter.drawPath(self._text_path)
        painter.restore()


class MagicButton(QPushButton):
    """
    Borderless stylish button that blooms into a bright near-neon glow on hover.
    Supports dynamic external scaling (e.g. shrinking gently when Aiuto expands nearby).
    """

    def __init__(
        self,
        text: str,
        theme: ThemeSpec,
        *,
        variant: Literal["violet", "aquamarine", "magenta", "subtle"] = "violet",
        height: int = 44,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(text, parent)
        self._theme = theme
        self._variant = variant
        self._hover_t = 0.0
        self._scale_factor = 1.0
        self._pressed = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(height + 12)
        self.setMinimumWidth(92)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        _, sans, _ = get_font_families()
        font = QFont(sans, 12)
        font.setWeight(QFont.Weight.DemiBold)
        self.setFont(font)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(200)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim_value)

    def _palette(self) -> ButtonPalette:
        mapping = {
            "violet": self._theme.btn_violet,
            "aquamarine": self._theme.btn_aquamarine,
            "magenta": self._theme.btn_magenta,
            "subtle": self._theme.btn_subtle,
        }
        return mapping[self._variant]

    def set_theme(self, theme: ThemeSpec) -> None:
        self._theme = theme
        self.update()

    def set_scale_factor(self, factor: float) -> None:
        self._scale_factor = max(0.75, min(1.2, factor))
        self.update()

    def _on_anim_value(self, value: float) -> None:
        self._hover_t = float(value)
        self.update()

    def enterEvent(self, event) -> None:  # type: ignore[override]
        if self.isEnabled():
            self._anim.stop()
            self._anim.setStartValue(self._hover_t)
            self._anim.setEndValue(1.0)
            self._anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self._anim.stop()
        self._anim.setStartValue(self._hover_t)
        self._anim.setEndValue(0.0)
        self._anim.start()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        self._pressed = True
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        pal = self._palette()
        t = self._hover_t if self.isEnabled() else 0.0
        pad = 6.0
        base_rect = QRectF(self.rect()).adjusted(pad, pad, -pad, -pad)

        # Apply subtle shrink/scale around center when neighbor Aiuto expands
        cx, cy = base_rect.center().x(), base_rect.center().y()
        bw = base_rect.width() * self._scale_factor
        bh = base_rect.height() * self._scale_factor
        btn_rect = QRectF(cx - bw / 2.0, cy - bh / 2.0, bw, bh)
        if self._pressed and self.isEnabled():
            btn_rect.adjust(1.0, 1.0, -1.0, -1.0)
        radius = 12.0

        if t > 0.02 and self.isEnabled():
            glow_base = QColor(pal.hover_glow)
            for expand, alpha_mult in ((5.5, 0.14), (3.2, 0.26), (1.4, 0.42)):
                c = QColor(glow_base)
                c.setAlpha(int(255 * alpha_mult * t))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(c)
                painter.drawRoundedRect(
                    btn_rect.adjusted(-expand, -expand, expand, expand),
                    radius + expand * 0.5,
                    radius + expand * 0.5,
                )

        bg_color = _lerp_color(QColor(pal.rest_bg), QColor(pal.hover_bg), t)
        text_color = _lerp_color(QColor(pal.rest_text), QColor(pal.hover_text), t)

        if not self.isEnabled():
            bg_color.setAlpha(115)
            text_color = QColor(self._theme.text_muted)

        grad = QLinearGradient(btn_rect.topLeft(), btn_rect.bottomLeft())
        grad.setColorAt(0.0, bg_color.lighter(114 if t > 0.3 else 108))
        grad.setColorAt(1.0, bg_color.darker(110))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawRoundedRect(btn_rect, radius, radius)

        painter.setPen(text_color)
        f = QFont(self.font())
        f.setPointSizeF(max(9.0, f.pointSizeF() * self._scale_factor))
        painter.setFont(f)
        painter.drawText(btn_rect, Qt.AlignmentFlag.AlignCenter, self.text())


class AiutoButton(QPushButton):
    """
    Mysterious, desaturated dark-ochre/brown button matching the shape of other buttons.
    On hover, grows larger and shifts into a smooth electric-blue glow (no stars),
    emitting hoverProgressChanged so sibling buttons shrink slightly in reaction.
    """

    hoverProgressChanged = Signal(float)

    def __init__(self, theme: ThemeSpec, parent: Optional[QWidget] = None) -> None:
        super().__init__("Aiuto", parent)
        self._theme = theme
        self._hover_t = 0.0
        self._pressed = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(142, 58)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setToolTip("Open the LESI FAQ")

        _, sans, _ = get_font_families()
        self._sans = sans

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(230)
        self._anim.setEasingCurve(QEasingCurve.Type.OutBack)
        self._anim.valueChanged.connect(self._on_val)

    def _on_val(self, val: float) -> None:
        self._hover_t = float(val)
        self.hoverProgressChanged.emit(max(0.0, min(1.0, self._hover_t)))
        self.update()

    def enterEvent(self, event) -> None:  # type: ignore[override]
        self._anim.stop()
        self._anim.setStartValue(self._hover_t)
        self._anim.setEndValue(1.0)
        self._anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self._anim.stop()
        self._anim.setStartValue(self._hover_t)
        self._anim.setEndValue(0.0)
        self._anim.start()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        self._pressed = True
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        t = max(0.0, min(1.18, self._hover_t))
        tc = max(0.0, min(1.0, t))

        # Same rounded-rectangle shape as other buttons, growing smoothly on hover
        rest_w, rest_h = 104.0, 38.0
        grow_w = rest_w + 24.0 * t
        grow_h = rest_h + 8.0 * t
        if self._pressed:
            grow_w -= 2.5
            grow_h -= 1.5

        cx, cy = self.width() / 2.0, self.height() / 2.0
        rect = QRectF(cx - grow_w / 2.0, cy - grow_h / 2.0, grow_w, grow_h)
        radius = 12.0

        # Bright aquamarine aura tying Aiuto directly into the FAQ palette
        if tc > 0.02:
            for ex, alpha in ((6.0, 36), (3.5, 74), (1.5, 118)):
                c = QColor(20, 255, 201, int(alpha * tc))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(c)
                painter.drawRoundedRect(rect.adjusted(-ex, -ex, ex, ex), radius + ex * 0.4, radius + ex * 0.4)

        # Desaturated dark brown/ochre at rest -> bright aquamarine on hover
        c_top = _lerp_color(QColor("#1D263A"), QColor("#14F5C6"), tc)
        c_bot = _lerp_color(QColor("#1D263A"), QColor("#0EB89E"), tc)

        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0.0, c_top)
        grad.setColorAt(1.0, c_bot)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawRoundedRect(rect, radius, radius)

        font = QFont(self._sans, 12)
        font.setPointSizeF(11.5 + 1.5 * tc)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.setPen(_lerp_color(QColor("#FFFFFF"), QColor("#1D263A"), tc))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "Aiuto")


class BannerTitleWidget(QWidget):
    """
    Top-center 'LESI' waving banner letters (L.png, E.png, S.png, I.png, no dots).
    Grows dynamically to fill available vertical space as the window expands,
    reporting its neon-purple mouse spotlight to CosmicBackdrop so it never clips.
    """

    clicked = Signal()
    spotlightChanged = Signal(object, float, float)  # (local QPointF, alpha, radius)

    def __init__(self, theme: ThemeSpec, assets: AssetManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._theme = theme
        self._assets = assets
        self._phase = 0.0
        self._mouse_pos: Optional[QPointF] = None
        self._last_spot_pos = QPointF(0.0, 0.0)
        self._spot_alpha = 0.0
        self._mouse_inside = False
        self._cached_bucket = 0
        self._pixmaps: list[object] = [None, None, None, None]

        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Click to view About LESI")
        self.setMinimumHeight(86)
        self.setMaximumHeight(220)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._timer = QTimer(self)
        self._timer.setInterval(24)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _ensure_pixmaps_for_height(self, target_h: int) -> None:
        bucket = max(56, min(168, (target_h // 8) * 8))
        if bucket != self._cached_bucket:
            self._cached_bucket = bucket
            self._pixmaps = [self._assets.banner_letter(ch, bucket) for ch in ("L", "E", "S", "I")]

    def _emit_spotlight(self) -> None:
        radius = max(125.0, self.height() * 1.15)
        self.spotlightChanged.emit(self._last_spot_pos, self._spot_alpha, radius)

    def _tick(self) -> None:
        self._phase = (self._phase + 0.075) % (2 * math.pi)
        prev_alpha = self._spot_alpha
        # Smooth fade-in when hovering, smooth fade-out when mouse leaves
        if self._mouse_inside:
            self._spot_alpha = min(1.0, self._spot_alpha + 0.14)
        else:
            self._spot_alpha = max(0.0, self._spot_alpha - 0.07)
        if self._spot_alpha > 0.0 or prev_alpha > 0.0:
            self._emit_spotlight()
        self.update()

    def enterEvent(self, event) -> None:  # type: ignore[override]
        self._mouse_inside = True
        super().enterEvent(event)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        self._mouse_inside = True
        self._mouse_pos = event.position()
        self._last_spot_pos = event.position()
        self._emit_spotlight()
        self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self._mouse_inside = False
        self._mouse_pos = None
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        letter_h = int(self.height() * 0.72)
        self._ensure_pixmaps_for_height(letter_h)

        letters = ("L", "E", "S", "I")
        spacing = max(12.0, letter_h * 0.22)
        widths = [
            float(p.width()) if p is not None else float(letter_h * 0.65)
            for p in self._pixmaps
        ]
        total_w = sum(widths) + spacing * (len(letters) - 1)
        cur_x = (self.width() - total_w) / 2.0
        base_cy = self.height() / 2.0

        serif, _, _ = get_font_families()

        for idx, (ch, pix, lw) in enumerate(zip(letters, self._pixmaps, widths)):
            cx = cur_x + lw / 2.0
            wave_y = math.sin(self._phase - idx * 0.85) * max(4.2, self.height() * 0.045)

            lift = 0.0
            scale = 1.0
            tilt = 0.0
            if self._mouse_pos is not None:
                dx = cx - self._mouse_pos.x()
                dy = (base_cy + wave_y) - self._mouse_pos.y()
                dist = math.hypot(dx, dy)
                reach = max(120.0, self.height() * 1.1)
                if dist < reach:
                    prox = 1.0 - (dist / reach)
                    ease = prox * prox
                    lift = -11.0 * ease
                    scale = 1.0 + 0.11 * ease
                    tilt = max(-6.5, min(6.5, dx * 0.07 * ease))

            cy = base_cy + wave_y + lift

            painter.save()
            painter.translate(cx, cy)
            painter.rotate(tilt)
            painter.scale(scale, scale)

            if pix is not None:
                painter.drawPixmap(int(-pix.width() / 2), int(-pix.height() / 2), pix)
            else:
                font = QFont(serif, max(28, int(letter_h * 0.62)))
                font.setWeight(QFont.Weight.Bold)
                painter.setFont(font)
                painter.setPen(QColor(self._theme.accent_gold))
                painter.drawText(QRectF(-lw / 2, -letter_h / 2, lw, letter_h), Qt.AlignmentFlag.AlignCenter, ch)

            painter.restore()
            cur_x += lw + spacing


def _draw_refraction_halo(painter: QPainter, rect: QRectF, radius: float) -> None:
    """Soft prismatic light-refraction halo around borderless toggles (no hard outline)."""
    # Outer diffused refraction glow (cyan-violet-gold spectrum)
    outer = QLinearGradient(rect.topLeft(), rect.bottomRight())
    outer.setColorAt(0.00, QColor(96, 215, 255, 42))
    outer.setColorAt(0.48, QColor(186, 120, 255, 48))
    outer.setColorAt(1.00, QColor(255, 232, 130, 38))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(outer)
    painter.drawRoundedRect(rect.adjusted(-4.0, -4.0, 4.0, 4.0), radius + 4.0, radius + 4.0)

    # Inner tight caustic shimmer
    inner = QLinearGradient(rect.topLeft(), rect.bottomRight())
    inner.setColorAt(0.00, QColor(145, 235, 255, 68))
    inner.setColorAt(0.50, QColor(210, 165, 255, 76))
    inner.setColorAt(1.00, QColor(255, 240, 168, 60))
    painter.setBrush(inner)
    painter.drawRoundedRect(rect.adjusted(-1.6, -1.6, 1.6, 1.6), radius + 1.6, radius + 1.6)


class CopyMoveSwitch(QWidget):
    """Animated 2-position Copy / Move toggle with borderless light-refraction halo."""

    modeChanged = Signal(object)

    def __init__(
        self,
        theme: ThemeSpec,
        initial: OperationMode = OperationMode.COPY,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._theme = theme
        self._mode = initial
        self._pos = 1.0 if initial == OperationMode.MOVE else 0.0
        self._squish = 0.0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(268, 52)

        _, sans, _ = get_font_families()
        self._font = QFont(sans, 12)
        self._font.setWeight(QFont.Weight.Bold)

        self._pos_anim = QVariantAnimation(self)
        self._pos_anim.setDuration(280)
        self._pos_anim.setEasingCurve(QEasingCurve.Type.OutBack)
        self._pos_anim.valueChanged.connect(self._on_pos)

        self._squish_anim = QVariantAnimation(self)
        self._squish_anim.setDuration(240)
        self._squish_anim.setKeyValueAt(0.0, 0.0)
        self._squish_anim.setKeyValueAt(0.35, 1.0)
        self._squish_anim.setKeyValueAt(1.0, 0.0)
        self._squish_anim.valueChanged.connect(self._on_squish)

    def mode(self) -> OperationMode:
        return self._mode

    def set_mode(self, mode: OperationMode, *, animate: bool = True, emit: bool = False) -> None:
        target = 1.0 if mode == OperationMode.MOVE else 0.0
        changed = mode != self._mode
        self._mode = mode
        if animate:
            self._pos_anim.stop()
            self._pos_anim.setStartValue(self._pos)
            self._pos_anim.setEndValue(target)
            self._pos_anim.start()
            self._squish_anim.stop()
            self._squish_anim.start()
        else:
            self._pos = target
            self._squish = 0.0
            self.update()
        if changed and emit:
            self.modeChanged.emit(mode)

    def _on_pos(self, v: float) -> None:
        self._pos = float(v)
        self.update()

    def _on_squish(self, v: float) -> None:
        self._squish = float(v)
        self.update()

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            clicked_right = event.position().x() >= (self.width() / 2.0)
            target = OperationMode.MOVE if clicked_right else OperationMode.COPY
            if target == self._mode:
                target = OperationMode.COPY if self._mode == OperationMode.MOVE else OperationMode.MOVE
            self.set_mode(target, animate=True, emit=True)
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(6.0, 6.0, -6.0, -6.0)
        radius = rect.height() / 2.0

        _draw_refraction_halo(painter, rect, radius)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(13, 18, 32, 228))
        painter.drawRoundedRect(rect, radius, radius)

        half_w = rect.width() / 2.0
        painter.setFont(self._font)
        painter.setPen(QColor(self._theme.text_muted))
        painter.drawText(QRectF(rect.left(), rect.top(), half_w, rect.height()), Qt.AlignmentFlag.AlignCenter, "Copy")
        painter.drawText(QRectF(rect.left() + half_w, rect.top(), half_w, rect.height()), Qt.AlignmentFlag.AlignCenter, "Move")

        clamped = max(-0.08, min(1.08, self._pos))
        base_w = half_w - 6.0
        base_h = rect.height() - 6.0
        sw = base_w + self._squish * 14.0
        sh = base_h - self._squish * 5.0

        cx = rect.left() + (clamped + 0.5) * half_w
        cx = max(rect.left() + sw / 2.0 + 3.0, min(rect.right() - sw / 2.0 - 3.0, cx))
        cy = rect.center().y()
        nub = QRectF(cx - sw / 2.0, cy - sh / 2.0, sw, sh)
        nub_r = nub.height() / 2.0

        if self._mode == OperationMode.COPY:
            glow_c = QColor("#2DD4BF")
            fa, fb = QColor("#18C7B0"), QColor("#1A82B0")
            txt_c = QColor("#061C1B")
            label = "Copy"
        else:
            glow_c = QColor("#FF4593")
            fa, fb = QColor("#FF3888"), QColor("#B4186B")
            txt_c = QColor("#FFFFFF")
            label = "Move"

        for ex, alpha in ((5.0, 52), (2.4, 102)):
            c = QColor(glow_c)
            c.setAlpha(alpha)
            painter.setBrush(c)
            painter.drawRoundedRect(nub.adjusted(-ex, -ex, ex, ex), nub_r + ex * 0.5, nub_r + ex * 0.5)

        grad = QLinearGradient(nub.topLeft(), nub.bottomRight())
        grad.setColorAt(0.0, fa)
        grad.setColorAt(1.0, fb)
        painter.setBrush(grad)
        painter.drawRoundedRect(nub, nub_r, nub_r)

        painter.setPen(txt_c)
        painter.drawText(nub, Qt.AlignmentFlag.AlignCenter, label)


class TriMediaSwitch(QWidget):
    """Animated 3-position Photos / Both / Videos toggle with borderless light-refraction halo."""

    modeChanged = Signal(str)

    _MODES: tuple[MediaFilterMode, ...] = ("photos", "both", "videos")
    _LABELS: dict[MediaFilterMode, str] = {
        "photos": "Photos",
        "both": "Both",
        "videos": "Videos",
    }

    def __init__(
        self,
        theme: ThemeSpec,
        initial: MediaFilterMode = "both",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._theme = theme
        self._mode: MediaFilterMode = initial
        self._pos = float(self._MODES.index(initial))
        self._squish = 0.0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(52)
        self.setMinimumWidth(300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        _, sans, _ = get_font_families()
        self._font = QFont(sans, 12)
        self._font.setWeight(QFont.Weight.Bold)

        self._pos_anim = QVariantAnimation(self)
        self._pos_anim.setDuration(300)
        self._pos_anim.setEasingCurve(QEasingCurve.Type.OutBack)
        self._pos_anim.valueChanged.connect(self._on_pos_changed)

        self._squish_anim = QVariantAnimation(self)
        self._squish_anim.setDuration(260)
        self._squish_anim.setKeyValueAt(0.0, 0.0)
        self._squish_anim.setKeyValueAt(0.35, 1.0)
        self._squish_anim.setKeyValueAt(1.0, 0.0)
        self._squish_anim.valueChanged.connect(self._on_squish_changed)

    def mode(self) -> MediaFilterMode:
        return self._mode

    def set_theme(self, theme: ThemeSpec) -> None:
        self._theme = theme
        self.update()

    def set_mode(self, mode: MediaFilterMode, *, animate: bool = True, emit: bool = False) -> None:
        if mode not in self._MODES:
            return
        target = float(self._MODES.index(mode))
        changed = mode != self._mode
        self._mode = mode

        if animate:
            self._pos_anim.stop()
            self._pos_anim.setStartValue(self._pos)
            self._pos_anim.setEndValue(target)
            self._pos_anim.start()
            self._squish_anim.stop()
            self._squish_anim.start()
        else:
            self._pos = target
            self._squish = 0.0
            self.update()

        if changed and emit:
            self.modeChanged.emit(mode)

    def _on_pos_changed(self, val: float) -> None:
        self._pos = float(val)
        self.update()

    def _on_squish_changed(self, val: float) -> None:
        self._squish = float(val)
        self.update()

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            third = max(1.0, self.width() / 3.0)
            idx = min(2, max(0, int(event.position().x() // third)))
            self.set_mode(self._MODES[idx], animate=True, emit=True)
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(6.0, 6.0, -6.0, -6.0)
        radius = rect.height() / 2.0

        _draw_refraction_halo(painter, rect, radius)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(13, 18, 32, 228))
        painter.drawRoundedRect(rect, radius, radius)

        seg_w = rect.width() / 3.0
        painter.setFont(self._font)
        for idx, mode_key in enumerate(self._MODES):
            zone = QRectF(rect.left() + idx * seg_w, rect.top(), seg_w, rect.height())
            painter.setPen(QColor(self._theme.text_muted))
            painter.drawText(zone, Qt.AlignmentFlag.AlignCenter, self._LABELS[mode_key])

        clamped_pos = max(-0.08, min(2.08, self._pos))
        base_nub_w = seg_w - 6.0
        base_nub_h = rect.height() - 6.0
        stretch_w = base_nub_w + self._squish * 14.0
        squish_h = base_nub_h - self._squish * 5.0

        center_x = rect.left() + (clamped_pos + 0.5) * seg_w
        center_x = max(rect.left() + stretch_w / 2.0 + 3.0, min(rect.right() - stretch_w / 2.0 - 3.0, center_x))
        center_y = rect.center().y()

        nub_rect = QRectF(center_x - stretch_w / 2.0, center_y - squish_h / 2.0, stretch_w, squish_h)
        nub_r = nub_rect.height() / 2.0

        if self._mode == "photos":
            glow_c = QColor("#B44CFF")
            fill_a, fill_b = QColor("#A82BFF"), QColor("#7B12E8")
            text_c = QColor("#FFFFFF")
        elif self._mode == "videos":
            glow_c = QColor("#38BDF8")
            fill_a, fill_b = QColor("#259CE6"), QColor("#6333F5")
            text_c = QColor("#FFFFFF")
        else:
            glow_c = QColor("#FFE100")
            fill_a, fill_b = QColor("#FFE45C"), QColor("#B574F5")
            text_c = QColor("#0B0F19")

        for ex, alpha in ((5.0, 56), (2.4, 102)):
            c = QColor(glow_c)
            c.setAlpha(alpha)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(c)
            painter.drawRoundedRect(nub_rect.adjusted(-ex, -ex, ex, ex), nub_r + ex * 0.5, nub_r + ex * 0.5)

        nub_grad = QLinearGradient(nub_rect.topLeft(), nub_rect.bottomRight())
        nub_grad.setColorAt(0.0, fill_a)
        nub_grad.setColorAt(1.0, fill_b)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(nub_grad)
        painter.drawRoundedRect(nub_rect, nub_r, nub_r)

        painter.setPen(text_c)
        painter.drawText(nub_rect, Qt.AlignmentFlag.AlignCenter, self._LABELS[self._mode])


class BlueFireCheckBox(QWidget):
    """Checkbox that ignites with animated blue lantern fire when toggled on (supports empty label too)."""

    toggled = Signal(bool)

    def __init__(
        self,
        label_text: str,
        theme: ThemeSpec,
        checked: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._label_text = label_text
        self._theme = theme
        self._checked = checked
        self._hovered = False
        self._phase = 0.0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(36)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        if label_text:
            self.setMinimumWidth(152)
        else:
            self.setFixedWidth(36)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        _, sans, _ = get_font_families()
        self._font = QFont(sans, 12)
        self._font.setWeight(QFont.Weight.DemiBold)

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        if checked:
            self._timer.start()

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, checked: bool) -> None:
        self._checked = bool(checked)
        if self._checked and not self._timer.isActive():
            self._timer.start()
        elif not self._checked and self._timer.isActive():
            self._timer.stop()
        self.update()

    def _tick(self) -> None:
        self._phase = (self._phase + 0.16) % (2 * math.pi)
        self.update()

    def enterEvent(self, event) -> None:  # type: ignore[override]
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked)
            self.toggled.emit(self._checked)
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        box_size = 24.0
        bx = 6.0 if not self._label_text else 8.0
        by = (self.height() - box_size) / 2.0
        box = QRectF(bx, by, box_size, box_size)
        cx, cy = box.center().x(), box.center().y()

        if self._checked:
            flick = 0.85 + 0.15 * math.sin(self._phase * 2.3)
            aura = QRadialGradient(QPointF(cx, cy), 18.0)
            aura.setColorAt(0.0, QColor(56, 189, 248, int(195 * flick)))
            aura.setColorAt(0.6, QColor(14, 165, 233, int(92 * flick)))
            aura.setColorAt(1.0, QColor(56, 189, 248, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 18.0, 18.0)

            painter.setBrush(QColor(12, 26, 46, 235))
            painter.drawRoundedRect(box, 6.0, 6.0)

            sway = math.sin(self._phase * 3.1) * 1.5
            outer_flame = QPainterPath()
            outer_flame.moveTo(cx, cy + 7.6)
            outer_flame.cubicTo(cx - 7.0, cy + 3.4, cx - 5.0, cy - 3.6, cx + sway * 0.65, cy - 8.6)
            outer_flame.cubicTo(cx + 5.0, cy - 3.6, cx + 7.0, cy + 3.4, cx, cy + 7.6)
            painter.setBrush(QColor("#38BDF8"))
            painter.drawPath(outer_flame)

            inner_flame = QPainterPath()
            inner_flame.moveTo(cx, cy + 6.4)
            inner_flame.cubicTo(cx - 3.4, cy + 2.8, cx - 2.4, cy - 1.2, cx + sway * 0.3, cy - 4.8)
            inner_flame.cubicTo(cx + 2.4, cy - 1.2, cx + 3.4, cy + 2.8, cx, cy + 6.4)
            painter.setBrush(QColor("#E0F7FF"))
            painter.drawPath(inner_flame)
        else:
            painter.setPen(QPen(QColor(199, 146, 255, 140 if self._hovered else 72), 1.3))
            painter.setBrush(QColor(14, 20, 34, 215))
            painter.drawRoundedRect(box, 6.0, 6.0)

        if self._label_text:
            painter.setFont(self._font)
            text_color = QColor("#7DD3FC") if self._checked else QColor(self._theme.text_secondary)
            painter.setPen(text_color)
            text_rect = QRectF(bx + box_size + 10.0, 0, self.width() - (bx + box_size + 12.0), self.height())
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._label_text)


class MagicPathField(QWidget):
    """Frosted directory/Drive input with eldritch serif yellow title and animated verify swirl."""

    browseClicked = Signal()
    verifyClicked = Signal()
    textChanged = Signal(str)

    def __init__(
        self,
        label_text: str,
        placeholder: str,
        tooltip_text: str,
        theme: ThemeSpec,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._theme = theme
        self._verifying = False
        self._verified_ok: Optional[bool] = None
        self._angle = 0.0
        self._fill_progress = 0.0
        self._hover_t = 0.0
        self.setToolTip(tooltip_text)

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(180)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_val)

        self._swirl_timer = QTimer(self)
        self._swirl_timer.setInterval(24)
        self._swirl_timer.timeout.connect(self._tick_swirl)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 14, 18, 14)
        outer.setSpacing(8)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)

        serif, _, _ = get_font_families()
        self._title_lbl = QLabel(label_text)
        title_font = QFont(serif, 14)
        title_font.setWeight(QFont.Weight.Bold)
        title_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.6)
        self._title_lbl.setFont(title_font)
        self._title_lbl.setStyleSheet(f"color: {theme.accent_gold}; background: transparent;")
        header_row.addWidget(self._title_lbl)

        header_row.addStretch(1)

        self._badge_lbl = QLabel("")
        self._badge_lbl.setStyleSheet(f"color: {theme.text_muted}; font-size: 13px; background: transparent;")
        header_row.addWidget(self._badge_lbl)
        outer.addLayout(header_row)

        input_row = QHBoxLayout()
        input_row.setContentsMargins(0, 0, 0, 0)
        input_row.setSpacing(8)

        self.browse_btn = MagicButton("Browse", theme, variant="subtle", height=38)
        self.browse_btn.setFixedWidth(104)
        self.browse_btn.setToolTip("Pick a local folder from your computer")
        self.browse_btn.clicked.connect(self.browseClicked.emit)
        input_row.addWidget(self.browse_btn)

        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText(placeholder)
        self.line_edit.setFixedHeight(42)
        self.line_edit.setToolTip(tooltip_text)
        self.line_edit.textChanged.connect(self._on_text_edited)
        input_row.addWidget(self.line_edit, stretch=1)

        self.verify_btn = MagicButton("Verify", theme, variant="violet", height=38)
        self.verify_btn.setFixedWidth(98)
        self.verify_btn.setToolTip("Verify that LESI can access this folder or Google Drive link")
        self.verify_btn.clicked.connect(self.verifyClicked.emit)
        input_row.addWidget(self.verify_btn)

        outer.addLayout(input_row)

    def text(self) -> str:
        return self.line_edit.text().strip()

    def set_text(self, value: str) -> None:
        self.line_edit.setText(value)

    def set_theme(self, theme: ThemeSpec) -> None:
        self._theme = theme
        self.browse_btn.set_theme(theme)
        self.verify_btn.set_theme(theme)
        self._title_lbl.setStyleSheet(f"color: {theme.accent_gold}; background: transparent;")
        self.update()

    def _on_text_edited(self, value: str) -> None:
        self._verified_ok = None
        self._badge_lbl.setText("")
        self.textChanged.emit(value)
        self.update()

    def start_verify_animation(self) -> None:
        self._verifying = True
        self._verified_ok = None
        self._fill_progress = 0.0
        self.verify_btn.setEnabled(False)
        self._badge_lbl.setText("✦ Weaving access check…")
        self._badge_lbl.setStyleSheet(f"color: {self._theme.accent_purple_soft}; font-size: 13px; background: transparent;")
        self._swirl_timer.start()
        self.update()

    def finish_verify_animation(self, ok: bool, summary: str = "") -> None:
        self._verifying = False
        self._verified_ok = ok
        self._swirl_timer.stop()
        self.verify_btn.setEnabled(True)
        if ok:
            self._badge_lbl.setText(f"✦ {summary}")
            self._badge_lbl.setStyleSheet(f"color: {self._theme.status_safe}; font-size: 13px; background: transparent;")
        else:
            self._badge_lbl.setText("")
        self.update()

    def _on_hover_val(self, val: float) -> None:
        self._hover_t = float(val)
        self.update()

    def enterEvent(self, event) -> None:  # type: ignore[override]
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()
        super().leaveEvent(event)

    def _tick_swirl(self) -> None:
        self._angle = (self._angle + 8.5) % 360.0
        self._fill_progress = min(1.0, self._fill_progress + 0.035)
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(2.0, 2.0, -2.0, -2.0)
        radius = 16.0
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        base_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        base_grad.setColorAt(0.0, QColor(24, 33, 52, 174))
        base_grad.setColorAt(1.0, QColor(17, 22, 37, 192))
        painter.fillPath(path, base_grad)

        if self._verifying:
            painter.save()
            painter.setClipPath(path)
            fill_w = rect.width() * self._fill_progress
            magic_fill = QLinearGradient(rect.left(), rect.top(), rect.left() + max(40.0, fill_w), rect.bottom())
            magic_fill.setColorAt(0.0, QColor(157, 0, 255, 62))
            magic_fill.setColorAt(0.7, QColor(56, 189, 248, 38))
            magic_fill.setColorAt(1.0, QColor(157, 0, 255, 0))
            painter.fillRect(QRectF(rect.left(), rect.top(), fill_w, rect.height()), magic_fill)
            painter.restore()

            conic = QConicalGradient(rect.center(), -self._angle)
            conic.setColorAt(0.00, QColor(157, 0, 255, 255))
            conic.setColorAt(0.18, QColor(216, 168, 255, 240))
            conic.setColorAt(0.32, QColor(255, 225, 0, 225))
            conic.setColorAt(0.45, QColor(56, 189, 248, 130))
            conic.setColorAt(0.60, QColor(157, 0, 255, 0))
            conic.setColorAt(1.00, QColor(157, 0, 255, 255))

            painter.setPen(QPen(QBrush(conic), 2.8))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
            return

        t = self._hover_t
        if self._verified_ok is True:
            pen_color = _lerp_color(QColor(16, 185, 129, 165), QColor(52, 238, 178, 240), t)
            width = 1.5 + 0.5 * t
        else:
            pen_color = _lerp_color(QColor(135, 154, 194, 58), QColor(140, 186, 255, 175), t)
            width = 1.0 + 0.6 * t

        painter.setPen(QPen(pen_color, width))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)


class FloatingCornerTrigger(QPushButton):
    """Floating bobbing corner icon button (light purple idle -> yellow hover; blue fire when lantern is lit)."""

    def __init__(
        self,
        kind: Literal["cog", "lantern"],
        theme: ThemeSpec,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__("", parent)
        self._kind = kind
        self._theme = theme
        self._lit = False
        self._hovered = False
        self._phase = 0.0 if kind == "cog" else math.pi * 0.65
        self._spin_angle = 0.0
        self.setFixedSize(64, 72)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_theme(self, theme: ThemeSpec) -> None:
        self._theme = theme
        self.update()

    def set_lit(self, lit: bool) -> None:
        self._lit = lit
        self.update()

    def is_lit(self) -> bool:
        return self._lit

    def _tick(self) -> None:
        self._phase = (self._phase + 0.09) % (2 * math.pi)
        if self._kind == "cog" and self._hovered:
            self._spin_angle = (self._spin_angle + 2.4) % 360.0
        self.update()

    def enterEvent(self, event) -> None:  # type: ignore[override]
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        bob_y = math.sin(self._phase) * 3.8
        cx = self.width() / 2.0
        cy = self.height() / 2.0 + bob_y

        if self._kind == "lantern" and self._lit:
            flicker = 0.84 + 0.16 * math.sin(self._phase * 3.7)
            aura = QRadialGradient(QPointF(cx, cy), 30.0)
            aura.setColorAt(0.0, QColor(56, 189, 248, int(205 * flicker)))
            aura.setColorAt(0.55, QColor(14, 165, 233, int(105 * flicker)))
            aura.setColorAt(1.0, QColor(56, 189, 248, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 30.0, 30.0)
        elif self._hovered:
            aura = QRadialGradient(QPointF(cx, cy), 28.0)
            aura.setColorAt(0.0, QColor(255, 225, 0, 145))
            aura.setColorAt(1.0, QColor(255, 225, 0, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 28.0, 28.0)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(22, 20, 42, 218))
        painter.drawEllipse(QPointF(cx, cy), 24.0, 24.0)

        if self._kind == "cog":
            self._paint_cog(painter, cx, cy)
        else:
            self._paint_lantern(painter, cx, cy)

    def _paint_cog(self, painter: QPainter, cx: float, cy: float) -> None:
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(self._spin_angle)

        color = QColor("#FFE100") if self._hovered else QColor("#C792FF")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)

        for i in range(8):
            painter.save()
            painter.rotate(i * 45.0)
            painter.drawRoundedRect(QRectF(-2.8, -14.2, 5.6, 5.4), 1.4, 1.4)
            painter.restore()

        painter.drawEllipse(QPointF(0, 0), 10.2, 10.2)
        painter.setBrush(QColor(22, 20, 42, 242))
        painter.drawEllipse(QPointF(0, 0), 4.9, 4.9)
        painter.restore()

    def _paint_lantern(self, painter: QPainter, cx: float, cy: float) -> None:
        frame_c = QColor("#FFE100") if self._hovered else QColor("#C792FF")
        painter.setPen(QPen(frame_c, 1.6))
        painter.setBrush(Qt.BrushStyle.NoBrush)

        painter.drawArc(QRectF(cx - 4.4, cy - 16.0, 8.8, 6.4), 0, 180 * 16)

        cap = QPainterPath()
        cap.moveTo(cx - 8.2, cy - 9.0)
        cap.lineTo(cx, cy - 13.0)
        cap.lineTo(cx + 8.2, cy - 9.0)
        cap.closeSubpath()
        painter.setBrush(frame_c)
        painter.drawPath(cap)

        chamber = QRectF(cx - 7.0, cy - 8.6, 14.0, 15.4)
        painter.setBrush(QColor(14, 24, 42, 185))
        painter.drawRoundedRect(chamber, 2.5, 2.5)

        if self._lit:
            flick = math.sin(self._phase * 4.5) * 1.4
            outer_flame = QPainterPath()
            outer_flame.moveTo(cx, cy + 5.8)
            outer_flame.cubicTo(cx - 5.6, cy + 2.6, cx - 4.0, cy - 3.6, cx + flick * 0.6, cy - 7.2)
            outer_flame.cubicTo(cx + 4.0, cy - 3.6, cx + 5.6, cy + 2.6, cx, cy + 5.8)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#38BDF8"))
            painter.drawPath(outer_flame)

            inner_flame = QPainterPath()
            inner_flame.moveTo(cx, cy + 4.8)
            inner_flame.cubicTo(cx - 2.6, cy + 2.2, cx - 1.9, cy - 1.2, cx + flick * 0.3, cy - 3.9)
            inner_flame.cubicTo(cx + 1.9, cy - 1.2, cx + 2.6, cy + 2.2, cx, cy + 4.8)
            painter.setBrush(QColor("#E0F7FF"))
            painter.drawPath(inner_flame)

        painter.setPen(QPen(frame_c, 1.4))
        painter.drawLine(QPointF(cx - 7.0, cy - 8.6), QPointF(cx - 7.0, cy + 6.8))
        painter.drawLine(QPointF(cx + 7.0, cy - 8.6), QPointF(cx + 7.0, cy + 6.8))
        painter.setBrush(frame_c)
        painter.drawRoundedRect(QRectF(cx - 8.6, cy + 6.8, 17.2, 3.5), 1.4, 1.4)


class BlinkingEyeTriangle(QWidget):
    """
    Playful golden-yellow mystical triangle with a single eye that blinks
    naturally every few seconds (used as the Uncharted folder icon).
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._openness = 1.0  # 1.0 = fully open, 0.0 = closed
        self._blinking = False
        self._closing = True
        self.setFixedSize(38, 38)
        self.setCursor(Qt.CursorShape.WhatsThisCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(20)
        self._anim_timer.timeout.connect(self._step_blink)

        self._schedule_timer = QTimer(self)
        self._schedule_timer.setSingleShot(True)
        self._schedule_timer.timeout.connect(self._start_blink)
        self._schedule_next_blink()

    def _schedule_next_blink(self) -> None:
        self._schedule_timer.start(random.randint(2600, 5800))

    def _start_blink(self) -> None:
        self._blinking = True
        self._closing = True
        self._anim_timer.start()

    def _step_blink(self) -> None:
        if self._closing:
            self._openness = max(0.0, self._openness - 0.22)
            if self._openness <= 0.0:
                self._closing = False
        else:
            self._openness = min(1.0, self._openness + 0.18)
            if self._openness >= 1.0:
                self._blinking = False
                self._anim_timer.stop()
                self._schedule_next_blink()
        self.update()

    def enterEvent(self, event) -> None:  # type: ignore[override]
        # Give a cheeky quick blink when the user hovers over it
        if not self._blinking:
            self._start_blink()
        super().enterEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = float(self.width()), float(self.height())
        cx, cy = w / 2.0, h / 2.0 + 2.0

        # Soft golden aura behind the triangle
        aura = QRadialGradient(QPointF(cx, cy), 19.0)
        aura.setColorAt(0.0, QColor(255, 224, 66, 95))
        aura.setColorAt(1.0, QColor(255, 224, 66, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(aura)
        painter.drawEllipse(QPointF(cx, cy), 19.0, 19.0)

        # Golden-yellow equilateral triangle body
        tri = QPainterPath()
        tri.moveTo(cx, 4.0)
        tri.lineTo(w - 4.0, h - 5.0)
        tri.lineTo(4.0, h - 5.0)
        tri.closeSubpath()

        grad = QLinearGradient(cx, 4.0, cx, h - 5.0)
        grad.setColorAt(0.0, QColor("#FFF07C"))
        grad.setColorAt(0.55, QColor("#F5CC27"))
        grad.setColorAt(1.0, QColor("#C99712"))

        painter.setPen(QPen(QColor("#FFE97D"), 1.2))
        painter.setBrush(grad)
        painter.drawPath(tri)

        # Subtle brick lines near the bottom of the pyramid
        painter.setPen(QPen(QColor(138, 96, 8, 95), 0.9))
        painter.drawLine(QPointF(8.5, h - 10.0), QPointF(w - 8.5, h - 10.0))
        painter.drawLine(QPointF(cx, h - 10.0), QPointF(cx, h - 5.2))

        # Single mystical eye in the center (squishes vertically when blinking)
        eye_cy = cy + 0.5
        eye_rx = 7.4
        eye_ry = max(0.8, 4.8 * self._openness)

        if self._openness > 0.12:
            eye_path = QPainterPath()
            eye_path.moveTo(cx - eye_rx, eye_cy)
            eye_path.quadTo(cx, eye_cy - eye_ry * 1.65, cx + eye_rx, eye_cy)
            eye_path.quadTo(cx, eye_cy + eye_ry * 1.65, cx - eye_rx, eye_cy)
            eye_path.closeSubpath()

            painter.setPen(QPen(QColor("#1B1408"), 1.2))
            painter.setBrush(QColor("#FFFDF5"))
            painter.drawPath(eye_path)

            # Vertical slit pupil clipped inside the eye
            painter.save()
            painter.setClipPath(eye_path)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#140E1A"))
            painter.drawEllipse(QPointF(cx, eye_cy), 1.6, max(1.2, eye_ry * 0.92))
            painter.restore()
        else:
            # Closed eyelid line during the blink
            painter.setPen(QPen(QColor("#1B1408"), 1.5))
            painter.drawLine(QPointF(cx - eye_rx, eye_cy), QPointF(cx + eye_rx, eye_cy))


class RedFlameIndicator(QWidget):
    """
    Subtle flickering crimson-orange flame placed next to an invalid field label.
    Hovering over the flame displays the validation error in a tooltip.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._phase = 0.0
        self.setFixedSize(22, 24)
        self.setCursor(Qt.CursorShape.WhatsThisCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self.hide()

    def set_error(self, error_text: Optional[str]) -> None:
        if error_text:
            self.setToolTip(error_text)
            self.show()
            if not self._timer.isActive():
                self._timer.start()
        else:
            self.setToolTip("")
            self.hide()
            if self._timer.isActive():
                self._timer.stop()

    def _tick(self) -> None:
        self._phase = (self._phase + 0.20) % (2 * math.pi)
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        cx = self.width() / 2.0
        cy = self.height() / 2.0 + 1.0
        flick = 0.85 + 0.15 * math.sin(self._phase * 2.5)
        sway = math.sin(self._phase * 3.1) * 1.4

        # Soft crimson glow
        aura = QRadialGradient(QPointF(cx, cy), 11.5)
        aura.setColorAt(0.0, QColor(255, 68, 56, int(195 * flick)))
        aura.setColorAt(1.0, QColor(239, 68, 68, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(aura)
        painter.drawEllipse(QPointF(cx, cy), 11.5, 11.5)

        # Outer crimson-orange flame
        outer = QPainterPath()
        outer.moveTo(cx, cy + 7.5)
        outer.cubicTo(cx - 6.4, cy + 3.5, cx - 4.8, cy - 3.2, cx + sway * 0.65, cy - 8.5)
        outer.cubicTo(cx + 4.8, cy - 3.2, cx + 6.4, cy + 3.5, cx, cy + 7.5)
        painter.setBrush(QColor("#EF4444"))
        painter.drawPath(outer)

        # Inner bright ember core
        inner = QPainterPath()
        inner.moveTo(cx, cy + 6.0)
        inner.cubicTo(cx - 3.0, cy + 2.6, cx - 2.2, cy - 1.0, cx + sway * 0.3, cy - 4.4)
        inner.cubicTo(cx + 2.2, cy - 1.0, cx + 3.0, cy + 2.6, cx, cy + 6.0)
        painter.setBrush(QColor("#FDE047"))
        painter.drawPath(inner)


class _SmoothScrollFilter(QObject):
    """60 FPS velocity-adaptive wheel-scroll controller for any QScrollArea or QTextBrowser."""

    def __init__(self, area: QAbstractScrollArea) -> None:
        super().__init__(area)
        self._area = area
        self._current = 0.0
        self._target = 0.0
        self._last_wheel_ts = 0.0
        self._last_dir = 0.0

        self._timer = QTimer(self)
        self._timer.setInterval(16)  # ~60 FPS
        self._timer.timeout.connect(self._tick)

        bar = area.verticalScrollBar()
        bar.sliderPressed.connect(self._stop_anim)
        area.viewport().installEventFilter(self)

    def _stop_anim(self) -> None:
        self._timer.stop()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # type: ignore[override]
        if event.type() == QEvent.Type.Wheel and watched is self._area.viewport():
            bar = self._area.verticalScrollBar()
            if bar.maximum() <= bar.minimum():
                return False

            pixel_y = event.pixelDelta().y()  # type: ignore[attr-defined]
            angle_y = event.angleDelta().y()  # type: ignore[attr-defined]

            if pixel_y != 0:
                base_px = float(pixel_y) * 0.90
            elif angle_y != 0:
                base_px = float(angle_y) * 0.60  # Gentle ~72 px base when scrolling slowly
            else:
                return False

            # Velocity-based acceleration: 1.0x when scrolling slowly, up to ~3.2x on fast flicks
            now = time.monotonic()
            dt = now - self._last_wheel_ts
            self._last_wheel_ts = now

            direction = 1.0 if base_px > 0 else -1.0
            if direction != self._last_dir or dt > 0.24:
                accel = 1.0
            else:
                speed = max(0.0, min(1.0, (0.24 - dt) / 0.20))
                accel = 1.0 + 2.2 * (speed ** 1.25)
            self._last_dir = direction

            delta_px = base_px * accel

            if not self._timer.isActive():
                self._current = float(bar.value())
                self._target = float(bar.value())

            self._target = max(
                float(bar.minimum()),
                min(float(bar.maximum()), self._target - delta_px),
            )
            if not self._timer.isActive():
                self._timer.start()
            return True
        return False

    def _tick(self) -> None:
        bar = self._area.verticalScrollBar()
        diff = self._target - self._current
        if abs(diff) < 0.6:
            self._current = self._target
            bar.setValue(int(round(self._target)))
            self._timer.stop()
            return
        self._current += diff * 0.28
        bar.setValue(int(round(self._current)))


def enable_smooth_scroll(area: QAbstractScrollArea) -> None:
    """Attach smooth eased wheel scrolling to a QScrollArea or QTextBrowser."""
    area.setProperty("_lesi_smooth_scroll", _SmoothScrollFilter(area))
