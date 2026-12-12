"""What you see of her when she opens, besides the tool tabs: her words (the Chel tab), and the row at the bottom of every tab
to talk to her: the input, Nap and the gear.

Every tab is a widget with wanted_height(napping) and move_on(dt), see window.py."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QFrame, QLineEdit, QPushButton, QVBoxLayout, QWidget

HINT = "Hold right Ctrl and talk, or type."
LONGEST = 400  # letters of her answer that fit. Of a longer one you see the end
WIDE = 308  # how wide the tabs are, in pixels
LOWEST = 42  # the place for her words is at least this high
MORE, CLOSE = "\ue712", "\ue711"  # three dots, in Segoe Fluent Icons: the menu with Nap, Settings and Quit
MENU_STYLE = """
QFrame#menu { background: #1c1c1e; border: 1px solid #3a3a3c; border-radius: 22px; }
QFrame#menu QPushButton { background: transparent; border: none; border-radius: 16px; color: #ffffff; font-size: 13px;
                          padding: 0 12px; min-height: 32px; max-height: 32px; }
QFrame#menu QPushButton:hover { background: #3a3a3c; }
QFrame#menu QPushButton#quit { color: #ff6961; }
"""


class Menu(QFrame):
    """What "⋯" shows: Nap (or Wake up), Settings and Quit Chel, in the row where the input is, while it is open.
    Not a menu above it: a window of its own hid behind her, and one drawn above covered her tabs (11 December)."""

    def __init__(self, items):
        super().__init__()
        self.setObjectName("menu")
        self.setStyleSheet(MENU_STYLE)
        self.setFixedHeight(44)
        row = QHBoxLayout(self, spacing=4)
        row.setContentsMargins(6, 6, 6, 6)
        self.buttons = []
        for words, do in items:
            made = QPushButton(words)
            made.setFocusPolicy(Qt.NoFocus)
            made.setCursor(Qt.PointingHandCursor)
            if words.startswith("Quit"):
                made.setObjectName("quit")
            made.clicked.connect(lambda _=False, do=do: do())
            row.addWidget(made, 1)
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
    """The Chel tab: what she says or does. At the very first start: "Do you want to talk to me?" with Yes and Not now."""
    answered = Signal(bool)  # the first-start question: True for Yes

    def __init__(self):
        super().__init__()
        self.setFixedWidth(WIDE)
        self.label = QLabel(HINT, alignment=Qt.AlignHCenter | Qt.AlignTop, wordWrap=True, textFormat=Qt.PlainText)
        self.question = QWidget()
        ask = QVBoxLayout(self.question, spacing=10)
        ask.setContentsMargins(0, 4, 0, 0)
        self.asking = QLabel("Hi, I'm Chel. Do you want to talk to me?", alignment=Qt.AlignHCenter, wordWrap=True)
        self.asking.setStyleSheet("font-size: 15px; font-weight: 600;")
        self.cost = QLabel("", alignment=Qt.AlignHCenter, wordWrap=True)
        self.cost.setStyleSheet("color: #8e8e93; font-size: 12px;")
        buttons = QHBoxLayout(spacing=8)
        self.yes = QPushButton("Yes")
        self.yes.setObjectName("main")
        self.not_now = QPushButton("Not now")
        for one, answer in ((self.not_now, False), (self.yes, True)):
            one.setFocusPolicy(Qt.NoFocus)
            one.setCursor(Qt.PointingHandCursor)
            one.clicked.connect(lambda _=False, answer=answer: self.answer(answer))
            buttons.addWidget(one, 1)
        for one in (self.asking, self.cost):
            ask.addWidget(one)
        ask.addLayout(buttons)
        self.question.hide()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self.label)
        column.addWidget(self.question)

    def ask_first(self, cost):
        """The first-start question. cost: what Yes means, like "I'd download 3.3 GB for that. You can keep using your PC." """
        self.cost.setText(cost)
        self.label.hide()
        self.question.show()

    def answer(self, yes):
        self.question.hide()
        self.label.show()
        self.answered.emit(yes)

    def say(self, text):
        """Show a text above the input."""
        self.label.setText(text if len(text) <= LONGEST else "..." + text[-LONGEST:].partition(" ")[2])

    def height_of_words(self):
        if not self.question.isHidden():
            return self.question.sizeHint().height()
        return max(LOWEST, self.label.heightForWidth(WIDE))

    def wanted_height(self, napping):
        return self.height_of_words()

    def move_on(self, dt):
        if self.question.isHidden():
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
        self.menu = Menu([("Nap", self.picked(self.napping)), ("Settings", self.picked(self.gear)),
                          ("Quit Chel", self.picked(self.quitting))])
        self.nap = self.menu.buttons[0]
        self.more = button("More", self.open_menu, MORE)
        row = QHBoxLayout(self, spacing=8)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.input)
        row.addWidget(self.menu)
        row.addWidget(self.more)

    def send(self):
        text = self.input.text().strip()
        self.input.clear()
        if text:
            self.typed.emit(text)

    @property
    def menu_open(self):
        return not self.menu.isHidden()  # she stays open while it is

    def picked(self, signal):
        """A choice in the menu: close it, then do it."""
        return lambda: (self.close_menu(), signal.emit())

    def open_menu(self):
        """"⋯" swaps the input for the menu, and back."""
        if self.menu_open:
            self.close_menu()
            return
        self.input.hide()
        self.menu.show()
        self.more.setText(CLOSE)  # the same button closes it: "⋯" becomes "✕", in the menu's colour
        self.more.setToolTip("Close the menu")
        self.more.setStyleSheet("QPushButton { background: #3a3a3c; }")

    def close_menu(self):
        self.menu.hide()
        self.input.setVisible(not getattr(self, "without_ai", False))
        self.more.setText(MORE)
        self.more.setToolTip("More")
        self.more.setStyleSheet("")

    def asleep(self, off):
        """Nap becomes Wake up while everything is switched off."""
        self.nap.setText("Wake up" if off else "Nap")

    def no_ai(self, on):
        """Her AI is switched off: no input to type to her, and no Nap. "⋯" still has Settings and Quit Chel."""
        self.input.setVisible(not on and not self.menu_open)
        self.nap.setVisible(not on)
        self.without_ai = on
