# Build Hamlet NES Live

Original NES production by **[@hoodbroskillson](https://github.com/hoodbroskillson)** · [Hamlet on the NES](https://github.com/hoodbroskillson/hamlet-nes)

[← Player guide](../README.md) · [Install a package you already have](../docs/INSTALL.md) · [Scene list](../docs/SCENES.md)

Use this page to make a new **Hamlet NES Live** package. If you already have a working card or a private build, you can [copy it to a card](../docs/INSTALL.md#copy-the-two-items) without building anything.

## Before you start

- **Mac** · The tested build uses Apple silicon, Python 3.12, the Xcode command line tools, Git and GNU Make. The steps below install Zig 0.14.1 in the project’s Python environment.
- **R36S** · The target is 64-bit ArkOS with Python 3.7 or later, SDL2 with KMSDRM and ALSA support, SDL2_ttf and DejaVu Sans Bold.
- **Storage** · Allow several GB on the Mac for the cast, compiler and temporary checks. The installed player uses about 134 MiB. The Terminal installation also needs room for a temporary copy.
- **Game** · Supply your own 40,976-byte *Super Mario Bros. (World)* NES cartridge dump. Both the Mac and the R36S need access to the same game data.

## Prepare local inputs

Open Terminal in the top folder of this repository, next to `production.py`. Use a workspace path without spaces. Run the steps in the same Terminal window. **Replace these example paths** with the locations of your files. The first three paths are on the Mac. The last one is the location on the R36S. Keep the quotation marks if your game filename contains spaces.

```bash
export ROM="$HOME/HamletInputs/My Game.nes"
export TEXT="$HOME/HamletInputs/hamlet.txt"
export VOICE="$HOME/HamletInputs/en_GB-vctk-medium.onnx"
export DEVICE_ROM="/roms/nes/My Game.nes"
```

Use the [Gutenberg text](https://www.gutenberg.org/ebooks/1524) and [Piper VCTK medium voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_GB/vctk/medium) specified by the [original production](https://github.com/hoodbroskillson/hamlet-nes). Keep the adjacent `.onnx.json` configuration beside the `.onnx` file. If you have already generated a cast, you can omit `TEXT` and `VOICE` and skip the cast step below.

### Get the tools

The following commands put the two upstream projects beside this repository and create a local Python environment. Use a fresh workspace or reuse copies at the revisions shown.

```bash
git clone https://github.com/hoodbroskillson/hamlet-nes ../hamlet-nes
git -C ../hamlet-nes checkout 6293c390599fb752d4073c7341762c5092714171
git clone https://github.com/hoodbroskillson/do-the-mario-ace ../engine
git -C ../engine checkout 9f9d7665a21d639234923f05fdd79da4c744ef5c
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt ziglang==0.14.1
.venv/bin/python -m unittest discover -s tests
```

### Check the game before building the cast

```bash
.venv/bin/python - "$ROM" <<'PYTHON'
from pathlib import Path
import sys
from player.opening import corrected
corrected(Path(sys.argv[1]).read_bytes())
print("Compatible cartridge")
PYTHON
```

Look for **Compatible cartridge**. If the check fails, verify that you selected an unzipped `.nes` file and the correct edition. The check normalizes the header in memory and leaves the file alone. The expected SHA-256 after normalization is `0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea`.

### Generate the cast once

Use an empty output directory. If you already have `source.txt`, `show.json`, `jaw.bin` and `mix.s16`, skip this step and use their folder in place of `../production` in later commands.

```bash
.venv/bin/python production.py --cast-only --rom "$ROM" --text "$TEXT" \
    --voice "$VOICE" --hamlet ../hamlet-nes --engine ../engine --out ../production
```

The live build uses the cast mix to compile the original movie inputs. It skips the cached edition's Opus encoder, stage recording and RatNES build.

## Compile the emulator and private package

The script fetches FCEUmm at revision `dac51b8e48afffb0532190972b94e4a5aea7d6f1`. It builds an unmodified core with a small external frontend, once for verification on the Mac and once for ArkOS. Use a scratch path without spaces. Keep the same FCEUmm revision, controller adapter and production together, since checkpoints depend on their exact layout and timing.

```bash
export OUT="$PWD/build/live"
export ZIG="$PWD/.venv/lib/python3.12/site-packages/ziglang/zig"
live/build_core.sh "$OUT"
DYLD_LIBRARY_PATH="$OUT/fceumm" .venv/bin/python -B live/build_movie.py \
    --hamlet ../hamlet-nes --engine ../engine --production ../production \
    --rom "$ROM" --device-path "$DEVICE_ROM" --out "$OUT"
```

The build compares the theatre picture on **every** frame with the upstream renderer. It also compares all theatre direct-load writes to the reference audio data. A timing mismatch aborts the build. FCEUmm presents a frame one tick after the reference renderer, which puts the title at zero-based frame 3,520. The full performance starts at frame 0.

The private package is in `$OUT/port`. To verify its checksums on the Mac, run `(cd "$OUT/port" && shasum -a 256 -c SHA256SUMS)`. Its controller movie contains the stage and voice data, and its checkpoint file contains emulator memory. Keep the entire package private. The program only reads the normalized cartridge while it is running. It does not require a second game file on the SD card.

## Install

For a card reader, follow the [illustrated installation guide](../docs/INSTALL.md#prepare-the-two-items).

For a Terminal installation, copy the contents of `$OUT/port/` to a new private scratch directory on ArkOS, outside the Ports menu. From that directory on the handheld, run the following.

```bash
bash install_live.sh
```

This checks the package, validates the local cartridge, stages the files in `/roms/ports/hamlet-live` and adds `/roms/ports/Hamlet NES Live.sh`. It leaves existing ports in place and stops if a live installation already exists. Refresh EmulationStation after installation. The program writes its own `position-live` bookmark. For troubleshooting see `/tmp/hamlet-live.log`. To uninstall, first quit playback, then remove just the live launcher and its live directory. Copy the bookmark elsewhere first if you want to keep it.

## Check the build

For a host check that restores each state and plays to the next one, run the following from the repository root.

```bash
DYLD_LIBRARY_PATH="$OUT/fceumm" PYTHONPATH="$PWD/player" \
    .venv/bin/python -B live/check_live.py restore --root "$OUT/port" \
    --rom "$ROM" --library "$OUT/host.dylib"
```

To compare eight seconds of stereo speech at the beginning of each act with the local cast, run this optional test. It reports the magnitude of normalized correlation after allowing for audio filter delay and inversion, plus the peak level. It writes no recordings.

```bash
DYLD_LIBRARY_PATH="$OUT/fceumm" .venv/bin/python -B tests/live_dialogue.py \
    "$OUT/port" ../production "$ROM" "$OUT/host.dylib"
```

On ArkOS, run the following from the installed live directory. The first command verifies transfers. The other checks run without opening the screen or speakers.

```bash
sha256sum -c SHA256SUMS
python3 -B check_live.py quick
python3 -B check_live.py continuous
```

The quick check compares the first picture and direct-load writes after every restore. The continuous check runs the emulator without jumps from power-on to the last controller packet. It checks the exact sample position and controller counters at each boundary, and a rolling CRC of the palette indices and sound writes in each interval. The continuous run is CPU-intensive. Connect power for a long test.

For an SDL test with the display available, use `bash '../Hamlet NES Live.sh' --check-display` from the installed directory. This plays the opening through the first lines, an Act III excerpt and the final seconds. `--check` tests every menu item and plays a short excerpt. Both checks print results to the normal port log without changing bookmarks. The separate `tests/live_buttons.py` exercises button events using a scratch copy of the package containing an empty `scratch-test` marker and no bookmark.

## Reference run

| Measurement | Result |
| --- | ---: |
| Total emulated frames | 581,758 |
| Theatre frames compared with the stage renderer | 576,893 |
| Theatre direct-load writes compared | 204,525,764 |
| Controller latch pairs | 150,734,096 |
| Maximum controller latches in one frame | 262 |
| Stereo audio frames at 48 kHz | 464,641,241 |
| Verified seek points | 3,264 |
| Scene and line menu entries | 32 |

The reference R36S also completed an uninterrupted headless run from power-on to the final input. All 581,758 frames passed across 3,264 intervals in 3,189.08 seconds of accelerated execution. Every interval matched the host run's picture and sound-write CRC, exact audio sample clock and controller counters. The host verification separately reproduced all 581,758 frames by restoring each checkpoint in turn. The full on-device test ran without opening the display or speakers.

On the reference R36S the first 72.094 seconds of audio played in 72.136 seconds of wall time. The display test counted 4,333 new emulated frames, 2,498 changed pictures, zero late changes and zero empty audio queues in that window. The rest of the frames repeat an unchanged picture. The Act III and ending checks also had zero late changes and zero audio underruns. The audio device was routed to the normal speaker and headphone path. In the host audio comparison, each of the five excerpts had identical left and right samples, with absolute correlation from 0.9859 to 0.9928 and a maximum measured offset of 1.375 ms against the cast mix. These figures measure the digital output and timing.
