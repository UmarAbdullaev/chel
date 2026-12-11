"""How Claude Code looks next to her eyes: a small icon while a session works or waits, and words for a moment when one
is done or starts to wait for you.

The state comes from claude.look() through the window: ("needs", name), ("waiting", ""), ("done", name), ("working", "")
or None. It lives in the row next to her eyes (beside.py): the words are one-offs, the icon lasts."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF

from alerting import ICON, TEXT, icon_font
from ticking import font

WIDEST = 200  # the longest the words get, the rest is "..."
CODE = "\ue943"  # Segoe Fluent Icons: code. Not Claude's logo, which is Anthropic's
WARM = QColor("#ffc36b")  # the dot while a session waits for you
WORDS = {"needs": "Claude needs you · {}", "done": "Done · {}"}


class Look:
    def __init__(self):
        self.kind, self.name = "", ""

    def update(self, state, t, dt):
        self.kind, self.name = state or ("", "")

    def shown(self):
        return bool(self.kind)

    def one_off(self):
        return self.kind in WORDS

    def brings_out(self):
        return self.one_off()

    def words(self):
        return WORDS[self.kind].format(self.name) if self.kind in WORDS else ""

    def text(self):
        return f"claude {self.kind} {self.words()}" if self.kind else ""

    def width(self):
        words = self.words()
        return ICON + 12 + (5 + min(WIDEST, QFontMetricsF(font()).horizontalAdvance(words)) if words else 0)

    def draw(self, p, body, start, ready):
        if ready < .01 or not self.kind:
            return
        p.save()
        p.setOpacity(p.opacity() * ready)
        middle, x = body.middle - .5, start + 6
        p.setPen(TEXT)
        p.setFont(icon_font())
        p.drawText(QRectF(x, middle - 10, ICON, 20), Qt.AlignCenter, CODE)
        if self.kind in ("needs", "waiting"):
            p.setPen(Qt.NoPen)
            p.setBrush(WARM)
            p.drawEllipse(QPointF(x + ICON - 1, middle - 5), 2.6, 2.6)
        if words := self.words():
            p.setPen(TEXT)
            p.setFont(font())
            text = QFontMetricsF(font()).elidedText(words, Qt.ElideRight, WIDEST)
            p.drawText(QRectF(x + ICON + 5, middle - 10, WIDEST + 4, 20), Qt.AlignVCenter | Qt.AlignLeft, text)
        p.restore()
