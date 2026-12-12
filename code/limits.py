"""Plan limits: how much of the 5-hour and weekly Claude limits you used, for the Claude tab. Off until you switch it on.

Not through your Claude login: Anthropic's rules say other apps may not use it (code.claude.com/docs/en/legal-and-compliance).
Claude Code itself gives its status line the limits after each answer, for Pro, Max and Ultra plans
(code.claude.com/docs/en/statusline). So while "Plan limits" is on, her own small step (statusline.py) runs as Claude Code's
status line: it saves the limits in limits.json and then runs the status line that was there before, so that one looks
the same. Switching it off puts Claude Code's setting back exactly as it was."""

import json
import math
import sys
import time
from pathlib import Path

import settings
from settings import values
import home

ROOT = Path(__file__).parents[1]
FILE = home.file("limits.json")  # what her step saved last (not in git)
CLAUDE_SETTINGS = Path.home() / ".claude" / "settings.json"
SCRIPT = Path(__file__).with_name("statusline.py")
WINDOWS = {"five_hour": "5 h", "seven_day": "Week"}


def command():
    """How Claude Code starts her step: this Python, and the script."""
    python = Path(sys.executable).with_name("python.exe")  # not pythonw.exe: Claude Code reads what it prints
    return f'"{python.as_posix()}" "{SCRIPT.as_posix()}"'


def mine(line):
    """Is this her step? Only with her script's whole path: your own statusline.py is never taken for hers."""
    return isinstance(line, dict) and SCRIPT.as_posix() in str(line.get("command", ""))


def load(file):
    """Claude Code's settings, and how the file is written (its line ends and whether it ends with one)."""
    try:
        with open(file, encoding="utf-8", newline="") as opened:  # as it is, with its line ends
            raw = opened.read()
    except FileNotFoundError:
        return {}, "\n", True
    end = "\r\n" if "\r\n" in raw else "\n"
    return json.loads(raw), end, raw.endswith(end)


def save(file, data, end, last):
    """Write it the way Claude Code writes it: two spaces, the same line ends."""
    file.parent.mkdir(parents=True, exist_ok=True)
    with open(file, "w", encoding="utf-8", newline="") as written:  # newline="": the line ends exactly as given
        written.write(json.dumps(data, indent=2, ensure_ascii=False).replace("\n", end) + (end if last else ""))


def switch_on(file=CLAUDE_SETTINGS):
    """Put her step in front of the status line that is there, and remember that one."""
    data, end, last = load(file)
    old = data.get("statusLine")
    if mine(old):
        return
    values["old status line"] = old if isinstance(old, dict) else {}
    settings.save()
    line = {"type": "command", "command": command()}
    if isinstance(old, dict) and "refreshInterval" in old:
        line["refreshInterval"] = old["refreshInterval"]  # so the old one refreshes as often as before
    data["statusLine"] = line
    save(file, data, end, last)


def switch_off(file=CLAUDE_SETTINGS):
    """Put back the status line that was there before, or none."""
    data, end, last = load(file)
    if not mine(data.get("statusLine")):
        return
    old = values.get("old status line") or {}
    if old:
        data["statusLine"] = old
    else:
        del data["statusLine"]
    values["old status line"] = {}
    settings.save()
    save(file, data, end, last)


def read(now):
    """The limits her step saved, without the windows that are over: {"five_hour": {"used": 62, "resets_at": ...}, ...}."""
    try:
        saved = json.loads(FILE.read_text(encoding="utf-8"))
        return {key: one for key, one in saved.items() if key in WINDOWS and one["resets_at"] > now}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


def resets_in(seconds):
    """resets in 2 h 14 min, resets in 3 d 0 h"""
    minutes = max(1, math.ceil(seconds / 60))
    if minutes < 60:
        return f"resets in {minutes} min"
    hours, minutes = divmod(minutes, 60)
    if hours < 24:
        return f"resets in {hours} h {minutes} min"
    return f"resets in {hours // 24} d {hours % 24} h"


def text(found):
    """5 h: 62% · resets 18:00 · Week: 30%"""
    parts = []
    if hours := found.get("five_hour"):
        parts += [f"5 h: {hours['used']}%", f"resets {time.strftime('%H:%M', time.localtime(hours['resets_at']))}"]
    if week := found.get("seven_day"):
        parts.append(f"Week: {week['used']}%")
    return " · ".join(parts)
