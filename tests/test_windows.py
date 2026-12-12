"""Checks her settings window and the island, without showing them (11 December, the upgrade).

Her real files are not touched: settings, memory, chat and feelings are pointed at a temporary folder,
and the test checks that her real settings.json is the same afterwards.
Run: .venv\\Scripts\\python.exe tests\\test_windows.py"""

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QPA_FONTDIR"] = "C:/Windows/Fonts"  # the offscreen screen has no fonts of its own
ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "code"))

import feelings  # noqa: E402
import memory  # noqa: E402
import names  # noqa: E402
import settings  # noqa: E402

REAL = ROOT / "settings.json"
real_before = REAL.read_bytes() if REAL.exists() else None
FOLDER = Path(tempfile.mkdtemp(prefix="chel-windows-"))
settings.FILE, feelings.FILE = FOLDER / "settings.json", FOLDER / "feelings.json"
memory.FACTS, memory.CHAT = FOLDER / "memory.json", FOLDER / "chat.json"
import claude  # noqa: E402
claude.FOLDER = FOLDER / "claude" / "sessions"  # never the real Claude Code sessions
claude.FOLDER.mkdir(parents=True)
import google_calendar  # noqa: E402
import google_signin  # noqa: E402
google_calendar.FILE = FOLDER / "calendar.json"
google_signin.CLIENT = FOLDER / "google_client.json"
google_signin.signed_in = lambda: False  # never his real Google sign-in
settings.values["calendar"] = False  # the older tests expect only the Chel tab; the calendar tests switch it on
settings.values["asked"] = True  # the first-start question has its own test (first_start)
settings.values["system"] = False  # the same for the System tab

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QLineEdit  # noqa: E402

app = QApplication([])

from face import Face  # noqa: E402
from settings_window import SettingsWindow  # noqa: E402
from window import Window  # noqa: E402


def pages():
    made = SettingsWindow(Face())
    # Each name in the list is drawn, also on the open page (it was lost once, 11 December)
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QStyle, QStyleOptionViewItem
    for selected in (False, True):
        for at in range(made.list.count()):
            image = QImage(220, 40, QImage.Format_ARGB32)
            image.fill(Qt.black)
            option = QStyleOptionViewItem()
            option.rect = image.rect()
            option.state = QStyle.State_Enabled | (QStyle.State_Selected if selected else QStyle.State_None)
            p = QPainter(image)
            made.list.itemDelegate().paint(p, option, made.list.model().index(at, 0))
            p.end()
            light = sum(image.pixelColor(x, y).lightness() > 170 for x in range(60, 220) for y in range(40))
            assert light > 20, (made.list.item(at).text(), selected, light)
    assert list(made.pages) == ["chel", "memories", "music", "alerts", "claude", "calendar", "system", "components"], list(made.pages)
    assert [made.list.item(at).text() for at in range(made.list.count())] == ["Chel", "Memories", "Music", "Alerts", "Claude Code", "Calendar", "System", "Components"]
    assert "music" not in made.chel.controls  # it is on the Music page
    made.open()
    assert made.page() == "chel"
    made.open("components")
    assert made.page() == "components" and made.components.isVisible()
    made.hide()
    made.open()
    assert made.page() == "components"  # the one you saw last
    made.open("music")
    assert made.music.show_it.isChecked()
    made.music.show_it.setChecked(False)
    assert settings.values["music"] is False and json.loads(settings.FILE.read_text())["music"] is False
    made.music.show_it.setChecked(True)
    assert settings.values["music"] is True
    made.close()


def hides_slider():
    made = SettingsWindow(Face())
    made.open("chel")
    slider, number = made.chel.controls["hides"]
    slider.setValue(3)
    assert settings.values["hides"] == 4 and number.text() == "4 s", (settings.values["hides"], number.text())
    slider.setValue(0)
    assert settings.values["hides"] == 0 and number.text() == "Never"
    slider.setValue(1)
    assert number.text() == "2 s"
    made.close()


def reset():
    made = SettingsWindow(Face())
    settings.values.update(place=.2, ai="qwen-4b", size=130, body=False)
    made.chel.reset()
    assert settings.values["size"] == settings.START["size"] and settings.values["body"] is True
    assert settings.values["place"] == .2 and settings.values["ai"] == "qwen-4b"
    settings.values["calendar"] = False  # reset switched it back on; the tests after this expect only the Chel tab
    settings.values["asked"] = True
    settings.values["system"] = False
    made.close()


def memories_edit():
    with memory.lock:
        memory.me.update(memory.fresh())
    memory.change("add", "plays guitar")
    made = SettingsWindow(Face())
    made.open("memories")
    page = made.memories
    lines = [one for one in page.scroll.widget().findChildren(QLineEdit) if one.property("fact") == "plays guitar"]
    assert len(lines) == 1, "the fact is not in the list"
    line = lines[0]
    line.setFocus()
    line.setText("plays the piano")
    QTest.keyClick(line, Qt.Key_Escape)  # Escape: what was there comes back
    assert line.text() == "plays guitar" and memory.find("plays guitar")[0] is not None
    line.setFocus()
    line.setText("plays the piano")
    line.editingFinished.emit()  # what Enter does, also off screen
    assert memory.find("plays the piano")[0] is not None and memory.find("plays guitar")[0] is None
    page.name.setText("Omar")
    page.name.editingFinished.emit()
    assert names.name() == "Omar", names.name()
    made.close()


