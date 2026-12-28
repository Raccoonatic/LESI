<!-- tags: templates, tokens, tag, folders, preview, naming -->

# Naming Templates, Folder Layers & Tags

Open **Settings** (the bobbing purple cog in the bottom-right corner) to customize how LESI names every photo and video and builds your folder tree.

## Live Preview Anchor Date

Every edit updates the live preview immediately using **Friday, October 11, 1991 at 10:45** (defaulting to `IMG`).

- **Default Filename Template:** `DMYYHm_TAG` -> `111019911045_IMG.jpeg`
- **Default Folder Layers:** `YY` / `MMM-YY` / `TYPE` -> `1991/October-1991/IMG/`

## Allowed Tokens

LESI parses templates left-to-right (**longest match first**) using only the 12 tokens below plus cross-OS punctuation (`-`, `_`, spaces, `.`, `()`, `[]`). Stray letters, digits, and Windows-illegal symbols (`\ / : * ? " < > |`) are blocked automatically so filenames never break.

| Token | Example (Oct 11, 1991 10:45) | Description |
| :--- | :--- | :--- |
| `YY` | `1991` | 4-digit year |
| `Y` | `91` | 2-digit year |
| `MMM` | `October` | Full month name (follows your OS language) |
| `MM` | `Oct` | 3-letter month abbreviation (follows your OS language) |
| `M` | `10` | 2-digit month number (`01`–`12`) |
| `D` | `11` | 2-digit day of the month (`01`–`31`) |
| `DDD` | `Friday` | Full weekday name (follows your OS language) |
| `DD` | `Fri` | 3-letter weekday abbreviation (follows your OS language) |
| `H` | `10` | 2-digit 24-hour clock (`00` if a file has date only) |
| `m` | `45` | 2-digit minute (`00` if a file has date only) |
| `TAG` | `Vacation` or `IMG` | Your custom label from the **Tag** box; defaults to `IMG` or `VID` when blank |
| `TYPE` | `IMG` or `VID` | Always outputs the media type, even if you typed a custom **Tag** |

## Customizing Tags & Folder Layers

- **Custom Words:** Never type plain words directly into a template box—type them in the **Tag** field and place `TAG` wherever you want that word to appear.
- **Toggleable Layers:** Click the blue-flame checkbox next to any folder layer to turn it on or off, or click **+ Layer** to add more levels.
- **Flat Mode:** Uncheck every folder layer if you want LESI to rename all files cleanly into one flat destination folder with no subfolders.
