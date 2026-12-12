# Connecting Chel to your Google Calendar

Chel only reads your calendar. She never adds, changes or deletes events. You do this once; it takes about 10 minutes.

## 1. A Google Cloud project

1. Open https://console.cloud.google.com and sign in with the Google account whose calendar you want.
2. At the top, click the project list, then **New project**. Name it `Chel`, click **Create**, and pick it.

## 2. Switch on the Calendar API

1. In the search bar at the top, type **Google Calendar API** and open it.
2. Click **Enable**.

## 3. The sign-in screen

1. Menu (☰) → **APIs & Services** → **OAuth consent screen** (it may be called **Google Auth Platform**). Click **Get started**.
2. App name: `Chel`. User support email: your email. Audience: **External**. Contact email: your email. Agree and **Create**.
3. **Data access** → **Add or remove scopes** → tick `.../auth/calendar.readonly` (Google Calendar API, "See and download any calendar you can access") → **Update** → **Save**.
4. **Audience** → **Test users** → **Add users** → your own email → **Save**.

## 4. The client file

1. **Clients** (or **Credentials** → **Create credentials** → **OAuth client ID**).
2. Application type: **Desktop app**. Name: `Chel`. **Create**.
3. Click **Download JSON**. It is a file like `client_secret_….json` in your Downloads.

## 5. In Chel

1. Open her settings (the gear) → **Calendar**.
2. **Choose Google client file…** → pick the file you downloaded. She keeps a copy as `google_client.json` in her folder (not in git).
3. **Sign in with Google**. Your browser opens Google's sign-in. Google will say the app isn't verified: click **Continue** (it is your own app). Allow reading your calendar.
4. The browser says "Chel is signed in. You can close this tab." Her Calendar tab fills within a few seconds.

## The 7 days

While your app's **Publishing status** is **Testing**, Google ends the sign-in after 7 days, and the Calendar page says "Google ended the sign-in. Sign in again." Click **Sign in with Google** again; it takes a few seconds.

Google only lets you switch to **In production** after the **Branding** page has a home page and a privacy policy on a website you own (an "authorized domain"). Chel has no website, so it stays in Testing for now (11 December).

## Signing out

Settings → Calendar → **Sign out**. Chel forgets the sign-in on this PC and tells Google to end it.
