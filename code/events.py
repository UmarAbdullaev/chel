"""What is coming up for you, like "job interview, Thursday". She asks about it when you come back.

The AI only finds the event and the words you used for the day. Python does the dates, because the AI is bad at counting days.
memory.py saves the events, together with the facts."""

import re
from datetime import date, timedelta

AWAY = 4  # hours without a message from you. After that she may bring up an event with your next message
KEEP = 3  # days an event is kept after it is over
NO_DAY = 14  # days an event is kept if you didn't say when it is
ASK_AFTER = 2  # days until she asks about an event without a day
LIMIT = 20  # how many events she knows at once. The oldest go first

# The hidden question about your message, when it could be about an event.
QUESTION = """Does the user tell Chel, their AI assistant, about an event or a plan of theirs that a friend would ask about afterwards?

no: questions, how they feel, what they are doing right now, food, weather, small things that are over in an hour, and everything that already happened a while ago.
yes: an exam, a trip, a visit, a birthday, an appointment, a deadline, or something they are waiting for.
over: an event is cancelled, or it is done and they tell how it was.

what: the event in a few words, with the names, without the day.
when: the words they used for the day. Copy them. Empty if they said none.

Examples:
"i'm so tired today" -> no
"i'm eating soup" -> no
"i'm going to bed" -> no
"what do i have on friday" -> no
"what is there to do on sunday" -> no
"will it rain tomorrow" -> no
"i'll clean my desk tomorrow maybe" -> no
"i have a meeting with Ann on monday" -> yes, "meeting with Ann", "monday"
"tomorrow i fly to rome, what should i pack" -> yes, "flight to Rome", "tomorrow"
"it's my dad's birthday in two weeks" -> yes, "dad's birthday", "in two weeks"
"still waiting for my exam results" -> yes, "exam results", ""
"the meeting is on tuesday now" -> yes, "meeting", "tuesday"
"the meeting with Ann is cancelled" -> over, "meeting with Ann", ""
"i'm not flying to rome after all" -> over, "flight to Rome", ""
"the exam went well" -> over, "exam", ""
"""

# The second one, if she already knows some events.
COMPARE = """Chel has a list of events of the user. Is this event one of them? Give its number, or 0 if it is a different one.

Examples, with the list "1. meeting with Ann 2. flight to Rome":
"meeting" -> 1
"trip to Rome" -> 2
"meeting with Bob" -> 0
"dentist" -> 0"""

# What she gets to read in front of your message. The first two are for when you come back, the last one for when you talk about it.
BEFORE = "The user told you about this: {what}. It is {when}. Answer them, and also mention it."
AFTER = "The user told you about this: {what}. It was {when}. Answer them, and also ask how it went."
WAITING = "The user told you about this {days} days ago: {what}. Answer them, and also ask if there is any news."
KNOWN = "The user told you about: {events}."
NONE_KNOWN = "The user hasn't told you about any plans{}. Don't make any up."  # without it, "what plans do we have today?" got "we just had some fun"

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
NUMBERS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
# You ask what your plans are
PLANS = re.compile(r"coming up|my (plans?|schedule|week|calendar)|what do (i|we) have|do (i|we) have (any|some|plans|anything)|have (i|we) got|planned|remind me"
                   r"|\b(what|any|the|our)( \w+)? plans?\b|\bschedule\b|\bagenda\b|\bcalendar\b")
# These don't tell which event it is
EMPTY = set("the and for with from about that this his her their our your you are was have has had get got going goes waiting wait waits new day "
            "time what when how who why not now just".split())


# ---------- Days ----------

