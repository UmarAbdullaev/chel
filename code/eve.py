"""Makes a light voice sound like EVE from WALL-E. The numbers come from measuring a recording of her.

EVE almost sings: each syllable stays on one flat note, with quick slides between them. So this takes the speech apart into
its melody and the shape of the mouth, writes a new melody, and builds the voice again from clean tones.
Needs: pip install numpy"""

import re

import numpy as np

NOTE = 275  # her lowest normal note, in Hz. Higher sounds smaller
SWING = 1.8  # how much bigger her melody is than the one of the voice
JUMP = 12  # how far a question goes up at the end, in half tones. 12 is one octave, like in "WALL-E?"
SLIDE = 0.17  # how many seconds a slide between two notes takes
HOLD = 1.25  # how much longer her vowels are
LAST = 1.6  # the same for the last syllable of a question. In other sentences it is a bit less
MOUTH = 1.07  # higher is a smaller mouth
SHARP = 1.5  # how electric the vowels sound, 1 is human
THIN = 1.6  # how much bass is taken away, 0 is nothing
SOFT = 0.1  # how much weaker the high tones are, 0 is not at all
BUZZ = 0.12  # a little hum between the tones, 0 is none
AIR = 0.15  # how much of the voice's own breath stays in the vowels
ECHO = 0.15  # how much she sounds like she is in a room, 0 is none

TUNE = np.array([octave + note for octave in (-12, 0, 12) for note in (0, 2, 4, 7, 9)])  # the notes that sound nice together
SIZE, STEP = 1024, 128  # the sound is measured in pieces of this many samples, one every STEP samples
TOP = 7000  # no tones above this, in Hz
SENTENCE = re.compile(r"(?<=[.!?…])(?<!\bMr\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bMrs\.)\s+")


def sentences(text):
    """Every sentence by itself, because each one gets its own ending."""
    return [one for one in SENTENCE.split(text.strip()) if one]


def ending(text):
    """How the melody of a sentence ends. Each way is from a word EVE says."""
    marks = re.search(r"[.!?…]*$", text.rstrip("\"'”’»)* "))[0]
    if "?" in marks:
        return "up"  # WALL-E?
    if "!" in marks:
        return "arch"  # Plant!
    return "fall" if len(text) % 2 else "flat"  # Well. Hmm. Both, so they don't all end the same


