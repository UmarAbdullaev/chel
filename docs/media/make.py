"""Make the animated pictures for the README from her real island and eyes, so they always look like she does.

Start it with her own Python: .venv\\Scripts\\python.exe docs\\media\\make.py [scene ...]
It needs Pillow, which she doesn't need herself: give its folder with --pillow, or install it.
Every scene is a list of moments: from that second on, this is what she does. Her normal settings are used, not yours."""

import math
import os
import random
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "code"))
if "--pillow" in sys.argv:
    sys.path.append(sys.argv[sys.argv.index("--pillow") + 1])
os.environ["QT_SCALE_FACTOR"] = "2"  # windows are shot like on a 200% screen

from PIL import Image  # noqa: E402
from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(["make"])
from face import Face  # noqa: E402
from island import Island, font  # noqa: E402

FPS = 25
PX = 2  # real pixels per unit, like a 200% screen
W, H = 520, 78  # the part of the screen that is shown
LABEL = 26  # room under her for a word, in scenes that have one
random.seed(7)


def voice(t, fast=1.0):
    """Something that sounds like talking: how loud, 0-1."""
    syllable = .5 + .5 * math.sin(t * 17 * fast) * math.sin(t * 6.1 * fast + 1)
    breath = .6 + .4 * math.sin(t * 1.9)
    return max(0, syllable * breath * (.75 + .25 * random.random()))


def backdrop(p, w, h):
    """A plain dark desktop. A gradient would make stripes in a GIF."""
    p.fillRect(QRectF(0, 0, w, h), QColor("#111824"))


