"""The parts she is made of: her AI, the program that runs it, her voices and her hearing.

You pick and download them in her components window, see workshop.py. Everything is saved in the models folder.
To add a part, add it to ALL. An AI you downloaded yourself (a .gguf file) only has to be in the models folder."""

import functools
import hashlib
import json
import os
import queue
import shutil
import tarfile
import threading
import tomllib
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass, field
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError

import settings
import usage
import home

MODELS = home.models()
LOADING = MODELS / "downloads"  # what is not finished yet
TRIES = 5  # how often she tries again when the connection breaks, each time from where it stopped
ROOM = 300_000_000  # bytes that have to stay free on the disk

HUGGING = "https://huggingface.co/{}/resolve/{}/{}"
LLAMA = "https://github.com/ggml-org/llama.cpp/releases/download/b12818/"
SHERPA = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"


@dataclass
class Part:
    kind: str  # "ai", "runner", "voice" or "ears"
    name: str
    about: str
    place: str  # the file or folder in the models folder
    files: list = field(default_factory=list)  # what to download: (address, size in bytes, SHA-256)
    needs: str = ""  # a file in that folder. Without it, the part is not complete
    make: object = None  # for parts that aren't ready to use: make(part, files, folder) puts them together in the folder
    offered: bool = True  # False: not in Components to download (see NOT_OFFERED), but it still works if it is there

    @property
    def path(self):
        return MODELS / self.place

    @property
    def size(self):
        return sum(size for _, size, _ in self.files)

    def there(self):
        return (self.path / self.needs).exists() if self.needs else self.path.is_file()


# Not offered to download, so Chel doesn't hand it out: GLaDOS is made from the Portal games (shipping, 12 December).
# A copy that already has it keeps using it. Jarvis, Clove and Fortune stay offered (Umar, 12 December), though nobody
# says what their recordings are (see docs/THIRD-PARTY.md).
NOT_OFFERED = ["glados"]


def piper(name, about, voice, size, check):
    folder = f"vits-piper-{voice}"
    return Part("voice", name, about, f"light-voices/{folder}", [(f"{SHERPA}tts-models/{folder}.tar.bz2", size, check)], f"{voice}.onnx")


def ai(name, about, where, version, file, size, check):
    return Part("ai", name, about, file, [(HUGGING.format(where, version, file), size, check)])


def community(name, about, voice, where, version, model, size, check, settings_size, settings_check, file=""):
    """A Piper voice someone made and put on Hugging Face. It isn't made for sherpa-onnx yet, so set_up_piper finishes it.
    voice: the folder is vits-piper-{voice}. file: what its model is called in there, if not {voice}.onnx."""
    address = HUGGING.format(where, version, model)
    return Part("voice", name, about, f"light-voices/vits-piper-{voice}",
                [(address, size, check), (address + ".json", settings_size, settings_check), ESPEAK],
                f"{file or voice}.onnx", set_up_piper)


def sherpa_voice(name, about, folder, size, check, needs):
    return Part("voice", name, about, f"light-voices/{folder}", [(f"{SHERPA}tts-models/{folder}.tar.bz2", size, check)], needs)


ESPEAK = (SHERPA + "tts-models/espeak-ng-data.tar.bz2", 7252012, "4135ccf82e1f40613491c0874d4945ae9e9c7840933d8e25a6f9e003d9ebf533")


def set_up_piper(part, files, folder):
    """Make a community Piper voice ready for sherpa-onnx. eSpeak's data is already unpacked in the folder.
    It also needs a list of the sounds the voice knows, and a few notes in its model file."""
    model, about = files[0], files[1]
    voice = json.loads(about.read_text(encoding="utf-8"))
    shutil.copyfile(about, folder / f"{part.needs}.json")
    (folder / "tokens.txt").write_text("".join(f"{sound} {ids[0]}\n" for sound, ids in voice["phoneme_id_map"].items()),
                                       encoding="utf-8", newline="\n")
    notes = {"model_type": "vits", "comment": "piper", "language": (voice.get("language") or {}).get("name_english", "English"),
             "voice": voice["espeak"]["voice"], "has_espeak": 1, "n_speakers": voice.get("num_speakers", 1),
             "sample_rate": voice["audio"]["sample_rate"]}
    with open(model, "rb") as source, open(folder / part.needs, "wb") as out:
        shutil.copyfileobj(source, out)
        out.write(onnx_notes(notes))


