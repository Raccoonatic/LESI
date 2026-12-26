# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    gdrive.py                                      ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 17:00:33 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 17:00:56 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import hashlib
import io
import re
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Optional
from urllib.parse import parse_qs, urlparse

from core.logger import LESI_HOME, get_logger
from core.models import DEFAULT_VIDEO_EXTENSIONS, MediaFile, MediaType
from providers.base import StorageProvider

logger = get_logger(__name__)

DRIVE_SCOPES: list[str] = ["https://www.googleapis.com/auth/drive"]
FOLDER_MIME_TYPE = "application/vnd.google-apps.folder"
DEFAULT_CREDENTIALS_PATH = LESI_HOME / "credentials.json"
DEFAULT_TOKEN_PATH = LESI_HOME / "token.json"

_DOWNLOAD_CHUNK_SIZE = 8 * 1024 * 1024  # 8 MB chunks for resumable downloads
_DRIVE_FOLDER_URL_RE = re.compile(
    r"drive\.google\.com/(?:drive/(?:u/\d+/)?)?folders/([A-Za-z0-9_-]+)",
    re.IGNORECASE,
)
_GDRIVE_SCHEME_RE = re.compile(r"^gdrive://([A-Za-z0-9_-]+)/?$", re.IGNORECASE)
_BARE_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def is_gdrive_ref(ref: str) -> bool:
    """Return True if the input string looks like a Google Drive link or gdrive:// URI."""
    cleaned = ref.strip()
    if not cleaned:
        return False
    lower = cleaned.lower()
    if lower.startswith("gdrive://"):
        return True
    if "drive.google.com" in lower:
        return True
    return False


def extract_drive_folder_id(folder_ref: str) -> str:
    """
    Extract a Google Drive folder ID from a Drive URL, gdrive:// URI, or raw folder ID.
    Raises ValueError if the link cannot be parsed.
    """
    cleaned = folder_ref.strip()
    if not cleaned:
        raise ValueError("Google Drive folder link cannot be empty.")

    scheme_match = _GDRIVE_SCHEME_RE.match(cleaned)
    if scheme_match:
        return scheme_match.group(1)

    folder_match = _DRIVE_FOLDER_URL_RE.search(cleaned)
    if folder_match:
        return folder_match.group(1)

    if "drive.google.com" in cleaned.lower():
        parsed = urlparse(cleaned)
        query_ids = parse_qs(parsed.query).get("id")
        if query_ids and _BARE_ID_RE.match(query_ids[0]):
            return query_ids[0]
        raise ValueError(f"Could not extract a Google Drive folder ID from link: {cleaned}")

    # Allow already-extracted raw folder IDs (no path slashes or drive letters)
    if "/" not in cleaned and "\\" not in cleaned and ":" not in cleaned and _BARE_ID_RE.match(cleaned):
        return cleaned

    raise ValueError(f"Invalid Google Drive folder reference: {cleaned}")


def _escape_query_literal(value: str) -> str:
    """Escape single quotes and backslashes for Google Drive query strings."""
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _parse_drive_datetime(raw: Optional[str]) -> Optional[datetime]:
    """
    Parse RFC 3339 timestamps (e.g. '2024-07-04T13:30:00.000Z') or EXIF-style
    imageMediaMetadata.time ('2024:07:04 13:30:00') into naive local datetime objects
    so comparisons stay consistent with LocalProvider.
    """
    if not raw:
        return None
    text = raw.strip()
    # 1. Try EXIF-style timestamp returned by Drive's imageMediaMetadata.time
    try:
        return datetime.strptime(text, "%Y:%m:%d %H:%M:%S")
    except ValueError:
        pass

    # 2. Try ISO 8601 / RFC 3339 timestamp
    try:
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is not None:
            dt = dt.astimezone().replace(tzinfo=None)
        return dt
    except ValueError:
        return None


