"""The Music tab: the cover, the song and its artist, the app, how far it is (click the bar to jump), and ⏮ ⏯ ⏭.

music.py reads the player; this only shows what it read last, and hands the buttons to it."""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

import music
from island import font
from tabs import icon_font
from talk import WIDE, button

COVER = 64  # pixels, the cover is square
ROUND = 10  # how round its corners are
BAR = 4  # how thick the progress bar is
BAR_HIGH = 18  # the place you can click on it
ICONS = {"previous": "", "play": "", "pause": "", "next": ""}  # Segoe Fluent Icons
TEXT, FAINT, BLUE, GROOVE = QColor("#ffffff"), QColor("#9a9a9a"), QColor("#4ab6ff"), QColor("#3a3a3c")


class Cover(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(COVER, COVER)
        self.picture = None

    def show_cover(self, data):
        image = QImage.fromData(data) if data else QImage()
        self.picture = None if image.isNull() else QPixmap.fromImage(image).scaled(
            COVER * 2, COVER * 2, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        shape = QPainterPath()
        shape.addRoundedRect(QRectF(self.rect()), ROUND, ROUND)
        p.setClipPath(shape)
        if self.picture:
            p.drawPixmap(self.rect(), self.picture)
        else:  # a music note instead
            p.fillRect(self.rect(), QColor("#1c1c1e"))
            p.setPen(FAINT)
            big = icon_font()
            big.setPixelSize(26)
            p.setFont(big)
            p.drawText(self.rect(), Qt.AlignCenter, "")
        p.end()


class Seek(QWidget):
    """The progress bar. Click it to jump there."""
    jumped = Signal(float)  # how far you clicked, 0-1

    def __init__(self):
        super().__init__()
        self.setFixedHeight(BAR_HIGH)
        self.setCursor(Qt.PointingHandCursor)
        self.part = 0

    def show_part(self, part):
        if abs(part - self.part) > .001:
            self.part = part
            self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.width():
            self.jumped.emit(min(1, max(0, event.position().x() / self.width())))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        y, w = (self.height() - BAR) / 2, self.width()
        p.setBrush(GROOVE)
        p.drawRoundedRect(QRectF(0, y, w, BAR), BAR / 2, BAR / 2)
        p.setBrush(BLUE)
        p.drawRoundedRect(QRectF(0, y, max(BAR, w * self.part), BAR), BAR / 2, BAR / 2)
        p.end()


def label(size=13, weight=QFont.Normal, color=TEXT):
    made = QLabel(textFormat=Qt.PlainText)
    made.setFont(font(size, weight))
    made.setStyleSheet(f"color: {color.name()}")
    return made


class MusicView(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedWidth(WIDE)
        self.song = None
        self.cover_of = None  # changed_at of the song whose cover is shown
        self.cover = Cover()
        self.title, self.artist = label(14, QFont.DemiBold), label(12, color=FAINT)
        self.at, self.left = label(11, color=FAINT), label(11, color=FAINT)
        self.left.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        for one in (self.at, self.left):
            one.setFixedWidth(42)
        self.seek = Seek()
        self.seek.jumped.connect(self.jump)
        self.buttons = {what: button(what.capitalize(), lambda what=what: self.press(what), ICONS[what])
                        for what in ("previous", "play", "next")}

        words = QVBoxLayout(spacing=2)
        words.addStretch()
        words.addWidget(self.title)
        words.addWidget(self.artist)
        words.addStretch()
        top = QHBoxLayout(spacing=12)
        top.addWidget(self.cover)
        top.addLayout(words, 1)
        bar = QHBoxLayout(spacing=8)
        for one in (self.at, self.seek, self.left):
            bar.addWidget(one, 1 if one is self.seek else 0)
        row = QHBoxLayout(spacing=18)
        row.addStretch()
        for one in self.buttons.values():
            row.addWidget(one)
        row.addStretch()
        column = QVBoxLayout(self, spacing=6)
        column.setContentsMargins(0, 0, 0, 0)
        column.addLayout(top)
        column.addLayout(bar)
        column.addLayout(row)

    def there(self):
        """Is there a song to show?"""
        return music.now() is not None

    def wanted_height(self, napping):
        return self.sizeHint().height()

    def move_on(self, dt):
        song = self.song = music.now()
        if not song:
            return
        if song.changed_at != self.cover_of:
            self.cover_of = song.changed_at
            self.cover.show_cover(song.cover)
        room = WIDE - COVER - 12
        self.title.setText(self.title.fontMetrics().elidedText(song.title, Qt.ElideRight, room))
        self.title.setToolTip(song.title)
        about = f"{song.artist} · {song.app}" if song.artist else song.app
        self.artist.setText(self.artist.fontMetrics().elidedText(about, Qt.ElideRight, room))
        self.at.setText(music.clock(song.position) if song.length else "")
        self.left.setText(f"-{music.clock(song.length - song.position)}" if song.length else "")
        self.seek.show_part(song.position / song.length if song.length else 0)
        self.seek.setEnabled(bool(song.length) and song.can_seek)
        for what, can in zip(("previous", "next"), song.can_skip):
            self.buttons[what].setEnabled(can)  # grey when the player has no other song, like one video
        play = self.buttons["play"]
        play.setText(ICONS["pause" if song.playing else "play"])
        play.setToolTip("Pause" if song.playing else "Play")
        play.setAccessibleName(play.toolTip())

    def press(self, what):
        music.control("toggle" if what == "play" else what)

    def jump(self, part):
        if self.song and self.song.length:
            music.jump(self.song.length * part)
