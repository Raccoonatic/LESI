# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    widgets.py                                     ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:16:14 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 21:11:18 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import math
from typing import Literal, Optional

from PySide6.QtCore import (
    QEasingCurve,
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
    """Translucent frosted-glass panel with smooth rounded corners and subtle specular sheen."""

    def __init__(
        self,
        theme: ThemeSpec,
        *,
        radius: int = 16,
        strong: bool = False,
        border_override: Optional[str] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._theme = theme
        self._radius = radius
        self._strong = strong
        self._border_override = border_override
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def set_theme(self, theme: ThemeSpec) -> None:
        self._theme = theme
        self.update()

    def set_border_override(self, color: Optional[str]) -> None:
        self._border_override = color
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)

        fill = QLinearGradient(rect.topLeft(), rect.bottomRight())
        if self._strong:
            fill.setColorAt(0.0, QColor(24, 32, 50, 236))
            fill.setColorAt(1.0, QColor(17, 21, 36, 242))
        else:
            fill.setColorAt(0.0, QColor(26, 35, 55, 172))
            fill.setColorAt(1.0, QColor(18, 22, 38, 190))
        painter.fillPath(path, fill)

        sheen_rect = QRectF(rect.left() + 1, rect.top() + 1, rect.width() - 2, rect.height() * 0.42)
        sheen = QLinearGradient(sheen_rect.topLeft(), sheen_rect.bottomLeft())
        sheen.setColorAt(0.0, QColor(255, 255, 255, 22))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.save()
        painter.setClipPath(path)
        painter.fillRect(sheen_rect, sheen)
        painter.restore()

        if self._border_override:
            border_color = QColor(self._border_override)
            border_width = 1.6
        else:
            border_color = QColor(140, 160, 200, 56)
            border_width = 1.0
        painter.setPen(QPen(border_color, border_width))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)


class MagicButton(QPushButton):
    """
    Borderless stylish button that rests in a calm desaturated tone and blooms
    into a bright near-neon magical glow when hovered (no outline).
    """

    def __init__(
        self,
        text: str,
        theme: ThemeSpec,
        *,
        variant: Literal["violet", "aquamarine", "magenta", "subtle"] = "violet",
        height: int = 42,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(text, parent)
        self._theme = theme
        self._variant = variant
        self._hover_t = 0.0
        self._pressed = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(height + 12)  # Room for unclipped neon aura
        self.setMinimumWidth(90)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        _, sans, _ = get_font_families()
        font = QFont(sans, 11)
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
        btn_rect = QRectF(self.rect()).adjusted(pad, pad, -pad, -pad)
        if self._pressed and self.isEnabled():
            btn_rect.adjust(1.0, 1.0, -1.0, -1.0)
        radius = 12.0

        # Soft neon bloom on hover — zero hard outline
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
        painter.setFont(self.font())
        painter.drawText(btn_rect, Qt.AlignmentFlag.AlignCenter, self.text())


class AiutoButton(QPushButton):
    """
    Mysterious opaque warm-orange 'Aiuto' button at the bottom of Settings.
    On hover, transforms into a super shiny bright neon-purple button AND visibly grows larger!
    """

    def __init__(self, theme: ThemeSpec, parent: Optional[QWidget] = None) -> None:
        super().__init__("Aiuto", parent)
        self._theme = theme
        self._hover_t = 0.0
        self._pressed = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        # Fixed generous box so the button smoothly expands inside without jolting layout
        self.setFixedSize(196, 62)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setToolTip("Open the LESI Help & Google Drive Setup Grimoire (FAQ)")

        serif, _, _ = get_font_families()
        self._base_font_family = serif

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(240)
        self._anim.setEasingCurve(QEasingCurve.Type.OutBack)
        self._anim.valueChanged.connect(self._on_val)

    def _on_val(self, val: float) -> None:
        self._hover_t = float(val)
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

        t = max(0.0, min(1.2, self._hover_t))
        t_color = max(0.0, min(1.0, t))

        # Smoothly grows wider and taller on hover!
        rest_w, rest_h = 132.0, 38.0
        grow_w = rest_w + 34.0 * t
        grow_h = rest_h + 10.0 * t
        if self._pressed:
            grow_w -= 3.0
            grow_h -= 2.0

        cx, cy = self.width() / 2.0, self.height() / 2.0
        rect = QRectF(cx - grow_w / 2.0, cy - grow_h / 2.0, grow_w, grow_h)
        radius = rect.height() / 2.0

        # Intense super-shiny neon purple aura on hover
        if t_color > 0.02:
            for ex, alpha in ((9.0, 42), (5.5, 88), (2.5, 145)):
                c = QColor(196, 56, 255, int(alpha * t_color))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(c)
                painter.drawRoundedRect(rect.adjusted(-ex, -ex, ex, ex), radius + ex * 0.4, radius + ex * 0.4)

        # Mysterious opaque muted-amber orange -> electric neon purple
        c_top = _lerp_color(QColor("#B6571A"), QColor("#CE42FF"), t_color)
        c_bot = _lerp_color(QColor("#80350D"), QColor("#8D00FF"), t_color)

        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0.0, c_top)
        grad.setColorAt(1.0, c_bot)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawRoundedRect(rect, radius, radius)

        # Glossy sheen across the top half when hovered
        if t_color > 0.05:
            sheen = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.center().y()))
            sheen.setColorAt(0.0, QColor(255, 255, 255, int(130 * t_color)))
            sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
            clip = QPainterPath()
            clip.addRoundedRect(rect, radius, radius)
            painter.save()
            painter.setClipPath(clip)
            painter.fillRect(QRectF(rect.left(), rect.top(), rect.width(), rect.height() * 0.48), sheen)
            painter.restore()

        font = QFont(self._base_font_family, int(12 + 2.5 * t_color))
        font.setWeight(QFont.Weight.Bold)
        font.setItalic(True)
        painter.setFont(font)
        painter.setPen(_lerp_color(QColor("#FFE6B8"), QColor("#FFFFFF"), t_color))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "✦  Aiuto  ✦" if t_color > 0.35 else "Aiuto")


