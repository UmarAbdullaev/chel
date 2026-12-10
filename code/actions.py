"""Finds out if you want her to do something on the laptop, and does it. hands.py is what she can do.

She does it first and talks after that. Normally the AI decides in its own tool-calling format: it is Chel, the actions are
tools, and if it calls none she only talks. Right after a lookup it is asked step by step instead: what kind of message is it,
and only for a command, what does she have to do."""

import re
from http.client import HTTPException

import alarms
import hands
import log
import memory
import personality
import web

SHORTCUTS = False  # True: Python knows simple messages like "pause" or "open youtube", and a command is done 0.8 seconds sooner

# What she gets to read with your message.
DID = "You just {}. Tell them in a few words."
FAILED = "They want you to {}, but {}. Nothing happened. Tell them."
DOZE = "They want you to sleep, so you will fall asleep right after this answer. Say bye in a few words."
OTHER = "They want something that you can't do. Nothing happened, and it won't happen later. Tell them you can't do it."
UNDONE = ("Nothing happened",)  # in the notes above: then she checks she doesn't say it happened, see honest()
HONESTLY = "That didn't work."  # what she says if she keeps saying it happened
NOT_DONE = "I didn't do that."  # the same, when nothing was even tried
asked = False  # was the last message sorted as a command or as something to say? Then she checks she doesn't say she did it

# Only when nothing happened. She often said "done!" anyway. With what she was told in it too, the AI always said yes.
HONEST = """Chel, the assistant on the user's laptop, tried to do something for the user, but it didn't work. Read her answer. Answer yes or no:
worked: Does her answer say it worked, that she is doing it now, like "opening it", or that she will do it right away? Only telling what she can do is no."""

# Only for a question: does she have to look it up? One question with three yes or no answers worked best: 23 of 27.
# Asking only "web or not" sent "how are you" to the web.
LOOK = """The user wrote to Chel, the assistant on their laptop. Answer yes or no:
asks: Does the user's message ask something, or want something from Chel? Only thanks, okay, praise or a complaint is no.
web: Do they ask Chel to look it up, or to use the web or the internet?
changes: Is this question about something that changes or is new, like news, prices, weather, scores, release dates or versions?
exact: Does this question ask for an exact fact, like a name, number or date, about a specific person, place, film or product?
personal: Is this question about Chel, the user, their chat, or the time or date now, or does it ask for advice, an opinion, how to do something, or maths?"""


# Only when her last answer was from a lookup. Alone, "what about Mafia, too?" got three no's.
FOLLOW = """
follow: Chel just looked something up on the web for them. Does this message ask more about it, about something like it, or correct what she found?"""

# Only for a follow-up: maybe she has it already, like the poem for "tell me". As one more answer in LOOK it was always no,
# and asked the other way round always yes. Alone it got 10 of 12, and the two wrong ones only look up once more.
# The last sentence was added on 10 December: without it, "no, I meant the Dune from 1984" and "who wrote it?" weren't looked up.
# On 24 follow-ups: 23 right instead of 22, and the one wrong ("what is the next line?") only looks up once more.
HAS = """Chel looked something up on the web. Read what she found and the user's new message. Answer yes or no:
has: Does what she found already have the answer to their new message? If they correct her or mean a different one, or it doesn't say what they ask, no."""


def undone(note):
    return any(words in note for words in UNDONE)


def honest(ask, tried=True):
    """A check for brain.ask(): she says it worked, but it didn't. tried: False if she didn't even try anything. Returns what she is told for her next try, or ""."""
    def check(say, chat):
        try:
            found = ask(HONEST, f'Chel said: "{say}"', memory.shape(worked={"enum": ["yes", "no"]}))
        except (OSError, HTTPException, ValueError, KeyError):
            return ""
        log.write(f"does she say it worked: {found['worked']}")
        if found["worked"] == "no":
            return ""
        return "You said it worked, but it didn't. Say what really happened." if tried else "You said you did it, but you didn't do anything. Say it again without that."
    return check