def onnx_notes(notes):
    """Notes for the end of an ONNX file. The file is a protobuf, and things written at its end are added to it,
    so this needs no onnx package: each note is field 14 (metadata_props), with a key (1) and a value (2)."""
    def number(n):
        made = bytearray()
        while True:
            made.append(n & 0x7F | (0x80 if n > 0x7F else 0))
            n >>= 7
            if not n:
                return bytes(made)

    def piece(field_number, data):
        return bytes([field_number << 3 | 2]) + number(len(data)) + data

    return b"".join(piece(14, piece(1, key.encode()) + piece(2, str(value).encode())) for key, value in notes.items())


ALL = {
    "qwen-4b": ai("Qwen 4B", "Her normal AI. Needs a video card with 4 GB or more.",
                  "mradermacher/Qwen3.5-4B-heretic-i1-GGUF", "66168b13d9596b428e6dc6249515f6ac17e4103d",
                  "Qwen3.5-4B-heretic.i1-Q4_K_M.gguf", 2707515008, "a50ab7af6dabdb6b59b342c4aa89aaad4dc1b4d82bfc67286bb276a5c84f1018"),
    "qwen-2b": ai("Qwen 2B", "For a PC without a good video card.",
                  "mradermacher/Qwen3.5-2B-heretic-i1-GGUF", "c726547efa5e39be2925b344921844968429c73e",
                  "Qwen3.5-2B-heretic.i1-Q4_K_M.gguf", 1270809248, "66e55c4ccdb612daed6ff4149b46ab1fde736ad56f6de6903de6709dbe760c90"),
    "qwen-0.8b": ai("Qwen 0.8B", "Only for a very slow PC. She understands much less.",
                    "unsloth/Qwen3.5-0.8B-GGUF", "6ab461498e2023f6e3c1baea90a8f0fe38ab64d0",
                    "Qwen3.5-0.8B-Q4_K_M.gguf", 532517120, "bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517"),
    "llama": Part("runner", "llama.cpp", "Runs her AI, on any video card or on the processor.", "llama",
                  [(LLAMA + "llama-b12818-bin-win-vulkan-x64.zip", 39346797, "b4ae261e98b2d74a2fa2167175d5f5441a3219fb2592228d207223cb5e961982")],
                  "llama-server.exe"),
    "amy": piper("Amy", "Piper. American.", "en_US-amy-medium", 67223746, "9a5d1fc497f85e8022b785bff5f8105203b1e33099ee6265203efc70b0cb0264"),
    "cori": piper("Cori", "Piper. British.", "en_GB-cori-medium", 67257412, "49c9a5361bbdd95d7ca9687c4de11e5908481f65e7c7c368960df79949fdac2b"),
    "ryan": piper("Ryan", "Piper. American.", "en_US-ryan-medium", 67213100, "c546af78b6395b4e7c4ce1ed899438b64426a362f5d4ec5fecd090ded9ad7505"),
    "alan": piper("Alan", "Piper. British.", "en_GB-alan-medium", 67220121, "a48d4017da0f77668b27bed63fe6e04dd64c6397e1fadad4f460efb0ef7c9012"),
    "glados": piper("GLaDOS", "Piper. The robot from Portal.", "en_US-glados", 67208137, "fa2b82a4984468081db8cebbaa7c0b1e008492ac2b4276d7f628d6141b6a2d1c"),
    "kokoro": Part("voice", "Kokoro", "4 voices. Only for a fast processor: each answer takes seconds longer.", "light-voices/kokoro-int8-en-v0_19",
                   [(SHERPA + "tts-models/kokoro-int8-en-v0_19.tar.bz2", 103248205, "c9f0dd393615805b0bab050c340834d5e684e732aec91c0e860cd30e982c08bd")],
                   "model.int8.onnx"),
    "parakeet": Part("ears", "Parakeet", "Turns your speech into text.", "sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8",
                     [(SHERPA + "asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8.tar.bz2", 487134290,
                       "d216b71d7f628b3f2f2a20ee7ead39ff0b075984959eb4bf6ddf8dc8da737c09")], "encoder.int8.onnx"),

    # The ones below were first put in the models folder by hand. Their id is the file or folder name they had then,
    # so what was picked before still works.
    "LFM3-1.7B-Q4_K_M.gguf": ai("LFM3 1.7B", "Small and fast. Decides well what to do, but talks worse than Qwen.",
                                "LiquidAI/LFM3-1.7B-GGUF", "cd0c74c575b5c416f3011b5b4c298077f26ca8c2",
                                "LFM3-1.7B-Q4_K_M.gguf", 1099627808, "3793e1e6e2266919d6e015287221b41100175a98eddaba92e111aed3b05c93c4"),
    "Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf": ai("Nemotron 4B", "NVIDIA's. Needs a video card with 8 GB.",
                                            "nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB", "f42033d1f1cbbb6c01610ee05d33644e7a611f49",
                                            "Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf", 6180446624, "813360d24b7a366bd376f6ad479d4064d33c00568a9ca69eee514832f31f6514"),
    "Qwen3.5-9B-Q4_K_M.gguf": ai("Qwen 9B", "The big one. The tests use it to judge her answers. Needs a video card with 8 GB.",
                                 "unsloth/Qwen3.5-9B-GGUF", "3885219b6810b007914f3a7950a8d1b469d598a5",
                                 "Qwen3.5-9B-Q4_K_M.gguf", 5680522464, "03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8"),

    "vits-piper-en_US-fortune-multi": community(
        "Fortune", "Piper, from the community. Has a speaker for each emotion, so she sounds happy, sad or angry.",
        "en_US-fortune-multi", "fox3000foxy/piper-checkpoints-fortune-en-multi", "aec96f864ddc5feea5cc80c89e7feb2d03834db8",
        "fortune-en-multi.onnx", 77066341, "951476855732b4e3102025779a6359eff0a57e0dcf9de07c50ded5d456e7a079",
        5438, "0c1b34a34065c2eaf1893ac009de25300d126b19db6a7c5ae72bb16513713523", "fortune-en-multi"),
    "vits-piper-en_GB-jarvis-high": community(
        "Jarvis", "Piper, from the community. Like Jarvis from Iron Man.",
        "en_GB-jarvis-high", "vishalrao8/piper-jarvis-high", "cfef54cd400ee23f06a7992decc1c597d8d007ae",
        "en_GB-jarvis-high.onnx", 63516687, "6cc4ace257f80b04e222ee669f7cd8285e3edbee3c31d40ae7a75f2b8a2a970a",
        4860, "8a9d54e6f67a4ee433bf35025d5ad50197ca459fcb4ec3a5b8f140492884dce0"),
    "vits-piper-en_US-clove": community(
        "Clove", "Piper, from the community.",
        "en_US-clove", "fox3000foxy/piper-checkpoints-clove", "b16381416928d0edd2a72e5e31d126c3089f7bb3",
        "clove.onnx", 63516051, "d6a1fee2b75167afa744173629483147f0ea139c72db4a0064fac6b6c6e8ca28",
        7180, "a12360471d3531dcbccfb46a86609d45d057cd6d4829913a907e951b69fdd157", "clove"),
    "vits-piper-en_US-hfc_female-medium": piper("HFC female", "Piper. American.", "en_US-hfc_female-medium", 67228166,
                                                "3fffdceb0c65bd9415a085d09c3cb88cc82f9d74a6ca453f8ce7fc5eaee81ff8"),
    "kitten-nano-en-v0_8-int8": sherpa_voice("Kitten nano", "2 voices. Slow: each answer takes about 2 seconds longer.", "kitten-nano-en-v0_8-int8",
                                             31220690, "6fa5be852612ce761094ba74ee6123b4fc4acfefa79bf64dc63acae4a83af2fd", "model.int8.onnx"),
    "kitten-micro-en-v0_8": sherpa_voice("Kitten micro", "2 voices. Slow: each answer takes about 2 seconds longer.", "kitten-micro-en-v0_8",
                                         44423643, "85faaea7511ca9d1d2f251fed0a4553bdf0d1ee046102fa60ddd8046c751f76f", "model.onnx"),
    "kitten-mini-en-v0_8": sherpa_voice("Kitten mini", "2 voices. Slow: each answer takes about 2 seconds longer.", "kitten-mini-en-v0_8",
                                        67547594, "518f9b130320f690d5b5476df77bde4215fca67773cda16710318e5081234b9d", "model.onnx"),
}


