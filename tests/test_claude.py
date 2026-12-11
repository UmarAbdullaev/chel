"""Checks what she makes of Claude Code's sessions, without Claude Code: made-up session files in a temporary folder.

Run: .venv/Scripts/python.exe tests/test_claude.py"""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import claude  # noqa: E402

FOLDER = Path(tempfile.mkdtemp(prefix="chel-claude-"))
living = set()


def alive(pid):
    return pid in living


def write(pid, status, name="", cwd="C:\\Work\\chel", at=1_000_000, entrypoint="claude-desktop"):
    living.add(pid)
    (FOLDER / f"{pid}.json").write_text(json.dumps({"pid": pid, "sessionId": "x", "cwd": cwd, "name": name, "status": status,
                                                    "statusUpdatedAt": at, "entrypoint": entrypoint}), encoding="utf-8")


def read():
    return claude.read(FOLDER, alive)


# Reading, and what is skipped
write(1, "idle", "Old work", at=1_000_000)
write(2, "busy", "Barber queue", cwd="C:\\Work\\divanda", at=3_000_000)
write(3, "waiting", "Next plan item", at=2_000_000, entrypoint="cli")
write(4, "idle", "", cwd="C:\\Work\\landing", at=4_000_000)  # no name: the folder's name
(FOLDER / "5.json").write_text('{"pid": 5, "sta', encoding="utf-8")  # half written
living.add(5)
write(6, "busy", "Crashed")
living.discard(6)  # its process is gone
(FOLDER / "7.json").write_text(json.dumps({"sessionId": "no pid"}), encoding="utf-8")
(FOLDER / "1.abc.key").write_text("secret", encoding="utf-8")  # never read
sessions = read()
assert sorted(s.pid for s in sessions) == [1, 2, 3, 4], [s.pid for s in sessions]
by = {s.pid: s for s in sessions}
assert by[2].name == "Barber queue" and by[2].folder == "divanda" and by[2].status == "busy" and by[2].since == 3000
assert by[4].name == "landing"
assert by[1].desktop and not by[3].desktop

# The first reading is no news, also with a session that waits
claude.reset()
assert claude.take(sessions, 0) == []
assert claude.look(0) == ("waiting", ""), claude.look(0)  # no "needs you" words for what she found when she started
# The order in the tab: waiting, then working, then idle, newest first
assert [s.pid for s in claude.now()] == [3, 2, 4, 1], [s.pid for s in claude.now()]
assert not any(claude.finished(s) for s in claude.now())

# busy -> idle is done, idle -> waiting needs you, waiting -> busy is nothing
write(2, "idle", "Barber queue", cwd="C:\\Work\\divanda", at=5_000_000)
write(1, "waiting", "Old work", at=5_000_000)
write(3, "busy", "Next plan item", at=5_000_000, entrypoint="cli")
news = claude.take(read(), 10)
assert [(kind, s.pid) for kind, s in news] == [("needs", 1), ("done", 2)], [(kind, s.pid) for kind, s in news]
assert claude.finished(next(s for s in claude.now() if s.pid == 2))
assert not claude.finished(next(s for s in claude.now() if s.pid == 4))
assert claude.look(10) == ("needs", "Old work"), claude.look(10)
assert claude.look(10 + claude.NEEDS_WORDS + .1) == ("waiting", "")
# A session that disappears is no news
(FOLDER / "4.json").unlink()
assert claude.take(read(), 20) == []
# Done shows for a few seconds, then working
write(1, "busy", "Old work", at=6_000_000)
write(3, "idle", "Next plan item", at=6_000_000, entrypoint="cli")
assert [kind for kind, _ in claude.take(read(), 30)] == ["done"]
assert claude.look(30) == ("done", "Next plan item")
assert claude.look(30 + claude.DONE_FOR + .1) == ("working", "")
# Two waiting at once
write(1, "waiting", "Old work", at=7_000_000)
write(2, "waiting", "Barber queue", at=7_000_000)
claude.take(read(), 40)
assert claude.look(40) == ("needs", "2 sessions"), claude.look(40)
# Nothing open
for one in FOLDER.glob("*.json"):
    one.unlink()
claude.take(read(), 50)
assert claude.now() == [] and claude.look(50) is None
# No folder at all
assert claude.read(FOLDER / "missing", alive) == []

# What she says
s = {name: claude.Session(pid=0, name=name, folder="", status="idle", since=0, desktop=True) for name in "ABC"}
assert claude.sentence([("done", s["A"])]) == "Claude is done with A."
assert claude.sentence([("done", s["A"]), ("done", s["B"])]) == "Claude is done with A and B."
assert claude.sentence([("done", s["A"]), ("done", s["B"]), ("done", s["C"])]) == "Claude is done with A, B and C."
assert claude.sentence([("needs", s["A"])]) == "Claude needs you in A."
assert claude.sentence([("done", s["B"]), ("needs", s["A"])]) == "Claude needs you in A, and is done with B."
assert claude.sentence([]) == ""

