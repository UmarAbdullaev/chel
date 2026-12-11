"""Claude's spark: an orange star of rounded rays, for the Claude tab, next to her eyes and in her settings.

Drawn here as shapes, not copied from a file. It is Anthropic's mark: fine in this private app for Umar,
but check Anthropic's brand rules before the code is ever made public."""

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPen

SPARK = "spark"  # put this where an icon letter goes, and icon() draws the spark instead
ORANGE = QColor("#d97757")  # Claude's orange
RAYS = 12
LONG = (1.0, .78, .92, .7)  # each ray's length, in turn, so it looks hand-drawn like the real one


def draw(p, rect, colour=ORANGE):
    """The spark, filling the middle of rect."""
    size = min(rect.width(), rect.height())
    middle = rect.center()
    reach = size * .5
    p.save()
    pen = QPen(colour, max(1.3, size * .085))
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    for ray in range(RAYS):
        angle = math.tau * ray / RAYS + .2
        end = reach * LONG[ray % len(LONG)] - pen.widthF() / 2
        p.drawLine(middle, middle + QPointF(math.cos(angle) * end, math.sin(angle) * end))
    p.restore()


def icon(p, rect, letter, colour, size=16):
    """An icon: the spark for SPARK, otherwise a letter of Segoe Fluent Icons in colour."""
    if letter == SPARK:
        side = min(rect.width(), rect.height(), size + 1)
        draw(p, rect.adjusted((rect.width() - side) / 2, (rect.height() - side) / 2,
                              -(rect.width() - side) / 2, -(rect.height() - side) / 2))
        return
    p.save()
    shape = QFont(["Segoe Fluent Icons", "Segoe MDL2 Assets"])
    shape.setPixelSize(size)
    p.setFont(shape)
    p.setPen(colour)
    p.drawText(rect, Qt.AlignCenter, letter)
    p.restore()
