"""Her settings window: a list of pages on the left, the page you picked on the right. Each page is its own file.

It opens from the gear on the island and from her icon next to the clock, and by itself on Components
when she can't wake up without her parts."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (QHBoxLayout, QListWidget, QListWidgetItem, QScrollArea, QStackedWidget, QStyle,
                               QStyledItemDelegate, QVBoxLayout, QWidget)

import looks
from alerts_page import AlertsPage
from calendar_page import CalendarPage
from chel_page import ChelPage
from claude_page import ClaudePage
import spark
from island import font
from looks import STYLE
from memories_page import MemoriesPage
from music_page import MusicPage
from system_page import SystemPage
from workshop import ComponentsPage

SIZE = 820, 740  # how big the window opens
SMALLEST = 640, 420  # how small you can make it
LIST = 220  # how wide the list of pages is
# Each page: its name in the list, and its icon in Segoe Fluent Icons
NAMES = {"chel": ("Chel", "\ue76e"), "memories": ("Memories", "\ue8f1"), "music": ("Music", "\ue8d6"),
         "alerts": ("Alerts", "\uea8f"), "claude": ("Claude Code", spark.SPARK),
         "calendar": ("Calendar", "\ue787"), "system": ("System", "\ue9d9"),
         "components": ("Components", "\uea86")}
MARK = 3, 16  # the accent line left of the open page, wide and high


class PageLook(QStyledItemDelegate):
    """How a page in the list looks: its icon and name, and the open one filled, with a short accent line, as in Windows 11."""

    def paint(self, p, option, index):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        box = QRectF(option.rect).adjusted(8, 2, -8, -2)
        on, hover = option.state & QStyle.State_Selected, option.state & QStyle.State_MouseOver
        if on or hover:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(looks.CARD_HOVER if on else looks.CARD))
            p.drawRoundedRect(box, looks.SMALL_ROUND, looks.SMALL_ROUND)
        if on:
            p.setBrush(QColor(looks.ACCENT))
            p.drawRoundedRect(QRectF(box.left(), box.center().y() - MARK[1] / 2, *MARK), MARK[0] / 2, MARK[0] / 2)
        spark.icon(p, QRectF(box.left() + 14, box.top(), 20, box.height()), index.data(Qt.UserRole), QColor(looks.TEXT))
        p.setPen(QColor(looks.TEXT))  # again: the icon doesn't leave its pen, and the filled box had none
        p.setFont(font(14))
        p.drawText(box.adjusted(48, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, index.data(Qt.DisplayRole))
        p.restore()

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(40)
        return size


class SettingsWindow(QWidget):
    def __init__(self, face):
        super().__init__(None, Qt.Window)
        self.setObjectName("window")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("Chel")
        self.setFont(font(13))
        self.setStyleSheet(STYLE)
        self.resize(*SIZE)
        self.setMinimumSize(*SMALLEST)
        self.chel, self.memories, self.music, self.alerts = ChelPage(face), MemoriesPage(), MusicPage(), AlertsPage()
        self.claude, self.calendar, self.system, self.components = ClaudePage(), CalendarPage(), SystemPage(), ComponentsPage()
        self.pages = {"chel": self.chel, "memories": self.memories, "music": self.music, "alerts": self.alerts, "claude": self.claude,
                      "calendar": self.calendar, "system": self.system, "components": self.components}

        self.list = QListWidget()
        self.list.setAccessibleName("Pages")
        self.list.setItemDelegate(PageLook(self.list))
        self.list.setMouseTracking(True)
        self.stack = QStackedWidget()
        for key, page in self.pages.items():
            name, icon = NAMES[key]
            item = QListWidgetItem(name)
            item.setData(Qt.UserRole, icon)
            self.list.addItem(item)
            if page in (self.chel, self.music, self.alerts, self.claude):  # the others scroll by themselves
                page.setObjectName("inside")
                page.setAttribute(Qt.WA_StyledBackground)
                scroll = QScrollArea(widgetResizable=True, horizontalScrollBarPolicy=Qt.ScrollBarAlwaysOff)
                scroll.setWidget(page)
                page = scroll
            self.stack.addWidget(page)
        self.list.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.list.setCurrentRow(0)
        side = QWidget()
        side.setFixedWidth(LIST)
        column = QVBoxLayout(side, spacing=8)
        column.setContentsMargins(0, 18, 0, 0)
        name = looks.text("Chel", big=13)
        name.setContentsMargins(22, 0, 0, 6)
        column.addWidget(name)
        column.addWidget(self.list, 1)
        row = QHBoxLayout(self, spacing=0)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(side)
        row.addWidget(self.stack, 1)

    def page(self):
        """The name of the page you see."""
        return list(self.pages)[self.list.currentRow()]

    def open(self, page=""):
        """Show the window on this page, or on the one you saw last."""
        if page:
            self.list.setCurrentRow(list(self.pages).index(page))
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()
