"""Runs the local AI and gets its answers as JSON."""

import ctypes
import json
import os
import re
import subprocess
import time
import urllib.request

import actions
import feelings
import leash
import log
import memory
import parts
import personality
import settings

PORT = 8777
URL = f"http://127.0.0.1:{PORT}"
REMEMBER = 60  # when the chat has this many messages, the older half is forgotten
ROOM = 15000  # the same when it has this many letters, so it always fits in the AI's 8192 tokens
LIGHT_ROOM = 4000  # the processor reads slowly, so there the AI only gets this many letters of the chat. Nothing is forgotten
# The AI server keeps what it has read in RAM, so it doesn't have to read it again. Without a limit that can grow to 8 GB.
# With only 512 MB, a long chat didn't fit next to the hidden questions, and she read all of it again for each answer.
# With 1 GB, the big questions about web pages pushed her chat out, so after a lookup she read all of it again (about 1 s).
KEEP = ["--cache-ram", "2048", "-ctxcp", "2"]  # MB for other chats and questions, and how many places in each it can go back to
PATIENCE, LIGHT_PATIENCE = 10, 90  # seconds she waits for the answer to a hidden question, on the video card and on the processor

# Against getting stuck on a word, like "the wall" in every answer.
FRESH = 1.2  # how much she avoids words that were just used. 0 = not at all. Lower it if she gets too random
FRESH_FOR = 600  # how far back that looks, in tokens (pieces of words). Your messages and the hidden notes count too

EMOTIONS = ["neutral", "happy", "playful", "sarcastic", "sad", "angry", "surprised"]
PACES = ["slow", "normal", "fast"]  # voice.py says how fast each one is

# The first line is above this, see personality.py.
PROMPT = f"""Your words are spoken aloud, so use 1-3 short sentences, with no emojis, lists or *actions*.
If you don't know something, say so.
On the computer you can only open apps, websites and folders, search the web, change the volume, pause or skip music, and lock it. You can't see the screen or do anything else, so don't offer to.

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

chats = {}  # name: their chats, as personality: chat. They are kept while she sleeps, and saved by memory.py
told = {}  # name: the facts about them that are in her instructions, see learn()
person, run = "", 0.0  # who she is talking to, and which time that is, see people.py
being = personality.NORMAL  # who she is in this chat
history = []  # the chat with them
since = 0  # the place in it where this time started
on_card = True  # does the AI run on the video card?


def load():
    """Remember the chats from before she was closed."""
    chats.update(memory.load())
    turn_to(settings.values["owner"])


def turn_to(name, when=0.0):
    """Someone is talking to her, or you picked another personality. Everyone has their own chat with each of them.

    The AI keeps the chats it has read, so this only takes about a second the first time."""
    global person, run, being, history, since
    if (name, when, personality.chosen()) != (person, run, being):
        same = (name, when) == (person, run)
        person, run, being = name, when, personality.chosen()
        history = chats.setdefault(name, {}).setdefault(being, [])
        since = start_of_run(history) if same else len(history) // 2 * 2  # an even number, so it starts with the user
        if name not in told:
            learn()


def start_of_run(chat):
    """The place in this chat where this time started."""
    return next((at for at, one in enumerate(chat) if run and one["role"] == "user" and one.get("at", 0) >= run), len(chat) // 2 * 2)


def move(before, name, everything):
    """Give the chat with one person to another one: all of it, or only what was said this time."""
    global since
    for who, chat in chats.setdefault(before, {}).items():
        moved = chat[0 if everything else since if chat is history else start_of_run(chat):]
        del chat[len(chat) - len(moved):]
        if not everything:  # the hidden notes can say something about the other person
            moved = [{**one, "content": "\n".join(line for line in one["content"].split("\n") if not line.startswith(feelings.NOTE))}
                     for one in moved]
        there = chats.setdefault(name, {}).setdefault(who, [])
        there[:] = in_order(there + moved)
    if name == person:
        since = start_of_run(history)
    told.pop(name, None)
    if everything:
        forget_person(before)
    memory.save_chats(chats)


def in_order(messages):
    """Put two chats together in the order they were said. An answer stays with its message."""
    turns = []
    for one in messages:
        if one["role"] == "user":
            turns.append([one])
        else:
            turns[-1].append(one)
    chat = []
    for turn in sorted(turns, key=lambda turn: turn[0].get("at", 0)):
        if chat and chat[-1]["role"] == "user":  # she never answered that
            turn[0] = {**turn[0], "content": chat.pop()["content"] + "\n" + turn[0]["content"]}
        chat += turn
    return chat


def forget_person(name):
    chats.pop(name, None)
    told.pop(name, None)


def learn():
    """Put the newest facts in her instructions.

    After that the AI has to reread the whole chat. So this is only done when it has to do that anyway,
    or when you changed the facts yourself."""
    told[person] = memory.known(person)


def start():
    """Start the AI server you picked and wait until the model is loaded."""
    global on_card
    ais, runners = parts.ais(), parts.runners()
    if not ais or not runners:
        raise RuntimeError("my AI is missing. Get it in the components window")
    runner, path = parts.pick("runner", runners), os.environ["PATH"]
    if runner == "mimvox":  # the NVIDIA files it needs are also in there
        path = str(parts.mimvox()["python"].parents[1] / "Lib" / "site-packages" / "torch" / "lib") + os.pathsep + path
    on_card = parts.on_card()
    # On the video card, don't keep a copy of the model in RAM.
    where = ["-lm", "none"] if on_card else ["--device", "none"]
    with open(log.path("ai"), "ab") as output:
        server = leash.start(
            [str(runners[runner][1]), "-m", str(ais[parts.pick("ai", ais)][1]), "--port", str(PORT), "-c", "8192", "-np", "1",
             *where, *KEEP, "--reasoning", "off", "--jinja", "--no-ui", "--offline"],  # jinja: the model's own chat format, for call()
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=output,
            flags=subprocess.CREATE_NO_WINDOW,
            env={**os.environ, "PATH": path},
        )
    while server.poll() is None:
        try:
            urllib.request.urlopen(URL + "/health", timeout=2)
            break
        except OSError:
            time.sleep(0.3)
    else:
        raise RuntimeError(f"the AI server could not start. {log.path('ai')} says why")
    # The voice goes first on the video card (0 is the lowest priority). Otherwise the AI slows it down while writing.
    # Windows only accepts this once the model is loaded.
    if on_card:
        ctypes.windll.gdi32.D3DKMTSetProcessSchedulingPriorityClass(ctypes.c_void_p(int(server._handle)), 0)
    told.clear()
    learn()
    read()
    if not on_card:  # the processor reads slowly, so it reads the question for your first message now too
        call(actions.DECIDE, [("user", "Hi")], actions.TOOLS, 1)


def read():
    """Make the AI read its instructions and the chat now, so the first answer is not slow."""
    with write([*history, {"role": "user", "content": "Hi"}], max_tokens=1) as response:
        response.read()


def recent(messages):
    """The newest part of the chat, for a slow AI. A lot is left out at once, so it doesn't have to reread it every time, see forget()."""
    start = letters = 0
    for at, one in enumerate(messages):
        letters += len(one["content"])
        if letters > LIGHT_ROOM and one["role"] == "user":
            while start < at and (letters > LIGHT_ROOM / 2 or messages[start]["role"] != "user"):
                letters -= len(messages[start]["content"])
                start += 1
    return messages[start:]