def island_has_only_talk():
    island = Window()
    assert not hasattr(island, "options") and not hasattr(island, "memories")
    # One "More" button; its menu says what each thing does, in words
    bottom = island.bottom
    assert bottom.more.toolTip() == "More" and [one.text() for one in bottom.menu.buttons] == ["Nap", "Settings", "Quit Chel"]
    from PySide6.QtWidgets import QPushButton
    assert [one.toolTip() for one in bottom.findChildren(QPushButton) if one.objectName() == "icon"] == ["More"], "no moon or gear any more"
    bottom.more.click()
    assert bottom.menu_open and not bottom.menu.isWindow() and bottom.menu.parentWidget() is bottom  # in the row
    assert bottom.input.isHidden()  # in place of the input, so it covers nothing
    assert bottom.more.toolTip() == "Close the menu" and bottom.more.text() != "\ue712"  # "⋯" became "✕"
    bottom.more.click()
    assert not bottom.menu_open  # the button closes it again
    assert bottom.more.toolTip() == "More" and bottom.more.text() == "\ue712"
    bottom.more.click()
    bottom.menu.buttons[1].click()
    assert island.settings_window.isVisible() and not bottom.menu_open and not bottom.input.isHidden()
    island.settings_window.close()
    pressed = []
    island.pressed.connect(pressed.append)
    bottom.menu.buttons[2].click()
    assert pressed == ["quit"]


def parts_opens_components():
    island = Window()
    island.moment("parts", "", "")
    assert island.settings_window.isVisible() and island.settings_window.page() == "components"
    island.settings_window.close()


def moments():
    """How she acts on what chel.py tells her. Written before window.py was split, so the split changes nothing."""
    import chime
    import window
    chime.play = chime.get_ready = lambda *_: None  # quiet
    island = Window()
    pressed = []
    island.pressed.connect(pressed.append)

    def shown():
        return island.talk.label.text() if hasattr(island.talk, "label") else island.label.text()

    def later(seconds=6):
        """Time goes on, and she does what she planned."""
        island.tick()
        island.face.time += seconds
        for _ in range(3):
            island.tick()

    def told(name, text="", more=""):
        island.moment(name, text, more)
        later()

    hint = window.HINT if hasattr(window, "HINT") else __import__("talk").HINT
    told("rest")
    assert island.face.state == "rest" and shown() == hint
    told("listening")
    assert island.face.state == "listening" and shown() == "Listening"
    told("thinking", "text")
    assert island.face.state == "thinking" and shown() == "You: text"
    told("speaking", "happy")
    assert island.face.state == "speaking"
    told("words", "Hi there")
    assert shown() == "Hi there"
    told("step", "search", "weather")
    assert island.step == ("search", "weather")
    told("done")
    assert island.face.state == "rest" and island.step is None
    told("ringing", "Tea is ready")
    assert island.face.state == "rest" and shown() == "Tea is ready"
    island.moment("trouble", "No internet", "")
    assert island.note == "No internet" and shown() == "No internet"
    later()
    assert island.note == ""  # she calmed down
    island.moment("annoyed", "", "")
    assert island.face.state == "thinking" and shown() == "You keep poking her"
    told("rest")

    # Five quick clicks: the fourth annoys her
    island.tick()
    x = island.live.now["x"]
    for _ in range(5):
        island.poke(x, 10)
    assert pressed == ["poked"], pressed
    told("rest")

    told("nap")
    assert shown() == "Going to sleep" and island.face.napping
    told("off", "Napping.", "")
    assert island.off and island.bottom.nap.text() == "Wake up" and shown() == "Napping."
    island.moment("peek", "", "")
    assert island.face.look == "peeking"
    later()
    assert island.face.look == "asleep"
    island.moment("waking", "", "")
    assert island.face.state == "waking" and island.loading and not island.off and island.bottom.nap.text() == "Nap"
    assert shown() == "Waking up. You can already talk or type."
    told("awake")
    assert island.face.state == "rest" and not island.loading and shown() == hint
    island.settings_window.close()


def music_tab():
    """The Music tab, with a fake song instead of Windows' player."""
    import time
    import music
    playing = music.Song(app="Spotify", title="Blinding Lights", artist="The Weeknd", playing=True, position=64, length=200,
                         read_at=time.monotonic(), cover=b"", changed_at=time.monotonic())
    song = [None]
    real_now, real_control, real_jump = music.now, music.control, music.jump
    wished = []
    music.now = lambda: song[0]
    music.control = lambda what: wished.append(what)
    music.jump = lambda seconds: wished.append(("jump", seconds))
    try:
        island = Window()
        island.tick()
        assert island.tabs_now() == ["talk"] and not island.tabs.isVisibleTo(island.panel)  # nothing plays: as before

        song[0] = playing
        island.tick()
        assert island.tabs_now() == ["talk", "music"] and island.tabs.isVisibleTo(island.panel)
        island.show_tab("music")
        island.music.move_on(0)
        view = island.music
        assert view.title.text() == "Blinding Lights" and view.artist.text() == "The Weeknd · Spotify", view.artist.text()
        assert view.at.text() == "1:04" and view.left.text() == "-2:16", (view.at.text(), view.left.text())
        assert view.buttons["play"].toolTip() == "Pause"
        assert view.buttons["play"].objectName() == "play" and view.buttons["next"].objectName() == "plain"
        assert view.cover.width() == 72
        assert all(not island.tabs.tabs[name].isHidden() for name in island.tabs_now())
        # The open tab has its icon and name, the others only their icon (11 December, the system monitor)
        assert [island.tabs.tabs[name].sizeHint().width() > 50 for name in island.tabs_now()] == [name == island.view for name in island.tabs_now()]
        assert all(one.isEnabled() for one in view.buttons.values())

        # One video or one file: the player says there is no next or previous one. Then those buttons are grey
        song[0] = music.Song(**{**playing.__dict__, "can_skip": (False, False), "can_seek": False})
        view.move_on(0)
        assert not view.buttons["next"].isEnabled() and not view.buttons["previous"].isEnabled()
        assert view.buttons["play"].isEnabled() and not view.seek.isEnabled()
        song[0] = playing
        view.move_on(0)
        view.buttons["play"].click()
        view.buttons["next"].click()
        assert wished == ["toggle", "next"], wished
        view.resize(view.sizeHint())
        view.seek.resize(200, 18)
        QTest.mouseClick(view.seek, Qt.LeftButton, pos=QPoint(50, 9))
        assert wished[-1] == ("jump", 50.0), wished  # a quarter of 200 seconds

        island.moment("listening", "", "")  # she listens: you see the Chel tab
        assert island.view == "talk"
        island.show_tab("music")
        island.moment("speaking", "happy", "")  # but not when she only speaks, like when a timer rang
        assert island.view == "music"
        island.moment("rest", "", "")

        song[0] = None  # the player closed
        island.tick()
        assert island.view == "talk" and not island.tabs.isVisibleTo(island.panel)
        island.settings_window.close()
    finally:
        music.now, music.control, music.jump = real_now, real_control, real_jump


