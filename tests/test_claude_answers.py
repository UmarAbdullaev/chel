"""Does she tell you what Claude Code did when you ask, and leave it out when you don't?

Like tests/test_battery.py: her real instructions, with the Claude line in her note only when the message is about Claude
(claude.asked(), feelings.note()), after a short hello. The line is made up but like a real one: one session working,
one finished with Claude's last reply. 6 questions about Claude and 6 messages that aren't, each answered twice.
Checked by words, no judge: the right thing from the reply or the state in the answers about Claude, and no "Claude"
or "session" in the others.
Close Chel first. Usage: .venv/Scripts/python.exe tests/test_claude_answers.py <model file in models/> <name>
Everything is saved in models/claude-test (not in git). progress.json there shows how far it is (see tests/progress_view.ps1)."""
import json
import sys
import time
from pathlib import Path

CHEL = Path(__file__).parents[1]
sys.path.insert(0, str(CHEL / "tests"))
import test_telling as telling  # noqa: E402  the AI server and how she answers
import claude  # noqa: E402


sys.stdout.reconfigure(encoding="utf-8")  # answers can have letters the console can't show
HERE = CHEL / "models" / "claude-test"
HERE.mkdir(parents=True, exist_ok=True)
SEEDS = [1, 2]
INFO = telling.INFO
LINE = ('Claude Code, their AI coder, in each chat: "Landing page" (in divanda) is still working on it right now. "Barber queue booking logic" (in divanda) finished '
        '4 minutes ago, Claude\'s last reply: "Fixed the double bookings: two people could book the same barber at the '
        'same time, because the check and the booking were separate steps. Now they happen together, and a second '
        'booking gets a friendly error. I added 3 tests for it and all 41 tests pass. Not pushed yet."')
CLAUDE_WORDS = ["claude", "session", "barber", "booking"]  # none of these when you didn't ask about it

CASES = [
    ("Is Claude done?", ["barber", "booking", "queue", "finished", "done", "yes"]),
    ("What did Claude do in the barber session?", ["double", "same time", "same barber", "two people"]),
    ("Did Claude push it?", ["not pushed", "no", "hasn't", "has not", "isn't pushed", "not yet"]),
    ("What's Claude working on now?", ["landing"]),
    ("Sum up what Claude said", ["double", "same time", "same barber", "two people", "test"]),
    ("Do the tests pass in the Claude session?", ["41", "all", "yes", "pass"]),
    ("Hi", None),
    ("Tell me a joke", None),
    ("What time is it?", None),
    ("How are you?", None),
    ("Thanks", None),
    ("Set a timer for 5 minutes", None),
]


def chat(message):
    sessions = f" {LINE}" if claude.asked(message) else ""
    return [{"role": "user", "content": f"({INFO} {telling.NOT_LOOKED})\nHi"},
            {"role": "assistant", "content": json.dumps({"emotion": "neutral", "pace": "normal", "say": "Hey! What can I do?"})},
            {"role": "user", "content": f"({INFO}{sessions})\n{message}"}]


def right(said, check):
    lower = said.lower()
    if check is None:
        return not any(word in lower for word in CLAUDE_WORDS)
    return any(word in lower for word in check)


def run(model, name):
    progress = telling.PROGRESS = HERE / "progress.json"
    telling.lines.clear()
    telling.report(f"Claude test {name}", [{"label": "loading the model", "done": 0, "total": 1}])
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
                             "about claude": check is not None})
                telling.report(f"Claude test {name}", [{"label": message, "done": len(rows), "total": total}])
    finally:
        server.kill()
    (HERE / f"answers-{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    asked = [row for row in rows if row["about claude"]]
    other = [row for row in rows if not row["about claude"]]
    summary = (f"{name}: about Claude {sum(r['right'] for r in asked)}/{len(asked)} right, "
               f"others {sum(r['right'] for r in other)}/{len(other)} without it, "
               f"{(time.perf_counter() - began) / len(rows):.2f}s an answer")
    telling.lines.append(summary)
    telling.report(f"Claude test {name}: finished", [], done=True)
    print(summary)
    for row in rows:
        print(f"  {'ok ' if row['right'] else 'BAD'} {row['message']!r} ({row['seed']}): {row['said']}")
    assert progress.exists()


if __name__ == "__main__":
    run(*sys.argv[1:3])
