<!-- tags: formats, extensions, photos, videos, supported, raw, heic -->

# Supported Photo & Video File Formats

On the main screen, the **Photos / Both / Videos** switch controls which file extensions LESI scans and organizes. Files that do not match your selected mode (like documents, `.txt` notes, or spreadsheets) are left completely untouched.

## Supported Photo Formats

| Extension | Format Description |
| :--- | :--- |
| `.jpg`, `.jpeg` | Standard JPEG photographs (full EXIF support) |
| `.png` | Portable Network Graphics (screenshots, edited images) |
| `.heic`, `.heif` | Apple iPhone & iPad High Efficiency photos (natively decoded via `pillow-heif`) |
| `.webp` | Modern web & messaging images |
| `.gif` | Animated and static GIF images |
| `.bmp` | Uncompressed Windows Bitmap images |
| `.tif`, `.tiff` | High-quality Tagged Image File Format |
| `.raw`, `.cr2`, `.nef`, `.arw`, `.dng` | Camera RAW formats (Canon, Nikon, Sony, Adobe DNG) |

## Supported Video Formats

| Extension | Format Description |
| :--- | :--- |
| `.mp4` | Standard MPEG-4 video (internal `mvhd` recording date parsing) |
| `.mov` | Apple QuickTime / iPhone videos (internal `mvhd` recording date parsing) |
| `.m4v` | Apple MP4 video container |
| `.avi` | Audio Video Interleave |
| `.mkv` | Matroska Video container |
| `.wmv` | Windows Media Video |
| `.3gp` | Older mobile phone video format |
| `.webm` | WebM video format |
| `.mts` | AVCHD camcorder video |

> **Tip:** File extension matching is case-insensitive, so `.JPG`, `.Mov`, and `.HEIC` are all recognized automatically.
