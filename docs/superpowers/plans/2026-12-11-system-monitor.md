# System monitor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A System tab on the island (CPU, memory, GPU, GPU memory rings, the busiest apps, Chel's share, disk and network) and a quiet CPU/memory warning next to her eyes.

**Architecture:** `system.py` reads Windows in one thread (ctypes, PDH kept open), every 1 s while the tab is open and every 30 s otherwise, and keeps the last `Reading`. `system_view.py` draws it, `systeming.py` shows the warning in `beside.Row`, `system_page.py` has the two switches. Pure functions (CPU share, grouping, warning) are tested with fake numbers; the real reads get one smoke test.

**Tech Stack:** Python 3.12, PySide6, ctypes (kernel32, pdh, iphlpapi, nvml).

**Spec:** `docs/superpowers/specs/2026-12-11-system-monitor-design.md`

## Global Constraints

- No new Python packages. Windows calls through ctypes, like `code/alerts.py`.
- Icon letters written as `"\uXXXX"` escapes.
- Plain short sentences in comments and docs.
- Tests are plain scripts: `QT_QPA_PLATFORM=offscreen QT_QPA_FONTDIR=C:/Windows/Fonts ../../../.venv/Scripts/python.exe tests/x.py` (from the worktree; the venv is the main checkout's).
- Never start Chel on Umar's screen; pictures are drawn off screen.
- Reads: 1 s while the tab is open, 30 s while closed; nothing while closed with the warnings switch off.
- Warning: CPU or memory ≥ 90% on 2 reads in a row; gone after 1 read below. Constants `LINE = 90`, `READS = 2` at the top of `system.py`.
- Ring colours: blue `#0a84ff` under 80%, amber `#ffc36b` from 80%, red `#ff6b6b` from 90%.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never push.

## Review Focus

1. No GPU counters (VM, old driver) or a non-NVIDIA card: GPU parts are `None` and show "–"; nothing raises. (Task 1 test, Task 3 test.)
2. A program ends, or its pid is reused, between two snapshots: it gets no negative or huge CPU share. (Task 1 test.)
3. Two reads very close together, or the clock not moving: no division by zero; CPU share stays 0–100. (Task 1 test.)
4. A network adapter goes away or its counter resets: speed is 0, not negative. (Task 1 test.)
5. Opening the tab right after a 30 s read: the first open read is fresh within ~1 s; the list says "Looking…" until programs have a baseline. (Task 3 test.)

---

### Task 1: Reading the PC (`system.py`, `usage.share()`)

**Files:**
- Create: `code/system.py`
- Modify: `code/usage.py` (add `share()`)
- Test: `tests/test_system.py`

**Interfaces:**
- Produces:
  - `App` (dataclass): `name: str, path: str, cpu: float` (% of the whole CPU) `, memory: float` (GB)
  - `Reading` (dataclass): `cpu: float|None, memory: float, memory_total: float` (GB) `, gpu: float|None, gpu_memory: float|None, gpu_total: float|None` (GB) `, temperature: int|None, apps: list[App], chel_ram: float, chel_gpu: float|None, awake: bool, disk_free: float` (GB) `, down: float, up: float` (bytes/s)
  - `cpu_share(before: tuple, after: tuple) -> float|None` — tuples `(idle, kernel, user)`; kernel includes idle; None when nothing moved.
  - `group(before: dict, after: dict, seconds: float, cores: int, chel: set[int]) -> list[App]` — dicts `pid -> (exe name, path, cpu seconds, memory GB)`; grouped by exe name, Chel's pids as "Chel", "Idle"/"System Idle Process" left out, a pid absent from `before` or with a lower time counts 0 CPU; sorted by CPU, then memory.
  - `speed(before: int, after: int, seconds: float) -> float` — never negative.
  - `take(reading: Reading)` — feeds the warning state; `look() -> str|None` — e.g. `"CPU 94% · Chrome"` or `"Memory 92% · Chrome"`; `reset()`.
  - `asked(text: str) -> bool`; `line(reading: Reading|None) -> str` (spec's note shape).
  - `start()`, `watch(open: bool)`, `now() -> Reading|None`, `pause(open: bool, warnings: bool) -> float|None` (1, 30, or None = wait until something changes).
  - `usage.share() -> tuple[float, float|None]` — her RAM GB and GPU GB, read now.

- [ ] **Step 1: Write the failing tests** in `tests/test_system.py`, in the style of `tests/test_alerts.py`:

```python
assert system.cpu_share((100, 150, 50), (130, 200, 70)) == 57.14  # rounded to 2: busy (50-30+20)/(70)
assert system.cpu_share((1, 1, 1), (1, 1, 1)) is None
before = {1: ("chrome.exe", "C:/c.exe", 1.0, 1.0), 2: ("chrome.exe", "C:/c.exe", 2.0, 0.5), 3: ("Idle", "", 0, 0),
          10: ("python.exe", "C:/p.exe", 5.0, 1.5), 11: ("llama-server.exe", "C:/l.exe", 1.0, 0.7)}
after = {1: ("chrome.exe", "C:/c.exe", 1.5, 1.0), 2: ("chrome.exe", "C:/c.exe", 2.5, 0.5), 3: ("Idle", "", 9, 0),
         10: ("python.exe", "C:/p.exe", 5.2, 1.5), 11: ("llama-server.exe", "C:/l.exe", 1.0, 0.7),
         4: ("new.exe", "C:/n.exe", 50.0, 0.1), 5: ("odd.exe", "C:/o.exe", 0.1, 0.1)}
before[5] = ("odd.exe", "C:/o.exe", 3.0, 0.1)  # pid reused: lower time
apps = system.group(before, after, 1.0, 4, chel={10, 11})
assert [a.name for a in apps][:2] == ["Chrome", "Chel"]          # names: description or exe without .exe, title-cased fallback
assert apps[0].cpu == 25.0 and apps[0].memory == 1.5              # (0.5+0.5)/(1 s * 4 cores)
assert all(a.name != "Idle" for a in apps) and all(0 <= a.cpu <= 100 for a in apps)
assert system.speed(1000, 3000, 2) == 1000 and system.speed(5000, 10, 1) == 0
# Warning: two reads at 90+, gone after one below; the higher one wins; memory names the biggest by memory
system.reset(); r = lambda cpu, mem, apps=apps: reading(cpu=cpu, memory=mem * 0.32, memory_total=32, apps=apps)
system.take(r(95, 50)); assert system.look() is None
system.take(r(94, 50)); assert system.look() == "CPU 94% · Chrome"
system.take(r(40, 50)); assert system.look() is None
system.take(r(50, 92)); system.take(r(91, 93)); assert system.look().startswith("Memory 93% · ")
system.take(r(None, 50)); assert system.look() is None            # no CPU number: not a high read
assert system.pause(True, False) == 1 and system.pause(False, True) == 30 and system.pause(False, False) is None
assert system.asked("why is my pc so slow") and system.asked("how much RAM do you use") and not system.asked("hi")
assert system.line(None) == ""
assert system.line(reading(cpu=34, memory=19.5, memory_total=32, gpu=12, gpu_memory=3.2, gpu_total=8, chel_ram=2.2, chel_gpu=1.3)) == \
    "PC: CPU 34%, memory 19.5 of 32 GB (61%), GPU 12%, GPU memory 3.2 of 8 GB. Busiest: Chrome (25% CPU, 1.5 GB). Chel uses 2.2 GB RAM and 1.3 GB GPU."
assert "GPU" not in system.line(reading(gpu=None, gpu_memory=None, gpu_total=None, chel_gpu=None)).split("Busiest")[0].replace("CPU", "")
# The real reads on this PC: sane, and quick
first = system.read_all(); time.sleep(1); real = system.read_all()
assert 0 <= real.cpu <= 100 and 0 < real.memory < real.memory_total and real.disk_free > 0 and real.apps
```
(`reading(**changes)` is a test helper filling a `Reading` with the spec's sample numbers and `apps`.)

- [ ] **Step 2: Run it, expect `ModuleNotFoundError: system`.**

- [ ] **Step 3: Implement `code/system.py` and `usage.share()`.**
  GetSystemTimes; GlobalMemoryStatusEx; CreateToolhelp32Snapshot + OpenProcess(0x1000) + GetProcessTimes + K32GetProcessMemoryInfo (working set); the description from GetFileVersionInfoW / VerQueryValueW `FileDescription`, cached per path; QueryFullProcessImageNameW for the path; one PDH query kept open in the thread with `\GPU Engine(*)\Utilization Percentage` (per card: the busiest engine type summed over its processes; the ring is the busiest card) and `\GPU Adapter Memory(*)\Dedicated Usage` (the card with the most); GPU total from NVML when NVIDIA, else the display class registry key `HardwareInformation.qwMemorySize`, else None; NVML temperature; `shutil.disk_usage(os.environ["SystemDrive"] + "\\")`; GetIfTable2 for in/out octets of connected non-loopback adapters. `read_all()` does a full read; the thread keeps the last `Reading` and the previous snapshot. Chel's pids: `os.getpid()` + `leash.programs()`; `awake` from `leash.programs()` being non-empty. Each problem kind logs once (like `claude.py`). `watch(True)` wakes the thread at once.

- [ ] **Step 4: Run the test, expect `system: all good`.** Also time `read_all()`: under 30 ms after the first.

- [ ] **Step 5: Commit** `System 1: reading the PC`.

### Task 2: Tabs as icons (`tabs.py`)

**Files:** Modify `code/tabs.py`; Test: `tests/test_windows.py` (a new `tab_icons()` function, called with the others).

**Interfaces:** Produces `NAMES["system"] = ("System", "\ue9d9")`. A closed `Tab.sizeHint()` is `HIGH × HIGH`; the open one keeps icon and name.

- [ ] **Step 1: Test:** five `Tab`s, one checked: the checked one's width equals today's (icon + name), each other is 30; their sum plus 4 gaps ≤ 308; the closed ones' `toolTip()` and `accessibleName()` are their names; checking another one swaps the widths.
- [ ] **Step 2: Run, expect FAIL** (closed width 71+).
- [ ] **Step 3: Implement:** `sizeHint` by `isChecked()`; `paintEvent` centres the icon alone when closed; `toggled` already calls `updateGeometry()`.
- [ ] **Step 4: Run `tests/test_windows.py`, expect `All passed.`**
- [ ] **Step 5: Commit** `System 2: the tabs show only the open one's name`.

### Task 3: The System tab (`system_view.py`) and the window

**Files:** Create `code/system_view.py`; Modify `code/window.py` (views, `tabs_now()`, tell `system.watch()`), `code/settings.py` (`"system": ("Show the system monitor", True, "", None)`, `"system warnings": ("Warnings next to her eyes", True, "", None)`, both in `PAGE` as `"system"`), `tests/test_windows.py` (`system_tab()`; the older tests set `values["system"] = False` like the calendar).

**Interfaces:**
- Consumes: `system.now()`, `system.watch(open)`, `Reading`, `App`.
- Produces: `SystemView(read=system.now)` with `there() -> True`, `wanted_height(napping) -> int`, `move_on(dt)`, `text() -> str` (what it shows, one line per part, for tests), `sort: str` ("cpu" or "memory"), `ring_colour(percent: float|None) -> QColor`.

- [ ] **Step 1: Test:**
  - `values["system"] = True` → `island.tabs_now()[-1] == "system"`; False → not there.
  - `show_tab("system")` → `system.watch` was called with True; `show_tab("talk")` → False; the island closing → False.
  - `SystemView(read=lambda: None)`: `text()` contains `"Looking…"`.
  - With the spec's sample `Reading`: `text()` has `"34%"`, `"19.5/32 GB"`, `"62°C"`, `"3.2/8 GB"`, `"Chrome"`, `"Chel  2.2 GB RAM · 1.3 GB GPU"`, `"C: 212 GB free"`, `"↓ 1.2 MB/s"`, `"↑ 40 KB/s"`.
  - GPU `None`: the GPU and GPU memory rings say `"–"`. `awake=False`: `"Chel  0.3 GB RAM · AI asleep"`.
  - `ring_colour(79)` is blue, `(80)` amber, `(90)` red, `(None)` the grey track.
  - A click on the "Memory" header sorts by memory (`view.sort == "memory"`, first app the biggest); `show_tab("talk")` puts it back to `"cpu"`.
  - `move_on(0.1)` moves a ring part of the way, `move_on(1)` all of it (the ~300 ms ease).
  - Save a picture of the tab with the sample numbers to `docs/upgrade/pictures/system_tab.png`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.** Painted widgets like `calendar_view.py` (rings 56 px, 4 px arc, number 15 px DemiBold inside, label 12 px, faint sub-line 11 px; the list 3 rows of 30 px with a 16 px icon from `QFileIconProvider().icon(QFileInfo(path))`, cached; footer 12 px faint). Icon letters from Segoe Fluent Icons as escapes; her eyes' icon as in the Chel tab. `there()` returns True; `tabs_now()` adds `"system"` last when `values["system"]`.
- [ ] **Step 4: Run, expect `All passed.`; look at the picture.**
- [ ] **Step 5: Commit** `System 3: the System tab`.

### Task 4: The warning next to her eyes (`systeming.py`)

**Files:** Create `code/systeming.py`; Modify `code/island.py` (`self.systeming` first in `Row([...])`, `update(..., system=None)`), `code/window.py` (passes `system=system.look() if values["system warnings"] else None`); Test: `tests/test_windows.py` (`system_beside()`).

**Interfaces:** `Look` like `calendaring.Look`: `update(words: str|None, t, dt)`, `shown()`, `one_off() -> False`, `brings_out() -> False`, `words()`, `text()`, `width()`, `draw(...)`; amber `#ffc36b` text, chart icon `"\ue9d9"`.

- [ ] **Step 1: Test:** a `Row` with the warning plus Claude, calendar and music all shown, `room=3` → the warning is `chosen[0]` and the music is left out; with no warning the other three show; `brings_out()` False; `width()` capped like `calendaring.WIDEST`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run, expect `All passed.`** Save `docs/upgrade/pictures/system_beside.png` (her body with the warning).
- [ ] **Step 5: Commit** `System 4: the warning next to her eyes`.

### Task 5: The System page and starting it

**Files:** Create `code/system_page.py`; Modify `code/settings_window.py` (`NAMES["system"] = ("System", "\ue9d9")`, before Components), `code/chel.py` (`system.start()` with the others), `tests/test_windows.py` (page list now has `"system"` / `"System"` before Components; switching "system" off hides the tab).

- [ ] **Step 1: Test** the page list and that flipping the page's switches changes `values["system"]` / `values["system warnings"]`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** like `alerts_page.py` (one `Card`, two `Row`s with `Switch`, icons `"\ue9d9"` and `"\ue7ba"`).
- [ ] **Step 4: Run all offscreen tests, expect each to pass.**
- [ ] **Step 5: Commit** `System 5: the System page`.

### Task 6: She knows (`feelings.note`) and her answers

**Files:** Modify `code/feelings.py` (`if settings.values["system"] and system.asked(text) and (pc := system.line(system.now()))`); Create `tests/test_system_answers.py` (copy of `tests/test_calendar_answers.py` with the spec's line and cases: "How's my PC doing?", "Why is my computer slow?", "How much RAM am I using?", "Is my GPU busy?", "What's using my CPU?", "How much memory do you use?" and the same 6 others; system words for the "not asked" check: "cpu", "chrome", "gpu", "memory", "ram").

- [ ] **Step 1: Test** in `tests/test_system.py`: `feelings.note("why is my pc slow")` contains `"PC: CPU"` (with `system.now` faked); `feelings.note("hi")` doesn't.
- [ ] **Step 2: Run, expect FAIL.** **Step 3: Implement.** **Step 4: Run, expect pass.**
- [ ] **Step 5: Run `tests/test_system_answers.py`** with the 2B and the 4B in the background, a live progress bar in a Terminal tab. Record the scores.
- [ ] **Step 6: Commit** `System 6: she knows how the PC is doing`.

### Task 7: Results in the plan

- [ ] Write the results, the pictures, the review's outcome and Umar's hand check (from the spec) under the upgrade section of `docs/PLAN.md`; tick the "system monitor" item; untested ideas (a minute of history behind the rings, per-core bars) under "Suggestions to review at the end".
- [ ] Commit `System 7: results and hand check`.
