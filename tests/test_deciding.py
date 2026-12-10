"""How well a model decides what Chel has to do, on 110 messages with the chat before them (tests/deciding_cases.py).

The setups:
  chel         her real code (actions.pick), the way chel.py calls it
  questions    her questions before 10 December: what to do, then yes or no for each action
  json         the same questions written as JSON
  tools        the model's own tool-calling format alone, as her code uses it (actions.TOOLS and actions.DECIDE)
  tools+check  tool-calling, then the old yes or no for each action
  tools+json   tool-calling, with the instruction written as JSON

Usage: .venv/Scripts/python.exe tests/test_deciding.py <model file in models/> <name> [setups...]
It starts its own AI server for the model and stops it at the end. The results are saved in models/deciding-test (not in git),
and models/deciding-test/progress.json shows how far it is."""
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

CHEL = Path(__file__).parents[1]
sys.path.insert(0, str(CHEL / "code"))
import actions  # noqa: E402
import brain  # noqa: E402
from deciding_cases import CASES  # noqa: E402

PORT = 8790
URL = f"http://127.0.0.1:{PORT}"
HERE = CHEL / "models" / "deciding-test"
HERE.mkdir(parents=True, exist_ok=True)
brain.URL = URL  # her real code asks this server
SAMPLING = {"temperature": 0}  # like Chel's hidden questions


# ---------- the AI server ----------

def start(model):
    log = open(HERE / f"server-{Path(model).stem}.log", "wb")
    server = subprocess.Popen([str(CHEL / "models/llama/llama-server.exe"), "-m", str(CHEL / "models" / model), "--port", str(PORT),
                               "-c", "8192", "-np", "1", "-lm", "none", "--cache-ram", "1024", "--reasoning", "off", "--jinja",
                               "--no-ui", "--offline"], stdout=log, stderr=log, creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(600):
        try:
            urllib.request.urlopen(URL + "/health", timeout=2)
            return server
        except OSError:
            if server.poll() is not None:
                raise RuntimeError("the server stopped while loading")
            time.sleep(0.5)
    raise RuntimeError("the server didn't start")


def post(body):
    req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["choices"][0]["message"]


def ask(rules, text, schema, tokens=200):
    body = {"messages": [{"role": "system", "content": rules}, {"role": "user", "content": text}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}},
            "max_tokens": tokens, **SAMPLING}
    return json.loads(post(body)["content"])


# ---------- the chat before the message, as Chel writes it ----------

def earlier_text(chat):
    return "".join(f'The user said: "{words}"\n' if who == "user" else f'Chel said: "{words}"\n' for who, words in chat)


def said_text(chat, message):
    last = next((words for who, words in reversed(chat) if who == "chel"), "")
    return (f'Chel said: "{last}"\n' if last else "") + f'The user said: "{message}"'


# ---------- the setups ----------

def chel_way(chat, message):
    """Her real code, the way chel.py calls it."""
    turns = [("user" if who == "user" else "assistant", words) for who, words in chat]
    before = next((words for who, words in reversed(chat) if who == "chel"), "")
    some = actions.pick(before, message, brain.question, brain.call, "", earlier_text(chat), turns)
    return [(one["action"], one["what"]) for one in some]


