"""Clipboard history: text, pictures and files, newest first, never private copies, saved encrypted (12 December).
Offscreen, never your real clipboard or clipboard.dat."""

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

REAL = clips.FILE
real_before = REAL.read_bytes() if REAL.exists() else None
clips.FILE = TEMP / "clipboard.dat"
settings.values["clipboard keep"] = True

# ---------- Text ----------
assert clips.copied("hello", now=100) and clips.items[0].text == "hello"
assert not clips.copied("   \n ") and not clips.copied("")
assert not clips.copied("x" * (clips.LONGEST + 1))
secret = 'application/x-qt-windows-mime;value="ExcludeClipboardContentFromMonitorProcessing"'
assert not clips.copied("hunter2", ["text/plain", secret]) and len(clips.items) == 1  # a password manager's copy
asks = 'application/x-qt-windows-mime;value="CanIncludeInClipboardHistory"'
assert clips.says_no([asks], lambda _: b"\x00\x00\x00\x00")  # a password manager: "don't keep this"
assert not clips.says_no([asks], lambda _: b"\x01\x00\x00\x00")  # the Snipping Tool: "keep it" (screenshots were skipped)
assert not clips.says_no(["text/plain"], lambda _: b"")
assert not clips.copied("hunter2", [asks], no=True)
assert clips.copied("a screenshot's tag says yes", [asks, 'application/x-qt-windows-mime;value="CanUploadToCloudClipboard"'])
clips.remove(clips.items[0])
clips.copied("world", now=200)
clips.copied("hello", now=300)
assert [(one.text, one.when) for one in clips.items] == [("hello", 300), ("world", 200)]  # to the top, not twice

# ---------- Pictures and files ----------
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication.instance() or QApplication([])
from window import png_bytes  # noqa: E402

image = QImage(120, 80, QImage.Format_RGB32)
image.fill(QColor("#336699"))
png = png_bytes(image)
assert png.startswith(b"\x89PNG")
assert clips.copied_image(png) and clips.items[0].kind == "image" and clips.items[0].words() == "Picture"
assert not clips.copied_image(png, [secret]) and not clips.copied_image(b"x" * (clips.BIGGEST + 1))
clips.copied_image(png)
assert sum(one.kind == "image" for one in clips.items) == 1  # the same picture again: to the top, not twice
report = TEMP / "report.pdf"
report.write_text("x")
other = TEMP / "notes.txt"
other.write_text("x")
assert clips.copied_files([str(report)]) and clips.items[0].words() == "report.pdf"
clips.copied_files([str(report), str(other)])
assert clips.items[0].words() == "2 files: report.pdf, notes.txt"

# ---------- Saved, encrypted, and read back ----------
saved = clips.FILE.read_bytes()
assert b"hello" not in saved and b"report.pdf" not in saved and b"PNG" not in saved  # unreadable on the disk
before = [one.key() for one in clips.items]
clips.items = []
clips.load()
assert [one.key() for one in clips.items] == before and clips.items[[o.kind for o in clips.items].index("image")].png == png
other.unlink()
clips.load()
assert all(str(other) not in one.files for one in clips.items)  # files that are gone drop out
clips.FILE.write_bytes(b"not encrypted at all")
clips.load()
assert clips.items == []  # a broken file is ignored
clips.copied("after the broken file")
assert clips.FILE.exists()
settings.values["clipboard keep"] = False
clips.follow_setting()
assert not clips.FILE.exists()  # switched off: nothing on the disk
clips.copied("while off")
assert not clips.FILE.exists()
settings.values["clipboard keep"] = True
clips.follow_setting()
assert clips.FILE.exists()  # switched on again: saved

for n in range(clips.MOST + 3):
    clips.copied(f"thing {n}")
assert len(clips.items) == clips.MOST and clips.items[0].text == f"thing {clips.MOST + 2}"
clips.clear()
assert clips.items == []
assert clips.short("  a\n\n  b\tc ") == "a b c"
assert [clips.ago(0, s) for s in (5, 300, 7200, 90000, 3 * 86400)] == ["now", "5 min", "2 h", "yesterday", "3 days"]

