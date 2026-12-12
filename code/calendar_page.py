"""The Calendar page of her settings window: whether the Calendar tab and the item next to her eyes show, and his Google
sign-in. google_signin.py signs in, google_calendar.py reads.

Before Google is set up, the page shows how to set it up and where to choose the file Google gives at the end. After
that, only the sign-in. The setup steps: docs/google-calendar-setup.md."""

import threading
from pathlib import Path

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileDialog, QWidget

import google_calendar
import google_signin
import settings
from looks import Card, Row, Switch, button, page
from settings import SETTINGS, values

CALENDAR, FILE = "\ue787", "\ue8e5"  # icons in Segoe Fluent Icons
# Each switch: its description, and its icon
ABOUT = {
    "calendar": ("A Calendar tab with your Google Calendar and her reminders.", CALENDAR),
    "calendar beside": ("An event starting in the next 15 minutes shows next to her eyes.", "\ue823"),
}
GUIDE = Path(__file__).parents[1] / "docs" / "google-calendar-setup.md"  # the one-time Google setup
FILE_ABOUT = "The file Google gives you at the end of the setup."


class Done(QObject):
    signed = Signal(str)  # the sign-in thread is done: "" or why not


class CalendarPage(QWidget):
    def __init__(self):
        super().__init__()
        column = page("Calendar", self)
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
        # Not set up yet: how to set it up, and the file Google gives at the end
        self.guide = button("How to set it up", self.open_guide, main=True)
        self.setup = Row("Google Calendar", "Set it up once, about 10 minutes. Then it's a normal sign-in.",
                         self.guide, CALENDAR)
        self.choose = button("Choose file…", self.pick_file)
        self.file_row = Row("Client file", FILE_ABOUT, self.choose, FILE)
        # Set up: only the sign-in, with what it says in the row
        self.sign = button("Sign in with Google", self.sign_in_or_out, main=True)
        self.account = Row("Google Calendar", "", self.sign, CALENDAR)
        self.who = self.account.about
        self.why = ""  # what went wrong the last time
        self.waiting = False
        google = Card(self.setup)
        google.add(self.file_row)
        google.add(self.account)
        column.addSpacing(12)
        column.addWidget(card)
        column.addSpacing(12)
        column.addWidget(google)
        column.addStretch()
        self.done = Done()
        self.done.signed.connect(self.signed)
        self.refresh()

    def refresh(self):
        """The switches as saved, and the Google part as it is now."""
        for key, switch in self.switches.items():
            switch.blockSignals(True)
            switch.setChecked(values[key])
            switch.blockSignals(False)
        has_client, signed = google_signin.client() is not None, google_signin.signed_in()
        self.setup.setVisible(not has_client)
        self.file_row.setVisible(not has_client)
        self.account.setVisible(has_client)
        self.sign.setEnabled(not self.waiting)
        self.sign.setText("Sign out" if signed else "Sign in with Google")
        self.sign.setObjectName("" if signed else "main")
        self.sign.setStyle(self.sign.style())  # so the new look shows
        if self.waiting:
            words = "Signing in… finish it in your browser."
        elif signed:
            who = google_calendar.primary()
            words = f"Signed in as {who}" if who else "Signed in"
        elif google_calendar.problem == "signed out":
            words = "Google ended the sign-in. Sign in again."
        elif self.why:
            words = f"Couldn't sign in: {self.why}."
        else:
            words = "Not signed in."
        self.account.say(words)

    def showEvent(self, event):
        self.refresh()
        super().showEvent(event)

    def change(self, key, on):
        values[key] = on
        settings.save()

    def open_guide(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(GUIDE)))

    def pick_file(self):
        name, _ = QFileDialog.getOpenFileName(self, "Google client file", str(Path.home() / "Downloads"), "JSON (*.json)")
        if name:
            right = google_signin.take_client_file(Path(name))
            self.file_row.say(FILE_ABOUT if right else "That isn't it: choose the JSON of a Desktop app client.")
            self.refresh()

    def sign_in_or_out(self):
        if google_signin.signed_in():
            google_calendar.forget()
            threading.Thread(target=google_signin.sign_out, daemon=True, name="google sign-out").start()
            self.refresh()
            return
        self.waiting, self.why = True, ""
        self.refresh()
        threading.Thread(target=lambda: self.done.signed.emit(google_signin.sign_in()), daemon=True,
                         name="google sign-in").start()

    def signed(self, why):
        self.waiting, self.why = False, why
        if not why:
            google_calendar.signed_in_again()
        self.refresh()
