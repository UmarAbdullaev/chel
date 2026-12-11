"""Checks her settings: "Shy" and "Stays out for" became one setting, "Hides after" (11 December).

Her real settings.json is not touched: settings.FILE is pointed at a temporary folder.
Run: .venv\\Scripts\\python.exe tests\\test_settings.py"""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import settings  # noqa: E402

settings.FILE = Path(tempfile.mkdtemp(prefix="chel-settings-")) / "settings.json"


def loaded(saved):
    """Her settings after loading this settings.json."""
    settings.values.clear()
    settings.values.update(settings.START)
    settings.FILE.write_text(json.dumps(saved), encoding="utf-8")
    settings.load()
    return settings.values


# From before: shy on keeps its seconds, shy off never hides
assert loaded({"shy": True, "stay": 12})["hides"] == 12
assert loaded({"shy": False, "stay": 12})["hides"] == 0
assert loaded({"shy": True})["hides"] == 8  # "Stays out for" was 8 s unless you changed it
assert loaded({})["hides"] == 0  # she isn't shy unless you say so

# The new setting
assert loaded({"hides": 1})["hides"] == 0  # the lowest step of the slider is "Never"
assert loaded({"hides": 50})["hides"] == 30
assert loaded({"hides": "x"})["hides"] == 0
assert loaded({"hides": 9, "shy": False})["hides"] == 9  # the new one wins

# Reset, and the old keys are gone from the file
loaded({"hides": 9})
settings.reset()
saved = json.loads(settings.FILE.read_text(encoding="utf-8"))
assert saved["hides"] == 0 and "shy" not in saved and "stay" not in saved, saved

# What the slider shows next to it
settings.values["hides"] = 0
assert settings.shown("hides") == "Never"
settings.values["hides"] = 12
assert settings.shown("hides") == "12 s"
settings.values["size"] = 105
assert settings.shown("size") == "105%"
print("All passed.")