def find_day(text, today):
    """The first and the last day these words mean, or None. today: when they were said."""
    text = text.lower()
    monday = today - timedelta(today.weekday())

    def one(day):
        return day, day

    if "day after tomorrow" in text:
        return one(today + timedelta(2))
    if re.search(r"\btomorrow\b", text):
        return one(today + timedelta(1))
    if re.search(r"\b(today|tonight|this (morning|afternoon|evening))\b", text):
        return one(today)
    if found := re.search(r"\bin (\d{1,3}|" + "|".join(NUMBERS) + r") (day|week|month)s?\b", text):
        number = NUMBERS.get(found[1]) or int(found[1])
        return one(today + timedelta(number * {"day": 1, "week": 7, "month": 30}[found[2]]))
    names = "|".join(MONTHS)
    if found := re.search(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?(?: of)? ({names})\b", text):
        return coming(int(found[1]), MONTHS.index(found[2]) + 1, today)
    if found := re.search(rf"\b({names}) (?:the )?(\d{{1,2}})(?:st|nd|rd|th)?\b", text):
        return coming(int(found[2]), MONTHS.index(found[1]) + 1, today)
    if found := re.search(r"\bthe (\d{1,2})(?:st|nd|rd|th)\b", text):
        return coming(int(found[1]), None, today)
    if found := re.search(r"\b(last |next )?weekend\b", text):
        if found[1] == "last ":
            return None
        saturday = monday + timedelta(12 if found[1] else 5)
        return saturday, saturday + timedelta(1)
    if found := re.search(r"\b(last |next )?(" + "|".join(DAYS) + r")\b", text):
        if found[1] == "last ":
            return None
        day = DAYS.index(found[2])
        if found[1] or "next week" in text:
            return one(monday + timedelta(7 + day))
        return one(today + timedelta((day - today.weekday()) % 7))
    if "next week" in text:
        return monday + timedelta(7), monday + timedelta(13)
    if "this week" in text:
        return today, monday + timedelta(6)
    return None


def coming(day, month, today):
    """The next time it is this day of the month."""
    for add in range(13):
        years, at = divmod(today.month - 1 + add, 12)
        if month in (None, at + 1):
            try:
                found = date(today.year + years, at + 1, day)
            except ValueError:  # like 31 June
                continue
            if found >= today:
                return found, found
    return None


def days(event):
    """The first and the last day of an event, or None."""
    return (date.fromisoformat(event["from"]), date.fromisoformat(event["to"])) if event["from"] else None


def when(event, today):
    """When it is, in words, seen from today."""
    if not days(event):
        return "on a day they didn't say"
    first, last = days(event)
    if first != last:
        if first <= today <= last:
            return "right now, these days"
        return f"from {first:%A} {first.day} to {last:%A} {last.day} {last:%B}"
    away = (first - today).days
    if away in (-1, 0, 1):
        return ("yesterday", "today", "tomorrow")[away + 1]
    return f"in {away} days, on {first:%A}, {first.day} {first:%B}" if away > 0 else f"{-away} days ago, on {first:%A}"


def short(event):
    """The same for the window, like "Thu 10 Dec"."""
    return f"{days(event)[0]:%a} {days(event)[0].day} {days(event)[0]:%b}" if days(event) else "no day"


def good(event):
    """Is this an event from the file that can be used?"""
    try:
        days(event)
        date.fromisoformat(event["added"][:10])
        return type(event["what"]) is str and bool(event["what"].strip()) and type(event["told"]) is list and bool(event["from"]) == bool(event["to"])
    except (TypeError, KeyError, ValueError):
        return False


def over(event, today):
    """Is it so long ago that she can forget it?"""
    if days(event):
        return (today - days(event)[1]).days > KEEP
    return (today - date.fromisoformat(event["added"][:10])).days > NO_DAY


# ---------- Finding them in your messages ----------

def words(text):
    """The words that tell what it is about. Only the first letters, so "interviews" is also "interview"."""
    return {word[:6].rstrip("s") for word in re.findall(r"\w{3,}", re.sub(r"['’]s\b", "", text.lower())) if word not in EMPTY}


def worth_asking(kind, text, events, today):
    """Could this message be about an event? kind: what memory.py found out about it."""
    return kind != "joke" and (kind == "now" or bool(find_day(text, today)) or any(words(text) & words(one["what"]) for one in events))


def look(message, events, ask, shape):
    """Look for an event in one message, and change the list. ask and shape: see memory.py. Returns what happened, as a list of texts."""
    said = f'The user said: "{message["text"]}"'
    details = {"what": {"type": "string", "minLength": 2, "maxLength": 80}, "when": {"type": "string", "maxLength": 40}}
    found = ask(QUESTION, (f'Chel said: "{message["before"]}"\n' if message["before"] else "") + said,
                {"anyOf": [shape(answer={"const": "no"}), shape(answer={"enum": ["yes", "over"]}, **details)]})
    if found["answer"] == "no" or not found["what"].strip():
        return []
    what, number = found["what"].strip(), 0
    if events:
        known = "The list:\n" + "\n".join(f"{at}. {one['what']}" for at, one in enumerate(events, 1))
        number = ask(COMPARE, f'{known}\n\n{said}\nThe event: "{what}"', shape(number={"enum": list(range(len(events) + 1))}))["number"]
    if found["answer"] == "over":
        return [f"event is over: {events.pop(number - 1)['what']}"] if number else []
    today = date.fromisoformat(message["time"][:10])
    day = find_day(found["when"], today)
    first, last = (one.isoformat() for one in day) if day else ("", "")
    if number:
        one = events[number - 1]
        if not day or (one["from"], one["to"]) == (first, last):
            return []
        events[number - 1] = {**one, "from": first, "to": last, "told": []}
        return [f"event moved: {one['what']}, {short(events[number - 1])}"]
    events.append({"what": what, "from": first, "to": last, "added": message["time"], "told": [], "voice": message.get("voice", "")})
    del events[:-LIMIT]
    return [f"new event: {what}, {short(events[-1])}"]


# ---------- Telling her ----------

def remind(text, events, back, today):
    """What she should know about your events for this message, or "". back: you were away for hours.

    When you come back she gets one event, once before it and once after it."""
    about = words(text)
    day = find_day(text, today)
    if day == (today, today):
        day = None  # "how are you today" is not about your plans
    ahead = [one for one in events if not days(one) or days(one)[1] >= today]
    asked = bool(PLANS.search(text.lower()))
    if asked and (asked_day := find_day(text, today)):
        fits = [one for one in ahead if days(one) and days(one)[0] <= asked_day[1] and days(one)[1] >= asked_day[0]]
    elif asked:
        fits = ahead
    else:
        fits = [one for one in events if about & words(one["what"])
                or one in ahead and day and days(one) and days(one)[0] <= day[1] and days(one)[1] >= day[0]]
    if fits:
        for one in fits:  # you already talk about it, so she doesn't have to bring it up
            part = "after" if one not in ahead else "before"
            if days(one) and (days(one)[0] - today).days <= 1 and part not in one["told"]:
                one["told"].append(part)
        return KNOWN.format(events="; ".join(f"{one['what']}, {when(one, today)}" for one in fits[:5]))
    if asked:
        return NONE_KNOWN.format(" for then" if asked_day else "")
    if not back:
        return ""
    for one in sorted(events, key=lambda one: one["from"] or "9"):
        if days(one):
            first, last = days(one)
            part = "after" if last < today else "before" if (first - today).days <= 1 else ""
        else:
            part = "after" if (today - date.fromisoformat(one["added"][:10])).days >= ASK_AFTER else ""
        if part and part not in one["told"]:
            one["told"].append(part)
            text = {"before": BEFORE, "after": AFTER}[part] if days(one) else WAITING
            return text.format(what=one["what"], when=when(one, today), days=(today - date.fromisoformat(one["added"][:10])).days)
    return ""
