# Redesign: the open island and the settings window

Agreed with Umar, 11 December. Status: waiting for his approval.

## Why

Umar: "the design is a bit crooked, I wanted it to be modern and good ... make everything look professional." Today the open
island and the settings window were built piece by piece: things are aligned differently, buttons come in several styles,
some pages use cards and others don't, and a bug draws the song name over the open island.

## Goals

- It looks like a finished product: everything lines up, one set of sizes, colours and buttons.
- The island looks like the iPhone's Dynamic Island: pure black, bold white text, big cover. (Umar picked "Mix".)
- The settings window looks like Windows 11 Settings: a sidebar with icons, grouped cards, on/off switches.
- New tools later look right by themselves, because they are built from the same parts.

## Not in this

- Her closed look: the body, the eyes, moods, the edge light, the bars and timer next to her eyes stay as they are
  (decided 10 December: "keep her eyes and closed look"). Only the bug below is fixed there.
- No new features, settings or pages. No changes to what she says or her instructions.
- No light theme (she is dark only today).

## Anti-goals

- A copy of Windows' or Apple's look so close it looks like their product, or their pictures and icons. Icons come from
  Segoe Fluent Icons, which ships with Windows 11 (Segoe MDL2 Assets on Windows 10), as today.
- A redesign that makes anything slower: the island redraws often, so no blur, shadows or animations on its open panel that
  cost every frame.

## Approaches

1. **Shared parts (picked by Umar).** First a small kit in `looks.py`: colours, sizes, fonts, and ready parts. Then every page
   and tab is rebuilt from it. Everything matches, and later tools match by themselves. More work now.
2. Restyle in place: fix each page's spacing and colours as they are. Faster, but pages drift apart again, and the Chel page
   layout stays mostly the same.

## The kit (`looks.py`)

Numbers at the top, each with a short explanation, in the project's plain style. Starting values (tuned by eye on
off-screen pictures, shown to Umar):

- Window colours, as in Windows 11 dark: background `#202020`, sidebar the same, cards `#2b2b2b` with a 1 px edge
  `#1d1d1d`, a card under the mouse `#323232`. Text `#ffffff`, second text `#c5c5c5`, faint `#9e9e9e`.
- Accent: Windows' blue for dark backgrounds, `#60cdff`, with dark text on it. (Today the window uses `#4ab6ff`.)
- Corners: 4 px for buttons, inputs and switches, 8 px for cards, as in Microsoft's guidance.
- Spacing: 4 px between cards in a group, 24 px before a group's header, 16 px inside a card. A card row is at least 64 px high.
- Type, all Segoe UI Variable (Segoe UI on Windows 10): page title 28 px semibold, group header 14 px semibold, row title
  14 px, row description 12 px in second text.
- Parts:
  - `Card`: a rounded box. Rows inside it are split by 1 px lines.
  - `Row(icon, title, description, control)`: one setting. The icon on the left, the words in the middle, the control on the
    right (a switch, a button, or a value). `SliderRow`: the same with a slider and its value under the words.
  - `Switch`: Windows 11 style on/off, 40 x 20, with the accent when on. Replaces the checkboxes.
  - `Button(main=False)`: one main style (accent fill) and one quiet style (card colour with an edge). Nothing else.
  - `Group(title)`: a header and its cards.
  - `IconButton`: a round button with one icon, for the island.

The island keeps its own colours: pure black `#000000`, raised parts `#1c1c1e`, under the mouse `#2c2c2e`, text white,
second text `#8e8e93`, accent the same blue.

## The open island

- **Tabs**: centred, each with an icon and its name, the open one filled. Only with two tabs or more, as today.
- **Chel tab**: her words centred, as today, with the same text sizes as the rest.
- **Music tab**, like the iPhone's media player on the Dynamic Island:
  - The cover 72 px, corners 12 px. Next to it the title, 16 px bold, and under it the artist, then the app, in second text.
    A long title is cut with "...", the full one in its tooltip.
  - The bar runs from the left edge of the cover to the right edge of the panel, with the times under its two ends.
  - The buttons: play/pause a 44 px white circle with a black icon; previous and next as white icons without a circle,
    grey when the player can't. Centred.
- **Bottom row**: the input, rounded, and two `IconButton`s of the same size: Nap (a moon icon, "Wake up" in its tooltip
  while napping) and Settings (a gear). Every button there has a tooltip and a name for screen readers, as today.
- **Bug**: the song name and bars next to her eyes are drawn only when they have their room (`Island.music`), not just
  while their spring is on. Today the name is drawn over the open island.

## The settings window

- **Sidebar**: her name "Chel" at the top, then the pages, each with an icon (Chel: her face icon, Memories: a book, Music:
  a note, Components: a puzzle piece). The open page gets a filled background and a short accent line on its left, as in
  Windows 11.
- **Every page**: the title at the top, then groups of cards. The page scrolls when it is longer than the window.
- **Chel page**:
  - The preview: a bigger box, 16:9, with a dark desktop-like background, her in it as today.
  - Group "Look": Body, Floating, Edge light as switch rows; Size and Eyes as slider rows.
  - Group "Behaviour": Bubble, Says hello, Has moods, Grows to talk, Hides after.
  - Group "Voice": a row with the voice's name and the two arrows next to it, and the line about Components.
  - At the bottom: a quiet "Reset" button and a quiet "Quit Chel" button, together.
  The names and descriptions stay as they are; a row without a description today gets none.
- **Memories page**: your name and the input for a new fact in a card; each fact a row with its delete button; "0 of 40"
  as faint text next to the title instead of in it. The empty text "She doesn't know any facts yet." in the card.
- **Music page**: one card with the switch row "Show what's playing" and its description.
- **Components page**: its cards keep what they show, made from the kit: one main button style for "Use" or "Switch on",
  quiet for "Delete", and "In use" always as faint text in the same place, on the right.

## How it is checked

- Every page and tab is drawn off screen (as the tests do now) and shown to Umar as a picture before going on to the next.
- `tests/test_windows.py` keeps passing; tests that find checkboxes find the switches instead.
- Umar checks it by hand at the end; no use of his screen.

## Calls made while writing (check these)

- "Grows to talk" is under Behaviour, not Look.
- On Components, only the setup choice ("Use" for Light/Full) and "Switch on" are main buttons; "Use" for each AI model and
  "Delete" are quiet, so the page is not full of blue.
- The Chel page's group of each setting is a new field next to `settings.PAGE`.
- The sidebar icon for Chel is the closest Segoe Fluent icon (there is no face), picked on the pictures.

## Left to the builder

- Exact pixel tuning after looking at the pictures.
- Which Segoe Fluent Icons code points to use for each icon.
- How the kit's parts are split into classes, as long as every page uses them.
