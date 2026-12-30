"""Optional diagnostics. No bookmarks, captured video or recorded audio are written."""

import argparse
import ctypes as c
import json
from pathlib import Path
import time
import zlib

from emulator import Console
from transport import Timeline, cartridge


def verify(root, mode, rom=None, library=None):
    info = json.loads((root / "live.json").read_text())
    if rom is None:
        rom = cartridge(root)
    machine = Console(root, rom, library)
    timeline = Timeline(root, info, machine)
    start = time.monotonic()
    count = 0
    try:
        for i, row in enumerate(timeline.keys):
            if not i or mode != "continuous":
                timeline.jump(row[0])
            if [timeline.clock] + list(machine.stats) != row[:4]:
                raise RuntimeError("Timing mismatch at %d" % row[1])
            crc = 0
            if mode == "quick":
                end = row[1] + 1
            elif i + 1 == len(timeline.keys):
                end = info["end"][0]
            else:
                end = timeline.keys[i + 1][1]
            while machine.stats[0] < end:
                before = machine.stats[2]
                timeline.step(audit=True)
                values = machine.dac.raw[:machine.stats[2] - before]
                crc = zlib.crc32(values, zlib.crc32(machine.screen.raw, crc))
                count += 1
            if crc != row[6 if mode == "quick" else 7]:
                raise RuntimeError("Video or DAC mismatch from frame %d" % row[1])
            if i and i % 200 == 0:
                print(i, "verified blocks", count, "frames", round(time.monotonic() - start, 1), "s", flush=True)
        print("PASS", mode, len(timeline.keys), "blocks", count, "frames",
              round(time.monotonic() - start, 2), "s", flush=True)
    finally:
        machine.close()
        timeline.states.close()


def test_player(v, a, menu, info, physical):
    print("Duration", a.total / 48000, "seconds. Menu items", len(menu), flush=True)
    title = info["clocks"]["0"]
    first = info["clocks"][str(info["first"])]
    if not physical:
        v.welcome(first)
        for i, (p, label, line) in enumerate(menu):
            v.browse(i)
            a.seek(p)
            assert a.pos() == p and a.pending
            v.draw(p, a.total, True, True)
        for p in [0, title - 1, title, first + 720000, first - 720000, a.total - 1]:
            a.seek(p)
            assert a.pos() == p and a.pending
            v.draw(p, a.total, False, True)
        assert a.eof
        print("Passed menu, exact seeking, pause overlay and end position", flush=True)

    def play(start, end):
        a.seek(start)
        v.draw(start, a.total, False, True)
        initial = a.m.stats[0]
        shown = a.presented
        skipped = a.skipped
        before = time.monotonic()
        a.pause(False)
        last = start
        event = (c.c_uint32 * 16)()
        while last < end:
            while a.sdl.SDL_PollEvent(event):
                if event[0] == 0x100:
                    raise RuntimeError("Display closed during test")
            a.fill()
            pos = a.display_pos()
            v.draw(pos, a.total, False)
            for mark in (title, first):
                if last < mark <= pos:
                    print("Crossed", mark, "at", pos, "emulator", list(a.m.stats), flush=True)
            last = pos
            time.sleep(0.0015)
        a.pause(True)
        wall = time.monotonic() - before
        delta = (last - start) / 48000
        print("Audio", round(delta, 3), "s, wall", round(wall, 3), "s,",
              a.m.stats[0] - initial, "emulated,", a.presented - shown, "changed pictures shown,",
              a.skipped - skipped, "late,", a.underruns, "underruns", flush=True)
        paused = a.pos()
        time.sleep(0.15)
        assert paused == a.pos()
        assert abs(wall - delta) < 0.45 and not a.underruns

    if physical:
        play(0, first + 5 * 48000)
        act3 = info["clocks"][str(info["highlights"][3][0])]
        play(act3, act3 + 4 * 48000)
        play(a.total - 3 * 48000, a.total)
        assert a.eof
    else:
        play(first, first + 3 * 48000)
    print("SDL playback PASS", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["quick", "continuous", "restore"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--library", type=Path)
    parser.add_argument("--rom", type=Path)
    args = parser.parse_args()
    if args.rom:
        from opening import corrected

        rom = corrected(args.rom.read_bytes())
    else:
        rom = None
    verify(args.root, args.mode, rom, args.library.resolve() if args.library else None)
