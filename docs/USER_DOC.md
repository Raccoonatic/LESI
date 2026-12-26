<!-- ********************************************************************** -->
<!--                                                                        -->
<!--                                                 ▒▓              ▓▒     -->
<!-- USER_DOC.md                                    ▒▒ ▓▓▓        ▓▓▓ ▒▒    -->
<!--                                                ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒    -->
<!-- By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█     -->
<!--                                                 ███████░░░░███████     -->
<!-- Created: 2026/12/26 14:43:56 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░    -->
<!-- Updated: 2026/12/26 14:44:27 by Mapache            ▒ ░██  ██░ ▒        -->
<!--                                                       ██████           -->
<!--                                                                        -->
<!-- ********************************************************************** -->

# LESI — User & Administrator Guide

Welcome to **LESI (Local & External Storage Indexer)**! This guide explains—in plain, everyday terms—what LESI does, how to start and stop it, how to use the desktop app and administration terminal, how to manage Google Drive credentials, and how to verify everything is working smoothly.

---

## 1. What LESI Provides

LESI is a desktop photo and video organizer designed to sort messy folders into clean, date-ordered archives without ever putting your original files at risk.

### Core Capabilities

- **Works Across Your Computer and Google Drive (2×2 Matrix):**
  Both **Source** (where files start) and **Destination** (where organized files go) can be either a local folder on your computer or a Google Drive folder link. That gives you four workflows in one app:
  - **Computer → Computer:** Tidy up a hard drive, USB stick, or SD card.
  - **Google Drive → Google Drive:** Organize a messy Google Drive folder directly in the cloud.
  - **Computer → Google Drive:** Upload local photos and videos neatly organized into Drive.
  - **Google Drive → Computer:** Download and organize cloud media onto your PC (preserving the original photo dates).
- **Smart Date Detection (*Oldest First, Most Specific Wins Ties*):**
  LESI inspects embedded camera/video metadata (EXIF, MP4/MOV headers, Google Drive photo metadata), filename dates (such as WhatsApp `IMG-20230512-WA0001`), and file timestamps. It chooses the earliest valid date (ignoring corrupted dates before 1990 or in the future) and prefers exact timestamps over date-only stamps when two sources agree on the same day.
- **Customizable Filenames & Folder Layers:**
  - **Default Filename:** `DMYYHm_TAG` → e.g. `040720271330_IMG.jpeg` *(date-only files use `0000` for time)*.
  - **Default Folders:** `YY / MMM-YY / TYPE` → e.g. `2027/July-2027/IMG/`.
  - Every folder layer can be customized or unchecked (uncheck all layers to rename files directly into one flat folder).
  - Add an optional **TAG** (like `Birthday` or `Vacation`) in Settings or before a run; leave it blank to default to `IMG` or `VID`.
- **Automatic Duplicate & Burst Handling:**
  - Unique files stay clean (`..._IMG.jpeg`).
  - Burst shots taken in the same minute automatically number themselves (`..._IMG1.jpeg`, `..._IMG2.jpeg`, and so on—with no upper limit).
  - Exact duplicates already present at the destination (verified by MD5 checksum) are safely skipped.
- **Built-In Safety Net:**
  - **Copy by Default:** Your original files stay untouched unless you explicitly switch to **Move**.
  - **Safe Move:** Even in Move mode, LESI always **copies first → verifies the file matches bit-for-bit (MD5) → sends the original to its native Trash** (Windows Recycle Bin / Linux Trash for local folders; Google Drive Trash for Drive folders).
  - **Pre-Flight Checks:** Before anything runs, LESI checks that the destination has enough free space (`total file size + max(2%, 100 MB)`—blocking the run if not) and warns you if your Trash cannot hold the moved files.
  - **`uncharted/` Folder:** Unreadable, corrupt, or dateless files are never deleted or skipped silently—they are safely placed in `<Destination>/uncharted/` with their original name preserved.
  - **One-Click Undo:** Every run saves an undo log so you can cleanly revert copies or moves and remove empty folders LESI created.

