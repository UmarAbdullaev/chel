"""How the island shows her steps while she finds something out: searching, reading pages, looking further.

They are in her body, next to her eyes, like a live activity on a phone: a small mark that moves, the words of the step,
and a thin line along the bottom that fills up. island.py makes room for it.
A step is (kind, detail), see KINDS. web.py sends them.

Four styles were drawn and compared, and this one was picked: see "How she shows her steps" in docs/PLAN.md."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QLinearGradient, QPainterPath, QPen

from face import Springs, clamp

# kind: (what it says, how far she is with one search, 0-1). The detail is put in with {}.
KINDS = {
    "think": ("Thinking it over", .08),
    "search": ("“{}”", .22),  # the search words
    "read": ("Reading {}", .48),  # the websites
    "open": ("Opening {}", .58),
    "check": ("Checking the pages", .78),
    "find": ("Finding the sentence", .9),
    "further": ("Looking further", 0),
    "say": ("{}", -1),  # what she says while she looks. The line stays where it was
}
WIDEST = 210  # the longest the words get, the rest is "..."
SWAP = .3  # seconds the old words need to slide away
TEXT = QColor("#cfe6ff")
BLUE = QColor("#46acff")


def font(size=12):
    made = QFont(["Segoe UI Variable Text", "Segoe UI"])
    made.setPixelSize(size)
    return made


def ease(x):
    x = clamp(x, 0, 1)
    return 1 - (1 - x) ** 3


def label(kind, detail):
    """The words of a step, like: Reading wikipedia.org +2"""
    words, _ = KINDS.get(kind, ("", 0))
    if kind == "read":
        sites = [one.strip() for one in detail.split(",") if one.strip()]
        detail = sites[0] + (f" +{len(sites) - 1}" if len(sites) > 1 else "") if sites else "the pages"
    return words.format(detail)


class Steps:
    """What she is doing, and how far each part of how it looks has moved."""

    def __init__(self):
        self.now = Springs()
        self.kind = self.detail = ""
        self.since = 0
        self.old = ("", "", -9)  # the last step, and when its words began to slide away
        self.t = 0

    def update(self, step, t, dt):
        """step: (kind, detail) or None."""
        self.t = t
        kind, detail = step or ("", "")
        if (kind, detail) != (self.kind, self.detail):
            if self.kind:
                self.old = (self.kind, self.detail, t)
            self.kind, self.detail, self.since = kind, detail, t
        part = KINDS.get(kind, ("", 0))[1]
        if part >= 0:
            self.now.go("part", part, dt, 9)
        self.now.go("on", 1 if kind else 0, dt, 12)

    def moving(self):
        return bool(self.kind) or self.now["on"] > .01

    def width(self):
        """How much room she needs next to her eyes: the mark and the words."""
        wide = QFontMetricsF(font()).horizontalAdvance(label(self.kind, self.detail))
        if self.t - self.old[2] < SWAP:
            wide = max(wide, QFontMetricsF(font()).horizontalAdvance(label(*self.old[:2])))
        return 22 + min(WIDEST, wide) + 8

    def draw(self, p, body, start, ready):
        """In her body, from start on. ready: 0-1, how far her body has its size."""
        if ready < .01 or not self.kind and self.now["on"] < .01:
            return
        p.save()
        shape = QPainterPath()
        shape.addRoundedRect(body.rect(), body.r, body.r)
        p.setClipPath(shape)
        p.setOpacity(p.opacity() * ready)
        middle = body.middle - 1
        mark(p, self.kind or self.old[0], start + 7, middle, self.t - self.since)
        right = body.right - 12
        self.words(p, start + 19, middle, right - (start + 19))
        # The line: how far she is with this search. It starts again when she looks further
        p.setOpacity(ready)
        low, inset = body.y + body.h - 2.4, body.r * .8
        track = QRectF(body.left + inset, low, body.w - 2 * inset, 1.3)
        p.fillRect(track, QColor(207, 230, 255, 26))
        filled = QRectF(track.left(), low, track.width() * clamp(self.now["part"], 0, 1), 1.3)
        glow = QLinearGradient(filled.left(), 0, filled.right(), 0)
        glow.setColorAt(0, QColor(70, 172, 255, 60))
        glow.setColorAt(1, QColor(120, 200, 255, 255))
        p.fillRect(filled, glow)
        p.setOpacity(ready * .35)
        p.fillRect(filled.adjusted(0, -1.2, 0, 1.2), glow)
        p.restore()

    def words(self, p, x, y, wide):
        """The old words leave upwards, and a moment later the new ones come up from below."""
        p.setFont(font())
        metrics = QFontMetricsF(p.font())
        base = p.opacity()
        went = (self.t - self.old[2]) / SWAP
        for words, leaving in ((label(*self.old[:2]), True), (label(self.kind, self.detail), False)):
            if not words or leaving and went >= 1:
                continue
            if leaving:
                part = ease(went / .55)
                move, seen = -part * 6, 1 - part
            else:
                part = ease((went - .3) / .7) if self.old[2] > self.since - .01 else 1
                move, seen = (1 - part) * 6, part
            p.setOpacity(base * seen)
            p.setPen(TEXT)
            p.drawText(QRectF(x, y - 12 + move, wide + 2, 24), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextSingleLine,
                       metrics.elidedText(words, Qt.ElideRight, wide))
        p.setPen(Qt.NoPen)
        p.setOpacity(base)


def mark(p, kind, x, y, age):
    """A small mark for each step, drawn in lines. Each one moves a little. age: seconds since the step began."""
    p.save()
    base = p.opacity()
    p.setOpacity(base * clamp(age / .25 + .3, 0, 1))
    p.setPen(QPen(TEXT, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    if kind == "search":  # a magnifier that looks around
        dx, dy = math.cos(age * 3.4) * .9, math.sin(age * 3.4) * .6
        p.drawEllipse(QPointF(x - 1 + dx, y - 1 + dy), 3.6, 3.6)
        p.setPen(QPen(TEXT, 1.7, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x + 1.7 + dx, y + 1.7 + dy), QPointF(x + 4.4 + dx, y + 4.4 + dy))
    elif kind in ("read", "open", "check", "find"):  # a page, with lines that are read one by one
        p.drawRoundedRect(QRectF(x - 3.8, y - 5, 7.6, 10), 1.6, 1.6)
        p.setPen(Qt.NoPen)
        p.setBrush(TEXT)
        for at in range(3):
            reading = (age * 2.2 - at) % 3
            p.setOpacity(base * (.35 + .65 * clamp(1 - abs(reading - .5), 0, 1)))
            p.drawRoundedRect(QRectF(x - 2, y - 2.6 + at * 2.3, 4 - (at == 2) * 1.4, 1), .5, .5)
        if kind in ("check", "find"):  # a light that goes down the page
            p.setOpacity(base)
            p.setBrush(BLUE)
            p.drawRoundedRect(QRectF(x - 5, y - 4.6 + 8 * (age * .9 % 1), 10, 1.2), .6, .6)
    elif kind == "further":  # an arrow going round
        p.translate(x, y)
        p.rotate(age * 220)
        p.drawArc(QRectF(-4, -4, 8, 8), 40 * 16, 270 * 16)
        tip = QPointF(4 * math.cos(math.radians(40)), -4 * math.sin(math.radians(40)))
        p.drawLine(tip, tip + QPointF(-2.6, -.6))
        p.drawLine(tip, tip + QPointF(.4, 2.6))
    elif kind == "say":  # she talks: three small bars like a voice
        p.setPen(Qt.NoPen)
        p.setBrush(TEXT)
        for at in range(3):
            tall = 2.4 + 3.6 * abs(math.sin(age * 7 + at * 1.9))
            p.drawRoundedRect(QRectF(x - 4 + at * 3.2, y - tall / 2, 1.6, tall), .8, .8)
    else:  # thinking: three dots
        p.setPen(Qt.NoPen)
        p.setBrush(TEXT)
        for at in range(3):
            p.setOpacity(base * (.35 + .65 * max(0, math.sin(age * 6 - at * .9))))
            p.drawEllipse(QPointF(x - 4 + at * 4, y), 1.3, 1.3)
    p.restore()