def island_music():
    """Bars and the song name next to her eyes."""
    from island import Island
    import playing

    def wide(song=None, alarm=None, seconds=2, hides=0):
        settings.values["hides"] = hides
        face = Face()
        face.napping = False  # awake, as when music plays and you work
        island = Island(face)
        for _ in range(int(seconds * 50)):
            face.time += .02
            island.update(.02, 500, 1000, song=song, alarm=alarm)
        return island

    plain = wide().now["w"]
    bars = wide(song=(True, "Blinding Lights · The Weeknd", 60))
    assert bars.music and bars.playing.kind == "bars" and bars.now["w"] > plain + 10, (bars.now["w"], plain)
    name = wide(song=(True, "Blinding Lights · The Weeknd", 1))
    assert name.playing.kind == "name" and name.now["w"] > bars.now["w"]
    timer = wide(alarm=("count", 240, 300)).now["w"]
    both = wide(song=(True, "Blinding Lights · The Weeknd", 60), alarm=("count", 240, 300))
    assert both.timing and both.music and both.now["w"] > timer + 10, (both.now["w"], timer)
    ringing = wide(song=(True, "Blinding Lights · The Weeknd", 60), alarm=("ring", "Tea", 1))
    assert ringing.timing and not ringing.music  # a timer that rings has her body alone

    # Paused: the bars stand still, and go after a while
    paused = wide(song=(False, "Blinding Lights · The Weeknd", 60))
    assert paused.playing.kind == "bars" and paused.playing.text() == "bars -1"
    gone = wide(song=(False, "Blinding Lights · The Weeknd", 60), seconds=playing.PAUSED_FOR + 2)
    assert not gone.music and abs(gone.now["w"] - plain) < 1

    # Shy: the bars don't keep her out, a new song does
    shy = wide(song=(True, "Blinding Lights · The Weeknd", 60), seconds=8, hides=2)
    assert not shy.music, "the bars kept her out"
    new = wide(song=(True, "Blinding Lights · The Weeknd", 1), seconds=3, hides=2)
    assert new.music and new.out_until > new.face.time
    settings.values["hides"] = 0


def beside_row():
    """One row next to her eyes: at most three lasting things, or one one-off alone (alerts and Claude, 11 December)."""
    import beside

    class Thing:
        def __init__(self, wide, one_off=False, out=False):
            self.wide, self.once, self.out, self.on, self.drawn = wide, one_off, out, True, []

        def shown(self): return self.on
        def width(self): return self.wide
        def text(self): return str(self.wide)
        def brings_out(self): return self.out
        def one_off(self): return self.once
        def draw(self, p, body, start, ready): self.drawn.append(start)

    a, b, c, d = Thing(10), Thing(20), Thing(30), Thing(40)
    row = beside.Row([a, b, c, d])
    row.update()
    assert row.shown() and row.width() == 60 and not row.brings_out(), row.width()
    row.draw(None, None, 100, 1)
    assert a.drawn == [100] and b.drawn == [110] and c.drawn == [130] and d.drawn == [], (a.drawn, b.drawn, c.drawn)
    assert row.text() == "10 20 30"
    row.update(room=1)  # a running timer takes a place
    assert row.width() == 10
    a.on = False
    row.update()
    assert row.width() == 90  # b, c and d
    once, twice = Thing(5, one_off=True, out=True), Thing(7, one_off=True)
    row = beside.Row([a, once, b, twice, c])
    row.update()
    assert row.width() == 5 and row.brings_out(), row.width()  # only the first one-off
    once.on = False
    row.update()
    assert row.width() == 7 and not row.brings_out()
    twice.on = False
    row.update()
    assert row.width() == 50
    for one in (a, b, c):
        one.on = False
    row.update()
    assert not row.shown() and row.width() == 0 and row.text() == ""


def island_alerts():
    """Battery, charger, headphones and volume next to her eyes (11 December)."""
    from island import Island
    import alerting

    def wide(alert=None, song=None, alarm=None, seconds=2, hides=0):
        settings.values["hides"] = hides
        face = Face()
        face.napping = False
        island = Island(face)
        for _ in range(int(seconds * 50)):
            face.time += .02
            island.update(.02, 500, 1000, song=song, alarm=alarm, alert=alert)
        return island

    plain = wide()
    assert not plain.beside and plain.row.text() == ""
    for alert in [("battery", "18%", "warm"), ("battery", "9%", "red"), ("charger", "64%", "green"),
                  ("headphones", "AirPods", ""), ("volume", "62", ""), ("volume", "Muted", "")]:
        island = wide(alert)
        assert island.beside and island.alerting in island.row.chosen, alert
        assert island.now["w"] > plain.now["w"] + 20, (alert, island.now["w"])
        assert alert[1] in island.row.text(), (alert, island.row.text())
    # A low battery with a song and a timer: all three
    three = wide(("battery", "18%", "warm"), song=(True, "Blinding Lights · The Weeknd", 60), alarm=("count", 240, 300))
    assert three.timing and three.music and three.alerting in three.row.chosen
    # A volume change has the row alone for its seconds, after a running timer
    once = wide(("volume", "62", ""), song=(True, "Blinding Lights · The Weeknd", 60), alarm=("count", 240, 300))
    assert once.timing and not once.music and once.row.chosen == [once.alerting]
    # One-offs bring her out while she is shy, a low battery doesn't keep her out
    assert wide(("volume", "62", ""), seconds=3, hides=2).beside
    assert not wide(("battery", "18%", "warm"), seconds=8, hides=2).beside
    # A long name is cut
    look = alerting.Look()
    look.update(("headphones", "H" * 60, ""), 0, .02)
    assert look.width() <= alerting.WIDEST + 40, look.width()
    settings.values["hides"] = 0


