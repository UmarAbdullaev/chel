"""What she remembers after a restart: the recent chat word for word, facts about you, and what is coming up for you.

Everyone she knows has their own, so she doesn't tell them to someone else. people.py says who is talking.
The facts and events are in memory.json. You can change them in her settings, or in the file while she is closed. The chats are in chat.json, together with the
messages she hasn't looked through for facts yet. Delete a file while she is closed to make her forget what is in it."""

import json
import os
import re
import threading
import time
from datetime import date
from pathlib import Path

import events
import settings

FACTS = Path(__file__).parents[1] / "memory.json"
CHAT = Path(__file__).parents[1] / "chat.json"

LIMIT = 40  # how many facts she knows about one person. When it is full, the least important one becomes an old fact
OLD = 200  # how many old facts are kept in the file. She doesn't read them, but you can move them back
QUIET = 10  # seconds you have to be quiet before she looks for facts in your messages

# This is below her instructions, and then the facts.
NAMED = "You are talking to {}."
NAMELESS = "You don't know the name of who you are talking to."
KNOWN = "What you know about the user, for when it is needed. Most answers don't need it:"

# This is not a fact, because she only gets names from people.py. Otherwise "Lila?" could give you another name.
ONLY_NAME = re.compile(r"(?:(?:is|was) (?:called|named)|(?:(?:the|their|his|her|user's|real|full|first) )*name is)(?! after\b)(?: \S+){1,3}", re.IGNORECASE)

# The first question: is there a fact in this message?
# On 40 messages (10 December), right of 40: 4B 40 instead of 39, 2B 30 instead of 28, LFM3 34 instead of 30. "only ... and tell nothing about
# themselves" in question: the 2B called fewer facts a question ("My sister's name is Malika" still is). The bike and slowly examples:
# before, the 4B made "I sold my car" into "has a car" and "answer me in short sentences" into "always answers in short sentences".
# Worse: without the examples (made-up facts like "name: Alex, age: 24"), a short explanation instead of them, 16 examples (the 4B saved
# "has a dog" for "my dog is a famous astronaut"), "In "kind", write" (the 4B called 9 facts nothing), one "other" for nothing and question,
# and the tool format (the 4B saved "is the king of England", the 2B lost all 14 facts).
KINDS = ["nothing", "question", "now", "joke"]  # these have no facts
SORT = """What kind of message is the user's last message to Chel, their AI assistant?

nothing: greetings, thanks, reactions, opinions about Chel, disagreeing, or anything else.
question: they only ask something or want something done, and tell nothing about themselves. Also a question about a person or a place.
now: how they feel, what they are doing, or what happens today or this week.
joke: not meant seriously, or it can't be true.
lasting: they tell something about themselves that is still true in a few months: name, age, home, job, school, family, friends, pets, health, hobbies, likes, dislikes, big plans, or how Chel should always treat them. Also when the rest of the message is about something else.
forget: they want Chel to forget something about them, or say that it was never true.

facts: only for lasting and forget. A few words each, with the names. Only how it is now, not how it was before. Say each thing once.

Examples:
"hi" -> nothing
"what do you mean" -> nothing
"stop talking about the weather" -> nothing
"forget it" -> nothing
"never mind, forget about that" -> nothing
"what's the weather like in rome" -> question
"do i have a dog" -> question
"write a story about a nurse called Ann" -> question
"i'm so tired today" -> now
"i'm eating soup" -> now
"i have a meeting on monday" -> now
"i'm batman" -> joke
"i ate 900 burgers" -> joke
"maybe i'll buy a boat" -> nothing
"my dog Rex ate my homework" -> lasting: "has a dog called Rex"
"i moved to rome" -> lasting: "lives in Rome"
"it's hot. anyway i live in cairo now, so i need a fan" -> lasting: "lives in Cairo"
"thanks, that helps with my bakery" -> lasting: "has a bakery"
"i don't play chess anymore" -> lasting: "doesn't play chess anymore"
"don't call me boss" -> lasting: "doesn't want to be called boss"
"no, my name is ben" -> lasting: "is called Ben"
"i work as a nurse, and i have two kids" -> lasting: "works as a nurse", "has two kids"
"we gave our cat Kit to a friend" -> lasting: "doesn't have the cat Kit anymore"
"kit died" -> lasting: "Kit died"
"i turned 30 today" -> lasting: "is 30 years old"
"i sold my bike, i walk everywhere now" -> lasting: "has no bike", "walks everywhere"
"please talk to me slowly" -> lasting: "wants Chel to talk slowly"
"titanic is the best movie of all time" -> lasting: "loves the movie Titanic"
Chel said: "What do you do?" "nurse" -> lasting: "works as a nurse"
Chel said: "Any hobbies?" "reading, mostly" -> lasting: "likes reading"
"forget that i like tea" -> forget: "likes tea"
"""

