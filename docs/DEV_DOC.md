<!-- ********************************************************************** -->
<!--                                                                        -->
<!--                                                 ▒▓              ▓▒     -->
<!-- DEV_DOC.md                                     ▒▒ ▓▓▓        ▓▓▓ ▒▒    -->
<!--                                                ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒    -->
<!-- By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█     -->
<!--                                                 ███████░░░░███████     -->
<!-- Created: 2026/12/26 14:42:21 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░    -->
<!-- Updated: 2026/12/26 14:42:38 by Mapache            ▒ ░██  ██░ ▒        -->
<!--                                                       ██████           -->
<!--                                                                        -->
<!-- ********************************************************************** -->


# LESI — Developer Documentation

This document explains how to set up a development environment for **LESI (Local & External Storage Indexer)** from scratch, build and launch the application, inspect runtime state and error logs, and understand how LESI stores and persists data.

---

## 1. Environment Setup from Scratch

LESI is developed on **Linux** and packaged for **Windows** via automated builds.

### 1.1 System Prerequisites (Linux)

Ensure the following system packages are installed before creating the Python environment:

- **Python `3.12+`** (with `venv` and `pip`)
- **Git**
- **Tkinter system libraries** (required by `CustomTkinter` in Step 3 for the desktop GUI)
- **System locales** configured if you want localized month/weekday tokens (`MMM`, `MM`, `DDD`, `DD`) to reflect your OS language

On Debian / Ubuntu:

```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3-pip python3-tk git
```

Verify your Python version:

```bash
python3 --version
# Expected: Python 3.12.x or newer
```

### 1.2 Clone & Virtual Environment Setup

```bash
git clone <repository-url>
cd lesi

# Create and activate an isolated virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Upgrade pip and install project dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 1.3 Dependencies by Development Phase

| Phase | Packages (`requirements.txt`) | Purpose |
| :--- | :--- | :--- |
| **Step 1 (Active)** | `Pillow>=10.4.0`, `pillow-heif>=0.18.0`, `send2trash>=1.8.3`, `pytest>=8.0.0` | EXIF/HEIC decoding, OS-native Trash, automated test suite |
| **Step 2 (Drive API)** | `google-api-python-client`, `google-auth-httplib2`, `google-auth-oauthlib` | Google Drive API v3, OAuth 2.0 desktop login, resumable transfers |
| **Step 3 (Desktop GUI)** | `customtkinter` | Cross-platform desktop interface |
| **Step 4 (Packaging)** | `pyinstaller` *(dev/CI dependency)* | Standalone Windows `.exe` bundling |

### 1.4 Configuration & Credential Files

1. **User Settings (`~/.lesi/settings.json`):**
   Auto-generated on first save by `core/config_store.py`. No manual setup is required; if missing, LESI boots with the locked-in defaults (`DMYYHm_TAG`, layers `YY / MMM-YY / TYPE`, mode `copy`).
2. **Google Drive OAuth Credentials (`~/.lesi/credentials.json` — Step 2+):**
   Required only when developing or testing `providers/gdrive.py`:
   - Open Google Cloud Console → create/select a project → enable **Google Drive API**.
   - Configure the OAuth consent screen (External, add your test Google account as a test user).
   - Create an **OAuth 2.0 Client ID** of type **Desktop app**.
   - Download the JSON file and save it as `~/.lesi/credentials.json` (never commit this file to Git).
3. **Git Safety (`.gitignore`):**
   Confirm `.venv/`, `__pycache__/`, `.pytest_cache/`, `dist/`, `build/`, `*.spec` artifacts (unless tracked intentionally), `credentials.json`, and `token.json` are excluded from version control.

---

## 2. Architecture & Locked-In Contracts

```text
lesi/
├── .assets/                # banner.jpeg, main.png, bw.png, etc...
├── docs/
│   ├── DEV_DOC.md          # Developer guide (this file)
│   ├── USER_DOC.md         # End-user & administrator guide
│   └── VIBE.md             # Visual identity & UI design notes
├── core/
│   ├── models.py           # Typed dataclasses & enums
│   ├── template_engine.py  # Strict 12-token parser, validator & Oct 11 1991 preview
│   ├── config_store.py     # Load/save ~/.lesi/settings.json
│   ├── date_resolver.py    # EXIF, MP4 mvhd atom, filename regex, mtime/ctime resolver
│   ├── planner.py          # Two-pass collision naming + space & Trash pre-flight checks
│   └── executor.py         # Copy -> MD5 verify -> Source Trash + Undo manifest runner
├── providers/
│   ├── base.py             # StorageProvider ABC (100% compatibility contract)
│   ├── local.py            # LocalProvider (implemented)
│   └── gdrive.py           # GoogleDriveProvider (Step 2)
├── ui/                     # CustomTkinter desktop app (Step 3)
├── tests/
│   └── test_step1.py       # Unit & end-to-end tests
├── main.py                 # Desktop GUI entry point (Step 3)
└── requirements.txt
```

### 2.1 `StorageProvider` Contract (`providers/base.py`)

Both `LocalProvider` and `GoogleDriveProvider` must remain strictly compatible with these methods so `core/planner.py` and `core/executor.py` stay storage-agnostic:

- `verify_access(folder_ref: str, *, require_write: bool) -> tuple[bool, str]`
- `list_files(folder_ref: str, extensions: list[str], *, recursive: bool = False) -> list[MediaFile]`
- `get_local_path(media_file: MediaFile) -> Optional[Path]`
- `get_available_space(folder_ref: str) -> Optional[int]`
- `check_trash_capacity(source_ref: str, load_bytes: int) -> tuple[bool, Optional[str]]`
- `get_existing_file_md5(dest_root: str, rel_folder: str, filename: str) -> Optional[str]`
- `compute_md5(file_id: str) -> str`
- `ensure_folder_path(dest_root: str, rel_folder: str) -> tuple[str, list[str]]`
- `copy_from_local_file(local_src: Path, dest_root: str, rel_folder: str, dest_filename: str, preserve_mtime: Optional[datetime] = None) -> tuple[str, str]`
- `download_to_local(file_id: str, target_local_path: Path) -> str`
- `trash_file(file_id: str, *, permanent_fallback: bool = False) -> bool`
- `delete_file_permanently(file_id: str) -> None`
- `remove_empty_folder(folder_id: str) -> None`

### 2.2 Non-Negotiable Core Invariants

- **Template Tokens (Longest-Match-First):** `TYPE`, `TAG`, `MMM`, `DDD`, `YY`, `MM`, `DD`, `Y`, `M`, `D`, `H`, `m` + cross-OS printable special characters only. Reject stray letters, digits, Windows-forbidden characters (`\ / : * ? " < > |`), and trailing spaces/dots on folder layers.
- **Preview Anchor Date:** Fixed at `1991-10-11 08:00` (`PREVIEW_DATETIME` in `core/template_engine.py`).
- **Date Sanity Window:** `1990-01-01` through `now + 1 day`; earliest calendar day wins, timestamped beats date-only on ties (`embedded > filename > mtime > ctime`). Corrupt/dateless files route to `<Destination>/uncharted/`.
- **Capacity Guardrails:** Hard block if destination free space `< load + max(2%, 100 MB)`. Soft `Y/N` warning if source Trash cannot hold the move load.
- **Move Pipeline:** Always `Copy → MD5 Verify → Source Trash` (never direct destructive overwrite).

