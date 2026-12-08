"""Keeps chats, memories and voices with the right person. people.py finds out who is talking.

Everything here runs in the same thread as her answers. What you do under People in her settings waits until she is done."""

import copy

import brain
import feelings
import memory
import people
import settings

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
    before = people.who
    if name := people.find_name(brain.last_words(), text, brain.question):
        people.call(name, typed, bool(people.CORRECTS.search(text)))
    if people.who == before:
        return ""
    if memory.stranger(settings.values["owner"]):  # the first one with a name
        settings.values["owner"] = people.who
        settings.save()
    memory.meet(people.who)
    settle()
    return people.who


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
        if owner in names:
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
        if name in people.strangers:  # the owner got a name, and maybe she knows the voice already
            people.strangers[name]["promised"] = value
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
