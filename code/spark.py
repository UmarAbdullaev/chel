"""Claude's spark: an orange star of rounded rays, for the Claude tab, next to her eyes and in her settings.

The shape is claude_icon.png (white on clear, from Umar), tinted. Without the file, rays drawn here instead. It is Anthropic's mark: fine in this private app for Umar,
but check Anthropic's brand rules before the code is ever made public."""

import math
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen

SPARK = "spark"  # put this where an icon letter goes, and icon() draws the spark instead
ORANGE = QColor("#d97757")  # Claude's orange
PICTURE = Path(__file__).with_name("claude_icon.png")
tinted = {}  # colour name: the picture in that colour, made once
RAYS = 12
LONG = (1.0, .78, .92, .7)  # each ray's length, in turn, so it looks hand-drawn like the real one


def picture(colour):
    """claude_icon.png in this colour, or None without the file."""
    if colour.name() not in tinted:
        image = QImage(str(PICTURE))
        if image.isNull():
            tinted[colour.name()] = None
        else:
            image = image.convertToFormat(QImage.Format_ARGB32_Premultiplied)
            p = QPainter(image)
            p.setCompositionMode(QPainter.CompositionMode_SourceIn)  # keep its shape, take the colour
            p.fillRect(image.rect(), colour)
            p.end()
            tinted[colour.name()] = image
    return tinted[colour.name()]


def draw(p, rect, colour=ORANGE):
    """The spark, filling the middle of rect."""
    size = min(rect.width(), rect.height())
    middle = rect.center()
    if image := picture(colour):
        p.save()
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawImage(QRectF(middle.x() - size / 2, middle.y() - size / 2, size, size), image)
        p.restore()
        return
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
