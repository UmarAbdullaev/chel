"""Her body on the screen: how big it is, how it moves, and how it is drawn."""

import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF

from beside import MOST, Row
import alerting
import calendaring
import clauding
import systeming
import steps
import playing
import ticking
from face import Springs, blur, clamp
from settings import values

# (width, height, corner, eye size) at 100%. Title bars are 40 high.
ATTACHED = {"rest": (72, 28, 13, 12), "active": (104, 38, 17, 19), "nap": (52, 16, 8, 9), "note": (0, 34, 15, 15)}
FLOATING = {"rest": (66, 26, 13, 12), "active": (104, 31, 15.5, 17), "nap": (42, 13, 6.5, 8), "note": (0, 30, 15, 14)}
PEEK = {"rest": 11, "nap": 6}  # how much of her you still see when she hides
STAY_MOUSE = 2  # seconds she stays out after the mouse left
STAY_NAP = 2  # seconds she stays out after falling asleep
RING = .5  # seconds the ring is visible where you poked her
CELLS = 8  # in the bubble while she wakes up
TEXT = QColor("#cfe6ff")


def font(size=12, weight=QFont.Normal):
    made = QFont(["Segoe UI Variable Text", "Segoe UI"])
    made.setPixelSize(size)
    made.setWeight(weight)
    return made


def length(text, size=12):
    """How wide a text in the bubble is."""
    return QFontMetricsF(font(size)).horizontalAdvance(text)


class Box:
    """A rounded shape. x is its middle, y its top, r its corner."""

    def __init__(self, x, y, w, h, r):
        self.x, self.y, self.w, self.h, self.r = x, y, w, h, max(0, min(r, w / 2, h / 2))
        self.left, self.right, self.middle = x - w / 2, x + w / 2, y + h / 2

    def rect(self):
        return QRectF(self.left, self.y, self.w, self.h)

    def far(self, x, y):
        """How far points are from the shape. Below 0 is inside. y is counted from its middle."""
        a, b = np.abs(x - self.x) - self.w / 2 + self.r, y - self.h / 2 + self.r
        return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - self.r


def attached(body):
    """The shape of a body that grows out of the edge of the screen."""
    low = max(2, body.y + body.h)
    corner = max(0, min(body.r, low / 2))
    ear = min(7, low - corner)
    path = QPainterPath(QPointF(body.left - ear, 0))
    path.quadTo(body.left, 0, body.left, ear)
    path.lineTo(body.left, low - corner)
    path.arcTo(body.left, low - 2 * corner, 2 * corner, 2 * corner, 180, 90)
    path.lineTo(body.right - corner, low)
    path.arcTo(body.right - 2 * corner, low - 2 * corner, 2 * corner, 2 * corner, 270, 90)
    path.lineTo(body.right, ear)
    path.quadTo(body.right, 0, body.right + ear, 0)
    return path


def pill(box, bubble=None):
    """The shape of a floating body. The bubble sticks to it like a liquid when it is close."""
    path = QPainterPath()
    if not bubble:
        path.addRoundedRect(box.rect(), box.r, box.r)
        return path
    pull = clamp(bubble.w * .6, .1, 13)
    x = np.arange(min(box.left, bubble.left) - 1, max(box.right, bubble.right) + 3, .5)

    def inside(y):
        a, b = box.far(x, y), bubble.far(x, y)
        near = np.maximum(0, pull - np.abs(a - b))
        return np.minimum(a, b) - near * near / (4 * pull) < 0

    low, high = np.zeros(len(x)), np.full(len(x), max(box.h, bubble.h) / 2 + 4)
    for _ in range(9):  # find the outline of every column
        y = (low + high) / 2
        hit = inside(y)
        low, high = np.where(hit, y, low), np.where(hit, high, y)
    solid = np.flatnonzero(inside(np.zeros(len(x))))
    for part in np.split(solid, np.flatnonzero(np.diff(solid) > 1) + 1):
        if len(part) > 1:
            xs, ys = x[part].tolist(), low[part].tolist()
            path.addPolygon(QPolygonF([QPointF(a, box.middle - b) for a, b in zip(xs, ys)]
                                      + [QPointF(a, box.middle + b) for a, b in zip(xs[::-1], ys[::-1])]))
            path.closeSubpath()
    return path


