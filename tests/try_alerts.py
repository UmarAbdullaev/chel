"""Prints what she reads of the battery, the volume and the sound output, and how long each read takes. Change the volume
or plug in while it runs.

Run: .venv/Scripts/python.exe tests/try_alerts.py"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import alerts  # noqa: E402
import hands  # noqa: E402

end = time.monotonic() + 15
while time.monotonic() < end:
    start = time.perf_counter()
    state = alerts.read(hands)
    took = (time.perf_counter() - start) * 1000
    alerts.take(state, time.monotonic())
    print(f"{took:5.1f} ms  {state}  shows: {alerts.look(time.monotonic())}")
    time.sleep(.5)
