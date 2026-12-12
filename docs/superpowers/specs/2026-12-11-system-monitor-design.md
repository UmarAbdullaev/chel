# System monitor: design

11 December 2026. Part of the upgrade's small tools (docs/PLAN.md, "The upgrade"). The order: calendar, system monitor, shelf, clipboard history. This is only the system monitor. Branch `claude/system-monitor-cc2a22`, started from `calendar`.

## Why

Umar wants to see how hard his PC works, and who makes it work, at three moments: while a game runs, while Chel's models are loaded, and when the PC feels slow and he wants to know why. Two things already wait for this tool in the plan: her own GB use (it was the line under the input, now gone; `usage.py` still measures it, nothing shows it) and CPU and memory warnings (kept out of alerts on purpose). Umar asked for it to "look professional and nice".

None of the reference pictures has a monitor. The look follows the Calendar and Claude tabs: black, one accent blue, faint greys, Segoe UI and Segoe Fluent Icons.

## What Umar decided

- All three moments matter (games, her models, "why is it slow").
- Warnings: **only next to her eyes**, quietly. No sound, she doesn't say it.
- Built with **direct Windows calls in one thread** (ctypes, no new packages).
- Reading: **once a second while the tab is open, once every 30 seconds while it is closed.** Measured on his PC: CPU 0.08 ms, RAM under 0.01 ms, all 324 programs 5 ms.
- The tab row: **only the open tab shows its name, the others only their icon** (the name on hover). Five tabs did not fit in 308 px.

## Goals

- A System tab: CPU, memory, GPU and GPU memory at a glance; the busiest apps; what Chel herself uses; disk and network in one line.
- A warning next to her eyes when the CPU or memory stays high.
- Cheap: nothing heavy runs while the tab is closed.

## Non-goals

- Ending or changing apps (no "End task" button). Watch only.
- The CPU's temperature (Windows only gives it with admin rights or a driver).
- History graphs over minutes or hours, logs, saving numbers to a file.
- Fans, voltages, per-core bars.

## Anti-goals

- The monitor itself makes the PC slower (anything over about 1% of one core while the tab is open, or anything noticeable while closed).
- A warning that flickers on and off, or comes for a short spike (opening an app, a build that takes 10 seconds).
- A warning that interrupts a game: no sound, no popping her out, no talking.
- New Python packages.

## Approaches

1. **Direct Windows calls in one thread (picked).** GetSystemTimes for the CPU, GlobalMemoryStatusEx for memory, Windows' GPU counters (PDH, the ones Task Manager uses, already in `usage.py`) for the GPU on any card, NVML for the NVIDIA temperature, a process snapshot with GetProcessTimes for the busiest apps, `shutil.disk_usage` for the disk, GetIfTable2 for the network. A few ms per read.
2. Task Manager's counters (PDH) for everything. One way to ask, the same numbers as Task Manager. Not picked: the per-app counters are slow (hundreds of ms a read) for no real gain.
3. Windows' own tools (typeperf, PowerShell, wmic). Not picked: slow, can flash windows, break on other Windows languages.

## How it works

### Reading (`system.py`)

One thread, like `music.py` and `claude.py`. It sleeps between reads; the window tells it whether the tab is open.

