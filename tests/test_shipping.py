"""Shipping, piece 1 (12 December): "Talk to Chel" and "Her eyes" switches, island-only mode, the first-start question.
Offscreen, never her real settings, never a real download."""

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import settings  # noqa: E402

TEMP = Path(tempfile.mkdtemp())
REAL = settings.FILE
real_before = REAL.read_bytes() if REAL.exists() else None
settings.FILE = TEMP / "settings.json"

# ---------- Settings: the question only for a new install ----------
settings.load()
assert settings.values["asked"] is False and settings.values["talk"] is True and settings.values["face"] is True
settings.FILE.write_text(json.dumps({"size": 110}))  # settings from before the question
settings.load()
assert settings.values["asked"] is True  # you already have her: she doesn't ask
settings.FILE.write_text(json.dumps({"asked": False}))
settings.load()
assert settings.values["asked"] is False
assert "talk" in settings.SETTINGS and "face" in settings.SETTINGS and "talk" not in settings.PAGE  # on the Chel page

# ---------- Her window ----------
from PySide6.QtGui import QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication.instance() or QApplication([])
import parts  # noqa: E402
import window as window_module  # noqa: E402
from window import Window  # noqa: E402

settings.values.update(calendar=False, system=False, asked=False, talk=True)
real_ready, real_card = parts.ready, parts.big_card
parts.ready, parts.big_card = (lambda: False), (lambda: True)
try:
    assert window_module.first_cost().startswith("I'd download ") and "GB" in window_module.first_cost()
    island = Window()
    asked = []
    island.settings_window.components.start_setup = asked.append  # never a real download
    pressed = []
    island.pressed.connect(pressed.append)
    assert not island.talk.question.isHidden() and island.tabs_now() == ["talk"]  # she asks in the Chel tab
    assert not window_module.talking()  # not before you answered

    # Yes: the parts that fit this PC, by herself
    island.talk.yes.click()
    assert settings.values["asked"] and settings.values["talk"] and asked == ["full"] and pressed == ["wake"]
    assert island.talk.question.isHidden()
    parts.big_card = lambda: False
    settings.values["asked"] = False
    island2 = Window()
    island2.settings_window.components.start_setup = asked.append
    island2.talk.answer(True)
    assert asked[-1] == "light"  # no big NVIDIA card: the light setup

    # Not now: her AI stays off, the island and its tools work
    settings.values.update(asked=False, talk=True)
    island3 = Window()
    gone = []
    island3.pressed.connect(gone.append)
    island3.talk.not_now.click()
    assert settings.values["asked"] and not settings.values["talk"] and gone == []  # it was off already while she asked
    assert "later in Settings" in island3.talk.label.text()
    assert island3.tabs_now() == ["talk"]  # nothing else to show: the Chel tab says how to switch her on
    settings.values["calendar"] = True
    assert island3.tabs_now() == ["calendar"]  # with other tabs, no Chel tab while her AI is off
    settings.values["calendar"] = False

    # Island-only: eyes open, no input, no Nap; Settings and Quit stay
    island3.moment("no ai", "", "")
    assert island3.bottom.input.isHidden() and island3.bottom.nap.isHidden() and not island3.off
    assert island3.face.state == "rest" and not island3.face.napping
    assert "switched off" in island3.talk.label.text()
    island3.bottom.more.click()
    island3.bottom.more.click()
    assert island3.bottom.input.isHidden()  # closing the menu doesn't bring the input back
    island3.moment("waking", "", "")
    assert not island3.bottom.input.isHidden() and not island3.bottom.nap.isHidden()

    # Switched on again in settings: her life hears "wake"
    settings.values["talk"] = True
    island3.follow_talk()
    assert gone[-1] == "wake"

    # While she gets her parts, the Chel tab says how far
    island3.settings_window.components.wanted = "light"
    island3.settings_window.components.progress = lambda: (1_200_000_000, 1_900_000_000)
    island3.off = True
    island3.follow_talk()
    assert island3.talk.label.text().startswith("Getting my parts: 1.2 of 1.9 GB")
    shown = []
    island3.open_settings = shown.append
    island3.moment("parts", "", "")
    assert shown == [] and island3.view == "talk"  # she doesn't open Components while she gets them herself
    island3.settings_window.components.wanted = ""
    island3.moment("parts", "", "")
    assert shown == ["components"]

    # "Her eyes" off: a plain island
    drawn = []
    island3.face.draw = lambda *a: drawn.append(1)
    island3.tick()  # one step, so she has a place to be drawn at
    image = QImage(600, 120, QImage.Format_ARGB32)
    for on in (True, False):
        settings.values["face"] = on
        p = QPainter(image)
        island3.live.draw(p, 1)
        p.end()
    assert drawn == [1]  # drawn with the switch on, not with it off
    settings.values["face"] = True
