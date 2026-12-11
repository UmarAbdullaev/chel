"""What plays, next to her eyes: small bars while it plays, and the name of a new song for a few seconds.

Like a running timer (ticking.py), it stays in her body for as long as it lasts. With a timer, the timer comes first.
The bars are made up: they move while it plays and stand still while it is paused. Real ones would have to listen to
what the PC plays (decided 11 December: not worth it for now).
The song comes from music.py through the window, as (playing?, "Title · Artist", seconds since the song changed), or None."""

import math

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF

from face import Springs, clamp
from ticking import font

NAME_FOR = 4  # seconds the name of a new song shows
PAUSED_FOR = 30  # seconds the bars stay after it was paused
BARS, BAR_W, BAR_GAP = 3, 3, 2.5  # how many bars, how wide each one is, and the room between them, in pixels
LOW, HIGH = 3, 12  # how high a bar is, at least and at most
STILL = [6, 9, 5]  # how high the bars stand while it is paused. Not all low, or they look like "..."
PAUSED_DIM = .55  # and they are this much as bright
FPS = 10  # how often the bars change a second. Seldom enough that she isn't drawn again all the time just for them
WIDEST = 170  # the longest a song name gets, the rest is "..."
TEXT = QColor("#cfe6ff")


class Look:
    def __init__(self):
        self.now = Springs()
        self.kind = ""  # "bars", "name" or "": what shows now
        self.playing, self.name, self.t = False, "", 0
        self.paused_at = None  # when it was paused, or None while it plays

    def update(self, song, t, dt):
        self.t = t
        if not song:
            self.kind, self.paused_at = "", None
        else:
            self.playing, self.name, since = song
            if self.playing:
                self.paused_at = None
            elif self.paused_at is None:
                self.paused_at = t
            if since < NAME_FOR and self.name:
                self.kind = "name"
            elif self.playing or t - self.paused_at < PAUSED_FOR:
                self.kind = "bars"
            else:
                self.kind = ""
        self.now.go("on", 1 if self.kind else 0, dt, 12)

    def shown(self):
        return bool(self.kind)

    def new_song(self):
        """Is the name of a new song showing? Only that brings her out while she is shy."""
        return self.kind == "name"

    def brings_out(self):
        return self.new_song()

    def one_off(self):
        return False  # the song name shows with the timer, as before

    def text(self):
        """Changes when she has to be drawn again."""
        if self.kind == "bars":
            return f"bars {int(self.t * FPS) if self.playing else -1}"
        return self.name if self.kind else ""

    def width(self):
        """How much room it needs next to her eyes."""
        if self.kind == "name":
            return min(WIDEST, QFontMetricsF(font()).horizontalAdvance(self.name)) + 12
        return BARS * BAR_W + (BARS - 1) * BAR_GAP + 12

    def heights(self):
        """How high each bar is now. Made up from a few waves, so they don't look like they repeat."""
        if not self.playing:
            return STILL
        frame = int(self.t * FPS) / FPS
        return [LOW + (HIGH - LOW) * clamp(.55 + .28 * math.sin(frame * (5.1 + 1.7 * one) + one * 2.1)
                                            + .17 * math.sin(frame * (8.3 - 1.3 * one) + one * 4.2), .08, 1) for one in range(BARS)]

    def draw(self, p, body, start, ready):
        """In her body, from start on. ready: 0-1, how far her body has its size."""
        if ready < .01 or not self.kind:
            return
        p.save()
        p.setOpacity(p.opacity() * ready * clamp(self.now["on"] * 1.3, 0, 1) * (1 if self.playing or self.kind == "name" else PAUSED_DIM))
        middle = body.middle - .5
        if self.kind == "name":
            p.setPen(TEXT)
            p.setFont(font())
            text = QFontMetricsF(font()).elidedText(self.name, Qt.ElideRight, min(WIDEST, body.right - 12 - start))
            p.drawText(QRectF(start + 4, middle - 10, WIDEST + 4, 20), Qt.AlignVCenter | Qt.AlignLeft, text)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(TEXT)
            x = start + 6
            for high in self.heights():
                p.drawRoundedRect(QRectF(x, middle - high / 2, BAR_W, high), BAR_W / 2, BAR_W / 2)
                x += BAR_W + BAR_GAP
        p.restore()
