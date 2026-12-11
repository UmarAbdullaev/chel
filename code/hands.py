"""What she can do on the laptop: open things, the volume, the music and locking.

Everything returns what she did, in words, or ends with a CantError that says why not. It only uses what is in Windows."""

import ctypes
import difflib
import json
import os
import re
import subprocess
import threading
import time
import uuid
from ctypes import byref, c_float, c_int, c_uint32, c_void_p

STEP = 15  # how much "louder" and "quieter" change the volume, in percent

# Websites she knows. An app with the same name goes first. Others work with their address, like "example.com".
SITES = {
    "youtube": "https://www.youtube.com", "google": "https://www.google.com", "browser": "https://www.google.com",
    "gmail": "https://mail.google.com", "google maps": "https://maps.google.com", "maps": "https://maps.google.com",
    "google drive": "https://drive.google.com", "google translate": "https://translate.google.com",
    "spotify": "https://open.spotify.com", "netflix": "https://www.netflix.com", "twitch": "https://www.twitch.tv",
    "github": "https://github.com", "wikipedia": "https://www.wikipedia.org", "reddit": "https://www.reddit.com",
    "instagram": "https://www.instagram.com", "facebook": "https://www.facebook.com", "twitter": "https://x.com",
    "tiktok": "https://www.tiktok.com", "whatsapp": "https://web.whatsapp.com",
    "discord": "https://discord.com/app", "amazon": "https://www.amazon.com", "chatgpt": "https://chatgpt.com",
}
FOLDERS = {"downloads": "shell:Downloads", "documents": "shell:Personal", "pictures": "shell:My Pictures", "desktop": "shell:Desktop",
           "videos": "shell:My Video", "music": "shell:My Music", "recycle bin": "shell:RecycleBinFolder"}
# How an address can end. Otherwise "report.pdf" would be a website.
ADDRESS = re.compile(r"(?:https?://)?((?:[a-z0-9-]+\.)+(?:com|org|net|io|dev|app|ai|tv|gg|me|co|info|edu|gov|eu|uk|de|nl|fr|ru|uz|kz|tj)(?:/\S*)?)")
NEVER = re.compile(r"uninstall|\binstall\b|unins\d*\.exe", re.IGNORECASE)  # these are in the start menu too, but opening them changes something
LIKE = 0.8  # how much a name has to look like the one of an app, from 0 to 1. You can be misheard

apps = {}  # every app in the start menu, as name in small letters: (name, its id in Windows)


class CantError(RuntimeError):
    """It didn't work. The text says why, and comes after "but"."""


# ---------- Opening things ----------

def look():
    """Find all apps. It takes over a second, so it is done while she wakes up."""
    def find():
        try:
            found = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "[Console]::OutputEncoding = [Text.Encoding]::UTF8; ConvertTo-Json @(Get-StartApps | Select-Object Name, AppID)"],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW).stdout
            new = {one["Name"].lower(): (one["Name"], one["AppID"]) for one in json.loads(found.decode("utf-8-sig"))
                   if not NEVER.search(one["Name"] + " " + one["AppID"])}
        except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
            print(f"(she can't find your apps: {error})")
            return
        apps.clear()
        apps.update(new)

    global looking
    looking = threading.Thread(target=find, daemon=True)
    looking.start()


looking = None


