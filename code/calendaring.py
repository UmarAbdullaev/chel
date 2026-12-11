"""How his next Google event looks next to her eyes: a calendar icon and "Standup · 8 min", from 15 minutes before it
until 5 minutes after it started ("Standup · now").

The state comes from google_calendar.soon() through the window: (title, "8 min") or None. It lives in the row next to
her eyes (beside.py) and lasts, like the music."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QFontMetricsF

from alerting import ICON, TEXT, icon_font
from ticking import font

WIDEST = 160  # the longest the words get, the rest is "…"
CALENDAR = "\ue787"  # Segoe Fluent Icons: a calendar


class Look:
    def __init__(self):
        self.title, self.left = "", ""

    def update(self, soon, t, dt):
        self.title, self.left = soon or ("", "")

    def shown(self):
        return bool(self.title)

    def one_off(self):
        return False

    def brings_out(self):
        return False

    def words(self):
        return f"{self.title} · {self.left}" if self.title else ""

    def text(self):
        return self.words()

    def width(self):
        return ICON + 12 + 5 + min(WIDEST, QFontMetricsF(font()).horizontalAdvance(self.words()))

    def draw(self, p, body, start, ready):
        if ready < .01 or not self.title:
            return
        p.save()
        p.setOpacity(p.opacity() * ready)
        middle, x = body.middle - .5, start + 6
        p.setPen(TEXT)
        p.setFont(icon_font())
        p.drawText(QRectF(x, middle - 10, ICON, 20), Qt.AlignCenter, CALENDAR)
        p.setFont(font())
        words = QFontMetricsF(font()).elidedText(self.words(), Qt.ElideRight, WIDEST)
        p.drawText(QRectF(x + ICON + 5, middle - 10, WIDEST + 4, 20), Qt.AlignVCenter | Qt.AlignLeft, words)
        p.restore()
