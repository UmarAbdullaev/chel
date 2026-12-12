"""How she acts on what happens: what chel.py tells her, your clicks on her, falling asleep and waking up.

Window (window.py) is made of this and of the window itself. It uses these of the window: face, live, plan, note, step,
off, dozing, loading, just_loaded, did, pokes, felt, mood_sound, sound_at, timer, talk, bottom, pressed, stop_ringing,
show_tab, open_settings and settings_window."""

import chime
import feelings
import steps
from face import clamp
from talk import HINT

POKES, POKE_TIME = 4, 4  # this many clicks on her in this many seconds annoy her
NOTICE = 10  # you see an effect when her mood changes by more than this, see feelings.py

# How she wakes up. Each step: (seconds, look, how fast her eyes move, where she looks from -1 left to 1 right)
STEPS = {
    "one eye": [(.5, "asleep", .3, 0), (1.1, "peeking", .28, 0), (.6, "asleep", .3, 0)],
    "heavy lids": [(1.2, "drowsy", .25, 0), (.9, "asleep", .2, 0), (.6, "drowsy", .3, 0)],
    "nod off": [(.5, "drowsy", .3, 0), (1.5, "nodding", .13, 0), (.45, "startled", 1.1, 0), (.8, "drowsy", .3, 0)],
    "yawn": [(.3, "drowsy", .4, 0), (1.4, "yawning", .35, 0), (.35, "asleep", .5, 0), (.8, "drowsy", .35, 0)],
    "where am I": [(.4, "drowsy", .4, 0), (.8, "drowsy", .45, -.6), (.9, "drowsy", .45, .6), (.4, "drowsy", .5, 0)],
    "too bright": [(1.1, "squinting", .5, 0), (.2, "asleep", .9, 0), (.8, "squinting", .6, .2), (.5, "drowsy", .5, 0)],
    "blink it away": [(.14, "asleep", 1.3, 0), (.2, "drowsy", 1.3, 0), (.14, "asleep", 1.3, 0), (.2, "drowsy", 1.3, 0),
                      (.14, "asleep", 1.3, 0), (1.1, "drowsy", .9, 0)],
}
MORNING = [["one eye", "heavy lids"], ["nod off", "yawn"], ["where am I", "too bright", "blink it away"]]  # early, middle, late


