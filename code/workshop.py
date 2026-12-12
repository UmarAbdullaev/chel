"""The Components page of her settings window: here you download the parts she is made of, and pick which ones she uses.
parts.py knows the parts.

The window opens by itself on this page when she can't wake up without it."""

import os
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QMessageBox, QScrollArea, QVBoxLayout, QWidget

import looks
import parts
import settings
import startup
from looks import ItemCard as Card, button, size, text
from settings import values

EVERY = 300  # milliseconds between two looks at what changed, only while the page is shown or a setup downloads
MIMVOX_PAGE = "https://github.com/tarpetos/mimvox"

# The two ready-made setups: name, what it is, what to download, and what it picks.
SETUPS = {
    "light": ("Light", "Runs on any PC. She understands less and has a simple voice. A big enough NVIDIA card makes her faster, but she can do without.", parts.LIGHT,
              {"ai": "qwen-2b", "runner": "llama", "runs on": "", "speech": "light"}),
    "full": ("Full", "Her best AI, on an NVIDIA card with 4 GB or more. With Mimvox she also has her own voices.", parts.FULL,
             {"ai": "qwen-4b", "runner": "", "runs on": "", "speech": ""}),
}

def using():
    """The parts she would wake up with now."""
    ais, runners, ears = parts.ais(), parts.runners(), parts.ears()
    return parts.pick("ai", ais), parts.pick("runner", runners), parts.on_card(), parts.pick("speech", parts.speeches()), parts.pick("ears", ears), str(parts.mimvox())


