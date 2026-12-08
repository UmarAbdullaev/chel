"""How full the memory of your video card and your computer is, all programs together."""

import ctypes
import threading
import time

EVERY = 2  # seconds between two looks, only while you see the numbers
GB = 1024 ** 3


class Card(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in ("total", "free", "used")]


class Computer(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("percent", ctypes.c_ulong)] + [
        (name, ctypes.c_ulonglong) for name in ("total", "free", "a", "b", "c", "d", "e")]


now = []  # the last numbers: (name, used GB, total GB). Without an NVIDIA card there is only RAM
looked, busy = -EVERY, False


def card():
    """Ask the NVIDIA driver. It is closed again each time, so the card can go to sleep."""
    try:
        nvidia = ctypes.WinDLL("nvml.dll")
    except OSError:
        return []
    if nvidia.nvmlInit_v2():  # 0 means it worked
        return []
    try:
        one, memory = ctypes.c_void_p(), Card()
        if nvidia.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(one)) or nvidia.nvmlDeviceGetMemoryInfo(one, ctypes.byref(memory)):
            return []
        return [("GPU", memory.used / GB, memory.total / GB)]
    finally:
        nvidia.nvmlShutdown()


def computer():
    memory = Computer(ctypes.sizeof(Computer))
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
        return []
    return [("RAM", (memory.total - memory.free) / GB, memory.total / GB)]


def look():
    global now, busy
    try:
        now = card() + computer()
    finally:
        busy = False


def get():
    """The last numbers. New ones are fetched on the side, because a sleeping card needs a moment to answer."""
    global looked, busy
    if not busy and time.monotonic() - looked > EVERY:
        looked, busy = time.monotonic(), True
        threading.Thread(target=look, daemon=True).start()
    return now