def find(name):
    """Find an app, a website or a folder. Returns its name, what Windows has to open, and if it is exactly what you said. Or None."""
    if looking:
        looking.join(10)
    name = re.sub(r"\s+dot\s+", ".", name.lower().strip(" .!?\"'"))
    short = re.sub(r"^(?:the|my|an?)\s+|\s+(?:app|website|site|page|folder|game)$", "", re.sub(r"^(?:the|my|an?)\s+", "", name)).strip()
    if not short:
        return None
    if re.fullmatch(r"\w(?:\W+\w){2,}", short):  # spelled, like "C L A U D E"
        name = short = re.sub(r"\W", "", short)
    if name.endswith("folder") and short in FOLDERS:
        return f"the {short} folder", FOLDERS[short], True

    def app(key):
        return apps[key][0], "shell:AppsFolder\\" + apps[key][1]

    for one in (name, short):
        if one in apps:
            return *app(one), True
    words = [key for key in apps if re.search(rf"(?<!\w){re.escape(short)}(?!\w)", key)]
    if starts := [key for key in words if key.startswith(short)]:
        words = starts
    if words and short not in SITES | FOLDERS:
        return *app(min(words, key=len)), False
    if short in SITES:
        return short if short == "browser" else short.title().replace("Youtube", "YouTube").replace("Github", "GitHub"), SITES[short], True
    if short in FOLDERS:
        return f"the {short} folder", FOLDERS[short], True
    if found := ADDRESS.fullmatch(short):
        return found[1], "https://" + found[1], True
    alike = [one for one in [*apps, *SITES] if abs(len(one) - len(short)) < 2]  # otherwise "photoshop" would open Photos
    if near := difflib.get_close_matches(short, alike, 1, LIKE):
        return (*app(near[0]), False) if near[0] in apps else (near[0].title(), SITES[near[0]], False)
    return None


def open_it(name):
    if not (found := find(name)):
        raise CantError("there is no app, website or folder with that name")
    start(found[1])
    return f"opened {found[0]}"


def start(what):
    try:
        os.startfile(what)
    except OSError:
        raise CantError("Windows could not open it") from None


# ---------- Talking to Windows ----------

def number(text):
    """One of the long numbers that Windows uses as names."""
    return (ctypes.c_char * 16).from_buffer_copy(uuid.UUID(text).bytes_le)


def call(thing, place, *values):
    """Use one of the functions of a Windows object. place: the how manieth it is."""
    table = ctypes.cast(thing, ctypes.POINTER(ctypes.POINTER(c_void_p)))[0]
    types = [c_float if isinstance(one, c_float) else c_int if type(one) is int else c_void_p for one in values]
    values = [ctypes.cast(one, c_void_p) if not isinstance(one, (int, c_float, c_void_p, type(None))) else one for one in values]
    result = ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, *types)(table[place])(thing, *values)
    if result < 0:
        raise OSError(f"Windows said {result & 0xFFFFFFFF:#x}")


def get(things, thing, place, *values):
    """The same, for a function that gives another object. It is added to things, see Things."""
    made = c_void_p()
    call(thing, place, *values, ctypes.pointer(made))
    if made:
        things.append(made)
    return made


def alone(work):
    """Do work in a thread of its own and wait for it. Her talking thread is set up by Windows as STA before she uses the
    music, so CoInitializeEx in Things can't set it up, and giving the objects back logged "wrong thread" (0x8001010e) twice
    for each media action (Umar's run, 11 December). A new thread is always set up right."""
    result = {}

    def run():
        try:
            result["answer"] = work()
        except BaseException as error:  # noqa: B036, it goes on in the waiting thread
            result["error"] = error
    one = threading.Thread(target=run, name="windows")
    one.start()
    one.join()
    if "error" in result:
        raise result["error"]
    return result["answer"]


class Things(list):
    """The Windows objects that are in use. They are given back at the end."""

    def __enter__(self):
        self.ready = ctypes.windll.ole32.CoInitializeEx(None, 0) >= 0  # each thread needs this
        return self

    def __exit__(self, *error):
        for one in reversed(self):
            table = ctypes.cast(one, ctypes.POINTER(ctypes.POINTER(c_void_p)))[0]
            ctypes.WINFUNCTYPE(c_uint32, c_void_p)(table[2])(one)
        self.clear()
        if self.ready:
            ctypes.windll.ole32.CoUninitialize()


# ---------- The volume ----------

def speakers(things):
    """The volume of what you hear now: the speakers or the headphones."""
    maker = c_void_p()
    if ctypes.windll.ole32.CoCreateInstance(number("BCDE0395-E52F-467C-8E3D-C4579291692E"), None, 23,
                                            number("A95664D2-9614-4F35-A746-DE8DB63617E6"), byref(maker)) < 0:
        raise OSError("no sound")
    things.append(maker)
    device = get(things, maker, 4, 0, 1)
    return get(things, device, 3, number("5CDF2C82-841E-4546-9722-0CF74078229A"), 23, None)


