"""Her installer (build/out/Chel-Setup-*.exe), silently, into a temp folder. Then uninstalling, twice:
once keeping what she saved, once with /DELETEDATA, which has to leave the PC as before.
Her data folder here is a fake one (CHEL_HOME), never the real %LOCALAPPDATA%\\Chel. Shows no window. About 2 minutes.

    .venv/Scripts/python.exe tests/test_installer.py
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time
import winreg
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SETUP = max((HERE / "build" / "out").glob("Chel-Setup-*.exe"), key=lambda one: one.stat().st_mtime)
KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{6C2E4F0A-8B1D-4E57-9A3C-C4E15E1A0C11}_is1"
SHORTCUT = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Chel.lnk"
temp = Path(tempfile.mkdtemp(prefix="chel-install-"))
app, data = temp / "app", temp / "data" / "Chel"
env = {**os.environ, "CHEL_HOME": str(data)}


def registered():
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY))
        return True
    except OSError:
        return False


def install():
    run = subprocess.run([str(SETUP), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/DIR={app}"], env=env, timeout=600)
    assert run.returncode == 0, run.returncode
    assert (app / "python" / "pythonw.exe").exists() and (app / "code" / "chel.py").exists() and (app / "unins000.exe").exists()
    assert SHORTCUT.exists() and registered()


def uninstall(*extra):
    subprocess.run([str(app / "unins000.exe"), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", *extra], env=env, timeout=300)
    for _ in range(300):  # the uninstaller goes on in a copy of itself
        if not app.exists() and not registered():
            return
        time.sleep(0.2)
    raise AssertionError(f"still there: {list(app.rglob('*'))[:10]}, registered {registered()}")


assert not registered(), "Chel is installed on this PC already; this test would remove it"
try:
    # Never into a folder with other things in it: an update replaces code and python in there
    busy = temp / "my stuff"
    (busy / "code").mkdir(parents=True)
    (busy / "code" / "mine.py").write_text("mine")
    run = subprocess.run([str(SETUP), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/DIR={busy}"], env=env, timeout=300)
    assert run.returncode != 0 and (busy / "code" / "mine.py").read_text() == "mine" and not registered()
    assert not (busy / "python").exists()

    print(f"installing {SETUP.name}", flush=True)
    install()
    # She runs from there, with her own Python
    smoke = subprocess.run([str(app / "python" / "python.exe"), str(HERE / "build" / "smoke.py")], env=env,
                           capture_output=True, text=True, timeout=300)
    assert smoke.returncode == 0 and "the built copy works" in smoke.stdout, smoke.stderr[-2000:]
    print(smoke.stdout.strip())

    # She saved things, and made folders while searching
    (data / "logs").mkdir(parents=True, exist_ok=True)
    (data / "settings.json").write_text("{}")
    (app / "code" / "__pycache__" / "x.pyc").parent.mkdir(exist_ok=True)
    (app / "code" / "__pycache__" / "x.pyc").write_text("x")
    search = Path(tempfile.gettempdir()) / "chel-edge-installer-test"
    search.mkdir(exist_ok=True)

    print("uninstalling, keeping what she saved", flush=True)
    uninstall()
    assert not app.exists() and not SHORTCUT.exists() and not search.exists()
    assert (data / "settings.json").exists()  # kept for a later install

    print("installing again, uninstalling with /DELETEDATA", flush=True)
    install()
    uninstall("/DELETEDATA")
    assert not app.exists() and not SHORTCUT.exists() and not data.exists() and not registered()
finally:
    if registered() and (app / "unins000.exe").exists():
        uninstall()
    shutil.rmtree(temp, ignore_errors=True)
print("installer: all good, nothing left behind")
