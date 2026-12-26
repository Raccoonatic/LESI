# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    widgets.py                                     ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:16:14 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:31:10 by Mapache            ▒ ░██  ██░ ▒           #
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

from ui.assets import MediaFilterMode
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
    """Translucent frosted-glass panel with smooth rounded corners and subtle specular rim."""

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

        # Frosted dark-slate glass gradient
        fill = QLinearGradient(rect.topLeft(), rect.bottomRight())
        if self._strong:
            fill.setColorAt(0.0, QColor(24, 32, 50, 232))
            fill.setColorAt(1.0, QColor(17, 21, 36, 238))
        else:
            fill.setColorAt(0.0, QColor(26, 35, 55, 168))
            fill.setColorAt(1.0, QColor(18, 22, 38, 186))
        painter.fillPath(path, fill)

        # Subtle frosted glass top highlight sheen
        sheen_rect = QRectF(rect.left() + 1, rect.top() + 1, rect.width() - 2, rect.height() * 0.42)
        sheen = QLinearGradient(sheen_rect.topLeft(), sheen_rect.bottomLeft())
        sheen.setColorAt(0.0, QColor(255, 255, 255, 24))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.save()
        painter.setClipPath(path)
        painter.fillRect(sheen_rect, sheen)
        painter.restore()

        # Crisp border rim
        if self._border_override:
            border_color = QColor(self._border_override)
            border_width = 1.6
        else:
            border_color = QColor(140, 160, 200, 62)
            border_width = 1.1
        painter.setPen(QPen(border_color, border_width))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)