def alerts_page():
    """The Alerts page: a switch for each, saved."""
    import looks
    made = SettingsWindow(Face())
    assert "alerts" in made.pages
    switches = made.alerts.findChildren(looks.Switch)
    assert len(switches) == 4, len(switches)
    for key, switch in made.alerts.switches.items():
        assert switch.isChecked() == settings.values[key]
        switch.click()
        assert settings.values[key] is False, key
        assert json.loads(settings.FILE.read_text(encoding="utf-8"))[key] is False
        switch.click()
    assert set(made.alerts.switches) == {"alert battery", "alert charger", "alert headphones", "alert volume"}
    made.close()


def claude_tab():
    """The Claude tab, with made-up sessions instead of Claude Code's files (11 December)."""
    import time
    import claude
    S = claude.Session
    now = time.time()
    open_ = [S(3, "Next upgrade plan item", "chel", "waiting", now - 120, True),
             S(2, "Barber queue booking logic", "divanda", "busy", now - 14 * 60, True),
             S(1, "Instagram ad boost", "divanda", "idle", now - 600, False),
             S(4, "Lookups", "chel", "idle", now - 2 * 3600, True)]  # quiet for 2 hours: not shown
    shown = [[]]
    pressed = []
    real = claude.now, claude.bring_forward, claude.finished
    claude.now = lambda: shown[0]
    claude.bring_forward = pressed.append
    claude.finished = lambda s: s.pid == 1
    try:
        island = Window()
        island.tick()
        assert "claude" not in island.tabs_now()
        shown[0] = open_
        shown[0] = open_[3:]  # only sessions quiet for long: no tab
        island.tick()
        assert "claude" not in island.tabs_now(), island.tabs_now()
        shown[0] = open_
        island.tick()
        assert island.tabs_now() == ["talk", "claude"], island.tabs_now()
        island.show_tab("claude")
        view = island.claude
        view.move_on(0)
        rows = view.rows()
        assert [r.session.pid for r in rows] == [3, 2, 1]
        assert (rows[0].name, rows[0].state, rows[0].about) == ("Next upgrade plan item", "needs you", "chel · 2 min"), (rows[0].state, rows[0].about)
        assert (rows[1].state, rows[1].about) == ("working", "divanda · 14 min"), rows[1].about
        assert (rows[2].state, rows[2].about) == ("done", "divanda · 10 min"), rows[2].about
        assert len(rows) == 3  # the one quiet for 2 hours isn't there
        rows[1].click()
        assert pressed == [open_[1]]
        shown[0] = open_ + [S(10 + i, f"More {i}", "x", "busy", now - 9999, True) for i in range(4)]
        view.move_on(0)
        assert len(view.rows()) == 5 and view.more.text() == "+2 more" and not view.more.isHidden(), view.more.text()
        import limits
        real_read = limits.read
        limits.read = lambda now: {"seven_day": {"used": 30, "resets_at": now + 99}}
        try:
            view.move_on(0)
            assert all(bar.isHidden() for bar in view.bars.values())  # the switch is off
            settings.values["claude limits"] = True
            view.move_on(0)
            week, hours = view.bars["seven_day"], view.bars["five_hour"]
            assert hours.isHidden() and not week.isHidden()  # only what Claude Code gave
            assert (week.name, week.used, week.left) == ("Week", 30, "resets in 2 min"), (week.name, week.used, week.left)
            assert week.sizeHint().height() > 30 and "30%" in week.accessibleName()
            settings.values["claude limits"] = False
        finally:
            limits.read = real_read
        settings.values["claude"] = False
        island.tick()
        assert "claude" not in island.tabs_now()
        settings.values["claude"] = True
    finally:
        claude.now, claude.bring_forward, claude.finished = real


def island_claude():
    """Claude next to her eyes: an icon while it works, words when one is done or needs you."""
    from island import Island

    def wide(claude=None, seconds=2, hides=0, alert=None):
        settings.values["hides"] = hides
        face = Face()
        face.napping = False
        island = Island(face)
        for _ in range(int(seconds * 50)):
            face.time += .02
            island.update(.02, 500, 1000, claude=claude, alert=alert)
        return island

    plain = wide().now["w"]
    working = wide(("working", ""))
    assert working.beside and working.clauding in working.row.chosen and working.now["w"] > plain + 10
    needs = wide(("needs", "Next upgrade plan item"))
    assert "Claude needs you · Next upgrade plan item" in needs.row.text() and needs.now["w"] > working.now["w"] + 40
    assert wide(("needs", "Next upgrade plan item"), seconds=3, hides=2).beside  # brings her out while shy
    assert not wide(("waiting", ""), seconds=8, hides=2).beside  # the icon doesn't keep her out
    assert "Done · Barber" in wide(("done", "Barber")).row.text()
    # Claude needs you wins over a volume alert
    both = wide(("needs", "A"), alert=("volume", "50", ""))
    assert both.row.chosen == [both.clauding]
    settings.values["hides"] = 0


