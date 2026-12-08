"""Her eyes: what each mood looks like, how they move, and how they are drawn."""

import ctypes
import math
import random

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF, QRadialGradient

# An eye is one soft oval, cut by a lid from above and one from below. 1 = the height of a normal eye.
# w, h: size. tilt: degrees, the inner end goes down. top, bot: how far each lid is closed (0-1).
# slope: the inner end of the top lid is lower (angry) or higher (sad). topArch, botArch: how much a lid is bent up.
EYE = {"w": 1.34, "h": 1, "tilt": 3, "top": 0, "slope": 0, "topArch": 0, "bot": 0, "botArch": 0}
# gap: between the middles of the eyes. x, y: where she looks. roll: head tilt in degrees. light: brightness.
FACE = {"gap": 2.2, "x": 0, "y": 0, "roll": 0, "light": 1}
LOOKS = {
    "neutral": {},  # changed by her mood, see resting()
    "happy": {"both": {"h": 1, "w": 1.52, "bot": .4, "botArch": .36, "tilt": -3}, "gap": 2.3, "y": .06, "light": 1.1},
    "playful": {"left": {"h": 1.06, "bot": .16, "botArch": .14},
                "right": {"h": .98, "w": 1.46, "bot": .4, "botArch": .36, "tilt": -2}, "roll": -7, "light": 1.08},
    "sarcastic": {"left": {"top": .46, "slope": .02}, "right": {"top": .3, "slope": -.1, "h": 1.04}, "x": .3, "roll": 3},
    "sad": {"both": {"h": .96, "w": 1.18, "top": .24, "slope": -.34, "tilt": -7}, "gap": 2.08, "y": .16, "light": .72},
    "angry": {"both": {"h": .96, "w": 1.52, "top": .46, "slope": .2, "tilt": 5}, "gap": 2.2, "y": -.04, "light": 1.12},
    "surprised": {"both": {"h": 1.32, "w": 1.36, "tilt": 0}, "gap": 2.4, "y": -.05, "light": 1.2},
    "listening": {"both": {"h": 1.14, "w": 1.3, "tilt": 1}, "gap": 2.24, "roll": 4, "light": 1.12},
    "thinking": {"both": {"h": .86, "top": .1, "tilt": 2}, "x": .42, "y": -.24, "light": .95},
    "sleepy": {"both": {"top": .56, "topArch": -.06, "h": .98}, "y": .1, "light": .6},
    "asleep": {"both": {"h": .1, "w": 1.22, "tilt": -2}, "y": .18, "light": .34},
    "puzzled": {"left": {"h": 1.16, "w": 1.2}, "right": {"h": .8, "top": .16, "slope": -.06}, "roll": -6},
    "peeking": {"left": {"h": .1, "w": 1.22, "tilt": -2}, "right": {"top": .5, "h": .9}, "y": .1, "light": .6, "roll": -3},
    # You poked her: in one eye, and in both when it gets too much
    "poked left": {"left": {"h": .3, "w": 1.1, "tilt": 16}, "right": {"h": 1.28, "w": 1.3, "tilt": -2}, "x": .5, "roll": 7, "light": 1.1},
    "poked right": {"right": {"h": .3, "w": 1.1, "tilt": 16}, "left": {"h": 1.28, "w": 1.3, "tilt": -2}, "x": -.5, "roll": -7, "light": 1.1},
    "poked both": {"both": {"h": .26, "w": 1.12, "tilt": 18}, "gap": 2.0, "y": .05, "light": 1.1},
    # Only while she wakes up. "drowsy" is made from how far she is, see drowsy()
    "nodding": {"both": {"h": .1, "w": 1.22, "tilt": -8}, "y": .5, "light": .4, "roll": 5},
    "startled": {"both": {"h": 1.12, "w": 1.3, "tilt": 0}, "y": -.14, "light": .95},
    "yawning": {"both": {"h": .5, "w": 1.5, "top": .34, "topArch": .3, "bot": .06, "tilt": -9}, "gap": 2.36, "y": -.2, "light": .7},
    "squinting": {"left": {"top": .36, "bot": .3, "slope": .1}, "right": {"top": .42, "bot": .34, "slope": .1, "h": .94},
                  "gap": 2.1, "roll": -3, "light": .85},
}
SPEED = {"x": 26, "y": 26, "top": 24, "bot": 22, "light": 12, "roll": 13}  # how quickly each number changes
NORMAL_SPEED = 18
CURVE = 2  # how long her eyes stay neutral when her mood changes: 1 = they change evenly, higher = only a strong mood shows
JOLT = .35  # seconds until most of the effect is gone when her mood changes

