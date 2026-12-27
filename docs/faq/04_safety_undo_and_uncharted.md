<!-- ********************************************************************** -->
<!--                                                                        -->
<!--                                                 ▒▓              ▓▒     -->
<!-- 04_safety_undo_and_uncharted.md                ▒▒ ▓▓▓        ▓▓▓ ▒▒    -->
<!--                                                ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒    -->
<!-- By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█     -->
<!--                                                 ███████░░░░███████     -->
<!-- Created: 2026/12/26 20:59:23 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░    -->
<!-- Updated: 2026/12/26 20:59:33 by Mapache            ▒ ░██  ██░ ▒        -->
<!--                                                       ██████           -->
<!--                                                                        -->
<!-- ********************************************************************** -->

<!-- tags: safety, undo, trash, md5, uncharted, troubleshooting -->

# Safety Net, Undo & Uncharted Files

LESI is built around one rule: **never lose a memory.**

## Copy First, Verify Everything

- **Copy Mode** is the default and never modifies your original folder.
- **Move Mode** always runs as **Copy -> MD5 Bit-for-Bit Verification -> Send Original to Trash** (Windows Recycle Bin, Linux Trash, or Google Drive Trash).

## Pre-Flight Capacity Guards

- **Destination Space Check:** LESI blocks the run before moving a single byte if your destination does not have enough space for all files plus a safety margin (`max(2%, 100 MB)`).
- **Trash Capacity Warning:** If you pick Move and your Trash cannot safely hold the originals, LESI pauses and asks for explicit confirmation.

## The `uncharted/` Folder

If a photo or video is corrupted, unreadable, or has no valid date between 1990 and today, LESI never deletes it. It copies it untouched into `<Destination>/uncharted/` so you can inspect it whenever you want.

## One-Click Undo

Every completed run saves an undo manifest in `~/.lesi/manifests/`. Click **Undo Last Run** on the main screen to cleanly revert copies/moves and remove empty folders created during that run.
