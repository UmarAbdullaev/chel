# Now Playing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** She shows and knows what plays: tabs when she opens with a Music tab, bars and the song name next to her eyes, a Music settings page, and one line about the song in her note.

**Architecture:** `music.py` reads Windows' current media session with the `winrt` packages, in its own thread with its own asyncio loop, about once a second, and keeps the last state (`music.now()`). Everyone else only reads that state: the island (`playing.py` draws bars and the song name next to her eyes, after a timer), the Music tab (`music_view.py`), and her note (`feelings.note()` adds `music.line()`). The island's panel becomes: tab row (only with two or more tabs), the open tab's view, and the input row, which moves out of `talk.py` into `window.py` so it is under every tab.

**Tech Stack:** Python 3.12, PySide6, `winrt-runtime` 4.2.1 and `winrt-Windows.Media.Control`, `-Foundation`, `-Foundation.Collections`, `-Storage.Streams` 10.0.28000.2957.

**Spec:** `docs/superpowers/specs/2026-12-11-now-playing-design.md` (approved by Umar, 11 December).

## Global Constraints

- Only Chel. Test her answers only with Chel, on the 4B and LFM3.
- Her note line, exactly as approved: `Playing now: "{title}" by {artist}, in {app}, at {1:04} of {3:20}.` and `Paused: ...` the same. No artist: drop ` by {artist}`. No length: drop `, at ... of ...`. Nothing else in her instructions changes.
- Nothing changes when no player has a song: no tab row, no bars, no note line. The same when the "music" setting is off.
- The note never waits for the player: it uses the state read last.
- Numbers at the top of their file with a short explanation, in the project's style.
- Never copy code from HeyyCzer/windows-dynamic-island (GPL v3).
- Tests are plain scripts (`.venv\Scripts\python.exe tests\<file>.py`), never touch her real files, window tests run offscreen with `QT_QPA_FONTDIR=C:/Windows/Fonts`.
- Don't use Umar's screen or mouse; don't start Chel on his screen. Hand checks are his: list them at the end.
- Close nothing of his; Chel must be closed before `tests\test_session.py`. Runs over a minute get `tests\progress_view.ps1` in a Terminal tab.
- One commit per task, message as given, ending with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. No push.

## Review Focus

