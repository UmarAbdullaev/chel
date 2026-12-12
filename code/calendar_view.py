"""The Calendar tab: a small clock line, the month with a dot on busy days, and what's next: his Google events and her
reminders, in time order. Click a day to see that day, click it again to go back.

google_calendar.py reads Google; alarms.py has her reminders. Read only: nothing here changes his calendar."""

import threading
from datetime import date, datetime, timedelta

from PySide6.QtCore import QObject, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

import alarms
import google_calendar
import google_signin
import log
from island import font
from tabs import icon_font
from talk import WIDE

MOST = 5  # lines in the list, then "+3 more"
LEFT = 220  # pixels, the left side: the day's things, or the clock
GAP = 18  # pixels between the left side and the month
WIDTH = LEFT + GAP + WIDE  # the whole tab, wider than the others, like the reference
CELL_HIGH = 26  # pixels, one day in the month
LINE_HIGH = 30  # pixels, one thing in the list
TIME_X, TIME_WIDE, TITLE_X = 18, 46, 66  # pixels: where the time starts, how wide it is, where the title starts
TEXT, FAINT, FAINTER = QColor("#ffffff"), QColor("#8e8e93"), QColor("#48484a")
ACCENT = QColor("#0a84ff")
BELL = "\uea8f"  # Segoe Fluent Icons: her reminders
HEADS = "MTWTFSS"


def first_of(day):
    return day.replace(day=1)


def week_words(now):
    return f"{now:%H:%M}  {now:%A} {now.day} {now:%B}"


def short(when):
    """The time for the tab's narrow column: "now (until 16:00)" is "now", "until 01:00" is "– 01:00"."""
    return "now" if when.startswith("now") else when.replace("until", "–")


class Signed(QObject):
    signed = Signal(str)  # the sign-in thread is done: "" or why not


class Clock(QWidget):
    """The left side when nothing is on: the time big, its seconds faint, and the date."""

    def __init__(self):
        super().__init__()
        self.now = datetime.now()
        self.setFixedSize(LEFT, 130)

    def show_time(self, now):
        if now.replace(microsecond=0) != self.now.replace(microsecond=0):
            self.now = now
            self.update()

    def text(self):
        return week_words(self.now)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = self.now
        big = font(46, QFont.Bold)
        p.setFont(big)
        p.setPen(TEXT)
        time_text = f"{now:%H:%M}"
        wide = p.fontMetrics().horizontalAdvance(time_text)
        p.drawText(QRectF(4, 18, LEFT, 60), Qt.AlignLeft | Qt.AlignBottom, time_text)
        p.setFont(font(16, QFont.DemiBold))
        p.setPen(FAINTER)
        p.drawText(QRectF(4 + wide + 4, 18, 40, 54), Qt.AlignLeft | Qt.AlignBottom, f"{now:%S}")
        p.setFont(font(15, QFont.DemiBold))
        p.setPen(FAINT)
        p.drawText(QRectF(4, 82, LEFT, 24), Qt.AlignLeft | Qt.AlignVCenter, f"{now:%A}, {now.day} {now:%B}")
        p.end()


class Arrow(QWidget):
    """‹ or ›: a month back or ahead. Drawn here, so the settings' button style can't squeeze it."""

    def __init__(self, letter, words, do):
        super().__init__()
        self.letter, self.do, self.hover = letter, do, False
        self.setFixedSize(28, 24)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(words)
        self.setToolTip(words)

    def enterEvent(self, _):
        self.hover = True
        self.update()

    def leaveEvent(self, _):
        self.hover = False
        self.update()

    def mousePressEvent(self, _):
        self.do()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setPen(TEXT if self.hover else FAINT)
        p.setFont(icon_font())
        p.drawText(self.rect(), Qt.AlignCenter, self.letter)
        p.end()


