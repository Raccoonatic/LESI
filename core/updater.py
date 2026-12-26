# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    updater.py                                     ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:06:33 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:06:46 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from core.logger import LESI_HOME, get_logger

logger = get_logger(__name__)

DEFAULT_GITHUB_REPO = "Raccoonatic/LESI"
DEFAULT_BRANCH = "main"
COMMIT_STAMP_FILE = ".lesi_commit"
BACKUP_ROOT = LESI_HOME / "backups"

_IGNORED_TOP_ENTRIES: frozenset[str] = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        ".pytest_cache",
        "build",
        "dist",
    }
)


class UpdateFailedError(RuntimeError):
    """Raised when applying an update fails (after rolling back to the backup)."""


@dataclass(frozen=True)
class UpdateCheckResult:
    local_commit: Optional[str]
    remote_commit: str
    remote_message: str
    remote_date: str
    update_available: bool

    @property
    def short_local(self) -> str:
        return self.local_commit[:7] if self.local_commit else "unknown"

    @property
    def short_remote(self) -> str:
        return self.remote_commit[:7]


@dataclass(frozen=True)
class UpdateApplyResult:
    previous_commit: Optional[str]
    new_commit: str
    updated_files: int


def get_local_commit(repo_root: Path) -> Optional[str]:
    """Read the running LESI commit SHA from .lesi_commit or local .git metadata."""
    stamp = repo_root / COMMIT_STAMP_FILE
    if stamp.exists():
        val = stamp.read_text(encoding="utf-8").strip()
        if val:
            return val

    # Try git CLI if available
    if (repo_root / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.strip()
        except Exception:
            pass

        # Fallback: parse .git/HEAD directly without calling git
        try:
            head_text = (repo_root / ".git" / "HEAD").read_text(encoding="utf-8").strip()
            if head_text.startswith("ref: "):
                ref_path = repo_root / ".git" / head_text[5:].strip()
                if ref_path.exists():
                    return ref_path.read_text(encoding="utf-8").strip()
            elif len(head_text) >= 7:
                return head_text
        except OSError:
            pass

    return None


def _default_fetch_json(url: str, timeout: float = 10.0) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "LESI-Updater/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _default_download_zip(url: str, dest_zip: Path, timeout: float = 30.0) -> None:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "LESI-Updater/1.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp, dest_zip.open("wb") as out:
        shutil.copyfileobj(resp, out)


def check_for_updates(
    repo_root: Path,
    *,
    repo: str = DEFAULT_GITHUB_REPO,
    branch: str = DEFAULT_BRANCH,
    fetch_json: Callable[[str], dict] = _default_fetch_json,
) -> UpdateCheckResult:
    """Compare the installed commit against the latest commit on GitHub."""
    url = f"https://api.github.com/repos/{repo}/commits/{branch}"
    logger.info("Checking for LESI updates at %s", url)
    data = fetch_json(url)

    remote_sha = str(data.get("sha") or "").strip()
    if not remote_sha:
        raise RuntimeError("GitHub returned an empty commit hash.")

    commit_info = data.get("commit") or {}
    raw_msg = str(commit_info.get("message") or "").strip()
    first_line = raw_msg.splitlines()[0] if raw_msg else "Latest update"
    committer = commit_info.get("committer") or commit_info.get("author") or {}
    remote_date = str(committer.get("date") or "")

    local_sha = get_local_commit(repo_root)
    update_available = local_sha is None or local_sha.lower() != remote_sha.lower()

    return UpdateCheckResult(
        local_commit=local_sha,
        remote_commit=remote_sha,
        remote_message=first_line,
        remote_date=remote_date,
        update_available=update_available,
    )


def _snapshot_project(repo_root: Path, backup_dir: Path) -> None:
    """Copy current project files (excluding caches/venv/.git) into backup_dir."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    for entry in repo_root.iterdir():
        if entry.name in _IGNORED_TOP_ENTRIES:
            continue
        dest = backup_dir / entry.name
        if entry.is_dir():
            shutil.copytree(
                entry,
                dest,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
            )
        else:
            shutil.copy2(entry, dest)


def _restore_snapshot(backup_dir: Path, repo_root: Path) -> None:
    """Roll back repo_root to match backup_dir cleanly."""
    for entry in list(repo_root.iterdir()):
        if entry.name in _IGNORED_TOP_ENTRIES:
            continue
        if entry.is_dir():
            shutil.rmtree(entry, ignore_errors=True)
        else:
            entry.unlink(missing_ok=True)

    for entry in backup_dir.iterdir():
        dest = repo_root / entry.name
        if entry.is_dir():
            shutil.copytree(entry, dest, dirs_exist_ok=True)
        else:
            shutil.copy2(entry, dest)


def apply_update(
    repo_root: Path,
    *,
    repo: str = DEFAULT_GITHUB_REPO,
    branch: str = DEFAULT_BRANCH,
    backup_root: Path = BACKUP_ROOT,
    fetch_json: Callable[[str], dict] = _default_fetch_json,
    download_zip: Callable[[str, Path], None] = _default_download_zip,
) -> UpdateApplyResult:
    """
    Safely update LESI to the latest GitHub commit:
      1. Back up current project files
      2. Download & apply latest code archive
      3. Delete backup on success; roll back completely and raise UpdateFailedError on failure
    """
    check = check_for_updates(repo_root, repo=repo, branch=branch, fetch_json=fetch_json)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = backup_root / f"backup_{timestamp}"

    logger.info("Creating update backup at %s", backup_dir)
    _snapshot_project(repo_root, backup_dir)

    zip_url = f"https://api.github.com/repos/{repo}/zipball/{branch}"
    updated_files = 0

    try:
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp_dir = Path(tmp_str)
            archive_path = tmp_dir / "update.zip"
            download_zip(zip_url, archive_path)

            extract_dir = tmp_dir / "extracted"
            with zipfile.ZipFile(archive_path, "r") as zf:
                zf.extractall(extract_dir)

            top_dirs = [p for p in extract_dir.iterdir() if p.is_dir()]
            if not top_dirs:
                raise RuntimeError("Downloaded update archive was empty or invalid.")
            source_root = top_dirs[0]

            for item in source_root.rglob("*"):
                rel = item.relative_to(source_root)
                if not rel.parts or rel.parts[0] in _IGNORED_TOP_ENTRIES:
                    continue
                target = repo_root / rel
                if item.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(item, target)
                    updated_files += 1

        (repo_root / COMMIT_STAMP_FILE).write_text(check.remote_commit + "\n", encoding="utf-8")

        # Update succeeded -> delete the temporary backup cleanly
        shutil.rmtree(backup_dir, ignore_errors=True)
        logger.info(
            "Update succeeded (%s -> %s, %d files updated). Backup removed.",
            check.short_local,
            check.short_remote,
            updated_files,
        )
        return UpdateApplyResult(
            previous_commit=check.local_commit,
            new_commit=check.remote_commit,
            updated_files=updated_files,
        )

    except Exception as exc:
        logger.exception("Update failed (%s); rolling back from %s", exc, backup_dir)
        try:
            _restore_snapshot(backup_dir, repo_root)
            shutil.rmtree(backup_dir, ignore_errors=True)
            rollback_note = "Your previous version has been restored cleanly."
        except Exception as rb_exc:
            logger.critical("Rollback failed: %s", rb_exc)
            rollback_note = f"Rollback also encountered an issue ({rb_exc}); backup kept at {backup_dir}."

        raise UpdateFailedError(f"Update failed: {exc}\n\n{rollback_note}") from exc
