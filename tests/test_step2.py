# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    test_step2.py                                  ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 17:03:08 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 17:03:14 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import hashlib
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import pytest
from PIL import Image

from core.executor import (
    InsufficientDestinationSpaceError,
    execute_plan,
    undo_manifest,
)
from core.models import FolderLayer, OpAction, OperationMode, OrganizerConfig
from core.planner import build_execution_plan
from providers.gdrive import (
    FOLDER_MIME_TYPE,
    GoogleDriveProvider,
    extract_drive_folder_id,
    is_gdrive_ref,
)
from providers.local import LocalProvider
from providers.router import detect_storage_kind, get_providers_for_pair


# ----------------------------------------------------------------------
# Lightweight In-Memory Fake Google Drive API v3 (for offline pytest)
# ----------------------------------------------------------------------


class _FakeRequest:
    def __init__(self, result: Any) -> None:
        self._result = result

    def execute(self) -> Any:
        return self._result


class FakeDriveService:
    def __init__(self, *, quota_limit: Optional[int] = 15 * 1024**3, quota_usage: int = 0) -> None:
        self.quota_limit = quota_limit
        self.quota_usage = quota_usage
        self.items: dict[str, dict[str, Any]] = {}
        self.blobs: dict[str, bytes] = {}
        self.copy_calls: int = 0
        self.download_calls: int = 0
        self._counter = 0

    def _next_id(self, prefix: str = "drv") -> str:
        self._counter += 1
        return f"{prefix}_{self._counter}"

    def add_folder(
        self,
        folder_id: str,
        name: str,
        *,
        parent_id: Optional[str] = None,
        trashed: bool = False,
        can_write: bool = True,
    ) -> str:
        self.items[folder_id] = {
            "id": folder_id,
            "name": name,
            "mimeType": FOLDER_MIME_TYPE,
            "parents": [parent_id] if parent_id else [],
            "trashed": trashed,
            "capabilities": {"canAddChildren": can_write, "canEdit": can_write},
        }
        return folder_id

    def add_file(
        self,
        file_id: str,
        name: str,
        parent_id: str,
        content: bytes,
        *,
        modified_time: str = "2024-06-15T10:30:00Z",
        created_time: str = "2024-06-15T10:30:00Z",
        image_time: Optional[str] = None,
        trashed: bool = False,
    ) -> str:
        md5 = hashlib.md5(content).hexdigest()
        self.blobs[file_id] = content
        self.items[file_id] = {
            "id": file_id,
            "name": name,
            "mimeType": "image/jpeg",
            "parents": [parent_id],
            "size": str(len(content)),
            "md5Checksum": md5,
            "modifiedTime": modified_time,
            "createdTime": created_time,
            "imageMediaMetadata": {"time": image_time} if image_time else {},
            "trashed": trashed,
        }
        self.quota_usage += len(content)
        return file_id

    def about(self) -> Any:
        svc = self

        class _About:
            def get(self, fields: str = "") -> _FakeRequest:
                quota: dict[str, Any] = {"usage": str(svc.quota_usage)}
                if svc.quota_limit is not None:
                    quota["limit"] = str(svc.quota_limit)
                return _FakeRequest({"storageQuota": quota})

        return _About()

    def files(self) -> Any:
        svc = self

        class _Files:
            def get(self, fileId: str, fields: str = "", supportsAllDrives: bool = True) -> _FakeRequest:
                if fileId not in svc.items:
                    raise KeyError(f"404 Not Found: {fileId}")
                return _FakeRequest(dict(svc.items[fileId]))

            def get_media(self, fileId: str, supportsAllDrives: bool = True) -> _FakeRequest:
                svc.download_calls += 1
                return _FakeRequest(svc.blobs[fileId])

            def list(
                self,
                q: str = "",
                spaces: str = "drive",
                pageSize: int = 1000,
                pageToken: Optional[str] = None,
                fields: str = "",
                includeItemsFromAllDrives: bool = True,
                supportsAllDrives: bool = True,
            ) -> _FakeRequest:
                parent_match = re.search(r"'([^']+)' in parents", q)
                parent_id = parent_match.group(1) if parent_match else None
                want_not_trashed = "trashed = false" in q
                only_folders = f"mimeType = '{FOLDER_MIME_TYPE}'" in q
                exclude_folders = f"mimeType != '{FOLDER_MIME_TYPE}'" in q

                matched: list[dict[str, Any]] = []
                for item in svc.items.values():
                    if parent_id and parent_id not in item.get("parents", []):
                        continue
                    if want_not_trashed and item.get("trashed"):
                        continue
                    if only_folders and item.get("mimeType") != FOLDER_MIME_TYPE:
                        continue
                    if exclude_folders and item.get("mimeType") == FOLDER_MIME_TYPE:
                        continue
                    matched.append(dict(item))
                return _FakeRequest({"files": matched})

            def create(
                self,
                body: dict[str, Any],
                media_body: Any = None,
                fields: str = "",
                supportsAllDrives: bool = True,
            ) -> _FakeRequest:
                new_id = svc._next_id("created")
                item: dict[str, Any] = {
                    "id": new_id,
                    "name": body["name"],
                    "mimeType": body.get("mimeType", "application/octet-stream"),
                    "parents": list(body.get("parents", [])),
                    "trashed": False,
                    "capabilities": {"canAddChildren": True, "canEdit": True},
                }
                if "modifiedTime" in body:
                    item["modifiedTime"] = body["modifiedTime"]
                if media_body is not None:
                    raw = media_body.getbytes(0, media_body.size())
                    svc.blobs[new_id] = raw
                    item["size"] = str(len(raw))
                    item["md5Checksum"] = hashlib.md5(raw).hexdigest()
                    svc.quota_usage += len(raw)
                svc.items[new_id] = item
                return _FakeRequest(dict(item))

            def copy(
                self,
                fileId: str,
                body: dict[str, Any],
                fields: str = "",
                supportsAllDrives: bool = True,
            ) -> _FakeRequest:
                svc.copy_calls += 1
                orig = svc.items[fileId]
                raw = svc.blobs[fileId]
                new_id = svc._next_id("copied")
                item = dict(orig)
                item["id"] = new_id
                item["name"] = body.get("name", orig["name"])
                item["parents"] = list(body.get("parents", orig["parents"]))
                item["trashed"] = False
                if "modifiedTime" in body:
                    item["modifiedTime"] = body["modifiedTime"]
                svc.items[new_id] = item
                svc.blobs[new_id] = raw
                svc.quota_usage += len(raw)
                return _FakeRequest(dict(item))

            def update(
                self,
                fileId: str,
                body: dict[str, Any],
                fields: str = "",
                supportsAllDrives: bool = True,
            ) -> _FakeRequest:
                svc.items[fileId].update(body)
                return _FakeRequest(dict(svc.items[fileId]))

            def delete(self, fileId: str, supportsAllDrives: bool = True) -> _FakeRequest:
                svc.items.pop(fileId, None)
                blob = svc.blobs.pop(fileId, None)
                if blob is not None:
                    svc.quota_usage = max(0, svc.quota_usage - len(blob))
                return _FakeRequest({})

        return _Files()