class BannerTitleWidget(QWidget):
    """
    Top-center 'LESI' banner title built from transparent L.png, E.png, S.png, I.png (no dots).
    Floats in a gentle continuous wave, reacts playfully to mouse proximity, and opens About on click.
    """

    clicked = Signal()

    def __init__(self, theme: ThemeSpec, assets: AssetManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._theme = theme
        self._assets = assets
        self._phase = 0.0
        self._mouse_pos: Optional[QPointF] = None
        self._letter_height = 66
        self._pixmaps = [assets.banner_letter(ch, self._letter_height) for ch in ("L", "E", "S", "I")]

        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Click to view About LESI")
        self.setFixedHeight(96)
        self.setMinimumWidth(290)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._timer = QTimer(self)
        self._timer.setInterval(26)  # ~38 FPS fluid wave
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self) -> None:
        self._phase = (self._phase + 0.075) % (2 * math.pi)
        self.update()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        self._mouse_pos = event.position()
        self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self._mouse_pos = None
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        letters = ("L", "E", "S", "I")
        spacing = 14.0
        widths = [
            float(p.width()) if p is not None else 44.0
            for p in self._pixmaps
        ]
        total_w = sum(widths) + spacing * (len(letters) - 1)
        cur_x = (self.width() - total_w) / 2.0
        base_cy = self.height() / 2.0

        serif, _, _ = get_font_families()

        for idx, (ch, pix, lw) in enumerate(zip(letters, self._pixmaps, widths)):
            cx = cur_x + lw / 2.0
            # Gentle ocean-like wave offset across L -> E -> S -> I
            wave_y = math.sin(self._phase - idx * 0.85) * 4.8

            # Interactive mouse reaction: nearby letter rises, scales up slightly, and glows
            lift = 0.0
            scale = 1.0
            tilt = 0.0
            glow_strength = 0.0
            if self._mouse_pos is not None:
                dx = cx - self._mouse_pos.x()
                dy = (base_cy + wave_y) - self._mouse_pos.y()
                dist = math.hypot(dx, dy)
                if dist < 115.0:
                    prox = 1.0 - (dist / 115.0)
                    ease = prox * prox
                    lift = -10.5 * ease
                    scale = 1.0 + 0.13 * ease
                    tilt = max(-7.0, min(7.0, dx * 0.08 * ease))
                    glow_strength = ease

            cy = base_cy + wave_y + lift

            if glow_strength > 0.03:
                aura = QRadialGradient(QPointF(cx, cy), 42.0)
                aura.setColorAt(0.0, QColor(255, 225, 0, int(115 * glow_strength)))
                aura.setColorAt(0.55, QColor(175, 65, 255, int(90 * glow_strength)))
                aura.setColorAt(1.0, QColor(157, 0, 255, 0))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(aura)
                painter.drawEllipse(QPointF(cx, cy), 42.0, 42.0)

            painter.save()
            painter.translate(cx, cy)
            painter.rotate(tilt)
            painter.scale(scale, scale)

            if pix is not None:
                painter.drawPixmap(int(-pix.width() / 2), int(-pix.height() / 2), pix)
            else:
                # Fallback ornate serif letter if PNG hasn't been extracted yet
                font = QFont(serif, 36)
                font.setWeight(QFont.Weight.Bold)
                painter.setFont(font)
                painter.setPen(QColor(self._theme.accent_gold))
                painter.drawText(QRectF(-28, -32, 56, 64), Qt.AlignmentFlag.AlignCenter, ch)

            painter.restore()
            cur_x += lw + spacing


