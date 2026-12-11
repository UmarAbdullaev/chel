"""Knows what plays: the song, its artist and cover, the app, and how far it is. From any player Windows knows
(Spotify, a browser, Media Player), the one Windows calls current.

It reads in its own thread, with its own asyncio loop, about once a second, and keeps what it read last. Everyone else only
reads that (now()), so nothing ever waits for the player: the island, the Music tab (music_view.py) and her note (line()).
The buttons and the progress bar hand their wish to that thread too.

Needs the winrt packages (see requirements.txt). Without them she works as before, without music."""

import asyncio
import datetime
import queue
import re
import threading
import time
from dataclasses import dataclass, replace

import log
from settings import values

EVERY = 1.0  # seconds between two looks at the player
PLAYING = 4  # what Windows calls "playing"
OLD = 6 * 3600  # seconds: a player that last told Windows where it is longer ago than this didn't really tell
# What some apps are called in Windows, and the name she uses. Others: the last part of the id, without ".exe"
# A message with one of these words is about the music, and only then her note says what plays. Else LFM3 brings the
# song up in half of her answers, whatever the wording (tests/test_song.py, 11 December)
ABOUT = re.compile(r"\b(songs?|music|tracks?|tunes?|playing|played|sings?|sang|singers?|artists?|albums?|lyrics|paus\w*|"
                   r"listen\w*|spotify)\b", re.IGNORECASE)
NAMES = {"msedge": "Edge", "zunemusic": "Media Player", "microsoft.zunemusic": "Media Player", "spotifymusic": "Spotify"}

try:
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
    from winrt.windows.storage.streams import DataReader
    works = True
except ImportError as error:  # she works without it
    works, missing = False, error


@dataclass
class Song:
    app: str  # the player's name, like "Spotify"
    title: str
    artist: str  # "" if the player doesn't say
    playing: bool  # False: paused or stopped
    position: float  # seconds, when it was read
    length: float  # seconds, 0 if the player doesn't say
    read_at: float  # time.monotonic() when it was read
    cover: bytes  # the picture as the player gives it (PNG or JPEG), b"" if there is none
    changed_at: float  # time.monotonic() when this song began to show
    # What the player lets you do. One video or one file often has no previous or next one, and some can't jump
    can_skip: tuple = (True, True)  # (previous, next)
    can_seek: bool = True


last = None  # the Song read last, or None
wishes = queue.Queue()  # what the buttons want, for the thread: ("toggle" / "previous" / "next", None) or ("jump", seconds)
started = False


def now():
    """What plays now, or None. While it plays, the position moves on by itself between two reads."""
    song = last
    if not song or not song.title or not values.get("music", True):
        return None
    if song.playing:
        song = replace(song, position=min(song.position + time.monotonic() - song.read_at, song.length or 9e9))
    return song


def clock(seconds):
    """1:04, or 1:02:03 over an hour."""
    seconds = max(0, int(seconds))
    hours, rest = divmod(seconds, 3600)
    return f"{hours}:{rest // 60:02}:{rest % 60:02}" if hours else f"{rest // 60}:{rest % 60:02}"


# After the line in her note. Without it the 4B brought up the song in 5 of 12 messages that weren't about it, with it in 1
# (tests/test_song.py, 11 December). Approved by Umar. Now the line is only there when you ask (asked()), so it matters less
ONLY_ASKED = "Only bring up the music if they ask about it."


def asked(text):
    """Is your message about the music?"""
    return bool(ABOUT.search(text))


def line(song):
    """The line about it in her note, see feelings.note(). Umar approved this wording on 11 December."""
    if not song:
        return ""
    title, artist = " ".join(song.title.split()), " ".join(song.artist.split())  # on one line, or her note would end early
    by = f" by {artist}" if artist else ""
    at = f", at {clock(song.position)} of {clock(song.length)}" if song.length else ""
    return f'{"Playing now" if song.playing else "Paused"}: "{title}"{by}, in {song.app}{at}.'


