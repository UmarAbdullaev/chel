"""Starts Chel. The window and her eyes run in the main thread, everything she does runs in a second one (live).

Start her with "python chel.py" to read along, or with "pythonw chel.py" without a console."""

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

import body
import brain
import chime
import feelings
import memory
import presence
import settings
import voice
from window import Window

DEBUG = True  # show how long the text and the voice took
SORRY = "Sorry, I rambled too long. Ask me again?"
SLEEP_AFTER = 30 * 60  # seconds without touching the mouse or the keyboard until she switches everything off
PIECE = 27  # how many letters of what she says are in the bubble at once
READING = 15  # letters per second, when she has no voice and only shows the words

POKED = "*keeps poking you in the eyes*"  # what she gets to read when you do that, as if you had typed it

wishes = queue.Queue()  # what you did in her window: ("say", words), or ("nap", ""), ("wake", ""), ("poked", "") or ("quit", "")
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
        window.tell("trouble", "I can't hear you." if "listen" in problems[0] else "I have no voice right now.",
                    "\n".join(problem[0].upper() + problem[1:] for problem in problems))


def judge(before, text, emotion):
    """Find out how you treated her, and change her mood."""
    try:
        label, how = brain.judge(before, text)
    except (OSError, HTTPException, ValueError, KeyError):  # she fell asleep meanwhile
        return
    feelings.feel(label, how, laughed=emotion in ("happy", "playful"), words=text)
    debug(f"you were: {label}{f' ({how})' if label in ('rude', 'kind') else ''} | mood {feelings.mood():.0f}")


def start_judging(*about):
    """Do it at the same time, so nothing waits for it."""
    global judging
    if about[1] != POKED:  # the window already counted the pokes
        judging = threading.Thread(target=judge, args=about, daemon=True)
        judging.start()


def learn():
    """Look for facts about you in the messages she hasn't looked through yet, until you want something."""
    def ask(*about):
        if busy.is_set():
            raise Interrupted
        return brain.question(*about)

    while memory.unchecked:
        try:
            for what in memory.look(memory.unchecked[0], ask):
                debug(what)
        except (Interrupted, HTTPException, OSError) as error:
            if not isinstance(error, HTTPError):
                return  # this message stays for later. Maybe she fell asleep
        except (ValueError, KeyError):  # she can't make sense of this one, and trying again would not help
            pass
        memory.unchecked.pop(0)
        memory.save_chat(brain.history)


def stop_learning():
    """Let the AI do something else. It only finishes the question it is at, about 0.3 seconds."""
    busy.set()
    if learning:
        learning.join()


def answer(text):
    """Show and speak the answer while the AI writes it."""
    global speech, piece
    stop_learning()
    if text != POKED:
        memory.later(brain.last_words(), text)  # it is saved together with the chat
    if text == POKED:
        window.tell("annoyed")
    else:
        window.tell("thinking", text)
    print(f"you:  {text}")
    emotion = pace = None
    shown = 0
    speaking = False
    speech = None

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
        before = brain.last_words()
        speech = voice.Speech()
        more = "" if text == POKED else memory.remind(text)
        if more:
            debug(more)
        result = brain.ask(text, show, more)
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
            problems = problems or [f"no voice: {problem}"]
            if not speaking:
                read_silently(told, emotion)
        window.tell("done")
        complain(problems)
    except Interrupted:
        said = speech.stop() if speech else ""
        if told == SORRY:
            pass  # that answer is already forgotten
        elif speech:
            brain.cut_off(emotion, pace, said)
            if not judged:
                start_judging(before, text, emotion)
        else:  # she was still waking up
            brain.hear(text)
        print()
        debug(f"you interrupted her after: {said or '(nothing)'}")
        window.tell("rest")
    finally:
        piece = ""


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
    text = body.listener.understand(sound)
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
        if body.key_held():
            busy.set()
            if text := listen():
                return "say", text
            quiet = time.monotonic()
        if window.open:  # maybe you are going to type
            busy.set()
            quiet = time.monotonic()
        if memory.unchecked and not waking and time.monotonic() - quiet > memory.QUIET:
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
    A nap you chose yourself is never ended by anything else, so a game is not disturbed."""
    if not short:  # otherwise she first says what went wrong
        window.tell("nap")
    busy.set()
    body.sleep()
    stop_learning()
    window.tell("off", why, short)
    print("(asleep)")
    held = False
    while True:
        while wishes.empty():
            if only_until_back and presence.away() < 1 and not presence.fullscreen():
                return "wake", ""
            if presence.held() and not held:
                window.tell("peek")
            held = presence.held()
            time.sleep(0.05)
        wish = wishes.get()
        if wish[0] != "nap":
            return wish


def wake():
    print("Waking up...")
    window.tell("waking")
    body.wake()  # you can already talk or type meanwhile


def react():
    """You poked her, so she says something about it.

    She only remembers the last time, so you can talk about it. With more of them she says the same line again and again."""
    def poked(message):
        return message["content"].split("\n")[1:] == [POKED]  # the first line is the note about her mood

    for at, message in enumerate(brain.history):
        if poked(message):
            del brain.history[at:at + 2]  # the poke and what she said
            break
    answer(POKED)
    if brain.history and poked(brain.history[-1]):  # you interrupted her before she said anything
        brain.history.pop()
        memory.save_chat(brain.history)


def annoyed_awake():
    """You poked her until she woke up. Once she is awake, she tells you what she thinks of that."""
    try:
        problems = body.ready(check)
    except Interrupted:  # you already want something else
        return
    body.problems.extend(problems)  # answer() shows them
    window.tell("awake")
    react()


def live():
    """Everything she does, until you quit."""
    wish = "wake", ""
    asleep = True
    while wish[0] != "quit":
        kind, text = wish
        try:
            was_asleep = asleep
            if asleep and kind in ("wake", "say", "poked"):
                asleep = False
                wake()
            if kind in ("nap", "doze"):
                asleep = True
                wish = sleep(only_until_back=kind == "doze")
                continue
            if kind == "say":
                answer(text)
            elif kind == "poked":
                annoyed_awake() if was_asleep else react()
            wish = wait()
        except Exception as error:  # for example the AI crashed. Switch everything off, so that waking her starts clean
            if speech:
                speech.stop()
            print(f"\n(something broke: {type(error).__name__}: {error})")
            asleep = True
            wish = sleep(why="Something in me stopped working. Wake me to try again.", short="Something broke.")
    window.pressed.emit("bye")


def main():
    global window
    ctypes.windll.kernel32.CreateMutexW(None, False, "Chel is running")
    if ctypes.windll.kernel32.GetLastError() == 183:  # it existed already
        sys.exit("Chel is already running.")
    settings.load()
    feelings.load()
    brain.load()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    window = Window()
    window.loudness, window.words, window.progress = loudness, words, body.progress
    window.typed.connect(lambda text: wishes.put(("say", text)))
    window.pressed.connect(lambda name: app.quit() if name == "bye" else wishes.put((name, "")))
    signal.signal(signal.SIGINT, lambda *_: wishes.put(("quit", "")))  # Ctrl+C in the console
    life = threading.Thread(target=live, daemon=True)
    life.start()
    try:
        app.exec()
    finally:
        wishes.put(("quit", ""))
        life.join(5)
        body.sleep()


if __name__ == "__main__":
    main()
