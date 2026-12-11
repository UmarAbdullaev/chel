"""Her step in Claude Code's status line, only while "Plan limits" is on (see limits.py).

Claude Code runs this after each answer and gives it what it knows as JSON. This saves the plan limits from it in
limits.json, then runs the status line that was there before with the same input and prints what that prints, so the
status line looks as before. It never fails: any error and Claude Code still gets the old status line, or nothing."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import limits  # noqa: E402
import settings  # noqa: E402

WAIT = 5  # seconds the old status line may take


def keep(data):
    """Save the limits, if Claude Code gave them."""
    found = (data or {}).get("rate_limits") or {}
    kept = {key: {"used": round(one["used_percentage"]), "resets_at": one["resets_at"]}
            for key, one in found.items() if key in limits.WINDOWS and isinstance(one, dict) and "used_percentage" in one}
    if kept:
        limits.FILE.write_text(json.dumps(kept), encoding="utf-8")


def run(given):
    """Everything, for this input. Returns what Claude Code should show."""
    try:
        keep(json.loads(given))
    except Exception:  # not JSON, or not the shape she knows: the status line still works
        pass
    settings.load()
    old = settings.values.get("old status line") or {}
    command = old.get("command") if isinstance(old, dict) else None
    if not command:
        return ""
    bash = shutil.which("bash")
    try:
        done = subprocess.run([bash, "-c", command] if bash else ["cmd", "/c", command], input=given, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=WAIT)
        return done.stdout
    except (OSError, subprocess.SubprocessError):
        return ""


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(run(sys.stdin.buffer.read().decode("utf-8", errors="replace")))
