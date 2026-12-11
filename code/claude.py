"""Knows what each Claude Code session on this PC is doing: working, waiting for you, or idle, and which just finished.

Claude Code keeps one small file for each open session in ~/.claude/sessions/<pid>.json, with its name, its folder and its
status. Seen on 11 December, Claude Code 2.1.335. It is not an official feature: if an update changes it, she finds no
sessions and writes it in her log once. She only reads those files: never the .key files next to them, never anything
from inside a session, and she changes nothing.

It reads them in its own thread once a second and keeps what it read last, for the Claude tab (claude_view.py), the line
next to her eyes (clauding.py), and her voice (chel.announce() through start()). take() turns a new reading into news; the
tests give it made-up files."""

import ctypes
import json
import re
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

import log

FOLDER = Path.home() / ".claude" / "sessions"
EVERY = 1.0  # seconds between two looks
NEEDS_WORDS = 6  # seconds "Claude needs you · ..." shows in words, then it is a small icon until it doesn't wait any more
DONE_FOR = 4  # seconds "Done · ..." shows
ORDER = {"waiting": 0, "busy": 1, "idle": 2}


@dataclass
class Session:
    pid: int
    name: str  # what Claude Code calls it, or its folder's name
    folder: str  # the last part of its folder
    status: str  # "busy", "idle" or "waiting"
    since: float  # seconds since 1970, when its status changed
    desktop: bool  # in the Claude app, not in a terminal
    cwd: str = ""  # its whole folder
    session_id: str = ""  # Claude Code's name for the session: its record is projects/<folder>/<session_id>.jsonl


sessions = []  # in the order of the tab
before = None  # pid: status of the last reading, None before the first
seen_finish = set()  # pids she saw go from working to idle since she started
needs_at = done_at = -999.0  # when a session last began to wait, and last finished (time.monotonic())
done_name = needs_name = ""
started = False


def reset():
    """Forget everything, as if she just started. For the tests."""
    global sessions, before, needs_at, done_at
    sessions, before, needs_at, done_at = [], None, -999.0, -999.0
    seen_finish.clear()


def found():
    """Is Claude Code on this PC?"""
    return FOLDER.parent.exists()


def alive(pid):
    """Is that process still running?"""
    handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)  # only to ask how it is
    if not handle:
        return False
    code = ctypes.c_ulong()
    ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
    ctypes.windll.kernel32.CloseHandle(handle)
    return code.value == 259  # still active


def read(folder, alive=alive):
    """The open sessions in this folder. Files that are half written, broken, or left by a process that is gone are skipped."""
    found = []
    try:
        files = list(folder.glob("*.json"))
    except OSError:
        return []
    for file in files:
        try:  # everything in the file, so one odd file (a Claude Code update, a pid too big) only skips itself
            data = json.loads(file.read_text(encoding="utf-8"))
            pid, status = int(data["pid"]), str(data["status"])
            since = float(data.get("statusUpdatedAt") or 0) / 1000
            if status not in ORDER or not alive(pid):
                continue
        except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, ctypes.ArgumentError):
            continue
        place = Path(str(data.get("cwd") or "")).name
        found.append(Session(pid, str(data.get("name") or "").strip() or place or "a session", place, status,
                             since, data.get("entrypoint") == "claude-desktop", str(data.get("cwd") or ""),
                             str(data.get("sessionId") or "")))
    return found


def take(found, t):
    """A new reading at time t (time.monotonic()). Returns the news: ("done", session) or ("needs", session)."""
    global sessions, before, needs_at, done_at, done_name, needs_name
    sessions = sorted(found, key=lambda s: (ORDER[s.status], -s.since))
    first, before_now = before is None, before or {}
    before = {s.pid: s.status for s in found}
    if first:
        return []
    news = []
    for s in found:
        was = before_now.get(s.pid)
        if s.status == "waiting" and was in ("busy", "idle"):
            news.append(("needs", s))
        elif s.status == "idle" and was in ("busy", "waiting"):
            news.append(("done", s))
            seen_finish.add(s.pid)
    news.sort(key=lambda one: (one[0] != "needs", one[1].pid))
    if any(kind == "needs" for kind, _ in news):
        needs_at, needs_name = t, next(s.name for kind, s in news if kind == "needs")
    if any(kind == "done" for kind, _ in news):
        done_at, done_name = t, next(s.name for kind, s in news if kind == "done")
    return news