class MagicButton(QPushButton):
    """
    Stylish button that rests in a calm desaturated tone and smoothly blooms
    into a bright near-neon magical glow when hovered.
    """

    def __init__(
        self,
        text: str,
        theme: ThemeSpec,
        *,
        variant: Literal["violet", "aquamarine", "magenta", "subtle"] = "violet",
        height: int = 40,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(text, parent)
        self._theme = theme
        self._variant = variant
        self._hover_t = 0.0
        self._pressed = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(height + 10)  # Extra 5px margin top/bottom for unclipped neon aura
        self.setMinimumWidth(84)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        _, sans, _ = get_font_families()
        font = QFont(sans, 10)
        font.setWeight(QFont.Weight.DemiBold)
        self.setFont(font)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(210)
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
        pad = 5.0
        btn_rect = QRectF(self.rect()).adjusted(pad, pad, -pad, -pad)
        if self._pressed and self.isEnabled():
            btn_rect.adjust(1.0, 1.0, -1.0, -1.0)
        radius = 11.0

        # Multi-ring neon aura on hover (no clipping artifacts)
        if t > 0.02 and self.isEnabled():
            glow_base = QColor(pal.hover_glow)
            for expand, alpha_mult in ((4.5, 0.16), (2.5, 0.28), (1.0, 0.42)):
                c = QColor(glow_base)
                c.setAlpha(int(255 * alpha_mult * t))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(c)
                painter.drawRoundedRect(
                    btn_rect.adjusted(-expand, -expand, expand, expand),
                    radius + expand * 0.6,
                    radius + expand * 0.6,
                )

        bg_color = _lerp_color(QColor(pal.rest_bg), QColor(pal.hover_bg), t)
        border_color = _lerp_color(QColor(pal.rest_border), QColor(pal.hover_border), t)
        text_color = _lerp_color(QColor(pal.rest_text), QColor(pal.hover_text), t)

        if not self.isEnabled():
            bg_color.setAlpha(120)
            border_color.setAlpha(70)
            text_color = QColor(self._theme.text_muted)

        grad = QLinearGradient(btn_rect.topLeft(), btn_rect.bottomLeft())
        grad.setColorAt(0.0, bg_color.lighter(112 if t > 0.3 else 106))
        grad.setColorAt(1.0, bg_color.darker(108))

        painter.setPen(QPen(border_color, 1.3 + 0.5 * t))
        painter.setBrush(grad)
        painter.drawRoundedRect(btn_rect, radius, radius)

        painter.setPen(text_color)
        painter.setFont(self.font())
        painter.drawText(btn_rect, Qt.AlignmentFlag.AlignCenter, self.text())


class TriMediaSwitch(QWidget):
    """
    Animated 3-position toggle switch (Photos — Both — Videos).
    The bright glowing nub squishes while moving and snaps into place with overshoot.
    """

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
        self.setFixedHeight(42)
        self.setMinimumWidth(248)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        _, sans, _ = get_font_families()
        self._font = QFont(sans, 10)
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

        # Track background (deep frosted pill)
        painter.setPen(QPen(QColor(130, 148, 184, 72), 1.2))
        painter.setBrush(QColor(13, 18, 30, 210))
        painter.drawRoundedRect(rect, radius, radius)

        seg_w = rect.width() / 3.0

        # Subtle resting labels in the 3 zones
        painter.setFont(self._font)
        for idx, mode_key in enumerate(self._MODES):
            zone = QRectF(rect.left() + idx * seg_w, rect.top(), seg_w, rect.height())
            painter.setPen(QColor(self._theme.text_muted))
            painter.drawText(zone, Qt.AlignmentFlag.AlignCenter, self._LABELS[mode_key])

        # Animated glowing nub with elastic squish (stretches wider & slightly shorter mid-flight)
        clamped_pos = max(-0.08, min(2.08, self._pos))
        base_nub_w = seg_w - 6.0
        base_nub_h = rect.height() - 6.0
        stretch_w = base_nub_w + self._squish * 14.0
        squish_h = base_nub_h - self._squish * 5.0

        center_x = rect.left() + (clamped_pos + 0.5) * seg_w
        center_x = max(rect.left() + stretch_w / 2.0 + 3.0, min(rect.right() - stretch_w / 2.0 - 3.0, center_x))
        center_y = rect.center().y()

        nub_rect = QRectF(
            center_x - stretch_w / 2.0,
            center_y - squish_h / 2.0,
            stretch_w,
            squish_h,
        )
        nub_r = nub_rect.height() / 2.0

        # Color flare shifts gracefully across Photos (violet) -> Both (ochre/gold-lilac) -> Videos (electric blue-violet)
        if self._mode == "photos":
            glow_c = QColor("#B44CFF")
            fill_a, fill_b = QColor("#A82BFF"), QColor("#7B12E8")
            text_c = QColor("#FFFFFF")
        elif self._mode == "videos":
            glow_c = QColor("#38BDF8")
            fill_a, fill_b = QColor("#259CE6"), QColor("#6333F5")
            text_c = QColor("#FFFFFF")
        else:
            glow_c = QColor("#E8C97E")
            fill_a, fill_b = QColor("#D8B669"), QColor("#9C6FE4")
            text_c = QColor("#0B0F19")

        # Bright nub aura
        for ex, alpha in ((4.0, 52), (2.0, 95)):
            c = QColor(glow_c)
            c.setAlpha(alpha)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(c)
            painter.drawRoundedRect(nub_rect.adjusted(-ex, -ex, ex, ex), nub_r + ex * 0.5, nub_r + ex * 0.5)

        nub_grad = QLinearGradient(nub_rect.topLeft(), nub_rect.bottomRight())
        nub_grad.setColorAt(0.0, fill_a)
        nub_grad.setColorAt(1.0, fill_b)
        painter.setPen(QPen(QColor(255, 255, 255, 165), 1.1))
        painter.setBrush(nub_grad)
        painter.drawRoundedRect(nub_rect, nub_r, nub_r)

        painter.setPen(text_c)
        painter.drawText(nub_rect, Qt.AlignmentFlag.AlignCenter, self._LABELS[self._mode])


class MagicPathField(QWidget):
    """
    Frosted directory/Drive input with Browse + Verify buttons and an animated
    magical swirl that traces around the field while verifying access.
    """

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
        self._swirl_timer.setInterval(24)  # ~42 FPS smooth swirl
        self._swirl_timer.timeout.connect(self._tick_swirl)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(6)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)

        _, sans, _ = get_font_families()
        self._title_lbl = QLabel(label_text)
        title_font = QFont(sans, 9)
        title_font.setWeight(QFont.Weight.Bold)
        title_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3)
        self._title_lbl.setFont(title_font)
        self._title_lbl.setStyleSheet(f"color: {theme.accent_ochre}; background: transparent;")
        header_row.addWidget(self._title_lbl)

        header_row.addStretch(1)

        self._badge_lbl = QLabel("")
        self._badge_lbl.setStyleSheet(f"color: {theme.text_muted}; font-size: 11px; background: transparent;")
        header_row.addWidget(self._badge_lbl)
        outer.addLayout(header_row)

        input_row = QHBoxLayout()
        input_row.setContentsMargins(0, 0, 0, 0)
        input_row.setSpacing(8)

        self.browse_btn = MagicButton("Browse", theme, variant="subtle", height=34)
        self.browse_btn.setFixedWidth(92)
        self.browse_btn.setToolTip("Pick a local folder from your computer")
        self.browse_btn.clicked.connect(self.browseClicked.emit)
        input_row.addWidget(self.browse_btn)

        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText(placeholder)
        self.line_edit.setFixedHeight(38)
        self.line_edit.setToolTip(tooltip_text)
        self.line_edit.textChanged.connect(self._on_text_edited)
        input_row.addWidget(self.line_edit, stretch=1)

        self.verify_btn = MagicButton("Verify", theme, variant="violet", height=34)
        self.verify_btn.setFixedWidth(88)
        self.verify_btn.setToolTip("Check that LESI can access this folder or Google Drive link")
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
        self._title_lbl.setStyleSheet(f"color: {theme.accent_ochre}; background: transparent;")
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
        self._badge_lbl.setStyleSheet(f"color: {self._theme.accent_purple_soft}; font-size: 11px; background: transparent;")
        self._swirl_timer.start()
        self.update()

    def finish_verify_animation(self, ok: bool, summary: str = "") -> None:
        self._verifying = False
        self._verified_ok = ok
        self._swirl_timer.stop()
        self.verify_btn.setEnabled(True)
        if ok:
            self._badge_lbl.setText(f"✦ {summary}")
            self._badge_lbl.setStyleSheet(f"color: {self._theme.status_safe}; font-size: 11px; background: transparent;")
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
        radius = 15.0
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        # Frosted base
        base_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        base_grad.setColorAt(0.0, QColor(24, 33, 52, 172))
        base_grad.setColorAt(1.0, QColor(17, 22, 37, 190))
        painter.fillPath(path, base_grad)

        # Magical rising purple aura fill while verifying
        if self._verifying:
            painter.save()
            painter.setClipPath(path)
            fill_w = rect.width() * self._fill_progress
            magic_fill = QLinearGradient(rect.left(), rect.top(), rect.left() + max(40.0, fill_w), rect.bottom())
            magic_fill.setColorAt(0.0, QColor(157, 0, 255, 58))
            magic_fill.setColorAt(0.7, QColor(56, 189, 248, 36))
            magic_fill.setColorAt(1.0, QColor(157, 0, 255, 0))
            painter.fillRect(QRectF(rect.left(), rect.top(), fill_w, rect.height()), magic_fill)
            painter.restore()

            # Conical rotating arcane swirl tracing the rounded border
            conic = QConicalGradient(rect.center(), -self._angle)
            conic.setColorAt(0.00, QColor(157, 0, 255, 255))
            conic.setColorAt(0.18, QColor(216, 168, 255, 235))
            conic.setColorAt(0.32, QColor(232, 201, 126, 200))
            conic.setColorAt(0.45, QColor(56, 189, 248, 120))
            conic.setColorAt(0.60, QColor(157, 0, 255, 0))
            conic.setColorAt(1.00, QColor(157, 0, 255, 255))

            painter.setPen(QPen(QBrush(conic), 2.6))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
            return

        # Resting or verified border
        if self._verified_ok is True:
            pen_color = QColor(16, 185, 129, 155)
            width = 1.5
        else:
            pen_color = QColor(135, 154, 194, 62)
            width = 1.1

        painter.setPen(QPen(pen_color, width))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)