# The second one: is it already in the list?
# With "new: ...", "same: ..." lines, on 40 new facts (10 December): 4B 39 in 0.37s, 2B 24, LFM3 24 and it deleted 9 facts she knew
# ("has a dog called Rex" replaced "has a cat called Luna"). This way: 4B 39 in 0.28s, 2B 26, LFM3 25 and deleted none, it only keeps
# both sometimes. The 4B's one mistake either way: "wants to be called boss" replaced "is called Umar". Worse: copying the fact it is
# about first, two questions (find it, then compare the two: the 4B replaced the sister with the brother).
COMPARE = """Chel has a list of facts about the user. Now there is a new fact. Compare it with the list.

In "answer", write:
"new" if the list says nothing about this yet, or both can be true,
"same" if the list already says this,
"replaces" if a fact in the list is not true any more because of the new one.
In "number", write the number of that fact, for same and replaces.

Examples, with the list "1. lives in Paris 2. has a dog called Rex 3. likes tea 4. is called Tim":
"lives in Rome" -> replaces 1
"lives in France" -> same 1
"has a brother called Tim" -> new
"likes coffee" -> new
"hates milk" -> new
"doesn't like tea anymore" -> replaces 3
"is called Ben" -> replaces 4"""

# Instead of that one, when you want her to forget something.
FORGET = """Chel has a list of facts about the user. The user wants her to forget something, or says that it was never true.
Which fact in the list is it? Give its number, or 0 if it is not in the list or not clear. If in doubt, 0.

Examples, with the list "1. lives in Paris 2. has a dog called Rex 3. likes tea":
"forget that i like tea" -> 3
"i never had a dog" -> 2
"forget where i live" -> 1
"forget my age" -> 0
"forget that" -> 0"""

# The third one: what may go first when the list is full?
LEVELS = ["low", "middle", "high"]
RATE = """How important is this fact about the user for Chel, their AI assistant, to remember?

high: who they are: name, age, where they are from, home, work, what they study or sell, family, close friends, pets, health, languages, or how Chel should treat them.
middle: hobbies, big plans, and things they love or hate.
low: small details, things they own, and habits.

Examples:
"is called Ann" -> high
"is from Peru" -> high
"studies law" -> high
"has a bakery" -> high
"has a son called Max" -> high
"is diabetic" -> high
"doesn't want to be called boss" -> high
"plays chess" -> middle
"wants to buy a house" -> middle
"loves sushi" -> middle
"has a blue umbrella" -> low
"drinks tea at five" -> low
"once met an actor" -> low"""

everyone = {}  # what she knows about each person, see of(). The names of strangers start with "?", and only the owner is saved without a name
# Messages she hasn't looked through yet: {"time": ..., "before": what she had said, "text": ..., "who": ...,
# "voice": the example in people.py it was said with, "run": which time it was that they talked}
unchecked = []
lock = threading.RLock()  # you can change the facts in the window while she looks for new ones
edited = False  # did you change something she has to know at once?


# ---------- The files ----------

def read(file):
    """What is in this file, or {}. A broken file is kept under another name, so nothing in it gets lost."""
    try:
        data = json.loads(file.read_text(encoding="utf-8-sig"))
        if type(data) is dict:
            return data
    except FileNotFoundError:
        return {}
    except ValueError:
        pass
    spare = file.with_name(f"{file.stem}-broken-{time.strftime('%Y%m%d-%H%M%S')}.json")
    os.replace(file, spare)
    print(f"({file.name} has a mistake in it, so she can't read it. It is called {spare.name} now)")
    return {}


