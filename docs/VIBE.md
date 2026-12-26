# LESI — Visual Identity & Brand Experience (`VIBE.md`)

This document is the visual and aesthetic reference for **LESI (Local & External Storage Indexer)**. It captures the finalized brand direction derived from `.assets/banner.jpeg` and `.assets/main.png`, defines strict usage rules for every logo variant (`.png` / `.ico` / `.jpeg`), and establishes the color system, motifs, and `CustomTkinter` styling blueprint for Step 3 (`ui/`).

---

## 1. Visual Concept & Aesthetic Pillars

LESI's identity sits at the intersection of **Arcane Folklore** and **Precision Utility**—a warm, personal Christmas gift that feels magical to look at while remaining dead-serious about protecting irreplaceable photos and videos.

### 1.1 The Cosmic Archive (Banner Direction)
Inspired directly by `.assets/banner.jpeg`, the visual language tells the app's story in four layers:
- **The Antlered Guardian (`main.png`):** A mystical, hand-painted deer with warm tan fur, violet facial markings, a vigilant third eye on the brow, and sweeping black antlers. In the banner, the antlers extend outward to form an ornate natural frame around **`L.E.S.I.`**—symbolizing how messy media branches into clean, structured folder hierarchies (`YY / MMM-YY / TYPE`).
- **Golden Constellations & Stardust:** Fine antique-gold lines connecting star nodes mirror LESI's metadata resolver—tracing invisible timestamps (EXIF, MP4 `mvhd` atoms, filename dates) across time to anchor every memory to its true moment.
- **Ghostly Media Glyphs:** Translucent, low-opacity white icons (framed photos, folders, and clouds) drift through the swirls and antlers, visually representing the **2×2 Local ↔ Google Drive Matrix** without looking like a sterile enterprise diagram.
- **Arcane Swirls & Deep Twilight:** Concentric amethyst ripples and luminous violet mist wrap the interface in a calm, nocturnal atmosphere that makes data previews, progress bars, and status checks pop with effortless contrast.

### 1.2 Emotional Tone
- **Warm & Protective:** Feels hand-crafted and reassuring, never cold or intimidating.
- **Calm Clarity:** Rich dark-violet surfaces keep attention locked on file counts, live previews, and safety checks.
- **Unmistakable Feedback:** Color equals healthy magic; draining the logo to monochrome (`bw.png`) signals immediately that an error or safety block needs attention.

---

## 2. Color Palette

Extracted directly from `.assets/banner.jpeg`, `.assets/main.png`, and the neon-violet `.assets/silhouette.png`:

```text
 [#0B0810]     [#140C24]     [#24143D]     [#9D00FF]     [#C78BFF]     [#F3D27A]     [#D2B47C]
Obsidian Ink  Midnight Void Twilight Plum Arcane Violet Starlight Lilac Constel. Gold  Warm Ochre
```

### 2.1 Core Brand & Surface Tokens

| Token Name | Hex Code | Source Inspiration | Role in UI & Branding |
| :--- | :--- | :--- | :--- |
| **Obsidian Ink** | `#0B0810` | Antler silhouettes & outlines | Deepest shadows, logo outlines, high-contrast light-mode text |
| **Midnight Void** | `#140C24` | Outer banner cosmos | Primary Dark Mode window background |
| **Twilight Plum** | `#24143D` | Inner banner nebula | Dark Mode cards, input fields, modal containers |
| **Amethyst Mist** | `#3B1D66` | Concentric banner rings | Card borders, subtle dividers, hover fills |
| **Arcane Violet** | `#9D00FF` | `silhouette.png` neon core | Primary brand accent, CTA buttons, active tabs, switches |
| **Arcane Violet Hover** | `#B33BFF` | Luminous swirl highlights | Button hover state, focus rings |
| **Starlight Lilac** | `#C78BFF` | Banner magic trails | Progress bar fill, tag pills, secondary accents |
| **Constellation Gold** | `#F3D27A` | Banner stars & `L.E.S.I.` rim | Subtle decorative highlights, anchor-date preview accents, badges |
| **Warm Ochre** | `#D2B47C` | Deer fur in `main.png` | Warm secondary trim, subtle nostalgic accents |
| **Ghost Glyph White** | `#FFFFFF` *(15–30% alpha)* | Translucent photo/folder/cloud icons | Subtle empty-state graphics, dropzone watermarks |
| **Antique Parchment** | `#FAF7F0` | Warm paper complement | Light Mode window background |
| **Soft Bone** | `#EFE9DC` | Warm neutral surface | Light Mode cards and preview panels |
| **Muted Dusk** | `#9A8CB5` | Desaturated violet midtone | Subtitles, helper copy, disabled controls |

