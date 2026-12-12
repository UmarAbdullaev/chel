"""The System tab: how hard the PC works, and who makes it work. Two sides, like the Calendar (Umar, 11 December): on the
left four rings (CPU, memory, GPU, GPU memory), what Chel herself uses, and the disk and network; on the right the nine
busiest apps (click CPU or Memory to sort).

system.py reads Windows in its own thread; this only draws what it read last. Watch only: no "End task"."""

from PySide6.QtCore import QFileInfo, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QFileIconProvider, QWidget

import system
from island import font
from talk import WIDE

MOST = 9  # apps in the list
LEFT = 220  # pixels, the left side: the rings, Chel, disk and network (as wide as the Calendar's)
GAP = 18  # between the two sides
WIDTH = LEFT + GAP + WIDE  # 546, like the Calendar
RING = 56  # pixels across a ring
ARC = 4  # how thick its line is
RINGS_HIGH = RING + 40  # a ring, its name and the faint line under it
RINGS_GAP = 8  # between the two rows of rings
CHEL_TOP = 2 * RINGS_HIGH + RINGS_GAP + 14
FOOT_TOP = CHEL_TOP + 50
HEAD_TOP = 0  # the list's header, on the right
ROW_HIGH = 30  # one app
ROWS_TOP = HEAD_TOP + 24
HIGH = max(FOOT_TOP + 38, ROWS_TOP + MOST * ROW_HIGH)
EASE = .3  # seconds for a ring to reach a new number
RIGHT = LEFT + GAP  # where the list starts
CPU_X, MEMORY_X = WIDTH - 118, WIDTH - 64  # where the two number columns start
TEXT, FAINT, FAINTER = QColor("#ffffff"), QColor("#8e8e93"), QColor("#48484a")
TRACK = QColor("#2c2c2e")
BLUE, AMBER, RED = QColor("#0a84ff"), QColor("#ffc36b"), QColor("#ff6b6b")
EYES = QColor("#2f9ffb")  # her eyes' blue
DASH = "–"
DOWN, UP = "↓", "↑"
MB = 1024 ** 2


def rate(bytes_a_second):
    """1.2 MB/s or 40 KB/s"""
    if bytes_a_second >= MB:
        return f"{bytes_a_second / MB:.1f} MB/s"
    return f"{bytes_a_second / 1024:.0f} KB/s"


def gb(number):
    """19.5 or 32: whole numbers without .0"""
    return f"{number:.0f}" if number >= 10 and abs(number - round(number)) < .05 else f"{number:.1f}"


