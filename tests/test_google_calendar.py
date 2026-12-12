"""Checks reading Google Calendar without Google: a made-up Calendar API on this PC, events of every awkward kind,
the saved copy, problems logged once, what's on a day, what starts soon, and the line in her note.

Run: .venv/Scripts/python.exe tests/test_google_calendar.py"""

import json
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import settings  # noqa: E402

FOLDER = Path(tempfile.mkdtemp(prefix="chel-calendar-"))
settings.FILE = FOLDER / "settings.json"
import google_calendar as gc  # noqa: E402
import google_signin  # noqa: E402
import log  # noqa: E402

gc.FILE = FOLDER / "calendar.json"
written = []
log.write = written.append
google_signin.token = lambda now: "t"
google_signin.signed_in = lambda: True

LONG = "Very long\ninvite " + "x" * 300
NY = timezone(timedelta(hours=-5))
ITEMS = [
    {"summary": "Standup", "start": {"dateTime": "2026-12-11T15:00:00+00:00"}, "end": {"dateTime": "2026-12-11T15:30:00+00:00"},
     "location": "Room 4"},
    {"summary": "Trip", "start": {"date": "2026-12-11"}, "end": {"date": "2026-12-14"}},
    {"summary": "Late call", "start": {"dateTime": "2026-12-11T23:00:00+00:00"}, "end": {"dateTime": "2026-12-12T01:00:00+00:00"}},
    {"summary": "New York", "start": {"dateTime": "2026-12-15T09:00:00-05:00"}, "end": {"dateTime": "2026-12-15T10:00:00-05:00"}},
    {"summary": "Gone", "status": "cancelled", "start": {"dateTime": "2026-12-16T09:00:00+00:00"}},
    {"summary": "Said no", "start": {"dateTime": "2026-12-17T09:00:00+00:00"}, "end": {"dateTime": "2026-12-17T10:00:00+00:00"},
     "attendees": [{"self": True, "responseStatus": "declined"}]},
    {"summary": LONG, "start": {"dateTime": "2026-12-18T09:00:00+00:00"}, "end": {"dateTime": "2026-12-18T10:00:00+00:00"}},
]
fake = {"down": False, "asked": []}


class Google(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        path, _, query = self.path.partition("?")
        params = dict(urllib.parse.parse_qsl(query))
        fake["asked"].append((path, params))
        if path == "/users/me/calendarList":
            body = {"items": [{"id": "umar@example.com", "primary": True, "selected": True, "backgroundColor": "#039be5"},
                              {"id": "hidden@group", "selected": False}]}
        elif path == "/calendars/umar%40example.com/events":
            assert params["singleEvents"] == "true" and params["orderBy"] == "startTime"
            half = len(ITEMS) // 2
            body = {"items": ITEMS[half:]} if params.get("pageToken") == "p2" else {"items": ITEMS[:half], "nextPageToken": "p2"}
        else:
            body = {"items": [{"summary": "Should never be read"}]}
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)


server = HTTPServer(("127.0.0.1", 0), Google)
threading.Thread(target=server.serve_forever, daemon=True).start()
gc.API = f"http://127.0.0.1:{server.server_address[1]}"


def at(text):
    return datetime.fromisoformat(text).astimezone().replace(tzinfo=None)


# Reading: both pages, only ticked calendars, no cancelled or declined ones, times in this PC's time
got = gc.read(date(2026, 12, 1), date(2027, 1, 1), 0)
titles = [one.title for one in got]
assert "Gone" not in titles and "Said no" not in titles and "Should never be read" not in titles, titles
assert {"Standup", "Trip", "Late call", "New York"} <= set(titles), titles
assert not any(path.startswith("/calendars/hidden") for path, _ in fake["asked"])
ny = next(one for one in got if one.title == "New York")
assert ny.start == at("2026-12-15T09:00:00-05:00") and not ny.all_day
trip = next(one for one in got if one.title == "Trip")
assert trip.all_day and trip.start == datetime(2026, 12, 11) and trip.end - trip.start == timedelta(days=3)
long = next(one for one in got if one.title.startswith("Very long"))
assert "\n" not in long.title
assert next(one for one in got if one.title == "Standup").place == "Room 4"
assert gc.primary() == "umar@example.com"
assert gc.months_around(date(2026, 12, 11)) == (date(2026, 11, 1), date(2027, 2, 1))
assert gc.months_around(date(2027, 1, 5)) == (date(2026, 12, 1), date(2027, 3, 1))

