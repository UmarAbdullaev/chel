"""Runs the local AI and gets its answers as JSON."""

import ctypes
import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

import feelings
import leash
import memory

MIMVOX = r"C:\Workspace\Projects\mimvox\data\runtime"
LLAMA = MIMVOX + r"\llama\llama-server.exe"
CUDA = MIMVOX + r"\engine\.venv\Lib\site-packages\torch\lib"  # NVIDIA files, needed to use the video card
MODEL = Path(__file__).parent / "models" / "Qwen3.5-4B-heretic.i1-Q4_K_M.gguf"  # the original: Qwen3.5-4B-Q4_K_M.gguf
PORT = 8777
URL = f"http://127.0.0.1:{PORT}"
REMEMBER = 60  # when the chat has this many messages, the older half is forgotten
ROOM = 15000  # the same when it has this many letters, so it always fits in the AI's 8192 tokens

# Against getting stuck on a word, like "the wall" in every answer.
FRESH = 1.2  # how much she avoids words that were just used. 0 = not at all. Lower it if she gets too random
FRESH_FOR = 600  # how far back that looks, in tokens (pieces of words). Your messages and the hidden notes count too

EMOTIONS = ["neutral", "happy", "playful", "sarcastic", "sad", "angry", "surprised"]
PACES = ["slow", "normal", "fast"]  # voice.py says how fast each one is

PROMPT = f"""You are Chel, a personal assistant: useful, quick and playful.
Your words are spoken aloud, so use 1-3 short sentences, with no emojis, lists or *actions*.
If you don't know something, say so.
You can only talk for now. You can't open apps or websites, or do anything on the computer, so don't offer to.

Answer in JSON:
"emotion": how you say it, one of {", ".join(EMOTIONS)}
"pace": how fast you speak, "slow", "normal" or "fast", normally "normal"
"say": the words you speak"""

# The server only lets the AI write JSON that fits this.
SCHEMA = {
    "type": "object",
    "properties": {
        "emotion": {"enum": EMOTIONS},
        "pace": {"enum": PACES},
        "say": {"type": "string"},
    },
    "required": ["emotion", "pace", "say"],
    "additionalProperties": False,
}

history = []  # it is kept while she sleeps, and saved by memory.py
known = ""  # the facts about you that are in her instructions now, see learn()


def load():
    """Remember the chat from before she was closed."""
    history[:] = memory.load()


def learn():
    """Put the newest facts in her instructions.

    After that the AI has to reread the whole chat. So this is only done when it has to do that anyway,
    or when you changed the facts yourself."""
    global known
    memory.edited = False
    known = memory.known()


