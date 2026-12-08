"""Keeps the heavy programs on a leash: all of them are closed when she sleeps, quits or crashes.

They are in one Windows "job", and so is everything they start themselves. Windows closes them all together."""

import ctypes
import subprocess
import threading
import time
from ctypes import wintypes

kernel = ctypes.WinDLL("kernel32")
kernel.CreateJobObjectW.restype = wintypes.HANDLE
lock = threading.RLock()  # so nothing is started while everything is being closed


def new_job():
    made = wintypes.HANDLE(kernel.CreateJobObjectW(None, None))
    limits = (ctypes.c_uint32 * 36)()
    limits[4] = 0x2000  # when Chel is gone, close everything in the job
    if not kernel.SetInformationJobObject(made, 9, limits, ctypes.sizeof(limits)):
        raise SystemExit("Windows did not give Chel a job to keep her programs in.")
    return made


job = new_job()


def start(command, flags=0, **options):
    """Start a program on the leash. It is paused until it is on it, so nothing can slip away."""
    with lock:
        process = subprocess.Popen(command, creationflags=flags | 0x4, **options)  # 0x4 = paused
        handle = wintypes.HANDLE(int(process._handle))
        if not kernel.AssignProcessToJobObject(job, handle):
            process.kill()
            raise OSError("a program could not be put on the leash, so it was not started")
        ctypes.windll.ntdll.NtResumeProcess(handle)
        return process


def running():
    """How many programs are on the leash."""
    counts = (ctypes.c_uint32 * 12)()
    kernel.QueryInformationJobObject(job, 1, counts, ctypes.sizeof(counts), None)
    return counts[10]


def programs():
    """The numbers Windows gave to the programs on the leash."""
    found = (ctypes.c_size_t * 101)()  # the first one has two numbers in it: how many there are, and how many fit here
    kernel.QueryInformationJobObject(job, 3, found, ctypes.sizeof(found), None)
    return list(found[1:1 + (found[0] >> 32)])


def work():
    """How much work all programs on the leash did so far: memory filled, reads, and bytes read.

    It only goes up, and starts again at 0 after close_all()."""
    counts = (ctypes.c_uint32 * 24)()
    kernel.QueryInformationJobObject(job, 8, counts, ctypes.sizeof(counts), None)
    return counts[8], counts[12] | counts[13] << 32, counts[18] | counts[19] << 32


def close_all():
    """Close every program on the leash, and wait until they are gone.

    Windows takes no new programs in a job for some seconds after that, so there is a new one for the next time."""
    global job
    with lock:
        while running():
            kernel.TerminateJobObject(job, 0)
            time.sleep(0.02)
        used, job = job, new_job()
        kernel.CloseHandle(used)