---

## 2. Starting and Stopping LESI

### For End Users (Windows Standalone App — Step 4+)

- **Start:** Double-click **`LESI.exe`**. No installation, Python setup, or terminal commands are required.
- **Stop:** Close the LESI window normally using the **`X`** button in the top-right corner.
  > **Tip:** If a large transfer is currently running, wait for the current file to finish or click **Cancel** before closing the window. Because LESI copies and verifies files one by one, stopping mid-run will never corrupt your original files—you can simply run it again later and identical files already copied will be skipped automatically.

### For Administrators / Running from Source (Linux or Windows Dev)

- **Start the Desktop App (Step 3+):**
  Open a terminal in the `lesi` project folder, activate the virtual environment, and launch:

```bash
source .venv/bin/activate
python main.py
```

- **Stop:** Close the desktop window, or press **`Ctrl + C`** in the terminal where you launched it.

---

## 3. Accessing the Application & Administration Terminal

> **Architecture Note:** LESI is a **native desktop application**, not a hosted web server. You do not need to open a browser URL or start background web services to use it. Your web browser is only opened briefly when signing in to Google Drive.

### 3.1 Using the Desktop Interface (End Users)

The LESI window is organized into two main tabs plus a confirmation step:

1. **`Organize` Tab (Daily Use):**
   - Paste a **Google Drive folder link** or click **Browse** to choose a local folder for both **Source** and **Destination**.
   - Confirm your **Mode** (**Copy** by default, or **Move**), file types (Photos / Videos), and optional **TAG**.
   - Click **Preview / Organize** to open the **Pre-Flight Confirmation Screen**.
   - Review the summary (active naming format, folder layers, file counts, space checks) and click **Confirm & Run**.
   - If you ever change your mind after a run, click **Undo Last Run**.
2. **`Settings` Tab (Customization):**
   - Edit the **Filename Template**, default **TAG**, and toggleable **Folder Layers** using only the 12 allowed tokens (`YY`, `Y`, `MMM`, `MM`, `M`, `D`, `DDD`, `DD`, `H`, `m`, `TAG`, `TYPE`) and cross-OS punctuation (`-`, `_`, spaces, parentheses, etc.).
   - Stray letters, digits, or Windows-illegal characters (`\ / : * ? " < > |`) are blocked automatically with an inline explanation.
   - Watch the **Live Preview**, which always demonstrates your exact layout using **Friday, October 11, 1991 at 08:00** (for example: `1991/October-1991/IMG/111019910800_IMG.jpeg`).
   - Click **Reset to Defaults** at any time to restore the original factory format.

### 3.2 Accessing the Administration Terminal (Administrators)

Administrators can inspect LESI's configuration, run self-tests, review logs, or trigger manual recovery from the OS terminal:

