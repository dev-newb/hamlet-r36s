"""One FCEUmm instance and its block-indexed movie controllers. Python 3.7+."""

import ctypes as c
from pathlib import Path
import struct
import zlib

PIXELS = 256 * 240
AUDIO = 1024
TITLE_POLL = 6743
TITLE_FRAME = 3520


class Inputs:
    def __init__(self, path):
        self.f = path.open("rb")
        magic, self.length, self.block = struct.unpack("<4sII", self.f.read(12))
        if magic != b"HLP1" or self.block != 32768 or not self.length:
            raise ValueError("Bad input movie header")
        count = (self.length + self.block - 1) // self.block + 1
        self.offsets = struct.unpack("<%dI" % count, self.f.read(count * 4))
        if (self.offsets[0] != self.f.tell() or
                self.offsets[-1] != path.stat().st_size or
                any(a >= b for a, b in zip(self.offsets, self.offsets[1:]))):
            raise ValueError("Incomplete input movie")
        self.begin = self.end = 0
        self.buf = b""

    def read(self, i):
        a, b = self.offsets[i:i + 2]
        self.f.seek(a)
        data = zlib.decompress(self.f.read(b - a))
        if len(data) != min(self.block, self.length - i * self.block) * 2:
            raise ValueError("Invalid input movie block")
        return data

    def supply(self, lib, poll):
        # At most 1024 polls are needed for any frame in this production.
        stop = min(poll + 1024, self.length)
        if self.begin <= poll and stop <= self.end:
            return
        if poll >= self.length:
            raise ValueError("Input movie exhausted")
        i = poll // self.block
        if self.begin <= poll < self.end:
            # Keep the unconsumed end of the previous block.
            data = self.buf[2 * (poll - self.begin):] + self.read(i + 1)
        else:
            data = self.read(i)[2 * (poll % self.block):]
            if poll + len(data) // 2 < stop:
                data += self.read(i + 1)
        self.buf = data
        self.begin, self.end = poll, poll + len(data) // 2
        lib.hl_inputs(self.buf, self.begin, self.end)


class Console:
    def __init__(self, root, rom, library=None):
        root = Path(root).resolve()
        self.rom = rom
        self.inputs = Inputs(root / "inputs.bin")
        colors = (root / "palette.bin").read_bytes()
        if len(colors) != 128:
            raise ValueError("Invalid console palette")
        self.lib = lib = c.CDLL(str(library or root / "hamlet.so"))
        p, u, n = c.c_void_p, c.c_uint32, c.c_size_t
        lib.hl_open.argtypes = (p, n, p, u, u)
        lib.hl_close.argtypes = ()
        lib.hl_close.restype = None
        lib.hl_inputs.argtypes = (p, u, u)
        lib.hl_inputs.restype = None
        lib.hl_step.argtypes = (p, p, p, p, p)
        lib.hl_size.argtypes = ()
        lib.hl_size.restype = n
        lib.hl_save.argtypes = (p, n)
        lib.hl_load.argtypes = (p, n, p)
        self.stats = (u * 3)()
        self.audio = c.create_string_buffer(AUDIO * 4)
        self.dac = c.create_string_buffer(AUDIO)
        self.screen = c.create_string_buffer(PIXELS)
        if not lib.hl_open(rom, len(rom), colors, self.inputs.length, TITLE_POLL):
            raise RuntimeError("Could not start the 48 kHz NTSC emulator")
        self.size = lib.hl_size()

    def step(self, image=None, verify=False):
        self.inputs.supply(self.lib, self.stats[1])
        n = self.lib.hl_step(image, self.audio, self.dac if verify else None,
                             self.screen if verify else None, self.stats)
        if n <= 0 or n > AUDIO:
            raise RuntimeError("Emulation error %d after frame %d" % (n, self.stats[0]))
        return n

    def save(self):
        data = c.create_string_buffer(self.size)
        if not self.lib.hl_save(data, self.size):
            raise RuntimeError("Cannot save this emulator state")
        return data.raw

    def restore(self, data):
        if not self.lib.hl_load(data, len(data), self.stats):
            raise ValueError("Incompatible emulator state")

    def close(self):
        self.lib.hl_close()
        self.inputs.f.close()