# What to download to start with. Both only differ in the AI, and Mimvox is not in it, because it has its own setup.
LIGHT = ["llama", "qwen-2b", "amy", "parakeet"]
FULL = ["llama", "qwen-4b", "amy", "parakeet"]

for _id in NOT_OFFERED:
    ALL[_id].offered = False


# ---------- What is there, and what you picked ----------

CARD = 3.5  # GB a video card needs for her AI. With less, it runs on the processor


def pick(key, there):
    """What you picked, if it is there. Otherwise the first one that is, or ""."""
    return settings.values[key] if settings.values[key] in there else next(iter(there), "")


def ais():
    """Every AI that is there, as {id: (name, file)}. Also the ones you put in the folder yourself."""
    found = {id: (part.name, part.path) for id, part in ALL.items() if part.kind == "ai" and part.there()}
    known = {part.path for part in ALL.values()}
    for file in sorted(MODELS.glob("*.gguf")):
        if file not in known and "mmproj" not in file.name:  # that is only the part of an AI that looks at pictures
            found[file.name] = file.stem, file
    for one in settings.values["own ais"]:  # chosen anywhere on the PC. Moved or deleted: not there
        file = Path(one)
        if file.suffix.lower() == ".gguf" and file.is_file() and file not in known and file.parent != MODELS:
            found[str(file)] = file.stem, file
    return found


