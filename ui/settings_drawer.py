# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    settings_drawer.py                             ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/27 20:28:21 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/27 20:57:12 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.logger import get_logger
from core.models import FolderLayer, OrganizerConfig
from core.template_engine import (
    WINDOWS_FORBIDDEN_CHARS,
    WINDOWS_RESERVED_NAMES,
    sanitize_filename,
    validate_template,
)
from ui.amulet import DriveAmuletSection
from ui.assets import build_preview_lines
from ui.theme import ThemeSpec, get_font_families, list_themes
from ui.widgets import (
    AiutoButton,
    BlinkingEyeTriangle,
    BlueFireCheckBox,
    GlassCard,
    GlowingTitleLabel,
    MagicButton,
    RedFlameIndicator,
    enable_smooth_scroll,
)

logger = get_logger(__name__)

NAMING_HEAD_TOOLTIP = "Customize file and folder naming. More info in the FAQ."
FILENAME_TOOLTIP = "Edit the filename template. More info in the FAQ."
FOLDER_LAYER_TOOLTIP = "Edit the folder's name. More info in the FAQ."

UNCHARTED_TOOLTIP = (
    "Uncharted Folder:\n"
    "Files that are corrupt, unreadable, or have no valid date metadata\n"
    "are safely copied untouched into this subfolder so nothing is ever lost."
)

_ERROR_INPUT_STYLE = "QLineEdit { border: 1.5px solid #EF4444; }"


def _validate_tag_input(raw_tag: str) -> Optional[str]:
    """Return an error string if the user typed Windows-illegal characters or reserved names in Tag."""
    if not raw_tag:
        return None
    bad_chars = tuple(
        dict.fromkeys(
            ch for ch in raw_tag if ch in WINDOWS_FORBIDDEN_CHARS or ord(ch) < 32 or ord(ch) == 127
        )
    )
    if bad_chars:
        shown = ", ".join(repr(c) for c in bad_chars)
        return (
            f"Invalid character(s) in Tag: {shown}.\n"
            r'Windows does not allow \ / : * ? " < > | in filenames.'
        )
    stripped = raw_tag.strip(" .")
    if stripped.upper() in WINDOWS_RESERVED_NAMES:
        return f"'{stripped}' is a reserved Windows filename and cannot be used as a Tag."
    return None


@dataclass
class _LayerRow:
    container: QWidget
    enabled_cb: BlueFireCheckBox
    edit: QLineEdit
    flame: RedFlameIndicator


