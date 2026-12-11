"""Writes down everything she does, in the logs folder. Every start makes a new file, so you can find out later what went wrong.

Everything that is printed is in it, and also what is only for the file: what the AI was asked and what it answered,
how alike the voices were, and every error. Her AI and Mimvox have their own files next to it.
It is as private as chat.json. It never leaves the PC, and sound is not saved."""

import faulthandler
import re
import sys
import threading
import time
import traceback
from pathlib import Path

FOLDER = Path(__file__).parents[1] / "logs"
KEEP = 20  # how many starts are kept. Older ones are deleted

started = time.strftime("%Y-%m-%d %H-%M-%S")
lock = threading.Lock()
seen = set()  # the long texts that are already in the file
file = None


def path(name="chel"):
    """The file for this start. name: whose it is."""
    FOLDER.mkdir(exist_ok=True)
    return FOLDER / f"{started} {name}.txt"


def start():
    """Begin the file. Before this, nothing is written."""
    global file
    try:
        file = open(path(), "a", encoding="utf-8", buffering=1)
        starts = sorted({one.name[:len(started)] for one in FOLDER.glob("????-??-?? ??-??-?? *.txt")})
        for old in starts[:-KEEP]:
            for one in FOLDER.glob(f"{old} *.txt"):
                one.unlink()
    except OSError as error:
        print(f"(the log: {error})")
    if file:
        # Also when a model closes her without a Python error. Only the thread with the error: Windows sends a harmless 0x8001010d
        # in every run, and writing out the other threads while one was loading a file crashed her (3 times on 9 December).
        faulthandler.enable(file, all_threads=False)
        sys.stdout, sys.stderr = Both(sys.stdout), Both(sys.stderr)


def write(text):
    """Write something that is only for the file."""
    if not file:
        return
    now = time.time()
    when = time.strftime("%H:%M:%S", time.localtime(now)) + f".{int(now % 1 * 1000):03}"
    try:
        with lock:
            file.write(f"{when}  " + text.rstrip().replace("\n", "\n" + " " * 14) + "\n")
    except (OSError, ValueError):  # the disk is full, or she is closing
        pass


def once(text):
    """A long text: all of it the first time, and after that only its first line."""
    if text in seen:
        return text.split("\n")[0] + " [...]"
    seen.add(text)
    return text


def error(where):
    """Write down the error that just happened."""
    write(f"ERROR while {where}:\n{traceback.format_exc()}")


class Both:
    """Prints to the console, if there is one, and to the file."""

    def __init__(self, console):
        self.console = console
        self.line = ""

    def write(self, text):
        if self.console:
            try:
                self.console.write(text)
            except UnicodeEncodeError:  # a console that can't show a letter, like a non-breaking hyphen from Wikipedia, shows "?"
                encoding = self.console.encoding or "ascii"  # (it stopped her answer and she fell asleep, 11 December)
                self.console.write(text.encode(encoding, "replace").decode(encoding))
        *lines, self.line = (self.line + text).split("\n")
        for one in lines:
            if one := re.sub(r"\x1b\[\d*m", "", one).rstrip():
                write(one)
        return len(text)

    def flush(self):
        if self.console:
            self.console.flush()

    def isatty(self):
        return bool(self.console) and self.console.isatty()
