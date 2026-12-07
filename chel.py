import brain
import voice


def main():
    print("Waking up...")
    brain.start()
    print("Type something. Ctrl+C to quit.")
    while True:
        text = input("you:  ").strip()
        if text:
            answer = brain.ask(text)
            print(f"chel: ({answer['emotion']}) {answer['say']}")
            problem = voice.say(answer["say"])
            if problem:
                print(f"(no voice: {problem})")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
