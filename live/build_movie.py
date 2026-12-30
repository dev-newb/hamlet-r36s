"""Build a private live package from an existing cast and the upstream sources."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from player.opening import corrected
from index_movie import build
from pack_inputs import pack
from package import package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("hamlet", "engine", "production", "rom", "out"):
        parser.add_argument(
            "--" + arg, type=lambda p: Path(p).expanduser().resolve(), required=True
        )
    parser.add_argument("--device-path", required=True, help="ROM path on ArkOS")
    args = parser.parse_args()
    src = args.hamlet / "src"
    port = args.out / "port"
    corrected(args.rom.read_bytes())
    for required in ("hamlet.so", "FCEUmm-LICENSE.txt"):
        if not (port / required).is_file():
            parser.error("Run build_core.sh first")
    # The intermediate verification files never belong on the console.
    with tempfile.TemporaryDirectory(dir=args.out) as tmp:
        scratch = Path(tmp)
        (scratch / "data").mkdir()
        for name, expected in json.loads(
            (src / "data-hashes.json").read_text()
        ).items():
            data = (args.engine / "data" / name).read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError("Unexpected source data: " + name)
            (scratch / "data" / name).write_bytes(data)
        for name in ("source.txt", "show.json", "mix.s16", "jaw.bin"):
            (scratch / name).symlink_to(args.production / name)
        env = dict(os.environ, HAMLET_ROM=str(args.rom))
        for step in ("pictures.py", "pack.py"):
            subprocess.run(
                [sys.executable, "-B", src / step], cwd=scratch, check=True, env=env
            )
        rgb = np.loadtxt(scratch / "data/palette.txt", dtype=np.uint16)
        if rgb.shape != (64, 3) or rgb.max() > 255:
            raise ValueError("Malformed palette")
        r, g, b = rgb.T
        colors = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
        colors.astype("<u2").tofile(port / "palette.bin")
        pack(scratch / "Hamlet.pads", port / "inputs.bin")
        build(
            args.rom,
            scratch,
            args.production / "show.json",
            port,
            args.out / "host.dylib",
        )
    package(port, args.hamlet, args.device_path)


if __name__ == "__main__":
    main()
