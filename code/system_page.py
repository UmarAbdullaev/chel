"""The System page of her settings window: whether the System tab shows, and the warning next to her eyes.
system.py reads the PC, system_view.py and systeming.py show it."""

from PySide6.QtWidgets import QWidget

import settings
import system
from looks import Card, Row, Switch, page
from settings import SETTINGS, values

# Each switch: its description, and its icon in Segoe Fluent Icons
ABOUT = {
    "system": ("A System tab: CPU, memory, the video card, the busiest apps and what Chel uses.", "\ue9d9"),
    "system warnings": ("When the CPU or memory stays at 90% or more for about a minute, it shows next to her eyes.", "\ue7ba"),
}


class SystemPage(QWidget):
    def __init__(self):
        super().__init__()
        column = page("System", self)
        self.switches = {}
        card = None
        for key, (about, icon) in ABOUT.items():
            switch = Switch(SETTINGS[key][0])
            switch.toggled.connect(lambda on, key=key: self.change(key, on))
            self.switches[key] = switch
            row = Row(SETTINGS[key][0], about, switch, icon)
            if card:
                card.add(row)
            else:
                card = Card(row)
        column.addSpacing(12)
        column.addWidget(card)
        column.addStretch()
        self.refresh()

    def refresh(self):
        """The switches as they are saved."""
        for key, switch in self.switches.items():
            switch.blockSignals(True)
            switch.setChecked(values[key])
            switch.blockSignals(False)

    def showEvent(self, event):
        self.refresh()
        super().showEvent(event)

    def change(self, key, on):
        values[key] = on
        settings.save()
        if key == "system warnings":
            system.reset()  # an old warning doesn't come back
            system.wake.set()  # the reader may be waiting for this
