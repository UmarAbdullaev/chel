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
import web

SHORTCUTS = False  # True: Python knows simple messages like "pause" or "open youtube", and a command is done 0.8 seconds sooner

# What she gets to read with your message.
DID = "You just {}. Tell them in a few words."
FAILED = "They want you to {}, but {}. Nothing happened. Tell them."
DOZE = "They want you to sleep, so you will fall asleep right after this answer. Say bye in a few words."
# With "They want something that you can't do", the 4B made up why for "Close Steam." 4 of 4 times ("Steam isn't even running right now!").
# This way 0 of 4, and the 2B said less often that it does it anyway (10 December, scratchpad notes_fix.py).
OTHER = "They want you to {}, but you can't do that. Nothing happened, and it won't happen later. Tell them you can't, in a few words. Don't make up why."
ONLY_OTHER = re.compile(re.escape(OTHER).replace(re.escape("{}"), ".*"), re.DOTALL)  # see only_cant()
UNDONE = ("Nothing happened",)  # in the notes above: then she checks she doesn't say it happened, see honest()
HONESTLY = "That didn't work."  # what she says if she keeps saying it happened
NOT_DONE = "I didn't do that."  # the same, when nothing was even tried
asked = False  # was the last message sorted as a command or as something to say? Then she checks she doesn't say she did it

# Only when nothing happened. She often said "done!" anyway. With what she was told in it too, the AI always said yes.
# With "worked: Does her answer say it worked...?" the 2B and LFM3 said no every time, also for "Opening Spotify now!", so it never caught
# anything there; the 4B 19 of 22. This way, on 22 answers (10 December): 4B 20 in 0.24s instead of 0.31s, 2B 20, LFM3 19.
# None said yes for an honest answer, only LFM3 twice ("When should I remind you?"). The examples aren't in the test.
HONEST = """Chel, the assistant on the user's laptop, was asked to do something, but it didn't happen. Read what she said.
In "worked", write "yes" if she says it is done, that she is doing it now, or that she will do it, like "All set", "Turning it on" or "I'll set it".
Write "no" if she says she can't, asks them something, or only says what she can do."""

# Only when her last answer was from a lookup that found something, instead of five yes or no answers, one more "follow" answer and a "has" question after it.
# On 28 follow-ups (10 December): 4B 24 right either way, but 0.62s instead of 1.02s, and still no follow-up left unsearched;
# LFM3 18 instead of 10; the 2B 14 instead of 16, both only one search more. The 2B says "search" for almost all, also for "Thanks!",
# however it is asked (yes or no, the words from the page first). Only tools, with what she found in her last answer, was faster but
# left real follow-ups like "who was their coach?" unsearched on all three, and then she answers from memory.
FOLLOW_UP = """Chel, the assistant on the user's laptop, just looked something up on the web for them. Read what she found and their new message.
In "need", write:
"found" if what she found already answers their new message,
"search" if they want a fact that isn't in what she found, mean a different one, or ask her to look it up again,
"none" if they don't want a fact: like thanks, a complaint, or her opinion or advice."""


def only_cant(note):
    """Is this note only that they want something she can't do?"""
    return bool(ONLY_OTHER.fullmatch(note))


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


def needs_web(said, ask):
    """After a lookup that found something: do they want her to search again?"""
    return ask(FOLLOW_UP, said, memory.shape(need={"enum": ["found", "search", "none"]}))["need"] == "search"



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
# "What is playing?" and "Is the music paused?" pressed play on LFM3 (Umar's run, 11 December). A question about the music
# never presses a key or searches: she knows the song from her note (music.line()). "How about the next song?" is no question
ASKS = re.compile(r"^(?:(?:and|so|but|ok|okay|yeah|hey|chel)\W+)*(?:what|what's|whats|who|who's|which|whose|is|was|are|why|"
                  r"tell me about|name)\b(?! don't| not)")
MUSIC = re.compile(r"\b(?:songs?|music|tracks?|tunes?|play\w*|paus\w*|skip\w*|sings?|singers?|artists?|albums?|listen\w*)\b")

# ---------- What Python knows without the AI ----------

NAMES = "chel"  # what you can call her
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
    some = choose(text, call, turns)
    # After a lookup that found nothing, only the tools. Before it was LOOK, five yes or no answers: on 16 messages after "I couldn't find it"
    # (10 December) even the 4B searched again for "OK, never mind" and "Thanks anyway". Only tools: 4B 15 instead of 10 in 0.51s instead of 0.82s,
    # 2B 13 instead of 11, LFM3 15 either way. A question with "search" or "none" got 15, 14 and 11, but slower and one more question.
    # Only tools left "Try again." unsearched once on the 2B.
    if some or not looked or looked == "-":
        return some
    # After a lookup the tools miss follow-ups like "and who scored?", so then the web check. Before, a sorting question and a list
    # question came first: 24 of 24 on the 4B but 0.9s, and LFM3 8 of 24 (it called "pause the music" talk). This: 24 of 24 in 0.79s,
    # a command in 0.45s, and LFM3 18 of 24 (10 December)
    said = (f'Chel said: "{before}"\n' if before else "") + f'The user said: "{text}"'
    talk = f'Earlier in the chat, only so you know what words like "it" mean:\n{earlier}\nThe user said: "{text}"' if earlier else said
    return [{"action": "lookup", "what": text, "when": ""}] if needs_web(talk + f'\nWhat Chel found on the web: "{looked}"', ask) else []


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
    small = text.lower().strip()
    if ASKS.match(small) and MUSIC.search(small) and not WEB.search(small):
        some = [one for one in some if one["action"] not in ("media", "lookup")]
    asked = bool(some)  # then she checks she doesn't say she did it
    return some[:MOST]


def do(some, ask, step, short=False, earlier="", tell=None, text=""):
    """Do these actions. Returns what she should know about it, and if she has to sleep after her answer.

    text: the message, for timers and reminders.
    For a lookup: ask() asks the AI, step() shows what she is doing and stops her if you want something else, short and earlier: see web.lookup()."""
    notes, sleepy = [], False
    for one in some:
        action, what = one["action"], one["what"]
        if action in ("timer", "change"):  # change: if none runs, it is a new one
            notes.append(alarms.add("timer", "", what, text, change=action == "change"))
            continue
        if action == "remind":
            notes.append(alarms.add("remind", what, one.get("when", ""), text))
            continue
        if action == "other":
            notes.append(OTHER.format(what or "do something"))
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
