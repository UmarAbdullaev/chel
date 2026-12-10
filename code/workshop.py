"""Her components window: here you download the parts she is made of, and pick which ones she uses. parts.py knows the parts.

It opens by itself when she can't wake up without it. Otherwise it is in her settings."""

import os

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QScrollArea, QVBoxLayout, QWidget

import parts
import settings
import startup
from island import font
from settings import values

EVERY = 300  # milliseconds between two looks at what changed, only while the window is open
MIMVOX_PAGE = "https://github.com/tarpetos/mimvox"

# The two ready-made setups: name, what it is, what to download, and what it picks.
SETUPS = {
    "light": ("Light", "Runs on any PC. She understands less and has a simple voice. A big enough NVIDIA card makes her faster, but she can do without.", parts.LIGHT,
              {"ai": "qwen-2b", "runner": "llama", "runs on": "", "speech": "light"}),
    "full": ("Full", "Her best AI, on an NVIDIA card with 4 GB or more. With Mimvox she also has her own voices.", parts.FULL,
             {"ai": "qwen-4b", "runner": "", "runs on": "", "speech": ""}),
}

STYLE = """
QWidget#workshop, QScrollArea, QWidget#inside { background: #0b0b0c; border: 0; }
QLabel { color: #dcdcdc; background: transparent; }
QLabel#faint { color: #9a9a9a; }
QLabel#bad { color: #ff9d8a; }
QFrame#card { background: #161618; border-radius: 14px; }
QFrame#card[used="true"] { background: #14212b; }
QPushButton { min-height: 30px; border: 0; border-radius: 15px; padding: 0 14px; background: #2c2c2e; color: #fff; }
QPushButton:hover { background: #3a3a3c; }
QPushButton:pressed { background: #48484a; }
QPushButton:focus { border: 2px solid #4ab6ff; }
QPushButton:disabled { background: transparent; color: #8a8a8a; }
QPushButton#main { background: #4ab6ff; color: #00131f; }
QPushButton#main:hover { background: #6cc4ff; }
QPushButton#main:disabled { background: transparent; color: #7fcbff; }
QProgressBar { min-height: 4px; max-height: 4px; border: 0; border-radius: 2px; background: #3a3a3c; }
QProgressBar::chunk { border-radius: 2px; background: #4ab6ff; }
QScrollBar:vertical { width: 8px; background: transparent; }
QScrollBar::handle:vertical { border-radius: 4px; background: #5a5a5c; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
"""


def size(number):
    return f"{number / 1e9:.1f} GB" if number >= 1e9 else f"{max(1, round(number / 1e6))} MB"


def text(words="", name="", big=0):
    made = QLabel(words, wordWrap=True, textFormat=Qt.PlainText)
    made.setObjectName(name)
    if big:
        made.setFont(font(big, QFont.DemiBold))
    return made


def button(words, do, main=False):
    made = QPushButton(words)
    made.setObjectName("main" if main else "")
    made.setCursor(Qt.PointingHandCursor)
    made.clicked.connect(lambda: do())
    return made


def using():
    """The parts she would wake up with now."""
    ais, runners, ears = parts.ais(), parts.runners(), parts.ears()
    return parts.pick("ai", ais), parts.pick("runner", runners), parts.on_card(), parts.pick("speech", parts.speeches()), parts.pick("ears", ears), str(parts.mimvox())


class Card(QFrame):
    """One thing in the window: its name, a line about it, and its buttons."""

    def __init__(self, name, about, *buttons):
        super().__init__()
        self.setObjectName("card")
        self.about = text(about, "faint")
        self.bar = QProgressBar(textVisible=False, maximum=1000)
        self.bar.hide()
        words = QVBoxLayout(spacing=3)
        words.addWidget(text(name, big=14))
        words.addWidget(self.about)
        words.addWidget(self.bar)
        row = QHBoxLayout(self, spacing=8)
        row.setContentsMargins(16, 12, 12, 12)
        row.addLayout(words, 1)
        for one in buttons:
            one.setAccessibleName(f"{one.text()} {name}")
            row.addWidget(one, 0, Qt.AlignVCenter)

    def use(self, on):
        """Is it the one she uses?"""
        if self.property("used") != on:
            self.setProperty("used", on)
            self.style().unpolish(self)
            self.style().polish(self)

    def say(self, words, bad=False):
        name = "bad" if bad else "faint"
        if self.about.objectName() != name:
            self.about.setObjectName(name)
            self.about.style().unpolish(self.about)
            self.about.style().polish(self.about)
        self.about.setText(words)


