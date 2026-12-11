"""The row of tabs on top when she opens: an icon for each tool, and the open one also has its name.
It only shows when there is more than one tab (now: while something is in a player)."""

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QWidget

from island import font

HIGH = 30  # pixels
ICON_SIZE = 15  # the icons' font size, in pixels
NAMES = {"talk": ("Chel", ""), "music": ("Music", "")}  # each tab's name, and its icon in Segoe Fluent Icons
OPEN, SHUT = QColor("#2c2c2e"), QColor("#9a9a9a")  # the open tab's background, and the colour of the others' icons


def icon_font():
    made = QFont(["Segoe Fluent Icons", "Segoe MDL2 Assets"])
    made.setPixelSize(ICON_SIZE)
    return made


class Tab(QAbstractButton):
    def __init__(self, name):
        super().__init__()
        self.name, self.icon = NAMES[name]
        self.setCheckable(True)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(self.name)
        self.setAccessibleName(self.name)
        self.toggled.connect(lambda _: self.updateGeometry())

    def sizeHint(self):
        wide = HIGH
        if self.isChecked():
            wide += QFontMetricsF(font(13)).horizontalAdvance(self.name) + 8
        return QSize(round(wide), HIGH)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isChecked()
        if on or self.underMouse():
            p.setPen(Qt.NoPen)
            p.setBrush(OPEN if on else QColor("#1c1c1e"))
            p.drawRoundedRect(QRectF(self.rect()), HIGH / 2, HIGH / 2)
        p.setPen(QColor("#ffffff") if on else SHUT)
        p.setFont(icon_font())
        p.drawText(QRectF(0, 0, HIGH, HIGH), Qt.AlignCenter, self.icon)
        if on:
            p.setFont(font(13))
            p.drawText(QRectF(HIGH - 4, 0, self.width() - HIGH + 4, HIGH), Qt.AlignVCenter | Qt.AlignLeft, self.name)
        p.end()


class Tabs(QWidget):
    picked = Signal(str)  # you clicked a tab

    def __init__(self, names):
        super().__init__()
        self.setFixedHeight(HIGH)
        self.tabs = {}
        row = QHBoxLayout(self, spacing=4)
        row.setContentsMargins(0, 0, 0, 0)
        for name in names:
            tab = Tab(name)
            tab.clicked.connect(lambda _, name=name: self.picked.emit(name))
            row.addWidget(tab)
            self.tabs[name] = tab
        row.addStretch()

    def show_these(self, names, open):
        """Which tabs are there, and which one is open."""
        for name, tab in self.tabs.items():
            tab.setVisible(name in names)
            if tab.isChecked() != (name == open):
                tab.setChecked(name == open)
