"""How an alert looks next to her eyes: a small battery, a bolt, headphones or a speaker, and a number or a name.

The state comes from alerts.look() through the window, as (kind, text, colour) or None. It lives in the row next to her eyes
(beside.py): the charger, headphones and volume are one-offs, a low battery lasts until you plug in."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPen

from face import clamp
from ticking import font

WIDEST = 150  # the longest a headphones name gets, the rest is "..."
ICON = 16  # how wide the icon is, in pixels
# Segoe Fluent Icons: a bolt, headphones, a speaker, and a crossed-out speaker
ICONS = {"charger": "\ue945", "headphones": "\ue7f6", "volume": "\ue767", "muted": "\ue74f"}
TEXT = QColor("#cfe6ff")
COLOURS = {"green": QColor("#5ee37a"), "warm": QColor("#ffc36b"), "red": QColor("#ff6b6b"), "": TEXT}
ONE_OFFS = ("charger", "headphones", "volume")


def icon_font():
    made = QFont(["Segoe Fluent Icons", "Segoe MDL2 Assets"])
    made.setPixelSize(13)
    return made


class Look:
    def __init__(self):
        self.kind, self.words, self.colour = "", "", ""

    def update(self, alert, t, dt):
        self.kind, self.words, self.colour = alert or ("", "", "")

    def shown(self):
        return bool(self.kind)

    def one_off(self):
        return self.kind in ONE_OFFS

    def brings_out(self):
        return self.one_off()

    def text(self):
        return f"{self.kind} {self.words}" if self.kind else ""

    def words_width(self):
        return min(WIDEST, QFontMetricsF(font()).horizontalAdvance(self.words))

    def width(self):
        return ICON + 5 + self.words_width() + 12

    def draw(self, p, body, start, ready):
        if ready < .01 or not self.kind:
            return
        p.save()
        p.setOpacity(p.opacity() * ready)
        middle, x, colour = body.middle - .5, start + 6, COLOURS.get(self.colour, TEXT)
        if self.kind == "battery":
            self.battery(p, x, middle, colour)
        else:
            p.setPen(colour)
            p.setFont(icon_font())
            icon = ICONS["muted" if self.kind == "volume" and self.words == "Muted" else self.kind]
            p.drawText(QRectF(x, middle - 10, ICON, 20), Qt.AlignCenter, icon)
        p.setPen(colour if self.kind == "battery" else TEXT)
        p.setFont(font())
        text = QFontMetricsF(font()).elidedText(self.words, Qt.ElideRight, WIDEST)
        p.drawText(QRectF(x + ICON + 5, middle - 10, WIDEST + 4, 20), Qt.AlignVCenter | Qt.AlignLeft, text)
        p.restore()

    def battery(self, p, x, middle, colour):
        """A small battery, filled as far as it is full. The number after it says the same, so colour isn't needed."""
        full = clamp(int(self.words.rstrip("%") or 0) / 100, 0, 1)
        box = QRectF(x + .5, middle - 4, ICON - 3, 8)
        p.setPen(QPen(colour, 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(box, 2, 2)
        p.setPen(Qt.NoPen)
        p.setBrush(colour)
        p.drawRoundedRect(QRectF(box.right() + .5, middle - 1.5, 1.5, 3), .7, .7)  # the nub
        p.drawRoundedRect(QRectF(box.left() + 1.5, box.top() + 1.5, max(1.2, (box.width() - 3) * full), box.height() - 3), 1, 1)
