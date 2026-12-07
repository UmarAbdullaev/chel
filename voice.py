"""Speaks with the Chel voice in Mimvox. Mimvox must be open, with its API turned on in Settings."""

import json
import queue
import re
import threading
import time
import urllib.error
import urllib.request
import winsound

URL = "http://127.0.0.1:8765"
VOICE = "chel-regular"  # the voice's id in Mimvox
EXPRESSIVENESS = 1.2  # how much her delivery varies: 0.1 is flat and steady, 1.5 is wild, 0.8 is Mimvox's normal
SPEEDS = {"slow": 0.8, "normal": 1.0, "fast": 1.2}  # how fast she speaks at each pace she picks, 0.8 to 1.3
PAUSE = 0.2  # seconds of silence between two pieces of speech, the same as Mimvox uses

# A finished sentence. A very short one ("Sure!") is joined with the next, and "Dr." does not end one.
SENTENCE = re.compile(r"""\s*\S.{14,}?(?<!\bMr)(?<!\bMs)(?<!\bDr)(?<!\bSt)(?<!\bMrs)[.!?…]+["'”’»)]*(?=\s)""", re.DOTALL)


class SpeechError(RuntimeError):
    """Mimvox could not make the speech. The text says why."""


def call(method, **params):
    """Ask Mimvox to do something and return its answer."""
    body = json.dumps({"method": method, "params": params}).encode()
    request = urllib.request.Request(URL + "/rpc", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    return answer.get("result", answer)


def listen(stream):
    """Give each event Mimvox sends."""
    for line in stream:
        if line.startswith(b"data:"):
            yield json.loads(line[5:])


def explain(error):
    """Say what went wrong in plain words."""
    if isinstance(error, urllib.error.HTTPError):
        return f"Mimvox said no: {error.read().decode(errors='replace')}"
    if isinstance(error, SpeechError):
        return str(error)
    if isinstance(error, OSError):
        return "can't reach Mimvox. Open it and turn on the API in Settings."
    return "the sound could not be played."


def warm_up():
    """Get the voice ready, so the first answer is not slow. Returns what went wrong, or None."""
    try:
        with urllib.request.urlopen(URL + "/events", timeout=60) as stream:
            if not call("voices.warm", id=VOICE)["warming"]:
                return None  # it is ready already
            for event in listen(stream):
                if event["event"] == "voice.warm" and event["data"]["id"] == VOICE:
                    return None if event["data"]["ok"] else event["data"]["message"]
        return "Mimvox stopped in the middle."
    except OSError as error:
        return explain(error)


class Speech:
    """Speaks one answer while the AI is still writing it.

    Two things happen at once: one thread turns finished sentences into sound, the other plays the sound."""

    def __init__(self):
        self.speed = SPEEDS["normal"]  # changed when she has picked her pace
        self.used = 0  # how many letters were sent to be spoken
        self.turn = 0  # goes up when she has to drop what she was going to say
        self.problem = None  # what went wrong
        self.started = None  # when she started speaking
        self.texts = queue.Queue()
        self.sounds = queue.Queue()
        self.player = threading.Thread(target=self.play, daemon=True)
        self.player.start()
        threading.Thread(target=self.make, daemon=True).start()

    def hear(self, text):
        """Get the answer written so far and send the new finished sentences to be spoken."""
        while sentence := SENTENCE.match(text, self.used):
            self.texts.put((self.turn, sentence[0]))
            self.used = sentence.end()

    def drop(self):
        """Drop everything she has not started to say yet."""
        self.turn += 1

    def finish(self, rest, started):
        """Speak what is left and wait until she is done. Returns what went wrong, or None.

        started() gets the time she started speaking."""
        self.texts.put((self.turn, rest))
        self.texts.put(None)
        while self.player.is_alive():
            self.player.join(0.05)  # short waits, so Ctrl+C works
            if self.started and started:
                started(self.started)
                started = None
        return self.problem

    def make(self):
        """Turn the sentences into sound."""
        try:
            with urllib.request.urlopen(URL + "/events", timeout=60) as stream:
                more = True
                while more:
                    parts = [self.texts.get()]
                    while not self.texts.empty():  # everything written meanwhile is made together
                        parts.append(self.texts.get())
                    more = parts[-1] is not None
                    turn = self.turn
                    text = "".join(part[1] for part in parts if part and part[0] == turn).strip()
                    if any(letter.isalnum() for letter in text):
                        self.generate(stream, text, turn)
        except (OSError, RuntimeError) as error:
            self.problem = explain(error)
        finally:
            self.sounds.put(None)

    def generate(self, stream, text, turn):
        """Make one piece of speech. Mimvox sends it sentence by sentence."""
        job = call("tts.generate", voice_id=VOICE, text=text, quality="fast",
                   expressiveness=EXPRESSIVENESS, speed=self.speed)["job"]
        for event in listen(stream):
            if event.get("job") != job:
                continue
            data = event["data"]
            if event["event"] == "tts.chunk":
                self.sounds.put((turn, data["path"], data["index"] == 0))
            elif event["event"] == "tts.error":
                raise SpeechError(data["message"])
            elif event["event"] == "tts.done":
                call("outputs.delete", path=data["path"])  # don't fill up Mimvox's results
                return
        raise SpeechError("Mimvox stopped in the middle.")

    def play(self):
        """Play each sound as soon as it is ready."""
        try:
            ended = 0
            while sound := self.sounds.get():
                turn, path, new_piece = sound
                if turn != self.turn:
                    continue
                if new_piece:  # Mimvox adds the silence itself inside a piece, but not between two
                    time.sleep(max(0, ended + PAUSE - time.perf_counter()))
                self.started = self.started or time.perf_counter()
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_NODEFAULT)
                ended = time.perf_counter()
        except RuntimeError as error:
            self.problem = explain(error)