- **Linux:** Open your system Terminal (Bash / Zsh), `cd` into the `lesi` directory, and run `source .venv/bin/activate`.
- **Windows:** Open **PowerShell** or **Command Prompt** to inspect the user data folder at `%USERPROFILE%\.lesi\` (typically `C:\Users\<Username>\.lesi\`).

---

## 4. Locating and Managing Credentials

LESI only needs credentials when you use **Google Drive** as a Source or Destination. Organizing local folders requires no login or internet connection at all.

### 4.1 Where Credentials Are Stored

All LESI configuration and credential files are stored privately inside the current user's home folder:

| Operating System | Data & Credentials Directory |
| :--- | :--- |
| **Windows** | `C:\Users\<Username>\.lesi\` |
| **Linux** | `/home/<username>/.lesi/` (`~/.lesi/`) |

Inside this folder, two files handle Google Drive access (Step 2+):

- **`credentials.json` (App Identity — Managed by Administrator):**
  Identifies the LESI desktop app to Google's servers (downloaded from Google Cloud Console). End users do not need to edit this file.
- **`token.json` (Your Personal Sign-In Session):**
  Created automatically the first time you click **Sign in with Google** and approve access in your browser. It keeps you signed in so you do not have to log in every time you open LESI.

### 4.2 Signing In, Switching Accounts, or Signing Out

- **First-Time Sign-In:** Paste a Google Drive folder link into Source or Destination (or click **Sign in with Google**). Your default browser will open Google's login screen—sign in and approve Drive access, then return to LESI.
- **Switching Google Accounts / Signing Out:**
  1. Close LESI.
  2. Delete `token.json` inside `~/.lesi/` (or `C:\Users\<Username>\.lesi\`).
  3. Re-open LESI and sign in with the new Google account when prompted.
- **Revoking Access Completely:** Visit your [Google Account Third-Party Access](https://myaccount.google.com/permissions) page and remove LESI, then delete `token.json`.

> **Security Reminder:** Never share `credentials.json` or `token.json` with anyone, and never upload them to public folders or repositories.

---

## 5. Checking That Everything Is Running Correctly

### 5.1 End-User Health Checklist (Inside the App)

Before and after every run, you can confirm LESI is healthy by checking five quick signals:

1. **Folder Access Checkmarks:** When you pick a local folder or paste a Google Drive link, LESI immediately verifies read/write permissions and displays the real folder name.
2. **Live Settings Preview:** In the **Settings** tab, verify the **October 11, 1991 08:00** preview looks right with no red validation errors.
3. **Pre-Flight Space & Trash Indicators:** On the Pre-Flight Confirmation screen, confirm the destination space indicator is green (enough room for your files + safety margin) and check whether any Trash capacity warning appears.
4. **Post-Run Report:** Once the progress bar finishes, check that **Failed** is `0`. If any files were routed to **`uncharted/`**, open `<Destination>/uncharted/` to review unreadable or dateless files manually.
5. **Spot-Check the Result:** Open one folder in your Destination to confirm the dates, filenames, and media open cleanly before emptying your Recycle Bin or Google Drive Trash.

### 5.2 Administrator Health Checks (Terminal)

- **Verify the Core Engine & Local Storage (Linux / Dev):**

```bash
source .venv/bin/activate
pytest -v
```
All tests should report `PASSED`.

- **Verify Saved User Settings:**

```bash
# Linux
cat ~/.lesi/settings.json
```

```powershell
# Windows PowerShell
Get-Content "$env:USERPROFILE\.lesi\settings.json"
```

- **Check Run Manifests & Error Logs:**
  - Latest run records live in `~/.lesi/manifests/run_<YYYYMMDD_HHMMSS>.json` (look for `"status": "ok"` vs `"status": "failed"` and any `"error"` details).
  - Runtime diagnostic logs (Step 2/3+) live in `~/.lesi/logs/lesi.log`.

---

## 6. Quick Troubleshooting

| What You See | What It Means | What to Do |
| :--- | :--- | :--- |
| **"Destination needs at least X GB free"** *(Hard Error)* | Destination drive or Google Drive does not have enough free space for the files plus the safety margin (`max(2%, 100 MB)`). | Free up space at the destination, pick a larger drive, or organize files in smaller batches. |
| **"Not enough Trash capacity… Continue anyway?"** *(Warning)* | In **Move** mode, your Recycle Bin or Drive Trash cannot hold all the originals. | Choose **No** to cancel and switch to **Copy** mode (or empty Trash first), or choose **Yes** only if you are sure you want to proceed without a Trash backup. |
| **Files appeared in `<Destination>/uncharted/`** | Those files were corrupted, empty, or had no valid date metadata. | Inspect them manually—your originals were not altered or lost. |
| **"Invalid character(s)" in Settings** | You typed a plain word (like `Vacation`), a digit, or a forbidden symbol (`\ / : * ? " < > |`) into a template box. | Use only the 12 template tokens and allowed separators in template boxes; type custom words into the **TAG** box instead. |
| **Google Drive link rejected or login expired** | The link isn't a valid Drive folder URL, you lack access permissions, or `token.json` expired. | Double-check the folder link/permissions in Google Drive, or delete `token.json` and sign in again. |