def volume(what):
    """what: "up", "down", "mute", "unmute" or a number from 0 to 100."""
    what = what.lower().strip(" %.{}[]()\"'")  # the AI sometimes writes {30}
    digits = re.fullmatch(r"(\d{1,3})(?:\s*percent|\s*%)?", what)
    if not digits and what not in ("up", "down", "mute", "unmute"):
        raise CantError("it is not clear how loud they want it")
    try:
        with Things() as things:
            sound, now = speakers(things), c_float()
            if what in ("mute", "unmute"):
                call(sound, 14, int(what == "mute"), None)
                return "muted the laptop" if what == "mute" else "turned the sound back on"
            call(sound, 9, ctypes.pointer(now))
            before = round(now.value * 100)
            goal = min(100, int(digits[1])) if digits else max(0, min(100, before + (STEP if what == "up" else -STEP)))
            if not digits and goal == before:
                return f"left the volume at {goal} percent, because it can't go {what}"
            call(sound, 7, c_float(goal / 100), None)
            if goal > before:
                call(sound, 14, 0, None)  # louder makes no sense while it is muted
            return f"set the volume to {goal} percent"
    except OSError:
        raise CantError("Windows did not let you change the volume") from None


# ---------- The music ----------

PLAYING = 4  # what Windows calls that
MEDIA = {"play": 10, "pause": 11, "next": 16, "previous": 17}  # the place of each function
DID = {"play": "started the music or video again", "pause": "paused the music or video",
       "next": "skipped to the next one", "previous": "went back to the previous one"}


def wait_for(things, work, kind):
    """Wait until Windows is done with something. Returns the answer, which is of this kind."""
    info, state = get(things, work, 0, number("00000036-0000-0000-C000-000000000046")), c_int()
    until = time.monotonic() + 3
    while not state.value:
        call(info, 7, ctypes.pointer(state))
        if time.monotonic() > until:
            raise OSError("it takes too long")
        time.sleep(0.005)
    if state.value != 1:
        raise OSError("it failed")
    answer = kind()
    call(work, 8, ctypes.pointer(answer))
    return answer


def players(things):
    """Everything that plays music or videos, as (player, is it playing?). The one you used last comes first."""
    name, text = c_void_p(), "Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager"
    windows = ctypes.WinDLL("combase.dll")
    windows.WindowsCreateString.argtypes = ctypes.c_wchar_p, c_uint32, c_void_p
    windows.WindowsDeleteString.argtypes = [c_void_p]
    windows.WindowsCreateString(text, len(text), byref(name))
    maker = c_void_p()
    try:
        if windows.RoGetActivationFactory(name, number("2050c4ee-11a0-57de-aed7-c97c70338245"), byref(maker)) < 0:
            raise OSError("no music")
    finally:
        windows.WindowsDeleteString(name)
    things.append(maker)
    manager = wait_for(things, get(things, maker, 6), c_void_p)
    things.append(manager)
    current, several, count, found = get(things, manager, 6), get(things, manager, 7), c_uint32(), []
    call(several, 7, ctypes.pointer(count))
    for one in [current, *(get(things, several, 6, at) for at in range(count.value))]:
        if one:
            state = c_int()
            call(get(things, one, 9), 7, ctypes.pointer(state))
            found.append((one, state.value == PLAYING))
    return found


def listed():
    """How many players there are. For tests: it presses nothing."""
    with Things() as things:
        return players(things)


def media(what):
    """what: "play", "pause", "next" or "previous"."""
    if what not in MEDIA:
        raise CantError("it is not clear what they want with the music")
    return alone(lambda: press(what))


def press(what):
    try:
        with Things() as things:
            found = players(things)
            playing = [one for one, plays in found if plays]
            if not found:
                raise CantError("no music or video is open")
            if what == "pause" and not playing:
                raise CantError("nothing is playing")
            if what == "play" and playing:
                raise CantError("it is already playing")
            player = playing[0] if playing else found[0][0]
            if not wait_for(things, get(things, player, MEDIA[what]), ctypes.c_bool).value:
                raise CantError("the player did not react")
            return DID[what]
    except OSError:
        raise CantError("Windows did not let you control the music") from None


def lock():
    if not ctypes.windll.user32.LockWorkStation():
        raise CantError("Windows did not let you lock it")
    return "locked the laptop"
