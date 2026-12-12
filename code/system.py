"""The system monitor's numbers: CPU, memory, the video card, the busiest apps, what Chel uses, disk and network.

One thread reads them (start()): every 2 seconds while the System tab is open, every 30 seconds while it is closed (for the
warning next to her eyes), and not at all while it is closed and the warnings are off. Everything is asked of Windows
through ctypes, a few ms a read. now() is the last reading; system_view.py draws it, systeming.py shows look(), and her
note gets line() when you ask about the PC. Watch only: nothing here changes or ends a program."""

import ctypes
import os
import re
import shutil
import threading
import time
import uuid
from ctypes import wintypes
from dataclasses import dataclass, field

import log
import usage

LINE = 90  # percent: CPU or memory at or above this is high
LASTS = 29  # seconds of high reads in a row before the warning shows (two reads with the tab closed). One read below and it goes
OPEN, CLOSED = 2, 30  # seconds between two reads, with the tab open (Umar, 11 December) and closed
STALE = 60  # seconds: older numbers are not shown or said
IDLE = {"idle", "system idle process"}  # not programs: the time the CPU had nothing to do
GB = 1024 ** 3


@dataclass
class App:
    name: str
    path: str
    cpu: float  # percent of the whole CPU
    memory: float  # GB


@dataclass
class Reading:
    cpu: float | None  # percent; None on the first read
    memory: float  # GB used
    memory_total: float
    gpu: float | None  # percent, the busiest card. None: Windows has no GPU counters, or the first read
    gpu_memory: float | None  # GB used on the card with the most memory of its own
    gpu_total: float | None
    temperature: int | None  # °C, NVIDIA only
    apps: list = field(default_factory=list)  # App, the busiest by CPU first
    chel_ram: float = 0  # GB: Chel, her AI server and Mimvox
    chel_gpu: float | None = None
    awake: bool = False  # her AI is running
    disk_free: float = 0  # GB on the Windows drive
    down: float = 0  # bytes a second, all network adapters
    up: float = 0


# What she read last, and whether the tab is open
latest, latest_at = None, 0
tab_open = False
wake = threading.Event()
once = False  # someone wants one read now, though nothing else reads
read_done = threading.Event()
high_since = {"CPU": None, "Memory": None}  # since when each has been high on every read
said = {"CPU": None, "Memory": None}  # the last number of each
last, last_at = None, None  # the reading the warning was worked out from, and when
problems = set()  # each kind of problem goes to her log once


def cpu_share(before, after):
    """The busy share of the CPU, in percent, between two (idle, kernel, user) readings. Kernel time has the idle time in it."""
    idle, total = after[0] - before[0], (after[1] - before[1]) + (after[2] - before[2])
    if total <= 0 or idle < 0:
        return None
    return round(min(100, max(0, (total - idle) / total * 100)), 2)


def named(exe, path):
    """The name a program is shown with: its own description, else its file name without .exe."""
    if path and (described := description(path)):
        return described
    stem = exe[:-4] if exe.lower().endswith(".exe") else exe
    return stem[:1].upper() + stem[1:]


def group(before, after, seconds, cores, chel):
    """The busiest apps, by program. before and after: pid -> (exe, path, CPU seconds, memory GB).
    Chel's programs (chel: their pids) are one "Chel". A program that is new, or whose pid was reused, counts 0 CPU this time."""
    apps = {}
    for pid, (exe, path, used, memory) in after.items():
        if exe.lower() in IDLE:
            continue
        old = before.get(pid)
        spent = used - old[2] if old and old[0] == exe and used >= old[2] else 0
        key = "Chel" if pid in chel else exe.lower()
        if key not in apps:
            apps[key] = App("Chel" if pid in chel else named(exe, path), path, 0, 0)
        one = apps[key]
        one.cpu += spent
        one.memory += memory
    for one in apps.values():
        one.cpu = round(min(100, one.cpu / (seconds * cores) * 100), 1) if seconds > 0 and cores else 0
    return sorted(apps.values(), key=lambda one: (-one.cpu, -one.memory))


# The warning next to her eyes

