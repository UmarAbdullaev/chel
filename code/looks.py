"""How her settings window looks: its colours, and the buttons, texts, cards and checkboxes on its pages."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QCheckBox, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout

from island import font

STYLE = """
QWidget#window, QScrollArea, QWidget#inside, QStackedWidget { background: #0b0b0c; border: 0; }
QLabel { color: #dcdcdc; background: transparent; }
QLabel#faint { color: #9a9a9a; }
QLabel#bad { color: #ff9d8a; }
QFrame#card { background: #161618; border-radius: 14px; }
QFrame#card[used="true"] { background: #14212b; }
QPushButton { min-height: 30px; border: 0; border-radius: 15px; padding: 0 14px; background: #2c2c2e; color: #fff; }
QPushButton:hover { background: #3a3a3c; }
QPushButton:pressed { background: #48484a; }
QPushButton:focus { border: 2px solid #4ab6ff; }
QPushButton:disabled { background: transparent; color: #8a8a8a; }
QPushButton#main { background: #4ab6ff; color: #00131f; }
QPushButton#main:hover { background: #6cc4ff; }
QPushButton#main:disabled { background: transparent; color: #7fcbff; }
QPushButton#icon { min-width: 30px; max-width: 30px; padding: 0; font-family: "Segoe Fluent Icons", "Segoe MDL2 Assets"; font-size: 14px; }
QPushButton#level { min-width: 44px; max-width: 44px; padding: 0; color: #9a9a9a; font-size: 11px; }
QLineEdit { min-height: 30px; border: 0; border-radius: 15px; padding: 0 12px; background: #1c1c1e; color: #fff;
            placeholder-text-color: #9a9a9a; selection-background-color: #2f7fc4; }
QLineEdit:focus { border: 2px solid #4ab6ff; padding: 0 10px; }
QListWidget { background: #0b0b0c; border: 0; outline: 0; padding-top: 12px; }
QListWidget::item { color: #dcdcdc; border-radius: 10px; padding: 8px 14px; margin: 1px 10px; }
QListWidget::item:hover { background: #1c1c1e; }
QListWidget::item:selected { background: #14212b; color: #fff; }
QProgressBar { min-height: 4px; max-height: 4px; border: 0; border-radius: 2px; background: #3a3a3c; }
QProgressBar::chunk { border-radius: 2px; background: #4ab6ff; }
QScrollBar:vertical { width: 8px; background: transparent; }
QScrollBar::handle:vertical { border-radius: 4px; background: #5a5a5c; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QSlider { min-height: 32px; }
QSlider::groove:horizontal { height: 4px; border-radius: 2px; background: #3a3a3c; }
QSlider::sub-page:horizontal { border-radius: 2px; background: #4ab6ff; }
QSlider::handle:horizontal { width: 14px; margin: -5px 0; border-radius: 7px; background: #4ab6ff; }
"""


def size(number):
    return f"{number / 1e9:.1f} GB" if number >= 1e9 else f"{max(1, round(number / 1e6))} MB"


def text(words="", name="", big=0):
    made = QLabel(words, wordWrap=True, textFormat=Qt.PlainText)
    made.setObjectName(name)
    if big:
        made.setFont(font(big, QFont.DemiBold))
    return made


def button(words, do, main=False, icon=""):
    """Make a button. With an icon, the words are only for the tooltip and screen readers."""
    made = QPushButton(icon or words)
    made.setObjectName("icon" if icon else "main" if main else "")
    made.setCursor(Qt.PointingHandCursor)
    made.clicked.connect(lambda: do())
    if icon:
        made.setToolTip(words)
        made.setAccessibleName(words)
    return made


class Card(QFrame):
    """One thing on a page: its name, a line about it, and its buttons."""

    def __init__(self, name, about, *buttons):
        super().__init__()
        self.setObjectName("card")
        self.about = text(about, "faint")
        self.bar = QProgressBar(textVisible=False, maximum=1000)
        self.bar.hide()
        words = QVBoxLayout(spacing=3)
        words.addWidget(text(name, big=14))
        words.addWidget(self.about)
        words.addWidget(self.bar)
        row = QHBoxLayout(self, spacing=8)
        row.setContentsMargins(16, 12, 12, 12)
        row.addLayout(words, 1)
        for one in buttons:
            one.setAccessibleName(f"{one.text()} {name}")
            row.addWidget(one, 0, Qt.AlignVCenter)

    def use(self, on):
        """Is it the one she uses?"""
        if self.property("used") != on:
            self.setProperty("used", on)
            self.style().unpolish(self)
            self.style().polish(self)

    def say(self, words, bad=False):
        name = "bad" if bad else "faint"
        if self.about.objectName() != name:
            self.about.setObjectName(name)
            self.about.style().unpolish(self.about)
            self.about.style().polish(self.about)
        self.about.setText(words)


class Check(QCheckBox):
    """A checkbox that fits her."""

    def __init__(self, name):
        super().__init__(name)
        self.setFixedHeight(32)
        self.setCursor(Qt.PointingHandCursor)

    def hitButton(self, _):
        return True

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on, y = self.isChecked(), self.height() / 2
        p.setPen(Qt.NoPen if on else QPen(QColor("#8a8a8a"), 1))
        p.setBrush(QColor("#4ab6ff") if on else QColor("#1c1c1e"))
        p.drawRoundedRect(QRectF(.5, y - 8, 16, 16), 4, 4)
        if on:
            p.setPen(QPen(QColor("#00131f"), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPolyline(QPolygonF([QPointF(4.8, y + .2), QPointF(7.4, y + 2.9), QPointF(12.3, y - 2.9)]))
        if self.hasFocus():
            p.setPen(QPen(QColor("#4ab6ff"), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(-1.5, y - 10, 20, 20), 5, 5)
        p.setPen(QColor("#dcdcdc"))
        p.drawText(self.rect().adjusted(26, 0, 0, 0), Qt.AlignVCenter, self.text())
        p.end()
