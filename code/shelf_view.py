"""The Shelf tab: the files you dropped on her, as tiles with their icon and name (11 December).

Drag a tile out into a chat, an email or a folder. Double-click opens the file. The small cross on a tile takes it
off the shelf (the file itself stays). While you drag files over her, the tab shows a blue frame: let go to keep them.
"""

import os
from pathlib import Path

from PySide6.QtCore import QFileInfo, QMimeData, QPoint, QRectF, QSize, Qt, QUrl
from PySide6.QtGui import QColor, QDrag, QFont, QPainter, QPen
from PySide6.QtWidgets import QApplication, QFileIconProvider, QWidget

import clips
import shelf
from island import font
from talk import WIDE

COLUMNS = 4
TILE_WIDE, TILE_HIGH = WIDE / COLUMNS, 80  # pixels
ICON = 34  # pixels, a file's icon
CROSS = 16  # pixels across the small cross on a tile
FOOT = 26  # the line under the tiles: how many, and "Clear all"
EMPTY_HIGH = 96
TEXT, FAINT, HOVER, BLUE = QColor("#ffffff"), QColor("#8e8e93"), QColor("#1c1c1e"), QColor("#0a84ff")


class ShelfView(QWidget):
    def __init__(self):
        super().__init__()
        self.dragging = False  # files are being dragged over her: the frame shows, and the tab is there
        self.hover = None  # the tile under the mouse
        self.pressed = None  # (tile, where) when you pressed on one, to drag it out
        self.seen = None  # shelf.changed when it was last drawn
        self.icons = {}  # path -> its icon
        self.setMouseTracking(True)
        self.setCursor(Qt.ArrowCursor)
        self.setFixedWidth(WIDE)
        self.setFixedHeight(self.wanted_height(False))

    def there(self):
        return bool(shelf.items) or self.dragging

    def wanted_height(self, napping):
        if not shelf.items:
            return EMPTY_HIGH
        rows = (len(shelf.items) + COLUMNS - 1) // COLUMNS
        return rows * TILE_HIGH + FOOT

    def sizeHint(self):
        return QSize(WIDE, self.wanted_height(False))

    def move_on(self, dt):
        if self.seen != (shelf.changed, self.dragging):
            self.seen = shelf.changed, self.dragging
            self.setFixedHeight(self.wanted_height(False))
            self.hover = None
            self.update()

    # Where things are

    def tile(self, n):
        return QRectF((n % COLUMNS) * TILE_WIDE, (n // COLUMNS) * TILE_HIGH, TILE_WIDE, TILE_HIGH)

    def cross(self, n):
        box = self.tile(n)
        return QRectF(box.right() - CROSS - 6, box.top() + 4, CROSS, CROSS)

    def clear_box(self):
        return QRectF(self.width() - 80, self.height() - FOOT, 80, FOOT)

    def tile_at(self, point):
        for n in range(len(shelf.items)):
            if self.tile(n).contains(point):
                return n
        return None

    def icon(self, path):
        """A picture file shows its picture; any other file its icon. Both at their size in pixels on screen."""
        if path not in self.icons:
            from clips_view import small_picture
            picture = small_picture(path, TILE_WIDE - 16, ICON) if clips.is_picture(path) else None
            if picture is None:
                picture = QFileIconProvider().icon(QFileInfo(path)).pixmap(ICON * 2, ICON * 2)
                picture.setDevicePixelRatio(picture.width() / ICON)
            self.icons[path] = picture
        return self.icons[path]

    # Drawing

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.dragging:
            p.setPen(QPen(BLUE, 1.5, Qt.DashLine))
            p.setBrush(QColor(10, 132, 255, 28))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 14, 14)
        if not shelf.items:
            p.setPen(BLUE if self.dragging else FAINT)
            p.setFont(font(13))
            p.drawText(QRectF(self.rect()), Qt.AlignCenter,
                       "Let go to keep them here" if self.dragging else "Drop files on me to keep them here")
            p.end()
            return
        for n, path in enumerate(shelf.items):
            box = self.tile(n)
            if n == self.hover:
                p.setPen(Qt.NoPen)
                p.setBrush(HOVER)
                p.drawRoundedRect(box.adjusted(3, 2, -3, -2), 10, 10)
            picture = self.icon(path)
            # into a fixed box: with a scaled screen Windows gives a bigger icon than asked for
            size = picture.deviceIndependentSize()
            spot = QRectF(box.center().x() - size.width() / 2, box.top() + 8 + (ICON - size.height()) / 2, size.width(), size.height())
            p.drawPixmap(spot, picture, QRectF(picture.rect()))
            p.setPen(TEXT)
            p.setFont(font(11))
            name = Path(path).name
            words = QRectF(box.left() + 4, box.top() + 8 + ICON + 4, box.width() - 8, 30)
            shown = two_lines(p, name, words.width())
            longest = max(p.fontMetrics().horizontalAdvance(word) for word in shown.split(" "))
            wrap = Qt.TextWordWrap if longest <= words.width() else Qt.TextWrapAnywhere  # "claude_icon.png" has no space
            p.drawText(words, Qt.AlignHCenter | Qt.AlignTop | wrap, shown)
            if n == self.hover:
                cross = self.cross(n)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#3a3a3c"))
                p.drawEllipse(cross)
                p.setPen(QPen(TEXT, 1.4))
                a = cross.adjusted(5, 5, -5, -5)
                p.drawLine(a.topLeft(), a.bottomRight())
                p.drawLine(a.topRight(), a.bottomLeft())
        p.setPen(FAINT)
        p.setFont(font(12))
        count = len(shelf.items)
        p.drawText(QRectF(8, self.height() - FOOT, 200, FOOT), Qt.AlignLeft | Qt.AlignVCenter,
                   f"{count} file{'' if count == 1 else 's'}")
        p.setPen(BLUE)
        p.drawText(self.clear_box().adjusted(0, 0, -8, 0), Qt.AlignRight | Qt.AlignVCenter, "Clear all")
        p.end()

    # The mouse

    def mouseMoveEvent(self, event):
        point = event.position()
        if self.pressed and (point - self.pressed[1]).manhattanLength() >= QApplication.startDragDistance():
            n = self.pressed[0]
            self.pressed = None
            if n < len(shelf.items):
                self.drag_out(shelf.items[n])
            return
        hover = self.tile_at(point)
        if hover != self.hover:
            self.hover = hover
            self.update()
        over_link = hover is not None or self.clear_box().contains(point) and bool(shelf.items)
        self.setCursor(Qt.PointingHandCursor if over_link else Qt.ArrowCursor)

    def leaveEvent(self, _):
        self.hover = None
        self.update()

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        point = event.position()
        n = self.tile_at(point)
        if n is not None and self.cross(n).contains(point):
            shelf.remove(shelf.items[n])
            return
        if n is None and shelf.items and self.clear_box().contains(point):
            shelf.clear()
            return
        self.pressed = (n, point) if n is not None else None
        event.accept()  # so her window doesn't take it as picking her up

    def mouseReleaseEvent(self, _):
        self.pressed = None

    def mouseDoubleClickEvent(self, event):
        n = self.tile_at(event.position())
        if n is not None and Path(shelf.items[n]).exists():
            os.startfile(shelf.items[n])

    def drag_data(self, path):
        """What a dragged tile carries: the file itself, like dragging it out of Explorer."""
        data = QMimeData()
        data.setUrls([QUrl.fromLocalFile(path)])
        return data

    def drag_out(self, path):
        if not Path(path).exists():
            shelf.tidy()
            return
        drag = QDrag(self)
        drag.setMimeData(self.drag_data(path))
        drag.setPixmap(self.icon(path))
        drag.setHotSpot(QPoint(ICON // 2, ICON // 2))
        drag.exec(Qt.CopyAction | Qt.LinkAction | Qt.MoveAction, Qt.CopyAction)
        shelf.tidy()  # dropped into a folder as a move: it is gone from here


def two_lines(p, name, wide):
    """The name on at most two lines, cut in the middle if longer, so the end (".pdf") stays."""
    metrics = p.fontMetrics()
    if metrics.horizontalAdvance(name) <= 2 * wide - 8:
        return name
    return metrics.elidedText(name, Qt.ElideMiddle, 2 * wide - 8)
