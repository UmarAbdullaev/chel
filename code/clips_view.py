"""The Clipboard tab: what you copied lately, newest first: text, pictures and files (12 December).

Click one to copy it again, then paste it where you want. The small cross on a line takes it out of the list.
"""

import time

from PySide6.QtCore import QFileInfo, QMimeData, QRectF, QSize, Qt, QUrl
from PySide6.QtGui import QColor, QImage, QImageReader, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QFileIconProvider, QWidget

import clips
from island import font
from talk import WIDE

ROW = 32  # pixels, a line of text or files
PICTURE_ROW = 60  # pixels, a picture
THUMB = 52  # its little picture
FOOT = 26  # the line under the list
CROSS = 16
FILE_ICON = 18  # pixels, a file's icon
FLASH = 1.2  # seconds "Copied" shows on the line you clicked
TEXT, FAINT, HOVER, BLUE, GREEN = QColor("#ffffff"), QColor("#8e8e93"), QColor("#1c1c1e"), QColor("#0a84ff"), QColor("#30d158")


def small_picture(path, wide, high):
    """A picture file fitted into wide x high pixels on screen, read already small so a big photo doesn't take long.
    Sharp on scaled screens: read at up to twice that size. None if it can't be read."""
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    size = reader.size()
    if not size.isValid() or size.width() <= 0 or size.height() <= 0:
        return None
    fit = min(wide / size.width(), high / size.height(), 1)  # its size on screen, as a part of its real size
    sharp = min(2 * fit, 1)  # how big it is read
    reader.setScaledSize(QSize(max(1, round(size.width() * sharp)), max(1, round(size.height() * sharp))))
    image = reader.read()
    if image.isNull():
        return None
    picture = QPixmap.fromImage(image)
    picture.setDevicePixelRatio(image.width() / max(1, size.width() * fit))
    return picture


def mime_for(clip):
    """What goes back on the clipboard when you click it."""
    data = QMimeData()
    if clip.kind == "image":
        data.setImageData(QImage.fromData(clip.png, "PNG"))
    elif clip.kind == "files":
        data.setUrls([QUrl.fromLocalFile(one) for one in clip.files])
    else:
        data.setText(clip.text)
    return data


class ClipsView(QWidget):
    def __init__(self, clipboard=None):
        super().__init__()
        self.clipboard = clipboard or QApplication.clipboard()
        self.hover = None  # the line under the mouse
        self.flash = None  # (key, seconds left): the one you just copied again
        self.seen = None
        self.thumbs = {}  # key -> its little picture or icon
        self.pictures = set()  # keys of picture files shown as their picture
        self.setMouseTracking(True)
        self.setFixedWidth(WIDE)
        self.setFixedHeight(self.wanted_height(False))

    def there(self):
        return bool(clips.items)

    def heights(self):
        return [PICTURE_ROW if one.kind == "image" or one.picture_file() else ROW for one in clips.items]

    def wanted_height(self, napping):
        return (sum(self.heights()) or ROW) + FOOT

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
            keys = {one.key() for one in clips.items}
            self.thumbs = {key: picture for key, picture in self.thumbs.items() if key in keys}
            self.setFixedHeight(self.wanted_height(False))
            self.update()

    # Where things are

    def row(self, n):
        heights = self.heights()
        return QRectF(0, sum(heights[:n]), self.width(), heights[n])

    def cross(self, n):
        box = self.row(n)
        return QRectF(box.right() - CROSS - 8, box.center().y() - CROSS / 2, CROSS, CROSS)

    def clear_box(self):
        return QRectF(self.width() - 80, self.height() - FOOT, 80, FOOT)

    def row_at(self, point):
        top = 0
        for n, high in enumerate(self.heights()):
            if top <= point.y() < top + high:
                return n
            top += high
        return None

    def thumb(self, clip):
        key = clip.key()
        if key not in self.thumbs:
            if clip.kind == "image":
                image = QImage.fromData(clip.png, "PNG")
                fit = min(THUMB * 2 / max(1, image.width()), THUMB / max(1, image.height()), 1)
                sharp = min(2 * fit, 1)
                picture = QPixmap.fromImage(image.scaled(max(1, round(image.width() * sharp)), max(1, round(image.height() * sharp)),
                                                         Qt.KeepAspectRatio, Qt.SmoothTransformation))
                picture.setDevicePixelRatio(sharp / fit if fit else 1)
                self.thumbs[key] = picture
            elif clip.picture_file() and (picture := small_picture(clip.files[0], THUMB * 2, THUMB)):
                self.thumbs[key] = picture
                self.pictures.add(key)
            else:
                self.thumbs[key] = QFileIconProvider().icon(QFileInfo(clip.files[0])).pixmap(FILE_ICON * 2, FILE_ICON * 2)
        return self.thumbs[key]

    # Drawing

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not clips.items:
            p.setPen(FAINT)
            p.setFont(font(13))
            p.drawText(QRectF(0, 0, self.width(), ROW), Qt.AlignCenter, "Nothing copied yet")
        for n, clip in enumerate(clips.items):
            box = self.row(n)
            if n == self.hover:
                p.setPen(Qt.NoPen)
                p.setBrush(HOVER)
                p.drawRoundedRect(box.adjusted(2, 1, -2, -1), 8, 8)
            copied = self.flash and self.flash[0] == clip.key()
            right = 64 if n == self.hover else 52
            p.setFont(font(12))
            p.setPen(GREEN if copied else FAINT)
            p.drawText(QRectF(box.right() - right - 6, box.top(), right, box.height()), Qt.AlignRight | Qt.AlignVCenter,
                       "Copied" if copied else "" if n == self.hover else clips.ago(clip.when))
            left = 10
            if clip.kind == "image" or clip.picture_file() and (self.thumb(clip), clip.key() in self.pictures)[1]:
                picture = self.thumb(clip)
                wide, high = picture.deviceIndependentSize().width(), picture.deviceIndependentSize().height()
                spot = QRectF(left, box.top() + (box.height() - high) / 2, wide, high)
                rounded = QPainterPath()
                rounded.addRoundedRect(spot, 6, 6)
                p.save()
                p.setClipPath(rounded)
                p.drawPixmap(spot, picture, QRectF(picture.rect()))
                p.restore()
                left += wide + 10
            elif clip.kind == "files":
                icon = self.thumb(clip)  # drawn into a fixed box: with a scaled screen Windows gives a bigger one
                p.drawPixmap(QRectF(left, box.center().y() - FILE_ICON / 2, FILE_ICON, FILE_ICON), icon, QRectF(icon.rect()))
                left += FILE_ICON + 8
            p.setPen(FAINT if clip.kind == "image" else TEXT)
            if clip.kind == "files":
                p.setPen(TEXT)
            p.setFont(font(13))
            room = box.width() - left - right - 16
            p.drawText(QRectF(left, box.top(), room, box.height()), Qt.AlignLeft | Qt.AlignVCenter,
                       p.fontMetrics().elidedText(clip.words(), Qt.ElideRight, room))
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
            clips.remove(clips.items[n])
        elif n is not None:
            clip = clips.items[n]
            self.clipboard.setMimeData(mime_for(clip))  # it comes back to the top of the list by itself
            self.flash = (clip.key(), FLASH)
        elif clips.items and self.clear_box().contains(point):
            clips.clear()
        self.hover = None
        self.update()
        event.accept()  # so her window doesn't take it as picking her up
