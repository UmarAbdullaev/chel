"""The Claude Code page of her settings window: the Claude tab, whether she says it out loud, and plan limits.
claude.py reads the sessions, claude_view.py and clauding.py show them, limits.py does the plan limits."""

from PySide6.QtWidgets import QWidget

import claude
import limits
import log
import settings
from looks import Card, Row, Switch, page, text
from settings import SETTINGS, values

# Each switch: its description, and its icon in Segoe Fluent Icons
ABOUT = {
    "claude": ("Each Claude Code session on this PC, in a Claude tab and next to her eyes: working, waiting for you, done.",
               "\ue943"),
    "claude aloud": ("She says when a session is done or needs you, unless you are in its window or in a game.", "\ue767"),
    "claude limits": ("How much of your 5-hour and weekly limits you used, from Claude Code's status line. Only for Pro, "
                      "Max and Ultra plans. Switching it on changes Claude Code's status line setting; off puts it back.",
                      "\ue9d2"),
}
MISSING = "Claude Code isn't on this PC."


class ClaudePage(QWidget):
    def __init__(self):
        super().__init__()
        column = page("Claude Code", self)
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
        self.missing = text(MISSING)
        column.addSpacing(12)
        column.addWidget(self.missing)
        column.addWidget(card)
        column.addStretch()
        self.refresh()

    def refresh(self):
        """The switches as they are saved, greyed out without Claude Code."""
        there = claude.found()
        for key, switch in self.switches.items():
            switch.blockSignals(True)
            switch.setChecked(values[key])
            switch.blockSignals(False)
            switch.setEnabled(there)
        self.missing.setVisible(not there)

    def showEvent(self, event):
        self.refresh()
        super().showEvent(event)

    def change(self, key, on):
        if key == "claude limits":
            try:
                limits.switch_on() if on else limits.switch_off()
            except (OSError, ValueError) as error:  # Claude Code's settings file can't be read or written
                log.write(f"plan limits: couldn't switch {'on' if on else 'off'} ({type(error).__name__}: {error})")
                self.refresh()
                return
        values[key] = on
        settings.save()
