"""Where her files are (shipping, 12 December).

Her program (code, sounds, docs) is in APP. Where she writes (settings, memories, chat, mood, timers, logs, the shelf,
the clipboard history, the calendar, her parts) depends on which copy she is:
- installed (build/build.py, with her own Python next to the code): %LOCALAPPDATA%\\Chel, because her program folder
  is replaced on every update. The uninstaller can delete it.
- the copy you work on (from git, with .venv): next to her code, as always, in git-ignored files. So testing the
  installer, and uninstalling it, never touches your own Chel (Umar, 12 December).
CHEL_HOME puts it somewhere else, for both.
"""

import os
from pathlib import Path

APP = Path(__file__).resolve().parents[1]


def installed(app=APP):
    """Is this the installed copy? It has its own Python next to the code (see build/build.py)."""
    return (app / "python" / "python312._pth").exists()


def data_folder(app=APP, environ=os.environ):
    if environ.get("CHEL_HOME"):
        return Path(environ["CHEL_HOME"])
    if installed(app):
        return Path(environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Chel"
    return app


DATA = data_folder()


def file(name):
    """One of her files, like file("settings.json")."""
    return DATA / name


def models():
    """Where her parts are."""
    return DATA / "models"


def make():
    try:
        DATA.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass  # then saving fails later and says so, as before


make()