class Month(QWidget):
    """The 7 × 6 days of a month, Monday first. Today filled, other months faint, a dot under busy days."""

    def __init__(self, view):
        super().__init__()
        self.view = view
        self.setFixedSize(WIDE, CELL_HIGH * 7)
        self.setCursor(Qt.PointingHandCursor)

    def cell(self, at):
        wide = WIDE / 7
        return QRectF(at % 7 * wide, CELL_HIGH * (1 + at // 7), wide, CELL_HIGH)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(font(11, QFont.DemiBold))
        p.setPen(FAINT)
        for at, head in enumerate(HEADS):
            p.drawText(QRectF(at * WIDE / 7, 0, WIDE / 7, CELL_HIGH), Qt.AlignCenter, head)
        p.setFont(font(12))
        for at, (day, today, busy, other) in enumerate(self.view.days()):
            box = self.cell(at)
            picked = day == self.view.picked
            if today or picked:
                p.setPen(Qt.NoPen)
                p.setBrush(ACCENT if today else QColor("#3a3a3c"))
                p.drawRoundedRect(box.adjusted(7, 2, -7, -2), 8, 8)
            p.setPen(FAINTER if other else TEXT)
            p.drawText(box.adjusted(0, -2, 0, -2), Qt.AlignCenter, str(day.day))
            if busy:
                p.setPen(Qt.NoPen)
                p.setBrush(TEXT if today else FAINT)
                p.drawEllipse(box.center().x() - 1.5, box.bottom() - 5, 3, 3)
        p.end()

    def mousePressEvent(self, event):
        y = event.position().y() - CELL_HIGH
        if y < 0:
            return
        at = int(y // CELL_HIGH) * 7 + int(event.position().x() // (WIDE / 7))
        days = self.view.days()
        if 0 <= at < len(days):
            self.view.pick(days[at][0])


class Lines(QWidget):
    """The things in the list: (when, title, mine, colour, place)."""

    def __init__(self):
        super().__init__()
        self.shown = []
        self.setFixedWidth(LEFT)

    def show_lines(self, shown):
        self.shown = shown
        self.setFixedHeight(sum(LINE_HIGH if kind == "thing" else 22 for kind, *_ in shown))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        y = 0
        for kind, *rest in self.shown:
            if kind == "head":
                p.setPen(FAINT)
                heading = font(10, QFont.DemiBold)
                heading.setCapitalization(QFont.AllUppercase)
                heading.setLetterSpacing(QFont.AbsoluteSpacing, .8)
                p.setFont(heading)
                p.drawText(QRectF(TIME_X, y, LEFT - TIME_X, 22), Qt.AlignLeft | Qt.AlignBottom, rest[0])
                y += 22
                continue
            when, title, mine, colour, place, routine = rest
            quiet = routine  # his routine: everything faint, so the real things stand out
            if mine:
                p.setPen(FAINTER if quiet else FAINT)
                small = icon_font()
                small.setPixelSize(11)
                p.setFont(small)
                p.drawText(QRectF(4, y, 12, LINE_HIGH), Qt.AlignCenter, BELL)
            else:
                bar = QColor(colour) if colour else QColor(ACCENT)
                bar.setAlphaF(.35 if quiet else 1)
                p.setPen(Qt.NoPen)
                p.setBrush(bar)
                p.drawRoundedRect(QRectF(8, y + 9, 2.5, LINE_HIGH - 18), 1.25, 1.25)
            p.setPen(FAINTER if quiet else FAINT)
            p.setFont(font(12))
            p.drawText(QRectF(TIME_X, y, TIME_WIDE, LINE_HIGH), Qt.AlignLeft | Qt.AlignVCenter, when)
            p.setPen(FAINT if quiet else TEXT)
            p.setFont(font(13, QFont.DemiBold if when == "now" else QFont.Normal))
            room = LEFT - TITLE_X - 4
            top = QRectF(TITLE_X, y + (2 if place else 0), room, LINE_HIGH / 2 + 6 if place else LINE_HIGH)
            p.drawText(top, Qt.AlignLeft | (Qt.AlignBottom if place else Qt.AlignVCenter),
                       p.fontMetrics().elidedText(title, Qt.ElideRight, room))
            if place:
                p.setPen(FAINT)
                p.setFont(font(11))
                p.drawText(QRectF(TITLE_X, y + LINE_HIGH / 2 + 2, room, LINE_HIGH / 2 - 2), Qt.AlignLeft | Qt.AlignTop,
                           p.fontMetrics().elidedText(place, Qt.ElideRight, room))
            y += LINE_HIGH
        p.end()


class CalendarView(QWidget):
    def __init__(self, clock=datetime.now):
        super().__init__()
        self.now = clock
        self.setFixedWidth(WIDTH)
        self.month = first_of(self.now().date())
        self.picked = None
        self.clock = Clock()
        self.title = QLabel()
        self.title.setFont(font(13, QFont.DemiBold))
        self.title.setStyleSheet("color: #ffffff;")
        self.back = Arrow("\ue76b", "Last month", self.previous)
        self.ahead = Arrow("\ue76c", "Next month", self.next)
        head = QHBoxLayout(spacing=0)
        head.setContentsMargins(10, 0, 0, 0)
        head.addWidget(self.title)
        head.addStretch()
        head.addWidget(self.back)
        head.addWidget(self.ahead)
        self.grid = Month(self)
        self.list = Lines()
        self.more, self.note = QLabel(), QLabel()
        for label in (self.more, self.note):
            label.setFont(font(12))
            label.setStyleSheet(f"color: #8e8e93; padding-left: {TIME_X}px;")
            label.setWordWrap(True)
            label.setFixedWidth(LEFT)
            label.hide()
        left = QVBoxLayout(spacing=4)
        left.setContentsMargins(0, 0, 0, 0)
        left.addWidget(self.clock)
        left.addWidget(self.list)
        left.addWidget(self.more)
        left.addWidget(self.note)
        left.addStretch()
        right = QVBoxLayout(spacing=4)
        right.setContentsMargins(0, 0, 0, 0)
        right.addLayout(head)
        right.addWidget(self.grid)
        right.addStretch()
        both = QHBoxLayout(self, spacing=GAP)
        both.setContentsMargins(0, 0, 0, 0)
        both.addLayout(left)
        both.addLayout(right)
        self.note.setTextFormat(Qt.RichText)
        self.note.linkActivated.connect(self.clicked)
        self.signing = ""  # the sign-in from here: "", "waiting", or why it didn't work
        self.open_settings = lambda page: None  # the window puts its own here
        self.done = Signed()
        self.done.signed.connect(self.signed)
        self.shown_lines = []
        self.broken = False
        self.move_on(0)

    def there(self):
        """The Calendar tab is always there (Umar, 11 December), while its switch is on."""
        return True

    def wanted_height(self, napping):
        return self.sizeHint().height()

    def wanted_width(self):
        return WIDTH

    def sizeHint(self):
        return QSize(WIDTH, self.layout().sizeHint().height())

    # ---------- The month ----------

    def days(self):
        """The 42 days shown: (day, today, busy, other month)."""
        today = self.now().date()
        first = self.month - timedelta(self.month.weekday())
        shown = [first + timedelta(n) for n in range(42)]
        busy = google_calendar.busy_days(shown[0], shown[-1]) | self.mine_days(shown[0], shown[-1])
        return [(day, day == today, day in busy, day.month != self.month.month) for day in shown]

    def previous(self):
        self.go(google_calendar.add_months(self.month, -1))

    def next(self):
        self.go(google_calendar.add_months(self.month, 1))

    def go(self, month):
        self.month, self.picked = month, None
        google_calendar.want(month)
        self.move_on(0)

    def pick(self, day):
        """Show that day's things; the same day again goes back to today and tomorrow."""
        self.picked = None if day == self.picked else day
        self.move_on(0)

    # ---------- Her reminders ----------

    def reminders(self):
        """Her alarms and reminders: (at, what). Timers are next to her eyes already."""
        with alarms.lock:
            kept = [one for one in alarms.alarms if one["kind"] in ("alarm", "remind")]
        found = []
        for one in kept:
            try:
                found.append((datetime.fromisoformat(one["at"]), " ".join(str(one.get("what") or "Reminder").split())))
            except (KeyError, ValueError, TypeError):
                continue
        return found

    def mine_days(self, first, last):
        return {at.date() for at, _ in self.reminders() if first <= at.date() <= last}

    # ---------- The list ----------

    def things(self, day, now):
        """("thing", when, title, mine, colour, place, routine) for that day, in time order. Places only for a picked
        day. Routine: his repeating events without guests, shown faint."""
        found = [((0, one.start) if one.all_day else (1, one.start), short(google_calendar.when(one, day, now)),
                  google_calendar.cut(one.title), False, one.colour, one.place if self.picked else "", one.routine)
                 for one in google_calendar.on(day, now)]
        found += [((1, at), f"{at:%H:%M}", google_calendar.cut(what), True, "", "", False)
                  for at, what in self.reminders() if at.date() == day and (day != now.date() or at >= now)]
        return [("thing", *rest) for _, *rest in sorted(found, key=lambda one: one[0])]

    def lines(self):
        """What the list shows: (when, title, mine)."""
        return [tuple(one[1:4]) for one in self.shown_lines if one[0] == "thing"]

    def move_on(self, dt):
        try:
            self.show_now()
        except Exception as error:  # never stop her: one log line, the tab keeps what it had
            if not self.broken:
                self.broken = True
                log.write(f"calendar tab: {type(error).__name__}: {error}")

    def show_now(self):
        now = self.now()
        self.clock.show_time(now)
        self.title.setText(f"{self.month:%B %Y}")
        today = now.date()
        days = [self.picked] if self.picked else [today, today + timedelta(1)]
        shown, left = [], 0
        for day in days:
            found = self.things(day, now)
            room = MOST - sum(kind == "thing" for kind, *_ in shown)
            real = [one for one in found if not one[6]]
            if not real and not self.picked:
                continue  # only his routine that day: the clock, not noise
            kept = real[:room]
            kept += [one for one in found if one[6]][:room - len(kept)]  # his routine only where there is room, faint
            words = google_calendar.day_words(day, now)
            shown.append(("head", words[3:] if words.startswith("on ") else words.capitalize()))
            shown += [one for one in found if any(one is k for k in kept)]  # in time order
            left += len(real) - len(real[:room])  # "+3 more" counts only what matters
        if self.picked and not shown[1:]:
            shown.append(("head", "Nothing that day"))
        self.shown_lines = shown
        self.list.show_lines(shown)
        self.list.setVisible(bool(shown))
        self.clock.setVisible(not shown)  # nothing on today or tomorrow: the time and date, like the reference
        self.more.setText(f"+{left} more" if left else "")
        self.more.setVisible(left > 0)
        words, link = self.note_words(now)
        shown = f'<a href="{link}" style="color: #0a84ff; text-decoration: none;">{words}</a>' if link else words
        if shown != self.note.text():
            self.note.setText(shown)
        self.note.setVisible(bool(words))
        self.grid.update()

    def note_words(self, now):
        """The faint line under the left side, and what clicking it does: "sign", "settings" or ""."""
        if self.signing == "waiting":
            return "Finish signing in in your browser\u2026", ""
        if not google_signin.signed_in() and (not google_calendar.events or google_calendar.problem == "signed out"):
            if google_signin.client() is None:
                return "Set up Google Calendar", "settings"  # the one-time setup, on the settings page
            if self.signing:
                return f"Couldn't sign in: {self.signing}. Try again", "sign"
            if google_calendar.problem == "signed out":
                return "Google ended the sign-in. Sign in again", "sign"
            return "Sign in with Google", "sign"
        outside = not (google_calendar.months_around(now.date())[0] <= self.month < google_calendar.months_around(now.date())[1])
        if outside and self.month not in google_calendar.extra and google_calendar.problem == "offline":
            return "Not read yet: no internet.", ""
        if google_calendar.read_at and now.timestamp() - google_calendar.read_at > google_calendar.STALE:
            return f"As of {datetime.fromtimestamp(google_calendar.read_at):%H:%M}", ""
        return "", ""

    def clicked(self, link):
        """The note's link: sign in here (in a thread, like the settings page), or open the Calendar settings."""
        if link == "settings":
            self.open_settings("calendar")
        elif link == "sign" and self.signing != "waiting":
            self.signing = "waiting"
            threading.Thread(target=lambda: self.done.signed.emit(google_signin.sign_in()), daemon=True,
                             name="google sign-in").start()

    def signed(self, why):
        self.signing = why
        if not why:
            google_calendar.signed_in_again()
