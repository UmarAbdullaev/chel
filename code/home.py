"""Where her files are (shipping, 12 December).

Her program (code, sounds, docs) is in APP, which can't be written to once she is installed in Program Files.
Everything she writes (settings, memories, chat, mood, timers, logs, the shelf, the clipboard history, the calendar,
her parts) is in DATA: %LOCALAPPDATA%\\Chel, one folder per Windows user. CHEL_HOME puts it somewhere else.

Before this, it was all next to her code. move_old() moves it over once, at the start. The models folder stays where
it is when it is already there (it can be 19 GB), so a copy from git keeps using it.
"""

import os
import shutil
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("CHEL_HOME") or Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Chel")
# What she used to keep next to her code, moved by move_old(). The models folder is not in it, see above
OLD = ["settings.json", "memory.json", "chat.json", "feelings.json", "alarms.json", "shelf.json", "clipboard.dat",
       "calendar.json", "limits.json", "logs"]


def file(name):
    """One of her files, like file("settings.json")."""
    return DATA / name


def models():
    """Where her parts are: next to her code if that folder was there before, otherwise in DATA."""
    old = APP / "models"
    return old if old.is_dir() and any(old.iterdir()) else DATA / "models"


def make():
    try:
        DATA.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass  # then saving fails later and says so, as before


def move_old(app=None, data=None):
    """Move what she kept next to her code into DATA, once. Something already in DATA is never overwritten.
    Returns the names that were moved."""
    app, data = app or APP, data or DATA
    data.mkdir(parents=True, exist_ok=True)
    moved = []
    for name in OLD + [one.name for one in app.glob("memory-broken-*.json")] + [one.name for one in app.glob("chat-broken-*.json")]:
        old, new = app / name, data / name
        if old.exists() and not new.exists():
            try:
                shutil.move(str(old), str(new))
                moved.append(name)
            except OSError:
                pass  # it stays where it is, and she starts with the normal values for it
    return moved


make()