def ears():
    """Every hearing that is there, as {folder: (name, folder)}."""
    found = {part.place: (part.name, part.path) for part in ALL.values() if part.kind == "ears" and part.there()}
    for folder in sorted(MODELS.glob("*/")):
        if folder.name not in found and all(list(folder.glob(f"{one}*.onnx")) for one in ("encoder", "decoder", "joiner")) and (folder / "tokens.txt").exists():
            found[folder.name] = folder.name, folder
    return found


def mimvox():
    """Where Mimvox is, as {"code", "data", "python"}, or None. She also looks next to her own folder and the one above it."""
    here = Path(__file__).resolve().parents[1]
    picked = settings.values["mimvox"]
    for code in [Path(picked)] if picked else [here.parent / "mimvox", here.parent.parent / "mimvox"]:
        if not (code / "engine" / "src" / "mimvox_engine").is_dir():
            continue
        home = Path(os.environ.get("LOCALAPPDATA", "")) / "mimvox"
        for data in (code / "data", moved(home), home):  # its setup asks where the data has to be
            try:
                python = Path(tomllib.loads((data / "runtime.toml").read_text(encoding="utf-8"))["python"]["engine"])
            except (OSError, ValueError, KeyError, TypeError):
                continue
            if python.exists():
                return {"code": code, "data": data, "python": python}
    return None


def moved(home):
    """The folder Mimvox's setup wrote down, if it isn't the normal one."""
    try:
        return next(Path(one) for one in tomllib.loads((home / "location.toml").read_text(encoding="utf-8")).values() if type(one) is str)
    except (OSError, ValueError, StopIteration):
        return home


def runners():
    """Every program that can run the AI, as {id: (name, file)}. The one in Mimvox goes first, because it is made for NVIDIA cards."""
    found = {}
    if there := mimvox():
        file = there["data"] / "runtime" / "llama" / "llama-server.exe"
        if file.exists():
            found["mimvox"] = "From Mimvox", file
    if ALL["llama"].there():
        found["llama"] = ALL["llama"].name, ALL["llama"].path / ALL["llama"].needs
    return found


def speeches():
    """What can make her voice, as {id: name}. The normal one goes first: the light voices, because Chel sounds like EVE there, and they start faster."""
    found = {}
    if any(part.kind == "voice" and part.there() for part in ALL.values()) or list((MODELS / "light-voices").glob("vits-piper-*/*.onnx")):
        found["light"] = "Light"
    if mimvox():
        found["mimvox"] = "Mimvox"
    return {**found, "none": "None, only text"}


@functools.cache
def big_card():
    """Is there an NVIDIA card that is big enough for her AI?"""
    return any(total >= CARD for _, _, total in usage.card())


def on_card():
    """Does the AI run on the video card? If you didn't pick it, only a big enough NVIDIA card counts."""
    if settings.values["runs on"] in ("card", "processor"):
        return settings.values["runs on"] == "card"
    return big_card()


def ready():
    """Is there enough to wake her up? She can do without a voice and without hearing."""
    return bool(ais() and runners())


# ---------- Downloading ----------

class Stopped(Exception):
    """You stopped the download."""


@dataclass
class Job:
    """One part that is being downloaded, or is waiting for it."""
    id: str
    done: int = 0  # bytes
    doing: str = "waiting"  # "waiting", "downloading", "checking", "unpacking", "setting up", "done", "stopped" or "failed"
    problem: str = ""
    stop: bool = False

    def running(self):
        return self.doing not in ("done", "stopped", "failed")


jobs = {}  # id: the newest job for this part
line = queue.Queue()
lock = threading.Lock()
worker = None


def download(id):
    """Put a part in the line. They are downloaded one after the other."""
    global worker
    with lock:
        if id in jobs and jobs[id].running():
            return jobs[id]
        jobs[id] = job = Job(id)
        line.put(job)
        if not worker:
            worker = threading.Thread(target=work, daemon=True)
            worker.start()
    return job


def work():
    while True:
        job = line.get()
        try:
            fetch(job)
            job.doing = "done"
        except Stopped:
            job.doing = "stopped"
        except Exception as error:  # whatever it is, the next one in the line still has to work
            job.problem, job.doing = explain(error), "failed"