# Her questions before 10 December: what to do, then yes or no for each action.
CHOICES = ["talk", "open", "lookup", "volume", "media", "timer", "change", "remind", "cancel", "lock", "doze", "other"]
QUESTIONS = ("""What does Chel, the assistant on the user's laptop, have to do for their last message? The earlier messages are only context. Pick an action only if they clearly want it done.

talk: nothing to do, she only answers or talks with them. Most messages are this.
open: open an app, website or folder. what: its name.
lookup: find something out on the web, like news, things that change, or exact facts she may not know, or when they ask for the web. what: what to find out.
volume: what: "up", "down", "mute", "unmute" or 0-100.
media: the music or video. what: "play", "pause", "next" or "previous".
timer: a timer or an alarm, also to wake them up. what: how long, or what time.
change: change the timer or alarm that runs, like "make it 20 seconds", not one more. what: the new time.
remind: remind them of something to do, also "don't let me forget". what: of what. when: when.
cancel: stop or cancel a timer, alarm or reminder, also "never mind the alarm". what: which one.
lock: lock the laptop.
doze: she goes to sleep or rests.
other: anything else they want done.""", """Chel, the assistant on the user's laptop, could {}. Read the user's last message. Answer yes or no:
wants: Does the user ask Chel to do that now or later?""")
SAYS = {"open": 'open "{}"', "lookup": 'look up "{}" on the web', "volume": "change the volume ({})", "media": "{} the music or video",
        "timer": "start a timer or alarm ({})", "remind": 'remind them of "{}"', "cancel": 'cancel "{}"', "change": 'change the timer or alarm to "{}"', "lock": "lock the laptop",
        "doze": "go to sleep", "other": 'do this: "{}"'}
JSON_QUESTIONS = (json.dumps({
    "role": "system",
    "task": "Decide what Chel, the assistant on the user's laptop, has to do for the user's last message. The earlier messages are only context. Pick an action only if they clearly want it done.",
    "actions": {
        "talk": {"means": "nothing to do, she only answers or talks with them. Most messages are this."},
        "open": {"means": "open an app, website or folder", "what": "its name"},
        "lookup": {"means": "find something out on the web, like news, things that change, or exact facts she may not know, or when they ask for the web", "what": "what to find out"},
        "volume": {"means": "change how loud the laptop is", "what": "up, down, mute, unmute or 0-100"},
        "media": {"means": "the music or video", "what": "play, pause, next or previous"},
        "timer": {"means": "a timer or an alarm, also to wake them up", "what": "how long, or what time"},
        "change": {"means": "change the timer or alarm that runs, not one more", "what": "the new time"},
        "remind": {"means": "remind them of something to do, also \"don't let me forget\"", "what": "of what", "when": "when"},
        "cancel": {"means": "stop or cancel a timer, alarm or reminder", "what": "which one"},
        "lock": {"means": "lock the laptop"},
        "doze": {"means": "she goes to sleep or rests"},
        "other": {"means": "anything else they want done"}}}, indent=1),
    json.dumps({"role": "system", "task": "Chel, the assistant on the user's laptop, could <<X>>. Read the user's last message.",
                "answer": {"wants": "yes or no: does the user ask Chel to do that now or later?"}}
               ).replace("{", "{{").replace("}", "}}").replace("<<X>>", "{}"))
questions = QUESTIONS


def wants(action, what, chat, message):
    yes_no = actions.memory.shape(wants={"enum": ["yes", "no"]})
    return ask(questions[1].format(SAYS[action].format(what)), said_text(chat, message), yes_no)["wants"] == "yes"


def questions_way(chat, message):
    talk = f'Earlier in the chat:\n{earlier_text(chat)}\nThe user said: "{message}"' if chat else said_text(chat, message)
    one = actions.memory.shape(action={"enum": CHOICES}, what={"type": "string", "maxLength": 100}, when={"type": "string", "maxLength": 60})
    some = ask(questions[0], talk, actions.memory.shape(actions={"type": "array", "minItems": 1, "maxItems": 3, "items": one}))["actions"]
    return [(one["action"], one["what"]) for one in some if one["action"] != "talk" and wants(one["action"], one["what"], chat, message)]


JSON_DECIDE = json.dumps({
    "you are": "Chel, the assistant on the user's laptop",
    "rule": "Call a tool only when the user clearly wants that done now or later.",
    "no tool for": ["chat", "questions she can answer herself", "jokes", "songs", "feelings", "when they only talk about something"],
    "then": "just answer"}, indent=1)
decide = actions.DECIDE


