"""Run the whole movie, verify the theatre and create private seek points."""

import argparse
from pathlib import Path
import json
import struct
import sys
import time
import zlib

from emulator import Console, TITLE_FRAME

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chapters import scene_index
from player.opening import corrected


def next_frame(f):
    row = f.read(8)
    if not row:
        return None, None
    frame, size = struct.unpack("<II", row)
    # The reference writes at vblank. FCEUmm presents that picture one tick later.
    return frame + 1, zlib.decompress(f.read(size))


def build(rom, source, timeline, dest, library):
    info = scene_index(timeline)
    frames = int((source / "length.txt").read_text())
    if frames != info["frames"]:
        raise ValueError("Mismatched production and scene list")
    last = TITLE_FRAME + frames
    info["chapters"].append([frames, "Return to Mario"])
    marks = {TITLE_FRAME, last, TITLE_FRAME + info["first"]}
    for rel, _ in info["chapters"] + info["highlights"]:
        marks.add(TITLE_FRAME + rel)
    keys = []
    m = Console(dest, corrected(rom.read_bytes()), library.resolve())
    start = time.monotonic()
    clock = 0
    dsize = (source / "dac.bin").stat().st_size
    crc = 0
    max_polls = 0
    try:
        with (
            (source / "expected.video").open("rb") as video,
            (source / "dac.bin").open("rb") as sound,
            (dest / "states.bin").open("wb") as states,
        ):
            change, image = next_frame(video)
            if change != TITLE_FRAME:
                raise ValueError("Missing opening title")
            ref = None
            while m.stats[1] < m.inputs.length:
                frame, poll, dacs = m.stats
                if frame > last + 6000:
                    raise RuntimeError("Unexpected length of closing gameplay")
                if frame in marks or frame % 180 == 0:
                    if keys:
                        keys[-1].append(crc)
                    crc = 0
                    buf = zlib.compress(m.save(), 2)
                    keys.append([clock, frame, poll, dacs, states.tell(), len(buf)])
                    states.write(buf)
                n = m.step(verify=True)
                max_polls = max(max_polls, m.stats[1] - poll)
                pixels = m.screen.raw
                if change == frame:
                    ref = image
                    change, image = next_frame(video)
                if TITLE_FRAME <= frame < last and pixels != ref:
                    raise ValueError("Picture differs at %d" % frame)
                written = m.stats[2] - dacs
                values = m.dac.raw[:written]
                count = min(written, max(0, dsize - dacs))
                if count and values[:count] != sound.read(count):
                    raise ValueError("DAC differs at frame %d" % frame)
                crc = zlib.crc32(values, zlib.crc32(pixels, crc))
                if len(keys[-1]) == 6:
                    keys[-1].append(crc)
                clock += n
                if frame % 50000 == 0:
                    print(
                        frame,
                        poll,
                        dacs,
                        round(time.monotonic() - start, 2),
                        flush=True,
                    )
            if change is not None or sound.tell() != dsize or max_polls > 1024:
                raise RuntimeError("Incomplete verification")
            keys[-1].append(crc)
        points = {row[1]: row[0] for row in keys}
        info.update(
            total=clock,
            clocks={str(k - TITLE_FRAME): points[k] for k in marks},
            end=list(m.stats),
            checkpoints=keys,
            title=TITLE_FRAME,
            writes=dsize,
            state_size=m.size,
            format=1,
        )
        (dest / "live.json").write_text(json.dumps(info, separators=(",", ":")))
        print("Verified", frames, "theatre frames and", dsize, "DAC writes")
        print(
            "Final",
            list(m.stats),
            clock,
            "samples",
            len(keys),
            "checkpoints",
            max_polls,
            "max polls/frame",
            round(time.monotonic() - start, 2),
            "s",
        )
    finally:
        m.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("rom", "source", "timeline", "dest", "library"):
        parser.add_argument(name, type=Path)
    build(**vars(parser.parse_args()))
