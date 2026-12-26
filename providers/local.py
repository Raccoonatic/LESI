# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    local.py                                       ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 15:58:19 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 16:00:42 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import hashlib
import os
import platform
import shutil
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from send2trash import send2trash

from core.models import DEFAULT_VIDEO_EXTENSIONS, MediaFile, MediaType
from providers.base import StorageProvider

_CHUNK_SIZE = 1024 * 1024  # 1 MB


def _md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        while chunk := f.read(_CHUNK_SIZE):
            h.update(chunk)
    return h.hexdigest()


class LocalProvider(StorageProvider):
    kind: Literal["local", "gdrive"] = "local"

    def verify_access(self, folder_ref: str, *, require_write: bool) -> tuple[bool, str]:
        p = Path(folder_ref).expanduser()
        if not p.exists():
            return False, f"Folder does not exist: {p}"
        if not p.is_dir():
            return False, f"Path is not a folder: {p}"
        if not os.access(p, os.R_OK):
            return False, f"No read permission for: {p}"
        if require_write and not os.access(p, os.W_OK):
            return False, f"No write permission for: {p}"
        return True, str(p.resolve())

    def list_files(self, folder_ref: str, extensions: list[str], *, recursive: bool = False) -> list[MediaFile]:
        root = Path(folder_ref).expanduser().resolve()
        ext_set = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in extensions}
        video_exts = set(DEFAULT_VIDEO_EXTENSIONS)
        iterator = root.rglob("*") if recursive else root.iterdir()

        files: list[MediaFile] = []
        for entry in iterator:
            if not entry.is_file():
                continue
            ext = entry.suffix.lower()
            if ext not in ext_set:
                continue
            stat = entry.stat()
            mtime = datetime.fromtimestamp(stat.st_mtime)
            birth = getattr(stat, "st_birthtime", None)
            ctime = datetime.fromtimestamp(birth) if birth else None
            media_type = MediaType.VID if ext in video_exts else MediaType.IMG
            files.append(
                MediaFile(
                    provider_id=str(entry),
                    name=entry.name,
                    extension=ext,
                    size_bytes=stat.st_size,
                    media_type=media_type,
                    modified_time=mtime,
                    created_time=ctime,
                )
            )
        return files

    def get_local_path(self, media_file: MediaFile) -> Optional[Path]:
        return Path(media_file.provider_id)

    def get_available_space(self, folder_ref: str) -> Optional[int]:
        p = Path(folder_ref).expanduser().resolve()
        return shutil.disk_usage(p).free

    def check_trash_capacity(self, source_ref: str, load_bytes: int) -> tuple[bool, Optional[str]]:
        src = Path(source_ref).expanduser().resolve()
        system = platform.system()

        if system == "Windows":
            # Check Recycle Bin MaxCapacity on Windows via Registry if available
            try:
                import winreg  # type: ignore

                free = shutil.disk_usage(src).free
                max_mb: Optional[int] = None
                key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume"
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                    i = 0
                    while True:
                        try:
                            sub_name = winreg.EnumKey(key, i)
                            with winreg.OpenKey(key, sub_name) as sub:
                                val, _ = winreg.QueryValueEx(sub, "MaxCapacity")
                                max_mb = min(max_mb, val) if max_mb is not None else val
                            i += 1
                        except OSError:
                            break
                if max_mb is not None and load_bytes > max_mb * 1024 * 1024:
                    return (
                        False,
                        f"Move load ({load_bytes / 1e9:.2f} GB) exceeds Windows Recycle Bin "
                        f"limit ({max_mb / 1024:.2f} GB). Originals may be permanently deleted.",
                    )
                if load_bytes > free:
                    return (
                        False,
                        f"Not enough free space on source drive for Recycle Bin backup.",
                    )
            except Exception:
                pass
            return True, None

        # Linux / macOS: if Trash is on the same filesystem, trashing costs ~0 extra bytes
        trash_dir = Path.home() / (".Trash" if system == "Darwin" else ".local/share/Trash")
        trash_dir.mkdir(parents=True, exist_ok=True)
        try:
            if os.stat(src).st_dev == os.stat(trash_dir).st_dev:
                return True, None
            trash_free = shutil.disk_usage(trash_dir).free
            if load_bytes > trash_free:
                return (
                    False,
                    f"Trash partition only has {trash_free / 1e9:.2f} GB free for "
                    f"{load_bytes / 1e9:.2f} GB of moved files.",
                )
        except OSError:
            return False, "Could not verify Trash partition capacity."
        return True, None

    def get_existing_file_md5(self, dest_root: str, rel_folder: str, filename: str) -> Optional[str]:
        target_dir = Path(dest_root).expanduser().resolve()
        if rel_folder:
            target_dir = target_dir / Path(rel_folder)
        if not target_dir.exists():
            return None

        # Case-insensitive check so Linux tests match Windows NTFS collision behavior
        target_lower = filename.lower()
        for existing in target_dir.iterdir():
            if existing.is_file() and existing.name.lower() == target_lower:
                return _md5_file(existing)
        return None

    def compute_md5(self, file_id: str) -> str:
        return _md5_file(Path(file_id))

    def ensure_folder_path(self, dest_root: str, rel_folder: str) -> tuple[str, list[str]]:
        current = Path(dest_root).expanduser().resolve()
        created: list[str] = []
        if rel_folder:
            for part in Path(rel_folder).parts:
                current = current / part
                if not current.exists():
                    current.mkdir()
                    created.append(str(current))
        return str(current), created

    def copy_from_local_file(
        self,
        local_src: Path,
        dest_root: str,
        rel_folder: str,
        dest_filename: str,
        preserve_mtime: Optional[datetime] = None,
    ) -> tuple[str, str]:
        folder_str, _ = self.ensure_folder_path(dest_root, rel_folder)
        dest_path = Path(folder_str) / dest_filename
        shutil.copy2(local_src, dest_path)
        if preserve_mtime is not None:
            ts = preserve_mtime.timestamp()
            os.utime(dest_path, (ts, ts))
        return str(dest_path), _md5_file(dest_path)

    def download_to_local(self, file_id: str, target_local_path: Path) -> str:
        shutil.copy2(Path(file_id), target_local_path)
        return _md5_file(target_local_path)

    def trash_file(self, file_id: str, *, permanent_fallback: bool = False) -> bool:
        p = Path(file_id)
        try:
            send2trash(str(p))
            return True
        except Exception:
            if permanent_fallback:
                p.unlink(missing_ok=True)
                return False
            raise

    def delete_file_permanently(self, file_id: str) -> None:
        Path(file_id).unlink(missing_ok=True)

    def remove_empty_folder(self, folder_id: str) -> None:
        p = Path(folder_id)
        if p.exists() and p.is_dir() and not any(p.iterdir()):
            p.rmdir()
