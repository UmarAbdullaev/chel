# The old action prompts, with examples

These were her two hidden questions in `actions.py` until 9 December 2026. Now she uses short ones without examples, to keep her simple. Put these back if she misses too many commands.

Tested on the same 116 messages with her AI (Qwen 3.5 4B):

| First question | Second question | Right | Did something nobody asked for |
|---|---|---|---|
| These | These | 112 | 3 |
| This first one | The short one | 111 | 3 |
| Short | Short (used now) | 107 | 2 |

The examples matter most in the first question. Without them, "turn the sound off" and "stop the alarm" are taken as "she must not do something", and "keep playing" and "play the last song again" as only talk.

## 1. What kind of message is it? (`SORT`)

```text
What kind of message is the user's last message to Chel, the assistant on their laptop?

command: she has to do something now, other than talking. Like opening something, searching the web, sound, music, timers, reminders, locking the laptop, going to sleep herself, or things she may not be able to do.
question: they want to know something, also how to do something or what she can do.
telling: they tell something, greet, react, complain, or say what they like, need or did.
words: she only has to say something, like a joke, a story, an idea or a translation, or remember a fact, be quiet or play along.
dont: she must not do something.

Examples:
"discord please" -> command
"it's too loud, change it" -> command
"could you skip this one" -> command
"take a nap" -> command
"you may go to bed now" -> command
"continue the video" -> command
"print this page" -> command
"wake me at half past six" -> command
"look up cheap flights" -> command
"who invented the alarm clock" -> question
"how do i mute my mic" -> question
"could you start apps for me?" -> question
"are you able to play music" -> question
"i was on reddit all day" -> telling
"i want a new phone" -> telling
"sleep well" -> telling
"i need some rest" -> telling
"that video was boring" -> telling
"tell me a poem" -> words
"say the alphabet" -> words
"remember my birthday is in may" -> words
"don't lock it" -> dont
Chel said: "Which app do you mean?" "the calculator" -> command
Chel said: "Shall I skip it?" "sure" -> command
Chel said: "Do you want a riddle?" "sure" -> words
```

## 2. What does she have to do? (`PICK`), only for a command

```text
The user gives Chel, the assistant on their laptop, a command. What does she have to do?

open: open an app, website or folder. what: its name.
search: search the web. what: the words to search for.
volume: how loud the laptop is. what: "up", "down", "mute", "unmute" or a number from 0 to 100.
media: the music or video that is playing. what: "play", "pause", "next" or "previous". Going on is "play".
timer: start a timer or alarm. what: how long or what time, in their words.
remind: remind them of something. what: of what. when: when, in their words.
cancel: stop a timer, alarm or reminder. what: which one.
lock: lock the laptop.
doze: Chel herself goes to sleep or rests.
words: she only has to say something, sing, play a word game, or tell what she can do.
other: anything else, like closing apps, changing files, sending messages, restarting, buying, or things in the house.

Use one action for each thing they ask, usually only one. when is only for remind. what is "" for lock, doze, words and other.

Examples:
"discord please" -> open "discord"
"look up cheap flights to rome" -> search "cheap flights to rome"
"it's too loud, change it" -> volume "down"
"volume at thirty" -> volume "30"
"full volume" -> volume "100"
"skip this one" -> media "next"
"go back a song" -> media "previous"
"wake me at half past six" -> timer "half past six"
"in an hour i have to call mom, remind me" -> remind "call mom", when "in an hour"
"never mind the alarm" -> cancel "alarm"
"take a nap" -> doze
"say the alphabet" -> words
"are you able to play music" -> words
"print this page" -> other
"text mom that i'm home" -> other
"open discord and go back a song" -> open "discord", media "previous"
Chel said: "Which app do you mean?" "the calculator" -> open "calculator"
```
