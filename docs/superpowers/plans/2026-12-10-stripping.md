# Stripping Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove the parts Umar decided to cut (Jarvis and GLaDOS, knowing people by voice, the status line under the input, and Playwright if a smaller replacement works) without changing how Chel behaves for her owner.

**Architecture:** She knows one person, the user. Their name is one setting, `settings.values["name"]` (`""` until she learns it), which she learns from "I'm Umar" and fixes from "no, my name is Ali". Memory, chat and mood belong to "the user" and are not keyed by name, so a rename changes one word and moves nothing. The name logic moves from `people.py` and `company.py` into one small `names.py`. No conversion: Umar deleted her files on 10 December, so she starts fresh, and a file in the old layout is simply not read.

**Tech Stack:** Python 3.12, PySide6, llama.cpp server, curl_cffi (already installed, has WebSockets).

**Spec:** `docs/PLAN.md`, sections "The upgrade" (decisions of 10 December) and "Baseline before the stripping".

## Global Constraints

- Only Chel. Her first line stays word for word: `You are Chel, a personal assistant: useful, quick and playful.`
- Her instructions (`PROMPT` in `brain.py`) don't change otherwise. Show any new wording to Umar first.
- Test only with Chel (no other personalities exist after Task 1 anyway).
- All numbers stay at the top of their file, with an explanation, in the project's plain style.
- Everything she starts still goes through `leash.py`.
- No conversion of old files (decided 10 December: Umar deleted them). A file in the old layout must load as empty, not crash. `voices.json` and `models/campplus` are left on disk; she stops reading them.
- Tests in this project are plain scripts (no pytest): `.venv\Scripts\python.exe tests\<file>.py`, failing with an `AssertionError` or a non-zero exit.
- One commit per task, so each cut can be undone alone. End each message with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Long runs (the deciding and session tests) show their bar with `tests\progress_view.ps1` in a Terminal tab.

## Review Focus

1. **Old files from before the cut**: a `memory.json` / `chat.json` in the old layout loads as empty, without an error. (Task 3 test `old_files_ignored`.)
2. **Old settings**: `settings.json` with `"owner"`, `"personality"`, `"people"`, `"mood"` and `"usage"` loads; those keys are ignored and the name is `""`.
3. **No name yet**: typing "I'm Umar" sets the name, and facts she learned before stay. (Task 3 test `first_name_sets_name`.)
4. **A correction**: "no, my name is Ali" changes the name and nothing else; "I'm Batman" said later does nothing. (Task 3 tests `correction_renames`, `later_claim_ignored`.)
5. **"Forget me" / "forget my voice"**: no longer a special case. It must go to the normal answer path without an error (the memory forget question handles "forget that I…"). (Task 3 test `forget_me_is_ordinary`.)

---

### Task 1: Only Chel

**Files:**
- Delete: `code/personality.py`
- Modify: `code/brain.py` (lines 17, 38, 60-63, 76-82, 210), `code/voice.py` (24, 72-77), `code/actions.py` (14, 121), `code/people.py` (22, 120, until Task 3 deletes it), `code/chel.py` (30, 395-420 `read_ahead`/`try_voice`), `code/tray.py` (7, 59), `code/window.py` (21, 280, 601-616 picker and `next_personality`, 686), `code/settings.py` (30, 81)

**Interfaces:**
- Produces: `brain.FIRST: str` (her first line), `brain.BEING = "Chel"` (the chat key in `chat.json`), `voice.NORMAL_VOICES = {"mimvox": "chel-regular", "light": "eve"}`, `voice.HELLO = "Hi, this is how I sound now."`.

- [ ] **Step 1:** In `brain.py` replace the personality import with `FIRST = "You are Chel, a personal assistant: useful, quick and playful."` and `BEING = "Chel"` at the top. `being` is always `BEING`; `turn_to` no longer compares personalities; the system line is `FIRST + "\n" + PROMPT + ...`.
- [ ] **Step 2:** `voice.chosen()` falls back to the voice picked for `"Chel"` in `settings.values["voices"]` / `["light voices"]`, then `NORMAL_VOICES`, then any voice. Keep the settings keys as they are (dicts keyed `"Chel"`), so a voice Umar picked survives.
- [ ] **Step 3:** `actions.NAMES` becomes `"chel"`; `people.HERS` becomes `["chel"]`; the tray tooltip is `"Chel"` / `"Chel is napping"`; the input placeholder starts with `"Type to Chel"`; `try_voice()` says `voice.HELLO`.
- [ ] **Step 4:** Remove the Personality picker row and `next_personality` from `window.py`, `"personality"` from `settings.START` and from `reset()`. `settings.load()` already skips unknown keys.
- [ ] **Step 5: Check**
  Run: `.venv\Scripts\python.exe -c "import sys; sys.path.insert(0,'code'); import chel"` → no error.
  Run: `findstr /s /i "personality Jarvis GLaDOS" code\*.py` → nothing.
  Run: `.venv\Scripts\python.exe tests\test_deciding.py Qwen3.5-4B-heretic.i1-Q4_K_M.gguf strip1-4B chel` → right 106 ± 2, unasked ≤ 2 (baseline 106 / 1).