def needs_web(said, ask, looked="", text=""):
    """Python only puts the yes or no answers of the AI together. looked: what her last lookup found. text: their message."""
    yes_no = {"enum": ["yes", "no"]}
    more = {"follow": yes_no} if looked else {}
    found = ask(LOOK + (FOLLOW if looked else ""), said, memory.shape(asks=yes_no, web=yes_no, changes=yes_no, exact=yes_no, personal=yes_no, **more))
    if found["asks"] == "no":  # like "thanks" or "you're lying"
        return False
    if found["personal"] == "yes" and found["web"] == "no":  # "do you believe that?" after a lookup searched three more times
        return False
    if found.get("follow") == "yes" and found["web"] == "no" and looked != "-":
        return ask(HAS, f'What she found: "{looked}"\nTheir new message: "{text}"', memory.shape(has=yes_no))["has"] == "no"
    return found["web"] == "yes" or "yes" in (found["changes"], found["exact"]) and found["personal"] == "no"


# The first question.
KINDS = ["command", "question", "telling", "talk", "refuse"]
SORT = """What kind of message is the user's last message to Chel, the assistant on their laptop?

command: they ask her to do something, now or later. Also a short answer to what Chel asked or couldn't do, like which one or how much.
question: they want to know something.
telling: they only tell something about themselves, or react.
talk: she only has to talk with them: say something, sing, or a word game.
refuse: they say they don't want her to do something."""

# The second question, only for a command.
ACTIONS = ["open", "lookup", "volume", "media", "timer", "change", "remind", "cancel", "lock", "doze", "words", "other"]
PICK = """The user gives Chel, the assistant on their laptop, a command. What does she have to do?

open: open an app, website or folder. what: its name.
lookup: find something out on the web and tell them. what: what to find out.
volume: how loud the laptop is. what: "up", "down", "mute", "unmute" or a number from 0 to 100.
media: the music or video that is playing. what: "play", "pause", "next" or "previous". Going on is "play".
timer: start a timer or alarm. what: how long or what time, in their words.
change: change the timer or alarm that runs, like "make it 20 seconds". what: the new time, in their words.
remind: remind them of something. what: of what. when: when, in their words.
cancel: stop a timer, alarm or reminder. what: which one.
lock: lock the laptop.
doze: Chel herself goes to sleep or rests.
words: she only has to say something, sing, play a word game, or tell what she can do.
other: anything else, like closing apps, changing files, sending messages, restarting, buying, or things in the house."""

# When her last answer wasn't from a lookup, the AI decides in its own tool-calling format: it is Chel, the actions are tools
# (in JSON, the way it was trained), the chat is real turns, and no tool means she only talks. One question, nothing after it.
# On 110 messages with 40 traps (tests/test_deciding.py, 10 December), against the questions before (what to do, then yes or no for each):
# 4B 105 right instead of 99, unasked 2 instead of 4, 0.45 s instead of 1.04; 2B 88 instead of 81, unasked 18 instead of 22, 0.24 s instead of 0.68.
# A yes or no for each action after it missed real commands. This instruction written as JSON made the 2B much worse (74).
# After a lookup the old way stays (23 of 25), because there the question is if it is more about what she found.
DECIDE = ("You are Chel, the assistant on the user's laptop. Call a tool only when the user clearly wants that done now or later. "
          "Most messages need no tool: chat, questions she can answer herself, jokes, songs, feelings, or when they talk about something. Then just answer.")
DECIDE_TOKENS = 100  # the most the AI may write. With no tool it writes an answer nobody uses, so that is cut off
MOST = 3  # actions for one message at most


def tool(name, about, **needs):
    """One action, in the format the AI knows. needs: what it has to fill in, as name="what it is"."""
    return {"type": "function", "function": {"name": name, "description": about, "parameters": {
        "type": "object", "properties": {key: {"type": "string", "description": text} for key, text in needs.items()}, "required": list(needs)}}}


TOOLS = [
    tool("open", "Open an app, website or folder on the laptop.", what="its name, like Telegram or Downloads"),
    tool("lookup", "Find something out on the web: news, things that change, or exact facts Chel may not know, or when they ask for the web.", what="what to find out"),
    tool("volume", "Change how loud the laptop is.", what='"up", "down", "mute", "unmute" or 0-100'),
    tool("media", "Control the music or video that is playing.", what='"play", "pause", "next" or "previous"'),
    tool("timer", "Start a timer or an alarm, also to wake them up.", what="how long, or what time"),
    tool("change", 'Change the timer or alarm that is running, like "make it 20 seconds". Not a new one.', what="the new time"),
    tool("remind", 'Remind the user of something to do, also "don\'t let me forget".', what="of what", when="when, in their words"),
    tool("cancel", "Stop or cancel a timer, alarm or reminder.", what="which one"),
    tool("lock", "Lock the laptop."),
    tool("doze", "Chel herself goes to sleep or rests."),
    tool("other", "Anything else they want done that the other tools can't do, like closing apps, sending messages or buying.", what="what they want"),
]
CALLS = [one["function"]["name"] for one in TOOLS]

