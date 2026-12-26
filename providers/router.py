# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    router.py                                      ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 17:01:20 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 17:03:16 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from typing import Literal, Optional

from providers.base import StorageProvider
from providers.gdrive import GoogleDriveProvider, is_gdrive_ref
from providers.local import LocalProvider


def detect_storage_kind(folder_ref: str) -> Literal["local", "gdrive"]:
    """Inspect a user-supplied folder path or URL and classify it as 'local' or 'gdrive'."""
    return "gdrive" if is_gdrive_ref(folder_ref) else "local"


def resolve_provider(
    folder_ref: str,
    *,
    local_provider: Optional[LocalProvider] = None,
    gdrive_provider: Optional[GoogleDriveProvider] = None,
) -> StorageProvider:
    """Return the matching StorageProvider instance for a single folder reference."""
    if detect_storage_kind(folder_ref) == "gdrive":
        return gdrive_provider if gdrive_provider is not None else GoogleDriveProvider()
    return local_provider if local_provider is not None else LocalProvider()


def get_providers_for_pair(
    source_ref: str,
    dest_ref: str,
    *,
    local_provider: Optional[LocalProvider] = None,
    gdrive_provider: Optional[GoogleDriveProvider] = None,
) -> tuple[StorageProvider, StorageProvider]:
    """
    Resolve both Source and Destination providers for the 2x2 Cross-Storage Matrix.
    Reuses a single GoogleDriveProvider instance when both sides are Google Drive links
    so OAuth login and the folder cache are shared.
    """
    shared_local = local_provider
    shared_gdrive = gdrive_provider

    src_kind = detect_storage_kind(source_ref)
    dst_kind = detect_storage_kind(dest_ref)

    if src_kind == "local" or dst_kind == "local":
        shared_local = shared_local if shared_local is not None else LocalProvider()
    if src_kind == "gdrive" or dst_kind == "gdrive":
        shared_gdrive = shared_gdrive if shared_gdrive is not None else GoogleDriveProvider()

    src_provider: StorageProvider = shared_gdrive if src_kind == "gdrive" else shared_local  # type: ignore[assignment]
    dst_provider: StorageProvider = shared_gdrive if dst_kind == "gdrive" else shared_local  # type: ignore[assignment]
    return src_provider, dst_provider
