"""Measure the live stereo speech against local cast takes, without recording output."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np

repo = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(repo / "live"), str(repo / "player")]
from emulator import Console
from opening import corrected
from transport import Timeline


def compare(x, y):
    """Allow for the emulated audio filters' delay and polarity."""
    x = x.astype(float)
    y = y.astype(float)
    x -= x.mean()
    y -= y.mean()
    scale = np.linalg.norm(x) * np.linalg.norm(y)
    if not scale:
        raise ValueError("No signal in the reference or emulator output")
    n = 1 << (len(x) * 2 - 1).bit_length()
    correlation = np.fft.irfft(np.fft.rfft(y, n) * np.fft.rfft(x, n).conj(), n) / scale
    # Restrict the search to 10 milliseconds either side of the cue.
    delay = np.arange(-240, 241)
    lag = delay[np.argmax(abs(correlation[delay]))]
    return abs(correlation[lag]), lag / 24.0


def check(root, production, rom, library):
    info = json.loads((root / "live.json").read_text())
    _, lines, _, chapters = json.loads((production / "show.json").read_text())
    reference = np.memmap(production / "mix.s16", mode="r", dtype="<i2")
    machine = Console(root, corrected(rom.read_bytes()), library.resolve())
    timeline = Timeline(root, info, machine)
    try:
        for act in range(1, 6):
            begin = next(k for k, label in chapters if label.startswith("%d.1 " % act))
            line = next(k for k, _, _ in lines if k >= begin)
            sample = round(line * 24000 / info["fps"])
            x = reference[sample : sample + 8 * 24000]
            start = info["clocks"]["0"] + sample * 2
            timeline.jump(start)
            chunks = []
            while timeline.clock < start + len(x) * 2:
                before = timeline.clock
                n = timeline.step()
                if timeline.clock > start:
                    chunks.append(machine.audio.raw[4 * max(0, start - before) : 4 * n])
            stereo = np.frombuffer(b"".join(chunks), "<i2").reshape(-1, 2)
            if not np.array_equal(stereo[:, 0], stereo[:, 1]):
                raise ValueError("Unexpected difference between left and right")
            score, lag = compare(x, stereo[::2, 0][: len(x)])
            peak = abs(stereo.astype(np.int32)).max()
            print("Act %d  |r| %.4f  lag %.3f ms  peak %d" % (act, score, lag, peak))
            if score < 0.90 or peak >= 32767:
                raise ValueError("Check the audio route for act %d" % act)
    finally:
        machine.close()
        timeline.states.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("root", "production", "rom", "library"):
        p.add_argument(field, type=Path)
    check(**vars(p.parse_args()))
