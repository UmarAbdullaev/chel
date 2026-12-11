"""How much memory she uses: Chel herself, her AI server, and Mimvox if she speaks with it. Not the apps she opens for you."""

import ctypes
import os
import threading
import time

import leash

EVERY = 2  # seconds between two looks, only while you see the numbers
GB = 1024 ** 3


class Card(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in ("total", "free", "used")]


class Memory(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(name, ctypes.c_size_t) for name in ("most", "now", "a", "b", "c", "d", "e", "f")]


class Value(ctypes.Structure):
    _fields_ = [("name", ctypes.c_wchar_p), ("status", ctypes.c_ulong), ("number", ctypes.c_longlong)]


kernel = ctypes.WinDLL("kernel32")
kernel.OpenProcess.restype = ctypes.c_void_p
kernel.K32GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
kernel.CloseHandle.argtypes = [ctypes.c_void_p]
COUNTER = r"\GPU Process Memory(*)\Dedicated Usage"  # Windows' own numbers, the same as in the Task Manager. They work for every card

now = []  # the last numbers: (name, GB)
looked, busy = -EVERY, False


def card():
    """How full the whole NVIDIA card is, as [(name, used GB, total GB)]. parts.py wants to know how big it is."""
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


def ram(programs):
    """The GB of RAM these programs use together."""
    total = 0
    for one in programs:
        if handle := kernel.OpenProcess(0x1000, False, one):  # only to look at it
            memory = Memory(ctypes.sizeof(Memory))
            if kernel.K32GetProcessMemoryInfo(handle, ctypes.byref(memory), memory.size):
                total += memory.now
            kernel.CloseHandle(handle)
    return total / GB


def video(programs):
    """The GB of the video card these programs use together, or None if Windows doesn't know."""
    pdh = ctypes.WinDLL("pdh")
    query, counter = ctypes.c_void_p(), ctypes.c_void_p()
    if pdh.PdhOpenQueryW(None, None, ctypes.byref(query)):  # 0 means it worked
        return None
    try:
        if pdh.PdhAddEnglishCounterW(query, COUNTER, None, ctypes.byref(counter)) or pdh.PdhCollectQueryData(query):
            return None
        size, count = ctypes.c_ulong(0), ctypes.c_ulong(0)
        pdh.PdhGetFormattedCounterArrayW(counter, 0x400, ctypes.byref(size), ctypes.byref(count), None)  # how much room it needs
        room = ctypes.create_string_buffer(size.value)
        if not size.value or pdh.PdhGetFormattedCounterArrayW(counter, 0x400, ctypes.byref(size), ctypes.byref(count), room):
            return None
        hers = tuple(f"pid_{one}_" for one in programs)
        return sum(one.number for one in (Value * count.value).from_buffer(room) if not one.status and one.name.startswith(hers)) / GB
    finally:
        pdh.PdhCloseQuery(query)


def share():
    """Her own (RAM GB, video card GB or None), read now. For the system monitor, which has its own thread."""
    programs = [os.getpid(), *leash.programs()]
    return ram(programs), video(programs)


def look():
    global now, busy
    try:
        programs = [os.getpid(), *leash.programs()]
        on_card = video(programs)
        now = ([] if on_card is None else [("GPU", on_card)]) + [("RAM", ram(programs))]
    finally:
        busy = False


def get():
    """The last numbers. New ones are fetched on the side, because that takes a moment."""
    global looked, busy
    if not busy and time.monotonic() - looked > EVERY:
        looked, busy = time.monotonic(), True
        threading.Thread(target=look, daemon=True).start()
    return now