def write(file, text):
    """Write it next to the old file first, so a crash never leaves half a file."""
    try:
        new = file.with_name(file.name + ".new")
        new.write_text(text, encoding="utf-8")
        os.replace(new, file)
    except OSError as error:
        print(f"({file.name} could not be saved: {error})")


def clean(one):
    """Fill in what is missing in a fact, so you can just add {"fact": "..."} to the file."""
    if type(one) is str:
        one = {"fact": one}
    if type(one) is not dict or type(one.get("fact")) is not str or not one["fact"].strip():
        return None
    if ONLY_NAME.fullmatch(one["fact"].strip()):
        return None
    one = {"fact": one["fact"], "important": "high", "added": now(), **one}
    if one["important"] not in LEVELS:
        one["important"] = "high"
    if type(one.get("mentioned")) is not str:
        one["mentioned"] = str(one["added"])
    return one


def of(name):
    """What she knows about this person."""
    return everyone.setdefault(name, {
        "facts": [], "old": [],
        "coming": [],  # what is coming up for them, see events.py
        "last": 0.0,  # when they said something for the last time
        "back": False,  # they were away for hours, and she didn't answer them since
    })


def stranger(name):
    """Is this someone without a name?"""
    return name.startswith("?")


def passing(name):
    """Is this a stranger she doesn't save? She does save the owner, also without a name."""
    return stranger(name) and name != settings.values["owner"]


def load():
    """Read what she remembers. Returns the chats, as name: {personality: chat}."""
    owner, data, chats = settings.values["owner"], read(FACTS), {}
    if "user" in data and owner not in data:  # from before she knew people by voice
        data = {owner: data.pop("user"), **data}
    everyone.clear()
    of(owner)
    for name, saved in data.items():
        if type(saved) is not dict or passing(name):
            continue
        one = of(name)
        for kind in ("facts", "old"):
            some = saved.get(kind)
            one[kind] = list(filter(None, map(clean, some if type(some) is list else [])))
        some = saved.get("coming")
        one["coming"] = [event for event in (some if type(some) is list else []) if events.good(event)]
    data = read(CHAT)
    if "chat" in data:  # from before that too
        data["people"] = {owner: data}
    for name, saved in (data["people"] if type(data.get("people")) is dict else {}).items():
        if type(saved) is not dict or passing(name):
            continue
        if type(saved.get("last")) in (int, float):
            of(name)["last"] = float(saved["last"])
        some = saved.get("chats", {"Chel": saved.get("chat")})  # from before she had personalities, there is one chat
        chats[name] = {who: chat for who, chat in (some if type(some) is dict else {}).items() if type(chat) is list and good(chat)}
    waiting = data.get("unchecked")
    unchecked[:] = [{"who": owner, "voice": "", "run": 0, **one} for one in (waiting if type(waiting) is list else [])
                    if type(one) is dict and all(type(one.get(key)) is str for key in ("time", "before", "text"))]
    return chats


def good(chat):
    """Is this a chat the AI can go on with? You and she take turns, and you start."""
    try:
        return all(message["role"] == ("assistant" if at % 2 else "user") and type(message["content"]) is str
                   and (at % 2 == 0 or type(json.loads(message["content"])["say"]) is str)
                   for at, message in enumerate(chat))
    except (TypeError, KeyError, ValueError):
        return False


def save_chats(chats):
    people = {name: {"last": of(name)["last"], "chats": some} for name, some in chats.items() if not passing(name)}
    waiting = [one for one in unchecked if not passing(one["who"])]
    write(CHAT, json.dumps({"unchecked": waiting, "people": people}, indent=1, ensure_ascii=False))


def save_facts():
    def lines(some):
        return "[" + ",".join("\n  " + json.dumps(one, ensure_ascii=False) for one in some) + "\n ]"

    write(FACTS, "{\n" + ",\n".join(
        f' {json.dumps(name, ensure_ascii=False)}: {{"facts": {lines(one["facts"])},\n "old": {lines(one["old"])},\n "coming": {lines(one["coming"])}}}'
        for name, one in list(everyone.items()) if not passing(name)) + "\n}\n")


