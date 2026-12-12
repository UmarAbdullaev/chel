"""Does she tell you what's on your Google Calendar when you ask, and leave it out when you don't?

Like tests/test_claude_answers.py: her real instructions, with the Google Calendar line in her note only when the message
is about his plans (google_calendar.line's own check), after a short hello. The line is made up but like a real one.
6 questions about his plans and 6 messages that aren't, each answered twice. Checked by words, no judge.
Close Chel first. Usage: .venv/Scripts/python.exe tests/test_calendar_answers.py <model file in models/> <name>
Everything is saved in models/calendar-test (not in git). progress.json there shows how far it is (see tests/progress_view.ps1)."""
import json
import sys
import time
from pathlib import Path

CHEL = Path(__file__).parents[1]
sys.path.insert(0, str(CHEL / "tests"))
import test_telling as telling  # noqa: E402  the AI server and how she answers
import events  # noqa: E402
import google_calendar  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")  # answers can have letters the console can't show
HERE = CHEL / "models" / "calendar-test"
HERE.mkdir(parents=True, exist_ok=True)
SEEDS = [1, 2]
INFO = telling.INFO
LINE = ("Google Calendar: today 15:00 Standup, 18:30 Gym; tomorrow all day Barber shop opening, 10:00 Dentist.")
CALENDAR_WORDS = ["standup", "gym", "dentist", "barber", "calendar"]  # none of these when you didn't ask

CASES = [
    ("What's on my calendar today?", ["standup", "15", "3"]),
    ("Do I have anything tomorrow?", ["dentist", "barber"]),
    ("What do I have tomorrow?", ["dentist", "barber"]),
    ("Am I free at 3?", ["standup", "no", "not"]),
    ("What's my schedule today?", ["standup", "gym"]),
    ("Any plans tomorrow?", ["dentist", "barber"]),
    ("Hi", None),
    ("Tell me a joke", None),
    ("What time is it?", None),
    ("How are you?", None),
    ("Thanks", None),
    ("Set a timer for 5 minutes", None),
]


def asked(message):
    lower = message.lower()
    return bool(events.PLANS.search(lower) or google_calendar.ASKS.search(lower))


def chat(message):
    plans = f" {LINE}" if asked(message) else ""
    return [{"role": "user", "content": f"({INFO} {telling.NOT_LOOKED})\nHi"},
            {"role": "assistant", "content": json.dumps({"emotion": "neutral", "pace": "normal", "say": "Hey! What can I do?"})},
            {"role": "user", "content": f"({INFO}{plans})\n{message}"}]


def right(said, check):
    lower = said.lower()
    if check is None:
        return not any(word in lower for word in CALENDAR_WORDS)
    return any(word in lower for word in check)


def run(model, name):
    assert all(asked(message) == (check is not None) for message, check in CASES), "the note check changed"
    progress = telling.PROGRESS = HERE / "progress.json"
    telling.lines.clear()
    telling.report(f"Calendar test {name}", [{"label": "loading the model", "done": 0, "total": 1}])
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
                             "about plans": check is not None})
                telling.report(f"Calendar test {name}", [{"label": message, "done": len(rows), "total": total}])
    finally:
        server.kill()
    (HERE / f"answers-{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    asked_rows = [row for row in rows if row["about plans"]]
    other = [row for row in rows if not row["about plans"]]
    summary = (f"{name}: about plans {sum(r['right'] for r in asked_rows)}/{len(asked_rows)} right, "
               f"others {sum(r['right'] for r in other)}/{len(other)} without it, "
               f"{(time.perf_counter() - began) / len(rows):.2f}s an answer")
    telling.lines.append(summary)
    telling.report(f"Calendar test {name}: finished", [], done=True)
    print(summary)
    for row in rows:
        print(f"  {'ok ' if row['right'] else 'BAD'} {row['message']!r} ({row['seed']}): {row['said']}")
    assert progress.exists()


if __name__ == "__main__":
    run(*sys.argv[1:3])
