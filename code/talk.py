"""The talk view: what you see when she opens. What she says or does, the input to type to her, Nap and the gear.

Every view in her (now only this one) is a widget with wanted_height() and move_on(), see window.py."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

HINT = "Hold right Ctrl and talk, or type."
LONGEST = 400  # letters of her answer that fit. Of a longer one you see the end
WIDE = 308  # how wide the view is, in pixels
LOWEST = 42  # the place for her words is at least this high
AROUND = 136  # how much higher she opens than her words: her eyes, the input and the edges
AROUND_NAPPING = 108  # the same while she naps: her eyes are smaller


def button(text, do, icon=""):
    """Make a button. With an icon, the text is only for the tooltip and screen readers."""
    made = QPushButton(icon or text)
    made.setFocusPolicy(Qt.NoFocus)
    made.clicked.connect(lambda: do())
    if icon:
        made.setObjectName("icon")
        made.setToolTip(text)
        made.setAccessibleName(text)
    return made


class Talk(QWidget):
    typed = Signal(str)  # you typed something to her
    napping = Signal()  # you pressed Nap, or Wake up
    gear = Signal()  # you want her settings

    def __init__(self):
        super().__init__()
        self.setFixedWidth(WIDE)
        self.label = QLabel(HINT, alignment=Qt.AlignHCenter | Qt.AlignTop, wordWrap=True, textFormat=Qt.PlainText)
        self.input = QLineEdit(placeholderText="Type to Chel", maxLength=2000)
        self.input.setAccessibleName("Type to Chel")
        self.input.returnPressed.connect(self.send)
        self.nap = button("Nap", self.napping.emit)
        row = QHBoxLayout(spacing=8)
        for one in (self.input, self.nap, button("Settings", self.gear.emit, "")):
            row.addWidget(one)
        column = QVBoxLayout(self, spacing=10)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self.label)
        column.addLayout(row)

    def send(self):
        text = self.input.text().strip()
        self.input.clear()
        if text:
            self.typed.emit(text)

    def say(self, text):
        """Show a text above the input."""
        self.label.setText(text if len(text) <= LONGEST else "..." + text[-LONGEST:].partition(" ")[2])

    def asleep(self, off):
        """Nap becomes Wake up while everything is switched off."""
        self.nap.setText("Wake up" if off else "Nap")

    def height_of_words(self):
        return max(LOWEST, self.label.heightForWidth(WIDE))

    def wanted_height(self, napping):
        """How high she opens for this view."""
        return (AROUND_NAPPING if napping else AROUND) + self.height_of_words()

    def move_on(self, dt):
        self.label.setFixedHeight(self.height_of_words())
