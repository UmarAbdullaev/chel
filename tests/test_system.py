"""Checks the system monitor's numbers without a busy PC: the CPU share, the busiest apps, the warning
next to her eyes, the line in her note. Then one real read of this PC, to see it works and is quick.

Run: .venv\\Scripts\\python.exe tests\\test_system.py"""

import sys
import time
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import system  # noqa: E402
import usage  # noqa: E402
from system import App, Reading  # noqa: E402

# The CPU: busy share between two (idle, kernel, user) readings. Kernel time has the idle time in it
assert system.cpu_share((100, 150, 50), (130, 200, 70)) == 57.14, system.cpu_share((100, 150, 50), (130, 200, 70))
assert system.cpu_share((1, 1, 1), (1, 1, 1)) is None  # nothing moved: no number, and no division by zero
assert system.cpu_share((10, 10, 10), (5, 5, 5)) is None  # the clock went back: no number
assert 0 <= system.cpu_share((0, 0, 0), (0, 10, 50)) <= 100  # odd numbers stay between 0 and 100

# The busiest apps, grouped by program
before = {1: ("chrome.exe", "C:/c.exe", 1.0, 1.0), 2: ("chrome.exe", "C:/c.exe", 2.0, 0.5), 3: ("Idle", "", 0, 0),
          10: ("python.exe", "C:/p.exe", 5.0, 1.5), 11: ("llama-server.exe", "C:/l.exe", 1.0, 0.7),
          5: ("odd.exe", "C:/o.exe", 3.0, 0.1)}
after = {1: ("chrome.exe", "C:/c.exe", 1.5, 1.0), 2: ("chrome.exe", "C:/c.exe", 2.5, 0.5), 3: ("Idle", "", 9, 0),
         10: ("python.exe", "C:/p.exe", 5.2, 1.5), 11: ("llama-server.exe", "C:/l.exe", 1.0, 0.7),
         4: ("new.exe", "C:/n.exe", 50.0, 0.1), 5: ("odd.exe", "C:/o.exe", 0.1, 0.1),
         6: ("System Idle Process", "", 99, 0)}
apps = system.group(before, after, 1.0, 4, chel={10, 11})
names = [one.name for one in apps]
assert names[:2] == ["Chrome", "Chel"], names
assert apps[0].cpu == 25.0 and apps[0].memory == 1.5, apps[0]  # (0.5 + 0.5) s / (1 s * 4 cores), 1.0 + 0.5 GB
assert apps[1].cpu == 5.0 and round(apps[1].memory, 2) == 2.2, apps[1]  # her python and her AI server together
assert "Idle" not in names and "System Idle Process" not in names
assert all(0 <= one.cpu <= 100 for one in apps), apps  # a new pid and a reused pid count 0, not 50 s or -2.9 s
assert {"New", "Odd"} <= set(names)
assert system.group({}, after, 0, 4, chel=set())[0].cpu == 0  # no time between: no division by zero


def reading(**changes):
    made = Reading(cpu=34, memory=19.5, memory_total=32, gpu=12, gpu_memory=3.2, gpu_total=8, temperature=62, apps=apps,
                   chel_ram=2.2, chel_gpu=1.3, awake=True, disk_free=212, down=1.2 * 1024 ** 2, up=40 * 1024)
    return replace(made, **changes)


# The warning: two reads at 90% or more, gone after one below
system.reset()


def busy(cpu, memory_percent):
    return reading(cpu=cpu, memory=memory_percent * 32 / 100, memory_total=32)


# By time, not by count (the final review): high on every read for 30 s. With the tab closed that is two reads
system.take(busy(95, 50), 0)
assert system.look(0) is None  # one read is a spike
system.take(busy(94, 50), 30)
assert system.look(30) == "CPU 94% · Chrome", system.look(30)
system.take(busy(40, 50), 60)
assert system.look(60) is None  # one read below and it goes
system.take(busy(50, 92), 90)
system.take(busy(91, 93), 120)
assert system.look(120) == "Memory 93% · Chel", system.look(120)  # memory names the biggest by memory
system.take(busy(None, 93), 150)
assert system.look(150) == "Memory 93% · Chel"  # no CPU number changes nothing
system.reset()
system.take(busy(95, 50), 0)
system.take(busy(40, 50), 15)
system.take(busy(95, 50), 30)
assert system.look(30) is None  # the high reads must be in a row
system.take(busy(96, 50), 60)
system.take(reading(cpu=97, apps=[]), 61)
assert system.look(61) == "CPU 97%", system.look(61)  # no app known: just the number
# The tab open: a read every second. A 2-second spike while you look is not a warning
system.reset()
for second in range(3):
    system.take(busy(95, 50), 200 + second)
assert system.look(202) is None
system.take(busy(30, 50), 203)
for second in range(31):
    system.take(busy(95, 50), 300 + second)
assert system.look(330) == "CPU 95% · Chrome"  # 30 s of real load while you look: yes
# An old warning doesn't stay when nothing reads any more (the warnings switched off, then on)
assert system.look(330 + system.STALE + 1) is None
system.take(busy(None, 50), 400)
assert system.high_since["CPU"] is None  # 70 s after the last high read: it starts again
system.reset()
assert system.look(1) is None

