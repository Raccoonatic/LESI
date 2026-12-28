<!-- tags: dates, exif, metadata, timestamps, uncharted, dating -->

# How LESI Finds the True Date of Your Photos & Videos

File dates are notoriously messy—copying a photo to a new hard drive or downloading it from chat often resets its "Date Created" to today. LESI uses a multi-source **Date Resolver** built around one golden rule: **Oldest First, Most Specific Wins Ties.**

## Step 1: Gathering Every Possible Clue

For every photo and video, LESI collects date candidates from up to four sources using specialized tools:

1. **Embedded Camera & Video Metadata** *(Highest trust)*:
   - **Photos (JPG, PNG, HEIC, TIFF, RAW):** Read using **Pillow** and **pillow-heif** to extract EXIF tags (`DateTimeOriginal`, `DateTimeDigitized`, `DateTime`).
   - **Videos (MP4, MOV, M4V):** Read using LESI's built-in pure-Python binary parser, which inspects the video's internal `mvhd` header atom for its original recording timestamp.
   - **Google Drive Media:** Reads Google's pre-extracted `imageMediaMetadata.time` straight from the Drive API.
2. **Filename Patterns:** Messaging apps like WhatsApp and Telegram strip EXIF data, so LESI runs pattern matching on filenames (such as `IMG-20230512-WA0001.jpg`, `VID_20240819_153022.mp4`, or `2021-07-04_photo.png`) to rescue the date.
3. **Last Modified Time (`mtime`):** Usually survives file copies intact.
4. **File Creation Time (`ctime`):** Checked last as a fallback.

## Step 2: Filtering Out Impossible Dates

Cameras with dead batteries or broken exports sometimes stamp files with `1970-01-01` or a year in the future. LESI automatically discards any candidate outside its sanity window: **January 1, 1990 through tomorrow (`now + 1 day`)**.

## Step 3: Choosing the Winning Date

- **Oldest Calendar Day Wins:** Between all valid candidates, LESI picks the earliest calendar date (because copying or editing a file can only make its timestamps *newer*, never older).
- **Most Specific Wins Ties:** If two sources land on the exact same day—for example, a filename says `2023-05-12` (date only) while EXIF says `2023-05-12 14:32` (date + time)—the candidate with an exact timestamp always wins.
- **Source Priority on Exact Ties:** Embedded metadata beats filename, which beats `mtime`, which beats `ctime`.
- **Date-Only Files:** If the winning date has no clock time (like a WhatsApp photo), LESI uses `0000` for the hour and minute (`H` and `m`).

## What If a File Has No Valid Date or Is Corrupt?

LESI never guesses blindly and never deletes broken files. Any unreadable, corrupt, or dateless file is safely copied untouched into `<Destination>/uncharted/` (you can rename this folder next to the blinking yellow eye in **Settings**).
