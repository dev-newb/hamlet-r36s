"""Verify every stage block and both sides of every audio cue."""

from pathlib import Path
import hashlib, json, subprocess, zlib
import numpy as np

d = Path("port")
info = json.loads((d / "index.json").read_text())
cues, speech, effects, chapters = json.loads(Path("show.json").read_text())
fps = info["fps"]
assert len(speech) == 2050 and info["chapters"] == chapters and len(chapters) == 21
assert set(q["act"] for q in cues) == set(range(1, 6))
assert info["frames"] == cues[-1]["start"] + cues[-1]["hold"]
last = -1
n = 0
with open(d / "stage.bin", "rb") as src:
    for offset, size, ticks, crc in info["groups"]:
        assert offset == src.tell() and ticks[0] > last and ticks == sorted(set(ticks))
        data = zlib.decompress(src.read(size))
        assert zlib.crc32(data) == crc and len(data) == len(ticks) * 122880
        last = ticks[-1]
        n += len(ticks)
    assert src.read() == b""
print("Frame changes", n, "runtime", info["frames"] / fps, "seconds")
pcm = np.memmap("mix.s16", mode="r", dtype="<i2")
assert len(pcm) == round((info["frames"] + 6) * 24000 / fps)
assert all(
    np.max(np.abs(pcm[round(k * 24000 / fps) : round((k + 24) * 24000 / fps)])) > 50
    for k, j, w in speech
)
dec = subprocess.Popen(
    [
        "ffmpeg",
        "-loglevel",
        "error",
        "-xerror",
        "-i",
        str(d / "play.opus"),
        "-ar",
        "24000",
        "-ac",
        "1",
        "-f",
        "s16le",
        "pipe:1",
    ],
    stdout=subprocess.PIPE,
)
pos = 0
err = []
while block := dec.stdout.read(480000):
    y = np.frombuffer(block, "<i2").astype("f")
    x = pcm[pos : pos + len(y)].astype("f")
    assert len(y) == len(x)
    rms = np.sqrt(np.mean(x * x))
    if rms > 100:
        corr = (x * y).mean() / (rms * np.sqrt((y * y).mean()))
        err.append(corr)
    pos += len(y)
assert dec.wait() == 0 and pos == len(pcm)
assert min(err) > 0.65
print(
    "Verified audio samples",
    pos,
    "minimum 10s correlation",
    min(err),
    "takes",
    len(speech),
)
with open("SHA256SUMS", "w") as f:
    for path in sorted(d.iterdir()):
        if path.is_file():
            print(
                hashlib.file_digest(path.open("rb"), "sha256").hexdigest(),
                path.name,
                sep="  ",
                file=f,
            )
