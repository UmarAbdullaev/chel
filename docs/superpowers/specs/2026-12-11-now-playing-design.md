# Now playing: design

11 December 2026. The first of the new tools from "The upgrade" in `docs/PLAN.md`. Talked through with Umar the same day.

## Why

Chel becomes a tool and assistant for everyone, not only someone to talk to (decided 10 December). Now playing is the first tool, and it brings the base the next ones need: tabs when she opens. Nobody else's island can also *talk* about the song, so she knows what plays when you ask.

## What you see

**Nothing plays:** she looks exactly as now. No tab row, no icon.

**Closed, music plays:** small bars next to her eyes, moving while it plays (Umar's idea: things that last keep an icon next to her eyes). When the song changes, its name ("Blinding Lights · The Weeknd") shows there for a few seconds, then folds back into the bars. Paused: the bars stand still, and go after a while. A running timer stays where it is now and comes first; the bars sit after it.

```
 ( o o  ▂▅▃ )                    music plays
 ( o o  Blinding Lights · The Weeknd )   a new song, for a few seconds
 ( o o  ◔ 4:05  ▂▅▃ )            a timer and music
```

**Open:** when something is in a player, a row of tabs sits on top: icons, the open one named. Two for now: Chel and Music. The input, Nap and the gear stay at the bottom of every tab, so you can talk to her from any tab.

```
 [ Chel ]  ♪            (Music tab closed)
 ┌──────┐ Blinding Lights
 │cover │ The Weeknd · Spotify
 └──────┘ 1:04 ━━━━━━━━━━━──────── -2:16
              ⏮     ⏸     ⏭
 [ Type to Chel              ] [Nap] [⚙]
```

The Music tab: cover, title, artist and the app, a progress bar you click to jump, ⏮ ⏯ ⏭.

**Settings window:** a new page, Music, with one switch: "Show what's playing" (on). Off: no tab, no bars, and she isn't told the song.

## What she knows

With each message she gets one more line in her hidden note, in the "Info about environment" part, which already says "Only mention environment info if they ask or if it's relevant". Only when a player has a song and the switch is on. **Umar has to approve this wording:**

- Playing: `Playing now: "Blinding Lights" by The Weeknd, in Spotify, at 1:04 of 3:20.`
- Paused: `Paused: "Blinding Lights" by The Weeknd, in Spotify, at 1:04 of 3:20.`
- Without an artist the "by ..." part goes; without a length the "at ..." part goes.

Her instructions (`PROMPT`) don't change: "pause or skip music" is already there, and "skip it", "louder" already work through `hands.py`.

## Goals, non-goals, anti-goals

Goals: the song, cover, progress and buttons, from any player Windows knows (Spotify, browsers, Media Player); bars and the song name next to her eyes; "what's this song?" answered right.

Not now (they go under "Suggestions to review at the end"): bars that follow the real sound (needs one more package and a sound stream all the time; fake for now, Umar's call), music quieter while she listens or talks, choosing between two players (she uses the one Windows calls current), lyrics.

Anti-goals, a failure even if it works:
- Her island looks or acts any different when no music plays.
- She talks about the song when you didn't ask.
- Her answers get slower: the note uses what was read last, it never waits for the player.
- The song keeps her out while she is shy: only a new song brings her out, for those few seconds.

## Approaches

**Reading the song.** A: more raw `ctypes` calls, like `hands.py` does for pause and skip. No package, but the cover needs Windows' stream objects by hand, and fiddly code is where bugs hide. **B, picked:** the official `winrt` packages (`winrt-runtime`, `winrt-Windows.Media.Control`, `winrt-Windows.Foundation`, `winrt-Windows.Foundation.Collections`, `winrt-Windows.Storage.Streams`, plus `typing_extensions`). Measured 11 December: 1.2 MB on disk, 13 ms to load, about 12 MB of memory, 21 MB after the first read (mostly Windows' own media part, which pause and skip already load). Not yet measured: reading a song and its cover, because nothing played.

**Bars.** Real ones need to record what the PC plays (`sounddevice` can't, checked). Faked, Umar's call.

**Where the Music view goes.** **Tabs, picked** (Umar: "A"), because four more tools are coming. Not: above the input in the talk view, which gets crowded with the next tool.

## How it is built (calls made in the conversation, and mine)

- `music.py`: reads the player in its own thread, with its own asyncio loop, about once a second. It keeps the last state for everyone else: app name, title, artist, playing or not, position, length, when it was read, and the cover (read only when the song changes). Also play/pause, previous, next and jump, through the same Windows session. Nothing she starts, so `leash.py` isn't involved.
- Tabs: `window.py` gets a tab row and keeps the input row at the bottom of the panel. `talk.py` keeps her words. Each tab is a view with `wanted_height(napping)` and `move_on(dt)`, as now. My calls: the tab row shows only with more than one tab; she opens on the tab you used last; when she starts listening or thinking, the panel goes to the Chel tab, so you see her words; when the player closes while the Music tab is open, it goes back to Chel.
- `music_view.py`: the Music tab.
- Next to her eyes: like `ticking.py` does for timers, in a new file for the bars and the song name. The timer comes first.
- `settings.py`: `"music": True`. A Music page in the settings window.
- Her note: `feelings.note()` gets the line through `music.py`.
- Numbers at the top of their files: how often she reads the player, how long the song name shows, how long paused bars stay.

## Tests

- A plain script for `music.py` that turns a fake player state into the note line and the tab's times ("1:04", "-2:16"), without Windows.
- Reading a real song: a script you run while something plays, that prints what she read and how long it took.
- The window tests (`tests/test_windows.py`) with a fake player: the tab row is there only with music, the buttons call `music.py`, the moments test still passes.
- Her answers, only with Chel, on the 4B and LFM3: a replay of "What's this song?", "Who sings this?", "How long is left of this song?" and a few messages that aren't about music, each with the note. Right means she names the song when asked, and doesn't mention it when not.

## Left to the builder

The tab icons (Segoe Fluent Icons, like the gear), the exact sizes and colours (black, colour only in text and icons, like the rest), how the app id turns into a name ("Spotify", "Chrome"), and what the Music tab shows while the cover is missing (a music note).
