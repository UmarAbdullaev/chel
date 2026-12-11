"""What you see of her when she opens, besides the tool tabs: her words (the Chel tab), and the row at the bottom of every tab
to talk to her: the input, Nap and the gear.

Every tab is a widget with wanted_height(napping) and move_on(dt), see window.py."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

HINT = "Hold right Ctrl and talk, or type."
LONGEST = 400  # letters of her answer that fit. Of a longer one you see the end
WIDE = 308  # how wide the tabs are, in pixels
LOWEST = 42  # the place for her words is at least this high
MOON, GEAR = "\ue708", "\ue713"  # Nap and Settings, in Segoe Fluent Icons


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
    """The Chel tab: what she says or does."""

    def __init__(self):
        super().__init__()
        self.setFixedWidth(WIDE)
        self.label = QLabel(HINT, alignment=Qt.AlignHCenter | Qt.AlignTop, wordWrap=True, textFormat=Qt.PlainText)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self.label)

    def say(self, text):
        """Show a text above the input."""
        self.label.setText(text if len(text) <= LONGEST else "..." + text[-LONGEST:].partition(" ")[2])

    def height_of_words(self):
        return max(LOWEST, self.label.heightForWidth(WIDE))

    def wanted_height(self, napping):
        return self.height_of_words()

    def move_on(self, dt):
        self.label.setFixedHeight(self.height_of_words())


class Bottom(QWidget):
    """The row under every tab: the input to type to her, Nap and the gear."""
    typed = Signal(str)  # you typed something to her
    napping = Signal()  # you pressed Nap, or Wake up
    gear = Signal()  # you want her settings

    def __init__(self):
        super().__init__()
        self.setFixedWidth(WIDE)
        self.input = QLineEdit(placeholderText="Type to Chel", maxLength=2000)
        self.input.setAccessibleName("Type to Chel")
        self.input.returnPressed.connect(self.send)
        self.nap = button("Nap", self.napping.emit, MOON)
        row = QHBoxLayout(self, spacing=8)
        row.setContentsMargins(0, 0, 0, 0)
        for one in (self.input, self.nap, button("Settings", self.gear.emit, GEAR)):
            row.addWidget(one)

    def send(self):
        text = self.input.text().strip()
        self.input.clear()
        if text:
            self.typed.emit(text)

    def asleep(self, off):
        """Nap becomes Wake up while everything is switched off."""
        self.nap.setToolTip("Wake up" if off else "Nap")
        self.nap.setAccessibleName(self.nap.toolTip())