def start():
    """Start the AI server and wait until the model is loaded."""
    server = leash.start(
        [LLAMA, "-m", str(MODEL), "--port", str(PORT), "-c", "8192", "-np", "1",
         "-lm", "none",  # do not keep a copy of the model in RAM, the video card has it
         "--reasoning", "off", "--no-ui", "--offline"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        flags=subprocess.CREATE_NO_WINDOW,
        env={**os.environ, "PATH": CUDA + os.pathsep + os.environ["PATH"]},
    )
    while server.poll() is None:
        try:
            urllib.request.urlopen(URL + "/health", timeout=2)
            break
        except OSError:
            time.sleep(0.3)
    else:
        raise RuntimeError("the AI server could not start")
    # The voice goes first on the video card (0 is the lowest priority). Otherwise the AI slows it down while writing.
    # Windows only accepts this once the model is loaded.
    ctypes.windll.gdi32.D3DKMTSetProcessSchedulingPriorityClass(ctypes.c_void_p(int(server._handle)), 0)
    learn()
    # Makes the AI read its instructions and the chat now, so the first answer is not slow.
    with write([*history, {"role": "user", "content": "Hi"}], max_tokens=1) as response:
        response.read()


def write(messages, max_tokens=400, without=()):
    """Make the AI write the next answer. It comes word by word. without: emotions she can't have now."""
    emotion = {"enum": [one for one in EMOTIONS if one not in without]}
    schema = {**SCHEMA, "properties": {**SCHEMA["properties"], "emotion": emotion}}
    body = {
        "messages": [{"role": "system", "content": PROMPT + known}, *messages],
        "response_format": {"type": "json_schema", "json_schema": {"name": "reply", "schema": schema}},
        "temperature": 0.7,
        "top_p": 0.8,
        "top_k": 20,
        "presence_penalty": FRESH,
        "repeat_last_n": FRESH_FOR,
        "max_tokens": max_tokens,
        "stream": True,
    }
    return send(body)


def send(body, **more):
    return urllib.request.urlopen(urllib.request.Request(
        URL + "/v1/chat/completions",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    ), **more)


def judge(before, text):
    """Ask the AI how you treated her with this message. before: what she had said. Returns one of feelings.LABELS and how strong it was."""
    before = f'Chel said: "{before}"\n' if before else ""
    schema = {
        "type": "object",
        "properties": {"label": {"enum": feelings.LABELS}, "level": {"enum": feelings.STRENGTHS}},
        "required": ["label", "level"],
        "additionalProperties": False,
    }
    answer = question(feelings.QUESTION, f'{before}The user said: "{text}"', schema)
    return answer["label"], answer["level"]


def question(rules, text, schema):
    """Ask the AI something hidden, that has nothing to do with the chat. Returns its answer, which fits the schema."""
    with send({
        "messages": [{"role": "system", "content": rules}, {"role": "user", "content": text}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}},
        "temperature": 0,
        "max_tokens": 200,
    }, timeout=10) as response:
        return json.loads(json.load(response)["choices"][0]["message"]["content"])


def last_words():
    """What she said last, or "" if she said nothing yet."""
    answers = [message["content"] for message in history if message["role"] == "assistant"]
    return json.loads(answers[-1])["say"] if answers else ""


def forget():
    """Forget the older half of the chat when it gets too long.

    The AI only reads what changed since last time. Forgetting a little every time would make it
    reread the whole chat for every answer, so a lot is forgotten at once, but rarely."""
    if len(history) >= REMEMBER or sum(len(message["content"]) for message in history) > ROOM:
        del history[:len(history) // 4 * 2]  # an even number, so it still starts with the user
        learn()


def readable(answer):
    """Get the emotion, the pace and the words from the JSON written so far."""
    emotion = re.search(r'"emotion":\s*"(\w+)"', answer)
    pace = re.search(r'"pace":\s*"(\w+)"', answer)
    say = re.search(r'"say":\s*"((?:[^"\\]|\\u[0-9a-fA-F]{4}|\\[^u])*)', answer)
    if not emotion or not pace or not say:
        return "", "", ""
    return emotion[1], pace[1], json.loads(f'"{say[1]}"')


def hear(text):
    """Remember what you said."""
    if history and history[-1]["role"] == "user":  # you went on before she said anything
        text = history.pop()["content"] + "\n" + text
    forget()
    history.append({"role": "user", "content": text})
    memory.save_chat(history)


def ask(text, show, more=""):
    """Send a message and return {"emotion": ..., "pace": ..., "say": ...}, or None if the answer was too long.

    more: what else she should know for this message.
    The AI writes word by word. Each time, show() gets the emotion, the pace and all the words so far."""
    if memory.edited:
        learn()
    hear(feelings.note(text, more))
    answer = ""
    with write(history, without=feelings.level()[1]) as response:
        for line in response:
            if not line.startswith(b"data: {"):
                continue
            for choice in json.loads(line[6:])["choices"]:
                answer += choice["delta"].get("content") or ""
            emotion, pace, say = readable(answer)
            if say:
                show(emotion, pace, say)
    try:
        result = json.loads(answer)
    except json.JSONDecodeError:  # the answer was too long and got cut off
        history.pop()
        memory.save_chat(history)
        return None
    history.append({"role": "assistant", "content": answer})
    memory.save_chat(history)
    return result


def cut_off(emotion, pace, said):
    """You interrupted her, so she only remembers the words she really said."""
    if history[-1]["role"] == "assistant":
        history.pop()
    if said:
        answer = {"emotion": emotion, "pace": pace, "say": said + "..."}
        history.append({"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)})
    memory.save_chat(history)
