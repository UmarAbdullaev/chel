"""The Chel page of her settings window: how she looks and acts, and her voice. A small Chel at the top acts out what you change."""

import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget

import settings
import voice
from island import Island
from looks import Check, button, text
from settings import SETTINGS, values

PREVIEW_EVERY = 30  # milliseconds between two pictures of the small Chel, only while the page is shown
SHOWS_FOR = 2.2  # seconds the small Chel acts out a change
WIDE, HIGH, TITLE_BAR = 308, 62, 40  # the small Chel's picture: a piece of the top of a screen, with a title bar


class Preview(QWidget):
    """A small Chel that acts out what you change."""

    def __init__(self, face):
        super().__init__()
        self.setFixedSize(WIDE, HIGH)
        self.island = Island(face)
        self.seen = None
        self.move_on(0, "")

    def move_on(self, dt, trying):
        self.island.update(dt, WIDE / 2, WIDE, trying=trying)
        if self.seen != (seen := self.island.looks_like()):
            self.seen = seen
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(0, 0, WIDE, TITLE_BAR, QColor("#2d2d30"))
        p.fillRect(0, TITLE_BAR, WIDE, HIGH - TITLE_BAR, QColor("#1f1f21"))
        self.island.draw(p, self.devicePixelRatioF())
        p.end()


class ChelPage(QWidget):
    quit = Signal()  # you pressed "Quit Chel"
    voice_changed = Signal()  # you picked another voice, so she says something in it

    def __init__(self, face):
        super().__init__()
        self.face = face
        self.demo, self.demo_until, self.last = "", 0, 0
        column = QVBoxLayout(self, spacing=0)
        column.setContentsMargins(24, 20, 24, 24)
        column.addWidget(text("Chel", big=20))
        column.addSpacing(14)
        self.preview = Preview(face)
        column.addWidget(self.preview, 0, Qt.AlignLeft)
        column.addSpacing(14)

        grid, rows = QGridLayout(horizontalSpacing=16, verticalSpacing=0), QGridLayout(horizontalSpacing=12, verticalSpacing=0)
        rows.setColumnMinimumWidth(0, 110)
        rows.setColumnMinimumWidth(2, 50)
        rows.setColumnStretch(1, 1)
        self.controls = {}
        for key, (name, _, _, slider) in SETTINGS.items():
            if key in settings.PAGE:
                continue
            if slider:
                low, high, step, _ = slider
                control = QSlider(Qt.Horizontal, minimum=0, maximum=(high - low) // step, pageStep=1)
                control.valueChanged.connect(lambda at, key=key, low=low, step=step: self.change(key, low + at * step))
                label, number = QLabel(name), QLabel(alignment=Qt.AlignRight | Qt.AlignVCenter)
                row = rows.rowCount()
                for place, one in enumerate((label, control, number)):
                    rows.addWidget(one, row, place)
                self.controls[key] = control, number
            else:
                control = Check(name)
                control.toggled.connect(lambda on, key=key: self.change(key, on))
                grid.addWidget(control, len(self.controls) // 2, len(self.controls) % 2)
                self.controls[key] = control, None
            control.setAccessibleName(name)
        column.addLayout(grid)
        column.addSpacing(8)
        column.addLayout(rows)
        column.addSpacing(8)

        row = QHBoxLayout(spacing=6)
        label = QLabel("Voice")
        label.setFixedWidth(122)  # so the rest starts where the sliders do
        self.voice = QLabel(alignment=Qt.AlignCenter, textFormat=Qt.PlainText)
        self.arrows = button("Previous voice", lambda: self.next_voice(-1), icon=""), button("Next voice", lambda: self.next_voice(1), icon="")
        for one, stretch in ((label, 0), (self.arrows[0], 0), (self.voice, 1), (self.arrows[1], 0)):
            row.addWidget(one, stretch)
        column.addLayout(row)
        column.addWidget(text("Which voices there are depends on Components.", "faint"))
        column.addSpacing(24)

        row = QHBoxLayout(spacing=8)
        row.addWidget(button("Reset", self.reset))
        row.addStretch()
        row.addWidget(button("Quit Chel", self.quit.emit))
        column.addLayout(row)
        column.addStretch()

        self.timer = QTimer(self, interval=PREVIEW_EVERY)
        self.timer.timeout.connect(self.move_on)
        self.show_settings()

    def showEvent(self, event):
        self.show_settings()
        self.show_voice()  # maybe there are new ones
        self.last = time.perf_counter()
        self.timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def move_on(self):
        now = time.perf_counter()
        dt, self.last = min(now - self.last, .05), now
        self.preview.move_on(dt, self.demo if self.face.time < self.demo_until else "")

    def show_settings(self):
        for key, (control, number) in self.controls.items():
            control.blockSignals(True)
            if number:
                low, _, step, _ = SETTINGS[key][3]
                control.setValue(max(0, (values[key] - low) // step))
                number.setText(settings.shown(key))
            else:
                control.setChecked(values[key])
            control.blockSignals(False)

    def show_voice(self):
        there = voice.voices()
        name = there.get(voice.chosen(there), "No voice" if voice.kind() == "none" else "None in Mimvox" if voice.kind() == "mimvox" else "None")
        self.voice.setText(name)
        self.voice.setToolTip(name)
        for one in self.arrows:
            one.setEnabled(len(there) > 1)

    def next_voice(self, step):
        """Go through the voices. After the last one comes the first."""
        there = voice.voices()
        if there:
            ids = list(there)
            values["light voices" if voice.kind() == "light" else "voices"]["Chel"] = ids[(ids.index(voice.chosen(there)) + step) % len(ids)]
            settings.save()
            self.voice_changed.emit()
        self.show_voice()

    def change(self, key, value):
        values[key] = 0 if key == "hides" and value < settings.NEVER else value
        self.demo, self.demo_until = SETTINGS[key][2], self.face.time + SHOWS_FOR
        settings.save()
        self.show_settings()

    def reset(self):
        settings.reset()
        self.demo_until = 0
        self.show_settings()
        self.show_voice()
