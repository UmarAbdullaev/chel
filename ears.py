"""Turns speech into text while a key is held. Runs on the processor, so the video card stays free.

Needs: pip install sherpa-onnx numpy sounddevice"""

import collections
import ctypes
import re
import threading
import time
import winsound
from pathlib import Path

import numpy as np
import sherpa_onnx
import sounddevice

MODEL = Path(__file__).parent / "models" / "sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8"
SOUNDS = Path(__file__).parent / "sounds"  # replace the files to change the sounds
KEY = 0xA3  # right Ctrl. Other keys: search for "virtual-key codes"
MIC = "Microphone Array MME"  # the laptop's own mic. None = the one chosen in Windows
RATE = 16000  # sound samples per second, what the model expects
BLOCK = 800  # the mic gives this many samples at a time (0.05 seconds)
BEFORE = 0.5  # seconds kept from before the key was pressed, so the first word is not cut off
AFTER = 0.2  # seconds recorded after the key is let go, so the last word is not cut off
SILENT = 0.001  # if the loudest moment is below this, the mic is off or muted
SHORTEST = 0.2  # seconds. A shorter press is an accident

# Her name is often heard as another word. It is only fixed after a greeting, so "chill" still works elsewhere.
NAME = re.compile(r"\b(hey|hi|hello|okay|ok)(,? )(?:chill|chell|shell|cell)\b", re.IGNORECASE)


def held():
    """Is the key being held?"""
    return bool(ctypes.windll.user32.GetAsyncKeyState(KEY) & 0x8000)


def beep(name):
    """Play a short sound without waiting for it."""
    try:
        winsound.PlaySound(str(SOUNDS / f"{name}.wav"), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except RuntimeError:
        pass  # she works without the sounds too


def trim(sound):
    """Cut the quiet parts off both ends."""
    loud = np.flatnonzero(np.abs(sound) > 0.05 * np.abs(sound).max())
    extra = RATE // 10
    return sound[max(0, loud[0] - extra):loud[-1] + extra]


class Ears:
    def __init__(self):
        if not MODEL.exists():  # the model's own error would close Chel
            raise FileNotFoundError(f"the model is missing: {MODEL}")
        self.model = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=str(MODEL / "encoder.int8.onnx"),
            decoder=str(MODEL / "decoder.int8.onnx"),
            joiner=str(MODEL / "joiner.int8.onnx"),
            tokens=str(MODEL / "tokens.txt"),
            model_type="nemo_transducer",
            num_threads=8,
        )
        self.read(np.zeros(RATE, np.float32))  # the first time is slow, so do it now
        self.lock = threading.Lock()
        self.recent = collections.deque(maxlen=round(BEFORE * RATE / BLOCK))
        self.recording = None  # the sound so far, while the key is held
        self.mic = sounddevice.InputStream(
            device=MIC, samplerate=RATE, channels=1, dtype="float32", blocksize=BLOCK, callback=self.hear)

    def hear(self, sound, *_):
        """Get a bit of sound from the mic."""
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
        """Turn sound into text."""
        stream = self.model.create_stream()
        stream.accept_waveform(RATE, sound)
        self.model.decode_stream(stream)
        return stream.result.text.strip()

    def understand(self, sound):
        """Turn a recording into text. Returns "" if there were no words."""
        loudest = np.abs(sound).max()
        if loudest < SILENT:
            return ""
        sound = sound * (0.7 / loudest)  # quiet recordings can come back empty
        # Silence at the end can make a short sentence come back empty too.
        return NAME.sub(r"\1\2Chel", self.read(sound) or self.read(trim(sound)))
