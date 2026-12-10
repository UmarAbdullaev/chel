"""How the island shows timers and reminders: what is left of a timer, a timer or alarm that rings, and a reminder.

Like her lookup steps (steps.py) they are in her body, next to her eyes, like a live activity on a phone.
The state comes from alarms.py through the window, as one of:
  ("count", seconds left, seconds in all)  a timer runs
  ("ring", words, seconds since it began)   a timer or alarm rings
  ("remind", words, seconds since it began) a reminder came, and stays until you click her or press the key

A ring next to the numbers drains like a timer on a phone, and her eyes watch the numbers now and then.
Three styles were drawn and compared, and a mix of two was picked: see "How timers look" in docs/PLAN.md."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainterPath, QPen

from face import Springs, clamp

WIDEST = 190  # the longest a reminder gets, the rest is "..."
ROLL = .32  # seconds a number needs to roll to the next one
RING_EVERY = 1.65  # seconds from one ring to the next, like the sound in alarms.py
NOTES = (0, .42)  # when in each ring the sound is loudest
LAST = 10  # the last seconds of a timer turn warm. For a short timer only its last quarter
TEXT = QColor("#cfe6ff")
BLUE = QColor("#46acff")
WARM = QColor("#ffc36b")  # the last seconds of a timer, and ringing


def font(size=12, weight=QFont.Normal):
    made = QFont(["Segoe UI Variable Text", "Segoe UI"])
    made.setPixelSize(size)
    made.setWeight(weight)
    made.setStyleStrategy(QFont.PreferAntialias)
    return made


def digits_font():
    made = font(13, QFont.DemiBold)
    made.setFeature(QFont.Tag("tnum"), 1)  # all numbers equally wide, so they don't jump
    return made


def ease(x):
    x = clamp(x, 0, 1)
    return 1 - (1 - x) ** 3


def clock(seconds):
    """ "0:12", "4:05", "1:02:03" """
    left = max(0, math.ceil(seconds - 1e-6))
    hours, rest = divmod(left, 3600)
    return f"{hours}:{rest // 60:02}:{rest % 60:02}" if hours else f"{rest // 60}:{rest % 60:02}"


def mix(a, b, part):
    return QColor(*(round(x + (y - x) * part) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])))


class Look:
    """What it shows, and how far each part of how it looks has moved."""

    def __init__(self):
        self.now = Springs()
        self.kind, self.words, self.left, self.total, self.age = "", "", 0, 1, 0
        self.shown = ""  # the numbers as they are now
        self.rolled = ("", -9)  # the numbers before, and when they began to roll
        self.t = 0
        self.kicked = -1  # the last ring note that made her body jump, see kicks()

    def update(self, state, t, dt):
        """state: see the top of this file, or None."""
        self.t = t
        kind = state[0] if state else ""
        if kind != self.kind:
            self.kicked = -1
        self.kind = kind
        if kind == "count":
            self.left, self.total = state[1], max(1, state[2])
            text = clock(self.left)
            if text != self.shown:
                if self.shown:
                    self.rolled = (self.shown, t)
                self.shown = text
            self.now.go("part", clamp(self.left / self.total, 0, 1), dt, 10)
        elif kind:
            self.words, self.age = state[1], state[2]
        self.now.go("on", 1 if kind else 0, dt, 12)
        self.now.go("ring", 1 if kind == "ring" else 0, dt, 14)
        self.now.go("last", 1 if kind == "count" and self.left <= min(LAST, self.total / 4) else 0, dt, 6)

    def moving(self):
        return bool(self.kind) or self.now["on"] > .01

    def text(self):
        return self.shown if self.kind == "count" else self.words

    def width(self):
        """How much room she needs next to her eyes."""
        if self.kind == "count":
            wide = QFontMetricsF(digits_font()).horizontalAdvance(self.shown)
        else:
            wide = min(WIDEST, QFontMetricsF(font()).horizontalAdvance(self.words))
        return 21 + wide + 10

    # ---------- What the island asks ----------

    def pulse(self):
        """0-1: how loud the ringing is now, for the light along the edge of the screen."""
        if self.kind != "ring":
            return 0
        at = self.age % RING_EVERY
        return max(math.exp(-max(0, at - note) / .14) if at >= note else 0 for note in NOTES)

    def kicks(self):
        """How hard her body should jump now, once per ring note, or 0. A reminder jumps once when it comes."""
        if self.kind == "ring":
            note = int(self.age / RING_EVERY) * len(NOTES) + sum(self.age % RING_EVERY >= one for one in NOTES) - 1
            if note > self.kicked:
                self.kicked = note
                return .9 if note % len(NOTES) == 0 else .55
        elif self.kind == "remind" and self.kicked < 0 and self.age < .3:
            self.kicked = 0
            return .7
        return 0

    def glance(self):
        """Where her eyes want to look, as (x, y), or None: at the numbers now and then, and at the last ones."""
        if not self.kind:
            return None
        if self.kind == "count":
            near = self.left <= 3
            return (.55, .08) if near or self.t % 5 < 1.1 else None
        return (.5, -.05) if self.kind == "remind" else None

    # ---------- Drawing ----------

    def draw(self, p, body, start, ready):
        """In her body, from start on. ready: 0-1, how far her body has its size."""
        if ready < .01 or not self.kind and self.now["on"] < .01:
            return
        p.save()
        shape = QPainterPath()
        shape.addRoundedRect(body.rect(), body.r, body.r)
        p.setClipPath(shape)
        p.setOpacity(p.opacity() * ready * clamp(self.now["on"] * 1.3, 0, 1))
        middle = body.middle - .5
        self.mark(p, start + 7, middle)
        x = start + 19
        if self.kind == "count":
            self.numbers(p, x, middle)
        else:
            self.say(p, x, middle, body.right - 12 - x)
        p.restore()

    def color(self):
        """Blue, and warm in the last seconds and while it rings."""
        return mix(TEXT, WARM, clamp(max(self.now["last"] * .8, self.now["ring"]), 0, 1))

    def mark(self, p, x, y):
        p.save()
        color = self.color()
        p.setPen(QPen(color, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        if self.kind in ("ring", "remind"):
            self.ripples(p, x, y, color)
            swing = math.sin(self.age * 19) * 22 * math.exp(-(self.age % RING_EVERY) / .5) if self.kind == "ring" \
                else math.sin(self.age * 14) * 18 * math.exp(-self.age / .6)
            bell(p, x, y, swing, color)
        else:
            arc(p, x, y, self.now["part"], color)
        p.restore()

    def ripples(self, p, x, y, color):
        """Rings that spread from the mark, one for each ring, or one when a reminder comes."""
        p.save()
        base = p.opacity()
        ages = [self.age % RING_EVERY] if self.kind == "ring" else [self.age] if self.age < 1.2 else []
        for age in ages:
            part = clamp(age / 1.1, 0, 1)
            p.setOpacity(base * .7 * (1 - part))
            p.setPen(QPen(color, 1.2 * (1 - part) + .3))
            size = 5 + 9 * (1 - (1 - part) ** 2)
            p.drawEllipse(QPointF(x, y), size, size)
        p.restore()

    def numbers(self, p, x, y):
        """Each number that changes rolls: the old one leaves upwards, the new one comes up from below."""
        p.setFont(digits_font())
        metrics = QFontMetricsF(p.font())
        base = p.opacity()
        old, since = self.rolled
        went = (self.t - since) / ROLL
        pop = 1 + .14 * self.now["last"] * math.exp(-max(0, self.t - since) / .18) if self.left <= 3 else 1
        p.setPen(self.color())
        at = x
        old = old.rjust(len(self.shown)) if len(old) < len(self.shown) else old[-len(self.shown):]
        for number, before in zip(self.shown, old):
            wide = metrics.horizontalAdvance(number)
            if number == before or went >= 1:
                p.setOpacity(base)
                self.char(p, number, at, y, wide, 0, pop)
            else:
                part = ease(went)
                p.setOpacity(base * (1 - part))
                self.char(p, before, at, y, wide, -part * 7, 1)
                p.setOpacity(base * part)
                self.char(p, number, at, y, wide, (1 - part) * 7, pop)
            at += wide
        p.setOpacity(base)
        p.setPen(Qt.NoPen)

    @staticmethod
    def char(p, number, x, y, wide, move, scale):
        p.save()
        p.translate(x + wide / 2, y + move)
        p.scale(scale, scale)
        p.drawText(QRectF(-wide, -12, wide * 2, 24), Qt.AlignCenter, number)
        p.restore()

    def say(self, p, x, y, wide):
        """The words of a ringing timer or a reminder. They come up from below."""
        p.setFont(font())
        metrics = QFontMetricsF(p.font())
        part = ease(self.age / .35)
        base = p.opacity()
        p.setOpacity(base * part)
        p.setPen(self.color() if self.kind == "ring" else TEXT)
        p.drawText(QRectF(x, y - 12 + (1 - part) * 6, wide + 2, 24), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextSingleLine,
                   metrics.elidedText(self.words, Qt.ElideRight, wide))
        p.setOpacity(base)
        p.setPen(Qt.NoPen)


# ---------- The marks, drawn in lines ----------


def arc(p, x, y, part, color):
    """A ring that drains clockwise from the top, with a dot at its end."""
    r = 5.2
    rect = QRectF(x - r, y - r, 2 * r, 2 * r)
    p.setPen(QPen(QColor(color.red(), color.green(), color.blue(), 45), 1.6))
    p.drawEllipse(rect)
    p.setPen(QPen(color, 1.8, Qt.SolidLine, Qt.RoundCap))
    p.drawArc(rect, 90 * 16, round(-360 * 16 * part))
    end = math.radians(90 - 360 * part)
    p.setPen(Qt.NoPen)
    p.setBrush(color)
    p.drawEllipse(QPointF(x + r * math.cos(end), y - r * math.sin(end)), 1.3, 1.3)


def bell(p, x, y, swing, color):
    """A bell that swings from its top."""
    p.save()
    p.translate(x, y - 4.6)
    p.rotate(swing)
    path = QPainterPath(QPointF(-4.4, 7.2))
    path.cubicTo(-3.2, 6, -3.4, 4.6, -3.4, 3)
    path.cubicTo(-3.4, -.2, -1.8, -.4, 0, -.4)
    path.cubicTo(1.8, -.4, 3.4, -.2, 3.4, 3)
    path.cubicTo(3.4, 4.6, 3.2, 6, 4.4, 7.2)
    path.closeSubpath()
    p.setPen(QPen(color, 1.3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(path)
    p.drawLine(QPointF(0, -.4), QPointF(0, -1.6))
    p.setPen(Qt.NoPen)
    p.setBrush(color)
    p.drawEllipse(QPointF(math.sin(math.radians(swing)) * -1.2, 8.4), 1.15, 1.15)  # the clapper lags behind
    p.restore()
