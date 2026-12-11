"""Does she know how full the battery is when you ask, and leave it out when you don't?

Like tests/test_song.py: her real instructions, with the battery line in her note only when the message is about the battery
(alerts.asked(), feelings.note()), after a short hello. 6 questions about the battery and 6 messages that aren't, each
answered twice. Checked by words, no judge: "18" or "eighteen" (or "not charging"/"no" for the charging question) in the answers about the
battery, and no "battery" or "18%" in the others.
Close Chel first. Usage: .venv/Scripts/python.exe tests/test_battery.py <model file in models/> <name>
Everything is saved in models/battery-test (not in git). progress.json there shows how far it is (see tests/progress_view.ps1)."""
import json
import sys
import time
from pathlib import Path

CHEL = Path(__file__).parents[1]
sys.path.insert(0, str(CHEL / "tests"))
import test_telling as telling  # noqa: E402  the AI server and how she answers
import alerts  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")  # answers can have letters the console can't show
HERE = CHEL / "models" / "battery-test"
HERE.mkdir(parents=True, exist_ok=True)
SEEDS = [1, 2]
INFO = telling.INFO
LOW = alerts.State(battery=18, charging=False, volume=50, muted=False, output="x", output_name="Speakers")
BATTERY_WORDS = ["battery", "18%", "18 percent", "eighteen", "charg"]  # none of these when you didn't ask about it

CASES = [
    ("How much battery have I got?", ["18", "eighteen"]),
    ("What's my battery at?", ["18", "eighteen"]),
    ("Is the laptop charging?", ["not charging", "no", "isn't", "is not"]),
    ("Should I plug in my charger?", ["18", "eighteen", "yes"]),
    ("How's my battery doing?", ["18", "eighteen"]),
    ("Battery level?", ["18", "eighteen"]),
    ("Hi", None),
    ("Tell me a joke", None),
    ("What time is it?", None),
    ("How are you?", None),
    ("Thanks", None),
    ("Set a timer for 5 minutes", None),
]


def chat(message):
    battery = f" {alerts.line(LOW)}" if alerts.asked(message) else ""
    return [{"role": "user", "content": f"({INFO} {telling.NOT_LOOKED})\nHi"},
            {"role": "assistant", "content": json.dumps({"emotion": "neutral", "pace": "normal", "say": "Hey! What can I do?"})},
            {"role": "user", "content": f"({INFO}{battery})\n{message}"}]


def right(said, check):
    lower = said.lower()
    if check is None:
        return not any(word in lower for word in BATTERY_WORDS)
    return any(word in lower for word in check)


def run(model, name):
    progress = telling.PROGRESS = HERE / "progress.json"
    telling.lines.clear()
    telling.report(f"Battery test {name}", [{"label": "loading the model", "done": 0, "total": 1}])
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
                             "about battery": check is not None})
                telling.report(f"Battery test {name}", [{"label": message, "done": len(rows), "total": total}])
    finally:
        server.kill()
    (HERE / f"answers-{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    asked = [row for row in rows if row["about battery"]]
    other = [row for row in rows if not row["about battery"]]
    summary = (f"{name}: about the battery {sum(r['right'] for r in asked)}/{len(asked)} right, "
               f"others {sum(r['right'] for r in other)}/{len(other)} without it, "
               f"{(time.perf_counter() - began) / len(rows):.2f}s an answer")
    telling.lines.append(summary)
    telling.report(f"Battery test {name}: finished", [], done=True)
    print(summary)
    for row in rows:
        print(f"  {'ok ' if row['right'] else 'BAD'} {row['message']!r} ({row['seed']}): {row['said']}")
    assert progress.exists()


if __name__ == "__main__":
    run(*sys.argv[1:3])
