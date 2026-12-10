"""Your name. She learns it when you tell her ("I'm Umar"), and fixes it when you say it is wrong ("no, my name is Ali").

It is one setting, so a new name changes nothing else: her memories, the chat and her mood are about "the user"."""

import re

import brain
import log
import memory
import settings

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
HERS = ["chel"]  # what you can call her
NO_NAMES = {*"a an the my your his her our me you i not no yes yeah user".split(), *HERS}


# ---------- Names ----------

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
    who = settings.values["name"]
    if not who or len(text.split()) > 12:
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
    who = settings.values["name"]
    text = text.replace("’", "'")
    if who and re.fullmatch(rf"\W*(?:(?:hey|hi|ok|okay)\W+)?{INTRO}(?i:me,? )?(?i:{re.escape(who)}(?: here| again| now)?)\W*", text):
        return who  # "it's Umar" is clear
    if name := corrected(before, text, ask):
        return name
    text = join_letters(text)
    if not (NAMED.search(text) or text.islower() and NAMED_SMALL.search(text)):
        return ""
    found = ask(QUESTION, (f'Chel said: "{before}"\n' if before else "") + f'They said: "{text}"', {"anyOf": [
        memory.shape(who={"enum": ["nobody", "someone else", "not serious"]}),
        memory.shape(who={"const": "themselves"}, name={"type": "string", "minLength": 2, "maxLength": 30}),
    ]})
    name = clean_name(found.get("name", ""), text)
    return name if name and claims(name, text) else ""


def is_exact(text, typed):
    """Can she trust every letter of a name in this message? Yes if it is typed or spelled, or if it is "not Omar, Umar"."""
    who = settings.values["name"]
    return typed or join_letters(text) != text or bool(who and re.search(rf"\bnot {re.escape(who)}\b", text, re.IGNORECASE))


def real_name(name, exact=False):
    """The name the way she knows it. Yours can have one wrong letter, because "Umar" is easily heard as "Omar"."""
    owner = settings.values["name"]
    if name.casefold() == owner.casefold():
        return owner
    wrong = sum(a != b for a, b in zip(name.casefold(), owner.casefold()))
    return owner if len(name) == len(owner) and wrong == 1 and not exact else name


def name():
    """Your name, or "" while she doesn't know it."""
    return settings.values["name"]


def rename(new):
    settings.values["name"] = new
    settings.save()


def introduce(text, typed, ask=None):
    """Find out if you say who you are. Returns your new name if this message set or changed it, or "".

    Without a name yet, "I'm Umar" is enough. After that only a correction changes it: "I'm Batman" does nothing."""
    before = name()
    if before and not CORRECTS.search(text):
        return ""
    found = find_name(brain.last_words(), text, ask or brain.question)
    if not found:
        return ""
    found = real_name(found, is_exact(text, typed))
    if found == before:
        return ""
    log.write(f"name: {before or '(none)'} -> {found}")
    rename(found)
    return found