class Acting:
    def moment(self, name, text, more):
        face = self.face
        self.timer.start(0)
        if name == "words":
            self.talk.say(text)
            return
        if name == "step":  # what she is doing while she finds something out. The island shows it, see steps.py
            self.step = (text, more)
            self.talk.say(steps.label(text, more))
            return
        if name == "parts":  # she can't wake up without them
            if self.settings_window.components.wanted:  # she is getting them by herself: the island shows how far
                self.show_tab("talk")
            else:
                self.open_settings("components")
            return
        if name == "no ai":  # her AI is switched off: eyes open, no input, no nap
            self.off = self.dozing = self.loading = False
            self.plan, self.note, self.step = [], "", None
            face.state, face.napping = "rest", False
            face.show("neutral")
            self.bottom.asleep(False)
            self.bottom.no_ai(True)
            if self.talk.question.isHidden():
                self.talk.say("My AI is switched off. You can switch it on in Settings, Talk to Chel.")
            self.show_tab(self.view)
            return
        self.bottom.no_ai(False)
        if name == "peek":  # you want to talk, but she naps: she only opens one eye
            face.look, self.plan = "peeking", []
            face.napping = True  # also if she was only just falling asleep
            self.then(1.5, lambda: setattr(face, "look", "asleep"))
            return
        if name == "off":  # everything is really switched off now
            self.off = True
            self.bottom.asleep(True)
            self.talk.say(text or "Napping. Everything is switched off.")
            if not more:  # she is already falling asleep, because "nap" always comes first
                return
        self.plan, self.note, face.pace = [], "", 1
        self.step = None
        self.just_loaded = False
        if name != "nap" and name != "off":
            self.off = self.dozing = False
            self.bottom.asleep(False)
            if name != "waking":
                face.napping = False
        if name in ("listening", "thinking", "speaking"):
            if name != "speaking":
                self.show_tab("talk")  # so you see what you said, and her answer
            face.state = name
            face.show(text if name == "speaking" else name)
            if name == "listening":
                self.talk.say("Listening")
            elif name == "thinking":
                self.talk.say(f"You: {text}")
                self.look_around(.6, -.75, 1.25, 0)
        elif name == "annoyed":  # she thinks about what to say to that
            face.state = "thinking"
            self.look("poked both")
            self.then(.5, lambda: self.look("startled"))
            self.talk.say("You keep poking her")
        elif name == "done":  # she said everything. Her mood stays on her face for a moment
            face.state = "rest"
            self.then(1.5, lambda: face.show("neutral"))
        elif name == "rest":
            face.state = "rest"
            face.show("neutral")
            self.talk.say(HINT)
        elif name == "ringing":  # a timer, alarm or reminder went off. The island shows which, see ticking.py
            face.state = "rest"
            face.show("surprised")
            self.talk.say(text)
        elif name == "trouble":
            face.state = "rest"
            face.show("puzzled")
            chime.play("puzzled")
            self.note = text
            self.talk.say(more or text)
            self.then(3.2, self.calm_down)
        elif name == "waking":
            self.settings_window.components.woke()
            face.state = "waking"
            self.talk.say("Waking up. You can already talk or type.")
            if not self.loading:
                self.loading, self.did, face.awake = True, [], 0
                chime.play("waking")
            self.struggle()
        elif name == "awake":
            self.talk.say(HINT)
            self.loading, self.just_loaded = False, True
            self.wake_up()
        elif name == "nap":
            self.talk.say("Going to sleep")
            self.loading = False
            face.state = "rest"
            if not face.napping or face.look != "asleep":  # she can also be in the middle of waking up
                self.fall_asleep()
        elif name == "off":  # something went wrong, so she says it before she sleeps
            self.note, self.loading = more, False
            face.state, face.napping = "rest", False
            face.show("puzzled")
            chime.play("puzzled")
            self.then(3.2, lambda: setattr(self, "note", ""))
            self.then(3.3, self.fall_asleep)

    def show_feeling(self):
        """Her mood changed: she lights up or flinches, more for a bigger change. It is strongest when she gets
        annoyed or forgives you, and only then there is a sound."""
        self.felt = what, amount = feelings.changed
        now = feelings.mood()
        turned = feelings.upset(now) != feelings.upset(now - amount)
        if turned:
            self.mood_sound, self.sound_at = "annoyed" if amount < 0 else "forgiven", self.face.time + .6
        if self.face.napping or what == "poke" and not turned:
            return
        if turned or abs(amount) > NOTICE:
            strength = clamp(abs(amount) / 30, .7 if turned else .3, 1)
            self.face.jolt = strength if amount > 0 else -strength

    def react_to_alert(self, alert):
        """Her face: happy when you plug in, a glance at new headphones, sleepy while the battery is very low."""
        face, kind = self.face, alert[0] if alert else ""
        resting = face.state == "rest" and not face.napping and not self.dozing and not self.off
        if alert != self.alert_seen and resting:
            if kind == "charger" and (not self.alert_seen or self.alert_seen[0] != "charger"):
                face.show("happy")
                self.then(1.2, lambda: face.show("neutral"))
            elif kind == "headphones" and (not self.alert_seen or self.alert_seen[0] != "headphones"):
                face.glance, face.glance_at = [.55, .08], face.time + 1.5  # toward them, next to her eyes
        self.alert_seen = alert
        red = kind == "battery" and alert[2] == "red"
        if red and resting and face.look == "neutral":
            face.show("sleepy")
            self.alert_sleepy = True
        elif self.alert_sleepy and not red:
            self.alert_sleepy = False
            if resting and face.look == "sleepy":
                face.show("neutral")

    def then(self, seconds, action):
        self.plan.append((self.face.time + seconds, action))

    def look(self, name):
        self.face.look = name

    def look_around(self, *steps):
        """Pairs of when and where."""
        for after, x in zip(steps[::2], steps[1::2]):
            self.then(after, lambda x=x: self.face.glance.__setitem__(0, x))

    def calm_down(self):
        self.note = ""
        self.face.show("neutral")

    def fall_asleep(self):
        """Her eyes get heavy, open once more, and close."""
        chime.play("asleep")
        self.face.show("sleepy")
        self.then(.55, lambda: self.look("neutral"))
        self.then(.81, lambda: self.look("sleepy"))
        self.then(1.51, self.sleep_now)

    def sleep_now(self):
        self.look("asleep")
        self.face.napping = True

    def struggle(self):
        """One more step of waking up. If she is done with the early ones she goes on with the later ones."""
        stage = min(len(MORNING) - 1, int(self.face.awake * len(MORNING)))
        left = [step for steps in MORNING[stage:] for step in steps if step not in self.did]
        if not left:  # it takes long today, so the last ones start again
            self.did, left = [], MORNING[-1]
        self.did.append(left[0])
        after = 0
        for seconds, look, pace, x in STEPS[left[0]]:
            self.then(after, lambda look=look, pace=pace, x=x: self.sleepy_move(look, pace, x))
            after += seconds
        self.then(after, self.struggle)

    def sleepy_move(self, look, pace, x):
        self.face.look, self.face.pace = look, pace
        self.face.glance[:] = x, 0

    def wake_up(self):
        """She is awake: a surprised look, then she looks around."""
        chime.play("awake")
        self.face.state = "waking"
        self.face.napping = False
        self.face.do_blink()
        self.look("surprised")
        self.then(.42, lambda: self.face.show("neutral"))
        self.look_around(.42, -.5, .84, .5, 1.26, 0)
        self.then(1.26, self.be_ready)

    def be_ready(self):
        self.face.state, self.just_loaded = "rest", False

    def poke(self, x, y):
        """You clicked on her, at this place. The nearest eye flinches.

        Do it often enough, and she says something about it, or wakes up from her nap."""
        face = self.face
        self.live.poke(x, y)
        if self.stop_ringing():  # a click only stops the timer
            return
        free = face.state == "rest" and not self.note  # otherwise you only hear and see it
        self.pokes = [poke for poke in self.pokes if face.time - poke[0] < POKE_TIME] + [(face.time, free)]
        enough = free and sum(counts for _, counts in self.pokes) >= POKES
        if face.state != "listening":  # or it would be in your recording
            chime.play("poked 4" if enough else f"poked {min(3, len(self.pokes))}")  # each one is higher
        if not free:
            return
        if enough:
            feelings.feel("poke")
            self.pokes = []
            self.pressed.emit("poked")
        elif self.off:
            self.moment("peek", "", "")
        else:
            self.look("poked left" if x < self.live.now["x"] else "poked right")
            self.plan, face.blink_start, face.blink, face.blink_at = [], None, 0, face.time + 1.5
            self.then(.35, lambda: self.look("surprised"))
            self.then(.8, lambda: face.show("neutral"))
