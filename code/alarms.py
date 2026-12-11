"""Timers, alarms and reminders. They ring at their time, also while she naps, and are kept after a restart.

The AI only finds out that you want one, and copies your words for the time (actions.py). Python turns them into a
time, because the AI is bad at counting time. A clock in its own thread rings them. chel.py wakes her up and lets her say it.
They are saved in alarms.json."""

import json
import re
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

import chime
import events
import memory

FILE = Path(__file__).parents[1] / "alarms.json"
RING_FOR = 60  # seconds a timer or alarm rings if nobody stops it. Then she says it
PAUSE = .5  # seconds between two rings
LATE = 120  # seconds it may still ring late, like after the laptop slept. Later, she tells you she missed it
MOST = 20  # how many she keeps at once
LONGEST = 366  # days. Anything further away is a mistake
REMIND_STAYS = 10 * 60  # seconds a reminder stays on the island if you don't click her or talk to her
PARTS = {"morning": 9, "afternoon": 15, "evening": 19, "tonight": 20}  # o'clock, when you only say the part of the day

# What she gets to read with your message.
SET = {
    # "It hasn't rung yet": without it the 4B said "Time's up!" 4 of 4 times right after starting one, now 0 of 4
    "timer": "You just started a timer for {long}. It hasn't rung yet: it rings {clock}. Tell them in a few words.",
    "alarm": "You set an alarm {clock}. Tell them in a few words.",
    "remind": 'You will remind them of "{what}" {clock}. Tell them in a few words.',
}
NAMES = {"timer": "a timer", "alarm": "an alarm", "remind": "a reminder"}
NO_TIME = "They want {kind}, but they didn't say when. Nothing happened. Ask them when."
GONE_BY = "They want {kind} {clock}, but that time has passed. Nothing happened. Tell them."
FULL = "They want {kind}, but you already have {most}, which is all you can keep. Nothing happened. Tell them."
# With "You cancelled a timer for 20 seconds, rings at 14:17 (in 12 seconds)", the 2B said it would still ring 5 of 12 times
# ("No need to cancel, it will ring in twelve seconds!"). Without the ring time and with "it won't ring": 1 of 12; the 4B 0 either way (10 December)
CANCELLED = "You cancelled {which}, so {it} won't ring. Tell them in a few words."
CHANGED = {
    "timer": "You changed the timer: now it is {long}, and it rings {clock}. There is only this one. Tell them in a few words.",
    "alarm": "You moved the alarm: now it rings {clock}. There is only this one. Tell them in a few words.",
}
NONE = "They want you to cancel a timer, alarm or reminder, but there is none. Nothing happened. Tell them."
WHICH = "They want you to cancel a timer, alarm or reminder, but you don't know which one. Nothing happened. Ask them which: {all}."
RUNNING = "Your timers, alarms and reminders now: {all}."
# Asked "How long is left on my timer?" with "a timer for 10 minutes, rings at 00:02 (in 10 minutes)", she said "one minute left",
# "it's been ten minutes, so it has finished" or "10 more seconds": 53 of 64 right (4B and LFM3, with and without a chat).
# With the time left first, and this after it: 125 of 128 (11 December, scratchpad timeleft.py). Only when there are any.
TELL = " Tell them what they asked with these times, don't work it out yourself."
MISSED = "While you were switched off, you missed this: {all}. Tell them."
# When one goes off: what she gets to read as if they had typed it, like chel.HELLO, and the note with it.
# With everything in the first one, she said "the timer went off by itself!" and "Laundry reminder set!".
RANG = {"timer": "*your timer rings*", "alarm": "*your alarm rings*", "remind": "*your reminder rings*"}
NOW = {
    "timer": "The timer for {long} that they set earlier is done now. Tell them, in a few words.",
    "alarm": "The alarm they set for {clock} rings now. Tell them, in a few words.",
    "remind": 'Earlier they asked you to remind them of this now: "{what}". Remind them now, in a few words.',
}

# Which one to cancel, when Python can't tell.
COMPARE = """Chel has a list of timers, alarms and reminders. The user wants to cancel one of them. Which number? 0 if none of them fits, "all" if they want all of them cancelled."""

# You talk about them. Then she gets the list.
ASKED = re.compile(r"\b(timers?|alarms?|reminders?)\b")