class SystemView(QWidget):
    def __init__(self, read=system.now):
        super().__init__()
        self.read = read
        self.reading = None
        self.sort = "cpu"
        self.shown = {"cpu": None, "memory": None, "gpu": None, "gpu memory": None}  # what the rings show now, moving
        self.icons = {}  # path -> its icon
        self.setFixedSize(WIDTH, HIGH)
        self.setCursor(Qt.ArrowCursor)

    def there(self):
        """The System tab is always there while its switch is on (like the Calendar)."""
        return True

    def wanted_height(self, napping):
        return HIGH

    def wanted_width(self):
        return WIDTH

    def sizeHint(self):
        return QSize(WIDTH, HIGH)

    # What it shows

    def goals(self):
        """Each ring's number now, in percent, or None."""
        r = self.reading
        if not r:
            return dict.fromkeys(self.shown)
        return {"cpu": r.cpu, "memory": r.memory / r.memory_total * 100 if r.memory_total else None, "gpu": r.gpu,
                "gpu memory": r.gpu_memory / r.gpu_total * 100 if r.gpu_memory is not None and r.gpu_total else None}

    def under(self):
        """The faint line under each ring."""
        r = self.reading
        if not r:
            return dict.fromkeys(self.shown, "")
        return {"cpu": "", "memory": f"{gb(r.memory)}/{r.memory_total:.0f} GB",
                "gpu": f"{r.temperature}°C" if r.temperature is not None else "",
                "gpu memory": f"{gb(r.gpu_memory)}/{r.gpu_total:.0f} GB" if r.gpu_memory is not None and r.gpu_total else ""}

    def busiest(self):
        apps = self.reading.apps if self.reading else []
        key = (lambda one: (-one.cpu, -one.memory)) if self.sort == "cpu" else (lambda one: (-one.memory, -one.cpu))
        return sorted(apps, key=key)[:MOST]

    def chel_words(self):
        r = self.reading
        if not r.awake:
            return f"{gb(r.chel_ram)} GB RAM · AI asleep"
        return f"{gb(r.chel_ram)} GB RAM" + (f" · {gb(r.chel_gpu)} GB GPU" if r.chel_gpu is not None else "")

    def foot_words(self):
        """The disk, and the network."""
        r = self.reading
        return f"C: {r.disk_free:.0f} GB free", f"{DOWN} {rate(r.down)}   {UP} {rate(r.up)}"

    def text(self):
        """What it shows, one line for each part. For the tests."""
        names = {"cpu": "CPU", "memory": "Memory", "gpu": "GPU", "gpu memory": "GPU memory"}
        lines = []
        for key, under in self.under().items():
            number = self.shown[key]
            lines.append(f"{names[key]} {DASH if number is None else f'{number:.0f}%'} {under}".rstrip())
        if not self.reading:
            return "\n".join(lines + ["Looking…"])
        lines += [f"{one.name} {one.cpu:.0f}% {one.memory:.1f} GB" for one in self.busiest()]
        lines += [f"Chel  {self.chel_words()}", *self.foot_words()]
        return "\n".join(lines)

    def ring_colour(self, percent):
        if percent is None:
            return TRACK
        return RED if percent >= 90 else AMBER if percent >= 80 else BLUE

    def header(self, name):
        """Where "CPU" and "Memory" are, to click them."""
        return QRectF(CPU_X - 6, HEAD_TOP - 4, 52, 22) if name == "cpu" else QRectF(MEMORY_X - 6, HEAD_TOP - 4, 70, 22)

    def icon(self, path):
        if path not in self.icons:
            self.icons[path] = QFileIconProvider().icon(QFileInfo(path)).pixmap(16, 16) if path else None
        return self.icons[path]

    # Moving

    def move_on(self, dt):
        self.reading = self.read()
        part = 1 if dt >= EASE else dt / EASE
        changed = False
        for key, goal in self.goals().items():
            now = self.shown[key]
            new = goal if goal is None or now is None or part >= 1 else now + (goal - now) * part
            if new is not None and goal is not None and abs(new - goal) < .05:
                new = goal
            if new != now:
                self.shown[key], changed = new, True
        self.update()

    def mousePressEvent(self, event):
        for name in ("cpu", "memory"):
            if self.header(name).contains(event.position()):
                self.sort = name
                self.update()
                return
        super().mousePressEvent(event)

    # Drawing

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self.draw_rings(p)
        if not self.reading:
            p.setFont(font(13))
            p.setPen(FAINT)
            p.drawText(QRectF(RIGHT, HEAD_TOP, WIDE, 20), Qt.AlignLeft | Qt.AlignVCenter, "Looking…")
            p.end()
            return
        self.draw_list(p)
        self.draw_chel(p)
        p.setFont(font(12))
        p.setPen(FAINT)
        for at, words in enumerate(self.foot_words()):
            p.drawText(QRectF(0, FOOT_TOP + at * 18, LEFT, 18), Qt.AlignLeft | Qt.AlignVCenter, words)
        p.end()

    def draw_rings(self, p):
        """Two rows of two, on the left."""
        names = {"cpu": "CPU", "memory": "Memory", "gpu": "GPU", "gpu memory": "GPU memory"}
        column = LEFT / 2
        for at, ((key, name), under) in enumerate(zip(names.items(), self.under().values())):
            middle, top = column * (at % 2) + column / 2, (at // 2) * (RINGS_HIGH + RINGS_GAP)
            box = QRectF(middle - RING / 2 + ARC / 2, top + ARC / 2, RING - ARC, RING - ARC)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(TRACK, ARC, Qt.SolidLine, Qt.RoundCap))
            p.drawEllipse(box)
            number = self.shown[key]
            if number is not None and number > 0:
                p.setPen(QPen(self.ring_colour(number), ARC, Qt.SolidLine, Qt.RoundCap))
                p.drawArc(box, 90 * 16, -round(min(100, number) / 100 * 360 * 16))  # from the top, clockwise
            p.setPen(TEXT if number is not None else FAINT)
            p.setFont(font(15, QFont.DemiBold))
            p.drawText(QRectF(middle - RING / 2, top, RING, RING), Qt.AlignCenter, DASH if number is None else f"{number:.0f}%")
            p.setFont(font(12, QFont.DemiBold))
            p.setPen(TEXT)
            p.drawText(QRectF(middle - column / 2, top + RING + 6, column, 18), Qt.AlignCenter, name)
            p.setFont(font(11))
            p.setPen(FAINT)
            p.drawText(QRectF(middle - column / 2, top + RING + 23, column, 16), Qt.AlignCenter, under)

    def draw_list(self, p):
        p.setFont(font(12))
        p.setPen(FAINT)
        p.drawText(QRectF(RIGHT, HEAD_TOP, 120, 16), Qt.AlignLeft | Qt.AlignVCenter, "Busiest")
        for name, x, words in (("cpu", CPU_X, "CPU"), ("memory", MEMORY_X, "Memory")):
            p.setFont(font(12, QFont.DemiBold if self.sort == name else QFont.Normal))
            p.setPen(TEXT if self.sort == name else FAINT)
            p.drawText(QRectF(x, HEAD_TOP, 60, 16), Qt.AlignLeft | Qt.AlignVCenter, words)
        y = ROWS_TOP
        for one in self.busiest():
            if (icon := self.icon(one.path)) and not icon.isNull():
                p.drawPixmap(RIGHT, round(y + (ROW_HIGH - 16) / 2), icon)
            p.setFont(font(13))
            p.setPen(TEXT)
            room = CPU_X - RIGHT - 26 - 8
            p.drawText(QRectF(RIGHT + 26, y, room, ROW_HIGH), Qt.AlignLeft | Qt.AlignVCenter,
                       p.fontMetrics().elidedText(one.name, Qt.ElideRight, room))
            p.setPen(TEXT if self.sort == "cpu" else FAINT)
            p.drawText(QRectF(CPU_X, y, 50, ROW_HIGH), Qt.AlignLeft | Qt.AlignVCenter, f"{one.cpu:.0f}%")
            p.setPen(TEXT if self.sort == "memory" else FAINT)
            p.drawText(QRectF(MEMORY_X, y, 64, ROW_HIGH), Qt.AlignLeft | Qt.AlignVCenter, f"{one.memory:.1f} GB")
            y += ROW_HIGH

    def eye_size(self):
        """Her little eyes: open while her AI is awake, two short lines while it sleeps."""
        return (6, 10) if self.reading and self.reading.awake else (6, 2)

    def draw_chel(self, p):
        """Her own share, under the rings: her eyes and her name, the numbers under them."""
        p.setPen(Qt.NoPen)
        p.setBrush(TRACK)
        p.drawRect(QRectF(0, CHEL_TOP - 8, LEFT, 1))  # a thin line above her
        p.setBrush(EYES)
        middle, (wide, high) = CHEL_TOP + 11, self.eye_size()
        for x in (2, 10):  # her two eyes, small
            p.drawRoundedRect(QRectF(x, middle - high / 2, wide, high), min(wide, high) / 2, min(wide, high) / 2)
        p.setFont(font(13, QFont.DemiBold))
        p.setPen(TEXT)
        p.drawText(QRectF(26, CHEL_TOP, 60, 22), Qt.AlignLeft | Qt.AlignVCenter, "Chel")
        p.setFont(font(12))
        p.setPen(FAINT)
        p.drawText(QRectF(26, CHEL_TOP + 22, LEFT - 26, 18), Qt.AlignLeft | Qt.AlignVCenter, self.chel_words())