def reset():
    global last, last_at
    high_since.update(CPU=None, Memory=None)
    said.update(CPU=None, Memory=None)
    last = last_at = None


def percents(reading):
    memory = reading.memory / reading.memory_total * 100 if reading.memory_total else None
    return {"CPU": reading.cpu, "Memory": memory}


def take(reading, at=None):
    """Note since when the CPU and memory have been high. A read without a number changes nothing; a long gap starts again."""
    global last, last_at
    at = time.monotonic() if at is None else at
    if last_at is not None and at - last_at > STALE:
        high_since.update(CPU=None, Memory=None)
    for kind, percent in percents(reading).items():
        if percent is None:
            continue
        said[kind] = percent
        high_since[kind] = (high_since[kind] if high_since[kind] is not None else at) if percent >= LINE else None
    last, last_at = reading, at


def look(at=None):
    """The warning: "CPU 94% · Chrome", or None. Never from a reading older than a minute."""
    at = time.monotonic() if at is None else at
    if not last or at - last_at > STALE:
        return None
    kinds = [kind for kind, since in high_since.items() if since is not None and last_at - since >= LASTS]
    if not kinds:
        return None
    kind = max(kinds, key=lambda one: said[one])
    words = f"{kind} {said[kind]:.0f}%"
    if last.apps:
        busiest = last.apps[0] if kind == "CPU" else max(last.apps, key=lambda one: one.memory)
        words += f" · {busiest.name}"
    return words


def pause(open, warnings):
    """Seconds until the next read, or None: wait until the tab opens or the warnings are switched on."""
    return OPEN if open else CLOSED if warnings else None


# Her note

ASKED = re.compile(r"\b(cpu|gpu|ram|vram|processor|graphics card|pc|computer|laptop|task manager|slow|lag\w*)\b"
                   r"|\bmemory\b.*\b(use|using|used|full|left|free)\b|\b(use|using|used|full|left|free)\b.*\bmemory\b", re.I)


def asked(text):
    """Is this message about how the PC is doing?"""
    return bool(ASKED.search(text))


def line(reading):
    """The line for her note, or "". Worded so the 2B uses the numbers (11 December: 0/12 with a short "PC: CPU 34%, ...",
    6/12 with this; the 4B answered all 12 sensibly with it)."""
    if not reading:
        return ""
    parts = [] if reading.cpu is None else [f"the CPU is {reading.cpu:.0f}% busy"]
    if reading.memory_total:
        parts.append(f"memory {reading.memory:.1f} of {reading.memory_total:.0f} GB used ({reading.memory / reading.memory_total * 100:.0f}%)")
    card = reading.gpu_memory is not None and reading.gpu_total
    if reading.gpu is not None:
        parts.append(f"the GPU is {reading.gpu:.0f}% busy" + (f", its memory {reading.gpu_memory:.1f} of {reading.gpu_total:.0f} GB" if card else ""))
    elif card:
        parts.append(f"the GPU memory is {reading.gpu_memory:.1f} of {reading.gpu_total:.0f} GB used")
    said = "His PC right now, from the system monitor: " + "; ".join(parts) + "."
    if reading.apps:
        one = reading.apps[0]
        said += f" The busiest app is {one.name} ({one.cpu:.0f}% CPU, {one.memory:.1f} GB)."
    said += f" You (Chel) use {reading.chel_ram:.1f} GB of RAM"
    if not reading.awake:
        said += "; your AI is asleep."
    else:
        said += f" and {reading.chel_gpu:.1f} GB of GPU memory." if reading.chel_gpu is not None else "."
    return said + " Answer with these numbers."


# Windows

kernel = ctypes.WinDLL("kernel32")
kernel.OpenProcess.restype = ctypes.c_void_p
version = ctypes.WinDLL("version")
ntdll = ctypes.WinDLL("ntdll")
ntdll.NtQuerySystemInformation.restype = ctypes.c_long
pdh = ctypes.WinDLL("pdh")


