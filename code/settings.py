"""What you can change in the island's settings. Your choices are saved in settings.json."""

import json
from pathlib import Path
import home

FILE = home.file("settings.json")

# Each one: its name, how it starts, what the small preview shows while you change it,
# and for a slider (lowest, highest, step, unit).
SETTINGS = {
    # Her AI: off, the island and its tools still work, she doesn't talk (shipping, 12 December). Asked at the first start
    "talk": ("Talk to Chel", True, "", None),
    "face": ("Her eyes", True, "rest", None),  # off: a plain island, no eyes
    "body": ("Body", True, "rest", None),
    "floating": ("Floating", True, "rest", None),
    "bubble": ("Bubble", True, "listening", None),
    "light": ("Edge light", True, "listening", None),
    "hello": ("Says hello", True, "", None),  # when you start her, and sometimes when she wakes up
    "feelings": ("Has moods", True, "", None),  # off: no mood at all, and no hidden question about how you treated her, see feelings.py
    "size": ("Size", 105, "rest", (80, 140, 5, "%")),
    "grow": ("Grows to talk", 140, "grown", (0, 150, 10, "%")),
    "eyes": ("Eyes", 95, "rest", (70, 130, 5, "%")),
    # Shy: she hides behind the edge this many seconds after the mouse leaves her. The lowest step means never, saved as 0
    "hides": ("Hides after", 0, "hide", (1, 30, 1, " s")),
    "music": ("Show what's playing", True, "", None),  # the Music tab, the bars next to her eyes, and the song in her note
    # Next to her eyes, see alerts.py
    "alert battery": ("Low battery", True, "", None),
    "alert charger": ("Charger", True, "", None),
    "alert headphones": ("Headphones", True, "", None),
    "alert volume": ("Volume", True, "", None),
    # Claude Code, see claude.py
    "claude": ("Show Claude Code", True, "", None),
    "claude aloud": ("Say it out loud", True, "", None),
    "claude limits": ("Plan limits", False, "", None),
    # The calendar, see google_calendar.py
    "calendar": ("Show the calendar", True, "", None),
    "calendar beside": ("Next to her eyes", True, "", None),
    # The system monitor, see system.py
    "system": ("Show the system monitor", True, "", None),
    "system warnings": ("Warnings next to her eyes", True, "", None),
    "shelf": ("Shelf for dropped files", True, "", None),  # see shelf.py
    "clipboard": ("Clipboard history", True, "", None),  # see clips.py
    "clipboard keep": ("Keep it after a restart", True, "", None),  # encrypted with your Windows login
}
PAGE = {"music": "music", "alert battery": "alerts", "alert charger": "alerts", "alert headphones": "alerts",
        "alert volume": "alerts", "claude": "claude", "claude aloud": "claude", "claude limits": "claude",
        "calendar": "calendar", "calendar beside": "calendar", "system": "system", "system warnings": "system"}  # the page of the settings window a setting is on, if not the Chel page
# The group on the Chel page, and its icon in Segoe Fluent Icons (the redesign, 11 December)
GROUP = {"talk": ("Behaviour", "\ue8bd"), "face": ("Look", "\ue7b3"), "body": ("Look", "\ue7f8"), "floating": ("Look", "\ue8a7"), "light": ("Look", "\ue706"), "size": ("Look", "\ue740"),
         "eyes": ("Look", "\ue890"), "bubble": ("Behaviour", "\ue8bd"), "hello": ("Behaviour", "\ue8e1"),
         "feelings": ("Behaviour", "\ue76e"), "grow": ("Behaviour", "\ue71e"), "hides": ("Behaviour", "\ued1a"), "shelf": ("Behaviour", "\ue7b8"),
         "clipboard": ("Behaviour", "\ue77f"), "clipboard keep": ("Behaviour", "\ue72e")}
START = {key: one[1] for key, one in SETTINGS.items()}
START["asked"] = False  # did she ask "Do you want to talk to me?" yet. Settings from before count as asked
START["work"] = [3_590_000, 24_100, 7_155_000_000]  # how much work waking up was last time, see leash.work()
START["place"] = 0.5  # where she is on the edge: 0 is left, 1 is right. Drag her to change it

START["voices"] = {}  # the voice you picked, as "Chel": its id in Mimvox
START["light voices"] = {}  # the same for the light voices

# The parts you picked in her components window, see parts.py. "" = she picks the best one that is there.
START["ai"] = ""  # its id in parts.py, the name of a .gguf file in the models folder, or the path of one you chose
START["own ais"] = []  # .gguf files you chose anywhere on the PC (Components, "Choose a model file…"), as paths
START["runner"] = ""  # what runs the AI: "llama" or "mimvox"
START["runs on"] = ""  # where the AI runs: "card" or "processor"
START["speech"] = ""  # what makes her voice: "mimvox", "light" or "none"
START["ears"] = ""  # the folder of her hearing
START["mimvox"] = ""  # the folder of Mimvox, if she can't find it herself
START["name"] = ""  # your name, as soon as you tell her, see names.py
START["old status line"] = {}  # Claude Code's status line before "Plan limits" was switched on, see limits.py

OLD_STAY = 8  # "Stays out for" before 11 December, when it was its own setting next to "Shy"
NEVER = 2  # "Hides after" below this means she doesn't hide

values = dict(START)


def load():
    """Read your choices. What is missing or broken keeps its normal value."""
    try:
        saved = json.loads(FILE.read_text(encoding="utf-8"))
        if "voice" in saved:  # from before she had personalities
            saved.setdefault("voices", {"Chel": saved["voice"]})
        if "hides" not in saved and "shy" in saved:  # from before "Shy" and "Stays out for" were one setting
            saved["hides"] = saved.get("stay", OLD_STAY) if saved["shy"] is True else 0
        saved.setdefault("asked", True)  # settings from before the question: you already have her
        for key, start in START.items():
            value = saved.get(key)
            if type(value) is not type(start):
                continue
            if key == "name":
                value = value.strip()
            elif key == "own ais":
                value = [one for one in value if type(one) is str]
            elif key == "place":
                value = min(1.0, max(0.0, value))
            elif key == "work":
                if len(value) != 3 or not all(type(one) is int and one > 0 for one in value):
                    continue
            elif key in SETTINGS and (slider := SETTINGS[key][3]):
                value = min(slider[1], max(slider[0], value))
                if key == "hides" and value < NEVER:
                    value = 0
            values[key] = value
    except (OSError, ValueError, AttributeError):
        pass


def shown(key):
    """The text next to a slider."""
    if key == "hides" and not values[key]:
        return "Never"
    return f"{values[key]}{SETTINGS[key][3][3]}"


def save():
    """Remember your choices."""
    try:
        FILE.write_text(json.dumps(values, indent=2), encoding="utf-8")
    except OSError as error:
        print(f"(the settings could not be saved: {error})")


def reset():
    """Go back to the normal settings. She stays where you dragged her, and keeps her parts."""
    values.update({key: START[key] for key in SETTINGS}, voices={}, **{"light voices": {}})
    save()