1. **No player at all, or a player with no title** (a paused YouTube tab before it loads): no tab, no bars, no note line, no error in the log.
2. **The player closes while the Music tab is open**: the panel goes back to Chel, with no crash from a view that lost its song.
3. **Windows refuses or `winrt` is missing**: she still starts and works, without music (the import is guarded; the reading thread logs one line and stops).
4. **A song with odd text** (emoji, very long titles, a letter the console can't show): the island shortens it, the log doesn't break (see the 11 December crash in PLAN.md).
5. **She isn't asked about music**: she doesn't mention it (the replay counts this).

---

### Task 1: Reading the song

Commit: `Now playing 1: reading the song`

**Files:** Create `code/music.py`, `tests/test_music.py`, `tests/try_music.py`. Modify `requirements.txt`, `code/chel.py` (start the reading thread in `main()`).

**Interfaces (produced):**
- `Song` (dataclass): `app: str`, `title: str`, `artist: str`, `playing: bool`, `position: float` (s), `length: float` (s, 0 = unknown), `read_at: float` (`time.monotonic()`), `cover: bytes` (b"" = none), `changed_at: float` (monotonic, when this title/artist first showed).
- `music.now() -> Song | None`: the last state, `None` when no player has a title, or the setting is off. `position` is moved on by the time since `read_at` while playing, capped at `length`.
- `music.line(song: Song | None) -> str`: the note line, `""` for None.
- `music.clock(seconds: float) -> str`: "1:04", "1:02:03" over an hour.
- `music.control(what: str) -> None`: "toggle", "previous", "next"; `music.jump(seconds: float) -> None`. Both hand the call to the reading thread and return at once.
- `music.start() -> None`: starts the thread once. `music.EVERY = 1.0` (seconds between reads).
- `music.app_name(app_id: str) -> str`: "Spotify.exe" → "Spotify", "SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify" → "Spotify", "Chrome" → "Chrome", "MSEdge" → "Edge", "Microsoft.ZuneMusic_8wekyb3d8bbwe!Microsoft.ZuneMusic" → "Media Player".

- [ ] **Step 1:** `tests/test_music.py` (no Windows calls): `line()` for playing, paused, no artist, no length, `None`; `clock(64) == "1:04"`, `clock(3723) == "1:02:03"`; `app_name` cases above; `now()` moves position on while playing and not while paused (set `music.last` and `read_at` by hand).
- [ ] **Step 2:** Run it, see it fail (`ModuleNotFoundError: music`).
- [ ] **Step 3:** Add the six packages with exact versions to `requirements.txt`; install into `.venv`. Write `music.py`; the `winrt` import is guarded (`music.works = False`, one log line). Start it from `chel.main()`.
- [ ] **Step 4:** `tests/test_music.py` passes; all other tests pass.
- [ ] **Step 5:** `tests/try_music.py`: prints `now()` every second for 10 s and the time of each read and of the cover. For Umar to run while a song plays.
- [ ] **Step 6:** Commit.

### Task 2: Tabs and the Music tab

Commit: `Now playing 2: tabs and the Music tab`

**Files:** Create `code/music_view.py`. Modify `code/talk.py` (only her words), `code/window.py` (tab row, input row at the bottom, which tab), `code/acting.py` (go to Chel on listening/thinking), `tests/test_windows.py`.

**Interfaces:**
- Consumes `music.now()`, `music.control()`, `music.jump()`, `music.clock()`.
- `MusicView(QWidget)`: `wanted_height(napping) -> int`, `move_on(dt) -> None` (reads `music.now()`, updates cover only when `changed_at` changes), `there() -> bool` (a song is there).
- `Window.views` becomes ordered: `{"talk": Talk, "music": MusicView}`; `Window.tabs() -> list[str]`: the views to show now ("music" only when `there()`); `Window.show_tab(name)`. The tab row is hidden with one tab. `Window.view` falls back to "talk" when its view isn't there.
- The input row (`input`, Nap, gear) moves to `window.py` as `Window.bottom` with `Window.input`, `Window.nap`; `Talk.asleep()` moves with it as `Window.asleep(off)`.

- [ ] **Step 1:** Tests in `tests/test_windows.py`, with `music.now` replaced by a fake: no song → no tab row, `tabs() == ["talk"]`; a song → two tabs; `show_tab("music")` shows title, artist · app, "1:04" and "-2:16"; the play button calls `music.control("toggle")`; clicking 25% along the bar calls `music.jump(length * .25)`; song gone while on Music → `view == "talk"`; `moment("listening")` while on Music → `view == "talk"`. The moments test still passes (update its lookups: `island.nap`).
- [ ] **Step 2:** Run, see them fail.
- [ ] **Step 3:** Build `music_view.py` and the tab row (icon buttons, Segoe Fluent Icons: Chel `\ue8bd` chat, Music `\ue8d6`; the open one shows its name). Black, colour only in text and icons. Cover 64 px, rounded; a music note when there is none.
- [ ] **Step 4:** Tests pass. Render offscreen pictures of both tabs and look at them.
- [ ] **Step 5:** Commit.

### Task 3: Bars and the song name next to her eyes

Commit: `Now playing 3: bars next to her eyes`

**Files:** Create `code/playing.py`. Modify `code/island.py` (`update(..., song=None)`, width, shy rule, draw after the timer), `code/window.py` (pass the song state), `tests/test_windows.py`.

**Interfaces:**
- Island gets `song`: `None`, or `(playing: bool, name: str, since: float)`: `name` is "Title · Artist", `since` seconds since the song changed. `Window` builds it from `music.now()`.
- `playing.Look`: `update(song, t, dt)`, `width() -> float`, `moving() -> bool`, `text() -> str`, `draw(p, body, start, ready)`, `shown() -> bool`. Numbers: `NAME_FOR = 4` s the name shows, `PAUSED_FOR = 30` s paused bars stay, `BARS = 3`, `WIDEST` for the name.
- In `island.update`: music shows when she rests and nothing else is in her body (not steps, not a note, not open); with a timer, the bars come after the timer (width adds up). Only the name (`since < NAME_FOR`) keeps her out while shy.

- [ ] **Step 1:** Tests: an `Island` with a song playing gets wider than without; with a timer and a song, wider than with the timer alone; with `since = 1` her `out_until` moves on, with `since = 60` it doesn't; paused for longer than `PAUSED_FOR`: as without a song.
- [ ] **Step 2:** Run, see them fail.
- [ ] **Step 3:** Build `playing.py` and the island changes. Fake bars: three, heights from a few sines of `t`, still when paused.
- [ ] **Step 4:** Tests pass; offscreen pictures of: bars, the name, timer + bars.
- [ ] **Step 5:** Commit.

### Task 4: She knows the song, and the Music page

Commit: `Now playing 4: she knows the song`

**Files:** Modify `code/settings.py` (`"music": ("Show what's playing", True, "", None)` — but on the Music page, not the Chel page), `code/settings_window.py` and a new `code/music_page.py`, `code/feelings.py` (`note()` adds `music.line(music.now())`), `code/chel_page.py` (skip settings that belong to another page), `docs/PLAN.md` (results, suggestions). Create `tests/test_song.py`.

**Interfaces:** `SETTINGS` entries get a page: the switches on the Chel page are those without one. `SettingsWindow.pages` adds `"music"` after `"memories"`.

- [ ] **Step 1:** Tests: `feelings.note()` with a fake song has the line after the environment info, without it when off or no song; the settings window has a Music page with the switch; switching off makes `music.now()` None.
- [ ] **Step 2:** Run, see them fail. Build. Pass.
- [ ] **Step 3:** `tests/test_song.py <model> <name>`: her real instructions and note, a fake song, 6 music questions ("What's this song?", "Who sings this?", "How long is left of this song?", "Is the music paused?", "What app is playing?", "Name this track") and 6 messages not about music ("Hi", "Tell me a joke", "What time is it?", "How are you?", "Thanks", "Set a timer for 5 minutes"), 2 seeds each. Right: the title or artist (or the time left within 10 s, "paused", the app) in the answer to music questions, and neither in the others. Saves to `models/song-test` (not in git). Run on the 4B and LFM3 with a progress bar tab.
- [ ] **Step 4:** Results and new suggestions into `docs/PLAN.md`. If she does badly, stop and show Umar before changing wording.
- [ ] **Step 5:** Commit.

## For Umar to check by hand at the end

Play a song in Spotify or YouTube, start her: bars next to her eyes, the name when you skip, the Music tab (cover, jump, buttons), pause (bars stop), close the player (tab goes), a timer at the same time, "What's this song?", Shy on, and the Music switch off.
