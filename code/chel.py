"""Starts Chel. The window and her eyes run in the main thread, everything she does runs in a second one (live).

Start her with "python code/chel.py" to read along, or with "pythonw code/chel.py" without a console."""

import ctypes
import queue
import random
import signal
import sys
import textwrap
import threading
import time
from http.client import HTTPException
from urllib.error import HTTPError

from PySide6.QtWidgets import QApplication

import actions
import alarms
import alerts
import body
import brain
import chime
import claude
import google_calendar
import clips
import home
import shelf
import system
import ears
import feelings
import hands
import log
import memory
import music
import names
import parts
import presence
import settings
import voice
import web
from tray import Tray
from window import Window

DEBUG = True  # show how long the text and the voice took
SORRY = "Sorry, I rambled too long. Ask me again?"
SLEEP_AFTER = 30 * 60  # seconds without touching the mouse or the keyboard until she switches everything off
PRESSES, PRESS_TIME = 4, 4  # press the key to talk this often in this many seconds, and she wakes up from her nap
PIECE = 27  # how many letters of what she says are in the bubble at once
READING = 15  # letters per second, when she has no voice and only shows the words

POKED = "*keeps poking you in the eyes*"  # what she gets to read when you do that, as if you had typed it
HELLO = "*just started you. Say hello in a few words*"  # the same for when you start the program
BACK = "*just came back. Say something short about it*"  # the same for when she dozed because you went away, and you are back
WOKE = "*just woke you up from your nap. Say something short about it*"  # the same for when you wake her with the button, the tray or the key
HIDDEN = POKED, HELLO, BACK, WOKE  # you didn't really say these. Neither what she gets when a timer goes off, see hidden()

# She doesn't always say something when she wakes up. How often she does, by her mood. Upset moods: OTHERWISE.
BACK_CHANCE = {"happy": 0.6, "normal": 0.4}
SHELF_CHANCE = {"happy": 0.6, "normal": 0.45}  # how often she says something when you drop files on her; less when upset
SHELF_QUIET = 90  # seconds: after saying something about a drop, she lets the next ones go without a word
OTHERWISE = 0.15
LONG_GONE, MORE = 3 * 60, 0.2  # after this many minutes away, she is this much more likely to say something

wishes = queue.Queue()  # what you want: ("say", words) if you typed, ("said", words) if you talked, or ("nap", ""), ("wake", ""), ("poked", "") or ("quit", "")
# Also ("ring", what she is told) when a timer, alarm or reminder goes off, see alarms.py
heard_news = queue.Queue()  # Claude Code's news: (words, when). Not a wish, so it never cuts off what she is doing
new_voice = threading.Event()  # you picked another voice, so she lets you hear it when she is done talking
speech = None  # what she is saying
aside = None  # what she says while she finds something out, as a thread. Her answer waits for it
asides = []  # every voice.Speech of those, so they can be stopped
held = None  # the step she is at, shown when she is done saying the aside
hushed = 0  # goes up when she has to stop what she says meanwhile
piece = ""  # what is in the bubble when she has no voice
window = None
judging = None  # finds out how you treated her, while she talks
learning = None  # looks for facts about you, while you are quiet
busy = threading.Event()  # you want something, so looking for facts has to stop
gone = 0  # how many minutes she slept, or you were away when you came back
labels = {}  # what the island shows while a timer, alarm or reminder rings, by what she is told


def hidden(text):
    """Did you not really say this? Like a poke, or a timer that went off."""
    return text in HIDDEN or text in alarms.rang


class Interrupted(Exception):
    """You pressed the key, typed or pressed a button while she was answering."""


def check():
    """Stop answering if you want something else."""
    if body.key_held() or not wishes.empty():
        raise Interrupted


def heard(text):
    """How the terminal shows what she got: your words after "you:", what she is only told faint, so it isn't yours."""
    if hidden(text):
        return f"[2m      (told: {text.strip('*')})[0m"
    return f"you:  {text}"


def debug(text):
    """Print a faint line."""
    if DEBUG:
        print(f"\x1b[2m      {text}\x1b[0m")


