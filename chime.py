"""Her short sounds. Replace the files in the sounds folder to change them."""

import winsound
from pathlib import Path

SOUNDS = Path(__file__).parent / "sounds"


def play(name):
    """Play a short sound without waiting for it."""
    try:
        winsound.PlaySound(str(SOUNDS / f"{name}.wav"), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except RuntimeError:
        pass  # she works without the sounds too