def _make_local_jpeg(path: Path, exif_dt: str) -> None:
    img = Image.new("RGB", (16, 16), color=(157, 0, 255))
    exif = img.getexif()
    exif[36867] = exif_dt  # DateTimeOriginal
    img.save(path, format="JPEG", exif=exif)


def _locale_independent_config(mode: OperationMode = OperationMode.COPY) -> OrganizerConfig:
    return OrganizerConfig(
        mode=mode,
        folder_layers=[
            FolderLayer("YY", True),
            FolderLayer("M-YY", True),
            FolderLayer("TYPE", True),
        ],
    )


# ----------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------


def test_drive_link_parser_and_router() -> None:
    assert extract_drive_folder_id("https://drive.google.com/drive/folders/1AbC_dEf-987?usp=sharing") == "1AbC_dEf-987"
    assert extract_drive_folder_id("https://drive.google.com/drive/u/0/folders/FolderXYZ123") == "FolderXYZ123"
    assert extract_drive_folder_id("https://drive.google.com/open?id=OpenId_456") == "OpenId_456"
    assert extract_drive_folder_id("gdrive://ShortId_789") == "ShortId_789"

    assert is_gdrive_ref("https://drive.google.com/drive/folders/abc123") is True
    assert is_gdrive_ref("/home/mapache/Photos") is False
    assert is_gdrive_ref(r"C:\Users\Sister\Pictures") is False

    assert detect_storage_kind("https://drive.google.com/drive/folders/abc123") == "gdrive"
    assert detect_storage_kind("/home/mapache/Photos") == "local"

    # Both Drive -> router reuses the exact same GoogleDriveProvider instance
    fake_drive = GoogleDriveProvider(service=FakeDriveService())
    src_p, dst_p = get_providers_for_pair(
        "https://drive.google.com/drive/folders/src_1",
        "https://drive.google.com/drive/folders/dst_1",
        gdrive_provider=fake_drive,
    )
    assert src_p is dst_p
    assert src_p.kind == "gdrive"


