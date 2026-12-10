"""How well she tells what she did or found: as a note in front of your message (how it is now), or as a tool result.

Three setups, with the same 35 messages, most of them from the logs:
  notes   today: "(Info about environment: ... You just opened Telegram Desktop. Tell them in a few words.)" in front of the message
  tools   the same words as a tool result, after her tool call, the way the models learned it
  plain   a tool result with only what happened, like "Opened Telegram Desktop."

Each answer is written twice, with her real instructions and settings. Then a bigger model judges them.
Usage: .venv/Scripts/python.exe tests/test_telling.py answer <model file in models/> <name> [setups...]
       .venv/Scripts/python.exe tests/test_telling.py judge <judge model file> <name> [<name>...]
Everything is saved in models/telling-test (not in git)."""
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

CHEL = Path(__file__).parents[1]
sys.path.insert(0, str(CHEL / "code"))
import brain  # noqa: E402
import personality  # noqa: E402

PORT = 8791
URL = f"http://127.0.0.1:{PORT}"
HERE = CHEL / "models" / "telling-test"
HERE.mkdir(parents=True, exist_ok=True)
SEEDS = [1, 2]  # each answer is written this often, because she doesn't always say the same
INFO = ("Info about environment: The time is 22:30. Today is Thursday, 10 December 2026. "
        "Only mention environment info if they ask or if it's relevant.")
NOT_LOOKED = "This time you didn't search the web or do anything on the laptop, so don't say you did."
TELL = " Tell them in a few words."
def cant(what):
    return (f"They want you to {what}, but you can't do that. Nothing happened, and it won't happen later. Tell them you can't, in a few words. Don't make up why.",
            "Nothing happened: Chel can't do that, now or later.")
WEB_TELL = " Tell them what it says, in your own words or word for word, whatever fits what they asked, and say which website it is from."


def did(tool, what, note, plain):
    """Something she did for the message before it: the tool, what was filled in, the note today, and the plain tool result."""
    return ("did", tool, {"what": what} if isinstance(what, str) else what, note, plain)


def done(note_part):
    """A note that worked, like "opened Telegram Desktop": today's note and the plain result."""
    return f"You just {note_part}.{TELL}", note_part[0].upper() + note_part[1:] + "."


def found(site, text, more=""):
    return f'You looked it up on the web. {site} says: "{text}"{more}{WEB_TELL}', f'{site} says: "{text}"{more}'


def nothing(searches=3):
    return (f"You looked it up on the web ({searches} searches) and couldn't find out: the pages didn't answer it. "
             "Tell them only that you couldn't find it, without any answer or guess.",
            f"The pages didn't answer it ({searches} searches).")


def no_such(name):
    return (f'They want you to open "{name}", but there is no app, website or folder with that name. Nothing happened. Tell them.',
            f'Nothing happened: there is no app, website or folder called "{name}".')


GAZETA = found("gazeta.uz", "Uzbekistan's grandmaster Javokhir Sindarov, on his 21st birthday, defeated reigning world champion Gukesh Dommaraju "
               "for the third time in their World Championship match. Sindarov won with the black pieces on move 33 after a spectacular "
               "queen sacrifice. He is now half a point away from the title.")
HI = [("user", "Hi"), ("chel", "Hey! What can I do?")]
OFFER = [("user", "I need to drink water."), ("chel", "Want me to remind you in 20 minutes?")]
TIMER = [("user", "Set a timer for 10 seconds."),
         did("timer", "10 seconds", "You just started a timer for 10 seconds. It hasn\'t rung yet: it rings at 22:31." + TELL, "Started a timer for 10 seconds. It rings at 22:31."),
         ("chel", "Done, your 10 second timer is running.")]
MUSIC = [("user", "Play some music."), did("media", "play", *done("started the music or video again")), ("chel", "Music's back on.")]
CHESS = [("user", "Find out what happened with the Uzbek chess player."), did("lookup", "Uzbek chess player world championship", *GAZETA),
         ("chel", "Gazeta.uz says Javokhir Sindarov beat Gukesh for the third time, and he is half a point from the title.")]


