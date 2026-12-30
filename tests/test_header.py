import sys, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from player import opening


class Header(unittest.TestCase):
    def test_wrong_data(self):
        for raw in (bytes(40976), b"NES\x1a", b"NES\x1a" + bytes(40972)):
            with self.assertRaises(ValueError):
                opening.corrected(raw)

    def test_data_unchanged(self):
        import hashlib

        original = b"NES\x1a" + bytes(12) + bytes(range(256)) * 160
        target = hashlib.sha256(opening.HEADER + original[16:]).hexdigest()
        with patch.object(opening, "TARGET", target):
            fixed = opening.corrected(original)
            self.assertEqual(original[16:], fixed[16:])
            self.assertEqual(fixed[:16], opening.HEADER)
            self.assertEqual(opening.corrected(fixed), fixed)
            self.assertNotEqual(fixed, original)
