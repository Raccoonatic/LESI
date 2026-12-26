#!/bin/bash
# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    run_tests.sh                                   ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 15:54:22 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 16:48:37 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

set -euo pipefail

# Always run from the repo root, no matter where you call the script from
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

VENV_DIR=".venv"

# 1. Create the virtual environment if it does not exist yet
if [ ! -d "$VENV_DIR" ]; then
    echo "[LESI] No virtual environment found. Creating $VENV_DIR..."
    python3 -m venv "$VENV_DIR"
    # shellcheck disable=SC1091
    source "$VENV_DIR/bin/activate"
    echo "[LESI] Upgrading pip and installing requirements.txt..."
    pip install --upgrade pip
    pip install -r requirements.txt
else
    # shellcheck disable=SC1091
    source "$VENV_DIR/bin/activate"
fi

# 2. Safety check: make sure pytest is installed inside .venv
if ! command -v pytest >/dev/null 2>&1; then
    echo "[LESI] pytest not found in $VENV_DIR. Installing requirements.txt..."
    pip install -r requirements.txt
fi

# 3. Run the test suite (forwards any extra flags you pass, e.g. -k "template")
echo "[LESI] Using $(python --version) from $VENV_DIR"
echo "[LESI] Running test suite..."
python -m pytest -v "$@"
