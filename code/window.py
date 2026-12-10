"""The window she lives in: always on top, see-through, and only she herself can be clicked.

Needs: pip install PySide6-Essentials"""

import ctypes
import threading
import time
from ctypes import wintypes

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QFont, QGuiApplication, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QCheckBox, QGraphicsOpacityEffect, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QScrollArea, QSlider, QVBoxLayout, QWidget)

import chime
import company
import events
import feelings
import memory
import people
import personality
import presence
import settings
import usage
import voice
from workshop import Workshop
from face import Face, clamp
import steps
from island import Island, font
from settings import SETTINGS, values

HINT = "Hold right Ctrl and talk, or type."
CLOSED, OPEN = 90, 620  # how high the window is
OPEN_AFTER = .22  # seconds the mouse has to be on her until she opens
CLOSE_AFTER = .06  # the same for closing
PATIENCE = .5  # for closing the settings
STAY_OPEN = 8  # seconds she stays open after you clicked her icon next to the clock, until the mouse is on her
CLOSE_EYES = 10 * 60  # seconds without you until she closes her eyes. Only for show: chel.py switches everything off later
POKES, POKE_TIME = 4, 4  # this many clicks on her in this many seconds annoy her
NOTICE = 10  # you see an effect when her mood changes by more than this, see feelings.py
MIDDLE = 100  # let go of her this close to the middle of the screen (in pixels), and she goes exactly there
LONGEST = 400  # letters of her answer that fit in the window. Of a longer one you see the end

# How she wakes up. Each step: (seconds, look, how fast her eyes move, where she looks from -1 left to 1 right)
STEPS = {
    "one eye": [(.5, "asleep", .3, 0), (1.1, "peeking", .28, 0), (.6, "asleep", .3, 0)],
    "heavy lids": [(1.2, "drowsy", .25, 0), (.9, "asleep", .2, 0), (.6, "drowsy", .3, 0)],
    "nod off": [(.5, "drowsy", .3, 0), (1.5, "nodding", .13, 0), (.45, "startled", 1.1, 0), (.8, "drowsy", .3, 0)],
    "yawn": [(.3, "drowsy", .4, 0), (1.4, "yawning", .35, 0), (.35, "asleep", .5, 0), (.8, "drowsy", .35, 0)],
    "where am I": [(.4, "drowsy", .4, 0), (.8, "drowsy", .45, -.6), (.9, "drowsy", .45, .6), (.4, "drowsy", .5, 0)],
    "too bright": [(1.1, "squinting", .5, 0), (.2, "asleep", .9, 0), (.8, "squinting", .6, .2), (.5, "drowsy", .5, 0)],
    "blink it away": [(.14, "asleep", 1.3, 0), (.2, "drowsy", 1.3, 0), (.14, "asleep", 1.3, 0), (.2, "drowsy", 1.3, 0),
                      (.14, "asleep", 1.3, 0), (1.1, "drowsy", .9, 0)],
}
MORNING = [["one eye", "heavy lids"], ["nod off", "yawn"], ["where am I", "too bright", "blink it away"]]  # early, middle, late

user = ctypes.WinDLL("user32")
user.GetForegroundWindow.restype = wintypes.HWND
user.SetForegroundWindow.argtypes = [wintypes.HWND]
user.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
NO_FOCUS, NO_CLICKS = 0x08000000, 0x20  # Windows' names: WS_EX_NOACTIVATE, WS_EX_TRANSPARENT

STYLE = """
QLabel { color: #dcdcdc; }
QPushButton, QLineEdit { min-height: 34px; max-height: 34px; border: 0; border-radius: 17px; padding: 0 14px;
                         background: #1c1c1e; color: #fff; }
QLineEdit { placeholder-text-color: #9a9a9a; selection-background-color: #2f7fc4; }
QPushButton:hover { background: #2c2c2e; }
QPushButton:pressed { background: #3a3a3c; }
QPushButton#icon { min-width: 34px; max-width: 34px; padding: 0; font-family: "Segoe Fluent Icons", "Segoe MDL2 Assets"; font-size: 15px; }
QPushButton#level { min-width: 44px; max-width: 44px; padding: 0; color: #9a9a9a; font-size: 11px; }
QScrollArea, QWidget#facts { background: transparent; border: 0; }
QScrollBar:vertical { width: 6px; background: transparent; }
QScrollBar::handle:vertical { border-radius: 3px; background: #5a5a5c; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QSlider { min-height: 32px; }
QSlider::groove:horizontal { height: 4px; border-radius: 2px; background: #3a3a3c; }
QSlider::sub-page:horizontal { border-radius: 2px; background: #4ab6ff; }
QSlider::sub-page:horizontal:disabled { background: #5a5a5c; }
QSlider::handle:horizontal { width: 14px; margin: -5px 0; border-radius: 7px; background: #4ab6ff; }
QSlider::handle:horizontal:disabled { background: #77777a; }
"""