finally:
    parts.ready, parts.big_card = real_ready, real_card

# ---------- Her life without her AI ----------
import chel  # noqa: E402


class Told:
    def __init__(self):
        self.said = []
        self.settings_window = type("S", (), {"components": type("C", (), {"wanted": ""})()})()

    def tell(self, *what):
        self.said.append(what[0])


chel.window = Told()
slept, rang = [], []
real_sleep, real_ring = chel.body.sleep, chel.ring
chel.body.sleep = lambda: slept.append(1)
chel.ring = lambda text, asleep: rang.append((text, asleep))
try:
    settings.values.update(talk=False, asked=True)
    chel.wishes.put(("say", "hello"))  # typed to her while it is off: nothing
    chel.wishes.put(("ring", "Tea"))
    chel.wishes.put(("quit", ""))
    assert chel.without_ai() == ("quit", "")
    assert slept and rang == [("Tea", True)] and chel.window.said == ["no ai", "no ai"]
    settings.values["talk"] = True
    chel.wishes.put(("wake", ""))
    assert chel.without_ai() == ("wake", "")  # switched on: she wakes
finally:
    chel.body.sleep, chel.ring = real_sleep, real_ring

# ---------- Piece 2: her files in the user folder ----------
import home  # noqa: E402

assert settings.FILE != REAL or REAL.parent == home.DATA  # settings live in DATA now
assert REAL.parent == home.DATA and REAL.parent != home.APP
old, new = TEMP / "old", TEMP / "new"
(old / "logs").mkdir(parents=True)
(old / "settings.json").write_text('{"size": 90}')
(old / "memory.json").write_text("{}")
(old / "memory-broken-20261201-101010.json").write_text("{}")
(old / "logs" / "chel.log").write_text("x")
(old / "models").mkdir()
new.mkdir()
(new / "memory.json").write_text('{"kept": 1}')  # already in the new place: never overwritten
moved = home.move_old(old, new)
assert sorted(moved) == ["logs", "memory-broken-20261201-101010.json", "settings.json"], moved
assert (new / "settings.json").read_text() == '{"size": 90}' and (new / "logs" / "chel.log").exists()
assert (new / "memory.json").read_text() == '{"kept": 1}' and (old / "memory.json").exists()
assert (old / "models").is_dir() and not (new / "models").exists()  # her parts stay where they are
assert home.move_old(old, new) == []  # only once

# ---------- Piece 4: cleanup for strangers ----------
# Voices from films and games are not offered; the ones with a known licence are
offered = {id for id, part in parts.ALL.items() if part.kind == "voice" and part.offered}
assert not offered & set(parts.NOT_OFFERED) and {"amy", "cori", "kokoro", "vits-piper-en_GB-jarvis-high"} <= offered
assert parts.NOT_OFFERED == ["glados"]  # Umar: keep Fortune, Clove and Jarvis
import workshop  # noqa: E402

listed = []
page = workshop.ComponentsPage()
real_card, real_there = workshop.ComponentsPage.part_card, parts.Part.there
workshop.ComponentsPage.part_card = lambda self, id, *a: listed.append(id)
try:
    parts.Part.there = lambda self: False  # a stranger's PC: nothing downloaded
    page.make()
    assert "amy" in listed and not set(listed) & set(parts.NOT_OFFERED), listed
    listed.clear()
    parts.Part.there = lambda self: self is parts.ALL["glados"]  # a copy that already has one keeps it
    page.make()
    assert "glados" in listed
