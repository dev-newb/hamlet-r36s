"""Build from privately supplied inputs, outside both repositories."""

from pathlib import Path
import os, sys, subprocess, shutil, argparse
from player.opening import corrected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("rom", "hamlet", "engine", "voice", "text", "out"):
        parser.add_argument(
            "--" + opt, required=True, type=lambda s: Path(s).expanduser().resolve()
        )
    parser.add_argument(
        "--cast-only",
        action="store_true",
        help="Stop after the raw cast mix and cues for live FCEUmm playback",
    )
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    out = args.out
    for root in (here, args.hamlet, args.engine):
        if out.is_relative_to(root):
            parser.error("Production files belong outside the source repositories")
    if out.exists() and any(out.iterdir()):
        parser.error("Use a fresh production directory")
    out.mkdir(exist_ok=True, parents=True)
    src = args.hamlet / "src"
    sys.path.insert(0, str(args.hamlet))
    from build import check, SOURCE_SHA

    check(args.text, SOURCE_SHA)
    cfg = Path(str(args.voice) + ".json")
    check(
        args.voice, "fc3d92d266b1a6c03af2a38215e0eee430ca7fb360f641d7c3dcb17c7670c0f3"
    )
    check(cfg, "8cc5a7678bf893c35cb6fde5d0812fb7e2b63e1eef54db250afd525277471f2d")
    corrected(args.rom.read_bytes())
    for sub in ("data", "speech", "cast", "port"):
        (out / sub).mkdir()
    shutil.copyfile(args.text, out / "source.txt")
    shutil.copyfile(args.engine / "data/palette.txt", out / "data/palette.txt")
    shutil.copyfile(args.voice, out / "speech/vctk.onnx")
    shutil.copyfile(cfg, out / "speech/vctk.onnx.json")
    env = dict(os.environ, HAMLET_ROM=str(args.rom), PYTHONPATH=str(src))

    def run(path, *args):
        subprocess.run(
            [sys.executable, "-B", path, *args], cwd=out, env=env, check=True
        )

    for phase in ("speak", "timeline", "sound"):
        run(src / (phase + ".py"))
    if args.cast_only:
        return
    run(here / "build_stage.py")
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-f",
            "s16le",
            "-ar",
            "24000",
            "-ac",
            "1",
            "-i",
            "mix.s16",
            "-c:a",
            "libopus",
            "-b:a",
            "36k",
            "-vbr",
            "on",
            "port/play.opus",
        ],
        cwd=out,
        check=True,
    )
    run(here / "verify_stage.py")
    run(here / "build_opening.py", args.hamlet, args.engine, out, args.rom)


if __name__ == "__main__":
    main()