def tools_way(chat, message):
    """The tool format alone, without anything her code does around it."""
    messages = [{"role": "system", "content": decide}]
    messages += [{"role": "user" if who == "user" else "assistant", "content": words} for who, words in chat]
    messages.append({"role": "user", "content": message})
    got = post({"messages": messages, "tools": actions.TOOLS, "max_tokens": 200, **SAMPLING})
    found = []
    for call in got.get("tool_calls") or []:
        args = call["function"].get("arguments") or "{}"
        try:
            args = json.loads(args) if isinstance(args, str) else args
        except ValueError:
            args = {}
        found.append((call["function"]["name"], str(args.get("what", ""))))
    return found


def tools_checked(chat, message):
    return [(action, what) for action, what in tools_way(chat, message) if action not in SAYS or wants(action, what, chat, message)]


# ---------- scoring ----------

def judge(got, right):
    """right, unasked (did something nobody asked for), missed (did nothing though they asked), wrong (did something else)"""
    got_key = "+".join(sorted(action for action, _ in got)) or "talk"
    if got_key in ["+".join(sorted(one.split("+"))) for one in right]:
        return "right"
    if got_key == "talk":
        return "missed"
    if "talk" in right:
        return "unasked"
    return "wrong"


PROGRESS = HERE / "progress.json"
finished_lines = []


def report(title, bars, done=False):
    """For progress_view.ps1: finished lines, and a bar for each thing that is running."""
    PROGRESS.write_text(json.dumps({"title": title, "lines": finished_lines, "bars": bars, "done": done}), encoding="utf-8")


def run(name, setup, how, at=0, setups=1):
    global questions, decide
    questions = JSON_QUESTIONS if setup == "json" else QUESTIONS
    decide = JSON_DECIDE if setup == "tools+json" else actions.DECIDE
    rows, began = [], time.perf_counter()
    for chat, message, right in CASES:
        start_one = time.perf_counter()
        try:
            got = how(chat, message)
        except Exception as error:  # a broken answer counts as wrong
            got = [("ERROR", repr(error)[:100])]
        rows.append({"message": message, "right": right, "got": got, "verdict": judge(got, right), "seconds": round(time.perf_counter() - start_one, 2)})
        so_far = sum(row["verdict"] == "right" for row in rows)
        report(f"Test on {name}", [
            {"label": f"{setup} ({so_far}/{len(rows)} right so far)", "done": len(rows), "total": len(CASES)},
            {"label": f"all setups ({at + 1} of {setups})", "done": at * len(CASES) + len(rows), "total": setups * len(CASES)}])
    took = time.perf_counter() - began
    counts = {kind: sum(row["verdict"] == kind for row in rows) for kind in ("right", "unasked", "missed", "wrong")}
    line = (f"{name:10} {setup:12} right {counts['right']:3}/{len(rows)}  unasked {counts['unasked']:2}  missed {counts['missed']:2}  "
            f"wrong {counts['wrong']:2}  {took / len(rows):.2f}s a message")
    print(line, flush=True)
    finished_lines.append(line)
    return {"model": name, "setup": setup, "counts": counts, "seconds": round(took / len(rows), 3), "rows": rows}


SETUPS = {"chel": chel_way, "questions": questions_way, "json": questions_way, "tools": tools_way, "tools+check": tools_checked,
          "tools+json": tools_way}



def show_prompt(model):
    """What the model really reads in the tool format, from the server's own chat template."""
    server = start(model)
    try:
        body = {"messages": [{"role": "system", "content": actions.DECIDE}, {"role": "user", "content": "Open Telegram."}], "tools": actions.TOOLS[:2]}
        req = urllib.request.Request(URL + "/apply-template", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            print(json.load(r)["prompt"])
    finally:
        server.kill()


if __name__ == "__main__":
    model, name, *setups = sys.argv[1:]
    setups = setups or list(SETUPS)
    report(f"Test on {name}", [{"label": "loading the model", "done": 0, "total": 1}])
    server = start(model)
    try:
        ask("Say hi.", "Hi", {"type": "object", "properties": {"hi": {"type": "string"}}, "required": ["hi"]})  # warm up
        results = [run(name, setup, SETUPS[setup], at, len(setups)) for at, setup in enumerate(setups)]
    finally:
        server.kill()
    report(f"Test on {name}: finished", [], done=True)
    (HERE / f"results-{name}.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
