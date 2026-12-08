"""Her icon next to the clock, so you can always find her and close her. Click it to open her, right-click it for the menu."""

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

import personality

SIZES = 16, 20, 24, 32, 48, 64, 256  # Windows picks the one that fits
QUIT_AFTER = 8  # seconds. If she is stuck and doesn't stop by herself, she is closed anyway


def icon(asleep=False):
    """Her two eyes. When she naps, they are closed."""
    made = QIcon()
    for size in SIZES:
        picture = QPixmap(size, size)
        picture.fill(Qt.transparent)
        p = QPainter(picture)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(size / 32, size / 32)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#0b0b0c"))
        p.drawRoundedRect(QRectF(0, 0, 32, 32), 9, 9)
        p.setBrush(QColor("#4ab6ff"))
        for x in (4.5, 17.5):
            if asleep:
                p.drawRoundedRect(QRectF(x, 16, 10, 3.5), 1.7, 1.7)
            else:
                p.drawEllipse(QRectF(x, 9, 10, 14))
        p.end()
        made.addPixmap(picture)
    return made


class Tray(QSystemTrayIcon):
    def __init__(self, window):
        self.awake, self.asleep = icon(), icon(asleep=True)
        super().__init__(self.awake)
        self.window = window
        self.menu = QMenu()
        self.menu.addAction("Open", window.come_out)
        self.nap = self.menu.addAction("Nap", window.press_nap)
        self.menu.addAction("Settings", lambda: window.come_out("settings"))
        self.menu.addAction("Components", window.open_workshop)
        self.menu.addSeparator()
        self.menu.addAction("Quit Chel", self.quit)
        self.setContextMenu(self.menu)
        self.activated.connect(lambda how: window.come_out() if how == QSystemTrayIcon.Trigger else None)
        window.told.connect(lambda *_: self.refresh())  # the window hears it first, so it already knows if she naps
        QApplication.setWindowIcon(self.awake)
        self.refresh()
        self.show()

    def refresh(self):
        off = self.window.off
        self.setIcon(self.asleep if off else self.awake)
        self.nap.setText("Wake up" if off else "Nap")
        self.setToolTip(personality.chosen() + (" is napping" if off else ""))

    def quit(self):
        self.window.pressed.emit("quit")
        QTimer.singleShot(QUIT_AFTER * 1000, QApplication.quit)
