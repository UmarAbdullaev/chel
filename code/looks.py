"""How her settings window looks: the kit every page is made of. Its colours and sizes, and its parts: a page, a group, a
card, a row in it, a switch, buttons and texts. Like Windows 11's Settings (decided with Umar, 11 December).

A page is groups of cards; a card is rows; a row is an icon, a title, a line about it, and one control on the right."""

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QAbstractButton, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSizePolicy,
                               QVBoxLayout, QWidget)

from island import font

# Colours, as in Windows 11's dark look
BACK = "#202020"  # the window
CARD = "#2b2b2b"  # a card on it
CARD_HOVER = "#323232"
EDGE = "#1d1d1d"  # a card's edge
LINE = "#232323"  # between two rows in a card
CONTROL = "#373737"  # a quiet button, an input
CONTROL_HOVER = "#3d3d3d"
CONTROL_EDGE = "#434343"
TEXT = "#ffffff"
SECOND = "#c5c5c5"  # the line about a row
FAINT = "#9e9e9e"  # "In use", numbers
BAD = "#ff99a4"
ACCENT = "#60cdff"  # Windows' blue on dark
ACCENT_HOVER = "#5ab9e6"
ON_ACCENT = "#000000"  # text on the accent

# Sizes, in pixels
SMALL_ROUND = 4  # corners of buttons, inputs and the sidebar's items
ROUND = 8  # corners of cards
GAP = 4  # between the cards of a group
GROUP_GAP = 28  # before a group's title
INSIDE = 16  # inside a card, around its rows
ROW_HIGH = 64  # a row is at least this high
SIDES = 36  # left and right of a page
TITLE = 28  # a page's title, font size
HEADER = 14  # a group's title, font size
ICON = 16  # the icons in rows, font size
SWITCH = 40, 20  # the on/off switch

STYLE = f"""
QWidget#window, QScrollArea, QWidget#inside, QStackedWidget {{ background: {BACK}; border: 0; }}
QLabel {{ color: {TEXT}; background: transparent; }}
QLabel#second {{ color: {SECOND}; }}
QLabel#faint {{ color: {FAINT}; }}
QLabel#bad {{ color: {BAD}; }}
QLabel#icon {{ color: {SECOND}; }}
QFrame#card {{ background: {CARD}; border: 1px solid {EDGE}; border-radius: {ROUND}px; }}
QFrame#line {{ background: {LINE}; border: 0; min-height: 1px; max-height: 1px; }}
QPushButton {{ min-height: 32px; border: 1px solid {CONTROL_EDGE}; border-radius: {SMALL_ROUND}px; padding: 0 14px;
               background: {CONTROL}; color: {TEXT}; }}
QPushButton:hover {{ background: {CONTROL_HOVER}; }}
QPushButton:pressed {{ background: {CARD}; color: {SECOND}; }}
QPushButton:focus {{ border: 2px solid {TEXT}; }}
QPushButton:disabled {{ background: transparent; border-color: transparent; color: {FAINT}; }}
QPushButton#main {{ background: {ACCENT}; border-color: {ACCENT}; color: {ON_ACCENT}; }}
QPushButton#main:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#main:disabled {{ background: transparent; border-color: transparent; color: {FAINT}; }}
QPushButton#picked:disabled {{ background: {CONTROL}; border: 1px solid {ACCENT}; color: {TEXT}; }}
QPushButton#icon {{ min-width: 32px; max-width: 32px; padding: 0; font-family: "Segoe Fluent Icons", "Segoe MDL2 Assets";
                    font-size: 12px; }}
QPushButton#level {{ min-width: 44px; max-width: 44px; padding: 0; color: {FAINT}; font-size: 11px; }}
QLineEdit, QPushButton {{ font-family: "Segoe UI Variable Text", "Segoe UI"; font-size: 13px; }}
QLineEdit {{ min-height: 32px; border: 1px solid {CONTROL_EDGE}; border-bottom-color: {FAINT}; border-radius: {SMALL_ROUND}px;
             padding: 0 10px; background: {CONTROL}; color: {TEXT}; placeholder-text-color: {FAINT};
             selection-background-color: {ACCENT}; selection-color: {ON_ACCENT}; }}
QLineEdit:focus {{ background: {BACK}; border-bottom: 2px solid {ACCENT}; }}
QLineEdit#plain {{ background: transparent; border-color: transparent; }}
QLineEdit#plain:hover {{ background: {CONTROL}; border-color: {CONTROL_EDGE}; }}
QLineEdit#plain:focus {{ background: {BACK}; border-color: {CONTROL_EDGE}; border-bottom: 2px solid {ACCENT}; }}
QLineEdit#plain:read-only {{ background: transparent; border-color: transparent; }}
QListWidget {{ background: {BACK}; border: 0; outline: 0; padding-top: 4px; }}
QListWidget::item {{ color: {TEXT}; border-radius: {SMALL_ROUND}px; padding: 0 10px; margin: 2px 8px; min-height: 36px; }}
QListWidget::item:hover {{ background: {CARD}; }}
QListWidget::item:selected {{ background: {CARD_HOVER}; color: {TEXT}; }}
QProgressBar {{ min-height: 4px; max-height: 4px; border: 0; border-radius: 2px; background: {CONTROL_EDGE}; }}
QProgressBar::chunk {{ border-radius: 2px; background: {ACCENT}; }}
QScrollBar:vertical {{ width: 8px; background: transparent; }}
QScrollBar::handle:vertical {{ border-radius: 3px; background: {FAINT}; min-height: 30px; margin: 0 2px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QSlider {{ min-height: 24px; }}
QSlider::groove:horizontal {{ height: 4px; border-radius: 2px; background: {FAINT}; }}
QSlider::sub-page:horizontal {{ border-radius: 2px; background: {ACCENT}; }}
QSlider::handle:horizontal {{ width: 12px; height: 12px; margin: -8px 0; border: 4px solid #454545; border-radius: 10px;
                              background: {ACCENT}; }}
QSlider::handle:horizontal:hover {{ border-width: 3px; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {CONTROL_EDGE}; padding: 4px 8px; }}
"""


