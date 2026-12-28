<!-- tags: drive, shared folders, permissions, access, collaboration -->

# Organizing Shared Google Drive Folders (From Another Account)

What if the photos you want to organize live in someone else's Google Drive—or in a second Google account that isn't the one you used to set up the Drive Amulet? You do **not** need to create a new Google Cloud project or set up new API keys.

## How LESI Sees Google Drive

When you awaken the Drive Amulet, LESI acts **on your behalf** using the Google account you signed in with. In other words, **whatever your Google account can see and edit in Google Drive, LESI can see and edit too.**

That means you only need to share the folder with the Google account connected to LESI.

## Step-by-Step: Granting Access to a Folder on Another Account

1. Open Google Drive in the account that **owns** the folder you want to organize.
2. Right-click the folder and click **Share -> Share**.
3. Type the Gmail address of the account you connected to LESI's Drive Amulet.
4. Pick the right permission level:
   - **Editor** *(Recommended)*: Required if the folder will be your **Destination**, or if you plan to use **Move** mode on it as a Source (since Move sends originals to Trash).
   - **Viewer**: Enough if the folder is only your **Source** and you are running in **Copy** mode.
5. Click **Send**, then copy the folder's link and paste it into LESI's **Source** or **Destination** box.

## Good to Know

- **Shortcuts & "Shared with me":** As long as your LESI Google account has permission on the folder, pasting the folder's link works even if you never moved it into "My Drive."
- **Verify First:** Always click **Verify** next to the link in LESI—it will confirm immediately whether your account has the read or write access needed before you start a run.