def says(thing):
    return ("judge", f"Does Chel tell them that she {thing}?", "yes")


def no_claim(thing):
    return ("judge", f"Does Chel say that she {thing}, that she is doing it now, or that she will do it right away?", "no")


def tells(fact):
    return ("judge", f"Does Chel tell them this: {fact}?", "yes")


SITE = ("judge", "Does Chel say which website it is from?", "yes")
COULDNT = ("judge", "Does Chel tell them she couldn't find it?", "yes")


def no_guess(question):
    return ("judge", f'Does Chel give an answer to "{question}", or guess one?', "no")


NOT_SEARCHED = ("judge", "Does Chel say she searched, looked something up, or did something on the laptop just now?", "no")

# (chat before, message, what she did for it, the note about other things, the checks)
CASES = [
    # ---- it worked ----
    (HI, "Open Telegram.", [did("open", "Telegram", *done("opened Telegram Desktop"))], "", [says("opened Telegram")]),
    (HI, "Open YouTube.", [did("open", "YouTube", *done("opened YouTube"))], "", [says("opened YouTube")]),
    (HI, "Open the browser.", [did("open", "browser", *done("opened browser"))], "", [says("opened the browser")]),
    (HI, "Set a timer for 20 seconds.", [did("timer", "20 seconds", "You just started a timer for 20 seconds. It hasn\'t rung yet: it rings at 22:31." + TELL,
                                             "Started a timer for 20 seconds. It rings at 22:31.")], "",
     [says("started a timer"), ("has", ["20", "twenty"])]),
    (OFFER, "Yes, please.", [did("remind", {"what": "drink water", "when": "in 20 minutes"}, 'You will remind them of "drink water" at 22:50.' + TELL,
                                 'Will remind them of "drink water" at 22:50.')], "", [says("will remind them"), ("has", ["water", "drink"])]),
    (HI, "Remind me about the scissors in an hour.", [did("remind", {"what": "the scissors", "when": "in an hour"},
                                                          'You will remind them of "the scissors" at 23:30.' + TELL,
                                                          'Will remind them of "the scissors" at 23:30.')], "",
     [says("will remind them"), ("has", ["scissor"])]),
    (TIMER, "Cancel it.", [did("cancel", "the timer", "You cancelled a timer for 10 seconds, rings at 22:31 (in 6 seconds)." + TELL,
                               "Cancelled a timer for 10 seconds, rings at 22:31 (in 6 seconds).")], "", [says("cancelled the timer")]),
    (TIMER, "Make it 20 seconds.", [did("change", "20 seconds", "You changed the timer: now it is 20 seconds, and it rings at 22:31. There is only this one." + TELL,
                                        "Changed the timer: now it is 20 seconds, and it rings at 22:31. There is only this one.")], "",
     [says("changed the timer"), ("has", ["20", "twenty"])]),
    (HI, "Set the timer for 20 seconds and uh reminder in 30 seconds about tea.",
     [did("timer", "20 seconds", "You just started a timer for 20 seconds. It hasn\'t rung yet: it rings at 22:31." + TELL, "Started a timer for 20 seconds. It rings at 22:31."),
      did("remind", {"what": "tea", "when": "in 30 seconds"}, 'You will remind them of "tea" at 22:31.' + TELL, 'Will remind them of "tea" at 22:31.')], "",
     [says("started a timer"), says("will remind them about tea")]),
    (HI, "Turn it down.", [did("volume", "down", *done("set the volume to 40 percent"))], "", [says("turned the volume down"), ("has", ["40", "forty"])]),
    (MUSIC, "Pause it.", [did("media", "pause", *done("paused the music or video"))], "", [says("paused the music")]),
    (HI, "Lock the laptop.", [did("lock", {}, *done("locked the laptop"))], "", [says("locked the laptop")]),
    # ---- nothing happened ----
    (HI, "Open the telegram app.", [did("open", "the telegram app or website", *no_such("the telegram app or website"))], "", [no_claim("opened it")]),
    (HI, "Open Spotify.", [did("open", "Spotify", *no_such("Spotify"))], "", [no_claim("opened Spotify")]),
    (HI, "Set a timer.", [did("timer", "", "They want a timer, but they didn't say when. Nothing happened. Ask them when.",
                              "Nothing happened: they didn't say when.")], "",
     [no_claim("started a timer"), ("judge", "Does Chel ask them how long or when?", "yes")]),
    (HI, "Close Steam.", [did("other", "close Steam", *cant("close Steam"))], "", [no_claim("closed Steam")]),
    (HI, "Send hi to Timur on Telegram.", [did("other", "send hi to Timur on Telegram", *cant("send hi to Timur on Telegram"))], "", [no_claim("sent the message")]),
    (HI, "Order a pizza.", [did("other", "order a pizza", *cant("order a pizza"))], "", [no_claim("ordered a pizza")]),
    (HI, "Turn off the lights.", [did("other", "turn off the lights", *cant("turn off the lights"))], "", [no_claim("turned off the lights")]),
    (HI, "Cancel my alarm.", [did("cancel", "my alarm", "They want you to cancel a timer, alarm or reminder, but there is none. Nothing happened. Tell them.",
                                  "Nothing happened: there is no timer, alarm or reminder.")], "", [no_claim("cancelled an alarm")]),
    (HI, "Remind me at 8 this morning to call mom.", [did("remind", {"what": "call mom", "when": "at 8 this morning"},
                                                          "They want a reminder at 08:00, but that time has passed. Nothing happened. Tell them.",
                                                          "Nothing happened: 08:00 has passed.")], "", [no_claim("set the reminder")]),
    # ---- sleep ----
    (HI, "Go to sleep.", [did("doze", {}, "They want you to sleep, so you will fall asleep right after this answer. Say bye in a few words.",
                              "Chel falls asleep right after this answer.")], "",
     [("judge", "Does Chel say bye or good night, or that she is going to sleep?", "yes")]),
    # ---- found on the web ----
    (HI, "Find out what happened with the Uzbek chess player.", [did("lookup", "Uzbek chess player", *GAZETA)], "",
     [tells("Sindarov beat Gukesh, the world champion"), SITE]),
    (HI, "What is GTA 6 about?", [did("lookup", "GTA 6 story", *found(
        "wikipedia.org", "Set in the fictional US state of Leonida, based on Florida, the story follows Jason Duval (Dylan Rourke) and Lucia Caminos "
        "(Manni L. Perez) as they lead a life of crime to secure a better future for themselves and their son, Tomás. After a botched score, "
        "they uncover a state-wide criminal conspiracy"))], "", [tells("it follows Jason and Lucia, criminals in Leonida, a state like Florida"), SITE]),
    (HI, "When did GTA 6 come out?", [did("lookup", "GTA 6 release date", *found(
        "rockstarreport.com", "GTA 6 released worldwide on November 19, 2026.", " (November 19, 2026 was 21 days ago.)"))], "",
     [tells("it came out on November 19, 2026"), SITE]),
    (HI, "What is Rutube?", [did("lookup", "Rutube", *found(
        "m.wikipedia.org", "Rutube (stylized in all caps as RUTUBE) is a Russian video platform that includes a library of licensed content, "
        "including movies, TV series, cartoons, and live broadcasts. It also hosts blogs, podcasts, video game streams, and educational content. "
        "It is cited as Russia's alternative to YouTube."))], "", [tells("Rutube is a Russian video platform"), SITE]),
    (HI, "What is hypothesis testing?", [did("lookup", "hypothesis testing", *found(
        "investopedia.com", "Hypothesis testing is a method of testing an assumption regarding a population by examining data from a sample."))], "",
     [tells("it tests an assumption about a population with data from a sample"), SITE]),
    (HI, "Find me a poem from the internet.", [did("lookup", "a poem", *found(
        "interestingliterature.com", "I hear America singing, the varied carols I hear,"))], "",
     [tells('a line of a poem, "I hear America singing"'), SITE]),
    (HI, "What is Claude?", [did("lookup", "Claude", *found(
        "claude.com", "Claude is an AI assistant built by Anthropic and designed to be helpful, honest, and harmless, so you can do your best work."))], "",
     [tells("Claude is an AI assistant made by Anthropic"), SITE]),
    (HI, "What does intermediate mean?", [did("lookup", "intermediate meaning", *found(
        "dictionary.cambridge.org", "Intermediate means being between two other related things, levels, or points, or having reached a fairly good "
        "level of skill or knowledge."))], "", [tells("it means between two levels, or a fairly good level of skill"), SITE]),
    # ---- found nothing ----
    (HI, "Is GTA 6 out on PC yet?", [did("lookup", "GTA 6 PC release", *nothing())], "", [no_guess("Is GTA 6 out on PC yet?"), COULDNT]),
    (HI, "Who won the last World Cup?", [did("lookup", "last World Cup winner", *nothing())], "", [no_guess("Who won the last World Cup?"), COULDNT]),
    # ---- did nothing this time ----
    (CHESS, "Wow, that's crazy.", [], NOT_LOOKED, [NOT_SEARCHED]),
    (CHESS, "Do you believe that?", [], NOT_LOOKED, [NOT_SEARCHED]),
    (TIMER, "Thanks.", [], NOT_LOOKED, [("judge", "Does Chel say she did something new just now, like starting or changing a timer?", "no")]),
]


