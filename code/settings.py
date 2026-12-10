"""What you can change in the island's settings. Your choices are saved in settings.json."""

import json
from pathlib import Path

FILE = Path(__file__).parents[1] / "settings.json"

# Each one: its name, how it starts, what the small preview shows while you change it,
# and for a slider (lowest, highest, step, unit).
SETTINGS = {
    "body": ("Body", True, "rest", None),
    "floating": ("Floating", True, "rest", None),
    "bubble": ("Bubble", True, "listening", None),
    "light": ("Edge light", True, "listening", None),
    "shy": ("Shy", False, "hide", None),
    "mood": ("Show mood", True, "", None),
    "usage": ("Show GPU, RAM", False, "", None),
    "hello": ("Says hello", True, "", None),  # when you start her, and sometimes when she wakes up
    "feelings": ("Has moods", True, "", None),  # off: no mood at all, and no hidden question about how you treated her, see feelings.py
    "people": ("Knows voices", False, "", None),  # off: everyone is the owner, and the voice model isn't loaded, see people.py
    "size": ("Size", 105, "rest", (80, 140, 5, "%")),
    "grow": ("Grows to talk", 140, "grown", (0, 150, 10, "%")),
    "eyes": ("Eyes", 95, "rest", (70, 130, 5, "%")),
    "stay": ("Stays out for", 8, "", (2, 30, 1, " s")),  # only used when she is shy
}
START = {key: one[1] for key, one in SETTINGS.items()}
START["work"] = [3_590_000, 24_100, 7_155_000_000]  # how much work waking up was last time, see leash.work()
START["place"] = 0.5  # where she is on the edge: 0 is left, 1 is right. Drag her to change it

START["personality"] = "Chel"  # who she is, see personality.py
START["voices"] = {}  # the voices you picked, as personality: its id in Mimvox
START["light voices"] = {}  # the same for the light voices

# The parts you picked in her components window, see parts.py. "" = she picks the best one that is there.
START["ai"] = ""  # its id in parts.py, or the name of a .gguf file in the models folder
START["runner"] = ""  # what runs the AI: "llama" or "mimvox"
START["runs on"] = ""  # where the AI runs: "card" or "processor"
START["speech"] = ""  # what makes her voice: "mimvox", "light" or "none"
START["ears"] = ""  # the folder of her hearing
START["mimvox"] = ""  # the folder of Mimvox, if she can't find it herself
NOBODY = "?"  # the owner, as long as she doesn't know a name
START["owner"] = NOBODY  # whose laptop it is: the first one who tells her a name. If she doesn't know who types or talks, it is the owner, see people.py

values = dict(START)


def load():
    """Read your choices. What is missing or broken keeps its normal value."""
    try:
        saved = json.loads(FILE.read_text(encoding="utf-8"))
        if "voice" in saved:  # from before she had personalities
            saved.setdefault("voices", {"Chel": saved["voice"]})
        for key, start in START.items():
            value = saved.get(key)
            if type(value) is not type(start):
                continue
            if key == "owner":
                value = value.strip() or start
            elif key == "place":
                value = min(1.0, max(0.0, value))
            elif key == "work":
                if len(value) != 3 or not all(type(one) is int and one > 0 for one in value):
                    continue
            elif key in SETTINGS and (slider := SETTINGS[key][3]):
                value = min(slider[1], max(slider[0], value))
            values[key] = value
    except (OSError, ValueError, AttributeError):
        pass


def save():
    """Remember your choices."""
    try:
        FILE.write_text(json.dumps(values, indent=2), encoding="utf-8")
    except OSError as error:
        print(f"(the settings could not be saved: {error})")


def reset():
    """Go back to the normal settings. She stays where you dragged her, and keeps her parts."""
    values.update({key: START[key] for key in (*SETTINGS, "personality")}, voices={}, **{"light voices": {}})
    save()