# ---------- What the island asks, many times a second ----------

def loudness():
    """How loud you or she is, from 0 to 1."""
    if window.face.state == "listening":
        return body.listener.level if body.listener else 0
    return speech.level if speech else next((one.level for one in asides if one.level), 0)


def words():
    """The words she is saying right now."""
    if piece or not speech:
        return piece
    sentence, done = speech.saying
    pieces = textwrap.wrap(sentence, PIECE)
    for one in pieces:
        done -= len(one) / sum(map(len, pieces))
        if done < 0:
            return one
    return pieces[-1] if pieces else ""


# ---------- What she does ----------

def complain(problems):
    """Show what went wrong. The bubble gets a short version."""
    for problem in problems:
        print(f"({problem})")
    if problems:
        short = "I can't hear you." if "listen" in problems[0] else "I have no voice right now."
        window.tell("trouble", short,
                    "\n".join(problem[0].upper() + problem[1:] for problem in problems))


def judge(before, text, emotion):
    """Find out how you treated her, and change her mood."""
    try:
        label, how = brain.judge(before, text)
    except (OSError, HTTPException, ValueError, KeyError):  # she fell asleep meanwhile
        log.error("finding out how you treated her")
        return
    feelings.feel(label, how, laughed=emotion in ("happy", "playful"), words=text)
    debug(f"you were: {label}{f' ({how})' if label in ('rude', 'kind') else ''} | mood {feelings.mood():.0f}")


def start_judging(*about):
    """Do it at the same time, so nothing waits for it."""
    global judging
    if feelings.on() and not hidden(about[1]):  # the window already counted the pokes. Without moods she doesn't ask
        judging = threading.Thread(target=judge, args=about, daemon=True)
        judging.start()


def learn():
    """Look for facts about you in the messages she hasn't looked through yet, until you want something."""
    def ask(*about):
        if busy.is_set():
            raise Interrupted
        return brain.question(*about)

    while message := memory.waiting():
        try:
            for what in memory.look(message, ask):
                debug(what)
        except (Interrupted, HTTPException, OSError) as error:
            if not isinstance(error, Interrupted):
                log.error("looking for facts")
            if not isinstance(error, HTTPError):
                return  # this message stays for later. Maybe she fell asleep
        except (ValueError, KeyError):  # she can't make sense of this one, and trying again would not help
            log.error("looking for facts")
        memory.unchecked.remove(message)
        memory.save_chats(brain.history)


def stop_learning():
    """Let the AI do something else. It only finishes the question it is at, about 0.3 seconds."""
    busy.set()
    if learning:
        learning.join()


def note_for(text, typed):
    """Do what they want, and find out what else she should know for this message.

    Returns that, and "sleep" if she should nap after answering, or ""."""
    if text == BACK:
        return f"They were away for {how_long(gone)}.", ""
    if text == WOKE:
        return f"You slept for {how_long(gone)}.", ""
    if alarms.note(text):
        return alarms.note(text), ""
    if hidden(text):
        return "", ""
    memory.later(brain.last_words(), text)  # it is saved together with the chat
    did, sleepy = act(text)
    # "what timers do I have?" was taken as something she can't do. Not for plans words: "add a meeting to my calendar" really is one
    if actions.only_cant(did) and alarms.ASKED.search(text.lower()):
        did = ""
    known = " ".join(filter(None, (alarms.running(text) if not did else "", alarms.missed_note())))  # her timers, if you talk about them
    if did:
        return " ".join(filter(None, (did, known))), "sleep" if sleepy else ""  # the rest can wait until the next message
    did = web.NOT_LOOKED  # otherwise she sometimes says she searched, also when the chat has no lookups
    return " ".join(filter(None, (did, known, memory.remind(text)))), ""