class ProcessInfo(ctypes.Structure):  # the start of SYSTEM_PROCESS_INFORMATION, 64-bit
    _fields_ = [("next", ctypes.c_ulong), ("threads", ctypes.c_ulong), ("private", ctypes.c_longlong),
                ("faults", ctypes.c_ulong), ("most_threads", ctypes.c_ulong), ("cycles", ctypes.c_ulonglong),
                ("created", ctypes.c_longlong), ("user", ctypes.c_longlong), ("kernel", ctypes.c_longlong),
                ("name_length", ctypes.c_ushort), ("name_room", ctypes.c_ushort), ("name", ctypes.c_void_p),
                ("priority", ctypes.c_long), ("pid", ctypes.c_void_p), ("parent", ctypes.c_void_p),
                ("handles", ctypes.c_ulong), ("session", ctypes.c_ulong), ("key", ctypes.c_size_t),
                ("most_virtual", ctypes.c_size_t), ("virtual", ctypes.c_size_t), ("page_faults", ctypes.c_ulong),
                ("most_working_set", ctypes.c_size_t), ("working_set", ctypes.c_size_t)]


class MemoryStatus(ctypes.Structure):  # MEMORYSTATUSEX
    _fields_ = [("size", wintypes.DWORD), ("load", wintypes.DWORD)] + [
        (name, ctypes.c_ulonglong) for name in ("total", "free", "page_total", "page_free", "virtual_total", "virtual_free", "extended")]


class Item(ctypes.Structure):  # PDH_FMT_COUNTERVALUE_ITEM_W with a double
    _fields_ = [("name", ctypes.c_wchar_p), ("status", wintypes.DWORD), ("number", ctypes.c_double)]


class Luid(ctypes.Structure):
    _fields_ = [("low", wintypes.DWORD), ("high", ctypes.c_long)]


class AdapterDesc(ctypes.Structure):  # DXGI_ADAPTER_DESC1
    _fields_ = [("description", ctypes.c_wchar * 128), ("vendor", ctypes.c_uint), ("device", ctypes.c_uint),
                ("subsys", ctypes.c_uint), ("revision", ctypes.c_uint), ("dedicated", ctypes.c_size_t),
                ("system", ctypes.c_size_t), ("shared", ctypes.c_size_t), ("luid", Luid), ("flags", ctypes.c_uint)]


def seconds(filetime):
    return (filetime.dwHighDateTime << 32 | filetime.dwLowDateTime) / 1e7


def cpu_times():
    idle, kernel_time, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
    kernel.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel_time), ctypes.byref(user))
    return seconds(idle), seconds(kernel_time), seconds(user)


def memory():
    """(used GB, total GB)"""
    status = MemoryStatus()
    status.size = ctypes.sizeof(MemoryStatus)
    kernel.GlobalMemoryStatusEx(ctypes.byref(status))
    return (status.total - status.free) / GB, status.total / GB


descriptions = {}  # path -> the program's own description, read once


def description(path):
    if path in descriptions:
        return descriptions[path]
    found = ""
    try:
        size = version.GetFileVersionInfoSizeW(path, None)
        if size:
            data = ctypes.create_string_buffer(size)
            if version.GetFileVersionInfoW(path, 0, size, data):
                where, length = ctypes.c_void_p(), wintypes.UINT()
                if version.VerQueryValueW(data, r"\VarFileInfo\Translation", ctypes.byref(where), ctypes.byref(length)) and length.value >= 4:
                    words = ctypes.cast(where, ctypes.POINTER(ctypes.c_ushort))
                    key = rf"\StringFileInfo\{words[0]:04x}{words[1]:04x}\FileDescription"
                    if version.VerQueryValueW(data, key, ctypes.byref(where), ctypes.byref(length)) and length.value > 1:
                        found = ctypes.wstring_at(where, length.value - 1).strip()
    except OSError:
        pass
    descriptions[path] = found
    return found


paths = {}  # (pid, when it started) -> its exe's path, read once per program


def path_of(pid):
    room, size = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
    handle = kernel.OpenProcess(0x1000, False, pid)  # only to look at it
    if not handle:
        return ""
    try:
        return room.value if kernel.QueryFullProcessImageNameW(ctypes.c_void_p(handle), 0, room, ctypes.byref(size)) else ""
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


