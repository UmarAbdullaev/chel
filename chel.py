def reply(text):
    return text


def main():
    print("Type something. Ctrl+C to quit.")
    while True:
        try:
            text = input("you:  ").strip()
        except (KeyboardInterrupt, EOFError):
            print()
            break
        if text:
            print("chel:", reply(text))


if __name__ == "__main__":
    main()
