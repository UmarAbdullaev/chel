"""Keeps chats, memories and voices with the right person. people.py finds out who is talking.

Everything here runs in the same thread as her answers. What you do under People in her settings waits until she is done."""

import copy
import time

import brain
import feelings
import memory
import people
import settings

SOON = 10 * 60  # seconds after she learned a name. Until then, typing "no, I'm Bob" corrects it. After that she asks, because it can be someone else

# What she says then, word for word. The AI made something else of it too often. {0} is the name she knows, {1} the new one.
WHICH = "Did I get your name wrong, {0}, or are you someone new?"

# The hidden question about their answer.
ANSWER = """Chel, an AI assistant, thought the user is called {0}, but they said {1}. She asked: "Did I get your name wrong, {0}, or are you someone new?" What does the user answer?

new: they are another person than {0}.
wrong: they are the same person, and {1} is their right name.
unclear: anything else, also only "yes" or "no".

Examples:
"someone new" -> new
"i'm a friend of {0}" -> new
"{0} went out" -> new
"the second" -> new
"we never met" -> new
"you got it wrong" -> wrong
"wrong name" -> wrong
"it's still me" -> wrong
"my name was never {0}" -> wrong
"the first one" -> wrong
"yes" -> unclear
"what's the weather" -> unclear"""

learned = {}  # name: when she learned it. Only since she was started
unsure = None  # what she has to ask, or just asked: (the name she knows, the new one, when)
undo = None  # how the people were before your last change, see change()


def everyone():
    """The names of everyone she knows. The owner is first."""
    owner = settings.values["owner"]
    names = {name for name in [*memory.everyone, *people.voices] if name != owner and not memory.stranger(name)}
    return [owner, *sorted(names, key=str.casefold)]


def load():
    """Remember everyone. If there is nothing about the owner in any file, she starts with nobody."""
    facts, chats, voices = memory.read(memory.FACTS), memory.read(memory.CHAT), memory.read(people.VOICES)
    there = chats.get("people")
    if not (settings.values["owner"] in {*facts, *voices, *(there if type(there) is dict else {})} or "user" in facts or "chat" in chats):
        settings.values["owner"] = settings.NOBODY
        settings.save()
    people.load()
    brain.load()


def settle():
    """Use the chat and the memories of who is talking, and move what turned out to be someone else's."""
    for before, name, what in people.moves:
        if what is None and before == settings.values["owner"]:  # the owner has another name now
            settings.values["owner"] = name
            settings.save()
        memory.move(before, name, what)
        brain.move(before, name, everything=what is None)
        feelings.move(before, name)
    people.moves.clear()
    for name in [name for name in {*memory.everyone, *brain.chats} if memory.passing(name) and name not in (*people.strangers, people.who)]:
        memory.forget(name)
        brain.forget_person(name)
    brain.turn_to(people.who, people.run)


def introduce(text, typed):
    """Find out if they say who they are. Returns the name if she thought it was someone else, or ""."""
    global unsure
    before, there = people.who, everyone()
    asked, unsure = unsure, None
    if asked and asked[0] == before and time.monotonic() - asked[2] < people.GONE:
        if brain.question(ANSWER.format(*asked), f'The user said: "{text}"', memory.shape(answer={"enum": ["new", "wrong", "unclear"]}))["answer"] == "wrong":
            return correct(before, asked[1])
        if typed or not people.voice():  # otherwise she hears that it is still the same person
            people.call(asked[1], typed=True, exact=True)  # also if it is unclear, because then nothing of the other one changes
    elif (alone := not people.on()) and not memory.stranger(before) and not people.CORRECTS.search(text):
        pass  # without voices, a name only names the owner: the first time, or as a correction. "I'm Batman" does nothing
    elif name := people.find_name(brain.last_words(), text, brain.question):
        exact = people.is_exact(text, typed)
        name = people.real_name(name, exact)
        if alone and not memory.stranger(before):  # "no, my name is Ali" renames the owner
            return correct(before, name) if name != before and name not in everyone() else ""
        if typed and people.FIXES.search(text) and not memory.stranger(before) and name != before:
            if nothing_about(before) or name not in there and time.monotonic() - learned.get(before, -SOON) < SOON:
                return correct(before, name)
            if name not in there:
                unsure = before, name, time.monotonic()
                return ""
        people.call(name, typed, bool(people.CORRECTS.search(text)), exact)
    if people.who == before:
        return ""
    if people.who not in there:
        learned[people.who] = time.monotonic()
    if memory.stranger(settings.values["owner"]):  # the first one with a name
        settings.values["owner"] = people.who
        settings.save()
    memory.meet(people.who)
    settle()
    return people.who