def size(number):
    return f"{number / 1e9:.1f} GB" if number >= 1e9 else f"{max(1, round(number / 1e6))} MB"


def text(words="", name="", big=0, weight=QFont.DemiBold):
    """A text. name: "second", "faint" or "bad" for its colour. big: its font size, bold."""
    made = QLabel(words, wordWrap=True, textFormat=Qt.PlainText)
    made.setObjectName(name)
    if big:
        made.setFont(font(big, weight))
    return made


def icon_text(icon, size=ICON):
    """An icon from Windows' icon font, as a text."""
    made = QLabel(icon)
    made.setObjectName("icon")
    shape = QFont(["Segoe Fluent Icons", "Segoe MDL2 Assets"])
    shape.setPixelSize(size)
    made.setFont(shape)
    made.setFixedWidth(size + 8)
    return made


def button(words, do, main=False, icon=""):
    """A button: main (the accent, for the one thing to do) or quiet. With an icon, the words are only for the tooltip and
    screen readers."""
    made = QPushButton(icon or words)
    made.setObjectName("icon" if icon else "main" if main else "")
    made.setCursor(Qt.PointingHandCursor)
    made.clicked.connect(lambda: do())
    if icon:
        made.setToolTip(words)
        made.setAccessibleName(words)
    return made