def act(text):
    """Do what you want on the laptop. Returns what she should know about it, and if she has to sleep after her answer."""
    began = time.perf_counter()
    try:
        last = brain.history[-2]["content"] if len(brain.history) > 1 else ""  # the message before her last answer
        looked = (web.found_in(last) or "-") if web.LOOKED in last else ""  # what her last lookup found
        some = actions.pick(brain.last_words(), text, brain.question, brain.call, looked, brain.lately(), brain.turns())
    except (OSError, HTTPException, ValueError, KeyError):  # then she only talks
        log.error("finding out what to do")
        return "", False
    debug(f"{', '.join(' '.join(filter(None, one.values())) for one in some) or 'nothing to do'} | {time.perf_counter() - began:.2f}s")
    return actions.do(some, brain.question, step, short=not brain.on_card, earlier=brain.lately(), tell=tell, text=text)


def step(kind, detail=""):
    """Show what she is doing while she finds something out, see steps.KINDS. Stops her if you want something else."""
    global held
    check()
    debug(f"{kind} {detail}".strip())
    if aside and aside.is_alive():  # her words stay on the island while she says them
        held = (kind, detail)
    else:
        window.tell("step", kind, detail)


def tell(words):
    """Say something while she goes on finding it out, like what she found so far. She doesn't wait for it."""
    global aside
    debug(f"says meanwhile: {words}")
    before, turn = aside, hushed

    def say():
        global held
        if before:
            before.join()
        if turn != hushed:  # you wanted something else meanwhile
            return
        window.tell("step", "say", words)
        if voice.kind() == "none":  # then the words are only on the island, long enough to read them
            time.sleep(max(1.5, len(words) / READING))
        else:
            speaking = voice.Speech()
            asides.append(speaking)
            speaking.finish(words, None, lambda: None)
        if held and threading.current_thread() is aside:  # what she is doing now
            window.tell("step", *held)
            held = None

    aside = threading.Thread(target=say, daemon=True)
    aside.start()


def hush():
    """Stop what she says meanwhile."""
    global aside, held, hushed
    hushed += 1
    for one in asides:
        one.stop()
    asides.clear()
    aside = held = None


def answer(text, typed=True):
    """Show and speak the answer while the AI writes it."""
    global speech, piece, aside
    stop_learning()
    if not hidden(text):
        alarms.dismiss()  # you saw the reminder
    if text == POKED:
        if feelings.on():  # without moods it doesn't annoy her
            window.tell("annoyed")
    elif text not in (HELLO, BACK, WOKE) and not hidden(text):  # then she still looks around, because she just woke up
        window.tell("thinking", text)
    print(heard(text))
    emotion = pace = None
    shown = 0
    speaking = False
    speech = None
    todo = ""

    def watch():
        """Show her mood when she starts to speak."""
        nonlocal speaking
        check()
        if speech.started and not speaking:
            speaking = True
            window.tell("speaking", emotion or "neutral")
            window.tell("words", told)

    def show(new_emotion, new_pace, say):
        nonlocal emotion, pace, shown, told
        if not shown:
            emotion, pace = new_emotion, new_pace
            print(f"chel: ({emotion}, {pace}) ", end="")
            speech.speed, speech.emotion = voice.SPEEDS[pace], emotion
        print(say[shown:], end="", flush=True)
        shown, told = len(say), say
        speech.hear(say)
        watch()
        if speaking:
            window.tell("words", say)

    told = ""
    judged = False
    try:
        problems = body.ready(check)
        asked = time.perf_counter()
        if judging:
            judging.join()  # your last message counts first. The AI can only do one thing at a time anyway
        if not hidden(text) and (name := find_name(text, typed)):
            debug(f"this is {name}")
        before = brain.last_words()
        more, todo = note_for(text, typed)
        speech = voice.Speech(after=aside)  # she first finishes what she said meanwhile
        aside = None  # so it doesn't show her steps again when it is done
        if more:
            debug(more)
        careful = (web.careful, web.plainly(more)) if web.LOOKED in more else None  # then she checks what she says first
        if actions.undone(more):  # she must not say it happened
            careful = (actions.honest(brain.question), actions.HONESTLY)
        elif web.NOT_LOOKED in more and actions.asked:  # they wanted something, but she did nothing: she must not say she did
            careful = (actions.honest(brain.question, tried=False), actions.NOT_DONE)
        result = brain.ask(text, show, more, careful=careful)
        if result:
            rest = result["say"][speech.used:]
        else:
            rest = told = SORRY
            speech.drop()
            print(f"... {SORRY}", end="")
        print()
        written = time.perf_counter()
        start_judging(before, text, emotion)
        judged = True
        problem = speech.finish(
            rest,
            started=lambda spoke: debug(f"text {written - asked:.2f}s | spoke after {spoke - asked:.2f}s"),
            check=watch,
        )
        if problem:
            if voice.kind() != "none":  # you picked that yourself
                problems = problems or [f"no voice: {problem}"]
            if not speaking:
                read_silently(told, emotion)
        window.tell("done")
        complain(problems)
        if todo == "sleep":
            wishes.put(("nap", ""))
    except Interrupted:
        hush()
        said = speech.stop() if speech else ""
        if told == SORRY:
            pass  # that answer is already forgotten
        elif speech:
            brain.cut_off(emotion, pace, said)
            if not judged:
                start_judging(before, text, emotion)
        else:  # she was still waking up
            if not hidden(text):
                memory.later(brain.last_words(), text)
            brain.hear(text)
        print()
        debug(f"you interrupted her after: {said or '(nothing)'}")
        window.tell("rest")
    finally:
        piece = ""
        asides[:] = [one for one in asides if one.player.is_alive()]