finally:
    workshop.ComponentsPage.part_card, parts.Part.there = real_card, real_there

# Google: no setup steps or "Choose file" for strangers
import google_signin  # noqa: E402

assert not hasattr(google_signin, "take_client_file")

assert (REAL.read_bytes() if REAL.exists() else None) == real_before, "her real settings.json changed"
print("shipping: all good")

# ---------- Every light voice as loud as Amy (Umar: "jarvis seems a bit low") ----------
import numpy as np  # noqa: E402
import lightvoice  # noqa: E402

t = np.linspace(0, 1, 22050, dtype=np.float32)
for level in (0.05, 0.1, 0.5):  # a quiet voice like Jarvis, a normal one, a loud one like GLaDOS
    made = lightvoice.even(level * np.sin(2 * np.pi * 220 * t).astype(np.float32))
    loud = 20 * np.log10(np.sqrt(np.mean(made[np.abs(made) > 1e-3] ** 2)))
    assert abs(loud + 19.5) < 1 and np.max(np.abs(made)) <= 1.0 and made.dtype == np.float32, (level, loud)
whisper = lightvoice.even(0.01 * np.sin(2 * np.pi * 220 * t).astype(np.float32))
assert abs(np.max(np.abs(whisper)) - 0.01 * lightvoice.MOST_GAIN) < 1e-3  # at most 4 times louder
assert not lightvoice.even(np.zeros(50, np.float32)).any()  # silence stays silent
assert np.max(np.abs(lightvoice.even(np.full(100, 1e-4, np.float32)))) <= 1e-4  # no noise blown up
print("voices: all as loud")

# ---------- A model file chosen anywhere on the PC (Umar, 12 December) ----------
from PySide6.QtWidgets import QPushButton  # noqa: E402

real_dialog, real_warning = workshop.QFileDialog.getOpenFileName, workshop.QMessageBox.warning
settings.values.update({"own ais": [], "ai": ""})
elsewhere = TEMP / "my models"
elsewhere.mkdir()
model = elsewhere / "Mistral-Small-Q4.gguf"
model.write_bytes(b"GGUF")
eyes_part = elsewhere / "mmproj-Mistral.gguf"
eyes_part.write_bytes(b"GGUF")
warned = []
try:
    workshop.QMessageBox.warning = lambda *a: warned.append(a[2])
    page = workshop.ComponentsPage()
    workshop.QFileDialog.getOpenFileName = lambda *a: (str(eyes_part), "")
    page.choose_model()
    assert warned and settings.values["own ais"] == [] and settings.values["ai"] == ""  # only the picture part: no
    workshop.QFileDialog.getOpenFileName = lambda *a: (str(model), "")
    page.choose_model()
    page.choose_model()  # twice: still once on the list
    key = str(model.resolve())
    assert settings.values["own ais"] == [key] and settings.values["ai"] == key
    assert parts.ais()[key] == ("Mistral-Small-Q4", model.resolve()) and parts.pick("ai", parts.ais()) == key
    page.make()
    words = [one.text() for one in page.findChildren(QPushButton)]
    assert "Choose a model file…" in words and "Forget" in words
    saved = json.loads(settings.FILE.read_text())
    assert saved["own ais"] == [key] and saved["ai"] == key  # remembered after a restart
    settings.FILE.write_text(json.dumps({**saved, "own ais": [key, 5, None]}))
    settings.load()
    assert settings.values["own ais"] == [key]  # broken entries dropped
    model.rename(elsewhere / "moved.gguf")
    assert key not in parts.ais()  # moved or deleted: not there, she picks another one
    (elsewhere / "moved.gguf").rename(model)
    page.forget_model(key)
    assert settings.values["own ais"] == [] and settings.values["ai"] == "" and model.exists()  # the file stays
    assert key not in parts.ais()
finally:
    workshop.QFileDialog.getOpenFileName, workshop.QMessageBox.warning = real_dialog, real_warning
    settings.values.update({"own ais": [], "ai": ""})
print("own model files: all good")
