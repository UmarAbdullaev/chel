# Calendar: design

11 December 2026. Part of the upgrade's small tools (docs/PLAN.md, "The upgrade"). Order Umar picked: calendar, system monitor, shelf, clipboard history. This is only the calendar.

## Why

Chel becomes an assistant for everything. Umar wants one place on the island where he sees what's coming: his Google Calendar and her own reminders together, at a glance, without opening a browser. The reference is HeyyCzer's "Clock & calendar" tab (docs/upgrade/refs/heyyczer/calendar.png): a big clock and a month grid, no events. Copy the idea, never the code (GPL).

## What Umar decided

- Her own reminders and his Google Calendar, both in the tab.
- A real Google sign-in, right away (not a calendar link).
- She only **reads** his calendar. She never adds, changes or deletes events. "Remind me…" stays her own reminder (alarms.py). Adding is on the later list.
- Google first. Outlook is on the later list.
- The clock must not take much space (not the reference's big clock).
- The sign-in is her own small code, no new packages.

## Goals

- A Calendar tab: a small clock line, the month with dots on days that have something, and the next things coming.
- Her reminders and alarms (alarms.py) and his Google events, mixed in time order.
- An event starting soon shows next to her eyes, like a running timer.
- "What's on today?" works: her note gets today's and tomorrow's events when the message is about plans.
- Works offline with what she read last.

## Non-goals

- Adding, moving or deleting events in Google. Accepting invites.
- Outlook, iCloud or any other calendar.
- Her reading events out loud by herself, or a sound before an event. Her reminders already ring.
- Event details beyond title, time and place (no descriptions, no guest lists, no attachments).

## Anti-goals

- Chel's sign-in to Google is ever stored in a plain file, shown, or written in her log.
- An event's title or place ends up in her log.
- She asks for more than read access to the calendar.
- A dead or expired sign-in makes noise every few seconds, or breaks the island.
- New Python packages (requirements.txt stays as it is).

## Approaches

1. **Her own small code (picked by Umar).** Google's sign-in page opens in his browser; Google sends him back to `http://127.0.0.1:<free port>/` where her small server takes the code (OAuth "loopback" flow for installed apps, with PKCE). She talks to Google's Calendar web address with urllib. The refresh token goes into Windows' Credential Manager through ctypes (CredWriteW / CredReadW / CredDeleteW), like her other Windows calls. No new packages; about a few hundred lines, all with tests.
2. Google's Python libraries (google-auth-oauthlib, google-api-python-client) plus `keyring`. Less own code, but 4 to 6 new packages to ship. Not picked: "easy to ship" and her packages are already large.
3. A private iCal link instead of a sign-in. Simplest, but Umar wanted the real sign-in. Not picked.

## How it works

### Setup, once (Umar does this; Chel never creates accounts)

1. In Google Cloud Console, a project "Chel", the Google Calendar API switched on.
2. OAuth consent screen: External, app name Chel, his email as test user. Scope `https://www.googleapis.com/auth/calendar.readonly`.
3. Credentials: OAuth client ID of type "Desktop app". Download its JSON.
4. Chel's settings, Calendar page: "Choose Google client file…" picks that JSON. Chel copies it to `google_client.json` in her folder (git-ignored). Then "Sign in with Google".
5. While the app is in "Testing", Google ends the sign-in after 7 days. Publishing it ("In production") stops that; the sign-in page then warns "Google hasn't verified this app", which is fine for himself. The page says this in one line. A step-by-step text with these steps goes in `docs/google-calendar-setup.md`.

The client file of a desktop app is not a real secret (Google says so for installed apps), but it is still git-ignored, since it belongs to Umar's project.

### Sign-in (`google_signin.py`)

- PKCE (S256), a random `state`, a one-shot server on 127.0.0.1 with a free port, the browser opened with `os.startfile` / `webbrowser`. Waits at most 5 minutes, then gives up quietly.
- The page in the browser after the redirect says "Chel is signed in. You can close this tab." (or what went wrong).
- The refresh token goes to Credential Manager under the name `Chel/Google`. The access token stays in memory and is refreshed when it is within a minute of expiring.
- "Sign out" deletes the stored token and asks Google to revoke it.
- If Google says the token is no longer good (`invalid_grant`, e.g. the 7 days), she forgets it, the page and the tab show "Sign in again", and her log gets one line. Nothing else.

### Reading the calendar (`google_calendar.py`)

- In its own thread, like music.py and claude.py. Every 10 minutes, and right away after sign-in, after waking from sleep (the PC's), and when you move to a month not yet read.
- Which calendars: the ones ticked in his Google Calendar (calendarList, `selected`), so birthdays and holidays come as he sees them.
- Events from the first day of last month to the last day of next month, `singleEvents=true` (repeating events as single ones), `orderBy=startTime`. Kept: title, start, end, all-day or not, place, calendar colour.
- Times are turned into this PC's time. All-day events have no time.
- Cancelled events and ones he declined are left out.
- What she read last is kept in `calendar.json` (git-ignored), so the tab shows it offline and after a restart, marked "as of 14:20" when older than 30 minutes.
- No internet: she keeps what she has and tries again at the next 10 minutes. One log line per kind of problem, not per try (like claude.py after the review).

### Her reminders

alarms.py stays as it is. The tab reads `alarms.alarms` (kind `alarm` and `remind`, with `at`). Timers are not in the calendar (they are in the timer next to her eyes already).

### The Calendar tab (`calendar_view.py`)

308 px wide, like the other tabs. From top to bottom:

```
 14:32  Thursday 11 December · Week 50          (one line, 14 px, the time bold)

 December 2026                          ‹   ›
  M   T   W   T   F   S   S
  1   2   3   4   5   6   7
  8   9  10 [11] 12  13  14              [11] = today, filled
 15• 16  17  18  19• 20  21              • = something that day
 ...

 Today
  15:00  Standup                    (Google colour bar)
  18:30  Call mum                   (her reminder: a bell)
 Tomorrow
  All day  Barber shop opening
  10:00  Dentist
```

- Weeks start on Monday (Windows' setting is a later idea). Week numbers are ISO.
- Clicking a day shows that day's list instead of "Today / Tomorrow"; clicking it again, or the next tick after 1 minute away, goes back.
- At most 6 lines in the list, then "+3 more".
- Without a sign-in: the list shows only her reminders, and one quiet line "Connect Google Calendar in settings".
- The tab is always there while the "Calendar" switch is on (it isn't tied to something happening, unlike Music and Claude). So the tab row now always shows when she is open: Umar chose this (11 December), knowing her resting look changes. Order: Chel, Music, Claude, Calendar. Chel stays the tab that opens first.

### Next to her eyes (`calendaring.py`, in `beside.Row`)

- From 15 minutes before an event until it starts: a calendar icon and "Standup · 8 min". Then "Standup · now" for 5 minutes.
- Not for all-day events. Her own reminders don't show here: they ring.
- Lasting, like the music (not a one-off). The order in the row: timer, Claude, calendar, music, alerts.
- Two events at once: the sooner one.

### What she knows (`feelings.note`) — the builder's call, after the review

- She already has two plan notes: `alarms.running()` (her timers, alarms and reminders) and `events.py` (events you told her about, also for a named day). Both fire on `events.PLANS` ("calendar", "schedule", "my plans", "what do I have", "coming up", ...). The Google line uses **the same** `events.PLANS` and the same day finding (`events.find_day`), so one message brings all three together.
- The Google line has **only Google events**. Her reminders keep coming from `alarms.running()`, so nothing is said twice.
- Asked about a day ("what do I have on Friday?"): that day's Google events, for any day she has read. Asked without a day: today (from now on) and tomorrow. At most 8 events, then "and 3 more".
- Shape: `Google Calendar: today 15:00 Standup, 18:30 Gym; tomorrow all day Barber shop opening, 10:00 Dentist.` Nothing planned: `Google Calendar: nothing today or tomorrow.` Not signed in: no line.
- Titles come from whoever invites him, so each is put on one line and cut at 60 letters, like `music.line` does with song titles.
- Tested with the 2B and the 4B the same way as the song, battery and Claude tests (`tests/test_calendar_answers.py`, 6 questions about plans and 6 other messages, 2 seeds).

### Which events count — the builder's call, after the review

- "Today" in the tab and in the note: events that haven't ended yet. One that is running now shows "now" instead of its time. Ended ones leave the list.
- An event over several days (a trip, or one past midnight) gets a dot on every day it covers and is in each of those days' lists, with "all day" or "until 02:00" as its time.
- Next to her eyes: the next event starting within 15 minutes ("Standup · 8 min") wins. If none is coming, one that started less than 5 minutes ago shows "Standup · now". Longer events don't stay there after those 5 minutes.
- A clicked day stays shown until you click it again, switch tabs, or the island closes.

### Months she hasn't read — the builder's call, after the review

- `calendar.json` keeps only the usual range (last month to next month) and is rewritten each time.
- Months further away are read when you move to them and kept in memory only, until she quits.
- Such a month without internet shows its grid without dots and one line: "Not read yet: no internet."
- The PC waking from sleep is noticed as a jump in the clock (more than 2 minutes between two checks), and she reads again then.
- `calendar.json` and `google_client.json` are added to `.gitignore` one by one, like the others.
- The event's place is kept for the tab: shown under the title in a clicked day's list, faint. Not in her note.

### Settings (`calendar_page.py`)

A "Calendar" page:
- Show the calendar (switch, on).
- Next to her eyes (switch, on).
- Google: "Choose Google client file…", then "Sign in with Google" / "Signed in as <email>" with "Sign out". The email is the id of his primary calendar in the calendar list, so no extra permission is asked for it.
- One line about the 7-day sign-out while the Google app is in testing.

## Left to the builder

- Exact sizes, fonts and colours, matching the Claude and Music tabs.
- The calendar icon (Segoe Fluent Icons has one).
- How the one-shot server is made (http.server in a thread is fine).
- Test setup: a fake Google (a local server or monkeypatched urllib) for sign-in, refresh and reading; nothing in the tests may reach Google or Credential Manager's real `Chel/Google` entry.

## Hand check (Umar, after it's built)

- The setup steps work as written in docs/google-calendar-setup.md.
- Sign in, see the events; sign out; the browser tab's words.
- An event 15 minutes ahead shows next to her eyes.
- "What's on today?" answer.
- Offline: the tab still shows events with "as of …".
