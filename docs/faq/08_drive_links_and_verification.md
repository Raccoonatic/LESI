<!-- tags: drive, links, folder id, verify, permissions, cloud -->

# Google Drive Links, Folder IDs & Verification

When you paste a Google Drive link into LESI's **Source** or **Destination** field, you don't need to download anything first. Here is how LESI reads that link and verifies a folder that doesn't exist on your computer.

## What Is a Google Drive Folder ID?

Every folder in Google Drive has a unique string of letters and numbers called a **Folder ID**. When you open a folder in your browser, the URL looks like one of these:

- `https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz`
- `https://drive.google.com/drive/u/0/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz?usp=sharing`

LESI automatically strips away the extra URL text and pulls out just the Folder ID (`1AbCdEfGhIjKlMnOpQrStUvWxYz`). You can paste the full browser URL, a "Copy link" share URL, or even the raw Folder ID by itself—LESI recognizes all of them.

## How Verification Works on a Cloud Folder

When you click **Verify** (and watch the arcane swirl trace around the box), LESI sends a lightweight check straight to Google Drive's API:

1. **Existence & Type Check:** LESI asks Google Drive for the metadata of that Folder ID to confirm it actually exists, is not in Trash, and really is a **folder** (not a single file link).
2. **Permission Check:**
   - For a **Source** folder, LESI checks that your connected account can read and list its contents.
   - For a **Destination** folder, LESI specifically checks Google Drive's `capabilities.canAddChildren` flag to confirm your account has **write / edit** permission to create subfolders and upload or copy files into it.
3. **Instant Feedback:** If everything checks out, the badge turns green (**Google Drive Ready**). If the link is malformed, points to a deleted folder, or only has View-only access on a Destination, LESI stops and tells you clearly before any transfer begins.