class Island:
    """One body with her face: the real one, or the small preview in the settings."""

    def __init__(self, face):
        self.face = face
        self.now = Springs()
        self.level = 0
        self.kind, self.text, self.goal = "", "", 3  # what is in the bubble, and how wide it wants to be
        self.note = ""
        self.out_until, self.last_near, self.slept_at = 0, -99, None
        self.shadow = None, None
        self.rings = []  # where and when you poked her
        self.steps = steps.Steps()  # what she is doing while she finds something out
        self.inside, self.inside_w = False, 0  # are the steps in her body, and how wide it is then
        self.ticking = ticking.Look()  # a timer that runs or rings, or a reminder
        self.timing = False  # is that in her body now?
        self.playing = playing.Look()  # what plays: bars, or the name of a new song
        self.alerting = alerting.Look()  # the battery, the charger, headphones or the volume
        self.clauding = clauding.Look()  # Claude Code: working, waiting, done
        self.calendaring = calendaring.Look()  # his next Google event, from 15 minutes before
        self.systeming = systeming.Look()  # the CPU or memory stays high
        self.row = Row([self.systeming, self.clauding, self.calendaring, self.playing, self.alerting])  # what shows after a running timer, see beside.py
        self.beside = False  # is the row in her body now?
        self.music = False  # and the music in it?

    def update(self, dt, place, width, open_size=None, near=False, trying="", note="", words="", held=None, loading=None, step=None,
               alarm=None, song=None, alert=None, claude=None, soon=None, system=None):
        """Move everything a little.

        place: where her middle should be, from the left. width: of the screen. open_size: how big she is when open,
        or None. trying: what the preview shows. note: a message. words: what she is saying.
        held: where your mouse is while you carry her, or None. loading: how far she is with waking up (0-1), or None.
        step: what she is doing while she finds something out, as (kind, detail), see steps.py. Or None.
        alarm: a timer that runs or rings, or a reminder, see ticking.py. Or None. She shows it while she rests, and it rings also while she wakes up.
        song: what plays, see playing.py. Or None. She shows it while she rests, after a timer that runs.
        alert: the battery, the charger, headphones or the volume, see alerting.py. Or None.
        claude: what Claude Code sessions do, see clauding.py. Or None.
        soon: his next Google event as (title, "8 min"), see calendaring.py. Or None.
        system: the system monitor's warning, "CPU 94% · Chrome", see systeming.py. Or None."""
        n, face = self.now, self.face
        k, body, floats, bubble = values["size"] / 100, values["body"], values["floating"], values["bubble"]
        doing = trying if trying in ("listening", "grown") else face.state
        active = doing != "rest"
        t = face.time
        self.level = .5 + .5 * math.sin(t * 9) * math.sin(t * 5.3) if trying == "listening" else face.level
        if note:
            self.note = note
            mode = "active" if bubble else "note"
        else:
            mode = "active" if active else "nap" if face.napping else "rest"
        self.steps.update(step, t, dt)
        self.ticking.update(alarm, t, dt)
        self.inside = bool(step) and not open_size and not note
        self.steps.now.go("in", 1 if self.inside else 0, dt, 16)  # fades out when the card opens, so it isn't drawn twice
        self.timing = (bool(alarm) and not self.inside and not open_size and not note
                       and (not active or alarm[0] == "ring" and doing not in ("listening", "speaking", "thinking")))
        self.ticking.now.go("in", 1 if self.timing else 0, dt, 16)
        self.playing.update(song, t, dt)
        self.alerting.update(alert, t, dt)
        self.clauding.update(claude, t, dt)
        self.calendaring.update(soon, t, dt)
        self.systeming.update(system, t, dt)
        counting = self.timing and alarm[0] == "count"
        self.row.update(MOST - (1 if counting else 0))
        shy = values["hides"] and (trying == "hide" or t > self.out_until and trying != "rest") and not self.row.brings_out()
        self.beside = (self.row.shown() and not self.inside and not open_size and not note and not active and not shy
                       and not (self.timing and not counting))  # a timer that rings or a reminder has her body alone
        self.music = self.beside and self.playing in self.row.chosen
        if self.inside or self.timing or self.beside:
            mode = "note"

        # How big she is
        if open_size:
            w, h, r, eye, eye_y = open_size
            y = 8 if floats else 0
        else:
            sizes = FLOATING if floats else ATTACHED
            size = sizes[mode]
            if mode == "active":
                size = [rest + (big - rest) * values["grow"] / 100 for rest, big in zip(sizes["rest"], size)]
            w, h, r, eye = (one * k for one in size)
            eye *= values["eyes"] / 100
            if mode == "note":
                lasting = (self.ticking.width() if self.timing else 0) + (self.row.width() if self.beside else 0)
                w = 74 * k + (self.steps.width() if self.inside else lasting or length(note) + 18)
            y = (5 if mode in ("active", "note") else 6) if floats else 0
            if not body and mode != "note":
                y = max(0, 20 - h / 2)  # without a body the eyes sit in the middle of the title bar
            eye_y = h / 2
            if face.look == "yawning":  # she stretches
                w, h, y = w * 1.12, h * 1.1, max(0, y - h * .05)
            elif face.look == "nodding" and floats:  # and sinks when she falls asleep again
                y += 3

        # Shy: she hides behind the edge with half her eyes showing, until your mouse is near or something happens
        stay = values["hides"] or STAY_MOUSE  # only counts when she is shy
        if open_size or active or note or held or face.look == "peeking" or self.timing or self.beside and self.row.brings_out():
            self.out_until = t + stay
        else:
            until = max(self.out_until, face.stirred + stay, t + STAY_MOUSE if near else 0)
            self.out_until = min(until, t + max(stay, STAY_MOUSE))
        if near:
            self.last_near = t
        if face.napping and face.look == "asleep":
            self.slept_at = t if self.slept_at is None else self.slept_at
            self.out_until = min(self.out_until, max(self.slept_at + STAY_NAP, self.last_near + STAY_MOUSE))
        else:
            self.slept_at = None
        if values["hides"] and not open_size and mode in PEEK and (trying == "hide" or t > self.out_until and trying != "rest"):
            if body and not floats:
                h = PEEK[mode]
                r = min(r, h * .75)
            else:
                y = PEEK[mode] - h
            eye_y = 1.5 - y
            if mode == "rest":
                eye += 1.5

        # The bubble always floats, also next to an attached body
        joined = body and not floats
        gap = 11 if joined else 8
        kind = ""
        if bubble and not open_size:
            kind = "words" if note else doing if doing in ("listening", "thinking", "speaking") else ""
            if step and kind == "thinking":
                kind = ""  # the steps are in her body instead
            if not kind and loading is not None and doing == "waking":
                kind = "waking"
        if loading is None:
            n["loading"] = 0
        else:
            n.go("loading", loading, dt, 14)
        if kind == "words":
            self.text = note
        elif kind == "speaking":
            if words:
                self.text = words
            else:
                kind = "thinking"
        self.kind = kind
        x, bud_x, bud_w, bud_h = place, 8, 3, 3
        if kind:
            bud_w = {"listening": 48, "thinking": 38, "waking": 81}.get(kind) or length(self.text) + 28
            bud_h = clamp((y + h / 2 - 5) * 2, 22, 29)
            bud_x = w / 2 + gap + bud_w / 2
            x -= (bud_w + gap) / 2  # together they stay in the middle
        else:
            gap = bud_w = 0
        x = max(w / 2 + 8, min(x, width - w / 2 - gap - bud_w - 8))  # never over the side of the screen
        bud_w = bud_w or 3
        if held:  # she hangs on your mouse, also away from the edge
            x, y = held[0], max(y, held[1] - h / 2)
        self.goal = bud_w
        n.go("budX", bud_x, dt, 17, .8)
        n.go("budW", bud_w, dt, 17, .85)
        n.go("budH", bud_h, dt, 19, .9)
        # A small attached body is too high up for it, so there the bubble hangs a little lower than her middle
        n.go("budY", max(0, 5 + bud_h / 2 - y - h / 2) if kind and joined else 0, dt, 19)

        beside = bool(note) and not open_size and not bubble  # a message inside her body
        loud = self.level if doing == "speaking" and not open_size and not bubble else 0
        bounce = (.74 if open_size else .56) if floats else (.78 if open_size else .92)
        n.go("x", x, dt, 32 if held else 17, .7 if held else .85)
        n.go("y", y, dt, 32 if held else 16, .7 if held else bounce)
        if n["y"] < 0 <= y and not held:  # after falling up she bounces off the edge of the screen
            n["y"], n.moving["y"] = 0, abs(n.moving["y"]) * .3
        n.go("r", r, dt, 19)
        n.go("w", w + loud * (9 if floats else 5), dt, 19, bounce)
        n.go("h", h - loud * (2.5 if floats else 0), dt, 19, bounce)
        n.go("eye", eye, dt, 19 if eye else 40, bounce if eye else 1)
        n.go("eyeX", 38 * k - w / 2 if beside or self.inside or self.timing or self.beside else 0, dt, 19)
        if kick := self.ticking.kicks():  # she jumps with the ringing
            self.jump(kick)
        if (glance := self.ticking.glance()) and face.state == "rest":
            face.glance, face.glance_at = list(glance), face.time + .4
        self.inside_w = w
        n.go("eyeY", eye_y, dt, 19)
        n.go("panel", 1 if open_size else 0, dt, 14 if open_size else 34)
        n.go("note", 1 if beside else 0, dt, 12 if beside else 34)
        n.go("solid", 1 if body or open_size or beside else 0, dt, 16)
        ringing = self.ticking.pulse() if self.timing else 0
        n.go("beam", max(1 if values["light"] and doing in ("listening", "speaking") else 0, .3 + .7 * ringing if self.ticking.kind == "ring" else 0),
             dt, 26 if self.ticking.kind == "ring" else 9)

    def poke(self, x, y):
        """She wobbles like jelly, and a ring spreads from where you poked her."""
        n = self.now
        soft = min(.14, 12 / n["h"])  # the small one wobbles more than the big one
        n.moving["w"] += n["w"] * soft * 30
        n.moving["h"] -= n["h"] * soft * 30
        self.rings.append((x - n["x"], y - n["y"], self.face.time))

    def jump(self, strength):
        """Like a poke, without the ring: she squashes and stretches. strength: 0-1."""
        n = self.now
        soft = min(.14, 12 / max(1, n["h"])) * strength
        n.moving["w"] += n["w"] * soft * 22
        n.moving["h"] -= n["h"] * soft * 30
        if values["floating"]:
            n.moving["y"] -= 60 * strength

    def boxes(self):
        """Her body and the bubble next to it (or None), as they are right now."""
        n = self.now
        body = Box(n["x"], n["y"], max(2, n["w"]), max(2, n["h"]), n["r"])
        if n["budW"] < 4:
            return body, None
        h = max(1, n["budH"])
        return body, Box(body.x + n["budX"], body.middle - h / 2 + n["budY"], n["budW"], h, 99)

    def area(self):
        """The part of the screen she uses, with her shadow and light."""
        n, (body, bubble) = self.now, self.boxes()
        area = body.rect().adjusted(-14, -14, 14, 16)
        area = area.united(QRectF(body.x + n["eyeX"] - n["eye"] * 3, body.y + n["eyeY"] - n["eye"] * 2, n["eye"] * 6, n["eye"] * 4))
        if bubble:
            area = area.united(bubble.rect().adjusted(-14, -14, 14, 16))
        if n["beam"] > .01:
            reach = self.reach() + 2
            area = area.united(QRectF(area.left() - reach, 0, area.width() + 2 * reach, 11))
        return area

    def looks_like(self):
        """Numbers that change when she has to be drawn again."""
        face, moving = self.face, self.rings or self.kind in ("listening", "thinking", "waking") or self.steps.moving() or self.ticking.moving()
        loud = face.state in ("speaking", "listening") or self.now["beam"] > .01
        return (*(round(one, 2) for one in self.now.values()), *(round(one, 2) for one in face.now.values()),
                round(face.blink, 2), round(face.bob, 3), round(self.level, 2) if loud else 0,
                face.time if moving else 0, self.text if self.kind else "", self.note, self.ticking.text(), self.row.text() if self.beside else "")

    def draw(self, p, px, ink=False):
        """Draw her. px: how many real pixels one unit is. ink: she has no body and is on something light."""
        n, (body, bubble) = self.now, self.boxes()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        self.draw_light(p, body, bubble)
        self.rings = [ring for ring in self.rings if self.face.time - ring[2] < RING]
        solid = clamp(n["solid"], 0, 1)
        loose = values["floating"] or body.y > 1.5  # when Floating goes off she joins the edge once she touches it
        if loose and solid > .99:
            self.draw_floating(p, body, bubble, px)  # only here the bubble sticks to her
        else:
            if bubble:
                p.setOpacity(clamp((bubble.w - 8) / 20, 0, 1))
                self.draw_floating(p, bubble, None, px)
            p.setOpacity(solid)
            if solid > .01 and loose:
                self.draw_floating(p, body, None, px)
            elif solid > .01:
                p.fillPath(attached(body), Qt.black)
            p.setOpacity(1)
        if bubble and self.kind:
            self.draw_inside(p, bubble)
        if self.inside or self.steps.now["in"] > .01:  # also while her body gets small again
            ready = clamp(1 - abs(n["w"] - self.inside_w) / 24, 0, 1) if self.inside else clamp(self.steps.now["in"] * 2 - 1, 0, 1)
            self.steps.draw(p, body, body.x + n["eyeX"] + 38 * values["size"] / 100 - 6, ready)
        if self.timing or self.ticking.now["in"] > .01:
            ready = clamp(1 - abs(n["w"] - self.inside_w) / 24, 0, 1) if self.timing else clamp(self.ticking.now["in"] * 2 - 1, 0, 1)
            self.ticking.draw(p, body, body.x + n["eyeX"] + 38 * values["size"] / 100 - 6, ready)
        if self.beside:  # only while it has its room: before, the song name was drawn over the open island (11 December)
            ready = clamp(1 - abs(n["w"] - self.inside_w) / 24, 0, 1)
            after = self.ticking.width() if self.timing else 0
            self.row.draw(p, body, body.x + n["eyeX"] + 38 * values["size"] / 100 - 6 + after, ready)
        if n["eye"] > 1.5 and values["face"]:  # "Her eyes" off: a plain island
            self.face.draw(p, body.x + n["eyeX"], body.y + n["eyeY"], n["eye"], px, ink and solid < .5)
        if self.rings:
            self.draw_rings(p, body)
        if n["note"] > .4:
            p.setOpacity(clamp(n["note"] * 1.6 - .6, 0, 1))
            self.write(p, self.note, body.left + 74 * values["size"] / 100, body.y + n["eyeY"])
            p.setOpacity(1)

    def draw_floating(self, p, box, bubble, px):
        """A black shape with a soft shadow and a thin rim that is lit from above."""
        shape = [round(one, 2) for one in (box.x, box.y, box.w, box.h, box.r)]
        if bubble:
            shape += [round(one, 2) for one in (bubble.x, bubble.y, bubble.w, bubble.h)]
        if self.shadow[0] != shape:  # it is only made again when the shape changes
            path = pill(box, bubble)
            area = path.boundingRect().adjusted(-12, -12, 12, 12)
            small = min(px, .5)  # a soft shadow does not need many pixels
            image = QImage(math.ceil(area.width() * small), math.ceil(area.height() * small), QImage.Format_Alpha8)
            image.fill(0)
            q = QPainter(image)
            q.setRenderHint(QPainter.Antialiasing)
            q.scale(small, small)
            q.translate(-area.topLeft())
            q.fillPath(path, QColor(0, 0, 0, 102))
            q.end()
            place = QRectF(area.left(), area.top() + 2, image.width() / small, image.height() / small)
            self.shadow = shape, (path, place, blur(image, 3.5 * small))
        path, place, image = self.shadow[1]
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawImage(place, image)
        p.fillPath(path, Qt.black)
        rim = QLinearGradient(0, box.y, 0, box.y + box.h)
        for at, strength in ((0, 87), (.5, 23), (1, 51)):
            rim.setColorAt(at, QColor(255, 255, 255, strength))
        p.strokePath(path, QPen(rim, .8))

    def draw_inside(self, p, bubble):
        """What is in the bubble: your voice, dots, or words. Visible once the bubble has its size."""
        ready = clamp(1 - abs(self.now["budW"] - self.goal) / 12, 0, 1) * p.opacity()
        if not ready:
            return
        t = self.face.time
        p.save()
        p.setOpacity(ready)
        p.setBrush(TEXT)
        if self.kind == "listening":
            for i in range(5):
                tall = min(bubble.h - 8, 3 + self.level * 22 * (.45 + .55 * abs(math.sin(t * (7 + i * 1.7) + i * 2))))
                p.drawRoundedRect(QRectF(bubble.x - 12.25 + i * 5.5, bubble.middle - tall / 2, 2.5, tall), 1.25, 1.25)
        elif self.kind == "thinking":
            for i in range(3):
                p.setOpacity(ready * (.35 + .65 * max(0, math.sin(t * 6 - i * .9))))
                p.drawEllipse(QPointF(bubble.x - 7 + i * 7, bubble.middle), 1.9, 1.9)
        elif self.kind == "waking":  # eight cells that fill up. The one that is filling glows
            for i in range(CELLS):
                filled = self.now["loading"] * CELLS - i
                full = clamp(filled, 0, 1)
                glow = .25 * (1 + math.sin(t * 5)) if 0 <= filled < .95 else 0
                p.setOpacity(ready * min(1, .16 + .84 * full + glow))
                p.drawRoundedRect(QRectF(bubble.x - 26.5 + i * 7, bubble.middle - 4.5, 4, 9), 1.6, 1.6)
        else:
            self.write(p, self.text, bubble.left + 14, bubble.middle)
        p.restore()

    def draw_rings(self, p, body):
        shape = QPainterPath()
        shape.addRoundedRect(body.rect(), body.r, body.r)
        p.save()
        p.setClipPath(shape)
        p.setBrush(Qt.NoBrush)
        for x, y, start in self.rings:
            part = clamp((self.face.time - start) / RING, 0, 1)
            size = 3 + 34 * (1 - (1 - part) ** 2)  # fast at first
            p.setOpacity(.8 * (1 - part))
            p.setPen(QPen(TEXT, 2.4 * (1 - part) + .4))
            p.drawEllipse(QPointF(body.x + x, body.y + y), size, size)
        p.restore()

    def write(self, p, text, x, y, size=12):
        p.setFont(font(size))
        p.setPen(TEXT)
        p.drawText(QRectF(x, y - 12, 2000, 24), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextSingleLine, text)
        p.setPen(Qt.NoPen)

    def reach(self):
        """How far the light goes along the edge. The louder the voice, the further."""
        return 70 + self.level * 240

    def draw_light(self, p, body, bubble):
        """Light along the edge of the screen. It starts at her sides."""
        on = clamp(self.now["beam"], 0, 1)
        if on < .01:
            return
        reach, right = self.reach(), max(body.right, bubble.right) if bubble else body.right
        start, end = body.left - reach, right + reach
        light = QLinearGradient(start, 0, end, 0)
        for at, strength in ((0, 0), (reach / (end - start), 255), (1 - reach / (end - start), 255), (1, 0)):
            light.setColorAt(at, QColor(70, 172, 255, strength))
        p.setOpacity(on)
        p.fillRect(QRectF(start, 0, end - start, 2), light)
        for i in range(8):
            p.setOpacity(on * (.3 + self.level * .3) * (1 - i / 8) ** 2)
            p.fillRect(QRectF(start, 2 + i, end - start, 1), light)
        p.setOpacity(1)
