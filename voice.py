"""Speaks with the Chel voice in Mimvox. Mimvox must be open, with its API turned on in Settings."""

import json
import urllib.error
import urllib.request
import winsound

URL = "http://127.0.0.1:8765"
VOICE = "chel-regular"  # the voice's id in Mimvox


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


def say(text, started):
    """Speak the text and wait until it ends. Returns what went wrong, or None.

    Mimvox makes the speech in pieces. Each one is played as soon as it is ready, so she starts sooner.
    started() is called right before the first one."""
    try:
        with urllib.request.urlopen(URL + "/events", timeout=60) as stream:
            job = call("tts.generate", voice_id=VOICE, text=text, quality="fast")["job"]
            for event in listen(stream):
                if event.get("job") != job:
                    continue
                data = event["data"]
                if event["event"] == "tts.chunk":
                    if data["index"] == 0:
                        started()
                    winsound.PlaySound(data["path"], winsound.SND_FILENAME | winsound.SND_NODEFAULT)
                elif event["event"] == "tts.error":
                    return data["message"]
                elif event["event"] == "tts.done":
                    call("outputs.delete", path=data["path"])  # don't fill up Mimvox's results
                    return None
        return "Mimvox stopped in the middle."
    except (OSError, RuntimeError) as error:
        return explain(error)
