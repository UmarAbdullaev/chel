"""Builds her installer (shipping, 12 December): build/out/Chel-Setup-<version>.exe

    .venv/Scripts/python.exe build/build.py [--no-installer]

1. build/out/Chel: the embeddable Python 3.12.10 from python.org (build/tools/download), her packages from .venv, cut
   (build/cut.py), her code, her Google app's file if it is here (not in git), the licences.
2. Inno Setup (build/tools/innosetup) turns that into one installer, see build/chel.iss.
Her models are not in it: she asks at the first start and downloads what fits the PC.
"""

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import cut  # noqa: E402

VERSION = "0.1.0"
PYTHON_ZIP = HERE / "tools" / "download" / "python-3.12.10-embed-amd64.zip"
ISCC = HERE / "tools" / "innosetup" / "ISCC.exe"
OUT = HERE / "out"
APP = OUT / "Chel"
# Where the embeddable Python looks for modules. "..\code" because it doesn't add the script's folder by itself
PATHS = ["python312.zip", ".", r"Lib\site-packages", r"..\code", "import site"]


def step(words):
    print(f"== {words}", flush=True)


def make_folder():
    if APP.exists():
        shutil.rmtree(APP)
    python = APP / "python"
    step("Python 3.12.10")
    with zipfile.ZipFile(PYTHON_ZIP) as file:
        file.extractall(python)
    (python / "python312._pth").write_text("\n".join(PATHS) + "\n", encoding="ascii")

    step("her packages")
    packages = python / "Lib" / "site-packages"
    shutil.copytree(ROOT / ".venv" / "Lib" / "site-packages", packages)
    print(f"cut {cut.cut(packages) / 1e6:.0f} MB")

    step("her code")
    shutil.copytree(ROOT / "code", APP / "code", ignore=shutil.ignore_patterns("__pycache__"))
    client = ROOT / "google_client.json"
    if client.exists():
        shutil.copy2(client, APP / "google_client.json")
    else:
        print("no google_client.json: this build has no Google Calendar")

    step("licences")
    licences = APP / "licences"
    licences.mkdir()
    shutil.copy2(ROOT / "docs" / "THIRD-PARTY.md", licences / "THIRD-PARTY.md")
    shutil.copy2(python / "LICENSE.txt", licences / "Python.txt")
    for info in packages.glob("*.dist-info"):
        texts = [one for one in info.rglob("*") if one.is_file() and one.name.upper().startswith(("LICEN", "COPYING", "NOTICE"))]
        for text in texts:
            name = info.name.split("-")[0]
            target = licences / name / text.relative_to(info)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(text, target)
    make_icon(APP / "chel.ico")
    size = sum(one.stat().st_size for one in APP.rglob("*") if one.is_file())
    print(f"build/out/Chel: {size / 1e6:.0f} MB")


def make_icon(file):
    """Her face for the installer and the Start menu: black, with her two eyes."""
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
    app = QGuiApplication.instance() or QGuiApplication(["build", "-platform", "offscreen"])
    image = QImage(256, 256, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#000000"))
    p.drawRoundedRect(QRectF(8, 8, 240, 240), 64, 64)
    p.setBrush(QColor("#ffffff"))
    for x in (62, 146):
        p.drawRoundedRect(QRectF(x, 92, 48, 72), 24, 24)
    p.end()
    assert image.save(str(file)), "couldn't save the icon"
    del app


def make_installer():
    step("the installer")
    run = subprocess.run([str(ISCC), f"/DVersion={VERSION}", f"/O{OUT}", str(HERE / "chel.iss")])
    if run.returncode:
        sys.exit("Inno Setup failed")
    print(f"build/out/Chel-Setup-{VERSION}.exe: {(OUT / f'Chel-Setup-{VERSION}.exe').stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    for needed in (PYTHON_ZIP, ISCC):
        if not needed.exists():
            sys.exit(f"Missing {needed.relative_to(ROOT)}")
    make_folder()
    if "--no-installer" not in sys.argv:
        make_installer()