- Tab open: every 1 second, everything below.
- Tab closed (and the "warnings" switch on): every 30 seconds, only CPU and memory, plus the busiest app's name when a warning is about to show. Switch off and tab closed: it doesn't read at all.
- CPU: the busy share since the last read (from GetSystemTimes' idle, kernel and user totals). So a closed-tab read is the average of the last 30 seconds.
- Memory: used and total GB, and the percent (GlobalMemoryStatusEx).
- GPU: the load the way Task Manager shows it (the busiest engine of the busiest card, from `\GPU Engine(*)\Utilization Percentage`), dedicated memory used (`\GPU Adapter Memory(*)\Dedicated Usage`) and the card's total. Temperature only on NVIDIA (NVML). No GPU counters (an old driver, a VM): the GPU parts show "–".
- Busiest apps: the CPU time each program used since the last read, **grouped by program name** (thirty `chrome.exe` are one "Chrome"), with their memory (working set, like Task Manager's default). The name shown is the program's own description (its file's "FileDescription"), else the exe name without ".exe". Programs Windows won't let her look at are skipped.
- Chel: her own memory and GPU memory, from `usage.py` (herself, her AI server, Mimvox).
- Disk: free GB on the Windows drive (C:).
- Network: download and upload speed of all connected adapters together, per second.
- Each kind of problem goes to her log once, not every read (like `claude.py`).

### Calls made after the review (the designer's calls, not Umar's)

- The GPU counters live in **one PDH query that `system.py` keeps open** in its thread (the load needs two samples, so the first read after starting has no GPU load: its ring shows "–" for that second).
- `usage.py` gets a plain function that reads her share right away (no thread of its own); `system.py` calls it, `usage.get()` stays for anyone else.
- The warnings don't depend on the tab: with the tab switched off and the warnings on, she still reads every 30 seconds.
- Each closed-tab read also takes the program snapshot (5 ms every 30 s), so the busiest app is always known from the last 30 seconds.
- The busiest list leaves out "System Idle Process" and "Idle". Chel's own programs are in it too, named "Chel" (her python and her AI server together), because she can be the reason it is slow.
- A CPU warning names the busiest app by CPU; a memory warning names the biggest by memory.
- Two cards (a laptop with Intel and NVIDIA): the GPU ring is the busiest card; the GPU memory ring is the card with the most dedicated memory (the real one).

### The System tab (`system_view.py`)

**Changed after Umar saw it live (11 December):** two sides like the Calendar (546 px): on the left the four rings in two rows, Chel's share and the disk and network; on the right the **nine** busiest apps. With the tab open it reads **every 2 seconds** (not every second). The sketch below is the first version.

308 px wide, like the Claude tab. From top to bottom:

```
   ╭───╮      ╭───╮      ╭───╮      ╭───╮
   │34%│      │61%│      │12%│      │40%│      four rings, the number inside
   ╰───╯      ╰───╯      ╰───╯      ╰───╯
    CPU      Memory       GPU     GPU memory
            19.5/32 GB   62°C      3.2/8 GB     faint, small

 Busiest                       CPU    Memory    a faint header; click CPU or Memory to sort
 [icon] Chrome                 12%    4.1 GB
 [icon] Visual Studio Code      6%    1.2 GB
 [icon] Steam                   3%    0.6 GB

 [eyes] Chel  2.2 GB RAM · 1.3 GB GPU          her own share, always shown
 C: 212 GB free   ↓ 1.2 MB/s   ↑ 40 KB/s        faint
```

- The rings: a thin grey track and an arc. The arc is blue (`#0a84ff`) up to 80%, amber (`#ffc36b`) from 80%, red (`#ff6b6b`) from 90%. The arc moves smoothly to a new number (about 300 ms), not in jumps.
- The busiest apps: the top 3, each with the program's own icon (Qt's QFileIconProvider on its exe path), sorted by CPU at first. Clicking "Memory" sorts by memory, until the island closes.
- Chel's line shows her eyes' small icon and is there even when she is not among the busiest. While her AI is asleep (nap), it says "Chel  0.3 GB RAM · AI asleep".
- Before the first read (the first second after opening): the rings empty, the list "Looking…".
- The tab is always there while its switch is on, like the Calendar. Order: Chel, Music, Claude, Calendar, System.

### The tab row (`tabs.py`)

- The open tab: a filled pill with its icon and name (as now).
- The others: only the icon, in a round button the height of the row; the name shows as a tooltip and to screen readers.
- Switching tabs slides the pill smoothly (about 180 ms) if it is simple to do; otherwise it just changes.

### Next to her eyes (`systeming.py`, in `beside.Row`)

- A warning comes after **two reads in a row** above the line (30 to 60 seconds of real load), and goes after **one read** below it.
- CPU: 90% or more. Memory: 90% or more. Both at once: the higher one.
- It shows a chart icon and the words in amber, with the busiest app for that one: `CPU 94% · Chrome`, `Memory 92% · Chrome`.
- Lasting, like the calendar (not a one-off). It never brings her out while she is shy and never makes a sound.
- It goes **first** in the row (Umar's call, after the review): a running timer keeps its own place, then the warning, then Claude, calendar, music, alerts. With at most three things, the warning always shows; the third lasting thing waits meanwhile.
- The lines (90%) and the two reads are constants at the top of `system.py`, easy to change.

### What she knows (`feelings.note`): the builder's call

Like the song, battery and Claude lines: `system.asked(text)` (CPU, memory, RAM, GPU, "my PC", slow, laggy, "how much memory do you use"...) adds one line at the end of her note, read fresh:
`PC: CPU 34%, memory 19.5 of 32 GB (61%), GPU 12%, GPU memory 3.2 of 8 GB. Busiest: Chrome (12% CPU, 4.1 GB). Chel uses 2.2 GB RAM and 1.3 GB GPU.`
Tested like the others (`tests/test_system_answers.py`, 6 questions about the PC, 6 other messages, 2 seeds, 2B and 4B).

### Settings (`system_page.py`)

A "System" page in the settings window:
- Show the system monitor (switch, on): the tab.
- Warnings next to her eyes (switch, on).

## Left to the builder

- Exact sizes, fonts, spacing; matching the Calendar and Claude tabs.
- The chart icon (Segoe Fluent Icons).
- How the GPU's total memory is found for non-NVIDIA cards (DXGI or the display driver's registry key); "–" if not found.
- How the reading thread is told the tab is open (a flag or an event).
- Tests: fake numbers for every read (no real counters needed), pictures of the tab drawn off screen.

## Hand check (Umar, after it's built)

- Open the System tab: the four rings move, the numbers look like Task Manager's.
- Start a game: GPU load and GPU memory go up; the game's name in the busiest apps.
- Something heavy for a minute (a build, a stress test): "CPU 9x% · …" next to her eyes after 30 to 60 seconds, gone shortly after it ends.
- Chel's line while she is awake and after Nap.
- The tab row with five tabs: only the open one has a name; the names on hover.