def try_voice():
    """Let you hear the voice you picked. She doesn't remember saying this."""
    global speech
    stop_learning()
    while new_voice.is_set():  # maybe you are still going through the list
        new_voice.clear()
        time.sleep(0.3)
    speaking, hello = False, voice.HELLO

    def watch():
        nonlocal speaking
        check()
        if new_voice.is_set():  # you already picked the next one
            raise Interrupted
        if speech.started and not speaking:
            speaking = True
            window.tell("speaking", "happy")
            window.tell("words", hello)

    speech = voice.Speech()
    try:
        problem = speech.finish(hello, None, watch)
        window.tell("done")
        complain([f"no voice: {problem}"] if problem and voice.kind() != "none" else [])
    except Interrupted:
        speech.stop()
        window.tell("rest")


TOO_OLD = 30  # seconds: news from Claude Code that waited longer than this, because she was busy, isn't said any more


def announce(news):
    """Claude Code has news (claude.py, in its thread). She says it when she is free, see say_news()."""
    words = claude.to_say(news, switched_on=settings.values["claude"] and settings.values["claude aloud"],
                          fullscreen=presence.fullscreen(), in_front=claude.in_front)
    if words:
        heard_news.put((words, time.monotonic()))


def say_news(words):
    """Say Claude Code's news with fixed words. She doesn't remember saying this, like the voice you try."""
    global speech
    debug(f"says: {words}")
    if voice.kind() == "none":
        try:
            read_silently(words, "neutral")
        except Interrupted:
            pass
        window.tell("rest")
        return
    speaking = False

    def watch():
        nonlocal speaking
        check()
        if speech.started and not speaking:
            speaking = True
            window.tell("speaking", "neutral")
            window.tell("words", words)

    speech = voice.Speech()
    try:
        speech.finish(words, None, watch)
        window.tell("done")
    except Interrupted:
        speech.stop()
        window.tell("rest")


def find_name(text, typed):
    """Find out if you say who you are."""
    try:
        return names.introduce(text, typed)
    except (OSError, HTTPException, ValueError, KeyError):  # then she doesn't know it yet
        log.error("looking for a name")
        return ""


def read_silently(text, emotion):
    """She has no voice, so show her words in the bubble for as long as it takes to read them."""
    global piece
    for piece in textwrap.wrap(text, PIECE):
        if window.face.state != "speaking":
            window.tell("speaking", emotion or "neutral")
            window.tell("words", text)
        until = time.perf_counter() + max(1, len(piece) / READING)
        while time.perf_counter() < until:
            time.sleep(0.02)
            check()


