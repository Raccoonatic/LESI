# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    planner.py                                     ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 15:58:39 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 16:00:41 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path

from core.date_resolver import resolve_best_date
from core.models import (
    DateCandidate,
    ExecutionPlan,
    MediaFile,
    OpAction,
    OperationMode,
    OrganizerConfig,
    PlannedOperation,
    SpaceCheckResult,
)
from core.template_engine import (
    render_folder_path,
    render_template,
    sanitize_filename,
    validate_template,
)
from providers.base import StorageProvider

MIN_BUFFER_BYTES = 100 * 1024 * 1024  # 100 MB minimum safety margin
BUFFER_RATIO = 0.02                   # 2% safety margin (5 GB -> 5.1 GB required)


def _validate_config_templates(config: OrganizerConfig) -> None:
    fn_check = validate_template(config.filename_template, is_folder=False)
    if not fn_check.is_valid:
        raise ValueError(f"Filename template invalid: {fn_check.error}")
    for idx, layer in enumerate(config.folder_layers, start=1):
        if layer.enabled:
            chk = validate_template(layer.template, is_folder=True)
            if not chk.is_valid:
                raise ValueError(f"Folder layer #{idx} invalid: {chk.error}")


def build_execution_plan(
    source_provider: StorageProvider,
    dest_provider: StorageProvider,
    source_ref: str,
    dest_ref: str,
    config: OrganizerConfig,
) -> ExecutionPlan:
    _validate_config_templates(config)

    files = source_provider.list_files(source_ref, config.extensions, recursive=config.recursive)

    # Pass 1: Resolve dates and group files by (rel_folder, base_slug, ext) case-insensitively
    grouped: dict[tuple[str, str, str], list[tuple[MediaFile, DateCandidate, str, str]]] = defaultdict(list)
    uncharted_files: list[MediaFile] = []

    for mf in files:
        local_p = source_provider.get_local_path(mf)
        resolved = resolve_best_date(mf, local_path=local_p)
        if resolved is None:
            uncharted_files.append(mf)
            continue
        try:
            rel_folder = render_folder_path(
                config.folder_layers,
                resolved.dt,
                mf.media_type,
                config.tag,
                has_time=resolved.has_time,
            )
            base_slug = render_template(
                config.filename_template,
                resolved.dt,
                mf.media_type,
                config.tag,
                has_time=resolved.has_time,
            )
        except Exception:
            uncharted_files.append(mf)
            continue

        key = (rel_folder.lower(), base_slug.lower(), mf.extension.lower())
        grouped[key].append((mf, resolved, rel_folder, base_slug))

    # Pass 2: Assign final filenames with dynamic counter (only when 2+ collide or dest already occupied)
    operations: list[PlannedOperation] = []
    reserved_paths: set[str] = set()
    collision_groups = 0
    skipped_duplicates = 0

    for items in grouped.values():
        # Deterministic ordering within a collision group
        items.sort(key=lambda item: (item[1].dt, item[0].name.lower()))
        is_group_collision = len(items) > 1
        if is_group_collision:
            collision_groups += 1

        counter = 1
        for mf, resolved, rel_folder, base_slug in items:
            if not is_group_collision:
                candidate_name = f"{base_slug}{mf.extension}"
                existing_md5 = dest_provider.get_existing_file_md5(dest_ref, rel_folder, candidate_name)
                if existing_md5 is not None:
                    src_md5 = mf.md5_checksum or source_provider.compute_md5(mf.provider_id)
                    mf.md5_checksum = src_md5
                    if existing_md5 == src_md5:
                        skipped_duplicates += 1
                        operations.append(
                            PlannedOperation(
                                source_file=mf,
                                action=OpAction.SKIP_DUPLICATE,
                                dest_rel_folder=rel_folder,
                                dest_filename=candidate_name,
                                resolved_date=resolved,
                                reason="Identical file already exists at destination",
                            )
                        )
                        continue
                    # Different file already occupies the base name -> start numbering from 1
                    is_group_collision = True

            if is_group_collision:
                skipped = False
                while True:
                    candidate_name = f"{base_slug}{counter}{mf.extension}"
                    rel_key = f"{rel_folder}/{candidate_name}".lower()
                    counter += 1
                    if rel_key in reserved_paths:
                        continue
                    existing_md5 = dest_provider.get_existing_file_md5(dest_ref, rel_folder, candidate_name)
                    if existing_md5 is not None:
                        src_md5 = mf.md5_checksum or source_provider.compute_md5(mf.provider_id)
                        mf.md5_checksum = src_md5
                        if existing_md5 == src_md5:
                            skipped_duplicates += 1
                            operations.append(
                                PlannedOperation(
                                    source_file=mf,
                                    action=OpAction.SKIP_DUPLICATE,
                                    dest_rel_folder=rel_folder,
                                    dest_filename=candidate_name,
                                    resolved_date=resolved,
                                    reason="Identical file already exists at destination",
                                )
                            )
                            skipped = True
                            break
                        continue
                    break
                if skipped:
                    continue

            reserved_paths.add(f"{rel_folder}/{candidate_name}".lower())
            operations.append(
                PlannedOperation(
                    source_file=mf,
                    action=OpAction.TRANSFER,
                    dest_rel_folder=rel_folder,
                    dest_filename=candidate_name,
                    resolved_date=resolved,
                )
            )

    # Uncharted files: preserve original (sanitized) filename safely inside uncharted/
    uncharted_folder = sanitize_filename(config.uncharted_folder) or "uncharted"
    for mf in uncharted_files:
        safe_orig = sanitize_filename(mf.name)
        stem = Path(safe_orig).stem
        ext = Path(safe_orig).suffix or mf.extension
        candidate_name = f"{stem}{ext}"
        idx = 1
        while (
            f"{uncharted_folder}/{candidate_name}".lower() in reserved_paths
            or dest_provider.get_existing_file_md5(dest_ref, uncharted_folder, candidate_name) is not None
        ):
            candidate_name = f"{stem}_{idx}{ext}"
            idx += 1
        reserved_paths.add(f"{uncharted_folder}/{candidate_name}".lower())
        operations.append(
            PlannedOperation(
                source_file=mf,
                action=OpAction.UNCHARTED,
                dest_rel_folder=uncharted_folder,
                dest_filename=candidate_name,
                reason="Corrupt file or no valid date metadata found",
            )
        )

    # Pre-flight capacity checks
    total_load = sum(
        op.source_file.size_bytes for op in operations if op.action != OpAction.SKIP_DUPLICATE
    )
    buffer_bytes = max(int(total_load * BUFFER_RATIO), MIN_BUFFER_BYTES) if total_load > 0 else 0
    required_dest = total_load + buffer_bytes
    avail_dest = dest_provider.get_available_space(dest_ref)
    dest_has_space = True if avail_dest is None else (avail_dest >= required_dest)

    trash_ok = True
    trash_warning = None
    if config.mode == OperationMode.MOVE and total_load > 0:
        trash_ok, trash_warning = source_provider.check_trash_capacity(source_ref, total_load)

    space_check = SpaceCheckResult(
        total_load_bytes=total_load,
        required_dest_bytes=required_dest,
        available_dest_bytes=avail_dest,
        dest_has_space=dest_has_space,
        trash_ok=trash_ok,
        trash_warning=trash_warning,
    )

    return ExecutionPlan(
        source_ref=source_ref,
        dest_ref=dest_ref,
        config=config,
        operations=operations,
        space_check=space_check,
        collision_groups=collision_groups,
        uncharted_count=len(uncharted_files),
        skipped_duplicates=skipped_duplicates,
    )