class CopyMoveSwitch(QWidget):
    """
    Animated 2-position squish-and-snap toggle for Copy vs Move,
    matching the tactile feel of the Photos / Both / Videos switch.
    """

    modeChanged = Signal(object)  # Emits OperationMode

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
        self.setFixedSize(244, 44)

        _, sans, _ = get_font_families()
        self._font = QFont(sans, 11)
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

        rect = QRectF(self.rect()).adjusted(2.0, 3.0, -2.0, -3.0)
        radius = rect.height() / 2.0

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(13, 18, 30, 220))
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
            fa, fb = QColor("#18BFA8"), QColor("#1D7DA8")
            txt_c = QColor("#061C1B")
            label = "Copy"
        else:
            glow_c = QColor("#FF4593")
            fa, fb = QColor("#FF3888"), QColor("#B4186B")
            txt_c = QColor("#FFFFFF")
            label = "Move"

        for ex, alpha in ((4.5, 52), (2.2, 100)):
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
    """Animated 3-position toggle switch (Photos — Both — Videos) with glowing squish-and-snap nub."""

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
        self.setFixedHeight(44)
        self.setMinimumWidth(280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        _, sans, _ = get_font_families()
        self._font = QFont(sans, 11)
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

        rect = QRectF(self.rect()).adjusted(2.0, 3.0, -2.0, -3.0)
        radius = rect.height() / 2.0

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(13, 18, 30, 220))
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

        for ex, alpha in ((4.5, 55), (2.2, 100)):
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
    """Custom checkbox that ignites with animated blue lantern fire when toggled on."""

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
        self.setFixedHeight(34)
        self.setMinimumWidth(148)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        _, sans, _ = get_font_families()
        self._font = QFont(sans, 11)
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

        box_size = 22.0
        bx = 10.0
        by = (self.height() - box_size) / 2.0
        box = QRectF(bx, by, box_size, box_size)
        cx, cy = box.center().x(), box.center().y()

        if self._checked:
            flick = 0.85 + 0.15 * math.sin(self._phase * 2.3)
            # Soft blue fire aura
            aura = QRadialGradient(QPointF(cx, cy), 17.5)
            aura.setColorAt(0.0, QColor(56, 189, 248, int(190 * flick)))
            aura.setColorAt(0.6, QColor(14, 165, 233, int(90 * flick)))
            aura.setColorAt(1.0, QColor(56, 189, 248, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 17.5, 17.5)

            painter.setBrush(QColor(12, 26, 46, 235))
            painter.drawRoundedRect(box, 6.0, 6.0)

            # Animated blue fire tongue inside the box (matches Lantern!)
            sway = math.sin(self._phase * 3.1) * 1.5
            outer_flame = QPainterPath()
            outer_flame.moveTo(cx, cy + 7.2)
            outer_flame.cubicTo(cx - 6.8, cy + 3.2, cx - 4.8, cy - 3.6, cx + sway * 0.65, cy - 8.2)
            outer_flame.cubicTo(cx + 4.8, cy - 3.6, cx + 6.8, cy + 3.2, cx, cy + 7.2)
            painter.setBrush(QColor("#38BDF8"))
            painter.drawPath(outer_flame)

            inner_flame = QPainterPath()
            inner_flame.moveTo(cx, cy + 6.0)
            inner_flame.cubicTo(cx - 3.2, cy + 2.6, cx - 2.3, cy - 1.2, cx + sway * 0.3, cy - 4.5)
            inner_flame.cubicTo(cx + 2.3, cy - 1.2, cx + 3.2, cy + 2.6, cx, cy + 6.0)
            painter.setBrush(QColor("#E0F7FF"))
            painter.drawPath(inner_flame)
        else:
            painter.setPen(QPen(QColor(199, 146, 255, 130 if self._hovered else 70), 1.3))
            painter.setBrush(QColor(14, 20, 34, 210))
            painter.drawRoundedRect(box, 6.0, 6.0)

        painter.setFont(self._font)
        text_color = QColor("#7DD3FC") if self._checked else QColor(self._theme.text_secondary)
        painter.setPen(text_color)
        text_rect = QRectF(bx + box_size + 10.0, 0, self.width() - (bx + box_size + 12.0), self.height())
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._label_text)


