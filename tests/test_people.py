"""Tests if Chel can tell people apart on your mic: everybody reads 8 sentences aloud, holding right Ctrl for each.

Close Chel first. She already knows you from test_ears.py, so start with someone else. Relatives are the hardest.
The recordings and voices are saved in models/voice-test/people (not in git). Her real voices.json is not used."""

import wave

import numpy as np

import test_ears  # first, because it knows where the code is
import ears
import memory
import people

FOLDER = test_ears.FOLDER / "people"
SENTENCES = test_ears.SENTENCES[10:18]
ME = "Umar"  # who made the recordings of test_ears.py
MINE = "12.wav", "13.wav"  # the ones she gets to know you from


def read(path):
    with wave.open(str(path)) as file:
        return np.frombuffer(file.readframes(-1), np.int16).astype(np.float32) / 32767


def matches(sound):
    """How alike this is to everybody she knows, the best one first."""
    sound = people.speech(sound)
    if people.seconds(sound) < people.SHORTEST:
        return "too short to tell"
    heard = people.voiceprint(sound)
    found = {name: max(people.alike(heard, one) for one in examples) for name, examples in people.voices.items()}
    return ", ".join(f"{name} {found[name]:.2f}" for name in sorted(found, key=found.get, reverse=True)) or "nobody yet"


def record(listener):
    """Wait for the key, and record one sentence."""
    while True:
        while not ears.held():
            ears.time.sleep(0.01)
        sound = listener.record()
        if sound is not None and not listener.silent(sound):
            return sound
        print("   I heard nothing. Hold the key while you talk, and check the mic.")


def person(name, listener, results):
    """Let someone read all sentences, and see who she thinks it is."""
    folder = FOLDER / name
    folder.mkdir(exist_ok=True)
    start = len(list(folder.glob("*.wav")))
    right = unknown = wrong = 0
    for number, sentence in enumerate(SENTENCES, 1):
        print(f"\n{number}/{len(SENTENCES)}  {sentence}")
        sound = record(listener)
        test_ears.save(folder / f"{start + number:02}.wav", sound)
        alike = matches(sound)
        who = people.hear(sound)
        who = "" if memory.stranger(who) else who
        right += who == name
        unknown += not who
        wrong += who not in ("", name)
        line = f"{who or 'someone new'}  [{alike}]"
        if people.should_ask():
            people.call(name)
            line += f"  -> she asks who it is, and now knows {name}"
        print("  ", line)
        print(f"{name} {start + number:02}: {line}", file=results, flush=True)
    end = f"{name}: {right} right, {unknown} not known, {wrong} taken for someone else."
    print("\n" + end)
    print(end, file=results, flush=True)


def main():
    print("Loading...")
    FOLDER.mkdir(parents=True, exist_ok=True)
    people.VOICES = FOLDER / "voices.json"
    people.start()
    people.load()
    if not people.voices and all((test_ears.FOLDER / one).exists() for one in MINE):
        for one in MINE:
            people.hear(read(test_ears.FOLDER / one))
        people.call(ME)
    listener = ears.Ears()
    print("She knows:", ", ".join(people.voices) or "nobody yet")
    with listener.mic, open(FOLDER / "results.txt", "a", encoding="utf-8") as results:
        while name := input("\nWho is going to talk? Type a name, or only Enter to stop: ").strip():
            name = next((one for one in people.voices if one.casefold() == name.casefold()), name)
            print("Hold right Ctrl, read the sentence, let go. Talk normally.")
            person(name, listener, results)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