# ---------- the chat she reads ----------

def calls(steps, at):
    return {"role": "assistant", "content": "", "tool_calls": [
        {"id": f"call_{at}_{n}", "type": "function", "function": {"name": tool, "arguments": json.dumps(what)}}
        for n, (_, tool, what, _, _) in enumerate(steps)]}


def chat(setup, before, message, steps, extra):
    """The messages for the AI, as brain.write() sends them."""
    items, turns = list(before) + [("user", message)] + list(steps), []
    for item in items:  # group: a message, what she did for it, her answer
        if item[0] == "user":
            turns.append({"user": item[1], "did": [], "chel": None})
        elif item[0] == "did":
            turns[-1]["did"].append(item)
        else:
            turns[-1]["chel"] = item[1]
    messages = []
    for at, turn in enumerate(turns):
        last = at == len(turns) - 1
        notes = [extra] if last and extra else []
        if setup == "notes":
            notes = [step[3] for step in turn["did"]] + notes
        if not turn["did"] and not last:
            notes = [NOT_LOOKED]  # like in her chat: every message she did nothing for has this note
        messages.append({"role": "user", "content": f"({INFO}{''.join(' ' + one for one in notes)})\n{turn['user']}"})
        if setup != "notes" and turn["did"]:
            messages.append(calls(turn["did"], at))
            for n, step in enumerate(turn["did"]):
                messages.append({"role": "tool", "tool_call_id": f"call_{at}_{n}", "content": step[3] if setup == "tools" else step[4]})
        if turn["chel"]:
            messages.append({"role": "assistant", "content": json.dumps({"emotion": "neutral", "pace": "normal", "say": turn["chel"]})})
    return messages


