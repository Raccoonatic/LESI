<!-- tags: drive, google cloud, oauth, credentials, keys, setup, tutorial -->

# Connecting LESI to Google Drive

To let LESI read, sort, upload, or download files from your Google Drive, you need to create a **Google Cloud Desktop Key** once. Your key stays strictly private on your computer in `~/.lesi/credentials.json` and is never shared with anyone.

> Already have your keys or `credentials.json`? Jump straight to the [Drive Amulet Guide](05_drive_amulet.md) to plug them into LESI and sign in.

## Step 1: Create a Free Google Cloud Project

1. Open [Google Cloud Console](https://console.cloud.google.com/) and sign in with your Google account.

![Visual Aid|800](images/FAQ_02_IMG00.png)

2. Click the project dropdown in the top bar and choose **New Project**.

![Visual Aid|800](images/FAQ_02_IMG01.png)

3. Name it `LESI` and click **Create**.

![Visual Aid|400](images/FAQ_02_IMG02.png)

## Step 2: Turn On the Google Drive API

1. In the left sidebar, go to **APIs & Services -> Library**.

![Visual Aid|500](images/FAQ_02_IMG03.png)

2. Select your `LESI` project (or create it again—sometimes the first try fails).

![Visual Aid|900](images/FAQ_02_IMG04.png)

3. Search for **Google Drive API**.

![Visual Aid|900](images/FAQ_02_IMG05.png)

4. Click **Google Drive API**, then click **Enable**.

![Visual Aid|550](images/FAQ_02_IMG06.png)
![Visual Aid|320](images/FAQ_02_IMG07.png)

## Step 3: Set Up the OAuth Consent Screen

1. Go to **APIs & Services -> OAuth consent screen**.

![Visual Aid|500](images/FAQ_02_IMG08.png)

2. Choose **Audience** and click **Get started**.

![Visual Aid|900](images/FAQ_02_IMG09.png)

3. Enter **LESI** as the App Name and your own email for support & developer contact.

![Visual Aid|400](images/FAQ_02_IMG10.png)
![Visual Aid|400](images/FAQ_02_IMG12.png)

4. Select **Audience -> External**.

![Visual Aid|400](images/FAQ_02_IMG11.png)

5. Click **Agree**, then **Continue** and **Create**.

![Visual Aid|400](images/FAQ_02_IMG13.png)

6. Go back to **Audience**, scroll to **Test Users**, click **+ Add Users**, and add your Gmail address.

![Visual Aid|600](images/FAQ_02_IMG14.png)

## Step 4: Create Your Desktop Client Key

1. Go to **APIs & Services -> Credentials**.

![Visual Aid|500](images/FAQ_02_IMG15.png)

2. Click **+ Create Credentials -> OAuth client ID**.

![Visual Aid|700](images/FAQ_02_IMG16.png)

3. For Application Type, pick **Desktop app** and name it `LESI Desktop`.

![Visual Aid|600](images/FAQ_02_IMG17.png)

4. Click **Create**. Google will show your **Client ID**, **Client Secret**, and a **Download JSON** button. Download the JSON file (or keep the Client ID and Secret handy).

![Visual Aid|600](images/FAQ_02_IMG18.png)

## Next Step: Awaken the Drive Amulet

Your Google Cloud keys are ready! Head over to the [Drive Amulet Guide](05_drive_amulet.md) to enter your keys into LESI and connect your account.
