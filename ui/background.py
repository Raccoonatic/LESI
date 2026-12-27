# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    background.py                                  ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:09:29 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 23:15:53 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from ui.theme import ThemeSpec

# Normalized coordinates (0..1 within the Libra sky box) for the Libra constellation
# Zubeneschamali (top), Zubenelgenubi (right), Zubenelhakrabi (left), Brachium (bottom-right),
# plus the two lower pan stars.
_LIBRA_STARS: tuple[tuple[float, float, float], ...] = (
    (0.50, 0.08, 3.3),  # 0: Beta Librae (Zubeneschamali - apex)
    (0.14, 0.42, 2.7),  # 1: Gamma Librae (Zubenelhakrabi - left scale)
    (0.84, 0.36, 3.1),  # 2: Alpha Librae (Zubenelgenubi - right scale)
    (0.68, 0.72, 2.6),  # 3: Sigma Librae (Brachium - lower right)
    (0.24, 0.78, 2.1),  # 4: Upsilon/Tau Librae - lower left pan
    (0.10, 0.92, 1.8),  # 5: Lower left tip
)

_LIBRA_EDGES: tuple[tuple[int, int], ...] = (
    (0, 1),
    (0, 2),
    (1, 2),
    (1, 4),
    (4, 5),
    (2, 3),
)

# Subtle ambient starfield (x_ratio, y_ratio, radius, is_gold)
_STARFIELD: tuple[tuple[float, float, float, bool], ...] = (
    (0.06, 0.14, 1.4, True),
    (0.12, 0.28, 1.0, False),
    (0.18, 0.09, 1.6, True),
    (0.28, 0.19, 1.1, False),
    (0.36, 0.07, 1.2, False),
    (0.45, 0.15, 1.0, True),
    (0.62, 0.08, 1.3, False),
    (0.91, 0.12, 1.5, True),
    (0.08, 0.62, 1.2, False),
    (0.15, 0.76, 1.5, True),
    (0.05, 0.84, 1.0, False),
    (0.88, 0.66, 1.4, False),
    (0.94, 0.52, 1.6, True),
    (0.82, 0.86, 1.2, False),
    (0.42, 0.91, 1.1, True),
    (0.58, 0.88, 1.0, False),
)


