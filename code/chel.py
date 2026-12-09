"""Starts Chel. The window and her eyes run in the main thread, everything she does runs in a second one (live).

Start her with "python code/chel.py" to read along, or with "pythonw code/chel.py" without a console."""

import ctypes
import queue
import signal
import sys
import textwrap
import threading
import time
from http.client import HTTPException
from urllib.error import HTTPError

from PySide6.QtWidgets import QApplication

import actions
import body
import brain
import chime
import company
import feelings
import hands
import log
import memory
import parts
import people
import personality
import presence
import settings
import voice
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
HIDDEN = POKED, HELLO  # you didn't really say these

wishes = queue.Queue()  # what you want: ("say", words) if you typed, ("said", words) if you talked, or ("nap", ""), ("wake", ""), ("poked", "") or ("quit", "")
chores = queue.Queue()  # what you changed under People, see company.change(). She does it when she is done talking
new_voice = threading.Event()  # you picked another voice or personality, so she lets you hear it when she is done talking
speech = None  # what she is saying
piece = ""  # what is in the bubble when she has no voice
window = None
judging = None  # finds out how you treated her, while she talks
learning = None  # looks for facts about you, while you are quiet
busy = threading.Event()  # you want something, so looking for facts has to stop


class Interrupted(Exception):
    """You pressed the key, typed or pressed a button while she was answering."""


def check():
    """Stop answering if you want something else."""
    if body.key_held() or not wishes.empty():
        raise Interrupted


def debug(text):
    """Print a faint line."""
    if DEBUG:
        print(f"\x1b[2m      {text}\x1b[0m")


# ---------- What the island asks, many times a second ----------

def loudness():
    """How loud you or she is, from 0 to 1."""
    if window.face.state == "listening":
        return body.listener.level if body.listener else 0
    return speech.level if speech else 0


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
        short = ("I can't hear you." if "listen" in problems[0] else
                 "I can't tell voices apart." if "apart" in problems[0] else "I have no voice right now.")
        window.tell("trouble", short,
                    "\n".join(problem[0].upper() + problem[1:] for problem in problems))


def judge(before, text, emotion, who):
    """Find out how you treated her, and change her mood."""
    try:
        label, how = brain.judge(before, text)
    except (OSError, HTTPException, ValueError, KeyError):  # she fell asleep meanwhile
        log.error("finding out how you treated her")
        return
    feelings.feel(label, how, laughed=emotion in ("happy", "playful"), words=text, who=who)
    debug(f"you were: {label}{f' ({how})' if label in ('rude', 'kind') else ''} | mood {feelings.mood():.0f}")


def start_judging(*about):
    """Do it at the same time, so nothing waits for it."""
    global judging
    if about[1] not in HIDDEN:  # the window already counted the pokes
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
        memory.save_chats(brain.chats)


def stop_learning():
    """Let the AI do something else. It only finishes the question it is at, about 0.3 seconds."""
    busy.set()
    if learning:
        learning.join()


def do_chores():
    """Change what you changed under People."""
    while not chores.empty():
        stop_learning()
        company.change(*chores.get())


def note_for(text, typed):
    """Do what they want, and find out what else she should know for this message.

    Returns that, and if she has to ask for the name, forget them or sleep."""
    if text in HIDDEN:
        return "", ""
    if found := people.FORGET.fullmatch(text):
        only_voice = people.who == settings.values["owner"] and not memory.stranger(people.who) or found[1].lower() == "my voice"
        return people.FORGOT_VOICE if only_voice else people.FORGOT, "forget voice" if only_voice else "forget"
    if company.which():  # she only asks that
        return "", ""
    memory.later(people.who, brain.last_words(), text, people.voice(), people.run)  # it is saved together with the chat
    did, sleepy = act(text)
    if did:
        return did, "sleep" if sleepy else ""  # the rest can wait until the next message
    if people.should_ask(typed):
        return people.ASK, "ask"
    return memory.remind(people.who, text), ""


