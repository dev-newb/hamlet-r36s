# Hamlet on the R36S

**Ports → Hamlet NES Live** runs the [five-act Hamlet NES performance](https://github.com/hoodbroskillson/hamlet-nes) in FCEUmm on ArkOS. Start at power-on, watch the Super Mario Bros. opening give way to Hamlet, then see the game return after the curtain call. The whole performance runs offline.

A new installation starts automatically. If you have a bookmark, press **A** to begin again or **Start** to resume. The original **Hamlet NES** port and its bookmark are independent.

| During playback | Action |
| --- | --- |
| A or Start | Pause or continue |
| X | Browse scenes and speeches. Use the D-pad to move, A to play, B to cancel |
| L1 or R1 | Previous or next chapter. R1 during gameplay jumps to the title |
| D-pad left or right | Seek 15 seconds |
| Y while paused | Rewind to power-on |
| B while paused, or Select + Start | Save and quit |

The opening follows a predetermined controller performance. The user can seek and pause it. Normal platform game controls are unavailable during the replay.

## What runs on the console

A dedicated build of [FCEUmm](https://github.com/libretro/libretro-fceumm/tree/dac51b8e48afffb0532190972b94e4a5aea7d6f1) runs the local cartridge for the entire performance. The normal RetroArch cores, settings, saves and cartridge stay untouched. The loader checks the game data and normalizes only the 16-byte header in memory.

The production uses two controllers as a data source. Ordinary frontend input sampling cannot supply the hundreds of different controller readings required within one frame. A small [controller adapter](live/adapter.c) supplies a fresh pair on each strobe. All sound, including speech, goes through the emulated NES audio unit, SDL and the normal ArkOS speaker or headphone route. The console uses lossless zlib blocks for the controller movie. It has no separate audio track or prerecorded video to switch to.

For seeking, the player restores the nearest earlier emulator state, including the controller positions, then runs forward to the selected audio sample. Starting at power-on needs no state restore. The live player checks timing and controller counts throughout playback and keeps a short queue of pictures tied to the sound clock.

## Build and verify

* [Build and install Hamlet NES Live](live/BUILD.md) from local inputs. This includes the full replay checks.
* [Build the earlier cached edition](CACHED.md) for the separate **Hamlet NES** entry.

The reference production runs for 2 hours, 41 minutes and 20 seconds. The title appears at 58.57 seconds and the first line begins at 1 minute, 7.09 seconds. Regenerating the cast can change the later times. Use **X** to find a particular scene or line.

## Sources and credits

This repository contains source only. Keep cartridge images, generated input movies, emulator states, production text, voice models, audio, video and local device paths out of Git. The scripts use a locally supplied cartridge.

See the original [production notes](https://github.com/hoodbroskillson/hamlet-nes/blob/main/NOTICE.md), [Do the Mario license](Do-the-Mario-LICENSE.txt), [RatNES license](RatNES-LICENSE.txt) and [FCEUmm license](live/COPYING). The FCEUmm adapter is licensed under GPL-2.0-or-later. This independent project has no affiliation with Nintendo.
