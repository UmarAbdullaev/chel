"""The window she lives in: always on top, see-through, and only she herself can be clicked.

How she acts is in acting.py. When she opens you see the tabs (tabs.py, only with more than one), the open tab, and the
row to talk to her (talk.py). A tab is a widget with wanted_height(napping) and move_on(dt): the Chel tab is in talk.py,
the Music tab in music_view.py. A new tool is a new tab: its file, a line in make_panel(), and when it shows in tabs_now().

Needs: pip install PySide6-Essentials"""

import ctypes
import time
from pathlib import Path
from datetime import datetime
from ctypes import wintypes

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QCursor, QGuiApplication, QPainter
from PySide6.QtWidgets import QApplication, QGraphicsOpacityEffect, QLineEdit, QVBoxLayout, QWidget

import alerts
import chime
import claude
import clips
import parts
import shelf
import system
import google_calendar
import feelings
import music
import presence
import settings
from acting import Acting
from face import Face, clamp
from island import Island, font
from settings import values
from calendar_view import CalendarView
from claude_view import ClaudeView
from clips_view import ClipsView
from shelf_view import ShelfView
from system_view import SystemView
from music_view import MusicView
from settings_window import SettingsWindow
from tabs import HIGH as TABS_HIGH, Tabs
from talk import Bottom, Talk

CLOSED, OPEN = 90, 620  # how high the window is
PANEL_WIDE = 308  # pixels, the tabs inside her when she's open (the Calendar is wider)
OPEN_AFTER = .22  # seconds the mouse has to be on her until she opens
CLOSE_AFTER = .06  # the same for closing
STAY_OPEN = 8  # seconds she stays open after you clicked "Open" on her icon next to the clock, until the mouse is on her
CLOSE_EYES = 10 * 60  # seconds without you until she closes her eyes. Only for show: chel.py switches everything off later
MIDDLE = 100  # let go of her this close to the middle of the screen (in pixels), and she goes exactly there
AROUND = 136  # how much higher she opens than the open tab: her eyes, the row to talk to her and the edges
AROUND_NAPPING = 108  # the same while she naps: her eyes are smaller
GAP = 10  # pixels between the tabs, the open tab and the row to talk to her

user = ctypes.WinDLL("user32")
user.GetForegroundWindow.restype = wintypes.HWND
user.SetForegroundWindow.argtypes = [wintypes.HWND]
user.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
NO_FOCUS, NO_CLICKS = 0x08000000, 0x20  # Windows' names: WS_EX_NOACTIVATE, WS_EX_TRANSPARENT

# Like the iPhone's Dynamic Island (decided with Umar, 11 December): black, raised parts a little lighter, white text
STYLE = """
QLabel { color: #ffffff; }
QPushButton, QLineEdit { min-height: 36px; max-height: 36px; border: 0; border-radius: 18px; padding: 0 14px;
                         background: #1c1c1e; color: #fff; }
QLineEdit { padding: 0 16px; placeholder-text-color: #8e8e93; selection-background-color: #60cdff; selection-color: #000; }
QPushButton:hover { background: #2c2c2e; }
QPushButton:pressed { background: #3a3a3c; }
QPushButton:disabled { color: #48484a; }
QPushButton#main { background: #0a84ff; font-weight: 600; }
QPushButton#main:hover { background: #409cff; }
QPushButton#icon { min-width: 36px; max-width: 36px; padding: 0; font-family: "Segoe Fluent Icons", "Segoe MDL2 Assets";
                   font-size: 14px; }
QPushButton#play { min-width: 44px; max-width: 44px; min-height: 44px; max-height: 44px; border-radius: 22px; padding: 0;
                   background: #ffffff; color: #000000; font-family: "Segoe Fluent Icons", "Segoe MDL2 Assets"; font-size: 16px; }
QPushButton#play:hover { background: #e5e5ea; }
QPushButton#play:pressed { background: #c7c7cc; }
QPushButton#plain { min-width: 44px; max-width: 44px; min-height: 44px; max-height: 44px; border-radius: 22px; padding: 0;
                    background: transparent; color: #ffffff; font-family: "Segoe Fluent Icons", "Segoe MDL2 Assets"; font-size: 18px; }
QPushButton#plain:hover { background: #1c1c1e; }
QPushButton#plain:disabled { color: #48484a; background: transparent; }
"""


