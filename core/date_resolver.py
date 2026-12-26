# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    date_resolver.py                               ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 15:56:15 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 15:56:24 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import re
import struct
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from PIL import Image

from core.models import DateCandidate, MediaFile, MediaType

try:
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:
    pass

MIN_VALID_DATE = datetime(1990, 1, 1)
MAC_EPOCH = datetime(1904, 1, 1, tzinfo=timezone.utc)

# Common camera, screenshot, and messaging filename patterns
_DATETIME_PATTERNS: tuple[re.Pattern[str], ...] = (
    # YYYYMMDD_HHMMSS or YYYY-MM-DD-HH-MM-SS (Android, iOS, Screenshots)
    re.compile(
        r"(?<!\d)(199\d|20\d{2})[-_.]?(0[1-9]|1[0-2])[-_.]?(0[1-9]|[12]\d|3[01])"
        r"[-_. T]([01]\d|2[0-3])[-_.]?([0-5]\d)(?:[-_.]?([0-5]\d))?(?!\d)"
    ),
)

_DATE_ONLY_PATTERNS: tuple[re.Pattern[str], ...] = (
    # YYYYMMDD or YYYY-MM-DD (WhatsApp: IMG-20230512-WA0001)
    re.compile(r"(?<!\d)(199\d|20\d{2})[-_.]?(0[1-9]|1[0-2])[-_.]?(0[1-9]|[12]\d|3[01])(?!\d)"),
    # DD-MM-YYYY (only with explicit separator to avoid ambiguity)
    re.compile(r"(?<!\d)(0[1-9]|[12]\d|3[01])[-_.](0[1-9]|1[0-2])[-_.](199\d|20\d{2})(?!\d)"),
)

_EXIF_DATE_TAGS = (36867, 36868, 306)  # DateTimeOriginal, DateTimeDigitized, DateTime


def is_sane_datetime(dt: datetime) -> bool:
    naive = dt.replace(tzinfo=None)
    max_valid = datetime.now() + timedelta(days=1)
    return MIN_VALID_DATE <= naive <= max_valid


def extract_exif_datetime(path: Path) -> Optional[datetime]:
    """Read earliest valid EXIF timestamp from an image (JPEG, TIFF, PNG, HEIC, etc.)."""
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            if not exif:
                return None
            # Check Exif SubIFD (0x8769) where DateTimeOriginal lives on modern Pillow
            sub_ifd = exif.get_ifd(0x8769) if hasattr(exif, "get_ifd") else {}
            found: list[datetime] = []
            for tag_id in _EXIF_DATE_TAGS:
                raw = sub_ifd.get(tag_id) or exif.get(tag_id)
                if not raw:
                    continue
                text = str(raw).strip().rstrip("\x00")
                for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
                    try:
                        parsed = datetime.strptime(text[:19], fmt)
                        if is_sane_datetime(parsed):
                            found.append(parsed)
                        break
                    except ValueError:
                        continue
            return min(found) if found else None
    except Exception:
        return None


def extract_mp4_creation_datetime(path: Path) -> Optional[datetime]:
    """Lightweight pure-Python MP4/MOV 'mvhd' atom parser (no external ffmpeg/exiftool needed)."""
    try:
        with path.open("rb") as f:
            data = f.read(4 * 1024 * 1024)  # Inspect first 4 MB (moov usually near start)
            idx = data.find(b"mvhd")
            if idx == -1:
                # Some cameras put moov at the tail of the file
                file_size = path.stat().st_size
                if file_size > 4 * 1024 * 1024:
                    f.seek(max(0, file_size - 4 * 1024 * 1024))
                    data = f.read()
                    idx = data.find(b"mvhd")
            if idx == -1 or idx + 20 > len(data):
                return None

            version = data[idx + 4]
            if version == 0:
                creation_secs = struct.unpack(">I", data[idx + 8 : idx + 12])[0]
            elif version == 1 and idx + 24 <= len(data):
                creation_secs = struct.unpack(">Q", data[idx + 8 : idx + 16])[0]
            else:
                return None

            if creation_secs == 0:
                return None
            dt_utc = MAC_EPOCH + timedelta(seconds=creation_secs)
            dt_local = dt_utc.astimezone().replace(tzinfo=None)
            return dt_local if is_sane_datetime(dt_local) else None
    except Exception:
        return None