def explain(error):
    """Say what went wrong in plain words."""
    if isinstance(error, HTTPError):
        return f"The website answered {error.code}. Try again later."
    if isinstance(error, (TimeoutError, ConnectionError, HTTPException, urllib.error.URLError)):
        return "The connection broke. Try again, it goes on from here."
    return str(error) or type(error).__name__


def fetch(job):
    """Download a part, check it and put it in its place. Until then, nothing in that place changes."""
    part = ALL[job.id]
    if job.stop:
        raise Stopped
    LOADING.mkdir(parents=True, exist_ok=True)
    # The id is in the name, because files of different parts can have the same name, like "model.onnx"
    files = [(LOADING / f"{job.id}-{address.rpartition('/')[2]}", address, size, check) for address, size, check in part.files]
    have = sum(file.stat().st_size for file, *_ in files if file.exists())
    packed = any(is_packed(file) for file, *_ in files)
    if shutil.disk_usage(MODELS).free < part.size * (3 if packed else 1) - have + ROOM:
        raise OSError("There is not enough room on the disk.")
    before = 0
    for file, address, size, check in files:
        get(job, file, address, size, check, before)
        before += size
    new = LOADING / f"{job.id}-new"  # everything comes together here first
    shutil.rmtree(new, ignore_errors=True)
    try:
        for file, *_ in files:
            if is_packed(file):
                job.doing = "unpacking"
                unpack(job, file, new)
        ready = files[0][0]
        if part.make:
            job.doing = "setting up"
            new.mkdir(parents=True, exist_ok=True)
            part.make(part, [file for file, *_ in files], new)
            ready = new
        elif packed:
            ready = new
            while len(inside := list(ready.iterdir())) == 1 and inside[0].is_dir():  # the files are in a folder in the folder
                ready = inside[0]
        if ready.is_dir() and not (ready / part.needs).exists():
            raise OSError("Something is missing in the download.")
        part.path.parent.mkdir(parents=True, exist_ok=True)
        if part.path.is_dir():
            shutil.rmtree(part.path)
        os.replace(ready, part.path)
    finally:
        shutil.rmtree(new, ignore_errors=True)
    for file, *_ in files:
        file.unlink(missing_ok=True)


def get(job, file, address, size, check, before):
    """Download one file. If a part of it is already here, it goes on from there."""
    for left in reversed(range(TRIES)):
        have = file.stat().st_size if file.exists() else 0
        if have > size:
            file.unlink()
            have = 0
        if have == size:
            break
        job.doing, job.done = "downloading", before + have
        try:
            request = urllib.request.Request(address, headers={"User-Agent": "python", "Range": f"bytes={have}-"})
            with urllib.request.urlopen(request, timeout=30) as response:
                with open(file, "ab" if response.status == 206 else "wb") as out:
                    job.done = before + out.tell()
                    while block := response.read(1 << 18):
                        if job.stop:
                            raise Stopped
                        out.write(block)
                        job.done += len(block)
        except (OSError, HTTPException) as error:
            if not left or isinstance(error, HTTPError) and error.code < 500:
                raise
        if left and file.exists() and file.stat().st_size < size:
            if job.stop:
                raise Stopped
            threading.Event().wait(2)
    if not file.exists() or file.stat().st_size != size:
        raise ConnectionError
    job.doing = "checking"
    found = hashlib.sha256()
    with open(file, "rb") as data:
        while block := data.read(1 << 20):
            if job.stop:
                raise Stopped
            found.update(block)
    if found.hexdigest() != check:
        file.unlink()  # going on from here would never work
        raise OSError("The download is damaged. Try again.")
    job.done = before + size


def is_packed(file):
    return file.name.endswith((".zip", ".tar.bz2"))


def unpack(job, file, folder):
    """Unpack it. Nothing can land outside of the folder."""
    if file.suffix == ".zip":
        with zipfile.ZipFile(file) as packed:
            for one in packed.infolist():
                if job.stop:
                    raise Stopped
                packed.extract(one, folder)
    else:
        with tarfile.open(file, "r|bz2") as packed:
            for one in packed:
                if job.stop:
                    raise Stopped
                packed.extract(one, folder, filter="data")


def stop(id):
    """Stop a download. What is already here is kept, so it can go on later."""
    if id in jobs:
        jobs[id].stop = True


def delete(id):
    """Delete a part from the disk."""
    path = ALL[id].path
    gone = LOADING / f"{id}-old"
    LOADING.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(gone, ignore_errors=True)
    os.replace(path, gone)  # if something still uses it, this fails and nothing is deleted
    if gone.is_dir():
        shutil.rmtree(gone)
    else:
        gone.unlink()
    jobs.pop(id, None)
