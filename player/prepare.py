"""Run RatNES on the user's handheld once, then verify the transition."""

from pathlib import Path
from opening import Replay, TITLE, FRAMES
import json, struct, sys, time, zlib


def reference(root):
    palette = (root / "opening.pal").read_bytes()
    entries = [palette[i : i + 2] for i in range(0, len(palette), 2)]
    with open(root / "expected.video", "rb") as f:
        while True:
            head = f.read(8)
            if not head:
                break
            k, size = struct.unpack("<II", head)
            yield k, b"".join(entries[v] for v in zlib.decompress(f.read(size)))


def main():
    root = Path(__file__).resolve().parent
    dest = Path(sys.argv[1]).resolve()
    dest.mkdir(exist_ok=True)
    r = Replay(root)
    expected = dict(reference(root))
    last = None
    frames = []
    total = 0
    mismatches = []
    start = time.monotonic()
    rgb = dest / "boot.rgb.tmp"
    pcm = dest / "boot.pcm.tmp"
    with rgb.open("wb") as video, pcm.open("wb") as audio:
        for i in range(FRAMES):
            n = r.step()
            img = r.pixels.raw
            if i in expected:
                goal = expected[i]
            if i >= TITLE and img != goal:
                mismatches.append(i)
            if img != last:
                data = zlib.compress(img, 1)
                frames.append([total, video.tell(), len(data)])
                video.write(data)
                last = img
            audio.write(r.audio.raw[: 4 * n])
            total += n
            if i % 250 == 0 or i == FRAMES - 1:
                print(
                    i,
                    list(r.stats),
                    total,
                    round(time.monotonic() - start, 2),
                    flush=True,
                )
    r.close()
    print("Nonmatching title frames:", len(mismatches), mismatches[:15], flush=True)
    if mismatches:
        raise ValueError("Title does not match this production")
    info = dict(frames=frames, total=total, overlap=FRAMES - TITLE, stats=list(r.stats))
    (dest / "boot.json.tmp").write_text(json.dumps(info, separators=(",", ":")))
    for name in ("boot.rgb", "boot.pcm", "boot.json"):
        (dest / (name + ".tmp")).replace(dest / name)


if __name__ == "__main__":
    main()