- [ ] **Step 6:** Start her (`Chel.cmd debug`), check the settings show no Personality row, she says hello, the voice is unchanged. Close her.
- [ ] **Step 7: Commit** `Strip 1: only Chel`

### Task 2: The line under the input

**Files:**
- Modify: `code/window.py` (230-241 the status widget, 675-688 `show_status`, its callers, 597-599), `code/settings.py` (`"mood"`, `"usage"` entries)

**Interfaces:**
- Consumes: nothing. `usage.py` stays (parts.py uses `usage.card()`, and the system monitor will use `usage.get()`).
- Produces: the input placeholder is set where `show_status` set it, in a method `show_placeholder()` (Task 3 simplifies it to `"Type to Chel"` always).

- [ ] **Step 1:** Delete the `self.status` row, `self.left` / `self.right`, `show_status()` and its calls; move the placeholder line into `show_placeholder()` and call it where `show_status()` was called.
- [ ] **Step 2:** Delete the `"mood"` ("Show mood") and `"usage"` ("Show GPU, RAM") settings and the `mood` enable line in `show_settings()`. Mood still shows in her eyes (`feelings.py`, `NOTICE`), which is untouched.
- [ ] **Step 3: Check** import check as in Task 1; `findstr /s "show_status Show mood" code\*.py` → nothing; start her, open the island: input, Nap and Settings, no line below; the settings grid has no gap where the two switches were. Close her.
- [ ] **Step 4: Commit** `Strip 2: no line under the input`

### Task 3: One person, no voices

**Files:**
- Create: `code/names.py`, `tests/test_names.py`
- Delete: `code/people.py`, `code/company.py`, `tests/test_people.py`
- Modify: `code/memory.py` (file shape, `of`, `known`, `later`, `waiting`, `remind`, `load`, `save_chats`, `save_facts`, and delete `stranger`, `passing`, `meet`, `move`, `forget` by person), `code/brain.py` (`chats`, `person`, `run`, `turn_to`, `move`, `forget_person`, `learn`, `told`), `code/feelings.py` (`who`, `called`, `reason`, `move`, `SORRY_TOO`), `code/settings.py` (`"owner"` becomes `"name"`, `NOBODY`, `"people"`), `code/chel.py` (every `people.` / `company.` use, `chores`, `FORGET`, `find_name`), `code/body.py` (11, 37-38, 104), `code/window.py` (People button and page, `make_people` to `rename`, `change_people`, `voices_of`, the Memories page by person, `turn`, the "Knows voices" restart in `change`), `code/parts.py` (`"people"` kind, `campplus`), `code/workshop.py` (233, 302), `Forget.cmd`, `README.md` (the "tell people apart" paragraph)

**Interfaces:**
- Produces, file shapes:
  - `memory.json`: `{"facts": [...], "old": [...], "coming": [...], "last": float, "back": bool}`, which is today's `memory.of(name)` dict without the name around it.
  - `chat.json`: `{"unchecked": [...], "chat": [...], "last": float}`. `unchecked` items lose `"who"`, `"voice"` and `"run"`.
  - `feelings.json`: loses `"who"`.
  - `settings.json`: `"name": str` instead of `"owner"`.
- Produces, in `memory.py`: `me() -> dict` (the one dict above), `known() -> str` (uses `settings.values["name"]`), `later(before: str, text: str) -> None`, `remind(text: str) -> str`, `load() -> list` (the chat).
- Produces, in `names.py`:
  - `name() -> str`: `settings.values["name"]`, `""` while unknown.
  - `introduce(text: str, typed: bool, ask=brain.question) -> str`: returns the new name if this message set or changed it, else `""`. No name yet: any "I'm X" sets it. A name already: only a correction (`CORRECTS` matches) changes it. "I'm Batman" otherwise does nothing.
  - `rename(new: str) -> None`: sets the setting and saves. Nothing else moves.
  - Moved from `people.py`, without voice or stranger parts: `QUESTION`, `WRONG_NAME`, `INTRO`, `BETWEEN`, `AFTER`, `CAPITAL`, `NAMED`, `NAMED_SMALL`, `CORRECTS`, `FIXES`, `SPELLED`, `NO_NAMES`, `claims()`, `join_letters()`, `corrected(before, text, ask)`, `clean_name()`, `find_name(before, text, ask)`, `is_exact(text, typed)`, `real_name(name, exact=False)` (only compares with the current name: one wrong letter is the same name unless `exact`).
- Every `people.who` / `people.someone()` / `settings.values["owner"]` becomes `names.name()`; every `who=` argument goes.

