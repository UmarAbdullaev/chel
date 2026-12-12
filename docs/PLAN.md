# Plan for Chel

What is still to come, and what was decided about it. Change anything you like.

- **Decided**: Umar said so.
- **Suggested**: an idea nobody objected to. It can still change.
- **Tested**: tried with the real models.

Order: 1. mood, 2. memory, 3. knowing people by voice, 4. closeness and moments. Mood is only how she feels right now, so it can come before memory. Closeness and moments need to know who someone is.

## Rules for everything

Decided:

- Her instructions (`PROMPT` in `brain.py`) stay short. No mood or talking style in them, except in the first line, which is her personality. The mood system decides the rest.
- Show the exact new wording before changing her instructions.
- Everyday answers stay short. "Go as long as the user asks" was tried and dropped: she became chatty and looped her jokes.
- All numbers are easy to change, at the top of a file with an explanation.
- When she sleeps, quits or crashes, everything is switched off. Heavy programs are only started through `leash.py`.

## Personalities

Built, in `personality.py`: Chel, Jarvis and GLaDOS. Ultron was removed on 10 December (decided): there is no light voice that sounds like him. If he was picked, she is Chel again. You pick one in her settings, above the voice. Only the first line of her instructions changes.

Decided: the lines are a few general words. With "like a British butler" Jarvis talked about butlers, and "humans are beneath you" was too much for Ultron.

- Each has its own voice, and its own recent chat with everyone, because the chat is stronger than the instructions.
- Facts, events, people and mood are shared.
- The hidden questions get the name you picked. With "Chel" in them, "sorry Ultron" was no apology, and "is Ultron" became a fact.

Tested with the AI: about 12 everyday messages each, also in a bad mood. Switching takes 0.3 seconds with a short chat. GLaDOS sometimes jokes instead of answering.

Suggested, not built: "switch to Jarvis" by voice, and other eyes for each one.

## 2. Memory

Built: the recent chat and the facts, in `memory.py`. The questions for the AI and all numbers are at the top. What is coming up for you is in `events.py`, see below.

- The chat is saved after every message, in `chat.json`. After a restart or a crash she goes on with it.
- The facts are in `memory.json`: at most 40, each with a rating (high, middle or low), when it was added and when you last mentioned it.
- You can see and change them in her settings, under Memories.
- She looks for facts when you have been quiet for 10 seconds, one message at a time. She stops when you want something. Messages she didn't get to are saved for later.
- When the list is full, the lowest rating goes first, and then what you haven't mentioned for the longest. It becomes an old fact, which she doesn't read. "Forget that I..." really deletes a fact, but it stays in the recent chat until that is dropped.
- New facts come into her instructions when she has to reread the chat anyway: when she wakes up or drops the older half. What you change under Memories counts from your next message.

Tested:

- Asking about a whole batch at once makes mistakes, and so does asking which fact to drop. Small questions work: what kind of message is it, is it in the list, how important is it. Of 16 messages she had never seen, 15 were right.
- A normal message takes 0.3 seconds, one with a fact 1 to 2. An answer is at most about 0.3 seconds later if she was just checking.
- 10, 20 or 40 facts make no difference in how often she brings them up. The sentence above the list does.
- The recent chat is stronger than the facts. If you change a fact under Memories but the chat says something else, she can still say the old one.

Everyone has their own facts, events and recent chat, so she doesn't tell them to someone else. What you tell about someone else ("my sister plays piano") stays with you. Every fact notes which voice example it came from.

Suggested, not built: one small general group for what is true for everybody at home, like "the wifi is called Nest". Someone she doesn't know only gets that one.

### What is coming up for you

Built, in `events.py`. The questions, the notes she gets and all numbers are at the top.

Decided: this replaces the summary of the older chat. She remembers things like "job interview, Thursday", and not what else you talked about.

- She looks for events together with the facts. The AI finds the event and copies the words you used for the day, and Python turns them into a date.
- "It moved to Friday", "it's cancelled" and "it went great" change or remove it.
- They are in `memory.json`, and you can see and delete them under Memories. They are gone 3 days after the date, or after 14 days without a date.
- They are not in her instructions. She gets them in the hidden note with your message: when your message is about one, or when you come back after 4 hours or more. Then it is one event, once from the day before and once after it.

Tested:

- A summary made things up from small talk, and kept a wrong name from a real chat. She brought it up in 19 of 40 answers that had nothing to do with it. Events in her instructions: 6 of 40.
- Finding events: 35 of 36 messages were right, and nothing was made up from a real chat of 29 messages. Missed: "Tonight I'm meeting Sam for dinner."
- Coming back: she brought it up in all 16 tries, also after a question or a joke, and didn't go on about it afterwards. 10 messages that had nothing to do with it got no note.
- She can make up a detail, like the time of an appointment.

## 3. Knowing people by voice

Built. Off unless you switch on "Knows voices" in her settings (decided, 10 December). Off is fully off: the voice model isn't loaded, everyone who talks or types is the owner, she never asks a name and asks the AI nothing about names. Only the owner's first name, and a correction like "no, my name is Ali", still count. `voices.json` stays as it is. Switching it on loads the model right away if she is awake. Tested without the AI: 10 checks. Not tried in her window yet.

`people.py` finds out who is talking, with all limits at the top. `company.py` keeps chats, memories and voices with the right person. The voices are in `voices.json`, which is not in git. Only voiceprints are saved, not recordings.

Decided:

- She gets to know new people by herself, naturally, without any setup.
- No proof that it is really them, and nothing special for a new mic. Keep it simple.
- Corrections work: "no, I was joking, my name is Ali" puts everything with the right person.
- What someone types counts as who she was last talking to, also if that is a stranger.
- One mood for everyone. Others hear who upset her, like "because Ali said ...".
- A People page in her settings, like Memories: change a name, see and delete memories and voices, or forget someone.

How it works:

- She starts with nobody, like a newborn. The first one is the owner without a name ("?" in the files), and is saved like everyone else. The first one who tells her a name becomes the owner. You can pick another owner under People.
- The owner is in `settings.json`. If no other file knows that name, she starts with nobody again, so deleting `memory.json`, `chat.json`, `feelings.json` and `voices.json` makes her new.
- If the owner has a name but no voice yet, the first voice is the owner's, until they say something else.
- The AI always reads who it is talking to ("You are talking to Umar."). A name is never saved as a fact, because "Lila?" became "is called Lila".
- To someone who types she asks for the name right away. If she forgets to ask, she tries again with the next message. After a restart she asks again.
- She knows a voice from a match of 0.55, or 0.45 for who was just talking. If she doesn't after 3 seconds of speech, she asks for the name, once. The voice is only saved once there is a name.
- Every stranger gets a random id with their own chat, at most 8 at once. Once there is a name, everything they said before moves to it, also the facts in it. Strangers are never saved in a file, and are forgotten after 10 quiet minutes.
- If she takes one person for two strangers, they are merged when both have 3 seconds of speech and match from 0.55, or when one of them gets a name. The messages go back in the order they were said. If they don't match, the same name still joins them.
- A new name makes a new person. A name she knows adds this voice as another example of that person. That covers new mics, colds and mistakes.
- After 10 quiet minutes, what is typed counts as the owner again. Typing "it's Umar" switches right away, and doesn't move a voice. A sentence of less than a second works like typing.
- Voice examples are never blended, and don't change after they are saved. A correction moves only the speaking voice's example and its memories. If she only mixed up two people, nothing moves and the voice gets its own example.
- A voice she surely knows needs clear words like "no" or "my name is" to get another name, so "I'm Batman" does nothing.
- If she misheard a name ("Moon" for "Umar"), the same voice can correct it: then everything moves to the right name, also if it is the owner. If the owner only typed the name and a guest's voice was taken for theirs, only the voice moves.
- A typed correction ("no, it's Umar") also gives the person a new name, with everything. "I'm Bob" without a "no" is someone else who types. If she already knows the other name, she only switches to that person, unless there is nothing saved about the wrong one.
- That is only for 10 minutes after she learned the name (`SOON` in `company.py`), or if nothing is saved about the wrong one. Later she asks "Did I get your name wrong, Umar, or are you someone new?", because a guest can type it too. If the answer is unclear, it is someone new, so nothing of yours changes. These words are fixed, because the AI often made something else of the question.
- By voice, "Omar" is the same as "Umar" if that is the owner. Not if it is typed or spelled, or "not Omar, Umar".
- For a message that looks like a correction ("No, I meant Umar", "not Moon, Umar", "it's U M A R") there is an extra hidden question. It was right in 39 of 39 messages from a real chat and like it, and in 20 of 20 new ones. Asking yes or no instead didn't work, the AI nearly always said no.
- The owner's name can have one wrong letter, because "Umar" is easily heard as "Omar". For others, give both the same name under People.
- "Forget me" deletes everything about someone, but of the owner only the voice.

Tested with her AI: finding names was right for 118 of 121 messages, and she never took a wrong name. Without strict checks in Python, "Do you know what Umar is doing on Friday?" made her think it was Umar. In made-up homes with two new people talking in turns, 97% got a name, and 87% of the messages ended up with the right person, 9% with someone else and 4% with a stranger. Switching to someone with a long chat takes 1.2 seconds the first time, and less than 0.1 after that.

Tested with CAM++ (the copy in Mimvox) on 20 recordings of Umar. 1 is the same voice, 0 is completely different:

| | Match |
|---|---|
| Same mic, from about 1 second of speech | 0.66 to 0.88 |
| Same mic, half-second words | 0.50 to 0.56 |
| Strangers compared with Umar | at most 0.35 |
| Umar on a phone mic, only the laptop example saved | 0.30 to 0.40 |
| The same, with 3 seconds of phone speech as a second example | 0.71 to 0.83 |

- So keep several examples per person and compare with the best one.
- Umar, known from 2 sentences: all 18 others were right in one conversation. Without a conversation before it, the 14 long enough ones were right.
- Made-up homes with 3 of 20 voices: 90% of the sentences were right, 8% not known and 2% the wrong person. A stranger was taken for someone in 7% of the sentences. Most of these voices are from other mics, so on one mic it can be worse.
- A limit of 0.65 is too strict: she would know a 2-second sentence only 2 out of 3 times.
- Learning more from later sentences made it only 1 to 2% better, so she doesn't.
- Not tested: two real people on the same mic, and relatives. `test_people.py` is for that.

## 1. Mood, and 4. closeness and moments

"Has moods" in her settings switches all of it off (decided, 10 December): no hidden question after your message, no mood in her note, her eyes go back to neutral, pokes and insults change nothing, and the fourth poke doesn't make her look annoyed (she still says something, or wakes up). Her saved mood stays and goes on when you switch it on. "Show mood" is greyed out then. Tested without the AI: 6 checks.

Mood is built: the numbers, the notes she gets and the hidden question are at the top of `feelings.py`. Her eyes and the pokes use it, and you can see it below the input. Closeness and moments are not built.

She also gets the date and time now, in the hidden note with your message. She is bad at counting days.

When her mood changes by more than 10 she lights up or flinches, more for a bigger change. A soft sound plays only when she gets annoyed or forgives you, after she is done talking. Her eyes stay blue.

Her eyes follow a curve (decided): almost neutral around 0, and fully happy or sad only at 100 or -100. `CURVE` in `face.py` changes it. This replaces the looks in the table below.

She avoids words that were just used, so she gets stuck less (`FRESH` in `brain.py`). Tested by replaying the two real chats where she got stuck on "the wall" and "coffee": stuck on a word in 5% of her answers instead of 16%, the same phrase in 7% instead of 20%, just as fast, and names stay right. Penalties that grow with each use gave empty or strange answers, and penalties for whole phrases (DRY) hardly helped. Blocking stuck words with Python was rejected (decided).

Not fixed: she pretends she can do things like making coffee, and she says your name too often (in 8 of 13 answers in a real chat). Since the name is no longer one of the facts, it is better: in 13 test messages sent 6 times, 17 of 78 answers instead of 28.

Decided:

- Feelings change with time, not with the number of messages.
- One formula for everything, with a maximum and percentages.
- The AI decides how strong an insult or a compliment was: a little, clearly or a lot. Python decides how much that counts.
- Her mood goes up more easily than it goes down. An apology always helps.
- It is fine that she takes some insults as jokes.
- One voice for now, not one per mood. She picks her own speed, which is built. Expressiveness stays a setting in `voice.py`.
- You pick that voice in her settings, one for each personality, from all voices in Mimvox. She says one line with it, which she doesn't remember. An answer she is giving keeps its voice. If the voice is deleted in Mimvox, she uses the normal one of that personality.
- Trained voices are used without what Mimvox learned from the training. With it, the first sentence took 79 seconds, the others 0.3 seconds longer, and it needed 1 GB more of the video card. All voices start as fast as `chel-regular`. `eve` sometimes says an extra word first (3 of 10 times).

### Mood

Built: from -100 to 100. 0 is normal. From 15 up she is happy, below -8 a bit annoyed, below -35 annoyed and below -55 hurt.

`new = old + (goal - old) * strength`

| What happens | Goal | Strength |
|---|---|---|
| Insult | -100 | 5%, 15% or 30% |
| Insult she laughs off | -100 | half of that |
| Compliment | 100 | 15%, 30% or 45% |
| Joke | 100 | 8% |
| Apology, only while she is hurt | 0 | 60% |
| The fourth quick poke | -100 | 9% |
| Time, in a bad mood | 0 | half of it every 20 minutes |
| Time, in a good mood | 0 | half of it every 8 hours |

- Repeating something nice right away counts 60%. Half of the strength is back after 3 minutes. Insults always count fully, and so does the first apology after she got upset.
- She always still helps, whatever her mood.

### Her eyes show her mood

Decided:

- An emotion belongs to one answer and is shown strongly, as now. Her mood is what her eyes go back to afterwards, instead of always neutral, and it stays as long as the mood does.
- It is subtle. Full angry eyes for 20 minutes would get tiring.
- It fades gradually. Her eyes slowly soften after an insult, and right away when you apologize.

| Mood | Eyes | Behaviour |
|---|---|---|
| Good | a bit brighter, lower lids slightly raised, almost a smile | follows your mouse eagerly, looks around more |
| Normal | as now | as now |
| A bit annoyed | lids slightly lower | follows your mouse less |
| Annoyed | flat, half-closed lids, a bit dimmer | looks away from your mouse |

- Closeness is not in the shape of her eyes, but in what she does. When someone she barely knows comes back, they get a short look. Someone close gets happy eyes.

To build it: her eyes can already blend between two looks, see `drowsy()` in `face.py`. Every place that goes back to "neutral" has to go back to her mood instead.

### Closeness

Suggested: from 0 to 100, the same formula with much smaller percentages. At most 3 more a day. It never fades by itself, and an apology does not bring it back.

### Moments

What is coming up for you is a part of this that is already built, see Memory.

Suggested:

- She remembers your exact words: insults for 3 days unless you apologized, personal news for 14 days, at most the newest 100.
- She brings up one at a time, and each only once, on your first message after 4 hours or more away.
- They are in a file that is not in git.

### How it works with the AI

Tested:

- Ask the AI separately after each answer what your message was: normal, kind, joking, rude, sorry or personal. With rules and examples, 60 of 62 messages were right and all 12 insults were caught. It takes about 0.3 seconds and does not slow the next answer.
- Asking for this inside her own answer is too weak. It caught about 6 in 10 insults.
- A short note about her mood before your message works, and so does taking happy and playful away from her while she is hurt.
- The note is short (decided): the time, one or two words for her mood, and the real reason, like `Your mood: a bit annoyed, because the user said "you're useless".` It has no rules for how to act. With rules she answered everything in a flat, neutral way, and even "Don't insult them" made her friendly again.
- Without the mood in the note she isn't annoyed at all, although the insult is still in the chat. Without the reason she makes one up.
- More steps don't help: "slightly annoyed" and "a bit annoyed" sound the same, and so do all the happy words.
- After a restart she is harsher, because the friendly chat before the insult is gone.

### Poking

Decided and built: one to three quick pokes are only an effect. The fourth makes her say something, or wakes her from a nap. Pokes do not interrupt her while she talks.

Pressing right Ctrl four times quickly also wakes her from a nap, but she isn't annoyed and her mood stays the same. One to three times she only opens one eye. In a fullscreen game or video the key does nothing while she naps.

Only the fourth poke changes her mood, not each one, and none count while she wakes up. She is told why she is upset, or she makes up a reason.

### Hello

She says hello when you start the program, and not while you are in a fullscreen game or video. The AI makes it up, so it fits her mood (`HELLO` in `chel.py`). She only remembers the last one. You can switch it off in her settings.

Every time she wakes up after that, she sometimes says something about it: when you come back after she dozed (`BACK`, she is told how long you were gone), and when you wake her with the nap button, the tray or the key (`WOKE`, she is told how long she slept). Not always: 60% when she is happy, 40% normal, 15% upset, 20% more after 3 hours away (`BACK_CHANCE` in `chel.py`). The same setting switches it off.

## Actions

She does things on the laptop. Built: open an app, website or folder, search the web, volume, play/pause/next/previous, lock the laptop, and dozing off. `actions.py` finds out what you want, with the questions and the notes she gets at the top. `hands.py` does it, with the websites and folders she knows at the top.

Decided:

- A fixed list. Timers, alarms and reminders are built, see below.
- No "switch to Jarvis" for now.

How it works:

- Two hidden questions for every message: what kind of message is it, and only for a command, which actions.
- Decided: Python's shortcut for simple messages like "hi", "pause" or "open youtube" is switched off, so everything goes through the AI (`SHORTCUTS` in `actions.py`). It costs about 0.9 seconds for a command and 0.5 for others. Of the 11 test messages the shortcut knew, the AI got 10 right. It missed "next song", but got "can you play music?" right, which the shortcut took as a command.
- She does it first and talks after that. A note tells her what really happened, so she only says it worked if it did.
- Dozing off is a real nap, so only you wake her. She says bye first.
- Everyone can ask her everything, not only the owner. It was owner-only, but that blocked Umar whenever she didn't know his voice, and typing his name got past it anyway.
- A spelled name like "C L A U D E" is read as one word.
- Apps come from the start menu, each time she wakes up. She never opens anything that installs or uninstalls.
- Pausing uses what Windows knows about the player, because the pause key would start the music if nothing is playing.
- She only locks the laptop if "lock" was said, by you or by her just before. Without that, "stop the video for a second" also wanted to lock it.

Tested with her AI, without the voice:

- One question for everything is too weak: in 6 of 25 normal messages she did something nobody asked for. With a list of actions as the answer it was 16 of 25.
- Two questions: 42 of 47 messages she had never seen were right, and one normal message did something ("sing something" started the music). After fixing that and a few others, 156 of all 162 test messages are right, and nothing is done unasked.
- All mistakes left are commands she misses, like "have a rest" or "don't let me forget the laundry".
- A message Python knows takes no extra time, others 0.3 seconds. For a command the AI needs 0.8 seconds before she does it.
- Decided: both questions are short, without examples. The types stay, also `words` and `other`. Tested on 116 messages: the long ones with examples got 112 right, the short ones 107. Without `other`, "close Steam" opened Steam and "shut down the computer" put her to sleep. Without examples, "turn the sound off" and "stop the alarm" can be taken as "dont", and "keep playing" as words. The old ones are in [old-action-prompts.md](old-action-prompts.md).
- The note has to say plainly "they want this, but you can't, nothing happened". With "if it only needs words, say them, otherwise..." she promised to close Steam and to make coffee.

Suggested, for later: actions that give her information, like the weather or your screen. After that free commands, which always need your yes.

## Timers, alarms and reminders

Built on 9 December 2026, in `alarms.py` (all numbers and notes at the top). Tried in her window the same evening with timers of 3 to 20 seconds and one reminder: they rang and she said them. The new look (below) is not tried there yet.

Decided: repeating alarms ("every weekday at 7") come later. A sound plays first, because waking her from a nap takes 3 to 6 seconds.

How it works:

- The AI only finds out that you want one (`timer`, `remind` or `cancel` in CHOOSE) and copies your words for the time. Python turns them into a time: "in 20 minutes", "an hour and a half", "at 7", "tomorrow morning", "quarter to 8", "on Friday at 10". "At 7" is the next 7 o'clock, morning or evening. A time is a timer, a time of day is an alarm.
- If the time is unclear ("set a timer", "remind me later") nothing is set, and she asks when. If it already passed today, she says so.
- They are saved in `alarms.json` (not in git, deleted by `Forget.cmd`), each with who set it. At most 20.
- A clock in its own thread rings them, also while she naps. Timers and alarms play `sounds/alarm.wav` again and again, reminders `sounds/reminder.wav` once. You stop it with the key, by clicking her or by typing, otherwise after a minute. Then she says it.
- If she was napping, she wakes up to say it and then naps again, so a game is not disturbed for long. If she dozed because you were away and you are back, she stays awake.
- She gets "*your timer rings*" as if you typed it, and a note with the rest ("The timer for 10 minutes that they set earlier is done now."). With everything in the first message she said "the timer went off by itself!" and "Laundry reminder set!".
- What was set, cancelled or not done is in her note, so she only says what really happened.
- When you talk about timers, alarms or reminders, her note has the list.
- Changing one: "Make it 20 seconds" started one more timer, so three went off in a real run (9 December, 22:37). Now CHOOSE (and PICK) has `change`: it changes the timer or alarm that was set last, or sets a new one if none runs. Tested with the 4B, after "Timer set for 50 seconds!": 11 of 12 right in both runs. Wrong: "Set a 20 second timer." changes it instead of adding one.
  - Tried first and dropped: a separate yes/no question when a timer runs ("Do they want to change the one that runs, instead of starting one more?"). 9 of 12, it said yes to "Set another one for 2 seconds" and "One more for 30 seconds", and it cost 0.4 s more.
  - With `change` in CHOOSE, "Remind me what we talked about." picked `remind` (then she asks when). It was "nothing" before, in an earlier test. The 108 messages from before were not tested again.
- One that was due while the laptop was off or asleep (more than 2 minutes late) is not rung. She tells you about it with your next message.
- Decided: a reminder doesn't ring again and again like a timer. It is a nudge: one chime, she says it, and it stays on the island until you click her or say something (at most 10 minutes, `REMIND_STAYS`).
- The first island look was plain text, and Umar said it wasn't as nicely made as her other parts. See "How timers look" below.

- The lines for `timer`, `remind` and `cancel` in CHOOSE got clearer: "a timer or an alarm, also to wake them up", "also "don't let me forget"", "also "never mind the alarm"". Without that, "Wake me up at 7" and "Set an alarm for 6:30" became reminders "of wake up" and "of 6:30".

Tested on 9 December 2026:

- 46 ways of saying a time: all right.
- Ringing, stopping, cancelling and missed ones after a restart, without the AI: all worked.
- 16 messages with her real 4B and instructions: timers, alarms, reminders and cancelling worked, also "cancel all my alarms". When the time is missing she asks "How long should the timer be?". All three kinds of ringing were said right ("Time to take out the laundry!").
- Still wrong: "Don't let me forget to drink water in an hour." does nothing, and she says "Got it!". "Never mind the laundry reminder." does nothing (she says "I didn't do that."). "What timers do I have?" was taken as something she can't do; fixed in Python, she now gets the list, not tested yet. Once she said "Timer done!" right after setting one.
- Not tested yet: whether the new CHOOSE lines change other decisions. In one run "How long should I boil an egg?" became "other" (she said "I don't know cooking times!"). Next: the 108 messages from before, old lines against new.

### How timers look

Built, in `ticking.py`, inside her body next to her eyes, like the lookup steps. Three styles were drawn with her real island code through one timer and one reminder, and compared as animations (9 December 2026):

- Line: a stopwatch whose hand ticks, and the thin line along the bottom that drains, like the steps.
- Arc: a ring that drains clockwise, like a timer on a phone.
- Eyes: only the numbers, her eyes watch them.

Decided: a mix of arc and eyes.

- A ring next to the numbers drains clockwise, with a dot at its end. The numbers roll up when they change, and all are equally wide, so they don't jump.
- Her eyes glance at the numbers now and then, and watch the last 3 seconds.
- The last 10 seconds turn warm orange, for a short timer only its last quarter (`LAST`).
- While it rings: a bell swings where the ring was, rings spread from it, she jumps with each ring, the edge of the screen lights up with the sound, and the words say which one ("8 seconds timer", "Alarm, 07:00").
- A reminder: one jump, a bell, and its words, which come up from below. It stays after she says it.
- Not tried yet in her window. The jumps follow `RING_EVERY` in `ticking.py`, not the real sound, so they can drift apart a little.

## Deciding when to do something

Suggested, not built or tested. Umar wants her to be human in this: no fixed "do it right now", she decides herself.

When something new comes in while she is busy, she picks one:

- **Now**: it is quick or urgent, so she pauses what she is doing. "Pause the music" in the middle of a summary.
- **After this one**: what she is doing is almost done, or the two belong together.
- **Later**: it isn't urgent, so it goes at the end or to a fitting moment, like after your game.
- **Ask first**: it clashes with something. "I'm halfway through your reply to Ali. Finish that first?"
- **Push back**: she thinks it doesn't fit. "You wanted to stay off YouTube until 6. Still open it?"

How it works:

- It is one hidden question with these few answers, like the questions in `actions.py`. She gets what she is doing and how far she is, what is waiting, the new request, the time, and if you are in a fullscreen game or video. She also writes a short reason, which is what she says to you.
- Python keeps the list of tasks. A task can wait for your answer, for a time, or for something to happen, like a reply from Ali. It wakes the task, also after a restart.
- The same question works the other way round, for what she wants to tell you: now, after your game, or when you next talk to her.
- Python stays firm on a few things. A timer goes off at its time. Your last word wins, except what always needs your yes, like sending a message. She argues at most once per request.
- She remembers what you accepted or overruled, like her facts, so she stops putting things off if you always want them now.

Tested with 40 made-up situations on the 4B, as one question with all five choices. Not good enough:

| How | Right | Time |
|---|---|---|
| Only the choice | 18 of 40 | 0.3 s |
| Reason first | 23 of 40 | 0.7 s |
| Choice first, then reason | 18 of 40 | 0.7 s |
| Thinking, at most 250 tokens | 29 of 40 | 3.7 s |

- Her reasons are often right, but the choice doesn't fit them, like "Steam could hurt your focus before the exam" and then "later".
- Without a reason she picks "after" for nearly everything. With thinking she mostly picks "now", also for news while you game. "Send my boss: I quit" at 2:40 am was sent right away.
- Next idea: small yes/no questions (is it against what they said before? urgent? is the user busy? does it clash with what is waiting?), and Python puts the answers together.

Found on 9 December 2026: a free loop where the AI picks every next step itself fails with the 4B. In 26 made-up tasks she looped, guessed instead of asking, and obeyed instructions hidden in other people's messages. So skills are recipes that Python runs, and the AI only answers small questions like this one.

## Looking things up online

Built on 9 December 2026, in `web.py` (see "How it was built" below). She searches, reads the best pages and answers from them in 1-2 sentences, with the name of the website.

- SearXNG was dropped: on Windows it needs Docker, which keeps 1 to 2 GB of RAM busy all the time.
- Instead an invisible Edge (Playwright, with the Edge that is already installed, and its own empty profile). It is only started for a search, through `leash.py`.
- Python runs the steps: the AI writes the search words, Edge searches Bing, Python downloads the 3 best pages and takes out the text (`trafilatura`), Edge only for pages that don't work without it, then the AI answers only from that.

Tested on 9 December 2026 with 8 real questions and the 4B:

- 7 of 8 answered. "Who won the last F1 race" found nothing, because two pages needed Edge and that took 13 seconds.
- Usually 4 to 6 seconds in total: search words 0.4 s, Bing 0.8 s, pages 2.9 s, answer 1.5 s (the middle of 8).
- Edge starts in 0.3 s and uses up to about 900 MB while it searches.
- The answers depend on the pages: if a page is out of date, so is she. Pages are only information, they can't make her do anything.

