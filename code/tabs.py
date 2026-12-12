"""The row of tabs on top when she opens, in the middle. The open one is a filled pill with its icon and name; the others
are round icons, their names on hover (11 December: five tabs didn't fit with every name). It only shows when there is
more than one tab."""

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QWidget

from island import font
import spark

HIGH = 30  # pixels
SIDE = 12  # room left and right of a tab's icon and name
ICON_SIZE = 15  # the icons' font size, in pixels
NAMES = {"talk": ("Chel", "\ue8bd"), "music": ("Music", "\ue8d6"), "claude": ("Claude", spark.SPARK),
         "calendar": ("Calendar", "\ue787"), "system": ("System", "\ue9d9"), "shelf": ("Shelf", "\ue7b8"),
         "clips": ("Clipboard", "\ue77f")}  # each tab's name, and its icon in Segoe Fluent Icons
OPEN, SHUT = QColor("#2c2c2e"), QColor("#8e8e93")  # the open tab's background, and the colour of the others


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
        if not self.isChecked():
            return QSize(HIGH, HIGH)  # only the icon
        return QSize(round(SIDE + ICON_SIZE + 6 + QFontMetricsF(font(13, QFont.DemiBold)).horizontalAdvance(self.name) + SIDE), HIGH)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isChecked()
        if on or self.underMouse():
            p.setPen(Qt.NoPen)
            p.setBrush(OPEN if on else QColor("#1c1c1e"))
            p.drawRoundedRect(QRectF(self.rect()), HIGH / 2, HIGH / 2)
        p.setPen(QColor("#ffffff") if on else SHUT)
        if not on:  # only the icon, in the middle
            spark.icon(p, QRectF(0, 0, self.width(), HIGH), self.icon, p.pen().color(), ICON_SIZE)
            p.end()
            return
        spark.icon(p, QRectF(SIDE, 0, ICON_SIZE, HIGH), self.icon, p.pen().color(), ICON_SIZE)
        p.setFont(font(13, QFont.DemiBold))
        p.drawText(QRectF(SIDE + ICON_SIZE + 6, 0, self.width(), HIGH), Qt.AlignVCenter | Qt.AlignLeft, self.name)
        p.end()


class Tabs(QWidget):
    picked = Signal(str)  # you clicked a tab

    def __init__(self, names):
        super().__init__()
        self.setFixedHeight(HIGH)
        self.tabs = {}
        row = QHBoxLayout(self, spacing=4)
        row.setContentsMargins(0, 0, 0, 0)
        row.addStretch()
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
