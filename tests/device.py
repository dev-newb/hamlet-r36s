"""Run on the handheld with the private build. Compare every emulator title frame."""

import time, struct, zlib, sys
from pathlib import Path

sys.path.insert(0, ".")
from opening import Replay, TITLE, FRAMES

r = Replay(".")
start = time.monotonic()
expected = {}
with open("expected.video", "rb") as f:
    palette = Path("opening.pal").read_bytes()
    entries = [palette[i : i + 2] for i in range(0, len(palette), 2)]
    while True:
        header = f.read(8)
        if not header:
            break
        k, n = struct.unpack("<II", header)
        expected[k] = b"".join(entries[v] for v in zlib.decompress(f.read(n)))
diff = []
for i in range(FRAMES):
    n = r.step()
    if i >= TITLE:
        if i in expected:
            goal = expected[i]
        if r.pixels.raw != goal:
            diff.append(i)
    if i % 500 == 0 or i == FRAMES - 1:
        print(i, list(r.stats), round(time.monotonic() - start, 2), flush=True)
print("Nonmatching theatre frames", len(diff), diff[:12])
r.close()
assert not diff
