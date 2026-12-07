"""Keeps the heavy programs on a leash: all of them are closed when she sleeps, quits or crashes.

They are in one Windows "job", and so is everything they start themselves. Windows closes them all together."""

import ctypes
import subprocess
import time
from ctypes import wintypes

kernel = ctypes.WinDLL("kernel32")
kernel.CreateJobObjectW.restype = wintypes.HANDLE
job = wintypes.HANDLE(kernel.CreateJobObjectW(None, None))
limits = (ctypes.c_uint32 * 36)()
limits[4] = 0x2000  # when Chel is gone, close everything in the job
if not kernel.SetInformationJobObject(job, 9, limits, ctypes.sizeof(limits)):
    raise SystemExit("Windows did not give Chel a job to keep her programs in.")


def start(command, flags=0, **options):
    """Start a program on the leash. It is paused until it is on it, so nothing can slip away."""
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


def work():
    """How much work all programs on the leash did so far: memory filled, reads, and bytes read. It only goes up."""
    counts = (ctypes.c_uint32 * 24)()
    kernel.QueryInformationJobObject(job, 8, counts, ctypes.sizeof(counts), None)
    return counts[8], counts[12] | counts[13] << 32, counts[18] | counts[19] << 32


def close_all():
    """Close every program on the leash, and wait until they are gone."""
    while running():
        kernel.TerminateJobObject(job, 0)
        time.sleep(0.02)