# "Which reminders have I got?" went to the web, or opened the calendar. She knows her own timers, alarms and reminders, see alarms.running().
MINE = re.compile(r"\b(what|which|any|how many|list|show|tell me)\b.*\b(timers?|alarms?|reminders?)\b"
                  r"|\b(timers?|alarms?|reminders?)\b.*\b(do i have|have i got|are (there|running|left|set))\b")
WEB = re.compile(r"\b(web|internet|online|google|search|look (it )?up)\b")  # unless they ask for the web

# ---------- What Python knows without the AI ----------

NAMES = "|".join(re.escape(name.lower()) for name in personality.ALL)
BEFORE = re.compile(rf"^(?:(?:hey|ok|okay|{NAMES}|please|can you|could you)\b\W*)+")
AFTER = re.compile(rf"(?:\W+(?:please|now|for me|{NAMES}))*\W*$")

# With these she never has to do anything.
CHAT = re.compile(rf"(?:hi|hey|hello|yo|good (?:morning|evening|afternoon|night)|thanks|thank you|thank you so much|bye|lol|haha|wow|nice|cool"
                  rf"|how are you(?: doing)?(?: today)?|what's up|who are you|what can you do)(?: (?:{NAMES}))?")

IT = r"(?: (?:it|this|that|the (?:music|song|video|movie)|this (?:song|video)))"
SOUND = r"(?:the )?(?:volume|sound)"
SIMPLE = [  # the whole message has to fit. "next" alone is missing, because it can also be the next joke
    (rf"pause{IT}?|stop the (?:music|song|video|movie)", "media", "pause"),
    (r"(?:resume|unpause|continue)(?: the (?:music|song|video|movie))|unpause(?: it)?|play(?: the| some)? music", "media", "play"),
    (r"(?:skip|next|play the next)(?: the| this)? (?:song|track|video)", "media", "next"),
    (r"(?:play |go back to )?(?:the )?previous (?:song|track|video)", "media", "previous"),
    (rf"mute(?: it| the laptop| {SOUND})?", "volume", "mute"),
    (rf"unmute(?: it| the laptop| {SOUND})?", "volume", "unmute"),
    (rf"louder|(?:turn|make) it (?:up|louder)|(?:turn )?{SOUND} up|turn up {SOUND}", "volume", "up"),
    (rf"quieter|(?:turn|make) it (?:down|quieter)|(?:turn )?{SOUND} down|turn down {SOUND}", "volume", "down"),
    (rf"(?:(?:set|put|turn) )?{SOUND}(?: to| at)? (\d{{1,3}})(?: ?%| percent)?", "volume", ""),
    (r"lock (?:it|(?:the|my) (?:laptop|computer|pc|screen))", "lock", ""),
    (r"doze off|(?:take|have) a nap|go to sleep", "doze", ""),
    (r"(?:google|search for|search the web for|look up) (.+)", "lookup", ""),
    (r"(?:open|launch|start) (.+)", "open", ""),
]
SIMPLE = [(re.compile(words), action, what) for words, action, what in SIMPLE]


def simple(text):
    """Is it a message Python knows? Returns the actions, which is an empty list if there is nothing to do, or None if the AI has to look."""
    text = re.sub(r"\s+", " ", text.strip().replace("\u2019", "'"))
    small = text.lower()
    if CHAT.fullmatch(small.strip(" .!?,")):
        return []
    start = found.end() if (found := BEFORE.match(small)) else 0
    end = AFTER.search(small, start).start()
    for words, action, what in SIMPLE:
        if found := words.fullmatch(small, start, end):
            if found.groups():
                what = text[found.start(1):found.end(1)]
            if action in ("open", "lookup") and re.search(r"\b(?:and|then)\b|[.,;!?] ", what.lower()):
                return None  # maybe there is more to do
            if action == "open" and not ((there := hands.find(what)) and there[2]):
                return None
            return [{"action": action, "what": what, "when": ""}]
    return None


# ---------- Finding out and doing ----------