def claude_page():
    """The Claude Code page: three switches, greyed out without Claude Code."""
    import claude
    import looks
    made = SettingsWindow(Face())
    page = made.claude
    assert set(page.switches) == {"claude", "claude aloud", "claude limits"}
    assert len(page.findChildren(looks.Switch)) == 3
    assert page.switches["claude"].isChecked() and not page.switches["claude limits"].isChecked()
    real = claude.found
    claude.found = lambda: False
    try:
        page.refresh()
        assert not any(one.isEnabled() for one in page.switches.values())
        assert not page.missing.isHidden() and page.missing.text() == "Claude Code isn't on this PC."
    finally:
        claude.found = real
    page.refresh()
    assert page.missing.isHidden() and all(one.isEnabled() for one in page.switches.values())
    page.switches["claude aloud"].click()
    assert settings.values["claude aloud"] is False
    page.switches["claude aloud"].click()
    # Plan limits: the switch puts her step in Claude Code's status line and takes it out again
    import limits
    calls = []
    real_on, real_off = limits.switch_on, limits.switch_off
    limits.switch_on, limits.switch_off = (lambda: calls.append("on")), (lambda: calls.append("off"))
    try:
        page.switches["claude limits"].click()
        assert calls == ["on"] and settings.values["claude limits"] is True
        page.switches["claude limits"].click()
        assert calls == ["on", "off"] and settings.values["claude limits"] is False
        limits.switch_on = lambda: (_ for _ in ()).throw(OSError("no"))  # Claude Code's file can't be written
        page.switches["claude limits"].click()
        assert settings.values["claude limits"] is False and not page.switches["claude limits"].isChecked()
    finally:
        limits.switch_on, limits.switch_off = real_on, real_off
    made.close()


def kit():
    """The parts every page is made of (the redesign, 11 December)."""
    import looks
    from PySide6.QtWidgets import QFrame
    switch = looks.Switch("Body")
    seen = []
    switch.toggled.connect(seen.append)
    assert not switch.isChecked() and switch.accessibleName() == "Body"
    switch.click()
    assert switch.isChecked() and seen == [True]
    switch.setFocus()
    QTest.keyClick(switch, Qt.Key_Space)
    assert not switch.isChecked()
    card = looks.Card(looks.Row("A"), looks.Row("B", "about B", looks.Switch("B")))
    assert len([one for one in card.findChildren(QFrame) if one.objectName() == "line"]) == 1
    card.add(looks.Row("C"))
    assert len([one for one in card.findChildren(QFrame) if one.objectName() == "line"]) == 2
    assert looks.button("Use", lambda: None, main=True).objectName() == "main"
    assert looks.button("Delete", lambda: None).objectName() == ""
    group = looks.Group("Look", card)
    assert group.title.text() == "Look"


def island_open_no_song_name():
    """The song name next to her eyes was drawn over the open island (seen 11 December)."""
    from island import Island
    import playing
    from PySide6.QtGui import QImage, QPainter
    drawn = []
    real = playing.Look.draw
    playing.Look.draw = lambda self, *args: drawn.append(self.kind)
    try:
        face = Face()
        face.napping = False
        island = Island(face)
        for _ in range(100):
            face.time += .02
            face.update(.02, None, 0)
            island.update(.02, 500, 1000, open_size=(340, 200, 32, 30, 50), song=(True, "Blinding Lights · The Weeknd", 1))
        picture = QImage(1000, 300, QImage.Format_ARGB32)
        p = QPainter(picture)
        island.draw(p, 1)
        p.end()
        assert not island.music and drawn == [], drawn
    finally:
        playing.Look.draw = real


def chel_page_look():
    """The Chel page in groups of cards, with switches (the redesign)."""
    import looks
    made = SettingsWindow(Face())
    groups = [one.title.text() for one in made.chel.findChildren(looks.Group)]
    assert groups == ["Look", "Behaviour", "Voice"], groups
    for key, (control, number) in made.chel.controls.items():
        assert isinstance(control, looks.Switch) if number is None else control.__class__.__name__ == "QSlider", key
    assert made.list.item(0).data(Qt.UserRole), "the pages have icons"
    assert made.chel.preview.width() / made.chel.preview.height() > 1.7  # about 16:9
    made.close()


