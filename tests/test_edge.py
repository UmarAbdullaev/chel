"""Checks her invisible Edge: a Bing search, reading a page, and that closing it leaves nothing running. Prints the times.

No AI. Each round starts a new Edge, like a lookup does. Needs the internet.
models/edge-test/progress.json shows how far it is (see tests/progress_view.ps1).
Run: .venv\\Scripts\\python.exe tests\\test_edge.py [rounds] [name]"""

import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import leash  # noqa: E402
import web  # noqa: E402

ROUNDS = int(sys.argv[1]) if len(sys.argv) > 1 else 3
NAME = sys.argv[2] if len(sys.argv) > 2 else "edge"
PROGRESS = Path(__file__).parents[1] / "models" / "edge-test" / "progress.json"
PROGRESS.parent.mkdir(parents=True, exist_ok=True)
SEARCH = "Denis Villeneuve age"
PAGE = "https://en.wikipedia.org/wiki/Canberra"
times = {}  # what was timed: the seconds of each round
boxes = []  # if Bing's answer box ("59 years old") came, each round


def timed(name, work):
    began = time.perf_counter()
    result = work()
    times.setdefault(name, []).append(time.perf_counter() - began)
    return result


def left_over():
    """Edge programs still running with her profile folder."""
    found = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "(Get-CimInstance Win32_Process -Filter \"Name='msedge.exe' or Name='chrome.exe'\" | "
                            "Where-Object { $_.CommandLine -like '*chel-edge-*' }).Count"],
                           capture_output=True, text=True).stdout.strip()
    return int(found or 0)


def one_round(at):
    edge = web.Edge()
    try:
        found, box = timed("first search (starts Edge)", lambda: edge.bing(SEARCH))
        addresses = [address for address, _ in found if address.startswith("http")]
        assert len(addresses) >= 3, f"only {len(addresses)} results with addresses: {found}"
        boxes.append("59" in box)  # Bing leaves its answer box out now and then: 2 of 10 with Playwright too (10 December)
        print(f"  round {at}: {len(found)} results, first: {addresses[0]}" + (f", box: {box[:60]!r}" if box else ""))

        found, _ = timed("second search", lambda: edge.bing("capital of Australia"))
        assert sum(address.startswith("http") for address, _ in found) >= 3, f"second search: {found}"

        steps = []
        pages = timed("read, downloaded", lambda: edge.read([(PAGE, "")], lambda *step: steps.append(step)))
        assert "capital" in pages[0][2], f"downloaded page: {pages[0][2][:200]!r}"
        if steps:  # the download took longer than web.WAIT, so Edge opened it: allowed, but worth knowing
            print(f"  round {at}: the download was slow, Edge opened the page")
        steps.clear()

        real = web.download
        web.download = lambda address: ""  # as if the download gave nothing, so Edge opens it
        try:
            pages = timed("read, opened in Edge", lambda: edge.read([(PAGE, "")], lambda *step: steps.append(step)))
        finally:
            web.download = real
        assert steps == [("open", web.site(PAGE))], f"steps: {steps}"
        assert "capital" in pages[0][2], f"page from Edge: {pages[0][2][:200]!r}"
    finally:
        group = edge.group
        timed("close", edge.close)
    assert group not in leash.groups, "her Edge group is still open"
    time.sleep(0.5)
    assert left_over() == 0, f"{left_over()} Edge programs are still running"


def report(done, lines):
    bars = [{"label": f"round {done} of {ROUNDS}", "done": done, "total": ROUNDS}]
    PROGRESS.write_text(json.dumps({"title": f"Edge test {NAME}", "lines": lines, "bars": bars, "done": done == ROUNDS}), encoding="utf-8")


report(0, [])
for at in range(1, ROUNDS + 1):
    one_round(at)
    report(at, [f"{name}: {statistics.median(seconds):.2f} s" for name, seconds in times.items()])

print(f"\nAll passed. Seconds, middle of {ROUNDS} rounds (fastest - slowest):")
for name, seconds in times.items():
    print(f"  {name:28} {statistics.median(seconds):5.2f}  ({min(seconds):.2f} - {max(seconds):.2f})")
print(f"Bing's answer box in {sum(boxes)} of {ROUNDS} first searches.")
