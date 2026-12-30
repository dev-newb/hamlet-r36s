"""Load an existing local cartridge and the bundled RatNES adapter."""

import ctypes as c
import hashlib
from pathlib import Path

TARGET = "0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea"
HEADER = bytes.fromhex("4e45531a020101080000000002000001")
FRAMES = 3855
TITLE = 3519
RATE = 48000


def corrected(raw):
    if len(raw) != 40976 or raw[:4] != b"NES\x1a":
        raise ValueError("Expected a 40,976-byte NES cartridge")
    result = HEADER + raw[16:]
    if hashlib.sha256(result).hexdigest() != TARGET:
        raise ValueError("Wrong cartridge data for this replay")
    return result


class Replay:
    def __init__(self, directory):
        root = Path(directory).resolve()
        rom = corrected(
            Path((root / "cartridge.path").read_text().strip()).read_bytes()
        )
        pads = (root / "opening.pads").read_bytes()
        palette = (root / "opening.pal").read_bytes()
        if len(palette) != 128:
            raise ValueError("Invalid palette")
        self.lib = lib = c.CDLL(str(root / "libratnes.so"))
        p = c.c_void_p
        lib.replay_open.argtypes = [p, c.c_size_t, p, c.c_size_t, p]
        lib.replay_open.restype = p
        lib.replay_step.argtypes = [p, p, p, p]
        lib.replay_step.restype = c.c_int
        lib.replay_close.argtypes = [p]
        lib.replay_close.restype = None
        self.pixels = c.create_string_buffer(256 * 240 * 2)
        self.audio = c.create_string_buffer(4096)
        self.stats = (c.c_uint64 * 3)()
        self.ptr = lib.replay_open(rom, len(rom), pads, len(pads), palette)
        if not self.ptr:
            raise ValueError("Could not start RatNES")
        self.frame = 0

    def step(self):
        n = self.lib.replay_step(self.ptr, self.pixels, self.audio, self.stats)
        if n <= 0:
            raise RuntimeError("Replay failed at frame %d" % self.frame)
        self.frame += 1
        if self.frame == FRAMES and tuple(self.stats) != (114801468, 94528, 0x03F6):
            raise RuntimeError("Replay timing mismatch: %s" % list(self.stats))
        return n

    def close(self):
        if self.ptr:
            self.lib.replay_close(self.ptr)
            self.ptr = None
