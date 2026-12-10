"""Tests how she learns and fixes your name, and that she keeps one memory and one chat. No AI: the hidden questions get fixed answers.

Her real files are not touched: memory.json, chat.json and settings.json are pointed at a temporary folder.
Run: .venv\\Scripts\\python.exe tests\\test_names.py"""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import brain  # noqa: E402
import memory  # noqa: E402
import names  # noqa: E402
import settings  # noqa: E402

FOLDER = Path(tempfile.mkdtemp(prefix="chel-names-"))
memory.FACTS, memory.CHAT, settings.FILE = FOLDER / "memory.json", FOLDER / "chat.json", FOLDER / "settings.json"


def answers(name):
    """A fake ask(): the AI hears this name in the message."""
    def ask(question, text, shape):
        if question == names.WRONG_NAME:
            return {"what": "name", "name": name}
        return {"who": "themselves", "name": name}
    return ask


def start(name="", facts=()):
    """Fresh files with this name and these facts."""
    for file in FOLDER.iterdir():
        file.unlink()
    settings.values.update(name=name)
    settings.save()
    memory.FACTS.write_text(json.dumps({"facts": list(facts), "old": [], "coming": []}), encoding="utf-8")
    brain.load()


def facts():
    return [one["fact"] for one in memory.me["facts"]]


def first_name_sets_name():
    start(facts=["likes tea"])
    assert names.introduce("I'm Umar", True, answers("Umar")) == "Umar"
    assert names.name() == "Umar"
    assert facts() == ["likes tea"]
    settings.load()
    assert settings.values["name"] == "Umar", "the name is saved"


def correction_renames():
    start("Omar", ["likes tea"])
    chat = brain.history
    assert names.introduce("no, my name is Umar", True, answers("Umar")) == "Umar"
    assert names.name() == "Umar"
    assert facts() == ["likes tea"] and brain.history is chat, "nothing else changes"


def later_claim_ignored():
    start("Umar")
    assert names.introduce("I'm Batman", True, answers("Batman")) == ""
    assert names.name() == "Umar"


def spelled_name():
    start("Umar")
    assert names.join_letters("it's U M A R") == "it's Umar"
    assert names.real_name("Omar") == "Umar", "one wrong letter is a mishearing"
    assert names.real_name("Omar", exact=True) == "Omar"


def named_in_instructions():
    start("Umar", ["likes tea"])
    assert "You are talking to Umar." in memory.known() and "- likes tea" in memory.known()
    start()
    assert memory.NAMELESS in memory.known()


def old_files_ignored():
    """From before the stripping: other people and personalities. She starts fresh instead of crashing."""
    start("Omar")
    memory.FACTS.write_text(json.dumps({"Omar": {"facts": [{"fact": "likes tea"}], "old": [], "coming": []}}), encoding="utf-8")
    memory.CHAT.write_text(json.dumps({"unchecked": [], "people": {"Omar": {"last": 1.0, "chats": {"Chel": [], "Jarvis": []}}}}), encoding="utf-8")
    brain.load()
    assert facts() == [] and brain.history == []


def saved_and_read_back():
    start("Umar", ["likes tea"])
    brain.history += [{"role": "user", "content": "hi"}, {"role": "assistant", "content": json.dumps({"say": "Hi!"})}]
    memory.later("Hi!", "I like green")
    memory.save_chats(brain.history)
    memory.save_facts()
    brain.history = []
    brain.load()
    assert facts() == ["likes tea"]
    assert [one["content"] for one in brain.history] == ["hi", json.dumps({"say": "Hi!"})]
    assert [one["text"] for one in memory.unchecked] == ["I like green"]


TESTS = [first_name_sets_name, correction_renames, later_claim_ignored, spelled_name, named_in_instructions,
         old_files_ignored, saved_and_read_back]

if __name__ == "__main__":
    failed = 0
    for test in TESTS:
        try:
            test()
            print(f"ok    {test.__name__}")
        except Exception as error:
            failed += 1
            print(f"FAIL  {test.__name__}: {type(error).__name__}: {error}")
    print(f"{len(TESTS) - failed}/{len(TESTS)} passed")
    sys.exit(1 if failed else 0)
