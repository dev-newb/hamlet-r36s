"""Use SDL button events in a scratch copy of the player. No live bookmark edits."""

import sys, threading, time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import player as p

assert Path("scratch-test").exists()
p.check(p.S.SDL_Init(0x230))
p.bind(p.S, "SDL_PushEvent", p.I, p.P)
a = p.Sound()
v = p.Screen()


def drive(buttons):
    time.sleep(0.6)
    for index, btn in enumerate(buttons):
        evt = (p.U * 16)()
        evt[0] = 0x603
        evt[3] = 256 + btn
        p.S.SDL_PushEvent(evt)
        time.sleep(0.7 if index == 0 else 0.16)


def run(buttons):
    t = threading.Thread(target=drive, args=(buttons,))
    t.start()
    p.run(v, a)
    t.join()
    return p.load()


try:
    # Old bookmarks are shifted by the new opening exactly once.
    original = Path("position").read_text()
    assert p.load() == int(original) + p.offset
    pos = run([13, 0, 0])  # Resume
    assert 0 < pos - int(original) - p.offset < 48000
    pos = run([1, 0, 0])  # Replay
    assert 0 < pos < 48000
    assert Path("position").read_text() == original
    assert p.skip(0, 1) == p.offset and p.skip(p.offset, -1) == 0
    print("Resume, old bookmark, power-on and scene jumps OK")
finally:
    v.close()
    a.close()
    p.S.SDL_Quit()