def extract_filename_candidates(filename: str) -> list[DateCandidate]:
    candidates: list[DateCandidate] = []
    stem = Path(filename).stem

    for pat in _DATETIME_PATTERNS:
        for m in pat.finditer(stem):
            try:
                y, mo, d, h, mi = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))
                sec = int(m.group(6)) if m.group(6) else 0
                dt = datetime(y, mo, d, h, mi, sec)
                if is_sane_datetime(dt):
                    candidates.append(DateCandidate(dt=dt, has_time=True, source="filename"))
            except ValueError:
                continue

    if candidates:
        return candidates

    for i, pat in enumerate(_DATE_ONLY_PATTERNS):
        for m in pat.finditer(stem):
            try:
                if i == 0:
                    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
                else:
                    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
                dt = datetime(y, mo, d, 0, 0, 0)
                if is_sane_datetime(dt):
                    candidates.append(DateCandidate(dt=dt, has_time=False, source="filename"))
            except ValueError:
                continue

    return candidates


def verify_file_readable(path: Path, media_type: MediaType) -> bool:
    """Confirm the file is non-empty and (for standard images) not corrupt."""
    try:
        if path.stat().st_size == 0:
            return False
        if media_type == MediaType.IMG and path.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"):
            with Image.open(path) as img:
                img.verify()
        return True
    except Exception:
        return False


def resolve_best_date(media_file: MediaFile, local_path: Optional[Path] = None) -> Optional[DateCandidate]:
    """
    Gather all valid date sources and choose:
      1. Oldest calendar day (YYYY-MM-DD)
      2. On a same-day tie, prefer a candidate WITH a timestamp over date-only
      3. Among timestamped ties on that day, prefer embedded metadata then earliest time
    Returns None if file is corrupt or has zero valid dates (routed to 'uncharted').
    """
    if local_path is not None and not verify_file_readable(local_path, media_file.media_type):
        return None

    candidates: list[DateCandidate] = []

    # 1. Embedded metadata (pre-populated from Drive or read locally)
    if media_file.embedded_time and is_sane_datetime(media_file.embedded_time):
        candidates.append(
            DateCandidate(dt=media_file.embedded_time.replace(tzinfo=None), has_time=True, source="embedded")
        )
    elif local_path is not None:
        if media_file.media_type == MediaType.IMG:
            exif_dt = extract_exif_datetime(local_path)
            if exif_dt:
                candidates.append(DateCandidate(dt=exif_dt, has_time=True, source="exif"))
        else:
            vid_dt = extract_mp4_creation_datetime(local_path)
            if vid_dt:
                candidates.append(DateCandidate(dt=vid_dt, has_time=True, source="video_atom"))

    # 2. Filename patterns
    candidates.extend(extract_filename_candidates(media_file.name))

    # 3. Modified & Created times
    if media_file.modified_time and is_sane_datetime(media_file.modified_time):
        candidates.append(
            DateCandidate(dt=media_file.modified_time.replace(tzinfo=None), has_time=True, source="mtime")
        )
    if media_file.created_time and is_sane_datetime(media_file.created_time):
        candidates.append(
            DateCandidate(dt=media_file.created_time.replace(tzinfo=None), has_time=True, source="ctime")
        )

    if not candidates:
        return None

    # Step 1: find the earliest calendar date
    earliest_day = min(c.dt.date() for c in candidates)
    same_day = [c for c in candidates if c.dt.date() == earliest_day]

    # Step 2: prefer timestamped over date-only
    timestamped = [c for c in same_day if c.has_time]
    if timestamped:
        source_priority = {"exif": 0, "video_atom": 0, "embedded": 0, "filename": 1, "mtime": 2, "ctime": 3}
        timestamped.sort(key=lambda c: (source_priority.get(c.source, 9), c.dt))
        return timestamped[0]

    return same_day[0]