def now():
    """The open sessions: waiting ones first, then working ones, then the rest, the newest first."""
    return sessions


PROJECTS = Path.home() / ".claude" / "projects"  # where Claude Code keeps each session's record
REPLY = 700  # letters of Claude's last reply she gets, the rest is "…"
TAIL = 1 << 20  # bytes read from the end of a record: they can be many MB, the last reply is near the end
ABOUT = re.compile(r"\b(claude|sessions?)\b", re.IGNORECASE)


def last_reply(s, projects=PROJECTS):
    """Claude's last words to you in this session, on one line and cut to REPLY letters. "" if they can't be found.

    Only read when you ask her about Claude, see line(). Umar wants her to know it (11 December); it stays on this PC."""
    if not (s.cwd and s.session_id):
        return ""
    record = projects / re.sub(r"[^A-Za-z0-9]", "-", s.cwd) / f"{s.session_id}.jsonl"
    try:
        with open(record, "rb") as opened:
            opened.seek(max(0, record.stat().st_size - TAIL))
            lines = opened.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    for raw in reversed(lines):
        try:
            entry = json.loads(raw)
            if entry.get("type") != "assistant":
                continue
            parts = entry["message"]["content"]
            words = " ".join(part.get("text", "") for part in parts if isinstance(part, dict) and part.get("type") == "text")
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        words = " ".join(words.split())
        if words:
            return words if len(words) <= REPLY else words[:REPLY].rsplit(" ", 1)[0] + "…"
    return ""


def asked(text):
    """Is your message about Claude Code?"""
    return bool(ABOUT.search(text))


def minutes(seconds):
    gone = max(1, round(seconds / 60))
    if gone < 90:
        return f"{gone} minute{'s' if gone != 1 else ''}"
    return f"about {round(gone / 60)} hours"


def line(wall, projects=PROJECTS):
    """The line about Claude Code in her note, see feelings.note(): what each session does, and for the ones that
    finished, Claude's last reply. "" without sessions. wall: time.time()."""
    said = []
    for s in recent(wall):
        name = f'"{" ".join(s.name.split())}"' + (f" (in {s.folder})" if s.folder else "")
        if s.status == "busy":
            said.append(f"{name} is still working on it right now.")
        elif s.status == "waiting":
            said.append(f"{name} waits for them to answer a question.")
        else:
            reply = last_reply(s, projects).replace('"', "'")
            said.append(f"{name} finished {minutes(wall - s.since)} ago" + (f", Claude's last reply: \"{reply}\"" if reply else "."))
    return "Claude Code, their AI coder, in each chat: " + " ".join(said) if said else ""


QUIET = 30 * 60  # seconds: a session that is idle for longer leaves the Claude tab (Umar, 11 December)


def recent(wall):
    """The sessions for the Claude tab: not the ones that have been idle for longer than QUIET. wall: time.time()."""
    return [s for s in now() if s.status != "idle" or wall - s.since < QUIET]


def finished(s):
    """Did she see this one finish since she started? Then the tab says "done", else "idle"."""
    return s.pid in seen_finish and s.status == "idle"


def look(t):
    """What shows next to her eyes: ("needs", name), ("waiting", ""), ("done", name), ("working", "") or None."""
    waiting = [s for s in sessions if s.status == "waiting"]
    if waiting and t - needs_at < NEEDS_WORDS:
        return "needs", f"{len(waiting)} sessions" if len(waiting) > 1 else waiting[0].name
    if waiting:
        return "waiting", ""
    if t - done_at < DONE_FOR:
        return "done", done_name
    if any(s.status == "busy" for s in sessions):
        return "working", ""
    return None


# ---------- Its window ----------

