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


def say(text):
    """Speak the text and wait until it ends. Returns what went wrong, or None.

    Mimvox makes the speech in pieces. Each one is played as soon as it is ready, so she starts sooner."""
    try:
        with urllib.request.urlopen(URL + "/events", timeout=60) as events:
            job = call("tts.generate", voice_id=VOICE, text=text, quality="fast")["job"]
            for line in events:
                if not line.startswith(b"data:"):
                    continue
                event = json.loads(line[5:])
                if event.get("job") != job:
                    continue
                data = event["data"]
                if event["event"] == "tts.chunk":
                    winsound.PlaySound(data["path"], winsound.SND_FILENAME | winsound.SND_NODEFAULT)
                elif event["event"] == "tts.error":
                    return data["message"]
                elif event["event"] == "tts.done":
                    call("outputs.delete", path=data["path"])  # don't fill up Mimvox's results
                    return None
        return "Mimvox stopped in the middle."
    except urllib.error.HTTPError as error:
        return f"Mimvox said no: {error.read().decode(errors='replace')}"
    except OSError:
        return "can't reach Mimvox. Open it and turn on the API in Settings."
    except RuntimeError:
        return "the sound could not be played."
