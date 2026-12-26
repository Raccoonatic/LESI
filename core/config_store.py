# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    config_store.py                                ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 15:55:53 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:06:48 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import json
from pathlib import Path

from core.logger import LESI_HOME, get_logger
from core.models import FolderLayer, OperationMode, OrganizerConfig

DEFAULT_CONFIG_PATH = LESI_HOME / "settings.json"
logger = get_logger(__name__)


def save_config(config: OrganizerConfig, path: Path = DEFAULT_CONFIG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "filename_template": config.filename_template,
        "tag": config.tag,
        "folder_layers": [
            {"template": layer.template, "enabled": layer.enabled}
            for layer in config.folder_layers
        ],
        "uncharted_folder": config.uncharted_folder,
        "mode": config.mode.value,
        "extensions": config.extensions,
        "recursive": config.recursive,
        "theme": config.theme,
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    logger.info("Saved LESI configuration to %s", path)


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> OrganizerConfig:
    if not path.exists():
        return OrganizerConfig()
    data = json.loads(path.read_text(encoding="utf-8"))
    layers = [
        FolderLayer(template=item["template"], enabled=bool(item.get("enabled", True)))
        for item in data.get("folder_layers", [])
    ]
    defaults = OrganizerConfig()
    return OrganizerConfig(
        filename_template=data.get("filename_template", defaults.filename_template),
        tag=data.get("tag", defaults.tag),
        folder_layers=layers or defaults.folder_layers,
        uncharted_folder=data.get("uncharted_folder", defaults.uncharted_folder),
        mode=OperationMode(data.get("mode", defaults.mode.value)),
        extensions=data.get("extensions", defaults.extensions),
        recursive=bool(data.get("recursive", defaults.recursive)),
        theme=str(data.get("theme", defaults.theme)),
    )
