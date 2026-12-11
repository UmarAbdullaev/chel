"""Checks her settings window and the island, without showing them (11 December, the upgrade).

Her real files are not touched: settings, memory, chat and feelings are pointed at a temporary folder,
and the test checks that her real settings.json is the same afterwards.
Run: .venv\\Scripts\\python.exe tests\\test_windows.py"""

import os
import sys
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QPA_FONTDIR"] = "C:/Windows/Fonts"  # the offscreen screen has no fonts of its own
ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "code"))

import feelings  # noqa: E402
import memory  # noqa: E402
import names  # noqa: E402
import settings  # noqa: E402

REAL = ROOT / "settings.json"
real_before = REAL.read_bytes() if REAL.exists() else None
FOLDER = Path(tempfile.mkdtemp(prefix="chel-windows-"))
settings.FILE, feelings.FILE = FOLDER / "settings.json", FOLDER / "feelings.json"
memory.FACTS, memory.CHAT = FOLDER / "memory.json", FOLDER / "chat.json"

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QLineEdit  # noqa: E402

app = QApplication([])

from face import Face  # noqa: E402
from settings_window import SettingsWindow  # noqa: E402
from window import Window  # noqa: E402


def pages():
    made = SettingsWindow(Face())
    assert list(made.pages) == ["chel", "memories", "components"], list(made.pages)
    assert [made.list.item(at).text() for at in range(made.list.count())] == ["Chel", "Memories", "Components"]
    made.open()
    assert made.page() == "chel"
    made.open("components")
    assert made.page() == "components" and made.components.isVisible()
    made.hide()
    made.open()
    assert made.page() == "components"  # the one you saw last
    made.close()


def hides_slider():
    made = SettingsWindow(Face())
    made.open("chel")
    slider, number = made.chel.controls["hides"]
    slider.setValue(3)
    assert settings.values["hides"] == 4 and number.text() == "4 s", (settings.values["hides"], number.text())
    slider.setValue(0)
    assert settings.values["hides"] == 0 and number.text() == "Never"
    slider.setValue(1)
    assert number.text() == "2 s"
    made.close()


def reset():
    made = SettingsWindow(Face())
    settings.values.update(place=.2, ai="qwen-4b", size=130, body=False)
    made.chel.reset()
    assert settings.values["size"] == settings.START["size"] and settings.values["body"] is True
    assert settings.values["place"] == .2 and settings.values["ai"] == "qwen-4b"
    made.close()


def memories_edit():
    with memory.lock:
        memory.me.update(memory.fresh())
    memory.change("add", "plays guitar")
    made = SettingsWindow(Face())
    made.open("memories")
    page = made.memories
    lines = [one for one in page.scroll.widget().findChildren(QLineEdit) if one.property("fact") == "plays guitar"]
    assert len(lines) == 1, "the fact is not in the list"
    line = lines[0]
    line.setFocus()
    line.setText("plays the piano")
    QTest.keyClick(line, Qt.Key_Escape)  # Escape: what was there comes back
    assert line.text() == "plays guitar" and memory.find("plays guitar")[0] is not None
    line.setFocus()
    line.setText("plays the piano")
    line.editingFinished.emit()  # what Enter does, also off screen
    assert memory.find("plays the piano")[0] is not None and memory.find("plays guitar")[0] is None
    page.name.setText("Omar")
    page.name.editingFinished.emit()
    assert names.name() == "Omar", names.name()
    made.close()


def island_has_only_talk():
    island = Window()
    assert not hasattr(island, "options") and not hasattr(island, "memories")
    gear = [one for one in island.talk.findChildren(type(island.nap)) if one.toolTip() == "Settings"]
    assert len(gear) == 1, "no gear on the island"
    gear[0].click()
    assert island.settings_window.isVisible()
    island.settings_window.close()


def parts_opens_components():
    island = Window()
    island.moment("parts", "", "")
    assert island.settings_window.isVisible() and island.settings_window.page() == "components"
    island.settings_window.close()


for test in (pages, hides_slider, reset, memories_edit, island_has_only_talk, parts_opens_components):
    test()
    print(f"{test.__name__}: passed")

assert (REAL.read_bytes() if REAL.exists() else None) == real_before, "her real settings.json changed"
print("All passed.")
