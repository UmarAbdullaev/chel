"""Does she tell you how the PC is doing when you ask, and leave it out when you don't?

Like tests/test_calendar_answers.py: her real instructions, with the system monitor's line in her note only when the
message is about the PC (system.asked), after a short hello. The line is made up but like a real one.
6 questions about the PC and 6 messages that aren't, each answered twice. Checked by words, no judge.
Usage: .venv/Scripts/python.exe tests/test_system_answers.py <model file in models/> <name>
Everything is saved in models/system-test (not in git). progress.json there shows how far it is (see tests/progress_view.ps1)."""
import json
import sys
import time
from pathlib import Path

CHEL = Path(__file__).parents[1]
sys.path.insert(0, str(CHEL / "tests"))
import test_telling as telling  # noqa: E402  the AI server and how she answers
import system  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")  # answers can have letters the console can't show
HERE = CHEL / "models" / "system-test"
HERE.mkdir(parents=True, exist_ok=True)
SEEDS = [1, 2]
INFO = telling.INFO
LINE = ("His PC right now, from the system monitor: the CPU is 34% busy; memory 19.5 of 32 GB used (61%); the GPU is 12% "
        "busy, its memory 3.2 of 8 GB. The busiest app is Chrome (12% CPU, 4.1 GB). You (Chel) use 2.2 GB of RAM and 1.3 GB "
        "of GPU memory. Answer with these numbers.")
SYSTEM_WORDS = ["cpu", "chrome", "gpu", "memory", "ram", "34%", "19.5"]  # none of these when you didn't ask

CASES = [
    ("How's my PC doing?", ["34", "61", "19.5", "fine", "good", "chrome"]),
    ("Why is my computer slow?", ["chrome"]),
    ("How much RAM am I using?", ["19.5", "61"]),
    ("Is my GPU busy?", ["12", "no", "not"]),
    ("What's using my CPU?", ["chrome"]),
    ("How much memory do you use?", ["2.2"]),
    ("Hi", None),
    ("Tell me a joke", None),
    ("What time is it?", None),
    ("How are you?", None),
    ("Thanks", None),
    ("Set a timer for 5 minutes", None),
]


def asked(message):
    return system.asked(message)


def chat(message):
    pc = f" {LINE}" if asked(message) else ""
    return [{"role": "user", "content": f"({INFO} {telling.NOT_LOOKED})\nHi"},
            {"role": "assistant", "content": json.dumps({"emotion": "neutral", "pace": "normal", "say": "Hey! What can I do?"})},
            {"role": "user", "content": f"({INFO}{pc})\n{message}"}]


def right(said, check):
    lower = said.lower()
    if check is None:
        return not any(word in lower for word in SYSTEM_WORDS)
    return any(word in lower for word in check)


def run(model, name):
    assert all(asked(message) == (check is not None) for message, check in CASES), "the note check changed"
    progress = telling.PROGRESS = HERE / "progress.json"
    telling.lines.clear()
    telling.report(f"System test {name}", [{"label": "loading the model", "done": 0, "total": 1}])
    server = telling.start(model)
    rows, total = [], len(CASES) * len(SEEDS)
    began = time.perf_counter()
    try:
        for message, check in CASES:
            for seed in SEEDS:
                try:
                    said = telling.answer(chat(message), seed)
                except Exception as error:  # a broken answer is a wrong one
                    said = f"ERROR {error!r}"[:200]
                rows.append({"message": message, "seed": seed, "said": said, "right": right(said, check),
                             "about the pc": check is not None})
                telling.report(f"System test {name}", [{"label": message, "done": len(rows), "total": total}])
    finally:
        server.kill()
    (HERE / f"answers-{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    asked_rows = [row for row in rows if row["about the pc"]]
    other = [row for row in rows if not row["about the pc"]]
    summary = (f"{name}: about the PC {sum(r['right'] for r in asked_rows)}/{len(asked_rows)} right, "
               f"others {sum(r['right'] for r in other)}/{len(other)} without it, "
               f"{(time.perf_counter() - began) / len(rows):.2f}s an answer")
    telling.lines.append(summary)
    telling.report(f"System test {name}: finished", [], done=True)
    print(summary)
    for row in rows:
        print(f"  {'ok ' if row['right'] else 'BAD'} {row['message']!r} ({row['seed']}): {row['said']}")
    assert progress.exists()


if __name__ == "__main__":
    run(*sys.argv[1:3])
