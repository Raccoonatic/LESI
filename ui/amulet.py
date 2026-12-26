# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    amulet.py                                      ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 21:11:51 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 21:13:26 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import math
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from core.drive_keys import (
    AmuletState,
    AmuletStatus,
    clear_drive_keys,
    import_credentials_json,
    inspect_amulet_state,
    load_drive_key_fields,
    save_drive_key_fields,
)
from ui.theme import ThemeSpec, get_font_families
from ui.widgets import GlassCard, MagicButton


class DriveAmuletWidget(QWidget):
    """
    Ornate golden filigree amulet whose central crystal shines based on Google Drive key status:
      - 'off'   -> pale dormant crystal (no keys stored)
      - 'error' -> fiery pulsing orange-red glow (keys old, incomplete, or auth failed)
      - 'ok'    -> serene radiant minty green-blue glow (keys verified & connected!)
    """

    def __init__(self, state: AmuletState = "off", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._state: AmuletState = state
        self._phase = 0.0
        self.setFixedSize(76, 86)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_state(self, state: AmuletState) -> None:
        self._state = state
        self.update()

    def _tick(self) -> None:
        self._phase = (self._phase + 0.12) % (2 * math.pi)
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        cx = self.width() / 2.0
        cy = self.height() / 2.0 + 4.0
        pulse = 0.5 + 0.5 * math.sin(self._phase)

        # 1. State-driven radiant glow behind the amulet
        if self._state == "ok":
            # Minty green-blue radiance
            aura = QRadialGradient(QPointF(cx, cy), 34.0)
            aura.setColorAt(0.0, QColor(45, 240, 198, int(175 + 55 * pulse)))
            aura.setColorAt(0.55, QColor(20, 184, 166, int(95 + 35 * pulse)))
            aura.setColorAt(1.0, QColor(20, 184, 166, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 34.0, 34.0)
        elif self._state == "error":
            # Fiery flickering orange-red radiance
            flick = 0.72 + 0.28 * math.sin(self._phase * 2.7)
            aura = QRadialGradient(QPointF(cx, cy), 35.0)
            aura.setColorAt(0.0, QColor(255, 78, 24, int(215 * flick)))
            aura.setColorAt(0.55, QColor(239, 68, 68, int(115 * flick)))
            aura.setColorAt(1.0, QColor(239, 68, 68, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 35.0, 35.0)

        # 2. Ornate gold top bail & crown filigree
        gold = QColor("#FFED91") if self._state != "off" else QColor("#8D8799")
        gold_bright = QColor("#FFE100") if self._state != "off" else QColor("#A6A1B2")

        painter.setPen(QPen(gold, 2.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(cx, cy - 31.0), 5.5, 5.5)

        # Side wings / arcane crescents framing the medallion
        left_wing = QPainterPath()
        left_wing.moveTo(cx - 17, cy - 10)
        left_wing.cubicTo(cx - 28, cy - 4, cx - 28, cy + 8, cx - 15, cy + 16)
        right_wing = QPainterPath()
        right_wing.moveTo(cx + 17, cy - 10)
        right_wing.cubicTo(cx + 28, cy - 4, cx + 28, cy + 8, cx + 15, cy + 16)
        painter.setPen(QPen(gold, 1.6))
        painter.drawPath(left_wing)
        painter.drawPath(right_wing)

        # Outer ornate teardrop/medallion bezel
        bezel = QPainterPath()
        bezel.moveTo(cx, cy - 25.0)
        bezel.cubicTo(cx + 21.0, cy - 14.0, cx + 22.0, cy + 12.0, cx, cy + 27.0)
        bezel.cubicTo(cx - 22.0, cy + 12.0, cx - 21.0, cy - 14.0, cx, cy - 25.0)
        bezel.closeSubpath()

        painter.setPen(QPen(gold_bright, 2.0))
        painter.setBrush(QColor(22, 26, 40, 235))
        painter.drawPath(bezel)

        # 4 tiny cardinal filigree beads on the bezel
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gold_bright)
        for bx, by in ((cx, cy - 24.5), (cx, cy + 26.5), (cx - 16.2, cy + 1.0), (cx + 16.2, cy + 1.0)):
            painter.drawEllipse(QPointF(bx, by), 2.1, 2.1)

        # 3. Faceted central crystal gem
        gem = QPainterPath()
        gem.moveTo(cx, cy - 16.5)
        gem.lineTo(cx + 11.5, cy)
        gem.lineTo(cx, cy + 17.5)
        gem.lineTo(cx - 11.5, cy)
        gem.closeSubpath()

        gem_grad = QLinearGradient(cx - 10, cy - 16, cx + 10, cy + 16)
        if self._state == "ok":
            gem_grad.setColorAt(0.0, QColor("#A7F3D0"))
            gem_grad.setColorAt(0.45, QColor("#2DD4BF"))
            gem_grad.setColorAt(1.0, QColor("#0284C7"))
        elif self._state == "error":
            gem_grad.setColorAt(0.0, QColor("#FDE047"))
            gem_grad.setColorAt(0.45, QColor("#FF5722"))
            gem_grad.setColorAt(1.0, QColor("#B91C1C"))
        else:
            gem_grad.setColorAt(0.0, QColor("#9BA3B8"))
            gem_grad.setColorAt(0.55, QColor("#5D667D"))
            gem_grad.setColorAt(1.0, QColor("#363D50"))

        painter.setBrush(gem_grad)
        painter.drawPath(gem)

        # Specular crystal facet highlight
        facet = QPainterPath()
        facet.moveTo(cx, cy - 13.5)
        facet.lineTo(cx + 5.2, cy - 1.5)
        facet.lineTo(cx, cy + 1.5)
        facet.lineTo(cx - 5.2, cy - 1.5)
        facet.closeSubpath()
        highlight_alpha = 70 if self._state == "off" else int(145 + 65 * pulse)
        painter.setBrush(QColor(255, 255, 255, highlight_alpha))
        painter.drawPath(facet)


class DriveAmuletSection(GlassCard):
    """Settings card for managing Google Drive OAuth credentials and testing the Drive Amulet."""

    testDriveRequested = Signal()
    statusMessage = Signal(str, str, str)  # title, short_text, kind

    def __init__(self, theme: ThemeSpec, parent: Optional[QWidget] = None) -> None:
        super().__init__(theme, radius=14, strong=False, parent=parent)
        self._theme = theme
        serif, _, _ = get_font_families()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)

        head = QLabel("DRIVE AMULET  (GOOGLE DRIVE KEYS)")
        h_font = QFont(serif, 12)
        h_font.setWeight(QFont.Weight.Bold)
        head.setFont(h_font)
        head.setStyleSheet(f"color: {theme.accent_gold}; background: transparent;")
        head.setToolTip("Store your Google Cloud Desktop OAuth keys privately in ~/.lesi/credentials.json.")
        lay.addWidget(head)

        # Top row: Ornate Amulet + live state description
        top_row = QHBoxLayout()
        top_row.setSpacing(14)

        self.amulet = DriveAmuletWidget("off")
        top_row.addWidget(self.amulet, alignment=Qt.AlignmentFlag.AlignVCenter)

        info_col = QVBoxLayout()
        info_col.setSpacing(4)
        self._status_title = QLabel("")
        self._status_title.setStyleSheet("font-weight: 700; font-size: 13px; background: transparent;")
        info_col.addWidget(self._status_title)

        self._status_detail = QLabel("")
        self._status_detail.setWordWrap(True)
        self._status_detail.setStyleSheet(f"color: {theme.text_muted}; font-size: 12px; background: transparent;")
        info_col.addWidget(self._status_detail)
        top_row.addLayout(info_col, stretch=1)
        lay.addLayout(top_row)

        # Credential inputs
        cid, csec = load_drive_key_fields()

        cid_lbl = QLabel("Client ID")
        cid_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 12px; background: transparent;")
        lay.addWidget(cid_lbl)

        self.client_id_edit = QLineEdit(cid)
        self.client_id_edit.setPlaceholderText("Paste Google OAuth Client ID (…apps.googleusercontent.com)")
        lay.addWidget(self.client_id_edit)

        csec_lbl = QLabel("Client Secret")
        csec_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 12px; background: transparent;")
        lay.addWidget(csec_lbl)

        self.client_secret_edit = QLineEdit(csec)
        self.client_secret_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.client_secret_edit.setPlaceholderText("Paste Google OAuth Client Secret")
        lay.addWidget(self.client_secret_edit)

        # Buttons row 1: Import JSON + Save Keys + Clear
        row1 = QHBoxLayout()
        row1.setSpacing(8)

        import_btn = MagicButton("Import JSON", theme, variant="subtle", height=32)
        import_btn.setToolTip("Import the credentials.json downloaded from Google Cloud Console")
        import_btn.clicked.connect(self._import_json)
        row1.addWidget(import_btn, stretch=1)

        save_btn = MagicButton("Save Keys", theme, variant="violet", height=32)
        save_btn.setToolTip("Save Client ID and Client Secret to ~/.lesi/credentials.json")
        save_btn.clicked.connect(self._save_keys)
        row1.addWidget(save_btn, stretch=1)

        clear_btn = MagicButton("Clear", theme, variant="magenta", height=32)
        clear_btn.setFixedWidth(84)
        clear_btn.setToolTip("Remove stored Google Drive keys and sign out")
        clear_btn.clicked.connect(self._clear_keys)
        row1.addWidget(clear_btn)
        lay.addLayout(row1)

        # Row 2: Awaken / Test Drive button
        self.test_btn = MagicButton("✦  Awaken / Test Drive Connection", theme, variant="aquamarine", height=36)
        self.test_btn.setToolTip("Signs in with Google (if needed) and verifies that Drive works")
        self.test_btn.clicked.connect(self._on_test_clicked)
        lay.addWidget(self.test_btn)

        self.refresh_from_disk()

    def apply_status(self, status: AmuletStatus) -> None:
        self.amulet.set_state(status.state)
        color_map = {
            "off": self._theme.text_secondary,
            "error": "#FF7A45",
            "ok": "#2DD4BF",
        }
        self._status_title.setText(status.title)
        self._status_title.setStyleSheet(
            f"color: {color_map[status.state]}; font-weight: 700; font-size: 13px; background: transparent;"
        )
        self._status_detail.setText(status.detail)

    def set_testing_busy(self, busy: bool) -> None:
        self.test_btn.setEnabled(not busy)
        if busy:
            self._status_title.setText("Awakening Drive Amulet…")
            self._status_title.setStyleSheet(
                f"color: {self._theme.accent_gold}; font-weight: 700; font-size: 13px; background: transparent;"
            )
            self._status_detail.setText("Checking Google Drive credentials (finish sign-in in your browser if opened).")

    def refresh_from_disk(self) -> None:
        self.apply_status(inspect_amulet_state())

    def _save_keys(self) -> None:
        try:
            save_drive_key_fields(self.client_id_edit.text(), self.client_secret_edit.text())
            self.refresh_from_disk()
            self.statusMessage.emit("Drive Keys Saved", "Saved credentials to ~/.lesi/credentials.json.", "success")
        except Exception as exc:
            self.apply_status(AmuletStatus("error", "Could Not Save Keys", str(exc)))

    def _import_json(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Google Cloud credentials.json",
            "",
            "JSON Files (*.json)",
        )
        if not file_path:
            return
        try:
            cid, csec = import_credentials_json(Path_from_str(file_path))
            self.client_id_edit.setText(cid)
            self.client_secret_edit.setText(csec)
            self.refresh_from_disk()
            self.statusMessage.emit("Credentials Imported", "Imported Google Drive credentials.json.", "success")
        except Exception as exc:
            self.apply_status(AmuletStatus("error", "Invalid JSON File", str(exc)))

    def _clear_keys(self) -> None:
        clear_drive_keys()
        self.client_id_edit.clear()
        self.client_secret_edit.clear()
        self.refresh_from_disk()
        self.statusMessage.emit("Drive Keys Cleared", "Removed stored Google Drive keys and sign-in token.", "info")

    def _on_test_clicked(self) -> None:
        # Auto-save typed keys first if both boxes are filled
        if self.client_id_edit.text().strip() and self.client_secret_edit.text().strip():
            try:
                save_drive_key_fields(self.client_id_edit.text(), self.client_secret_edit.text())
            except Exception as exc:
                self.apply_status(AmuletStatus("error", "Invalid Keys", str(exc)))
                return
        self.testDriveRequested.emit()


def Path_from_str(raw: str):
    from pathlib import Path
    return Path(raw)
