<!-- ********************************************************************** -->
<!--                                                                        -->
<!--                                                 ▒▓              ▓▒     -->
<!-- README.md                                      ▒▒ ▓▓▓        ▓▓▓ ▒▒    -->
<!--                                                ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒    -->
<!-- By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█     -->
<!--                                                 ███████░░░░███████     -->
<!-- Created: 2026/12/26 14:00:31 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░    -->
<!-- Updated: 2026/12/26 14:01:18 by Mapache            ▒ ░██  ██░ ▒        -->
<!--                                                       ██████           -->
<!--                                                                        -->
<!-- ********************************************************************** -->

<p align="center"><i>This project was created as a Christmas present for the best possible sister</i></p>

<h3 align="center">
  <img src=".assets/banner.jpeg" alt="LESI Banner" width="900">
</h3>

<h1 align="center">🦝✨🌃  &nbsp;LESI&nbsp;  🌃✨🦝
</h1>

<p align="center"><b><em>Local & External Storage Indexer</em></b></p>
<p align="center">
  <a href="./docs/USER_DOC.md">User Guide</a> •
  <a href="./docs/DEV_DOC.md">Developer Docs</a> •
  <a href="./docs/VIBE.md">Visual & Design System</a> •
  <a href="./LICENSE.md">License</a>
</p>

---

## 📸 Description

**LESI (Local & External Storage Indexer). A cross-platform file-sorting and routine manager.**

LESI takes chaotic photo and video libraries and turns them into clean, deterministic, chronologically structured archives. Whether those files live on a hard drive, in Google Drive, or somewhere in between. Built on Linux and packaged for Windows as a standalone `.exe`, **LESI** unifies local storage and cloud storage under one safety-first pipeline.

Both **Source** and **Destination** independently accept either a local directory path or a Google Drive folder link, unlocking a full **2×2 Cross-Storage Matrix**:

| Source | Destination | Routine Behavior | Ideal Use Case |
| :--- | :--- | :--- | :--- |
| **Local Path** | **Local Path** | Native disk copy/move & folder indexing | Tidying up a PC, external drive, or SD card |
| **Drive Link** | **Drive Link** | Cloud-native API copy/reparent | Organizing a messy Google Drive in place |
| **Local Path** | **Drive Link** | Organized resumable upload with timestamp preservation | Backing up local media neatly to the cloud |
| **Drive Link** | **Local Path** | Organized download with `os.utime()` date restoration | Archiving cloud media locally to free up Drive space |

---

## 📦 Tech Stack & Versions

LESI is written in strictly typed Python so it stays fast to maintain on Linux while compiling cleanly for Windows.

### Core Runtime & Dependencies

| Component | Version / Spec | Role |
| :--- | :--- | :--- |
| **Python** | `3.12+` | Core runtime (`dataclasses`, strict typing) |
| **Pillow** | `>= 10.4.0` | EXIF metadata extraction & image integrity verification |
| **pillow-heif** | `>= 0.18.0` | Native iPhone `.heic` / `.heif` decoding |
| **send2trash** | `>= 1.8.3` | Safe OS-native Trash (Windows Recycle Bin / Linux Trash) |
| **pytest** | `>= 8.0.0` | Automated unit & end-to-end test suite |
| **Google Drive API v3** | `Step 2` | OAuth 2.0, folder caching, Drive quota/Trash & resumable transfers |
| **CustomTkinter** | `Step 3` | Modern cross-platform desktop GUI |
| **PyInstaller + GitHub Actions** | `Step 4` | Automated standalone Windows `.exe` builds (no Windows PC required) |

---

## ⚙️ Quick Start

### 🐧 Developer Setup (Linux)

1. **Clone the repository and enter the project directory:**

	```bash
	git clone https://github.com/Raccoonatic/LESI.git
	cd LESI
	```

2. **Create and activate a Python 3.12+ virtual environment:**

	```bash
	python3 -m venv .venv
	source .venv/bin/activate
	```

3. **Install dependencies:**

	```bash
	pip install -r requirements.txt
	```

4. **Verify the installation by running the test suite:**

	```bash
	pytest -v
	```

### 🪟 End-User Launch (Windows)

Once the Step 4 Windows build pipeline is published, end users do not need Python installed—simply download the latest standalone `LESI.exe` release and double-click to launch.

> For full environment setup, logging, and build instructions, see [`docs/DEV_DOC.md`](./docs/DEV_DOC.md).
> For plain-language usage and Google Drive sign-in instructions, see [`docs/USER_DOC.md`](./docs/USER_DOC.md).

---

## 🧩 Template Engine & Naming Rules

LESI uses a single **strict, token-only template engine** for both filenames and toggleable folder layers. Templates are parsed **left-to-right, longest-match-first**, rejecting stray letters, digits, Windows-illegal characters (`\ / : * ? " < > |`), and trailing spaces/dots on folder names.