### 2.2 Semantic Status Colors

| State | Color Name | Hex Code | Used For |
| :--- | :--- | :--- | :--- |
| **Safe / Verified** | Emerald Ward | `#10B981` | Folder access verified, Copy mode badge, sufficient space check, run complete |
| **Warning / Confirm** | Amber Lantern | `#F59E0B` | Source Trash capacity warning (`Y/N`), `uncharted/` file count notice |
| **Error / Blocked** | Crimson Seal | `#EF4444` | Hard destination space block, invalid template tokens, failed transfers |
| **Error Emblem Pair** | Stark Monochrome | `#E5E5E5` / `#141414` | Paired with `bw.png` on error modals and failure banners |

---

## 3. Visual Asset Inventory & Usage Rules (`.assets/`)

All production brand assets live directly inside `./.assets/`. Every asset has a **strict role** based on display size and application state.

### 3.1 Current Asset Manifest

| File Path | Format | Role | Intended Contexts |
| :--- | :--- | :--- | :--- |
| `.assets/banner.jpeg` | JPEG | **Hero Header Banner** | Top of `README.md`, release announcements, optional welcome splash header |
| `.assets/main.png` | PNG (alpha) | **Primary Brand Mark** | Main identity emblem at large sizes (`>= 96×96 px`): About modal, splash/welcome screen, documentation headers, large hero cards |
| `.assets/silhouette.png` | PNG (alpha) | **Master Small-Size Mark** | High-res source for **all small logo placements** (`<= 64×64 px`) where painted fur/eye details would blur: navbar badges, inline UI stamps, compact headers, custom-sized icons |
| `.assets/favicon.png` | PNG (alpha, `64×64`) | **Compact App Icon** | Pre-scaled `silhouette.png` for Linux/Tkinter window icons (`iconphoto`), sidebar/title-bar mini logos, status bar badges |
| `.assets/favicon.ico` | ICO (multi-size) | **Windows Executable Icon** | PyInstaller `--icon` flag, Windows `.exe` Explorer icon, taskbar & Alt-Tab switcher (`16, 32, 48, 64, 256 px` derived from `silhouette.png`) |
| `.assets/bw.png` | PNG (alpha) | **Error & Alert Emblem** | Exclusively reserved for **error, blocked, and failure states**—visually signifying "drained magic" when a guard trips |

### 3.2 Strict Variant Selection Matrix

Follow these rules whenever placing a logo in the GUI (Step 3), packaging (Step 4), or documentation:

1. **Large Brand Presence (`>= 96 px`) → `main.png`**
   - Use whenever the logo is a centerpiece and has room to breathe so the golden fur, purple third eye, and painted brushstrokes remain legible.
   - Examples: App *About* dialog, first-run onboarding welcome card, README title flair.
2. **Small / Compact Presence (`<= 64 px`) → `silhouette.png` / `favicon.png` / `favicon.ico`**
   - **Never** shrink `main.png` below `64×64 px`—the fine painted details turn muddy at icon scale.
   - Always use the high-contrast `#9D00FF` + black silhouette instead:
     - `16–32 px` (taskbar, window corner, inline button/tab badge): `favicon.ico` (Windows) or downscaled `favicon.png`.
     - `32–64 px` (top app header bar, compact modal corners, tray icon): `favicon.png` or dynamically scaled `silhouette.png`.
3. **Errors, Hard Blocks & Failure States → `bw.png`**
   - Whenever LESI encounters a problem, swap the colorful emblem for **`bw.png`** to create an unmistakable visual shift:
     - **Hard Pre-Flight Space Block:** Destination lacks `load + max(2%, 100 MB)` free space.
     - **Execution Failure Summary:** One or more files report `status == "failed"` (e.g., MD5 mismatch, dropped network, permission denied).
     - **OAuth / Access Failure:** Invalid Google Drive folder link, revoked permissions, or missing `credentials.json`.
     - **Corrupt / `uncharted/` Alert Card:** Dedicated callout when unreadable/dateless files are routed to `<Destination>/uncharted/`.
     - **Critical Unhandled Exception Modal:** Friendly crash/recovery dialog pointing to `~/.lesi/logs/lesi.log`.
