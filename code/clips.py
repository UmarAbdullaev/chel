"""Clipboard history: the last things you copied (text, pictures and files), to copy again from the Clipboard tab.

12 December. Copies that ask not to be remembered are always skipped, like passwords from a password manager
(Windows' own clipboard history skips the same ones). With "Keep after a restart" on, the list is saved in
clipboard.dat, encrypted with your Windows login (DPAPI): only you, on this PC, can read it.
"""

import base64
import ctypes
import hashlib
import json
import re
import time
from ctypes import wintypes

import settings
from dataclasses import dataclass, field
from pathlib import Path

FILE = Path(__file__).parents[1] / "clipboard.dat"
MOST = 10  # things in the list; the oldest goes when a new one comes
LONGEST = 20_000  # characters; longer text is skipped, it is rarely worth copying again
BIGGEST = 6_000_000  # bytes of PNG; bigger pictures are skipped, so the saved file stays small
# What password managers put next to a password, so clipboard histories leave it alone
PRIVATE = ("ExcludeClipboardContentFromMonitorProcessing", "Clipboard Viewer Ignore")
# This one is a yes or a no: 0 from a password manager, 1 from the Snipping Tool (12 December: screenshots were skipped)
ASKS_HISTORY = "CanIncludeInClipboardHistory"


@dataclass
class Clip:
    kind: str  # "text", "image" or "files"
    when: float
    text: str = ""  # for text
    png: bytes = b""  # for a picture
    files: list = field(default_factory=list)  # for files: their paths

    def picture_file(self):
        """One picture file (claude_icon.png): the tab shows the picture, not the file's icon."""
        return self.kind == "files" and len(self.files) == 1 and is_picture(self.files[0])

    def key(self):
        """What makes two copies the same one."""
        if self.kind == "image":
            return "image:" + hashlib.sha1(self.png).hexdigest()
        if self.kind == "files":
            return "files:" + "|".join(self.files)
        return "text:" + self.text

    def words(self):
        """One line for the list."""
        if self.kind == "image":
            return "Picture"
        if self.kind == "files":
            names = [Path(one).name for one in self.files]
            return names[0] if len(names) == 1 else f"{len(names)} files: " + ", ".join(names[:3]) + ("…" if len(names) > 3 else "")
        return short(self.text)


items = []  # Clips, newest first
changed = 0  # goes up whenever the list changes, so the tab knows to redraw


def keep():
    return bool(settings.values.get("clipboard keep", True))


def touch():
    global changed
    changed += 1
    if keep():
        save()


def follow_setting():
    """Once a second: with "Keep it after a restart" off, nothing stays on the disk. Switched on: saved now."""
    if not keep() and FILE.exists():
        forget_file()
    elif keep() and items and not FILE.exists():
        save()


def private(formats, says_no=False):
    """Does the copy ask not to be remembered? formats: the names Qt gives for what is on the clipboard.
    says_no: its CanIncludeInClipboardHistory is there and says 0 (see history_answer())."""
    return says_no or any(name in one for one in formats for name in PRIVATE)


def says_no(formats, read):
    """Is CanIncludeInClipboardHistory there with a 0? read(format) gives a format's bytes."""
    for one in formats:
        if ASKS_HISTORY in one:
            value = bytes(read(one))[:4]
            return len(value) == 4 and int.from_bytes(value, "little") == 0
    return False


def add(clip):
    global items
    key = clip.key()
    items = [clip] + [one for one in items if one.key() != key]
    del items[MOST:]
    touch()
    return True


def copied(text, formats=(), now=None, no=False):
    """Text was copied. Returns True if it went into the list. no: it asked not to be kept (see says_no())."""
    if not text or not text.strip() or len(text) > LONGEST or private(formats, no):
        return False
    return add(Clip("text", time.time() if now is None else now, text=text))


def copied_image(png, formats=(), now=None, no=False):
    """A picture was copied, as PNG bytes."""
    if not png or len(png) > BIGGEST or private(formats, no):
        return False
    return add(Clip("image", time.time() if now is None else now, png=png))


def copied_files(paths, formats=(), now=None, no=False):
    """Files were copied, in Explorer for example."""
    paths = [str(one) for one in paths if one]
    if not paths or private(formats, no):
        return False
    return add(Clip("files", time.time() if now is None else now, files=paths))


def remove(clip):
    global items
    items = [one for one in items if one.key() != clip.key()]
    touch()


def clear():
    global items
    items = []
    touch()


def forget_file():
    """"Keep after a restart" was switched off: nothing stays on the disk."""
    try:
        FILE.unlink(missing_ok=True)
    except OSError:
        pass


# ---------- Saving, encrypted with your Windows login ----------

class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]


def _crypt(data, protect):
    crypt, kernel = ctypes.windll.crypt32, ctypes.windll.kernel32
    given = ctypes.create_string_buffer(data, len(data))
    into, out = Blob(len(data), ctypes.cast(given, ctypes.POINTER(ctypes.c_char))), Blob()
    call = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    if not call(ctypes.byref(into), None, None, None, None, 0x1, ctypes.byref(out)):  # 0x1: never ask anything
        raise OSError("Windows could not " + ("encrypt" if protect else "decrypt") + " the clipboard history")
    try:
        return ctypes.string_at(out.data, out.size)
    finally:
        kernel.LocalFree(out.data)


def save():
    shown = [{"kind": one.kind, "when": one.when, "text": one.text, "png": base64.b64encode(one.png).decode(),
              "files": one.files} for one in items]
    try:
        FILE.write_bytes(_crypt(json.dumps(shown, ensure_ascii=False).encode("utf-8"), True))
    except OSError:
        pass  # it still works this time, it just won't be there after a restart


def load():
    """The list from last time. A broken file, or one from another login, is ignored."""
    global items
    if not keep():
        forget_file()
        return
    try:
        saved = json.loads(_crypt(FILE.read_bytes(), False).decode("utf-8"))
        items = [Clip(str(one["kind"]), float(one["when"]), str(one["text"]), base64.b64decode(one["png"]),
                      [str(path) for path in one["files"]]) for one in saved][:MOST]
    except (OSError, ValueError, KeyError, TypeError):
        items = []
    items = [one for one in items if one.kind != "files" or all(Path(path).exists() for path in one.files)]
    global changed
    changed += 1


PICTURES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".ico", ".tif", ".tiff"}


def is_picture(path):
    return Path(path).suffix.lower() in PICTURES and Path(path).is_file()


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
