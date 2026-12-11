"""What you see of her when she opens, besides the tool tabs: her words (the Chel tab), and the row at the bottom of every tab
to talk to her: the input, Nap and the gear.

Every tab is a widget with wanted_height(napping) and move_on(dt), see window.py."""

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QVBoxLayout, QWidget

HINT = "Hold right Ctrl and talk, or type."
LONGEST = 400  # letters of her answer that fit. Of a longer one you see the end
WIDE = 308  # how wide the tabs are, in pixels
LOWEST = 42  # the place for her words is at least this high
MORE = "\ue712"  # three dots, in Segoe Fluent Icons: the menu with Nap, Settings and Quit
MENU_STYLE = """
QMenu { background: #2c2c2e; border: 1px solid #3a3a3c; border-radius: 10px; padding: 5px; color: #ffffff; font-size: 13px; }
QMenu::item { padding: 7px 26px 7px 12px; border-radius: 6px; }
QMenu::item:selected { background: #3a3a3c; }
QMenu::separator { height: 1px; background: #3a3a3c; margin: 4px 6px; }
"""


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
    """The row under every tab: the input to type to her, and "⋯": a menu with Nap (or Wake up), Settings and Quit Chel.
    One menu with words instead of a moon and a gear, because a moon didn't say "nap" or "wake up" (Umar, 11 December)."""
    typed = Signal(str)  # you typed something to her
    napping = Signal()  # you pressed Nap, or Wake up
    gear = Signal()  # you want her settings
    quitting = Signal()  # you pressed Quit Chel

    def __init__(self):
        super().__init__()
        self.setFixedWidth(WIDE)
        self.input = QLineEdit(placeholderText="Type to Chel", maxLength=2000)
        self.input.setAccessibleName("Type to Chel")
        self.input.returnPressed.connect(self.send)
        self.menu = QMenu(self)
        self.menu.setWindowFlags(self.menu.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.menu.setAttribute(Qt.WA_TranslucentBackground)  # so its corners are round
        self.menu.setStyleSheet(MENU_STYLE)
        self.nap = self.menu.addAction("Nap", self.napping.emit)
        self.menu.addAction("Settings", self.gear.emit)
        self.menu.addSeparator()
        self.menu.addAction("Quit Chel", self.quitting.emit)
        self.more = button("More", self.open_menu, MORE)
        self.menu_open = False  # she stays open while it is
        row = QHBoxLayout(self, spacing=8)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.input)
        row.addWidget(self.more)

    def send(self):
        text = self.input.text().strip()
        self.input.clear()
        if text:
            self.typed.emit(text)

    def open_menu(self):
        """The menu, just above the button, right edges together."""
        size = self.menu.sizeHint()
        at = self.more.mapToGlobal(self.more.rect().topRight())
        self.menu_open = True
        try:
            self.menu.exec(at - QPoint(size.width(), size.height() + 6))
        finally:
            self.menu_open = False

    def asleep(self, off):
        """Nap becomes Wake up while everything is switched off."""
        self.nap.setText("Wake up" if off else "Nap")
