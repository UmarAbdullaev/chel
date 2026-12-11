"""Checks when she greets after starting or waking (by her mood, like a person), and that what she is told
without you saying it isn't printed as your words. Without starting her.

Run: .venv/Scripts/python.exe tests/test_hello.py"""

import io
import os
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import settings  # noqa: E402
settings.FILE = Path(tempfile.mkdtemp(prefix="chel-hello-")) / "settings.json"
import chel  # noqa: E402
import feelings  # noqa: E402

mood = "happy"
feelings.level = lambda now=None: (mood, [])
roll = 0.5
chel.random.random = lambda: roll

# Just started: she greets only if she feels like it, like after a nap
assert chel.greeting("wake", new=True) == chel.HELLO  # happy: 0.6
mood = "annoyed"
assert chel.greeting("wake", new=True) is None  # upset: 0.15
roll = 0.1
assert chel.greeting("wake", new=True) == chel.HELLO
roll, mood = 0.5, "happy"
assert chel.greeting("say", new=True) is None  # you typed first: she answers that instead
assert chel.greeting("back", new=False) == chel.BACK
assert chel.greeting("wake", new=False) == chel.WOKE
mood = "normal"
assert chel.greeting("back", new=False) is None  # normal: 0.4
assert chel.greeting("poked", new=False) is None

# The terminal: your words as "you:", what she is only told, faint and not as you
assert chel.heard("open the calculator") == "you:  open the calculator"
for told in (chel.HELLO, chel.POKED, chel.BACK, chel.WOKE):
    line = chel.heard(told)
    assert not line.startswith("you:") and "(told: " in line and told.strip("*") in line, line
out = io.StringIO()
with redirect_stdout(out):
    print(chel.heard(chel.HELLO))
assert "you:" not in out.getvalue()
print("hello: all good")