def act(text):
    """Do what you want on the laptop. Returns what she should know about it, and if she has to sleep after her answer."""
    began = time.perf_counter()
    try:
        some = actions.pick(brain.last_words(), text, brain.question)
    except (OSError, HTTPException, ValueError, KeyError):  # then she only talks
        log.error("finding out what to do")
        return "", False
    debug(f"{', '.join(' '.join(filter(None, one.values())) for one in some) or 'nothing to do'} | {time.perf_counter() - began:.2f}s")
    return actions.do(some)


def answer(text, typed=True):
    """Show and speak the answer while the AI writes it."""
    global speech, piece
    stop_learning()
    if typed:
        people.notice()  # otherwise people.hear() already did
    company.settle()
    if text == POKED:
        window.tell("annoyed")
    elif text != HELLO:  # then she still looks around, because she just woke up
        window.tell("thinking", text)
    print(f"you:  {text}")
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
            print(f"{brain.being.lower()}: ({emotion}, {pace}) ", end="")
            speech.speed = voice.SPEEDS[pace]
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
        if text not in HIDDEN and (name := find_name(text, typed)):
            debug(f"this is {name}")
        before = brain.last_words()
        more, todo = note_for(text, typed)
        speech = voice.Speech()
        if more:
            debug(more)
        result = brain.ask(text, show, more, exactly=company.which())
        if result:
            rest = result["say"][speech.used:]
        else:
            rest = told = SORRY
            speech.drop()
            print(f"... {SORRY}", end="")
        print()
        written = time.perf_counter()
        if todo == "ask" and people.ASKED.search(told):  # otherwise she asks next time
            people.did_ask()
        if not todo.startswith("forget"):
            start_judging(before, text, emotion, people.who)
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
        said = speech.stop() if speech else ""
        if told == SORRY:
            pass  # that answer is already forgotten
        elif speech:
            brain.cut_off(emotion, pace, said)
            if not judged:
                start_judging(before, text, emotion, people.who)
        else:  # she was still waking up
            if text not in HIDDEN:
                memory.later(people.who, brain.last_words(), text, people.voice(), people.run)
            brain.hear(text)
        print()
        debug(f"you interrupted her after: {said or '(nothing)'}")
        window.tell("rest")
    finally:
        piece = ""
        if todo == "forget voice":
            people.forget(people.who)
        elif todo == "forget":
            company.forget(people.who)


def read_ahead():
    """You picked another personality, so let the AI read that chat while she says hello. It takes about a second."""
    try:
        brain.read()
    except (OSError, HTTPException):  # she fell asleep meanwhile
        pass


def try_voice():
    """Let you hear the voice or the personality you picked. She doesn't remember saying this."""
    global speech
    stop_learning()
    while new_voice.is_set():  # maybe you are still going through the list
        new_voice.clear()
        time.sleep(0.3)
    speaking, hello, before = False, personality.hello(), brain.being

    def watch():
        nonlocal speaking
        check()
        if new_voice.is_set():  # you already picked the next one
            raise Interrupted
        if speech.started and not speaking:
            speaking = True
            window.tell("speaking", "happy")
            window.tell("words", hello)

    company.settle()
    if brain.being != before:
        threading.Thread(target=read_ahead, daemon=True).start()
    speech = voice.Speech()
    try:
        problem = speech.finish(hello, None, watch)
        window.tell("done")
        complain([f"no voice: {problem}"] if problem and voice.kind() != "none" else [])
    except Interrupted:
        speech.stop()
        window.tell("rest")


def find_name(text, typed):
    """Find out if you say who you are."""
    try:
        return company.introduce(text, typed)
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
    log.write(f"heard: {text!r} | {people.seconds(sound):.1f}s of sound, loudest {abs(sound).max():.3f} | {time.perf_counter() - began:.2f}s")
    if text:
        chime.play("understood")
        who = people.hear(sound)
        debug(f"voice: {'a stranger' if memory.stranger(who) else who}")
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
        do_chores()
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
        time.sleep(0.01)
    return wishes.get()


