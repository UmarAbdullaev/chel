import msvcrt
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


def open_ears():
    """Get ready to listen. Returns None if that is not possible; typing still works then."""
    try:
        import ears
        listener = ears.Ears()
        listener.mic.start()
        return listener
    except Exception as error:
        print(f"(can't listen: {error})")
        return None


def get_text(listener):
    """Wait until you type something or hold the key and talk. Returns the words."""
    print("you:  ", end="", flush=True)
    if not listener:
        return input().strip()
    import ears
    listener.forget()
    while not msvcrt.kbhit():
        if ears.held():
            print("(listening)", end="", flush=True)
            ears.beep("listening")
            sound = listener.record()
            text = "" if sound is None else listener.understand(sound)
            print("\r\x1b[Kyou:  ", end="", flush=True)  # remove "(listening)"
            if text:
                ears.beep("understood")
                print(text)
                return text
            if sound is not None:
                print("(I heard nothing)")
                return ""
        time.sleep(0.01)
    return input().strip()  # it also gets the letter that was just typed


def main():
    os.system("")  # lets older Windows consoles show faint text
    print("Waking up...")
    brain.start()
    problem = voice.warm_up()
    if problem:
        print(f"(no voice: {problem})")
    listener = open_ears()
    if listener:
        print("Hold right Ctrl and talk, or type something. Ctrl+C to quit.")
    else:
        print("Type something. Ctrl+C to quit.")
    while True:
        text = get_text(listener)
        if text:
            print("chel: ", end="", flush=True)
            answer(text)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
