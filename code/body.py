"""Switches her brain, voice and ears on and off together.

With Mimvox they need 5 of the video card's 8 GB, so games only run well while she sleeps.
parts.py says which ones are used."""

import time
from concurrent.futures import ThreadPoolExecutor

import brain
import leash
import people
import presence
import settings
import voice

listener = None  # her ears, or None if she sleeps or can't listen
loading = {}  # what is still waking up
before = 0, 0, 0  # how much work her programs had done before she started to wake up
WEIGHTS = 0.6, 0.3, 0.1  # how much each kind of work counts. With these, the progress goes up evenly
problems = []  # what went wrong while waking up


def wake():
    """Switch everything on. This does not wait: the mic works at once, and ready() waits for the rest."""
    global listener, before
    before = leash.work()
    work = ThreadPoolExecutor()
    loading["brain"] = work.submit(brain.start)
    loading["voice"] = work.submit(voice.start)
    try:
        import ears
        listener = ears.Ears()
        loading["ears"] = listener.loading
    except Exception as error:  # typing still works
        problems.append(f"can't listen: {error}")
        return
    if people.on():  # otherwise she doesn't load it at all
        loading["people"] = work.submit(people.start)


def waking():
    """Is she still waking up?"""
    return not all(part.done() for part in loading.values())


def done():
    """How much work her programs did since she started to wake up."""
    memory, reads, size = (now - then for now, then in zip(leash.work(), before))
    return [memory % 2**32, reads, size]  # Windows starts again at 0 when the first one gets too big


def progress():
    """How far she is with waking up, from 0 to 1.

    This is real: it is almost exactly the same work every time, no matter how fast it goes. So it compares the work
    done so far with all the work of last time."""
    parts = zip(WEIGHTS, done(), settings.values["work"])
    return min(0.99, sum(weight * min(1, now / all_of_it) for weight, now, all_of_it in parts))


def ready(check):
    """Wait until she is completely awake. Returns what went wrong, as a list that is empty if all is well.

    check() is called all the time and can end this with an error."""
    while waking():
        time.sleep(0.02)
        check()
    if loading:
        worked = done()
        loading["brain"].result()  # an error if it failed: she can't do anything without it
        if problem := loading["voice"].result():
            problems.append(f"no voice: {problem}")
        else:
            settings.values["work"] = worked
            settings.save()
        if "ears" in loading and (error := loading["ears"].exception()):
            problems.append(f"can't listen: {error}")
            close_ears()
        if "people" in loading and (error := loading["people"].exception()):
            problems.append(f"can't tell voices apart: {error}")
        loading.clear()
    found = problems.copy()
    problems.clear()
    return found


def sleep():
    """Switch everything off, also if she was still waking up. When this is done, nothing is left."""
    while waking():
        leash.close_all()  # what was loading fails now, and can't start anything new after this loop
        time.sleep(0.02)
    leash.close_all()
    voice.stop()
    loading.clear()
    problems.clear()
    close_ears()


def close_ears():
    global listener
    if listener:
        listener.close()
        listener = None
    people.stop()


def key_held():
    """Are you holding the key to talk?"""
    return bool(listener) and presence.held()