def app_name(app_id):
    """What she calls the app: "SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify" is Spotify, "chrome.exe" is Chrome."""
    name = re.sub(r"\.exe$", "", app_id.split("!")[-1], flags=re.IGNORECASE)
    name = NAMES.get(name.lower(), name)
    name = NAMES.get(name.split(".")[-1].lower(), name.split(".")[-1]) if "." in name else name
    return name[:1].upper() + name[1:] if name else "a player"


def control(what):
    """"toggle", "previous" or "next". It happens in the thread, this returns at once."""
    wishes.put((what, None))


def jump(seconds):
    wishes.put(("jump", seconds))


def start():
    """Start looking at the player. Once."""
    global started
    if started:
        return
    started = True
    if not works:
        log.write(f"music: no winrt, so she doesn't know what plays ({missing})")
        return
    threading.Thread(target=lambda: asyncio.run(watch()), daemon=True, name="music").start()


# ---------- In the thread ----------

async def watch():
    global last
    try:
        manager = await Manager.request_async()
    except OSError as error:
        log.write(f"music: Windows didn't let her see what plays ({error})")
        return
    while True:
        try:
            session = manager.get_current_session()
            last = await read(session, last) if session else None
            await do_wishes(session)
        except Exception as error:  # a player that closes while she reads it, and other surprises: try again next time
            log.write(f"music: {type(error).__name__}: {error}")
            last = None
        await wait()


async def wait():
    """Wait a second, or less if a button was pressed."""
    until = time.monotonic() + EVERY
    while time.monotonic() < until and wishes.empty():
        await asyncio.sleep(.05)


async def read(session, before):
    properties = await session.try_get_media_properties_async()
    timeline, info = session.get_timeline_properties(), session.get_playback_info()
    title, artist = (properties.title or "").strip(), (properties.artist or "").strip()
    playing = info.playback_status == PLAYING
    position, length = seconds(timeline.position - timeline.start_time), seconds(timeline.end_time - timeline.start_time)
    if playing and timeline.last_updated_time:  # the player says where it was when it last told Windows
        since = (datetime.datetime.now(datetime.timezone.utc) - timeline.last_updated_time).total_seconds()
        if 0 < since < OLD:  # some players never say when, then it is the year 1601
            position += since
    if length:
        position = min(position, length)
    same = before and (before.title, before.artist, before.app) == (title, artist, app_name(session.source_app_user_model_id))
    cover = before.cover if same else await read_cover(properties.thumbnail)
    can = info.controls
    return Song(app_name(session.source_app_user_model_id), title, artist, playing, position, length, time.monotonic(),
                cover, before.changed_at if same else time.monotonic(), (can.is_previous_enabled, can.is_next_enabled),
                can.is_playback_position_enabled)


def seconds(span):
    return max(0.0, span.total_seconds()) if span else 0.0


async def read_cover(thumbnail):
    if not thumbnail:
        return b""
    try:
        stream = await thumbnail.open_read_async()
        reader = DataReader(stream.get_input_stream_at(0))
        size = await reader.load_async(stream.size)
        data = bytearray(size)
        reader.read_bytes(data)
        return bytes(data)
    except Exception as error:  # a song without a cover is fine
        log.write(f"music: no cover ({type(error).__name__}: {error})")
        return b""


async def do_wishes(session):
    while not wishes.empty():
        what, value = wishes.get()
        if not session:
            continue
        if what == "toggle":
            done = await session.try_toggle_play_pause_async()
        elif what == "previous":
            done = await session.try_skip_previous_async()
        elif what == "next":
            done = await session.try_skip_next_async()
        else:
            done = await session.try_change_playback_position_async(round(value * 10_000_000))  # Windows counts in 100 ns
        log.write(f"music: {what}{f' to {clock(value)}' if what == 'jump' else ''} in {app_name(session.source_app_user_model_id)}"
                  f"{'' if done else ', but the player said no'}")