def programs():
    """pid -> (exe, path, CPU seconds, memory GB) for every program, from one call to Windows (like Task Manager).
    A pid that was reused counts as a new program, because its start time is part of the path's key."""
    size = ctypes.c_ulong(1 << 20)
    while True:
        room = ctypes.create_string_buffer(size.value)
        status = ntdll.NtQuerySystemInformation(5, room, size, ctypes.byref(size))  # SystemProcessInformation
        if status != 0xC0000004 - (1 << 32):  # not "too small"
            break
        size.value += 1 << 16
    found, alive = {}, set()
    if status:
        return found
    at = 0
    while True:
        one = ProcessInfo.from_buffer(room, at)
        pid = one.pid or 0
        exe = ctypes.wstring_at(one.name, one.name_length // 2) if one.name else ("Idle" if pid == 0 else "")
        key = pid, one.created
        alive.add(key)
        if key not in paths:
            paths[key] = path_of(pid) if pid > 4 else ""
        found[pid] = (exe, paths[key], (one.kernel + one.user) / 1e7, one.working_set / GB)
        if not one.next:
            break
        at += one.next
    for gone in set(paths) - alive:
        del paths[gone]
    return found


def cards():
    """The real video cards: "luid_0x..._0x..." -> their own memory in GB, from DXGI. {} if it can't say."""
    found = {}
    try:
        dxgi = ctypes.WinDLL("dxgi")
    except OSError:
        return found
    factory = ctypes.c_void_p()
    iid = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le)  # IDXGIFactory1
    if dxgi.CreateDXGIFactory1(ctypes.byref(iid), ctypes.byref(factory)):
        return found
    call = lambda this, index, *types: ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *types)(
        ctypes.cast(this, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0][index])
    try:
        at = 0
        while True:
            adapter = ctypes.c_void_p()
            if call(factory, 12, ctypes.c_uint, ctypes.c_void_p)(factory, at, ctypes.byref(adapter)):  # EnumAdapters1
                break
            desc = AdapterDesc()
            if not call(adapter, 10, ctypes.c_void_p)(adapter, ctypes.byref(desc)) and not desc.flags & 2:  # GetDesc1, not software
                found[f"luid_0x{desc.luid.high & 0xffffffff:08X}_0x{desc.luid.low:08X}"] = desc.dedicated / GB
            call(adapter, 2)(adapter)  # Release
            at += 1
    finally:
        call(factory, 2)(factory)
    return found


