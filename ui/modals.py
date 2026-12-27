# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    modals.py                                      ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:34:44 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/27 22:47:13 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from core.logger import DEFAULT_LOG_PATH
from core.models import ExecutionPlan, OpAction, OperationMode
from ui.assets import AssetManager, format_bytes
from ui.theme import ThemeSpec, get_font_families
from ui.widgets import GlassCard, MagicButton


class BlurModalOverlay(QWidget):
    """
    Full-window translucent backdrop that hosts a centered frosted popup card.
    Blocks every click underneath and locks app closing until closed explicitly.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._card: Optional[QWidget] = None
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self._layout = QVBoxLayout(self)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._layout.setContentsMargins(28, 28, 28, 28)
        self.hide()

    def present(self, card: QWidget, *, fill: bool = False) -> None:
        self.clear_modal()
        self._card = card
        if fill:
            self._layout.setAlignment(Qt.AlignmentFlag(0))
            self._layout.setContentsMargins(18, 18, 18, 18)
            self._layout.addWidget(card)
        else:
            self._layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._layout.setContentsMargins(28, 28, 28, 28)
            self._layout.addWidget(card, alignment=Qt.AlignmentFlag.AlignCenter)
        self.show()
        self.raise_()
        card.setFocus()

    def present_blocker(self) -> None:
        """Show a translucent blocking scrim with no centered card (locks app during background runs)."""
        self.clear_modal()
        self.show()
        self.raise_()
        self.setFocus()

    def clear_modal(self) -> None:
        if self._card is not None:
            self._layout.removeWidget(self._card)
            self._card.deleteLater()
            self._card = None
        self.hide()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(6, 9, 16, 155))

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        # Swallow all clicks outside the popup — user MUST interact with the popup
        event.accept()

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        # Swallow keyboard input while blocked so shortcuts/Enter cannot trigger buttons behind blur
        event.accept()


class AboutDialogCard(GlassCard):
    closed = Signal()

    def __init__(self, theme: ThemeSpec, assets: AssetManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(theme, radius=18, strong=True, border_override=theme.accent_ochre, parent=parent)
        self.setFixedWidth(430)

        serif, _, _ = get_font_families()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(8)
        lay.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        pix = assets.about_mark(120)
        if pix is not None:
            img_lbl = QLabel()
            img_lbl.setPixmap(pix)
            img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            img_lbl.setStyleSheet("background: transparent;")
            lay.addWidget(img_lbl)

        title = QLabel("LESI")
        t_font = QFont(serif, 26)
        t_font.setWeight(QFont.Weight.Bold)
        title.setFont(t_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"color: {theme.accent_gold}; background: transparent;")
        lay.addWidget(title)

        sub = QLabel("LOCAL & EXTERNAL STORAGE INDEXER")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet(
            f"color: {theme.accent_ochre}; font-size: 11px; font-weight: 700; letter-spacing: 1.6px; background: transparent;"
        )
        lay.addWidget(sub)

        ded = QLabel('"This project was created as a Christmas present\nfor the best possible sister"')
        ded_font = QFont(serif, 11)
        ded_font.setItalic(True)
        ded.setFont(ded_font)
        ded.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ded.setStyleSheet(f"color: {theme.text_secondary}; padding-top: 6px; background: transparent;")
        lay.addWidget(ded)

        copy_lbl = QLabel('Copyright (c) 2026 Luis "Mapache" Torcate.\nAll Rights Reserved.')
        copy_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        copy_lbl.setStyleSheet(f"color: {theme.text_muted}; font-size: 11px; padding-top: 6px; background: transparent;")
        lay.addWidget(copy_lbl)

        close_btn = MagicButton("Close", theme, variant="violet", height=36)
        close_btn.setFixedWidth(130)
        close_btn.clicked.connect(self.closed.emit)
        lay.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignCenter)


class ErrorDialogCard(GlassCard):
    """Strict error / hard-block modal featuring monochrome bw.png and Crimson Seal rim."""

    closed = Signal()

    def __init__(
        self,
        theme: ThemeSpec,
        assets: AssetManager,
        *,
        heading: str,
        message: str,
        details: Optional[list[tuple[str, str]]] = None,
        show_log_hint: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(theme, radius=18, strong=True, border_override=theme.status_error, parent=parent)
        self.setFixedWidth(470)

        _, _, mono = get_font_families()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(10)

        bw = assets.error_mark(104)
        if bw is not None:
            pic = QLabel()
            pic.setPixmap(bw)
            pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pic.setStyleSheet("background: transparent;")
            lay.addWidget(pic)

        head = QLabel(heading.upper())
        head.setAlignment(Qt.AlignmentFlag.AlignCenter)
        head.setWordWrap(True)
        head.setStyleSheet(
            f"color: {theme.status_error}; font-size: 14px; font-weight: 800; letter-spacing: 1px; background: transparent;"
        )
        lay.addWidget(head)

        msg = QLabel(message)
        msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        msg.setWordWrap(True)
        msg.setStyleSheet(f"color: {theme.text_primary}; font-size: 12px; background: transparent;")
        lay.addWidget(msg)

        if details:
            box = GlassCard(theme, radius=12, strong=False)
            b_lay = QVBoxLayout(box)
            b_lay.setContentsMargins(12, 8, 12, 8)
            b_lay.setSpacing(4)
            for k, v in details:
                r = QHBoxLayout()
                kl = QLabel(k)
                kl.setStyleSheet(f"color: {theme.text_muted}; font-size: 11px; background: transparent;")
                vl = QLabel(v)
                vl.setStyleSheet(
                    f"color: {theme.text_primary}; font-family: '{mono}'; font-size: 11px; font-weight: 700; background: transparent;"
                )
                r.addWidget(kl)
                r.addStretch(1)
                r.addWidget(vl)
                b_lay.addLayout(r)
            lay.addWidget(box)

        if show_log_hint:
            hint = QLabel(f"Diagnostic log: {DEFAULT_LOG_PATH}")
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hint.setWordWrap(True)
            hint.setStyleSheet(
                f"color: {theme.text_muted}; font-family: '{mono}'; font-size: 10px; background: transparent;"
            )
            lay.addWidget(hint)

        ok_btn = MagicButton("Understood", theme, variant="magenta", height=36)
        ok_btn.setFixedWidth(150)
        ok_btn.clicked.connect(self.closed.emit)
        lay.addWidget(ok_btn, alignment=Qt.AlignmentFlag.AlignCenter)


class PreFlightDialogCard(GlassCard):
    """Centered frosted Pre-Flight Confirmation popup with space & Trash checks."""

    cancelled = Signal()
    confirmed = Signal(bool)  # Emits allow_no_trash_backup

    def __init__(self, theme: ThemeSpec, plan: ExecutionPlan, parent: Optional[QWidget] = None) -> None:
        super().__init__(theme, radius=18, strong=True, border_override=theme.accent_ochre, parent=parent)
        self.setFixedWidth(590)

        serif, _, mono = get_font_families()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(10)

        head = QLabel("✦ PRE-FLIGHT CONFIRMATION")
        h_font = QFont(serif, 18)
        h_font.setWeight(QFont.Weight.Bold)
        head.setFont(h_font)
        head.setStyleSheet(f"color: {theme.accent_gold}; background: transparent;")
        lay.addWidget(head)

        # Config summary
        cfg_box = GlassCard(theme, radius=12, strong=False)
        c_lay = QVBoxLayout(cfg_box)
        c_lay.setContentsMargins(12, 8, 12, 8)
        c_lay.setSpacing(4)

        layers = [l.template for l in plan.config.folder_layers if l.enabled]
        layers_str = " / ".join(layers) if layers else "Flat Mode (no subfolders)"
        tag_str = plan.config.tag.strip() or "Default (IMG / VID)"
        mode_str = "COPY (Safe)" if plan.config.mode == OperationMode.COPY else "MOVE (Copy → MD5 → Trash)"

        self._add_row(c_lay, "Mode", mode_str, theme, mono)
        self._add_row(c_lay, "Filename Slug", plan.config.filename_template, theme, mono)
        self._add_row(c_lay, "Folder Layers", layers_str, theme, mono)
        self._add_row(c_lay, "Active TAG", tag_str, theme, mono)
        lay.addWidget(cfg_box)

        # Counts & space check
        stat_box = GlassCard(theme, radius=12, strong=False, border_override=theme.status_safe)
        s_lay = QVBoxLayout(stat_box)
        s_lay.setContentsMargins(12, 8, 12, 8)
        s_lay.setSpacing(4)

        transfers = sum(1 for op in plan.operations if op.action == OpAction.TRANSFER)
        sc = plan.space_check
        self._add_row(s_lay, "Files to Organize", str(transfers), theme, mono)
        self._add_row(s_lay, "Collision Groups", str(plan.collision_groups), theme, mono)
        self._add_row(s_lay, "Skipped Duplicates", str(plan.skipped_duplicates), theme, mono)
        self._add_row(
            s_lay,
            f"Routed to {plan.config.uncharted_folder}/",
            str(plan.uncharted_count),
            theme,
            mono,
            val_color=theme.status_warn if plan.uncharted_count > 0 else None,
        )
        self._add_row(
            s_lay,
            "Transfer Load / Required",
            f"{format_bytes(sc.total_load_bytes)} / {format_bytes(sc.required_dest_bytes)}",
            theme,
            mono,
        )
        self._add_row(
            s_lay,
            "Destination Space",
            f"PASSED ({format_bytes(sc.available_dest_bytes)} free)",
            theme,
            mono,
            val_color=theme.status_safe,
        )
        lay.addWidget(stat_box)

        # Soft Trash warning if needed
        self._needs_trash_ack = plan.config.mode == OperationMode.MOVE and not sc.trash_ok
        self._trash_cb: Optional[QCheckBox] = None
        if self._needs_trash_ack:
            warn_box = GlassCard(theme, radius=12, strong=False, border_override=theme.status_warn)
            w_lay = QVBoxLayout(warn_box)
            w_lay.setContentsMargins(12, 8, 12, 8)
            w_lay.setSpacing(6)

            w_title = QLabel("⚠  TRASH CAPACITY WARNING")
            w_title.setStyleSheet(f"color: {theme.status_warn}; font-weight: 700; font-size: 13px; background: transparent;")
            w_lay.addWidget(w_title)

            w_msg = QLabel(sc.trash_warning or "Source Trash cannot hold all moved originals.")
            w_msg.setWordWrap(True)
            w_msg.setStyleSheet(f"color: {theme.text_secondary}; font-size: 13px; background: transparent;")
            w_lay.addWidget(w_msg)

            self._trash_cb = QCheckBox("Yes, proceed knowing originals will not have a Trash backup.")
            self._trash_cb.setStyleSheet(f"color: {theme.text_primary}; font-size: 13px; background: transparent;")
            self._trash_cb.stateChanged.connect(self._sync_go_btn)
            w_lay.addWidget(self._trash_cb)
            lay.addWidget(warn_box)

        # Action row
        btns = QHBoxLayout()
        cancel_btn = MagicButton("Cancel", theme, variant="subtle", height=36)
        cancel_btn.setFixedWidth(116)
        cancel_btn.clicked.connect(self.cancelled.emit)
        btns.addWidget(cancel_btn)

        btns.addStretch(1)

        self._go_btn = MagicButton("Confirm & GO!", theme, variant="aquamarine", height=36)
        self._go_btn.setFixedWidth(164)
        self._go_btn.setEnabled(not self._needs_trash_ack)
        self._go_btn.clicked.connect(self._on_confirm)
        btns.addWidget(self._go_btn)
        lay.addLayout(btns)

    @staticmethod
    def _add_row(
        parent_layout: QVBoxLayout,
        key: str,
        val: str,
        theme: ThemeSpec,
        mono: str,
        val_color: Optional[str] = None,
    ) -> None:
        r = QHBoxLayout()
        kl = QLabel(key)
        kl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 14px; background: transparent;")
        vl = QLabel(val)
        color = val_color or theme.text_primary
        vl.setStyleSheet(
            f"color: {color}; font-family: '{mono}'; font-size: 14px; font-weight: 700; background: transparent;"
        )
        r.addWidget(kl)
        r.addStretch(1)
        r.addWidget(vl)
        parent_layout.addLayout(r)

    def _sync_go_btn(self) -> None:
        if self._trash_cb is not None:
            self._go_btn.setEnabled(self._trash_cb.isChecked())

    def _on_confirm(self) -> None:
        allow_no_trash = bool(self._trash_cb and self._trash_cb.isChecked())
        self.confirmed.emit(allow_no_trash)


class ConfirmActionCard(GlassCard):
    """Generic blocking confirmation card (used for Undo Last Run confirmation)."""

    cancelled = Signal()
    confirmed = Signal()

    def __init__(
        self,
        theme: ThemeSpec,
        *,
        heading: str,
        message: str,
        confirm_text: str = "Confirm",
        confirm_variant: str = "magenta",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(theme, radius=18, strong=True, border_override=theme.accent_ochre, parent=parent)
        self.setFixedWidth(450)

        serif, _, _ = get_font_families()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(12)

        title = QLabel(f"✦  {heading}")
        t_font = QFont(serif, 14)
        t_font.setWeight(QFont.Weight.Bold)
        title.setFont(t_font)
        title.setStyleSheet(f"color: {theme.accent_ochre}; background: transparent;")
        lay.addWidget(title)

        body = QLabel(message)
        body.setWordWrap(True)
        body.setStyleSheet(f"color: {theme.text_secondary}; font-size: 12px; background: transparent;")
        lay.addWidget(body)

        btns = QHBoxLayout()
        cancel_btn = MagicButton("Cancel", theme, variant="subtle", height=36)
        cancel_btn.setFixedWidth(110)
        cancel_btn.clicked.connect(self.cancelled.emit)
        btns.addWidget(cancel_btn)

        btns.addStretch(1)

        ok_btn = MagicButton(confirm_text, theme, variant=confirm_variant, height=36)  # type: ignore[arg-type]
        ok_btn.setFixedWidth(156)
        ok_btn.clicked.connect(self.confirmed.emit)
        btns.addWidget(ok_btn)
        lay.addLayout(btns)
