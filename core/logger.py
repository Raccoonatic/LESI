# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    logger.py                                      ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 16:52:57 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 16:53:18 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

LESI_HOME = Path.home() / ".lesi"
DEFAULT_LOG_DIR = LESI_HOME / "logs"
DEFAULT_LOG_PATH = DEFAULT_LOG_DIR / "lesi.log"

_MAX_LOG_BYTES = 2 * 1024 * 1024  # 2 MB per log file
_BACKUP_COUNT = 3                 # Keep lesi.log + 3 older backups max
_LOGGER_ROOT_NAME = "lesi"


def setup_logging(
    log_path: Optional[Path] = None,
    level: int = logging.INFO,
) -> logging.Logger:
    """Configure LESI's rotating file logger (safe to call more than once)."""
    target_path = (log_path or DEFAULT_LOG_PATH).expanduser()
    target_path.parent.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger(_LOGGER_ROOT_NAME)
    root_logger.setLevel(level)

    # Avoid adding duplicate handlers if setup_logging() is called again
    resolved_target = str(target_path.resolve())
    for existing in root_logger.handlers:
        if isinstance(existing, RotatingFileHandler) and existing.baseFilename == resolved_target:
            return root_logger

    handler = RotatingFileHandler(
        filename=resolved_target,
        maxBytes=_MAX_LOG_BYTES,
        backupCount=_BACKUP_COUNT,
        encoding="utf-8",
    )
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    root_logger.addHandler(handler)
    return root_logger


def get_logger(module_name: str) -> logging.Logger:
    """Return a child logger under the 'lesi' namespace for a given module."""
    if module_name == _LOGGER_ROOT_NAME or module_name.startswith(f"{_LOGGER_ROOT_NAME}."):
        return logging.getLogger(module_name)
    return logging.getLogger(f"{_LOGGER_ROOT_NAME}.{module_name}")
