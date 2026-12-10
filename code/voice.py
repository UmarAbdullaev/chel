"""Speaks with the voice you picked in her settings. You pick what makes it in her components window: either Mimvox, or the
light voices in lightvoice.py. It runs the part of Mimvox that makes speech, without Mimvox's window.

Needs: pip install numpy sounddevice"""

import json
import os
import queue
import re
import shutil
import subprocess
import threading
import time
import wave
from pathlib import Path

import numpy as np
import sounddevice

import leash
import log
import lightvoice
import parts
import settings

FOLDER = Path(__file__).parents[1] / "models" / "voice"  # her own folder, so Mimvox's window can be open at the same time
# She copies the voice she uses from Mimvox, again each time she wakes up. This is what she doesn't copy. "rvc" is what Mimvox learned from training a voice. With it, the first sentence takes over a
# minute, the others 0.3 seconds longer, and it needs 1 GB more of the video card. The voice works without it too
SKIP = "dataset", "rvc"
STEPS = 16  # how carefully the first sentence is made: 16 is the best, 8 is faster, 4 sounds horrible
EXPRESSIVENESS = 1.2  # how much her delivery varies: 0.1 is flat and steady, 1.5 is wild, 0.8 is Mimvox's normal
SPEEDS = {"slow": 0.8, "normal": 1.0, "fast": 1.2}  # how fast she speaks at each pace she picks, 0.8 to 1.3
PAUSE = 0.2  # seconds of silence between two pieces of speech, the same as Mimvox uses
SPEAKER = "Microsoft Sound Mapper - Output"  # the one chosen in Windows
RATE = 44100  # sound samples per second, what Mimvox makes. The light voices say it themselves
LOUD = 0.15  # when she is this loud, the island shows it at full size
NORMAL_VOICES = {"mimvox": "chel-regular", "light": "eve"}  # hers until you pick another one, see parts.py
HELLO = "Hi, this is how I sound now."  # what she says when you pick a voice
BLOCKS = 50  # the sound is played in bits of 0.02 seconds, so she can stop at any moment

# A finished sentence. A very short one ("Sure!") is joined with the next, and "Dr." does not end one.
SENTENCE = re.compile(r"""\s*\S.{14,}?(?<!\bMr)(?<!\bMs)(?<!\bDr)(?<!\bSt)(?<!\bMrs)[.!?…]+["'”’»)]*(?=\s)""", re.DOTALL)


class SpeechError(RuntimeError):
    """Mimvox could not make the speech. The text says why."""


def kind():
    """What makes her voice: "mimvox", "light" or "none". While she is awake, it is the one that runs."""
    return engine.kind if engine else parts.pick("speech", parts.speeches())


def voices(of=""):
    """All voices of what makes her voice now, as {id: name}."""
    of = of or kind()
    return lightvoice.voices() if of == "light" else mimvox_voices() if of == "mimvox" else {}


def mimvox_voices():
    """All voices in Mimvox, as {id: name}."""
    found = {}
    there = parts.mimvox()
    for file in (there["data"] / "voices").glob("*/voice.json") if there else ():
        try:
            name = json.loads(file.read_text(encoding="utf-8"))["name"].replace("_", " ").strip()
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue  # this one is broken or not finished
        if (file.parent / "reference.wav").exists():
            found[file.parent.name] = name[:1].upper() + name[1:] or file.parent.name
    return dict(sorted(found.items(), key=lambda one: one[1].casefold()))


def picked(light=False):
    """The id of the voice you picked, or None. Saved under her name, like it was when there were more personalities."""
    one = settings.values["light voices" if light else "voices"].get("Chel")
    return one if type(one) is str else None


def chosen(there, of=""):
    """The id of the voice you picked. If it is gone, it is her normal one, or else any other."""
    light = (of or kind()) == "light"
    for one in (picked(light), NORMAL_VOICES["light" if light else "mimvox"], *there):
        if one in there:
            return one
    return ""