def png_bytes(image):
    """A picture as PNG, for the clipboard history."""
    from PySide6.QtCore import QBuffer, QIODevice
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())


def talking():
    """Is her AI switched on? Not before you answered the first-start question."""
    return values["talk"] and values["asked"]


def first_cost():
    """What Yes to "Do you want to talk to me?" means here."""
    if parts.ready():
        return "Everything I need is already on this PC."
    from workshop import SETUPS
    needed = SETUPS["full" if parts.big_card() else "light"][2]
    missing = sum(parts.ALL[one].size for one in needed if not parts.ALL[one].there())
    return f"I'd download {missing / 1e9:.1f} GB for that. You can keep using your PC meanwhile."


class Window(Acting, QWidget):
    typed = Signal(str)  # you typed something to her
    shelved = Signal(list)  # you dropped these files on her shelf: their names
    pressed = Signal(str)  # you pressed "nap", "wake" or "quit", or "poked" her until she was annoyed
    told = Signal(str, str, str)

    def __init__(self):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.NoDropShadowWindowHint)
        self.setWindowTitle("Chel")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAcceptDrops(True)  # files dropped on her go on the shelf
        QApplication.clipboard().dataChanged.connect(self.copied)  # clipboard history, see clips.py
        self.setFont(font(13))
        self.setStyleSheet(STYLE)
        self.face = Face()
        self.live = Island(self.face)
        self.loudness = lambda: 0  # chel.py replaces these two: how loud you or she is (0-1),
        self.words = lambda: ""  # and the words she is saying right now
        self.try_voice = lambda: None  # and this: let you hear the voice you picked in the settings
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
        self.alert, self.alert_seen, self.alert_sleepy = None, None, False  # see acting.react_to_alert()
        self.settings_window = SettingsWindow(self.face)
        self.settings_window.components.awake = lambda: not self.off
        self.settings_window.components.again.connect(self.wake_again)
        self.settings_window.chel.quit.connect(lambda: self.pressed.emit("quit"))
        self.settings_window.chel.voice_changed.connect(lambda: self.try_voice())
        self.make_panel()
        self.talking = talking()  # is her AI switched on (and was the first-start question answered)?
        self.talk.answered.connect(self.first_answer)
        if not values["asked"]:
            self.talk.ask_first(first_cost())
            QTimer.singleShot(1500, self.come_out)  # she asks by herself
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
        self.panel.setFixedWidth(PANEL_WIDE)
        self.fade = QGraphicsOpacityEffect(self.panel)
        self.panel.setGraphicsEffect(self.fade)
        self.panel.hide()

        self.talk, self.music, self.claude, self.calendar = Talk(), MusicView(), ClaudeView(), CalendarView()
        self.views = {"talk": self.talk, "music": self.music, "claude": self.claude,
                      "calendar": self.calendar, "system": SystemView(), "shelf": ShelfView(),
                      "clips": ClipsView()}  # the tabs, in this order
        self.watching = False  # is the System tab open, so system.py reads every second?
        self.view = "talk"  # the open one. It stays open for the next time she opens
        self.calendar.open_settings = self.open_settings  # its "Set up Google Calendar" link
        self.tabs = Tabs(self.views)
        self.tabs.picked.connect(self.show_tab)
        self.bottom = Bottom()
        self.bottom.typed.connect(self.typed.emit)
        self.bottom.napping.connect(self.press_nap)
        self.bottom.gear.connect(self.open_settings)
        self.bottom.quitting.connect(lambda: self.pressed.emit("quit"))
        self.bottom.input.installEventFilter(self)
        column = QVBoxLayout(self.panel, spacing=GAP)
        column.setContentsMargins(0, 0, 0, 0)
        for one in (self.tabs, *self.views.values(), self.bottom):
            column.addWidget(one)
        self.show_tab("talk")

    # ---------- Her AI switched on or off, and the first-start question ----------

    def first_answer(self, yes):
        """You answered "Do you want to talk to me?". Yes: she gets the parts that fit this PC by herself."""
        values["asked"], values["talk"] = True, yes
        settings.save()
        if yes and not parts.ready():
            self.settings_window.components.start_setup("full" if parts.big_card() else "light")
        if not yes:
            self.talk.say("OK. You can switch me on later in Settings, Talk to Chel.")
            self.open_until = time.perf_counter() + 4
        self.follow_talk()

    def follow_talk(self):
        """Tell her life when her AI was switched on or off in settings."""
        now = talking()
        if now != self.talking:
            self.talking = now
            self.pressed.emit("wake" if now else "talk off")
            self.show_tab(self.view)
        components = self.settings_window.components
        if self.off and components.wanted:  # she is getting her parts: how far
            done, total = components.progress()
            self.talk.say(f"Getting my parts: {done / 1e9:.1f} of {total / 1e9:.1f} GB. You can keep using your PC.")

    def tabs_now(self):
        """The tabs to show now: the Chel tab, Music while something is in a player, Claude while a session is open,
        and the Calendar and System always while their switches are on."""
        chel = talking() or not self.talk.question.isHidden() or self.settings_window.components.wanted
        others = self.other_tabs()
        return (["talk"] if chel or not others else []) + others

    def other_tabs(self):
        return ((["music"] if self.music.there() else [])
                + (["claude"] if values["claude"] and self.claude.there() else [])
                + (["calendar"] if values["calendar"] else [])
                + (["system"] if values["system"] else [])
                + (["shelf"] if values["shelf"] and self.views["shelf"].there() else [])
                + (["clips"] if values["clipboard"] and self.views["clips"].there() else []))

    def watch_system(self):
        """Tell system.py whether the System tab is open now. When it closes, its list goes back to sorting by CPU."""
        watching = self.open and self.view == "system"
        if watching != self.watching:
            self.watching = watching
            system.watch(watching)
            if not watching:
                self.views["system"].sort = "cpu"

    def panel_width(self):
        """How wide the open tab wants her: 308 pixels, or wider for the Calendar (two sides, like the reference)."""
        view = self.views[self.view]
        return view.wanted_width() if hasattr(view, "wanted_width") else PANEL_WIDE

    def show_tab(self, name):
        names = self.tabs_now()
        self.view = name if name in names else "talk"
        for one, view in self.views.items():
            view.setVisible(one == self.view)
        self.tabs.show_these(names, self.view)
        self.tabs.setVisible(len(names) > 1)

    def come_out(self):
        """Open her without the mouse on her. She waits a moment for it."""
        self.open, self.open_until = True, time.perf_counter() + STAY_OPEN
        self.resize(self.width(), OPEN)
        self.timer.start(0)

    def open_settings(self, page=""):
        """Open her settings window, on this page or on the one you saw last. She closes."""
        self.open, self.open_until = False, 0
        self.give_focus_back()
        self.settings_window.open(page)

    def wake_again(self):
        """You changed her parts, so she sleeps for a moment."""
        if not self.off:
            self.pressed.emit("nap")
        self.pressed.emit("wake")

    def press_nap(self):
        self.pressed.emit("wake" if self.off else "nap")

    def song(self):
        """What plays, for next to her eyes, see playing.py."""
        song = music.now()
        if not song:
            return None
        return song.playing, f"{song.title} · {song.artist}" if song.artist else song.title, time.monotonic() - song.changed_at

    def tell(self, moment, text="", more=""):
        """Tell her what is happening. This works from everywhere, also while other things run."""
        self.told.emit(moment, text, more)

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

    def copied(self):
        """You copied something somewhere: into the clipboard history, if it is text and not private."""
        if not values["clipboard"]:
            return
        data = QApplication.clipboard().mimeData()
        if data is None:
            return
        formats = data.formats()
        no = clips.says_no(formats, data.data)  # a password manager's "don't keep this"
        files = [url.toLocalFile() for url in data.urls() if url.isLocalFile()] if data.hasUrls() else []
        if files:  # files first: Explorer puts their names as text too
            clips.copied_files(files, formats, no=no)
        elif data.hasText() and data.text().strip():  # then text: Word and Excel put a picture of it too
            clips.copied(data.text(), formats, no=no)
        elif data.hasImage():
            image = QApplication.clipboard().image()
            if not image.isNull():
                clips.copied_image(png_bytes(image), formats, no=no)

    # ---------- The shelf: files dragged onto her ----------

    def files_in(self, data):
        """The files being dragged, or [] if it isn't files (text, a link, one of her own tiles)."""
        if not values["shelf"] or not data.hasUrls():
            return []
        return [url.toLocalFile() for url in data.urls() if url.isLocalFile() and url.toLocalFile()]

    def dragEnterEvent(self, event):
        """Files dragged onto her: she opens on the Shelf tab. Anything else: she stays as she is."""
        if not self.files_in(event.mimeData()):
            event.ignore()
            return
        event.acceptProposedAction()
        shelf_view = self.views["shelf"]
        shelf_view.dragging = True
        if not self.open:
            self.come_out()
        self.show_tab("shelf")

    def dragMoveEvent(self, event):
        """Only on her: the rest of her window is the top of your screen."""
        if self.open and self.panel.geometry().contains(event.position().toPoint()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, _):
        self.views["shelf"].dragging = False
        self.open_until = time.perf_counter() + 1  # a moment to come back, then she closes as usual
        if self.view == "shelf" and not shelf.items:
            self.show_tab("talk")

    def dropEvent(self, event):
        shelf_view = self.views["shelf"]
        shelf_view.dragging = False
        added = shelf.add(self.files_in(event.mimeData()))
        if added:
            event.setDropAction(Qt.LinkAction)  # the files stay where they are
            event.accept()
            self.face.show("happy")
            self.then(1.2, lambda: self.face.show("neutral"))
            self.shelved.emit([Path(one).name for one in shelf.items[:added]])  # she may say something about it
        self.show_tab("shelf" if shelf.items else "talk")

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
        passing = over and not self.open and not mine and user.GetAsyncKeyState(1) & 0x8000
        if passing:
            over = False  # you are dragging something else past her: she stays shut, unless it is files (see dragEnterEvent)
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
            if self.open and now - self.left_at > CLOSE_AFTER:
                self.open = False
                self.give_focus_back()
        if not self.open and n["panel"] < .05 and self.height() != CLOSED and n["y"] + n["h"] < 70 and not self.carried:
            self.resize(self.width(), CLOSED)
        if (over or self.open) and now - self.sound_ready > 1:
            self.sound_ready = now
            chime.get_ready()
        # While something is dragged past her she takes the mouse, so Windows asks her whether she wants it
        self.set_styles(clicks=bool(over or self.open or self.carried or passing and values["shelf"]), focus=self.in_front())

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
        clips.follow_setting()
        self.follow_talk()
        hide = presence.fullscreen()
        if hide == self.isVisible():
            if hide and self.open:
                self.open = False
                self.give_focus_back()
            self.setVisible(not hide)
            self.seen = self.styles = None
        if hide:
            return
        if not user.GetAsyncKeyState(1) & 0x8000:  # not while you drag: the picture of what you drag would go behind her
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
        names = self.tabs_now()
        if self.view not in names or self.tabs.isVisible() != (len(names) > 1):
            self.show_tab(self.view)  # its player closed, or a player opened
        self.watch_system()
        if self.open:
            floats = values["floating"]
            high = (AROUND_NAPPING if face.napping else AROUND) + self.views[self.view].wanted_height(face.napping)
            high += TABS_HIGH + GAP if len(names) > 1 else 0
            size = self.panel_width() + 32, high, 32 if floats else 26, 30, 28 if face.napping else 50
        if self.falling and live.now["y"] < 25:  # just before she hits the edge, because a sound needs a moment to start
            self.falling = False
            chime.play("dropped")
        self.alert = alerts.look(time.monotonic())
        self.react_to_alert(self.alert)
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
                    (mouse.x(), mouse.y()) if self.carried else None, loading, self.step, self.alarm(), self.song(),
                    alert=self.alert, claude=claude.look(time.monotonic()) if values["claude"] else None,
                    soon=google_calendar.soon(datetime.now()) if values["calendar"] and values["calendar beside"] else None,
                    system=system.look() if values["system warnings"] else None)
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
            self.bottom.close_menu()  # closed with her
            panel.hide()
            return
        self.views[self.view].move_on(dt)
        panel.setFixedWidth(self.panel_width())
        panel.setFixedHeight(panel.layout().sizeHint().height())
        panel.move(round(n["x"] - panel.width() / 2), round(n["y"] + n["h"] - 14 - panel.height()))
        self.fade.setEnabled(seen < .99)
        self.fade.setOpacity(seen)
        panel.show()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.fillRect(event.rect(), Qt.transparent)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        self.live.draw(p, self.devicePixelRatioF(), self.ink)
