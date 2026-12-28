<!-- tags: amulet, drive, credentials, oauth, colors, setup -->

# The Drive Amulet

The **Drive Amulet** inside **Settings** is your live status crystal for Google Drive. With a single glance, it tells you whether LESI is ready to talk to Google Drive—and it is where you plug in your Google Cloud keys.

> Haven't created your Google Cloud keys yet? Follow [Connecting LESI to Google Drive](02_connect_google_drive.md) first, then come right back here.

## What the Amulet Colors Mean

- **Pale / Dormant:** No Google Drive keys are saved on this computer yet. Local folder organizing works normally, but Drive links will not work until you add keys.
- **Fiery Orange-Red:** Something needs attention—either keys were just saved and you haven't signed in yet, your session expired, or the credentials file is incomplete. Hover over the Amulet to read the exact reason, or click **Awaken / Test Drive** to sign in again.
- **Minty Green-Blue:** Connected and attuned! LESI has valid credentials and an active Google Drive session ready for all cloud transfers.

## How to Link Your Keys and Awaken the Amulet

1. Open **Settings** (click the bobbing purple cog in the bottom-right corner of LESI).

![Visual Aid|600](images/FAQ_02_IMG19.png)

2. Scroll down to the **Drive Amulet** card.
3. Add your keys using whichever method is easier:
   - **Option A (Fastest):** Click **Import JSON** and pick the `credentials.json` file you downloaded in [Connecting LESI to Google Drive](02_connect_google_drive.md).
   - **Option B (Manual):** Paste your **Client ID** and **Client Secret** into the two text boxes and click **Save Keys**.
4. Click **Awaken / Test Drive**.
5. Your default web browser will open Google's sign-in screen. Sign in with your Google account and approve Drive access. *(If Google warns that the app is "unverified," click **Advanced -> Go to LESI (unsafe)**—this is normal for your own private Google Cloud project.)*
6. Return to LESI—the Amulet will light up **minty green-blue**!

## Signing Out or Switching Accounts

Click **Clear** inside the Drive Amulet card to remove your saved keys and sign-in token (`~/.lesi/credentials.json` and `~/.lesi/token.json`). You can then import new keys or sign into a different Google account at any time.
