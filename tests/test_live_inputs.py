"""The movie format and reader can be tested without any production assets."""

from pathlib import Path
import tempfile
import unittest
import zlib

from live.emulator import Inputs
from live.pack_inputs import PAIRS, pack


class Sink:
    def hl_inputs(self, data, begin, end):
        self.data = data
        self.start, self.end = begin, end


class MovieTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "test.pads"
        self.dest = Path(temp.name) / "test.bin"

    def test_roundtrip_and_unaligned_seeks(self):
        size = PAIRS * 4 + 53
        raw = bytes((x // 79 + x * 3) % 256 for x in range(size * 2))
        self.source.write_bytes(raw)
        pack(self.source, self.dest)
        movie = Inputs(self.dest)
        self.addCleanup(movie.f.close)
        sink = Sink()
        self.assertEqual(movie.length, size)
        polls = list(range(0, size, 262)) + [
            PAIRS + 10,
            PAIRS - 13,
            PAIRS - 1040,
            0,
            PAIRS,
            size - 8,
            size - 1,
            8,
        ]
        for p in polls:
            movie.supply(sink, p)
            self.assertLessEqual(sink.start, p)
            self.assertGreaterEqual(sink.end, min(size, p + 1024))
            self.assertEqual(sink.data, raw[sink.start * 2 : sink.end * 2])

    def test_odd_or_empty_log(self):
        for raw in (b"", b"abc"):
            self.source.write_bytes(raw)
            with self.assertRaises(ValueError):
                pack(self.source, self.dest)

    def test_block_corruption(self):
        self.source.write_bytes(b"ab" * PAIRS)
        pack(self.source, self.dest)
        raw = self.dest.read_bytes()
        self.dest.write_bytes(raw[:-1] + bytes((raw[-1] ^ 1,)))
        movie = Inputs(self.dest)
        self.addCleanup(movie.f.close)
        with self.assertRaises(zlib.error):
            movie.supply(Sink(), 0)
