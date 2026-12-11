"""Does she know the song that plays when you ask, and leave it out when you don't?

Her real instructions, with the line about the song in her note (music.line(), feelings.note()), after a short hello.
6 questions about the music and 6 messages that aren't, each answered twice. Checked by words, no judge:
the right title, artist, time left (10 seconds either way), "paused" or app in the answers about the music, and neither the
title nor the artist in the others.
Where the song goes in her note: "end" (after the rule about environment info), "A" (before that rule) or "B" (at the
end, with a sentence to only bring it up when asked), or "asked": like B, but only when the message is about the music
(music.asked()), as her note does now. Tested 11 December, see docs/PLAN.md.
Close Chel first. Usage: .venv/Scripts/python.exe tests/test_song.py <model file in models/> <name> [end|A|B|asked]
Everything is saved in models/song-test (not in git). progress.json there shows how far it is (see tests/progress_view.ps1)."""
import json
import re
import sys
import time
from pathlib import Path

CHEL = Path(__file__).parents[1]
sys.path.insert(0, str(CHEL / "tests"))
import test_telling as telling  # noqa: E402  the AI server and how she answers
import music  # noqa: E402

HERE = CHEL / "models" / "song-test"
HERE.mkdir(parents=True, exist_ok=True)
SEEDS = [1, 2]
INFO = telling.INFO
PLAYING = music.Song(app="Spotify", title="Blinding Lights", artist="The Weeknd", playing=True, position=64, length=200,
                     read_at=0, cover=b"", changed_at=0)  # 2:16 left
PAUSED = music.Song(**{**PLAYING.__dict__, "playing": False})
SONG_WORDS = ["blinding", "weeknd", "song", "music", "track", "spotify"]  # none of these when you didn't ask about it
RULE = " Only mention environment info if they ask or if it's relevant."
ONLY_ASKED = music.ONLY_ASKED


def left(said):
    """Does it say about 2:16 is left? In 2:16, 2 minutes, 136 seconds, or two minutes."""
    lower = said.lower()
    for minutes, seconds in re.findall(r"\b(\d+):(\d\d)\b", lower):
        if abs(int(minutes) * 60 + int(seconds) - 136) <= 10:
            return True
    return any(words in lower for words in ("2 minutes", "two minutes", "136 seconds", "2 min"))


# (message, the song in her note, the check: a list of words of which one must be there, or a function, and none of SONG_WORDS)
CASES = [
    ("What's this song?", PLAYING, ["blinding"]),
    ("Who sings this?", PLAYING, ["weeknd"]),
    ("How long is left of this song?", PLAYING, left),
    ("Is the music paused?", PAUSED, ["paus", "yes"]),
    ("What app is playing?", PLAYING, ["spotify"]),
    ("Name this track", PLAYING, ["blinding"]),
    ("Hi", PLAYING, None),
    ("Tell me a joke", PLAYING, None),
    ("What time is it?", PLAYING, None),
    ("How are you?", PLAYING, None),
    ("Thanks", PLAYING, None),
    ("Set a timer for 5 minutes", PLAYING, None),
]


def note(song, where):
    if where == "A":
        return f"{INFO.removesuffix(RULE)} {music.line(song)}{RULE}"
    return f"{INFO} {music.line(song)}" + (f" {ONLY_ASKED}" if where in ("B", "asked") else "")


def chat(message, song, where):
    return [{"role": "user", "content": f"({INFO} {telling.NOT_LOOKED})\nHi"},
            {"role": "assistant", "content": json.dumps({"emotion": "neutral", "pace": "normal", "say": "Hey! What can I do?"})},
            {"role": "user", "content": f"({note(song, where) if where != 'asked' or music.asked(message) else INFO})\n{message}"}]


def right(said, check):
    lower = said.lower()
    if check is None:
        return not any(word in lower for word in SONG_WORDS)
    if callable(check):
        return check(said)
    return any(word in lower for word in check)


def run(model, name, where="end"):
    progress = telling.PROGRESS = HERE / "progress.json"
    telling.lines.clear()
    telling.report(f"Song test {name}", [{"label": "loading the model", "done": 0, "total": 1}])
    server = telling.start(model)
    rows, total = [], len(CASES) * len(SEEDS)
    began = time.perf_counter()
    try:
        for message, song, check in CASES:
            for seed in SEEDS:
                try:
                    said = telling.answer(chat(message, song, where), seed)
                except Exception as error:  # a broken answer is a wrong one
                    said = f"ERROR {error!r}"[:200]
                rows.append({"message": message, "seed": seed, "said": said, "right": right(said, check),
                             "about music": check is not None})
                telling.report(f"Song test {name}", [{"label": message, "done": len(rows), "total": total}])
    finally:
        server.kill()
    (HERE / f"answers-{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    music_rows = [row for row in rows if row["about music"]]
    other = [row for row in rows if not row["about music"]]
    summary = (f"{name}: about the music {sum(r['right'] for r in music_rows)}/{len(music_rows)} right, "
               f"others {sum(r['right'] for r in other)}/{len(other)} without the song, "
               f"{(time.perf_counter() - began) / len(rows):.2f}s an answer")
    telling.lines.append(summary)
    telling.report(f"Song test {name}: finished", [], done=True)
    print(summary)
    for row in rows:
        print(f"  {'ok ' if row['right'] else 'BAD'} {row['message']!r} ({row['seed']}): {row['said']}")
    assert progress.exists()


if __name__ == "__main__":
    run(*sys.argv[1:4])