def write(messages, max_tokens=400, without=(), exactly=""):
    """Make the AI write the next answer. It comes word by word. without: emotions she can't have now. exactly: see ask()."""
    if person not in told:
        learn()
    messages = [{"role": one["role"], "content": one["content"]} for one in (messages if on_card else recent(messages))]  # without the time
    emotion = {"enum": [one for one in EMOTIONS if one not in without]}
    schema = {**SCHEMA, "properties": {**SCHEMA["properties"], "emotion": emotion}}
    if exactly:
        schema["properties"]["say"] = {"const": exactly}
    system = personality.line(being) + "\n" + PROMPT + told.get(person, "")
    log.write(f"her instructions: {log.once(system)}\nwith {len(messages)} messages, the last one: {messages[-1]['content']}")
    body = {
        "messages": [{"role": "system", "content": system}, *messages],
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


def question(rules, text, schema, tokens=200):
    """Ask the AI something hidden, that has nothing to do with the chat. Returns its answer, which fits the schema.

    The questions are written for Chel, so they get the name of who she is now."""
    rules, text = rules.replace("Chel", being), re.sub("^Chel said", f"{being} said", text)
    began = time.perf_counter()
    with send({
        "messages": [{"role": "system", "content": rules}, {"role": "user", "content": text}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}},
        "temperature": 0,
        "max_tokens": tokens,
    }, timeout=(PATIENCE if on_card else LIGHT_PATIENCE) * tokens / 200) as response:
        answer = json.load(response)["choices"][0]["message"]["content"]
    log.write(f"hidden question: {log.once(rules)}\n{text}\n-> {answer} | {time.perf_counter() - began:.2f}s")
    return json.loads(answer)


def call(rules, turns, tools, tokens=200):
    """Ask the AI something hidden in its own tool-calling format. turns: the chat as (role, words), role "user" or "assistant".
    Returns the tools it calls, as [(name, {what it filled in})]. An empty list: it calls none."""
    rules, messages = rules.replace("Chel", being), []
    for role, words in turns:
        if messages and messages[-1]["role"] == role:  # some chat formats only allow turns one after the other
            messages[-1]["content"] += "\n" + words
        elif messages or role == "user":
            messages.append({"role": role, "content": words})
    began = time.perf_counter()
    with send({"messages": [{"role": "system", "content": rules}, *messages], "tools": tools, "temperature": 0, "max_tokens": tokens},
              timeout=PATIENCE if on_card else LIGHT_PATIENCE) as response:
        answer = json.load(response)["choices"][0]["message"]
    calls = []
    for one in answer.get("tool_calls") or []:
        needs = one["function"].get("arguments") or {}
        if isinstance(needs, str):
            try:
                needs = json.loads(needs)
            except ValueError:
                needs = {}
        calls.append((one["function"]["name"], needs if isinstance(needs, dict) else {}))
    log.write(f"hidden question with tools: {log.once(rules)}\n{messages[-1]['content'] if messages else ''}\n"
              f"-> {calls or 'no tool'} | {time.perf_counter() - began:.2f}s")
    return calls


