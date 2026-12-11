"""Prints the Claude Code sessions she sees on this PC, and the news, every second for 20 seconds. Answer or start a
Claude session while it runs to see "needs you" and "done".

Run: .venv/Scripts/python.exe tests/try_claude.py"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import claude  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
end = time.monotonic() + float(sys.argv[1] if len(sys.argv) > 1 else 20)
while time.monotonic() < end:
    start = time.perf_counter()
    news = claude.take(claude.read(claude.FOLDER), time.monotonic())
    took = (time.perf_counter() - start) * 1000
    print(f"{took:5.1f} ms  " + "; ".join(f"{s.name} ({s.folder}, {s.status}{', desktop' if s.desktop else ''})" for s in claude.now()))
    for kind, s in news:
        print(f"   news: {kind} {s.name} -> she would say: {claude.sentence(news)}")
    print(f"   next to her eyes: {claude.look(time.monotonic())}")
    time.sleep(1)