# The saved copy: the same after loading; a broken or older one is ignored
gc.events, gc.read_at = got, 1234.0
gc.save()
gc.events, gc.read_at, gc.mine = [], 0.0, ""
gc.load()
assert [one.title for one in gc.events] == titles and gc.read_at == 1234.0 and gc.mine == "umar@example.com"
for broken in ("not json", json.dumps({"events": [{"title": "x"}]}), json.dumps([1, 2])):
    gc.FILE.write_text(broken, encoding="utf-8")
    gc.load()  # no crash, keeps what it had
assert [one.title for one in gc.events] == titles

# Problems: signed out and offline, each in her log once; events kept
real_read = gc.read


def signed_out(*_):
    raise google_signin.SignedOut()


def offline(*_):
    raise urllib.error.URLError("no internet")


gc.read = signed_out
assert not gc.round_(0) and not gc.round_(0) and gc.problem == "signed out"
gc.read = offline
assert not gc.round_(0) and not gc.round_(0) and gc.problem == "offline" and gc.events
assert len(written) == 2, written
gc.read = real_read
assert gc.round_(0) and gc.problem == "" and gc.read_at > 0
gc.want(date(2027, 6, 1))
assert date(2027, 6, 1) in gc.wanted
gc.round_(0)
assert date(2027, 6, 1) in gc.extra and not gc.wanted
assert not any(word in " ".join(written) for word in ("Standup", "Trip", "Room 4", "Late call"))

# A far month that can't be read isn't tried again and again
gc.read = offline
gc.want(date(2027, 8, 1))
gc.round_(0)
assert date(2027, 8, 1) not in gc.wanted
gc.read = real_read
# A far month that is now in the usual range isn't shown twice
gc.extra[gc.months_around(date.today())[0]] = [gc.Event("Twice", datetime(2026, 1, 1), datetime(2026, 1, 1, 1), False, "", "")]
assert "Twice" not in [one.title for one in gc.everything()]
gc.round_(0)
assert gc.months_around(date.today())[0] not in gc.extra
# Signing in again reads at once; signing out forgets his events and email
gc.problem = "signed out"
gc.signed_in_again()
assert gc.fresh and gc.problem == ""
gc.save()
gc.forget()
assert gc.events == [] and gc.mine == "" and gc.read_at == 0 and not gc.FILE.exists()
# soon() never stops her frame loop
gc.events = [gc.Event("Bad", "not a time", "x", False, "", "")]
assert gc.soon(datetime(2026, 12, 11, 14)) is None

# Routine: a repeating event with no guests; a repeating meeting with guests or a call link isn't
assert gc.is_routine({"recurringEventId": "x"}) and gc.is_routine({"recurringEventId": "x", "attendees": [{"self": True}]})
assert not gc.is_routine({"recurringEventId": "x", "attendees": [{"self": True}, {"email": "boss@example.com"}]})
assert not gc.is_routine({"recurringEventId": "x", "hangoutLink": "https://meet.google.com/x"})
assert not gc.is_routine({"summary": "Dentist"})  # once: not routine
assert gc.parse({"summary": "Work", "recurringEventId": "x", "start": {"dateTime": "2026-12-11T09:00:00+00:00"},
                 "end": {"dateTime": "2026-12-11T10:00:00+00:00"}}, "").routine
gc.events = [gc.Event("Workout", datetime(2026, 12, 11, 15), datetime(2026, 12, 11, 16), False, "", "", True)]
gc.save()
gc.events = []
gc.load()
assert gc.events[0].routine  # kept in calendar.json

