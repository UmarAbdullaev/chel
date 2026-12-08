"""Finds out if you want her to do something on the laptop, and does it. hands.py is what she can do.

She does it first and talks after that. Python knows the simple messages, and for the others the AI is asked: what kind
of message is it, and only for a command, what does she have to do. One question for both made her do things nobody asked for."""

import re

import hands
import memory
import personality
import settings

FOR_EVERYONE = ["volume", "media"]  # what she does for anyone. The rest is only for the owner

# What she gets to read with your message.
DID = "You just {}. Tell them in a few words."
FAILED = "They want you to {}, but {}. Nothing happened. Tell them."
DOZE = "They want you to sleep, so you will fall asleep right after this answer. Say bye in a few words."
NOT_YET = "They want a timer, an alarm or a reminder, but you can't do that yet. Nothing happened, and you won't remember it later. Tell them."
OTHER = "They want something that you can't do. Nothing happened, and it won't happen later. Tell them you can't do it."
NOT_YOURS = "only {} can ask you that"

# The first question.
KINDS = ["command", "question", "telling", "words", "dont"]
SORT = """What kind of message is the user's last message to Chel, the assistant on their laptop?

command: she has to do something now, other than talking. Like opening something, searching the web, sound, music, timers, reminders, locking the laptop, going to sleep herself, or things she may not be able to do.
question: they want to know something, also how to do something or what she can do.
telling: they tell something, greet, react, complain, or say what they like, need or did.
words: she only has to say something, like a joke, a story, an idea or a translation, or remember a fact, be quiet or play along.
dont: she must not do something.

Examples:
"discord please" -> command
"it's too loud, change it" -> command
"could you skip this one" -> command
"take a nap" -> command
"you may go to bed now" -> command
"continue the video" -> command
"print this page" -> command
"wake me at half past six" -> command
"look up cheap flights" -> command
"who invented the alarm clock" -> question
"how do i mute my mic" -> question
"could you start apps for me?" -> question
"are you able to play music" -> question
"i was on reddit all day" -> telling
"i want a new phone" -> telling
"sleep well" -> telling
"i need some rest" -> telling
"that video was boring" -> telling
"tell me a poem" -> words
"say the alphabet" -> words
"remember my birthday is in may" -> words
"don't lock it" -> dont
Chel said: "Which app do you mean?" "the calculator" -> command
Chel said: "Shall I skip it?" "sure" -> command
Chel said: "Do you want a riddle?" "sure" -> words"""

# The second question, only for a command.
ACTIONS = ["open", "search", "volume", "media", "timer", "remind", "cancel", "lock", "doze", "words", "other"]
PICK = """The user gives Chel, the assistant on their laptop, a command. What does she have to do?

open: open an app, website or folder. what: its name.
search: search the web. what: the words to search for.
volume: how loud the laptop is. what: "up", "down", "mute", "unmute" or a number from 0 to 100.
media: the music or video that is playing. what: "play", "pause", "next" or "previous". Going on is "play".
timer: start a timer or alarm. what: how long or what time, in their words.
remind: remind them of something. what: of what. when: when, in their words.
cancel: stop a timer, alarm or reminder. what: which one.
lock: lock the laptop.
doze: Chel herself goes to sleep or rests.
words: she only has to say something, sing, play a word game, or tell what she can do.
other: anything else, like closing apps, changing files, sending messages, restarting, buying, or things in the house.

Use one action for each thing they ask, usually only one. when is only for remind. what is "" for lock, doze, words and other.

Examples:
"discord please" -> open "discord"
"look up cheap flights to rome" -> search "cheap flights to rome"
"it's too loud, change it" -> volume "down"
"volume at thirty" -> volume "30"
"full volume" -> volume "100"
"skip this one" -> media "next"
"go back a song" -> media "previous"
"wake me at half past six" -> timer "half past six"
"in an hour i have to call mom, remind me" -> remind "call mom", when "in an hour"
"never mind the alarm" -> cancel "alarm"
"take a nap" -> doze
"say the alphabet" -> words
"are you able to play music" -> words
"print this page" -> other
"text mom that i'm home" -> other
"open discord and go back a song" -> open "discord", media "previous"
Chel said: "Which app do you mean?" "the calculator" -> open "calculator\""""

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
    (r"(?:google|search for|search the web for) (.+)", "search", ""),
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
            if action in ("open", "search") and re.search(r"\b(?:and|then)\b|[.,;!?] ", what.lower()):
                return None  # maybe there is more to do
            if action == "open" and not ((there := hands.find(what)) and there[2]):
                return None
            return [{"action": action, "what": what, "when": ""}]
    return None


# ---------- Finding out and doing ----------

def pick(before, text, ask):
    """What she has to do for this message, as a list. before: what she had said. ask(question, text, shape) asks the AI."""
    if (found := simple(text)) is not None:
        return found
    said = (f'Chel said: "{before}"\n' if before else "") + f'The user said: "{text}"'
    if ask(SORT, said, memory.shape(kind={"enum": KINDS}))["kind"] != "command":
        return []
    one = memory.shape(action={"enum": ACTIONS}, what={"type": "string", "maxLength": 100}, when={"type": "string", "maxLength": 60})
    some = ask(PICK, said, memory.shape(actions={"type": "array", "minItems": 1, "maxItems": 3, "items": one}))["actions"]
    return [one for one in some if one["action"] != "words" and (one["action"] != "lock" or "lock" in said.lower())]  # she once wanted to lock it too when a video had to stop


def do(some, who):
    """Do these actions for this person. Returns what she should know about it, and if she has to sleep after her answer."""
    owner, notes, sleepy = settings.values["owner"], [], False
    for one in some:
        action, what = one["action"], one["what"]
        if action in ("timer", "remind", "cancel"):
            notes.append(NOT_YET)
            continue
        if action == "other":
            notes.append(OTHER)
            continue
        try:
            if action not in FOR_EVERYONE and who != owner:
                raise hands.CantError(NOT_YOURS.format("the owner" if memory.stranger(owner) else owner))
            if action == "doze":
                sleepy = True
                notes.append(DOZE)
            else:
                notes.append(DID.format(DO[action](what)))
        except hands.CantError as error:
            notes.append(FAILED.format(WANTED[action].format(what), error))
    return " ".join(dict.fromkeys(notes)), sleepy


DO = {"open": hands.open_it, "search": hands.search, "volume": hands.volume, "media": hands.media, "lock": lambda what: hands.lock()}
WANTED = {"open": 'open "{}"', "search": 'search the web for "{}"', "volume": "change the volume", "media": "{} the music or video",
          "lock": "lock the laptop", "doze": "sleep"}
