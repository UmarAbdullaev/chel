"""The shelf: files dropped on her, kept as links, dragged out again (11 December). Offscreen, never her real shelf.json."""

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import settings  # noqa: E402

TEMP = Path(tempfile.mkdtemp())
settings.FILE = TEMP / "settings.json"
import shelf  # noqa: E402

REAL = shelf.FILE
real_before = REAL.read_bytes() if REAL.exists() else None
shelf.FILE = TEMP / "shelf.json"

files = []
for name in ("photo.png", "report.pdf", "notes.txt", "a very long file name that will not fit on two lines at all.docx"):
    made = TEMP / name
    made.write_text("x")
    files.append(str(made))

# ---------- The list ----------
assert shelf.add([files[0], files[1]]) == 2 and shelf.items == [files[0], files[1]]
assert shelf.add([files[1]]) == 1 and shelf.items == [files[1], files[0]]  # already on it: to the front, not twice
assert shelf.add([str(TEMP / "missing.txt")]) == 0 and len(shelf.items) == 2  # a file that isn't there
before = shelf.changed
shelf.remove(files[0])
assert shelf.items == [files[1]] and shelf.changed > before
assert Path(files[0]).exists()  # off the shelf, but the file itself stays
shelf.items = []
shelf.load()
assert shelf.items == [files[1]]  # still there after a restart
Path(files[1]).rename(TEMP / "moved.pdf")
shelf.load()
assert shelf.items == []  # moved away: off the shelf by itself
Path(TEMP / "moved.pdf").rename(files[1])
shelf.add(files)
Path(files[2]).unlink()
assert shelf.tidy() and files[2] not in shelf.items and not shelf.tidy()
shelf.FILE.write_text("not json")
shelf.load()
assert shelf.items == []  # a broken file is ignored
for n in range(shelf.MOST + 5):
    extra = TEMP / f"f{n}.txt"
    extra.write_text("x")
    shelf.add([str(extra)])
assert len(shelf.items) == shelf.MOST and shelf.items[0].endswith(f"f{shelf.MOST + 4}.txt")  # the oldest went
shelf.clear()
assert shelf.items == []
Path(files[2]).write_text("x")

# ---------- The tab ----------
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl  # noqa: E402
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QMouseEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication.instance() or QApplication([])
from shelf_view import COLUMNS, EMPTY_HIGH, FOOT, TILE_HIGH, ShelfView, two_lines  # noqa: E402

view = ShelfView()
assert not view.there() and view.wanted_height(False) == EMPTY_HIGH
view.dragging = True
assert view.there()  # while files are dragged over her
view.dragging = False
shelf.add(files)
view.move_on(0)
assert view.height() == TILE_HIGH + FOOT  # four files: one row
assert view.drag_data(files[0]).urls() == [QUrl.fromLocalFile(files[0])]
view.grab()  # draws without trouble, with and without the frame
view.dragging = True
view.grab()
view.dragging = False


def click(where):
    for kind in (QMouseEvent.MouseButtonPress, QMouseEvent.MouseButtonRelease):
        view.event(QMouseEvent(kind, QPointF(where), QPointF(where), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))


