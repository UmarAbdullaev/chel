"""Runs the local AI and gets its answers as JSON."""

import atexit
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

MIMVOX = r"C:\Workspace\Projects\mimvox\data\runtime"
LLAMA = MIMVOX + r"\llama\llama-server.exe"
CUDA = MIMVOX + r"\engine\.venv\Lib\site-packages\torch\lib"  # NVIDIA files, needed to use the video card
MODEL = Path(__file__).parent / "models" / "Qwen3.5-4B-Q4_K_M.gguf"
PORT = 8777
URL = f"http://127.0.0.1:{PORT}"
REMEMBER = 20  # how many past messages the AI sees

EMOTIONS = ["neutral", "happy", "playful", "sarcastic", "sad", "angry", "surprised"]

PROMPT = f"""You are Chel, a personal assistant like Jarvis: useful, quick and playful.
Do exactly what the user asks. Your words are spoken aloud, so use 1-3 short sentences,
with no emojis, lists or *actions*. If you don't know something, say so.
You can only talk for now. You can't open apps or websites, or do anything on the computer.

Answer in JSON:
"emotion": how you say it, one of {", ".join(EMOTIONS)}
"say": the words you speak"""

# The server only lets the AI write JSON that fits this.
SCHEMA = {
    "type": "object",
    "properties": {
        "emotion": {"enum": EMOTIONS},
        "say": {"type": "string"},
    },
    "required": ["emotion", "say"],
    "additionalProperties": False,
}

history = []


def start():
    """Start the AI server and wait until the model is loaded."""
    server = subprocess.Popen(
        [LLAMA, "-m", str(MODEL), "--port", str(PORT), "-c", "8192", "-np", "1",
         "--reasoning", "off", "--no-ui", "--offline"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env={**os.environ, "PATH": CUDA + os.pathsep + os.environ["PATH"]},
    )
    atexit.register(server.wait)  # these run in reverse order: kill, then wait
    atexit.register(server.kill)
    while server.poll() is None:
        try:
            urllib.request.urlopen(URL + "/health", timeout=2)
            return
        except OSError:
            time.sleep(0.3)
    raise SystemExit("The AI server could not start.")


def ask(text):
    """Send a message and return {"emotion": ..., "say": ...}."""
    history.append({"role": "user", "content": text})
    body = {
        "messages": [{"role": "system", "content": PROMPT}, *history[-REMEMBER - 1:]],
        "response_format": {"type": "json_schema", "json_schema": {"name": "reply", "schema": SCHEMA}},
        "temperature": 0.7,
        "top_p": 0.8,
        "top_k": 20,
        "max_tokens": 400,
    }
    request = urllib.request.Request(
        URL + "/v1/chat/completions",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request) as response:
        answer = json.load(response)["choices"][0]["message"]["content"]
    try:
        result = json.loads(answer)
    except json.JSONDecodeError:  # the answer was too long and got cut off
        history.pop()
        return {"emotion": "neutral", "say": "Sorry, I rambled too long. Ask me again?"}
    history.append({"role": "assistant", "content": answer})
    return result
