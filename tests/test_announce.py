"""Checks that Claude Code's news becomes a wish for her to say it, only when it should, without starting her.

Run: .venv/Scripts/python.exe tests/test_announce.py"""

import os
import sys
import tempfile
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import settings  # noqa: E402
settings.FILE = Path(tempfile.mkdtemp(prefix="chel-announce-")) / "settings.json"
import chel  # noqa: E402
import claude  # noqa: E402
import presence  # noqa: E402

done = claude.Session(pid=1, name="Barber queue", folder="divanda", status="idle", since=0, desktop=True)


def wishes():
    """Claude Code's news, in its own queue: ("announce", (words, when))."""
    found = []
    while not chel.heard_news.empty():
        found.append(("announce", chel.heard_news.get()))
    return found


# The news waits until she is done: it never cuts off her answer, an alarm or her hello
chel.body.key_held = lambda: False
presence.fullscreen = lambda: False
claude.in_front = lambda s: False
chel.announce([("done", done)])
assert chel.wishes.empty()
chel.check()  # doesn't raise Interrupted
wishes()


presence.fullscreen = lambda: False
claude.in_front = lambda s: False
chel.announce([("done", done)])
got = wishes()
assert len(got) == 1 and got[0][0] == "announce" and got[0][1][0] == "Claude is done with Barber queue.", got
assert abs(got[0][1][1] - time.monotonic()) < 1

settings.values["claude aloud"] = False
chel.announce([("done", done)])
assert wishes() == []
settings.values["claude aloud"] = True
settings.values["claude"] = False
chel.announce([("done", done)])
assert wishes() == []
settings.values["claude"] = True

claude.in_front = lambda s: True
chel.announce([("done", done)])
assert wishes() == []
claude.in_front = lambda s: False
presence.fullscreen = lambda: True
chel.announce([("done", done)])
assert wishes() == []
print("announce: all good")
