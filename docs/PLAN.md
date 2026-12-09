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

Built, in `personality.py`: Chel, Jarvis, Ultron and GLaDOS. You pick one in her settings, above the voice. Only the first line of her instructions changes.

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

Built. `people.py` finds out who is talking, with all limits at the top. `company.py` keeps chats, memories and voices with the right person. The voices are in `voices.json`, which is not in git. Only voiceprints are saved, not recordings.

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

She says hello when you start the program, not after a nap, and not while you are in a fullscreen game or video. The AI makes it up, so it fits her mood (`HELLO` in `chel.py`). She only remembers the last one. You can switch it off in her settings.

## Actions

She does things on the laptop. Built: open an app, website or folder, search the web, volume, play/pause/next/previous, lock the laptop, and dozing off. `actions.py` finds out what you want, with the questions and the notes she gets at the top. `hands.py` does it, with the websites and folders she knows at the top.

Decided:

- A fixed list. Timers, alarms and reminders come next. They also have to work while she sleeps and after a restart.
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

To test first: about 40 made-up situations with the right choice, to see if the 4B decides sensibly or always picks "now".

Found on 9 December 2026: a free loop where the AI picks every next step itself fails with the 4B. In 26 made-up tasks she looped, guessed instead of asking, and obeyed instructions hidden in other people's messages. So skills are recipes that Python runs, and the AI only answers small questions like this one.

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
- The AI server has a limit for what it keeps in RAM (`KEEP` in `brain.py`). Without it, it grew from 0.6 to 7.2 GB in 160 messages. The limit is 1 GB. With 512 MB, a long chat with the 4B didn't fit next to the hidden questions, so she read all of it again for each answer: 1.3 seconds to the first word instead of 0.17. Now the server stays around 2 GB, also after 64 messages.
- `sherpa-onnx` can't turn words into sounds anymore, so eSpeak does that (`espeakng-loader`). eSpeak has the GPL licence, which matters if Chel is ever sold.
- The laptop keeps its own file for knowing people by voice. The one for new PCs is almost the same, but the likeness of two voices can differ by 0.075.

Tested on the laptop, not yet on the other PC:

- A fresh copy from git, with nothing in it: started, downloaded the light setup (1.9 GB) and woke up by itself.
- Light: awake in 3 to 6 seconds with an empty chat, and she speaks about 2 seconds after your message. An old processor will be much slower.
- 40 messages for the actions. 4B: 37 right. 2B with 4 threads: 31 right, it misses commands. 0.8B: 23 right, and it makes things up.
- A simpler first question for the 2B found 39 of 40 commands instead of 26, but did something unasked in 12 of 40 normal messages instead of 2. So it has the same questions as the 4B.
- The 2B also says wrong things: that it closes Steam, or "four times five equals twenty" for two plus two.
- Piper needs 0.05 seconds per second of speech, Kokoro 0.9. So Kokoro is only for fast processors.

EVE is a light voice made from Amy (`eve.py`, the numbers are at the top), and Chel's light voice until you pick another one. The numbers come from the recording the Mimvox voice `eve` was made from:

- She stays on one flat note for each syllable and slides between them. Questions go up one octave. Sentences with "!" go up and come back, the others fall or stay flat.
- It takes about 0.1 seconds for 5 seconds of speech. The speech is about 1.5 times as long as Amy's. With the 4B she starts to speak after 0.8 seconds, and the Mimvox voice after 1.2 (the middle of 6 messages). She needs 2.9 GB of the video card instead of 5.0.
- She picks her speed (slow, normal, fast) with every voice. Piper only follows a part of it, so it is told a bigger change (`PACE` in `lightvoice.py`).

Next: try it on the other PC. The voices Ryan and Alan are in the list, but nobody has downloaded them yet.

## Maybe later

- Talking without holding a key. A new voice then has to say "Chel" first, because of the TV.
- Russian.
- Napping by herself when a Steam game starts.
- Waking up in stages.
