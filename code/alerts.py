"""Knows the battery, the volume and where the sound goes (speakers, headphones), and what just changed.

It reads Windows in its own thread a few times a second and keeps what it read last. Everyone else only reads that
(now(), look()), so nothing ever waits for Windows: the island (alerting.py shows it next to her eyes) and her note (line()).
take() turns a new reading into news; the tests give it made-up readings."""

import ctypes
import re
import threading
import time
from ctypes import c_float, c_int, c_void_p, wintypes
from dataclasses import dataclass

import log
from settings import values

EVERY = 0.25  # seconds between two looks
LOW = 20  # under this many percent the battery stays next to her eyes until you plug in, in a warm colour
VERY_LOW = 10  # and under this it is red, and she looks sleepy
FOR = {"charger": 3, "headphones": 3, "volume": 2}  # seconds each one-off shows
NO_BATTERY, UNKNOWN = 128, 255  # what Windows says about the battery in BatteryFlag, and for "don't know"
# A message with one of these words is about the battery, and only then her note says how full it is
ABOUT = re.compile(r"\b(battery|batteries|charg\w*|plugged|unplugged|power)\b", re.IGNORECASE)


@dataclass
class State:
    battery: int | None  # 0-100, None: there is no battery
    charging: bool  # plugged in
    volume: int  # 0-100
    muted: bool
    output: str  # Windows' id of where the sound goes, "" if nowhere
    output_name: str  # like "AirPods" or "Speakers (Realtek(R) Audio)"


last = None  # the State read last
heard_on = ""  # the last output the sound went to, so one that goes away and comes back is not new
news = {}  # kind: (when, text) of the one-offs
started = False


def reset():
    """Forget everything, as if she just started. For the tests."""
    global last, heard_on
    last, heard_on = None, ""
    news.clear()


def on(kind):
    return values.get(f"alert {kind}", True)


def take(state, t):
    """A new reading at time t (time.monotonic())."""
    global last, heard_on
    before, last = last, state
    if not before:
        heard_on = state.output
        return
    if state.charging and not before.charging and state.battery is not None:
        news["charger"] = t, f"{state.battery}%"
    if state.output and state.output != heard_on:
        news["headphones"] = t, state.output_name or "Headphones"
    # The volume only counts on the same output: another one simply has its own volume
    same = state.output and state.output == before.output
    if same and (state.volume, state.muted) != (before.volume, before.muted):
        news["volume"] = t, "Muted" if state.muted else str(state.volume)
    if state.output:
        heard_on = state.output


def look(t):
    """What shows next to her eyes now: (kind, text, colour), or None. The newest one-off for its seconds, else a low battery."""
    showing = [(when, kind, text) for kind, (when, text) in news.copy().items() if when <= t < when + FOR[kind] and on(kind)]
    if showing:
        when, kind, text = max(showing)
        return kind, text, "green" if kind == "charger" else ""
    state = last
    if state and state.battery is not None and state.battery < LOW and not state.charging and on("battery"):
        return "battery", f"{state.battery}%", "red" if state.battery < VERY_LOW else "warm"
    return None


def now():
    return last


def asked(text):
    """Is your message about the battery?"""
    return bool(ABOUT.search(text))


def line(state):
    """The line about it in her note, see feelings.note(). Umar approved this wording on 11 December."""
    if not state or state.battery is None:
        return ""
    return f"Battery: {state.battery}%, {'charging' if state.charging else 'not charging'}."


def battery_from(flag, percent):
    """How full the battery is, from what Windows says, or None if there is none or Windows doesn't know."""
    if flag & NO_BATTERY or flag == UNKNOWN or percent == UNKNOWN:
        return None
    return percent


def start():
    """Start looking. Once."""
    global started
    if started:
        return
    started = True
    threading.Thread(target=watch, daemon=True, name="alerts").start()


# ---------- In the thread ----------

class Power(ctypes.Structure):
    _fields_ = [("ac", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("percent", ctypes.c_ubyte), ("saver", ctypes.c_ubyte),
                ("left", wintypes.DWORD), ("full", wintypes.DWORD)]


class Key(ctypes.Structure):  # Windows' PROPERTYKEY
    _fields_ = [("id", ctypes.c_char * 16), ("number", wintypes.DWORD)]


def watch():
    import hands  # here, so the tests don't need it
    broken = False
    while True:
        try:
            take(read(hands), time.monotonic())
            broken = False
        except Exception as error:  # no sound device for a moment, and other surprises: try again next time
            if not broken:
                log.write(f"alerts: {type(error).__name__}: {error}")
            broken = True
        time.sleep(EVERY)


def read(hands):
    power = Power()
    ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(power))
    volume, muted, output, name = 0, False, "", ""
    with hands.Things() as things:
        maker = c_void_p()
        if ctypes.windll.ole32.CoCreateInstance(hands.number("BCDE0395-E52F-467C-8E3D-C4579291692E"), None, 23,
                                                hands.number("A95664D2-9614-4F35-A746-DE8DB63617E6"), ctypes.byref(maker)) >= 0:
            things.append(maker)
            try:
                device = hands.get(things, maker, 4, 0, 1)  # what you hear now
            except OSError:  # no sound output at all
                device = None
            if device:
                output, name = device_id(hands, device), device_name(hands, things, device)
                sound, level, mute = hands.get(things, device, 3, hands.number("5CDF2C82-841E-4546-9722-0CF74078229A"), 23, None), c_float(), c_int()
                hands.call(sound, 9, ctypes.pointer(level))
                hands.call(sound, 15, ctypes.pointer(mute))
                volume, muted = round(level.value * 100), bool(mute.value)
    return State(battery_from(power.flag, power.percent), power.ac == 1, volume, muted, output, name)


def device_id(hands, device):
    text = ctypes.c_wchar_p()
    hands.call(device, 5, ctypes.pointer(text))
    found = text.value or ""
    ctypes.windll.ole32.CoTaskMemFree(text)
    return found


def device_name(hands, things, device):
    store = hands.get(things, device, 4, 0)  # read only
    key = Key(bytes(hands.number("A45C254E-DF1C-4EFD-8020-67D146A850E0")), 14)  # its friendly name
    value = (ctypes.c_byte * 24)()  # a PROPVARIANT
    hands.call(store, 5, ctypes.pointer(key), ctypes.pointer(value))
    found = ""
    if int.from_bytes(bytes(value[0:2]), "little") == 31:  # text
        found = ctypes.c_wchar_p.from_buffer(value, 8).value or ""
    ctypes.windll.ole32.PropVariantClear(ctypes.byref(value))
    return found