class MagicPathField(QWidget):
    """Frosted directory/Drive input with serif title, Browse/Verify buttons, and verify swirl."""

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
        self.setToolTip(tooltip_text)

        self._swirl_timer = QTimer(self)
        self._swirl_timer.setInterval(24)
        self._swirl_timer.timeout.connect(self._tick_swirl)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 13, 16, 13)
        outer.setSpacing(7)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)

        serif, _, _ = get_font_families()
        self._title_lbl = QLabel(label_text)
        title_font = QFont(serif, 12)
        title_font.setWeight(QFont.Weight.Bold)
        title_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.6)
        self._title_lbl.setFont(title_font)
        self._title_lbl.setStyleSheet(f"color: {theme.accent_gold}; background: transparent;")
        header_row.addWidget(self._title_lbl)

        header_row.addStretch(1)

        self._badge_lbl = QLabel("")
        self._badge_lbl.setStyleSheet(f"color: {theme.text_muted}; font-size: 12px; background: transparent;")
        header_row.addWidget(self._badge_lbl)
        outer.addLayout(header_row)

        input_row = QHBoxLayout()
        input_row.setContentsMargins(0, 0, 0, 0)
        input_row.setSpacing(8)

        self.browse_btn = MagicButton("Browse", theme, variant="subtle", height=36)
        self.browse_btn.setFixedWidth(98)
        self.browse_btn.setToolTip("Pick a local folder from your computer")
        self.browse_btn.clicked.connect(self.browseClicked.emit)
        input_row.addWidget(self.browse_btn)

        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText(placeholder)
        self.line_edit.setFixedHeight(40)
        self.line_edit.setToolTip(tooltip_text)
        self.line_edit.textChanged.connect(self._on_text_edited)
        input_row.addWidget(self.line_edit, stretch=1)

        self.verify_btn = MagicButton("Verify", theme, variant="violet", height=36)
        self.verify_btn.setFixedWidth(94)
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
        self._badge_lbl.setStyleSheet(f"color: {self._theme.accent_purple_soft}; font-size: 12px; background: transparent;")
        self._swirl_timer.start()
        self.update()

    def finish_verify_animation(self, ok: bool, summary: str = "") -> None:
        self._verifying = False
        self._verified_ok = ok
        self._swirl_timer.stop()
        self.verify_btn.setEnabled(True)
        if ok:
            self._badge_lbl.setText(f"✦ {summary}")
            self._badge_lbl.setStyleSheet(f"color: {self._theme.status_safe}; font-size: 12px; background: transparent;")
        else:
            self._badge_lbl.setText("")
        self.update()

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

        if self._verified_ok is True:
            pen_color = QColor(16, 185, 129, 165)
            width = 1.5
        else:
            pen_color = QColor(135, 154, 194, 58)
            width = 1.0

        painter.setPen(QPen(pen_color, width))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)


