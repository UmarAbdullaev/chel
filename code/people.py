"""Knows who is talking to her, by their voice. Runs on the processor, and takes about 0.03 seconds per sentence.

She gets to know new people by herself: after a few sentences she asks for the name. company.py then gives everyone their
own chat and memories. Her settings show everyone she knows, under People.

The model turns speech into a voiceprint: 192 numbers that are alike for the same voice. The voiceprints are in voices.json,
not the recordings. They can't be turned back into words. Delete the file while she is closed to make her forget all voices.

The model is CAM++, see parts.py.
Needs: pip install sherpa-onnx numpy"""

import json
import re
import time
import uuid
from pathlib import Path

import numpy as np

import log
import memory
import personality
import settings

MODEL = Path(__file__).parents[1] / "models" / "campplus" / "campplus.onnx"
VOICES = Path(__file__).parents[1] / "voices.json"
RATE = 16000  # sound samples per second, the same as in ears.py

# How alike two voices are: 1 is the same, 0 is completely different.
KNOWN = 0.55  # from here on it is someone she knows. Lower: she knows you more often, but also takes strangers for you
STAY = 0.45  # the same, for who was just talking. It is probably still them
SURE = 0.65  # from here on it is surely the same voice. Only used when someone corrects their name
OTHER = 0.4  # below this, two sentences are from two different strangers

# Seconds of speech, without the silence.
SHORTEST = 1  # a shorter sentence says nothing about who it is, so it is from who was just talking
ENOUGH = 3  # before she saves a voice, or asks who it is
MOST = 15  # she uses at most this much for an example

STRANGERS = 8  # how many people without a name she remembers at once. The one who was quiet for the longest goes first

# Seconds of silence.
TOGETHER = 60  # until then, "just talking" counts
GONE = 10 * 60  # after that, what is typed or too short is from the owner again, and she forgets strangers without a name

# The hidden question about a message that could have their name in it.
QUESTION = """Someone talks to Chel, an AI assistant. Whose name do they tell her with their last message?

nobody: no name, only a name they talk to or ask about, or a nickname they want.
someone else: the name of a friend, a relative, a pet or anyone else. Also when they introduce them.
not serious: they pretend to be someone famous, a hero or a character.
themselves: they say who is talking now. Also as an answer to Chel's question, when Chel took them for someone else, or when someone new takes over. Give only their name.

Examples:
"i'm tired" -> nobody
"i'm a nurse" -> nobody
"do you know my name" -> nobody
"call me boss" -> nobody
"where is Tom" -> nobody
"i'm not Tom" -> nobody
"my brother is called Tom" -> someone else
"this is my friend Tom" -> someone else
"say hi to Tom" -> someone else
"it's Tom's turn" -> someone else
"i'm batman" -> not serious
"I'm Tom." -> themselves, "Tom"
"hey, it's Tom" -> themselves, "Tom"
"it's Tom again" -> themselves, "Tom"
"Tom here, what's up" -> themselves, "Tom"
"my name is tom, what's yours" -> themselves, "Tom"
"no, i was joking, my name is Tom" -> themselves, "Tom"
"i'm not Ann, i'm Tom" -> themselves, "Tom"
"this is Tom, Ann just left" -> themselves, "Tom"
Chel said: "Nice, Ann." "no, i'm Tom" -> themselves, "Tom"
Chel said: "What's your name?" "Tom." -> themselves, "Tom"
Chel said: "What's your name?" "why do you want to know" -> nobody
Chel said: "What's your name?" "a friend of Ann" -> nobody"""