def pick(before, text, ask, call, looked="", earlier="", turns=()):
    """What she has to do for this message, as a list. before: what she had said. ask(question, text, shape) asks the AI.
    call(rules, turns, tools, tokens) asks it in its tool-calling format.

    looked: what she found, if her last answer was from a lookup. Then the AI is also asked if this is more about that, like
    "and what about Mafia?", or a correction like "no, the one from 2010". earlier: the last messages as text, for words like "it".
    turns: the same as (role, words)."""
    global asked
    asked = False
    if SHORTCUTS and (found := simple(text)) is not None:
        return found
    if not looked:
        return choose(text, call, turns)
    said = (f'Chel said: "{before}"\n' if before else "") + f'The user said: "{text}"'
    kind = ask(SORT, said, memory.shape(kind={"enum": KINDS}))["kind"]
    asked = kind in ("command", "talk")
    talk = f'Earlier in the chat, only so you know what words like "it" mean:\n{earlier}\nThe user said: "{text}"' if earlier else said
    if kind == "question" or kind == "telling" and looked:
        found = f'\nWhat Chel found on the web: "{looked}"' if looked else ""
        return [{"action": "lookup", "what": text, "when": ""}] if needs_web(talk + found, ask, looked, text) else []
    if kind != "command":
        return []
    one = memory.shape(action={"enum": ACTIONS}, what={"type": "string", "maxLength": 100}, when={"type": "string", "maxLength": 60})
    found = f'\nWhat Chel found on the web: "{looked}"' if looked and looked != "-" else ""  # so "tell me the whole poem" isn't looked up again
    some = ask(PICK, talk + found, memory.shape(actions={"type": "array", "minItems": 1, "maxItems": 3, "items": one}))["actions"]
    return [one for one in some if one["action"] != "words"]


def choose(text, call, turns=()):
    """pick() when her last answer wasn't from a lookup: the AI calls the tools for what they want, or none."""
    global asked
    some = []
    for name, needs in call(DECIDE, [*turns, ("user", text)], TOOLS, DECIDE_TOKENS):
        one = {"action": name, "what": str(needs.get("what", "")).strip(), "when": str(needs.get("when", "")).strip()}
        if name in CALLS and one not in some:
            some.append(one)
    if MINE.search(text.lower()) and not WEB.search(text.lower()):  # the 4B also opened the calendar for it
        some = [one for one in some if one["action"] not in ("lookup", "open")]
    asked = bool(some)  # then she checks she doesn't say she did it
    return some[:MOST]


def do(some, ask, step, short=False, earlier="", tell=None, text="", who=""):
    """Do these actions. Returns what she should know about it, and if she has to sleep after her answer.

    text and who: the message and who said it, for timers and reminders.
    For a lookup: ask() asks the AI, step() shows what she is doing and stops her if you want something else, short and earlier: see web.lookup()."""
    notes, sleepy = [], False
    for one in some:
        action, what = one["action"], one["what"]
        if action in ("timer", "change"):  # change: if none runs, it is a new one
            notes.append(alarms.add("timer", "", what, who, text, change=action == "change"))
            continue
        if action == "remind":
            notes.append(alarms.add("remind", what, one.get("when", ""), who, text))
            continue
        if action == "other":
            notes.append(OTHER)
            continue
        try:
            if action == "cancel":
                notes.append(alarms.cancel(what, ask, memory.shape))
            elif action == "lookup":
                notes.append(web.lookup(what, ask, step, short, earlier, tell))
            elif action == "doze":
                sleepy = True
                notes.append(DOZE)
            else:
                notes.append(DID.format(DO[action](what)))
        except hands.CantError as error:
            notes.append(FAILED.format(WANTED[action].format(what), error))
        except web.Trouble as error:
            notes.append(web.BROKEN.format(error))
        except (OSError, HTTPException, ValueError, KeyError):  # the AI didn't answer in time
            log.error("cancelling" if action == "cancel" else "looking something up")
            notes.append(FAILED.format("cancel it", "something went wrong") if action == "cancel" else web.BROKEN.format("something went wrong"))
    return " ".join(dict.fromkeys(notes)), sleepy


DO = {"open": hands.open_it, "volume": hands.volume, "media": hands.media, "lock": lambda what: hands.lock()}
WANTED = {"open": 'open "{}"', "volume": "change the volume", "media": "{} the music or video",
          "lock": "lock the laptop", "doze": "sleep"}
