"""The system monitor's warning next to her eyes: a chart icon and "CPU 94% · Chrome" in amber, while the CPU or memory
stays at 90% or more (system.py decides, after two reads in a row).

It is first in the row next to her eyes (beside.py), after a running timer: a busy PC is what he most needs to see
(Umar, 11 December). It lasts, never brings her out while she is shy, and makes no sound."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF

from alerting import ICON, icon_font
from ticking import font

WIDEST = 170  # the longest the words get, the rest is "…"
CHART = "\ue9d9"  # Segoe Fluent Icons: a chart
COLOUR = QColor("#ffc36b")  # amber, like the other warnings


class Look:
    def __init__(self):
        self.said = ""

    def update(self, words, t, dt):
        self.said = words or ""

    def shown(self):
        return bool(self.said)

    def one_off(self):
        return False

    def brings_out(self):
        return False

    def words(self):
        return self.said

    def text(self):
        return self.said

    def width(self):
        return ICON + 12 + 5 + min(WIDEST, QFontMetricsF(font()).horizontalAdvance(self.said))

    def draw(self, p, body, start, ready):
        if ready < .01 or not self.said:
            return
        p.save()
        p.setOpacity(p.opacity() * ready)
        middle, x = body.middle - .5, start + 6
        p.setPen(COLOUR)
        p.setFont(icon_font())
        p.drawText(QRectF(x, middle - 10, ICON, 20), Qt.AlignCenter, CHART)
        p.setFont(font())
        words = QFontMetricsF(font()).elidedText(self.said, Qt.ElideRight, WIDEST)
        p.drawText(QRectF(x + ICON + 5, middle - 10, WIDEST + 4, 20), Qt.AlignVCenter | Qt.AlignLeft, words)
        p.restore()