# How long the thread waits
assert system.pause(True, False) == 2 and system.pause(True, True) == 2  # every 2 seconds while you look (Umar, 11 December)
assert system.pause(False, True) == 30
assert system.pause(False, False) is None

# Her note
for asked in ("why is my pc so slow", "How much RAM do you use?", "what's using my CPU", "is my GPU busy",
              "How's my computer doing?", "my laptop is laggy"):
    assert system.asked(asked), asked
for other in ("hi", "tell me a joke", "play some music", "what time is it", "remember my mum's birthday"):
    assert not system.asked(other), other
assert system.line(None) == ""
# The wording that the 2B answered best with (0/12 before, 6/12 with it; the 4B 12 sensible answers of 12), 11 December
assert system.line(reading()) == (
    "His PC right now, from the system monitor: the CPU is 34% busy; memory 19.5 of 32 GB used (61%); the GPU is 12% busy, "
    "its memory 3.2 of 8 GB. The busiest app is Chrome (25% CPU, 1.5 GB). You (Chel) use 2.2 GB of RAM and 1.3 GB of GPU "
    "memory. Answer with these numbers."), system.line(reading())
plain = system.line(reading(gpu=None, gpu_memory=None, gpu_total=None, chel_gpu=None, apps=[]))
assert plain == ("His PC right now, from the system monitor: the CPU is 34% busy; memory 19.5 of 32 GB used (61%). "
                 "You (Chel) use 2.2 GB of RAM. Answer with these numbers."), plain
only_memory = system.line(reading(gpu=None))
assert "the GPU memory is 3.2 of 8 GB used." in only_memory, only_memory
assert "You (Chel) use 0.3 GB of RAM; your AI is asleep." in system.line(reading(awake=False, chel_ram=0.3, chel_gpu=None))

# Her note gets the line only when you ask about the PC, and only while the System switch is on
import feelings  # noqa: E402
import settings  # noqa: E402
real_now = system.now
system.now = lambda: reading()
try:
    settings.values["system"] = True
    assert "His PC right now" in feelings.note("why is my pc so slow"), feelings.note("why is my pc so slow")
    assert "His PC" not in feelings.note("hi")
    settings.values["system"] = False
    assert "His PC" not in feelings.note("why is my pc so slow")
    settings.values["system"] = True
    system.now = lambda: None
    assert "His PC" not in feelings.note("why is my pc so slow")  # nothing read yet: no line
finally:
    system.now = real_now

# Numbers older than a minute are not shown or said (the tab closed and the warnings off: nothing reads)
system.latest, system.latest_at = reading(), time.monotonic()
assert system.now() is system.latest
system.latest_at = time.monotonic() - 61
assert system.now() is None
system.latest = None

# Her own share, read right away
ram, gpu = usage.share()
assert 0 < ram < 64 and (gpu is None or gpu >= 0), (ram, gpu)

# The real reads on this PC: sane, and quick
reader = system.Reader()
reader.read()
time.sleep(1)
started = time.perf_counter()
real = reader.read()
took = time.perf_counter() - started
assert real.cpu is not None and 0 <= real.cpu <= 100, real.cpu
assert 0 < real.memory < real.memory_total, real
assert real.disk_free > 0 and real.down >= 0 and real.up >= 0, real
assert real.apps and all(0 <= one.cpu <= 100 for one in real.apps), real.apps[:3]
assert real.gpu is None or 0 <= real.gpu <= 100, real.gpu
assert real.chel_ram > 0
print(f"one read: {took * 1000:.0f} ms; CPU {real.cpu}%, memory {real.memory:.1f}/{real.memory_total:.0f} GB, "
      f"GPU {real.gpu}% {real.gpu_memory}/{real.gpu_total} GB {real.temperature}°C, disk {real.disk_free:.0f} GB free, "
      f"busiest {[(one.name, one.cpu) for one in real.apps[:3]]}")
assert took < .2, took
# Cheap enough to read every second (the spec: about 1% of one core): all programs in one call, their paths read once
started = time.perf_counter()
for _ in range(10):
    reader.read()
each = (time.perf_counter() - started) / 10
print(f"a read takes {each * 1000:.1f} ms")
assert each < .008, each  # 1% of one core is 10 ms a second
before_paths = dict(system.paths)
reader.read()
assert all(system.paths[key] == path for key, path in before_paths.items() if key in system.paths)
assert any(one.path.lower().endswith(".exe") for one in reader.read().apps)  # paths still found, for the icons
reader.close()

# Asked about the PC while nothing reads (the tab closed, the warnings off): she reads once and answers
settings.values["system warnings"] = False
system.watch(False)
system.latest, system.once = None, False  # the note checks above asked for a read before the thread was there
system.wake.clear()
system.start()
time.sleep(.3)
assert system.now() is None
got = system.fresh(3)
assert got is not None and got.memory_total > 0, got
settings.values["system warnings"] = True

print("system: all good")