def test_drive_verify_access_and_permissions() -> None:
    svc = FakeDriveService()
    svc.add_folder("ok_folder", "Vacation Photos", can_write=True)
    svc.add_folder("ro_folder", "Read Only Shared", can_write=False)
    svc.add_folder("trashed_folder", "Old Trash", trashed=True)

    drive = GoogleDriveProvider(service=svc)

    ok, msg = drive.verify_access("https://drive.google.com/drive/folders/ok_folder", require_write=True)
    assert ok is True and msg == "Vacation Photos"

    ok_ro_read, _ = drive.verify_access("https://drive.google.com/drive/folders/ro_folder", require_write=False)
    ok_ro_write, _ = drive.verify_access("https://drive.google.com/drive/folders/ro_folder", require_write=True)
    assert ok_ro_read is True
    assert ok_ro_write is False

    ok_trash, _ = drive.verify_access("https://drive.google.com/drive/folders/trashed_folder", require_write=False)
    assert ok_trash is False


def test_drive_to_drive_fast_copy_move_and_undo(tmp_path: Path) -> None:
    svc = FakeDriveService()
    svc.add_folder("src_root", "Messy Drive")
    svc.add_folder("dst_root", "Organized Drive")
    svc.add_file(
        "photo_1",
        "DCIM_0001.jpg",
        parent_id="src_root",
        content=b"fake-photo-bytes-1",
        modified_time="2025-02-01T12:00:00Z",
        image_time="2023:11:05 14:20:00",
    )

    drive = GoogleDriveProvider(service=svc)
    src_url = "https://drive.google.com/drive/folders/src_root"
    dst_url = "https://drive.google.com/drive/folders/dst_root"

    plan = build_execution_plan(drive, drive, src_url, dst_url, _locale_independent_config(OperationMode.MOVE))
    assert len(plan.operations) == 1
    assert plan.operations[0].dest_rel_path == "2023/11-2023/IMG/051120231420_IMG.jpg"

    manifest, manifest_path = execute_plan(plan, drive, drive, manifest_dir=tmp_path / "manifests")
    assert manifest.records[0].status == "ok"
    assert svc.copy_calls == 1
    assert svc.download_calls == 0  # Proves server-side fast copy ran without downloading!
    assert svc.items["photo_1"]["trashed"] is True  # Original moved to Drive Trash

    # Undo should untrash the original, delete the copied file, and remove created folders
    reverted, errors = undo_manifest(manifest_path, drive, drive)
    assert reverted == 1
    assert errors == []
    assert svc.items["photo_1"]["trashed"] is False
    assert manifest.records[0].dest_id not in svc.items
    for folder_id in manifest.created_folders:
        assert folder_id not in svc.items


