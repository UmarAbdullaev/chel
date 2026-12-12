"""The shelf: files you dropped on her, to drag out again later (11 December).

Only links to the files, never copies: the files stay where they are. The list is kept in shelf.json, next to
settings.json, so it is still there after a restart. A file that was moved or deleted drops off the shelf by itself.
"""

import json
import re
from pathlib import Path

FILE = Path(__file__).parents[1] / "shelf.json"
MOST = 24  # files on the shelf; the oldest goes when a new one comes

items = []  # paths, as strings, newest first
changed = 0  # goes up whenever the list changes, so the tab knows to redraw


def load():
    """What was on the shelf last time, without the files that are gone. A broken file is ignored."""
    global items
    try:
        found = [str(one) for one in json.loads(FILE.read_text(encoding="utf-8"))]
    except (OSError, ValueError, TypeError):
        found = []
    items = [one for one in found if Path(one).exists()][:MOST]
    touch()


def save():
    try:
        FILE.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass  # the shelf still works this time, it just won't be there after a restart


def touch():
    global changed
    changed += 1


def add(paths):
    """Put these files on the shelf, newest first. Ones already on it move to the front. Returns how many were added."""
    global items
    new = [str(Path(one)) for one in paths if one and Path(one).exists()]
    if not new:
        return 0
    fresh = list(dict.fromkeys(new))
    items = (fresh + [one for one in items if one not in fresh])[:MOST]
    save()
    touch()
    return len(fresh)


def remove(path):
    global items
    items = [one for one in items if one != path]
    save()
    touch()


def clear():
    global items
    items = []
    save()
    touch()


ASKS = re.compile(r"\b(shelf|shelved|(drop|dropped|gave|give|put) (on|to)? ?you)\b")


def asked(text):
    return bool(ASKS.search(text.lower()))


def names(found, most=3):
    """'photo.png', 'photo.png and report.pdf', or 'a.png, b.pdf, c.txt and 2 more'."""
    shown = found[:most]
    left = len(found) - len(shown)
    if left:
        return ", ".join(shown) + f" and {left} more"
    return shown[0] if len(shown) == 1 else ", ".join(shown[:-1]) + " and " + shown[-1]


def line():
    """For her note when he asks about the shelf: what is on it, newest first."""
    if not items:
        return "Your shelf is empty."
    return f"On your shelf ({len(items)}, newest first): {names([Path(one).name for one in items], 8)}."


def dropped(found):
    """What she is told when he drops files on her, as if he had typed it."""
    what = f"a file, {found[0]}" if len(found) == 1 else f"{len(found)} files: {names(found)}"
    return f"*just dropped {what} on your shelf. Say something short about it*"


def tidy():
    """Drop files that were moved or deleted since. Returns True if any were."""
    global items
    kept = [one for one in items if Path(one).exists()]
    if kept == items:
        return False
    items = kept
    save()
    touch()
    return True
