# Small alerts and the Claude Code panel: design

11 December 2026. The next two tools from "The upgrade" in `docs/PLAN.md`, after Now playing. Talked through with Umar the
same day. Status: approved by Umar ("count it approved"), 11 December.

## Why

Chel becomes a tool and assistant for everyone, not only someone to talk to (decided 10 December). Small alerts are for
everyone: what the laptop is doing, shown in the small room next to her eyes that the timer and the music already use.
The Claude Code panel is for people who code: what each Claude Code session on the PC is doing, and she says out loud when
one is done or needs you. No other island has a voice, so that part is hers alone.

## What you see

### Small alerts

Small, next to her eyes, like the timer and the music bars. No tab: there is nothing to open.

```
 ( o o  ▮ 18% )       battery under 20%: stays until you plug in. Warm colour; red, and sleepy eyes, under 10%
 ( o o  ⚡ 64% )       plugged in: a green bolt and a happy look, 3 s
 ( o o  🎧 AirPods )   the sound moves to headphones: she glances at them, 3 s
 ( o o  🔊 62 )        the volume changes, by you or by her: 2 s
```

- The battery icon fills as the battery does, and its number is always next to it, so it never depends on colour alone
  (Umar's idea, 10 December). Colours: green while charging, warm under 20%, red under 10%, light blue otherwise.
- Headphones: any new sound output, Bluetooth or cable, with its name as Windows says it. No battery level of the
  headphones (my call: hard to read, not checked).
- On a PC without a battery (Umar's PC) only the volume and the headphones ever show.
- The volume: when you use the keys, Windows shows its own popup as well. When she changes it, Windows shows nothing, so
  hers is the only one (my call to keep both; to check while building that setting the volume her way shows no popup).

### The Claude Code panel (Umar: "watch only")

Closed:
```
 ( o o  ⌘ )                                   a session works: a small icon, for as long as it works
 ( o o  Claude needs you · Next upgrade plan item )   until it doesn't wait any more
 ( o o  Done · Barber queue booking logic )   4 s
```

Open, a new tab "Claude", only while Claude Code has a session open:
```
 [ Chel ]  [ ⌘ Claude ]
 ● Next upgrade plan item       needs you
   chel · 2 min
 ◌ Barber queue booking logic   working
   divanda · 14 min
 ✓ Instagram ad boost           done
   divanda · 1 h
 5 h: 62% · resets 18:00 · Week: 30%      only when "Plan limits" is on
 [ Type to Chel              ] [☾] [⚙]
```

- Waiting ones first, then working ones, then the rest, the newest first. The second line: the project folder's name, and
  how long it is in that state.
- Clicking a session brings its window to the front: the Claude app for desktop sessions (not checked whether it can open
  that exact session), the terminal for terminal sessions.
- The icon is a plain Windows icon (Segoe Fluent), not Claude's logo, which is Anthropic's.

### What she says (Umar: "Yes, out loud")

Fixed sentences, not written by her AI, so they are instant and always right:
- "Claude is done with Barber queue booking logic."
- "Claude needs you in Next upgrade plan item."
- More at once become one sentence: "Claude is done with Barber queue booking logic and Instagram ad boost."

Only when you aren't already looking at that Claude window, not in a fullscreen game, and only while she is awake. While
she listens, thinks or talks, it waits until she is done, and goes if it waited too long. Without a voice (speech "none")
the words only show on the island. While she naps nothing is said; the island still shows it.

### What she knows

"How much battery have I got?": like the song, one line in her note, only when your message is about the battery (words
like battery, charge, charging, plugged, power), only on a PC with a battery. **Umar has to approve this wording:**
`Battery: 64%, charging.` / `Battery: 18%, not charging.`

She is not told about Claude sessions in her note (not now: see "Not now").

### Settings window

- A new page **Alerts**: a switch for each of the four (Battery, Charger, Headphones, Volume), all on.
- A new page **Claude Code**: "Show Claude Code" (on), "Say it out loud" (on), "Plan limits" (off). When Claude Code isn't
  on the PC, the page says so and the switches are greyed out.

## Plan limits (Umar: "we could make it optional")

Off at first. Not through your Claude login: Anthropic's rules say other apps "may not collect, store, or intermediate
Claude.ai credentials or session tokens" (code.claude.com/docs/en/legal-and-compliance). Instead, Claude Code gives its
status line `rate_limits.five_hour` and `rate_limits.seven_day`, each with `used_percentage` and `resets_at`
(code.claude.com/docs/en/statusline). Only for Pro, Max and Ultra, and only after the first answer in a session.

When you switch it on, Chel puts a small script of her own in front of the status line that is there (on Umar's PC:
the one from the Cognee Memory plugin). Her script saves the limits for her, then runs the old status line with the same
input and prints what it prints, so the status line looks as before. Switching it off puts the old one back exactly.

**To check before building this part:** whether the Claude desktop app runs status lines at all. If it doesn't, the
limits only change while Claude Code runs in a terminal; the switch's description must say so. If neither works on
Umar's PC, this part is dropped and noted in the plan.

## Goals, non-goals, anti-goals

Goals: the four alerts, with her face reacting; the Claude tab and the line next to her eyes; her saying when a session is
done or needs you; plan limits as a switch; "how much battery have I got?" answered right.

Not now (they go under "Suggestions to review at the end"): Allow / Deny on the island (needs hooks in Claude Code's
settings); Claude sessions in her note ("is Claude done?"); tokens used today and this week; the battery of headphones;
alerts for CPU or memory (that is the system monitor, a later tool).

Anti-goals, a failure even if it works:
- Her island looks or acts any different when nothing happens: no battery, no change, no Claude Code.
- She talks when she shouldn't: in a game, over herself, while you are in the Claude window, or about something old
  after she starts (only changes she saw happen count, never the state she found when she started).
- Her answers or the island get slower: reading the alerts and the session files never waits on the island's drawing.
- Chel touches Claude Code's settings when you didn't switch on "Plan limits", or leaves them changed after you switch
  it off.
- A session's work shows on the island: only its name, folder and state, never what it says or does.

## Approaches

**How she learns what Claude sessions do.**
- **A, picked** (Umar: "whatever is best"): read Claude Code's own files. Claude Code keeps one small file per open session
  in `~/.claude/sessions/<pid>.json` with `name`, `cwd`, `status` ("busy", "idle", "waiting", with `waitingFor`),
  `statusUpdatedAt` and `entrypoint` ("claude-desktop" or a terminal). Seen on Umar's PC, version 2.1.335. Nothing in
  Claude Code changes, and it covers the desktop app and the terminal alike. Not an official feature: an update may change
  it; then the Claude tab doesn't show, and she writes it in her log once.
- B: hooks in Claude Code's settings that tell her when a session stops or needs you. Official, but Chel would change
  Claude Code's settings on every PC she is installed on, sessions open before she started wouldn't show, and it isn't
  known whether the desktop app runs those hooks.

**How she reads the alerts.**
- **Picked:** small Windows calls in a thread of their own, a few times a second, through the same `ctypes` code `hands.py`
  already uses for the volume. No new package.
- Not: Windows' callbacks for each change (instant, but each needs a Windows object built by hand in `ctypes`, where bugs
  hide), or more `winrt` packages (more to install for what a few calls already give).

**Next to her eyes.**
- **Picked:** one shared row for the things that last, at most three, instead of a special case for each in `island.py`.
  The timer and the music move into it. Two more special cases the way they are wired now would make `island.py` hard to
  follow.

## How it is built (calls made in the conversation, and mine)

- `alerts.py`: reads the battery (`GetSystemPowerStatus`), the volume and mute, and the sound output's id and name, in its
  own thread. Keeps the last state and what changed when, for everyone else to read without waiting. Its numbers at the
  top: how often it reads, how long each alert shows, the battery levels (20, 10).
- `claude.py`: reads `~/.claude/sessions/*.json` once a second in its own thread. Skips files whose process is gone and files
  it can't read. Keeps the list of sessions, and the news: a session that went from working to idle is "done", one that
  went to "waiting" "needs you". Nothing is news on the first read after she starts.
- The row next to her eyes: a new file for it. Each thing in it has `width()`, `draw()`, `text()` and whether it brings her
  out while she is shy, like `ticking.Look` and `playing.Look` now. Order: a running timer, Claude, the music, the battery.
  At most three. A one-off (plugged in, headphones, volume, Claude done, Claude needs you) takes the row for its seconds;
  the lasting ones come back after. A timer that rings or a reminder still has her body alone, as now. One-offs bring her
  out while she is shy, for their seconds; lasting icons don't keep her out (like the bars). "Claude needs you" outranks the
  one-off alerts, as in the research (`docs/upgrade/research.html`, "Who wins").
- Her face: under 10% and resting, the sleepy look; plugged in, happy for a moment; headphones, a glance toward the icon.
  The volume and Claude: nothing.
- `claude_view.py`: the Claude tab. `tabs.NAMES` and `window.tabs_now()` get it, after Music.
- Clicking a session: bring the window forward that runs it. For desktop sessions the Claude app's window; for terminal
  sessions the window of the terminal that runs its process.
- Speaking: `chel.py` gets a new wish, ("announce", words), and says them with her voice the way `tell()` does, only while
  awake. The checks for "you are in that Claude window", fullscreen, and the switch happen when the news comes.
- Plan limits: a small script in `code/` that Claude Code runs as its status line, see "Plan limits". Chel remembers the old
  status line in `settings.json` to put it back.
- `settings.py`: the new switches, on the pages Alerts and Claude Code (`PAGE`). `alerts_page.py` and `claude_page.py`, and
  their names and icons in `settings_window.NAMES`.
- Her note: `feelings.note()` gets the battery line through `alerts.py`, only when asked.
- The log: each alert and each session's change of state, with the session's name. Never anything from inside a session.

## Tests

- A plain script for `alerts.py` and the row: fake battery, volume and output states turn into what shows, the face
  reactions and the note line, without Windows.
- A plain script for `claude.py`: fake session files in a temporary folder: the order in the tab, "done" and "needs you",
  nothing on the first read, a dead process skipped, a broken file ignored, two at once in one sentence.
- The status line script: fake input gives the limits file, and the old status line's output comes out unchanged.
  Switching on and off leaves Claude Code's settings file exactly as it was.
- Reading for real: a script that prints what she reads of the battery, volume, output and sessions, and how long it took.
- `tests/test_windows.py`: the Claude tab only while sessions are open; at most three things next to her eyes; the moments
  test still passes.
- Her answers, only with Chel, on the 4B and LFM3, like `tests/test_song.py`: battery questions answered right, other
  messages without the battery.
- Every new look drawn off screen and shown to Umar as a picture, as for the redesign. Then his hand check, a list in the plan.

## To check while building

- Whether the session files say "waiting" for the desktop app's permission questions (only "busy" and "idle" were seen).
  If not, "needs you" only works for terminal sessions; the plan notes it.
- Whether the Claude desktop app runs status lines (see "Plan limits").
- Whether setting the volume her way shows Windows' popup.

## Calls made after the reviewer's questions (mine, check these)

- "Claude needs you" shows its words for 6 seconds and brings her out while she is shy, then folds into a lasting icon
  (with a warm dot), first in the row, sharing it with the timer and the music. It doesn't keep her out after those seconds.
  Like the music, it only shows while she rests.
- The battery shows only under 20% while not charging (lasting), and for 3 s when you plug in (one-off), then goes, also
  below 20%. Nothing at 20% or more, nothing when you unplug. "Light blue" isn't used.
- In the Claude tab, an idle session says "idle", with the time since Claude Code says it changed. "done" (with ✓) only
  for sessions she saw finish since she started. For her voice, every change from working to idle counts as done, also
  one you stopped with Esc (the files don't tell them apart). Waiting to working (you answered) is no news.

## Left to the builder

The icons (Segoe Fluent), exact sizes, colours and timings after looking at the pictures; how the foreground window is
matched to a session; how the row next to her eyes is split into classes; how many sessions the tab shows before "+2 more".
