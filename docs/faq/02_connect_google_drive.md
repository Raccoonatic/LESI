<!-- ********************************************************************** -->
<!--                                                                        -->
<!--                                                 ▒▓              ▓▒     -->
<!-- 02_connect_google_drive.md                     ▒▒ ▓▓▓        ▓▓▓ ▒▒    -->
<!--                                                ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒    -->
<!-- By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█     -->
<!--                                                 ███████░░░░███████     -->
<!-- Created: 2026/12/26 20:57:53 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░    -->
<!-- Updated: 2026/12/26 20:57:55 by Mapache            ▒ ░██  ██░ ▒        -->
<!--                                                       ██████           -->
<!--                                                                        -->
<!-- ********************************************************************** -->

<!-- tags: drive, amulet, oauth, credentials, setup, tutorial -->

# Connecting LESI to Google Drive

To let LESI read, sort, upload, or download files from your Google Drive, you need to connect it once using a **Google Cloud Desktop Key** (stored privately on your computer in `~/.lesi/credentials.json` and never shared with anyone).

## Step 1: Create a Free Google Cloud Project

1. Open [Google Cloud Console](https://console.cloud.google.com/) and sign in with your Google account.
2. Click the project dropdown in the top bar and choose **New Project**.
3. Name it `LESI` and click **Create**.

> **[Screenshot Placeholder — Step 1]**
> Save your screenshot as `docs/faq/images/drive_step1_project.png` and replace this note with:
> `![Create Google Cloud Project](images/drive_step1_project.png)`

## Step 2: Turn On the Google Drive API

1. In the left sidebar, go to **APIs & Services -> Library**.
2. Search for **Google Drive API**.
3. Click **Google Drive API**, then click **Enable**.

> **[Screenshot Placeholder — Step 2]**
> Save your screenshot as `docs/faq/images/drive_step2_enable_api.png` and replace this note with:
> `![Enable Google Drive API](images/drive_step2_enable_api.png)`

## Step 3: Set Up the OAuth Consent Screen

1. Go to **APIs & Services -> OAuth consent screen** (or **Google Auth Platform -> Audience**).
2. Choose **External** and click **Create**.
3. Enter **LESI** as the App Name and your own email for support & developer contact.
4. Under **Test Users**, click **+ Add Users** and add your Gmail address (and your sister's Gmail address if she uses her own account!).

> **[Screenshot Placeholder — Step 3]**
> Save your screenshot as `docs/faq/images/drive_step3_consent.png` and replace this note with:
> `![Add Test Users](images/drive_step3_consent.png)`

## Step 4: Create Your Desktop Client Key

1. Go to **APIs & Services -> Credentials** (or **Clients**).
2. Click **+ Create Credentials -> OAuth client ID**.
3. For Application Type, pick **Desktop app** and name it `LESI Desktop`.
4. Click **Create**. Google will show your **Client ID**, **Client Secret**, and a **Download JSON** button.

> **[Screenshot Placeholder — Step 4]**
> Save your screenshot as `docs/faq/images/drive_step4_client_id.png` and replace this note with:
> `![Download Desktop Credentials JSON](images/drive_step4_client_id.png)`

## Step 5: Awaken the Drive Amulet in LESI

1. Open **Settings** (click the bobbing purple cog in the bottom-right corner of LESI).
2. Scroll to the **Drive Amulet** section.
3. Either click **Import JSON** and choose the file you downloaded, OR paste your **Client ID** and **Client Secret** and click **Save Keys**.
4. Click **Awaken / Test Drive**. Your web browser will open—sign in with Google and approve access.
5. Watch the Amulet turn **minty green-blue**! You are connected!

> **[Screenshot Placeholder — Step 5]**
> Save your screenshot as `docs/faq/images/drive_step5_amulet_connected.png` and replace this note with:
> `![Drive Amulet Connected](images/drive_step5_amulet_connected.png)`

## What the Amulet Colors Mean

- **Pale / Dormant:** No Google Drive keys are saved yet.
- **Fiery Orange-Red:** Keys are missing, expired, or sign-in failed—click **Awaken / Test Drive** to refresh.
- **Minty Green-Blue:** Connected and ready for all Drive transfers!
