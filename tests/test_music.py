"""Checks what she makes of the song that plays, without Windows: the line in her note, the times, the app's name.

Run: .venv\\Scripts\\python.exe tests\\test_music.py"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import music  # noqa: E402


def song(**changes):
    made = music.Song(app="Spotify", title="Blinding Lights", artist="The Weeknd", playing=True, position=64, length=200,
                      read_at=time.monotonic(), cover=b"", changed_at=time.monotonic())
    for key, value in changes.items():
        setattr(made, key, value)
    return made


# The line in her note, as Umar approved it (11 December)
assert music.line(song()) == 'Playing now: "Blinding Lights" by The Weeknd, in Spotify, at 1:04 of 3:20.', music.line(song())
assert music.line(song(playing=False)) == 'Paused: "Blinding Lights" by The Weeknd, in Spotify, at 1:04 of 3:20.'
assert music.line(song(artist="")) == 'Playing now: "Blinding Lights", in Spotify, at 1:04 of 3:20.'
assert music.line(song(length=0)) == 'Playing now: "Blinding Lights" by The Weeknd, in Spotify.'
assert music.line(None) == ""

# Times
assert music.clock(64) == "1:04"
assert music.clock(5) == "0:05"
assert music.clock(3723) == "1:02:03"
assert music.clock(-3) == "0:00"

# What the app is called
for app_id, name in [("Spotify.exe", "Spotify"), ("SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify", "Spotify"),
                     ("Chrome", "Chrome"), ("MSEdge", "Edge"), ("chrome.exe", "Chrome"), ("firefox.exe", "Firefox"),
                     ("Microsoft.ZuneMusic_8wekyb3d8bbwe!Microsoft.ZuneMusic", "Media Player"), ("", "a player")]:
    assert music.app_name(app_id) == name, (app_id, music.app_name(app_id))

# now(): the position moves on while it plays, not while it is paused, and never past the end
music.last = song(read_at=time.monotonic() - 10)
assert 73.5 < music.now().position < 75, music.now().position
music.last = song(playing=False, read_at=time.monotonic() - 10)
assert music.now().position == 64
music.last = song(position=195, read_at=time.monotonic() - 10)
assert music.now().position == 200
music.last = None
assert music.now() is None

# Without a title there is nothing to show (a browser tab before it loaded)
music.last = song(title="")
assert music.now() is None

# A title on more lines doesn't break her note: it ends at the first ")" and a new line
assert music.line(song(title="One)\nTwo")) == 'Playing now: "One) Two" by The Weeknd, in Spotify, at 1:04 of 3:20.'

# Her note: the song after the time, only while something is in a player and the Music switch is on
import tempfile  # noqa: E402
import feelings  # noqa: E402
import settings  # noqa: E402
feelings.FILE = Path(tempfile.mkdtemp()) / "feelings.json"
music.last = song(read_at=time.monotonic())
note = feelings.note("What's this song?")
assert 'relevant. Playing now: "Blinding Lights" by The Weeknd, in Spotify, at 1:04 of 3:20. Only bring up the music if they ask about it.)\nWhat\'s this song?' in note, note
assert feelings.note("Is the song paused?", "Your timer: 4:05 left.").endswith(
    'of 3:20. Only bring up the music if they ask about it. Your timer: 4:05 left.)\nIs the song paused?')

# Only when your message is about the music: LFM3 brings up a song it knows whatever the wording (tests/test_song.py)
for message in ("What's this song?", "Who sings this?", "How long is left of this song?", "Is the music paused?",
                "What app is playing?", "Name this track", "what's playing", "Who's the singer?", "Which album is it from?",
                "turn the music down", "What am I listening to?", "Is this on Spotify?", "what is this tune"):
    assert music.asked(message), message
    assert "Playing now" in feelings.note(message), message
for message in ("Hi", "Tell me a joke", "What time is it?", "How are you?", "Thanks", "Set a timer for 5 minutes",
                "Open Telegram.", "What's the weather?", "Who is the president of France?", "I'm tracking my steps"):
    assert not music.asked(message), message
    assert "Playing" not in feelings.note(message), message
settings.values["music"] = False
assert music.now() is None and "Playing" not in feelings.note("What's this song?")
settings.values["music"] = True
music.last = None
assert "Playing" not in feelings.note("Hi")
print("All passed.")

# Deciding: a question about the music never presses a key or searches the web. LFM3 pressed play for "What is playing?"
import actions  # noqa: E402


def decided(text, tools):
    return [one["action"] for one in actions.choose(text, lambda *_: tools)]


PLAY, LOOK = [("media", {"what": "play"})], [("lookup", {"what": "song"})]
for question in ("What is playing?", "Is the music paused?", "What song is it?", "Who sings this?", "Why did you skip again?",
                 "why did you play it again?", "Tell me about the music.", "What's this track?", "And what song was it?"):
    assert decided(question, PLAY) == [] and decided(question, LOOK) == [], question
for command in ("Play it again.", "Pause the music.", "Can you play some music?", "How about the next song?",
                "Why don't you play some music?", "Skip this one."):
    assert decided(command, PLAY) == ["media"], command
assert decided("What's the weather?", LOOK) == ["lookup"]  # other questions keep their lookup
print("Deciding about the music: passed.")