class Workshop(QWidget):
    again = Signal()  # she has to wake up again, with the new parts

    def __init__(self):
        super().__init__(None, Qt.Window)
        self.setObjectName("workshop")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("Chel's components")
        self.setFont(font(13))
        self.setStyleSheet(STYLE)
        self.resize(620, 740)
        self.setMinimumSize(480, 400)
        self.awake = lambda: False  # window.py replaces this: is she awake?
        self.woke_with = None  # the parts she woke up with
        self.wanted = ""  # the setup that is used as soon as everything is downloaded
        self.shown = None  # what is in the window, to see if it has to be made again
        self.updates = []

        top = QVBoxLayout()
        top.setContentsMargins(24, 20, 24, 12)
        top.addWidget(text("Components", big=20))
        self.hint = text("", "faint")
        self.restart = button("Wake her now", self.again.emit, main=True)
        row = QHBoxLayout(spacing=12)
        row.addWidget(self.hint, 1)
        row.addWidget(self.restart)
        top.addLayout(row)
        self.scroll = QScrollArea(widgetResizable=True, horizontalScrollBarPolicy=Qt.ScrollBarAlwaysOff)
        whole = QVBoxLayout(self, spacing=0)
        whole.setContentsMargins(0, 0, 0, 0)
        whole.addLayout(top)
        whole.addWidget(self.scroll, 1)
        self.timer = QTimer(self, interval=EVERY)
        self.timer.timeout.connect(self.refresh)

    def open(self):
        self.refresh()
        self.show()
        self.raise_()
        self.activateWindow()
        self.timer.start()

    def closeEvent(self, event):
        """Downloads go on when the window is closed. Only a setup you picked still has to be looked after."""
        if not self.wanted:
            self.timer.stop()
        super().closeEvent(event)

    def woke(self):
        """She wakes up now, with the parts that are picked."""
        self.woke_with = using()

    # ---------- What you see ----------

    def refresh(self):
        self.finish_setup()
        if not self.isVisible() and self.shown:
            if not self.wanted:
                self.timer.stop()
            return
        now = (list(parts.ais()), list(parts.ears()), list(parts.runners()), list(parts.speeches()), str(parts.mimvox()), using(),
               self.wanted, self.awake(), startup.on(), [values[key] for key in ("ai", "runner", "runs on", "speech", "ears")],
               {id: (part.there(), id in parts.jobs and parts.jobs[id].running()) for id, part in parts.ALL.items()})
        if now != self.shown:
            self.shown = now
            self.make()
        for update in self.updates:
            update()
        changed = self.awake() and self.woke_with not in (None, now[5])
        self.restart.setVisible(parts.ready() and (changed or not self.awake()))
        self.restart.setText("Restart her now" if changed else "Wake her now")
        self.hint.setText("She needs at least an AI and llama.cpp to wake up. Pick a setup to get everything." if not parts.ready() else
                          "Your changes count from the next time she wakes up." if changed else "What she is made of. Change anything you like.")

    def make(self):
        """Fill the window. The place you scrolled to stays."""
        at = self.scroll.verticalScrollBar().value()
        self.updates = []
        inside = QWidget()
        inside.setObjectName("inside")
        self.column = QVBoxLayout(inside, spacing=8)
        self.column.setContentsMargins(24, 4, 24, 24)

        self.title("Setup")
        for id in SETUPS:
            self.setup_card(id)
        self.startup_card()

        ais = parts.ais()
        self.title("AI", "Any other .gguf file works too, if you put it in the models folder.")
        for id, part in parts.ALL.items():
            if part.kind == "ai":
                self.part_card(id, "ai", id, ais)
        for id, (name, _) in ais.items():
            if id not in parts.ALL:
                self.own_card(name, "ai", id, ais)
        self.choice("It runs on", "runs on", {"": "Automatic", "card": "Video card", "processor": "Processor"},
                    f"Now: {'the video card' if parts.on_card() else 'the processor'}.")

        runners = parts.runners()
        self.title("What runs the AI")
        self.part_card("llama", "runner", "llama", runners)
        if "mimvox" in runners:
            self.own_card("From Mimvox", "runner", "mimvox", runners, "Made for NVIDIA cards.")

        speeches = parts.speeches()
        self.title("Voice", "Which voice she has is in her settings, next to Voice.")
        self.choice("She speaks with", "speech", {"": "Automatic", **{id: {"none": "No voice"}.get(id, name) for id, name in speeches.items()}},
                    f"Now: {speeches[parts.pick('speech', speeches)]}.")
        self.mimvox_card()
        for id, part in parts.ALL.items():
            if part.kind == "voice":
                self.part_card(id)

        ears = parts.ears()
        self.title("Hearing")
        for id, part in parts.ALL.items():
            if part.kind == "ears":
                self.part_card(id, "ears", part.place, ears)
            elif part.kind == "people":
                self.part_card(id)
        for id, (name, _) in ears.items():
            if not any(part.place == id for part in parts.ALL.values()):
                self.own_card(name, "ears", id, ears)

        self.column.addSpacing(8)
        self.column.addWidget(button("Open the models folder", self.open_folder), 0, Qt.AlignLeft)
        self.column.addStretch()
        self.scroll.setWidget(inside)
        inside.layout().activate()
        QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(at))

    def title(self, name, about=""):
        if self.column.count():
            self.column.addSpacing(14)
        self.column.addWidget(text(name, big=15))
        if about:
            self.column.addWidget(text(about, "faint"))

    def setup_card(self, id):
        name, about, needed, picks = SETUPS[id]
        missing = [one for one in needed if not parts.ALL[one].there()]
        used = not missing and parts.pick("ai", parts.ais()) == picks["ai"] and all(values[key] == value for key, value in picks.items() if key != "ai")
        if self.wanted == id:
            do = button("Stop", self.stop_setup)
        elif used:
            do = button("In use", lambda: None, main=True)
            do.setEnabled(False)
        else:
            do = button(f"Get it ({size(sum(parts.ALL[one].size for one in missing))})" if missing else "Use", lambda: self.start_setup(id), main=True)
        best = (id == "full") == parts.big_card()
        card = Card(name + (" - best for this PC" if best else ""), about, do)
        card.use(used)
        self.column.addWidget(card)
        if self.wanted == id:
            card.bar.show()

            def update():
                total = sum(parts.ALL[one].size for one in needed)
                done = sum(parts.ALL[one].size if parts.ALL[one].there() else parts.jobs[one].done if one in parts.jobs else 0 for one in needed)
                card.bar.setValue(round(1000 * done / total))
                card.say(f"{size(done)} of {size(total)}. You can close this window, it goes on.")
            self.updates.append(update)

    def startup_card(self):
        on = startup.on()
        self.column.addWidget(Card("Start with Windows", "She wakes up by herself when you log in." if on else "Now you start her yourself.",
                                   button("Switch off" if on else "Switch on", lambda: self.start_with_windows(not on), main=not on)))

    def part_card(self, id, key="", value="", there=()):
        """A part from the list. With a key, you can pick it: it is the setting, and value is what it becomes."""
        part, job = parts.ALL[id], parts.jobs.get(id)
        used = bool(key) and part.there() and parts.pick(key, there) == value
        buttons = []
        if job and job.running():
            buttons.append(button("Stop", lambda: parts.stop(id)))
        elif not part.there():
            buttons.append(button(f"Get it ({size(part.size)})", lambda: self.get(id)))
        else:
            if key:
                pick = button("In use" if used else "Use", lambda: self.pick(key, value))
                pick.setEnabled(not used)
                buttons.append(pick)
            else:
                there = button("Downloaded", lambda: None)
                there.setEnabled(False)
                buttons.append(there)
            # While she is awake, she can have it open. And the voices she knows only fit the part they were learned with.
            if not (self.awake() and (used or not key)) and part.kind != "people":
                buttons.append(button("Delete", lambda: self.delete(id)))
        card = Card(part.name, part.about, *buttons)
        card.use(used)
        self.column.addWidget(card)

        def update():
            job = parts.jobs.get(id)
            running = bool(job) and job.running()
            card.bar.setVisible(running)
            if running:
                card.bar.setValue(round(1000 * job.done / part.size))
                card.say({"waiting": "Waiting for the others", "checking": "Checking", "unpacking": "Unpacking", "setting up": "Setting up"}.get(
                    job.doing, f"{size(job.done)} of {size(part.size)}"))
            elif job and job.doing == "failed":
                card.say(job.problem, bad=True)
            else:
                card.say(part.about)
        self.updates.append(update)

    def own_card(self, name, key, value, there, about="You put it there yourself."):
        used = parts.pick(key, there) == value
        pick = button("In use" if used else "Use", lambda: self.pick(key, value))
        pick.setEnabled(not used)
        card = Card(name, about, pick)
        card.use(used)
        self.column.addWidget(card)

    def mimvox_card(self):
        there = parts.mimvox()
        buttons = [button("Pick its folder", self.find_mimvox)]
        if not there:
            buttons.insert(0, button("Website", lambda: QDesktopServices.openUrl(QUrl(MIMVOX_PAGE))))
        self.column.addWidget(Card("Mimvox", f"Found in {there['code']}" if there else
                                   "Her own voices. Needs about 30 GB and an NVIDIA card with 8 GB. Install it with its setup.cmd, "
                                   "and then pick its folder here.", *buttons))

    def choice(self, name, key, options, about):
        """A row of buttons, for a setting with a few choices."""
        buttons = []
        for value, words in options.items():
            one = button(words, lambda value=value: self.pick(key, value), main=values[key] == value)
            one.setEnabled(values[key] != value)
            buttons.append(one)
        self.column.addWidget(Card(name, about, *buttons))

    # ---------- What the buttons do ----------

    def pick(self, key, value):
        values[key] = value
        settings.save()
        self.refresh()

    def start_with_windows(self, want):
        try:
            startup.change(want)
        except OSError as error:
            QMessageBox.warning(self, "Start with Windows", f"Windows did not allow it: {error}")
        self.refresh()

    def get(self, id):
        parts.download(id)
        self.refresh()

    def start_setup(self, id):
        self.stop_setup()
        self.wanted = id
        for one in SETUPS[id][2]:
            if not parts.ALL[one].there():
                parts.download(one)
        self.refresh()

    def stop_setup(self):
        if self.wanted:
            for one in SETUPS[self.wanted][2]:
                parts.stop(one)
        self.wanted = ""
        self.refresh()

    def finish_setup(self):
        """Use the setup you picked as soon as everything is there. If a part failed, its card says why."""
        if not self.wanted:
            return
        _, _, needed, picks = SETUPS[self.wanted]
        missing = [one for one in needed if not parts.ALL[one].there()]
        if not missing:
            values.update(picks)
            settings.save()
            self.wanted = ""
            if not self.awake():
                self.again.emit()
        elif not any(one in parts.jobs and parts.jobs[one].running() for one in missing):
            self.wanted = ""

    def delete(self, id):
        part = parts.ALL[id]
        sure = QMessageBox.question(self, "Delete", f"Delete {part.name} from the disk? You can download it again.")
        if sure != QMessageBox.StandardButton.Yes:
            return
        try:
            parts.delete(id)
        except OSError:
            QMessageBox.warning(self, "Delete", f"{part.name} is still being used. Let her nap first.")
        self.refresh()

    def find_mimvox(self):
        folder = QFileDialog.getExistingDirectory(self, "Where is Mimvox?")
        if not folder:
            return
        before, values["mimvox"] = values["mimvox"], folder
        if parts.mimvox():
            settings.save()
        else:
            values["mimvox"] = before
            QMessageBox.warning(self, "Mimvox", "That is not the folder of Mimvox's code, or its setup.cmd is not finished yet.")
        self.refresh()

    def open_folder(self):
        parts.MODELS.mkdir(exist_ok=True)
        os.startfile(parts.MODELS)