animations = ctypes.c_int(1)
ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(animations), 0)
CALM = not animations.value  # animations are switched off in Windows: nothing bounces


def clamp(x, low, high):
    return max(low, min(high, x))


def drowsy(awake):
    """Heavy eyes that open and get brighter the more awake she is (0-1)."""
    return {"left": {"top": .64 - .5 * awake, "topArch": -.06, "h": .98},
            "right": {"top": .7 - .56 * awake, "topArch": -.06, "h": .98}, "y": .16 - .14 * awake, "light": .5 + .45 * awake}


def resting(mood):
    """Her eyes when she does nothing special. Around 0 they are almost neutral, and at 100 or -100 fully happy or sad."""
    part = (abs(mood) / 100) ** CURVE
    goal = LOOKS["happy" if mood > 0 else "sad"]
    both = {key: EYE[key] + (value - EYE[key]) * part for key, value in goal["both"].items()}
    return {"both": both, **{key: FACE[key] + (goal[key] - FACE[key]) * part for key in FACE if key in goal}}


class Springs(dict):
    """Numbers that glide to where they should be, and can change their mind halfway."""

    def __init__(self, **start):
        super().__init__(start)
        self.moving = {}

    def go(self, key, goal, dt, speed, bounce=1):
        """Move a number. speed: how quickly. bounce: 1 = none, lower = goes too far first."""
        if CALM:
            bounce = 1
        at, v = self.setdefault(key, goal), self.moving.get(key, 0)
        steps = max(1, math.ceil(dt / .004))
        t = dt / steps
        for _ in range(steps):
            v += ((goal - at) * speed * speed - 2 * bounce * speed * v) * t
            at += v * t
        self[key], self.moving[key] = at, v


