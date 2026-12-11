"""The row next to her eyes, after a running timer (ticking.py): the system monitor's warning, Claude, the calendar, the
music and the alerts, like live activities.

Things that last (Claude working, the music bars, a low battery) share it, at most three with the timer. A one-off (the
charger, headphones, the volume, Claude is done or needs you) has it alone for its seconds; the lasting ones come back after.
A running timer stays first while a one-off shows. A timer that rings or a reminder has her body alone (island.py).

Each thing in it has shown(), width(), draw(p, body, start, ready), text(), brings_out() (it brings her out while she is shy)
and one_off()."""

MOST = 3  # things next to her eyes at once, a running timer included


class Row:
    def __init__(self, items):
        self.items = items  # in the order they show
        self.chosen = []

    def update(self, room=MOST):
        """Pick what shows now. room: how many lasting things fit (a running timer takes one)."""
        shown = [one for one in self.items if one.shown()]
        once = [one for one in shown if one.one_off()]
        self.chosen = once[:1] or [one for one in shown if not one.one_off()][:max(0, room)]

    def shown(self):
        return bool(self.chosen)

    def width(self):
        return sum(one.width() for one in self.chosen)

    def text(self):
        """Changes when she has to be drawn again."""
        return " ".join(one.text() for one in self.chosen)

    def brings_out(self):
        return any(one.brings_out() for one in self.chosen)

    def draw(self, p, body, start, ready):
        for one in self.chosen:
            one.draw(p, body, start, ready)
            start += one.width()
