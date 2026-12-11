"""The Music page of her settings window: whether she shows and knows what plays. music.py reads it, music_view.py shows it."""

from PySide6.QtWidgets import QWidget

import settings
from looks import Card, Row, Switch, page
from settings import SETTINGS, values

ABOUT = ("The song from any player, like Spotify or a browser: a Music tab when she opens, small bars next to her eyes, "
         "and she knows it when you ask \"what's this song?\".")


class MusicPage(QWidget):
    def __init__(self):
        super().__init__()
        column = page("Music", self)
        self.show_it = Switch(SETTINGS["music"][0])
        self.show_it.toggled.connect(self.change)
        column.addSpacing(12)
        column.addWidget(Card(Row(SETTINGS["music"][0], ABOUT, self.show_it, "\ue8d6")))
        column.addStretch()

    def showEvent(self, event):
        self.show_it.blockSignals(True)
        self.show_it.setChecked(values["music"])
        self.show_it.blockSignals(False)
        super().showEvent(event)

    def change(self, on):
        values["music"] = on
        settings.save()