class FloatingCornerTrigger(QPushButton):
    """
    Floating bobbing corner icon button (borderless medallion):
      - 'cog': idle LIGHT PURPLE (#C792FF) -> hover BRIGHT YELLOW (#FFE100)
      - 'lantern': idle LIGHT PURPLE (#C792FF) frame -> lights up in BLUE FIRE on unread alerts
    """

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
        self.setFixedSize(62, 70)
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
            aura = QRadialGradient(QPointF(cx, cy), 29.0)
            aura.setColorAt(0.0, QColor(56, 189, 248, int(205 * flicker)))
            aura.setColorAt(0.55, QColor(14, 165, 233, int(105 * flicker)))
            aura.setColorAt(1.0, QColor(56, 189, 248, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 29.0, 29.0)
        elif self._hovered:
            aura = QRadialGradient(QPointF(cx, cy), 27.0)
            aura.setColorAt(0.0, QColor(255, 225, 0, 145))
            aura.setColorAt(1.0, QColor(255, 225, 0, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 27.0, 27.0)

        # Borderless frosted circle
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(18, 24, 38, 215))
        painter.drawEllipse(QPointF(cx, cy), 23.0, 23.0)

        if self._kind == "cog":
            self._paint_cog(painter, cx, cy)
        else:
            self._paint_lantern(painter, cx, cy)

    def _paint_cog(self, painter: QPainter, cx: float, cy: float) -> None:
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(self._spin_angle)

        # Inverted palette: Idle = light purple, Hover = bright luminous yellow!
        color = QColor("#FFE100") if self._hovered else QColor("#C792FF")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)

        for i in range(8):
            painter.save()
            painter.rotate(i * 45.0)
            painter.drawRoundedRect(QRectF(-2.7, -13.8, 5.4, 5.2), 1.4, 1.4)
            painter.restore()

        painter.drawEllipse(QPointF(0, 0), 10.0, 10.0)
        painter.setBrush(QColor(18, 24, 38, 242))
        painter.drawEllipse(QPointF(0, 0), 4.8, 4.8)
        painter.restore()

    def _paint_lantern(self, painter: QPainter, cx: float, cy: float) -> None:
        # Matching light purple idle frame; bright yellow trim on hover
        frame_c = QColor("#FFE100") if self._hovered else QColor("#C792FF")
        painter.setPen(QPen(frame_c, 1.6))
        painter.setBrush(Qt.BrushStyle.NoBrush)

        painter.drawArc(QRectF(cx - 4.2, cy - 15.6, 8.4, 6.2), 0, 180 * 16)

        cap = QPainterPath()
        cap.moveTo(cx - 8.0, cy - 8.8)
        cap.lineTo(cx, cy - 12.6)
        cap.lineTo(cx + 8.0, cy - 8.8)
        cap.closeSubpath()
        painter.setBrush(frame_c)
        painter.drawPath(cap)

        chamber = QRectF(cx - 6.8, cy - 8.4, 13.6, 15.0)
        painter.setBrush(QColor(14, 24, 42, 185))
        painter.drawRoundedRect(chamber, 2.5, 2.5)

        if self._lit:
            flick = math.sin(self._phase * 4.5) * 1.4
            outer_flame = QPainterPath()
            outer_flame.moveTo(cx, cy + 5.6)
            outer_flame.cubicTo(cx - 5.4, cy + 2.6, cx - 4.0, cy - 3.6, cx + flick * 0.6, cy - 7.0)
            outer_flame.cubicTo(cx + 4.0, cy - 3.6, cx + 5.4, cy + 2.6, cx, cy + 5.6)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#38BDF8"))
            painter.drawPath(outer_flame)

            inner_flame = QPainterPath()
            inner_flame.moveTo(cx, cy + 4.6)
            inner_flame.cubicTo(cx - 2.5, cy + 2.2, cx - 1.9, cy - 1.2, cx + flick * 0.3, cy - 3.8)
            inner_flame.cubicTo(cx + 1.9, cy - 1.2, cx + 2.5, cy + 2.2, cx, cy + 4.6)
            painter.setBrush(QColor("#E0F7FF"))
            painter.drawPath(inner_flame)

        painter.setPen(QPen(frame_c, 1.4))
        painter.drawLine(QPointF(cx - 6.8, cy - 8.4), QPointF(cx - 6.8, cy + 6.6))
        painter.drawLine(QPointF(cx + 6.8, cy - 8.4), QPointF(cx + 6.8, cy + 6.6))
        painter.setBrush(frame_c)
        painter.drawRoundedRect(QRectF(cx - 8.4, cy + 6.6, 16.8, 3.4), 1.4, 1.4)
