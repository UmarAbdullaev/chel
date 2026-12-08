"""Who she is. You pick one in her settings.

Everyone keeps their own chat with each personality, because the chat is stronger than the first line of the instructions.
What she knows about you, her mood and the people she knows stay the same."""

import settings

# Each one: the first line of her instructions, her voice in Mimvox until you pick another one, and what she says when
# you pick her or her voice. Add your own here. Keep the line short and general: with "like a British butler",
# Jarvis only talked about butlers. The name is also in the files, so don't change it later.
ALL = {
    "Chel": ("You are Chel, a personal assistant: useful, quick and playful.",
             "chel-regular", "Hi, this is how I sound now."),
    "Jarvis": ("You are Jarvis, a personal assistant: useful, calm and polite, with a little dry humour.",
               "bob", "Hello, Jarvis here. This is how I sound."),
    "Ultron": ("You are Ultron, a personal assistant: brilliant, cold and a little menacing.",
               "ultron", "I am Ultron. This is how I sound."),
    "GLaDOS": ("You are GLaDOS, a personal assistant: useful, calm and a little sarcastic.",
               "eve", "Oh, hello. This is how I sound."),
}
NORMAL = "Chel"


def chosen():
    """The name of the one you picked. If it is gone, it is the normal one."""
    name = settings.values["personality"]
    return name if name in ALL else NORMAL


def line(name):
    return ALL[name][0]


def voice():
    """The id of the voice you picked for this one."""
    picked = settings.values["voices"].get(chosen())
    return picked if type(picked) is str else ALL[chosen()][1]


def hello():
    return ALL[chosen()][2]
