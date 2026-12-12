"""Her mood: how she feels right now, from -100 (very hurt) to 100 (very happy). 0 is normal.

Everything that happens pulls it a part of the way to a goal, so it never goes too far and repeating something does less.
It is saved in feelings.json. Delete that file while she is closed to start fresh."""

import json
import threading
import time
from datetime import datetime
from pathlib import Path

import alerts
import claude
import google_calendar
import music
import settings
import shelf
import system

FILE = Path(__file__).parents[1] / "feelings.json"

FADE = 20  # minutes until half of a bad mood is gone
GOOD_FADE = 8 * 60  # the same for a good mood. It lasts much longer
REPEAT = 3  # minutes until doing the same nice thing again counts half again
AGAIN = 0.6  # how much it counts at least, when you repeat it right away
LAUGHED_OFF = 0.5  # how much an insult counts when she answers it happily or playfully. 0 = not at all

# What can happen: where it pulls her mood, and how strongly in percent. In a normal mood that is also how many points.
# The AI decides how strong an insult or a compliment was. Compliments count more than insults.
EFFECTS = {
    "rude": (-100, {"a little": 5, "clearly": 15, "a lot": 30}),
    "kind": (100, {"a little": 15, "clearly": 30, "a lot": 45}),
    "joking": (100, 8),
    "sorry": (0, 60),  # only helps while her mood is below 0
    "poke": (-100, 9),  # only the fourth quick one, when she says something about it
}

# You don't see this, only she does. It is in front of each message: the time, and then her mood if it isn't normal.
INFO = "Info about environment: The time is %H:%M. Today is %A, %d %B %Y. Only mention environment info if they ask or if it's relevant."

NOTE = "(Info about environment"  # how the line with all this starts

# Her mood in words: (from this mood up, the word, the emotions she can't have). In a bad mood she is also told the real
# reason, like: Your mood: annoyed, because the user said "you're useless". Without it she makes one up.
LEVELS = [
    (15, "happy", []),
    (-8, "normal", []),  # she is told nothing
    (-35, "a bit annoyed", ["happy", "playful"]),
    (-55, "annoyed", ["happy", "playful"]),
    (-100, "hurt", ["happy", "playful"]),
]

# After each answer the AI is asked this about your message.
LABELS = ["normal", "kind", "joking", "rude", "sorry", "personal"]
STRENGTHS = ["a little", "clearly", "a lot"]
QUESTION = """What did the user do to Chel, their AI assistant, with their last message?

normal: nothing special. Questions, tasks, greetings, disagreeing, asking what is wrong. Also swearing, confusion, "stop that" or anger at something else than Chel.
kind: praised, thanked, liked or comforted her.
joking: friendly teasing, playing along, or something silly.
rude: insulted her, told her to shut up, or said she is bad or not wanted. Anger at what she said is not an insult.
sorry: apologized for being mean, or asked her not to be mad.
personal: told her their own feelings, problems or news.

level: "a little", "clearly" or "a lot".

Examples:
"how are you" -> normal, a little
"how do you say 'you are an idiot' in french" -> normal, a little
"sorry, i meant the blue one" -> normal, a little
"what the hell are you talking about" -> normal, a little
"stop saying that damn word" -> normal, a little
"why are you angry with me" -> normal, a little
"thanks" -> kind, a little
"you look pretty" -> kind, clearly
"you changed my life" -> kind, a lot
"you little weirdo" -> joking, a little
"behave, or no electricity for you" -> joking, a little
"that was a stupid answer" -> rude, a little
"wow, brilliant. wrong again" -> rude, clearly
"you're dumb" -> rude, clearly
"you're no use to me" -> rude, clearly
"i hate you, die" -> rude, a lot
"i was unfair to you, i'm sorry" -> sorry, clearly
"i got into a fight at work" -> personal, clearly"""

SORRY = ", but they said sorry"  # added to the reason when you apologize

lock = threading.Lock()  # the window and her brain both use this
changed = None  # what changed her mood last, and how much. The window shows it in her eyes
saved = {"mood": 0.0, "time": 0.0, "last": {}, "why": ""}  # her mood, when that was, when each thing happened last, and why she is upset (always set when she is)


