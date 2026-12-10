"""Her short sounds. They can play at the same time. Replace the files in the sounds folder to change them.

Opening the sound card takes 0.2 seconds, which is too slow for a poke. So it stays open for a while."""

import ctypes
import threading
import time
import wave
from ctypes import wintypes
from pathlib import Path

SOUNDS = Path(__file__).parent / "sounds"
KEEP = 10  # seconds the sound card stays open after a sound
READY = 3  # how many sounds can start at once while your mouse is on her

sound_card = ctypes.WinDLL("winmm")
lock = threading.Lock()
idle = []  # open, but not playing
opening = [0]  # how many are being opened


class Format(ctypes.Structure):
    """Tells Windows what kind of sound it gets."""
    _pack_ = 1
    _fields_ = [("kind", wintypes.WORD), ("channels", wintypes.WORD), ("rate", wintypes.DWORD),
                ("bytes_per_second", wintypes.DWORD), ("bytes_per_sample", wintypes.WORD), ("bits", wintypes.WORD), ("extra", wintypes.WORD)]


class Header(ctypes.Structure):
    """The sound itself. Windows sets a flag when it is done."""
    _fields_ = [("data", ctypes.c_char_p), ("length", wintypes.DWORD), ("recorded", wintypes.DWORD), ("user", ctypes.c_size_t),
                ("flags", wintypes.DWORD), ("loops", wintypes.DWORD), ("next", ctypes.c_void_p), ("reserved", ctypes.c_size_t)]


class Card:
    """One way to the sound card. Each can play one sound at a time, so there are several."""

    def __init__(self, channels=1, width=2, rate=44100):
        self.format = channels, width, rate
        size = channels * width
        kind = Format(1, channels, rate, rate * size, size, width * 8, 0)
        self.speed = rate * size
        self.used = 0
        self.handle = wintypes.HANDLE()
        chosen_in_windows = wintypes.UINT(-1)
        if sound_card.waveOutOpen(ctypes.byref(self.handle), chosen_in_windows, ctypes.byref(kind), None, None, 0):
            raise OSError("no sound device")

    def play(self, data):
        """Play and wait until it is done."""
        header = Header(data, len(data))
        more = ctypes.byref(header), ctypes.sizeof(header)
        sound_card.waveOutPrepareHeader(self.handle, *more)
        if sound_card.waveOutWrite(self.handle, *more) == 0:
            end = time.perf_counter() + len(data) / self.speed + 2  # never wait forever, like when headphones are unplugged
            while not header.flags & 1 and time.perf_counter() < end:
                time.sleep(0.02)
        sound_card.waveOutReset(self.handle)
        sound_card.waveOutUnprepareHeader(self.handle, *more)


def get_ready():
    """Open the sound card, so the next sounds start at once. Call this again and again for as long as they may come."""
    with lock:
        for card in idle:
            card.used = time.perf_counter()
        missing = READY - len(idle) - opening[0]
        opening[0] += max(0, missing)
    for _ in range(missing):
        threading.Thread(target=open_one, daemon=True).start()


def open_one():
    try:
        card = Card()
    except OSError:
        card = None
    with lock:
        opening[0] -= 1
    if card:
        keep(card)


def keep(card):
    """Keep it open for the next sound, and close it when none comes."""
    card.used = time.perf_counter()
    with lock:
        idle.append(card)
    while True:
        time.sleep(1)
        with lock:
            if card not in idle:  # it plays again
                return
            if time.perf_counter() - card.used > KEEP:
                idle.remove(card)
                break
    sound_card.waveOutClose(card.handle)


def play(name):
    """Play a short sound without waiting for it. Others go on meanwhile."""
    threading.Thread(target=play_now, args=(name,), daemon=True).start()


def play_through(name):
    """Play a sound and wait until it is done, like for a timer that rings again and again."""
    if card := play_now(name, keeping=False):
        threading.Thread(target=keep, args=(card,), daemon=True).start()


def play_now(name, keeping=True):
    """If something does not work, nothing happens: she works without sounds too.

    keeping: wait here while the sound card stays open. Otherwise it returns the sound card, for keep()."""
    try:
        with wave.open(str(SOUNDS / f"{name}.wav")) as file:
            kind = file.getnchannels(), file.getsampwidth(), file.getframerate()
            data = file.readframes(file.getnframes())
        with lock:
            card = next((card for card in idle if card.format == kind), None)
            if card:
                idle.remove(card)
        card = card or Card(*kind)
    except (OSError, EOFError, wave.Error):
        return None
    card.play(data)
    if not keeping:
        return card
    keep(card)
    return None