first = shelf.items[0]
click(view.cross(0).center())
assert first not in shelf.items and len(shelf.items) == 3  # the cross takes it off
click(view.clear_box().center())
assert shelf.items == []  # "Clear all"
shelf.add(files[:COLUMNS + 1] if len(files) > COLUMNS else files)
view.move_on(0)
assert view.height() == ((len(shelf.items) + COLUMNS - 1) // COLUMNS) * TILE_HIGH + FOOT
from PySide6.QtGui import QPainter, QPixmap  # noqa: E402
canvas = QPixmap(10, 10)
p = QPainter(canvas)
assert two_lines(p, "short.png", 70) == "short.png"
long = two_lines(p, Path(files[3]).name, 70)
assert long.endswith(".docx") and "…" in long  # cut in the middle, so the end stays
p.end()

# ---------- Dropping on her ----------
from window import Window  # noqa: E402

settings.values["calendar"] = settings.values["system"] = False
shelf.clear()
island = Window()
assert "shelf" not in island.tabs_now()  # nothing on it: no tab


def carrying(paths=(), text=""):
    data = QMimeData()
    if paths:
        data.setUrls([QUrl.fromLocalFile(one) for one in paths])
    if text:
        data.setText(text)
    return data


words = carrying(text="hello")
event = QDragEnterEvent(QPoint(5, 5), Qt.CopyAction | Qt.LinkAction, words, Qt.LeftButton, Qt.NoModifier)
island.dragEnterEvent(event)
assert not event.isAccepted() and not island.open  # text: she stays shut

data = carrying(files[:2])
event = QDragEnterEvent(QPoint(5, 5), Qt.CopyAction | Qt.LinkAction, data, Qt.LeftButton, Qt.NoModifier)
island.dragEnterEvent(event)
assert event.isAccepted() and island.open and island.view == "shelf" and "shelf" in island.tabs_now()
drop = QDropEvent(QPointF(5, 5), Qt.CopyAction | Qt.LinkAction, data, Qt.LeftButton, Qt.NoModifier)
island.dropEvent(drop)
assert shelf.items == files[:2] and island.view == "shelf" and not island.views["shelf"].dragging

island.dragLeaveEvent(None)
assert island.view == "shelf"  # files on it: the tab stays
shelf.clear()
one = carrying(files[:1])  # kept: the event doesn't own it
island.dragEnterEvent(QDragEnterEvent(QPoint(5, 5), Qt.CopyAction, one, Qt.LeftButton, Qt.NoModifier))
island.dragLeaveEvent(None)
assert island.view == "talk" and "shelf" not in island.tabs_now()  # dragged away again, nothing kept

settings.values["shelf"] = False
event = QDragEnterEvent(QPoint(5, 5), Qt.CopyAction, one, Qt.LeftButton, Qt.NoModifier)
island.dragEnterEvent(event)
assert not event.isAccepted()  # switched off: no shelf
settings.values["shelf"] = True

# ---------- What she knows and is told ----------
assert shelf.names(["a.png"]) == "a.png" and shelf.names(["a.png", "b.pdf"]) == "a.png and b.pdf"
assert shelf.names(["a", "b", "c", "d", "e"]) == "a, b, c and 2 more"
assert shelf.dropped(["photo.png"]) == "*just dropped a file, photo.png on your shelf. Say something short about it*"
assert shelf.dropped(["a.png", "b.pdf"]).startswith("*just dropped 2 files: a.png and b.pdf")
assert shelf.asked("what's on my shelf?") and shelf.asked("what did I drop on you") and not shelf.asked("hello there")
shelf.clear()
assert shelf.line() == "Your shelf is empty."
shelf.add(files[:2])
assert shelf.line() == f"On your shelf (2, newest first): {Path(files[0]).name} and {Path(files[1]).name}."
import feelings  # noqa: E402
feelings.FILE = TEMP / "feelings.json"
assert shelf.line() in feelings.note("what's on my shelf?") and "On your shelf" not in feelings.note("how are you?")
settings.values["shelf"] = False
assert "On your shelf" not in feelings.note("what's on my shelf?")
settings.values["shelf"] = True

# A drop tells her the names (only the names, never the folders), so she may say something
heard = []
island.shelved.connect(heard.append)
shelf.clear()
data = carrying(files[2:4])
island.dropEvent(QDropEvent(QPointF(5, 5), Qt.CopyAction | Qt.LinkAction, data, Qt.LeftButton, Qt.NoModifier))
assert heard == [[Path(files[2]).name, Path(files[3]).name]], heard
gone = carrying([str(TEMP / "not there.txt")])
island.dropEvent(QDropEvent(QPointF(5, 5), Qt.CopyAction, gone, Qt.LeftButton, Qt.NoModifier))
assert len(heard) == 1  # nothing kept: nothing to say

assert (REAL.read_bytes() if REAL.exists() else None) == real_before, "her real shelf.json changed"
print("shelf: all good")
