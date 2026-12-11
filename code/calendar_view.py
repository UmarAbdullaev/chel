"""The Calendar tab: a small clock line, the month with a dot on busy days, and what's next: his Google events and her
reminders, in time order. Click a day to see that day, click it again to go back.

google_calendar.py reads Google; alarms.py has her reminders. Read only: nothing here changes his calendar."""

from datetime import date, datetime, timedelta

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import alarms
import google_calendar
import google_signin
from island import font
from tabs import icon_font
from talk import WIDE

MOST = 6  # lines in the list, then "+3 more"
CELL_HIGH = 26  # pixels, one day in the month
LINE_HIGH = 34  # pixels, one thing in the list
TEXT, FAINT, FAINTER = QColor("#ffffff"), QColor("#8e8e93"), QColor("#48484a")
ACCENT = QColor("#0a84ff")
BELL = ""  # Segoe Fluent Icons: her reminders
HEADS = "MTWTFSS"


def first_of(day):
    return day.replace(day=1)


def week_words(now):
    return f"{now:%H:%M}  {now:%A} {now.day} {now:%B} · Week {now.isocalendar().week}"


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
        self.setFixedWidth(WIDE)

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
                p.setFont(font(11, QFont.DemiBold))
                p.drawText(QRectF(10, y, WIDE - 20, 22), Qt.AlignLeft | Qt.AlignBottom, rest[0])
                y += 22
                continue
            when, title, mine, colour, place = rest
            if mine:
                p.setPen(FAINT)
                p.setFont(icon_font())
                p.drawText(QRectF(8, y, 12, LINE_HIGH), Qt.AlignCenter, BELL)
            else:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(colour) if colour else ACCENT)
                p.drawRoundedRect(QRectF(12, y + 8, 3, LINE_HIGH - 16), 1.5, 1.5)
            p.setPen(FAINT)
            p.setFont(font(12))
            p.drawText(QRectF(24, y, 64, LINE_HIGH), Qt.AlignLeft | Qt.AlignVCenter, when)
            p.setPen(TEXT)
            p.setFont(font(13, QFont.DemiBold))
            room = WIDE - 100
            top = QRectF(92, y + (2 if place else 0), room, LINE_HIGH / 2 + 6 if place else LINE_HIGH)
            p.drawText(top, Qt.AlignLeft | (Qt.AlignBottom if place else Qt.AlignVCenter),
                       p.fontMetrics().elidedText(title, Qt.ElideRight, room))
            if place:
                p.setPen(FAINT)
                p.setFont(font(11))
                p.drawText(QRectF(92, y + LINE_HIGH / 2 + 2, room, LINE_HIGH / 2 - 2), Qt.AlignLeft | Qt.AlignTop,
                           p.fontMetrics().elidedText(place, Qt.ElideRight, room))
            y += LINE_HIGH
        p.end()


class CalendarView(QWidget):
    def __init__(self, clock=datetime.now):
        super().__init__()
        self.now = clock
        self.setFixedWidth(WIDE)
        self.month = first_of(self.now().date())
        self.picked = None
        self.clock = QLabel()
        self.clock.setFont(font(14))
        self.clock.setStyleSheet("color: #ffffff;")
        self.title = QLabel()
        self.title.setFont(font(13, QFont.DemiBold))
        self.title.setStyleSheet("color: #ffffff;")
        self.back, self.ahead = QPushButton("‹"), QPushButton("›")
        for made, do, words in ((self.back, self.previous, "Last month"), (self.ahead, self.next, "Next month")):
            made.setFlat(True)
            made.setFixedSize(26, 22)
            made.setCursor(Qt.PointingHandCursor)
            made.setStyleSheet("color: #8e8e93; font-size: 16px; border: none;")
            made.setAccessibleName(words)
            made.clicked.connect(do)
        head = QHBoxLayout(spacing=0)
        head.setContentsMargins(10, 0, 4, 0)
        head.addWidget(self.title)
        head.addStretch()
        head.addWidget(self.back)
        head.addWidget(self.ahead)
        self.grid = Month(self)
        self.list = Lines()
        self.more, self.note = QLabel(), QLabel()
        for label in (self.more, self.note):
            label.setFont(font(12))
            label.setStyleSheet("color: #8e8e93;")
            label.setAlignment(Qt.AlignCenter)
            label.hide()
        column = QVBoxLayout(self, spacing=4)
        column.setContentsMargins(0, 0, 0, 0)
        clock_row = QHBoxLayout()
        clock_row.setContentsMargins(10, 0, 10, 2)
        clock_row.addWidget(self.clock)
        column.addLayout(clock_row)
        column.addLayout(head)
        column.addWidget(self.grid)
        column.addWidget(self.list)
        column.addWidget(self.more)
        column.addWidget(self.note)
        self.shown_lines = []
        self.move_on(0)

    def there(self):
        """The Calendar tab is always there (Umar, 11 December), while its switch is on."""
        return True

    def wanted_height(self, napping):
        return self.sizeHint().height()

    def sizeHint(self):
        return QSize(WIDE, self.layout().sizeHint().height())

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
        """("thing", when, title, mine, colour, place) for that day, in time order. Places only for a picked day."""
        found = [((0, one.start) if one.all_day else (1, one.start), google_calendar.when(one, day, now),
                  google_calendar.cut(one.title), False, one.colour, one.place if self.picked else "")
                 for one in google_calendar.on(day, now)]
        found += [((1, at), f"{at:%H:%M}", google_calendar.cut(what), True, "", "")
                  for at, what in self.reminders() if at.date() == day and (day != now.date() or at >= now)]
        return [("thing", *rest) for _, *rest in sorted(found, key=lambda one: one[0])]

    def lines(self):
        """What the list shows: (when, title, mine)."""
        return [tuple(one[1:4]) for one in self.shown_lines if one[0] == "thing"]

    def move_on(self, dt):
        now = self.now()
        self.clock.setText(week_words(now))
        self.title.setText(f"{self.month:%B %Y}")
        today = now.date()
        days = [self.picked] if self.picked else [today, today + timedelta(1)]
        shown, left = [], 0
        for day in days:
            found = self.things(day, now)
            room = MOST - sum(kind == "thing" for kind, *_ in shown)
            if not found and not self.picked:
                continue
            words = google_calendar.day_words(day, now)
            shown.append(("head", words[3:] if words.startswith("on ") else words.capitalize()))
            shown += found[:room]
            left += len(found) - len(found[:room])
        if self.picked and not shown[1:]:
            shown.append(("head", "Nothing that day"))
        self.shown_lines = shown
        self.list.show_lines(shown)
        self.more.setText(f"+{left} more" if left else "")
        self.more.setVisible(left > 0)
        note = self.note_words(now)
        self.note.setText(note)
        self.note.setVisible(bool(note))
        self.grid.update()

    def note_words(self, now):
        if not google_signin.signed_in() and not google_calendar.events:
            return "Connect Google Calendar in settings"
        if google_calendar.problem == "signed out":
            return "Sign in again in settings"
        outside = not (google_calendar.months_around(now.date())[0] <= self.month < google_calendar.months_around(now.date())[1])
        if outside and self.month not in google_calendar.extra and google_calendar.problem == "offline":
            return "Not read yet: no internet."
        if google_calendar.read_at and now.timestamp() - google_calendar.read_at > google_calendar.STALE:
            return f"As of {datetime.fromtimestamp(google_calendar.read_at):%H:%M}"
        return ""