def sleep(only_until_back=False, why="", short=""):
    """Switch everything off until you want something. Returns your wish.

    only_until_back: also wake up when you are back, unless you are in a fullscreen game or video.
    Pressing the key to talk a few times wakes her like poking does, but she doesn't mind.
    A nap you chose yourself is never ended by anything else, so a game is not disturbed."""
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
    while True:
        while wishes.empty():
            do_chores()
            new_voice.clear()  # she has it when she wakes up
            if only_until_back and presence.away() < 1 and not presence.fullscreen():
                return "wake", ""
            before, held = held, presence.held()
            if held and not before and not presence.fullscreen():
                now = time.monotonic()
                presses = [press for press in presses if now - press < PRESS_TIME] + [now]
                if len(presses) >= PRESSES:
                    return "wake", ""
                window.tell("peek")
            time.sleep(0.02)  # short, so it sees a quick press
        wish = wishes.get()
        if wish[0] != "nap":
            return wish


def wake():
    print("Waking up...")
    window.tell("waking")
    company.settle()  # maybe you picked another personality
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
        memory.save_chats(brain.chats)


def react_awake(what=POKED):
    """You poked her until she woke up, or started her. Once she is awake, she says something about it."""
    try:
        problems = body.ready(check)
    except Interrupted:  # you already want something else
        return
    body.problems.extend(problems)  # answer() shows them
    window.tell("awake")
    react(what)


def live():
    """Everything she does, until you quit."""
    wish = "wake", ""
    asleep = new = True  # new: you just started the program
    while wish[0] != "quit":
        kind, text = wish
        log.write(f"wish: {kind}")
        try:
            was_asleep = asleep
            if asleep and kind in ("wake", "say", "poked") and not parts.ready():
                window.tell("parts")
                wish = sleep(why="I need some parts first. Pick a setup in the components window.", short="I need some parts first.")
                continue
            if asleep and kind in ("wake", "say", "poked"):
                asleep = False
                hello = new and kind == "wake" and settings.values["hello"] and not presence.fullscreen()
                new = False
                if hello:
                    drop_last(HELLO)  # before the AI reads the chat, or it would have to read it again
                wake()
                if hello:
                    react_awake(HELLO)
            if kind in ("nap", "doze"):
                asleep = True
                wish = sleep(only_until_back=kind == "doze")
                continue
            if kind in ("say", "said"):
                answer(text, typed=kind == "say")
            elif kind == "poked":
                react_awake() if was_asleep else react()
            wish = wait()
        except Exception as error:  # for example the AI crashed. Switch everything off, so that waking her starts clean
            if speech:
                speech.stop()
            print(f"\n(something broke: {type(error).__name__}: {error})")
            log.error(f"doing this: {kind}")
            asleep = True
            wish = sleep(why="Something in me stopped working. Wake me to try again.", short="Something broke.")
    window.pressed.emit("bye")


def main():
    global window
    ctypes.windll.kernel32.CreateMutexW(None, False, "Chel is running")
    if ctypes.windll.kernel32.GetLastError() == 183:  # it existed already
        sys.exit("Chel is already running.")
    log.start()
    settings.load()
    log.write(f"settings: {settings.values}")
    feelings.load()
    company.load()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    window = Window()
    window.loudness, window.words, window.progress = loudness, words, body.progress
    window.change_people = lambda *what: chores.put(what)
    window.try_voice = new_voice.set
    window.typed.connect(lambda text: wishes.put(("say", text)))
    window.pressed.connect(lambda name: app.quit() if name == "bye" else wishes.put((name, "")))
    tray = Tray(window)
    signal.signal(signal.SIGINT, lambda *_: wishes.put(("quit", "")))  # Ctrl+C in the console
    life = threading.Thread(target=live, daemon=True)
    life.start()
    try:
        app.exec()
    finally:
        tray.hide()  # otherwise it stays there until you move the mouse over it
        wishes.put(("quit", ""))
        life.join(5)
        body.sleep()


if __name__ == "__main__":
    main()
