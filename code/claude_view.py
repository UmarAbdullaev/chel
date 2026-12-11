"""The Claude tab: each open Claude Code session, waiting ones first, with its folder and how long it is like that.
Click one to bring its window to the front.

claude.py reads the sessions; this only shows what it read last. Watch only: no Allow or Deny here (decided 11 December)."""

import time

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QAbstractButton, QLabel, QVBoxLayout, QWidget

import claude
import limits
from settings import values
from island import font
from tabs import icon_font
from talk import WIDE

MOST = 5  # sessions shown, the rest is "+2 more"
HIGH = 44  # pixels, one session
TEXT, FAINT = QColor("#ffffff"), QColor("#8e8e93")
# Each state: its words on the right, its colour, and its mark on the left (Segoe Fluent Icons)
STATES = {"needs you": (QColor("#ffc36b"), "\uea3b"), "working": (QColor("#60cdff"), "\uf16a"),
          "done": (QColor("#5ee37a"), "\ue73e"), "idle": (FAINT, "\uea3a")}


def ago(seconds):
    """now, 2 min, 1 h, 3 d"""
    seconds = max(0, seconds)
    if seconds < 60:
        return "now"
    if seconds < 3600:
        return f"{int(seconds // 60)} min"
    if seconds < 86400:
        return f"{int(seconds // 3600)} h"
    return f"{int(seconds // 86400)} d"


def state(s):
    if s.status == "waiting":
        return "needs you"
    if s.status == "busy":
        return "working"
    return "done" if claude.finished(s) else "idle"


class SessionRow(QAbstractButton):
    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.session, self.name, self.state, self.about = None, "", "", ""
        self.clicked.connect(lambda: self.session and claude.bring_forward(self.session))

    def show_session(self, s, now):
        self.session, self.name, self.state = s, s.name, state(s)
        self.about = f"{s.folder} · {ago(now - s.since)}" if s.folder else ago(now - s.since)
        self.setToolTip(f"{s.name}: bring its window to the front")
        self.setAccessibleName(f"{s.name}, {self.state}")
        self.update()

    def sizeHint(self):
        return QSize(WIDE, HIGH)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.underMouse():
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#1c1c1e"))
            p.drawRoundedRect(QRectF(self.rect()), 10, 10)
        colour, mark = STATES[self.state]
        p.setPen(colour)
        p.setFont(icon_font())
        p.drawText(QRectF(8, 0, 16, HIGH / 2 + 6), Qt.AlignCenter, mark)
        p.setFont(font(12, QFont.DemiBold))
        state_wide = p.fontMetrics().horizontalAdvance(self.state)
        p.drawText(QRectF(0, 4, WIDE - 10, HIGH / 2), Qt.AlignRight | Qt.AlignVCenter, self.state)
        p.setPen(TEXT)
        p.setFont(font(14, QFont.DemiBold))
        room = WIDE - 34 - state_wide - 18
        p.drawText(QRectF(32, 4, room, HIGH / 2), Qt.AlignLeft | Qt.AlignVCenter,
                   p.fontMetrics().elidedText(self.name, Qt.ElideRight, room))
        p.setPen(FAINT)
        p.setFont(font(12))
        p.drawText(QRectF(32, HIGH / 2, WIDE - 40, HIGH / 2 - 4), Qt.AlignLeft | Qt.AlignVCenter,
                   p.fontMetrics().elidedText(self.about, Qt.ElideRight, WIDE - 40))
        p.end()


class ClaudeView(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedWidth(WIDE)
        self.lines = [SessionRow() for _ in range(MOST)]
        self.more, self.limits = QLabel(), QLabel()
        for label in (self.more, self.limits):
            label.setFont(font(12))
            label.setStyleSheet("color: #8e8e93;")
            label.setAlignment(Qt.AlignCenter)
            label.hide()
        column = QVBoxLayout(self, spacing=2)
        column.setContentsMargins(0, 0, 0, 0)
        for one in self.lines:
            column.addWidget(one)
            one.hide()
        column.addWidget(self.more)
        column.addWidget(self.limits)
        self.seen = None

    def there(self):
        """Are there sessions to show?"""
        return bool(claude.now())

    def rows(self):
        """The session rows that show now."""
        return [one for one in self.lines if not one.isHidden()]

    def wanted_height(self, napping):
        return self.sizeHint().height()

    def move_on(self, dt):
        sessions, now = claude.now(), time.time()
        for one, s in zip(self.lines, sessions):
            one.show_session(s, now)
        for at, one in enumerate(self.lines):
            one.setVisible(at < len(sessions))
        left = len(sessions) - MOST
        self.more.setText(f"+{left} more" if left > 0 else "")
        self.more.setVisible(left > 0)
        shown = limits.text(limits.read(now)) if values["claude limits"] else ""
        self.limits.setText(shown)
        self.limits.setVisible(bool(shown))
