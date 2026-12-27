# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    amulet.py                                      ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 21:11:51 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 22:54:46 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import math
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QPointF, Qt, QTimer, Signal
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
      - 'off'   -> pale dormant crystal
      - 'error' -> fiery pulsing orange-red glow
      - 'ok'    -> serene radiant minty green-blue glow
    """

    def __init__(self, state: AmuletState = "off", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._state: AmuletState = state
        self._phase = 0.0
        self.setFixedSize(92, 100)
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

        if self._state == "ok":
            aura = QRadialGradient(QPointF(cx, cy), 42.0)
            aura.setColorAt(0.0, QColor(45, 240, 198, int(185 + 55 * pulse)))
            aura.setColorAt(0.55, QColor(20, 184, 166, int(100 + 35 * pulse)))
            aura.setColorAt(1.0, QColor(20, 184, 166, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 42.0, 42.0)
        elif self._state == "error":
            flick = 0.72 + 0.28 * math.sin(self._phase * 2.7)
            aura = QRadialGradient(QPointF(cx, cy), 43.0)
            aura.setColorAt(0.0, QColor(255, 78, 24, int(220 * flick)))
            aura.setColorAt(0.55, QColor(239, 68, 68, int(120 * flick)))
            aura.setColorAt(1.0, QColor(239, 68, 68, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(aura)
            painter.drawEllipse(QPointF(cx, cy), 43.0, 43.0)

        gold = QColor("#FFED91") if self._state != "off" else QColor("#8D8799")
        gold_bright = QColor("#FFE100") if self._state != "off" else QColor("#A6A1B2")

        painter.setPen(QPen(gold, 2.2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(cx, cy - 35.0), 6.0, 6.0)

        left_wing = QPainterPath()
        left_wing.moveTo(cx - 19, cy - 11)
        left_wing.cubicTo(cx - 32, cy - 4, cx - 32, cy + 10, cx - 17, cy + 18)
        right_wing = QPainterPath()
        right_wing.moveTo(cx + 19, cy - 11)
        right_wing.cubicTo(cx + 32, cy - 4, cx + 32, cy + 10, cx + 17, cy + 18)
        painter.setPen(QPen(gold, 1.8))
        painter.drawPath(left_wing)
        painter.drawPath(right_wing)

        bezel = QPainterPath()
        bezel.moveTo(cx, cy - 28.5)
        bezel.cubicTo(cx + 24.0, cy - 15.0, cx + 25.0, cy + 14.0, cx, cy + 31.0)
        bezel.cubicTo(cx - 25.0, cy + 14.0, cx - 24.0, cy - 15.0, cx, cy - 28.5)
        bezel.closeSubpath()

        painter.setPen(QPen(gold_bright, 2.2))
        painter.setBrush(QColor(22, 24, 42, 238))
        painter.drawPath(bezel)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gold_bright)
        for bx, by in ((cx, cy - 28.0), (cx, cy + 30.5), (cx - 18.6, cy + 1.0), (cx + 18.6, cy + 1.0)):
            painter.drawEllipse(QPointF(bx, by), 2.3, 2.3)

        gem = QPainterPath()
        gem.moveTo(cx, cy - 19.0)
        gem.lineTo(cx + 13.5, cy)
        gem.lineTo(cx, cy + 20.0)
        gem.lineTo(cx - 13.5, cy)
        gem.closeSubpath()

        gem_grad = QLinearGradient(cx - 12, cy - 19, cx + 12, cy + 20)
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

        facet = QPainterPath()
        facet.moveTo(cx, cy - 15.5)
        facet.lineTo(cx + 6.0, cy - 1.5)
        facet.lineTo(cx, cy + 1.8)
        facet.lineTo(cx - 6.0, cy - 1.5)
        facet.closeSubpath()
        highlight_alpha = 70 if self._state == "off" else int(150 + 65 * pulse)
        painter.setBrush(QColor(255, 255, 255, highlight_alpha))
        painter.drawPath(facet)


class DriveAmuletSection(GlassCard):
    """Settings card with centered Drive Amulet, status text below, and explanation in tooltip."""

    testDriveRequested = Signal()
    statusMessage = Signal(str, str, str)

    def __init__(self, theme: ThemeSpec, parent: Optional[QWidget] = None) -> None:
        super().__init__(theme, radius=14, strong=False, parent=parent)
        self._theme = theme
        serif, _, _ = get_font_families()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        head = QLabel("DRIVE AMULET")
        h_font = QFont(serif, 14)
        h_font.setWeight(QFont.Weight.Bold)
        h_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2)
        head.setFont(h_font)
        head.setStyleSheet(f"color: {theme.accent_gold}; background: transparent;")
        head.setToolTip("Store your Google Cloud Desktop OAuth keys privately in ~/.lesi/credentials.json.")
        lay.addWidget(head)

        # Centered Amulet + State Title directly underneath (explanation lives in tooltip!)
        self.amulet = DriveAmuletWidget("off")
        lay.addWidget(self.amulet, alignment=Qt.AlignmentFlag.AlignHCenter)

        self._status_title = QLabel("")
        self._status_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_title.setWordWrap(True)
        self._status_title.setStyleSheet("font-weight: 700; font-size: 14px; background: transparent;")
        lay.addWidget(self._status_title)

        cid, csec = load_drive_key_fields()

        cid_lbl = QLabel("Client ID")
        cid_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 13px; background: transparent;")
        lay.addWidget(cid_lbl)

        self.client_id_edit = QLineEdit(cid)
        self.client_id_edit.setPlaceholderText("Paste Google OAuth Client ID")
        self.client_id_edit.setToolTip("Your Desktop OAuth Client ID from Google Cloud Console (ends in .apps.googleusercontent.com).")
        lay.addWidget(self.client_id_edit)

        csec_lbl = QLabel("Client Secret")
        csec_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 13px; background: transparent;")
        lay.addWidget(csec_lbl)

        self.client_secret_edit = QLineEdit(csec)
        self.client_secret_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.client_secret_edit.setPlaceholderText("Paste Google OAuth Client Secret")
        self.client_secret_edit.setToolTip("Your Desktop OAuth Client Secret from Google Cloud Console.")
        lay.addWidget(self.client_secret_edit)

        row1 = QHBoxLayout()
        row1.setSpacing(8)

        import_btn = MagicButton("Import JSON", theme, variant="subtle", height=34)
        import_btn.setToolTip("Import the credentials.json downloaded from Google Cloud Console")
        import_btn.clicked.connect(self._import_json)
        row1.addWidget(import_btn, stretch=1)

        save_btn = MagicButton("Save Keys", theme, variant="violet", height=34)
        save_btn.setToolTip("Save Client ID and Client Secret to ~/.lesi/credentials.json")
        save_btn.clicked.connect(self._save_keys)
        row1.addWidget(save_btn, stretch=1)

        clear_btn = MagicButton("Clear", theme, variant="magenta", height=34)
        clear_btn.setFixedWidth(88)
        clear_btn.setToolTip("Remove stored Google Drive keys and sign out")
        clear_btn.clicked.connect(self._clear_keys)
        row1.addWidget(clear_btn)
        lay.addLayout(row1)

        self.test_btn = MagicButton("Awaken / Test Drive", theme, variant="aquamarine", height=38)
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
            f"color: {color_map[status.state]}; font-weight: 700; font-size: 14px; background: transparent;"
        )
        # Put the detailed explanation into the tooltip on both the Amulet and its status label
        self.amulet.setToolTip(status.detail)
        self._status_title.setToolTip(status.detail)

    def set_testing_busy(self, busy: bool) -> None:
        self.test_btn.setEnabled(not busy)
        if busy:
            self._status_title.setText("Awakening Drive Amulet…")
            self._status_title.setStyleSheet(
                f"color: {self._theme.accent_gold}; font-weight: 700; font-size: 14px; background: transparent;"
            )
            tip = "Checking Google Drive credentials — finish sign-in in your browser if opened."
            self.amulet.setToolTip(tip)
            self._status_title.setToolTip(tip)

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
            cid, csec = import_credentials_json(Path(file_path))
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
        if self.client_id_edit.text().strip() and self.client_secret_edit.text().strip():
            try:
                save_drive_key_fields(self.client_id_edit.text(), self.client_secret_edit.text())
            except Exception as exc:
                self.apply_status(AmuletStatus("error", "Invalid Keys", str(exc)))
                return
        self.testDriveRequested.emit()