class Scene:
    """Plays a list of moments and collects the frames."""

    def __init__(self, length, label=False):
        self.length, self.label = length, label
        self.face, self.frames = Face(), []
        self.island = Island(self.face)
        self.face.blink_at = 1.2

    def play(self, moments):
        """moments: (second, function that gets this scene and changes what she does)."""
        moments, t, dt = sorted(moments, key=lambda m: m[0]), 0.0, 1 / FPS
        self.loud, self.loading, self.step, self.alarm, self.words, self.note, self.text = 0, None, None, None, "", "", ""
        self.timer = None  # (left at the start, all, when it started)
        self.ringing = None  # (words, when it started)
        # She is drawn a little before the first frame, so she is already in her place
        for frame in range(round((self.length + 1) * FPS)):
            t = frame * dt - 1
            while moments and moments[0][0] <= max(t, 0):
                moments.pop(0)[1](self)
            loud = self.loud(t) if callable(self.loud) else self.loud
            if self.timer:
                left, total, start = self.timer
                self.alarm = ("count", max(0, left - (t - start)), total)
            elif self.ringing:
                words, start = self.ringing
                self.alarm = ("ring", words, max(0, t - start))
            self.face.update(dt, None, loud)
            self.island.update(dt, W / 2, W, note=self.note, words=self.words, loading=self.loading, step=self.step,
                               alarm=self.alarm)
            if t >= 0:
                self.frames.append(self.draw())
        return self

    def draw(self):
        h = H + (LABEL if self.label else 0)
        image = QImage(W * PX, h * PX, QImage.Format_RGB32)
        p = QPainter(image)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        p.scale(PX, PX)
        backdrop(p, W, h)
        self.island.draw(p, PX)
        if self.label and self.text:
            p.setFont(font(15))
            p.setPen(QColor("#9fb3c8"))
            p.drawText(QRectF(0, h - LABEL - 10, W, LABEL), Qt.AlignHCenter | Qt.AlignVCenter, self.text)
        p.end()
        return image

    def save(self, name):
        """Save as a GIF that plays forever. One palette for all frames keeps her colours steady."""
        pictures = []
        for image in self.frames:
            data = image.convertToFormat(QImage.Format_RGB888)
            pictures.append(Image.frombuffer("RGB", (data.width(), data.height()), bytes(data.constBits())[:data.bytesPerLine() * data.height()],
                                             "raw", "RGB", data.bytesPerLine(), 1))
        sample = Image.new("RGB", (pictures[0].width, pictures[0].height * 4))
        for i, picture in enumerate(pictures[:: max(1, len(pictures) // 4)][:4]):
            sample.paste(picture, (0, i * pictures[0].height))
        palette = sample.quantize(255, method=Image.Quantize.MEDIANCUT)
        made = [picture.quantize(palette=palette, dither=Image.Dither.NONE) for picture in pictures]
        out = HERE / f"{name}.gif"
        made[0].save(out, save_all=True, append_images=made[1:], duration=round(1000 / FPS), loop=0, optimize=True, disposal=1)
        print(f"{out.name}: {len(made)} frames, {out.stat().st_size / 1e6:.1f} MB")


# ---------- What she does ----------

def asleep(s):
    s.face.state, s.face.napping, s.loud, s.loading = "rest", True, 0, None
    s.face.show("asleep")


def waking(s):
    s.face.napping, s.face.state, s.face.awake, s.loading = False, "waking", 0, 0
    s.face.show("drowsy")


def awake_by(amount):
    def change(s):
        s.face.awake = s.loading = amount
    return change


def look(name, state="rest"):
    def change(s):
        s.face.state, s.face.napping = state, False
        s.face.show(name)
    return change


def resting(s):
    s.face.state, s.loading, s.loud, s.words = "rest", None, 0, ""
    s.face.show("neutral")


def listening(s):
    s.face.state, s.loading = "listening", None
    s.face.show("listening")
    s.loud = lambda t: voice(t) * .9


def thinking(s):
    s.face.state, s.loud = "thinking", 0
    s.face.show("thinking")


def speaking(words, mood="happy"):
    def change(s):
        s.face.state, s.words, s.step = "speaking", words, None
        s.face.show(mood)
        s.loud = lambda t: voice(t, 1.15) * .8
    return change


def quiet(s):
    s.loud = 0


def step(kind, detail=""):
    def change(s):
        s.step = (kind, detail)
    return change


def timer(left, total, start):
    def change(s):
        s.timer = (left, total, start)
    return change


def ring(words, start):
    def change(s):
        s.timer, s.ringing = None, (words, start)
    return change


def stop_alarm(s):
    s.timer, s.ringing, s.alarm = None, None, None


def label(text):
    def change(s):
        s.text = text
    return change


def poke(x_part, y_part, eye):
    def change(s):
        body, _ = s.island.boxes()
        s.island.poke(body.x + body.w * x_part, body.y + body.h * y_part)
        s.face.show(eye)
    return change


# ---------- The scenes ----------

def hero():
    """Asleep, waking up, listening, thinking, answering, and a timer that runs."""
    return Scene(15).play([
        (0, asleep), (1.6, waking), (2.2, awake_by(.25)), (2.8, awake_by(.55)), (3.4, awake_by(.8)), (3.9, awake_by(1)),
        (4.3, resting), (5.4, listening), (7.6, thinking), (8.7, speaking("Sure! A timer for 10 minutes.")),
        (10.4, quiet), (10.9, resting), (11.0, timer(600, 600, 11.0)), (11.1, look("happy")), (12.6, look("neutral")),
    ])


def moods():
    looks = [("neutral", "Calm"), ("happy", "Happy"), ("playful", "Playful"), ("sarcastic", "Sarcastic"), ("surprised", "Surprised"),
             ("puzzled", "Puzzled"), ("sad", "Sad"), ("angry", "Angry"), ("sleepy", "Sleepy"), ("asleep", "Asleep")]
    moments = []
    for i, (name, words) in enumerate(looks):
        moments += [(i * 1.5, look(name)), (i * 1.5, label(words))]
    return Scene(len(looks) * 1.5, label=True).play(moments)


def lookup():
    """She looks something up online: her steps are in her body, then she answers."""
    return Scene(11).play([
        (0, resting), (.6, listening), (2.4, thinking), (3.0, step("search", "who voices Dug in Up")),
        (4.6, step("read", "imdb.com, wikipedia.org")), (6.2, step("check")), (7.2, step("find")),
        (8.0, speaking("Bob Peterson voices Dug!")), (10.0, quiet), (10.4, resting),
    ])


def alarm():
    """The last seconds of a timer, then it rings."""
    return Scene(9).play([
        (0, resting), (0, timer(6.2, 300, 0)), (6.3, ring("Tea is ready", 6.3)), (6.3, look("surprised")),
        (8.6, stop_alarm), (8.6, look("happy")),
    ])


def pokes():
    """You poke her: one eye, the other, and then it gets too much."""
    return Scene(7).play([
        (0, resting), (.8, poke(.3, .5, "poked left")), (2.2, look("neutral")), (2.8, poke(.7, .5, "poked right")),
        (4.1, look("neutral")), (4.6, poke(.35, .5, "poked left")), (4.85, poke(.65, .5, "poked both")),
        (5.1, poke(.5, .5, "poked both")), (6.2, look("sarcastic")),
    ])


def components():
    """A picture of her components window, with the parts that are on this PC."""
    import workshop
    window = workshop.Workshop()
    window.resize(620, 576)
    window.refresh()
    app.processEvents()
    out = HERE / "components.png"
    window.grab().save(str(out))
    print(f"{out.name}: {out.stat().st_size / 1e6:.1f} MB")


SCENES = {"hero": hero, "moods": moods, "lookup": lookup, "alarm": alarm, "pokes": pokes}
PICTURES = {"components": components}

if __name__ == "__main__":
    wanted = [one for one in sys.argv[1:] if one in SCENES or one in PICTURES] or [*SCENES, *PICTURES]
    for name in wanted:
        if name in PICTURES:
            PICTURES[name]()
        else:
            SCENES[name]().save(name)