class Entry(ctypes.Structure):  # Windows' PROCESSENTRY32W
    _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD), ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t),
                ("module", wintypes.DWORD), ("threads", wintypes.DWORD), ("parent", wintypes.DWORD),
                ("priority", ctypes.c_long), ("flags", wintypes.DWORD), ("file", ctypes.c_wchar * 260)]


def parents():
    """pid: the pid of the process that started it, for every running process."""
    found = {}
    snapshot = ctypes.windll.kernel32.CreateToolhelp32Snapshot(2, 0)
    if snapshot in (0, -1):
        return found
    entry = Entry()
    entry.size = ctypes.sizeof(Entry)
    more = ctypes.windll.kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
    while more:
        found[entry.pid] = entry.parent
        more = ctypes.windll.kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    ctypes.windll.kernel32.CloseHandle(snapshot)
    return found


def windows():
    """pid: its first visible window with a title."""
    found = {}
    user = ctypes.windll.user32

    def one(window, _):
        if user.IsWindowVisible(window) and user.GetWindowTextLengthW(window) and not user.GetWindow(window, 4):  # not owned
            pid = wintypes.DWORD()
            user.GetWindowThreadProcessId(window, ctypes.byref(pid))
            found.setdefault(pid.value, window)
        return True
    user.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(one), 0)
    return found


def window_of(s):
    """The window a session runs in: the Claude app, or the terminal. Found by going up from its process. 0 if none."""
    up, shown, pid = parents(), windows(), s.pid
    for _ in range(12):
        if pid in shown:
            return shown[pid]
        pid = up.get(pid)
        if not pid:
            break
    return 0


def in_front(s):
    """Are you in the window this session runs in?"""
    window = window_of(s)
    return bool(window) and ctypes.windll.user32.GetForegroundWindow() == window


def bring_forward(s):
    """Show the window this session runs in. For the Claude app that is the app, not that exact session."""
    window = window_of(s)
    if not window:
        log.write(f"claude: no window found for {s.name}")
        return
    user = ctypes.windll.user32
    if user.IsIconic(window):
        user.ShowWindow(window, 9)  # back from the taskbar
    user.SetForegroundWindow(window)


def names(sessions):
    """A, A and B, A, B and C."""
    named = [s.name for s in sessions]
    return named[0] if len(named) == 1 else f"{', '.join(named[:-1])} and {named[-1]}"


def sentence(news):
    """What she says about the news. Fixed words, not her AI's: instant and always right."""
    needs = [s for kind, s in news if kind == "needs"]
    done = [s for kind, s in news if kind == "done"]
    if needs and done:
        return f"Claude needs you in {names(needs)}, and is done with {names(done)}."
    if needs:
        return f"Claude needs you in {names(needs)}."
    if done:
        return f"Claude is done with {names(done)}."
    return ""


def to_say(news, *, switched_on, fullscreen, in_front):
    """What she says about this news, or "": not when it is switched off, in a game, or about the window you are in."""
    if not switched_on or fullscreen:
        return ""
    return sentence([(kind, s) for kind, s in news if not in_front(s)])


def start(on_news=lambda news: None):
    """Start looking. Once. on_news gets each list of news, in the thread."""
    global started
    if started:
        return
    started = True
    threading.Thread(target=watch, args=(on_news,), daemon=True, name="claude").start()


def watch(on_news):
    said_empty = False
    said = set()  # the problems already in her log: each only once, not every second
    while True:
        try:
            news = take(read(FOLDER), time.monotonic())
            if found() and not sessions and not said_empty and FOLDER.exists() and any(FOLDER.glob("*.json")):
                log.write("claude: there are session files, but none could be read. Maybe Claude Code changed them")
                said_empty = True
            for kind, s in news:
                log.write(f"claude: {s.name} {'needs you' if kind == 'needs' else 'is done'}")
            if news:
                on_news(news)
        except Exception as error:  # never stop looking
            problem = f"claude: {type(error).__name__}: {error}"
            if problem not in said:
                said.add(problem)
                log.write(problem)
        time.sleep(EVERY)