# When she says it
both = [("needs", s["A"]), ("done", s["B"])]
assert claude.to_say(both, switched_on=False, fullscreen=False, in_front=lambda one: False) == ""
assert claude.to_say(both, switched_on=True, fullscreen=True, in_front=lambda one: False) == ""
assert claude.to_say([("done", s["A"])], switched_on=True, fullscreen=False, in_front=lambda one: True) == ""
assert claude.to_say(both, switched_on=True, fullscreen=False, in_front=lambda one: one is s["A"]) == "Claude is done with B."
assert claude.to_say(both, switched_on=True, fullscreen=False, in_front=lambda one: False) == "Claude needs you in A, and is done with B."

# A Claude Code update writes a field another way, or a pid too big for Windows: that file is skipped, the others still show
import tempfile as odd_temp
odd = Path(odd_temp.mkdtemp(prefix="chel-claude-odd-"))
(odd / "1.json").write_text(json.dumps({"pid": 1, "status": "busy", "name": "Good", "statusUpdatedAt": 5000}), encoding="utf-8")
(odd / "2.json").write_text(json.dumps({"pid": 2, "status": "busy", "statusUpdatedAt": "2026-12-11T10:00:00Z"}), encoding="utf-8")
(odd / "3.json").write_text(json.dumps({"pid": 10 ** 30, "status": "busy"}), encoding="utf-8")
got = claude.read(odd)  # with the real alive(): a huge pid must not break it
assert [s.name for s in got if s.pid != 1] == [], got
got = claude.read(odd, alive=lambda pid: True)
assert sorted(s.pid for s in got) == [1, 10 ** 30], got  # only the one with the odd time is skipped

# Claude's last reply, from Claude Code's own record of the session (11 December: Umar wants her to know it)
import time as reply_time
projects = Path(odd_temp.mkdtemp(prefix="chel-claude-projects-"))
(odd / "5.json").write_text(json.dumps({"pid": 5, "status": "idle", "name": "Barber queue", "cwd": "C:/Work/divanda",
                                        "sessionId": "abc-1", "statusUpdatedAt": 1000}), encoding="utf-8")
five = next(one for one in claude.read(odd, alive=lambda pid: True) if one.pid == 5)
assert (five.cwd, five.session_id, five.folder) == ("C:/Work/divanda", "abc-1", "divanda"), five
record = projects / "C--Work-divanda"
record.mkdir()
entries = [{"type": "user", "message": {"role": "user", "content": "fix the queue"}},
           {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Looking."}]}},
           {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "thinking", "thinking": "hm"},
                                                                               {"type": "tool_use", "name": "Edit"}]}},
           {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}},
           {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Fixed the queue.\n\nBookings  now\nwork."}]}},
           {"type": "last-prompt"}, "not json"]
(record / "abc-1.jsonl").write_text("\n".join(e if isinstance(e, str) else json.dumps(e) for e in entries), encoding="utf-8")
assert claude.last_reply(five, projects) == "Fixed the queue. Bookings now work.", claude.last_reply(five, projects)
long = {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "word " * 1000}]}}
(record / "abc-1.jsonl").write_text(json.dumps(long), encoding="utf-8")
cut = claude.last_reply(five, projects)
assert len(cut) <= claude.REPLY + 1 and cut.endswith("…"), len(cut)
gone = claude.Session(6, "Gone", "x", "idle", 0, True, "C:/nowhere", "zzz")
assert claude.last_reply(gone, projects) == ""

# When you ask about Claude, her note says what each session does, and the last reply of the ones that finished
assert claude.asked("Is Claude done?") and claude.asked("what did the session say") and not claude.asked("how are you")
(record / "abc-1.jsonl").write_text("\n".join(e if isinstance(e, str) else json.dumps(e) for e in entries), encoding="utf-8")
wall = reply_time.time()
done_one = claude.Session(5, "Barber queue", "divanda", "idle", wall - 300, True, "C:/Work/divanda", "abc-1")
busy_one = claude.Session(7, "Plan item", "chel", "busy", wall - 60, True, "C:/x", "q")
real_now = claude.now
claude.now = lambda: [busy_one, done_one]
try:
    said = claude.line(wall, projects)
finally:
    claude.now = real_now
assert "\n" not in said
assert said == ('Claude Code, their AI coder, in each chat: "Plan item" (in chel) is still working on it right now. "Barber queue" (in divanda) finished 5 minutes ago, '
                'Claude\'s last reply: "Fixed the queue. Bookings now work."'), said
claude.now = lambda: []
try:
    assert claude.line(wall, projects) == ""
finally:
    claude.now = real_now

# Her note: the Claude line only when you ask about Claude, and only with the Claude Code switch on
import feelings  # noqa: E402
import settings  # noqa: E402
claude.line = lambda wall, projects=claude.PROJECTS: 'Claude Code: "Plan item" (in chel) is working.'
assert 'Claude Code: "Plan item"' in feelings.note("Is Claude done yet?")
assert "Claude Code" not in feelings.note("How are you?")
settings.values["claude"] = False
assert "Claude Code" not in feelings.note("Is Claude done yet?")
settings.values["claude"] = True

print("claude: all good")