def calendar_tab():
    """The Calendar tab: the clock line, the month, his Google events and her reminders (11 December)."""
    from datetime import date, datetime, timedelta
    import alarms
    from calendar_view import CalendarView
    E = google_calendar.Event
    now = datetime(2026, 12, 11, 14, 32)
    real = google_calendar.events, google_calendar.read_at, google_calendar.want, google_signin.signed_in, alarms.alarms
    wanted = []
    try:
        settings.values["calendar"] = True
        island = Window()
        assert island.tabs_now() == ["talk", "calendar"] and island.tabs.isVisibleTo(island.panel)
        settings.values["calendar"] = False
        assert island.tabs_now() == ["talk"]
        settings.values["calendar"] = True
        google_signin.signed_in = lambda: True
        google_calendar.want = wanted.append
        google_calendar.read_at = now.timestamp() - 60
        google_calendar.events = [
            E("Morning", datetime(2026, 12, 11, 9), datetime(2026, 12, 11, 10), False, "", "#039be5"),
            E("Standup", datetime(2026, 12, 11, 15), datetime(2026, 12, 11, 15, 30), False, "Room 4", "#039be5"),
            E("Trip", datetime(2026, 12, 12), datetime(2026, 12, 14), True, "", "#7986cb"),
            E("Dentist", datetime(2026, 12, 12, 10), datetime(2026, 12, 12, 11), False, "", "#039be5")]
        alarms.alarms = [{"kind": "remind", "what": "call mum", "long": 0, "at": "2026-12-11T18:00:00", "set": ""},
                         {"kind": "timer", "what": "", "long": 60, "at": "2026-12-11T14:40:00", "set": ""}]
        view = CalendarView(clock=lambda: now)
        assert view.there()
        assert view.clock.text() == "14:32  Friday 11 December", view.clock.text()
        days = view.days()
        assert len(days) == 42 and days[0][0] == date(2026, 11, 30) and days[0][3]  # Monday first, November faint
        today = [one for one in days if one[1]]
        assert [one[0] for one in today] == [date(2026, 12, 11)]
        busy = {one[0] for one in days if one[2]}
        assert {date(2026, 12, 11), date(2026, 12, 12), date(2026, 12, 13)} <= busy and date(2026, 12, 14) not in busy
        assert view.lines() == [("15:00", "Standup", False), ("18:00", "call mum", True),
                                ("all day", "Trip", False), ("10:00", "Dentist", False)], view.lines()  # 9:00 is over, no timer
        assert view.note.isHidden() and view.more.isHidden()
        assert view.clock.isHidden() and not view.list.isHidden()  # something on: the day, not the clock
        assert view.wanted_width() == 546 and island.panel_width() == 308
        island.show_tab("calendar")
        assert island.panel_width() == 546
        routine = [E("Sleep", datetime(2026, 12, 11, 23), datetime(2026, 12, 12, 7), False, "", "", True),
                   E("Work", datetime(2026, 12, 12, 12), datetime(2026, 12, 12, 13), False, "", "", True)]
        google_calendar.events += routine
        view.move_on(0)
        things = [one for one in view.shown_lines if one[0] == "thing"]
        assert [one[2] for one in things if one[6]] == ["Sleep", "Sleep", "Work"][:len([o for o in things if o[6]])]
        assert view.more.isHidden()  # his routine never makes "+N more"
        google_calendar.events = google_calendar.events[:-2]
        view.move_on(0)
        view.pick(date(2026, 12, 12))
        assert view.picked == date(2026, 12, 12) and [title for _, title, _ in view.lines()] == ["Trip", "Dentist"]
        view.pick(date(2026, 12, 12))
        assert view.picked is None and len(view.lines()) == 4
        view.next()
        view.next()
        assert view.month == date(2027, 2, 1) and wanted[-1] == date(2027, 2, 1)
        view.previous()
        view.previous()
        google_calendar.events += [E(f"Thing {n}", datetime(2026, 12, 11, 16, n), datetime(2026, 12, 11, 17), False, "", "")
                                   for n in range(5)]
        view.move_on(0)
        assert len(view.lines()) == 5 and view.more.text() == "+4 more" and not view.more.isHidden(), view.more.text()
        google_calendar.read_at = now.timestamp() - 40 * 60
        view.move_on(0)
        assert view.note_words(now) == ("As of 13:52", "") and not view.note.isHidden()
        later = view.now
        view.now = lambda: datetime(2026, 12, 11, 15, 10)
        view.move_on(0)
        assert ("now", "Standup", False) in view.lines(), view.lines()  # fits the narrow time column
        view.now = lambda: 1 / 0  # a broken clock: one log line, she keeps going
        view.move_on(0)
        view.move_on(0)
        assert view.broken
        view.now = later
        google_signin.signed_in = lambda: False
        google_calendar.events = []
        view.move_on(0)
        assert view.lines() == [("18:00", "call mum", True)]
        real_client, real_sign = google_signin.client, google_signin.sign_in
        try:
            google_signin.client = lambda: None
            assert view.note_words(now) == ("Set up Google Calendar", "settings")
            opened = []
            view.open_settings = opened.append
            view.clicked("settings")
            assert opened == ["calendar"]
            google_signin.client = lambda: {"client_id": "x"}
            assert view.note_words(now) == ("Sign in with Google", "sign")
            import threading
            asked = threading.Event()
            google_signin.sign_in = lambda: (asked.wait(5), "denied")[1]
            view.clicked("sign")
            assert view.note_words(now)[0].startswith("Finish signing in")
            view.signed("denied")  # what the thread sends
            assert view.note_words(now) == ("Couldn't sign in: denied. Try again", "sign")
            asked.set()
            view.signed("")
            assert view.signing == "" and google_calendar.fresh  # reads at once
        finally:
            google_signin.client, google_signin.sign_in = real_client, real_sign
        alarms.alarms = []
        view.move_on(0)
        assert view.lines() == [] and not view.clock.isHidden() and view.list.isHidden()  # nothing on: the time and date
        view.resize(view.sizeHint())
        assert view.grab().width() == 546
    finally:
        (google_calendar.events, google_calendar.read_at, google_calendar.want, google_signin.signed_in,
         alarms.alarms) = real
        settings.values["calendar"] = False


def calendar_page():
    """The Calendar page: two switches, the client file, the Google sign-in (with a made-up Google)."""
    from datetime import datetime
    import looks
    real = (google_signin.client, google_signin.take_client_file, google_signin.sign_in, google_signin.sign_out,
            google_signin.signed_in, google_calendar.mine)
    state = {"client": False, "signed": False, "calls": []}
    google_signin.client = lambda: {"client_id": "x"} if state["client"] else None
    google_signin.signed_in = lambda: state["signed"]
    google_signin.sign_out = lambda: (state["calls"].append("out"), state.update(signed=False))
    settings.values["calendar"] = True
    try:
        made = SettingsWindow(Face())
        page = made.calendar
        assert set(page.switches) == {"calendar", "calendar beside"} and len(page.findChildren(looks.Switch)) == 2
        assert all(one.isChecked() for one in page.switches.values())
        # Not set up: the guide and the file, no sign-in yet
        assert not page.setup.isHidden() and not page.file_row.isHidden() and page.account.isHidden()
        assert page.guide.text() == "How to set it up" and page.choose.text() == "Choose file…"
        assert not [one for one in page.findChildren(type(page.who)) if "docs/" in one.text()], "no file paths on the page"
        state["client"] = True
        page.refresh()
        assert page.setup.isHidden() and page.file_row.isHidden() and not page.account.isHidden()  # set up: just the sign-in
        assert page.sign.isEnabled() and page.sign.text() == "Sign in with Google" and page.who.text() == "Not signed in."
        google_calendar.mine = "umar@example.com"
        page.signed("")  # what the sign-in thread sends when it worked
        state["signed"] = True
        page.refresh()
        assert page.who.text() == "Signed in as umar@example.com" and page.sign.text() == "Sign out"
        google_calendar.events = [google_calendar.Event("Old", datetime.now(), datetime.now(), False, "", "")]
        page.sign.click()
        import time
        for _ in range(50):
            if state["calls"]:
                break
            time.sleep(.02)
        assert state["calls"] == ["out"] and google_calendar.events == []  # signed out in a thread, his events forgotten
        page.refresh()
        assert page.sign.text() == "Sign in with Google"
        page.signed("denied")
        assert page.who.text() == "Couldn't sign in: denied.", page.who.text()
        page.switches["calendar beside"].click()
        assert settings.values["calendar beside"] is False
        page.switches["calendar beside"].click()
        made.close()
    finally:
        (google_signin.client, google_signin.take_client_file, google_signin.sign_in, google_signin.sign_out,
         google_signin.signed_in, google_calendar.mine) = real
        settings.values["calendar"] = False


