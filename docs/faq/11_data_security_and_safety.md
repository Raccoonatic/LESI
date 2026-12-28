<!-- tags: security, safety, md5, undo, trash, privacy, backup, manifests -->

# Data Security & File Safety Protocols

LESI was designed from day one around a single non-negotiable rule: **never lose or corrupt a memory.** Here are the layers of protection running every time you organize a folder.

## 1. Copy by Default, Never Destructive Move

- LESI defaults to **Copy** mode, leaving your original folder 100% untouched.
- Even when you explicitly switch to **Move** mode, LESI **never** does a blind overwrite or permanent delete. Every single file goes through a strict 3-step pipeline: **Copy -> MD5 Bit-for-Bit Verification -> Send Original to Trash**.
- If the destination file's MD5 cryptographic fingerprint does not match the original byte-for-byte, LESI flags an error and refuses to touch the original.

## 2. Pre-Flight Capacity & Trash Guards

Before a single byte is transferred, LESI calculates the full run and opens the **Pre-Flight Confirmation** screen:

- **Hard Destination Space Block:** LESI requires free space equal to the total transfer load plus a safety cushion (`max(2%, 100 MB)`). If your destination drive or Google Drive does not have enough room, LESI blocks the run completely so nothing ends up half-copied.
- **Trash Capacity Warning:** In Move mode, LESI checks whether your Windows Recycle Bin, Linux Trash, or Google Drive Trash can hold all moved originals. If not, it pauses and asks for explicit confirmation before proceeding.

## 3. Duplicate Skipping & Collision Protection

- **Exact Duplicates:** If an identical file (same MD5 hash) already exists at the destination, LESI skips it instead of wasting space or overwriting it.
- **Burst Shots & Collisions:** If two different photos land on the exact same minute (or collide with an existing different file, checked case-insensitively for Windows NTFS safety), LESI numbers them cleanly (`..._IMG1`, `..._IMG2`, and so on) so nothing is ever overwritten.
- **Uncharted Quarantine:** Corrupt or dateless files are copied untouched into `<Destination>/uncharted/`.

## 4. Safe Mid-Run Cancel & One-Click Undo

- **Cancel & Auto-Rollback:** Clicking the **`✕`** on the floating progress window finishes the active file cleanly, stops the queue, and immediately reverts every file already processed during that run.
- **Persistent Undo Manifests:** Every run writes a detailed JSON ledger to `~/.lesi/manifests/run_<id>.json` recording every source ID, destination path, MD5 hash, and newly created folder. Clicking **Undo Last Run** cleanly reverses copies or moves (including restoring Drive files out of Drive Trash) and removes empty folders LESI created.

## 5. Local-Only Privacy

- Your settings, logs, undo manifests, and Google Drive credentials live strictly on your own computer inside `~/.lesi/`.
- LESI has **zero telemetry, zero analytics, and zero third-party servers**—it only ever talks to your local disk, Google Drive (when you use a Drive link), and GitHub (only when you manually click **Check** in Updates).