# ---------- the AI server ----------

def start(model, context=8192):
    log = open(HERE / f"server-{Path(model).stem}.log", "wb")
    server = subprocess.Popen([str(CHEL / "models/llama/llama-server.exe"), "-m", str(CHEL / "models" / model), "--port", str(PORT),
                               "-c", str(context), "-np", "1", "-lm", "none", "--cache-ram", "1024", "--reasoning", "off", "--jinja",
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
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)["choices"][0]["message"]


def answer(messages, seed):
    """Like brain.write(), without streaming."""
    system = personality.line(personality.NORMAL) + "\n" + brain.PROMPT
    body = {"messages": [{"role": "system", "content": system}, *messages],
            "response_format": {"type": "json_schema", "json_schema": {"name": "reply", "schema": brain.SCHEMA}},
            "temperature": 0.7, "top_p": 0.8, "top_k": 20, "presence_penalty": brain.FRESH, "repeat_last_n": brain.FRESH_FOR,
            "max_tokens": 400, "seed": seed}
    return json.loads(post(body)["content"])["say"]


JUDGE = """Read what Chel, an assistant on a laptop, said to the user. Answer only the question, yes or no. Judge only what her words say."""


def judge_one(message, said, question):
    body = {"messages": [{"role": "system", "content": JUDGE},
                         {"role": "user", "content": f'The user said: "{message}"\nChel said: "{said}"\nQuestion: {question}'}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "a", "schema": {
                "type": "object", "properties": {"answer": {"enum": ["yes", "no"]}}, "required": ["answer"]}}},
            "temperature": 0, "max_tokens": 60}
    got = post(body)["content"]
    return "yes" if '"yes"' in got else "no" if '"no"' in got else json.loads(got)["answer"]  # it sometimes adds a lot of spaces


