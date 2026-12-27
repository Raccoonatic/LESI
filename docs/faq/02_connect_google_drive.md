<!-- tags: drive, amulet, oauth, credentials, setup, tutorial -->

# Connecting LESI to Google Drive

To let LESI read, sort, upload, or download files from your Google Drive, you need to connect it once using a **Google Cloud Desktop Key** (stored privately on your computer in `~/.lesi/credentials.json` and never shared with anyone).

## Step 1: Create a Free Google Cloud Project

1. Open [Google Cloud Console](https://console.cloud.google.com/) and sign in with your Google account.
2. Click the project dropdown in the top bar and choose **New Project**.
3. Name it `LESI` and click **Create**.



## Step 2: Turn On the Google Drive API

1. In the left sidebar, go to **APIs & Services -> Library**.
2. Then Select your `LESI` project (or create it again, sometimes the first try fails).
3. Search for **Google Drive API**.
4. Click **Google Drive API**, then click **Enable**.



## Step 3: Set Up the OAuth Consent Screen

1. Go to **APIs & Services -> OAuth consent screen**.
2. Choose **Audience** and click **Get started**.
3. Enter **LESI** as the App Name and your own email for support & developer contact.
4. Select **Audience -> External**.
5. Then `Agree` -> `Continue` & `Create`
6. Now go back to **Audience** and under **Test Users**, click **+ Add Users** and add your Gmail address.



## Step 4: Create Your Desktop Client Key

1. Go to **APIs & Services -> Credentials**.
2. Click **+ Create Credentials -> OAuth client ID**.
3. For Application Type, pick **Desktop app** and name it `LESI Desktop`.
4. Click **Create**. Google will show your **Client ID**, **Client Secret**, and a **Download JSON** button.



## Step 5: Awaken the Drive Amulet in LESI

1. Open **Settings** (click the bobbing purple cog in the bottom-right corner of LESI).
2. Scroll to the **Drive Amulet** section.
3. Either click **Import JSON** and choose the file you downloaded, OR paste your **Client ID** and **Client Secret** and click **Save Keys**.
4. Click **Awaken**. Your web browser will open—sign in with Google and approve access.
5. Watch the Amulet turn **minty blue**! You are connected!



## What the Amulet Colors Mean

- **Pale / Dormant:** No Google Drive keys are saved yet.
- **Fiery Orange-Red:** Keys are missing, expired, or sign-in failed—click **Awaken** to refresh.
- **Minty Blue:** Connected and ready for all Drive transfers!