NUMBERS = {word: at for at, word in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60}
UNITS = {"s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1, "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
         "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600, "day": 86400, "days": 86400}

lock = threading.Lock()
alarms = []  # each: {"kind": "timer", "alarm" or "remind", "what", "long" (seconds, for a timer), "at", "set"}
missed = []  # the ones that were due while she was switched off
pending = threading.Event()  # one went off, and she hasn't said it yet
ringing = threading.Event()  # the sound is playing
quiet = threading.Event()  # you stopped it
rang = {}  # what she gets to read when they went off, so chel.py knows you didn't type it, and the note for it
ringer = None
showing = None  # what went off, for the island: ("ring" or "remind", words, when), see ticking.py


# ---------- Your words into a time ----------

def digits(text):
    """ "twenty five minutes" -> "25 minutes". Also small fixes, so the rest is easier."""
    text = " " + text.lower().replace("-", " ").replace("’", "'") + " "
    text = re.sub(r"\b(a|p)\.m\.?", r"\1m", text)
    tens, ones = "|".join(TENS), "|".join(NUMBERS)
    text = re.sub(rf"\b({tens})(?: ({ones}))?\b", lambda found: str(TENS[found[1]] + (NUMBERS[found[2]] if found[2] else 0)), text)
    text = re.sub(rf"\b({ones})\b", lambda found: str(NUMBERS[found[1]]), text)
    text = re.sub(r"\b(?:a )?couple(?: of)?\b", "2", text)
    text = re.sub(r"\b(?:a |an )?half (?:an |a )?hour\b", "30 minutes", text)
    text = re.sub(r"\b(?:a |an )?quarter (?:of )?(?:an |a )?hour\b", "15 minutes", text)
    text = re.sub(r"\b(?:an|a) (?=(?:sec|second|min|minute|hour|hr|day)s?\b)", "1 ", text)
    text = re.sub(r"\b(\d+) and (?:a )?half (hour|minute)s?", lambda found: f"{int(found[1]) + .5} {found[2]}s", text)
    text = re.sub(r"\b(\d+) (hour|minute)s? and (?:a )?half\b", lambda found: f"{int(found[1]) + .5} {found[2]}s", text)
    text = re.sub(r"\b(\d+)h ?(\d{1,2})\b(?! ?(?:m|min))", r"\1 hours \2 minutes", text)
    return text


def how_long(text):
    """How many seconds these words are, like "1 hour and 20 minutes", or None."""
    found = re.findall(r"(\d+(?:[.,]\d+)?) ?(" + "|".join(sorted(UNITS, key=len, reverse=True)) + r")\b", text)
    if not found:
        return None
    seconds = sum(float(number.replace(",", ".")) * UNITS[unit] for number, unit in found)
    return seconds if 0 < seconds <= LONGEST * 86400 else None


def clock(text):
    """The time of day in these words: (hour, minute, part) or None. part: "am", "pm" or "" if they didn't say."""
    if re.search(r"\bnoon\b|\bmidday\b", text):
        return 12, 0, "pm"
    if re.search(r"\bmidnight\b", text):
        return 12, 0, "am"
    part = ("am" if re.search(r"\b\d{1,2}(?:[:.]\d{2})? ?am\b|\bin the morning\b", text) else
            "pm" if re.search(r"\b\d{1,2}(?:[:.]\d{2})? ?pm\b|\bin the (?:afternoon|evening)\b|\btonight\b|\bat night\b", text) else "")
    if found := re.search(r"\bhalf past (\d{1,2})\b", text):
        return int(found[1]), 30, part
    if found := re.search(r"\bquarter past (\d{1,2})\b", text):
        return int(found[1]), 15, part
    if found := re.search(r"\bquarter to (\d{1,2})\b", text):
        return (int(found[1]) - 1) % 24, 45, part
    if found := re.search(r"\b(\d{1,2}) (?:minutes? )?past (\d{1,2})\b", text):
        return int(found[2]), int(found[1]), part
    if found := re.search(r"\b(\d{1,2}) (?:minutes? )?to (\d{1,2})\b", text):
        return (int(found[2]) - 1) % 24, 60 - int(found[1]), part
    if found := re.search(r"\b(\d{1,2})(?:[:.](\d{2}))? ?(?:am|pm)\b", text):
        return int(found[1]), int(found[2] or 0), part
    if found := re.search(r"\b(\d{1,2})[:.](\d{2})\b", text):
        return int(found[1]), int(found[2]), part
    if found := re.search(r"\b(?:at|by|until|till|alarms? (?:for )?) ?(\d{1,2})(?: o'?clock)?\b(?! ?(?:" + "|".join(UNITS) + r")\b)", text):
        return int(found[1]), 0, part  # not "for 10": "a timer for 10" is no time
    if found := re.search(r"\b(\d{1,2}) (?:in the (?:morning|afternoon|evening)|tonight|at night)\b", text):
        return int(found[1]), 0, part
    if found := re.search(r"\b(\d{1,2}) o'?clock\b", text):
        return int(found[1]), 0, part
    return None


def when(text, now):
    """When these words mean: (time, kind), kind "timer" for a length of time like "10 minutes", else "alarm".

    Returns (None, "") if there is no time in them, or (None, "past") if it was earlier today."""
    text = digits(text)
    hour_minute = clock(text)
    if not hour_minute and not re.search(r"\b(?:at|on|tomorrow|today|tonight)\b", text) and (seconds := how_long(text)):
        return now + timedelta(seconds=seconds), "timer"
    if not hour_minute:
        if seconds := how_long(text):  # like "in 2 hours", also with "today"
            return now + timedelta(seconds=seconds), "timer"
        for word, hour in PARTS.items():  # "tomorrow morning"
            if re.search(rf"\b{word}\b", text):
                hour_minute = hour, 0, "am" if hour < 12 else ""
                break
        else:
            return None, ""
    hour, minute, part = hour_minute
    if hour > 23 or minute > 59 or part and not 1 <= hour <= 12:
        return None, ""
    hours = [hour]
    if part:
        hours = [hour % 12 + (12 if part == "pm" else 0)]
    elif 1 <= hour <= 12:  # "at 7": the next 7 o'clock, morning or evening
        hours = sorted({hour % 12, hour % 12 + 12})
    day = events.find_day(text, now.date())
    days = [day[0]] if day else [now.date(), now.date() + timedelta(1)]
    for one in days:
        for hour in hours:
            at = datetime(one.year, one.month, one.day, hour, minute)
            if at > now:
                return at, "alarm"
    return None, "past"


# ---------- Saying it ----------

def length(seconds):
    """ "1 hour and 30 minutes" """
    seconds = round(seconds)
    parts = [(seconds // 86400, "day"), (seconds % 86400 // 3600, "hour"), (seconds % 3600 // 60, "minute"), (seconds % 60, "second")]
    words = [f"{number} {unit}{'s' if number != 1 else ''}" for number, unit in parts if number]
    return " and ".join(filter(None, (", ".join(words[:-1]), words[-1]))) if words else "0 seconds"


def at_words(at, now):
    """ "at 14:32", "tomorrow at 07:00", "on Friday at 10:00" """
    away = (at.date() - now.date()).days
    day = "" if away == 0 else "tomorrow " if away == 1 else f"on {at:%A} " if away < 7 else f"on {at.day} {at:%B} "
    return f"{day}at {at:%H:%M}"


def about(one, now, left_first=False):
    """One of them in words, for her. left_first: a timer by the time left, for "how long is left?". Otherwise by its length,
    so she can tell which one "the 10 minute timer" is."""
    at = datetime.fromisoformat(one["at"])
    seconds = max(0, (at - now).total_seconds())
    step = 1 if seconds < 120 else 60 if seconds < 6 * 3600 else 3600  # "in 8 hours", not "in 8 hours, 53 minutes and 37 seconds"
    left = length(round(seconds / step) * step)
    if one["kind"] == "timer" and left_first:
        return f"a timer with {left} left, it rings {at_words(at, now)}"
    if one["kind"] == "timer":
        return f"a timer for {length(one['long'])}, rings {at_words(at, now)} (in {left})"
    if one["kind"] == "alarm":
        return f"an alarm {at_words(at, now)} (in {left})"
    return f'a reminder of "{one["what"]}" {at_words(at, now)} (in {left})'


def label(one):
    """Short, for the island while it rings."""
    if one["kind"] == "timer":
        return f"Timer · {length(one['long'])}"
    if one["kind"] == "alarm":
        return f"Alarm · {datetime.fromisoformat(one['at']):%H:%M}"
    what = one["what"] if len(one["what"]) <= 28 else one["what"][:27].rstrip() + "…"
    return f"Reminder · {what}"


def state():
    """What the island shows, see ticking.py: what went off, else the next timer, else None."""
    global showing
    if showing:
        kind, words, since = showing
        age = time.monotonic() - since
        if kind == "ring" and not ringing.is_set() and age > .5 or kind == "remind" and age > REMIND_STAYS:
            showing = None
        else:
            return kind, words, age
    now = datetime.now()
    with lock:
        timers = [one for one in alarms if one["kind"] == "timer"]
    if not timers:
        return None
    one = min(timers, key=lambda one: one["at"])
    return "count", max(0.0, (datetime.fromisoformat(one["at"]) - now).total_seconds()), one["long"]


def dismiss():
    """You saw the reminder: clicked her or said something."""
    global showing
    if showing and showing[0] == "remind":
        showing = None


# ---------- Setting and cancelling ----------

def add(kind, what, words, text="", change=False):
    """You want a timer, an alarm or a reminder. kind: "timer" or "remind". what: of what, for a reminder.
    words: your words for the time. text: your whole message, in case the time is only there. Returns her note.
    change: you want to change the timer or alarm you set last, like "make it 20 seconds", instead of one more."""
    now = datetime.now().replace(microsecond=0)
    at, how = when(words, now)
    if not at and how != "past" and text:
        at, how = when(text, now)
    name = NAMES["remind" if kind == "remind" else "timer"]
    if not at:
        return GONE_BY.format(kind=name, clock=words) if how == "past" else NO_TIME.format(kind=name)
    if kind != "remind":
        kind = how
    old = last_set() if change and kind != "remind" else None
    with lock:
        if old in alarms:
            alarms.remove(old)
        if len(alarms) >= MOST:
            return FULL.format(kind=name, most=MOST)
        one = {"kind": kind, "what": what.strip() if kind == "remind" else "", "long": round((at - now).total_seconds()),
               "at": at.isoformat(), "set": now.isoformat()}
        alarms.append(one)
        alarms.sort(key=lambda one: one["at"])
        save()
    return (CHANGED if old else SET)[kind].format(long=length(one["long"]), clock=at_words(at, now), what=one["what"])


def last_set():
    """The timer or alarm that was set last, or None. "Make it 20 seconds" changes that one."""
    with lock:
        some = [one for one in alarms if one["kind"] in ("timer", "alarm")]
    return max(some, key=lambda one: one["set"]) if some else None


def cancel(what, ask, shape):
    """Cancel the one you mean. ask, shape: for the AI, see memory.py. Returns her note."""
    now = datetime.now()
    with lock:
        some = list(alarms)
    if not some:
        return NONE
    words = digits(what)
    if re.search(r"\b(?:all|every|everything)\b", words):  # "all the timers" is only the timers
        named = {kind for kind, word in (("timer", "timer"), ("alarm", "alarm"), ("remind", "reminder")) if word in words}
        chosen = [one for one in some if not named or one["kind"] in named]
    else:
        chosen = fitting(some, words, now)
        if len(chosen) != 1:
            listed = "\n".join(f"{at}. {about(one, now)}" for at, one in enumerate(some, 1))
            found = ask(COMPARE, f"The list:\n{listed}\n\nThey want to cancel: \"{what}\"",
                        shape(number={"enum": list(range(len(some) + 1)) + ["all"]}))["number"]
            chosen = some if found == "all" else [some[found - 1]] if found else []
    if not chosen:
        return WHICH.format(all="; ".join(about(one, now) for one in some))
    with lock:
        alarms[:] = [one for one in alarms if one not in chosen]
        save()
    names = [gone(one, now) for one in chosen]
    return CANCELLED.format(which=" and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names), it="they" if len(names) > 1 else "it")


def gone(one, now):
    """A cancelled one in words, without when it would have rung: that made her say it still rings."""
    if one["kind"] == "timer":
        return f"the timer for {length(one['long'])}"
    if one["kind"] == "alarm":
        return f"the alarm {at_words(datetime.fromisoformat(one['at']), now)}"
    return f'the reminder about "{one["what"]}"'


def fitting(some, words, now):
    """The ones these words could mean, without the AI."""
    if len(some) == 1:
        return some
    kinds = {kind for kind, word in (("timer", "timer"), ("alarm", "alarm"), ("remind", "remind")) if word in words}
    chosen = [one for one in some if one["kind"] in kinds] or some
    if len(chosen) > 1 and (hour_minute := clock(words)):
        chosen = [one for one in chosen if datetime.fromisoformat(one["at"]).minute == hour_minute[1]
                  and datetime.fromisoformat(one["at"]).hour % 12 == hour_minute[0] % 12] or chosen
    if len(chosen) > 1:
        about_words = events.words(words)
        chosen = [one for one in chosen if about_words & events.words(one["what"])] or chosen
    return chosen


def running(text):
    """What she should know about them for this message, or "". Only when it is about them, like "what timers do I have",
    or about your plans, like "what plans do we have today"."""
    if not ASKED.search(text.lower()) and not events.PLANS.search(text.lower()):
        return ""
    now = datetime.now()
    with lock:
        return RUNNING.format(all="; ".join(about(one, now, left_first=True) for one in alarms) or "none") + (TELL if alarms else "")


def missed_note():
    """Once after she was switched off: what she missed meanwhile."""
    with lock:
        if not missed:
            return ""
        note = MISSED.format(all="; ".join(f"{NAMES[one['kind']]}{' of ' + repr(one['what']) if one['what'] else ''} "
                                           f"at {datetime.fromisoformat(one['at']):%H:%M} on {datetime.fromisoformat(one['at']):%A}"
                                           for one in missed))
        missed.clear()
    return note


# ---------- The file ----------

def good(one):
    try:
        datetime.fromisoformat(one["at"])
        return one["kind"] in SET and type(one["what"]) is str and type(one["long"]) is int
    except (TypeError, KeyError, ValueError):
        return False


def load():
    """Read them, and put aside the ones that went by while she was switched off."""
    now = datetime.now()
    saved = memory.read(FILE).get("alarms", [])
    with lock:
        alarms[:] = sorted((one for one in saved if good(one)), key=lambda one: one["at"])
        late = [one for one in alarms if (now - datetime.fromisoformat(one["at"])).total_seconds() > LATE]
        missed.extend(late)
        alarms[:] = [one for one in alarms if one not in late]
        if late:
            save()


def save():
    """Only with the lock."""
    memory.write(FILE, json.dumps({"alarms": alarms}, indent=1, ensure_ascii=False))


# ---------- Ringing ----------

def watch(fire):
    """Ring each one at its time, forever. fire(one) lets her say it. Call this once, in its own thread."""
    while True:
        time.sleep(.25)
        if pending.is_set():  # one at a time
            continue
        now = datetime.now()
        with lock:
            due = next((one for one in alarms if datetime.fromisoformat(one["at"]) <= now), None)
            if not due:
                continue
            alarms.remove(due)
            save()
            if (now - datetime.fromisoformat(due["at"])).total_seconds() > LATE:  # the laptop slept
                missed.append(due)
                continue
        pending.set()
        show(due)
        if due["kind"] == "remind":
            chime.play("reminder")
        else:
            ring()
        fire(due)


def show(one):
    global showing
    words = one["what"][:1].upper() + one["what"][1:] if one["kind"] == "remind" else         f"{length(one['long'])} timer" if one["kind"] == "timer" else f"Alarm, {datetime.fromisoformat(one['at']):%H:%M}"
    showing = ("remind" if one["kind"] == "remind" else "ring", words, time.monotonic())


def ring():
    """Play the alarm sound again and again, until you stop it or RING_FOR is over."""
    global ringer
    quiet.clear()
    ringing.set()

    def play():
        end = time.monotonic() + RING_FOR
        while not quiet.is_set() and time.monotonic() < end:
            chime.play_through("alarm")
            quiet.wait(PAUSE)
        ringing.clear()

    ringer = threading.Thread(target=play, daemon=True)
    ringer.start()


def stop():
    """You pressed the key or clicked her. Returns True if it was ringing, or if a reminder was showing."""
    if not ringing.is_set():
        if showing and showing[0] == "remind":
            dismiss()
            return True
        return False
    quiet.set()
    return True


def wait_for_silence(stopped):
    """Wait until it stops ringing. stopped(): did you do something that stops it?"""
    while ringing.is_set():
        if stopped():
            stop()
        time.sleep(.02)
    if ringer:
        ringer.join(2)  # the last ring is still playing


def told(one):
    """What she gets to read when it goes off, as if they had typed it. note() has the rest."""
    at = datetime.fromisoformat(one["at"])
    note = NOW[one["kind"]].format(long=length(one["long"]), clock=f"{at:%H:%M}", what=one["what"])
    text = RANG[one["kind"]]
    rang[text] = note
    return text


def note(text):
    """What she should know when it went off, or "" if this isn't that."""
    return rang.get(text, "")