class Engine:
    """The part of Mimvox that makes speech. They send each other lines of JSON."""
    kind = "mimvox"
    rate = RATE

    def __init__(self):
        there = parts.mimvox()
        if not there:
            raise SpeechError("Mimvox is not there. Pick its folder or another voice in the components window.")
        self.voices = there["data"] / "voices"
        shutil.rmtree(FOLDER / "voices", ignore_errors=True)
        self.voice()
        self.lock = threading.Lock()
        self.asked = 0  # how many questions were sent
        self.answers = {}  # where the answer to each question goes
        self.events = queue.Queue()  # what Mimvox says by itself, like "this sound is ready"
        with open(log.path("voice"), "ab") as output:
            self.process = leash.start(
                [there["python"], "-m", "mimvox_engine", "serve",
                 "--runtime", there["data"] / "runtime.toml", "--data-dir", FOLDER],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=output,
                env={**os.environ,
                     "PYTHONPATH": str(there["code"] / "engine" / "src"),
                     "PYTHONPYCACHEPREFIX": str(there["data"] / "cache" / "pycache"),
                     "PYTHONUTF8": "1",
                     "PYTHONUNBUFFERED": "1",
                     "MIMVOX_OMNIVOICE_FIRST_STEPS": str(STEPS),
                     "MIMVOX_IDLE_EXIT_S": "0"},  # otherwise it forgets the voice after 10 quiet minutes
                flags=subprocess.CREATE_NO_WINDOW,
            )
        threading.Thread(target=self.read, daemon=True).start()

    def voice(self):
        """Get the voice you picked from Mimvox, if it isn't here yet. Returns its id."""
        if not (voice := chosen(voices("mimvox"), "mimvox")):
            raise SpeechError(f"there are no voices in {self.voices}.")
        mine = FOLDER / "voices" / voice
        if not mine.exists():
            try:
                shutil.copytree(self.voices / voice, mine, ignore=shutil.ignore_patterns(*SKIP))
            except OSError:
                shutil.rmtree(mine, ignore_errors=True)  # half a voice would not work next time either
                raise
        return voice

    def read(self):
        """Pass on everything Mimvox says, until it closes."""
        for line in self.process.stdout:
            if line.startswith(b"{"):
                message = json.loads(line)
                (self.events if "event" in message else self.answers.pop(message["id"])).put(message)
        for waiting in [self.events, *self.answers.values()]:
            waiting.put(None)

    def call(self, method, **params):
        """Ask Mimvox to do something and return its answer."""
        answer = queue.Queue()
        with self.lock:
            self.asked += 1
            self.answers[str(self.asked)] = answer
            question = {"id": str(self.asked), "method": method, "params": params}
            self.process.stdin.write(json.dumps(question).encode() + b"\n")
            self.process.stdin.flush()
        message = answer.get(timeout=30)
        if not message:
            raise SpeechError("Mimvox stopped in the middle.")
        if "error" in message:
            raise SpeechError(message["error"]["message"])
        return message["result"]

    def next_event(self):
        """Wait for the next thing Mimvox says."""
        event = self.events.get(timeout=120)
        if not event:
            self.events.put(None)  # for whoever asks next
            raise SpeechError(f"Mimvox stopped. {log.path('voice')} says why.")
        return event


engine = None  # Mimvox or the light voice, when it was started


def explain(error):
    """Say what went wrong in plain words."""
    if isinstance(error, SpeechError):
        return str(error)
    if isinstance(error, queue.Empty):
        return "Mimvox did not answer."
    if kind() == "light":
        return str(error)
    return f"Mimvox does not work: {error}"


def start():
    """Start the voice and wait until it is ready. Returns what went wrong, or None."""
    global engine
    try:
        use = parts.pick("speech", parts.speeches())
        if use == "none":
            return None
        if use == "light":
            engine = lightvoice.Light(lambda there: chosen(there, "light"))
            return None
        engine = new = Engine()
        while True:
            event = new.next_event()
            if event["event"] == "models" and event["data"]["tts"] != "loading":
                ready = event["data"]["tts"] == "ready"
                return None if ready else f"the voice did not load. {log.path('voice')} says why."
    except (OSError, RuntimeError, queue.Empty) as error:
        return explain(error)


def stop():
    """Forget the voice, so it needs no memory while she sleeps."""
    global engine
    engine = None


