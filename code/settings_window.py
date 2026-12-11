"""Her settings window: a list of pages on the left, the page you picked on the right. Each page is its own file.

It opens from the gear on the island and from her icon next to the clock, and by itself on Components
when she can't wake up without her parts."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QListWidget, QScrollArea, QStackedWidget, QWidget

from chel_page import ChelPage
from island import font
from looks import STYLE
from memories_page import MemoriesPage
from music_page import MusicPage
from workshop import ComponentsPage

SIZE = 820, 740  # how big the window opens
SMALLEST = 640, 420  # how small you can make it
LIST = 170  # how wide the list of pages is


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
        self.chel, self.memories, self.music, self.components = ChelPage(face), MemoriesPage(), MusicPage(), ComponentsPage()
        self.pages = {"chel": self.chel, "memories": self.memories, "music": self.music, "components": self.components}

        self.list = QListWidget()
        self.list.setFixedWidth(LIST)
        self.list.setAccessibleName("Pages")
        self.stack = QStackedWidget()
        for page, name in zip(self.pages.values(), ("Chel", "Memories", "Music", "Components")):
            self.list.addItem(name)
            if page in (self.chel, self.music):  # the others scroll by themselves
                page.setObjectName("inside")
                page.setAttribute(Qt.WA_StyledBackground)
                scroll = QScrollArea(widgetResizable=True, horizontalScrollBarPolicy=Qt.ScrollBarAlwaysOff)
                scroll.setWidget(page)
                page = scroll
            self.stack.addWidget(page)
        self.list.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.list.setCurrentRow(0)
        row = QHBoxLayout(self, spacing=0)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.list)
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
