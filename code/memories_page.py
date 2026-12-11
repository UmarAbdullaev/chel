"""The Memories page of her settings window: your name, the facts she knows about you, and what is coming up."""

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QScrollArea, QVBoxLayout, QWidget

import events
import looks
import memory
import names
from island import font
from looks import Card, Group, Row, button, page, text

LINE = 260  # how wide the boxes for your name and a new fact are
EVERY = 500  # milliseconds between two looks at what she knows, only while the page is shown. She learns while you look


class MemoriesPage(QWidget):
    def __init__(self):
        super().__init__()
        top = QWidget()
        column = page("Memories", top)
        column.setContentsMargins(looks.SIDES, 28, looks.SIDES, 0)
        self.count = top.note  # how many she knows, next to the title
        self.undo = button("Undo", self.undo_delete)
        self.deleted = None
        column.itemAt(0).layout().addWidget(self.undo)
        self.name = QLineEdit(placeholderText="Your name", maxLength=30)
        self.name.setAccessibleName("Your name")
        self.name.installEventFilter(self)
        self.name.returnPressed.connect(self.name.clearFocus)
        self.name.editingFinished.connect(self.rename)
        self.new_fact = QLineEdit(placeholderText="Like: plays guitar", maxLength=100)
        self.new_fact.setAccessibleName("Add a fact")
        self.new_fact.installEventFilter(self)
        self.new_fact.returnPressed.connect(self.add_fact)
        for one in (self.name, self.new_fact):
            one.setFixedWidth(LINE)
        column.addSpacing(12)
        column.addWidget(Card(Row("Your name", "What she calls you. She also learns it when you tell her.", self.name, "\ue77b"),
                              Row("Add a fact", "Press Enter to add it.", self.new_fact, "\ue710")))
        self.scroll = QScrollArea(widgetResizable=True, horizontalScrollBarPolicy=Qt.ScrollBarAlwaysOff)
        whole = QVBoxLayout(self, spacing=0)
        whole.setContentsMargins(0, 0, 0, 0)
        whole.addWidget(top)
        whole.addWidget(self.scroll, 1)
        self.shown = None  # the facts in the list
        self.timer = QTimer(self, interval=EVERY)
        self.timer.timeout.connect(self.show_memories)

    def showEvent(self, event):
        self.show_memories()
        self.timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self.timer.stop()
        self.deleted = self.shown = None
        super().hideEvent(event)

    def eventFilter(self, thing, event):
        """Escape puts back what was there."""
        if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape:
            thing.setText(names.name() if thing is self.name else thing.property("fact") or "")
            thing.clearFocus()
            return True
        return False

    def show_memories(self):
        """Fill the list again, if something changed."""
        with memory.lock:
            me = memory.me
            facts, old, coming = me["facts"].copy(), me["old"].copy(), me["coming"].copy()
        name, undo = names.name(), bool(self.deleted)
        if not self.name.hasFocus() and self.name.text() != name:
            self.name.setText(name)  # she learned it meanwhile
        if self.shown == (facts, old, coming, undo):
            return
        self.shown = facts, old, coming, undo
        self.count.setText(f"{len(facts)} of {memory.LIMIT}")
        self.undo.setVisible(undo)
        inside = QWidget(objectName="inside")
        column = QVBoxLayout(inside, spacing=looks.GROUP_GAP)
        column.setContentsMargins(looks.SIDES, looks.GROUP_GAP, looks.SIDES, 36)
        if coming:
            column.addWidget(Group("Coming up", Card(*[self.event_row(one) for one in sorted(coming, key=lambda one: one["from"] or "9")])))
        column.addWidget(Group("Facts", Card(*[self.fact_row(one, False) for one in reversed(facts)])
                               if facts else Card(Row("She doesn't know any facts yet.", "Tell her about yourself, or add one above."))))
        if old:
            old_ones = Group("Old ones", Card(*[self.fact_row(one, True) for one in reversed(old)]))
            old_ones.column.insertWidget(1, text("She doesn't use these.", "second"))
            column.addWidget(old_ones)
        column.addStretch()
        self.fill(inside)

    def fill(self, inside):
        """Put the new list in the place of the old one."""
        at = self.scroll.verticalScrollBar().value()
        if before := self.scroll.takeWidget():
            before.hide()
            before.deleteLater()  # not now, because you may have clicked on something in it
        self.scroll.setWidget(inside)
        inside.adjustSize()
        self.scroll.verticalScrollBar().setValue(at)

    def rename(self):
        """You are done changing your name."""
        new = self.name.text().strip()
        if new and new != names.name():
            names.rename(new)
        self.name.setText(names.name())

    def fact_row(self, one, old):
        fact, level = one["fact"], one["important"]
        made, row = self.row()
        line = QLineEdit(fact, maxLength=max(100, len(fact)), objectName="plain")
        line.setCursorPosition(0)
        line.setAccessibleName("Fact")
        line.setProperty("fact", fact)
        line.setToolTip("\n".join([fact, f"Added: {one['added']}", f"Last mentioned: {one['mentioned']}"]
                                  + ([f"Before: {one['before']}"] if one.get("before") else [])))
        line.installEventFilter(self)
        line.returnPressed.connect(line.clearFocus)
        line.editingFinished.connect(lambda: self.edit_fact(line))
        row.addWidget(line, 1)
        if old:
            row.addWidget(button("Use it again", lambda: self.change_fact("back", fact), icon="\ue7a7"))
        else:
            after = memory.LEVELS[(memory.LEVELS.index(level) + 1) % len(memory.LEVELS)]
            rating = button(level, lambda: self.change_fact("rate", fact, after))
            rating.setObjectName("level")
            rating.setToolTip("How important it is. When the list is full, low ones go first.")
            row.addWidget(rating)
        row.addWidget(button("Delete", lambda: self.change_fact("delete", fact), icon="\ue74d"))
        return made

    def row(self):
        """A row in a card, for a fact or an event."""
        made = QWidget()
        row = QHBoxLayout(made, spacing=6)
        row.setContentsMargins(8, 8, looks.INSIDE, 8)
        return made, row

    def event_row(self, one):
        """Something coming up: you can only read or delete it."""
        made, row = self.row()
        line = QLineEdit(one["what"], readOnly=True, focusPolicy=Qt.NoFocus, objectName="plain")
        line.setCursorPosition(0)
        line.setAccessibleName("Event")
        line.setToolTip(f"{one['what']}\nYou told her: {one['added']}")
        row.addWidget(line, 1)
        day = QLabel(events.short(one), alignment=Qt.AlignCenter, objectName="second")
        day.setFont(font(12))
        day.setFixedWidth(62)
        row.addWidget(day)
        row.addWidget(button("Delete", lambda: self.delete_event(one), icon="\ue74d"))
        return made

    def delete_event(self, one):
        if isinstance(editing := self.focusWidget(), QLineEdit) and editing is not self.new_fact:
            editing.clearFocus()  # saves what you typed
        self.deleted = one
        memory.change_event(one, False)

    def edit_fact(self, line):
        """You are done changing a fact."""
        fact, new = line.property("fact"), line.text().strip()
        if new != fact and not memory.change("edit", fact, new):
            line.setText(fact)  # it was empty, or she already knows that

    def change_fact(self, what, fact, value=None):
        editing = self.focusWidget()
        if isinstance(editing, QLineEdit) and editing is not self.new_fact:
            if editing.property("fact") == fact and editing.text().strip() != fact:
                new = editing.text().strip()
                editing.clearFocus()  # saves what you typed
                fact = new if memory.find(new)[0] is not None else fact
            else:
                editing.clearFocus()
        some, at = memory.find(fact)
        if what == "delete" and some is not None:
            self.deleted = some[at]
        memory.change(what, fact, value)

    def undo_delete(self):
        if self.deleted:
            if "what" in self.deleted:
                memory.change_event(self.deleted, True)
            else:
                memory.change("add", self.deleted["fact"], self.deleted)
            self.deleted = None

    def add_fact(self):
        if memory.change("add", self.new_fact.text().strip()):
            self.new_fact.clear()
            self.scroll.verticalScrollBar().setValue(0)