class Speech:
    """Speaks one answer while the AI is still writing it.

    Two things happen at once: one thread turns finished sentences into sound, the other plays the sound.
    after: a thread to wait for before she plays anything, like something she is still saying."""

    def __init__(self, after=None):
        self.after = after
        self.engine = engine
        self.voice = ""  # picked at the first sentence, so it doesn't change in the middle of an answer
        self.speed = SPEEDS["normal"]  # changed when she has picked her pace
        self.emotion = "neutral"  # changed when she has picked how she says it. Light voices with a speaker per emotion use it
        self.used = 0  # how many letters were sent to be spoken
        self.turn = 0  # goes up when she has to drop what she was going to say
        self.problem = None  # what went wrong
        self.started = None  # when she started speaking
        self.said = ""  # the words you have heard
        self.saying = "", 0.0  # the sentence she is saying, and how much of it is done (0-1)
        self.level = 0  # how loud she is (0-1), for the island
        self.stopped = False  # were you faster?
        self.job = None  # what Mimvox is making now
        self.texts = queue.Queue()
        self.sounds = queue.Queue()
        self.maker = threading.Thread(target=self.make, daemon=True)
        self.player = threading.Thread(target=self.play, daemon=True)
        self.maker.start()
        self.player.start()

    def hear(self, text):
        """Get the answer written so far and send the new finished sentences to be spoken."""
        while sentence := SENTENCE.match(text, self.used):
            self.texts.put((self.turn, sentence[0]))
            self.used = sentence.end()

    def drop(self):
        """Drop everything she has not started to say yet."""
        self.turn += 1

    def finish(self, rest, started, check):
        """Speak what is left and wait until she is done. Returns what went wrong, or None.

        started() gets the time she started speaking. check() is called all the time and can end this with an error."""
        self.texts.put((self.turn, rest))
        self.texts.put(None)
        while self.player.is_alive():
            self.player.join(0.02)  # short waits, so Ctrl+C works
            check()
            if self.started and started:
                started(self.started)
                started = None
        return self.problem

    def stop(self):
        """Stop talking at once. Returns the words you have heard."""
        self.stopped = True
        self.cancel()
        self.texts.put(None)
        self.sounds.put(None)
        self.player.join(2)
        self.maker.join(2)
        return self.said.strip()

    def cancel(self):
        """Tell Mimvox to stop making the speech."""
        if self.job:
            try:
                self.engine.call("tts.cancel", job=self.job)
            except (OSError, ValueError, RuntimeError, queue.Empty):
                pass  # it was done already

    def make(self):
        """Turn the sentences into sound."""
        try:
            more = True
            while more and not self.stopped:
                parts = [self.texts.get()]
                while not self.texts.empty():  # everything written meanwhile is made together
                    parts.append(self.texts.get())
                more = parts[-1] is not None
                turn = self.turn
                text = "".join(part[1] for part in parts if part and part[0] == turn).strip()
                if any(letter.isalnum() for letter in text) and not self.stopped:
                    self.generate(text, turn)
        except (OSError, ValueError, RuntimeError, queue.Empty) as error:
            if not self.stopped:
                self.problem = explain(error)
        finally:
            self.sounds.put(None)

    def generate(self, text, turn):
        """Make one piece of speech. Mimvox sends it sentence by sentence."""
        if not self.engine:
            raise SpeechError("the voice is off.")
        self.voice = self.voice or self.engine.voice()
        if self.engine.kind == "light":
            self.generate_light(text, turn)
            return
        made = self.engine.call("tts.generate", voice_id=self.voice, text=text, quality="fast",
                                expressiveness=EXPRESSIVENESS, speed=self.speed)
        self.job = made["job"]
        if self.stopped:  # you pressed the key while it was starting
            self.cancel()
        lengths = made["segment_chars"]
        while True:
            event = self.engine.next_event()
            if event.get("job") != self.job:
                continue
            data = event["data"]
            if event["event"] == "tts.chunk":
                done, now = sum(lengths[:data["index"]]), sum(lengths[:data["index"] + 1])
                words = text[len(text) * done // sum(lengths):len(text) * now // sum(lengths)]
                self.sounds.put((turn, data["path"], data["index"] == 0, words))
            elif event["event"] == "tts.error":
                raise SpeechError(data["message"])
            elif event["event"] == "tts.done":
                self.job = None
                self.engine.call("outputs.delete", path=data["path"])  # don't fill up the folder
                return

    def generate_light(self, text, turn):
        """The same with a light voice: one sentence at a time, so she can start with the first one."""
        at = 0
        while at < len(text) and not self.stopped and turn == self.turn:
            sentence = SENTENCE.match(text, at)
            end = sentence.end() if sentence else len(text)
            words = text[at:end]
            sound = self.engine.make(words, self.voice, self.speed, lambda: self.stopped, self.emotion)
            if end < len(text):
                sound = np.append(sound, np.zeros(round(PAUSE * self.engine.rate), np.float32))
            if len(sound) and not self.stopped:
                self.sounds.put((turn, sound, at == 0, words))
            at = end

    def play(self):
        """Play each sound as soon as it is ready."""
        rate = self.engine.rate if self.engine else RATE
        while self.after and self.after.is_alive() and not self.stopped:
            self.after.join(0.02)
        try:
            with sounddevice.OutputStream(device=SPEAKER, samplerate=rate, channels=1, dtype="float32",
                                          latency="low") as speaker:
                ended = 0
                while (sound := self.sounds.get()) and not self.stopped:
                    turn, what, new_piece, words = sound
                    if turn != self.turn:
                        continue
                    if new_piece:  # Mimvox adds the silence itself inside a piece, but not between two
                        missing = max(0, ended + PAUSE - time.perf_counter())
                        speaker.write(np.zeros(round(missing * rate), np.float32))
                    self.started = self.started or time.perf_counter()
                    self.said += (" " if new_piece else "") + self.play_one(speaker, what, words, rate // BLOCKS)
                    ended = time.perf_counter()
        except (sounddevice.PortAudioError, OSError, wave.Error) as error:
            self.problem = f"the sound could not be played: {error}"
        finally:
            self.level = 0

    def play_one(self, speaker, sound, words, size):
        """Play one sound, or a file with it. Returns the words you have heard, which is not all of them if she has to stop."""
        if not isinstance(sound, np.ndarray):
            with wave.open(sound) as file:
                sound = np.frombuffer(file.readframes(file.getnframes()), np.int16).astype(np.float32) / 32768
        for start in range(0, len(sound), size):
            block = sound[start:start + size]
            if self.stopped:
                speaker.write(block * np.linspace(1, 0, len(block), dtype=np.float32))  # no click at the end
                heard = words[:round(len(words) * start / len(sound))]
                return heard if words[len(heard):][:1].isspace() else heard.rpartition(" ")[0]
            self.saying = words, start / len(sound)
            self.level = min(1, float(np.sqrt(np.mean(block * block))) / LOUD)
            speaker.write(block)
        self.level = 0
        return words
