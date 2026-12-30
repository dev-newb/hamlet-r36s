"""Compile just the opening using the upstream theatre and replay compiler."""

from pathlib import Path
import hashlib, json, os, shutil, sys, tempfile
import numpy as np


def main():
    if len(sys.argv) != 5:
        raise SystemExit("Usage: build_opening.py HAMLET_SOURCE ENGINE PRODUCTION ROM")
    src, engine, production, rom = map(lambda x: Path(x).resolve(), sys.argv[1:])
    dest = Path("build").resolve()
    dest.mkdir(exist_ok=True)
    sys.path.insert(0, str(src / "src"))
    with tempfile.TemporaryDirectory() as td:
        os.chdir(td)
        checks = json.loads((src / "src/data-hashes.json").read_text())
        Path("data").mkdir()
        for name, digest in checks.items():
            raw = (engine / "data" / name).read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError(name)
            Path("data", name).write_bytes(raw)
        for name in ("source.txt", "show.json", "jaw.bin", "mix.s16"):
            Path(name).symlink_to(production / name)
        os.environ["HAMLET_ROM"] = str(rom)
        import pictures, art
        from capture import pal

        # The title and first scene card span 389 frames. Keep 336 of them.
        pictures.cues = art.cues[:2]
        pictures.F = art.F = sum(q.hold for q in pictures.cues)
        assert pictures.F > 336
        pictures.compile_frames()
        import pack

        pairs, _, _ = pack.chunk(0, pictures.F, 0)
        stream = pack.boundary("intro.txt") + pack.setup.tobytes()
        assert len(stream) == 6743 * 2
        (dest / "opening.pads").write_bytes(stream + pairs.tobytes())
        r, g, b = pal.astype(np.uint16).T
        colors = (((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)).astype("<u2")
        colors.tofile(dest / "opening.pal")
        # For private validation only. Never distribute replay data or imagery.
        shutil.copy("expected.video", dest / "expected.video")
        print("First two theatre cues:", pictures.F, "frames")


if __name__ == "__main__":
    main()
