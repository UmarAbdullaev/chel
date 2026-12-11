# Small Alerts and Claude Code Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Battery, charger, headphones and volume alerts next to her eyes; a watch-only Claude tab with a line next to her eyes; she says out loud when a Claude session is done or needs you; plan limits as a switch that starts off.

**Architecture:** Two readers in their own threads keep their last state for everyone else, like `music.py`: `alerts.py` (Windows calls through `ctypes`, a few times a second) and `claude.py` (Claude Code's `~/.claude/sessions/*.json`, once a second). Both have a pure `take()` that turns a new reading into news, so tests feed fake readings. The island gets one shared row next to her eyes (`beside.py`) holding the running timer, Claude, the music and the battery (at most three), or one one-off alert. Speech goes through a new `("announce", ...)` wish in `chel.py`. Plan limits come from Claude Code's status line through a small script, `statusline.py`, that Chel puts in front of the status line already there, only while the switch is on.

**Tech Stack:** Python 3.12, PySide6, `ctypes` (no new packages).

**Spec:** `docs/superpowers/specs/2026-12-11-alerts-and-claude-design.md` (approved by Umar, 11 December).

## Global Constraints

- Only Chel. Test her answers only with Chel, on the 4B and LFM3.
- Her note line, exactly as approved: `Battery: 64%, charging.` / `Battery: 18%, not charging.` Only when the message is about the battery, only on a PC with a battery. Nothing else in her instructions changes.
- Her spoken sentences, fixed: `Claude is done with {name}.`, `Claude needs you in {name}.`; more names: `A and B`, `A, B and C`; both kinds: `Claude needs you in {A}, and is done with {B}.`
- Battery: shows only under 20% while not charging (warm; red and sleepy eyes under 10%), and for 3 s in green when you plug in. Nothing at 20% or more, nothing when you unplug. Alert times: charger 3 s, headphones 3 s, volume 2 s, Claude done 4 s, Claude needs you: its words 6 s (bringing her out while shy), then a lasting icon with a warm dot, first in the row, until it no longer waits.
- At most three things next to her eyes. A timer that rings or a reminder still has her body alone.
- Nothing changes when nothing happens: no battery, no change, no Claude Code.
- Never touch Claude Code's settings unless "Plan limits" is switched on; switching it off leaves `~/.claude/settings.json` exactly as before. Never read `.credentials.json` or any `*.key` file.
- Never show or log anything from inside a session: only its name, folder and state.
- Reading never waits on the island; the island and her note only read the last state.
- Numbers at the top of their file with a short explanation, in the project's plain style.
- Icons from Segoe Fluent Icons; not Claude's logo. Never copy code from HeyyCzer/windows-dynamic-island (GPL v3).
- Tests are plain scripts (`.venv\Scripts\python.exe tests\<file>.py`), never touch her real files or the real `~/.claude`; window tests run offscreen with `QT_QPA_FONTDIR=C:/Windows/Fonts`.
- Don't use Umar's screen or mouse; don't start Chel on his screen. Hand checks are his: list them at the end. Runs over a minute get `tests\progress_view.ps1` in a Terminal tab.
- One commit per task, message as given, ending with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. No push.

## Review Focus

1. **A session file that is half written, broken, or left behind by a process that crashed**: skipped, no news, no tab entry, one log line at most (Task 4 test).
2. **Chel starts while sessions already wait or are done**: nothing is said or shown as news; only changes she saw happen count (Task 4 test).
3. **A PC without a battery, or a battery Windows calls unknown** (`BatteryFlag` 128 or 255, `BatteryLifePercent` 255): no battery item ever, no note line (Task 1 test).
4. **"Plan limits" switched on twice, or with no status line before**: never wraps her own script, and off restores exactly what was there, including nothing (Task 7 test).
5. **The volume key held down, or the sound output gone** (no default device, a long name): one volume alert that keeps its seconds going instead of stacking; no output means no headphones alert and no crash; long names are cut with "..." (Task 1 and Task 3 tests).

---

### Task 1: Reading the alerts

Commit: `Alerts 1: reading the battery, volume and sound output`

**Files:** Create `code/alerts.py`, `tests/test_alerts.py`, `tests/try_alerts.py`. Modify `code/chel.py` (`alerts.start()` in `main()`, next to `music.start()`).

**Interfaces (produced):**
- `State` (dataclass): `battery: int | None` (0-100, None = no battery), `charging: bool`, `volume: int` (0-100), `muted: bool`, `output: str` (Windows' device id, "" = none), `output_name: str`.
- `alerts.take(state: State, t: float) -> None`: a new reading at monotonic time `t`. Records one-offs: `"charger"` when `charging` turns on, `"headphones"` when `output` changes to another non-empty id, `"volume"` when `volume` or `muted` changes. Nothing is news on the first reading.
- `alerts.look(t: float) -> tuple[str, str, str] | None`: what the row shows now, as (kind, text, colour name): the newest one-off within its seconds (`("charger", "64%", "green")`, `("headphones", "AirPods", "")`, `("volume", "62", "")` or `("volume", "Muted", "")`), else `("battery", "18%", "warm" | "red")` while under `LOW` and not charging, else None. Each kind only when its switch is on (Task 3 adds the switches; until then all on).
- `alerts.now() -> State | None`, `alerts.line(state: State | None) -> str`, `alerts.asked(text: str) -> bool`.
- `alerts.start() -> None`: the thread, once. Numbers: `EVERY = 0.25`, `LOW = 20`, `VERY_LOW = 10`, `FOR = {"charger": 3, "headphones": 3, "volume": 2}`.

- [ ] **Step 1:** `tests/test_alerts.py`, no Windows calls (reset the module's state between cases): first reading gives `look() is None`; charging on → `("charger", "64%", "green")` for 3 s, None after; output id changes → `("headphones", name, "")`; output to "" → no headphones alert; volume 40→62 at t, 62→70 at t+1.5 → one alert showing "70" until t+3.5; muted → "Muted"; battery 18 not charging → `("battery", "18%", "warm")`, 9 → `"red"`, charging → no battery item; `battery=None` → never a battery item and `line()` is ""; `line()` gives exactly `Battery: 64%, charging.` and `Battery: 18%, not charging.`; `asked("how much battery have I got?")`, `asked("is it charging?")`, `asked("is it plugged in?")` are True, `asked("hi")` and `asked("play some music")` are False.
- [ ] **Step 2:** Run it, see it fail (`ModuleNotFoundError: alerts`).
- [ ] **Step 3:** Write `alerts.py`. Battery from `kernel32.GetSystemPowerStatus` (`BatteryFlag` 128 or 255 or `BatteryLifePercent` 255 → `battery=None`). Volume and mute through `hands.Things` and `hands.speakers()` (functions 9 and 15 of the volume object). Output id and name from the same device object (`GetId`, and the friendly name from its property store). Keep the Windows objects for the life of the thread; on an error, log once, drop them, make them again next round.
- [ ] **Step 4:** `tests/test_alerts.py` passes; all other tests pass.
- [ ] **Step 5:** `tests/try_alerts.py`: prints `now()` and `look()` every half second for 15 s, and how long each read took. Run it off screen; then check that setting the volume her way (`hands.volume("40")` then back) shows no Windows popup is Umar's hand check, note it.
- [ ] **Step 6:** Commit.

### Task 2: One row next to her eyes

Commit: `Alerts 2: one row next to her eyes`

**Files:** Create `code/beside.py`. Modify `code/island.py` (the `timing`/`music` width and drawing code becomes the row), `code/playing.py`, `code/ticking.py` (only to fit the row's item methods), `tests/test_windows.py`.

**Interfaces:**
- Produces: an item has `shown() -> bool`, `width() -> float`, `draw(p, body, start, ready)`, `text() -> str`, `brings_out() -> bool` (a new song, a one-off), `one_off() -> bool`. `beside.Row(items: list)` in priority order: `update(t, dt)`, `shown() -> bool`, `width() -> float`, `draw(p, body, start, ready)`, `text() -> str`, `brings_out() -> bool`. Rule: a shown one-off → only the first shown one-off; else the shown lasting items in order, at most `MOST = 3`.
- Order of items in `Island`: running timer, Claude (Task 5), music, alerts (Task 3). This task only moves the timer count and the music into it. A ringing timer or reminder keeps having her body alone, as now.

- [ ] **Step 1:** In `tests/test_windows.py`, `beside_row()`: a Row with four fake lasting items gives the width of the first three and draws three; adding a shown one-off gives only that one's width; `brings_out()` follows the one-off. The existing `island_music`, `island_open_no_song_name` and `moments` stay as they are.
- [ ] **Step 2:** Run it, see `beside_row` fail.
- [ ] **Step 3:** Write `beside.py`; make `Island` use one row instead of `self.timing`/`self.music` widths and the two draw blocks, keeping the shy rule (only `brings_out()` keeps her out) and "not while open, noted or active".
- [ ] **Step 4:** All window tests pass; draw a timer + song off screen before and after and compare the pictures: the same.
- [ ] **Step 5:** Commit.

### Task 3: Alerts next to her eyes

Commit: `Alerts 3: alerts next to her eyes`

**Files:** Create `code/alerting.py` (the row item), `code/alerts_page.py`, `tests/test_battery.py`. Modify `code/island.py`, `code/window.py`, `code/acting.py` (the face), `code/settings.py`, `code/settings_window.py`, `code/feelings.py`, `tests/test_windows.py`.

**Interfaces:**
- Consumes: `alerts.look(t)`, `alerts.line()`, `alerts.asked()` (Task 1); the row item methods (Task 2).
- Produces: `alerting.Look` (a row item; one-off for charger, headphones and volume, lasting for the battery). `Island.update(..., alert=None)` takes `alerts.look()`'s tuple. Settings `"alert battery"`, `"alert charger"`, `"alert headphones"`, `"alert volume"`, all True, `PAGE` → `"alerts"`. Page `"alerts"` in `settings_window.NAMES` after Music.

- [ ] **Step 1:** In `tests/test_windows.py`, `island_alerts()`: each kind draws its text next to her eyes (offscreen picture); a battery item with a song and a timer makes three items; a volume one-off hides them for its seconds; the headphones name of 60 letters is cut with "..."; with `"alert volume"` off a volume change shows nothing; with no battery the island looks as before. `alerts_page()`: four switches, each saves its setting.
- [ ] **Step 2:** Run them, see them fail.
- [ ] **Step 3:** Draw the battery as a small battery shape filled to its level with the number after it; the bolt, headphones and speaker as Segoe Fluent icons. Face, in `acting.py`, only while resting: a new "charger" → happy for 1.2 s then neutral; a new "headphones" → a glance toward the row; battery under `VERY_LOW` → the sleepy look while it lasts. `feelings.note()` adds `alerts.line(alerts.now())` when `alerts.asked(text)`, after the music line.
- [ ] **Step 4:** Window tests pass. Draw each alert off screen and show the pictures to Umar in chat.
- [ ] **Step 5:** `tests/test_battery.py`, like `tests/test_song.py`: 6 battery questions and 6 messages that aren't, 2 seeds, on the 4B and LFM3, with the note line `Battery: 18%, not charging.`. Right: a battery answer says 18; the others don't mention the battery. Over a minute: progress bar in a Terminal tab. Write the numbers in PLAN.md.
- [ ] **Step 6:** Commit.

### Task 4: Reading Claude Code's sessions

Commit: `Claude Code 1: reading the sessions`

**Files:** Create `code/claude.py`, `tests/test_claude.py`, `tests/try_claude.py`.

**Interfaces (produced):**
- `Session` (dataclass): `pid: int`, `name: str` (the folder's last part when the file has no name), `folder: str` (last part of `cwd`), `status: str` ("busy", "idle" or "waiting"), `since: float` (epoch seconds, `statusUpdatedAt / 1000`), `desktop: bool` (`entrypoint == "claude-desktop"`).
- `claude.FOLDER: Path = Path.home() / ".claude" / "sessions"`; `claude.read(folder: Path, alive: Callable[[int], bool]) -> list[Session]`: only `*.json`, skips unreadable files, files without `pid` or `status`, and dead processes.
- `claude.take(sessions: list[Session]) -> list[tuple[str, Session]]`: news since the last call: `("done", s)` when a session went from "busy" or "waiting" to "idle", `("needs", s)` when it went to "waiting". The first call returns `[]`. A session that disappears is no news.
- `claude.now() -> list[Session]`: waiting first, then busy, then idle, newest first within each. `claude.finished(s: Session) -> bool`: she saw it go from working to idle since she started (the tab shows "done" with ✓; other idle ones show "idle").
- `claude.look(t: float) -> tuple[str, str] | None`: `("needs", name)` for `NEEDS_WORDS = 6` s after a session started waiting (two or more: `"2 sessions"`), then `("waiting", "")` while any waits, else `("done", name)` for `DONE_FOR = 4` s after one finished, else `("working", "")` while any is busy, else None.
- `claude.sentence(news: list[tuple[str, Session]]) -> str`: the fixed sentences in Global Constraints.
- `claude.found() -> bool`: `Path.home() / ".claude"` exists. `claude.start(on_news: Callable[[list], None]) -> None`: the thread, once, `EVERY = 1.0`; it calls `on_news` with each non-empty `take()`. One log line when the folder or the file shape stops being readable.

- [ ] **Step 1:** `tests/test_claude.py` with files in a temporary folder and a fake `alive`: order of `now()`; first `take()` is `[]` even with a waiting session; busy→idle gives "done" and `finished()` is True; an idle session from the first read has `finished()` False; idle→waiting gives "needs"; waiting→busy gives nothing; a file with `{"pid": 1, "sta` (cut off) and a dead pid are skipped; no name → folder name; `sentence()` for one done, two done (`"Claude is done with A and B."`), three, one needs, needs + done; `look()` for each case including two waiting.
- [ ] **Step 2:** Run it, see it fail.
- [ ] **Step 3:** Write `claude.py`. `alive(pid)` is `OpenProcess` with limited query rights; a reused pid is fine to ignore.
- [ ] **Step 4:** Tests pass. `tests/try_claude.py` prints `now()` and the news every second for 20 s; run it while this session works, and while a terminal session asks for a permission if one is open, to see whether "waiting" shows. Write in PLAN.md whether "waiting" was seen for desktop sessions.
- [ ] **Step 5:** Commit.

### Task 5: The Claude tab and the line next to her eyes

Commit: `Claude Code 2: the Claude tab`

**Files:** Create `code/claude_view.py`, `code/clauding.py` (the row item), `code/claude_page.py`. Modify `code/claude.py` (window helpers), `code/window.py`, `code/tabs.py`, `code/island.py`, `code/settings.py`, `code/settings_window.py`, `code/chel.py` (`claude.start(...)` in `main()`; the callback is a no-op until Task 6), `tests/test_windows.py`.

**Interfaces:**
- Consumes: `claude.now()`, `claude.look()` (Task 4); the row (Task 2).
- Produces: `claude.bring_forward(s: Session) -> None` (desktop: the Claude app's main window, the process `Claude.exe` that is the session's parent; terminal: the window of the first parent process that has one); `claude.in_front(s: Session) -> bool` (the foreground window is that window). `ClaudeView` with `there() -> bool`, `wanted_height(napping) -> int`, `move_on(dt)`; `tabs.NAMES["claude"]`; `window.tabs_now()` adds "claude" after "music" while `claude.now()` isn't empty and `"claude"` is on. Settings `"claude"` True, `"claude aloud"` True, `"claude limits"` False, `PAGE` → `"claude"`; page `"claude"` ("Claude Code") in `settings_window.NAMES` after Alerts.

- [ ] **Step 1:** In `tests/test_windows.py`, `claude_tab()` with a fake `claude.now()`: no sessions → no tab; three sessions → the tab, rows in that order with name, folder and how long ("2 min", "1 h"); 7 sessions → 5 rows and "+2 more"; clicking a row calls `claude.bring_forward` with it. `island_claude()`: "working" draws the icon in the row; "needs" draws "Claude needs you · name" and keeps her out while shy; with `"claude"` off nothing shows. `claude_page()`: three switches; with `claude.found()` False they are greyed out with the line "Claude Code isn't on this PC."
- [ ] **Step 2:** Run them, see them fail.
- [ ] **Step 3:** Build it. The "Plan limits" switch only saves its setting in this task.
- [ ] **Step 4:** Tests pass. Draw the tab and the three looks off screen; show Umar the pictures.
- [ ] **Step 5:** Commit.

### Task 6: She says it out loud

Commit: `Claude Code 3: she says it`

**Files:** Modify `code/claude.py`, `code/chel.py`, `tests/test_claude.py`.

**Interfaces:**
- Consumes: `claude.sentence()`, `claude.in_front()` (Tasks 4 and 5), `presence.fullscreen()`.
- Produces: `claude.to_say(news, *, switched_on: bool, fullscreen: bool, in_front: Callable[[Session], bool]) -> str`: the sentence for the news that are left after dropping the sessions you are in front of, `""` when off, in a game, or nothing is left. `chel.announce(news)`: the callback for `claude.start()`; puts `("announce", (sentence, time.monotonic()))` in `wishes` when `to_say()` isn't "". In `live()`, "announce": when awake and the wish is younger than `TOO_OLD = 30` s, she says it like `tell()` does (on the island, and with her voice unless the speech is "none"); else it is dropped. While asleep it is dropped and she stays asleep (`sleep()` must not wake for it).

- [ ] **Step 1:** In `tests/test_claude.py`, `to_say()` cases: switch off → ""; fullscreen → ""; in front of the only session → ""; in front of one of two → the sentence for the other; nothing to drop → the full sentence.
- [ ] **Step 2:** Run, see it fail.
- [ ] **Step 3:** Write `to_say()` and the wish in `chel.py`.
- [ ] **Step 4:** Tests pass, all other tests pass. Run `tests/test_session.py` (Chel closed) to see she still starts and answers.
- [ ] **Step 5:** Commit.

### Task 7: Plan limits

Commit: `Claude Code 4: plan limits`

**Files:** Create `code/limits.py`, `code/statusline.py`, `tests/test_limits.py`. Modify `code/claude_page.py` (the switch calls on/off), `code/claude_view.py` (the limits row), `code/settings.py` (`START["old status line"] = {}`).

**Interfaces:**
- `limits.FILE: Path` = the Chel folder's `limits.json`. `limits.read(now: float) -> dict` with `"five_hour"` and `"seven_day"`, each `{"used": int, "resets_at": float}`, dropping a window past its `resets_at`; `{}` when none. `limits.text(found: dict) -> str`: `"5 h: 62% · resets 18:00 · Week: 30%"` (local time, `HH:MM`); missing windows left out; `""` for `{}`.
- `limits.switch_on(file: Path) -> None` and `limits.switch_off(file: Path) -> None` on Claude Code's settings (`Path.home() / ".claude" / "settings.json"`): on saves the old `statusLine` (or `{}` when absent) in `settings.values["old status line"]` and writes `{"type": "command", "command": "<.venv python, absolute, forward slashes, quoted> <statusline.py, the same>"}`, keeping every other key and the file's indent; when the command already is hers it changes nothing. Off writes the old one back, or removes `statusLine` when it was absent.
- `code/statusline.py`: reads stdin as JSON; when `rate_limits` is there writes its `five_hour` and `seven_day` (`used_percentage` → `used`, `resets_at`) to `limits.FILE`; then runs the old command with the same stdin (`bash -c` when `bash` is found, else `cmd /c`, 5 s timeout) and prints its output unchanged. Any error: print nothing extra, never fail.

- [ ] **Step 1:** `tests/test_limits.py` in a temporary folder: `switch_on` then `switch_off` gives back the same bytes for a file with the Cognee-like `statusLine`, and for one without any; `switch_on` twice keeps the first old one; `statusline.py` with fake input containing `rate_limits` writes the file and prints what a fake old command (`echo hello`) prints; without `rate_limits` it writes nothing and still prints "hello"; `text()` and `read()` cases including a window past its reset.
- [ ] **Step 2:** Run, see it fail.
- [ ] **Step 3:** Write it; the Claude tab shows `limits.text(limits.read(time.time()))` under the sessions while the switch is on and it isn't "".
- [ ] **Step 4:** Tests pass. Don't switch it on on Umar's PC: his hand check is to switch it on, use a desktop session and a terminal session, and see whether the numbers come. If the desktop app never runs it, the switch's description says "Updates while Claude Code runs in a terminal."
- [ ] **Step 5:** Commit.

### Task 8: The plan and the hand check

Commit: `Alerts and Claude Code: results and the hand check in the plan`

**Files:** Modify `docs/PLAN.md`.

- [ ] **Step 1:** Under "The upgrade": what was built, the battery test numbers, whether "waiting" shows for desktop sessions, and the "Not now" list from the spec into "Suggestions to review at the end".
- [ ] **Step 2:** Umar's hand check list: each alert live (plug in, unplug, headphones, volume keys, her changing the volume, low battery on the laptop), the Claude tab and clicking a session, her saying "Claude is done with ..." when you are in another window and not when you are in it, the Plan limits switch on and off with his Cognee status line still showing.
- [ ] **Step 3:** All tests pass; commit.
