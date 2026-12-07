"""Knows if you are there, if you hold the key to talk, and if you are in a fullscreen game or video."""

import ctypes
from ctypes import wintypes

KEY = 0xA3  # the key to talk: right Ctrl. Other keys: search for "virtual-key codes"


class LastInput(ctypes.Structure):
    _fields_ = [("size", wintypes.UINT), ("time", wintypes.DWORD)]


def held():
    """Is the key being held?"""
    return bool(ctypes.windll.user32.GetAsyncKeyState(KEY) & 0x8000)


def away():
    """How many seconds ago you last touched the mouse or the keyboard."""
    last = LastInput(ctypes.sizeof(LastInput))
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(last))
    return (ctypes.windll.kernel32.GetTickCount() - last.time & 0xFFFFFFFF) / 1000


def fullscreen():
    """Is a game, a video or a presentation using the whole screen?"""
    state = ctypes.c_int()
    ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
    return state.value in (2, 3, 4)  # a fullscreen window, a fullscreen game, a presentation