# The hidden question when it looks like she has the wrong name. {0} is that name.
WRONG_NAME = """Chel, an AI assistant, thinks the user is called {0}. What does the user's last message correct?

name: their own name, because Chel got it wrong. Give the right name.
something else: a place, a day, a thing, or the name of someone else.
nothing: they don't correct anything.

Examples:
Chel said: "Hi {0}!" The user said: "no, Tom" -> name, "Tom"
Chel said: "Hi {0}!" The user said: "not {0}, Tom" -> name, "Tom"
Chel said: "Hi {0}!" The user said: "i meant Tom" -> name, "Tom"
Chel said: "Nice to meet you, {0}!" The user said: "i said Tom, not {0}" -> name, "Tom"
Chel said: "Tim? Got it!" The user said: "not Tim, it's Tom" -> name, "Tom"
Chel said: "What can I do, {0}?" The user said: "that's wrong, it's Tom" -> name, "Tom"
Chel said: "You're {0}, right?" The user said: "no, it's Tom, spelled Tom" -> name, "Tom"
Chel said: "Hi {0}!" The user said: "no, thanks" -> nothing
Chel said: "Hi {0}!" The user said: "no, you're wrong" -> nothing
Chel said: "Which day, {0}?" The user said: "no, Monday" -> something else
Chel said: "It rains in Rome, {0}." The user said: "i meant Milan, not Rome" -> something else
Chel said: "Is your dog called Max, {0}?" The user said: "no, it's Rex" -> something else
Chel said: "Who won, {0}?" The user said: "not Ann, it's Kate" -> something else
Chel said: "Which music, {0}?" The user said: "no, Mozart" -> something else
Chel said: "Hi {0}!" The user said: "i meant my friend Tom" -> something else"""

# What she gets to read in front of their message.
ASK = "You don't know their name yet. Answer them in one sentence, then ask: what's your name?"
ASKED = re.compile(r"your name|call you|who (?:are you|am i|is this)|who i'?m|introduce", re.IGNORECASE)  # did she really ask?
FORGOT = "They want you to forget them. You will forget their voice and everything about them after this answer."
FORGOT_VOICE = "They want you to forget their voice. You will delete it after this answer."

# The AI sometimes takes a name in a question for who is talking. So there has to be something like "I'm" in front of it.
INTRO = r"(?i:\b(?:i'?m|i am|it'?s|it is|this is|that'?s|name is|name'?s|names|call me)\b[,. ]+)"
BETWEEN = r"(?i:(?:me|just|only|actually|really|still|not \w+|i'?m|it'?s|(?:his|her|their|the|\w+'s) \w+)\b[, ]+)*"
AFTER = r"(?i:,? (?:here|speaking|is my name)\b)"
CAPITAL = r"(?!I\b)[^\W\d_a-z]\w+"  # a word that could be a name
NAMED = re.compile(rf"(?i:\bmy (?:real |actual )?name\b)|{INTRO}{BETWEEN}{CAPITAL}|\b{CAPITAL}{AFTER}")  # worth the question, it takes 0.3 seconds
NAMED_SMALL = re.compile(INTRO + BETWEEN + r"\w+(?: \w+)?\W*$")  # for who types everything in small letters
# A voice she surely knows needs clear words to get another name. "I'm Batman" is not enough.
CORRECTS = re.compile(r"\b(my (real |actual )?name|not|no|nope|actually|joking|kidding|lied|wrong)\b", re.IGNORECASE)
FIXES = re.compile(r"\b(no|nope|not|wrong|meant|mean|said|spelled|spell|misheard|actually)\b", re.IGNORECASE)  # worth that question
SPELLED = re.compile(r"\b(?:[A-Z]{1,3}[ .,-]+)+[A-Z]{1,2}\b")  # "U M A R". Her ears also write "UM A R"
HERS = [name.lower() for name in personality.ALL]  # what you can call her
NO_NAMES = {*"a an the my your his her our me you i not no yes yeah user".split(), *HERS}
FORGET = re.compile(rf"\W*(?:(?:hey|ok|okay|{'|'.join(map(re.escape, HERS))}|please|just|can you|could you|i want you to)\W+)*(?:forget|delete) "
                    rf"(me|my voice|(?:everything|all) (?:you know )?about me)(?:\W+(?:please|{'|'.join(map(re.escape, HERS))}|now))*\W*", re.IGNORECASE)

