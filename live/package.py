"""Assemble the local, private ArkOS package and a transfer checksum manifest."""

import argparse
import hashlib
from pathlib import Path
import shutil


def package(dest, production, cartridge):
    here = Path(__file__).resolve().parent
    repo = here.parent
    if not Path(cartridge).is_absolute() or "\n" in cartridge:
        raise ValueError("Use an absolute path on ArkOS")
    files = {
        "launcher": here / "Hamlet NES Live.sh",
        "README.txt": here / "README.txt",
        "check_live.py": here / "check_live.py",
        "emulator.py": here / "emulator.py",
        "transport.py": here / "transport.py",
        "player.py": repo / "player/player.py",
        "opening.py": repo / "player/opening.py",
        "Do-the-Mario-LICENSE.txt": repo / "Do-the-Mario-LICENSE.txt",
        "RatNES-LICENSE.txt": repo / "RatNES-LICENSE.txt",
        "NOTICE.md": production / "NOTICE.md",
    }
    for name, path in files.items():
        shutil.copyfile(path, dest / name)
    shutil.copy(here / "install_live.sh", dest)
    (dest / "cartridge.path").write_text(cartridge + "\n")
    names = sorted(
        list(files)
        + [
            "hamlet.so",
            "inputs.bin",
            "states.bin",
            "palette.bin",
            "live.json",
            "FCEUmm-LICENSE.txt",
            "cartridge.path",
        ]
    )
    with (dest / "SHA256SUMS").open("w") as sums:
        for name in names:
            digest = hashlib.sha256()
            with (dest / name).open("rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    digest.update(chunk)
            print(f"{digest.hexdigest()}  {name}", file=sums)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path)
    p.add_argument("production", type=Path, help="Hamlet NES source checkout")
    p.add_argument("cartridge", help="Existing path on the handheld")
    package(**vars(p.parse_args()))