def listen():
    """Record you while you hold the key. Returns your words, or "" if there were none."""
    window.tell("listening")
    chime.play("listening")
    sound = body.listener.record()
    if sound is None:  # only a short press
        window.tell("waking" if body.waking() else "rest")
        return ""
    window.tell("thinking", "...")
    began = time.perf_counter()
    text = body.listener.understand(sound)
    log.write(f"heard: {text!r} | {len(sound) / ears.RATE:.1f}s of sound, loudest {abs(sound).max():.3f} | {time.perf_counter() - began:.2f}s")
    if text:
        chime.play("understood")
    else:
        silent = body.listener.silent(sound)
        problem = "I heard nothing. Is the mic on?" if silent else "I couldn't hear what you said."
        print(f"({problem})")
        window.tell("trouble", problem)
    return text


def wait():
    """Wait until you want something. Returns one of the wishes, or ("doze", "") if you went away."""
    global learning
    waking = body.waking()
    quiet = time.monotonic()  # since when you are quiet
    if body.listener:
        body.listener.forget()
    while wishes.empty():
        if waking and not body.waking():
            waking = False
            problems = body.ready(check)
            window.tell("awake")
            complain(problems)
        if new_voice.is_set() and not waking:
            try_voice()
            quiet = time.monotonic()
        if body.key_held():
            busy.set()
            if text := listen():
                return "said", text
            quiet = time.monotonic()
        if window.open:  # maybe you are going to type
            busy.set()
            quiet = time.monotonic()
        if memory.waiting() and not waking and time.monotonic() - quiet > memory.QUIET:
            quiet = time.monotonic()  # if it fails, she tries again after the same time
            if not (learning and learning.is_alive()):
                busy.clear()
                learning = threading.Thread(target=learn, daemon=True)
                learning.start()
        if presence.away() > SLEEP_AFTER:
            return "doze", ""
        if not heard_news.empty() and not waking:  # she is free now
            return "announce", heard_news.get()
        time.sleep(0.01)
    return wishes.get()


def sleep(only_until_back=False, why="", short=""):
    """Switch everything off until you want something. Returns your wish.

    only_until_back: also wake up when you are back, unless you are in a fullscreen game or video.
    Pressing the key to talk a few times wakes her like poking does, but she doesn't mind.
    A nap you chose yourself is never ended by anything else, so a game is not disturbed."""
    global gone
    if not short:  # otherwise she first says what went wrong
        window.tell("nap")
    busy.set()
    body.sleep()
    if speech:
        speech.engine = None  # otherwise the light voice stays in RAM
    stop_learning()
    window.tell("off", why, short)
    print("(asleep)")
    held = presence.held()  # maybe you still hold it from before
    presses = []  # when you pressed it
    left = time.time() - presence.away()  # when you last touched anything
    began = time.time()
    while True:
        while wishes.empty():
            new_voice.clear()  # she has it when she wakes up
            while not heard_news.empty():  # Claude Code's news is only said while she is awake
                heard_news.get()
            if only_until_back and presence.away() < 1 and not presence.fullscreen():
                gone = (time.time() - left) / 60
                return "back", ""
            before, held = held, presence.held()
            if held and not before and not presence.fullscreen():
                now = time.monotonic()
                presses = [press for press in presses if now - press < PRESS_TIME] + [now]
                if len(presses) >= PRESSES:
                    gone = (time.time() - began) / 60
                    return "wake", ""
                window.tell("peek")
            time.sleep(0.02)  # short, so it sees a quick press
        wish = wishes.get()
        if wish[0] != "nap":
            gone = (time.time() - began) / 60
            return wish


def how_long(minutes):
    """Minutes in words, for her."""
    if minutes < 90:
        return f"{max(1, round(minutes))} minutes"
    return f"about {round(minutes / 60)} hours"


def wants_to_greet():
    """She woke up. Does she feel like saying something? Not always, and less when she is upset."""
    chance = BACK_CHANCE.get(feelings.level()[0], OTHERWISE) + (MORE if gone >= LONG_GONE else 0)
    return random.random() < chance


