"""The same checksum file must work with shasum on macOS and GNU sha256sum."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from live.package import package


class Checksums(unittest.TestCase):
    def test_portable_checksum_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            dest = base / "port"
            dest.mkdir()
            (base / "NOTICE.md").write_text("Test fixture")
            for name in [
                "inputs.bin",
                "states.bin",
                "palette.bin",
                "hamlet.so",
                "live.json",
                "FCEUmm-LICENSE.txt",
            ]:
                (dest / name).write_bytes(name.encode())
            package(dest, base, "/test/fixture.nes")
            manifest = (dest / "SHA256SUMS").read_text().splitlines()
            self.assertTrue(manifest)
            for line in manifest:
                self.assertRegex(line, r"^[a-f0-9]{64}  \S+$")
            for cmd in [["shasum", "-a", "256"], ["sha256sum"]]:
                if shutil.which(cmd[0]):
                    subprocess.run(
                        cmd + ["-c", "SHA256SUMS"],
                        cwd=dest,
                        stdout=subprocess.PIPE,
                        check=True,
                    )