def load():
    """Read how she felt. If the file is missing or broken, she feels normal."""
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
        saved.update(mood=max(-100.0, min(100.0, float(data["mood"]))), time=float(data["time"]),
                     why=str(data.get("why", "")), last={what: float(data["last"][what]) for what in EFFECTS if what in data["last"]})
    except (OSError, ValueError, TypeError, KeyError):
        pass
    if saved["mood"] < 0 and not saved["why"]:
        saved["mood"] = 0.0  # without a reason there is no bad mood


def left(since, half):
    """How much is left of something that loses half in this many minutes, from 1 down to 0."""
    return 0.5 ** (max(0, time.time() - since) / 60 / half)


def on():
    """Does she have moods? If not, she is always normal. What was saved stays, and goes on when you switch it on."""
    return settings.values["feelings"]


def mood():
    """How she feels now. It fades all the time, also while she sleeps or is closed."""
    if not on():
        return 0.0
    return saved["mood"] * left(saved["time"], GOOD_FADE if saved["mood"] > 0 else FADE)


def feel(what, how="clearly", laughed=False, words=""):
    """Something happened to her. how: how strong it was. laughed: she took it with humour. words: what you said."""
    if not on():
        return
    if what not in EFFECTS:
        return
    global changed
    with lock:
        now = mood()
        goal, strength = EFFECTS[what]
        if type(strength) is dict:
            strength = strength[how]
        if what == "sorry" and now >= 0:
            return  # there is nothing to forgive
        if goal >= 0:
            last = saved["last"]
            part = max(AGAIN, 1 - left(last.get(what, 0), REPEAT))
            if what == "sorry" and max(last.get("rude", 0), last.get("poke", 0)) > last.get("sorry", 0):
                part = 1  # the first apology after she got upset
            strength *= part
        fine = not saved["why"] or not upset(now)
        if what == "rude":
            if fine or how != "a little":  # otherwise she is upset about something worse
                saved["why"] = f'the user said "{words[:100]}"'
            strength *= LAUGHED_OFF if laughed else 1
        elif what == "poke" and fine:
            saved["why"] = "the user poked you in the eyes earlier"
        if what == "sorry" and "said sorry" not in saved["why"].rpartition('"')[2]:
            saved["why"] += SORRY
        saved["mood"] = now + (goal - now) * strength / 100
        changed = what, saved["mood"] - now
        saved["time"] = saved["last"][what] = time.time()
        try:
            FILE.write_text(json.dumps(saved, indent=2), encoding="utf-8")
        except OSError as error:
            print(f"(her mood could not be saved: {error})")


def level(now=None):
    """Her mood in words, and the emotions she can't have."""
    now = mood() if now is None else now
    return next(rest for start, *rest in LEVELS if now >= start)


def upset(now):
    """Is she annoyed or hurt with this mood?"""
    return level(now)[0] not in ("happy", "normal")


def note(text, more=""):
    """Put the time, her mood, what plays and more in front of your message."""
    info, now = time.strftime(INFO), mood()
    if level(now)[0] != "normal":
        info += f" Your mood: {level(now)[0]}" + (f", because {saved["why"]}." if upset(now) else ".")
    if music.asked(text) and (song := music.line(music.now())):
        info += f" {song} {music.ONLY_ASKED}"
    if alerts.asked(text) and (battery := alerts.line(alerts.now())):
        info += f" {battery}"
    if settings.values["claude"] and claude.asked(text) and (sessions := claude.line(time.time())):
        info += f" {sessions}"
    if settings.values["calendar"] and (planned := google_calendar.line(text, datetime.now())):
        info += f" {planned}"
    if settings.values["system"] and system.asked(text) and (pc := system.line(system.fresh())):
        info += f" {pc}"
    if settings.values["shelf"] and shelf.asked(text):
        info += f" {shelf.line()}"
    return f"({info}{more and ' ' + more})\n{text}"
