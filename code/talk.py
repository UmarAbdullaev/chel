"""What you see of her when she opens, besides the tool tabs: her words (the Chel tab), and the row at the bottom of every tab
to talk to her: the input, Nap and the gear.

Every tab is a widget with wanted_height(napping) and move_on(dt), see window.py."""

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QFrame, QLineEdit, QPushButton, QVBoxLayout, QWidget

HINT = "Hold right Ctrl and talk, or type."
LONGEST = 400  # letters of her answer that fit. Of a longer one you see the end
WIDE = 308  # how wide the tabs are, in pixels
LOWEST = 42  # the place for her words is at least this high
MORE = "\ue712"  # three dots, in Segoe Fluent Icons: the menu with Nap, Settings and Quit
MENU_STYLE = """
QFrame#menu { background: #2c2c2e; border: 1px solid #3a3a3c; border-radius: 10px; }
QFrame#menu QPushButton { background: transparent; border: none; border-radius: 6px; color: #ffffff; font-size: 13px;
                          text-align: left; padding: 7px 26px 7px 12px; min-height: 0; }
QFrame#menu QPushButton:hover { background: #3a3a3c; }
QFrame#menu QFrame#line { background: #3a3a3c; max-height: 1px; margin: 3px 6px; }
"""


class Menu(QFrame):
    """The menu of "⋯". It is drawn inside her, not as a window of its own: she keeps her window on top of everything,
    so a window of its own was hidden behind her (11 December)."""

    def __init__(self, items):
        super().__init__()
        self.setObjectName("menu")
        self.setStyleSheet(MENU_STYLE)
        column = QVBoxLayout(self, spacing=0)
        column.setContentsMargins(5, 5, 5, 5)
        self.buttons = []
        for words, do in items:
            if words == "-":
                line = QFrame()
                line.setObjectName("line")
                line.setFixedHeight(1)
                column.addWidget(line)
                continue
            made = QPushButton(words)
            made.setFocusPolicy(Qt.NoFocus)
            made.setCursor(Qt.PointingHandCursor)
            made.clicked.connect(lambda _=False, do=do: (self.hide(), do()))
            column.addWidget(made)
            self.buttons.append(made)
        self.hide()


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
        self.menu = Menu([("Nap", self.napping.emit), ("Settings", self.gear.emit), ("-", None),
                          ("Quit Chel", self.quitting.emit)])
        self.nap = self.menu.buttons[0]
        self.more = button("More", self.open_menu, MORE)
        row = QHBoxLayout(self, spacing=8)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.input)
        row.addWidget(self.more)

    def send(self):
        text = self.input.text().strip()
        self.input.clear()
        if text:
            self.typed.emit(text)

    @property
    def menu_open(self):
        return not self.menu.isHidden()  # she stays open while it is

    def open_menu(self):
        """Open or close the menu: inside her, just above the button, right edges together."""
        if self.menu_open:
            self.menu.hide()
            return
        inside = self.parentWidget() or self
        if self.menu.parentWidget() is not inside:
            self.menu.setParent(inside)
        self.menu.adjustSize()
        corner = self.mapTo(inside, QPoint(self.width(), 0))
        self.menu.move(corner.x() - self.menu.width(), corner.y() - self.menu.height() - 6)
        self.menu.show()
        self.menu.raise_()

    def asleep(self, off):
        """Nap becomes Wake up while everything is switched off."""
        self.nap.setText("Wake up" if off else "Nap")