4. **Wide Showcase & Narrative Header → `banner.jpeg`**
   - Used for horizontal headers (`21:9` aspect ratio). Do not crop off the antler tips or the bottom-centered deer eyes.

### 3.3 Runtime Performance & Packaging Note (Step 3 & Step 4)

Because `.assets/main.png` and `.assets/bw.png` are high-resolution master PNGs (~16.8 MB each) and `.assets/silhouette.png` is ~3.87 MB:
- **In `CustomTkinter` (`ui/`):** Always resize masters using Pillow (`Image.Resampling.LANCZOS`) once at startup and wrap them in `ctk.CTkImage(light_image=..., dark_image=..., size=(w, h))`—never reload raw masters on redraw.
- **In PyInstaller (`lesi.spec`):** Consider generating lightweight UI-sized copies (e.g., `256×256` for `main` / `bw` and `128×128` for `silhouette`) during the build step so `LESI.exe` stays small and launches instantaneously on Windows, while keeping the full-resolution masters archived in `.assets/`.

---

## 4. Typography & Wordmark Rules

- **Display Wordmark (`L.E.S.I.` / `LESI`):**
  - *Banner / Hero Style:* Ornate antique serif with period-separated capitals (**`L.E.S.I.`**), lavender interior fill, and Constellation Gold rim glow.
  - *Desktop App Header:* Clean classic serif (*Georgia*, *Cinzel*, or *Playfair Display* fallback) for **`LESI`**, paired with wide-tracked small caps for `LOCAL & EXTERNAL STORAGE INDEXER`.
- **UI Body & Controls:**
  - *Windows:* `Segoe UI` (native crisp rendering).
  - *Linux:* `Inter`, `Cantarell`, or `DejaVu Sans`.
- **Templates, Tokens & File Paths:**
  - *Monospace:* `Consolas` (Windows) / `JetBrains Mono` / `DejaVu Sans Mono` (Linux).
  - Always render the 12 template tokens (`YY`, `Y`, `MMM`, `MM`, `M`, `D`, `DD`, `DDD`, `H`, `m`, `TAG`, `TYPE`), folder paths, and the **Oct 11, 1991 08:00** preview in monospace so separators (`_`, `-`, spaces) are crystal clear.

---

## 5. Decorative Motifs & Micro-Interactions

Translate the banner's atmosphere cleanly into lightweight desktop UI touches without cluttering usability:
- **Constellation Dividers:** Thin `#3B1D66` horizontal rules punctuated by a tiny `#F3D27A` four-point star (`✦`) between major sections (Source → Destination → Options).
- **Ghostly Media Watermarks:** Low-opacity (`15–20%`) minimalist photo, folder, and cloud icons inside empty source/destination slots before a folder is picked.
- **Progress Bar Glow:** Deep `#24143D` track filled with `#9D00FF` → `#C78BFF` progress indicator during active transfers.
- **Clear Space & Framing:** Generous padding (`16–20 px` outer margins, `12 px` card radius) so the interface feels calm, airy, and readable on both Linux dev screens and Windows laptops.

---

## 6. `CustomTkinter` Theme Specification (`ui/lesi_theme.json`)

Default mode: **Dark ("Midnight Archive")**, with full support for **Light ("Antique Parchment")** following the OS preference or a Settings toggle.

