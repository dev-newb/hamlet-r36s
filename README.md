# Hamlet NES Live for the R36S

Original NES production by **[@hoodbroskillson](https://github.com/hoodbroskillson)** · [Hamlet on the NES](https://github.com/hoodbroskillson/hamlet-nes)

Watch a run through *Super Mario Bros.* turn into a fully voiced performance of Shakespeare’s *Hamlet*. All five acts run live in an NES emulator on the handheld. After the curtain call, Mario returns.

**2 hours 41 minutes** · **32 places to jump in** · **Works offline on ArkOS**

[Install on a new card](docs/INSTALL.md) · [Find a scene or speech](docs/SCENES.md) · [Printable guide (PDF)](docs/Hamlet-NES-Live.pdf)

## Start watching

On the R36S, open **Ports → Hamlet NES Live**. If you see two Hamlet entries, choose the one ending in **Live**. The older **Hamlet NES** player has its own bookmark.

<p align="center">
  <img src="docs/screenshots/mario-opening.png" width="380" alt="Super Mario Bros. World 1-1 plays automatically at the start.">
  <img src="docs/screenshots/hamlet-title.png" width="380" alt="The Hamlet title card appears about a minute later, with Hamlet holding a skull.">
</p>

Mario moves on his own. Let him play for **about 59 seconds**, or press <kbd>R1</kbd> once to jump to the Hamlet title. The first spoken line, “Who’s there?”, comes about eight seconds after the title. Sound goes to the usual speaker or headphones.

## Hear “To be, or not to be”

1. Press <kbd>X</kbd> to open **Scenes & Lines**.
2. Use the D-pad to highlight **“To be, or not to be”** at **1:09:01**. The numbered row just above it starts the whole scene. The quoted row takes you straight to the speech.
3. Press <kbd>A</kbd> to play, or <kbd>B</kbd> to go back without moving your place.

<p align="center">
  <img src="docs/screenshots/scenes-and-lines.png" width="380" alt="Scenes and Lines with entry 14 of 32 highlighted, the quoted speech at 1:09:01.">
  <img src="docs/screenshots/soliloquy.png" width="380" alt="The stage during Hamlet’s soliloquy, with the speaker and dialogue below.">
</p>

**Menu shortcut** · Up and Down move one row. Left and Right or <kbd>L1</kbd> and <kbd>R1</kbd> move eight rows. [See all 32 entries with times](docs/SCENES.md).

## Save your place

Press <kbd>Start</kbd> to pause, then <kbd>B</kbd> to **save and exit**. Next time, press <kbd>Start</kbd> to resume at the time shown. Press <kbd>A</kbd> instead to watch the opening again.

<p align="center">
  <img src="docs/screenshots/paused.png" width="380" alt="Pause menu during Act III with B for Save and exit and Y for Restart play.">
  <img src="docs/screenshots/resume.png" width="380" alt="Welcome screen with A for the opening, Start to resume at 1:09:02, and B to exit.">
</p>

The welcome screen appears when you have a bookmark. On the first launch, the opening starts automatically.

## Controls at a glance

| To do this | Press |
| --- | --- |
| Pause or continue | <kbd>A</kbd> or <kbd>Start</kbd> |
| Go back or forward 15 seconds | D-pad Left or Right |
| Go to the previous or next scene | <kbd>L1</kbd> or <kbd>R1</kbd> |
| Browse scenes and speeches | <kbd>X</kbd> |
| Restart from the Mario opening | Pause, press <kbd>Y</kbd>, then <kbd>A</kbd> to play |
| Save and quit | Pause and press <kbd>B</kbd>, or hold <kbd>Select</kbd> and press <kbd>Start</kbd> |

## Setup and help

- **Installing for the first time?** [Start with the install guide](docs/INSTALL.md). You’ll need your own compatible *Super Mario Bros.* cartridge dump. The GitHub download contains the source and documentation.
- **Can’t see the port, hear the voices or find your save?** [Check these common fixes](docs/INSTALL.md#troubleshooting).
- **Building the player?** See the [Mac build instructions and hardware tests](live/BUILD.md) or the [earlier cached edition](CACHED.md).

<details>
<summary>How does the transition work?</summary>

The [original Hamlet NES production](https://github.com/hoodbroskillson/hamlet-nes) sends precisely timed inputs through two emulated controllers. The handheld reads those inputs and runs the cartridge continuously, from power-on through the final return to Mario.

The live port uses a separate [FCEUmm build](https://github.com/libretro/libretro-fceumm/tree/dac51b8e48afffb0532190972b94e4a5aea7d6f1) with a small [controller adapter](live/adapter.c). The emulator generates each picture and sends all sound, including the voices, through its NES audio unit. The controller file uses lossless compression. Playback needs no separate video or audio track.

The loader normalizes the cartridge header in memory. Your game file, stock RetroArch cores and game saves stay untouched. [Read the results of the full R36S replay check](live/BUILD.md#reference-run).

</details>

## Credits

**[@hoodbroskillson](https://github.com/hoodbroskillson) created [Hamlet on the NES](https://github.com/hoodbroskillson/hamlet-nes).** Their production stages all five acts of William Shakespeare’s *Hamlet* inside *Super Mario Bros.* The staging, cast assignments, dialogue timing and controller performance come from that project.

This R36S port adds live FCEUmm playback on ArkOS, the scene browser, handheld controls, bookmarks and replay checks. The voices were generated locally using the original production’s scripts.

- **Replay technology** · [Do the Mario ACE](https://github.com/hoodbroskillson/do-the-mario-ace) by hoodbroskillson and contributors, and RatNES by Mikola Lysenko. The [original production notes](https://github.com/hoodbroskillson/hamlet-nes/blob/main/NOTICE.md) also credit the Mario opening route.
- **Play and voices** · William Shakespeare, [Project Gutenberg edition 1524](https://www.gutenberg.org/ebooks/1524) and [Piper’s VCTK medium voice model](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_GB/vctk/medium).
- **Licenses** · [Do the Mario](Do-the-Mario-LICENSE.txt), [RatNES](RatNES-LICENSE.txt) and [FCEUmm](live/COPYING). The controller adapter is licensed under GPL-2.0-or-later.

Screenshots come from the live player on an R36S. *Super Mario Bros.* and its characters belong to Nintendo. This independent project includes no cartridge image, voice model, controller movie or emulator save states.