def island_calendar():
    """His next event next to her eyes: "Standup · 8 min", before the music, after a running timer."""
    from island import Island

    def wide(soon=None, song=None, alarm=None):
        face = Face()
        face.napping = False
        island = Island(face)
        for _ in range(100):
            face.time += .02
            island.update(.02, 500, 1000, soon=soon, song=song, alarm=alarm)
        return island

    alone = wide(("Standup", "8 min"))
    assert alone.beside and alone.calendaring in alone.row.chosen and "Standup · 8 min" in alone.row.text()
    both = wide(("Standup", "8 min"), song=(True, "Blinding Lights · The Weeknd", 1))
    assert both.row.chosen.index(both.calendaring) < both.row.chosen.index(both.playing), both.row.chosen
    assert not wide().calendaring.shown()
    long = wide(("A very long meeting title that goes on and on and on and on", "now"))
    assert long.calendaring.width() < 220


def no_stray_windows():
    """Starting her shows no part of her as a little window of its own (the flashes at start, 11 December)."""
    from PySide6.QtWidgets import QWidget
    shown, real = [], QWidget.setVisible

    def spy(self, on):
        if on and self.isWindow() and not isinstance(self, (Window, SettingsWindow)):
            shown.append(type(self).__name__)
        return real(self, on)

    QWidget.setVisible = spy
    try:
        Window()
    finally:
        QWidget.setVisible = real
    assert shown == [], shown


def tab_icons():
    """Only the open tab shows its name; the others are round icons, so five tabs fit in her 308 pixels (11 December)."""
    from tabs import HIGH, Tab
    from talk import WIDE
    names = ["talk", "music", "claude", "calendar", "system"]
    made = {name: Tab(name) for name in names}
    widths = {name: tab.sizeHint().width() for name, tab in made.items()}
    assert all(width == HIGH for width in widths.values()), widths  # none open: all icons
    made["calendar"].setChecked(True)
    open_width = made["calendar"].sizeHint().width()
    assert open_width > 90, open_width  # its icon and its name
    assert sum(tab.sizeHint().width() for tab in made.values()) + 4 * (len(names) - 1) <= WIDE
    for name, tab in made.items():
        assert tab.toolTip() == tab.name and tab.accessibleName() == tab.name, name
    assert made["system"].name == "System"
    made["calendar"].setChecked(False)
    made["system"].setChecked(True)
    assert made["calendar"].sizeHint().width() == HIGH and made["system"].sizeHint().width() > HIGH


def system_tab():
    """The System tab: four rings, the busiest apps, Chel's share, disk and network (11 December)."""
    from PySide6.QtGui import QColor
    import system
    from system import App, Reading
    from system_view import SystemView
    watched, real = [], system.watch
    system.watch = watched.append
    try:
        island = Window()
        settings.values["system"] = True
        assert island.tabs_now()[-1] == "system"
        settings.values["system"] = False
        assert "system" not in island.tabs_now()
        settings.values["system"] = True

        # The thread reads every second only while the tab is open and she is open
        island.open = True
        island.show_tab("system")
        island.watch_system()
        assert watched[-1] is True
        island.show_tab("talk")
        island.watch_system()
        assert watched[-1] is False
        island.show_tab("system")
        island.watch_system()
        island.open = False
        island.watch_system()
        assert watched[-1] is False

        looking = SystemView(read=lambda: None)
        looking.move_on(0)
        assert "Looking…" in looking.text(), looking.text()

        apps = [App("Chrome", "C:/chrome.exe", 12, 4.1), App("Visual Studio Code", "C:/code.exe", 6, 1.2),
                App("Steam", "C:/steam.exe", 3, 0.6), App("Chel", "C:/python.exe", 2, 5.0)]
        sample = Reading(cpu=34, memory=19.5, memory_total=32, gpu=12, gpu_memory=3.2, gpu_total=8, temperature=62,
                         apps=apps, chel_ram=2.2, chel_gpu=1.3, awake=True, disk_free=212, down=1.2 * 1024 ** 2, up=40 * 1024)
        now = [sample]
        view = SystemView(read=lambda: now[0])
        assert view.there()
        view.move_on(0)
        shown = view.text()
        for words in ("CPU 34%", "Memory 61%", "19.5/32 GB", "GPU 12%", "62°C", "GPU memory 40%", "3.2/8 GB", "Chrome",
                      "Visual Studio Code", "Steam", "Chel  2.2 GB RAM · 1.3 GB GPU", "C: 212 GB free",
                      "\u2193 1.2 MB/s", "\u2191 40 KB/s"):
            assert words in shown, (words, shown)
        assert [one.name for one in view.busiest()] == ["Chrome", "Visual Studio Code", "Steam", "Chel"]
        # Two sides like the Calendar (Umar, 11 December): the rings left, a longer list right, 546 wide
        assert view.wanted_width() == 546
        island.show_tab("system")
        assert island.panel_width() == 546
        island.show_tab("talk")
        many = Reading(**{**sample.__dict__, "apps": [App(f"App {n}", "", 20 - n, 1) for n in range(12)]})
        now[0] = many
        view.move_on(0)
        assert [one.name for one in view.busiest()] == [f"App {n}" for n in range(9)], view.busiest()
        now[0] = sample
        view.move_on(0)

        # Sorting: a click on "Memory", then closing the tab puts it back
        from PySide6.QtCore import QPoint
        view.resize(view.sizeHint())
        QTest.mouseClick(view, Qt.LeftButton, pos=view.header("memory").center().toPoint())
        assert view.sort == "memory" and view.busiest()[0].name == "Chel", view.busiest()
        island.views["system"].sort = "memory"
        island.open = True
        island.show_tab("system")
        island.watch_system()
        island.show_tab("talk")
        island.watch_system()
        assert island.views["system"].sort == "cpu"
        view.sort = "cpu"

        # The rings move smoothly to a new number
        view.move_on(5)
        assert view.shown["cpu"] == 34
        now[0] = Reading(**{**sample.__dict__, "cpu": 94})
        view.move_on(.1)
        assert 34 < view.shown["cpu"] < 94, view.shown
        view.move_on(1)
        assert view.shown["cpu"] == 94
        assert view.eye_size() == (6, 10)  # awake: open
        assert "CPU 94%" in view.text()

        # Colours: blue, amber from 80, red from 90, grey without a number
        assert view.ring_colour(79) == QColor("#0a84ff") and view.ring_colour(80) == QColor("#ffc36b")
        assert view.ring_colour(90) == QColor("#ff6b6b") and view.ring_colour(None) == QColor("#2c2c2e")

        # No GPU counters, and her AI asleep
        now[0] = Reading(**{**sample.__dict__, "gpu": None, "gpu_memory": None, "gpu_total": None, "temperature": None,
                            "awake": False, "chel_ram": 0.3, "chel_gpu": None})
        view.move_on(1)
        shown = view.text()
        assert "GPU \u2013" in shown and "GPU memory \u2013" in shown, shown
        assert "Chel  0.3 GB RAM · AI asleep" in shown, shown
        assert view.eye_size() == (6, 2)  # asleep: her little eyes are closed, two short lines (Umar, 11 December)

        # A picture, drawn off screen, for Umar
        now[0] = sample
        view.move_on(5)
        picture = view.grab()
        assert picture.width() == 546
        from PySide6.QtGui import QPainter, QPixmap
        framed = QPixmap(picture.width() + 32, picture.height() + 32)
        framed.fill(QColor("#000000"))
        painter = QPainter(framed)
        view.render(painter, QPoint(16, 16), renderFlags=view.RenderFlag.DrawChildren)  # on black, like in the island
        painter.end()
        framed.save(str(ROOT / "docs" / "upgrade" / "pictures" / "system_tab.png"))
    finally:
        system.watch = real
        settings.values["system"] = False


