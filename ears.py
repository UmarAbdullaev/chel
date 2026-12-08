"""Turns speech into text while a key is held. Runs on the processor, so the video card stays free.

Needs: pip install sherpa-onnx numpy sounddevice"""

import collections
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import sherpa_onnx
import sounddevice

import parts
from presence import held

MIC = "Microphone Array MME"  # the laptop's own mic. If there is none, or with None, it is the one chosen in Windows
RATE = 16000  # sound samples per second, what the model expects
BLOCK = 800  # the mic gives this many samples at a time (0.05 seconds)
BEFORE = 0.5  # seconds kept from before the key was pressed, so the first word is not cut off
AFTER = 0.2  # seconds recorded after the key is let go, so the last word is not cut off
SILENT = 0.001  # if the loudest moment is below this, the mic is off or muted
QUIET = 0.01  # the island shows how loud you are compared to your loudest moment, but never louder than this makes it
SHORTEST = 0.2  # seconds. A shorter press is an accident

# Her name is often heard as another word. It is only fixed after a greeting, so "chill" still works elsewhere.
NAME = re.compile(r"\b(hey|hi|hello|okay|ok)(,? )(?:chill|chell|shell|cell)\b", re.IGNORECASE)


def trim(sound):
    """Cut the quiet parts off both ends."""
    loud = np.flatnonzero(np.abs(sound) > 0.05 * np.abs(sound).max())
    extra = RATE // 10
    return sound[max(0, loud[0] - extra):loud[-1] + extra]


def chosen():
    """The folder of the hearing you picked in her components window."""
    there = parts.ears()
    if not there:  # the model's own error would close Chel
        raise FileNotFoundError("my hearing is missing. Get it in the components window.")
    return there[parts.pick("ears", there)][1]


def load(folder):
    """Load the model."""
    def file(name):
        return str(min(folder.glob(f"{name}*.onnx"), key=lambda one: "int8" not in one.name))  # the small version, if there are two

    model = sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=file("encoder"),
        decoder=file("decoder"),
        joiner=file("joiner"),
        tokens=str(folder / "tokens.txt"),
        model_type="nemo_transducer",
        num_threads=min(8, os.cpu_count() or 4),
    )
    decode(model, np.zeros(RATE, np.float32))  # the first time is slow, so do it now
    return model


def decode(model, sound):
    """Turn sound into text."""
    stream = model.create_stream()
    stream.accept_waveform(RATE, sound)
    model.decode_stream(stream)
    return stream.result.text.strip()


class Ears:
    """Opens the mic at once and loads the model meanwhile, so you can already talk while she wakes up."""

    def __init__(self):
        folder = chosen()
        self.lock = threading.Lock()
        self.recent = collections.deque(maxlen=round(BEFORE * RATE / BLOCK))
        self.recording = None  # the sound so far, while the key is held
        self.level = 0  # how loud you are (0-1), for the island
        self.loudest = QUIET
        sounddevice._terminate()  # it keeps a list of all mics from when it started, and that is wrong after you
        sounddevice._initialize()  # plug a headset in or out. This makes a new one. Nothing plays while she wakes up
        try:
            mic = MIC
            try:
                sounddevice.query_devices(mic, "input")
            except ValueError:
                mic = None
            self.mic = sounddevice.InputStream(
                device=mic, samplerate=RATE, channels=1, dtype="float32", blocksize=BLOCK, callback=self.hear)
            self.mic.start()
        except (sounddevice.PortAudioError, ValueError) as error:
            print(f"(the mic: {error})")
            raise RuntimeError("the microphone doesn't open. Is it switched on in Windows? Then let me nap and wake me again.") from error
        self.loading = ThreadPoolExecutor(1).submit(load, folder)

    def close(self):
        """Switch the mic off and forget the model."""
        self.mic.close()
        self.loading = None

    def hear(self, sound, *_):
        """Get a bit of sound from the mic."""
        loud = float(np.sqrt(np.mean(sound * sound)))
        self.loudest = max(self.loudest * 0.99, loud, QUIET)  # so it also looks good with a quiet mic
        self.level = loud / self.loudest
        with self.lock:
            (self.recent if self.recording is None else self.recording).append(sound[:, 0].copy())

    def forget(self):
        """Forget the last half second, so her own voice does not get into your recording."""
        with self.lock:
            self.recent.clear()

    def record(self):
        """Record until the key is let go. Returns None if it was only a short press."""
        pressed = time.perf_counter()
        with self.lock:
            self.recording = list(self.recent)
            self.recent.clear()
        while held():
            time.sleep(0.01)
        long_enough = time.perf_counter() - pressed >= SHORTEST
        time.sleep(AFTER)
        with self.lock:
            blocks, self.recording = self.recording, None
        if not long_enough:
            return None
        return np.concatenate(blocks) if blocks else np.zeros(1, np.float32)

    def read(self, sound):
        """Turn sound into text. Waits if the model is still loading."""
        return decode(self.loading.result(), sound)

    def silent(self, sound):
        """Did the mic give nothing at all?"""
        return np.abs(sound).max() < SILENT

    def understand(self, sound):
        """Turn a recording into text. Returns "" if there were no words."""
        if self.silent(sound):
            return ""
        sound = sound * (0.7 / np.abs(sound).max())  # quiet recordings can come back empty
        # Silence at the end can make a short sentence come back empty too.
        return NAME.sub(r"\1\2Chel", self.read(sound) or self.read(trim(sound)))
