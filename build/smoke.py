"""Runs inside the built copy, with its own Python: build/out/Chel/python/python.exe build/smoke.py
Checks that everything she needs is in the copy, and nothing comes from her .venv. Shows no window."""

import os
import sys
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "windows"
APP = Path(sys.executable).resolve().parents[1]
assert sys.version_info[:3] == (3, 12, 10), sys.version
assert not any(".venv" in one for one in sys.path), sys.path

import PySide6  # noqa: E402
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

assert Path(PySide6.__file__).is_relative_to(APP), PySide6.__file__
app = QApplication([])
import chel  # noqa: E402,F401  every part she imports
import face  # noqa: E402
import google_signin  # noqa: E402
import home  # noqa: E402
import startup  # noqa: E402
from calendar_view import CalendarView  # noqa: E402
from clips_view import ClipsView  # noqa: E402
from settings_window import SettingsWindow  # noqa: E402
from shelf_view import ShelfView  # noqa: E402
from talk import Bottom, Talk  # noqa: E402

assert home.APP == APP and home.DATA != APP, (home.APP, home.DATA)
assert startup.command() == f'"{APP / "python" / "pythonw.exe"}" "{APP / "code" / "chel.py"}"', startup.command()
print("Google Calendar:", "included" if google_signin.client() else "not included")
SettingsWindow(face.Face())
for one in (Talk(), Bottom(), ShelfView(), ClipsView(), CalendarView()):
    one.resize(one.sizeHint())
    assert not one.grab().isNull()
folder = Path(tempfile.mkdtemp())
for kind in ("png", "jpg", "webp", "ico", "tiff"):
    image = QImage(8, 8, QImage.Format_ARGB32)
    image.fill(QColor("red"))
    assert image.save(str(folder / f"x.{kind}")) and not QImage(str(folder / f"x.{kind}")).isNull(), kind
import sherpa_onnx  # noqa: E402,F401
import espeakng_loader  # noqa: E402

assert Path(espeakng_loader.get_library_path()).exists()
print("the built copy works")