def _to_rfc3339_utc(dt: datetime) -> str:
    """Convert a naive or aware datetime into Google Drive's RFC 3339 UTC format."""
    if dt.tzinfo is None:
        aware = dt.astimezone()
    else:
        aware = dt
    utc_dt = aware.astimezone(timezone.utc)
    return utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class GoogleDriveProvider(StorageProvider):
    """Google Drive API v3 implementation of LESI's StorageProvider contract."""

    kind: Literal["local", "gdrive"] = "gdrive"

    def __init__(
        self,
        *,
        credentials_path: Path = DEFAULT_CREDENTIALS_PATH,
        token_path: Path = DEFAULT_TOKEN_PATH,
        service: Any = None,
    ) -> None:
        self.credentials_path = credentials_path.expanduser()
        self.token_path = token_path.expanduser()
        self._service: Any = service
        # Cache maps (parent_folder_id, child_name_lowercase) -> child_folder_id
        self._folder_cache: dict[tuple[str, str], str] = {}

    def _get_service(self) -> Any:
        """Return an authenticated Drive v3 service, running OAuth browser login if needed."""
        if self._service is not None:
            return self._service

        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build

        creds: Optional[Credentials] = None
        if self.token_path.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(self.token_path), DRIVE_SCOPES)
            except Exception as exc:
                logger.warning("Existing Drive token could not be loaded (%s); re-authenticating.", exc)
                creds = None

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing expired Google Drive OAuth token.")
                creds.refresh(Request())
            else:
                if not self.credentials_path.exists():
                    raise FileNotFoundError(
                        f"Google Drive credentials file not found at {self.credentials_path}. "
                        "Place your Google Cloud Desktop OAuth credentials.json there before using Google Drive."
                    )
                logger.info("Launching browser sign-in for Google Drive OAuth.")
                flow = InstalledAppFlow.from_client_secrets_file(str(self.credentials_path), DRIVE_SCOPES)
                creds = flow.run_local_server(port=0)

            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            self.token_path.write_text(creds.to_json(), encoding="utf-8")
            logger.info("Saved Google Drive OAuth token to %s", self.token_path)

        self._service = build("drive", "v3", credentials=creds, cache_discovery=False)
        return self._service

    # ------------------------------------------------------------------
    # StorageProvider Interface
    # ------------------------------------------------------------------

    def verify_access(self, folder_ref: str, *, require_write: bool) -> tuple[bool, str]:
        try:
            folder_id = extract_drive_folder_id(folder_ref)
        except ValueError as exc:
            return False, str(exc)

        try:
            service = self._get_service()
            meta = (
                service.files()
                .get(
                    fileId=folder_id,
                    fields="id, name, mimeType, trashed, capabilities(canAddChildren, canEdit)",
                    supportsAllDrives=True,
                )
                .execute()
            )
        except Exception as exc:
            logger.error("Google Drive access check failed for %s: %s", folder_ref, exc)
            return False, f"Could not access Google Drive folder: {exc}"

        if meta.get("trashed"):
            return False, f"Google Drive folder '{meta.get('name', folder_id)}' is in the Trash."

        if meta.get("mimeType") != FOLDER_MIME_TYPE:
            return False, f"Google Drive link points to a file, not a folder: {meta.get('name', folder_id)}"

        caps = meta.get("capabilities") or {}
        if require_write and not (caps.get("canAddChildren", True) and caps.get("canEdit", True)):
            return False, f"No write permission for Google Drive folder: {meta.get('name', folder_id)}"

        return True, str(meta.get("name") or folder_id)

    def list_files(
        self,
        folder_ref: str,
        extensions: list[str],
        *,
        recursive: bool = False,
    ) -> list[MediaFile]:
        root_id = extract_drive_folder_id(folder_ref)
        service = self._get_service()

        ext_set = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in extensions}
        video_exts = set(DEFAULT_VIDEO_EXTENSIONS)

        results: list[MediaFile] = []
        queue: deque[str] = deque([root_id])
        visited_folders: set[str] = {root_id}

        while queue:
            current_folder_id = queue.popleft()
            page_token: Optional[str] = None
            query = f"'{_escape_query_literal(current_folder_id)}' in parents and trashed = false"

            while True:
                response = (
                    service.files()
                    .list(
                        q=query,
                        spaces="drive",
                        pageSize=1000,
                        pageToken=page_token,
                        fields=(
                            "nextPageToken, "
                            "files(id, name, mimeType, size, md5Checksum, "
                            "modifiedTime, createdTime, imageMediaMetadata(time))"
                        ),
                        includeItemsFromAllDrives=True,
                        supportsAllDrives=True,
                    )
                    .execute()
                )

                for item in response.get("files", []):
                    mime = item.get("mimeType", "")
                    item_id = item["id"]
                    name = item.get("name", "")

                    if mime == FOLDER_MIME_TYPE:
                        self._folder_cache[(current_folder_id, name.lower())] = item_id
                        if recursive and item_id not in visited_folders:
                            visited_folders.add(item_id)
                            queue.append(item_id)
                        continue

                    ext = Path(name).suffix.lower()
                    if ext not in ext_set:
                        continue

                    media_type = MediaType.VID if ext in video_exts else MediaType.IMG
                    img_meta = item.get("imageMediaMetadata") or {}

                    results.append(
                        MediaFile(
                            provider_id=item_id,
                            name=name,
                            extension=ext,
                            size_bytes=int(item.get("size") or 0),
                            media_type=media_type,
                            modified_time=_parse_drive_datetime(item.get("modifiedTime")),
                            created_time=_parse_drive_datetime(item.get("createdTime")),
                            embedded_time=_parse_drive_datetime(img_meta.get("time")),
                            md5_checksum=item.get("md5Checksum"),
                        )
                    )

                page_token = response.get("nextPageToken")
                if not page_token:
                    break

        return results

    def get_local_path(self, media_file: MediaFile) -> Optional[Path]:
        return None

    def get_available_space(self, folder_ref: str) -> Optional[int]:
        service = self._get_service()
        about = service.about().get(fields="storageQuota").execute()
        quota = about.get("storageQuota") or {}
        limit_raw = quota.get("limit")
        if limit_raw is None:
            # Google Workspace accounts with unlimited storage omit "limit"
            return None
        limit = int(limit_raw)
        usage = int(quota.get("usage") or 0)
        return max(0, limit - usage)

    def check_trash_capacity(self, source_ref: str, load_bytes: int) -> tuple[bool, Optional[str]]:
        try:
            avail = self.get_available_space(source_ref)
        except Exception as exc:
            logger.warning("Could not verify Google Drive Trash quota: %s", exc)
            return False, "Could not verify Google Drive storage quota for Trash backup."

        if avail is None:
            return True, None

        # Drive Trash counts toward overall Drive quota. If quota is completely exhausted,
        # Drive may block trashing or purge trashed items early.
        if avail <= 0:
            return (
                False,
                "Google Drive storage quota is full (0.00 GB free). "
                "Moved originals may not be safely retained in Drive Trash.",
            )
        return True, None

    def _find_child_folder_id(self, parent_id: str, folder_name: str) -> Optional[str]:
        """Look up a direct child folder by name (case-insensitive) using the cache first."""
        cache_key = (parent_id, folder_name.lower())
        if cache_key in self._folder_cache:
            return self._folder_cache[cache_key]

        service = self._get_service()
        query = (
            f"'{_escape_query_literal(parent_id)}' in parents "
            f"and mimeType = '{FOLDER_MIME_TYPE}' and trashed = false"
        )
        page_token: Optional[str] = None
        while True:
            resp = (
                service.files()
                .list(
                    q=query,
                    spaces="drive",
                    pageSize=1000,
                    pageToken=page_token,
                    fields="nextPageToken, files(id, name)",
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True,
                )
                .execute()
            )
            for item in resp.get("files", []):
                self._folder_cache[(parent_id, item["name"].lower())] = item["id"]
            if cache_key in self._folder_cache:
                return self._folder_cache[cache_key]
            page_token = resp.get("nextPageToken")
            if not page_token:
                break

        return None

    def get_existing_file_md5(self, dest_root: str, rel_folder: str, filename: str) -> Optional[str]:
        current_folder_id = extract_drive_folder_id(dest_root)
        if rel_folder:
            for part in Path(rel_folder).parts:
                next_id = self._find_child_folder_id(current_folder_id, part)
                if next_id is None:
                    return None
                current_folder_id = next_id

        service = self._get_service()
        query = (
            f"'{_escape_query_literal(current_folder_id)}' in parents "
            f"and mimeType != '{FOLDER_MIME_TYPE}' and trashed = false"
        )
        target_lower = filename.lower()
        page_token: Optional[str] = None
        while True:
            resp = (
                service.files()
                .list(
                    q=query,
                    spaces="drive",
                    pageSize=1000,
                    pageToken=page_token,
                    fields="nextPageToken, files(id, name, md5Checksum)",
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True,
                )
                .execute()
            )
            for item in resp.get("files", []):
                if item.get("name", "").lower() == target_lower:
                    return item.get("md5Checksum") or self.compute_md5(item["id"])
            page_token = resp.get("nextPageToken")
            if not page_token:
                break

        return None

    def compute_md5(self, file_id: str) -> str:
        service = self._get_service()
        meta = (
            service.files()
            .get(fileId=file_id, fields="md5Checksum", supportsAllDrives=True)
            .execute()
        )
        checksum = meta.get("md5Checksum")
        if not checksum:
            raise IOError(f"Google Drive did not return an MD5 checksum for file {file_id}")
        return str(checksum)

    def ensure_folder_path(self, dest_root: str, rel_folder: str) -> tuple[str, list[str]]:
        current_id = extract_drive_folder_id(dest_root)
        created_ids: list[str] = []

        if not rel_folder:
            return current_id, created_ids

        service = self._get_service()
        for part in Path(rel_folder).parts:
            existing_id = self._find_child_folder_id(current_id, part)
            if existing_id is not None:
                current_id = existing_id
                continue

            body = {
                "name": part,
                "mimeType": FOLDER_MIME_TYPE,
                "parents": [current_id],
            }
            created = (
                service.files()
                .create(body=body, fields="id", supportsAllDrives=True)
                .execute()
            )
            new_id = str(created["id"])
            self._folder_cache[(current_id, part.lower())] = new_id
            created_ids.append(new_id)
            current_id = new_id

        return current_id, created_ids

    def copy_from_local_file(
        self,
        local_src: Path,
        dest_root: str,
        rel_folder: str,
        dest_filename: str,
        preserve_mtime: Optional[datetime] = None,
    ) -> tuple[str, str]:
        from googleapiclient.http import MediaFileUpload

        folder_id, _ = self.ensure_folder_path(dest_root, rel_folder)
        service = self._get_service()

        metadata: dict[str, Any] = {
            "name": dest_filename,
            "parents": [folder_id],
        }
        if preserve_mtime is not None:
            metadata["modifiedTime"] = _to_rfc3339_utc(preserve_mtime)

        media = MediaFileUpload(str(local_src), resumable=True)
        created = (
            service.files()
            .create(
                body=metadata,
                media_body=media,
                fields="id, md5Checksum",
                supportsAllDrives=True,
            )
            .execute()
        )
        new_id = str(created["id"])
        md5 = str(created.get("md5Checksum") or self.compute_md5(new_id))
        return new_id, md5

    def copy_within_drive(
        self,
        source_file_id: str,
        dest_root: str,
        rel_folder: str,
        dest_filename: str,
        preserve_mtime: Optional[datetime] = None,
    ) -> tuple[str, str]:
        """Fast cloud-native copy inside Google Drive without downloading or re-uploading."""
        folder_id, _ = self.ensure_folder_path(dest_root, rel_folder)
        service = self._get_service()

        metadata: dict[str, Any] = {
            "name": dest_filename,
            "parents": [folder_id],
        }
        if preserve_mtime is not None:
            metadata["modifiedTime"] = _to_rfc3339_utc(preserve_mtime)

        copied = (
            service.files()
            .copy(
                fileId=source_file_id,
                body=metadata,
                fields="id, md5Checksum",
                supportsAllDrives=True,
            )
            .execute()
        )
        new_id = str(copied["id"])
        md5 = str(copied.get("md5Checksum") or self.compute_md5(new_id))
        return new_id, md5

    def download_to_local(self, file_id: str, target_local_path: Path) -> str:
        from googleapiclient.http import MediaIoBaseDownload

        service = self._get_service()
        request = service.files().get_media(fileId=file_id, supportsAllDrives=True)
        target_local_path.parent.mkdir(parents=True, exist_ok=True)

        if getattr(request, "http", None) is not None:
            with target_local_path.open("wb") as fh:
                downloader = MediaIoBaseDownload(fh, request, chunksize=_DOWNLOAD_CHUNK_SIZE)
                done = False
                while not done:
                    _, done = downloader.next_chunk()
        else:
            # Supports lightweight mock requests in unit tests
            data = request.execute()
            if isinstance(data, io.BytesIO):
                data = data.getvalue()
            target_local_path.write_bytes(data)

        h = hashlib.md5()
        with target_local_path.open("rb") as fh:
            while chunk := fh.read(1024 * 1024):
                h.update(chunk)
        return h.hexdigest()

    def trash_file(self, file_id: str, *, permanent_fallback: bool = False) -> bool:
        service = self._get_service()
        try:
            service.files().update(
                fileId=file_id,
                body={"trashed": True},
                fields="id, trashed",
                supportsAllDrives=True,
            ).execute()
            return True
        except Exception as exc:
            if permanent_fallback:
                logger.warning("Drive trash failed for %s (%s); deleting permanently.", file_id, exc)
                self.delete_file_permanently(file_id)
                return False
            raise

    def restore_from_trash(self, file_id: str) -> bool:
        """Untrash a Google Drive file in place (used when undoing a Drive Move)."""
        service = self._get_service()
        try:
            service.files().update(
                fileId=file_id,
                body={"trashed": False},
                fields="id, trashed",
                supportsAllDrives=True,
            ).execute()
            return True
        except Exception as exc:
            logger.warning("Could not restore %s from Drive Trash: %s", file_id, exc)
            return False

    def delete_file_permanently(self, file_id: str) -> None:
        service = self._get_service()
        service.files().delete(fileId=file_id, supportsAllDrives=True).execute()

    def remove_empty_folder(self, folder_id: str) -> None:
        service = self._get_service()
        query = f"'{_escape_query_literal(folder_id)}' in parents and trashed = false"
        resp = (
            service.files()
            .list(
                q=query,
                spaces="drive",
                pageSize=1,
                fields="files(id)",
                includeItemsFromAllDrives=True,
                supportsAllDrives=True,
            )
            .execute()
        )
        if not resp.get("files"):
            service.files().delete(fileId=folder_id, supportsAllDrives=True).execute()
            # Evict the deleted folder from the local lookup cache
            self._folder_cache = {
                key: val for key, val in self._folder_cache.items() if val != folder_id
            }