def wants_to_comment():
    """You dropped files on her. Does she say something? Sometimes, less when upset, and not again right away."""
    global commented
    now = time.monotonic()
    if now - commented < SHELF_QUIET or presence.fullscreen():
        return False
    if random.random() >= SHELF_CHANCE.get(feelings.level()[0], OTHERWISE):
        return False
    commented = now
    return True


commented = -SHELF_QUIET  # when she last said something about a drop


def greeting(kind, new):
    """What she is told to say something about now that she is awake, or None if she doesn't feel like it.

    new: you just started the program. She doesn't always greet then either, like after a nap: it depends on her mood."""
    hello = (HELLO if kind == "wake" else None) if new else {"back": BACK, "wake": WOKE}.get(kind)
    return hello if hello and wants_to_greet() else None


def wake():
    print("Waking up...")
    window.tell("waking")
    hands.look()
    body.wake()  # you can already talk or type meanwhile


def is_hidden(message, what):
    return message["content"].split("\n")[1:] == [what]  # the first line is the note about her mood


def drop_last(what):
    """Forget the last time you poked or started her, and what she said."""
    for at, message in enumerate(brain.history):
        if is_hidden(message, what):
            del brain.history[at:at + 2]
            break


def react(what=POKED):
    """You poked or started her, so she says something about it.

    She only remembers the last time, so you can talk about it. With more of them she says the same line again and again."""
    drop_last(what)
    answer(what)
    if brain.history and is_hidden(brain.history[-1], what):  # you interrupted her before she said anything
        brain.history.pop()
        memory.save_chats(brain.history)


def react_awake(what=POKED):
    """You poked her until she woke up, or started her. Once she is awake, she says something about it."""
    try:
        problems = body.ready(check)
    except Interrupted:  # you already want something else
        return
    body.problems.extend(problems)  # answer() shows them
    window.tell("awake")
    react(what)


def went_off(one):
    """The clock in alarms.py: a timer, alarm or reminder is due. Its sound already plays."""
    text = alarms.told(one)
    labels[text] = alarms.label(one)
    wishes.put(("ring", text))


def ring(text, asleep):
    """It went off. She waits until you stop the sound, then says it. Returns True if she can't say it, because she has no parts.

    You stop it with the key, by clicking her (window.poke) or by typing. Otherwise it stops after alarms.RING_FOR."""
    able = parts.ready() and settings.values["talk"] and settings.values["asked"]  # with her AI off: only the sound
    try:
        if asleep and able:
            wake()  # it rings meanwhile, so she is ready sooner
        window.tell("ringing", labels.pop(text, ""))
        alarms.wait_for_silence(lambda: presence.held() or not wishes.empty())
        while presence.held():  # so letting go doesn't start listening
            time.sleep(0.02)
        if not able:
            return True
        debug("it went off")
        if asleep:
            react_awake(text)
        else:
            answer(text)
        return False
    finally:
        alarms.pending.clear()  # now the next one can go off


def without_ai():
    """Her AI is switched off (or you haven't answered "Do you want to talk to me?" yet): nothing of hers is loaded,
    the island and its tools work, timers still ring. Returns the wish that ends it: "wake" when it is switched on, or "quit"."""
    busy.set()
    body.sleep()
    if speech:
        speech.engine = None
    stop_learning()
    window.tell("no ai")
    print("(her AI is off)")
    while True:
        kind, text = wishes.get()
        if kind == "quit":
            return kind, text
        if kind == "ring":
            ring(text, True)  # the sound and the island; she can't say it
            window.tell("no ai")
        if settings.values["talk"] and settings.values["asked"]:
            return "wake", ""