def correct(before, name):
    """It is the same person, but this is the right name."""
    rename(before, name)
    learned[name] = time.monotonic()
    done()
    return people.who


def nothing_about(name):
    """Is there no voice and no memory of this person? Then it was only a misheard name."""
    one = memory.of(name)
    return name not in people.voices and not (one["facts"] or one["old"] or one["coming"])


def which():
    """What she has to say because she isn't sure who this is, or ""."""
    return WHICH.format(*unsure) if unsure else ""


def forget(name):
    """They want to be forgotten. Of the owner, only the voice is deleted: the rest is under Memories."""
    people.forget(name)
    owner = name == settings.values["owner"]
    if owner and not memory.stranger(name):
        return
    memory.forget(name)
    brain.forget_person(name)
    feelings.move(name, "?")
    memory.save_chats(brain.chats)
    for id in [id for id, one in people.strangers.items() if name in (id, one["promised"])]:
        del people.strangers[id]
    people.turn_to(people.new_stranger(id=name if owner else ""))
    people.strangers[people.who]["asked"] = True  # don't ask for the name right away
    brain.person = None  # so that turn_to() takes the new chat
    settle()


# ---------- What you do under People in her settings ----------

def copy_of(names):
    return {name: copy.deepcopy((people.voices.get(name), memory.everyone.get(name), brain.chats.get(name),
                                 [one for one in memory.unchecked if one["who"] == name])) for name in names}


def change(what, name, value=""):
    """"rename": value is the new name. If she knows someone with that name, they become one person.
    "own": this person is the owner now. "delete": forget this person. "delete voice": value is the id of the example. "undo": go back to before the last change. "keep": from now on that is not possible any more."""
    global undo
    if what in ("undo", "keep"):
        if undo and what == "undo":
            put_back(*undo)
        undo = None
        return
    value, owner = value.strip(), settings.values["owner"]
    if name not in everyone() or what == "rename" and (value in ("", name) or memory.stranger(value)) or what == "delete" and name == owner:
        return
    if what == "rename":
        value = next((one for one in everyone() if one != name and one.casefold() == value.casefold()), value)
    names = {name, value} if what == "rename" else {name}
    undo = copy_of(names), owner, people.who, feelings.saved["who"]
    if what == "rename":
        rename(name, value)
    elif what == "own":
        if not memory.stranger(name):
            settings.values["owner"] = name
            settings.save()
    elif what == "delete":
        people.forget(name)
        memory.forget(name)
        brain.forget_person(name)
        people.who = owner if people.who == name else people.who
    else:
        people.voices[name] = [one for one in people.voices.get(name, []) if one["id"] != value]
        if not people.voices[name]:
            del people.voices[name]
        people.save()
    done()


def rename(name, value):
    """If she knows someone with the new name, they become one person."""
    if settings.values["owner"] in (name, value):
        settings.values["owner"] = value
        settings.save()
    if name in people.voices:
        people.voices[value] = people.voices.get(value, []) + people.voices.pop(name)
        people.save()
    memory.move(name, value)
    brain.move(name, value, everything=True)
    feelings.move(name, value)
    memory.meet(value)
    people.who = value if people.who == name else people.who
    for id, one in people.strangers.items():  # maybe she has heard a bit of the voice already
        if name in (id, one["promised"]):
            one["promised"] = value


def put_back(before, owner, who, upset_by):
    settings.values["owner"] = owner
    settings.save()
    for name, (voices, known, chat, unchecked) in before.items():
        people.voices.pop(name, None)
        memory.forget(name)
        brain.forget_person(name)
        if voices:
            people.voices[name] = voices
        if known:
            memory.everyone[name] = known
        if chat is not None:
            brain.chats[name] = chat
        memory.unchecked.extend(unchecked)
    people.who, feelings.saved["who"] = who, upset_by
    people.save()
    memory.save_facts()
    done()


def done():
    """Nobody is recognized by an example that may be gone now."""
    people.talking = None
    for id in [id for id, one in people.strangers.items() if one["promised"] and one["promised"] not in everyone()]:
        del people.strangers[id]
    brain.person = None  # so that turn_to() takes the new chat
    settle()
    memory.save_chats(brain.chats)