class ComponentsPage(QWidget):
    again = Signal()  # she has to wake up again, with the new parts

    def __init__(self):
        super().__init__()
        self.awake = lambda: False  # window.py replaces this: is she awake?
        self.woke_with = None  # the parts she woke up with
        self.wanted = ""  # the setup that is used as soon as everything is downloaded
        self.shown = None  # what is in the window, to see if it has to be made again
        self.updates = []

        top = QVBoxLayout()
        top.setContentsMargins(looks.SIDES, 28, looks.SIDES, 12)
        heading = text("Components", big=looks.TITLE)
        heading.setWordWrap(False)
        top.addWidget(heading)
        self.hint = text("", "second")
        self.restart = button("Wake her now", self.again.emit, main=True)
        row = QHBoxLayout(spacing=12)
        row.addWidget(self.hint, 1)
        row.addWidget(self.restart)
        top.addLayout(row)
        self.scroll = QScrollArea(widgetResizable=True, horizontalScrollBarPolicy=Qt.ScrollBarAlwaysOff)
        self.scroll.setFocusPolicy(Qt.NoFocus)
        whole = QVBoxLayout(self, spacing=0)
        whole.setContentsMargins(0, 0, 0, 0)
        whole.addLayout(top)
        whole.addWidget(self.scroll, 1)
        self.timer = QTimer(self, interval=EVERY)
        self.timer.timeout.connect(self.refresh)

    def showEvent(self, event):
        self.refresh()
        self.timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        """Downloads go on when the page is closed. Only a setup you picked still has to be looked after."""
        if not self.wanted:
            self.timer.stop()
        super().hideEvent(event)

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
        self.column = QVBoxLayout(inside, spacing=looks.GAP)
        self.column.setContentsMargins(looks.SIDES, 0, looks.SIDES, 36)

        self.title("Setup")
        for id in SETUPS:
            self.setup_card(id)
        self.startup_card()

        ais = parts.ais()
        self.title("AI", "Any other .gguf file works too: choose it where it is, or put it in the models folder.")
        for id, part in parts.ALL.items():
            if part.kind == "ai":
                self.part_card(id, "ai", id, ais)
        for id, (name, file) in ais.items():
            if id not in parts.ALL:
                chosen = id in values["own ais"]
                self.own_card(name, "ai", id, ais, f"You chose it: {file.parent}" if chosen else "You put it there yourself.",
                              [button("Forget", lambda id=id: self.forget_model(id))] if chosen else [])
        self.column.addWidget(button("Choose a model file…", self.choose_model), 0, Qt.AlignLeft)
        self.choice("It runs on", "runs on", {"": "Automatic", "card": "Video card", "processor": "Processor"},
                    f"Now: {'the video card' if parts.on_card() else 'the processor'}.")

        runners = parts.runners()
        self.title("What runs the AI")
        self.part_card("llama", "runner", "llama", runners)
        if "mimvox" in runners:
            self.own_card("From Mimvox", "runner", "mimvox", runners, "Made for NVIDIA cards.")

        speeches = parts.speeches()
        self.title("Voice", "Which voice she has is on the Chel page, next to Voice.")
        self.choice("She speaks with", "speech", {"": "Automatic", **{id: {"none": "No voice"}.get(id, name) for id, name in speeches.items()}},
                    f"Now: {speeches[parts.pick('speech', speeches)]}.")
        self.mimvox_card()
        for id, part in parts.ALL.items():
            if part.kind == "voice" and (part.offered or part.there()):
                self.part_card(id)

        ears = parts.ears()
        self.title("Hearing")
        for id, part in parts.ALL.items():
            if part.kind == "ears":
                self.part_card(id, "ears", part.place, ears)
        for id, (name, _) in ears.items():
            if not any(part.place == id for part in parts.ALL.values()):
                self.own_card(name, "ears", id, ears)

        self.column.addSpacing(looks.GROUP_GAP)
        self.column.addWidget(button("Open the models folder", self.open_folder), 0, Qt.AlignLeft)
        self.column.addStretch()
        self.scroll.setWidget(inside)
        inside.layout().activate()
        QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(at))

    def title(self, name, about=""):
        """A group's title, like on the Chel page."""
        self.column.addSpacing(looks.GROUP_GAP if self.column.count() else 8)
        self.column.addWidget(text(name, big=looks.HEADER))
        if about:
            self.column.addWidget(text(about, "second"))
        self.column.addSpacing(6)

    def setup_card(self, id):
        name, about, needed, picks = SETUPS[id]
        missing = [one for one in needed if not parts.ALL[one].there()]
        used = not missing and parts.pick("ai", parts.ais()) == picks["ai"] and all(values[key] == value for key, value in picks.items() if key != "ai")
        if self.wanted == id:
            do = button("Stop", self.stop_setup)
        elif used:
            do = button("In use", lambda: None)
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
            if not (self.awake() and (used or not key)):  # while she is awake, she can have it open
                buttons.append(button("Delete", lambda: self.delete(id)))
            if key:  # last, so "In use" is in the same place on every card
                pick = button("In use" if used else "Use", lambda: self.pick(key, value))
                pick.setEnabled(not used)
                buttons.append(pick)
            else:
                there = button("Downloaded", lambda: None)
                there.setEnabled(False)
                buttons.append(there)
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

    def own_card(self, name, key, value, there, about="You put it there yourself.", more=()):
        used = parts.pick(key, there) == value
        pick = button("In use" if used else "Use", lambda: self.pick(key, value))
        pick.setEnabled(not used)
        card = Card(name, about, *more, pick)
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
            one = button(words, lambda value=value: self.pick(key, value))
            if values[key] == value:
                one.setObjectName("picked")  # an accent edge, see looks.STYLE
                one.setEnabled(False)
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

    def progress(self):
        """The setup that is downloading: (bytes done, bytes in all)."""
        if not self.wanted:
            return 0, 0
        needed = SETUPS[self.wanted][2]
        total = sum(parts.ALL[one].size for one in needed)
        done = sum(parts.ALL[one].size if parts.ALL[one].there() else parts.jobs[one].done if one in parts.jobs else 0 for one in needed)
        return done, total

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

    def choose_model(self):
        """A .gguf file anywhere on the PC. It stays where it is; she remembers the path and uses it."""
        name, _ = QFileDialog.getOpenFileName(self, "Choose a model file", str(Path.home() / "Downloads"), "AI model (*.gguf)")
        if not name:
            return
        file = Path(name).resolve()
        if "mmproj" in file.name.lower():
            QMessageBox.warning(self, "Choose a model file", "That is only the part of an AI that looks at pictures. Choose the model itself.")
            return
        if file.parent != parts.MODELS.resolve() and str(file) not in values["own ais"]:
            values["own ais"] = values["own ais"] + [str(file)]
        self.pick("ai", str(file) if file.parent != parts.MODELS.resolve() else file.name)

    def forget_model(self, id):
        """Off the list. The file stays where it is."""
        values["own ais"] = [one for one in values["own ais"] if one != id]
        if values["ai"] == id:
            values["ai"] = ""
        settings.save()
        self.refresh()

    def open_folder(self):
        parts.MODELS.mkdir(exist_ok=True)
        os.startfile(parts.MODELS)
