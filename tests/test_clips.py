"""Clipboard history: what you copied, newest first, never private copies, never in a file (12 December). Offscreen."""

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import settings  # noqa: E402

TEMP = Path(tempfile.mkdtemp())
settings.FILE = TEMP / "settings.json"
import clips  # noqa: E402

# ---------- The list ----------
assert clips.copied("hello", now=100) and clips.items == [("hello", 100)]
assert not clips.copied("   \n ") and not clips.copied("")  # nothing to keep
assert not clips.copied("x" * (clips.LONGEST + 1))
secret = 'application/x-qt-windows-mime;value="ExcludeClipboardContentFromMonitorProcessing"'
assert not clips.copied("hunter2", ["text/plain", secret]) and len(clips.items) == 1  # a password manager's copy
assert not clips.copied("hunter2", ['application/x-qt-windows-mime;value="CanIncludeInClipboardHistory"'])
clips.copied("world", now=200)
clips.copied("hello", now=300)
assert clips.items == [("hello", 300), ("world", 200)]  # copied again: to the top, not twice
for n in range(clips.MOST + 3):
    clips.copied(f"thing {n}")
assert len(clips.items) == clips.MOST and clips.items[0][0] == f"thing {clips.MOST + 2}"
before = clips.changed
clips.remove(clips.items[0][0])
assert len(clips.items) == clips.MOST - 1 and clips.changed > before
clips.clear()
assert clips.items == []
assert clips.short("  a\n\n  b\tc ") == "a b c"
assert [clips.ago(0, s) for s in (5, 300, 7200, 90000, 3 * 86400)] == ["now", "5 min", "2 h", "yesterday", "3 days"]
assert not hasattr(clips, "FILE")  # never written anywhere

# ---------- The tab ----------
from PySide6.QtCore import QPointF, Qt  # noqa: E402
from PySide6.QtGui import QMouseEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication.instance() or QApplication([])
from clips_view import FOOT, ROW, ClipsView  # noqa: E402


class Board:  # stands in for the real clipboard, so the test never changes yours
    def __init__(self):
        self.text = None

    def setText(self, text):
        self.text = text
        clips.copied(text)  # what the real one does through her window


board = Board()
view = ClipsView(board)
assert not view.there()
clips.copied("first", now=1)
clips.copied("second line\nof two", now=2)
view.move_on(0)
assert view.there() and view.height() == 2 * ROW + FOOT
view.grab()


def click(where):
    for kind in (QMouseEvent.MouseButtonPress, QMouseEvent.MouseButtonRelease):
        view.event(QMouseEvent(kind, QPointF(where), QPointF(where), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))


click(view.row(1).center())
assert board.text == "first" and clips.items[0][0] == "first" and view.flash[0] == "first"  # copied again, to the top
view.move_on(5)
assert view.flash is None
click(view.cross(1).center())
assert [one[0] for one in clips.items] == ["first"]  # the cross takes it out
view.move_on(0)
click(view.clear_box().center())
assert clips.items == []

# ---------- Her window ----------
from window import Window  # noqa: E402

settings.values["calendar"] = settings.values["system"] = False
island = Window()
assert "clips" not in island.tabs_now()
real = QApplication.clipboard()
saved = real.text()
try:
    real.setText("copied in another app")
    island.copied()
    assert clips.items[0][0] == "copied in another app" and "clips" in island.tabs_now()
    settings.values["clipboard"] = False
    real.setText("while it was off")
    island.copied()
    assert clips.items[0][0] != "while it was off" and "clips" not in island.tabs_now()
finally:
    settings.values["clipboard"] = True
    real.setText(saved)
print("clipboard: all good")