# ---------- The tab ----------
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl  # noqa: E402
from PySide6.QtGui import QMouseEvent  # noqa: E402
from clips_view import FOOT, PICTURE_ROW, ROW, ClipsView, mime_for  # noqa: E402


class Board:  # stands in for the real clipboard, so the test never changes yours
    def __init__(self):
        self.data = None

    def setMimeData(self, data):
        self.data = data


board = Board()
view = ClipsView(board)
assert not view.there()
clips.copied("first", now=1)
clips.copied_image(png, now=2)
clips.copied_files([str(report)], now=3)
view.move_on(0)
assert view.there() and view.height() == 2 * ROW + PICTURE_ROW + FOOT
view.grab()


def click(where):
    for kind in (QMouseEvent.MouseButtonPress, QMouseEvent.MouseButtonRelease):
        view.event(QMouseEvent(kind, QPointF(where), QPointF(where), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))


click(view.row(2).center())
assert board.data.text() == "first" and view.flash[0] == "text:first"
click(view.row(1).center())
assert not board.data.imageData().isNull()  # the picture goes back as a picture
click(view.row(0).center())
assert board.data.urls() == [QUrl.fromLocalFile(str(report))]  # the file goes back as the file
assert mime_for(clips.items[2]).text() == "first"
view.move_on(5)
assert view.flash is None
click(view.cross(2).center())
assert [one.kind for one in clips.items] == ["files", "image"]
view.move_on(0)
click(view.clear_box().center())
assert clips.items == []

# A copied picture file (claude_icon.png) shows its picture, fitted into the row
icon_file = TEMP / "claude_icon.png"
QImage(64, 64, QImage.Format_RGB32).save(str(icon_file))
photo = TEMP / "photo.jpg"
QImage(3000, 2000, QImage.Format_RGB32).save(str(photo))
clips.copied_files([str(icon_file)])
clips.copied_files([str(photo)])
clips.copied_files([str(report)])
view.move_on(0)
assert [one.picture_file() for one in clips.items] == [False, True, True]
assert view.height() == ROW + 2 * PICTURE_ROW + FOOT
view.grab()
assert {one.key() for one in clips.items[1:]} <= view.pictures and clips.items[0].key() not in view.pictures
from clips_view import THUMB, small_picture  # noqa: E402
for path in (icon_file, photo):
    size = small_picture(str(path), THUMB * 2, THUMB).deviceIndependentSize()
    assert size.width() <= THUMB * 2 + 0.5 and size.height() <= THUMB + 0.5, (path.name, size)
assert small_picture(str(report), THUMB, THUMB) is None
clips.clear()

# ---------- Her window: files first, then text, then a picture ----------
from window import Window  # noqa: E402

settings.values["calendar"] = settings.values["system"] = False
island = Window()
assert "clips" not in island.tabs_now()
real = QApplication.clipboard()
try:
    real.setText("copied in another app")
    island.copied()
    assert clips.items[0].text == "copied in another app" and "clips" in island.tabs_now()
    real.setImage(image)
    island.copied()
    assert clips.items[0].kind == "image"
    shot = QMimeData()  # what the Snipping Tool puts: a picture, and "yes, keep it in the history"
    shot.setImageData(image.copy(0, 0, 60, 40))
    shot.setData(asks, b"\x01\x00\x00\x00")
    real.setMimeData(shot)
    island.copied()
    assert clips.items[0].kind == "image" and len(clips.items[0].png) != len(png)
    secret_copy = QMimeData()
    secret_copy.setText("hunter2")
    secret_copy.setData(asks, b"\x00\x00\x00\x00")
    real.setMimeData(secret_copy)
    island.copied()
    assert clips.items[0].text != "hunter2"
    both = QMimeData()
    both.setUrls([QUrl.fromLocalFile(str(report))])
    both.setText(str(report))
    real.setMimeData(both)
    island.copied()
    assert clips.items[0].kind == "files"  # Explorer's copy: the file, not its name as text
    settings.values["clipboard"] = False
    real.setText("while it was off")
    island.copied()
    assert clips.items[0].text != "while it was off" and "clips" not in island.tabs_now()
finally:
    settings.values["clipboard"] = True
    clips.clear()

assert (REAL.read_bytes() if REAL.exists() else None) == real_before, "your real clipboard.dat changed"
print("clipboard: all good")
