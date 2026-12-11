"""The Alerts page of her settings window: which alerts show next to her eyes. alerts.py reads it, alerting.py shows it."""

from PySide6.QtWidgets import QWidget

import settings
from looks import Card, Row, Switch, page
from settings import SETTINGS, values

# Each switch: its description, and its icon in Segoe Fluent Icons
ABOUT = {
    "alert battery": ("Under 20% it stays next to her eyes until you plug in, and under 10% she looks sleepy.", "\ue859"),
    "alert charger": ("A green bolt for a moment when you plug in.", "\ue945"),
    "alert headphones": ("When the sound moves to headphones or other speakers.", "\ue7f6"),
    "alert volume": ("The new volume for a moment, when you or she change it.", "\ue767"),
}


class AlertsPage(QWidget):
    def __init__(self):
        super().__init__()
        column = page("Alerts", self)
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
