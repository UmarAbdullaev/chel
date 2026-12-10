"""The light voices: Piper and Kokoro. They run on the processor, so they also work without a good video card.

eSpeak turns the words into sounds first, like "həlˈoʊ", because that is what the voices read.
Needs: pip install sherpa-onnx espeakng-loader numpy"""

import ctypes
import json
import os
import re
import threading
import unicodedata

import numpy as np

import eve
import parts

THREADS = max(1, min(4, (os.cpu_count() or 2) // 2))
FOLDER = parts.MODELS / "light-voices"
KOKORO = parts.ALL["kokoro"].path
# Their place in Kokoro's file, their name, and the language eSpeak has to use.
SPEAKERS = {"bella": (1, "Bella", "en-us"), "nicole": (2, "Nicole", "en-us"), "sarah": (3, "Sarah", "en-us"), "sky": (4, "Sky", "en-us"),
            "adam": (5, "Adam", "en-us"), "michael": (6, "Michael", "en-us"), "emma": (7, "Emma", "en-gb"), "isabella": (8, "Isabella", "en-gb"),
            "george": (9, "George", "en-gb"), "lewis": (10, "Lewis", "en-gb")}
PACE = 1.5  # Piper only follows a part of a speed change, so it is told a bigger one
EVE = "eve", "amy"  # this voice is made from that one, see eve.py. So it needs no file of its own
EVE_SPEED = 1.2  # how much faster EVE speaks than the voice she is made from, at every pace. Her stretched vowels make her slow
# Voices with a speaker for each emotion, like fortune-multi: which speakers fit each of her emotions, best first.
# Speakers are found by name, so a voice without these names stays on its first speaker.
EMOTION_SPEAKERS = {"happy": ["joy", "happy"], "playful": ["joy", "happy"], "sad": ["sad"], "angry": ["angry"],
                    "surprised": ["suprised", "surprised"]}  # "suprised" is how fortune-multi spells it
NORMAL_SPEAKERS = ["normal", "neutral"]
CLAUSE = re.compile(r"((?:[^.,;:!?…]|[.,:](?=\w))+)([.,;:!?…]*)")  # words, and the marks after them. "3.5" is one word

espeak = None
lock = threading.Lock()  # eSpeak can only do one thing at a time


def voices():
    """All light voices that are there, as {id: name}."""
    found = {id: part.name for id, part in parts.ALL.items() if part.kind == "voice" and id != "kokoro" and part.there()}
    if EVE[1] in found:
        found[EVE[0]] = "EVE"
    known = {part.path for part in parts.ALL.values()}
    for folder in sorted(FOLDER.glob("vits-piper-*/")):  # the ones you put there yourself
        if folder not in known and list(folder.glob("*.onnx")):
            found[folder.name] = folder.name.removeprefix("vits-piper-")
    if parts.ALL["kokoro"].there():
        found.update({f"kokoro-{id}": f"{name} (slow)" for id, (_, name, _) in SPEAKERS.items()})
    return found


def start_espeak():
    global espeak
    try:
        import espeakng_loader
    except ImportError as error:
        raise RuntimeError("the package espeakng-loader is missing. Start her with Chel.cmd to get it.") from error
    new = ctypes.CDLL(espeakng_loader.get_library_path())
    new.espeak_TextToPhonemes.restype = ctypes.c_char_p
    new.espeak_TextToPhonemes.argtypes = [ctypes.POINTER(ctypes.c_char_p), ctypes.c_int, ctypes.c_int]
    data = espeakng_loader.get_data_path()
    if not data.isascii():  # it can't read a folder like "C:\Users\Умар", but Windows has a second, simple name for it
        short = ctypes.create_unicode_buffer(1024)
        if ctypes.windll.kernel32.GetShortPathNameW(data, short, 1024):
            data = short.value
    if new.espeak_Initialize(2, 0, os.fsencode(data) if data.isascii() else data.encode("mbcs", "replace"), 0) <= 0:
        raise OSError("eSpeak could not start")
    espeak = new


def sounds(text, language):
    """Turn words into the sounds the voices read."""
    with lock:
        if not espeak:
            start_espeak()
        if espeak.espeak_SetVoiceByName(language.encode()):
            espeak.espeak_SetVoiceByName(b"en")
        made = ""
        for words, marks in CLAUSE.findall(text):
            rest = ctypes.c_char_p(words.encode())
            while rest.value:
                made += " " + (espeak.espeak_TextToPhonemes(ctypes.byref(rest), 1, 2) or b"").decode().strip()
            made = made.rstrip() + marks[:1].replace("…", ".")
    return made.strip()


class Light:
    """Makes speech with a light voice."""
    kind = "light"

    def __init__(self, chosen):
        self.chosen = chosen  # says which voice you picked
        self.loaded = None
        self.load(self.voice())
        sounds("Hi", self.language)  # so the first sentence isn't slower

    def voice(self):
        if not (voice := self.chosen(voices())):
            raise RuntimeError("there is no light voice. Get one in her components window.")
        return voice

    def load(self, voice):
        """Load a voice, if it isn't loaded already. Takes about a second."""
        import sherpa_onnx
        voice = EVE[1] if voice == EVE[0] else voice
        kokoro = voice.startswith("kokoro-") and voice.removeprefix("kokoro-") in SPEAKERS
        folder = KOKORO if kokoro else parts.ALL[voice].path if voice in parts.ALL else FOLDER / voice
        self.speaker, self.language, self.speakers = 0, "en-us", {}
        if kokoro:
            self.speaker, _, self.language = SPEAKERS[voice.removeprefix("kokoro-")]
            file = folder / "model.int8.onnx"
        else:
            file = next(folder.glob("*.onnx"), folder / "missing.onnx")
            try:
                about = json.loads(file.with_name(file.name + ".json").read_text(encoding="utf-8"))
                self.language = about["espeak"]["voice"]
                self.speakers = {str(name).lower(): int(id) for name, id in (about.get("speaker_id_map") or {}).items()}
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                pass
        if folder == self.loaded:
            return
        needed = [file, folder / "tokens.txt", folder / "espeak-ng-data"] + ([folder / "voices.bin"] if kokoro else [])
        for one in needed:
            if not one.exists():  # the model's own error would close Chel
                raise RuntimeError(f"a part of the voice is missing: {one}")
        same = {"model": str(file), "tokens": str(folder / "tokens.txt"), "data_dir": str(folder / "espeak-ng-data")}
        model = ({"kokoro": sherpa_onnx.OfflineTtsKokoroModelConfig(voices=str(folder / "voices.bin"), **same)} if kokoro else
                 {"vits": sherpa_onnx.OfflineTtsVitsModelConfig(**same)})
        self.model = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(
            model=sherpa_onnx.OfflineTtsModelConfig(**model, num_threads=THREADS)))
        self.rate, self.loaded, self.kokoro = self.model.sample_rate, folder, kokoro

    def pick(self, emotion):
        """The speaker for this emotion, in a voice that has one per emotion. Else the voice's own."""
        if self.kokoro or not self.speakers:
            return self.speaker
        names = EMOTION_SPEAKERS.get(emotion, []) + NORMAL_SPEAKERS
        return next((self.speakers[name] for name in names if name in self.speakers), self.speaker)

    def make(self, text, voice, speed, stopped, emotion="neutral"):
        """Make the speech for one sentence, in her emotion if the voice can do it. Returns the sound."""
        self.load(voice)
        if voice != EVE[0]:
            return self.read(text, speed, stopped, self.pick(emotion))
        made = [np.zeros(0, np.float32)]
        for one in eve.sentences(text):
            sound = self.read(one, speed * EVE_SPEED, stopped)
            if stopped():
                break
            made.append(eve.change(sound, self.rate, eve.ending(one)))
        return np.concatenate(made)

    def read(self, text, speed, stopped, speaker=None):
        """Read the text with the voice that is loaded. speaker: which of its speakers, if not its own."""
        import sherpa_onnx
        read = sounds(text, self.language)
        if not read:
            return np.zeros(0, np.float32)
        how = sherpa_onnx.GenerationConfig()
        how.sid, how.speed = self.speaker if speaker is None else speaker, speed if self.kokoro else speed ** PACE
        how.phoneme_codepoints = [[ord(one) for one in (read if self.kokoro else unicodedata.normalize("NFD", read))]]
        made = self.model.generate(text, how, lambda *_: 0 if stopped() else 1)
        return np.array(made.samples, np.float32)