NOTE = re.compile(re.escape(feelings.NOTE) + r".*?\)\n", re.DOTALL)  # the hidden note in front of a message, see feelings.note()


def turns(messages=4):
    """The last messages of this chat as (role, words), for hidden questions that need to know what "it" is. Without the hidden notes.

    Only from this time: with "Go to sleep." from before she was started, the 2B put her to sleep for "Good, thank you"."""
    return [("user", NOTE.sub("", one["content"])) if one["role"] == "user" else ("assistant", json.loads(one["content"])["say"])
            for one in history[max(since, len(history) - messages):]]


def lately(messages=4):
    """The same as text."""
    return "".join(f'The user said: "{words}"\n' if role == "user" else f'{being} said: "{words}"\n' for role, words in turns(messages))


def last_words():
    """What she said last, or "" if she said nothing yet."""
    answers = [message["content"] for message in history if message["role"] == "assistant"]
    return json.loads(answers[-1])["say"] if answers else ""


def forget():
    """Forget the older half of the chat when it gets too long.

    The AI only reads what changed since last time. Forgetting a little every time would make it
    reread the whole chat for every answer, so a lot is forgotten at once, but rarely."""
    global since
    if len(history) >= REMEMBER or sum(len(message["content"]) for message in history) > ROOM:
        half = len(history) // 4 * 2  # an even number, so it still starts with the user
        del history[:half]
        since = max(0, since - half)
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
    history.append({"role": "user", "content": text, "at": time.time()})
    memory.save_chats(chats)


def ask(text, show, more="", exactly="", careful=None):
    """Send a message and return {"emotion": ..., "pace": ..., "say": ...}, or None if the answer was too long.

    more: what else she should know for this message. exactly: the words she has to say, so the AI only picks how.
    The AI writes word by word. Each time, show() gets the emotion, the pace and all the words so far.
    careful: (check, plainly). Then she only speaks when the answer is done and check(words, the chat and what she knows about you) is fine.
    She tries again a few times, and after that she says plainly."""
    if memory.edited:
        memory.edited = False
        told.clear()
        learn()
    hear(feelings.note(text, more, person))
    if careful:
        return ask_carefully(show, *careful, exactly)
    answer, began = "", time.perf_counter()
    try:
        with write(history, without=feelings.level()[1], exactly=exactly) as response:
            for line in response:
                if not line.startswith(b"data: {"):
                    continue
                for choice in json.loads(line[6:])["choices"]:
                    answer += choice["delta"].get("content") or ""
                emotion, pace, say = readable(answer)
                if say:
                    show(emotion, pace, say)
    finally:  # also if you interrupted her
        log.write(f"the AI wrote: {answer} | {time.perf_counter() - began:.2f}s")
    return keep(answer)


TRIES = 3  # how often she tries to answer without making something up, see ask_carefully()


def ask_carefully(show, check, plainly, exactly):
    """check(words, the chat and what she knows about you) returns what is wrong, or "". She is told that for her next try,
    only for that try: it isn't kept in the chat."""
    messages = history
    for at in range(TRIES + 1):
        answer, began = "", time.perf_counter()
        with write(messages, without=feelings.level()[1], exactly=plainly if at == TRIES else exactly) as response:
            for line in response:
                if line.startswith(b"data: {"):
                    for choice in json.loads(line[6:])["choices"]:
                        answer += choice["delta"].get("content") or ""
        log.write(f"the AI wrote: {answer} | {time.perf_counter() - began:.2f}s")
        emotion, pace, say = readable(answer)
        wrong = check(say, "\n".join(one["content"] for one in history) + told.get(person, "")) if say and at < TRIES else ""
        if say and not wrong:
            show(emotion, pace, say)
            break
        if wrong:
            messages = [*history[:-1], {**history[-1], "content": history[-1]["content"] + f"\n({wrong})"}]
    return keep(answer)


def keep(answer):
    """Remember her answer, if it was whole."""
    try:
        result = json.loads(answer)
    except json.JSONDecodeError:  # the answer was too long and got cut off
        history.pop()
        memory.save_chats(chats)
        return None
    history.append({"role": "assistant", "content": answer})
    memory.save_chats(chats)
    return result


def cut_off(emotion, pace, said):
    """You interrupted her, so she only remembers the words she really said."""
    if history[-1]["role"] == "assistant":
        history.pop()
    if said:
        answer = {"emotion": emotion, "pace": pace, "say": said + "..."}
        history.append({"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)})
    memory.save_chats(chats)