# ---------- Days, soon, and her note ----------
gc.extra.clear()
standup = gc.Event("Standup", datetime(2026, 12, 11, 15), datetime(2026, 12, 11, 16), False, "", "")
morning = gc.Event("Morning", datetime(2026, 12, 11, 9), datetime(2026, 12, 11, 10), False, "", "")
late = gc.Event("Late call", datetime(2026, 12, 11, 23), datetime(2026, 12, 12, 1), False, "", "")
trip = gc.Event("Trip", datetime(2026, 12, 11), datetime(2026, 12, 13), True, "", "")
huge = gc.Event("Very long invite " + "x" * 300, datetime(2026, 12, 18, 9), datetime(2026, 12, 18, 10), False, "", "")
gc.events = [morning, standup, late, trip, huge]
now = datetime(2026, 12, 11, 14, 0)
assert [one.title for one in gc.on(date(2026, 12, 11), now)] == ["Trip", "Standup", "Late call"]  # 9:00 is over
assert [one.title for one in gc.on(date(2026, 12, 12), now)] == ["Trip", "Late call"]  # past midnight
assert gc.busy_days(date(2026, 12, 1), date(2026, 12, 31)) == {date(2026, 12, 11), date(2026, 12, 12), date(2026, 12, 18)}
assert gc.soon(datetime(2026, 12, 11, 14, 52)) == ("Standup", "8 min")
assert gc.soon(datetime(2026, 12, 11, 14, 52, 30)) == ("Standup", "8 min")  # rounded up
assert gc.soon(datetime(2026, 12, 11, 15, 3)) == ("Standup", "now")
assert gc.soon(datetime(2026, 12, 11, 15, 6)) is None
assert gc.soon(datetime(2026, 12, 10, 23, 55)) is None  # all-day ones never
assert gc.line("what do I have today?", now) == "Google Calendar: today all day Trip, 15:00 Standup, 23:00 Late call.", \
    gc.line("what do I have today?", now)
assert gc.line("what are my plans?", now) == ("Google Calendar: today all day Trip, 15:00 Standup, 23:00 Late call; "
                                              "tomorrow all day Trip, until 01:00 Late call."), gc.line("what are my plans?", now)
assert gc.line("how are you", now) == ""
assert gc.line("am I free at 3?", now).startswith("Google Calendar: today")
assert gc.line("when is my next meeting?", now).startswith("Google Calendar: today")
assert gc.line("tell me a joke", now) == ""
friday = gc.line("what's on my calendar on Friday the 18th?", now)
assert friday.startswith("Google Calendar: on Friday 18 December 09:00 Very long invite") and friday.endswith("….") \
    and len(friday) < 120, friday
assert gc.line("what do I have on the 20th?", now) == "Google Calendar: nothing on Sunday 20 December."
assert gc.line("what's on my schedule today?", datetime(2026, 12, 11, 15, 10)).startswith(
    "Google Calendar: today all day Trip, now (until 16:00) Standup")
gc.events = [gc.Event(f"Thing {n}", datetime(2026, 12, 11, 15, n), datetime(2026, 12, 11, 16), False, "", "") for n in range(11)]
assert gc.line("what do I have today?", now).endswith("Thing 7; and 3 more."), gc.line("what do I have today?", now)
gc.events = []
assert gc.line("any plans tomorrow?", now) == "Google Calendar: nothing on Saturday 12 December." or \
    gc.line("any plans tomorrow?", now) == "Google Calendar: nothing tomorrow.", gc.line("any plans tomorrow?", now)

# His routine stays quiet: no dot, nothing next to her eyes, not in her note unless he names it
work = gc.Event("Work", datetime(2026, 12, 11, 15), datetime(2026, 12, 11, 16), False, "", "", True)
gym = gc.Event("Workout", datetime(2026, 12, 11, 18), datetime(2026, 12, 11, 19), False, "", "", True)
call = gc.Event("Call with Ali", datetime(2026, 12, 11, 16), datetime(2026, 12, 11, 17), False, "", "")
gc.events = [work, gym, call]
assert gc.busy_days(date(2026, 12, 1), date(2026, 12, 31)) == {date(2026, 12, 11)}
gc.events = [work, gym]
assert gc.busy_days(date(2026, 12, 1), date(2026, 12, 31)) == set()
assert gc.soon(datetime(2026, 12, 11, 14, 52)) is None
gc.events = [work, gym, call]
assert gc.line("what do I have today?", now) == "Google Calendar: today 16:00 Call with Ali.", gc.line("what do I have today?", now)
assert gc.line("when is my workout?", now) == "Google Calendar: today 16:00 Call with Ali, 18:00 Workout.", gc.line("when is my workout?", now)
assert "15:00 Work" in gc.line("what's my routine today?", now)

# Her note: the line only with the calendar switched on
import feelings  # noqa: E402
gc.events = [standup]
real_line = gc.line
gc.line = lambda text, now: "Google Calendar: today 15:00 Standup." if "schedule" in text else ""
assert "Google Calendar: today 15:00 Standup." in feelings.note("what's on my schedule?")
assert "Google Calendar" not in feelings.note("how are you?")
settings.values["calendar"] = False
assert "Google Calendar" not in feelings.note("what's on my schedule?")
settings.values["calendar"] = True
server.shutdown()
print("google calendar: all good")
