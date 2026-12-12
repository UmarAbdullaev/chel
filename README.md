<div align="center">

# Chel

**A little island with eyes at the top of your screen.**<br>
She talks with you, keeps your timers, calendar, clipboard and files close, and watches your PC.<br>
Her AI, her voice and her hearing all run on your own PC. Nothing you say leaves it.

<img src="docs/media/hero.gif" width="760" alt="Chel wakes up, listens, thinks, answers and starts a timer">

**[Download for Windows](https://github.com/UmarAbdullaev/chel/releases/latest)** · free · Windows 10 and 11 (64-bit)

</div>

## Highlights

- 🎙️ **Talk or type**: hold right Ctrl and talk, or move the mouse to her and type.
- 🔒 **Fully local**: no account, no cloud, no subscription.
- 👀 **Eyes with feelings** that blink, follow your mouse and show her mood.
- 🧠 **She remembers** you, and what is coming up for you.
- ⏰ **Timers, alarms and reminders**, said the way you would say them.
- 📅 **Your Google Calendar**, with the next meeting right next to her eyes.
- 📋 **Clipboard history** and a **shelf** to drop files on.
- 📊 **System monitor**, battery, headphones and volume at a glance.
- 🧩 **Your choice**: pick her AI, her voice and her hearing, or switch her AI off and keep just the island.

## A little island with eyes

She sits at the top edge of your screen like a dynamic island. When she talks she grows, her words appear next to her eyes, and the edge of the screen lights up with her voice. Drag her anywhere along the edge, and change her size, look and behaviour in her settings.

When you game, let her nap: she frees all her models so the game gets the whole PC.

<div align="center">
<img src="docs/media/moods.gif" width="560" alt="Her eyes: calm, happy, playful, sarcastic, surprised, puzzled, sad, angry, sleepy, asleep">
</div>

Her eyes show how she feels. Be nice and she cheers up, be rude and she gets annoyed for a while, and an apology always helps. Poke her eyes and she reacts. Not your thing? Switch off moods, or her eyes altogether, in her settings.

## Talk to her

**She remembers.** Facts about you and things coming up, like an interview on Thursday, and she asks how it went. You can see and change everything she remembers in her settings.

**Timers, alarms and reminders.** "Set a timer for 10 minutes", "wake me up at 7", "remind me at 6 to call mum". They count down on the island and ring even while she naps.

<div align="center">
<img src="docs/media/alarm.gif" width="520" alt="A timer counts down and rings">
</div>

**She looks things up.** Ask her something she can't know, and she searches the web, reads a few pages and answers in a sentence or two.

<div align="center">
<img src="docs/media/lookup.gif" width="520" alt="She searches the web and answers">
</div>

**She does things.** She opens apps, websites and folders, plays and pauses music, changes the volume and locks your PC.

## Everything in reach

Move the mouse to her and she opens, with a tab for each thing you switched on.

<table>
<tr>
<td width="50%" valign="top">

**Calendar**<br>
Your Google Calendar and her reminders, side by side. Your daily routine stays quiet, so the real meetings stand out, and the next one shows next to her eyes 15 minutes before.

<img src="docs/media/calendar.png" alt="The Calendar tab">

</td>
<td width="50%" valign="top">

**System monitor**<br>
CPU, memory, GPU and disk, what is using them most, and how much she takes herself. If something runs hot, she tells you next to her eyes.

<img src="docs/media/system.png" alt="The System tab">

</td>
</tr>
<tr>
<td valign="top">

**Clipboard history**<br>
The last ten things you copied: text, pictures and files. Click one to copy it again. Passwords from password managers are never kept, and what she keeps after a restart is encrypted for your Windows account.

<img src="docs/media/clipboard.png" width="340" alt="The Clipboard tab">

</td>
<td valign="top">

**Shelf**<br>
Drag files onto her to keep them for later, then drag them out wherever you need them. She notices, and sometimes has something to say about it.

<img src="docs/media/shelf.png" width="340" alt="The Shelf tab">

</td>
</tr>
</table>

**Next to her eyes**, while she rests: a timer that runs, the song that plays, your battery, headphones and volume, your next meeting, and what Claude Code is doing.

<div align="center">
<img src="docs/media/alerts.png" width="480" alt="Battery, headphones and volume next to her eyes">
</div>

## Her parts

<div align="center">
<img src="docs/media/components.png" width="440" alt="Her components window">
</div>

The first time she starts, she asks if you want to talk to her. Say yes and she downloads what fits your PC; say not now and she is just the island, with all of the above but no AI.

| Setup | Needs | Download |
|---|---|---|
| Light | Any PC | 1.9 GB |
| Full | An NVIDIA card with 4 GB or more | 3.3 GB |

Pick another AI, voice or hearing in her Components window, or bring your own: choose any `.gguf` AI wherever it is on your PC, or add Piper voices. With [Mimvox](https://github.com/tarpetos/mimvox) she can even have cloned voices.

## Install

1. Download `Chel-Setup-<version>.exe` from the **[latest release](https://github.com/UmarAbdullaev/chel/releases/latest)**.
2. Run it. It needs no admin rights: she installs just for you, in your own Programs folder, unless you pick another.
3. She comes out and asks if you want to talk to her.

Windows may warn that the publisher is unknown, because the installer isn't signed yet: click **More info**, then **Run anyway**.

**Uninstall** her from Windows Settings, Apps. It asks whether to delete everything she saved too (memories, settings, her downloaded parts and your Google sign-in), so nothing is left behind.

## Use

- **Talk**: hold right Ctrl and talk. **Type**: move the mouse to her.
- **⋯** next to the text box: nap, settings, quit.
- While she naps, press right Ctrl four times quickly to wake her.

## Privacy

Her AI, voice and hearing run on your PC. She only goes online to look things up when you ask, to download her parts, and to read your Google Calendar if you sign in (read-only; the sign-in is kept in Windows' Credential Manager). Her memories, settings and logs are in `%LOCALAPPDATA%\Chel`.

## From the code

You need Windows 10 or 11 and Python 3.12.

```
git clone https://github.com/UmarAbdullaev/chel.git
cd chel
Chel.cmd
```

`Chel.cmd` gets the Python packages the first time and starts her. This copy keeps its files in its own folder, so it never mixes with an installed Chel. `Forget.cmd` makes her forget everything; the `logs` folder shows what she heard, did and said.

To build the installer: `python build\build.py` (see the top of [build/build.py](build/build.py) for the tools it needs).

## Made with

Python, Qt, llama.cpp, sherpa-onnx, Qwen, Piper voices, Kokoro, Parakeet and eSpeak NG. The full list with licences is in [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md).
