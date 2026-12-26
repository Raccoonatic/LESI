# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    drive_keys.py                                  ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 20:52:22 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 20:52:40 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Optional

from core.logger import get_logger
from providers.gdrive import (
    DEFAULT_CREDENTIALS_PATH,
    DEFAULT_TOKEN_PATH,
    DRIVE_SCOPES,
    GoogleDriveProvider,
)

logger = get_logger(__name__)

AmuletState = Literal["off", "error", "ok"]


@dataclass(frozen=True)
class AmuletStatus:
    state: AmuletState
    title: str
    detail: str


def load_drive_key_fields(credentials_path: Path = DEFAULT_CREDENTIALS_PATH) -> tuple[str, str]:
    """Read (client_id, client_secret) from ~/.lesi/credentials.json if present."""
    path = credentials_path.expanduser()
    if not path.exists():
        return "", ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        section = data.get("installed") or data.get("web") or {}
        return str(section.get("client_id") or ""), str(section.get("client_secret") or "")
    except Exception:
        return "", ""


def save_drive_key_fields(
    client_id: str,
    client_secret: str,
    *,
    credentials_path: Path = DEFAULT_CREDENTIALS_PATH,
    token_path: Path = DEFAULT_TOKEN_PATH,
) -> Path:
    """Write a standard Google Desktop OAuth credentials.json file from Client ID + Secret."""
    cid = client_id.strip()
    csec = client_secret.strip()
    if not cid or not csec:
        raise ValueError("Both Client ID and Client Secret are required.")

    path = credentials_path.expanduser()
    prev_id, _ = load_drive_key_fields(path)

    existing_section: dict[str, Any] = {}
    if path.exists():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            existing_section = dict(raw.get("installed") or raw.get("web") or {})
        except Exception:
            existing_section = {}

    payload = {
        "installed": {
            "client_id": cid,
            "project_id": existing_section.get("project_id", "lesi-desktop"),
            "auth_uri": existing_section.get("auth_uri", "https://accounts.google.com/o/oauth2/auth"),
            "token_uri": existing_section.get("token_uri", "https://oauth2.googleapis.com/token"),
            "auth_provider_x509_cert_url": existing_section.get(
                "auth_provider_x509_cert_url", "https://www.googleapis.com/oauth2/v1/certs"
            ),
            "client_secret": csec,
            "redirect_uris": existing_section.get("redirect_uris", ["http://localhost"]),
        }
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # If the Client ID changed, clear stale session token so the next test signs in cleanly
    tok = token_path.expanduser()
    if prev_id and prev_id != cid and tok.exists():
        tok.unlink(missing_ok=True)

    logger.info("Saved Google Drive OAuth keys to %s", path)
    return path


def import_credentials_json(
    source_file: Path,
    *,
    credentials_path: Path = DEFAULT_CREDENTIALS_PATH,
    token_path: Path = DEFAULT_TOKEN_PATH,
) -> tuple[str, str]:
    """Validate and copy a Google Cloud Desktop credentials.json into ~/.lesi/credentials.json."""
    raw = json.loads(source_file.read_text(encoding="utf-8"))
    section = raw.get("installed") or raw.get("web")
    if not isinstance(section, dict) or not section.get("client_id") or not section.get("client_secret"):
        raise ValueError("This JSON file is missing 'client_id' or 'client_secret'. Make sure you downloaded a Desktop OAuth Client JSON from Google Cloud.")

    dest = credentials_path.expanduser()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(raw, indent=2), encoding="utf-8")

    tok = token_path.expanduser()
    if tok.exists():
        tok.unlink(missing_ok=True)

    logger.info("Imported Google Drive credentials.json into %s", dest)
    return str(section["client_id"]), str(section["client_secret"])


def clear_drive_keys(
    *,
    credentials_path: Path = DEFAULT_CREDENTIALS_PATH,
    token_path: Path = DEFAULT_TOKEN_PATH,
) -> None:
    """Remove stored Drive credentials and active OAuth session token."""
    credentials_path.expanduser().unlink(missing_ok=True)
    token_path.expanduser().unlink(missing_ok=True)
    logger.info("Cleared stored Google Drive credentials and session token.")


def inspect_amulet_state(
    *,
    credentials_path: Path = DEFAULT_CREDENTIALS_PATH,
    token_path: Path = DEFAULT_TOKEN_PATH,
) -> AmuletStatus:
    """
    Inspect local Drive credentials & session token without hitting the network:
      - 'off'   -> no credentials stored yet (pale amulet)
      - 'error' -> corrupt credentials, expired/broken token, or needs sign-in (fiery orange-red)
      - 'ok'    -> valid credentials & active/refreshable token (minty green-blue)
    """
    cred_p = credentials_path.expanduser()
    tok_p = token_path.expanduser()

    if not cred_p.exists() and not tok_p.exists():
        return AmuletStatus(
            state="off",
            title="Dormant — No Keys Stored",
            detail="Add your Google Drive Client ID & Secret (or import credentials.json) to awaken the Drive Amulet.",
        )

    if not cred_p.exists():
        return AmuletStatus(
            state="error",
            title="Missing credentials.json",
            detail="A session token exists, but credentials.json is missing. Re-enter or import your keys.",
        )

    cid, csec = load_drive_key_fields(cred_p)
    if not cid or not csec:
        return AmuletStatus(
            state="error",
            title="Invalid Credentials File",
            detail="credentials.json is unreadable or missing client_id / client_secret.",
        )

    if not tok_p.exists():
        return AmuletStatus(
            state="error",
            title="Keys Saved — Sign-In Required",
            detail="Click 'Awaken / Test Drive' to sign in with Google in your browser.",
        )

    try:
        from google.oauth2.credentials import Credentials

        creds = Credentials.from_authorized_user_file(str(tok_p), DRIVE_SCOPES)
        if creds.valid or (creds.expired and bool(creds.refresh_token)):
            return AmuletStatus(
                state="ok",
                title="Attuned — Google Drive Ready",
                detail="Your Google Drive keys and active sign-in session are ready.",
            )
        return AmuletStatus(
            state="error",
            title="Session Expired",
            detail="Your Google Drive session expired. Click 'Awaken / Test Drive' to sign in again.",
        )
    except Exception as exc:
        return AmuletStatus(
            state="error",
            title="Corrupt Session Token",
            detail=f"Could not read token.json ({exc}). Click 'Awaken / Test Drive' to refresh.",
        )


def test_drive_connection(provider: Optional[GoogleDriveProvider] = None) -> AmuletStatus:
    """
    Perform a live Google Drive API authentication + user lookup.
    Opens browser OAuth sign-in if credentials.json is valid and token.json is missing/expired.
    """
    drv = provider if provider is not None else GoogleDriveProvider()
    drv._service = None  # Force fresh credential load / refresh
    try:
        service = drv._get_service()
        about = service.about().get(fields="user(displayName, emailAddress)").execute()
        user = about.get("user") or {}
        who = user.get("emailAddress") or user.get("displayName") or "Google Account"
        return AmuletStatus(
            state="ok",
            title="Attuned — Connected!",
            detail=f"Connected to Google Drive as {who}.",
        )
    except Exception as exc:
        logger.error("Drive Amulet connection test failed: %s", exc)
        return AmuletStatus(
            state="error",
            title="Connection Failed",
            detail=str(exc),
        )
