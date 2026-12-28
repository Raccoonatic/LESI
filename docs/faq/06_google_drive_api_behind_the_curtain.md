<!-- tags: api, google drive, oauth, credentials, token, privacy, behind the scenes -->

# Google Drive API: What Happens Behind the Curtain

If you've ever wondered why you have to set up a Google Cloud project just to organize photos in Drive, here is what the **Google Drive API** actually is and what happens behind the scenes when you awaken the **Drive Amulet**.

## What Is the Google Drive API?

Normally, you interact with Google Drive by clicking buttons in a web browser. An **API (Application Programming Interface)** is simply a secure back door that lets a desktop program like LESI ask Google Drive to do those same tasks automatically—list files in a folder, read photo timestamps, create year/month folders, copy or upload files, and send originals to Drive Trash.

## Why Can't LESI Just Log In With Your Email & Password?

Google strictly forbids third-party apps from asking for your raw Google password. Instead, Google uses **OAuth 2.0**, which splits access into two separate pieces stored privately on your computer (inside `C:\Users\<YourName>\.lesi\` on Windows or `~/.lesi/` on Linux):

- **`credentials.json` (The App Pass):** Tells Google *"This request is coming from your personal copy of LESI."* Because LESI is a private gift app with no company servers behind it, you generate this free pass in your own Google Cloud Console.
- **`token.json` (Your Signed Permission Slip):** Created automatically when you click **Allow** in your browser. It lets LESI stay signed in without asking you to log in every time, and automatically refreshes itself in the background when it gets old.

## What Happens When You Click "Awaken / Test Drive"

1. LESI reads your `credentials.json` and opens a temporary local listener on your own computer (`http://localhost`).
2. Your browser opens Google's official login page directly—LESI never sees your password.
3. Once you click **Allow**, Google hands a temporary approval code directly to LESI on your PC, which exchanges it for `token.json`.
4. LESI makes a quick read-only call to Google Drive to confirm your account name and turns the Amulet **minty green-blue**.

## Complete Privacy

There is **no middleman server**. Every API call goes straight from your computer to Google's official servers using encrypted HTTPS, and your keys never leave your machine.