# ---------- The facts ----------

def now():
    return time.strftime("%Y-%m-%d %H:%M")


def known(name):
    """The name of this person and the facts about them, the way she gets to read them."""
    facts = of(name)["facts"]
    return ("\n\n" + (NAMELESS if stranger(name) else NAMED.format(name))
            + (f"\n\n{KNOWN}\n" + "\n".join("- " + one["fact"] for one in facts[:LIMIT]) if facts else ""))


def gone_long(one):
    return 0 < one["last"] < time.time() - events.AWAY * 3600


def later(name, before, text, voice="", run=0.0):
    """Look for facts in this message when you are quiet. before: what she had said."""
    one = of(name)
    one["back"] = one["back"] or gone_long(one)
    one["last"] = time.time()
    unchecked.append({"time": now(), "before": before, "text": text, "who": name, "voice": voice, "run": run})


def waiting():
    """The next message to look through, or None. A stranger's messages wait until she knows the name."""
    return next((one for one in unchecked if not passing(one["who"])), None)


def remind(name, text):
    """What she should know about this person's events for this message, or ""."""
    one = of(name)
    coming = one["coming"]
    with lock:
        before = json.dumps(coming)
        coming[:] = [event for event in coming if not events.over(event, date.today())]
        note = events.remind(text, coming, one["back"], date.today())
        if json.dumps(coming) != before:
            save_facts()
    one["back"] = False
    return note


