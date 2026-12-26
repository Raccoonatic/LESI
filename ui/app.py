# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    app.py                                         ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:37:02 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:37:13 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Optional

from PySide6.QtCore import (
    QEasingCurve,
    QObject,
    QPoint,
    QPropertyAnimation,
    Qt,
    Signal,
)
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QGraphicsBlurEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from core.config_store import DEFAULT_CONFIG_PATH, load_config, save_config
from core.executor import (
    DEFAULT_MANIFEST_DIR,
    InsufficientDestinationSpaceError,
    execute_plan,
    undo_manifest,
)
from core.logger import get_logger
from core.models import ExecutionPlan, OpAction, OperationMode, OrganizerConfig, RunManifest
from core.planner import build_execution_plan
from core.updater import UpdateFailedError, apply_update, check_for_updates
from providers.gdrive import GoogleDriveProvider
from providers.local import LocalProvider
from providers.router import get_providers_for_pair, resolve_provider
from ui.assets import (
    AssetManager,
    MediaFilterMode,
    extensions_for_media_mode,
    find_latest_manifest,
    format_bytes,
    get_project_root,
    media_mode_from_extensions,
)
from ui.background import CosmicBackdrop
from ui.modals import (
    AboutDialogCard,
    BlurModalOverlay,
    ConfirmActionCard,
    ErrorDialogCard,
    PreFlightDialogCard,
)
from ui.notifications import NotificationsDrawer, NotificationStore
from ui.progress_window import FloatingProgressWindow
from ui.settings_drawer import SettingsDrawer
from ui.theme import build_global_stylesheet, get_font_families, get_theme
from ui.widgets import (
    FloatingCornerTrigger,
    GlassCard,
    MagicButton,
    MagicPathField,
    TriMediaSwitch,
)

logger = get_logger(__name__)

_DRAWER_MARGIN = 14


class _WorkerBridge(QObject):
    """Thread-safe signal bridge so background threads always update Qt on the main thread."""

    verifyDone = Signal(bool, bool, str)             # is_dest, ok, message
    preflightReady = Signal(object, object, object)  # plan, src_p, dst_p
    preflightFailed = Signal(str)
    execProgress = Signal(int, int, str)
    execFinished = Signal(object, object)            # manifest, manifest_path
    execFailed = Signal(str, str)                    # heading, message
    undoFinished = Signal(object, int, object)       # manifest_path, reverted, errors
    undoFailed = Signal(str)
    updateCheckDone = Signal(object)                 # UpdateCheckResult
    updateCheckFailed = Signal(str)
    updateApplyDone = Signal(object)                 # UpdateApplyResult
    updateApplyFailed = Signal(str)


class LesiMainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.config_data: OrganizerConfig = load_config(DEFAULT_CONFIG_PATH)
        self.theme = get_theme(self.config_data.theme)
        self.assets = AssetManager()
        self.notifications_store = NotificationStore()
        self.local_provider = LocalProvider()
        self.gdrive_provider = GoogleDriveProvider()
        self._busy = False
        self._settings_open = False
        self._notif_open = False
        self._progress_win: Optional[FloatingProgressWindow] = None

        self.setWindowTitle("L.E.S.I. — Local & External Storage Indexer")
        self.setWindowIcon(self.assets.get_window_icon())
        self.setStyleSheet(build_global_stylesheet(self.theme))

        # Launch centered covering ~25% of total screen area (50% W x 50% H), fully resizable
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            init_w = max(760, int(geo.width() * 0.50))
            init_h = max(540, int(geo.height() * 0.50))
            self.resize(init_w, init_h)
            self.move(
                geo.left() + (geo.width() - init_w) // 2,
                geo.top() + (geo.height() - init_h) // 2,
            )
        else:
            self.resize(920, 620)
        self.setMinimumSize(720, 520)

        self._bridge = _WorkerBridge(self)
        self._connect_bridge()

        # Root container holds:
        #   1) _stage (backdrop + workspace + drawers + corner buttons) -> blurred during popups
        #   2) _modal_overlay (frosted popup on top, razor sharp, locks everything behind it)
        self._root = QWidget(self)
        self.setCentralWidget(self._root)

        self._stage = QWidget(self._root)
        self._blur_effect = QGraphicsBlurEffect(self._stage)
        self._blur_effect.setBlurRadius(0.0)
        self._stage.setGraphicsEffect(self._blur_effect)

        self._backdrop = CosmicBackdrop(self.theme, self._stage)
        self._build_workspace()
        self._build_drawers_and_triggers()

        self._modal_overlay = BlurModalOverlay(self._root)

        # Click-outside scrim to close drawers cleanly
        self._drawer_scrim = QWidget(self._stage)
        self._drawer_scrim.setStyleSheet("background: rgba(6, 10, 18, 95);")
        self._drawer_scrim.hide()
        self._drawer_scrim.mousePressEvent = self._on_scrim_clicked  # type: ignore[method-assign]

        # Re-raise drawers & floating corner icons above the scrim
        self._settings_drawer.raise_()
        self._notif_drawer.raise_()
        self._cog_btn.raise_()
        self._lantern_btn.raise_()

    # ------------------------------------------------------------------
    # Workspace Construction (Clean, No Top Nav Bar)
    # ------------------------------------------------------------------

    def _build_workspace(self) -> None:
        serif, sans, _ = get_font_families()

        self._workspace = QWidget(self._stage)
        self._workspace.setStyleSheet("background: transparent;")
        self._ws_layout = QVBoxLayout(self._workspace)
        self._ws_layout.setContentsMargins(46, 26, 46, 32)
        self._ws_layout.setSpacing(14)

        # Minimal floating brand mark + wordmark (no heavy navbar)
        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        mark = self.assets.compact_mark(34)
        if mark is not None:
            mark_lbl = QLabel()
            mark_lbl.setPixmap(mark)
            mark_lbl.setCursor(Qt.CursorShape.PointingHandCursor)
            mark_lbl.setToolTip("About L.E.S.I.")
            mark_lbl.mousePressEvent = lambda _e: self._open_about()  # type: ignore[method-assign]
            top_row.addWidget(mark_lbl)

        wordmark = QLabel("L.E.S.I.")
        w_font = QFont(serif, 20)
        w_font.setWeight(QFont.Weight.Bold)
        wordmark.setFont(w_font)
        wordmark.setCursor(Qt.CursorShape.PointingHandCursor)
        wordmark.setToolTip("Click to view About L.E.S.I.")
        wordmark.mousePressEvent = lambda _e: self._open_about()  # type: ignore[method-assign]
        top_row.addWidget(wordmark)

        subtitle = QLabel("Local & External Storage Indexer")
        subtitle.setStyleSheet(f"color: {self.theme.text_muted}; font-size: 11px; padding-top: 4px;")
        top_row.addWidget(subtitle)
        top_row.addStretch(1)
        self._ws_layout.addLayout(top_row)

        self._ws_layout.addStretch(1)

        # Centered responsive stack
        self._center_wrap = QWidget()
        self._center_wrap.setStyleSheet("background: transparent;")
        self._center_layout = QVBoxLayout(self._center_wrap)
        self._center_layout.setContentsMargins(0, 0, 0, 0)
        self._center_layout.setSpacing(14)

        # Source & Destination frosted fields with magic swirl verification
        self.source_field = MagicPathField(
            "SOURCE",
            "Select a local folder or paste a Google Drive folder link…",
            "Choose a folder on this computer or paste any Google Drive folder URL to organize.",
            self.theme,
        )
        self.source_field.browseClicked.connect(lambda: self._browse_folder(is_dest=False))
        self.source_field.verifyClicked.connect(lambda: self._verify_folder(is_dest=False))
        self._center_layout.addWidget(self.source_field)

        self.dest_field = MagicPathField(
            "DESTINATION",
            "Select a local folder or paste a Google Drive folder link…",
            "Where LESI places your sorted archive. Works with Local→Local, Drive→Drive, Local→Drive, and Drive→Local.",
            self.theme,
        )
        self.dest_field.browseClicked.connect(lambda: self._browse_folder(is_dest=True))
        self.dest_field.verifyClicked.connect(lambda: self._verify_folder(is_dest=True))
        self._center_layout.addWidget(self.dest_field)

        # Controls Frosted Card (Mode + Animated Photos/Both/Videos Switch + Subfolders)
        controls_card = GlassCard(self.theme, radius=15, strong=False)
        c_lay = QVBoxLayout(controls_card)
        c_lay.setContentsMargins(16, 14, 16, 14)
        c_lay.setSpacing(12)

        row_top = QHBoxLayout()
        row_top.setSpacing(14)

        mode_lbl = QLabel("MODE")
        mode_lbl.setStyleSheet(
            f"color: {self.theme.accent_ochre}; font-size: 10px; font-weight: 700; letter-spacing: 1.2px; background: transparent;"
        )
        row_top.addWidget(mode_lbl)

        self.copy_radio = QRadioButton("Copy")
        self.copy_radio.setToolTip("Safe default: leaves all original files completely untouched.")
        self.move_radio = QRadioButton("Move")
        self.move_radio.setToolTip("Safe move: Copy → MD5 bit-for-bit verification → send original to Trash.")
        if self.config_data.mode == OperationMode.MOVE:
            self.move_radio.setChecked(True)
        else:
            self.copy_radio.setChecked(True)
        row_top.addWidget(self.copy_radio)
        row_top.addWidget(self.move_radio)

        row_top.addStretch(1)

        self.recursive_cb = QCheckBox("Subfolders")
        self.recursive_cb.setChecked(self.config_data.recursive)
        self.recursive_cb.setToolTip("Also scan nested folders inside the Source directory.")
        row_top.addWidget(self.recursive_cb)
        c_lay.addLayout(row_top)

        # Animated 3-way Photos / Both / Videos squish switch
        switch_row = QHBoxLayout()
        switch_row.setSpacing(12)
        media_lbl = QLabel("MEDIA")
        media_lbl.setStyleSheet(
            f"color: {self.theme.accent_ochre}; font-size: 10px; font-weight: 700; letter-spacing: 1.2px; background: transparent;"
        )
        switch_row.addWidget(media_lbl)

        initial_media = media_mode_from_extensions(self.config_data.extensions)
        self.media_switch = TriMediaSwitch(self.theme, initial=initial_media)
        self.media_switch.setToolTip(
            "Photos: .jpg, .jpeg, .png, .heic, .heif, .webp, .gif, .bmp, .tif, .raw, .cr2, .nef, .arw, .dng\n"
            "Videos: .mp4, .mov, .avi, .mkv, .wmv, .m4v, .3gp, .webm, .mts\n"
            "Both: Organize all photos and videos together in one run."
        )
        switch_row.addWidget(self.media_switch, stretch=1)
        c_lay.addLayout(switch_row)

        self._center_layout.addWidget(controls_card)

        # Primary Action Buttons (Undo in reddish-magenta, GO! in aquamarine bright green)
        action_row = QHBoxLayout()
        action_row.setSpacing(14)

        self.undo_btn = MagicButton("↺  Undo Last Run", self.theme, variant="magenta", height=42)
        self.undo_btn.setMinimumWidth(168)
        self.undo_btn.setToolTip("Cleanly revert the most recent run using its saved undo manifest.")
        self.undo_btn.clicked.connect(self._prompt_undo_last_run)
        action_row.addWidget(self.undo_btn)

        action_row.addStretch(1)

        self.go_btn = MagicButton("GO!  ✦", self.theme, variant="aquamarine", height=44)
        self.go_btn.setMinimumWidth(190)
        go_font = QFont(sans, 11)
        go_font.setWeight(QFont.Weight.Bold)
        self.go_btn.setFont(go_font)
        self.go_btn.setToolTip("Scan files, verify free space, and open Pre-Flight Confirmation.")
        self.go_btn.clicked.connect(self._start_preflight)
        action_row.addWidget(self.go_btn)

        self._center_layout.addLayout(action_row)

        self._ws_layout.addWidget(self._center_wrap, alignment=Qt.AlignmentFlag.AlignHCenter)
        self._ws_layout.addStretch(2)

    # ------------------------------------------------------------------
    # Sliding Drawers & Floating Bobbing Corner Triggers
    # ------------------------------------------------------------------

    def _build_drawers_and_triggers(self) -> None:
        self._settings_drawer = SettingsDrawer(self.config_data, self.theme, self._stage)
        self._settings_drawer.settingsSaved.connect(self._on_settings_saved)
        self._settings_drawer.themeChanged.connect(self._on_theme_changed)
        self._settings_drawer.checkUpdatesRequested.connect(self._start_update_check)
        self._settings_drawer.applyUpdateRequested.connect(self._start_update_apply)

        self._notif_drawer = NotificationsDrawer(self.notifications_store, self.theme, self._stage)
        self._notif_drawer.unreadStateChanged.connect(self._on_unread_changed)

        self._cog_btn = FloatingCornerTrigger("cog", self.theme, self._stage)
        self._cog_btn.setToolTip("Open Settings")
        self._cog_btn.clicked.connect(self._toggle_settings_drawer)

        self._lantern_btn = FloatingCornerTrigger("lantern", self.theme, self._stage)
        self._lantern_btn.setToolTip("Open Notifications Lantern")
        self._lantern_btn.clicked.connect(self._toggle_notif_drawer)

        self._settings_anims: list[QPropertyAnimation] = []
        self._notif_anims: list[QPropertyAnimation] = []

    def _drawer_width(self) -> int:
        return max(320, min(420, int(self.width() * 0.42)))

    def _layout_floating_elements(self) -> None:
        w, h = self._root.width(), self._root.height()
        self._stage.setGeometry(0, 0, w, h)
        self._backdrop.setGeometry(0, 0, w, h)
        self._workspace.setGeometry(0, 0, w, h)
        self._drawer_scrim.setGeometry(0, 0, w, h)
        self._modal_overlay.setGeometry(0, 0, w, h)

        # Responsive sizing: adapt center panel width & margins to window size
        side_pad = max(44, min(110, int(w * 0.08)))
        self._ws_layout.setContentsMargins(side_pad, 24, side_pad, 36)
        self._center_wrap.setFixedWidth(min(740, max(540, w - side_pad * 2)))

        dw = self._drawer_width()
        dh = max(240, h - _DRAWER_MARGIN * 2)

        # Settings drawer (right edge) + Cog button
        sx = (w - dw - _DRAWER_MARGIN) if self._settings_open else (w + 16)
        self._settings_drawer.setGeometry(sx, _DRAWER_MARGIN, dw, dh)

        cog_x = (w - dw - _DRAWER_MARGIN - self._cog_btn.width() - 8) if self._settings_open else (w - self._cog_btn.width() - 18)
        cog_y = h - self._cog_btn.height() - 16
        self._cog_btn.move(cog_x, cog_y)

        # Notifications drawer (left edge) + Lantern button
        nx = _DRAWER_MARGIN if self._notif_open else (-dw - 16)
        self._notif_drawer.setGeometry(nx, _DRAWER_MARGIN, dw, dh)

        lan_x = (_DRAWER_MARGIN + dw + 8) if self._notif_open else 18
        lan_y = h - self._lantern_btn.height() - 16
        self._lantern_btn.move(lan_x, lan_y)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._layout_floating_elements()

    def _animate_pair(
        self,
        drawer: QWidget,
        trigger: QWidget,
        drawer_end: QPoint,
        trigger_end: QPoint,
        store_list: list[QPropertyAnimation],
    ) -> None:
        for anim in store_list:
            anim.stop()
        store_list.clear()

        for widget, end_pt in ((drawer, drawer_end), (trigger, trigger_end)):
            anim = QPropertyAnimation(widget, b"pos", self)
            anim.setDuration(300)
            anim.setStartValue(widget.pos())
            anim.setEndValue(end_pt)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.start()
            store_list.append(anim)

    def _toggle_settings_drawer(self) -> None:
        if self._notif_open:
            self._set_notif_open(False)
        self._set_settings_open(not self._settings_open)

    def _toggle_notif_drawer(self) -> None:
        if self._settings_open:
            self._set_settings_open(False)
        self._set_notif_open(not self._notif_open)

    def _set_settings_open(self, opening: bool) -> None:
        self._settings_open = opening
        w, h = self._root.width(), self._root.height()
        dw = self._drawer_width()
        self._settings_drawer.resize(dw, max(240, h - _DRAWER_MARGIN * 2))

        drawer_end = QPoint((w - dw - _DRAWER_MARGIN) if opening else (w + 16), _DRAWER_MARGIN)
        cog_end = QPoint(
            (w - dw - _DRAWER_MARGIN - self._cog_btn.width() - 8) if opening else (w - self._cog_btn.width() - 18),
            h - self._cog_btn.height() - 16,
        )
        self._sync_drawer_scrim()
        self._animate_pair(self._settings_drawer, self._cog_btn, drawer_end, cog_end, self._settings_anims)

    def _set_notif_open(self, opening: bool) -> None:
        self._notif_open = opening
        h = self._root.height()
        dw = self._drawer_width()
        self._notif_drawer.resize(dw, max(240, h - _DRAWER_MARGIN * 2))

        if opening:
            self.notifications_store.mark_all_read()
            self._notif_drawer.refresh()

        drawer_end = QPoint(_DRAWER_MARGIN if opening else (-dw - 16), _DRAWER_MARGIN)
        lan_end = QPoint((_DRAWER_MARGIN + dw + 8) if opening else 18, h - self._lantern_btn.height() - 16)
        self._sync_drawer_scrim()
        self._animate_pair(self._notif_drawer, self._lantern_btn, drawer_end, lan_end, self._notif_anims)

    def _sync_drawer_scrim(self) -> None:
        if self._settings_open or self._notif_open:
            self._drawer_scrim.show()
            self._drawer_scrim.raise_()
            self._settings_drawer.raise_()
            self._notif_drawer.raise_()
            self._cog_btn.raise_()
            self._lantern_btn.raise_()
        else:
            self._drawer_scrim.hide()

    def _on_scrim_clicked(self, event) -> None:
        if self._settings_open:
            self._set_settings_open(False)
        if self._notif_open:
            self._set_notif_open(False)
        event.accept()

    def _push_notification(
        self,
        title: str,
        short_text: str,
        full_text: str,
        *,
        kind: str = "info",
    ) -> None:
        self.notifications_store.add(title, short_text, full_text, kind=kind)  # type: ignore[arg-type]
        if self._notif_open:
            self.notifications_store.mark_all_read()
        self._notif_drawer.refresh()

    def _on_unread_changed(self, has_unread: bool) -> None:
        self._lantern_btn.set_lit(has_unread)

    # ------------------------------------------------------------------
    # Strict Blurred Popups & Close Guard
    # ------------------------------------------------------------------

    def _show_blocking_modal(self, card: QWidget) -> None:
        self._blur_effect.setBlurRadius(12.0)
        self._modal_overlay.present(card)

    def _close_blocking_modal(self) -> None:
        self._modal_overlay.clear_modal()
        self._blur_effect.setBlurRadius(0.0)

    def _show_error_modal(
        self,
        heading: str,
        message: str,
        *,
        details: Optional[list[tuple[str, str]]] = None,
        show_log_hint: bool = False,
    ) -> None:
        card = ErrorDialogCard(
            self.theme,
            self.assets,
            heading=heading,
            message=message,
            details=details,
            show_log_hint=show_log_hint,
        )
        card.closed.connect(self._close_blocking_modal)
        self._show_blocking_modal(card)

    def _open_about(self) -> None:
        card = AboutDialogCard(self.theme, self.assets)
        card.closed.connect(self._close_blocking_modal)
        self._show_blocking_modal(card)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        # Lock closing LESI while any blocking popup is open!
        if self._modal_overlay.isVisible():
            event.ignore()
            return
        if self._progress_win is not None:
            self._progress_win.close()
            self._progress_win = None
        super().closeEvent(event)

    # ------------------------------------------------------------------
    # Config, Settings & Folder Verification
    # ------------------------------------------------------------------

    def _active_config(self) -> OrganizerConfig:
        base = self._settings_drawer.build_config_snapshot(self.config_data)
        mode = OperationMode.MOVE if self.move_radio.isChecked() else OperationMode.COPY
        media_mode: MediaFilterMode = self.media_switch.mode()
        base.mode = mode
        base.extensions = extensions_for_media_mode(media_mode)
        base.recursive = self.recursive_cb.isChecked()
        return base

    def _on_settings_saved(self, updated: OrganizerConfig) -> None:
        updated.mode = OperationMode.MOVE if self.move_radio.isChecked() else OperationMode.COPY
        updated.extensions = extensions_for_media_mode(self.media_switch.mode())
        updated.recursive = self.recursive_cb.isChecked()
        save_config(updated, DEFAULT_CONFIG_PATH)
        self.config_data = updated
        self._push_notification(
            "Settings Saved",
            "Naming template and preferences saved.",
            f"Saved filename slug '{updated.filename_template}' and active folder layers to {DEFAULT_CONFIG_PATH}.",
            kind="success",
        )

    def _on_theme_changed(self, theme_id: str) -> None:
        self.theme = get_theme(theme_id)
        self.setStyleSheet(build_global_stylesheet(self.theme))
        self._backdrop.set_theme(self.theme)

    def _browse_folder(self, *, is_dest: bool) -> None:
        title = "Select Destination Folder" if is_dest else "Select Source Folder"
        chosen = QFileDialog.getExistingDirectory(self, title)
        if chosen:
            field = self.dest_field if is_dest else self.source_field
            field.set_text(chosen)
            self._verify_folder(is_dest=is_dest)

    def _verify_folder(self, *, is_dest: bool) -> None:
        field = self.dest_field if is_dest else self.source_field
        ref = field.text()
        if not ref:
            self._show_error_modal(
                "Missing Location",
                f"Enter a local folder path or Google Drive link for {'Destination' if is_dest else 'Source'} first.",
            )
            return

        field.start_verify_animation()

        def worker() -> None:
            try:
                provider = resolve_provider(
                    ref,
                    local_provider=self.local_provider,
                    gdrive_provider=self.gdrive_provider,
                )
                ok, info = provider.verify_access(ref, require_write=is_dest)
                kind_lbl = "Google Drive" if provider.kind == "gdrive" else "Local Folder"
                summary = f"{kind_lbl} Ready" if ok else info
                self._bridge.verifyDone.emit(is_dest, ok, summary if ok else info)
            except Exception as exc:
                self._bridge.verifyDone.emit(is_dest, False, str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_verify_done(self, is_dest: bool, ok: bool, message: str) -> None:
        field = self.dest_field if is_dest else self.source_field
        field.finish_verify_animation(ok, message)
        if not ok:
            side = "Destination" if is_dest else "Source"
            self._push_notification(
                f"{side} Access Error",
                f"Could not access {side.lower()} folder.",
                message,
                kind="error",
            )
            self._show_error_modal(
                f"{side} Access Failed",
                message,
                show_log_hint=True,
            )

    # ------------------------------------------------------------------
    # Pre-Flight -> Confirmation -> Floating Progress -> Run Summary
    # ------------------------------------------------------------------

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.go_btn.setEnabled(not busy)
        self.undo_btn.setEnabled(not busy)

    def _start_preflight(self) -> None:
        if self._busy:
            return
        src_ref = self.source_field.text()
        dst_ref = self.dest_field.text()
        if not src_ref or not dst_ref:
            self._show_error_modal(
                "Missing Folder",
                "Please choose or paste both a Source and Destination location before starting.",
            )
            return

        valid, err = self._settings_drawer.validate_templates()
        if not valid:
            self._show_error_modal(
                "Invalid Template",
                err or "Fix your naming template in Settings before organizing.",
            )
            return

        cfg = self._active_config()
        self._set_busy(True)
        self.source_field.start_verify_animation()
        self.dest_field.start_verify_animation()

        def worker() -> None:
            try:
                src_p, dst_p = get_providers_for_pair(
                    src_ref,
                    dst_ref,
                    local_provider=self.local_provider,
                    gdrive_provider=self.gdrive_provider,
                )
                ok_src, msg_src = src_p.verify_access(src_ref, require_write=False)
                if not ok_src:
                    raise PermissionError(f"Source access failed: {msg_src}")
                ok_dst, msg_dst = dst_p.verify_access(dst_ref, require_write=True)
                if not ok_dst:
                    raise PermissionError(f"Destination access failed: {msg_dst}")

                plan = build_execution_plan(src_p, dst_p, src_ref, dst_ref, cfg)
                self._bridge.preflightReady.emit(plan, src_p, dst_p)
            except Exception as exc:
                logger.exception("Pre-flight scan failed: %s", exc)
                self._bridge.preflightFailed.emit(str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_preflight_failed(self, error_msg: str) -> None:
        self._set_busy(False)
        self.source_field.finish_verify_animation(False)
        self.dest_field.finish_verify_animation(False)
        self._push_notification("Pre-Flight Failed", "Could not prepare run.", error_msg, kind="error")
        self._show_error_modal("Pre-Flight Check Failed", error_msg, show_log_hint=True)

    def _on_preflight_ready(self, plan: ExecutionPlan, src_p: object, dst_p: object) -> None:
        self._set_busy(False)
        self.source_field.finish_verify_animation(True, "Verified")
        self.dest_field.finish_verify_animation(True, "Verified")

        if not plan.operations:
            self._push_notification(
                "Nothing to Organize",
                "No matching photos or videos found.",
                f"Scanned {plan.source_ref} with media filter '{self.media_switch.mode()}' and found 0 matching files.",
                kind="info",
            )
            return

        if not plan.space_check.dest_has_space:
            sc = plan.space_check
            msg = "LESI stopped before transferring so nothing gets half-copied or corrupted."
            self._push_notification(
                "Insufficient Destination Space",
                f"Need {format_bytes(sc.required_dest_bytes)}, only {format_bytes(sc.available_dest_bytes)} free.",
                f"{msg}\nLoad: {format_bytes(sc.total_load_bytes)}\nRequired: {format_bytes(sc.required_dest_bytes)}\nAvailable: {format_bytes(sc.available_dest_bytes)}",
                kind="error",
            )
            self._show_error_modal(
                "Insufficient Destination Space",
                msg,
                details=[
                    ("Transfer Load", format_bytes(sc.total_load_bytes)),
                    ("Required (with safety buffer)", format_bytes(sc.required_dest_bytes)),
                    ("Available at Destination", format_bytes(sc.available_dest_bytes)),
                ],
            )
            return

        card = PreFlightDialogCard(self.theme, plan)
        card.cancelled.connect(self._close_blocking_modal)
        card.confirmed.connect(
            lambda allow_no_trash: self._begin_execution(plan, src_p, dst_p, allow_no_trash)
        )
        self._show_blocking_modal(card)

    def _begin_execution(
        self,
        plan: ExecutionPlan,
        src_p: object,
        dst_p: object,
        allow_no_trash: bool,
    ) -> None:
        self._close_blocking_modal()
        self._set_busy(True)

        # Independent movable progress window (can be dragged freely outside LESI!)
        self._progress_win = FloatingProgressWindow(self.theme, "Organizing Media…")
        self._progress_win.move(self.x() + 60, self.y() + 60)
        self._progress_win.show()

        def worker() -> None:
            try:
                manifest, manifest_path = execute_plan(
                    plan,
                    src_p,  # type: ignore[arg-type]
                    dst_p,  # type: ignore[arg-type]
                    allow_no_trash_backup=allow_no_trash,
                    manifest_dir=DEFAULT_MANIFEST_DIR,
                    progress_cb=lambda c, t, p: self._bridge.execProgress.emit(c, t, p),
                )
                self._bridge.execFinished.emit(manifest, manifest_path)
            except InsufficientDestinationSpaceError as exc:
                self._bridge.execFailed.emit("Insufficient Destination Space", str(exc))
            except Exception as exc:
                logger.exception("Execution crashed: %s", exc)
                self._bridge.execFailed.emit("Transfer Error", str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_exec_progress(self, current: int, total: int, rel_path: str) -> None:
        if self._progress_win is not None:
            self._progress_win.update_progress(current, total, rel_path)

    def _close_progress_win(self) -> None:
        if self._progress_win is not None:
            self._progress_win.close()
            self._progress_win = None

    def _on_exec_finished(self, manifest: RunManifest, manifest_path: Path) -> None:
        self._close_progress_win()
        self._set_busy(False)

        ok_recs = [r for r in manifest.records if r.status == "ok"]
        skipped = [r for r in manifest.records if r.status == "skipped"]
        failed = [r for r in manifest.records if r.status == "failed"]
        uncharted = [r for r in ok_recs if r.action == OpAction.UNCHARTED.value]

        short = (
            f"Organized {len(ok_recs) - len(uncharted)} file(s), skipped {len(skipped)}, "
            f"uncharted {len(uncharted)}, failed {len(failed)}."
        )
        full_lines = [
            short,
            f"Mode: {manifest.mode.upper()}",
            f"Undo manifest: {manifest_path}",
        ]
        if failed:
            full_lines.append("\nFailures:")
            full_lines.extend(f"• {r.dest_rel_path}: {r.error}" for r in failed[:12])

        kind = "error" if failed else ("warning" if uncharted else "success")
        self._push_notification(
            "Run Finished with Errors" if failed else "Archive Complete",
            short,
            "\n".join(full_lines),
            kind=kind,
        )

        if failed:
            self._show_error_modal(
                f"Run Finished with {len(failed)} Failure(s)",
                f"{len(failed)} file(s) could not be transferred. Open the Lantern notification drawer to inspect full details.",
                show_log_hint=True,
            )

    def _on_exec_failed(self, heading: str, msg: str) -> None:
        self._close_progress_win()
        self._set_busy(False)
        self._push_notification(heading, msg[:95], msg, kind="error")
        self._show_error_modal(heading, msg, show_log_hint=True)

    # ------------------------------------------------------------------
    # Undo Last Run
    # ------------------------------------------------------------------

    def _prompt_undo_last_run(self) -> None:
        if self._busy:
            return
        latest = find_latest_manifest(DEFAULT_MANIFEST_DIR)
        if latest is None:
            self._push_notification(
                "No Run to Undo",
                "No active undo manifests found.",
                f"Looked in {DEFAULT_MANIFEST_DIR} and found no un-reverted run manifests.",
                kind="info",
            )
            return

        try:
            raw = json.loads(latest.read_text(encoding="utf-8"))
        except Exception as exc:
            self._show_error_modal("Corrupt Manifest", f"Could not read {latest.name}: {exc}")
            return

        ok_count = sum(1 for r in raw.get("records", []) if r.get("status") == "ok")
        card = ConfirmActionCard(
            self.theme,
            heading="Undo Last Run?",
            message=(
                f"Revert run {raw.get('run_id', latest.stem)} ({str(raw.get('mode', '')).upper()})?\n\n"
                f"Files to revert: {ok_count}\n"
                f"Source: {raw.get('source_ref')}\n"
                f"Destination: {raw.get('dest_ref')}"
            ),
            confirm_text="Revert Run",
            confirm_variant="magenta",
        )
        card.cancelled.connect(self._close_blocking_modal)
        card.confirmed.connect(lambda: self._run_undo(latest, raw))
        self._show_blocking_modal(card)

    def _run_undo(self, manifest_path: Path, raw: dict) -> None:
        self._close_blocking_modal()
        self._set_busy(True)

        self._progress_win = FloatingProgressWindow(self.theme, "Reverting Last Run…")
        self._progress_win.bar.set_progress(0.45)
        self._progress_win.move(self.x() + 60, self.y() + 60)
        self._progress_win.show()

        def worker() -> None:
            try:
                src_p, dst_p = get_providers_for_pair(
                    raw["source_ref"],
                    raw["dest_ref"],
                    local_provider=self.local_provider,
                    gdrive_provider=self.gdrive_provider,
                )
                reverted, errors = undo_manifest(manifest_path, src_p, dst_p)
                self._bridge.undoFinished.emit(manifest_path, reverted, errors)
            except Exception as exc:
                logger.exception("Undo failed: %s", exc)
                self._bridge.undoFailed.emit(str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_undo_finished(self, manifest_path: Path, reverted: int, errors: list[str]) -> None:
        self._close_progress_win()
        self._set_busy(False)
        if errors:
            detail = "\n".join(f"• {e}" for e in errors)
            self._push_notification(
                "Undo Finished with Errors",
                f"Reverted {reverted} file(s) with {len(errors)} error(s).",
                f"Reverted: {reverted}\n\nErrors:\n{detail}",
                kind="error",
            )
            self._show_error_modal("Undo Finished with Errors", detail[:420], show_log_hint=True)
        else:
            try:
                manifest_path.rename(manifest_path.with_suffix(".undone.json"))
            except OSError:
                pass
            self._push_notification(
                "Undo Complete",
                f"Reverted {reverted} file(s) cleanly.",
                f"Reverted {reverted} file(s) from {manifest_path.name} and removed empty folders created during that run.",
                kind="success",
            )

    def _on_undo_failed(self, msg: str) -> None:
        self._close_progress_win()
        self._set_busy(False)
        self._push_notification("Undo Failed", msg[:90], msg, kind="error")
        self._show_error_modal("Undo Failed", msg, show_log_hint=True)

    # ------------------------------------------------------------------
    # GitHub Updater (Check & Safe Backup/Rollback Apply)
    # ------------------------------------------------------------------

    def _start_update_check(self) -> None:
        self._settings_drawer.set_update_state("Checking GitHub for the latest commit…", can_update=False, busy=True)

        def worker() -> None:
            try:
                res = check_for_updates(get_project_root())
                self._bridge.updateCheckDone.emit(res)
            except Exception as exc:
                self._bridge.updateCheckFailed.emit(str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_check_done(self, res) -> None:
        if res.update_available:
            self._settings_drawer.set_update_state(
                f"Update available: {res.short_local} → {res.short_remote}\n“{res.remote_message}”",
                can_update=True,
                busy=False,
                tone="gold",
            )
            self._push_notification(
                "Update Available",
                f"New commit {res.short_remote} is ready on GitHub.",
                f"Installed: {res.short_local}\nLatest: {res.short_remote}\nCommit: {res.remote_message}\n\nOpen Settings and click Update to install safely.",
                kind="info",
            )
        else:
            self._settings_drawer.set_update_state(
                f"Up to date ({res.short_remote}) — “{res.remote_message}”",
                can_update=False,
                busy=False,
                tone="safe",
            )

    def _on_update_check_failed(self, err: str) -> None:
        self._settings_drawer.set_update_state("Could not reach GitHub.", can_update=False, busy=False, tone="error")
        self._push_notification("Update Check Failed", "Could not verify latest GitHub commit.", err, kind="error")

    def _start_update_apply(self) -> None:
        self._settings_drawer.set_update_state(
            "Backing up current files and applying update…",
            can_update=False,
            busy=True,
            tone="gold",
        )

        def worker() -> None:
            try:
                res = apply_update(get_project_root())
                self._bridge.updateApplyDone.emit(res)
            except UpdateFailedError as exc:
                self._bridge.updateApplyFailed.emit(str(exc))
            except Exception as exc:
                self._bridge.updateApplyFailed.emit(str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_apply_done(self, res) -> None:
        short_new = res.new_commit[:7]
        self._settings_drawer.set_update_state(
            f"Updated to {short_new} ({res.updated_files} files). Restart LESI to load changes.",
            can_update=False,
            busy=False,
            tone="safe",
        )
        self._push_notification(
            "Update Installed",
            f"Updated to {short_new}. Restart LESI to apply.",
            f"Successfully installed commit {res.new_commit} ({res.updated_files} files updated) and cleaned up the temporary backup. Please restart LESI.",
            kind="success",
        )

    def _on_update_apply_failed(self, err: str) -> None:
        self._settings_drawer.set_update_state(
            "Update failed — rolled back cleanly.",
            can_update=True,
            busy=False,
            tone="error",
        )
        self._push_notification("Update Failed (Rolled Back)", "Update failed and previous files were restored.", err, kind="error")
        self._show_error_modal("Update Failed", err, show_log_hint=True)

    # ------------------------------------------------------------------
    # Signal Connections
    # ------------------------------------------------------------------

    def _connect_bridge(self) -> None:
        self._bridge.verifyDone.connect(self._on_verify_done)
        self._bridge.preflightReady.connect(self._on_preflight_ready)
        self._bridge.preflightFailed.connect(self._on_preflight_failed)
        self._bridge.execProgress.connect(self._on_exec_progress)
        self._bridge.execFinished.connect(self._on_exec_finished)
        self._bridge.execFailed.connect(self._on_exec_failed)
        self._bridge.undoFinished.connect(self._on_undo_finished)
        self._bridge.undoFailed.connect(self._on_undo_failed)
        self._bridge.updateCheckDone.connect(self._on_update_check_done)
        self._bridge.updateCheckFailed.connect(self._on_update_check_failed)
        self._bridge.updateApplyDone.connect(self._on_update_apply_done)
        self._bridge.updateApplyFailed.connect(self._on_update_apply_failed)
