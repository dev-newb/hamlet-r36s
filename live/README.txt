Hamlet NES Live  /  ArkOS
========================

Original NES production by hoodbroskillson
Hamlet on the NES    https://github.com/hoodbroskillson/hamlet-nes
Based on William Shakespeare's Hamlet.

This R36S port plays the entire production live in FCEUmm on ArkOS.
The opening is a scripted controller performance. Both controller ports
supply movie inputs. The NES audio unit feeds SDL and normal ArkOS audio.
Keep the cartridge in the location listed in cartridge.path.

First launch starts at power-on. If there is a bookmark, choose A to
start at power-on or Start to continue.

A / Start     Pause or continue
X             Scenes and lines. D-pad to browse, A to choose, B to return.
L1 / R1       Previous or next chapter. R1 from the opening goes to Hamlet.
Left / Right  Seek 15 seconds
Y on pause    Back to power-on
B on pause    Save and quit
Select+Start  Save and quit

Bookmarks are saved separately from Hamlet NES. Live requires no network.
No stock RetroArch files are replaced. The theatre, cartridge, controller
movie and states are private production data. Do not redistribute them.

FCEUmm source https://github.com/libretro/libretro-fceumm
Revision dac51b8e48afffb0532190972b94e4a5aea7d6f1, GPL version 2
See FCEUmm-LICENSE.txt and the live/ folder of the companion source repo.
Production notes and credits are in NOTICE.md.