class Check(QCheckBox):
    """A checkbox that fits her."""

    def __init__(self, name):
        super().__init__(name)
        self.setFixedHeight(32)

    def hitButton(self, _):
        return True

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(1 if self.isEnabled() else .4)
        on, y = self.isChecked(), self.height() / 2
        p.setPen(Qt.NoPen if on else QPen(QColor("#8a8a8a"), 1))
        p.setBrush(QColor("#4ab6ff") if on else QColor("#1c1c1e"))
        p.drawRoundedRect(QRectF(.5, y - 8, 16, 16), 4, 4)
        if on:
            p.setPen(QPen(QColor("#00131f"), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPolyline(QPolygonF([QPointF(4.8, y + .2), QPointF(7.4, y + 2.9), QPointF(12.3, y - 2.9)]))
        p.setPen(QColor("#dcdcdc"))
        p.drawText(self.rect().adjusted(26, 0, 0, 0), Qt.AlignVCenter, self.text())


class Preview(QWidget):
    """A small Chel in the settings that acts out what you change."""

    def __init__(self, face):
        super().__init__()
        self.setFixedSize(308, 62)
        self.island = Island(face)
        self.seen = None
        self.move_on(0, "")

    def move_on(self, dt, trying):
        self.island.update(dt, 154, 308, trying=trying)
        if self.seen != (seen := self.island.looks_like()):
            self.seen = seen
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(0, 0, 308, 40, QColor("#2d2d30"))
        p.fillRect(0, 40, 308, 22, QColor("#1f1f21"))
        self.island.draw(p, self.devicePixelRatioF())


def button(text, do, icon=""):
    """Make a button. With an icon, the text is only for the tooltip and screen readers."""
    made = QPushButton(icon or text)
    made.setFocusPolicy(Qt.NoFocus)
    made.clicked.connect(lambda: do())
    if icon:
        made.setObjectName("icon")
        made.setToolTip(text)
        made.setAccessibleName(text)
    return made


class Window(QWidget):
    typed = Signal(str)  # you typed something to her
    pressed = Signal(str)  # you pressed "nap", "wake" or "quit", or "poked" her until she was annoyed
    told = Signal(str, str, str)

    def __init__(self):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.NoDropShadowWindowHint)
        self.setWindowTitle("Chel")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFont(font(13))
        self.setStyleSheet(STYLE)
        self.face = Face()
        self.live = Island(self.face)
        self.loudness = lambda: 0  # chel.py replaces these two: how loud you or she is (0-1),
        self.words = lambda: ""  # and the words she is saying right now
        self.change_people = lambda *what: None  # and this: see company.change()
        self.try_voice = lambda: None  # and this: let you hear the voice you picked
        self.stop_ringing = lambda: False  # and these: stop a timer that rings (True if one did),
        self.alarm = lambda: None  # and what the island shows of timers and reminders, see ticking.py
        self.off = False  # is everything switched off?
        self.dozing = False  # closed her eyes because you are away
        self.note = ""
        self.step = None  # what she is doing while she finds something out: (kind, detail), see steps.py
        self.progress = lambda: 0  # chel.py replaces this too: how far she is with waking up (0-1)
        self.loading = False  # is she waking up?
        self.just_loaded = False  # shows the full bubble for a moment
        self.did = []  # which steps of waking up she did
        self.plan = []  # what she does next: (when, action)
        self.open, self.over_since, self.left_at = False, None, None
        self.open_until = 0  # she was opened from her icon next to the clock, and the mouse isn't on her yet
        self.view = "talk"
        self.demo, self.demo_until = "", 0
        self.mouse, self.mouse_moved = QPointF(0, 999), -9
        self.grabbed = None  # where you pressed on her
        self.carried = self.dropped = False  # are you dragging her, and did you just let go?
        self.falling = False  # is she on her way up?
        self.pokes = []
        self.felt = None  # the last change of her mood that she showed
        self.mood_sound, self.sound_at = "", 0  # it waits until she is done talking
        self.before = None  # the window you were in before you typed to her
        self.ink = False
        self.seen, self.area, self.styles = None, QRectF(), None
        self.last = self.checked = self.sound_ready = 0
        self.busy_until = 0
        self.workshop = Workshop()
        self.workshop.awake = lambda: not self.off
        self.workshop.again.connect(self.wake_again)
        self.make_panel()
        self.told.connect(self.moment)
        self.fit()
        QGuiApplication.primaryScreen().geometryChanged.connect(self.fit)
        QGuiApplication.instance().primaryScreenChanged.connect(self.fit)
        self.timer = QTimer(self, timerType=Qt.PreciseTimer, singleShot=True)
        self.timer.timeout.connect(self.tick)
        self.timer.start(0)

    # ---------- What is inside her when she is open ----------

    def make_panel(self):
        self.panel = QWidget(self)
        self.panel.setFixedWidth(308)
        self.fade = QGraphicsOpacityEffect(self.panel)
        self.panel.setGraphicsEffect(self.fade)
        self.panel.hide()

        self.talk = QWidget()
        self.label = QLabel(HINT, alignment=Qt.AlignHCenter | Qt.AlignTop, wordWrap=True, textFormat=Qt.PlainText)
        self.input = QLineEdit(placeholderText="Type to Chel", maxLength=2000)
        self.input.setAccessibleName("Type to Chel")
        self.input.installEventFilter(self)
        self.input.returnPressed.connect(self.send)
        self.nap = button("Nap", self.press_nap)
        row = QHBoxLayout(spacing=8)
        for one in (self.input, self.nap, button("Settings", lambda: self.turn("settings"), "\ue713")):
            row.addWidget(one)
        column = QVBoxLayout(self.talk, spacing=10)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self.label)
        column.addLayout(row)
        self.status = QWidget()  # the line below the input. You can switch its parts off in the settings
        self.status.setFixedHeight(14)
        row = QHBoxLayout(self.status, spacing=0)
        row.setContentsMargins(14, 0, 14, 0)  # as far in as the text in the input
        self.left, self.right = QLabel(textFormat=Qt.RichText), QLabel(textFormat=Qt.RichText)
        for one in (self.left, self.right):
            one.setFont(font(11))
            one.setStyleSheet("color: #9a9a9a")
        row.addWidget(self.left)
        row.addStretch()
        row.addWidget(self.right)
        column.addWidget(self.status)

        self.options = QWidget()
        column = QVBoxLayout(self.options, spacing=0)
        column.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        title = QLabel("Settings", alignment=Qt.AlignCenter)
        title.setFont(font(14, QFont.DemiBold))
        top.addWidget(button("Back", lambda: self.turn("talk"), "\ue72b"))
        top.addWidget(title, 1)
        top.addWidget(button("Reset", self.reset))
        column.addLayout(top)
        self.preview = Preview(self.face)
        column.addSpacing(10)
        column.addWidget(self.preview)
        column.addSpacing(8)
        grid, rows = QGridLayout(horizontalSpacing=16, verticalSpacing=0), QGridLayout(horizontalSpacing=10, verticalSpacing=0)
        rows.setColumnMinimumWidth(0, 94)
        rows.setColumnMinimumWidth(2, 42)
        self.controls = {}
        for key, (name, _, _, slider) in SETTINGS.items():
            if slider:
                low, high, step, _ = slider
                control = QSlider(Qt.Horizontal, minimum=0, maximum=(high - low) // step, pageStep=1)
                control.valueChanged.connect(lambda at, key=key, low=low, step=step: self.change(key, low + at * step))
                label, number = QLabel(name), QLabel(alignment=Qt.AlignRight | Qt.AlignVCenter)
                for place, one in enumerate((label, control, number)):
                    rows.addWidget(one, rows.rowCount() if not place else rows.rowCount() - 1, place)
                self.controls[key] = control, label, number
            else:
                control = Check(name)
                control.toggled.connect(lambda on, key=key: self.change(key, on))
                grid.addWidget(control, len(self.controls) // 2, len(self.controls) % 2)
                self.controls[key] = control, None, None
            control.setFocusPolicy(Qt.NoFocus)
            control.setAccessibleName(name)
        column.addLayout(grid)
        column.addLayout(rows)
        column.addSpacing(4)
        self.being, _ = self.make_picker(column, "Personality", self.next_personality)
        self.voice, self.arrows = self.make_picker(column, "Voice", self.next_voice)
        column.addSpacing(12)
        row = QHBoxLayout(spacing=8)
        self.people_button = button("People", lambda: self.turn("people"))  # only when she knows voices
        row.addWidget(self.people_button)
        row.addWidget(button("Memories", lambda: self.open_memories(settings.values["owner"])))
        column.addLayout(row)
        column.addSpacing(8)
        row = QHBoxLayout(spacing=8)
        row.addWidget(button("Components", self.open_workshop))
        row.addWidget(button("Quit Chel", lambda: self.pressed.emit("quit")))
        column.addLayout(row)
        self.make_memories()
        self.make_people()

        views = QVBoxLayout(self.panel)
        views.setContentsMargins(0, 0, 0, 0)
        views.addWidget(self.talk)
        views.addWidget(self.options)
        views.addWidget(self.memories)
        views.addWidget(self.people)
        self.options.hide()
        self.memories.hide()
        self.people.hide()
        self.show_settings()

    def make_picker(self, column, name, go):
        """A row with two arrows to go through a list. Returns the text between them, and the arrows."""
        row, text, label = QHBoxLayout(spacing=0), QLabel(alignment=Qt.AlignCenter, textFormat=Qt.PlainText), QLabel(name)
        arrows = (button(f"Previous {name.lower()}", lambda: go(-1), "\ue76b"),
                  button(f"Next {name.lower()}", lambda: go(1), "\ue76c"))
        label.setFixedWidth(104)  # so the rest starts where the sliders do
        row.addWidget(label)
        row.addWidget(arrows[0])
        row.addWidget(text, 1)
        row.addWidget(arrows[1])
        column.addLayout(row)
        return text, arrows

    # ---------- The page with everyone she knows ----------

    def make_people(self):
        self.people = QWidget()
        column = QVBoxLayout(self.people, spacing=8)
        column.setContentsMargins(0, 0, 0, 0)
        title = QLabel("People", alignment=Qt.AlignCenter)
        title.setFont(font(14, QFont.DemiBold))
        self.undo_people = button("Undo", lambda: self.change_people("undo", ""))
        top = QHBoxLayout()
        top.addWidget(button("Back", lambda: self.turn("settings"), "\ue72b"))
        top.addWidget(title, 1)
        top.addWidget(self.undo_people)
        column.addLayout(top)
        self.people_list = QScrollArea(widgetResizable=True, horizontalScrollBarPolicy=Qt.ScrollBarAlwaysOff)
        self.people_list.setFixedHeight(240)
        self.people_list.viewport().setAutoFillBackground(False)
        column.addWidget(self.people_list)
        self.shown_people = None

    def show_people(self):
        """Fill the list again, if something changed."""
        now = people.someone()
        shown = [(name, "talking" if name == now else self.voices_of(name)) for name in company.everyone()], bool(company.undo), settings.values["owner"]
        if self.shown_people == shown:
            return
        self.shown_people = shown
        self.undo_people.setVisible(shown[1])
        inside = QWidget(objectName="facts")
        column = QVBoxLayout(inside, spacing=6)
        column.setContentsMargins(0, 0, 8, 0)
        for name, info in shown[0]:
            column.addLayout(self.person_row(name, info))
        if len(shown[0]) == 1 and memory.stranger(shown[0][0][0]):
            column.addWidget(QLabel("She asks for your name when you talk or type to her.", alignment=Qt.AlignCenter, wordWrap=True))
        elif len(shown[0]) == 1:
            column.addWidget(QLabel("She asks new people for their name after a few sentences.", alignment=Qt.AlignCenter, wordWrap=True))
        column.addStretch()
        self.fill(self.people_list, inside)

    def voices_of(self, name):
        count = len(people.voices.get(name, []))
        return f"{count} voice{'s' if count > 1 else ''}" if count else "no voice"

    def person_row(self, name, info):
        row = QHBoxLayout(spacing=6)
        text = QLineEdit("" if memory.stranger(name) else name, maxLength=30, placeholderText="No name yet")
        text.setCursorPosition(0)
        text.setAccessibleName("Name")
        text.setProperty("fact", name)
        text.setToolTip("Change the name. With a name she already knows, the two become one person.")
        text.installEventFilter(self)
        text.returnPressed.connect(self.give_focus_back)
        text.editingFinished.connect(lambda: self.rename(text))
        row.addWidget(text, 1)
        about = QLabel(info, alignment=Qt.AlignCenter)
        about.setFont(font(11))
        about.setStyleSheet("color: #9a9a9a")
        about.setFixedWidth(52)
        about.setToolTip(self.voices_of(name))
        row.addWidget(about)
        row.addWidget(button("Memories and voices", lambda: self.open_memories(name), "\ue8fd"))
        owner = name == settings.values["owner"]
        if len(company.everyone()) > 1:
            own = button("This is the owner" if owner else "Make this person the owner", lambda: self.change_people("own", name), "\ue80f")
            own.setToolTip(own.toolTip() + ". If she can't tell who is typing, it is the owner.")
            own.setStyleSheet("color: #4ab6ff" if owner else "color: #8a8a8a")
            row.addWidget(own)
        delete = button("Forget this person", lambda: self.change_people("delete", name), "\ue74d")
        if owner:
            delete.setEnabled(False)
            delete.setStyleSheet("color: #5a5a5c")
            delete.setToolTip("This is the owner. You can delete the memories and voices.")
        row.addWidget(delete)
        return row

    def rename(self, text):
        """You are done changing a name."""
        name, new = text.property("fact"), text.text().strip()
        if not new or new.startswith("?"):
            text.setText("" if memory.stranger(name) else name)
        elif new != name:
            self.change_people("rename", name, new)

    def fill(self, scroll, inside):
        """Put a new list in the place of the old one."""
        at = scroll.verticalScrollBar().value()
        if before := scroll.takeWidget():
            before.hide()
            before.deleteLater()  # not now, because you may have clicked on something in it
        scroll.setWidget(inside)
        inside.adjustSize()
        scroll.verticalScrollBar().setValue(at)

    # ---------- The page with what she knows about someone ----------

    def open_memories(self, name):
        self.whose, self.came_from = name, self.view
        self.turn("memories")

    def make_memories(self):
        self.memories = QWidget()
        column = QVBoxLayout(self.memories, spacing=8)
        column.setContentsMargins(0, 0, 0, 0)
        self.count = QLabel(alignment=Qt.AlignCenter)
        self.count.setFont(font(14, QFont.DemiBold))
        self.undo = button("Undo", self.undo_delete)
        self.deleted = None
        self.whose, self.came_from = settings.values["owner"], "settings"  # whose memories they are, and the page you came from
        top = QHBoxLayout()
        top.addWidget(button("Back", lambda: self.turn(self.came_from), "\ue72b"))
        top.addWidget(self.count, 1)
        top.addWidget(self.undo)
        column.addLayout(top)
        self.new_fact = QLineEdit(placeholderText="Add a fact, like: plays guitar", maxLength=100)
        self.new_fact.setAccessibleName("Add a fact")
        self.new_fact.installEventFilter(self)
        self.new_fact.returnPressed.connect(self.add_fact)
        column.addWidget(self.new_fact)
        self.scroll = QScrollArea(widgetResizable=True, horizontalScrollBarPolicy=Qt.ScrollBarAlwaysOff)
        self.scroll.setFixedHeight(340)
        self.scroll.viewport().setAutoFillBackground(False)
        column.addWidget(self.scroll)
        self.shown = None  # the facts in the list

    def show_memories(self):
        """Fill the list again, if something changed."""
        if self.whose not in company.everyone():  # it was undone, or they wanted to be forgotten
            self.turn("people")
            return
        with memory.lock:
            one = memory.of(self.whose)
            facts, old, coming = one["facts"].copy(), one["old"].copy(), one["coming"].copy()
        voices, undo = list(people.voices.get(self.whose, [])), bool(self.deleted or company.undo)
        if self.shown == (facts, old, coming, voices, undo):
            return
        self.shown = facts, old, coming, voices, undo
        name = "No name" if memory.stranger(self.whose) else self.whose if len(self.whose) <= 12 else self.whose[:11] + "…"
        self.count.setText(f"{name} {len(facts)}/{memory.LIMIT}")
        self.undo.setVisible(undo)
        inside = QWidget(objectName="facts")
        column = QVBoxLayout(inside, spacing=6)
        column.setContentsMargins(0, 0, 8, 0)
        if coming:
            column.addWidget(QLabel("Coming up:"))
            for one in sorted(coming, key=lambda one: one["from"] or "9"):
                column.addLayout(self.event_row(one))
            column.addWidget(QLabel("Facts:"))
        if not facts:
            column.addWidget(QLabel("She doesn't know any facts yet.", alignment=Qt.AlignCenter))
        for one in reversed(facts):
            column.addLayout(self.fact_row(one, False))
        if old:
            column.addWidget(QLabel("Old ones, she doesn't use these:"))
        for one in reversed(old):
            column.addLayout(self.fact_row(one, True))
        if voices:
            column.addWidget(QLabel("Voices:"))
        for one in voices:
            column.addLayout(self.small_row(f"{one['seconds']:.0f} seconds of speech", str(one.get("added", ""))[:10], "Voice",
                                            "Added: " + str(one.get("added", "")),
                                            lambda one=one: self.change_people("delete voice", self.whose, one["id"])))
        column.addStretch()
        self.fill(self.scroll, inside)

    def fact_row(self, one, old):
        fact, level = one["fact"], one["important"]
        row = QHBoxLayout(spacing=6)
        text = QLineEdit(fact, maxLength=max(100, len(fact)))
        text.setCursorPosition(0)
        text.setAccessibleName("Fact")
        text.setProperty("fact", fact)
        text.setToolTip("\n".join([fact, f"Added: {one['added']}", f"Last mentioned: {one['mentioned']}"]
                                  + ([f"Before: {one['before']}"] if one.get("before") else [])))
        text.installEventFilter(self)
        text.returnPressed.connect(self.give_focus_back)
        text.editingFinished.connect(lambda: self.edit_fact(text))
        row.addWidget(text, 1)
        if old:
            row.addWidget(button("Use it again", lambda: self.change_fact("back", fact), "\ue7a7"))
        else:
            after = memory.LEVELS[(memory.LEVELS.index(level) + 1) % len(memory.LEVELS)]
            rating = button(level, lambda: self.change_fact("rate", fact, after))
            rating.setObjectName("level")
            rating.setToolTip("How important it is. When the list is full, low ones go first.")
            row.addWidget(rating)
        row.addWidget(button("Delete", lambda: self.change_fact("delete", fact), "\ue74d"))
        return row

    def event_row(self, one):
        return self.small_row(one["what"], events.short(one), "Event", f"{one['what']}\nYou told her: {one['added']}", lambda: self.delete_event(one))

    def small_row(self, what, when, kind, more, delete):
        """Something you can only read or delete."""
        row = QHBoxLayout(spacing=6)
        text = QLineEdit(what, readOnly=True, focusPolicy=Qt.NoFocus)
        text.setCursorPosition(0)
        text.setAccessibleName(kind)
        text.setToolTip(more)
        row.addWidget(text, 1)
        day = QLabel(when, alignment=Qt.AlignCenter)
        day.setFont(font(11))
        day.setStyleSheet("color: #9a9a9a")
        day.setFixedWidth(62)
        row.addWidget(day)
        row.addWidget(button("Delete", delete, "\ue74d"))
        return row

    def delete_event(self, one):
        if isinstance(editing := self.focusWidget(), QLineEdit) and editing is not self.new_fact:
            editing.clearFocus()  # saves what you typed
        self.deleted = one
        memory.change_event(self.whose, one, False)

    def edit_fact(self, text):
        """You are done changing a fact."""
        fact, new = text.property("fact"), text.text().strip()
        if new != fact and not memory.change(self.whose, "edit", fact, new):
            text.setText(fact)  # it was empty, or she already knows that

    def change_fact(self, what, fact, value=None):
        editing = self.focusWidget()
        if isinstance(editing, QLineEdit) and editing is not self.new_fact:
            if editing.property("fact") == fact and editing.text().strip() != fact:
                new = editing.text().strip()
                editing.clearFocus()  # saves what you typed
                fact = new if memory.find(self.whose, new)[0] is not None else fact
            else:
                editing.clearFocus()
        some, at = memory.find(self.whose, fact)
        if what == "delete" and some is not None:
            self.deleted = some[at]
        memory.change(self.whose, what, fact, value)

    def undo_delete(self):
        if self.deleted:
            if "what" in self.deleted:
                memory.change_event(self.whose, self.deleted, True)
            else:
                memory.change(self.whose, "add", self.deleted["fact"], self.deleted)
            self.deleted = None
        else:
            self.change_people("undo", "")

    def add_fact(self):
        if memory.change(self.whose, "add", self.new_fact.text().strip()):
            self.new_fact.clear()
            self.scroll.verticalScrollBar().setValue(0)

    def turn(self, view):
        if view != "memories":
            self.deleted = self.shown = None
        if view in ("talk", "settings") and self.view in ("people", "memories"):
            self.change_people("keep", "")  # an old Undo would also undo what happened after it
        if view == "settings":
            self.show_voice()  # maybe there are new ones
        self.shown_people = None
        self.view = view
        self.talk.setVisible(view == "talk")
        self.options.setVisible(view == "settings")
        self.memories.setVisible(view == "memories")
        self.people.setVisible(view == "people")
        self.panel.adjustSize()

    def show_settings(self):
        for key, (control, label, number) in self.controls.items():
            control.blockSignals(True)
            if label:
                low, _, step, unit = SETTINGS[key][3]
                control.setValue((values[key] - low) // step)
                number.setText(f"{values[key]}{unit}")
                on = key != "stay" or values["shy"]
                control.setEnabled(on)
                label.setStyleSheet("" if on else "color: #8a8a8a")
            else:
                control.setChecked(values[key])
            control.blockSignals(False)
        mood = self.controls["mood"][0]  # nothing to show without moods
        mood.setEnabled(values["feelings"])
        self.people_button.setVisible(values["people"])

    def show_voice(self):
        self.being.setText(personality.chosen())
        there = voice.voices()
        name = there.get(voice.chosen(there), "No voice" if voice.kind() == "none" else "None in Mimvox" if voice.kind() == "mimvox" else "None")
        self.voice.setText(self.voice.fontMetrics().elidedText(name, Qt.ElideRight, 124))
        self.voice.setToolTip(name)
        for one in self.arrows:
            one.setEnabled(len(there) > 1)

    def next_personality(self, step):
        """Go through the personalities. Each one has its own voice."""
        names = list(personality.ALL)
        values["personality"] = names[(names.index(personality.chosen()) + step) % len(names)]
        settings.save()
        self.try_voice()
        self.show_voice()

    def next_voice(self, step):
        """Go through the voices. After the last one comes the first."""
        there = voice.voices()
        if there:
            ids = list(there)
            values["light voices" if voice.kind() == "light" else "voices"][personality.chosen()] = ids[(ids.index(voice.chosen(there)) + step) % len(ids)]
            settings.save()
            self.try_voice()
        self.show_voice()

    def change(self, key, value):
        values[key] = value
        self.demo, self.demo_until = SETTINGS[key][2], self.face.time + 2.2
        settings.save()
        if key == "people":  # her voice model goes right away, or comes if she is awake
            if not value:
                people.stop()
            elif not self.off:
                threading.Thread(target=people.start_now, daemon=True).start()
        self.show_settings()

    def reset(self):
        settings.reset()
        self.demo_until = 0
        self.show_settings()
        self.show_voice()

    def come_out(self, view="talk"):
        """Open her without the mouse on her. She waits a moment for it."""
        self.turn(view)
        self.open, self.open_until = True, time.perf_counter() + STAY_OPEN
        self.resize(self.width(), OPEN)
        self.timer.start(0)

    def open_workshop(self):
        self.turn("talk")
        self.workshop.open()

    def wake_again(self):
        """You changed her parts, so she sleeps for a moment."""
        if not self.off:
            self.pressed.emit("nap")
        self.pressed.emit("wake")

    def press_nap(self):
        self.pressed.emit("wake" if self.off else "nap")

    def send(self):
        text = self.input.text().strip()
        self.input.clear()
        if text:
            self.typed.emit(text)

    def say(self, text):
        """Show a text above the input."""
        self.label.setText(text if len(text) <= LONGEST else "..." + text[-LONGEST:].partition(" ")[2])

    def show_status(self):
        """Her mood on the left. On the right how much memory she uses, or else what changed her mood last."""
        self.status.setVisible(values["mood"] and values["feelings"] or values["usage"])
        strong = "<span style='color: #dcdcdc'>{}</span>".format
        mood = right = ""
        if values["mood"] and values["feelings"]:
            mood = f"{strong(feelings.level()[0].capitalize())} {round(feelings.mood())}"
            right = feelings.last_change()
        if values["usage"]:
            right = "&nbsp;&nbsp;&nbsp;".join(f"{name} {strong(f'{used:.1f}')} GB" for name, used in usage.get())
        who, owner = people.someone(), settings.values["owner"]
        self.input.setPlaceholderText(f"Type to {personality.chosen()}" + ("" if who == owner else " as a stranger" if memory.stranger(who) else f" as {who}"))
        self.left.setText(mood)
        self.right.setText(right)

    def height_of_words(self):
        return max(42, self.label.heightForWidth(308))

    # ---------- What she does ----------

    def tell(self, moment, text="", more=""):
        """Tell her what is happening. This works from everywhere, also while other things run."""
        self.told.emit(moment, text, more)

    def moment(self, name, text, more):
        face = self.face
        self.timer.start(0)
        if name == "words":
            self.say(text)
            return
        if name == "step":  # what she is doing while she finds something out. The island shows it, see steps.py
            self.step = (text, more)
            self.say(steps.label(text, more))
            return
        if name == "parts":  # she can't wake up without them
            self.workshop.open()
            return
        if name == "peek":  # you want to talk, but she naps: she only opens one eye
            face.look, self.plan = "peeking", []
            face.napping = True  # also if she was only just falling asleep
            self.then(1.5, lambda: setattr(face, "look", "asleep"))
            return
        if name == "off":  # everything is really switched off now
            self.off = True
            self.nap.setText("Wake up")
            self.say(text or "Napping. Everything is switched off.")
            if not more:  # she is already falling asleep, because "nap" always comes first
                return
        self.plan, self.note, face.pace = [], "", 1
        self.step = None
        self.just_loaded = False
        if name != "nap" and name != "off":
            self.off = self.dozing = False
            self.nap.setText("Nap")
            if name != "waking":
                face.napping = False
        if name in ("listening", "thinking", "speaking"):
            face.state = name
            face.show(text if name == "speaking" else name)
            if name == "listening":
                self.say("Listening")
            elif name == "thinking":
                self.say(f"You: {text}")
                self.look_around(.6, -.75, 1.25, 0)
        elif name == "annoyed":  # she thinks about what to say to that
            face.state = "thinking"
            self.look("poked both")
            self.then(.5, lambda: self.look("startled"))
            self.say("You keep poking her")
        elif name == "done":  # she said everything. Her mood stays on her face for a moment
            face.state = "rest"
            self.then(1.5, lambda: face.show("neutral"))
        elif name == "rest":
            face.state = "rest"
            face.show("neutral")
            self.say(HINT)
        elif name == "ringing":  # a timer, alarm or reminder went off. The island shows which, see ticking.py
            face.state = "rest"
            face.show("surprised")
            self.say(text)
        elif name == "trouble":
            face.state = "rest"
            face.show("puzzled")
            chime.play("puzzled")
            self.note = text
            self.say(more or text)
            self.then(3.2, self.calm_down)
        elif name == "waking":
            self.workshop.woke()
            face.state = "waking"
            self.say("Waking up. You can already talk or type.")
            if not self.loading:
                self.loading, self.did, face.awake = True, [], 0
                chime.play("waking")
            self.struggle()
        elif name == "awake":
            self.say(HINT)
            self.loading, self.just_loaded = False, True
            self.wake_up()
        elif name == "nap":
            self.say("Going to sleep")
            self.loading = False
            face.state = "rest"
            if not face.napping or face.look != "asleep":  # she can also be in the middle of waking up
                self.fall_asleep()
        elif name == "off":  # something went wrong, so she says it before she sleeps
            self.note, self.loading = more, False
            face.state, face.napping = "rest", False
            face.show("puzzled")
            chime.play("puzzled")
            self.then(3.2, lambda: setattr(self, "note", ""))
            self.then(3.3, self.fall_asleep)

    def show_feeling(self):
        """Her mood changed: she lights up or flinches, more for a bigger change. It is strongest when she gets
        annoyed or forgives you, and only then there is a sound."""
        self.felt = what, amount = feelings.changed
        now = feelings.mood()
        turned = feelings.upset(now) != feelings.upset(now - amount)
        if turned:
            self.mood_sound, self.sound_at = "annoyed" if amount < 0 else "forgiven", self.face.time + .6
        if self.face.napping or what == "poke" and not turned:
            return
        if turned or abs(amount) > NOTICE:
            strength = clamp(abs(amount) / 30, .7 if turned else .3, 1)
            self.face.jolt = strength if amount > 0 else -strength

    def then(self, seconds, action):
        self.plan.append((self.face.time + seconds, action))

    def look(self, name):
        self.face.look = name

    def look_around(self, *steps):
        """Pairs of when and where."""
        for after, x in zip(steps[::2], steps[1::2]):
            self.then(after, lambda x=x: self.face.glance.__setitem__(0, x))

    def calm_down(self):
        self.note = ""
        self.face.show("neutral")

    def fall_asleep(self):
        """Her eyes get heavy, open once more, and close."""
        chime.play("asleep")
        self.face.show("sleepy")
        self.then(.55, lambda: self.look("neutral"))
        self.then(.81, lambda: self.look("sleepy"))
        self.then(1.51, self.sleep_now)

    def sleep_now(self):
        self.look("asleep")
        self.face.napping = True

    def struggle(self):
        """One more step of waking up. If she is done with the early ones she goes on with the later ones."""
        stage = min(len(MORNING) - 1, int(self.face.awake * len(MORNING)))
        left = [step for steps in MORNING[stage:] for step in steps if step not in self.did]
        if not left:  # it takes long today, so the last ones start again
            self.did, left = [], MORNING[-1]
        self.did.append(left[0])
        after = 0
        for seconds, look, pace, x in STEPS[left[0]]:
            self.then(after, lambda look=look, pace=pace, x=x: self.sleepy_move(look, pace, x))
            after += seconds
        self.then(after, self.struggle)

    def sleepy_move(self, look, pace, x):
        self.face.look, self.face.pace = look, pace
        self.face.glance[:] = x, 0

    def wake_up(self):
        """She is awake: a surprised look, then she looks around."""
        chime.play("awake")
        self.face.state = "waking"
        self.face.napping = False
        self.face.do_blink()
        self.look("surprised")
        self.then(.42, lambda: self.face.show("neutral"))
        self.look_around(.42, -.5, .84, .5, 1.26, 0)
        self.then(1.26, self.be_ready)

    def be_ready(self):
        self.face.state, self.just_loaded = "rest", False

    def poke(self, x, y):
        """You clicked on her, at this place. The nearest eye flinches.

        Do it often enough, and she says something about it, or wakes up from her nap."""
        face = self.face
        self.live.poke(x, y)
        if self.stop_ringing():  # a click only stops the timer
            return
        free = face.state == "rest" and not self.note  # otherwise you only hear and see it
        self.pokes = [poke for poke in self.pokes if face.time - poke[0] < POKE_TIME] + [(face.time, free)]
        enough = free and sum(counts for _, counts in self.pokes) >= POKES
        if face.state != "listening":  # or it would be in your recording
            chime.play("poked 4" if enough else f"poked {min(3, len(self.pokes))}")  # each one is higher
        if not free:
            return
        if enough:
            feelings.feel("poke", who=people.someone())
            self.pokes = []
            self.pressed.emit("poked")
        elif self.off:
            self.moment("peek", "", "")
        else:
            self.look("poked left" if x < self.live.now["x"] else "poked right")
            self.plan, face.blink_start, face.blink, face.blink_at = [], None, 0, face.time + 1.5
            self.then(.35, lambda: self.look("surprised"))
            self.then(.8, lambda: face.show("neutral"))

    # ---------- The mouse ----------

    def eventFilter(self, thing, event):
        if event.type() == QEvent.MouseButtonPress:
            self.take_focus(thing)
        elif event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape:
            thing.setText(thing.property("fact") or "")
            self.give_focus_back()
            return True
        return False

    def in_front(self):
        """Does she get what you type? Qt is not always right about this, so ask Windows."""
        return user.GetForegroundWindow() == int(self.winId())

    def take_focus(self, thing):
        """Only when you click on the input does she take the keyboard from the app you are in."""
        if not self.in_front():
            self.before = user.GetForegroundWindow()
            self.set_styles(clicks=True, focus=True)
            user.SetForegroundWindow(int(self.winId()))
        thing.setFocus()

    def give_focus_back(self):
        if self.focusWidget():
            self.focusWidget().clearFocus()
        if self.before and self.in_front():
            user.SetForegroundWindow(self.before)
        self.before = None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.grabbed = event.position()

    def mouseMoveEvent(self, event):
        if self.grabbed and not self.carried and (event.position() - self.grabbed).manhattanLength() > 8:
            self.pick_up()

    def mouseReleaseEvent(self, event):
        if self.grabbed and event.button() == Qt.LeftButton:
            if self.carried:
                self.let_go()
            else:
                self.poke(event.position().x(), event.position().y())
            self.grabbed = None

    def pick_up(self):
        """You drag her: she closes, comes loose from the edge and hangs on your mouse."""
        self.carried, self.open, self.open_until = True, False, 0
        chime.play("picked up")
        self.give_focus_back()
        # Not the whole height, or Windows would think she is a fullscreen game
        self.resize(self.width(), QGuiApplication.primaryScreen().availableGeometry().height() - 10)
        if self.face.state == "rest" and not self.face.napping and not self.note:
            self.plan = []
            self.face.show("surprised")

    def let_go(self):
        """She flies back up to the edge, above the place where you let go."""
        self.carried, self.dropped, self.falling = False, True, True
        at = clamp(self.mouse.x() / self.width(), 0, 1)
        values["place"] = .5 if abs(at - .5) * self.width() < MIDDLE else at
        settings.save()
        if self.face.look == "surprised" and self.face.state == "rest":
            self.face.show("happy")
            self.then(1.2, lambda: self.face.show("neutral"))

    def check_hover(self, now):
        """Open her when the mouse stays on her, and close her when it leaves."""
        n, x, y = self.live.now, self.mouse.x(), self.mouse.y()
        body, bubble = self.live.boxes()
        right = max(body.right, bubble.right) if bubble else body.right
        over = body.left - 4 < x < right + 4 and 0 <= y < n["y"] + n["h"] + 4
        mine = self.grabbed or QGuiApplication.mouseButtons() != Qt.NoButton  # you are holding something of hers
        if over and not self.open and not mine and user.GetAsyncKeyState(1) & 0x8000:
            over = False  # you are dragging something else past her
        self.dropped = self.dropped and (over or n["y"] > 12)
        if self.carried or self.dropped:  # she only opens again after the mouse has left her
            over = False
        field = self.focusWidget()
        typing = isinstance(field, QLineEdit) and field.hasFocus() and self.in_front() and field.text() not in ("", field.property("fact"))
        if over:
            self.open_until = 0
        if over or self.open and (mine or typing or now < self.open_until):
            self.left_at = None
            self.over_since = self.over_since or now
            if now - self.over_since > OPEN_AFTER and not self.open:
                self.open = True
                self.resize(self.width(), OPEN)
        else:
            self.over_since = None
            self.left_at = self.left_at or now
            if self.open and now - self.left_at > (CLOSE_AFTER if self.view == "talk" else PATIENCE):
                self.open = False
                self.give_focus_back()
        if not self.open and n["panel"] < .05 and self.height() != CLOSED and n["y"] + n["h"] < 70 and not self.carried:
            self.turn("talk")
            self.resize(self.width(), CLOSED)
        if (over or self.open) and now - self.sound_ready > 1:
            self.sound_ready = now
            chime.get_ready()
        self.set_styles(clicks=bool(over or self.open or self.carried), focus=self.in_front())

    def set_styles(self, clicks, focus):
        """Let clicks go through to the app below her, except when the mouse is on her."""
        if self.styles != (clicks, focus):
            self.styles = clicks, focus
            window = int(self.winId())
            style = user.GetWindowLongPtrW(window, -20) & ~(NO_FOCUS | NO_CLICKS)
            user.SetWindowLongPtrW(window, -20, style | (0 if focus else NO_FOCUS) | (0 if clicks else NO_CLICKS))

    # ---------- Every moment ----------

    def fit(self, *_):
        """Lie along the top of the main screen."""
        screen = QGuiApplication.primaryScreen().geometry()
        self.setGeometry(screen.x(), screen.y(), screen.width(), OPEN if self.open else CLOSED)
        self.seen = None

    def check_around(self):
        """Once a second: is there a fullscreen game, are you still there, and is she on something light?"""
        hide = presence.fullscreen()
        if hide == self.isVisible():
            if hide and self.open:
                self.open = False
                self.give_focus_back()
            self.setVisible(not hide)
            self.seen = self.styles = None
        if hide:
            return
        user.SetWindowPos(int(self.winId()), -1, 0, 0, 0, 0, 0x13)  # stay above other windows that are always on top
        face = self.face
        if face.state == "rest" and not face.napping and not self.plan and not self.dozing and presence.away() > CLOSE_EYES:
            self.dozing = True
            self.fall_asleep()
        if not values["body"]:
            x, screen = int(self.live.now["x"] + 60), QGuiApplication.primaryScreen()
            color = screen.grabWindow(0, x, 20, 1, 1).toImage().pixelColor(0, 0)
            if self.ink != (color.lightness() > 140):
                self.ink, self.seen = not self.ink, None

    def tick(self):
        now = time.perf_counter()
        dt, self.last = clamp(now - self.last, 0, .05), now
        if now - self.checked > 1 and not self.carried:
            self.checked = now
            self.check_around()
        face, live = self.face, self.live
        for step in [step for step in self.plan if step[0] <= face.time]:
            if step in self.plan:  # an earlier step can change the plan
                self.plan.remove(step)
                step[1]()
        mouse = QPointF(QCursor.pos() - self.pos())
        if mouse != self.mouse:
            self.mouse, self.mouse_moved = mouse, face.time
        if self.dozing and presence.away() < 1:  # you are back
            self.dozing, self.plan = False, []
            if not self.off and face.state == "rest":
                self.wake_up()

        middle = live.now.get("x", self.width() / 2)
        near = (mouse.x() - middle, mouse.y() - 14) if face.time - self.mouse_moved < 1.2 else None
        face.update(dt, near, self.loudness() if face.state in ("listening", "speaking") else 0)
        if "x" in live.now and self.isVisible():
            self.check_hover(now)
        size = None
        if self.open:
            floats = values["floating"]
            if self.view == "settings":
                size = 340, self.options.sizeHint().height() + 28, 32 if floats else 26, 0, 50
            elif self.view == "memories":
                size = 340, self.memories.sizeHint().height() + 28, 32 if floats else 26, 0, 50
            elif self.view == "people":
                size = 340, self.people.sizeHint().height() + 28, 32 if floats else 26, 0, 50
            else:
                status = 24 if values["mood"] and values["feelings"] or values["usage"] else 0  # the line below the input
                size = 340, (108 if face.napping else 136) + self.height_of_words() + status, 32 if floats else 26, 30, 28 if face.napping else 50
        if self.falling and live.now["y"] < 25:  # just before she hits the edge, because a sound needs a moment to start
            self.falling = False
            chime.play("dropped")
        loading = 1 if self.just_loaded else self.progress() if self.loading else None
        face.awake, face.mood = loading or 0, feelings.mood()
        if feelings.changed is not self.felt:
            self.show_feeling()
        if face.napping:
            self.mood_sound = ""
        elif face.state != "rest":
            self.sound_at = max(self.sound_at, face.time + .3)
        elif self.mood_sound and face.time > self.sound_at:
            chime.play(self.mood_sound)
            self.mood_sound = ""
        live.update(dt, values["place"] * self.width(), self.width(), size,
                    abs(mouse.x() - middle) ** 2 + mouse.y() ** 2 < 150 ** 2, "", self.note, self.words(),
                    (mouse.x(), mouse.y()) if self.carried else None, loading, self.step, self.alarm())
        self.move_panel(dt)

        seen = live.looks_like()
        changed = seen != self.seen
        if changed and self.isVisible():
            self.seen = seen
            area = live.area()
            self.repaint(self.area.united(area).toAlignedRect())
            self.area = area
            if not (face.napping and live.slept_at is not None and face.time - live.slept_at > 3):  # slow breathing needs few
                self.busy_until = now + .3
        if not self.isVisible():
            self.timer.start(200)
        elif now < self.busy_until:
            ctypes.windll.dwmapi.DwmFlush()  # wait until the screen shows it, so every picture is seen once
            self.timer.start(0 if time.perf_counter() - now > .002 else 5)
        else:
            self.timer.start(30)

    def move_panel(self, dt):
        n, panel = self.live.now, self.panel
        seen = clamp(n["panel"] * 1.6 - .6, 0, 1)
        if seen < .02:
            panel.hide()
            return
        if self.view == "settings":
            self.preview.move_on(dt, self.demo if self.face.time < self.demo_until else "")
        elif self.view == "memories":
            self.show_memories()
        elif self.view == "people":
            self.show_people()
        else:
            self.label.setFixedHeight(self.height_of_words())
            self.show_status()
        panel.setFixedHeight({"settings": self.options, "memories": self.memories, "people": self.people, "talk": self.talk}[self.view].sizeHint().height())
        panel.move(round(n["x"] - 154), round(n["y"] + n["h"] - 14 - panel.height()))
        self.fade.setEnabled(seen < .99)
        self.fade.setOpacity(seen)
        panel.show()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.fillRect(event.rect(), Qt.transparent)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        self.live.draw(p, self.devicePixelRatioF(), self.ink)
