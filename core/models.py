# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    models.py                                      ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 15:54:53 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:06:49 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Literal, Optional


class MediaType(str, Enum):
    IMG = "IMG"
    VID = "VID"


class OperationMode(str, Enum):
    COPY = "copy"
    MOVE = "move"


class OpAction(str, Enum):
    TRANSFER = "transfer"
    UNCHARTED = "uncharted"
    SKIP_DUPLICATE = "skip_duplicate"


DEFAULT_IMAGE_EXTENSIONS: tuple[str, ...] = (
    ".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".raw", ".cr2", ".nef", ".arw", ".dng"
)
DEFAULT_VIDEO_EXTENSIONS: tuple[str, ...] = (
    ".mp4", ".mov", ".avi", ".mkv", ".wmv", ".m4v", ".3gp", ".webm", ".mts"
)


@dataclass
class FolderLayer:
    template: str
    enabled: bool = True


@dataclass
class OrganizerConfig:
    filename_template: str = "DMYYHm_TAG"
    tag: str = ""  # Blank -> defaults to IMG or VID
    folder_layers: list[FolderLayer] = field(
        default_factory=lambda: [
            FolderLayer(template="YY", enabled=True),
            FolderLayer(template="MMM-YY", enabled=True),
            FolderLayer(template="TYPE", enabled=True),
        ]
    )
    uncharted_folder: str = "uncharted"
    mode: OperationMode = OperationMode.COPY
    extensions: list[str] = field(
        default_factory=lambda: list(DEFAULT_IMAGE_EXTENSIONS + DEFAULT_VIDEO_EXTENSIONS)
    )
    recursive: bool = False
    theme: str = "midnight_slate"


@dataclass
class DateCandidate:
    dt: datetime
    has_time: bool
    source: str  # "exif", "video_atom", "filename", "mtime", "ctime"


@dataclass
class MediaFile:
    provider_id: str  # Local absolute path or Google Drive file ID
    name: str
    extension: str  # Lowercase with leading dot, e.g. ".jpeg"
    size_bytes: int
    media_type: MediaType
    modified_time: Optional[datetime] = None
    created_time: Optional[datetime] = None
    embedded_time: Optional[datetime] = None
    md5_checksum: Optional[str] = None


@dataclass
class PlannedOperation:
    source_file: MediaFile
    action: OpAction
    dest_rel_folder: str  # POSIX-style relative folder, e.g. "1991/October-1991/IMG" or ""
    dest_filename: str
    resolved_date: Optional[DateCandidate] = None
    reason: str = ""

    @property
    def dest_rel_path(self) -> str:
        return f"{self.dest_rel_folder}/{self.dest_filename}" if self.dest_rel_folder else self.dest_filename


@dataclass
class SpaceCheckResult:
    total_load_bytes: int
    required_dest_bytes: int
    available_dest_bytes: Optional[int]
    dest_has_space: bool
    trash_ok: bool
    trash_warning: Optional[str] = None


@dataclass
class ExecutionPlan:
    source_ref: str
    dest_ref: str
    config: OrganizerConfig
    operations: list[PlannedOperation]
    space_check: SpaceCheckResult
    collision_groups: int = 0
    uncharted_count: int = 0
    skipped_duplicates: int = 0


@dataclass
class ExecutedRecord:
    source_id: str
    dest_id: str
    dest_rel_path: str
    action: str
    mode: Literal["copy", "move"]
    trashed_source: bool
    source_md5: str
    status: Literal["ok", "failed", "skipped"]
    error: Optional[str] = None


@dataclass
class RunManifest:
    run_id: str
    timestamp_iso: str
    source_kind: Literal["local", "gdrive"]
    dest_kind: Literal["local", "gdrive"]
    source_ref: str
    dest_ref: str
    mode: Literal["copy", "move"]
    records: list[ExecutedRecord] = field(default_factory=list)
    created_folders: list[str] = field(default_factory=list)
