"""Private R36S production. Use the project's theatre and sampling code directly."""

import json, os, zlib, time
from pathlib import Path
import numpy as np
from play import FPS
from capture import pal
from functools import lru_cache
from collections import deque
from concurrent.futures import ThreadPoolExecutor

out = Path("port")
out.mkdir(exist_ok=True)
if "HAMLET_ROM" not in os.environ:
    raise SystemExit("Set HAMLET_ROM to your local cartridge image")
from art import cues, F, chaps, sample, speech
from theatre import frame

r, g, b = pal.astype(np.uint16).T
colors = (((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)).astype("<u2")


@lru_cache(maxsize=256)
def pixels(n, o):
    return colors[sample(np.frombuffer(n, "u1").reshape(32, 32), o)].tobytes()


start = time.time()
groups = []
ticks = []
frames = []
prev = None


pending = deque()


def write_one(f):
    frames_at, crc, result = pending.popleft()
    coded = result.result()
    groups.append([f.tell(), len(coded), frames_at, crc])
    f.write(coded)


def flush(f):
    # Key image followed by XOR deltas. This keeps a whole play small on SD.
    raw = frames[0] + b"".join(
        np.bitwise_xor(np.frombuffer(a, "u1"), np.frombuffer(b, "u1")).tobytes()
        for a, b in zip(frames, frames[1:])
    )
    pending.append((ticks.copy(), zlib.crc32(raw), pool.submit(zlib.compress, raw, 4)))
    if len(pending) >= 10:
        write_one(f)
    frames.clear()
    ticks.clear()


with ThreadPoolExecutor(3) as pool, (out / "stage.bin").open("wb") as f:
    for j, q in enumerate(cues):
        for t in range(0, q.hold, 6):
            n, o = frame(q, t)
            key = (n.tobytes(), o)
            if key == prev:
                continue
            prev = key
            img = pixels(*key)
            if len(ticks) >= 16:
                flush(f)
            frames.append(img)
            ticks.append(q.start + t)
        if j % 250 == 0:
            print(
                j,
                q.start,
                round(f.tell() / 1e6, 2),
                round(time.time() - start, 2),
                flush=True,
            )
    if ticks:
        flush(f)
    while pending:
        write_one(f)
highlights = {
    295: "To thine own self be true",
    383: "Something is rotten",
    692: "Words, words, words",
    957: "To be, or not to be",
    987: "Get thee to a nunnery",
    1350: "A rat?",
    1984: "Alas, poor Yorick",
    2292: "The rest is silence",
}
lines = [[k - 6, highlights[j]] for k, j, _ in speech if j in highlights]
(out / "index.json").write_text(
    json.dumps(
        dict(
            fps=FPS,
            frames=F,
            groups=groups,
            chapters=chaps,
            highlights=lines,
            first=speech[0][0],
        ),
        separators=(",", ":"),
    )
)
print("stage", F, F / FPS, len(groups), len(speech), len(chaps), pixels.cache_info())
