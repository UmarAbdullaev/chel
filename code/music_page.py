"""The Music page of her settings window: whether she shows and knows what plays. music.py reads it, music_view.py shows it."""

from PySide6.QtWidgets import QVBoxLayout, QWidget

import settings
from looks import Check, text
from settings import SETTINGS, values


class MusicPage(QWidget):
    def __init__(self):
        super().__init__()
        column = QVBoxLayout(self, spacing=6)
        column.setContentsMargins(24, 20, 24, 24)
        column.addWidget(text("Music", big=20))
        column.addSpacing(8)
        self.show_it = Check(SETTINGS["music"][0])
        self.show_it.setAccessibleName(SETTINGS["music"][0])
        self.show_it.toggled.connect(self.change)
        column.addWidget(self.show_it)
        column.addWidget(text("The song from any player, like Spotify or a browser: a Music tab when she opens, small bars "
                              "next to her eyes, and she knows it when you ask \"what's this song?\".", "faint"))
        column.addStretch()

    def showEvent(self, event):
        self.show_it.blockSignals(True)
        self.show_it.setChecked(values["music"])
        self.show_it.blockSignals(False)
        super().showEvent(event)

    def change(self, on):
        values["music"] = on
        settings.save()