def test_local_to_drive_upload_timestamp_and_duplicate_skip(tmp_path: Path) -> None:
    local_src = tmp_path / "local_src"
    local_src.mkdir()
    _make_local_jpeg(local_src / "beach.jpg", exif_dt="2022:08:19 17:45:00")

    svc = FakeDriveService()
    svc.add_folder("dst_cloud", "Cloud Backup")

    local_p = LocalProvider()
    drive_p = GoogleDriveProvider(service=svc)
    dst_url = "https://drive.google.com/drive/folders/dst_cloud"

    # First run uploads the file with preserved modifiedTime
    plan1 = build_execution_plan(local_p, drive_p, str(local_src), dst_url, _locale_independent_config())
    manifest1, _ = execute_plan(plan1, local_p, drive_p, manifest_dir=tmp_path / "manifests")
    assert manifest1.records[0].status == "ok"
    uploaded = svc.items[manifest1.records[0].dest_id]
    assert uploaded["name"] == "190820221745_IMG.jpg"
    assert uploaded["modifiedTime"].startswith("2022-08-19")

    # Second run detects identical MD5 already in Drive and skips as duplicate
    plan2 = build_execution_plan(local_p, drive_p, str(local_src), dst_url, _locale_independent_config())
    assert plan2.skipped_duplicates == 1
    assert plan2.operations[0].action == OpAction.SKIP_DUPLICATE


def test_drive_to_local_download_preserves_timestamp(tmp_path: Path) -> None:
    svc = FakeDriveService()
    svc.add_folder("src_cloud", "Cloud Photos")
    svc.add_file(
        "cloud_img",
        "sunset.jpg",
        parent_id="src_cloud",
        content=b"sunset-photo-bytes",
        modified_time="2025-05-01T10:00:00Z",
        image_time="2021:09:14 18:05:00",
    )

    local_dest = tmp_path / "local_dest"
    local_dest.mkdir()

    drive_p = GoogleDriveProvider(service=svc)
    local_p = LocalProvider()
    src_url = "https://drive.google.com/drive/folders/src_cloud"

    plan = build_execution_plan(drive_p, local_p, src_url, str(local_dest), _locale_independent_config())
    manifest, _ = execute_plan(plan, drive_p, local_p, manifest_dir=tmp_path / "manifests")
    assert manifest.records[0].status == "ok"

    downloaded = local_dest / "2021/09-2021/IMG/140920211805_IMG.jpg"
    assert downloaded.exists()
    # Verify os.utime restored the resolved photo date on local disk
    restored_mtime = datetime.fromtimestamp(os.stat(downloaded).st_mtime)
    assert (restored_mtime.year, restored_mtime.month, restored_mtime.day, restored_mtime.hour, restored_mtime.minute) == (
        2021, 9, 14, 18, 5
    )


def test_drive_quota_blocks_execution_when_insufficient(tmp_path: Path) -> None:
    local_src = tmp_path / "src"
    local_src.mkdir()
    _make_local_jpeg(local_src / "pic.jpg", exif_dt="2023:04:10 11:00:00")

    # Only 50 MB free in Drive, which is below the 100 MB minimum safety margin
    svc = FakeDriveService(quota_limit=50 * 1024 * 1024, quota_usage=0)
    svc.add_folder("tight_drive", "Almost Full")

    local_p = LocalProvider()
    drive_p = GoogleDriveProvider(service=svc)

    plan = build_execution_plan(
        local_p,
        drive_p,
        str(local_src),
        "https://drive.google.com/drive/folders/tight_drive",
        _locale_independent_config(),
    )
    assert plan.space_check.dest_has_space is False

    with pytest.raises(InsufficientDestinationSpaceError):
        execute_plan(plan, local_p, drive_p, manifest_dir=tmp_path / "manifests")
