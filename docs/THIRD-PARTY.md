# What Chel is made of

Chel is free. These are the parts made by others: what comes with her, and what she downloads when you say yes.

## Comes with her (in the installer)

| Part | What for | Licence |
|---|---|---|
| Python 3.12 | runs her | PSF |
| Qt 6 and PySide6, shiboken6 | her window | LGPL-3.0. Unchanged, as separate files you can replace. Source: https://code.qt.io |
| eSpeak NG (espeakng-loader) | turns words into sounds for the light voices | GPL-3.0. Source: https://github.com/espeak-ng/espeak-ng |
| sherpa-onnx, ONNX Runtime | her voices and hearing | Apache-2.0, MIT |
| numpy | sound | BSD-3-Clause and others |
| sounddevice, PortAudio | sound in and out | MIT |
| rapidfuzz | matching names | MIT |
| curl_cffi, trafilatura, lxml, dateparser | reading web pages | MIT, Apache-2.0, BSD-3-Clause, BSD-3-Clause |
| winrt | music and Windows notifications | MIT |
| Microsoft C++ runtime | needed by Qt | Microsoft's redistributable licence |

The installer has to add each licence text (from the packages' `*.dist-info` folders and Qt's `LICENSES`).

## Downloaded after you say yes (Components)

| Part | Licence |
|---|---|
| llama.cpp | MIT |
| Qwen 3.5 (2B, 4B, 0.8B) | Apache-2.0 |
| LFM3 1.7B | LFM Open License |
| Nemotron 4B | NVIDIA Open Model License |
| Parakeet (hearing) | CC BY 4.0: Moondream, from NVIDIA's parakeet-tdt-0.6b |
| Cori | public domain recordings (LibriVox) |
| Amy, Alan | Mycroft Mimic 3 voices |
| Ryan, HFC female | CC BY-NC-SA 4.0: free use only |
| Kokoro, Kitten | Apache-2.0 |

Not offered to download (`parts.NOT_OFFERED`): GLaDOS, made from the Portal games. A copy that already has it keeps using it.

Offered, but with no licence: Jarvis (sounds like the Iron Man films), Clove (likely the Valorant character) and Fortune (no
model card, no source). Umar keeps them (12 December). Their pages on Hugging Face say nothing about where the recordings
came from.

## Open questions before a public release

- eSpeak NG is GPL-3.0. Sending it in the installer means Chel's own code has to be shared under a GPL-compatible
  licence too, or eSpeak has to be downloaded separately like the voices.
- Ryan and HFC female are non-commercial. Fine while Chel is free.
- Jarvis, Clove and Fortune: no licence. A takedown request would mean removing them.
- Amy and Alan: check the Mimic 3 voice licence before offering them to strangers.