def island_system():
    """The warning "CPU 94% · Chrome" next to her eyes: first in the row, quiet, never brings her out (11 December)."""
    from island import Island

    def wide(system=None, soon=None, song=None, claude=None):
        face = Face()
        face.napping = False
        island = Island(face)
        for _ in range(100):
            face.time += .02
            island.update(.02, 500, 1000, system=system, soon=soon, song=song, claude=claude)
        return island

    alone = wide("CPU 94% · Chrome")
    assert alone.beside and alone.row.chosen == [alone.systeming] and "CPU 94% · Chrome" in alone.row.text()
    assert not alone.systeming.brings_out() and not alone.systeming.one_off()
    crowded = wide("Memory 92% · Chrome", soon=("Standup", "8 min"), song=(True, "Blinding Lights · The Weeknd", 1),
                   claude=("working", ""))
    assert crowded.row.chosen[0] is crowded.systeming, crowded.row.chosen
    assert crowded.playing not in crowded.row.chosen and len(crowded.row.chosen) == 3, crowded.row.chosen
    calm = wide(None, soon=("Standup", "8 min"), song=(True, "Blinding Lights · The Weeknd", 1), claude=("working", ""))
    assert not calm.systeming.shown() and calm.systeming not in calm.row.chosen
    long = wide("Memory 99% · A very long program name that goes on and on and on")
    assert long.systeming.width() < 220
    from PySide6.QtGui import QColor
    import systeming
    assert systeming.COLOUR == QColor("#ffc36b")
    # A picture, drawn off screen, for Umar: her eyes, then the warning and Claude working
    from PySide6.QtGui import QImage, QPainter
    shown = wide("CPU 94% · Chrome", claude=("working", ""))
    shown.face.update(.02, None, 0)  # her eyes need one move before they can be drawn
    area = shown.area().toAlignedRect()
    image = QImage(area.width() + 40, area.height() + 20, QImage.Format_ARGB32)
    image.fill(QColor("#1e1e1e"))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.translate(20 - area.x(), 10 - area.y())
    shown.draw(painter, 1)
    painter.end()
    image.save(str(ROOT / "docs" / "upgrade" / "pictures" / "system_beside.png"))


def system_page():
    """The System page: the tab and the warnings, each a switch (11 December)."""
    settings.values["system"] = settings.values["system warnings"] = True
    made = SettingsWindow(Face())
    page = made.pages["system"]
    page.refresh()
    try:
        assert set(page.switches) == {"system", "system warnings"}
        for key in page.switches:
            page.switches[key].click()
            assert settings.values[key] is False, key
            page.switches[key].click()
            assert settings.values[key] is True, key
        # A warning that shows goes when the warnings are switched off, and the reader wakes when they come back on
        import system
        from system import Reading
        system.reset()
        system.take(Reading(cpu=95, memory=1, memory_total=32, gpu=None, gpu_memory=None, gpu_total=None, temperature=None), 0)
        system.take(Reading(cpu=96, memory=1, memory_total=32, gpu=None, gpu_memory=None, gpu_total=None, temperature=None), 30)
        assert system.look(30) == "CPU 96%"
        system.wake.clear()
        page.switches["system warnings"].click()
        assert system.look(30) is None
        page.switches["system warnings"].click()
        assert system.wake.is_set()
        system.wake.clear()
    finally:
        made.close()
        settings.values["system"] = False


for test in (no_stray_windows, system_page, island_system, system_tab, tab_icons, calendar_tab, calendar_page, island_calendar, beside_row, island_alerts, alerts_page, claude_tab, island_claude, claude_page, pages, chel_page_look, island_open_no_song_name, kit, hides_slider, reset, memories_edit, island_has_only_talk, parts_opens_components, moments, music_tab,
             island_music):
    test()
    print(f"{test.__name__}: passed")

assert (REAL.read_bytes() if REAL.exists() else None) == real_before, "her real settings.json changed"
print("All passed.")