model = None
voices = {}  # name: their examples. A new mic or a cold is a new example, and the best one counts
who = settings.values["owner"]  # who she is talking to. The name of a stranger is "?" and a number
run = 0.0  # since when they talk. Another time is another number
last = -GONE  # when someone said something for the last time
talking = None  # whose voice it is: (name, example), or None if she doesn't know
recent = np.zeros(0, np.float32)  # what they said, only the last seconds. Never saved
sentence = None  # the voiceprint of the last sentence, or None if it was much too short
# People without a name, and those whose voice she hasn't heard enough of. They stay while others talk in between.
# id: {"sound": what they said, only the last seconds, "print": its voiceprint, "asked": did she ask who they are?,
# "promised": their real name, if she knows it already, "told": did this voice say the name itself?}
strangers = {}
visitor = ""  # the id of the last one who said something
expecting = ""  # the id of who she just asked, or should have asked, so their next message can be only a name
moves = []  # what belongs to someone else now: (from, to, what), see memory.move(). company.py does it


# ---------- The file ----------

def on():
    """Does she tell people apart by their voice? If not, everyone is the owner, and voices.json stays as it is."""
    return settings.values["people"]


def load():
    """Read the voices she knows."""
    global who
    voices.clear()
    who = settings.values["owner"]
    strangers.clear()
    for name, examples in memory.read(VOICES).items():
        good = [one for one in (examples if type(examples) is list else [])
                if type(one) is dict and type(one.get("id")) is str and type(one.get("seconds")) in (int, float)
                and type(one.get("print")) is list and len(one["print"]) == 192
                and all(type(number) in (int, float) for number in one["print"])]
        if good:
            voices[name] = good


def save():
    memory.write(VOICES, json.dumps(voices, ensure_ascii=False).replace('{"id"', '\n {"id"') + "\n")


# ---------- The model ----------

def start():
    """Load the model. Takes about 0.3 seconds."""
    global model
    import sherpa_onnx
    if not MODEL.exists():  # the model's own error would close Chel
        raise FileNotFoundError("the part for that is missing. Get it in the components window.")
    model = sherpa_onnx.SpeakerEmbeddingExtractor(sherpa_onnx.SpeakerEmbeddingExtractorConfig(str(MODEL), num_threads=2))


def start_now():
    """You switched it on while she is awake."""
    try:
        start()
    except Exception as error:  # then she knows voices from the next time she wakes up
        log.write(f"can't tell voices apart: {error}")


def stop():
    """Forget the model. She still knows who was talking."""
    global model
    model = None


def voiceprint(sound):
    stream = model.create_stream()
    stream.accept_waveform(RATE, sound)
    stream.input_finished()
    return unit(model.compute(stream))


def unit(numbers):
    """Make it 1 long, so that multiplying two voiceprints says how alike they are."""
    numbers = np.array(numbers)
    return numbers / np.linalg.norm(numbers)