def live():
    """Everything she does, until you quit."""
    wish = "wake", ""
    asleep = new = True  # new: you just started the program
    slept = "nap"  # how she fell asleep: "nap" or "doze"
    while wish[0] != "quit":
        kind, text = wish
        log.write(f"wish: {kind}")
        try:
            was_asleep = asleep
            if not (settings.values["talk"] and settings.values["asked"]):  # her AI is switched off
                wish = without_ai()
                asleep, new = True, False
                continue
            if kind == "ring":  # after a nap she naps again, so a game is not disturbed for long
                if ring(text, asleep) or asleep and slept == "nap" or asleep and presence.away() > 60:
                    asleep = True
                    wish = sleep(only_until_back=slept == "doze")
                    continue
                asleep = False
                wish = wait()
                continue
            if asleep and kind in ("wake", "back", "say", "poked") and not parts.ready():
                window.tell("parts")
                if window.settings_window.components.wanted:  # she is getting them by herself, see window.first_answer()
                    wish = sleep(why="Getting my parts. You can keep using your PC.", short="Getting my parts.")
                else:
                    wish = sleep(why="I need some parts first. Pick a setup in the components window.", short="I need some parts first.")
                continue
            if asleep and kind in ("wake", "back", "say", "poked"):
                asleep = False
                hello = greeting(kind, new)
                if kind in ("back", "wake"):
                    what = "you started her" if new else "you were away" if kind == "back" else "she slept"
                    debug(f"{what}{'' if new else ' ' + how_long(gone)}, she {'says something' if hello else 'stays quiet'}")
                if not settings.values["hello"] or presence.fullscreen():
                    hello = None
                new = False
                if hello:
                    drop_last(hello)  # before the AI reads the chat, or it would have to read it again
                wake()
                if hello:
                    react_awake(hello)
            if kind in ("nap", "doze"):
                asleep, slept = True, kind
                wish = sleep(only_until_back=kind == "doze")
                continue
            if kind == "announce":
                if not asleep and time.monotonic() - text[1] < TOO_OLD:
                    say_news(text[0])
            elif kind in ("say", "said"):
                answer(text, typed=kind == "say")
            elif kind == "poked":
                react_awake() if was_asleep else react()
            elif kind == "shelved":
                if not asleep and wants_to_comment():
                    answer(shelf.dropped(text))
            wish = wait()
        except Exception as error:  # for example the AI crashed. Switch everything off, so that waking her starts clean
            if speech:
                speech.stop()
            print(f"\n(something broke: {type(error).__name__}: {error})")
            log.error(f"doing this: {kind}")
            asleep, slept = True, "nap"
            wish = sleep(why="Something in me stopped working. Wake me to try again.", short="Something broke.")
    window.pressed.emit("bye")


def main():
    global window
    ctypes.windll.kernel32.CreateMutexW(None, False, "Chel is running")
    if ctypes.windll.kernel32.GetLastError() == 183:  # it existed already
        sys.exit("Chel is already running.")
    moved = home.move_old()  # her files used to be next to her code
    log.start()
    if moved:
        log.write(f"moved to {home.DATA}: {', '.join(moved)}")
    settings.load()
    log.write(f"settings: {settings.values}")
    feelings.load()
    brain.load()
    alarms.load()
    music.start()
    alerts.start()
    claude.start(announce)
    google_calendar.load()
    shelf.load()
    clips.load()
    google_calendar.start()
    system.start()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    window = Window()
    window.loudness, window.words, window.progress = loudness, words, body.progress
    window.try_voice = new_voice.set
    window.stop_ringing, window.alarm = alarms.stop, alarms.state
    window.typed.connect(lambda text: wishes.put(("say", text)))
    window.pressed.connect(lambda name: app.quit() if name == "bye" else wishes.put((name, "")))
    window.shelved.connect(lambda names: wishes.put(("shelved", names)))
    tray = Tray(window)
    signal.signal(signal.SIGINT, lambda *_: wishes.put(("quit", "")))  # Ctrl+C in the console
    life = threading.Thread(target=live, daemon=True)
    life.start()
    threading.Thread(target=alarms.watch, args=(went_off,), daemon=True).start()
    try:
        app.exec()
    finally:
        tray.hide()  # otherwise it stays there until you move the mouse over it
        wishes.put(("quit", ""))
        life.join(5)
        body.sleep()


if __name__ == "__main__":
    main()
