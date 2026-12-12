"""The cut (build/cut.py): copy her packages, cut the copy, and check that she still works from it.
Never touches her own .venv. Shows no window: her pages are built and drawn into pictures. Takes about a minute.

    .venv/Scripts/python.exe tests/test_cut.py
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "build"))
import cut  # noqa: E402

PACKAGES = HERE / ".venv" / "Lib" / "site-packages"


def size(folder):
    return sum(one.stat().st_size for one in folder.rglob("*") if one.is_file())


try:
    cut.cut(PACKAGES)
    raise AssertionError("cut() must refuse her own .venv")
except ValueError:
    pass

temp = Path(tempfile.mkdtemp(prefix="chel-cut-"))
try:
    copy = temp / "site-packages"
    print("copying her packages...", flush=True)
    shutil.copytree(PACKAGES, copy)
    before = size(copy)
    removed = cut.cut(copy)
    after = size(copy)
    print(f"before {before / 1e6:.0f} MB, removed {removed / 1e6:.0f} MB, after {after / 1e6:.0f} MB")
    assert removed > 150e6 and after == before - removed
    assert not (copy / "pip").exists() and not (copy / "PySide6" / "qml").exists()
    assert (copy / "PySide6" / "plugins" / "platforms" / "qwindows.dll").exists()

    # Her, from the cut copy only: -S leaves out the normal site-packages
    check = r'''
import site, sys, tempfile
from pathlib import Path
site.addsitedir(sys.argv[1])
sys.path.insert(1, sys.argv[2])
import PySide6
assert Path(PySide6.__file__).is_relative_to(sys.argv[1]), PySide6.__file__
from PySide6.QtGui import QImage, QColor, QPainter
from PySide6.QtWidgets import QApplication
app = QApplication([])
print("platform", app.platformName(), "style", app.style().name())
import chel, window  # every part she imports
import face, island, settings
from talk import Talk, Bottom
from shelf_view import ShelfView
from clips_view import ClipsView
from calendar_view import CalendarView
from system_view import SystemView
from settings_window import SettingsWindow
SettingsWindow(face.Face())  # built, not drawn: its preview needs her face to be running
pages = [Talk(), Bottom(), ShelfView(), ClipsView(), CalendarView(), SystemView()]
for one in pages:
    one.resize(one.sizeHint().expandedTo(one.minimumSizeHint()))
    assert not one.grab().isNull()
folder = Path(tempfile.mkdtemp())
for kind in ("png", "jpg", "gif", "bmp", "webp", "ico", "tiff"):
    image = QImage(16, 16, QImage.Format_ARGB32)
    image.fill(QColor("red"))
    file = folder / f"x.{kind}"
    if kind != "gif":  # Qt reads GIF but can't write it
        assert image.save(str(file)), kind
        assert not QImage(str(file)).isNull(), kind
print("all of her works from the cut copy")
'''
    run = subprocess.run([sys.executable, "-S", "-c", check, str(copy), str(HERE / "code")],
                         capture_output=True, text=True, timeout=300,
                         env={**__import__("os").environ, "QT_QPA_PLATFORM": "windows", "PYTHONUTF8": "1"})
    print(run.stdout.strip())
    assert run.returncode == 0 and "all of her works" in run.stdout, (run.returncode, run.stderr[-3000:])
finally:
    shutil.rmtree(temp, ignore_errors=True)
print("cut: all good")