---

## 3. Building & Launching the Project

### 3.1 Launching Locally on Linux

Always activate the virtual environment first:

```bash
source .venv/bin/activate
```

- **Current Stage (Step 1 — Core Engine Verification):**
  Run the automated suite or invoke the planner/executor directly via Python:

```bash
pytest -v
```

- **GUI Launch (Step 3+):**

```bash
python main.py
```

### 3.2 Building the Standalone Windows `.exe` (Step 4)

Because PyInstaller builds binaries for the host OS it runs on, Windows `.exe` releases are compiled automatically via **GitHub Actions** on a `windows-latest` runner—no local Windows PC is required.

- **Automated CI Build (`.github/workflows/build-windows.yml`):**
  Triggered on push/tag (or manual `workflow_dispatch`). The workflow checks out the repo, installs Python 3.12 + `requirements.txt` + `pyinstaller`, runs `pytest`, builds `LESI.exe` using `lesi.spec`, and uploads the executable as a downloadable GitHub Artifact / Release asset.
- **Local Test Build (Linux binary sanity check):**
  You can test the PyInstaller bundling spec on Linux to verify hidden imports (e.g., `pillow_heif`, `customtkinter`, `.assets/`):

```bash
pyinstaller --noconfirm --clean lesi.spec
./dist/LESI/LESI
```

---

## 4. Managing State, Tests & Error Logs

### 4.1 Running & Filtering Tests

```bash
# Run full test suite with verbose output
pytest -v

# Run a single test file or specific test by keyword
pytest -v tests/test_step1.py -k "template_validation"

# Stop immediately on the first failure and show full tracebacks
pytest -x --tb=long
```

### 4.2 Inspecting Current Configuration & State

View the active saved configuration:

```bash
python3 -m json.tool ~/.lesi/settings.json
```

Reset configuration back to clean defaults by removing the file (LESI recreates defaults in memory on next launch):

```bash
rm -f ~/.lesi/settings.json
```

List all recorded runs (newest last):

```bash
ls -lt ~/.lesi/manifests/
```

