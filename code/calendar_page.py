"""The Calendar page of her settings window: whether the Calendar tab and the item next to her eyes show, and his Google
sign-in. google_signin.py signs in, google_calendar.py reads.

Chel's own Google app comes with her (google_signin.CLIENT), so you only sign in. A copy of her without it says so."""

import threading

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QWidget

import google_calendar
import google_signin
import settings
from looks import Card, Row, Switch, button, page
from settings import SETTINGS, values

CALENDAR = "\ue787"  # an icon in Segoe Fluent Icons
# Each switch: its description, and its icon
ABOUT = {
    "calendar": ("A Calendar tab with your Google Calendar and her reminders.", CALENDAR),
    "calendar beside": ("An event starting in the next 15 minutes shows next to her eyes.", "\ue823"),
}
MISSING = "Google Calendar isn't included in this copy of Chel."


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
        # The sign-in, with what it says in the row
        self.sign = button("Sign in with Google", self.sign_in_or_out, main=True)
        self.account = Row("Google Calendar", "", self.sign, CALENDAR)
        self.who = self.account.about
        self.why = ""  # what went wrong the last time
        self.waiting = False
        google = Card(self.account)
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
        self.sign.setVisible(has_client)
        self.sign.setEnabled(not self.waiting)
        self.sign.setText("Sign out" if signed else "Sign in with Google")
        self.sign.setObjectName("" if signed else "main")
        self.sign.setStyle(self.sign.style())  # so the new look shows
        if not has_client:
            words = MISSING
        elif self.waiting:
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
