"""Clipboard history: the last bits of text you copied, to copy again from the Clipboard tab (12 December).

Kept only in memory, never in a file: copied text can be private. Copies that ask not to be remembered are skipped,
like passwords from a password manager (Windows' own clipboard history skips the same ones). Only text, for now.
"""

import re
import time

MOST = 10  # things in the list; the oldest goes when a new one comes
LONGEST = 20_000  # characters; longer copies are skipped, they are rarely worth copying again
# What password managers put next to a password, so clipboard histories leave it alone
PRIVATE = ("ExcludeClipboardContentFromMonitorProcessing", "CanIncludeInClipboardHistory", "Clipboard Viewer Ignore")

items = []  # (text, when), newest first
changed = 0  # goes up whenever the list changes, so the tab knows to redraw


def touch():
    global changed
    changed += 1


def private(formats):
    """Does the copy ask not to be remembered? formats: the names Qt gives for what is on the clipboard."""
    return any(name in one for one in formats for name in PRIVATE)


def copied(text, formats=(), now=None):
    """Something was copied. Returns True if it went into the list."""
    global items
    if not text or not text.strip() or len(text) > LONGEST or private(formats):
        return False
    when = time.time() if now is None else now
    items = [(text, when)] + [one for one in items if one[0] != text]
    del items[MOST:]
    touch()
    return True


def remove(text):
    global items
    items = [one for one in items if one[0] != text]
    touch()


def clear():
    global items
    items = []
    touch()


def short(text):
    """One line for the list: the spaces and line breaks squeezed."""
    return re.sub(r"\s+", " ", text).strip()


def ago(when, now=None):
    """'now', '5 min', '2 h', 'yesterday'."""
    seconds = (time.time() if now is None else now) - when
    if seconds < 60:
        return "now"
    if seconds < 3600:
        return f"{int(seconds // 60)} min"
    if seconds < 86400:
        return f"{int(seconds // 3600)} h"
    return "yesterday" if seconds < 2 * 86400 else f"{int(seconds // 86400)} days"
