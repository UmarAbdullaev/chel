"""Checks what she makes of the battery, the volume and the sound output, without Windows: what shows next to her eyes,
for how long, and the line in her note.

Run: .venv\\Scripts\\python.exe tests\\test_alerts.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "code"))

import alerts  # noqa: E402
from alerts import State  # noqa: E402


def fresh():
    alerts.reset()


def state(**changes):
    made = State(battery=64, charging=False, volume=40, muted=False, output="{speakers}", output_name="Speakers")
    for key, value in changes.items():
        setattr(made, key, value)
    return made


# Nothing is news on the first reading
fresh()
alerts.take(state(charging=True), 0)
assert alerts.look(0) is None

# Plugged in: green, 3 s
fresh()
alerts.take(state(), 0)
alerts.take(state(charging=True), 10)
assert alerts.look(10) == ("charger", "64%", "green"), alerts.look(10)
assert alerts.look(12.9) == ("charger", "64%", "green")
assert alerts.look(13.1) is None

# Unplugged: nothing
fresh()
alerts.take(state(charging=True), 0)
alerts.take(state(charging=False), 5)
assert alerts.look(5) is None

# Headphones: the output changes to another device
fresh()
alerts.take(state(), 0)
alerts.take(state(output="{pods}", output_name="AirPods"), 1)
assert alerts.look(1) == ("headphones", "AirPods", ""), alerts.look(1)
assert alerts.look(4.1) is None
# The output goes away: nothing, and no crash. Not even its volume going to 0
alerts.take(state(output="", output_name="", volume=0), 10)
assert alerts.look(10) is None
# It comes back: the same device as before, so nothing at all
alerts.take(state(output="{pods}", output_name="AirPods", volume=62), 20)
assert alerts.look(20) is None, alerts.look(20)
# Another device with another volume: only the headphones show, for their 3 seconds
fresh()
alerts.take(state(volume=40), 0)
alerts.take(state(output="{pods}", output_name="AirPods", volume=25), 1)
assert alerts.look(1.5) == ("headphones", "AirPods", ""), alerts.look(1.5)
assert alerts.look(3.5) == ("headphones", "AirPods", ""), alerts.look(3.5)

# The volume: one alert that keeps its seconds going, with the newest number
fresh()
alerts.take(state(volume=40), 0)
alerts.take(state(volume=62), 10)
assert alerts.look(10) == ("volume", "62", "")
alerts.take(state(volume=70), 11.5)
assert alerts.look(13) == ("volume", "70", ""), alerts.look(13)
assert alerts.look(13.4) == ("volume", "70", "")
assert alerts.look(13.6) is None
alerts.take(state(volume=70, muted=True), 20)
assert alerts.look(20) == ("volume", "Muted", "")

# The battery: only under 20% while not charging
fresh()
alerts.take(state(battery=25), 0)
assert alerts.look(0) is None
alerts.take(state(battery=18), 1)
assert alerts.look(1) == ("battery", "18%", "warm"), alerts.look(1)
alerts.take(state(battery=9), 2)
assert alerts.look(2) == ("battery", "9%", "red")
alerts.take(state(battery=9, charging=True), 3)
assert alerts.look(3) == ("charger", "9%", "green")  # the plug-in shows its seconds
assert alerts.look(7) is None  # then everything goes, also below 20%
# A one-off wins over the low battery while it shows
fresh()
alerts.take(state(battery=12), 0)
alerts.take(state(battery=12, volume=50), 1)
assert alerts.look(1) == ("volume", "50", "")
assert alerts.look(5) == ("battery", "12%", "warm")

# No battery: never a battery item, no note line
fresh()
alerts.take(state(battery=None), 0)
alerts.take(state(battery=None, charging=True), 1)
assert alerts.look(1) is None
assert alerts.line(state(battery=None)) == ""
assert alerts.line(None) == ""

# Her note, as Umar approved it
assert alerts.line(state(battery=64, charging=True)) == "Battery: 64%, charging."
assert alerts.line(state(battery=18)) == "Battery: 18%, not charging."
for text in ["how much battery have I got?", "is it charging?", "is it plugged in?", "How's my power?"]:
    assert alerts.asked(text), text
for text in ["hi", "play some music", "what's the weather?"]:
    assert not alerts.asked(text), text

# A switch that is off hides its kind
fresh()
alerts.values["alert volume"] = False
alerts.take(state(volume=40), 0)
alerts.take(state(volume=60), 1)
assert alerts.look(1) is None
alerts.values["alert volume"] = True

# What Windows says about the battery
assert alerts.battery_from(flag=128, percent=255) is None  # no battery
assert alerts.battery_from(flag=255, percent=50) is None  # unknown
assert alerts.battery_from(flag=1, percent=255) is None
assert alerts.battery_from(flag=8, percent=77) == 77

print("alerts: all good")
