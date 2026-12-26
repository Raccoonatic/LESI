# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    test_updater.py                                ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:11:31 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:11:49 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from core.models import FolderLayer
from core.updater import (
    COMMIT_STAMP_FILE,
    UpdateFailedError,
    apply_update,
    check_for_updates,
)
from ui.assets import (
    build_preview_lines,
    extensions_for_media_mode,
    find_latest_manifest,
    format_bytes,
    media_mode_from_extensions,
)
from ui.theme import get_theme, list_themes


def _make_fake_zipball(dest_zip: Path, files: dict[str, str]) -> None:
    with zipfile.ZipFile(dest_zip, "w") as zf:
        for rel_path, content in files.items():
            zf.writestr(f"Raccoonatic-LESI-newsha/{rel_path}", content)


def test_check_for_updates_detects_new_commit(tmp_path: Path) -> None:
    (tmp_path / COMMIT_STAMP_FILE).write_text("aaaa1111\n", encoding="utf-8")

    fake_api = lambda _url: {
        "sha": "bbbb222233334444",
        "commit": {
            "message": "fix: polish Libra constellation\nextra details",
            "committer": {"date": "2026-12-26T18:00:00Z"},
        },
    }

    res = check_for_updates(tmp_path, fetch_json=fake_api)
    assert res.update_available is True
    assert res.short_local == "aaaa111"
    assert res.short_remote == "bbbb222"
    assert res.remote_message == "fix: polish Libra constellation"


def test_apply_update_success_cleans_up_backup(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    backups = tmp_path / "backups"
    repo.mkdir()
    (repo / COMMIT_STAMP_FILE).write_text("oldsha111\n", encoding="utf-8")
    (repo / "hello.txt").write_text("old version", encoding="utf-8")

    fake_api = lambda _url: {"sha": "newsha999", "commit": {"message": "v2"}}
    fake_dl = lambda _url, out: _make_fake_zipball(out, {"hello.txt": "new version"})

    result = apply_update(
        repo,
        backup_root=backups,
        fetch_json=fake_api,
        download_zip=fake_dl,
    )
    assert result.new_commit == "newsha999"
    assert (repo / "hello.txt").read_text(encoding="utf-8") == "new version"
    assert (repo / COMMIT_STAMP_FILE).read_text(encoding="utf-8").strip() == "newsha999"
    # Backup must be deleted on success
    assert list(backups.glob("backup_*")) == []


def test_apply_update_failure_rolls_back_and_raises(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    backups = tmp_path / "backups"
    repo.mkdir()
    (repo / COMMIT_STAMP_FILE).write_text("oldsha111\n", encoding="utf-8")
    (repo / "hello.txt").write_text("untouched original", encoding="utf-8")

    fake_api = lambda _url: {"sha": "broken999", "commit": {"message": "broken"}}

    def broken_download(_url: str, out: Path) -> None:
        # Write a corrupt zip file to simulate an interrupted download
        out.write_bytes(b"not-a-zip")

    with pytest.raises(UpdateFailedError):
        apply_update(
            repo,
            backup_root=backups,
            fetch_json=fake_api,
            download_zip=broken_download,
        )

    assert (repo / "hello.txt").read_text(encoding="utf-8") == "untouched original"
    assert (repo / COMMIT_STAMP_FILE).read_text(encoding="utf-8").strip() == "oldsha111"
    assert list(backups.glob("backup_*")) == []


def test_new_oct_11_1991_1045_preview_and_tri_toggle_helpers(tmp_path: Path) -> None:
    layers = [FolderLayer("YY", True), FolderLayer("M-YY", True), FolderLayer("TYPE", True)]
    img_prev, vid_prev = build_preview_lines("DMYYHm_TAG", layers, tag="Holiday")
    assert img_prev == "1991/10-1991/IMG/111019911045_Holiday.jpeg"
    assert vid_prev == "1991/10-1991/VID/111019911045_Holiday.mp4"

    photos_only = extensions_for_media_mode("photos")
    videos_only = extensions_for_media_mode("videos")
    both = extensions_for_media_mode("both")
    assert media_mode_from_extensions(photos_only) == "photos"
    assert media_mode_from_extensions(videos_only) == "videos"
    assert media_mode_from_extensions(both) == "both"

    assert len(list_themes()) >= 1
    assert get_theme("midnight_slate").id == "midnight_slate"
    assert format_bytes(5 * 1024**3) == "5.00 GB"

    (tmp_path / "run_20261226_120000.json").write_text("{}", encoding="utf-8")
    (tmp_path / "run_20261226_130000.undone.json").write_text("{}", encoding="utf-8")
    latest = find_latest_manifest(tmp_path)
    assert latest is not None and latest.name == "run_20261226_120000.json"