```json
{
  "CTk": {
    "fg_color": ["#FAF7F0", "#140C24"]
  },
  "CTkFrame": {
    "corner_radius": 12,
    "border_width": 1,
    "fg_color": ["#EFE9DC", "#24143D"],
    "top_fg_color": ["#E5DEC9", "#2E1A4D"],
    "border_color": ["#D8CCB4", "#3B1D66"]
  },
  "CTkButton": {
    "corner_radius": 10,
    "border_width": 0,
    "fg_color": ["#9D00FF", "#9D00FF"],
    "hover_color": ["#7E00CC", "#B33BFF"],
    "border_color": ["#9D00FF", "#C78BFF"],
    "text_color": ["#FFFFFF", "#FFFFFF"],
    "text_color_disabled": ["#A69BB8", "#6F6287"]
  },
  "CTkEntry": {
    "corner_radius": 8,
    "border_width": 1,
    "fg_color": ["#FFFFFF", "#1A0F2E"],
    "border_color": ["#CFC2A8", "#4A267D"],
    "text_color": ["#0B0810", "#FAF7F0"],
    "placeholder_text_color": ["#8A7F99", "#8E7FA8"]
  },
  "CTkSwitch": {
    "corner_radius": 1000,
    "border_width": 2,
    "button_length": 0,
    "fg_color": ["#D2C7B4", "#3B1D66"],
    "progress_color": ["#9D00FF", "#9D00FF"],
    "button_color": ["#FFFFFF", "#F3D27A"],
    "button_hover_color": ["#FAF7F0", "#FFE59E"],
    "text_color": ["#0B0810", "#FAF7F0"]
  },
  "CTkCheckBox": {
    "corner_radius": 6,
    "border_width": 2,
    "fg_color": ["#9D00FF", "#9D00FF"],
    "border_color": ["#9A8CB5", "#6B4E96"],
    "hover_color": ["#7E00CC", "#B33BFF"],
    "checkmark_color": ["#FFFFFF", "#FFFFFF"],
    "text_color": ["#0B0810", "#FAF7F0"]
  },
  "CTkProgressBar": {
    "corner_radius": 1000,
    "border_width": 0,
    "fg_color": ["#E2D9C5", "#2E1A4D"],
    "progress_color": ["#9D00FF", "#C78BFF"],
    "border_color": ["#3B1D66", "#3B1D66"]
  },
  "CTkLabel": {
    "corner_radius": 0,
    "fg_color": "transparent",
    "text_color": ["#0B0810", "#FAF7F0"]
  },
  "CTkSegmentedButton": {
    "corner_radius": 8,
    "border_width": 1,
    "fg_color": ["#E5DEC9", "#1A0F2E"],
    "selected_color": ["#9D00FF", "#9D00FF"],
    "selected_hover_color": ["#7E00CC", "#B33BFF"],
    "unselected_color": ["#E5DEC9", "#1A0F2E"],
    "unselected_hover_color": ["#D8CCB4", "#2E1A4D"],
    "text_color": ["#FFFFFF", "#FFFFFF"],
    "text_color_disabled": ["#8A7F99", "#6F6287"]
  }
}
```

---

## 7. UI State Blueprints

### 7.1 Standard State (`favicon.png` / `silhouette.png` in Header)

```text
+-------------------------------------------------------------------------+
| [favicon.png] L.E.S.I.  ✦  Local & External Storage Indexer    [-] [X]  |
+-------------------------------------------------------------------------+
|                                                                         |
|   [  Organize  ]   [  Settings  ]                     [ ⓘ About ]       |
|                                                       (opens main.png)  |
|   SOURCE                                                                |
|   [ Browse ]  [ C:\Users\Sister\Pictures\Camera_Roll                  ] |
|   ● Local Folder Ready — 342 Images, 18 Videos                          |
|                                                                         |
|   DESTINATION                                                           |
|   [ Browse ]  [ [https://drive.google.com/drive/folders/1a2b3c](https://drive.google.com/drive/folders/1a2b3c)...      ] |
|   ● Google Drive Ready — "Organized Memories"                           |
|                                                                         |
|   ────────────────────────────── ✦ ──────────────────────────────       |
|                                                                         |
|   Mode: (●) Copy [Safe Default]   ( ) Move      TAG: [ Summer         ] |
|                                                                         |
|   +-------------------------------------------------------------------+ |
|   | ✦ LIVE PREVIEW  (Anchor: Friday, October 11, 1991 at 08:00)       | |
|   |   1991 / October-1991 / IMG / 111019910800_Summer.jpeg            | |
|   +-------------------------------------------------------------------+ |
|                                                                         |
|   [ ↺ Undo Last Run ]                      [ Preview & Confirm Run → ]  |
+-------------------------------------------------------------------------+
```

### 7.2 Error / Hard-Block State (`bw.png` Centerpiece)

When a safety guard trips (e.g., destination space `< load + max(2%, 100 MB)` or Drive auth fails), the modal drops vibrant purple accents in favor of **`bw.png`** and `#EF4444` Crimson Seal indicators:

```text
+-------------------------------------------------------+
|              [ bw.png  — 112×112 px ]                 |
|                                                       |
|          INSUFFICIENT DESTINATION SPACE               |
|                                                       |
|  LESI stopped before moving any files so nothing      |
|  gets half-copied or corrupted.                       |
|                                                       |
|  Required (Load + 2% Buffer):   5.10 GB               |
|  Available at Destination:      3.42 GB               |
|                                                       |
|                    [ Got It ]                         |
+-------------------------------------------------------+
```
