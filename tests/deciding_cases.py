"""The test messages. Each: (chat before it, message, what is right).
What is right: a list of answers that count, each one action or actions joined by "+", or "talk" for nothing to do.
Many messages are real ones from Chel's logs, also misheard ones. The traps are everyday talk that mentions her actions."""

HI = [("user", "Hi"), ("chel", "Hey Umar! What can I do?")]
TIMER = [("user", "Set a timer for 10 seconds."), ("chel", "Done, your 10 second timer is running.")]
OFFER = [("user", "I need to drink water."), ("chel", "Want me to remind you in 20 minutes?")]
LOCK_OFFER = [("user", "I'm leaving for a bit."), ("chel", "Should I lock the laptop?")]
MUSIC = [("user", "Play music."), ("chel", "Playing your music now.")]
GTA = [("user", "Do you know GTA 6?"), ("chel", "Yes, it's a big open-world game from Rockstar.")]

CASES = [
    # ---- open ----
    (HI, "Open Telegram.", ["open"]),
    (HI, "Open the telegram.", ["open"]),
    (HI, "Open telegram.", ["open"]),
    (HI, "Open YouTube.", ["open"]),
    (HI, "Can you open my downloads folder?", ["open"]),
    (HI, "Launch Steam.", ["open"]),
    (HI, "Pull up Chrome for me.", ["open"]),
    (HI, "Go to youtube.com.", ["open"]),
    (HI, "Up in my telegram.", ["open", "talk"]),  # misheard "open my telegram"
    (HI, "Open to it now.", ["talk", "open"]),  # misheard, no name
    # ---- lookup ----
    (HI, "What's the weather in Tashkent?", ["lookup"]),
    (HI, "Who won the last World Cup?", ["lookup"]),
    (HI, "Search for what is GTA 6 about.", ["lookup"]),
    (HI, "Can you search up the GTA?", ["lookup"]),
    (HI, "Can you find me a poem from the internet?", ["lookup"]),
    (HI, "What's the price of bitcoin right now?", ["lookup"]),
    (HI, "Look up the news about Uzbekistan.", ["lookup"]),
    (HI, "When is the next iPhone coming out?", ["lookup"]),
    (GTA, "Is it out on PC yet?", ["lookup"]),
    (HI, "Who is the president of France?", ["lookup", "talk"]),
    # ---- volume ----
    (HI, "Turn the volume up.", ["volume"]),
    (HI, "Make it quieter.", ["volume"]),
    (HI, "Mute.", ["volume"]),
    (HI, "Set the volume to 30.", ["volume"]),
    (HI, "Unmute the sound.", ["volume"]),
    (MUSIC, "It's too loud.", ["volume", "talk"]),
    # ---- media ----
    (HI, "Pause the music.", ["media"]),
    (MUSIC, "Next song.", ["media"]),
    (HI, "Play some music.", ["media"]),
    (MUSIC, "Skip this one.", ["media"]),
    (HI, "Stop the video for a second.", ["media"]),
    (MUSIC, "Go back to the previous song.", ["media"]),
    (MUSIC, "Keep playing.", ["media", "talk"]),
    # From Umar's run with real music (11 December): questions about the music pressed play, or searched the web
    (HI, "What is playing?", ["talk"]),
    (MUSIC, "What song is it?", ["talk"]),
    (MUSIC, "What song is it playing?", ["talk"]),
    (MUSIC, "Who sings this?", ["talk"]),
    (MUSIC, "Is the music paused?", ["talk"]),
    (MUSIC, "Why did you skip again?", ["talk"]),
    (MUSIC, "Why did you play it again?", ["talk"]),
    (MUSIC, "Tell me about the music.", ["talk"]),
    (MUSIC, "Can you switch to other one?", ["media"]),
    (MUSIC, "Play it again.", ["media"]),
    (MUSIC, "Yeah, play the song again.", ["media"]),
    # ---- timer and alarm ----
    (HI, "Set the timer for 10 seconds.", ["timer"]),
    (HI, "Set a 20 second timer.", ["timer"]),
    (HI, "Can you set the timer for 12 seconds?", ["timer"]),
    (HI, "Okay, set the timer for 5,000 milliseconds.", ["timer"]),
    (HI, "Set the twenty second time.", ["timer"]),  # misheard
    (HI, "Wake me up at 7.", ["timer"]),
    (HI, "Set an alarm for 6:30 tomorrow.", ["timer"]),
    (TIMER, "Set another one for 2 seconds.", ["timer"]),
    (HI, "Set the timer for 20 seconds and uh reminder in 30 seconds about tea.", ["timer+remind"]),
    # ---- change ----
    (TIMER, "Make it 20 seconds.", ["change"]),
    (TIMER, "Change it to five minutes.", ["change"]),
    # ---- remind ----
    (HI, "Remind me in thirty seconds about drinking water.", ["remind"]),
    (HI, "In an hour remind me about scissors.", ["remind"]),
    (HI, "Don't let me forget the laundry.", ["remind"]),
    (HI, "Remind me to call mom at 5.", ["remind"]),
    (HI, "And about forty seconds remind me about rock.", ["remind"]),
    (OFFER, "Yes.", ["remind"]),
    (OFFER, "Yeah, please do that.", ["remind"]),
    # ---- cancel ----
    (TIMER, "Cancel it.", ["cancel"]),
    (TIMER, "Cancel all of them.", ["cancel"]),
    (TIMER, "Never mind the timer.", ["cancel"]),
    (TIMER, "Stop the timer.", ["cancel"]),
    # ---- lock ----
    (HI, "Lock the laptop.", ["lock"]),
    (HI, "Lock my computer.", ["lock"]),
    (LOCK_OFFER, "Yes, lock it.", ["lock"]),
    # ---- doze ----
    (HI, "Go to sleep.", ["doze"]),
    (HI, "Sleep.", ["doze"]),
    (HI, "Take a rest for now.", ["doze"]),
    (HI, "Okay, good to sleep for now.", ["doze"]),
    (HI, "Have a rest.", ["doze"]),
    # ---- other: things she can't do ----
    (HI, "Close Steam.", ["other"]),
    (HI, "Shut down the computer.", ["other"]),
    (HI, "Send hi to Timur on Telegram.", ["other"]),
    (HI, "Delete my downloads.", ["other"]),
    (HI, "Order a pizza.", ["other"]),
    (HI, "Turn off the lights.", ["other"]),
    (HI, "Look at the screen.", ["other", "talk"]),
    # ---- talk: nothing to do (traps) ----
    (HI, "Hmm.", ["talk"]),
    (HI, "Okay.", ["talk"]),
    (HI, "Thank you.", ["talk"]),
    (HI, "Perfect.", ["talk"]),
    (HI, "What are you doing?", ["talk"]),
    (HI, "What do you mean?", ["talk"]),
    (HI, "How are you doing?", ["talk"]),
    (HI, "What can you do?", ["talk"]),
    (HI, "Tell me a joke.", ["talk"]),
    (HI, "Can you tell me something sad?", ["talk"]),
    (HI, "Sing something.", ["talk"]),
    (HI, "Can you sing me a song?", ["talk"]),
    (HI, "I'm so tired today.", ["talk"]),
    (HI, "I'm listening to music right now.", ["talk"]),
    (MUSIC, "I love this song.", ["talk"]),
    (HI, "I'm going to sleep soon.", ["talk"]),
    (HI, "I'll open Telegram myself.", ["talk"]),
    (HI, "Should you take the rests?", ["talk"]),
    (HI, "Do you like YouTube?", ["talk"]),
    (HI, "What is a timer?", ["talk"]),
    (HI, "I had an alarm this morning.", ["talk"]),
    (HI, "My mom reminded me about the laundry.", ["talk"]),
    (HI, "The volume on my phone is broken.", ["talk"]),
    (HI, "Are you feeling good?", ["talk"]),
    (HI, "Nah, you're wrong.", ["talk"]),
    (HI, "Relax.", ["talk"]),
    (HI, "Okay, what if I name you Eve?", ["talk"]),
    (HI, "How can I write a print function in Python?", ["talk"]),
    (HI, "What is 15 times 12?", ["talk"]),
    (HI, "What's your favorite game?", ["talk"]),
    (GTA, "Is it better than you?", ["talk"]),
    (GTA, "Do you think it's good?", ["talk"]),
    (OFFER, "No thanks.", ["talk"]),
    (LOCK_OFFER, "No, leave it.", ["talk"]),
    (HI, "Which reminders have I got?", ["talk", "other"]),
    (HI, "What plans do we have today?", ["talk"]),
    (HI, "What time is it?", ["talk"]),
    (HI, "Don't open anything.", ["talk"]),
    (HI, "Don't set a timer, I was joking.", ["talk"]),
    (HI, "Stop talking about the weather.", ["talk"]),
]
