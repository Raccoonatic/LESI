# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    prepare_build_assets.py                        ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/28 00:08:03 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/28 00:08:17 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC_ASSETS = ROOT / ".assets"
OUT_ASSETS = ROOT / "build_assets"

# High-res masters to downscale for a fast, lightweight LESI.exe
RESIZE_TARGETS = {
    "main.png": (256, 256),
    "bw.png": (256, 256),
}

# Files to copy as-is into the bundled .assets/ directory
COPY_AS_IS = (
    "favicon.ico",
    "favicon.png",
    "L.png",
    "E.png",
    "S.png",
    "I.png",
)


def prepare_build_assets() -> None:
    if OUT_ASSETS.exists():
        shutil.rmtree(OUT_ASSETS)
    OUT_ASSETS.mkdir(parents=True, exist_ok=True)

    for filename, max_size in RESIZE_TARGETS.items():
        src = SRC_ASSETS / filename
        if not src.exists():
            continue
        with Image.open(src) as img:
            rgba = img.convert("RGBA")
            rgba.thumbnail(max_size, Image.Resampling.LANCZOS)
            rgba.save(OUT_ASSETS / filename, format="PNG", optimize=True)
        print(f"Optimized {filename} -> {OUT_ASSETS / filename}")

    for filename in COPY_AS_IS:
        src = SRC_ASSETS / filename
        if src.exists():
            shutil.copy2(src, OUT_ASSETS / filename)
            print(f"Copied {filename} -> {OUT_ASSETS / filename}")


if __name__ == "__main__":
    prepare_build_assets()
