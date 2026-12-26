# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    settings_drawer.py                             ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:31:34 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 21:14:47 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.models import FolderLayer, OrganizerConfig
from core.template_engine import sanitize_filename, validate_template
from ui.amulet import DriveAmuletSection
from ui.assets import build_preview_lines
from ui.theme import ThemeSpec, get_font_families, list_themes
from ui.widgets import AiutoButton, GlassCard, MagicButton

TOKEN_TOOLTIP = (
    "Allowed tokens only (longest-match-first):\n"
    "YY (1991) • Y (91) • MMM (October) • MM (Oct) • M (10) • D (11)\n"
    "DDD (Friday) • DD (Fri) • H (10) • m (45)\n"
    "TAG (custom text or IMG/VID) • TYPE (always IMG or VID)\n\n"
    "Cross-OS punctuation (- _ . ( ) [ ] spaces) is allowed. No stray letters or numbers."
)


@dataclass
class _LayerRow:
    container: QWidget
    enabled_cb: QCheckBox
    edit: QLineEdit
    err_lbl: QLabel


class SettingsDrawer(GlassCard):
    """Wide right-sliding frosted Settings panel anchored to the bottom-right bobbing cog."""

    settingsSaved = Signal(object)       # Emits updated OrganizerConfig
    themeChanged = Signal(str)           # Emits theme_id
    checkUpdatesRequested = Signal()
    applyUpdateRequested = Signal()
    driveTestRequested = Signal()
    faqRequested = Signal()
    driveNotice = Signal(str, str, str)  # title, short, kind

    def __init__(self, config: OrganizerConfig, theme: ThemeSpec, parent: Optional[QWidget] = None) -> None:
        super().__init__(theme, radius=18, strong=True, parent=parent)
        self._config = config
        self._theme = theme
        self._layer_rows: list[_LayerRow] = []

        serif, _, mono = get_font_families()

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 14)
        root.setSpacing(10)

        title = QLabel("✦  Settings")
        title_font = QFont(serif, 19)
        title_font.setWeight(QFont.Weight.Bold)
        title.setFont(title_font)
        title.setStyleSheet(f"color: {theme.accent_gold}; background: transparent;")
        root.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(0, 2, 8, 6)
        lay.setSpacing(14)
        scroll.setWidget(body)
        root.addWidget(scroll, stretch=1)

        # --- 1. Live Preview (October 11, 1991 at 10:45) + TAG ---
        preview_card = GlassCard(theme, radius=14, strong=False)
        p_lay = QVBoxLayout(preview_card)
        p_lay.setContentsMargins(14, 12, 14, 12)
        p_lay.setSpacing(8)

        p_head = self._section_heading("LIVE FORMAT PREVIEW", serif, theme.accent_gold)
        p_head.setToolTip("Preview always uses Friday, October 11, 1991 at 10:45 as the anchor date.")
        p_lay.addWidget(p_head)

        self._preview_img_lbl = QLabel("")
        self._preview_img_lbl.setWordWrap(True)
        self._preview_img_lbl.setStyleSheet(
            f"font-family: '{mono}'; font-size: 13px; font-weight: 700; color: {theme.text_primary}; background: transparent;"
        )
        p_lay.addWidget(self._preview_img_lbl)

        self._preview_vid_lbl = QLabel("")
        self._preview_vid_lbl.setWordWrap(True)
        self._preview_vid_lbl.setStyleSheet(
            f"font-family: '{mono}'; font-size: 12px; color: {theme.text_muted}; background: transparent;"
        )
        p_lay.addWidget(self._preview_vid_lbl)

        tag_row = QHBoxLayout()
        tag_lbl = QLabel("TAG")
        tag_lbl.setFixedWidth(54)
        tag_lbl.setStyleSheet(f"color: {theme.accent_ochre}; font-weight: 700; font-size: 13px; background: transparent;")
        tag_lbl.setToolTip("Custom word inserted wherever TAG appears. Leave blank to default to IMG or VID.")
        tag_row.addWidget(tag_lbl)

        self.tag_edit = QLineEdit(config.tag)
        self.tag_edit.setPlaceholderText("Optional tag (blank = IMG / VID)")
        self.tag_edit.setToolTip("Custom text for the TAG token. Unsafe Windows characters are stripped automatically.")
        self.tag_edit.textChanged.connect(self._refresh_validation_and_preview)
        tag_row.addWidget(self.tag_edit, stretch=1)
        p_lay.addLayout(tag_row)
        lay.addWidget(preview_card)

        # --- 2. Filename Slug & Folder Layers ---
        tpl_card = GlassCard(theme, radius=14, strong=False)
        t_lay = QVBoxLayout(tpl_card)
        t_lay.setContentsMargins(14, 12, 14, 12)
        t_lay.setSpacing(8)

        t_head = self._section_heading("NAMING & FOLDER STRUCTURE", serif, theme.accent_gold)
        t_head.setToolTip(TOKEN_TOOLTIP)
        t_lay.addWidget(t_head)

        fn_lbl = QLabel("Filename Slug")
        fn_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 12px; background: transparent;")
        t_lay.addWidget(fn_lbl)

        self.filename_edit = QLineEdit(config.filename_template)
        self.filename_edit.setToolTip(TOKEN_TOOLTIP)
        self.filename_edit.textChanged.connect(self._refresh_validation_and_preview)
        t_lay.addWidget(self.filename_edit)

        self._filename_err_lbl = QLabel("")
        self._filename_err_lbl.setWordWrap(True)
        self._filename_err_lbl.setStyleSheet(f"color: {theme.status_error}; font-size: 12px; background: transparent;")
        self._filename_err_lbl.hide()
        t_lay.addWidget(self._filename_err_lbl)

        layer_hdr = QHBoxLayout()
        l_lbl = QLabel("Folder Layers")
        l_lbl.setToolTip("Uncheck every layer for flat renaming directly inside the destination folder.")
        l_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 12px; background: transparent;")
        layer_hdr.addWidget(l_lbl)
        layer_hdr.addStretch(1)

        add_layer_btn = MagicButton("+ Layer", theme, variant="subtle", height=28)
        add_layer_btn.setFixedWidth(92)
        add_layer_btn.clicked.connect(lambda: self._add_layer_row(FolderLayer("YY", True)))
        layer_hdr.addWidget(add_layer_btn)
        t_lay.addLayout(layer_hdr)

        self._layers_layout = QVBoxLayout()
        self._layers_layout.setSpacing(6)
        t_lay.addLayout(self._layers_layout)

        for layer in config.folder_layers:
            self._add_layer_row(layer)

        unch_row = QHBoxLayout()
        unch_lbl = QLabel("Uncharted")
        unch_lbl.setFixedWidth(84)
        unch_lbl.setToolTip("Subfolder where corrupt or dateless files are kept untouched.")
        unch_lbl.setStyleSheet(f"color: {theme.text_secondary}; font-size: 12px; background: transparent;")
        unch_row.addWidget(unch_lbl)

        self.uncharted_edit = QLineEdit(config.uncharted_folder)
        self.uncharted_edit.setToolTip("Folder name for files with corrupt or missing date metadata.")
        unch_row.addWidget(self.uncharted_edit, stretch=1)
        t_lay.addLayout(unch_row)
        lay.addWidget(tpl_card)

        # --- 3. Drive Amulet (Google Drive OAuth Keys + Glowing Amulet) ---
        self.drive_amulet_section = DriveAmuletSection(theme)
        self.drive_amulet_section.testDriveRequested.connect(self.driveTestRequested.emit)
        self.drive_amulet_section.statusMessage.connect(self.driveNotice.emit)
        lay.addWidget(self.drive_amulet_section)

        # --- 4. Appearance Theme Selector ---
        theme_card = GlassCard(theme, radius=14, strong=False)
        th_lay = QVBoxLayout(theme_card)
        th_lay.setContentsMargins(14, 12, 14, 12)
        th_lay.setSpacing(6)

        th_lay.addWidget(self._section_heading("APPEARANCE THEME", serif, theme.accent_gold))

        self.theme_combo = QComboBox()
        for idx, spec in enumerate(list_themes()):
            self.theme_combo.addItem(spec.display_name, spec.id)
            if spec.id == config.theme:
                self.theme_combo.setCurrentIndex(idx)
        self.theme_combo.setToolTip("Select LESI's visual theme. More themes can be added here later.")
        self.theme_combo.currentIndexChanged.connect(self._on_theme_selected)
        th_lay.addWidget(self.theme_combo)
        lay.addWidget(theme_card)

        # --- 5. GitHub Updates (Check + Safe Update with Rollback) ---
        upd_card = GlassCard(theme, radius=14, strong=False)
        u_lay = QVBoxLayout(upd_card)
        u_lay.setContentsMargins(14, 12, 14, 12)
        u_lay.setSpacing(8)

        u_head = self._section_heading("UPDATES (GITHUB)", serif, theme.accent_gold)
        u_head.setToolTip(
            "Checks the latest commit on Raccoonatic/LESI.\n"
            "Updating backs up your current files first and rolls back automatically if anything fails."
        )
        u_lay.addWidget(u_head)

        self.update_status_lbl = QLabel("Not checked yet this session.")
        self.update_status_lbl.setWordWrap(True)
        self.update_status_lbl.setStyleSheet(f"color: {theme.text_muted}; font-size: 12px; background: transparent;")
        u_lay.addWidget(self.update_status_lbl)

        u_btns = QHBoxLayout()
        u_btns.setSpacing(8)
        self.check_upd_btn = MagicButton("Check for Updates", theme, variant="subtle", height=34)
        self.check_upd_btn.clicked.connect(self.checkUpdatesRequested.emit)
        u_btns.addWidget(self.check_upd_btn, stretch=1)

        self.apply_upd_btn = MagicButton("Update", theme, variant="aquamarine", height=34)
        self.apply_upd_btn.setEnabled(False)
        self.apply_upd_btn.setToolTip("Backs up current files, installs the latest GitHub commit, or rolls back on error.")
        self.apply_upd_btn.clicked.connect(self.applyUpdateRequested.emit)
        u_btns.addWidget(self.apply_upd_btn)
        u_lay.addLayout(u_btns)
        lay.addWidget(upd_card)

        # --- 6. Save / Defaults Bar ---
        save_bar = QHBoxLayout()
        save_bar.setSpacing(10)
        reset_btn = MagicButton("Defaults", theme, variant="subtle", height=36)
        reset_btn.setFixedWidth(112)
        reset_btn.clicked.connect(self._reset_defaults)
        save_bar.addWidget(reset_btn)

        save_bar.addStretch(1)

        self.save_btn = MagicButton("Save Settings", theme, variant="violet", height=36)
        self.save_btn.setFixedWidth(150)
        self.save_btn.clicked.connect(self._emit_save)
        save_bar.addWidget(self.save_btn)
        lay.addLayout(save_bar)

        self._saved_feedback = QLabel("")
        self._saved_feedback.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._saved_feedback.setStyleSheet(f"color: {theme.status_safe}; font-size: 12px; background: transparent;")
        lay.addWidget(self._saved_feedback)

        # --- 7. Mysterious 'Aiuto' Button at the Very Bottom ---
        self.aiuto_btn = AiutoButton(theme)
        self.aiuto_btn.clicked.connect(self.faqRequested.emit)
        lay.addWidget(self.aiuto_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        lay.addStretch(1)
        self._refresh_validation_and_preview()

    @staticmethod
    def _section_heading(text: str, serif_family: str, color: str) -> QLabel:
        lbl = QLabel(text)
        font = QFont(serif_family, 12)
        font.setWeight(QFont.Weight.Bold)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.0)
        lbl.setFont(font)
        lbl.setStyleSheet(f"color: {color}; background: transparent;")
        return lbl

    def _add_layer_row(self, layer: FolderLayer) -> None:
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        v = QVBoxLayout(container)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)

        cb = QCheckBox("")
        cb.setChecked(layer.enabled)
        cb.stateChanged.connect(self._refresh_validation_and_preview)
        row.addWidget(cb)

        edit = QLineEdit(layer.template)
        edit.setToolTip(TOKEN_TOOLTIP)
        edit.textChanged.connect(self._refresh_validation_and_preview)
        row.addWidget(edit, stretch=1)

        rm_btn = QPushButton("✕")
        rm_btn.setFixedSize(28, 28)
        rm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        rm_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {self._theme.text_muted}; border: none; font-weight: bold; font-size: 13px; }}"
            f"QPushButton:hover {{ color: {self._theme.status_error}; }}"
        )
        row.addWidget(rm_btn)
        v.addLayout(row)

        err_lbl = QLabel("")
        err_lbl.setWordWrap(True)
        err_lbl.setStyleSheet(f"color: {self._theme.status_error}; font-size: 11px; background: transparent;")
        err_lbl.hide()
        v.addWidget(err_lbl)

        row_obj = _LayerRow(container=container, enabled_cb=cb, edit=edit, err_lbl=err_lbl)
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
        fn_res = validate_template(self.filename_edit.text(), is_folder=False)
        first_err: Optional[str] = None
        if not fn_res.is_valid:
            first_err = fn_res.error
            self._filename_err_lbl.setText(fn_res.error or "Invalid filename template.")
            self._filename_err_lbl.show()
        else:
            self._filename_err_lbl.hide()

        all_ok = fn_res.is_valid
        for row in self._layer_rows:
            if not row.enabled_cb.isChecked():
                row.err_lbl.hide()
                continue
            res = validate_template(row.edit.text(), is_folder=True)
            if not res.is_valid:
                all_ok = False
                row.err_lbl.setText(res.error or "Invalid folder template.")
                row.err_lbl.show()
                if first_err is None:
                    first_err = res.error
            else:
                row.err_lbl.hide()

        return all_ok, first_err

    def _refresh_validation_and_preview(self) -> None:
        valid, err = self.validate_templates()
        if hasattr(self, "save_btn"):
            self.save_btn.setEnabled(valid)

        if not valid:
            self._preview_img_lbl.setText(f"⚠ {err}")
            self._preview_img_lbl.setStyleSheet(f"color: {self._theme.status_error}; font-size: 12px; background: transparent;")
            self._preview_vid_lbl.setText("")
            return

        _, _, mono = get_font_families()
        try:
            img_p, vid_p = build_preview_lines(
                self.filename_edit.text(),
                self.current_layers(),
                self.tag_edit.text(),
            )
            self._preview_img_lbl.setStyleSheet(
                f"font-family: '{mono}'; font-size: 13px; font-weight: 700; color: {self._theme.text_primary}; background: transparent;"
            )
            self._preview_img_lbl.setText(f"IMG:  {img_p}")
            self._preview_vid_lbl.setText(f"VID:  {vid_p}")
        except Exception as exc:
            self._preview_img_lbl.setText(f"⚠ {exc}")
            self._preview_img_lbl.setStyleSheet(f"color: {self._theme.status_error}; font-size: 12px; background: transparent;")
            self._preview_vid_lbl.setText("")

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

        self._saved_feedback.setText("Defaults restored — click Save Settings to persist.")
        self._refresh_validation_and_preview()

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
        self._saved_feedback.setText("✦ Saved to ~/.lesi/settings.json")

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
