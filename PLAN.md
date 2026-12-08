# Plan for Chel

What is still to come, and what was decided about it. Change anything you like.

- **Decided**: Umar said so.
- **Suggested**: an idea nobody objected to. It can still change.
- **Tested**: tried with the real models.

Order: 1. mood, 2. memory, 3. knowing people by voice, 4. closeness and moments. Mood is only how she feels right now, so it can come before memory. Closeness and moments need to know who someone is.

## Rules for everything

Decided:

- Her instructions (`PROMPT` in `brain.py`) stay short. No mood or talking style in them: the mood system will decide that.
- Show the exact new wording before changing her instructions.
- Everyday answers stay short. "Go as long as the user asks" was tried and dropped: she became chatty and looped her jokes.
- All numbers are easy to change, at the top of a file with an explanation.
- When she sleeps, quits or crashes, everything is switched off. Heavy programs are only started through `leash.py`.

## 2. Memory

Nothing is built. Now she only knows the current chat, and forgets it when you quit her.

Umar's idea: the AI summarizes the older chat.

Suggested:

- The recent chat word for word, a summary of the older chat, and a small file with facts that you can edit. She reads it when she starts.
- Facts first, summaries after that.
- Per person from the start, and every memory notes which voice example it came from. Step 3 needs that.

## 3. Knowing people by voice

Nothing is built.

Decided:

- She gets to know new people by herself, naturally, without any setup.
- No proof that it is really them, and nothing special for a new mic. Keep it simple.
- Corrections work: "no, I was joking, my name is Ali" puts everything with the right person.

Suggested:

- One limit: she knows a voice or she doesn't. If she doesn't after a few sentences, she asks who it is, once.
- A new name makes a new person. A name she knows adds this voice as another example of that person. That covers new mics, colds and mistakes.
- The voice is only saved once there is a name. "Forget me" deletes it.
- She learns only from sure matches, and says nothing personal when she is unsure.
- Voice examples are never blended. A correction moves only the speaking voice's example and its memories.

Tested with CAM++ (the copy in Mimvox) on 20 recordings of Umar. 1 is the same voice, 0 is completely different:

| | Match |
|---|---|
| Same mic, from about 1 second of speech | 0.66 to 0.88 |
| Same mic, half-second words | 0.50 to 0.56 |
| Strangers compared with Umar | at most 0.35 |
| Umar on a phone mic, only the laptop example saved | 0.30 to 0.40 |
| The same, with 3 seconds of phone speech as a second example | 0.71 to 0.83 |

- So keep several examples per person and compare with the best one.
- Two unrelated voices reached 0.55 with each other, so "sure" should need about 0.65 and 3 seconds of speech.
- Not tested: two real people on the same mic, and relatives.
- `test_ears.py` overwrites the recordings. Save them per person before testing someone else.

## 1. Mood, and 4. closeness and moments

Mood is built: the numbers, the notes she gets and the hidden question are at the top of `feelings.py`. Her eyes and the pokes use it, and you can see it below the input. Closeness and moments are not built.

She also gets the date and time now, in the hidden note with your message. She is bad at counting days.

When her mood changes by more than 10 she lights up or flinches, more for a bigger change. A soft sound plays only when she gets annoyed or forgives you, after she is done talking. Her eyes stay blue.

Her eyes follow a curve (decided): almost neutral around 0, and fully happy or sad only at 100 or -100. `CURVE` in `face.py` changes it. This replaces the looks in the table below.

Next, not built: she repeats herself. In two real chats she got stuck on "the wall" and on "coffee", and she often says "just kidding". Try a setting that makes repeating harder, and test it by replaying those chats. She also pretends she can do things like making coffee.

Decided:

- Feelings change with time, not with the number of messages.
- One formula for everything, with a maximum and percentages.
- The AI decides how strong an insult or a compliment was: a little, clearly or a lot. Python decides how much that counts.
- Her mood goes up more easily than it goes down. An apology always helps.
- It is fine that she takes some insults as jokes.
- One voice for now, not one per mood. She picks her own speed, which is built. Expressiveness stays a setting in `voice.py`.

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

Only the fourth poke changes her mood, not each one, and none count while she wakes up. She is told why she is upset, or she makes up a reason.

## Maybe later

- Talking without holding a key. A new voice then has to say "Chel" first, because of the TV.
- Russian.
- Napping by herself when a Steam game starts.
- Waking up in stages.
