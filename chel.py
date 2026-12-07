import os
import time

import brain
import voice

DEBUG = True  # show how long the text and the voice took
SORRY = "Sorry, I rambled too long. Ask me again?"


def debug(text_time, voice_time):
    """Print a faint line with the times."""
    if DEBUG:
        print(f"\x1b[2m      text {text_time:.2f}s | spoke after {voice_time:.2f}s\x1b[0m")


def answer(text):
    """Show and speak the answer while the AI writes it."""
    asked = time.perf_counter()
    speech = voice.Speech()
    shown = 0

    def show(emotion, pace, say):
        nonlocal shown
        if not shown:
            print(f"({emotion}, {pace}) ", end="")
            speech.speed = voice.SPEEDS[pace]
        print(say[shown:], end="", flush=True)
        shown = len(say)
        speech.hear(say)

    result = brain.ask(text, show)
    if result:
        rest = result["say"][speech.used:]
    else:
        rest = SORRY
        speech.drop()
        print(f"... {SORRY}", end="")
    print()
    written = time.perf_counter()
    problem = speech.finish(
        rest,
        started=lambda spoke: debug(written - asked, spoke - asked),
    )
    if problem:
        print(f"(no voice: {problem})")


def main():
    os.system("")  # lets older Windows consoles show faint text
    print("Waking up...")
    brain.start()
    problem = voice.warm_up()
    if problem:
        print(f"(no voice: {problem})")
    print("Type something. Ctrl+C to quit.")
    while True:
        text = input("you:  ").strip()
        if text:
            print("chel: ", end="", flush=True)
            answer(text)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