class Face:
    """What she is doing and how her eyes show it."""

    def __init__(self):
        self.now = Springs()
        self.state = "rest"  # rest, listening, thinking, speaking or waking
        self.look = "asleep"
        self.napping = True
        self.mood = 0  # from -100 to 100. It shows in her "neutral" look
        self.jolt = 0  # her mood just changed: above 0 she lights up, below 0 she flinches. It fades by itself
        self.awake = 0  # how far she is with waking up (0-1)
        self.pace = 1  # below 1 her eyes move slower, like when she is sleepy
        self.time = 0
        self.stirred = -99  # when her look last changed
        self.level = 0  # how loud you or she is, 0-1
        self.blink, self.blink_at, self.blink_start = 0, 2, None
        self.glance, self.glance_at = [0, 0], 3
        self.bob = 0

    def show(self, look):
        """Change her look. She blinks while it changes."""
        if self.look != look:
            self.look, self.stirred = look, self.time
            if look not in ("asleep", "sleepy"):
                self.do_blink()

    def do_blink(self):
        if self.blink_start is None and not self.napping:
            self.blink_start = self.time

    def update(self, dt, mouse, loudness):
        """mouse: where it is, seen from her, or None if it did not move lately."""
        self.time += dt
        if self.time > self.blink_at and self.state != "waking":
            self.do_blink()
            self.blink_at = self.time + (.28 if random.random() < .18 else random.uniform(2.4, 6))
        if self.blink_start is not None:  # closes fast, opens slower
            t = self.time - self.blink_start
            at = t / .07 if t < .07 else 1 if t < .1 else 1 - (t - .1) / .13
            if t > .23:
                at, self.blink_start = 0, None
            self.blink = at * at * (3 - 2 * at)

        if self.state == "rest" and not self.napping and self.look != "asleep":
            if mouse:  # in a good mood she follows it eagerly, when she is annoyed she looks away from it
                follow = clamp(1 + self.mood * (.01 if self.mood > 0 else .05), -.6, 1.25)
                self.glance = [clamp(mouse[0] / 420, -1, 1) * .6 * follow, clamp(mouse[1] / 420, -.3, 1) * .3 * max(0, follow)]
            elif self.time > self.glance_at:
                away = random.random() < .45
                self.glance = [random.uniform(-.45, .45), random.uniform(-.1, .15)] if away else [0, 0]
                self.glance_at = self.time + random.uniform(1.2, 4.7) * (1 - .4 * clamp(self.mood / 40, 0, 1))  # more when happy
                if abs(self.glance[0]) > .3 and random.random() < .5:
                    self.do_blink()
        elif self.state not in ("thinking", "waking"):
            self.glance = [0, 0]

        self.level += (loudness - self.level) * min(1, dt * 22)
        want = {"drowsy": drowsy(self.awake), "neutral": resting(self.mood)}.get(self.look) or LOOKS[self.look]
        self.jolt = 0 if abs(self.jolt) < .01 else self.jolt * math.exp(-dt / JOLT)
        up, down = max(0, self.jolt), max(0, -self.jolt)
        calm = .55 if self.look in ("surprised", "startled") else 1
        for side in ("left", "right"):
            for key, goal in {**EYE, **want.get("both", {}), **want.get(side, {})}.items():
                if key == "h":
                    goal *= 1 + .14 * up - .45 * down
                self.now.go(side + key, goal, dt, SPEED.get(key, NORMAL_SPEED) * self.pace, calm)
        for key, normal in FACE.items():
            goal = want.get(key, normal)
            if key in ("x", "y"):
                goal += self.glance[key == "y"]
            if key == "y":
                goal += .12 * down - .22 * up
            if key == "light":
                goal += .45 * up - .5 * down
            if key == "light" and self.look == "asleep":
                goal += math.sin(self.time * 1.3) * .08  # breathing
            self.now.go(key, goal, dt, SPEED.get(key, NORMAL_SPEED) * self.pace, calm if key == "gap" else 1)
        bob = math.sin(self.time * 2.4) * .035 if self.state != "rest" else 0
        self.bob += (bob - self.bob) * min(1, dt * 6)

    def outline(self, side, size):
        """The shape of one eye."""
        n, inner = self.now, 1 if side == "left" else -1
        talk = self.level * {"speaking": .16, "listening": .1}.get(self.state, 0)
        w = n[side + "w"] * size * (1 + self.blink * .1 - talk * .25)
        h = max(.07 * size, n[side + "h"] * size * (1 - self.blink * .93) * (1 + talk))
        arch = 1 - U * U
        top = np.maximum(-OVAL * h / 2, -h / 2 + h * (n[side + "top"] + n[side + "slope"] * U * inner * .5 - n[side + "topArch"] * arch))
        low = np.minimum(OVAL * h / 2, h / 2 - h * (n[side + "bot"] + n[side + "botArch"] * arch))
        seen = top < low
        x, top, low = (U * w / 2)[seen].tolist(), top[seen].tolist(), low[seen].tolist()
        return QPolygonF([QPointF(*p) for p in zip(x, top)] + [QPointF(*p) for p in zip(x[::-1], low[::-1])])

    def draw(self, painter, cx, cy, size, px, ink=False):
        """Draw both eyes. px: how many real pixels one unit is. ink: for a light background, darker and without glow."""
        n, w, h = self.now, size * 6, size * 4
        image = QImage(math.ceil(w * px), math.ceil(h * px), QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        p = QPainter(image)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(px, px)
        for side, sign in (("left", -1), ("right", 1)):
            p.save()
            p.translate(w / 2, h / 2)
            p.rotate(n["roll"])
            p.translate((sign * n["gap"] / 2 + n["x"] * .62) * size, (n["y"] * .8 + self.bob) * size)
            p.scale(1 - .16 * max(0, n["x"] * sign), 1)  # narrower near the side, as on a round head
            p.rotate(-sign * n[side + "tilt"])
            color = QRadialGradient(0, 0, size * .85)
            for at, name in zip((0, .6, 1), ("#0b62d6", "#0757c4", "#044aad") if ink else ("#2f9ffb", "#1b86f0", "#0d6bdc")):
                color.setColorAt(at, QColor(name))
            p.setBrush(color)
            p.setPen(QPen(color, size * .09, Qt.SolidLine, Qt.FlatCap, Qt.RoundJoin))  # rounds the corners the lids make
            p.drawPolygon(self.outline(side, size))
            p.restore()
        lines = clamp((size * px - 16) / 22, 0, 1)
        if lines and not ink:  # thin dark lines, like on a screen. Too small to see when she is slim
            gap, y = max(3 / px, size / 9.5), 0
            p.setCompositionMode(QPainter.CompositionMode_DestinationOut)
            while y < h:
                p.fillRect(QRectF(0, y, w, gap * .34), QColor(0, 0, 0, round(107 * lines)))
                y += gap
        p.end()

        light = n["light"] + (self.level * .18 if self.state == "speaking" else 0)
        place = QRectF(cx - w / 2, cy - h / 2, image.width() / px, image.height() / px)
        painter.save()
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        base = painter.opacity()
        if ink:
            painter.setOpacity(base * clamp(.35 + light * .65, 0, 1))
            painter.drawImage(place, image)
        else:
            painter.setCompositionMode(QPainter.CompositionMode_Plus)
            for soft, strength in ((.36, .42), (.13, .3)):
                painter.setOpacity(base * clamp(strength * light, 0, 1))
                painter.drawImage(place, blur(image, size * soft * px))
            painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
            painter.setOpacity(base * clamp(light, 0, 1))
            middle = image.rect().adjusted(0, image.height() // 5, 0, -(image.height() // 5))  # without the empty parts
            place.adjust(0, middle.y() / px, 0, (middle.bottom() + 1 - image.height()) / px)
            painter.drawImage(place, blur(image.copy(middle), size * .026 * px))
        painter.restore()


U = np.cos(np.linspace(math.pi, 0, 49))
OVAL = np.maximum(0, 1 - np.abs(U) ** 2.06) ** (1 / 2.06)


def blur(image, sigma):
    """Make a picture soft. A very soft one is made from a smaller copy, which is much faster."""
    if sigma < .2:
        return image
    if sigma > 2.5:
        smaller = 2 / sigma
        image = image.scaled(max(1, round(image.width() * smaller)), max(1, round(image.height() * smaller)),
                             Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        sigma = 2
    reach = math.ceil(sigma * 3)
    weights = np.exp(-np.arange(-reach, reach + 1) ** 2 / (2 * sigma * sigma)).astype(np.float32)
    weights /= weights.sum()
    height, width, parts = image.height(), image.width(), image.depth() // 8
    a = np.frombuffer(image.constBits(), np.uint8).reshape(height, -1, parts)[:, :width].astype(np.float32)
    for size in (height, width):  # first up and down, then (turned around) left and right
        wide = np.zeros((size + 2 * reach, *a.shape[1:]), np.float32)
        wide[reach:reach + size] = a
        a = weights[reach] * wide[reach:reach + size]
        for i in range(reach):  # both sides have the same weight
            other = 2 * reach - i
            a += weights[i] * (wide[i:i + size] + wide[other:other + size])
        a = a.swapaxes(0, 1)
    a = np.ascontiguousarray((a + .5).astype(np.uint8))
    return QImage(a.data, width, height, width * parts, image.format()).copy()
