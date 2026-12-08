"""Starts her together with Windows, if you want that. She is then in Windows' own list of startup apps, only for you."""

import sys
import winreg
from pathlib import Path

NAME = "Chel"
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
SWITCHED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"  # what you switched off in Task Manager


def command():
    """How Windows starts her: with the Python that runs now, without a console."""
    python = Path(sys.executable).with_name("pythonw.exe")
    return f'"{python}" "{Path(__file__).with_name("chel.py").resolve()}"'


def read(place):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, place) as key:
            return winreg.QueryValueEx(key, NAME)[0]
    except OSError:
        return None


def remove(place):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, place, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, NAME)
    except FileNotFoundError:
        pass


def on():
    """Does she start with Windows? Not if her folder was moved, or if you switched her off in Task Manager."""
    switched = read(SWITCHED)
    return read(RUN) == command() and not (switched and switched[0] & 1)


def change(want):
    """Switch it on or off."""
    remove(SWITCHED)
    if want:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, command())
    else:
        remove(RUN)