def shape(**properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def numbered(some):
    return "The list:\n" + "\n".join(f"{at}. {one['fact']}" for at, one in enumerate(some, 1))


def look(message, ask):
    """Look for facts and events in one message. ask(question, text, shape) asks the AI.

    Returns what happened, as a list of texts. Nothing changes until all questions are answered, so it can be stopped
    at any time with an error in ask()."""
    said = f'The user said: "{message["text"]}"'
    found = ask(SORT, (f'Chel said: "{message["before"]}"\n' if message["before"] else "") + said, {"anyOf": [
        shape(kind={"enum": KINDS}),
        shape(kind={"enum": ["lasting", "forget"]},
              facts={"type": "array", "minItems": 1, "maxItems": 3, "items": {"type": "string", "maxLength": 80}}),
    ]})
    one = of(message["who"])
    facts, old, coming = one["facts"], one["old"], one["coming"]
    with lock:
        start = facts.copy(), old.copy(), coming.copy()
    new, gone, happened = [dict(one) for one in start[0]], [dict(one) for one in start[1]], []
    touched = set()  # the places of the facts that come from this message
    for fact in found.get("facts", []):
        fact = fact.strip()
        if not fact or found["kind"] == "lasting" and ONLY_NAME.fullmatch(fact):
            continue
        about = f'\n\n{said}\nThe new fact: "{fact}"'
        if found["kind"] == "forget":
            for some in (new, gone):
                if some and (number := ask(FORGET, numbered(some) + f'\n\n{said}\nTo forget: "{fact}"',
                                           shape(number={"enum": list(range(len(some) + 1))}))["number"]):
                    happened.append(f"forgot: {some.pop(number - 1)['fact']}")
                    break
            continue
        if any(new[at].get("before", "").lower() == fact.lower() for at in touched):
            continue  # this message just replaced it
        if at := next((at for at, one in enumerate(new, 1) if one["fact"].lower() == fact.lower()), 0):
            new[at - 1]["mentioned"] = message["time"]
            continue
        answer = ask(COMPARE, numbered(new) + about, {"anyOf": [
            shape(answer={"const": "new"}),
            shape(answer={"enum": ["same", "replaces"]}, number={"enum": list(range(1, len(new) + 1))}),
        ]}) if new else {"answer": "new"}
        if answer["answer"] == "same":
            new[answer["number"] - 1]["mentioned"] = message["time"]
            continue
        one = {"fact": fact, "important": ask(RATE, f'"{fact}"', shape(important={"enum": LEVELS}))["important"],
               "added": message["time"], "mentioned": message["time"], "voice": message["voice"]}
        at = answer.get("number", 0) - 1
        if answer["answer"] == "replaces" and at not in touched:  # two facts from one message don't replace each other
            touched.add(at)
            one.update(added=new[at]["added"], changed=message["time"], before=new[at]["fact"])
            new[at] = one
            happened.append(f"changed: {one['before']} -> {fact}")
        else:
            touched.add(len(new))
            new.append(one)
            happened.append(f"new: {fact} ({one['important']})")
    ahead = [dict(one) for one in start[2]]
    if events.worth_asking(found["kind"], message["text"], ahead, date.fromisoformat(message["time"][:10])):
        happened += events.look(message, ahead, ask, shape)
    happened += [f"no room for: {one['fact']}" for one in make_room(new, gone)]
    with lock:
        if (facts, old, coming) == start:
            if (new, gone, ahead) != start:
                facts[:], old[:], coming[:] = new, gone[-OLD:], ahead
                save_facts()
            return happened
    return look(message, ask)  # you changed the facts meanwhile, so compare again


def make_room(new, gone):
    """If there are too many facts, the least important ones become old. Returns those."""
    dropped = []
    while len(new) > LIMIT:
        least = min(new, key=lambda one: (LEVELS.index(one["important"]), one["mentioned"]))
        new.remove(least)
        dropped.append(least)
    gone += dropped
    return dropped


# ---------- Whose they are ----------

def meet(name):
    """She just learned this name."""
    with lock:
        of(name)
        save_facts()


def move(before, name, what=None):
    """Give what is from one person to another one.

    what: ("voice", an example in people.py) or ("run", one time that they talked). Without it, everything moves."""
    with lock:
        mine, theirs = of(before), of(name)
        for kind in ("facts", "old", "coming"):
            for one in mine[kind].copy():
                if what and one.get(what[0]) != what[1]:
                    continue
                mine[kind].remove(one)
                if kind == "coming" or find(name, one["fact"])[0] is None:
                    theirs[kind].append(one)
        for one in unchecked:
            if one["who"] == before and (not what or one[what[0]] == what[1]):
                one["who"] = name
        if not what:
            theirs["back"] = mine["back"] or theirs["back"] or gone_long(theirs)
            theirs["last"] = max(mine["last"], theirs["last"])
            del everyone[before]
        make_room(theirs["facts"], theirs["old"])
        del theirs["old"][:-OLD], theirs["coming"][:-events.LIMIT]
        save_facts()


def forget(name):
    """Delete everything about this person."""
    with lock:
        everyone.pop(name, None)
        unchecked[:] = [one for one in unchecked if one["who"] != name]
        if not passing(name):
            save_facts()


# ---------- What you do in the window ----------

def find(name, fact):
    """The list this fact is in, and its place there."""
    return next(((some, at) for some in (of(name)["facts"], of(name)["old"]) for at, one in enumerate(some) if one["fact"] == fact), (None, 0))


def change_event(name, one, keep):
    """Delete an event, or put it back."""
    with lock:
        coming = of(name)["coming"]
        if keep and one not in coming:
            coming.append(one)
        elif not keep and one in coming:
            coming.remove(one)
        save_facts()


def change(name, what, fact, value=None):
    """Change the facts about someone yourself. Returns False if that is not possible.

    "add": a new one, or put back the one in value. "edit": value is the new text. "rate": value is one of LEVELS.
    "delete": it is really gone. "back": an old one is used again."""
    global edited
    with lock:
        facts, old = of(name)["facts"], of(name)["old"]
        some, at = find(name, fact)
        if what == "add":
            if some or not (one := value or clean({"fact": fact})):
                return False
            facts.append(one)
        elif some is None:
            return False
        elif what == "edit":
            if not clean(value) or find(name, value)[0] is not None:
                return False
            some[at] = {**some[at], "fact": value, "before": fact, "changed": now(), "mentioned": now()}
        elif what == "rate":
            some[at] = {**some[at], "important": value}
        elif what == "delete":
            del some[at]
        elif what == "back":
            facts.append({**some.pop(at), "mentioned": now()})
        make_room(facts, old)
        save_facts()
        edited = edited or what != "rate"
        return True