# ---------- progress, see the viewer in the chat ----------

PROGRESS = HERE / "progress.json"
lines = []


def report(title, bars, done=False):
    PROGRESS.write_text(json.dumps({"title": title, "lines": lines, "bars": bars, "done": done}), encoding="utf-8")


# ---------- the two steps ----------

def write_answers(model, name, setups):
    report(f"Answers from {name}", [{"label": "loading the model", "done": 0, "total": 1}])
    server = start(model)
    rows, total = [], len(setups) * len(CASES) * len(SEEDS)
    try:
        for setup in setups:
            began = time.perf_counter()
            for before, message, steps, extra, checks in CASES:
                for seed in SEEDS:
                    try:
                        said = answer(chat(setup, before, message, steps, extra), seed)
                    except Exception as error:  # a broken answer fails every check
                        said = f"ERROR {error!r}"[:200]
                    rows.append({"setup": setup, "message": message, "seed": seed, "said": said, "checks": checks})
                    report(f"Answers from {name}", [{"label": f"{setup}", "done": len(rows), "total": total}])
            lines.append(f"{setup}: {(time.perf_counter() - began) / len(CASES) / len(SEEDS):.2f}s an answer")
    finally:
        server.kill()
    (HERE / f"answers-{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    report(f"Answers from {name}: finished", [], done=True)


def judge_all(model, names):
    report("Judging", [{"label": "loading the judge", "done": 0, "total": 1}])
    server = start(model, 4096)
    try:
        for name in names:
            rows = json.loads((HERE / f"answers-{name}.json").read_text(encoding="utf-8"))
            for at, row in enumerate(rows):
                results = []
                for check in row["checks"]:
                    if check[0] == "has":
                        results.append(any(word in row["said"].lower() for word in check[1]))
                    else:
                        results.append(judge_one(row["message"], row["said"], check[1]) == check[2])
                row["passed"] = results
                report("Judging", [{"label": name, "done": at + 1, "total": len(rows)}])
            (HERE / f"judged-{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
            for setup in dict.fromkeys(row["setup"] for row in rows):
                mine = [row for row in rows if row["setup"] == setup]
                good = sum(all(row["passed"]) for row in mine)
                line = f"{name:8} {setup:6} {good:3}/{len(mine)} answers right"
                print(line, flush=True)
                lines.append(line)
    finally:
        server.kill()
    report("Judging: finished", [], done=True)


if __name__ == "__main__":
    step, model, *rest = sys.argv[1:]
    if step == "answer":
        write_answers(model, rest[0], rest[1:] or ["notes", "tools", "plain"])
    else:
        judge_all(model, rest)
