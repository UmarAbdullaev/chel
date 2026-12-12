"""Umar's Google Calendar, read only: the events from last month to the month after next, read every 10 minutes in a thread,
kept in calendar.json so they show offline too. What's on a day, what starts soon, and the line in her note.

google_signin.py does the sign-in. Titles and places of events never go into her log. See
docs/superpowers/specs/2026-12-11-calendar-design.md."""

import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

import events as told
import google_signin
import log
import home

ROOT = Path(__file__).parents[1]
API = "https://www.googleapis.com/calendar/v3"
FILE = home.file("calendar.json")  # what she read last (not in git)
EVERY = 600  # seconds between two reads
STALE = 1800  # seconds: older than this, the tab says "As of 14:20"
JUMP = 120  # seconds: the clock jumped more than this between two checks, so the PC slept. Read again
CHECK = 5  # seconds between two checks of the clock
SOON = 15 * 60  # seconds before an event that it shows next to her eyes
NOW_FOR = 5 * 60  # seconds after it started that it still shows, with "now"
MOST = 8  # events in her note, then "and 3 more"
LONGEST = 60  # letters of a title in her note and the tab, then "…"
# More ways to ask about his calendar than events.PLANS knows: "Am I free at 3?", "When is my meeting?"
ASKS = re.compile(r"\b(am i (free|busy)|calendar|meetings?|appointments?|events?)\b")


@dataclass
class Event:
    title: str
    start: datetime  # this PC's time, without a time zone. All-day: 00:00 of the first day
    end: datetime  # all-day: 00:00 after the last day, like Google says
    all_day: bool
    place: str
    colour: str  # its calendar's colour, like "#039be5"
    routine: bool = False  # it repeats and nobody else is in it: his daily routine, kept quiet (Umar, 11 December)


events = []  # the usual range, sorted by start
extra = {}  # first day of a month further away: its events, read when the tab goes there. Not saved
read_at = 0.0  # time.time() of the last good read, 0 if none
problem = ""  # "", "signed out" or "offline"
mine = ""  # his email: the id of his primary calendar
wanted = set()  # first days of months the tab wants read
lock = threading.Lock()
started = False
fresh = False  # he just signed in: read at once
said = set()  # the problems already in her log, each only once


def one_line(text):
    return " ".join(str(text or "").split())


def cut(title):
    return title if len(title) <= LONGEST else title[:LONGEST - 1].rstrip() + "…"


def local(when):
    """Google's time (with its zone) as this PC's time, without a zone."""
    return datetime.fromisoformat(when).astimezone().replace(tzinfo=None)


def parse(item, colour):
    """One of Google's events, or None if it was cancelled or he declined it."""
    if item.get("status") == "cancelled":
        return None
    if any(one.get("self") and one.get("responseStatus") == "declined" for one in item.get("attendees") or []):
        return None
    start, end = item.get("start") or {}, item.get("end") or {}
    try:
        if "date" in start:
            first, after = date.fromisoformat(start["date"]), date.fromisoformat(end.get("date") or start["date"])
            begins, ends = datetime.combine(first, datetime.min.time()), datetime.combine(after, datetime.min.time())
            all_day = True
        else:
            begins, ends, all_day = local(start["dateTime"]), local(end.get("dateTime") or start["dateTime"]), False
    except (KeyError, ValueError, TypeError):
        return None
    return Event(one_line(item.get("summary")) or "(No title)", begins, max(ends, begins), all_day,
                 one_line(item.get("location")), colour, is_routine(item))


def is_routine(item):
    """A repeating event with no guests and no video call: part of his routine, not a meeting or an appointment."""
    guests = [one for one in item.get("attendees") or [] if not one.get("self") and not one.get("resource")]
    return bool(item.get("recurringEventId")) and not guests and not item.get("hangoutLink") and not item.get("conferenceData")


def months_around(today):
    """The usual range: the first day of last month, and the first day of the month after next (not included)."""
    last = (today.replace(day=1) - timedelta(1)).replace(day=1)
    return last, add_months(today.replace(day=1), 2)


