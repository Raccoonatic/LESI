# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    base.py                                        ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 15:57:55 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 16:00:43 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from core.models import MediaFile


class StorageProvider(ABC):
    kind: Literal["local", "gdrive"]

    @abstractmethod
    def verify_access(self, folder_ref: str, *, require_write: bool) -> tuple[bool, str]:
        """Verify folder exists and has required permissions. Returns (ok, message_or_name)."""

    @abstractmethod
    def list_files(self, folder_ref: str, extensions: list[str], *, recursive: bool = False) -> list[MediaFile]:
        """List matching image/video files inside folder_ref."""

    @abstractmethod
    def get_local_path(self, media_file: MediaFile) -> Optional[Path]:
        """Return local Path if this is a local provider, else None."""

    @abstractmethod
    def get_available_space(self, folder_ref: str) -> Optional[int]:
        """Return available free bytes at destination (or None if unlimited)."""

    @abstractmethod
    def check_trash_capacity(self, source_ref: str, load_bytes: int) -> tuple[bool, Optional[str]]:
        """Check whether source Trash can hold load_bytes. Returns (ok, warning_message)."""

    @abstractmethod
    def get_existing_file_md5(self, dest_root: str, rel_folder: str, filename: str) -> Optional[str]:
        """If dest_root/rel_folder/filename exists, return its MD5 checksum; else None."""

    @abstractmethod
    def compute_md5(self, file_id: str) -> str:
        """Return MD5 hex digest for a file."""

    @abstractmethod
    def ensure_folder_path(self, dest_root: str, rel_folder: str) -> tuple[str, list[str]]:
        """Create relative folder hierarchy if missing. Returns (folder_id, list_of_newly_created_ids)."""

    @abstractmethod
    def copy_from_local_file(
        self,
        local_src: Path,
        dest_root: str,
        rel_folder: str,
        dest_filename: str,
        preserve_mtime: Optional[datetime] = None,
    ) -> tuple[str, str]:
        """Copy local file into this provider. Returns (new_file_id, verified_md5)."""

    @abstractmethod
    def download_to_local(self, file_id: str, target_local_path: Path) -> str:
        """Download file to a local path and return its MD5."""

    @abstractmethod
    def trash_file(self, file_id: str, *, permanent_fallback: bool = False) -> bool:
        """Send file to provider's Trash. Returns True if trashed, False if permanently deleted."""

    @abstractmethod
    def delete_file_permanently(self, file_id: str) -> None:
        """Remove a destination file (used during Undo)."""

    @abstractmethod
    def remove_empty_folder(self, folder_id: str) -> None:
        """Remove a folder only if empty (used during Undo)."""