class SettingsDrawer(GlassCard):
    """Right-sliding purple-tinted frosted Settings panel."""

    settingsSaved = Signal(object)       # Emits updated OrganizerConfig
    themeChanged = Signal(str)           # Emits theme_id
    checkUpdatesRequested = Signal()
    applyUpdateRequested = Signal()
    driveTestRequested = Signal()
    faqRequested = Signal()
    driveNotice = Signal(str, str, str)  # title, short, kind

    def __init__(self, config: OrganizerConfig, theme: ThemeSpec, parent: Optional[QWidget] = None) -> None:
        super().__init__(theme, radius=18, strong=True, purple_tint=True, parent=parent)
        self._config = config
        self._theme = theme
        self._layer_rows: list[_LayerRow] = []

        serif, _, mono = get_font_families()

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 12, 18, 12)
        root.setSpacing(0)

        # Full-height transparent scroll area — cards scroll seamlessly behind floating footer buttons
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        scroll.viewport().setAutoFillBackground(False)
        scroll.viewport().setStyleSheet("background: transparent;")

        body = QWidget()
        body.setAutoFillBackground(False)
        body.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(body)
        # Settings title scrolls with cards (small top margin); generous bottom margin clears floating buttons
        lay.setContentsMargins(2, 2, 8, 86)
        lay.setSpacing(14)
        scroll.setWidget(body)
        enable_smooth_scroll(scroll)
        root.addWidget(scroll, stretch=1)

        # Settings header inside the scroll body so it moves up & away when scrolling down
        title = GlowingTitleLabel(
            "Settings",
            color="#DEC4FF",
            glow_color="#BE96F4",
            font_size=28,
            align_left=True,
        )
        lay.addWidget(title)

        # --- 1. Naming & Folders (Filename Template + Tag + Borderless Preview + Layers + Uncharted Eye) ---
        tpl_card = GlassCard(theme, radius=14, strong=False)
        t_lay = QVBoxLayout(tpl_card)
        t_lay.setContentsMargins(16, 14, 16, 14)
        t_lay.setSpacing(10)

        t_head = self._section_heading("NAMING & FOLDERS", serif, theme.accent_gold)
        t_head.setToolTip(NAMING_HEAD_TOOLTIP)
        t_lay.addWidget(t_head)

        # Filename Template label + subtle red flame on its right side
        fn_hdr = QHBoxLayout()
        fn_hdr.setContentsMargins(0, 0, 0, 0)
        fn_hdr.setSpacing(6)
        fn_lbl = QLabel("Filename Template")
        fn_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 13px; background: transparent;")
        fn_hdr.addWidget(fn_lbl)
        self._filename_flame = RedFlameIndicator()
        fn_hdr.addWidget(self._filename_flame)
        fn_hdr.addStretch(1)
        t_lay.addLayout(fn_hdr)

        self.filename_edit = QLineEdit(config.filename_template)
        self.filename_edit.setToolTip(FILENAME_TOOLTIP)
        self.filename_edit.textChanged.connect(self._refresh_validation_and_preview)
        t_lay.addWidget(self.filename_edit)

        # Tag label + subtle red flame on its right side
        tag_hdr = QHBoxLayout()
        tag_hdr.setContentsMargins(0, 0, 0, 0)
        tag_hdr.setSpacing(6)
        tag_lbl = QLabel("Tag")
        tag_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 13px; background: transparent;")
        tag_hdr.addWidget(tag_lbl)
        self._tag_flame = RedFlameIndicator()
        tag_hdr.addWidget(self._tag_flame)
        tag_hdr.addStretch(1)
        t_lay.addLayout(tag_hdr)

        self.tag_edit = QLineEdit(config.tag)
        self.tag_edit.setPlaceholderText("Optional tag (blank defaults to IMG / VID)")
        self.tag_edit.setToolTip("Custom word inserted wherever TAG appears. Leave blank to default to IMG or VID.")
        self.tag_edit.textChanged.connect(self._refresh_validation_and_preview)
        t_lay.addWidget(self.tag_edit)

        # Borderless preview matching the panel color directly below Tag
        self._preview_lbl = QLabel("")
        self._preview_lbl.setWordWrap(True)
        self._preview_lbl.setToolTip("Live example using Friday, October 11, 1991 at 10:45 (defaults to IMG).")
        self._preview_lbl.setStyleSheet(
            f"font-family: '{mono}'; font-size: 13px; font-weight: 700; "
            f"color: {theme.accent_ochre}; background: transparent; border: none; padding: 4px 2px;"
        )
        t_lay.addWidget(self._preview_lbl)

        # Folder Layers with Blue-Fire checkboxes
        layer_hdr = QHBoxLayout()
        l_lbl = QLabel("Folder Layers")
        l_lbl.setToolTip("Uncheck every layer for flat renaming directly inside the destination folder.")
        l_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 13px; background: transparent;")
        layer_hdr.addWidget(l_lbl)
        layer_hdr.addStretch(1)

        add_layer_btn = MagicButton("+ Layer", theme, variant="subtle", height=30)
        add_layer_btn.setFixedWidth(96)
        add_layer_btn.clicked.connect(lambda: self._add_layer_row(FolderLayer("YY", True)))
        layer_hdr.addWidget(add_layer_btn)
        t_lay.addLayout(layer_hdr)

        self._layers_layout = QVBoxLayout()
        self._layers_layout.setSpacing(6)
        t_lay.addLayout(self._layers_layout)

        for layer in config.folder_layers:
            self._add_layer_row(layer)

        # Uncharted field with blinking yellow eye triangle
        unch_row = QHBoxLayout()
        unch_row.setSpacing(8)

        eye_icon = BlinkingEyeTriangle()
        eye_icon.setToolTip(UNCHARTED_TOOLTIP)
        unch_row.addWidget(eye_icon)

        self.uncharted_edit = QLineEdit(config.uncharted_folder)
        self.uncharted_edit.setPlaceholderText("uncharted")
        self.uncharted_edit.setToolTip(UNCHARTED_TOOLTIP)
        unch_row.addWidget(self.uncharted_edit, stretch=1)
        t_lay.addLayout(unch_row)

        lay.addWidget(tpl_card)

        # --- 2. Drive Amulet ---
        self.drive_amulet_section = DriveAmuletSection(theme)
        self.drive_amulet_section.testDriveRequested.connect(self.driveTestRequested.emit)
        self.drive_amulet_section.statusMessage.connect(self.driveNotice.emit)
        lay.addWidget(self.drive_amulet_section)

        # --- 3. Theme & Updates Side-by-Side ---
        side_row = QHBoxLayout()
        side_row.setSpacing(12)

        theme_card = GlassCard(theme, radius=14, strong=False)
        th_lay = QVBoxLayout(theme_card)
        th_lay.setContentsMargins(14, 12, 14, 12)
        th_lay.setSpacing(8)

        th_lay.addWidget(self._section_heading("THEME", serif, theme.accent_gold))

        self.theme_combo = QComboBox()
        for idx, spec in enumerate(list_themes()):
            self.theme_combo.addItem(spec.display_name, spec.id)
            if spec.id == config.theme:
                self.theme_combo.setCurrentIndex(idx)
        self.theme_combo.setToolTip("Select LESI's visual theme. More themes can be added here later.")
        self.theme_combo.currentIndexChanged.connect(self._on_theme_selected)
        th_lay.addWidget(self.theme_combo)
        th_lay.addStretch(1)
        side_row.addWidget(theme_card, stretch=1)

        upd_card = GlassCard(theme, radius=14, strong=False)
        u_lay = QVBoxLayout(upd_card)
        u_lay.setContentsMargins(14, 12, 14, 12)
        u_lay.setSpacing(8)

        u_head = self._section_heading("UPDATES", serif, theme.accent_gold)
        u_head.setToolTip(
            "Checks the latest commit on Raccoonatic/LESI.\n"
            "Updating backs up your current files first and rolls back automatically if anything fails."
        )
        u_lay.addWidget(u_head)

        self.update_status_lbl = QLabel("Not checked yet.")
        self.update_status_lbl.setWordWrap(True)
        self.update_status_lbl.setStyleSheet(f"color: {theme.text_muted}; font-size: 12px; background: transparent;")
        u_lay.addWidget(self.update_status_lbl)

        u_btns = QHBoxLayout()
        u_btns.setSpacing(6)
        self.check_upd_btn = MagicButton("Check", theme, variant="subtle", height=32)
        self.check_upd_btn.setToolTip("Check GitHub for a newer commit")
        self.check_upd_btn.clicked.connect(self.checkUpdatesRequested.emit)
        u_btns.addWidget(self.check_upd_btn, stretch=1)

        self.apply_upd_btn = MagicButton("Update", theme, variant="aquamarine", height=32)
        self.apply_upd_btn.setEnabled(False)
        self.apply_upd_btn.setToolTip("Back up current files, install update, or roll back on error")
        self.apply_upd_btn.clicked.connect(self.applyUpdateRequested.emit)
        u_btns.addWidget(self.apply_upd_btn, stretch=1)
        u_lay.addLayout(u_btns)
        side_row.addWidget(upd_card, stretch=1)

        lay.addLayout(side_row)
        lay.addStretch(1)

        # --- 4. Floating Bottom Buttons (Zero box behind them) ---
        self._footer_overlay = QWidget(self)
        self._footer_overlay.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._footer_overlay.setStyleSheet("background: transparent; border: none;")
        f_col = QVBoxLayout(self._footer_overlay)
        f_col.setContentsMargins(0, 0, 0, 0)
        f_col.setSpacing(2)

        self._saved_feedback = QLabel("")
        self._saved_feedback.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._saved_feedback.setStyleSheet(f"color: {theme.status_safe}; font-size: 13px; background: transparent;")
        self._saved_feedback.hide()
        f_col.addWidget(self._saved_feedback)

        self._feedback_timer = QTimer(self)
        self._feedback_timer.setSingleShot(True)
        self._feedback_timer.setInterval(3000)
        self._feedback_timer.timeout.connect(self._saved_feedback.hide)

        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(8)
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.defaults_btn = MagicButton("Defaults", theme, variant="violet", height=38)
        self.defaults_btn.setFixedWidth(122)
        self.defaults_btn.setToolTip("Restore default configuration")
        self.defaults_btn.clicked.connect(self._reset_defaults)
        footer.addWidget(self.defaults_btn)

        self.aiuto_btn = AiutoButton(theme)
        self.aiuto_btn.clicked.connect(self.faqRequested.emit)
        self.aiuto_btn.hoverProgressChanged.connect(self._on_aiuto_hover)
        footer.addWidget(self.aiuto_btn)

        self.save_btn = MagicButton("Apply", theme, variant="violet", height=38)
        self.save_btn.setFixedWidth(122)
        self.save_btn.setToolTip("Save and apply your current settings")
        self.save_btn.clicked.connect(self._emit_save)
        footer.addWidget(self.save_btn)

        f_col.addLayout(footer)
        self._footer_overlay.raise_()

        self._refresh_validation_and_preview()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        w, h = self.width(), self.height()
        footer_w = min(w - 24, 420)
        footer_h = 84
        self._footer_overlay.setGeometry((w - footer_w) // 2, h - footer_h - 8, footer_w, footer_h)
        self._footer_overlay.raise_()

    @staticmethod
    def _serif_font(serif_family: str, size: int) -> QFont:
        f = QFont(serif_family, size)
        f.setWeight(QFont.Weight.Bold)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.1)
        return f

    def _section_heading(self, text: str, serif_family: str, color: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setFont(self._serif_font(serif_family, 13))
        lbl.setStyleSheet(f"color: {color}; background: transparent;")
        return lbl

    def _on_aiuto_hover(self, progress: float) -> None:
        sibling_scale = 1.0 - 0.14 * progress
        self.defaults_btn.set_scale_factor(sibling_scale)
        self.save_btn.set_scale_factor(sibling_scale)

    def _add_layer_row(self, layer: FolderLayer) -> None:
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)

        cb = BlueFireCheckBox("", self._theme, checked=layer.enabled)
        cb.setToolTip("Toggle this folder layer on or off")
        cb.toggled.connect(lambda _c: self._refresh_validation_and_preview())
        row.addWidget(cb)

        edit = QLineEdit(layer.template)
        edit.setToolTip(FOLDER_LAYER_TOOLTIP)
        edit.textChanged.connect(self._refresh_validation_and_preview)
        row.addWidget(edit, stretch=1)

        flame = RedFlameIndicator()
        row.addWidget(flame)

        rm_btn = QPushButton("✕")
        rm_btn.setFixedSize(28, 28)
        rm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        rm_btn.setToolTip("Remove this folder layer")
        rm_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {self._theme.text_muted}; border: none; font-weight: bold; font-size: 14px; }}"
            f"QPushButton:hover {{ color: {self._theme.status_error}; }}"
        )
        row.addWidget(rm_btn)

        row_obj = _LayerRow(container=container, enabled_cb=cb, edit=edit, flame=flame)
        self._layer_rows.append(row_obj)
        rm_btn.clicked.connect(lambda: self._remove_layer_row(row_obj))
        self._layers_layout.addWidget(container)
        self._refresh_validation_and_preview()

    def _remove_layer_row(self, row_obj: _LayerRow) -> None:
        if row_obj in self._layer_rows:
            self._layer_rows.remove(row_obj)
            row_obj.container.deleteLater()
            self._refresh_validation_and_preview()

    def current_layers(self) -> list[FolderLayer]:
        return [
            FolderLayer(template=r.edit.text(), enabled=r.enabled_cb.isChecked())
            for r in self._layer_rows
        ]

    def validate_templates(self) -> tuple[bool, Optional[str]]:
        first_err: Optional[str] = None
        all_ok = True

        # 1. Validate Filename Template -> subtle red border + flame next to label
        fn_res = validate_template(self.filename_edit.text(), is_folder=False)
        if not fn_res.is_valid:
            all_ok = False
            first_err = fn_res.error or "Invalid filename template."
            self.filename_edit.setStyleSheet(_ERROR_INPUT_STYLE)
            self._filename_flame.set_error(first_err)
        else:
            self.filename_edit.setStyleSheet("")
            self._filename_flame.set_error(None)

        # 2. Validate Tag -> subtle red border + flame next to Tag label
        tag_err = _validate_tag_input(self.tag_edit.text())
        if tag_err is not None:
            all_ok = False
            self.tag_edit.setStyleSheet(_ERROR_INPUT_STYLE)
            self._tag_flame.set_error(tag_err)
            if first_err is None:
                first_err = tag_err
        else:
            self.tag_edit.setStyleSheet("")
            self._tag_flame.set_error(None)

        # 3. Validate enabled Folder Layers -> subtle red border + flame next to row
        for row in self._layer_rows:
            if not row.enabled_cb.isChecked():
                row.edit.setStyleSheet("")
                row.flame.set_error(None)
                continue
            res = validate_template(row.edit.text(), is_folder=True)
            if not res.is_valid:
                all_ok = False
                err_msg = res.error or "Invalid folder template."
                row.edit.setStyleSheet(_ERROR_INPUT_STYLE)
                row.flame.set_error(err_msg)
                if first_err is None:
                    first_err = err_msg
            else:
                row.edit.setStyleSheet("")
                row.flame.set_error(None)

        return all_ok, first_err

    def _refresh_validation_and_preview(self) -> None:
        valid, _ = self.validate_templates()
        if hasattr(self, "save_btn"):
            self.save_btn.setEnabled(valid)

        _, _, mono = get_font_families()
        if not valid:
            # Keep the preview subtle (dimmed) instead of repeating the error text here
            self._preview_lbl.setStyleSheet(
                f"font-family: '{mono}'; font-size: 13px; font-weight: 700; "
                f"color: {self._theme.text_muted}; background: transparent; border: none; padding: 4px 2px;"
            )
            return

        try:
            img_preview, _ = build_preview_lines(
                self.filename_edit.text(),
                self.current_layers(),
                self.tag_edit.text(),
            )
            self._preview_lbl.setStyleSheet(
                f"font-family: '{mono}'; font-size: 13px; font-weight: 700; "
                f"color: {self._theme.accent_ochre}; background: transparent; border: none; padding: 4px 2px;"
            )
            self._preview_lbl.setText(img_preview)
        except Exception:
            self._preview_lbl.setStyleSheet(
                f"font-family: '{mono}'; font-size: 13px; font-weight: 700; "
                f"color: {self._theme.text_muted}; background: transparent; border: none; padding: 4px 2px;"
            )

    def _on_theme_selected(self) -> None:
        theme_id = str(self.theme_combo.currentData() or "midnight_slate")
        self.themeChanged.emit(theme_id)

    def _reset_defaults(self) -> None:
        defaults = OrganizerConfig()
        self.filename_edit.setText(defaults.filename_template)
        self.tag_edit.setText(defaults.tag)
        self.uncharted_edit.setText(defaults.uncharted_folder)

        for row in list(self._layer_rows):
            row.container.deleteLater()
        self._layer_rows.clear()
        for layer in defaults.folder_layers:
            self._add_layer_row(layer)

        self._show_transient_feedback("Defaults restored — click Apply to save.")
        self.driveNotice.emit(
            "Defaults Restored",
            "Default naming settings loaded (click Apply to save).",
            "info",
        )
        self._refresh_validation_and_preview()

    def _show_transient_feedback(self, message: str) -> None:
        """Display a brief inline notice that disappears automatically after 3 seconds and logs to lesi.log."""
        self._saved_feedback.setText(message)
        self._saved_feedback.show()
        self._feedback_timer.start(3000)
        logger.info("Settings notice: %s", message)

    def build_config_snapshot(self, base: OrganizerConfig) -> OrganizerConfig:
        uncharted = sanitize_filename(self.uncharted_edit.text()) or "uncharted"
        return OrganizerConfig(
            filename_template=self.filename_edit.text(),
            tag=self.tag_edit.text(),
            folder_layers=self.current_layers(),
            uncharted_folder=uncharted,
            mode=base.mode,
            extensions=list(base.extensions),
            recursive=base.recursive,
            theme=str(self.theme_combo.currentData() or base.theme),
        )

    def _emit_save(self) -> None:
        valid, _ = self.validate_templates()
        if not valid:
            return
        updated = self.build_config_snapshot(self._config)
        self._config = updated
        self.settingsSaved.emit(updated)
        self._show_transient_feedback("✦ Applied & saved to ~/.lesi/settings.json")

    def set_update_state(
        self,
        message: str,
        *,
        can_update: bool,
        busy: bool = False,
        tone: str = "muted",
    ) -> None:
        color_map = {
            "muted": self._theme.text_muted,
            "safe": self._theme.status_safe,
            "gold": self._theme.accent_gold,
            "error": self._theme.status_error,
        }
        self.update_status_lbl.setText(message)
        self.update_status_lbl.setStyleSheet(
            f"color: {color_map.get(tone, self._theme.text_muted)}; font-size: 12px; background: transparent;"
        )
        self.check_upd_btn.setEnabled(not busy)
        self.apply_upd_btn.setEnabled(can_update and not busy)
