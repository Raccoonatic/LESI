# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    test_step1.py                                  ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 15:59:52 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:06:50 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image

from core.executor import execute_plan, undo_manifest
from core.models import FolderLayer, MediaType, OperationMode, OrganizerConfig
from core.planner import build_execution_plan
from core.template_engine import render_preview, validate_template
from providers.local import LocalProvider


def _make_jpeg(path: Path, exif_dt: str | None = None, mtime: datetime | None = None) -> None:
    img = Image.new("RGB", (16, 16), color=(120, 180, 220))
    if exif_dt:
        exif = img.getexif()
        exif[36867] = exif_dt  # DateTimeOriginal
        img.save(path, format="JPEG", exif=exif)
    else:
        img.save(path, format="JPEG")
    if mtime:
        ts = mtime.timestamp()
        os.utime(path, (ts, ts))


def test_template_validation_and_oct_11_1991_preview():
    # Valid: tokens + cross-OS special characters
    assert validate_template("DMYYHm_TAG").is_valid
    assert validate_template("DDD, D-MMM-YY [H.m] (TAGTYPE)!").is_valid

    # Invalid: stray letters, digits, or Windows-forbidden characters
    assert not validate_template("Vacation_DMYY").is_valid
    assert not validate_template("DMYY_123").is_valid
    assert not validate_template("DMYY:Hm").is_valid
    assert not validate_template("YY.", is_folder=True).is_valid

    # Preview uses October 11, 1991 10:45
    cfg = OrganizerConfig()
    folder, filename = render_preview(cfg.filename_template, cfg.folder_layers, tag="")
    assert filename == "111019911045_IMG.jpeg"
    assert folder.startswith("1991/") and folder.endswith("-1991/IMG")

    # Custom tag & non-exclusive TAGTYPE
    _, tagged_fn = render_preview("DMYYHm_TAGTYPE", cfg.folder_layers, tag="Birthday")
    assert tagged_fn == "111019911045_BirthdayIMG.jpeg"


def test_end_to_end_dates_collisions_uncharted_and_undo(tmp_path: Path):
    src = tmp_path / "src"
    dest = tmp_path / "dest"
    manifests = tmp_path / "manifests"
    src.mkdir()
    dest.mkdir()

    # 1. Single photo with EXIF (older than mtime -> EXIF wins)
    _make_jpeg(
        src / "holiday.jpeg",
        exif_dt="2022:07:04 13:30:00",
        mtime=datetime(2025, 1, 1, 9, 0),
    )

    # 2. WhatsApp date-only photo (filename day 2023-05-12 older than mtime -> 0000 time)
    _make_jpeg(
        src / "IMG-20230512-WA0001.jpg",
        mtime=datetime(2025, 6, 1, 14, 0),
    )

    # 3. Same-day tie: filename date-only vs mtime WITH timestamp on same day -> mtime wins!
    _make_jpeg(
        src / "IMG-20240820-WA0009.jpg",
        mtime=datetime(2024, 8, 20, 16, 45),
    )

    # 4. Two burst photos colliding at the exact same minute -> IMG1 and IMG2
    _make_jpeg(src / "burst_a.jpg", exif_dt="2026:03:10 09:15:01")
    _make_jpeg(src / "burst_b.jpg", exif_dt="2026:03:10 09:15:44")

    # 5. Corrupt JPEG -> routed to uncharted/
    (src / "broken.jpg").write_bytes(b"not-a-valid-jpeg")

    provider = LocalProvider()
    cfg = OrganizerConfig(
        mode=OperationMode.COPY,
        folder_layers=[
            FolderLayer("YY", True),
            FolderLayer("M-YY", True),  # Locale-independent assertion
            FolderLayer("TYPE", True),
        ],
    )

    plan = build_execution_plan(provider, provider, str(src), str(dest), cfg)
    assert plan.collision_groups == 1
    assert plan.uncharted_count == 1
    assert plan.space_check.dest_has_space

    manifest, manifest_path = execute_plan(plan, provider, provider, manifest_dir=manifests)
    assert all(r.status == "ok" for r in manifest.records)

    # Verify outputs
    assert (dest / "2022/07-2022/IMG/040720221330_IMG.jpeg").exists()
    assert (dest / "2023/05-2023/IMG/120520230000_IMG.jpg").exists()
    assert (dest / "2024/08-2024/IMG/200820241645_IMG.jpg").exists()
    assert (dest / "2026/03-2026/IMG/100320260915_IMG1.jpg").exists()
    assert (dest / "2026/03-2026/IMG/100320260915_IMG2.jpg").exists()
    assert (dest / "uncharted/broken.jpg").exists()

    # Undo cleans up all copied files and created folders
    reverted, errors = undo_manifest(manifest_path, provider, provider)
    assert reverted == 6
    assert errors == []
    assert list(dest.iterdir()) == []
