"""The cut (shipping, 12 December): what the installer leaves out of her Python packages.

Her code uses three parts of Qt (QtCore, QtGui, QtWidgets), so most of PySide6 (213 MB) is not needed: QML, Quick,
Designer, the tools, translations, OpenGL in software, and the plugins she doesn't load. Also pip, caches and tests.
It works on a COPY of the packages, the one the installer bundles. Never on her own .venv: cut() refuses that.

    python build/cut.py <site-packages folder of the copy>
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]

# PySide6: only what is listed stays
QT_FILES = {"__init__.py", "_config.py", "_git_pyside_version.py",
            "QtCore.pyd", "QtGui.pyd", "QtWidgets.pyd", "Qt6Core.dll", "Qt6Gui.dll", "Qt6Widgets.dll", "pyside6.abi3.dll",
            # the Microsoft C++ runtime that comes with it, so a PC without it can still start her
            "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll", "msvcp140_codecvt_ids.dll", "vcruntime140.dll",
            "vcruntime140_1.dll", "concrt140.dll"}
QT_FOLDERS = {"support"}  # Python code PySide6 itself imports
QT_PLUGINS = {"platforms": {"qwindows.dll"}, "styles": {"qmodernwindowsstyle.dll"},
              # the pictures she shows (clipboard, shelf): PNG and BMP are built in
              "imageformats": {"qgif.dll", "qico.dll", "qjpeg.dll", "qtiff.dll", "qwebp.dll"}}
# Whole packages she never imports at run time
NOT_NEEDED = ["pip", "setuptools", "wheel", "_distutils_hack"]
# Everywhere
JUNK_FOLDERS = {"__pycache__", "tests", "test"}
JUNK_FILES = {".pyi", ".pdb", ".lib", ".a", ".h"}


def cut(packages):
    """Remove what she doesn't need from a copy of her site-packages. Returns the bytes removed."""
    packages = Path(packages).resolve()
    if packages.is_relative_to(HERE / ".venv"):
        raise ValueError("cut() only works on a copy, never on her own .venv")
    removed = 0

    def gone(path):
        nonlocal removed
        if path.is_dir():
            removed += sum(one.stat().st_size for one in path.rglob("*") if one.is_file())
            shutil.rmtree(path)
        elif path.exists():
            removed += path.stat().st_size
            path.unlink()

    qt = packages / "PySide6"
    if qt.is_dir():
        for one in qt.iterdir():
            if one.name == "plugins":
                for kind in one.iterdir():
                    if kind.name not in QT_PLUGINS:
                        gone(kind)
                    else:
                        for plugin in kind.iterdir():
                            if plugin.name not in QT_PLUGINS[kind.name]:
                                gone(plugin)
            elif one.is_dir() and one.name not in QT_FOLDERS or one.is_file() and one.name not in QT_FILES:
                gone(one)
    for name in NOT_NEEDED:
        gone(packages / name)
        for info in packages.glob(f"{name}-*.dist-info"):
            gone(info)
    for folder in sorted(packages.rglob("*"), key=lambda one: len(one.parts), reverse=True):
        if folder.is_dir() and folder.name in JUNK_FOLDERS:
            gone(folder)
    for file in list(packages.rglob("*")):
        if file.is_file() and file.suffix in JUNK_FILES:
            gone(file)
    return removed


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(f"Removed {cut(sys.argv[1]) / 1e6:.0f} MB")
