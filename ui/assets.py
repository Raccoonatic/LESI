# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    assets.py                                      ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:08:03 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 20:58:23 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal, Optional

from core.models import (
    DEFAULT_IMAGE_EXTENSIONS,
    DEFAULT_VIDEO_EXTENSIONS,
    FolderLayer,
    MediaType,
)
from core.template_engine import render_preview

MediaFilterMode = Literal["photos", "both", "videos"]


def get_project_root() -> Path:
    """Return repo root in dev runs or PyInstaller's bundle root in LESI.exe."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return Path(__file__).resolve().parent.parent


def resource_path(relative: str) -> Path:
    return get_project_root() / relative


def get_faq_dir() -> Path:
    return resource_path("docs/faq")


def format_bytes(num_bytes: Optional[int]) -> str:
    if num_bytes is None:
        return "Unlimited"
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024**2:
        return f"{num_bytes / 1024:.1f} KB"
    if num_bytes < 1024**3:
        return f"{num_bytes / (1024**2):.1f} MB"
    return f"{num_bytes / (1024**3):.2f} GB"


def extensions_for_media_mode(mode: MediaFilterMode) -> list[str]:
    """Return active file extensions for the 3-state Photos / Both / Videos toggle."""
    if mode == "photos":
        return list(DEFAULT_IMAGE_EXTENSIONS)
    if mode == "videos":
        return list(DEFAULT_VIDEO_EXTENSIONS)
    return list(DEFAULT_IMAGE_EXTENSIONS + DEFAULT_VIDEO_EXTENSIONS)


def media_mode_from_extensions(extensions: list[str]) -> MediaFilterMode:
    ext_set = {e.lower() for e in extensions}
    has_img = any(e in ext_set for e in DEFAULT_IMAGE_EXTENSIONS)
    has_vid = any(e in ext_set for e in DEFAULT_VIDEO_EXTENSIONS)
    if has_img and has_vid:
        return "both"
    if has_vid:
        return "videos"
    return "photos"


def find_latest_manifest(manifest_dir: Path) -> Optional[Path]:
    """Return the most recent active run_*.json manifest (ignoring *.undone.json)."""
    if not manifest_dir.exists():
        return None
    candidates = sorted(
        p for p in manifest_dir.glob("run_*.json") if not p.name.endswith(".undone.json")
    )
    return candidates[-1] if candidates else None


def build_preview_lines(
    filename_template: str,
    folder_layers: list[FolderLayer],
    tag: str,
) -> tuple[str, str]:
    """Render the October 11, 1991 10:45 anchor preview for an image and a video."""
    img_folder, img_name = render_preview(
        filename_template,
        folder_layers,
        tag=tag,
        media_type=MediaType.IMG,
        extension=".jpeg",
    )
    vid_folder, vid_name = render_preview(
        filename_template,
        folder_layers,
        tag=tag,
        media_type=MediaType.VID,
        extension=".mp4",
    )
    img_path = f"{img_folder}/{img_name}" if img_folder else img_name
    vid_path = f"{vid_folder}/{vid_name}" if vid_folder else vid_name
    return img_path, vid_path


class AssetManager:
    """Loads, smoothly downscales, and caches LESI brand pixmaps once per session."""

    def __init__(self) -> None:
        self._pixmap_cache: dict[tuple[str, int, int], object] = {}

    def get_pixmap(self, filename: str, width: int, height: int):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QPixmap

        key = (filename, width, height)
        if key in self._pixmap_cache:
            return self._pixmap_cache[key]

        path = resource_path(f".assets/{filename}")
        if not path.exists():
            return None

        pix = QPixmap(str(path))
        if pix.isNull():
            return None

        scaled = pix.scaled(
            width,
            height,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._pixmap_cache[key] = scaled
        return scaled

    def get_window_icon(self):
        from PySide6.QtGui import QIcon

        ico = resource_path(".assets/favicon.ico")
        png = resource_path(".assets/favicon.png")
        chosen = ico if ico.exists() else png
        return QIcon(str(chosen)) if chosen.exists() else QIcon()

    def compact_mark(self, size: int = 34):
        return self.get_pixmap("main.png", size, size)

    def about_mark(self, size: int = 124):
        return self.get_pixmap("main.png", size, size)

    def error_mark(self, size: int = 108):
        return self.get_pixmap("bw.png", size, size)

    def banner_letter(self, letter: str, target_height: int = 58):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QPixmap

        key = (f"letter_{letter}", 0, target_height)
        if key in self._pixmap_cache:
            return self._pixmap_cache[key]

        path = resource_path(f".assets/{letter}.png")
        if not path.exists():
            return None

        pix = QPixmap(str(path))
        if pix.isNull():
            return None

        scaled = pix.scaledToHeight(target_height, Qt.TransformationMode.SmoothTransformation)
        self._pixmap_cache[key] = scaled
        return scaled
