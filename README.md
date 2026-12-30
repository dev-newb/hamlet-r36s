# Hamlet on the R36S

An offline ArkOS player for the five-act [Hamlet NES production](https://github.com/hoodbroskillson/hamlet-nes). The opening begins at power-on in Super Mario Bros. The game gives way to the title card about 58.55 seconds later. Dialogue and game audio go to the normal speaker or headphone output.

## Watch

Launch **Ports → Hamlet NES**. With a saved position, press **A** for the full opening or **Start** to continue. A new installation starts from power-on automatically.

| During playback | Action |
| --- | --- |
| A or Start | Pause or continue |
| X | Browse scenes and speeches. Use the D-pad to move, A to play, B to cancel |
| L1 or R1 | Previous or next chapter. R1 during gameplay jumps to the title |
| D-pad left or right | Seek 15 seconds |
| Y while paused | Rewind to power-on |
| B while paused, or Select + Start | Save and quit |

The opening follows a predetermined controller performance. The user can seek and pause it. Normal platform game controls are unavailable during the replay.

## How playback works

RatNES runs the local cartridge on the handheld during preparation. The loader replaces the 16-byte header in memory and checks the entire image against the digest required by the upstream build. The original file stays untouched. A local recording lets the single-threaded emulator run below real time during preparation while the player presents the performance at NTSC speed.

The RatNES adapter uses the upstream controller poll sequence and verifies its endpoint at 114,801,468 CPU cycles, 94,528 latches and program counter 03F6. The first 336 theatre frames overlap the replay. Each image is checked against the upstream stage renderer. The player switches at frame 3,855 to the matching point in the stage and Opus tracks. A single SDL audio queue clocks both sections. The rest of the play uses the theatre renderer with the new locally synthesized cast.

The repository contains source only. Keep cartridge images, model weights, controller streams, decoded audio, stage images, generated shows and console backups outside Git. No external game files are downloaded by these scripts.

## Build on a Mac

Tested with Python 3.12, FFmpeg with libopus, Rust 1.97.1 and an AArch64 ArkOS handheld with SDL2, SDL2_ttf, libopusfile, Python 3.7, GCC and binutils. The Mac builds a static library. The handheld links it against its own system libraries.

Use a local 40,976-byte World cartridge dump. The required SHA-256 after header normalization is `0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea`. Supply the [Gutenberg text](https://www.gutenberg.org/ebooks/1524) and [Piper model with adjacent configuration](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_GB/vctk/medium) specified in the upstream README. Run from the repository root with ROM, TEXT and VOICE set to absolute local paths. Use an empty output folder.

```bash
git clone https://github.com/hoodbroskillson/hamlet-nes ../hamlet-nes
git -C ../hamlet-nes checkout 6293c390599fb752d4073c7341762c5092714171
git clone https://github.com/hoodbroskillson/do-the-mario-ace ../engine
git -C ../engine checkout 9f9d7665a21d639234923f05fdd79da4c744ef5c
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
rustup target add aarch64-unknown-linux-gnu
./native/build.sh ../engine/vendor
.venv/bin/python -m unittest discover -s tests
.venv/bin/python production.py --rom "$ROM" --text "$TEXT" --voice "$VOICE" \
    --hamlet ../hamlet-nes --engine ../engine --out ../production
```

For an existing production with source.txt, show.json, jaw.bin and mix.s16, only the opening needs rebuilding. Run `.venv/bin/python build_opening.py ../hamlet-nes ../engine ../production "$ROM"` from this folder. This command writes to build/ in the current directory. The full production command writes those same files to ../production/build/ instead.

## Prepare on ArkOS

Use a new scratch directory on the handheld. Copy the following files into it, keeping the original game in its existing spot.

* All files inside player/, the two license notices, install.sh and native/link.sh
* build/libopening.a and the locally generated opening.pads, opening.pal and expected.video
* For a fresh install, place stage.bin, index.json and play.opus from the production's port/ folder into a subfolder named stage/

Create cartridge.path containing one line with the absolute path of the local cartridge. Run these commands inside the scratch directory.

```bash
bash link.sh
python3 -B prepare.py .
bash install.sh
```

Preparation takes several minutes. The installer preserves an existing theatre, launcher and bookmark, and makes a backup of the previous player on upgrade. Refresh EmulationStation on a fresh install. Check /tmp/hamlet-nes.log if launching fails. The original stage-only player remains available as player-v1.py after upgrading. The new player also accepts --stage-only. Old bookmarks remain in position, and new bookmarks go to position-v2.

## Credits

See the upstream [production notes](https://github.com/hoodbroskillson/hamlet-nes/blob/main/NOTICE.md), [Do the Mario license](Do-the-Mario-LICENSE.txt) and [RatNES license](RatNES-LICENSE.txt). This project is independent of Nintendo and does not grant rights to redistribute upstream assets or private production files.

## Verification

Run the host-side unit tests with `python3 -m unittest discover -s tests`. The scripts under tests/ that use SDL run on the handheld. Use a scratch copy of the port for playback.py with a nonzero legacy position, no position-v2 file, and an empty marker file named scratch-test. It checks the resume and restart actions using simulated button presses.

For a playback check, run `python3 -B /path/to/tests/handoff.py --full` from the installed hamlet-nes directory with the display free. This plays from power-on through the first spoken lines, checks the audio queue and timing, and leaves bookmarks untouched. Omit --full to start five seconds before the title.

The reference R36S completed preparation in about five minutes. It generated 2,459 distinct image updates over the first 3,855 frames. All 336 frames shared between the emulator and the theatre matched. Expect about 20 MiB of extra storage for the opening in addition to the theatre files.

### Timing on the handheld

SDL exposes queued samples in blocks. During the opening, the player uses a monotonic clock between audio updates to avoid stepping through scrolling scenes at the coarser audio buffer rate. A seek, pause or discrepancy greater than 40 ms reanchors the clock. The stage uses the ordinary queue position after the overlapping title sequence.

For an existing installation, the player reads the original bookmark as a stage-relative position and shifts it forward by the opening duration. Selecting Start continues the same passage even though the displayed time increases. The old bookmark and original cartridge file are preserved.
