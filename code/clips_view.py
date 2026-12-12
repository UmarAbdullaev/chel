"""The Clipboard tab: what you copied lately, newest first (12 December).

Click a line to copy it again, then paste it where you want. The small cross on a line takes it out of the list.
"""

import time

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QApplication, QWidget

import clips
from island import font
from talk import WIDE

ROW = 32  # pixels, one copied thing
FOOT = 26  # the line under the list: how many, and "Clear all"
CROSS = 16
FLASH = 1.2  # seconds "Copied" shows on the line you clicked
TEXT, FAINT, HOVER, BLUE, GREEN = QColor("#ffffff"), QColor("#8e8e93"), QColor("#1c1c1e"), QColor("#0a84ff"), QColor("#30d158")


class ClipsView(QWidget):
    def __init__(self, clipboard=None):
        super().__init__()
        self.clipboard = clipboard or QApplication.clipboard()
        self.hover = None  # the line under the mouse
        self.flash = None  # (text, seconds left): the line you just copied again
        self.seen = None
        self.setMouseTracking(True)
        self.setFixedWidth(WIDE)
        self.setFixedHeight(self.wanted_height(False))

    def there(self):
        return bool(clips.items)

    def wanted_height(self, napping):
        return max(1, len(clips.items)) * ROW + FOOT

    def sizeHint(self):
        return QSize(WIDE, self.wanted_height(False))

    def move_on(self, dt):
        if self.flash:
            left = self.flash[1] - dt
            self.flash = (self.flash[0], left) if left > 0 else None
            self.update()
        minute = int(time.time() // 60)  # the "5 min" on each line moves on
        if self.seen != (clips.changed, minute):
            self.seen = clips.changed, minute
            self.setFixedHeight(self.wanted_height(False))
            self.update()

    # Where things are

    def row(self, n):
        return QRectF(0, n * ROW, self.width(), ROW)

    def cross(self, n):
        box = self.row(n)
        return QRectF(box.right() - CROSS - 8, box.center().y() - CROSS / 2, CROSS, CROSS)

    def clear_box(self):
        return QRectF(self.width() - 80, self.height() - FOOT, 80, FOOT)

    def row_at(self, point):
        n = int(point.y() // ROW)
        return n if 0 <= point.y() and n < len(clips.items) else None

    # Drawing

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not clips.items:
            p.setPen(FAINT)
            p.setFont(font(13))
            p.drawText(QRectF(0, 0, self.width(), ROW), Qt.AlignCenter, "Nothing copied yet")
        for n, (text, when) in enumerate(clips.items):
            box = self.row(n)
            if n == self.hover:
                p.setPen(Qt.NoPen)
                p.setBrush(HOVER)
                p.drawRoundedRect(box.adjusted(2, 1, -2, -1), 8, 8)
            copied = self.flash and self.flash[0] == text
            right = 64 if n == self.hover else 52
            p.setFont(font(12))
            p.setPen(GREEN if copied else FAINT)
            p.drawText(QRectF(box.right() - right - 6, box.top(), right, ROW), Qt.AlignRight | Qt.AlignVCenter,
                       "Copied" if copied else "" if n == self.hover else clips.ago(when))
            p.setPen(TEXT)
            p.setFont(font(13))
            room = box.width() - 16 - right - 10
            p.drawText(QRectF(10, box.top(), room, ROW), Qt.AlignLeft | Qt.AlignVCenter,
                       p.fontMetrics().elidedText(clips.short(text), Qt.ElideRight, room))
            if n == self.hover and not copied:
                cross = self.cross(n)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#3a3a3c"))
                p.drawEllipse(cross)
                p.setPen(QPen(TEXT, 1.4))
                a = cross.adjusted(5, 5, -5, -5)
                p.drawLine(a.topLeft(), a.bottomRight())
                p.drawLine(a.topRight(), a.bottomLeft())
        if clips.items:
            p.setPen(FAINT)
            p.setFont(font(12))
            p.drawText(QRectF(10, self.height() - FOOT, 200, FOOT), Qt.AlignLeft | Qt.AlignVCenter,
                       "Click one to copy it again")
            p.setPen(BLUE)
            p.drawText(self.clear_box().adjusted(0, 0, -8, 0), Qt.AlignRight | Qt.AlignVCenter, "Clear all")
        p.end()

    # The mouse

    def mouseMoveEvent(self, event):
        hover = self.row_at(event.position())
        if hover != self.hover:
            self.hover = hover
            self.update()
        link = hover is not None or bool(clips.items) and self.clear_box().contains(event.position())
        self.setCursor(Qt.PointingHandCursor if link else Qt.ArrowCursor)

    def leaveEvent(self, _):
        self.hover = None
        self.update()

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        point = event.position()
        n = self.row_at(point)
        if n is not None and self.cross(n).contains(point):
            clips.remove(clips.items[n][0])
        elif n is not None:
            text = clips.items[n][0]
            self.clipboard.setText(text)  # it comes back to the top of the list by itself
            self.flash = (text, FLASH)
        elif clips.items and self.clear_box().contains(point):
            clips.clear()
        self.hover = None
        self.update()
        event.accept()  # so her window doesn't take it as picking her up
