"""Tests how well Chel hears you: read 20 sentences aloud, holding right Ctrl for each.

The recordings and results are saved in models/voice-test (not in git), to try other models on them."""

import re
import sys
import time
import wave
from pathlib import Path

import numpy as np
import sounddevice

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))
import ears

FOLDER = Path(__file__).parents[1] / "models" / "voice-test"
SENTENCES = [
    "Yeah.",
    "No.",
    "Stop.",
    "Why not?",
    "Thank you.",
    "I don't know.",
    "Tell me a joke.",
    "That was not funny.",
    "Sorry, I didn't mean that.",
    "Are you angry with me?",
    "Hey Chel, how are you today?",
    "What should I eat for dinner tonight?",
    "I think I'm going to sleep early today.",
    "My brother is coming to visit this weekend.",
    "Can you explain how black holes work?",
    "I had a really long day and I'm tired.",
    "What is the difference between a crocodile and an alligator?",
    "I want to watch something funny, but not too long.",
    "I was thinking about learning to play the guitar, but I never have time.",
    "If you could travel anywhere in the world, where would you go and why?",
]


def words(text):
    return re.sub(r"[^\w\s]", "", text.lower().replace("’", "'")).split()


def mistakes(right, heard):
    """Count the words that are wrong, missing or extra."""
    row = list(range(len(heard) + 1))
    for i, a in enumerate(right, 1):
        last, row[0] = row[0], i
        for j, b in enumerate(heard, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (a != b))
    return row[-1]


def save(path, sound):
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(ears.RATE)
        file.writeframes((np.clip(sound, -1, 1) * 32767).astype(np.int16).tobytes())


def main():
    print("Loading...")
    listener = ears.Ears()
    FOLDER.mkdir(parents=True, exist_ok=True)
    print("Mic:", sounddevice.query_devices(ears.MIC, "input")["name"])
    print("Hold right Ctrl, read the sentence, let go. Talk normally. Ctrl+C to quit.")
    wrong = total = 0
    times = []
    with listener.mic, open(FOLDER / "results.txt", "w", encoding="utf-8") as results:
        for number, sentence in enumerate(SENTENCES, 1):
            print(f"\n{number}/{len(SENTENCES)}  {sentence}")
            sound = None
            while sound is None:
                while not ears.held():
                    time.sleep(0.01)
                sound = listener.record()
                if sound is not None and np.abs(sound).max() < ears.SILENT:
                    print("   The mic is silent. Check that it is not muted, then try again.")
                    sound = None
            save(FOLDER / f"{number:02}.wav", sound)
            start = time.perf_counter()
            heard = listener.understand(sound)
            times.append(time.perf_counter() - start)
            bad = mistakes(words(sentence), words(heard))
            wrong += bad
            total += len(words(sentence))
            line = f"{heard or '(nothing)'}  [{bad} wrong, {times[-1]:.2f}s, volume {np.abs(sound).max():.3f}]"
            print("   heard:", line)
            print(f"{number:02} {sentence}\n   {line}", file=results, flush=True)
        end = f"{wrong} of {total} words wrong. Middle time {sorted(times)[len(times) // 2]:.2f}s, slowest {max(times):.2f}s."
        print("\n" + end)
        print(end, file=results)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