><br>
> <h3> 🏷️ Allowed Tokens</h3>
>
> | Token | Example Output | Description |
> | :--- | :--- | :--- |
> | **`YY`** | `2027` | 4-digit year |
> | **`Y`** | `27` | 2-digit year |
> | **`MMM`** | `July` | Full month name *(OS locale)* |
> | **`MM`** | `Jul` | 3-letter month abbreviation *(OS locale)* |
> | **`M`** | `07` | 2-digit month |
> | **`D`** | `04` | 2-digit day |
> | **`DDD`** | `Sunday` | Full weekday name *(OS locale)* |
> | **`DD`** | `Sun` | 3-letter weekday abbreviation *(OS locale)* |
> | **`H`** | `13` | 2-digit 24-hour clock *(`00` if date-only)* |
> | **`m`** | `30` | 2-digit minute *(`00` if date-only)* |
> | **`TAG`** | `Vacation` / `IMG` | User-defined tag (Windows-sanitized; defaults to `IMG`/`VID` if blank) |
> | **`TYPE`** | `IMG` / `VID` | Always reflects media type *(independent of `TAG`, so `TAGTYPE` can yield `IMGIMG`)* |
>
> Any printable cross-OS special character (`-`, `_`, space, `.`, `()`, `[]`, etc.) may be used as a separator between tokens.
>
> #### 📂 Default Configuration
> - **Filename Slug:** `DMYYHm_TAG` → `040720271330_IMG.jpeg`
> - **Folder Layers *(each independently toggleable & editable)*:**
>   1. `[x]` `YY` → `2027`
>   2. `[x]` `MMM-YY` → `July-2027`
>   3. `[x]` `TYPE` → `IMG`
> - **Flat Mode:** Unchecking all folder layers renames files directly into the destination root.
> - **Live Preview Anchor Date:** The Settings preview always renders **Friday, October 11, 1991 at 08:00** → `1991/October-1991/IMG/111019910800_IMG.jpeg`.
><br>

---

## 🧠 Technical Overview


- **Architecture:** Strictly decoupled `core/` engine + pluggable `StorageProvider` interface (`providers/base.py`), keeping file logic 100% blind to whether media lives on disk or in Google Drive.
- **Date Resolution (*"Oldest First, Most Specific Wins Ties"*):**
  - Collects embedded metadata (EXIF, pure-Python MP4/MOV `mvhd` atom parsing, Drive `imageMediaMetadata.time`), filename regex stamps (e.g., WhatsApp `IMG-20230512-WA0001`), `mtime`, and `ctime`.
  - Discards impossible dates outside `1990-01-01` .. `now + 1 day`.
  - Picks the **earliest calendar day**; on same-day ties, timestamped candidates beat date-only candidates (`embedded > filename > mtime > ctime`).
  - Corrupt, unreadable, or dateless files are never lost—they route untouched (with sanitized filenames) into `<Destination>/uncharted/`.
- **Two-Pass Collision Naming:**
  - Unique files stay clean (`040720271330_IMG.jpeg`).
  - Burst shots or destination conflicts get an unbounded dynamic counter starting at `1` (`..._IMG1`, `..._IMG2`, ..., `..._IMG1000`).
  - Identical MD5 matches already at the destination are skipped as duplicates.
- **Safety-First Execution & Pre-Flight Checks:**
  - Defaults to **Copy**. **Move** always executes as `Copy → MD5 Verify → Source Trash` (Recycle Bin / Linux Trash for local; `trashed=True` for Drive).
  - **Hard Error:** Blocks execution if the destination lacks `load + max(2%, 100 MB)` free space.
  - **Soft Warning:** Prompts explicit `Y/N` confirmation if source Trash cannot hold the move load.
  - **Pre-Flight Confirmation:** Displays active templates, tag, folder layers, dry-run counts, and capacity checks before a single byte moves.
- **One-Click Undo & Persistence:**
  - Settings persist in `~/.lesi/settings.json`.
  - Every run writes an undo manifest to `~/.lesi/manifests/run_<id>.json`, allowing clean reversal of copies/moves and removal of newly created empty folders.

<p align="center">
  <img src=".assets/bw.png" alt="LESI Monochrome Mark" width="200">
</p>

---

## 🗺️ Repository Layout

