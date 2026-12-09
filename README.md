# Chel

A voice assistant that lives at the top of your screen. Everything runs on your own PC: her AI, her voice and her hearing. Nothing you say leaves it.

## Install

You need Windows 10 or 11 (64-bit), and internet for the first start.

1. Get the code: `git clone https://github.com/UmarAbdullaev/chel.git`, or Code > Download ZIP on GitHub.
2. Start `Chel.cmd`. It gets the Python packages, and asks first if it has to install Python 3.12.
3. The components window opens. Pick a setup and wait for the download. She wakes up by herself.

| Setup | Needs | Download |
|---|---|---|
| Light | Any PC. 8 GB of RAM is a good idea | 1.9 GB |
| Full | An NVIDIA card with 4 GB or more | 3.3 GB |

Next time, `Chel.cmd` just starts her. She can also start with Windows: Settings > Components > Start with Windows. If you move her folder, switch it on again. To update, get the new code and start `Chel.cmd` again.

## Use

Hold right Ctrl and talk, or move the mouse to her and type. Her settings are there too. Her icon next to the clock opens her, and a right-click on it lets her nap or closes her. If she naps, press right Ctrl four times quickly to wake her.

## Change her parts

Settings > Components. Every part is a choice: the AI, what runs it, if it runs on the video card or the processor, her voice and her hearing. A change counts from the next time she wakes up.

Your own parts go in the `models` folder:

- **AI**: any `.gguf` file that llama.cpp can run.
- **Voice**: a Piper voice from [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models), unpacked in `models/light-voices`. The folder has to start with `vits-piper-`.
- **Hearing**: the folder of a NeMo transducer from [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models), with an encoder, a decoder, a joiner and `tokens.txt`.

### Mimvox

[Mimvox](https://github.com/tarpetos/mimvox) gives her cloned voices. It is optional and needs about 30 GB and an NVIDIA card with 8 GB. Get its code, run its `setup.cmd`, and pick its folder under Components. She finds it by herself if it is next to her folder.

## Make her forget everything

Quit her and start `Forget.cmd`. It deletes her memories, the chats, the voices she knows, her mood and the logs, and asks if it should reset her settings too. Her downloaded parts stay.

## Move her to another PC

What she knows is not in git. While she is closed, copy `settings.json`, `memory.json`, `chat.json`, `feelings.json` and `voices.json`. They are private.

## If something goes wrong

Look in the `logs` folder. Every start makes a new file with everything she heard, thought, did and said, and every error. Her AI and Mimvox have their own files next to it. The last 20 starts are kept. They are as private as the chats.

Start `Chel.cmd debug` from a terminal to read along.
