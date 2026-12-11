"""The Calendar page of her settings window: whether the Calendar tab and the item next to her eyes show, and his Google
sign-in. google_signin.py signs in, google_calendar.py reads. Setup steps: docs/google-calendar-setup.md."""

import threading
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QFileDialog, QWidget

import google_calendar
import google_signin
import settings
from looks import Card, Row, Switch, button, page, text
from settings import SETTINGS, values

# Each switch: its description, and its icon in Segoe Fluent Icons
ABOUT = {
    "calendar": ("A Calendar tab with your Google Calendar and her reminders.", ""),
    "calendar beside": ("An event starting in the next 15 minutes shows next to her eyes.", ""),
}
SEVEN_DAYS = ("While your Google app is in testing, Google signs you out after 7 days. "
              "See docs/google-calendar-setup.md.")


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
        self.choose = button("Choose Google client file…", self.pick_file)
        self.sign = button("Sign in with Google", self.sign_in_or_out, main=True)
        self.who = text("")
        self.why = ""  # what went wrong the last time
        self.waiting = False
        google = Card(Row("Google", "", self.choose, ""), Row("Account", "", self.sign, ""))
        column.addSpacing(12)
        column.addWidget(card)
        column.addSpacing(12)
        column.addWidget(google)
        column.addWidget(self.who)
        column.addWidget(text(SEVEN_DAYS, "second"))
        column.addStretch()
        self.done = Done()
        self.done.signed.connect(self.signed)
        self.refresh()

    def refresh(self):
        """The switches as saved, and the sign-in as it is now."""
        for key, switch in self.switches.items():
            switch.blockSignals(True)
            switch.setChecked(values[key])
            switch.blockSignals(False)
        has_client, signed = google_signin.client() is not None, google_signin.signed_in()
        self.sign.setEnabled(has_client and not self.waiting)
        self.sign.setText("Sign out" if signed else "Sign in with Google")
        if self.waiting:
            words = "Signing in… finish it in your browser."
        elif signed:
            who = google_calendar.primary()
            words = f"Signed in as {who}" if who else "Signed in"
        elif google_calendar.problem == "signed out":
            words = "Sign in again: Google ended the sign-in."
        elif self.why:
            words = f"Couldn't sign in: {self.why}."
        elif not has_client:
            words = "First choose the Google client file you downloaded (see docs/google-calendar-setup.md)."
        else:
            words = "Not signed in."
        self.who.setText(words)

    def showEvent(self, event):
        self.refresh()
        super().showEvent(event)

    def change(self, key, on):
        values[key] = on
        settings.save()

    def pick_file(self):
        name, _ = QFileDialog.getOpenFileName(self, "Google client file", str(Path.home() / "Downloads"), "JSON (*.json)")
        if name:
            self.why = "" if google_signin.take_client_file(Path(name)) else "that isn't a Google desktop client file"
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
