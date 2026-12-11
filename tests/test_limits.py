"""Checks plan limits without Claude Code: switching her status line step on and off in a made-up Claude Code settings file,
what her step saves and passes on, and how the limits are shown. Never the real ~/.claude.

Run: .venv/Scripts/python.exe tests/test_limits.py"""

import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import settings  # noqa: E402

FOLDER = Path(tempfile.mkdtemp(prefix="chel-limits-"))
settings.FILE = FOLDER / "settings.json"
import limits  # noqa: E402
import statusline  # noqa: E402

limits.FILE = FOLDER / "limits.json"
COGNEE = {"type": "command", "command": "echo hello", "refreshInterval": 2}


def claude_file(status_line=None, name="claude-settings.json"):
    data = {"modelSettings": {"a": 1}}
    if status_line is not None:
        data["statusLine"] = status_line
    data["after"] = "ö"
    file = FOLDER / name
    file.write_bytes(json.dumps(data, indent=2, ensure_ascii=False).replace("\n", "\r\n").encode("utf-8") + b"\r\n")
    return file


# On and off gives back the same bytes: with a status line before, and without one
for before in (COGNEE, None):
    settings.values["old status line"] = {}
    file = claude_file(before)
    original = file.read_bytes()
    limits.switch_on(file)
    now = json.loads(file.read_text(encoding="utf-8"))
    assert "statusline.py" in now["statusLine"]["command"], now["statusLine"]
    assert list(now) == ["modelSettings", "statusLine", "after"] if before else list(now) == ["modelSettings", "after", "statusLine"]
    assert now["statusLine"].get("refreshInterval") == (2 if before else None)
    assert settings.values["old status line"] == (before or {})
    assert json.loads(settings.FILE.read_text(encoding="utf-8"))["old status line"] == (before or {})
    limits.switch_on(file)  # twice: she never puts herself in front of herself
    assert settings.values["old status line"] == (before or {})
    limits.switch_off(file)
    assert file.read_bytes() == original, (file.read_bytes(), original)
    assert settings.values["old status line"] == {}
# Your own status line that happens to be called statusline.py is not hers: on wraps it, off puts it back
settings.values["old status line"] = {}
yours = {"type": "command", "command": "python ~/.claude/statusline.py"}
file = claude_file(yours)
original = file.read_bytes()
limits.switch_off(file)
assert file.read_bytes() == original  # off before on: untouched
limits.switch_on(file)
assert settings.values["old status line"] == yours
limits.switch_off(file)
assert file.read_bytes() == original
# Off when it wasn't on changes nothing
file = claude_file(COGNEE)
original = file.read_bytes()
limits.switch_off(file)
assert file.read_bytes() == original
# No Claude Code settings file at all: on makes one, off leaves it without a status line
missing = FOLDER / "none" / "settings.json"
limits.switch_on(missing)
assert "statusLine" in json.loads(missing.read_text(encoding="utf-8"))
limits.switch_off(missing)
assert "statusLine" not in json.loads(missing.read_text(encoding="utf-8"))

# Her step: saves the limits and passes the old status line on unchanged
settings.values["old status line"] = COGNEE
settings.save()  # her step reads it from her settings file, like the switch saves it
given = {"session_id": "x", "rate_limits": {"five_hour": {"used_percentage": 62.4, "resets_at": 2_000_000_000},
                                            "seven_day": {"used_percentage": 30, "resets_at": 2_000_500_000}}}
assert statusline.run(json.dumps(given)).strip() == "hello"
saved = json.loads(limits.FILE.read_text(encoding="utf-8"))
assert saved == {"five_hour": {"used": 62, "resets_at": 2_000_000_000}, "seven_day": {"used": 30, "resets_at": 2_000_500_000}}, saved
limits.FILE.unlink()
assert statusline.run(json.dumps({"session_id": "x"})).strip() == "hello"  # no limits: nothing saved, still printed
assert not limits.FILE.exists()
assert statusline.run("not json").strip() == "hello"  # never fails
settings.values["old status line"] = {}
settings.save()
assert statusline.run(json.dumps(given)) == ""  # nothing before her: she prints nothing

# Reading and showing them
limits.FILE.write_text(json.dumps({"five_hour": {"used": 62, "resets_at": 1000}, "seven_day": {"used": 30, "resets_at": 5000}}),
                       encoding="utf-8")
assert limits.read(500) == {"five_hour": {"used": 62, "resets_at": 1000}, "seven_day": {"used": 30, "resets_at": 5000}}
assert limits.read(2000) == {"seven_day": {"used": 30, "resets_at": 5000}}  # the 5 hours are over
assert limits.read(9000) == {}
limits.FILE.write_text("broken", encoding="utf-8")
assert limits.read(0) == {}
reset = time.mktime((2026, 12, 11, 18, 0, 0, 0, 0, -1))
assert limits.text({"five_hour": {"used": 62, "resets_at": reset}, "seven_day": {"used": 30, "resets_at": reset}}) == \
    "5 h: 62% · resets 18:00 · Week: 30%"
assert limits.text({"seven_day": {"used": 30, "resets_at": reset}}) == "Week: 30%"
assert limits.text({}) == ""
assert limits.resets_in(2 * 3600 + 14 * 60) == "resets in 2 h 14 min"
assert limits.resets_in(3 * 86400 + 20) == "resets in 3 d 0 h"
assert limits.resets_in(99) == "resets in 2 min"
assert limits.resets_in(-5) == "resets in 1 min"

print("limits: all good")