def smooth(values, size):
    size = max(1, int(size)) | 1
    shape = np.hanning(size + 2)[1:-1]
    return np.convolve(np.pad(values, size // 2, "edge"), shape / shape.sum(), "valid")


def runs(yes):
    """Where each piece of True starts and ends."""
    edges = np.flatnonzero(np.diff(np.r_[0, yes.astype(int), 0]))
    return list(zip(edges[::2], edges[1::2]))


def measure(sound, rate):
    """The pitch, how much is voice (0-1), the shape of the mouth and the loudness, for each piece. None if there is no voice."""
    padded = np.pad(sound, SIZE // 2 + STEP)
    pieces = padded[np.arange(0, len(padded) - SIZE, STEP)[:, None] + np.arange(SIZE)]
    window = np.hanning(SIZE)
    waves = np.fft.rfft(pieces * window, 2 * SIZE)
    loud = np.sqrt((pieces ** 2).mean(1))

    # The pitch: how far you have to move the sound until it fits on itself.
    same = np.fft.irfft(np.abs(waves) ** 2)[:, :SIZE]
    alone = np.fft.irfft(np.abs(np.fft.rfft(window, 2 * SIZE)) ** 2)[:SIZE]
    low, high = int(rate / 420), int(rate / 110)
    fits = (same / (same[:, :1] + 1e-9) / np.maximum(alone / alone[0], 0.05))[:, low:high] - np.linspace(0, 0.08, high - low)
    best = np.clip(fits.argmax(1), 1, high - low - 2)
    at = np.arange(len(best))
    before, there, after = fits[at, best - 1], fits[at, best], fits[at, best + 1]
    pitch = rate / (low + best + np.clip(0.5 * (before - after) / (before - 2 * there + after - 1e-9), -0.5, 0.5))
    strong = np.sqrt(((pieces * window) ** 2).mean(1))
    voiced = (fits.max(1) > 0.5) & (strong > 0.03 * strong.max())
    if not voiced.any():
        return None
    middle = np.median(pitch[voiced])
    voiced &= (pitch > middle * 0.55) & (pitch < middle * 1.9)
    if not voiced.any():
        return None
    pitch = np.interp(at, at[voiced], pitch[voiced])
    pitch = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(pitch, 4, "edge"), 9), 1)

    # The mouth: the loudness of all tones, without the tones themselves.
    shape = np.fft.irfft(np.log(np.abs(waves) + 1e-5))
    keep = int(rate / (middle * 1.45))
    part = np.zeros(shape.shape[1])
    part[:keep] = 0.5 + 0.5 * np.cos(np.pi * np.arange(keep) / keep)
    part[-keep + 1:] = part[1:keep][::-1]
    mouth = np.exp(np.fft.rfft(shape * part).real)
    return 12 * np.log2(pitch / middle), smooth(voiced.astype(float), 7), mouth, loud


def syllables(voiced, loud, rate):
    """Where each syllable starts and ends: the pieces of voice, cut where it gets quiet for a moment."""
    found = []
    level = smooth(20 * np.log10(loud + 1e-5), int(0.045 * rate / STEP))
    short = int(0.07 * rate / STEP)
    for start, end in runs(voiced > 0.5):
        cuts = [start]
        for at in range(start + short, end - short):
            if (at - cuts[-1] >= short and level[at] == level[at - short // 2:at + short // 2 + 1].min()
                    and level[max(cuts[-1], at - 3 * short):at + 1].max() - level[at] > 2.5
                    and level[at:min(end, at + 3 * short)].max() - level[at] > 2.5):
                cuts.append(at)
        found += zip(cuts, cuts[1:] + [end])
    return [(start, end) for start, end in found if end - start >= 5]


def change(sound, rate, end):
    """Make the sound of one sentence like EVE. end: see ending()."""
    sound = np.asarray(sound, float)
    measured = measure(sound, rate) if len(sound) else None
    found = syllables(measured[1], measured[3], rate) if measured else []
    if not found:
        return sound.astype(np.float32)
    own, voiced, mouth, loud = measured
    pieces = np.arange(len(own))

    # The new melody: one note for each syllable, and an ending.
    note, longer = np.full(len(own), np.nan), np.ones(len(own))
    for start, stop in found:
        middle = np.median(own[start:stop]) * SWING
        near = np.clip(TUNE[np.abs(TUNE - middle).argmin()], -3, 9)
        note[start:stop], longer[start:stop] = near, HOLD
    start, stop = found[-1]
    fall = np.clip(near, 0, 5)
    longer[start:stop] = LAST if end == "up" else 1 + (LAST - 1) * 0.7
    ways = {"up": (0, 0, JUMP, JUMP), "arch": (2, 5, 5, 0), "fall": (fall, fall, -3, -3), "flat": (0, 0, 0, 0)}
    for number, high in enumerate(ways[end]):
        note[start + (stop - start) * number // 4:start + (stop - start) * (number + 1) // 4] = high
    given = ~np.isnan(note)
    note = note[np.maximum.accumulate(np.where(given, pieces, found[0][0]))]  # keep each note until the next one

    # Make the vowels longer. "source" says which old piece each new piece comes from.
    time = np.r_[0, np.cumsum(smooth(longer, 9))]
    count = int(time[-1])
    new = np.arange(count)
    source = np.clip(np.interp(new, time, np.arange(len(own) + 1)), 0, len(own) - 1.001)
    note = smooth(np.interp(source, pieces, note), SLIDE * rate / STEP)
    drift = smooth(np.random.default_rng(1).normal(0, 1, count), 0.12 * rate / STEP)  # nobody is perfectly flat
    note += 0.18 * drift / (drift.std() + 1e-9) + np.linspace(0, 0.5 if end == "up" else -0.5, count)
    pitch = NOTE * 2 ** (note / 12)

    first = source.astype(int)
    part = (source - first)[:, None]
    shape = mouth[first] * (1 - part) + mouth[first + 1] * part
    top = shape.max(1, keepdims=True) + 1e-9
    shape = top * (shape / top) ** SHARP
    shape *= np.minimum(1, (np.arange(shape.shape[1]) * rate / (2 * SIZE) * MOUTH + 40) / 900) ** THIN

    # Build the voice again from clean tones.
    samples = np.arange((count - 2) * STEP)
    at = samples / STEP + 1
    turn = 2 * np.pi * np.cumsum(np.interp(at, new, pitch)) / rate
    voice = np.interp(source, pieces, voiced)
    made = np.zeros(len(samples))
    for tone in range(1, int(TOP / pitch.min()) + 1):
        place = np.minimum(tone * pitch / MOUTH * 2 * SIZE / rate, shape.shape[1] - 2)
        under = place.astype(int)
        part = place - under
        strength = (shape[new, under] * (1 - part) + shape[new, under + 1] * part) * voice * tone ** -SOFT
        strength *= np.clip((TOP - tone * pitch) / 1500, 0, 1)
        made += np.interp(at, new, strength) * np.sin(tone * turn + tone * tone * 0.03)
    made += BUZZ * made * (np.sin(turn / 2) + 0.6 * np.sin(2 * np.pi * 61 * samples / rate))
    want = np.interp(at, new, np.interp(source, pieces, loud))  # as loud as the voice was at each moment
    have = np.sqrt(np.convolve(made * made, np.ones(SIZE) / SIZE, "same")) + 1e-4
    made *= np.minimum(want / have, 8) * (have > 2e-4)

    # Sounds like "s" and "t" have no melody, so they stay as they were.
    old = np.interp((np.interp(at, new, source) - 1) * STEP, np.arange(len(sound)), sound, left=0, right=0)
    hiss = np.fft.irfft(np.fft.rfft(old) * np.clip((np.fft.rfftfreq(len(old), 1 / rate) - 2500) / 2000, 0, 1), len(old))
    voice = np.interp(at, new, voice)
    made += old * (1 - voice) * 0.8 + hiss * voice * AIR

    made = np.pad(made, (0, int(0.4 * rate)))
    room = made.copy()
    for late, much in ((31, .5), (47, .42), (71, .34), (101, .26), (139, .2), (181, .14), (233, .1), (293, .06)):  # milliseconds
        late = int(rate * late / 1000)
        room[late:] += ECHO * much * 2 * made[:-late]
    return (room * min(1, 0.95 / (np.abs(room).max() + 1e-9))).astype(np.float32)
