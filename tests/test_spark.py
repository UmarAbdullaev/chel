"""Checks the Claude spark: drawn in Claude's orange, round, and used for the Claude tab, the island and the settings page.

Run: QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe tests/test_spark.py"""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])
import spark  # noqa: E402
import settings_window  # noqa: E402
import tabs  # noqa: E402


def orange(image, x, y):
    c = image.pixelColor(x, y)
    return c.alpha() > 200 and c.red() > 180 and 80 < c.green() < 150 and c.blue() < 120


def drawn(paint, size=32):
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    paint(p)
    p.end()
    return image


image = drawn(lambda p: spark.draw(p, QRectF(0, 0, 32, 32)))
assert orange(image, 16, 16)  # the middle
assert image.pixelColor(0, 0).alpha() == 0 and image.pixelColor(31, 31).alpha() == 0  # not a square
assert sum(orange(image, x, y) for x in range(32) for y in range(32)) > 120  # rays, not a dot
# Rays: between two rays, near the edge, there is nothing
assert any(image.pixelColor(x, y).alpha() == 0 for x in range(4, 28) for y in range(4, 28))

# It is the real spark from claude_icon.png, tinted orange: its long upper-left ray is there
assert spark.PICTURE.name == "claude_icon.png" and spark.PICTURE.exists()
big = drawn(lambda p: spark.draw(p, QRectF(0, 0, 300, 300)), 300)
assert orange(big, 80, 85) and orange(big, 100, 40) and orange(big, 150, 150) and big.pixelColor(20, 280).alpha() == 0

# icon(): the spark for SPARK, otherwise the font letter as before
image = drawn(lambda p: spark.icon(p, QRectF(0, 0, 32, 32), spark.SPARK, QColor("#ffffff")))
assert orange(image, 16, 16)
image = drawn(lambda p: spark.icon(p, QRectF(0, 0, 32, 32), "x", QColor("#ffffff")))
assert not orange(image, 16, 16)

assert tabs.NAMES["claude"][1] == spark.SPARK
assert settings_window.NAMES["claude"][1] == spark.SPARK
tab = tabs.Tab("claude")
if tab:
    tab.resize(tab.sizeHint())
    shot = tab.grab().toImage()
    assert any(orange(shot, x, y) for x in range(shot.width()) for y in range(shot.height())), "no spark in the tab"
print("spark: all good")