```text
lesi/
├── .assets/             --> [1]
├── docs/
│   ├── DEV_DOC.md       --> [2]
│   ├── USER_DOC.md      --> [3]
│   └── VIBE.md          --> [4]
├── core/                --> [5]
├── providers/           --> [6]
├── ui/                  --> [7]
├── tests/               --> [8]
├── requirements.txt     --> [9]
├── LICENSE.md           --> [10]
└── README.md            --> [11]

- [1]   Brand graphics (banner.jpeg, main.png etc...)
- [2]   Developer setup, build commands, logs & data
- [3]   End-user & administrator guide
- [4]   Visual identity, UI styling notes & color palettes
- [5]   Models, template engine, date resolver, planner & executor
- [6]   StorageProvider contract, LocalProvider & GoogleDriveProvider
- [7]   CustomTkinter desktop interface (Step 3)
- [8]   Automated pytest suite
- [9]   Python dependencies
- [10]  Proprietary license terms
- [11]  You are here

```

### 🚦 Development Roadmap

- [x] **Phase 1 — Core Engine & Local Provider:** Models, strict template engine, date resolver, two-pass planner, MD5-verified executor, undo manifests, `LocalProvider`, and passing `pytest` suite.
- [x] **Phase 2 — Google Drive Provider:** Drive API v3, link parser, OAuth flow, folder cache, quota/Trash checks, resumable transfers, Drive → Drive fast copy, and unified provider router.
- [x] **Phase 3 — Desktop GUI (`CustomTkinter`):** Organize tab, Settings tab with live Oct 11, 1991 preview, Pre-Flight Confirmation modal, progress bar, and Undo button.
- [x] **Phase 4 — Windows Packaging:** PyInstaller spec & GitHub Actions workflow to build standalone `LESI.exe` releases.

---

## ⚖️ License

Copyright (c) 2026 Luis "Mapache" Torcate. All Rights Reserved.

This repository and its contents—including the LESI source code, documentation, and visual assets—are proprietary. No part of this software may be copied, modified, distributed, or used without explicit written permission from the copyright holder.

See [`LICENSE.md`](./LICENSE.md) for the full terms.

---

## 📚 Resources

- **Python & Strict Typing:**
  - 👉 [Python 3 Documentation](https://docs.python.org/3/)
  - 👉 [Python `dataclasses` Reference](https://docs.python.org/3/library/dataclasses.html)
  - 👉 [`pytest` Documentation](https://docs.pytest.org/en/stable/)

- **Media, Metadata & Cross-OS File Safety:**
  - 👉 [Pillow (PIL Fork) Documentation](https://pillow.readthedocs.io/en/stable/)
  - 👉 [`pillow-heif` Documentation](https://pillow-heif.readthedocs.io/en/latest/)
  - 👉 [EXIF Tag Reference *(DateTimeOriginal / SubIFD)*](https://exiftool.org/TagNames/EXIF.html)
  - 👉 [`send2trash` Repository](https://github.com/arsenetar/send2trash)
  - 👉 [Microsoft Docs — Naming Files, Paths, and Namespaces](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file)

- **Cloud Storage & Google Drive API:**
  - 👉 [Google Drive API v3 Overview](https://developers.google.com/drive/api/guides/about-sdk)
  - 👉 [Google Drive API Python Quickstart](https://developers.google.com/drive/api/quickstart/python)

- **Desktop GUI & Packaging:**
  - 👉 [CustomTkinter Documentation](https://customtkinter.tomschimansky.com/)
  - 👉 [PyInstaller Manual](https://pyinstaller.org/en/stable/)
  - 👉 [GitHub Actions Documentation](https://docs.github.com/en/actions)

- **Coffee:**
	- 👉 ☕.

- **Focus Boost:**<br>
	- [Background Noise](https://www.youtube.com/watch?v=kN-iEJ3Sbsc&list=PLcL9r1K3TSwpOVyQKP1MruSuY-NS99iQY)
	- [Foreground Noise](https://open.spotify.com/playlist/5O5q1xG6hNt7NDA8tmT2KJ?si=14d27a3440ee461b&pt=2d7cc61b518abad19be28b2c99cf7bd6)

- **Certified [42](https://www.42network.org/) methodology:**
	- 👉 Trial and Error.
	> 🦝 *Break it. Fix it. Make it better.* <br>✨ *Repeat until enlightenment (or burnout). 💥*



---

## 🤖 AI Usage

AI was used as an **active pair-programming collaborator**, mainly for:

- 🐍 Writing strictly typed Python 3.12+ modules *(since Python is outside home turf)*
- 🧪 Designing edge-case test suites *(corrupt JPEGs, burst-shot collisions, and 1970 timestamps)*
- 📐 Translating cross-OS nightmares *(Windows reserved names, NTFS case-insensitivity, and Recycle Bin quirks)* into guardrails
- 📝 Organizing and refining project documentation

---

## 🎄 Final Notes 🦝✨

If you made it this far…

**Merry Christmas.**
Back up your photos. Never trust a file's `Date Created` after moving it to a new hard drive.

Take a break. Drink water. Maybe eat an arepa. Your memories are in safe paws now.

<p align="center">
  <img src=".assets/main.png" alt="LESI" width="320">
</p>