class Switch(QAbstractButton):
    """On or off, like Windows 11's. Its name is only for screen readers: the row next to it says what it is."""

    def __init__(self, name=""):
        super().__init__()
        self.setCheckable(True)
        self.setAccessibleName(name)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedSize(SWITCH[0] + 4, SWITCH[1] + 4)  # the room around it is for the focus ring
        self.by_keys = False  # the focus ring shows only when you came with the keyboard, as in Windows

    def focusInEvent(self, event):
        self.by_keys = event.reason() in (Qt.TabFocusReason, Qt.BacktabFocusReason)
        super().focusInEvent(event)

    def sizeHint(self):
        return QSize(SWITCH[0] + 4, SWITCH[1] + 4)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on, w, h = self.isChecked(), *SWITCH
        track = QRectF(2.5, 2.5, w - 1, h - 1)
        hover = self.underMouse() and self.isEnabled()
        if on:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(ACCENT_HOVER if hover else ACCENT) if self.isEnabled() else QColor(FAINT))
        else:
            p.setPen(QPen(QColor(SECOND if self.isEnabled() else FAINT), 1))
            p.setBrush(QColor(CONTROL_HOVER if hover else CONTROL))
        p.drawRoundedRect(track, track.height() / 2, track.height() / 2)
        knob = 12 if hover else 10
        x = track.right() - 5 - knob / 2 if on else track.left() + 5 + knob / 2
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(ON_ACCENT if on else SECOND))
        p.drawEllipse(QRectF(x - knob / 2, track.center().y() - knob / 2, knob, knob))
        if self.hasFocus() and self.by_keys:
            p.setPen(QPen(QColor(TEXT), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(.75, .75, w + 2.5, h + 2.5), (h + 2.5) / 2, (h + 2.5) / 2)
        p.end()


class Row(QWidget):
    """One setting or thing in a card: an icon, a title, a line about it, and one control on the right."""

    def __init__(self, title, about="", control=None, icon=""):
        super().__init__()
        self.setMinimumHeight(ROW_HIGH)
        row = QHBoxLayout(self, spacing=14)
        row.setContentsMargins(INSIDE, 10, INSIDE, 10)
        if icon:
            row.addWidget(icon_text(icon), 0, Qt.AlignVCenter)
        words = QVBoxLayout(spacing=1)
        words.addStretch()
        self.title = text(title)
        words.addWidget(self.title)
        self.about = text(about, "second")
        self.about.setFont(font(12))
        if not about:
            self.about.hide()  # never setVisible(True) here: before it is in the row, that shows it as a window of its own
        words.addWidget(self.about)
        words.addStretch()
        row.addLayout(words, 1)
        self.control = control
        if control is not None:
            row.addWidget(control, 0, Qt.AlignVCenter | Qt.AlignRight)
            if not control.accessibleName():
                control.setAccessibleName(title)

    def say(self, about):
        self.about.setText(about)
        self.about.setVisible(bool(about))


class SliderRow(Row):
    """A row with a slider and its value on the right."""
    WIDE = 200  # the slider

    def __init__(self, title, slider, number, about=""):
        box = QWidget()
        inside = QHBoxLayout(box, spacing=10)
        inside.setContentsMargins(0, 0, 0, 0)
        slider.setFixedWidth(self.WIDE)
        number.setObjectName("second")
        number.setFixedWidth(48)
        number.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        inside.addWidget(number)
        inside.addWidget(slider)
        super().__init__(title, about, box)
        slider.setAccessibleName(title)


def line():
    made = QFrame()
    made.setObjectName("line")
    return made


class Card(QFrame):
    """A rounded box with rows, split by thin lines."""

    def __init__(self, *rows):
        super().__init__()
        self.setObjectName("card")
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self.column = QVBoxLayout(self, spacing=0)
        self.column.setContentsMargins(0, 0, 0, 0)
        self.rows = []
        for one in rows:
            self.add(one)

    def add(self, row):
        if self.rows:
            self.column.addWidget(line())
        self.rows.append(row)
        self.column.addWidget(row)
        return row


class Group(QWidget):
    """A title and its cards."""

    def __init__(self, title, *cards):
        super().__init__()
        self.column = QVBoxLayout(self, spacing=GAP)
        self.column.setContentsMargins(0, 0, 0, 0)
        self.title = text(title, big=HEADER)
        self.column.addWidget(self.title)
        self.column.addSpacing(6)
        for one in cards:
            self.column.addWidget(one)


def page(title, widget=None, note=""):
    """Start a page: its title, and a note next to it (like "3 of 40"). Returns the column to add groups to."""
    widget = widget or QWidget()
    column = QVBoxLayout(widget, spacing=0)
    column.setContentsMargins(SIDES, 28, SIDES, 36)
    top = QHBoxLayout(spacing=12)
    widget.title = text(title, big=TITLE)
    widget.title.setWordWrap(False)
    top.addWidget(widget.title, 0, Qt.AlignBottom)
    widget.note = text(note, "faint")
    widget.note.setWordWrap(False)
    top.addWidget(widget.note, 0, Qt.AlignBottom)
    top.addStretch()
    column.addLayout(top)
    column.addSpacing(8)
    return column


class ItemCard(QFrame):
    """One thing on Components: its name, a line about it, and its buttons on the right."""

    def __init__(self, name, about, *buttons):
        super().__init__()
        self.setObjectName("card")
        self.about = text(about, "second")
        self.about.setFont(font(12))
        self.bar = QProgressBar(textVisible=False, maximum=1000)
        self.bar.hide()
        words = QVBoxLayout(spacing=2)
        words.addWidget(text(name))
        words.addWidget(self.about)
        words.addWidget(self.bar)
        row = QHBoxLayout(self, spacing=8)
        row.setContentsMargins(INSIDE, 12, INSIDE, 12)
        row.addLayout(words, 1)
        for one in buttons:
            one.setAccessibleName(f"{one.text()} {name}")
            row.addWidget(one, 0, Qt.AlignVCenter)

    def use(self, on):
        """Is it the one she uses? Its buttons say so ("In use"), the card looks the same."""
        self.setProperty("used", on)

    def say(self, words, bad=False):
        name = "bad" if bad else "second"
        if self.about.objectName() != name:
            self.about.setObjectName(name)
            self.about.style().unpolish(self.about)
            self.about.style().polish(self.about)
        self.about.setText(words)
