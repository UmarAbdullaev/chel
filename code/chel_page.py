"""The Chel page of her settings window: how she looks and acts, and her voice. A small Chel at the top acts out what you change."""

import time

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSlider, QWidget

import looks
import settings
import voice
from island import Island
from looks import Card, Group, Row, SliderRow, Switch, button, page
from settings import GROUP, SETTINGS, values

PREVIEW_EVERY = 30  # milliseconds between two pictures of the small Chel, only while the page is shown
SHOWS_FOR = 2.2  # seconds the small Chel acts out a change
HIGH, TASKBAR = 170, 16  # the small Chel's picture: the top of a dark desktop, as wide as the cards, with a taskbar


class Preview(QWidget):
    """A small Chel that acts out what you change."""

    def __init__(self, face):
        super().__init__()
        self.setFixedHeight(HIGH)
        self.setMinimumWidth(320)
        self.island = Island(face)
        self.seen = None
        self.move_on(0, "")

    def move_on(self, dt, trying):
        self.island.update(dt, self.width() / 2, self.width(), trying=trying)
        if self.seen != (seen := self.island.looks_like()):
            self.seen = seen
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        shape = QPainterPath()
        shape.addRoundedRect(QRectF(self.rect()), looks.ROUND, looks.ROUND)
        p.setClipPath(shape)
        desktop = QLinearGradient(0, 0, self.width(), HIGH)
        desktop.setColorAt(0, QColor("#1d3a5c"))
        desktop.setColorAt(1, QColor("#0e1622"))
        p.fillRect(self.rect(), desktop)
        p.fillRect(0, HIGH - TASKBAR, self.width(), TASKBAR, QColor(58, 58, 58, 235))
        self.island.draw(p, self.devicePixelRatioF())
        p.end()


class ChelPage(QWidget):
    quit = Signal()  # you pressed "Quit Chel"
    voice_changed = Signal()  # you picked another voice, so she says something in it

    def __init__(self, face):
        super().__init__()
        self.face = face
        self.demo, self.demo_until, self.last = "", 0, 0
        column = page("Chel", self)
        self.preview = Preview(face)
        column.addSpacing(12)
        column.addWidget(self.preview)

        cards = {"Look": Card(), "Behaviour": Card()}
        self.controls = {}
        for key, (name, _, _, slider) in SETTINGS.items():
            if key in settings.PAGE:
                continue
            group, icon = GROUP[key]
            if slider:
                low, high, step, _ = slider
                control = QSlider(Qt.Horizontal, minimum=0, maximum=(high - low) // step, pageStep=1)
                control.valueChanged.connect(lambda at, key=key, low=low, step=step: self.change(key, low + at * step))
                number = QLabel()
                row = SliderRow(name, control, number)
                self.controls[key] = control, number
            else:
                control = Switch(name)
                control.toggled.connect(lambda on, key=key: self.change(key, on))
                row = Row(name, control=control)
                self.controls[key] = control, None
            row.layout().insertWidget(0, looks.icon_text(icon), 0, Qt.AlignVCenter)
            cards[group].add(row)
        for name, card in cards.items():
            column.addSpacing(looks.GROUP_GAP)
            column.addWidget(Group(name, card))

        self.voice = QLabel(alignment=Qt.AlignCenter, textFormat=Qt.PlainText)
        self.voice.setObjectName("second")
        self.voice.setMinimumWidth(120)
        self.arrows = button("Previous voice", lambda: self.next_voice(-1), icon="\ue76b"), button("Next voice", lambda: self.next_voice(1), icon="\ue76c")
        box = QWidget()
        arrows = QHBoxLayout(box, spacing=6)
        arrows.setContentsMargins(0, 0, 0, 0)
        for one in (self.arrows[0], self.voice, self.arrows[1]):
            arrows.addWidget(one)
        row = Row("Voice", "Which voices there are depends on Components.", box)
        row.layout().insertWidget(0, looks.icon_text("\ue767"), 0, Qt.AlignVCenter)
        column.addSpacing(looks.GROUP_GAP)
        column.addWidget(Group("Voice", Card(row)))

        column.addSpacing(looks.GROUP_GAP)
        buttons = QHBoxLayout(spacing=8)
        buttons.addWidget(button("Reset", self.reset))
        buttons.addWidget(button("Quit Chel", self.quit.emit))
        buttons.addStretch()
        column.addLayout(buttons)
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
