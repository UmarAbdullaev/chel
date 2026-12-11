"""Shows what she reads from the player, for 10 seconds. Start a song first (Spotify, YouTube, anything), then:
.venv\\Scripts\\python.exe tests\\try_music.py

It prints the song once a second, how long reading it took, how big the cover is, and which buttons the player allows.
Nothing is saved."""

import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import music  # noqa: E402

LOOKS = 10  # how many times it looks, one second apart


def yes(can):
    return "yes" if can else "no"


async def main():
    if not music.works:
        sys.exit(f"The winrt packages are missing: {music.missing}")
    began = time.perf_counter()
    manager = await music.Manager.request_async()
    print(f"Windows' player list: {(time.perf_counter() - began) * 1000:.0f} ms")
    before = None
    for _ in range(LOOKS):
        began = time.perf_counter()
        session = manager.get_current_session()
        song = await music.read(session, before) if session else None
        took = (time.perf_counter() - began) * 1000
        if not song:
            print(f"nothing plays ({took:.0f} ms)")
        else:
            new = "new song, with its cover, " if song is not before and (not before or song.changed_at != before.changed_at) else ""
            print(f"{took:4.0f} ms {new}| {music.line(song)} | cover {len(song.cover) // 1000} KB"
                  f" | previous {yes(song.can_skip[0])}, next {yes(song.can_skip[1])}, jump {yes(song.can_seek)}")
        before = song
        await asyncio.sleep(music.EVERY)

asyncio.run(main())
