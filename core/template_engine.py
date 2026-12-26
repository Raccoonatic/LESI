# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    template_engine.py                             ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 15:55:29 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:06:51 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import locale
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from core.models import FolderLayer, MediaType

# Longest-match-first order is critical so MMM matches before MM/M, YY before Y, etc.
TOKENS: tuple[str, ...] = (
    "TYPE",
    "TAG",
    "MMM",
    "DDD",
    "YY",
    "MM",
    "DD",
    "Y",
    "M",
    "D",
    "H",
    "m",
)

WINDOWS_FORBIDDEN_CHARS: frozenset[str] = frozenset(r'<>:"/\|?*')
WINDOWS_RESERVED_NAMES: frozenset[str] = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)

# Fixed preview date: Friday, October 11, 1991 at 10:45
PREVIEW_DATETIME = datetime(1991, 10, 11, 10, 45)

_LOCALE_INITIALIZED = False


def init_system_locale() -> None:
    global _LOCALE_INITIALIZED
    if not _LOCALE_INITIALIZED:
        try:
            locale.setlocale(locale.LC_TIME, "")
        except locale.Error:
            pass  # Fall back gracefully to C/English locale
        _LOCALE_INITIALIZED = True


@dataclass(frozen=True)
class TemplatePart:
    kind: str  # "token" or "sep"
    value: str


@dataclass(frozen=True)
class ValidationResult:
    is_valid: bool
    parts: tuple[TemplatePart, ...] = ()
    error: Optional[str] = None
    invalid_chars: tuple[str, ...] = ()


def is_allowed_separator(ch: str) -> bool:
    """Allow any printable non-alphanumeric character legal on Windows, macOS, Linux, and Drive."""
    if len(ch) != 1:
        return False
    code = ord(ch)
    if code < 32 or code == 127:
        return False
    if ch in WINDOWS_FORBIDDEN_CHARS:
        return False
    # Disallow letters and digits (including Unicode letters/numbers)
    if ch.isalnum():
        return False
    return True


def sanitize_tag(raw_tag: str, media_type: MediaType) -> str:
    """Sanitize freeform user TAG for cross-OS safety; fall back to IMG/VID if empty."""
    cleaned = "".join(
        ch for ch in raw_tag if ord(ch) >= 32 and ord(ch) != 127 and ch not in WINDOWS_FORBIDDEN_CHARS
    )
    cleaned = cleaned.strip(" .")
    if not cleaned or cleaned.upper() in WINDOWS_RESERVED_NAMES:
        return media_type.value
    return cleaned


def validate_template(template: str, *, is_folder: bool = False) -> ValidationResult:
    """Parse and strictly validate a filename or folder-layer template."""
    if not template:
        return ValidationResult(False, error="Template cannot be empty.")

    parts: list[TemplatePart] = []
    invalid: list[str] = []
    i = 0
    n = len(template)

    while i < n:
        matched_token: Optional[str] = None
        for tok in TOKENS:
            if template.startswith(tok, i):
                matched_token = tok
                break

        if matched_token is not None:
            parts.append(TemplatePart("token", matched_token))
            i += len(matched_token)
        else:
            ch = template[i]
            if is_allowed_separator(ch):
                parts.append(TemplatePart("sep", ch))
            else:
                invalid.append(ch)
            i += 1

    if invalid:
        unique_bad = tuple(dict.fromkeys(invalid))
        display = ", ".join(repr(c) for c in unique_bad)
        return ValidationResult(
            False,
            error=(
                f"Invalid character(s): {display}. Only template tokens "
                f"({', '.join(TOKENS)}) and cross-OS special characters are allowed "
                f"(no stray letters, digits, or \\ / : * ? \" < > |)."
            ),
            invalid_chars=unique_bad,
        )

    if not any(p.kind == "token" for p in parts):
        return ValidationResult(False, error="Template must include at least one token.")

    if is_folder and template[-1] in (" ", "."):
        return ValidationResult(
            False, error="Folder templates cannot end with a space or period (Windows restriction)."
        )

    return ValidationResult(True, parts=tuple(parts))


def _clean_locale_word(word: str) -> str:
    """Strip trailing periods added by some locales (e.g. 'out.' -> 'out') and sanitize."""
    cleaned = word.rstrip(".")
    cleaned = "".join(ch for ch in cleaned if ch not in WINDOWS_FORBIDDEN_CHARS and ord(ch) >= 32)
    return cleaned


def render_template(
    template: str,
    dt: datetime,
    media_type: MediaType,
    tag: str = "",
    *,
    has_time: bool = True,
    is_folder: bool = False,
) -> str:
    """Render a validated template into a Windows/Linux/Drive-safe name segment."""
    init_system_locale()
    result = validate_template(template, is_folder=is_folder)
    if not result.is_valid:
        raise ValueError(result.error)

    effective_tag = sanitize_tag(tag, media_type)
    hour_val = f"{dt.hour:02d}" if has_time else "00"
    min_val = f"{dt.minute:02d}" if has_time else "00"

    token_values = {
        "YY": f"{dt.year:04d}",
        "Y": f"{dt.year % 100:02d}",
        "MMM": _clean_locale_word(dt.strftime("%B")),
        "MM": _clean_locale_word(dt.strftime("%b")),
        "M": f"{dt.month:02d}",
        "D": f"{dt.day:02d}",
        "DDD": _clean_locale_word(dt.strftime("%A")),
        "DD": _clean_locale_word(dt.strftime("%a")),
        "H": hour_val,
        "m": min_val,
        "TAG": effective_tag,
        "TYPE": media_type.value,
    }

    rendered = "".join(
        token_values[p.value] if p.kind == "token" else p.value for p in result.parts
    )
    rendered = rendered.strip(" .") if is_folder else rendered.rstrip(" ")

    # Guard against Windows reserved names (CON, NUL, etc.) or empty segments
    if not rendered or rendered in (".", "..") or rendered.upper() in WINDOWS_RESERVED_NAMES:
        raise ValueError(f"Rendered name '{rendered}' is reserved or invalid on Windows.")

    return rendered


def render_folder_path(
    layers: list[FolderLayer],
    dt: datetime,
    media_type: MediaType,
    tag: str = "",
    *,
    has_time: bool = True,
) -> str:
    """Render all enabled folder layers into a POSIX-style relative path."""
    segments: list[str] = []
    for layer in layers:
        if not layer.enabled:
            continue
        seg = render_template(
            layer.template, dt, media_type, tag, has_time=has_time, is_folder=True
        )
        segments.append(seg)
    return "/".join(segments)


def render_preview(
    filename_template: str,
    layers: list[FolderLayer],
    tag: str = "",
    media_type: MediaType = MediaType.IMG,
    extension: str = ".jpeg",
) -> tuple[str, str]:
    """Return (folder_path, filename) preview using October 11, 1991 08:00."""
    folder = render_folder_path(layers, PREVIEW_DATETIME, media_type, tag, has_time=True)
    slug = render_template(filename_template, PREVIEW_DATETIME, media_type, tag, has_time=True)
    filename = f"{slug}{extension}"
    return folder, filename


def sanitize_filename(name: str) -> str:
    """Fallback sanitizer for untouched filenames routed to 'uncharted'."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', "_", name).strip(" .")
    return cleaned or "unnamed_file"