### 4.3 Checking Error Logs & Failed Transfer Records

LESI tracks errors at two levels:

1. **Per-File Execution Status (Run Manifests):**
   Every completed run writes a structured JSON manifest to `~/.lesi/manifests/run_<YYYYMMDD_HHMMSS>.json`. Each file entry includes `status` (`"ok"`, `"skipped"`, or `"failed"`) and an `error` string if anything went wrong (e.g., MD5 mismatch, permission error, or network drop).

   Quick command to inspect summary counts and print any failed operations from the latest run:

```bash
python3 -c '
import glob, json, os
files = sorted(glob.glob(os.path.expanduser("~/.lesi/manifests/run_*.json")))
if not files:
    print("No manifests found.")
    raise SystemExit(0)
latest = files[-1]
data = json.load(open(latest, encoding="utf-8"))
records = data.get("records", [])
failed = [r for r in records if r.get("status") == "failed"]
print(f"Manifest: {latest}")
print(f"Mode: {data.get(\"mode\")} | Total: {len(records)} | Failed: {len(failed)}")
for r in failed:
    print(f"  [FAILED] {r.get(\"source_id\")} -> {r.get(\"dest_rel_path\")}: {r.get(\"error\")}")
'
```

2. **Application Runtime Logs (`~/.lesi/logs/lesi.log` — Step 2/3+):**
   API retries, OAuth refresh events, and uncaught UI exceptions are written to a rotating log file under `~/.lesi/logs/lesi.log`. Tail it live during development:

```bash
tail -f ~/.lesi/logs/lesi.log
```

### 4.4 Manual Undo via CLI (Recovery Utility)

If you need to revert a Local → Local run outside the GUI, invoke `undo_manifest()` directly against any saved manifest:

```bash
python3 -c '
from pathlib import Path
from core.executor import undo_manifest
from providers.local import LocalProvider

provider = LocalProvider()
manifest = Path("~/.lesi/manifests/run_YYYYMMDD_HHMMSS.json").expanduser()
reverted, errors = undo_manifest(manifest, provider, provider)
print(f"Reverted: {reverted}, Errors: {errors}")
'
```

---

## 5. Data Storage & Persistence

LESI stores **zero** persistent runtime state inside the repository folder. All user-specific state lives in the OS user home directory under `~/.lesi/` (on Windows: `C:\Users\<Username>\.lesi\`).

> **Migration Note (Step 1 → Standardized Naming):** Early Step 1 scaffolding referenced `~/.photo_organizer/` in `DEFAULT_CONFIG_PATH` (`core/config_store.py`) and `DEFAULT_MANIFEST_DIR` (`core/executor.py`). Update both constants to `~/.lesi/` so runtime storage matches the finalized LESI project identity.

### 5.1 Persistent Files Map

| Path (`~/.lesi/...`) | Format | Created / Updated By | Persistence & Safety Notes |
| :--- | :--- | :--- | :--- |
| `settings.json` | JSON | `core/config_store.py` | Persists filename template, `TAG`, folder layers (templates + toggles), `uncharted` folder name, `copy`/`move` mode, file extensions, and recursion flag. Safe to delete to restore defaults. |
| `manifests/run_<id>.json` | JSON | `core/executor.py` | Immutable audit & Undo log per run containing `source_kind`, `dest_kind`, `source_ref`, `dest_ref`, per-file `ExecutedRecord` items (`source_md5`, `dest_id`, `trashed_source`, `status`, `error`), and `created_folders`. Required for One-Click Undo—do not delete if you may still revert a run. |
| `credentials.json` *(Step 2+)* | JSON | Developer / Admin | Google Cloud OAuth Desktop client configuration. Keep out of Git. |
| `token.json` *(Step 2+)* | JSON | `providers/gdrive.py` | Stores the user's Google OAuth access & refresh tokens after browser sign-in. Deleting it cleanly signs the user out and triggers a fresh login prompt. |
| `logs/lesi.log` *(Step 2/3+)* | Plain text | App logger | Rotating diagnostic log for Drive API calls, permission errors, and UI tracebacks. Safe to clear at any time. |

### 5.2 Ephemeral & OS-Managed Storage

- **Cross-Storage Staging (`Local ↔ Drive`):** Temporary downloads during transfers use Python's `tempfile.TemporaryDirectory()`, which is automatically cleaned up after each file completes—nothing lingers permanently on disk.
- **Source Trash:**
  - **Linux:** `~/.local/share/Trash/` (via `send2trash`, Freedesktop Trash spec).
  - **Windows:** Native Recycle Bin per volume (capacity checked against `HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume`).
  - **Google Drive:** Cloud Trash (`trashed=True`), subject to Drive storage quota and Google's 30-day automatic purge policy.