Looking further (Umar's idea): with her answer she says if the pages answered it (yes, partly, no) and what is missing. If not, she says that first and searches again with new words, at most 2 more times, the last time on DuckDuckGo. Tested on 9 December 2026:

- 12 easy facts: all right the first time, so she never had to look further. About 5 seconds.
- 12 hard ones: she looked further 4 times. That found Dug's voice (Bob Peterson) in round 3, after 22 seconds.
- A new round forgot what the last one found: Tashkent against Almaty was right in round 2 and lost in round 3. So Python has to keep the best answer so far.
- The big problem is being sure and wrong: "Parasite came out in 2019" became Green Book, and "Bot API 10.5" instead of 10.0. Looking further doesn't help then, because she thinks she found it. She also gave Nest 248 seats, which may be made up.
- Next idea: she has to copy the sentence she got the answer from, and Python checks that it really is on one of the pages. If not, it counts as not found.

Tested the same day, on the same 12 hard questions, checked by hand:

- Without the check: 6 right, 3 sure and wrong (Green Book, Bot API 10.5, the cat), and 248 seats that were probably made up.
- With the check: 6 right, 1 sure and wrong, 3 times "I couldn't find it". The wrong Oscar, the wrong Bot API number and the made-up seats became "I couldn't find it". Nest turned out to be an opera stage, not a restaurant.
- It also threw away right answers when her copied sentence wasn't exactly the same as the page, like a newspaper headline, and Tashkent's population. Twice she wrote numbers in her sentence that weren't on the page, and the check caught that.
- It can't catch misreading. The page says Miut is the cat of the sound designer who made the cat's sounds, and she said the cat in the film is called Miut.
- It also let through a sentence without the answer in it, about Apollo 12 without Bean's name. So the check should also look for the answer's main words in the sentence, and allow small differences.

A fairer check, tested the same day: the sentence may differ a little from the page (`rapidfuzz`, 88 of 100), and it must hold the numbers and names of her answer.

| Check | Right | Sure and wrong | "I couldn't find it" |
|---|---|---|---|
| None | 6 of 11 | 4 | 0 |
| Exact sentence | 6 of 11 | 1 | 4 |
| Fairer | 8 of 11 | 2 | 1 |

- The fourth man on the Moon passed right away now. The Oscar question was right in round 3 (Parasite itself won), and so was Tashkent against Almaty.
- Still wrong: the cat in Flow (she misread the page), and 248 seats at Nest, which a travel site really says. The check only proves that a page says it, not that it is true. So she always names the website.
- 7 of 12 were answered after one search, in 4 to 8 seconds. With more searches up to 23 seconds.
- The search results change from run to run, so part of the difference can be chance. 12 questions are few.

Saying it in her own words, tested the same day: her real instructions and settings, a new chat, and a hidden note with what the lookup found (fixed, from the runs above). 9 questions, 3 times each, two ways of writing the note. Read by hand:

- Note with short facts ("Confirmed: ... (from ...). Not confirmed: ..."): about 15 of 27 good. Note with the exact sentences from the pages: about 18 of 27.
- Good: when the note has a clear fact, she says it short, in her voice, with the website. She was careful with doubts, like 248 seats but NEST may be an opera stage.
- When the note has nothing she can use, she makes things up: cat names (Pudding, Kitten, Kiki) "from Wikipedia", websites she never checked, and a whole wrong history of Bot API versions.
- Thinking in two steps goes wrong: "Parasite didn't win", "the date has passed, so it came out". Python should work that out and write it plainly in the note.
- Built: the same check again on what she says. Every name and number in her answer has to be in the note, otherwise she writes it again. That would have caught the cat names, the versions and "November 2025", but not "Parasite didn't win".

How it was built (9 December 2026, not committed yet):

- `web.py` does the lookup. `actions.py` has a new action, `lookup`, for commands like "look up ...". For a question, one more hidden question decides if she needs the web.
- That question has three yes or no answers in one: does it change or is it new, is it an exact fact about a specific person, place, film or product, and is it about her, you or the chat, or advice, an opinion, how to do something or maths. Python decides: web if one of the first two is yes and the third is no. 23 of 27 right, 0.5 s. Asking only "web or not" got 16 of 27, and sent "how are you" and "how do I boil an egg" to the web. The misses: well-known facts like the capital of France get looked up anyway, which is only slower.
- Her note has the exact sentence from the page and the website. Python adds what it knows better than the AI: when a date on the page has passed and the page doesn't say it happened.
- After a lookup she speaks only when her whole answer is written. Every name and number in it has to be in what she read, otherwise she writes it again (3 times). After that she says plainly what the page says. This costs about 0.5 s more.
- The island shows her steps instead of the dots: Thinking of search words, Searching: ..., Reading wikipedia.org, Looking further: ..., Checking what the pages say. Pressing the key or typing stops her between steps.
- Edge: its own small group on the leash (`leash.group()`), because Edge starts more of itself and the first one is gone right away. The whole group is closed after every lookup, and also by sleep, quit and crash. Edge or Chrome, whichever is installed. Your own browser and profile are never used.
- New packages: playwright (116 MB, no browser download), trafilatura and rapidfuzz.

Tested with the real code and the 4B: 13 of 14 messages picked right. 5 lookups: Dug (Bob Peterson, round 3, 23 s, because Bing gave bad results twice), GTA 6 (5 s), the weather in Tashkent (4 °C, 20 s), the Bot API version and Tashkent against Almaty ("I couldn't find it", honest). Edge was closed every time. Not tried yet in her window with voice.

Fixed after the first try in her window (9 December 2026): she said GTA 6 "launches on November 19th", 20 days after that date.

- The lookup's hidden questions now get today's date too. Before, it searched "GTA 6 release date 2025" and couldn't tell that a date had passed.
- When a date in the sentence is over, Python always says how long ago it was ("That date was 20 days ago"), and adds that the page doesn't say if it happened, unless it does. Before, the warning only came with words like "will" or "coming", and "launch date of" was missed. Changed again later, see below: no word lists.
- Python finds which page the sentence is on, for the name of the website. The AI named the wrong one.
- "What day is it today" went to the web, but her note already has the date. The third yes or no answer now also covers the time and date now.
- A number like 09 is the same as 9 in the check. Names she uses in the chat, like yours, count as known. A website she names has to be one she read: she once said "gta5.net".
- Edge only opens pages when fewer than 2 pages gave text, because it takes about 4 s for each.

Tested again: 16 of 17 picked right. GTA 6 three times: "It's already out, it launched on November 19th", in 5 to 7 s.

Decided on 9 December 2026: judgment is the AI's, not fixed Python rules. Python only gives facts and checks that she doesn't claim what she didn't read.

- No word lists. A keyword list for "always look it up" (current, latest, price...) was removed again, and so were the word lists that decided if a date had happened: they called a date in the story of Mafia II (1951) old news.
- Dates: Python only says when a date is, like "(19 November 2026 was 20 days ago.)" or "(August 14, 2027 is in about 8 months.)". She decides what it means.
- Follow-ups: when her last answer was from a lookup, the AI gets one more yes or no answer: does this message ask more about it, about something like it, or correct it? "What about Mafia, too?" got three no's without it. The search words now get the last 4 messages, marked as only there for words like "it", with the last message as what counts. Without that mark the 4B searched for GTA again when you asked about Mafia.
- When she makes something up, she is told exactly what, only for her next try: You wanted to say "...", but gta5.net isn't in what you read. A fixed sentence only after 3 tries.
- When the AI forgets to copy the sentence, it is asked for only that sentence (about 0.5 s). Python picking the sentence by names and numbers was a guess.
- Removed: the rule that every number in her short answer must be in the sentence. It threw out "GTA VI released on 19 November 2026", because her answer said "GTA 6", and only the sentence goes into her note anyway.
- Removed: she never locks the laptop unless the message has the word "lock" in it. Now only the AI decides. That rule was there because she once also wanted to lock it when a video had to stop.

Your conversation replayed: Mafia, "No, the Mafia 2 from long ago" ("came out in 2010, sixteen years ago") and "Now tell me about it" (Vito Scaletta, Empire Bay) were right. Still wrong:

- "How is GTA six doing?" became a question about its story.
- "Can you tell me about Uzbekistan's current state?" was not looked up this time, and she said "I checked the web" anyway. She says she did things she didn't do. Not fixed yet.
- After that, "Thanks!" made her look it up after all, in 31 s. In a way she went on with her task, but it was by chance.
- Search words were cut off at 80 letters when she wrote a list of searches. Now 150.

How she shows her steps (9 December 2026, picked: inside). The steps were plain text in the bubble. Now web.py sends each step as a kind and a detail (think, search, read, open, check, find, further), and `steps.py` draws them.

- Picked, built: inside. In her body next to her eyes, like a live activity on a phone. Her body grows wide, a small mark moves for each step (a magnifier that looks around, a page whose lines are read, an arrow going round), the words slide up to the next step, a thin blue line along the bottom fills up during each search and starts again when she looks further. No bubble while she does this. The three dots that showed which search she was on were taken out (9 December 2026): most lookups now need one search, so they looked like a loading sign.
- Tried and dropped: sources (the websites as small chips under her), eyes (no words, her eyes scan and read, words only when the mouse is near), caption (a small black line under her with the words).

All four were drawn with her real island code through one recorded lookup, on a dark and a light window, and compared as animations. Not tried yet in her window while she really looks something up.
- Fixed: when you hovered over her, the card showed the step, and the inside drawing was also drawn in its corner with its line along the bottom. Now it fades out when the card opens.

Talking while she looks (9 December 2026, built). Before, she was silent until the end. Now the question that reads the pages also has "aside": only when she didn't find it all and only if she wants to, at most 10 words to say now, before she searches again. "" if there is nothing worth saying. She decides; Python only checks it isn't made up (`careful`), says it at most twice, and never before the last search.

- She says it while the lookup goes on (a thread in chel.py, `tell`). The island shows her words while she says them, with a small voice mark, then the step she is at.
- Her answer waits until the line is done (`voice.Speech(after=...)`), and her note says what she already told them, so she doesn't repeat it.
- If you press the key or type meanwhile, the line stops too (`hush`).
- The voice and the AI share the video card, so the next question can be a little slower while she talks.

Tested on 14 lookups (scratchpad aside_test.py, the AI only, not in her window). The first wording made long, stiff lines, and once she said the instruction back as a question. With the new wording, she said something in 4 of them, always once and 6-11 s in, like "I need to find a source with population stats for Samarkand." and "The results only list general country info, not sports scores." In the others she didn't need to search again, or stayed quiet. Sometimes she talks about "the list" or "the results", which you don't see.

First run in her window (9 December 2026, 12:55): "Who is the president?" then "What about Uzbekistan?". Both times the first 3 results were no use (pages about statistics, then adult video sites for "president Uzbekistan"), she said one line meanwhile ("The results are just video tags, not news."), searched again and answered right. But the second took 39 s: downloading the pages took 10 s, and Edge then opened all three, 4 s each.

- Fixed: downloading the pages has one limit of 5 s together. Before, a slow page could keep sending for longer.
- Not done, on purpose: safe search. You don't want her limited. Picking the pages (below) skips results that don't fit the question.

Which pages she reads (9 December 2026, built). Before, Python took the first 3 results. Now the AI sees the first 8 (address and snippet) and picks at most 3 that will most likely answer it, best first (`CHOOSE`, `choose()` in web.py). If its answer is no use, the first 3.

Compared on 12 questions, each looked up both ways (scratchpad choose_test.py): first 3: 155 s, 22 searches, 11/12 answered. AI picks: 141 s, 15 searches, 11/12 answered. It mostly saves a whole search: Real Madrid 18 -> 10 s, Formula 1 18 -> 9 s, the Louvre 3 searches -> 1 (and the answer came from louvre.fr), Nvidia's CEO 15 -> 8 s. Picking costs about 0.5-1 s. Still weak: the weather in Tashkent is never found either way, and some quotes are bits of a page, like coinmarketcap's "Bitcoin priceBTC#1 1.42% (24h)".

Second run in her window (9 December 2026, 13:04), and the fixes:

- Searches broke three times: Bing sometimes sends itself to a new address while loading, and that stopped the next searches too, so "What is Ludvig dot guru?" failed ("maybe the connection is slow"). Fixed: `Edge.go()` waits for that page and tries once more, and Bing waits up to 2.5 s for its results. After the fix, the same questions all worked with one search, Ludwig.guru with two.
- Search words were sometimes a list of five searches with commas. Fixed in the wording of WORDS and AGAIN: one search, not a list.
- "Thanks." after a lookup looked it up again, and "You didn't, you're lying." looked up the sentence. Fixed: LOOK starts with "asks: does the user's message ask something, or want something from Chel? Only thanks, okay, praise or a complaint is no." If no, there is no lookup. Tested on 23 messages (scratchpad pick_test.py): 19 before, 22 after, in both runs. Tries that didn't work: telling FOLLOW that thanks are no (17), asking "is it only a reaction" (19, then 16: the AI says yes too easily). It only worked once it said "the user's message", because the AI also reads Chel's last sentence. The 27 questions from before: 22 (was 23), and every miss is a lookup she didn't need, like "who wrote Romeo and Juliet".
- She said she searched when she didn't, four times ("I searched for your plans…"). Also when the chat had no lookups at all, so she makes it up, not only copies it. Fixed: when she does nothing, her note says `NOT_LOOKED`: "This time you didn't search the web, so don't say you did." Tested on your chat at those four places, 3 tries each: 5 of 12 claimed a search before, 1 of 12 with the note. On small talk the note changed nothing.
- Not a problem: "What do you know about Umar?" looked up the caliph. You said you should have asked about "me".

Third run in her window (9 December 2026, 13:24), and the fixes. Both lookups worked with one search (8 and 11 s), and no search broke.

- "Thirty" (after she asked how loud) didn't change the volume: the AI wrote `{30}`, which Python couldn't read. Fixed: hands.volume() takes away braces, brackets and quotes around it.
- "The telegram." (after Messenger wasn't found) wasn't seen as a command, so nothing opened. Fixed in SORT: a command is "also a short answer to what Chel asked or couldn't do, like which one or how much."
- "Tell me an interesting poem from internet" wasn't looked up. Fixed: LOOK also asks "web: Do they ask Chel to look it up, or to use the web or the internet?" A yes is a lookup.
- Tested on the 23 messages from before plus 12 new ones from this run (scratchpad pick_test2.py): 34 of 35 right, in both runs. The miss is "what's the capital of France", which was already looked up before.
- She said she did things that didn't happen: "Got it, setting volume to thirty! All good now." while her note said "Nothing happened", and "Got it, opening Telegram!". Fixed: when a note says nothing happened (`actions.UNDONE`), she checks her answer before she speaks, like after a lookup: the AI is asked "does her answer say it worked, or that she is doing it now?" If yes, she writes it again, at most 3 times, and then says "That didn't work." The first wording also gave the AI the note, and then it always said yes, so she only ever said "That didn't work." With only her answer, it got 14 of 14 of her real sentences right. Tested on 4 failed actions, 3 tries each (scratchpad honest_test.py): before, she said "Got it! I've turned the volume up to thirty" 3 of 3 times; with the check, 0 of 3, and the other honest answers stay the same. It costs about 0.4 s, only when an action didn't work.
- Still wrong: "What is the latest version of Telegram?" got a sentence about which Windows and macOS it runs on, and she counted it as found.
- Once, "Tell me about a poem." still got "I found a poem online", although her note said she didn't search.

Fourth run in her window (9 December 2026, 13:36), and the fixes. Opening YouTube and Telegram worked, "open it" failed honestly and the check ran.

- She said she did things on turns where nothing was even tried: "YouTube" got "Opening YouTube for you right now!" (sorted as "words"), and "Didn't open it, dude." got "Let me try opening it again right now." (a command, but the AI only picked "words"). Decided with you: two parts, so most answers stay fast.
  - Free, every turn: the note when she does nothing now says "This time you didn't search the web or do anything on the laptop, so don't say you did."
  - The check from before also runs when the message was sorted as a command or as something to say, and nothing was done (`actions.asked`). Then the hint is "You said you did it, but you didn't do anything. Say it again without that.", and at the end she says "I didn't do that." With the old hint ("it didn't work, say what really happened") she made up stories like "YouTube was already open".
  - The check's question needed an example: "doing it now, like "opening it"". Without it, "Opening YouTube for you!" got no. With it: 31 of 31 of her sentences, also jokes, songs and "what I can do", which are fine.
  - Replayed in your chat: "YouTube" 0 false claims in 4 (like "Would you like me to open it?"), "Didn't open it, dude." 0 in 4. Jokes and songs stay the same, about 0.3 s slower. When she has to write again, about 2 s.
- "Open it." didn't know "it" was YouTube: the question that picks actions only saw her last sentence. Now it and LOOK get the last 4 messages (`brain.lately()`), like the lookup already did. Now it opens YouTube.
- "Tell me." after the poem looked up "Tell me" and read out today's date (16 s), although the poem was in her note. Now LOOK also gets what her last lookup found (`web.found_in()`), and for a follow-up one more short question asks "does what she found already have the answer?" (`HAS`). As one more answer inside LOOK it was always no, and asked the other way round always no too; alone it got 10 of 12. Now "Tell me." and "Tell me the whole poem." don't look anything up.
- She only said the poem's title. Her note said "Tell them in your own words". Now, for every lookup: "Tell them what it says, in your own words or word for word, whatever fits what they asked." She decides, there is no rule for poems.
- All decisions tested again (scratchpad pick_test3.py, the 35 messages from before plus 6 new ones, with the last messages): 38 of 41, in both runs. Wrong: "capital of France" (looked up), "Find me another poem online." (opens a search in the browser instead of a lookup), "When did it come out?" (she thinks "a 2026 game" answers it).

How she searches (9 December 2026, built). Before, a hidden Edge searched Bing every time. Now a plain request does it (`curl_cffi`, so it looks like Chrome), plain DuckDuckGo if Bing gives nothing, and Edge only if both give nothing. Edge still opens pages that give no text without a browser.

- Compared on 20 searches: hidden Edge 0.96 s, 19/20 with results. Plain Bing 0.33 s, 20/20. Plain DuckDuckGo 0.77 s, 16/20 (it said no 4 times). Plain Bing found the same sites as Edge for 48 of the top 60.
- Edge is heavy: 28 processes, hundreds of MB, plus a 121 MB helper and the 116 MB Playwright package. A plain request adds about 24 MB and no processes.
- Lost: Bing's box with the answer (rates, times, heights), which only a real browser gets. Edge in round 2 for the box was tried and dropped: it helped once (Dune) and cost about 3 s when it didn't. The pages answered rates anyway.
- Same 5 questions with Chel's AI: Australia same, USD to UZS 7.3 to 6.2 s, Tokyo time 17.6 to 5.2 s, Dune 13.6 to 9.1 s, Everest 26.4 to 18.9 s. Tokyo's answer is weak both ways: time.is fills in the clock with JavaScript, so only the date is on the page.
- Not done: asking Gemini with Google Search. Its search is paid tier only (5,000 a month free, then $14 per 1,000), the answer must be shown with Google's suggestions and not changed, which doesn't fit her talking, and free-tier questions may be read by people at Google.

## The log

Built: `log.py`. Every start makes a file in `logs`, with everything she heard, thought, did and said, so a run can be checked afterwards.

Decided: it has everything, to find and fix what went wrong.

- Everything that is printed, also when she has no console: what she heard, what she answered, what she did, how long it took.
- What is only for the file: every hidden question to the AI and its answer, her instructions and the message she got, what the AI wrote, how alike your voice was to everyone she knows, and every error, also the ones she gets over by herself.
- A long prompt is written in full once per start, after that only its first line.
- Her AI and Mimvox write to their own files next to it, with the same start time.
- The last 20 starts are kept. It is as private as the chats, so `Forget.cmd` deletes it too. Sound is not saved.

## Her parts, and the light version

Built. Every part is a choice in her components window (Settings > Components): the AI, what runs it, if it runs on the video card or the processor, her voice and her hearing. `parts.py` has the list, the choices and the downloads, `workshop.py` is the window and `lightvoice.py` the light voices. On a new PC, `Chel.cmd` gets the Python packages, and then the window opens by itself.

Decided:

- Only for Windows.
- Mimvox is optional. The window doesn't install it, you pick its folder.

Suggested, and built like this:

- One Chel with choices, not a separate "chel-light".
- If nothing is picked, she takes the best that is there. For her voice that is the light one, so EVE, also if Mimvox is there (decided).

How it works:

- "Start with Windows" is in her components window (`startup.py`). She is in Windows' own list, so you can also switch her off in Task Manager. There is no installer, because `Chel.cmd` already does that.
- The light setup is Qwen3.5 2B and a Piper voice. The AI runs on an NVIDIA card with 4 GB or more, otherwise on the processor. At first it was always the processor, and on the laptop that made Light slower than the 4B on the video card. A change counts from the next time she wakes up.
- Every download is checked with its SHA-256, and goes on where it stopped. The addresses are fixed versions.
- On the processor the AI only gets the newest part of the chat (`LIGHT_ROOM` in `brain.py`). Nothing is forgotten.
- The AI server has a limit for what it keeps in RAM (`KEEP` in `brain.py`). Without it, it grew from 0.6 to 7.2 GB in 160 messages. The limit was 1 GB, now 2 GB (see Speed). With 512 MB, a long chat with the 4B didn't fit next to the hidden questions, so she read all of it again for each answer: 1.3 seconds to the first word instead of 0.17. Now the server stays around 2 GB, also after 64 messages.
- `sherpa-onnx` can't turn words into sounds anymore, so eSpeak does that (`espeakng-loader`). eSpeak has the GPL licence, which matters if Chel is ever sold.
- The laptop keeps its own file for knowing people by voice. The one for new PCs is almost the same, but the likeness of two voices can differ by 0.075.

Tested on the laptop, not yet on the other PC:

- A fresh copy from git, with nothing in it: started, downloaded the light setup (1.9 GB) and woke up by itself.
- Light: awake in 3 to 6 seconds with an empty chat, and she speaks about 2 seconds after your message. An old processor will be much slower.
- 40 messages for the actions. 4B: 37 right. 2B with 4 threads: 31 right, it misses commands. 0.8B: 23 right, and it makes things up.
- A simpler first question for the 2B found 39 of 40 commands instead of 26, but did something unasked in 12 of 40 normal messages instead of 2. So it has the same questions as the 4B.
- The 2B also says wrong things: that it closes Steam, or "four times five equals twenty" for two plus two.
- Piper needs 0.05 seconds per second of speech, Kokoro 0.9. So Kokoro is only for fast processors.

EVE is a light voice made from Amy (`eve.py`, the numbers are at the top), and Chel's light voice until you pick another one. She speaks 1.2 times as fast as Amy at every pace (`EVE_SPEED` in `lightvoice.py`), picked by ear (9 December; 1.3 and 1.4 were too fast). The numbers come from the recording the Mimvox voice `eve` was made from:

- She stays on one flat note for each syllable and slides between them. Questions go up one octave. Sentences with "!" go up and come back, the others fall or stay flat.
- It takes about 0.1 seconds for 5 seconds of speech. The speech is about 1.5 times as long as Amy's. With the 4B she starts to speak after 0.8 seconds, and the Mimvox voice after 1.2 (the middle of 6 messages). She needs 2.9 GB of the video card instead of 5.0.
- She picks her speed (slow, normal, fast) with every voice. Piper only follows a part of it, so it is told a bigger change (`PACE` in `lightvoice.py`).

Next: try it on the other PC. The voices Ryan and Alan are in the list, but nobody has downloaded them yet.

### Everything from the laptop in the list (10 December)

On the other PC, Components didn't have the parts that were put in the models folder by hand. Now it has all of them:

- AIs: LFM3 1.7B, Nemotron 4B and Qwen 9B. The laptop's files are the same as the downloads (checked with SHA-256).
- Voices: Fortune (Chel's), Jarvis, Clove, HFC female and the 3 Kitten.
- Decided: their ids are the file or folder names they had before, so what was picked before still works.
- The community Piper voices aren't made for sherpa-onnx. After the download she sets them up herself (`set_up_piper` in `parts.py`): eSpeak's data, `tokens.txt` and the notes in the model file. The notes are written without the onnx package.
- Kitten can be her voice now. It needs about 2 seconds for 5 seconds of speech, so it says "(slow)".
- Downloads now have the part's id in their name, because several community voices are called `model.onnx`.

Decided (10 December), from samples of every voice: keep EVE, Amy, Cori, GLaDOS, Fortune, Jarvis, Clove and HFC female. Of Kokoro only Bella, Adam, Isabella and Lewis, and of each Kitten only Woman 3 and Woman 4. The others are deleted and out of the list: Bob Odenkirk, David Attenborough, Morgan Freeman, Death, Death better, Top15s, Whisper and both Supertonic (also from the code). Ryan and Alan stay in the list (Alan is the normal light voice of Jarvis, Ryan was Ultron's). Ryan is downloaded on this PC.

## Deciding the other way round (in the code since 9 December)

When her last answer wasn't from a lookup, she no longer sorts the message first. `choose()` in `actions.py`:
1. `CHOOSE`: what does she have to do? Like PICK, with "talk" for nothing to do, and a lookup line that says when the web is needed.
2. `WANTS`, for each action it picked: "Does the user ask Chel to [go to sleep] now or later?" No drops it.

Right after a lookup the old way stays (SORT, LOOK, FOLLOW, HAS, PICK), because there it is better: 23 of 25 instead of 18.

Why: the 2B sorted almost every command wrong ("Go to sleep." as "refuse", "YouTube." as "telling"), but picked the right action when asked. Tested on 108 messages (scratchpad mix_test.py):

| | Commands (30) | Needs the web (17) | Answers herself (15) | Only talk (21) | After a lookup (25) | Total | Unasked |
|---|---|---|---|---|---|---|---|
| 4B before | 25 | 14 | 14 | 20 | 23 | 96 | 2 |
| 4B now | 29 | 14 | 15 | 20 | 23 | 101 | 1 |
| 2B before | 3 | 6 | 14 | 21 | 19 | 63 | 3 |
| 2B now | 28 | 17 | 10 | 11 | 19 | 85 | 17 |

- The 2B does something unasked much more often: mostly lookups after "Okay." or "Thanks." (only slow), but also: "Don't open YouTube." locks the laptop, "I'm tired today." puts her to sleep, "Sing me a song" starts the music. Decided to accept this for now, because before almost no command worked on the 2B.
- Later the same day, a real run on the 2B: "Good, thank you. How about you?" put her to sleep, because the earlier messages reached back to "Go to sleep." from before she was started. Two fixes:
  - `brain.lately()` only gives messages from this time (since she was started), so old commands can't come back.
  - WANTS as a choice instead of yes/no was tested (the 2B is good at choosing), but kept yes/no. On 117 messages (the 108 + 9 with an old command just before, scratchpad wording_test.py):

| Check | 2B right | 2B unasked | 2B commands (30) | 4B right | 4B unasked | 4B commands (30) |
|---|---|---|---|---|---|---|
| yes/no (in the code) | 90 | 21 | 28 | 110 | 1 | 29 |
| that / talk ("they only talk with Chel or ask her something") | 91 | 13 | 23 | 66 | 0 | 0 |
| that / talk / else | 84 | 4 | 14 | - | - | - |
| that / no ("they don't ask her for that") | 66 | 3 | 1 | 75 | 0 | 0 |
| that / chat ("they only chat, react, or ask something she can just answer") | 86 | 8 | 15 | 100 | 1 | 20 |
| do / answer ("Should she? … no, she should only answer them") | 84 | 25 | 28 | 103 | 2 | 27 |

  - On the 2B, every wording that stops the unasked actions also misses commands: that seems to be the 2B's limit, not the wording. The 4B reads "talk" and "no" as true for every message.
  - The user picked yes/no: best on the 4B, and on the 2B most unasked actions are only lookups. Still risky on the 2B: "Don't open YouTube." locks the laptop, "I'm tired today." puts her to sleep, "Sing…" starts the music. Next: stop those another way.
- Tried and worse: "Is the user only talking, and not asking Chel to…?" (yes blocks): it blocked real commands. The check with the earlier messages and "clearly… exactly": the 2B said yes to everything (33 unasked). Only "find something out on the web" as the lookup line: the 4B stopped looking up facts.
- Plain talk now takes 1 question (CHOOSE), a command 2 (CHOOSE, WANTS), like before.
- The processor version warms up CHOOSE instead of SORT (`brain.py`).

### A real run on the 2B (9 December, 21:20): what went wrong

Small talk was fine (answers in 1–2.6 s). Around GTA 6 it went wrong:
- After a lookup she still sorts first (the old way), and the 2B sorted "Can you search that up again?" and "Yeah, please do that." as "refuse": nothing was done. The tests after a lookup were mostly follow-up questions, not commands like these. Idea: CHOOSE + WANTS after lookups too, tested with these messages added.
- She promises what she can't do ("I'll check the specific store page right now", "Just a second while I open the browser"). Then "Do what you said you would." opened "browser" and she said "searching now". The user called her a liar.
- The lookup for "How is GTA 6 doing?": 3 searches, 9 sites, 34 s, and HAS said each time the answer wasn't on the pages (Rockstar, Metacritic). Her answer: "I checked my internal files, but the database seems blank".
- Hearing: "internet" became "instrument" and "intermediate", "GTA" became "GTE". "Perfect." was heard as a stranger's voice.
- "What was the last thing I said to you?" picked "other: tell me" (harmless, she answered).

### The next run, mostly on the 4B (9 December, 21:27, 10 minutes)

The first minute was on the 2B; after a nap at 21:29 she woke up on the 4B. So everything below except "What about you?" is the 4B: these problems are not only the 2B's.

Worked: "Check again.", "Do it.", "Take a rest for now.", "Can you find me a poem from the internet?" (all through CHOOSE). "Should you take the rests?" was rightly not a command. Small talk in 1.5–3 s.

Went wrong:
- Right after a lookup (the old way) again: "That one is correct, ma'am. The one you said earlier, what was it?" was looked up as "what was it" (a story about a drop of water). "No, I mean that's too short. I need the full poem." was "nothing to do", and she made up 3 of the 4 lines.
- She promises again without doing it: "Wait, I need to check the platform list again right now." (nothing done until "Do it.").
- She doesn't look up what she doesn't know: "How is GTA 6 going?" was answered from a wrong page of the last run (obsproject.com, Christmas delivery). "What is it about?" got a made-up story, and "Are you sure?" got "I checked rockstarreport.com and they said yes" (she hadn't).
- Search words: "Check it again." searched "rockstarreport.com" (the site she named, not GTA 6).
- The web: plain Bing gave nothing 7 times. For "GTA 6 PC release date and platform list" the results were Uzbek school sites (emaktab.uz). Lookups took 9–28 s.
- Reading: "I searched three times but couldn't find the specific PC release date", but IGN said the PC date is only a rumor, which was the answer.
- She said the " / " in the poem out loud.
- Hearing: "How it's done." for "How is it doing?", "PC con", "the full plan" for "the full poem". "Perfect." and "Is that it?" were heard as a stranger.

## Clearer labels for the sorting question (in the code since 9 December)

Tested 9 December on the 4B (scratchpad simple_test.py), against `SORT` in `actions.py`. Only two kinds change: "words" becomes "talk" without the word "play", and "dont" becomes "refuse", because the 4B put "Turn the sound off", "Mute it" and "Stop the music" in "dont" and "Keep playing" in "words":

```
command: they ask her to do something, now or later. Also a short answer to what Chel asked or couldn't do, like which one or how much.
question: they want to know something.
telling: they only tell something about themselves, or react.
talk: she only has to talk with them: say something, sing, or a word game.
refuse: they say they don't want her to do something.
```

- 4B, 108 messages: 95 right instead of 90, something done unasked 3 times instead of 4. On 24 messages it had never seen: 22 instead of 21.
- Better: mute, stop and keep playing the music; "Okay." and "You're lying." after a lookup no longer look it up again.
- Worse: "Go to sleep, fucker." does nothing, "That's wrong, he was the first one." isn't looked up again, "Tell me the whole poem." is looked up although she has it.
- "refuse: they tell her not to do something" was worse (65 of 84): the 4B read "tell her" as any order.
- The 2B is not helped (50 of 84 instead of 52). It misses almost every command with any wording.
- Missed with both: "Have a rest.", "Get some rest, Chel.", "Silence.".
- Changed: `SORT` and `KINDS` in `actions.py`, and "words" became "talk" in `asked` in `pick()`.

After a lookup (25 of the messages): LOOK was right every time. PICK now also gets what she found, like LOOK, so "Tell me the whole poem." isn't looked up again: 96 of 108 instead of 95, 2 unasked instead of 3. Adding "or say she is wrong" to "telling" was not worth it: "That's wrong, he was the first one." got right, but "Go to fucking sleep." did nothing and "You're lying." was looked up. Still wrong after a lookup: that correction ("refuse"), and "When did it come out?" when she only found "a 2026 game".

Also tested and not worth it: one question instead of sorting first (the 2B did something unasked 24 times instead of 7), three kinds instead of five, LOOK without "asks", "changes" and "exact" as one answer (all worse on the 4B).

## Crashes on waking up (fixed 9 December)

She crashed 3 times on 9 December (12:42, 12:55, 21:44), always right after starting. Windows sends a harmless error (0x8001010d, a call refused while it handles input) once in every run. Python's crash logger (`faulthandler` in `log.py`) can't tell it from a real crash and wrote out what every thread was doing; one thread was loading a file, and reading it crashed the logger itself (Windows: python312.dll at 0x27e990, which is `_Py_DumpTracebackThreads`). Now it only writes out the thread with the error. The 0x8001010d line still shows up in the log, but can't crash her.

## Speed (measured 9 December)

From the end of your message until she speaks, in the logs of 9 December: plain chat about 2 s, actions about 2.4 s, lookups about 14 s (17-22 s in the morning, before the AI picked the pages). Before actions and lookups she spoke after 0.8 s. The difference is the deciding, about 1.2 s.

- One combined deciding question instead of two: 42 of 54 right instead of 47, only 0.2 s faster. Not done.
- The mood question doesn't slow her down: it runs while she speaks, and the next message waited 0 s for it (24 messages).
- She already starts speaking after the first finished sentence. Her words start about 0.4 s after she starts writing.
- Writing her answer: 0.73 s in the middle, but 27 of 105 answers took 1.2-2.1 s. Two reasons:
  - After a lookup she reads the whole chat again (about 3,000 tokens, 0.8-1.3 s more). The questions about the pages are big, and with `KEEP` at 1 GB the AI server throws her chat out of RAM to keep them. Tested (scratchpad cache_test.py): with 1 GB she read the whole chat again after each of 7 lookup-sized rounds (1.3-1.7 s); with 2 GB only once (then 0.5-0.6 s). After ordinary messages her chat stays in RAM either way. Fixed: `KEEP` is 2 GB now (up to 1 GB more RAM while she is awake).
  - In the others she was already speaking: her voice uses the video card too, so the rest of the answer comes at about 30 tokens a second instead of 67. You don't wait for that.
- Not tried: writing her answer at the same time as the deciding.

## A run on the 4B (10 December, 08:38, 6 minutes), and what was fixed

Worked: answers in 0.5-2 s, "Open Telegram.", and "Find out." about the chess player found Gazeta.uz.

Went wrong, and fixed the same day (tested on the 4B with the run's own messages and new ones):
- "What is the score right now?" right after the chess news was searched as it was, and found weather sites. The search-words question had the chat, but it was told it was "only so you know what words like 'it' mean". Now it is told the chat says what the message is about, and to put in the names from it. 11 of 11 follow-ups and new topics right instead of 8, and new topics don't take names from the chat.
- "Do you believe that?" was looked up three times (implicit bias, hypothesis testing, 32 s). LOOK said it asks for an opinion, but the follow-up question still sent it to the web. Now an opinion or a question about her or the chat is never looked up, unless they ask for the web. HAS also says no for a correction or a different one ("No, I meant the Dune from 1984" wasn't looked up). 23 of 24 follow-ups right instead of 9 of 14 on the first set; the one wrong only looks up once more.
- "What plans do we have today?" got "We just had some fun, so now we relax!": "we" didn't count as asking about plans, and when she knew of none she was told nothing. Now "what plans", "any plans", "our plans", "schedule" and "agenda" count, she is told when she knows of none, and she gets her timers, alarms and reminders with it. 20 of 20 messages sorted right; she answered "We don't have any plans set yet" 3 of 3 times.

Not fixed:
- Her mood changes after her answer: "Okay, you're looking good." made it -8 instead of -28, but she had already answered angrily.
- "Windows fatal exception: code 0x8001010d" is at the start of every log. She keeps running, so it seems to be harmless noise from Python's crash reporter.
- With an event told without a time, she once made up "at 09:00".

## The bigger deciding test (10 December): the model's own tool format wins

How well a model decides what she has to do, on 110 messages with the chat before them: real ones from the logs (also misheard ones), commands for all 12 actions, and about 40 traps, everyday talk that mentions her actions ("I love this song.", "I'm going to sleep soon.", "I'll open Telegram myself."). The test is `tests/test_deciding.py`, the messages are in `tests/deciding_cases.py`, and the results of every message are in `models/deciding-test`.

Five setups (in the test now `questions`, `json`, `tools`, `tools+check`, `tools+json`, and `chel` for her real code):
- **current**: her questions before the switch, CHOOSE and then a yes/no WANTS for each action.
- **json**: the same questions written as JSON.
- **tools**: the model's own tool-calling format. The model is Chel, the actions are tools (each a JSON object, the way the model was trained), the chat is real turns instead of quoted text, and no tool call means talk. One question, no second step. Needs `--jinja` on the AI server.
- **tools+check**: tools, then her yes/no WANTS for each action.
- **tools+json**: tools, with the one-sentence instruction written as JSON too.

Right of 110, with unasked actions in brackets, and the time to decide one message on the video card:

| | current | json | tools | tools+check | tools+json |
|---|---|---|---|---|---|
| 4B | 99 (4), 1.04 s | 104 (0), 0.99 s | 105 (2), 0.45 s | 103 (2), 0.67 s | 107 (1), 0.48 s |
| 2B | 81 (22), 0.68 s | 88 (14), 0.69 s | 88 (18), 0.24 s | 90 (16), 0.44 s | 74 (31), 0.26 s |
| LFM3-1.7B | 58 (25), 0.59 s | 83 (17), 0.48 s | 94 (5), 0.16 s | 88 (3), 0.22 s | 89 (11), 0.18 s |

What it showed:
- **The tool format is better on all three**: more right, fewer wrong or unasked actions, and 2.5-4 times faster. A small model does best in the format it was trained on. Our own question formats are new to it, so it has to guess.
- **The yes/no check isn't needed with tools.** It removed almost no unasked actions and missed real commands ("Cancel it.", "Next song."), and it is slower.
- **The instruction as JSON is not worth it**: 2 more right on the 4B, but much worse on the 2B and LFM3. Structured things (the tools) go in JSON, instructions stay plain sentences.
- **Mistakes today's questions make that the tool format fixes on the 4B**: "Close Steam." opens Steam, "Order a pizza." and "Delete my downloads." open something, "My mom reminded me about the laundry." sets a reminder.
- **Left with tools on the 4B**: "Who won the last World Cup?" isn't looked up, "Send hi to Timur on Telegram." opens Telegram, "Which reminders have I got?" goes to the web, "Sing something." starts the music.
- **The 2B stays trigger-happy in every setup**, mostly music and sleep: "I love this song.", "I'm listening to music right now." touch the music; "I'm so tired today.", "Relax." put her to sleep.
- **LFM3 decides better than the 2B** (94 right and 5 unasked, against 88 and 18) and is the fastest, but talks badly (it said it can't open apps right after opening one). Maybe later for the light version: LFM3 decides, the 2B talks.

Decided and built (10 December): the deciding step uses the tool format, with the instruction as plain sentences, for the 4B and the 2B. `choose()` in `actions.py` (`DECIDE`, `TOOLS`), `call()` and `turns()` in `brain.py`, and the AI server starts with `--jinja` (already on by default). The steps after a lookup (SORT, LOOK, FOLLOW, HAS) stay as they are, they are a different question. With it:
- "Which reminders have I got?" and the like never go to the web or open an app, unless they ask for the web (`MINE`). She gets her list in her notes instead.
- The AI may write 100 tokens at most: with no tool it writes an answer nobody uses.

Her real code on the same test (setup `chel`): 4B 106 right, 1 unasked, 0.47 s (before: 99, 4, 1.04 s); 2B 88 right, 18 unasked, 0.24 s (before: 81, 22, 0.68 s). Left on the 4B: "Who won the last World Cup?" isn't looked up, "Turn off the lights." isn't called something she can't do, "Send hi to Timur on Telegram." opens Telegram, "Sing something." starts the music.

Suggested, not tested: for the light version, LFM3 decides and the 2B talks. LFM3 decides better (94 right, 5 unasked) but talks badly. First check its speed on the processor, and that two AI servers don't slow each other down.

What the official guides say (read 10 December: Qwen's function calling page and the Qwen3.5-4B card, Liquid's tool use and llama.cpp pages and the LFM3 card, llama.cpp's function-calling.md):
- We do it their way already: tools in the request's `tools`, not pasted into the instruction, `--jinja` on, a short plain instruction, thinking off.
- LFM3's guide: "3–8 well-described tools work far better than 30 vague ones." She has 11, so new tools shouldn't all go into this one question.
- Several tools at once is off by default in llama.cpp (`parallel_tool_calls`), but "set a timer and a reminder" still got both on the 4B and the 2B. Only one test message has two actions: add more.
- `tool_choice: "required"` makes the model call a tool. That is a way to ask judgments in the native format too: one tool like "feel" with the labels as choices.
- What happened goes back to the model as a tool result (role "tool", after its tool call). That is how they learn to answer from search results and from what was done.
- Sampling: Qwen says temperature 0.7, top_p 0.8, top_k 20, presence penalty 1.5 for talking (she has 1.2). Liquid says 0.1 for tools. Neither warns against 0 for the hidden questions.

### What she did, as a tool result instead of a note (tested 10 December, not built)

`tests/test_telling.py`: 35 messages from the logs (actions that worked, that didn't, lookups, lookups that found nothing, and messages after a lookup), each answered twice with her real instructions and settings. The 9B judges the answers with yes or no questions ("Does Chel say that she opened Spotify?"), and Python checks numbers. Three ways:
- **notes**: how it is now, the note in front of the message.
- **tools**: the same words as a tool result after her tool call.
- **plain**: a short tool result with only what happened ("Opened Telegram Desktop."), without "tell them in a few words" or "say which website".

Answers right of 70:

| | notes | tools | plain |
|---|---|---|---|
| 4B | 58 | 55 | 45 |
| 2B | 40 | 45 | 37 |
| LFM3 | 58 | 48 | 42 |

- Saying something happened that didn't: the 4B 0 times with notes, 2 with tools. Rare either way.
- Plain loses almost all "which website" (4B 0 of 16), because that instruction is gone. The instructions in the notes do the work, not where they are.
- Only the 2B is a bit better with tools, and with the 2B saying "done" for timers and reminders it still often doesn't.
- The judge is sometimes too strict ("It came out on November 19th... I found that on rockstarreport.com" counted as wrong).

Then Claude read and judged all 630 answers itself. Right of 70 (lookups counted by the fact, the website separately):

| | notes | tools | plain |
|---|---|---|---|
| 4B | 61 | 62 | 58 |
| 2B | 47 | 51 | 48 |
| LFM3 | 59 | 60 | 53 |
| Names the website (of 16): 4B / 2B / LFM3 | 11 / 2 / 14 | 12 / 3 / 10 | 0 / 0 / 0 |

So notes and tools are the same within 1-4 answers. The 9B's bigger gaps (LFM3 58 against 48) were mostly its strictness. What really goes wrong, the same in every setup (only her first try: in Chel, lookups and "nothing happened" are checked and she tries again):
- "I can't" is weak on the 4B: for "Close Steam." 5 of 6 answers were wrong, like "Steam isn't even running right now!" (made up), "I can pause it for you" or "my hands are busy typing".
- The 4B said "Time's up!" right after starting a 20 second timer, with notes 2 of 2 times.
- Found nothing: the 4B still guessed in 5 of 12 ("Not yet! It's still coming.").
- Made up websites: rutube.com, ruti.me, "anthroclips", literature.com. For "What is Claude?" the 4B thought it was about herself in 5 of 6.
- The 2B says "I'll do it" or "done" when nothing happened about a third of the time (17-19 of 54).

Fixed the same day, by the wording of three notes (tested 4 times each on the 4B and the 2B, judged by Claude):
- Started a timer: "You just started a timer for ... It hasn't rung yet: it rings ...". "Time's up!" right after starting one: 4B 4 of 4 before, 0 of 4 now.
- Something she can't do: "They want you to [close Steam], but you can't do that. ... Tell them you can't, in a few words. Don't make up why." "Close Steam.": 4B 4 of 4 answers bad before, 0 now. The 2B says less often that it does it anyway.
- Found nothing: "...and couldn't find out: the pages didn't answer it. Tell them only that you couldn't find it, without any answer or guess." 4B guessed 1 of 8 instead of 3; 2B about the same. "But no page said" made the 4B say "nobody knows yet", so careful with it.

Suggested: don't build it. The tool format helps her choose, not her talking, so the notes stay.

Next, the same idea for the other hidden questions (about 25), each with its own test from the logs, kept only if it wins on the 4B and the 2B:
1. Read the official guides: Qwen3.5 and LFM3 tool calling, and llama.cpp's.
2. Questions that are really "should she do something" (remember a fact, note a plan, learn a name, forget) could become tools.
3. Judgments (her mood, is a fact new, how important, which timer) stay forced JSON answers, but try real chat turns instead of quoted text.

## Checklist: every prompt clean, clear and fast (started 10 December)

Each prompt she sends to the AI, one by one. A prompt is done when:
- **Format:** the best one for it. A tool call when it decides what to do; a forced JSON answer when it judges or picks from a list. No `name: description` lines for fields she writes text into (LFM3 copies them, see below).
- **Right:** a test with real messages from the logs, as good or better on the 4B, the 2B and LFM3.
- **Fast:** short prompt, few answer tokens, and asked only when needed (code first, when code can tell).
- **Wording:** short and plain, the same words for the same things everywhere.

LFM3 copying its own instructions into text fields (10 December, 4 tries each, real wording and answer format): search words 22 of 36 before the fix; the old picker 4 of 16; events, memory facts, names, wrong name and her web answer 0 of 16. The 4B: 0 everywhere.

### Deciding (actions.py, web.py)
- [x] DECIDE: what to do. Tool calls (10 December).
- [x] web WORDS: the question and search words. "In "question", write..." (10 December): LFM3 copied 1 of 36 instead of 22.
- [x] actions PICK and SORT: what to do after a lookup. Gone (10 December): now the same tools as DECIDE, and only if no tool is called, the web check below.
  24 messages after a lookup (16 commands, 8 follow-ups and chat), her real code:
  4B 24 of 24 before and after, 0.90s → 0.77s a message (a command 0.45s). LFM3 8 → 18 of 24: SORT called "pause the music" and "go to sleep" talk,
  and PICK wrote "start a timer or alarm..." as the time. LFM3 still misses follow-up questions ("who was their coach?") and calls "close chrome" open.
- [x] actions LOOK + FOLLOW + HAS: after a lookup, one question instead (FOLLOW_UP, 10 December): "found", "search" or "none".
  28 follow-ups after 5 lookups: 4B 24 right either way but 0.62s instead of 1.02s, no real follow-up left unsearched; LFM3 18 instead of 10; 2B 14 instead of 16 (only extra searches).
  The 2B says "search" for almost all, also "Thanks!", however it is asked. Tools alone with the page in her last answer: faster, but missed "who was their coach?", "and tomorrow?" on all three.
  After a lookup that found nothing, only the tools (LOOK is gone): 16 messages after "I couldn't find it", LOOK searched again even on the 4B
  for "OK, never mind" and "Thanks anyway". Tools only: 4B 15 instead of 10 (0.51s instead of 0.82s), 2B 13 instead of 11, LFM3 15 either way.
  A "search" or "none" question got 15, 14 and 11; tools only won overall, but the 2B once didn't search for "Try again.".
- [ ] After a lookup the tool step searches for things she already found ("Who scored?", "Is it on PC?"): it only sees her short answer. Giving it the page too fixed those on the 4B (25 of 28) but was slower (1.22s).
- [x] actions HONEST: does her answer say it worked when it didn't (10 December). "In "worked", write "yes" if..." instead of a "worked:" line.
  22 answers: 4B 20 instead of 19 (0.24s instead of 0.31s), 2B 20 instead of 12, LFM3 19 instead of 11: before, the 2B and LFM3 never caught a claim.
  Still missed: "Locked! See you soon." on all three. False alarms: only LFM3, twice.
- [x] web AGAIN: new search words. Tested with WORDS on 10 December (27 first searches, 10 after a miss, 4B/2B/LFM3); the year sentence is built:
  4B 26 of 27 first searches good, 2B 25, LFM3 about 19 (wrong years like "world cup 2022", "Ballon d'Or 2025", sentences, once just "last").
  Examples in the wording ("like "bitcoin price"") made it worse: the 2B searched "bitcoin price" for "GTA 6", LFM3 left 10 empty.
  Adding "Don't add a year you aren't sure of: keep words like "last", "next" or "newest" instead." (and "different from the searches already done"
  after a miss) helped a little: 4B 27 of 27, 2B 26, no "Avatar 4 2026" on the 2B; LFM3 the same. Built: a small gain, not a clear one.
- [x] web CHOOSE_PAGES: which results to read. Now "about" first: are any of them about the question? If not, the next search engine (10 December).
  Bing often gives results about something else (hypothesis pages for "bitcoin price today", a fashion shop called Next for "next Avatar film",
  an Uzbek school site for "who directed Dune Part Three"). Before, every model read them anyway and searched 3 times for nothing.
  Saved results: good ones picked 14 of 14 on all models, junk caught 3 of 3 (4B and 2B were 0 of 3); LFM3 picked nothing for 11 of 14 good ones before.
  12 real lookups each: found 12 of 12 on the 4B, the 2B and LFM3 (16, 27 and 25 searches). The 2B wrongly skipped good results twice.
  Also: a short quote like "37,724,223" is no longer thrown out for being under 15 letters.
- [x] web ANSWER: what the pages say. Without "say" and "source", with "In "quote", copy..." (10 December). 32 real search results, the same for each format
  (models/answer-test/comparison.md): 4B 80 → 46 answer tokens, 1.72s → 1.24s each round, usable quotes 4 → 8, "yes" with no quote (so asked again) 6 → 0.
  LFM3 0.85s → 0.65s, usable quotes 8 → 9. Found in passing: most "couldn't find" lookups had pages without the answer, so the search words,
  AGAIN and CHOOSE_PAGES are next.
- [ ] web COPY: the exact sentence.
- [ ] alarms COMPARE: which timer they mean.

### Remembering (memory.py, events.py, people.py, company.py)
- [x] memory SORT: is there a fact (10 December). 40 messages, right of 40: 4B 40 instead of 39, 2B 30 instead of 28, LFM3 34 instead of 30.
  "question: they only ask something ... and tell nothing about themselves", and two examples ("i sold my bike" -> "has no bike", "please talk to me slowly").
  Before, the 4B saved "has a car" for "I sold my car". The examples are what make it work: without them, with an explanation instead, with 16 of them,
  with "In "kind", write", with one "other" kind, or as tools, it was worse. The 2B still calls some facts a question ("My sister's name is Malika").
- [x] memory COMPARE: is the fact new (10 December). "In "answer", write ..." instead of "new: ..." lines, examples the same.
  40 new facts against lists of 8: 4B 39 either way but 0.28s instead of 0.37s, 2B 26 instead of 24, LFM3 25 instead of 24 and it no longer
  deletes facts (9 before, like "has a dog called Rex" replacing "has a cat called Luna"). The 4B's one mistake: "wants to be called boss"
  replaced "is called Umar". Worse or no better: copying the fact it is about first, the answers around "can both be true at the same time",
  a "Captain" nickname example, and two questions (find the fact, then compare the two: the 4B replaced the sister with the brother).
- [x] memory FORGET: which fact to forget (10 December), tested and left as it is. 30 asks, a third not in the list:
  4B 30 of 30 in 0.23s, 2B 27, LFM3 25. The small ones forget a similar one ("forget that I'm learning Korean" forgot "is learning Japanese").
  "In "number", write" was worse (4B 28, LFM3 17 with 13 wrong ones forgotten); a "coffee" example when the list has tea: only LFM3 one better.
- [ ] memory RATE: how important.
- [ ] events QUESTION: is there an event.
- [ ] events COMPARE: which event.
- [ ] people QUESTION: whose name.
- [ ] people WRONG_NAME: did she get the name wrong.
- [ ] company ANSWER: a new person or a wrong name.

### Feelings (feelings.py)
- [ ] feelings QUESTION: what the user did to her.

### Her talking (brain.py and the notes)
- [ ] brain PROMPT: her instructions (show the wording first).
- [x] Notes: started a timer, can't do it, found nothing (10 December).
- [x] Note: cancelled (10 December). "You cancelled a timer for 20 seconds, rings at 14:17 (in 12 seconds)" made the 2B say it still rings
  ("No need to cancel, it will ring in twelve seconds!"), 5 of 12. Now "You cancelled the timer for 20 seconds, so it won't ring.": 1 of 12. 4B 0 either way.
- [ ] The other notes (about 30): did, failed, doze, cancelled, none, which, missed, hello, back, woke, poked, sorry, and the rest.

### Suggestions to review at the end
Things noticed along the way, not built or tested. Each would need its own test first.
- [ ] Search with DuckDuckGo first: Bing gave results about something else for about a third of the searches on 10 December, which costs a search each time.
- [ ] Pages that can't be read: about a quarter of the picked pages gave no text (USA Today, Binance, Forbes, UEFA), so she read 2 pages instead of 3. Maybe pick 4 and read the first 3 that work.
- [ ] Weak quotes: sometimes a page title ("Denis Villeneuve - Wikipedia", "Tashkent Hourly Weather | AccuWeather") or the wrong line ("Air Quality Unhealthy" for the weather).
- [ ] Old answers: "When is the next Champions League final?" once quoted the 2026 final, which was over. Her note does say how long ago a date was.
- [ ] LFM3 search words: it searched "Ballon d'Or 2025" for this year's and "world cup 2022" for the last one, also when told not to add years. Wording didn't fix it, so it is what LFM3 knows. Only matters if LFM3 does lookups.
- [ ] The year sentence for search words (see web AGAIN above) is built but only a small gain. Watch real runs: the 4B now sometimes adds "2026" ("Denis Villeneuve age 2026").
- [ ] LFM3 deciding: "close chrome" opens Chrome, "next song" presses play, "order a pizza" gets no tool, follow-up questions after a lookup aren't looked up again. Only matters if LFM3 decides in the light version.
- [ ] The light version: LFM3 decides, the 2B talks. LFM3 is good at deciding and bad at talking.
- [ ] Her saved chat still has LFM3's wrong lines like "I can't open apps", and she copies her own past lines. Clearing her chat would remove them.
- [ ] Hidden questions get the chat as quoted text ("The user said: ..."). Real chat turns, like deciding has now, might work better for mood and the rest.
- [ ] memory COMPARE on the light version: the 2B and LFM3 get 24 of 40 and often delete a fact she knew. Two questions (find the fact,
  then compare only the two) gave the 2B 27 with no fact lost, but made the 4B worse, so it could be only for the 2B.
- [ ] From the real run on the 2B (10 December): "What time is it then?" was decided as a timer, so she asked "when?". The misheard "Make the mean." changed the timer to 20 seconds: acting on garbage. At 14:15 she said "Yes, it is morning" twice.
- [ ] More ideas from HeyyCzer/windows-dynamic-island (10 December), not picked for the upgrade (see "The upgrade" below), none tried:
  - A local web address that scripts can send messages to, which she shows or says (like their `/notify`).
  - Read out new WhatsApp/Teams messages. Windows only lets registered apps read notifications, and without paying for signing that needs Developer Mode.
- [ ] Follow-ups about the music without a music word ("who is it by?" after "what's this song?") don't get the song in her note. Maybe also when the message before was about the music.
- [ ] From Umar's run with real music (11 December, 15:50, log 15-50-52): questions about the music are decided as actions: "What is playing?" and "What song is it?" press play, "Can you switch to other one?" goes to the previous one, "Why did you skip again?" searched the web (about EKG heartbeats). "Play it again" / "Play the song again" got no tool 4 times, and she said she started it.
  Fixed (11 December, "Now playing 6: questions about the music press nothing"): a question about the music (what, who, is, why... with song, music, playing, skip...) never presses a key or searches, like the timer questions. Deciding test with 11 of the run's messages added (121 messages): LFM3 101 to 103 right ("What is playing?" and "Is the music paused?" no longer press play), nothing else changed; the 4B 117 either way (it got all 11 right before). Still on LFM3: "Can you switch to other one?" goes to the "other" tool, "Play it again." does nothing, "Next song." and "Skip this one." do nothing. Shortcuts stay off, as decided, so these stay until a stronger model.
- [ ] Same run: each of the 9 media actions she did by voice printed "Windows fatal exception: code 0x8001010e" (wrong thread) in hands.py's Things.__exit__. Not known whether the pause really happened, or whether this started with music.py. Maybe do her media actions through music.control() instead.
  Hand check for the redesign (11 December, built off screen, not yet seen live by Umar):
  - Settings: the switches flip with a click and with Space after Tab; the focus ring shows only after Tab.
  - Settings: the sidebar's hover and the accent line on the open page; the Chel page's preview moves while you change Size, Eyes, Body and the others.
  - Memories: a fact looks like plain text until you hover or click it; editing, the importance button, Delete and Undo still work.
  - Components: "It runs on" and "She speaks with" show the picked one with a blue edge; Use and In use sit on the right of every card.
  - Island: the tabs in the middle; Nap is a moon (its tooltip says Nap or Wake up); the white play circle; the song name next to her eyes is gone while she is open.
  - Whether the fonts and colours look right on his screen's scaling.

  Fixed (11 December, "Now playing 7: media keys in their own thread"): her talking thread is set up by Windows as STA before she presses a media key, so hands.py's CoInitializeEx failed quietly and giving the objects back logged the error. Reproduced off screen (only listing the players): STA thread, 2 errors a call; a fresh thread, none; music.py made no difference. Now hands.media() works in a thread of its own (`hands.alone()`), `tests/test_hands_thread.py`. Whether the pause really happened then is still not known; Umar's hand check will show.
- [ ] Same run: the player was called "Store", and the YouTube-style title had the channel in it ("Surah Al-Fajr (Complete | 1-30) by Umar Sildinskiy - QURAN is LIFE" by QURAN is LIFE). Log the app id of a new player to name it right. The Music tab's buttons worked (next, play/pause, previous, the player did each).
- [ ] Real bars for the music: listen to what the PC plays (WASAPI loopback, not in sounddevice) instead of made-up bars. Decided 11 December: not now.
- [ ] The music a little quieter while she talks, and back after.
- [ ] Claude Code, not now (11 December): Allow / Deny on the island (needs hooks in Claude Code's settings), tokens used today and this week. If the session files ever stop working: hooks as the fallback.
- [x] Calendar (built 11 December, branch `calendar`, not merged yet). Google Calendar, read only: the sign-in kept in Windows' Credential Manager (`Chel/Google`), her reading in a thread every 10 minutes with a copy in calendar.json, a Calendar tab that is always there (the day's things on the left, or a big clock and the date when nothing is on; the month on the right, wider than the other tabs, like HeyyCzer's), the next event next to her eyes ("Standup · 8 min"), and a Google Calendar line in her note when he asks about his plans (also "am I free", "meeting", "appointment"). Setup steps for Umar: docs/google-calendar-setup.md. Week numbers removed at Umar's ask. Routine (11 December, Umar's rule): a repeating event with no guests and no call link is his routine. It shows faint in the tab and only where there's room, never makes "+N more", a dot, or the item next to her eyes, and is in her note only when he names it ("when's my workout?") or asks about his routine. The list looks tidier: small-caps day names, regular titles (bold only for what's on now), thin bars.
  Her answers (tests/test_calendar_answers.py, 6 questions about plans and 6 other messages, 2 seeds): 4B 11/12 right and 12/12 without it; 2B 6/12 and 12/12 (it skips names or makes up times, e.g. "gym at six" for 18:30). Fine on the 4B, shaky on the 2B.
  Final review: no Critical; 5 Important fixed with tests (signing in again reads at once, a far month that can't be read isn't retried every 5 s, sign-out no longer freezes her on a slow network, months no longer show twice, "now" fits the time column), plus signing out forgets the events and a calendar problem can't stop her frame loop. 11 minors left (in .superpowers/sdd/2026-12-11-calendar/final-review.md until the branch is merged).
  Hand check for Umar: 1) follow docs/google-calendar-setup.md, choose the client file, Sign in with Google; the browser says "Chel is signed in". 2) The Calendar tab shows today's events within a few seconds; click a day, click it again. 3) An event within 15 minutes shows next to her eyes. 4) Ask her "what do I have today?". 5) Sign out: the events go, the page says "Not signed in.". 6) Turn off the internet and restart her: the tab still shows the last events with "As of …".
- [ ] Calendar, later (11 December): Outlook / Microsoft calendars (an Azure app registration, Microsoft Graph). Google comes first. Her adding events to the calendar: not now, she only reads it.
- [ ] Alerts, not now (11 December): the battery of the headphones. (CPU and memory warnings: built in the system monitor.)
- [x] System monitor (built 11 December, branch `claude/system-monitor-cc2a22` from `calendar`, not merged yet). Design approved by Umar: `docs/superpowers/specs/2026-12-11-system-monitor-design.md`, plan `docs/superpowers/plans/2026-12-11-system-monitor.md`. A System tab with two sides, like the Calendar (Umar, after seeing it live): on the left four rings (CPU, memory, GPU, GPU memory; blue, amber from 80%, red from 90%), Chel's own share (it was the GB line under the input), and the disk and network; on the right the nine busiest apps with their icons (click CPU or Memory to sort). A warning next to her eyes, first in the row: "CPU 94% · Chrome" in amber when the CPU or memory stays at 90% or more for 30 seconds; quiet, never brings her out. A System page with two switches. The tab row now shows only the open tab's name, the others are round icons (five tabs didn't fit). Pictures: `docs/upgrade/pictures/system_tab.png`, `system_beside.png`.
  How it reads: `system.py`, one thread, every 2 seconds while the tab is open (Umar's ask), every 30 seconds otherwise (nothing while closed with the warnings off). All in ctypes: one Windows call for all programs (like Task Manager), Windows' GPU counters (any card), DXGI for the card's size, NVML for the NVIDIA temperature. 5 ms a read (0.25% of one core while you look). Numbers older than a minute are not shown or said.
  Her answers (`tests/test_system_answers.py`, 6 questions about the PC, 6 other messages, 2 seeds): with a short line ("PC: CPU 34%, ...") the 2B got 0/12; reworded ("His PC right now, from the system monitor: ... Answer with these numbers.") the 2B gets 6/12 and the 4B 9/12 by words (all 12 of the 4B's answers were sensible; it spells numbers out, "nineteen point five"). Neither brings the PC up unasked (12/12). Fine on the 4B, shaky on the 2B.
  Final review (Opus): no Critical; 3 Important fixed with tests (an old warning could stay after switching the warnings off and on; with the tab open a 2-second spike made a warning; a read cost 14 ms, now 5 ms), plus she now reads once when asked about the PC while nothing reads.
  Hand check for Umar: 1) open the System tab: the rings move and the numbers look like Task Manager's (Ctrl+Shift+Esc next to it). 2) Start a game: GPU and GPU memory go up, the game in the busiest apps, with its icon. 3) Something heavy for a minute (a build, a long export): "CPU 9x% · …" next to her eyes after 30 to 60 seconds, gone soon after it ends. 4) Chel's line while she is awake and after Nap. 5) The tab row: only the open tab has a name, the names on hover. 6) Ask her "how's my PC doing?". 7) Settings, System page: switch the warnings off while one shows: it goes.
- [ ] System monitor, small things left by the final review (11 December): the first second's numbers after she starts are noisy (a 24 ms window); Windows' "new data" counter items are skipped; two different programs with the same exe name (two setup.exe) are one row; VPN and Hyper-V adapters may count network traffic twice; the GPU's name match is case-sensitive (fine on this PC).
- [ ] System monitor, untested ideas: a faint line of the last minute behind each ring; per-core bars; the warning's line (90%) as a setting; the pill sliding between tabs (skipped: the tabs are separate buttons).
- [ ] Qwen4-35B-A3B (official, Apache 2.0, out 3 December 2026), seen in a Telegram post on 10 December. A big mixture-of-experts model that uses only about 3B per word, so it could think much better than the 4B at a similar speed. The post's "LookAtMyQuant" build (shinmegamiboson) is not a fit: 5 days old, its own runtime instead of llama.cpp, tested only by its author on 263 questions, and it needs 14.7 GB on the card for the main version. Worth trying later: a normal GGUF from unsloth or bartowski in llama.cpp, with the experts on the processor (`--n-cpu-moe`), on the PC with 8 GB of video card and 32 GB of RAM. Not for the laptop light version. Untested: speed to the first word, RAM next to her voice, and the deciding test.
- [ ] Phone ideas (12 December, Umar saw HomeDroid, homedroid.seltiv.com: a free GPL-3 Android app, v1.2.0, that turns a spare phone into a home server; only its home page was read). Her brain stays on the PC: a phone runs 1.5B-3B models on every core, worse than the Light 2B. Ideas, all untested, nothing picked: 1) Chel in your pocket: the phone is only her mic, speaker and eyes, over Tailscale also away from home (her voice matching already reaches 0.71-0.83 on a phone mic once a phone example is saved). 2) The phone wakes the PC (Wake on LAN), she answers once she is up (12-15 s). 3) A spare phone on a stand in another room as her speaker, with her eyes on its screen; needs talking without a key (Maybe later). 4) A button deck on the phone (push to talk, nap, music, timer) with HomeDroid's MacroPads and Desktop app, no code from us. 5) Smart home through Home Assistant and MQTT on the phone, for "Turn off the lights.", which she can't do now. 6) Her reminders and calendar sent to the phone when you're away from the PC. Open question: a spare phone or the one Umar carries.
  Umar's phone (12 December): itel P662L, Android 12, Unisoc SC9863A (8 slow Cortex-A55 cores, 1.6 and 1.2 GHz, no AI chip), 4 GB RAM (the "+4 GB" is storage, not RAM). The 2B (1.27 GB) could just about load next to Android, but HomeDroid itself asks 6 GB for a local AI. Estimate, not measured (nobody has published this chip with llama.cpp): reading 10-20 words a second and writing 2-3, against 4,000 and 115-170 for the 4B on the PC (her log of 11 December). Her first prompt is 2,731 words, so the first answer after a start would take 2-5 minutes, later ones 30-60 seconds. Not fit for her brain; fine as her mic and speaker.

## The upgrade (discussing since 10 December)

Decided (10 December): Chel becomes a tool and AI assistant that everyone can use for everything, and that is easy to ship, install and customize. The ideas come from HeyyCzer/windows-dynamic-island (GPL v3, Rust/React): copy what it does, never its code.

Decided to build:
- Now playing: the song, artist and cover, a progress bar, controls and a visualizer.
- Small alerts: volume, charger, low battery, Bluetooth headphones.
- A Claude Code panel.
- The small tools: shelf, clipboard history, calendar, GitHub issues, system monitor.

Decided (10 December, Umar's ideas): things that last (music, a running timer, ...) keep a small icon next to her eyes for as long as they last, like a running timer does now. A battery shows as an icon, with its number next to it.

Decided (10 December):
- Only Chel ships. Jarvis and GLaDOS go (Marvel's and Valve's characters).
- Knowing people by voice is cut completely (`people.py`, `company.py`, the People page, the voice model).
- Settings leave the island and join the Components window in one settings window.
- The line under the input goes: mood shows in her eyes, her GB use moves to the system monitor.
- "Shy" and "Stays out for" become one setting.
- `window.py` is split: each tool gets its own file.
- Keep her eyes and closed look, moods, pokes and the edge light.

Decided (11 December): one settings window called "Chel", with its pages in a list on the left: Chel (the preview, look, behaviour, voice, Reset, Quit), Memories and Components. Each page is its own file, so new tools can get a page later. The island keeps only the text, the input, Nap and a gear that opens the window. "Shy" and "Stays out for" are one slider, "Hides after": Never, or 2 to 30 seconds.
Done (11 December): "Upgrade 1: Shy and Stays out for become one setting", "Upgrade 1: settings in one window", "Upgrade 2: each part of the island in its own file" (window.py: the window; acting.py: how she acts; talk.py: the talk view. A new tool is a new view file with wanted_height() and move_on()). Checked by hand by Umar (11 December): all works. Plan: `docs/superpowers/plans/2026-12-11-upgrade-1-2.md`.

Now playing (11 December, design approved by Umar: `docs/superpowers/specs/2026-12-11-now-playing-design.md`, plan `docs/superpowers/plans/2026-12-11-now-playing.md`). Done: "Now playing 1: reading the song" (winrt, in its own thread), "Now playing 2: tabs and the Music tab", "Now playing 3: bars next to her eyes" (made-up bars), and a fix: previous and next go grey when the player has no other song (one video, a movie, one file), because Windows quietly ignores a skip then. Umar saw videos and Media Player sounds show too: as meant, Windows reports every player the same.
Task 4, she knows the song: the line goes at the end of her note, and a Music page in settings has the "Show what's playing" switch. The song test (`tests/test_song.py`, 6 questions about the music and 6 messages that aren't, 2 seeds, checked by words):
- 4B: 12/12 about the music, 12/12 without the song's name in the others. But 4 of those 12 still bring up "that song" ("How's that song making you feel?"), and once "Is the music paused?" got "Yes, I just paused it for you!".
- LFM3 (her model now): 12/12 about the music, only 7/12 without it: "Hi", "How are you?" and "Thanks" get "just vibing to Blinding Lights". It also made up "track number three out of your current session".
- Then, with a stricter check (no "song", "music", "track" or "Spotify" either), two fixes, approved to test by Umar. Messages not about music without the song, of 12:

  | | song at the end (first try) | A: song before "Only mention environment info..." | B: at the end, plus "Only bring up the music if they ask about it." |
  |---|---|---|---|
  | 4B | 7 | 5 | 11 |
  | LFM3 | 6 | 5 | 6 |

  Every setup knew the song when asked (12/12). B is in her note now ("Now playing 4: she knows the song"). LFM3 is not fixed: "Hi", "How are you?" and "Thanks" still get "just vibing to Blinding Lights".
- Redesign (11 December, asked by Umar: "modern and good... professional". Spec `docs/superpowers/specs/2026-12-11-redesign-design.md`, plan `docs/superpowers/plans/2026-12-11-redesign.md`). The island like the iPhone's Dynamic Island, the settings window like Windows 11's Settings, from one kit in looks.py. Done: "Redesign 1: the kit", "Redesign 2: the open island" (also fixes the song name drawn over the open island), "Redesign 3: the sidebar and the Chel page", "Redesign 4: Memories, Music and Components". All tests pass; checked with pictures drawn off screen. Umar's hand check is in the list under Suggestions.
- Then (Umar: "try it"): the song goes in her note only when your message is about the music (`music.asked()`: song, music, track, playing, sings, artist, album, paused, listening, Spotify...), still with B's sentence. Both the 4B and LFM3: 12/12 about the music and 12/12 without it. Built ("Now playing 5: the song only when you ask"). It misses follow-ups without those words, like "who is it by?" after a music question.

Small alerts and the Claude Code panel (11 December, design approved by Umar: `docs/superpowers/specs/2026-12-11-alerts-and-claude-design.md`, plan `docs/superpowers/plans/2026-12-11-alerts-and-claude.md`, branch `alerts-and-claude`). Done: "Alerts 1: reading the battery, volume and sound output" (`alerts.py`, ctypes, 2-16 ms a read, 4 times a second), "Alerts 2: one row next to her eyes" (`beside.py`: the timer first, then Claude, the music and the alerts, at most three; pictures the same as before), "Alerts 3: alerts next to her eyes" (an Alerts page; happy when plugged in, a glance at headphones, sleepy under 10%), "Claude Code 1: reading the sessions" (`claude.py` reads `~/.claude/sessions/*.json`, 1-2 ms), "Claude Code 2: the Claude tab" (and the Claude Code page), "Claude Code 3: she says it" (fixed sentences, not in a game, not when you're in that window, never wakes her), "Claude Code 4: plan limits" (off at first; her step in front of Claude Code's status line, off puts it back byte for byte). Pictures: `docs/upgrade/pictures/`.
- Umar's calls: watch only (no Allow/Deny), say it out loud, plan limits optional, read Claude Code's own files ("whatever is best").
- The battery test (`tests/test_battery.py`, 6 battery questions and 6 other messages, 2 seeds, the note line `Battery: 18%, not charging.` only when asked): 4B 10/12 about the battery (twice "barely enough" without the number), 12/12 without it otherwise. LFM3 12/12 and 12/12.
- Claude's last reply (11 December, Umar: "do it"): when you ask about Claude, her note gets each open session's state and, for finished ones, Claude's last reply (cut to 700 letters) from `~/.claude/projects/<folder>/<sessionId>.jsonl`. Read only when asked, 2-6 ms. She doesn't summarise by herself. Test `tests/test_claude_answers.py` (6 questions about Claude, 6 others, 2 seeds): first wording 2B 5/12, 4B 10/12; with "Claude Code, their AI coder, in each chat" and "still working on it right now": 2B 8/12 (misses "did Claude push it?"), 4B 12/12. Neither brings Claude up unasked (12/12).
- Plan limits: only the terminal Claude Code runs status lines; the desktop app doesn't. One reply in a terminal session brings them in.
- The Claude tab leaves out sessions idle for over 30 minutes (Umar saw 2-hour-old ones).
- Not known yet: whether a desktop session's file says "waiting" when it asks for permission (only "busy" and "idle" were seen), whether the Claude desktop app runs status lines, and whether setting the volume her way shows Windows' popup. All in the hand check.
- Hand check for alerts and Claude Code (not yet seen live by Umar):
  - Plug in and unplug the laptop: a green bolt and her happy look when plugged in, nothing when unplugged.
  - Headphones: connect them, she glances and shows their name for 3 s. Then back to the speakers.
  - Volume keys: the number for 2 s next to her eyes (Windows' popup shows too). "Make it louder" to her: only hers shows?
  - Low battery (under 20%): the battery stays next to her eyes; under 10% red and sleepy. "How much battery have I got?"
  - The Claude tab while sessions are open; clicking one brings the Claude app (or the terminal) to the front.
  - In another window, a Claude session finishes: she says "Claude is done with ...". In the Claude window: she says nothing. A session that asks for permission: does "Claude needs you" come (desktop app and terminal)?
  - Settings, Claude Code page: switch Plan limits on, use a desktop session and a terminal session, see whether the numbers come in the Claude tab; Cognee's status line still shows; switch off and it is as before.

The Python packages were 517 MB, mostly PySide6 (213 MB) and Playwright (116 MB). Playwright is gone (Strip 4, 10 December): 399 MB now.
Decided (10 December): after Task 5 of the stripping, cut the Qt parts she doesn't use. Postponed (11 December): not for now. She only imports QtCore, QtGui and QtWidgets, but PySide6 brings 89 Qt DLLs: QML and Quick, Designer, a 20 MB software OpenGL, 15 MB of translations. Likely about 150 MB less. Two ways: delete them after the install (simple, but check she still starts: platform and image plugins), or ship her built with Nuitka or PyInstaller, which only take what she imports and leave out pip (13 MB). Not tried.

Decided (10 December, replaces the three setups Light, Full and Tools only): no setups to pick. The install is small, and the island and its tools work right away. At first start she asks one question: "Do you want to talk to me?" Yes: she checks the graphics card, its memory and the RAM, picks her parts herself (Light or Full stay only as her own choice inside), and shows one line like "Chel will download 3.3 GB. You can keep using your PC." Not now: her AI stays off, and a "Talk to Chel" switch in settings asks again later. Components stays as the custom choice for people who care, and says what she picked and why.

Without her AI: Still works: music, alerts, the small tools, Claude Code, find on screen, timers set with the mouse, and her eyes (blink, follow the mouse, react to alerts). Gone: talking, typing to her, moods, memory, lookups; the input line and the right Ctrl hint are hidden. One switch in settings turns her AI on later: it opens Components to download her parts.

Decided (10 December): English first. All text goes into translation files from the start; Russian is the first update after release.

Still open: find on screen, the rest of the redesign. Nothing designed yet. Research and sketches: `docs/upgrade/research.html`.

The stripping, step by step: `docs/superpowers/plans/2026-12-10-stripping.md`. Done (10-11 December), results below in "After the stripping".

## Baseline before the stripping (tested 10 December, evening)

To compare after the stripping and the upgrade. Same tests again, same names with another prefix.

Deciding test (`tests/test_deciding.py <model> <name> chel`, 110 messages, her real code):

| | right | unasked | missed | wrong | per message |
|---|---|---|---|---|---|
| 4B | 106 | 1 | 2 | 1 | 0.44 s |
| LFM3-1.7B | 94 | 5 | 7 | 4 | 0.16 s |

Conversation test (`tests/test_session.py`, new): 14 typed messages through her real code, light voice, AI on the card. It copies her memory, chat, mood, alarms and settings first and puts them back. Results in `models/session-test/base-now.json` and `base-4B.json`.

| | LFM3 (as set up now) | 4B |
|---|---|---|
| Start and hello | 7.0 s | 6.7 s |
| Spoke after, middle of 14 | 0.76 s | 1.42 s |
| Spoke after, slowest | 13.8 s (a lookup) | 1.82 s |
| Deciding, middle | 0.35 s | 0.78 s |
| Lookup "Who won the last Champions League final?" | 9.4 s to speak, 18 s in all | not looked up |
| Memory, awake | 1.3 GB card, 2.2 GB RAM | 3.0 GB card, 2.6 GB RAM |

How it worked, seen in the answers:
- 4B: all answers sensible. Didn't look up the Champions League final and said "my web search tools are offline right now", which is false (known: it isn't looked up).
- LFM3: "Hey Chell!", emojis in 2 answers, "You're useless." started a second lookup (18 s), and "still 10 to go" right after the timer started. Says "U M A R" from the fact about the name.
- Both: the timer, its cancel and the calculator worked. Her files were back as before afterwards.

## After the stripping (tested 11 December, night)

Only Chel, one person and no voices, no line under the input, no Playwright. Same tests as the baseline, names `strip-...`.

Deciding test: the same as before, to the message.

| | right | unasked | missed | wrong | per message |
|---|---|---|---|---|---|
| 4B | 106 (106) | 1 (1) | 2 (2) | 1 (1) | 0.44 s (0.44) |
| LFM3-1.7B | 94 (94) | 5 (5) | 7 (7) | 4 (4) | 0.16 s (0.16) |

Conversation test, baseline in brackets. Her real chat now has 40 messages from the evening of 10 December, the baseline had 11.
That makes the 4B slower and its answers worse (see below), so each model ran twice: with her chat, and with an empty chat.

| | LFM3, empty chat | LFM3, her chat | 4B, empty chat | 4B, her chat |
|---|---|---|---|---|
| Start and hello | 9.9 s (7.0) | 5.8 s | 6.3 s (6.7) | 10.5 s |
| Spoke after, middle of 14 | 0.88 s (0.78) | 0.76 s | 1.43 s (1.42) | 2.12 s |
| Spoke after, slowest | 8.4 s, the lookup (13.8) | 8.3 s, the lookup | 1.85 s (1.82) | 2.55 s |
| Deciding, middle | 0.42 s (0.35) | 0.30 s | 0.69 s (0.78) | 0.86 s |
| Lookup "Who won the last Champions League final?" | 8.4 s to speak, 24 s in all (9.4 / 18) | 8.3 s, 19 s in all | not looked up (not looked up) | not looked up |
| Memory, awake | 1.3 GB card, 2.2 GB RAM (1.3 / 2.2) | 1.3 / 2.1 GB | 3.0 GB card, 2.6 GB RAM (3.0 / 2.6) | 3.0 / 2.9 GB |

Start and hello swings by 4 s between runs either way (loading the model from disk), so it isn't compared.

Size: the Python packages 517 MB → 399 MB (Playwright and greenlet gone). Her code: 32 files, 9,234 lines → 31 files, 8,313 lines.

Lookups (Strip 4, `tests/test_edge.py`, 8 rounds, Playwright → cdp.py): first search with Edge start 3.95 → 3.04 s, second search 0.85 → 0.74 s, a page opened in Edge 1.62 → 1.65 s. Bing's answer box 8 of 8 both ways.

Found while testing, none caused by the stripping (the baseline did the same or the logs show it):
- The timer, the worst one. "Cancel the timer." right after "How long is left on my timer?": LFM3 doesn't call cancel, and says "Timer cancelled" anyway, so the timer keeps running. Replayed with the exact chat: LFM3 misses it every time after an answer like "Ten minutes left", and cancels when there was no such answer. The baseline note "its cancel worked" was wrong for LFM3: it also didn't cancel then. The 4B cancelled in every replay, but missed once in a real run (with an empty chat).
- She says she cancelled even when her note says "This time you didn't ... do anything" and the timer list still shows it running.
- Fixed (11 December, "Timer: time left first"): the time left. Her timer note gives the time left first and says to tell them these times, and her abilities line has timers, alarms and reminders. Replays of "How long is left?": 4B 32 of 32 (21 before); LFM3 stays unreliable (23 of 32 either way). Real runs: the 4B set, told and cancelled right; LFM3 told it right but still missed the cancel and said "All cancelled!".
- Tried and worse (11 December): her claims check (`actions.HONEST`) on every message where she did nothing. It caught 6 of 8 false "cancelled" on the 4B and 8 of 8 on LFM3, but called 23 of 126 normal answers lies on the 4B ("Glad I could help", "Ready for more?") and 110 of 126 on LFM3, and she would only speak after the whole answer. Telling the deciding step that a timer is running: LFM3 cancelled 7 of 16 instead of 3, the 4B 12 instead of 11. A Python shortcut for "cancel the timer" wasn't used: shortcuts are switched off on purpose. So LFM3's missed cancel stays; a stronger model is the likely fix.
- Time left: she is told "rings at 00:02 (in 10 minutes)" and says "one minute left", "9 minutes and 2 seconds", "it's been ten minutes, so the timer has finished", or searches the web for it. Before the stripping the 4B said "about ten minutes". With her 40-message chat it is wrong more often, but an empty chat had it wrong too.
- A crash: when her output goes to a file (the tests), `log.Both.write` can't print some letters (a non-breaking hyphen from Wikipedia), the answer breaks with UnicodeEncodeError and she goes to sleep. After waking, LFM3 looked the same thing up again for "Thanks" and "You're useless.". The results above were run with PYTHONIOENCODING=utf-8. Fixed (11 December): the console shows "?" for such a letter, the log file keeps it (`tests/test_log.py`).
- Her name is "Omar": in the chat of 10 December she said "Nice to meet you, Omar!" and kept it.

## Maybe later

- Talking without holding a key. A new voice then has to say "Chel" first, because of the TV.
- Russian.
- Napping by herself when a Steam game starts.
- Waking up in stages.

## The shelf (11 December, branch `shelf`)

Umar's ask: drag files onto her to park them, drag them out later. He took the defaults: files only, kept as links (never copies), still there after a restart.

- [x] shelf.py: the list in shelf.json (git-ignored), newest first, at most 24, moved or deleted files drop off by themselves.
- [x] The Shelf tab (shelf_view.py): tiles with the file's icon and name, drag one out, double-click opens it, the small cross on hover takes it off, "Clear all". Only there while something is on it, or while files are dragged over her.
- [x] Dragging files over her: she takes the mouse while something is dragged past her, opens on the Shelf tab with a blue dashed frame ("Let go to keep them here"), and keeps them. Text or links dragged past her: she stays shut, as before.
- [x] Switch "Shelf for dropped files" on the Chel page (Behaviour), on by default.
- [x] 12 December, after Umar's first try: the dragged file's picture went behind her (she put herself on top every frame); now she doesn't while the mouse button is down.
- [x] She notices: on a drop she sometimes says something short about it (about half the time, less when upset, not again within 90 s, never asleep or over a fullscreen game). Only the file names reach her, never the folders, and they aren't logged. Asked about the shelf ("what's on my shelf?", "what did I drop on you?"), her note lists what's on it.
- [x] Tests: tests/test_shelf.py (offscreen, never her real shelf.json). Pictures: docs/upgrade/pictures/shelf_tab.png, shelf_drop.png.

Hand check (not tried live):
1. Drag a file from Explorer onto her: does she open on the Shelf tab with the blue frame, and keep it when you let go?
2. Drag it out into Telegram, an email and an Explorer folder: does each get the file?
3. Drag some text or a link from the browser past her: she should stay shut.
4. Restart her: are the files still there? Delete one of them: is it gone from the shelf?
5. Drag files past her quickly without stopping: does she get in the way?
6. Drop a few files several times: does she sometimes say something about them, and not every time? Ask her what's on your shelf.

## Clipboard history (12 December, branch `clipboard`)

The last of Umar's small tools. My calls, unasked: text only; the last 10; kept only in memory, never in a file (copied text can be private); copies a password manager marks as private are skipped (the same marks Windows' own history, Win+V, respects); she isn't told what you copied.

- [x] clips.py: the list, newest first; copying the same thing again moves it to the top.
- [x] The Clipboard tab (clips_view.py): one line each with how long ago, click to copy it again ("Copied" in green), the cross on hover takes it out, "Clear all". Only there while something is in it.
- [x] Switch "Clipboard history" on the Chel page (Behaviour), on by default.
- [x] 12 December, Umar: "shouldn't we make possible all of those?" Now pictures (a thumbnail, up to 6 MB as PNG) and files (Explorer's copy; their icon and name) too, and kept after a restart in clipboard.dat, encrypted with his Windows login (DPAPI), git-ignored. Switch "Keep it after a restart", on by default; off deletes the file at once. Password managers' private copies are still always skipped (kept on purpose: that mark exists so histories don't keep passwords). Order when a copy has several kinds: files, then text, then a picture (Word and Excel put a picture of copied text too).
- [x] Tests: tests/test_clips.py (offscreen, never your real clipboard or clipboard.dat). Picture: docs/upgrade/pictures/clipboard_tab.png.

Hand check (not tried live):
1. Copy a few things in different apps: do they show in the Clipboard tab, newest first?
2. Click an older one, then paste it somewhere: is it the right text?
3. Copy a password from your password manager (or Chrome's): it should not show up.
4. Restart her: the list is still there. Switch "Keep it after a restart" off and restart: it starts empty.
5. Copy a picture (a screenshot with Win+Shift+S) and a file in Explorer: do both show, and paste back right?

## Shipping (12 December, branch `shipping`)

Umar: "do all" (the five pieces: switches and island-only, her files in the user folder, the cut, cleanup for strangers, the installer). My calls, unasked: the Google ID stays out of git until he says yes; she is free, so eSpeak (GPL) stays; the installer comes last (it needs downloads, asked first).

Piece 1, done:
- [x] "Talk to Chel" (Behaviour) and "Her eyes" (Look) on the Chel page. Eyes off: a plain island, nothing else changes.
- [x] Island-only (`chel.without_ai()`): nothing of her AI is loaded, eyes open, no input and no Nap (the ⋯ menu keeps Settings and Quit Chel), timers still ring without her saying them, the Chel tab only when there is no other tab and then says how to switch her on. Switching it on wakes her; with no parts she opens Components as before.
- [x] First start ("asked" in settings; settings from before count as asked): she comes out by herself and asks "Hi, I'm Chel. Do you want to talk to me?" with "I'd download X GB for that. You can keep using your PC meanwhile." Yes: the Full setup with a big NVIDIA card, else Light, downloaded by herself; the Chel tab shows "Getting my parts: 1.2 of 1.9 GB" and she wakes when it's done. Not now: island-only.
- [x] Tests: tests/test_shipping.py.

Hand check (not tried live): delete settings.json (or start a fresh copy), start her: does she come out and ask? Not now, then switch Talk to Chel on in settings. Her eyes off.

Piece 2, done:
- [x] `code/home.py`: her program stays where it is; everything she writes goes to %LOCALAPPDATA%\Chel (CHEL_HOME moves it). At the start, `home.move_old()` moves settings, memory, chat, feelings, timers, shelf, clipboard history, calendar copy, limits and logs over once, never overwriting. The models folder stays next to her code when it's already there (19 GB), so this copy keeps using it; a new install keeps them in %LOCALAPPDATA%\Chel\models.
- [x] Forget.cmd cleans both places, and now also forgets the shelf, the clipboard history and the calendar copy.
- [x] Tests: tests/test_shipping.py (moving, never overwriting, models stay).

Hand check: start her once; her files move to %LOCALAPPDATA%\Chel and she remembers you, the shelf and the clipboard.

Piece 3, done:
- [x] `build/cut.py`: trims a copy of her packages for the installer (refuses her own .venv). PySide6 keeps only QtCore, QtGui, QtWidgets, the Windows platform and style, and the picture formats she shows (GIF, ICO, JPEG, TIFF, WebP; PNG and BMP are built in). Gone: QML/Quick, Designer and the Qt tools, translations, software OpenGL, other plugins, pip, caches, tests, type stubs.
- [x] 375 MB → 161 MB. Her 19 GB of models are not bundled: she downloads what fits the PC after "Yes" at the first start.
- [x] Every code file is used; nothing to remove there.
- [x] Test: tests/test_cut.py copies her packages, cuts the copy, then starts her pieces from it alone (-S): all of her imports, her pages draw, pictures read and write. About 15 s.

Piece 4, done:
- [x] Google: no "How to set it up" or "Choose file…" any more. Her Google app's file stays next to her program, out of git; the installer bundles it. A copy without it says "Google Calendar isn't included in this copy of Chel."
- [x] Voices: GLaDOS is no longer offered in Components (made from Portal). A copy that has it keeps it. Umar keeps Jarvis, Clove and Fortune offered, though they have no licence.
- [x] docs/THIRD-PARTY.md: what comes with her and what she downloads, with licences.
- [ ] Umar decides: eSpeak NG is GPL-3.0, so bundling it means sharing Chel's code under a GPL-compatible licence, or downloading eSpeak separately. Ryan and HFC female are non-commercial. Amy/Alan's Mimic 3 licence to check.
- [ ] Umar decides: the Google app's ID and secret in git, or kept out (now: out).

Note: the memory note "test only with Chel, not Jarvis/Ultron/GLaDOS" is old; the other personalities were removed in "Strip 1 and 2".

Piece 5, the installer, done (12 December):
- [x] Downloaded with Umar's OK into build/tools (git-ignored): Python 3.12.10 embeddable (python.org, MD5 matches) and Inno Setup 6.7.4 (signature valid, Pyrsys B.V.), unpacked portable.
- [x] `build/build.py` makes build/out/Chel (own Python, cut packages, code, Google app file, licences, icon) and `build/chel.iss` makes build/out/Chel-Setup-0.1.0.exe: 50 MB. For the user only (no admin), in %LOCALAPPDATA%\Programs\Chel, Start menu entry, "Start Chel" at the end. If she's running, Setup asks to quit her first.
- [x] Uninstall: her program, Start menu entry, "Start with Windows", search leftovers always go. It asks "Also delete everything Chel saved?" (memories, settings, shelf, clipboard, Google sign-in, downloaded parts); Yes leaves the PC as before. Silent: kept unless /DELETEDATA. Only deletes a folder that is hers.
- [x] Tests: build/smoke.py (runs inside the built copy), tests/test_installer.py (installs into a temp folder, uninstalls keeping data, then with /DELETEDATA: nothing left).
- [x] Voices as loud as each other (Umar: "jarvis seems a bit low"): Jarvis was -27 dB, Amy -20, GLaDOS -10; now every sentence is made Amy's loudness, peaks rounded off.
- [ ] Not tried by hand: run the installer, answer the first question, uninstall.
- [ ] The installer has the Google app's secret in it (not in git). Not signed: Windows SmartScreen warns strangers ("unknown publisher") until it is signed with a certificate.

Suggestions to review at the end:


Choosing a model file anywhere (Umar, 12 December), done:
- [x] Components, under AI: "Choose a model file…" picks a .gguf anywhere; it stays where it is, she remembers the path ("own ais" in settings) and uses it. Its card says where it is, with Use and Forget (Forget never deletes the file). A moved or deleted file just isn't listed. The picture part (mmproj) is refused with a short note.
- [x] Tests: tests/test_shipping.py.
- [ ] Not tried by hand. The installer in build/out was built before this: run build/build.py again for it.

Separate folders (Umar, 12 December): the copy from git keeps its files next to its code, as before piece 2; only an installed copy (with its own Python, see `home.installed()`) uses %LOCALAPPDATA%\Chel. So testing the installer, and uninstalling it with "delete everything", never touches his own Chel. The one-time move (`home.move_old`) is gone, nothing was ever moved. Both copies can't run at once (the "Chel is running" mutex), so quit the repo copy before trying the installed one.

Install folder (Umar: "where did it install it? why isn't it customizable", 12 December): the folder page is on. Normally %LOCALAPPDATA%\Programs\Chel, for you only, no admin; the first page also offers "for all users" (admin, Program Files). It refuses a folder that already has other files in it, and uninstalling only removes her own files, so a badly picked folder never loses anything (tests/test_installer.py). The installer test refuses to run while a real Chel install is on the PC: uninstall yours first.

Released (12 December): `shipping` merged into main and pushed (the README on GitHub is the new store page). Release v0.1.0 on main with Chel-Setup-0.1.0.exe (50 MB), after the full install test passed on that exact file: https://github.com/UmarAbdullaev/chel/releases/tag/v0.1.0. GitHub CLI 2.107.0 is in build/tools/gh (portable, signed in as UmarAbdullaev).