class Reader:
    """Reads the PC. Keeps Windows' GPU and network counters open between reads, because a load needs two of them."""

    def __init__(self):
        self.query, self.counters = ctypes.c_void_p(), {}
        if pdh.PdhOpenQueryW(None, None, ctypes.byref(self.query)):
            self.query = None
        else:
            for name, path in (("engine", r"\GPU Engine(*)\Utilization Percentage"), ("memory", r"\GPU Adapter Memory(*)\Dedicated Usage"),
                               ("down", r"\Network Interface(*)\Bytes Received/sec"), ("up", r"\Network Interface(*)\Bytes Sent/sec")):
                counter = ctypes.c_void_p()
                if not pdh.PdhAddEnglishCounterW(self.query, path, None, ctypes.byref(counter)):
                    self.counters[name] = counter
            pdh.PdhCollectQueryData(self.query)
        self.sizes = cards()
        self.nvidia = self.open_nvidia()
        self.times, self.programs, self.at = cpu_times(), programs(), time.monotonic()

    def open_nvidia(self):
        try:
            nvml = ctypes.WinDLL("nvml.dll")
        except OSError:
            return None
        if nvml.nvmlInit_v2():
            return None
        handle = ctypes.c_void_p()
        if nvml.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(handle)):
            nvml.nvmlShutdown()
            return None
        return nvml, handle

    def values(self, name):
        """name's counter as [(instance, number)], or None."""
        counter = self.counters.get(name)
        if not counter:
            return None
        size, count = wintypes.DWORD(0), wintypes.DWORD(0)
        pdh.PdhGetFormattedCounterArrayW(counter, 0x8200, ctypes.byref(size), ctypes.byref(count), None)  # double, not capped at 100
        if not size.value:
            return None
        room = ctypes.create_string_buffer(size.value)
        if pdh.PdhGetFormattedCounterArrayW(counter, 0x8200, ctypes.byref(size), ctypes.byref(count), room):
            return None
        return [(one.name, one.number) for one in (Item * count.value).from_buffer(room) if not one.status]

    def gpu(self):
        """(load %, memory used GB, its card's total GB), each None if Windows can't say."""
        load = used = total = None
        if engines := self.values("engine"):
            busy = {}  # an engine of a card -> the load of all programs on it
            for name, number in engines:
                if found := re.search(r"(luid_0x\w{8}_0x\w{8})_phys_(\d+)_eng_(\d+)", name):
                    busy[found.groups()] = busy.get(found.groups(), 0) + number
            load = round(min(100, max(busy.values())), 1) if busy else 0
        if (cards_used := self.values("memory")) is not None:
            used_by = {}
            for name, number in cards_used:
                if found := re.search(r"luid_0x\w{8}_0x\w{8}", name):
                    used_by[found.group()] = used_by.get(found.group(), 0) + number / GB
            if self.sizes:
                biggest = max(self.sizes, key=self.sizes.get)
                used, total = used_by.get(biggest, 0), self.sizes[biggest]
            elif used_by:
                used = max(used_by.values())
        return load, used, total

    def temperature(self):
        if not self.nvidia:
            return None
        nvml, handle = self.nvidia
        degrees = ctypes.c_uint()
        return None if nvml.nvmlDeviceGetTemperature(handle, 0, ctypes.byref(degrees)) else degrees.value

    def network(self):
        down = sum(number for _, number in self.values("down") or [])
        up = sum(number for _, number in self.values("up") or [])
        return max(0, down), max(0, up)

    def read(self):
        """A new Reading. The CPU and the apps count from the last read."""
        times, found, at = cpu_times(), programs(), time.monotonic()
        if self.query:
            pdh.PdhCollectQueryData(self.query)
        mine = {os.getpid(), *usage.leash.programs()}
        apps = group(self.programs, found, at - self.at, os.cpu_count() or 1, mine)
        cpu = cpu_share(self.times, times)
        self.times, self.programs, self.at = times, found, at
        used, total = memory()
        load, card_used, card_total = self.gpu()
        down, up = self.network()
        chel_ram, chel_gpu = usage.share()
        try:
            free = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\").free / GB
        except OSError:
            free = 0
        return Reading(cpu, used, total, load, card_used, card_total, self.temperature(), apps, chel_ram, chel_gpu,
                       bool(usage.leash.programs()), free, down, up)

    def close(self):
        if self.query:
            pdh.PdhCloseQuery(self.query)
            self.query = None
        if self.nvidia:
            self.nvidia[0].nvmlShutdown()
            self.nvidia = None


# The thread

def now():
    """The last reading, or None if there is none from the last minute."""
    return latest if latest and time.monotonic() - latest_at < STALE else None


def fresh(wait=1.5):
    """The last reading, or one read now (at most wait seconds) when there is none: for her note."""
    global once
    if (reading := now()) is not None:
        return reading
    read_done.clear()
    once = True
    wake.set()
    read_done.wait(wait)
    return now()


def watch(open):
    """The window says whether the System tab is open. Opening it reads at once."""
    global tab_open
    if open and not tab_open:
        wake.set()
    tab_open = open


def problem(text):
    if text not in problems:
        problems.add(text)
        log.write(f"system: {text}")


def run():
    global latest, latest_at, once
    import settings
    reader = None
    while True:
        wait = pause(tab_open, settings.values.get("system warnings", True))
        if wait is None and not once:
            wake.wait()
            wake.clear()
            continue
        try:
            reader = reader or Reader()
            latest = reader.read()
            latest_at = time.monotonic()
            take(latest)
        except Exception as error:  # a broken read must not stop the thread
            problem(f"{type(error).__name__}: {error}")
        once = False
        read_done.set()
        if wait is None:
            continue
        wake.wait(wait)
        wake.clear()


def start():
    threading.Thread(target=run, daemon=True, name="system").start()