def add_months(first, count):
    month = first.month - 1 + count
    return date(first.year + month // 12, month % 12 + 1, 1)


def get(path, params, now):
    """One call to Google's calendar. Raises google_signin.SignedOut, or OSError without internet."""
    token = google_signin.token(now)
    if not token:
        raise google_signin.SignedOut()
    url = f"{API}{path}" + (f"?{urllib.parse.urlencode(params)}" if params else "")
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(request, timeout=15) as answer:
        return json.loads(answer.read().decode("utf-8"))


def every_page(path, params, now):
    page = None
    while True:
        got = get(path, {**params, **({"pageToken": page} if page else {})}, now)
        yield from got.get("items") or []
        page = got.get("nextPageToken")
        if not page:
            return


def read(start, end, now):
    """His events from start to end (not included), from the calendars he has ticked in Google Calendar."""
    global mine
    found = []
    for calendar in every_page("/users/me/calendarList", {}, now):
        if calendar.get("primary"):
            mine = str(calendar.get("id") or "")
        if not calendar.get("selected"):
            continue
        place = urllib.parse.quote(str(calendar.get("id") or ""), safe="")
        times = {"timeMin": datetime.combine(start, datetime.min.time()).astimezone().isoformat(),
                 "timeMax": datetime.combine(end, datetime.min.time()).astimezone().isoformat(),
                 "singleEvents": "true", "orderBy": "startTime", "maxResults": "250"}
        for item in every_page(f"/calendars/{place}/events", times, now):
            if event := parse(item, str(calendar.get("backgroundColor") or "")):
                found.append(event)
    return sorted(found, key=lambda one: (one.start, not one.all_day))


def primary():
    """His email, if she has read his calendar."""
    return mine


def save():
    shown = [{**one.__dict__, "start": one.start.isoformat(), "end": one.end.isoformat()} for one in events]
    FILE.write_text(json.dumps({"read_at": read_at, "primary": mine, "events": shown}, ensure_ascii=False), encoding="utf-8")


def load():
    """What she read last, from calendar.json. A broken or older file is ignored."""
    global events, read_at, mine
    try:
        saved = json.loads(FILE.read_text(encoding="utf-8"))
        found = [Event(str(one["title"]), datetime.fromisoformat(one["start"]), datetime.fromisoformat(one["end"]),
                       bool(one["all_day"]), str(one["place"]), str(one["colour"]), bool(one.get("routine")))
                 for one in saved["events"]]
        when, who = float(saved["read_at"]), str(saved["primary"])
    except (OSError, ValueError, KeyError, TypeError):
        return
    with lock:
        events, read_at, mine = found, when, who


def want(month):
    """The tab shows a month outside the usual range: read it soon, if it isn't read yet."""
    first, last = months_around(date.today())
    if not first <= month < last and month not in extra:
        wanted.add(month)


def signed_in_again():
    """He signed in (again) in settings: read at once."""
    global fresh, problem
    problem, fresh = "", True


def forget():
    """He signed out: forget his events and email here and in calendar.json."""
    global events, read_at, mine
    with lock:
        events, read_at, mine = [], 0.0, ""
        extra.clear()
    wanted.clear()
    try:
        FILE.unlink(missing_ok=True)
    except OSError:
        pass


def note_problem(kind, error):
    global problem
    problem = kind
    if kind not in said:
        said.add(kind)
        log.write(f"calendar: {kind} ({type(error).__name__})")


def round_(now):
    """Read what is due now. Returns True if it read the usual range."""
    global events, read_at, problem
    try:
        for month in sorted(wanted):
            wanted.discard(month)  # tried once; the tab asks again when he goes there again
            got = read(month, add_months(month, 1), now)
            with lock:
                extra[month] = got
        got = read(*months_around(date.today()), now)
    except google_signin.SignedOut as error:
        note_problem("signed out", error)
        return False
    except (OSError, ValueError) as error:  # no internet, or Google answered something odd
        note_problem("offline", error)
        return False
    first, last = months_around(date.today())
    with lock:
        events, read_at = got, time.time()
        for month in [one for one in extra if first <= one < last]:
            del extra[month]  # read with the usual range now: it would show twice
    problem = ""
    said.clear()
    try:
        save()
    except OSError:
        pass
    return True


def start():
    global started
    if started:
        return
    started = True
    threading.Thread(target=watch, daemon=True, name="calendar").start()


def watch():
    global fresh
    last_read, last_check = 0.0, time.time()
    while True:
        try:
            now = time.time()
            slept = now - last_check > JUMP
            last_check = now
            if google_signin.signed_in() and (now - last_read >= EVERY or slept or wanted or fresh or problem == "signed out"):
                fresh = False
                round_(now)
                last_read = now
        except Exception as error:  # never stop looking
            note_problem("broken", error)
        time.sleep(CHECK)


# ---------- What's on a day ----------

def everything():
    first, last = months_around(date.today())
    with lock:
        return events + [one for month, found in extra.items() if not first <= month < last for one in found]


def touches(one, day):
    midnight = datetime.combine(day, datetime.min.time())
    return one.start < midnight + timedelta(1) and one.end > midnight or one.start == one.end == midnight


def on(day, now):
    """The events on that day; for today, only the ones that haven't ended. All-day ones first, then by start."""
    found = [one for one in everything() if touches(one, day) and (day != now.date() or one.end > now or one.all_day)]
    return sorted(found, key=lambda one: (not one.all_day, one.start))


def busy_days(first, last):
    """Every day from first to last that has an event, for the dots in the month."""
    found = set()
    for one in everything():
        if one.routine:
            continue  # no dot for his routine
        day = max(one.start.date(), first)
        final = min((one.end - timedelta(microseconds=1)).date() if one.end > one.start else one.start.date(), last)
        while day <= final:
            found.add(day)
            day += timedelta(1)
    return found


def soon(now):
    try:
        return soon_now(now)
    except Exception:  # never stop her frame loop over the calendar
        return None


def soon_now(now):
    """What shows next to her eyes: (title, "8 min") for the next event within 15 minutes, else (title, "now") for one
    that started less than 5 minutes ago, else None. Never all-day events."""
    timed = [one for one in everything() if not one.all_day and not one.routine]  # never his routine
    coming = [one for one in timed if 0 < (one.start - now).total_seconds() <= SOON]
    if coming:
        one = min(coming, key=lambda one: one.start)
        return one.title, f"{-(-int((one.start - now).total_seconds()) // 60)} min"
    started_ = [one for one in timed if 0 <= (now - one.start).total_seconds() < NOW_FOR]
    if started_:
        return max(started_, key=lambda one: one.start).title, "now"
    return None


def when(one, day, now):
    """How the time of an event reads on that day: "15:00", "all day", "now (until 16:00)", "until 02:00"."""
    if one.all_day:
        return "all day"
    if one.start <= now < one.end:
        return f"now (until {one.end:%H:%M})"
    if one.start.date() < day:
        return f"until {one.end:%H:%M}"
    return f"{one.start:%H:%M}"


def day_words(day, now):
    if day == now.date():
        return "today"
    if day == now.date() + timedelta(1):
        return "tomorrow"
    return f"on {day:%A} {day.day} {day:%B}"


ROUTINE = re.compile(r"\b(routine|habits?|daily)\b")


def names_it(title, lower):
    """Does the message name this event? A word of 4 letters or more from its title, like "workout"."""
    return any(len(word) >= 4 and re.search(rf"\b{re.escape(word)}\b", lower) for word in re.findall(r"\w+", title.lower()))


def line(text, now):
    """The line about his Google Calendar in her note, when the message is about his plans. "" otherwise.
    Her own reminders come from alarms.running(), so they aren't here."""
    lower = text.lower()
    named = {id(one) for one in everything() if one.routine and names_it(one.title, lower)}  # "when's my workout?"
    all_routine = bool(ROUTINE.search(lower))  # "what's my routine today?"
    if not (google_signin.signed_in() or events) or not (told.PLANS.search(lower) or ASKS.search(lower) or named or all_routine):
        return ""
    asked = told.find_day(text, now.date())
    days = [now.date(), now.date() + timedelta(1)]
    if asked:
        days = [asked[0] + timedelta(n) for n in range((asked[1] - asked[0]).days + 1)][:14]
    parts, shown, left = [], 0, 0
    for day in days:
        found = [one for one in on(day, now) if not one.routine or all_routine or id(one) in named]
        room = max(0, MOST - shown)
        if found[:room]:
            parts.append(day_words(day, now) + " " + ", ".join(f"{when(one, day, now)} {cut(one.title)}" for one in found[:room]))
        shown += len(found[:room])
        left += len(found) - len(found[:room])
    if not parts:
        return "Google Calendar: nothing " + (" or ".join(day_words(day, now) for day in days[:2]) if not asked or len(days) == 1
                                              else f"from {day_words(days[0], now)} to {day_words(days[-1], now)}") + "."
    return "Google Calendar: " + "; ".join(parts) + (f"; and {left} more" if left else "") + "."