class CosmicBackdrop(QWidget):
    """
    Ambient painted background inspired by .assets/banner.jpeg:
      - Deep desaturated dark slate & nocturnal blue gradient
      - Subtle concentric rings & arcane swirls
      - Antique-gold Libra constellation in the upper-right sky
      - Gentle star twinkle and low-opacity ghost media glyphs
    """

    def __init__(self, theme: ThemeSpec, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._theme = theme
        self._phase = 0.0
        self._spot_pos: QPointF | None = None
        self._spot_alpha = 0.0
        self._spot_radius = 120.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        self._timer = QTimer(self)
        self._timer.setInterval(75)  # Calm, lightweight twinkle (~13 FPS)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_theme(self, theme: ThemeSpec) -> None:
        self._theme = theme
        self.update()

    def set_spotlight(self, pos: QPointF | None, alpha: float, radius: float) -> None:
        self._spot_pos = pos
        self._spot_alpha = max(0.0, min(1.0, alpha))
        self._spot_radius = radius
        self.update()

    def _tick(self) -> None:
        self._phase = (self._phase + 0.06) % (2 * math.pi)
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = float(self.width())
        h = float(self.height())
        if w <= 0 or h <= 0:
            return

        # 1. Calm desaturated nocturnal gradient
        bg = QLinearGradient(0, 0, w * 0.35, h)
        bg.setColorAt(0.0, QColor(self._theme.bg_top))
        bg.setColorAt(0.55, QColor(self._theme.bg_mid))
        bg.setColorAt(1.0, QColor(self._theme.bg_bottom))
        painter.fillRect(self.rect(), bg)

        # 2. Soft desaturated blue & subtle arcane purple nebula washes
        blue_wash = QRadialGradient(w * 0.18, h * 0.25, max(w, h) * 0.55)
        blue_wash.setColorAt(0.0, QColor(36, 62, 98, 52))
        blue_wash.setColorAt(1.0, QColor(36, 62, 98, 0))
        painter.fillRect(self.rect(), blue_wash)

        purple_wash = QRadialGradient(w * 0.82, h * 0.85, max(w, h) * 0.48)
        purple_wash.setColorAt(0.0, QColor(125, 38, 205, 42))
        purple_wash.setColorAt(1.0, QColor(125, 38, 205, 0))
        painter.fillRect(self.rect(), purple_wash)

        # 3. Subtle concentric arcane rings (banner homage)
        cx, cy = w * 0.50, h * 0.52
        base_r = min(w, h) * 0.30
        for idx, mult in enumerate((1.0, 1.38, 1.78)):
            r = base_r * mult
            alpha = 22 - idx * 5
            pen = QPen(QColor(150, 165, 210, max(6, alpha)), 1.0)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(cx, cy), r, r)

        # 4. Flowing arcane swirl ribbons along top-left and bottom-right
        self._draw_arcane_swirls(painter, w, h)

        # 5. Ambient stardust
        gold = QColor(self._theme.accent_gold)
        ice = QColor(168, 195, 235)
        for idx, (rx, ry, rad, is_gold) in enumerate(_STARFIELD):
            twinkle = 0.55 + 0.45 * math.sin(self._phase + idx * 0.9)
            c = QColor(gold if is_gold else ice)
            c.setAlpha(int(120 * twinkle))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(c)
            painter.drawEllipse(QPointF(rx * w, ry * h), rad, rad)

        # 6. Libra Constellation (upper-right sky)
        self._draw_libra_constellation(painter, w, h)

        # 7. Ghostly translucent media glyphs (photo, folder, cloud at low opacity)
        self._draw_ghost_glyphs(painter, w, h)

        # 8. Seamless neon-purple mouse spotlight behind the waving LESI title (no box clipping)
        if self._spot_pos is not None and self._spot_alpha > 0.01:
            spot = QRadialGradient(self._spot_pos, self._spot_radius)
            spot.setColorAt(0.00, QColor(192, 24, 255, int(230 * self._spot_alpha)))
            spot.setColorAt(0.32, QColor(157, 0, 255, int(145 * self._spot_alpha)))
            spot.setColorAt(0.66, QColor(118, 0, 225, int(52 * self._spot_alpha)))
            spot.setColorAt(1.00, QColor(157, 0, 255, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(spot)
            painter.drawEllipse(self._spot_pos, self._spot_radius, self._spot_radius)

    def _draw_arcane_swirls(self, painter: QPainter, w: float, h: float) -> None:
        swirl1 = QPainterPath()
        swirl1.moveTo(-20, h * 0.72)
        swirl1.cubicTo(w * 0.22, h * 0.56, w * 0.38, h * 0.92, w * 0.70, h * 0.78)
        swirl1.cubicTo(w * 0.86, h * 0.71, w * 0.95, h * 0.58, w + 20, h * 0.64)
        painter.setPen(QPen(QColor(157, 92, 230, 34), 1.6))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(swirl1)

        swirl2 = QPainterPath()
        swirl2.moveTo(-20, h * 0.22)
        swirl2.cubicTo(w * 0.25, h * 0.34, w * 0.48, h * 0.06, w * 0.78, h * 0.24)
        painter.setPen(QPen(QColor(210, 180, 124, 24), 1.2))
        painter.drawPath(swirl2)

    def _draw_libra_constellation(self, painter: QPainter, w: float, h: float) -> None:
        box_w = min(210.0, w * 0.24)
        box_h = min(150.0, h * 0.24)
        origin_x = w - box_w - max(22.0, w * 0.03)
        origin_y = max(18.0, h * 0.035)

        pts = [
            QPointF(origin_x + sx * box_w, origin_y + sy * box_h)
            for sx, sy, _ in _LIBRA_STARS
        ]

        # Delicate antique-gold constellation lines
        line_pen = QPen(QColor(232, 201, 126, 72), 1.1)
        line_pen.setStyle(Qt.PenStyle.SolidLine)
        painter.setPen(line_pen)
        for a, b in _LIBRA_EDGES:
            painter.drawLine(pts[a], pts[b])

        # Star nodes with soft radial halos & subtle 4-point sparkle on the apex star
        for idx, (pt, (_, _, rad)) in enumerate(zip(pts, _LIBRA_STARS)):
            twinkle = 0.72 + 0.28 * math.sin(self._phase * 1.2 + idx * 1.1)
            halo = QRadialGradient(pt, rad * 3.6)
            halo.setColorAt(0.0, QColor(243, 210, 122, int(130 * twinkle)))
            halo.setColorAt(1.0, QColor(243, 210, 122, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(halo)
            painter.drawEllipse(pt, rad * 3.6, rad * 3.6)

            core = QColor(255, 244, 214, int(230 * twinkle))
            painter.setBrush(core)
            painter.drawEllipse(pt, rad * 0.75, rad * 0.75)

            if idx in (0, 2):
                spark_len = rad * 2.4 * twinkle
                painter.setPen(QPen(QColor(243, 210, 122, int(150 * twinkle)), 0.9))
                painter.drawLine(
                    QPointF(pt.x() - spark_len, pt.y()),
                    QPointF(pt.x() + spark_len, pt.y()),
                )
                painter.drawLine(
                    QPointF(pt.x(), pt.y() - spark_len),
                    QPointF(pt.x(), pt.y() + spark_len),
                )

    def _draw_ghost_glyphs(self, painter: QPainter, w: float, h: float) -> None:
        pen = QPen(QColor(255, 255, 255, 20), 1.3)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        # Top-left ghost photo frame
        px, py = w * 0.04, h * 0.18
        painter.drawRoundedRect(QRectF(px, py, 28, 22), 4, 4)
        painter.drawEllipse(QPointF(px + 9, py + 8), 2.5, 2.5)
        photo_mtn = QPainterPath()
        photo_mtn.moveTo(px + 4, py + 18)
        photo_mtn.lineTo(px + 13, py + 11)
        photo_mtn.lineTo(px + 19, py + 16)
        photo_mtn.lineTo(px + 24, py + 13)
        painter.drawPath(photo_mtn)

        # Lower-left ghost folder
        fx, fy = w * 0.055, h * 0.68
        folder = QPainterPath()
        folder.moveTo(fx, fy + 4)
        folder.lineTo(fx + 10, fy + 4)
        folder.lineTo(fx + 13, fy + 8)
        folder.lineTo(fx + 28, fy + 8)
        folder.lineTo(fx + 28, fy + 22)
        folder.lineTo(fx, fy + 22)
        folder.closeSubpath()
        painter.drawPath(folder)

        # Mid-right ghost cloud
        cx, cy = w * 0.90, h * 0.44
        cloud = QPainterPath()
        cloud.addRoundedRect(QRectF(cx, cy + 8, 30, 12), 6, 6)
        cloud.addEllipse(QPointF(cx + 12, cy + 8), 7, 7)
        cloud.addEllipse(QPointF(cx + 21, cy + 9), 5.5, 5.5)
        painter.drawPath(cloud)