- [ ] **Step 1: Write `tests/test_names.py`** with a fake `ask(question, text, shape) -> dict` that returns `{"who": "themselves", "name": <name>}` for `QUESTION` and `{"what": "name", "name": <name>}` for `WRONG_NAME`. The data files are copied first and put back after, like `test_session.py`. Tests:
  - `first_name_sets_name`: name `""`, facts `["likes tea"]`; `introduce("I'm Umar", True, ask) == "Umar"`; `name() == "Umar"`; `"likes tea"` is still in `memory.me()["facts"]`.
  - `correction_renames`: name `"Omar"`; `introduce("no, my name is Umar", True, ask) == "Umar"`; `name() == "Umar"`; facts and chat are the same objects as before.
  - `later_claim_ignored`: name `"Umar"`; `introduce("I'm Batman", True, ask) == ""`; `name() == "Umar"`.
  - `spelled_name`: `join_letters("it's U M A R") == "it's Umar"`; with name `"Umar"`, `real_name("Omar") == "Umar"` and `real_name("Omar", exact=True) == "Omar"`.
  - `old_files_ignored`: old-layout files with Omar and a Jarvis chat load as no facts and an empty chat.
  - `named_in_instructions` and `saved_and_read_back`: her instructions name you, and facts, chat and unchecked messages survive a save and a load.
- [ ] **Step 2: Run** `.venv\Scripts\python.exe tests\test_names.py` → fails with `ModuleNotFoundError: names`.
- [ ] **Step 3: Write** the new file shapes in `memory.py`, `brain.py` and `feelings.py`.
- [ ] **Step 4: Create `code/names.py`**, then rewire every caller listed under Files and delete `people.py`, `company.py`, `tests/test_people.py`, the People page, the "Knows voices" setting, the `campplus` part and the `chores` queue. The Memories page shows the one person; changing the name there calls `names.rename`. `listen()` no longer calls `people.hear`; `chel.py` no longer special-cases `FORGET`. `Forget.cmd` also clears the name in `settings.json`.
- [ ] **Step 5: Run** `.venv\Scripts\python.exe tests\test_names.py` → all seven pass. `findstr /s /i "people. company. voiceprint campplus owner stranger" code\*.py` → nothing.
- [ ] **Step 6: Check her for real**, starting fresh (her files are deleted):
  - Run `.venv\Scripts\python.exe tests\test_session.py strip3-4B ai=Qwen3.5-4B-heretic.i1-Q4_K_M.gguf speech=light`. Expect 14 answers, a spoke-after middle within 0.2 s of the baseline's 1.42 s.
  - Settings has no People button, and Memories opens.
- [ ] **Step 7: Commit** `Strip 3: one person, no voices`

### Task 4: Lookups without Playwright

Only if Edge still works as well. If any check below gets worse, revert this task and keep Playwright.

**Files:**
- Create: `code/cdp.py`
- Modify: `code/web.py` (376-480, the `Edge` class), `requirements.txt` (remove `playwright==1.65.3`)

**Interfaces:**
- Produces, in `cdp.py`: `class Page` with `Page.connect(port: int) -> Page` (finds the open tab through `http://127.0.0.1:<port>/json` and opens its WebSocket with `curl_cffi.requests.WebSocket`), `goto(address: str, timeout: float) -> None` (waits for `Page.domContentEventFired`), `wait_for(selector: str, timeout: float) -> bool`, `evaluate(script: str) -> object` (`Runtime.evaluate` with `returnByValue`), `content() -> str`, `close() -> None`.
- `web.Edge` keeps its methods (`open`, `wait`, `close`, `go`, `bing`, `read`); only their insides change. `bing()` evaluates the same two JavaScript expressions as now, written for `document.querySelectorAll`.

- [ ] **Step 1: Write a check** `tests/test_edge.py`: starts `web.Edge()`, `bing("Denis Villeneuve age")` returns at least 3 results with addresses, `read()` of `https://en.wikipedia.org/wiki/Canberra` returns text containing "capital", and `close()` leaves no `msedge.exe` started by her (`leash`). Print the time of each.
- [ ] **Step 2: Run it before the change** and note the times (this is the Playwright baseline).
- [ ] **Step 3: Write `cdp.py`** and change `web.Edge` to use it. Messages are JSON with an increasing `id`; events without an `id` are skipped while waiting for a reply.
- [ ] **Step 4: Run `tests/test_edge.py` again** → same results, each time within 20 % of Step 2. Then `.venv\Scripts\python.exe -m pip uninstall -y playwright` and run it once more.
- [ ] **Step 5: Run the session test** on the 4B and on LFM3 (`strip4-4B`, `strip4-now`), and check the lookup answer is as good as in the baseline.
- [ ] **Step 6: Commit** `Strip 4: lookups without Playwright`

### Task 5: Compare with the baseline

**Files:**
- Modify: `docs/PLAN.md` (a section "After the stripping" under the baseline)

- [ ] **Step 1:** Run the deciding test on the 4B and LFM3 (`strip-4B`, `strip-LFM3`) and the session test (`strip-now`, `strip-4B`), with the progress bar.
- [ ] **Step 2:** Measure `.venv` size (`du -sm .venv`) and the line count of `code\*.py`.
- [ ] **Step 3:** Write the same two tables as the baseline with both columns side by side, plus the size and the line count, and what changed in her answers.
- [ ] **Step 4: Commit** `Strip: results`