def speech(sound):
    """Cut out the silence."""
    blocks = sound[:len(sound) // 800 * 800].reshape(-1, 800)  # 0.05 seconds each
    if not len(blocks):
        return np.zeros(0, np.float32)
    loud = np.sqrt((blocks ** 2).mean(1))
    on = loud > 0.12 * np.percentile(loud, 95)
    on = np.convolve(on, np.ones(5))[2:-2] > 0  # keep 0.1 seconds around it
    return blocks[on].ravel()


# ---------- Who is it? ----------

def new_stranger(sound=None, promised="", id=""):
    """Someone she doesn't know. Returns their id."""
    global visitor
    while len(strangers) >= STRANGERS:
        leave(next(one for one in strangers if one != settings.values["owner"]))
    visitor = id or "?" + uuid.uuid4().hex[:8]
    strangers[visitor] = {"sound": np.zeros(0, np.float32), "print": None, "asked": False, "promised": promised, "told": False}
    if sound is not None:
        more(visitor, sound)
    return visitor


def more(id, sound):
    """This stranger says more. More speech makes the voiceprint better."""
    global visitor
    one = strangers[id] = strangers.pop(id)  # the last one is who talked last
    one["sound"] = join(one["sound"], sound)
    one["print"] = voiceprint(one["sound"])
    visitor = id


def leave(id):
    """This stranger is gone. If she knows the name, the voice is saved, even if it is short."""
    one = strangers.pop(id)
    if one["promised"] and one["print"] is not None:
        save_voice(one["promised"], one)


def meet_owner():
    """As long as the owner has no name, they are a stranger who never leaves."""
    owner = settings.values["owner"]
    if memory.stranger(owner) and owner not in strangers:
        new_stranger(id=owner)


def enough(one):
    return seconds(one["sound"]) >= ENOUGH


def closest_stranger(heard):
    """The stranger who is most alike, as (how much, id)."""
    return max(((float(heard @ one["print"]), id) for id, one in strangers.items() if one["print"] is not None), default=(0, ""))


def merge(id):
    """If she took one person for two strangers, make them one again. Returns the id that is left."""
    global visitor
    for other in [one for one in strangers if one != id]:
        one, two = strangers[id], strangers[other]
        if not two["promised"] and enough(one) and enough(two) and float(one["print"] @ two["print"]) >= KNOWN:
            gone = other
            if other == settings.values["owner"]:  # that one stays
                id, gone, one, two = other, id, two, one
            moves.append((gone, id, None))
            one["asked"] = one["asked"] or two["asked"]
            del strangers[gone]
    visitor = id
    return id


def without_voice():
    """The id of who she is talking to, if she hasn't heard their voice yet because they only typed. Or ""."""
    return next((id for id, one in strangers.items() if one["print"] is None and who in (id, one["promised"])), "")


def turn_to(name):
    """This person is talking now."""
    global who, run
    if name != who:
        who, run = name, time.time()
    return who


def silence():
    return time.monotonic() - last


def someone():
    """Who types something, or says something too short to tell: the one she was talking to, or else the owner."""
    if not on():
        return settings.values["owner"]
    return who if silence() < GONE else settings.values["owner"]


def notice():
    """Someone types or says something."""
    global last, talking, run
    if not on():  # everyone is the owner
        talking = None
        turn_to(settings.values["owner"])
        meet_owner()
        last = time.monotonic()
        return
    if silence() > TOGETHER:
        talking, run = None, time.time()
    if silence() > GONE:
        for id in [one for one in strangers if one != settings.values["owner"]]:
            leave(id)
        turn_to(settings.values["owner"])
    meet_owner()
    last = time.monotonic()


def seconds(sound):
    return len(sound) / RATE


def alike(heard, example):
    return float(heard @ unit(example["print"]))


def closest(heard):
    """The example that is most alike, as (how much, name, example)."""
    return max(((alike(heard, one), name, one) for name, examples in voices.items() for one in examples),
               key=lambda found: found[0], default=(0, "", None))


def hear(sound):
    """Someone says something. Returns who it is."""
    global talking, sentence
    notice()
    sound, sentence = speech(sound), None
    if not on():
        return who
    if not model or seconds(sound) < SHORTEST / 2:
        return who
    sentence = heard = voiceprint(sound)
    same, id = closest_stranger(heard)
    match, name, example = closest(heard)
    log.write(f"voice: {seconds(sound):.1f}s of speech | most like {name or 'nobody'}: {match:.2f}, needs {KNOWN}"
              + (f" | like who was just talking: {alike(heard, talking[1]):.2f}, needs {STAY}" if talking else "")
              + (f" | like a stranger: {same:.2f}" if id else ""))
    if seconds(sound) < SHORTEST:
        if who in strangers and same >= STAY and not strangers[id]["promised"]:
            return turn_to(id)  # there can be more than one stranger in the room
        return who
    if id and strangers[id]["promised"] and same >= max(match, OTHER):
        match = 0  # they said who they are, so it is not someone else
    elif match < KNOWN and talking and alike(heard, talking[1]) >= STAY:
        match, (name, example) = KNOWN, talking
    if match >= KNOWN:
        return known(name, example, sound)
    talking, owner = None, settings.values["owner"]
    if same >= OTHER or (id := without_voice()):
        more(id, sound)
    else:  # the first voice is the owner's, until they say something else
        id = new_stranger(sound, "" if strangers or owner in voices else owner)
    one = strangers[id]
    if one["promised"]:
        return add(one["promised"], id) if enough(one) else turn_to(one["promised"])
    if enough(one):
        match, name, example = closest(one["print"])  # more speech is clearer, so maybe she knows them after all
        if match >= KNOWN:
            moves.append((id, name, None))
            del strangers[id]
            return known(name, example, one["sound"])
        id = merge(id)
    return turn_to(id)


def known(name, example, sound):
    """This is someone she knows."""
    global talking, recent
    recent = join(recent, sound) if talking and talking[1] is example else sound
    talking = name, example
    return turn_to(name)


def join(before, sound):
    return np.concatenate([before, sound])[-MOST * RATE:]


def should_ask(typed=False):
    """Is it time to ask who this is? Call did_ask() when she did. With their voice she waits, maybe she knows it after all."""
    global expecting
    if not on():
        return False
    if who not in strangers or strangers[who]["asked"] or not (typed or not model or enough(strangers[who])):
        return False
    expecting = who  # sometimes she forgets to ask, but they may still say only their name
    return True


def did_ask():
    if who in strangers:
        strangers[who]["asked"] = True


def voice():
    """The id of the example that is talking, or ""."""
    return talking[1]["id"] if talking and talking[0] == who else ""


# ---------- Names ----------

def save_voice(name, one):
    """Save a stranger's voice as a new example of this person."""
    example = {"id": uuid.uuid4().hex[:8], "added": memory.now(), "seconds": round(seconds(one["sound"]), 1), "told": one["told"],
               "print": [round(float(number), 4) for number in one["print"]]}
    voices.setdefault(name, []).append(example)
    save()
    return example


def add(name, id):
    """This stranger is this person. So is every other stranger with the same voice."""
    one = strangers.pop(id)
    example = save_voice(name, one)
    for other, two in list(strangers.items()):
        if not two["promised"] and enough(two) and alike(two["print"], example) >= KNOWN:
            moves.append((other, name, None))
            del strangers[other]
    return known(name, example, one["sound"])


def claims(name, text):
    """Is there something like "I'm" with this name?"""
    return re.search(rf"{INTRO}{BETWEEN}(?i:{re.escape(name)})\b(?!'s)|\b(?i:{re.escape(name)}){AFTER}", text)


def join_letters(text):
    """Make one name of spelled letters: "it's U M A R" becomes "it's Umar"."""
    def joined(found):
        letters = re.sub(r"[^A-Z]", "", found[0])
        return letters.title() if len(letters) > 2 and re.search(r"\b[A-Z]\b", found[0]) else found[0]
    return SPELLED.sub(joined, text)


def corrected(before, text, ask):
    """Do they say that she has the wrong name? Returns the right one, or ""."""
    if memory.stranger(who) or len(text.split()) > 12:
        return ""
    about = re.search(rf"\b{re.escape(who)}\b", before + " " + text, re.IGNORECASE)
    fixes = FIXES.search(text) and (about or re.search(INTRO + CAPITAL, text))
    if not (fixes or about and SPELLED.search(text)):
        return ""
    joined = join_letters(text)
    found = ask(WRONG_NAME.format(who), (f'Chel said: "{before}"\n' if before else "") + f'The user said: "{joined}"', {"anyOf": [
        memory.shape(what={"const": "name"}, name={"type": "string", "minLength": 2, "maxLength": 30}),
        memory.shape(what={"enum": ["something else", "nothing"]}),
    ]})
    spelled = [word for word in re.findall(r"\w+", joined) if word not in re.findall(r"\w+", text)]
    name = spelled[-1] if spelled and "name" in found else found.get("name", "")
    return clean_name(name, joined)


def clean_name(name, text):
    """The name the way it is in the text, or "" if it can't be one."""
    name = name.strip(" .,!?\"'")
    at = text.lower().find(name.lower())
    if (not name or at < 0 or len(name.split()) > 3 or set(name.lower().split()) & NO_NAMES
            or re.search(rf"\bnot {re.escape(name)}\b", text, re.IGNORECASE)):
        return ""
    if text.islower():
        return name.title()
    return text[at:at + len(name)] if text[at].isupper() else ""


def find_name(before, text, ask):
    """Do they say who they are? Returns the name, or "". before: what she had said. ask: see memory.look()."""
    global expecting
    answer = who in strangers and who == expecting
    if answer:
        expecting = ""
    text = text.replace("’", "'")
    for name in [*voices, *memory.everyone]:  # "it's Umar" is clear
        if re.fullmatch(rf"\W*(?:(?:hey|hi|ok|okay)\W+)?{INTRO}(?i:me,? )?(?i:{re.escape(name)}(?: here| again| now)?)\W*", text):
            return name
    if name := corrected(before, text, ask):
        return name
    text = join_letters(text)
    if not (answer or NAMED.search(text) or text.islower() and NAMED_SMALL.search(text)):
        return ""
    found = ask(QUESTION, (f'Chel said: "{before}"\n' if before else "") + f'They said: "{text}"', {"anyOf": [
        memory.shape(who={"enum": ["nobody", "someone else", "not serious"]}),
        memory.shape(who={"const": "themselves"}, name={"type": "string", "minLength": 2, "maxLength": 30}),
    ]})
    name = clean_name(found.get("name", ""), text)
    return name if name and (answer or claims(name, text)) else ""


def is_exact(text, typed):
    """Can she trust every letter of a name in this message? Yes if it is typed or spelled, or if it is "not Omar, Umar"."""
    return typed or join_letters(text) != text or bool(re.search(rf"\bnot {re.escape(who)}\b", text, re.IGNORECASE))


def real_name(name, exact=False):
    """The name the way she knows it. The owner's can have one wrong letter, because "Umar" is easily heard as "Omar"."""
    owner = settings.values["owner"]
    if same := next((one for one in [*voices, *memory.everyone] if one.casefold() == name.casefold()), ""):
        return same
    wrong = sum(a != b for a, b in zip(name.casefold(), owner.casefold()))
    return owner if len(name) == len(owner) and wrong == 1 and not exact else name


def call(name, typed=False, corrects=True, exact=False):
    """They said who they are. corrects: they clearly said that it was wrong before. exact: see is_exact().

    If she knew this voice under another name, only this example moves to the right person, with what she learned from
    it. But if the wrong name came from this voice too, like "Moon" for "Umar", there is no Moon, so everything moves. If she just mixed up two people, the voice gets its own example. Typing never changes whose voice it is."""
    global talking
    name, before = real_name(name, exact), who
    if name == before:
        return
    new = name not in voices and name not in memory.everyone
    if typed and (before not in strangers or name in voices):
        talking = None
        turn_to(name)
        return
    if talking:
        example = talking[1]
        if sentence is None or alike(sentence, example) < STAY:  # someone else took over, with a sentence too short to tell
            talking = None
            strangers[new_stranger(promised=name)]["told"] = True
            turn_to(name)
            return
        if alike(voiceprint(recent), example) >= SURE:
            if not corrects:
                return  # it is surely the same voice, so it was a joke, or they introduced someone
            give(example, before, name)
            talking = name, example
            gone = before not in voices and (before != settings.values["owner"] or new and example.get("told", False))
            example["told"] = True
            save()
            moves.append((before, name, None if gone else ("voice", example["id"])))
            turn_to(name)
            return
        talking = None
        id, source, what = new_stranger(recent), before, ("run", run)
    elif before in strangers:
        id, source, what = before, before, None
    elif visitor in strangers and strangers[visitor]["promised"] == before:
        id, source = visitor, before
        what = None if new and before not in voices and strangers[id]["told"] else ("run", run)
    else:  # she was talking to someone else, so maybe it is a stranger from before
        same, id = closest_stranger(sentence) if sentence is not None else (0, "")
        source, what = id, None
        if same < STAY or strangers[id]["promised"]:
            id, source = new_stranger(), ""
    if source:
        moves.append((source, name, what))
    strangers[id]["told"] = not typed
    if enough(strangers[id]):
        add(name, id)
    else:
        strangers[id]["promised"] = name  # hear() saves the voice when she heard enough of it
        turn_to(name)


def give(example, before, name):
    """This example is someone else's."""
    voices[before].remove(example)
    if not voices[before]:
        del voices[before]
    voices.setdefault(name, []).append(example)
    save()


def forget(name):
    """Delete the voice of this person."""
    global talking
    for id in [id for id, one in strangers.items() if name in (id, one["promised"])]:
        strangers[id].update(sound=np.zeros(0, np.float32), print=None)
    if voices.pop(name, None):
        save()
    if talking and talking[0] == name:
        talking = None
