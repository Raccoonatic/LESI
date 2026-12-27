<!-- ********************************************************************** -->
<!--                                                                        -->
<!--                                                 ▒▓              ▓▒     -->
<!-- 03_naming_templates_and_tags.md                ▒▒ ▓▓▓        ▓▓▓ ▒▒    -->
<!--                                                ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒    -->
<!-- By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█     -->
<!--                                                 ███████░░░░███████     -->
<!-- Created: 2026/12/26 20:58:30 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░    -->
<!-- Updated: 2026/12/26 20:58:33 by Mapache            ▒ ░██  ██░ ▒        -->
<!--                                                       ██████           -->
<!--                                                                        -->
<!-- ********************************************************************** -->

<!-- tags: templates, tokens, tag, folders, preview -->

# Naming Templates, Folder Layers & Tags

Open **Settings** (the purple cog in the bottom-right corner) to customize how LESI names every photo and video and builds your folder tree.

## Live Preview Anchor Date

Every edit updates the live preview immediately using **Friday, October 11, 1991 at 10:45**.

- Default filename slug: `DMYYHm_TAG` -> `111019911045_IMG.jpeg`
- Default folder layers: `YY` / `MMM-YY` / `TYPE` -> `1991/October-1991/IMG/`

## Allowed Tokens

Only these 12 tokens and cross-OS punctuation (`-`, `_`, spaces, `.`, `()`, `[]`) are allowed in templates—stray letters and digits are blocked so your filenames never break on Windows:

- `YY` (1991) and `Y` (91) — 4-digit or 2-digit year
- `MMM` (October), `MM` (Oct), `M` (10) — month name or number
- `DDD` (Friday), `DD` (Fri), `D` (11) — weekday or 2-digit day
- `H` (10) and `m` (45) — 24-hour clock (`00` if a file has date only)
- `TAG` — your custom label (like `Vacation` or `Christmas`); defaults to `IMG` or `VID` when blank
- `TYPE` — always `IMG` or `VID`

## Flat Mode

Uncheck every folder layer in Settings if you want LESI to rename files cleanly into one flat folder with no subfolders.
