"""Checks that printing a letter the console can't show doesn't break her answer.

When her output goes to a file (the tests), Windows uses cp1252, and a non-breaking hyphen from Wikipedia stopped her answer
with UnicodeEncodeError, and she fell asleep (11 December). The log file still gets the real letter.
Run: .venv\\Scripts\\python.exe tests\\test_log.py"""

import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import log  # noqa: E402

raw = io.BytesIO()
console = io.TextIOWrapper(raw, encoding="cp1252", errors="strict", newline="\n", write_through=True)
log.file = io.StringIO()
both = log.Both(console)

both.write("PSG won 5‑0, says Wikipedia\n")

assert raw.getvalue() == b"PSG won 5?0, says Wikipedia\n", raw.getvalue()
assert "PSG won 5‑0, says Wikipedia" in log.file.getvalue(), log.file.getvalue()
print("All passed.")
