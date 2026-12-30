"""Store the original two-byte latch pairs in independently seekable zlib blocks."""

from collections import deque
import concurrent.futures
from pathlib import Path
import struct
import sys
import zlib

PAIRS = 32768


def pack(source, dest):
    n = source.stat().st_size
    if n == 0 or n % 2:
        raise ValueError("Expected complete controller pairs")
    blocks = (n + PAIRS * 2 - 1) // (PAIRS * 2)
    with source.open("rb") as src, dest.open("wb") as out:
        out.write(struct.pack("<4sII", b"HLP1", n // 2, PAIRS))
        out.seek((blocks + 1) * 4, 1)
        offsets = [out.tell()]
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            # Limit pending data on older Python versions where map is eager.
            pending = deque()
            while True:
                data = src.read(PAIRS * 2)
                if data:
                    pending.append(pool.submit(zlib.compress, data))
                    if len(pending) < 12:
                        continue
                elif not pending:
                    break
                out.write(pending.popleft().result())
                offsets.append(out.tell())
        if len(offsets) != blocks + 1:
            raise IOError("Movie length changed while packing")
        out.seek(12)
        out.write(struct.pack("<%dI" % len(offsets), *offsets))
    print(n // 2, "controller polls in", dest.stat().st_size, "bytes")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: pack_inputs.py Hamlet.pads inputs.bin")
    pack(Path(sys.argv[1]), Path(sys.argv[2]))