class FloatingCornerTrigger(QPushButton):
    """
    Floating bobbing corner icon button:
      - 'cog': bottom-right Settings trigger (rotates gently on hover)
      - 'lantern': bottom-left Notifications trigger (lights up in animated blue fire when lit!)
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
        self.setFixedSize(58, 66)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._timer = QTimer(self)
        self._timer.setInterval(33)  # ~30 FPS gentle bob + flame flicker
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

        # Soft frosted medallion halo behind icon
        if self._kind == "lantern" and self._lit:
            flicker = 0.84 + 0.16 * math.sin(self._phase * 3.7)
            aura = QRadialGradient(QPointF(cx, cy), 27.0)
            aura.setColorAt(0.0, QColor(56, 189, 248, int(185 * flicker)))
            aura.setColorAt(0.55, QColor(14, 165, 233, int(95 * flicker)))
            aura.setColorAt(1.0, QColor(56, 189, 248, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 27.0, 27.0)
        elif self._hovered:
            aura = QRadialGradient(QPointF(cx, cy), 25.0)
            aura.setColorAt(0.0, QColor(157, 0, 255, 130))
            aura.setColorAt(1.0, QColor(157, 0, 255, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 25.0, 25.0)

        # Frosted pill circle
        border_c = (
            QColor(56, 189, 248, 220)
            if (self._kind == "lantern" and self._lit)
            else (QColor(192, 132, 252, 200) if self._hovered else QColor(135, 155, 195, 85))
        )
        painter.setPen(QPen(border_c, 1.4))
        painter.setBrush(QColor(18, 24, 38, 210))
        painter.drawEllipse(QPointF(cx, cy), 22.0, 22.0)

        if self._kind == "cog":
            self._paint_cog(painter, cx, cy)
        else:
            self._paint_lantern(painter, cx, cy)

    def _paint_cog(self, painter: QPainter, cx: float, cy: float) -> None:
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(self._spin_angle)

        color = QColor("#E8C97E") if not self._hovered else QColor("#E9D5FF")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)

        teeth = 8
        for i in range(teeth):
            painter.save()
            painter.rotate(i * (360.0 / teeth))
            painter.drawRoundedRect(QRectF(-2.6, -13.2, 5.2, 5.0), 1.4, 1.4)
            painter.restore()

        painter.drawEllipse(QPointF(0, 0), 9.6, 9.6)
        painter.setBrush(QColor(18, 24, 38, 240))
        painter.drawEllipse(QPointF(0, 0), 4.6, 4.6)
        painter.restore()

    def _paint_lantern(self, painter: QPainter, cx: float, cy: float) -> None:
        frame_c = QColor("#E8C97E") if (self._hovered or self._lit) else QColor("#B9C4D8")
        painter.setPen(QPen(frame_c, 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)

        # Top bail ring
        painter.drawArc(QRectF(cx - 4.0, cy - 15.0, 8.0, 6.0), 0, 180 * 16)

        # Lantern roof cap
        cap = QPainterPath()
        cap.moveTo(cx - 7.5, cy - 8.5)
        cap.lineTo(cx, cy - 12.0)
        cap.lineTo(cx + 7.5, cy - 8.5)
        cap.closeSubpath()
        painter.setBrush(frame_c)
        painter.drawPath(cap)

        # Glass chamber
        chamber = QRectF(cx - 6.5, cy - 8.0, 13.0, 14.5)
        painter.setBrush(QColor(14, 24, 42, 180))
        painter.drawRoundedRect(chamber, 2.5, 2.5)

        # Animated BLUE FIRE when lit!
        if self._lit:
            flick = math.sin(self._phase * 4.5) * 1.4
            outer_flame = QPainterPath()
            outer_flame.moveTo(cx, cy + 5.2)
            outer_flame.cubicTo(cx - 5.2, cy + 2.5, cx - 3.8, cy - 3.5, cx + flick * 0.6, cy - 6.8)
            outer_flame.cubicTo(cx + 3.8, cy - 3.5, cx + 5.2, cy + 2.5, cx, cy + 5.2)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#38BDF8"))
            painter.drawPath(outer_flame)

            inner_flame = QPainterPath()
            inner_flame.moveTo(cx, cy + 4.4)
            inner_flame.cubicTo(cx - 2.4, cy + 2.2, cx - 1.8, cy - 1.2, cx + flick * 0.3, cy - 3.6)
            inner_flame.cubicTo(cx + 1.8, cy - 1.2, cx + 2.4, cy + 2.2, cx, cy + 4.4)
            painter.setBrush(QColor("#E0F7FF"))
            painter.drawPath(inner_flame)

        # Lantern vertical glass bars & bottom base
        painter.setPen(QPen(frame_c, 1.3))
        painter.drawLine(QPointF(cx - 6.5, cy - 8.0), QPointF(cx - 6.5, cy + 6.5))
        painter.drawLine(QPointF(cx + 6.5, cy - 8.0), QPointF(cx + 6.5, cy + 6.5))
        painter.setBrush(frame_c)
        painter.drawRoundedRect(QRectF(cx - 8.0, cy + 6.5, 16.0, 3.2), 1.4, 1.4)
