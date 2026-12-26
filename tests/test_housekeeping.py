# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    test_housekeeping.py                           ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 16:56:12 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 16:56:21 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from pathlib import Path

from core.config_store import DEFAULT_CONFIG_PATH
from core.executor import DEFAULT_MANIFEST_DIR
from core.logger import DEFAULT_LOG_PATH, LESI_HOME, get_logger, setup_logging


def test_default_paths_use_lesi_home() -> None:
    assert LESI_HOME == Path.home() / ".lesi"
    assert DEFAULT_CONFIG_PATH == LESI_HOME / "settings.json"
    assert DEFAULT_MANIFEST_DIR == LESI_HOME / "manifests"
    assert DEFAULT_LOG_PATH == LESI_HOME / "logs" / "lesi.log"


def test_rotating_logger_writes_without_duplicate_handlers(tmp_path: Path) -> None:
    log_file = tmp_path / "logs" / "lesi.log"
    root = setup_logging(log_path=log_file)
    handlers_before = len(root.handlers)

    # Calling setup_logging a second time with the same path should not add another handler
    setup_logging(log_path=log_file)
    assert len(root.handlers) == handlers_before

    try:
        child = get_logger("test_housekeeping")
        child.info("LESI housekeeping check")
        for handler in root.handlers:
            handler.flush()

        content = log_file.read_text(encoding="utf-8")
        assert "LESI housekeeping check" in content
    finally:
        # Clean up the temporary test handler so it doesn't linger in memory
        resolved = str(log_file.resolve())
        for handler in list(root.handlers):
            if getattr(handler, "baseFilename", None) == resolved:
                root.removeHandler(handler)
                handler.close()
