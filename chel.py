import os
import time

import brain
import voice

DEBUG = True  # show how long the text and the voice took


def debug(text_time, voice_time):
    """Print a faint line with the times."""
    if DEBUG:
        print(f"\x1b[2m      text {text_time:.2f}s | voice {voice_time:.2f}s\x1b[0m")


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
            asked = time.perf_counter()
            answer = brain.ask(text, lambda words: print(words, end="", flush=True))
            print()
            written = time.perf_counter()
            problem = voice.say(
                answer["say"],
                started=lambda: debug(written - asked, time.perf_counter() - written),
            )
            if problem:
                print(f"(no voice: {problem})")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
