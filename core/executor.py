# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    executor.py                                    ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 15:59:12 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/27 22:28:50 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import json
import tempfile
import threading
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from core.logger import LESI_HOME, get_logger
from core.models import (
    ExecutedRecord,
    ExecutionPlan,
    OpAction,
    OperationMode,
    RunManifest,
)
from providers.base import StorageProvider

DEFAULT_MANIFEST_DIR = LESI_HOME / "manifests"
logger = get_logger(__name__)


class InsufficientDestinationSpaceError(RuntimeError):
    """Hard error raised when destination lacks space for load + safety buffer."""


def execute_plan(
    plan: ExecutionPlan,
    source_provider: StorageProvider,
    dest_provider: StorageProvider,
    *,
    allow_no_trash_backup: bool = False,
    manifest_dir: Path = DEFAULT_MANIFEST_DIR,
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> tuple[RunManifest, Path]:
    if not plan.space_check.dest_has_space:
        req_gb = plan.space_check.required_dest_bytes / 1e9
        avail_gb = (plan.space_check.available_dest_bytes or 0) / 1e9
        msg = (
            f"Destination needs at least {req_gb:.2f} GB free, "
            f"but only {avail_gb:.2f} GB is available."
        )
        logger.error("Execution blocked — %s", msg)
        raise InsufficientDestinationSpaceError(msg)

    if plan.config.mode == OperationMode.MOVE and not plan.space_check.trash_ok and not allow_no_trash_backup:
        logger.warning("Execution paused — Trash warning not confirmed: %s", plan.space_check.trash_warning)
        raise RuntimeError(
            f"Trash capacity warning not confirmed: {plan.space_check.trash_warning}"
        )

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    logger.info(
        "Starting run %s (%s -> %s, mode=%s, operations=%d)",
        run_id,
        source_provider.kind,
        dest_provider.kind,
        plan.config.mode.value,
        len(plan.operations),
    )
    manifest = RunManifest(
        run_id=run_id,
        timestamp_iso=datetime.now().isoformat(),
        source_kind=source_provider.kind,
        dest_kind=dest_provider.kind,
        source_ref=plan.source_ref,
        dest_ref=plan.dest_ref,
        mode=plan.config.mode.value,
    )

    total = len(plan.operations)
    created_folders_set: list[str] = []

    for idx, op in enumerate(plan.operations, start=1):
        if cancel_event is not None and cancel_event.is_set():
            break
        if progress_cb:
            progress_cb(idx, total, op.dest_rel_path)

        if op.action == OpAction.SKIP_DUPLICATE:
            manifest.records.append(
                ExecutedRecord(
                    source_id=op.source_file.provider_id,
                    dest_id="",
                    dest_rel_path=op.dest_rel_path,
                    action=op.action.value,
                    mode=plan.config.mode.value,
                    trashed_source=False,
                    source_md5=op.source_file.md5_checksum or "",
                    status="skipped",
                )
            )
            continue

        try:
            src_md5 = op.source_file.md5_checksum or source_provider.compute_md5(op.source_file.provider_id)
            _, new_folders = dest_provider.ensure_folder_path(plan.dest_ref, op.dest_rel_folder)
            for fid in new_folders:
                if fid not in created_folders_set:
                    created_folders_set.append(fid)

            preserve_dt = op.resolved_date.dt if op.resolved_date else op.source_file.modified_time
            local_src = source_provider.get_local_path(op.source_file)

            if (
                source_provider.kind == "gdrive"
                and dest_provider.kind == "gdrive"
                and hasattr(dest_provider, "copy_within_drive")
            ):
                # Fast server-side copy inside Google Drive (no download/upload round-trip)
                dest_id, dest_md5 = dest_provider.copy_within_drive(
                    op.source_file.provider_id,
                    plan.dest_ref,
                    op.dest_rel_folder,
                    op.dest_filename,
                    preserve_mtime=preserve_dt,
                )
            elif local_src is not None:
                dest_id, dest_md5 = dest_provider.copy_from_local_file(
                    local_src,
                    plan.dest_ref,
                    op.dest_rel_folder,
                    op.dest_filename,
                    preserve_mtime=preserve_dt,
                )
            else:
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_file = Path(tmp) / op.dest_filename
                    source_provider.download_to_local(op.source_file.provider_id, tmp_file)
                    dest_id, dest_md5 = dest_provider.copy_from_local_file(
                        tmp_file,
                        plan.dest_ref,
                        op.dest_rel_folder,
                        op.dest_filename,
                        preserve_mtime=preserve_dt,
                    )

            if dest_md5 != src_md5:
                dest_provider.delete_file_permanently(dest_id)
                raise IOError(f"MD5 mismatch after transfer for {op.source_file.name}")

            trashed = False
            if plan.config.mode == OperationMode.MOVE:
                trashed = source_provider.trash_file(
                    op.source_file.provider_id,
                    permanent_fallback=allow_no_trash_backup,
                )

            manifest.records.append(
                ExecutedRecord(
                    source_id=op.source_file.provider_id,
                    dest_id=dest_id,
                    dest_rel_path=op.dest_rel_path,
                    action=op.action.value,
                    mode=plan.config.mode.value,
                    trashed_source=trashed,
                    source_md5=src_md5,
                    status="ok",
                )
            )
        except Exception as exc:
            logger.exception("Transfer failed for %s -> %s: %s", op.source_file.name, op.dest_rel_path, exc)
            manifest.records.append(
                ExecutedRecord(
                    source_id=op.source_file.provider_id,
                    dest_id="",
                    dest_rel_path=op.dest_rel_path,
                    action=op.action.value,
                    mode=plan.config.mode.value,
                    trashed_source=False,
                    source_md5="",
                    status="failed",
                    error=str(exc),
                )
            )

    manifest.created_folders = created_folders_set
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = manifest_dir / f"run_{run_id}.json"
    manifest_path.write_text(json.dumps(asdict(manifest), indent=2), encoding="utf-8")
    logger.info("Finished run %s — manifest saved to %s", run_id, manifest_path)
    return manifest, manifest_path


def undo_manifest(
    manifest_path: Path,
    source_provider: StorageProvider,
    dest_provider: StorageProvider,
) -> tuple[int, list[str]]:
    """Reverse a completed run. Returns (reverted_count, list_of_errors)."""
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    reverted = 0
    errors: list[str] = []

    for rec in raw.get("records", []):
        if rec["status"] != "ok":
            continue
        try:
            # If it was a MOVE, restore the file from destination back to source first
            if rec["mode"] == "move":
                if source_provider.kind == "local":
                    src_path = Path(rec["source_id"])
                    src_path.parent.mkdir(parents=True, exist_ok=True)
                    dest_provider.download_to_local(rec["dest_id"], src_path)
                elif source_provider.kind == "gdrive":
                    restored = False
                    if rec.get("trashed_source") and hasattr(source_provider, "restore_from_trash"):
                        restored = source_provider.restore_from_trash(rec["source_id"])
                    if not restored:
                        orig_name = Path(rec["dest_rel_path"]).name
                        if dest_provider.kind == "gdrive" and hasattr(source_provider, "copy_within_drive"):
                            source_provider.copy_within_drive(
                                rec["dest_id"],
                                raw["source_ref"],
                                "",
                                orig_name,
                            )
                        else:
                            with tempfile.TemporaryDirectory() as tmp:
                                tmp_file = Path(tmp) / orig_name
                                dest_provider.download_to_local(rec["dest_id"], tmp_file)
                                source_provider.copy_from_local_file(
                                    tmp_file,
                                    raw["source_ref"],
                                    "",
                                    orig_name,
                                )
            dest_provider.delete_file_permanently(rec["dest_id"])
            reverted += 1
        except Exception as exc:
            logger.exception("Undo failed for %s: %s", rec["dest_rel_path"], exc)
            errors.append(f"{rec['dest_rel_path']}: {exc}")

    # Clean up empty folders deepest-first
    for folder_id in reversed(raw.get("created_folders", [])):
        try:
            dest_provider.remove_empty_folder(folder_id)
        except Exception:
            pass

    logger.info("Undo complete for %s — reverted=%d, errors=%d", manifest_path.name, reverted, len(errors))
    return reverted, errors
