"""Exercise audio, display, saved state and the transition without changing a bookmark."""

import sys, time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import player as p

assert p.boot and p.boot_end > p.offset > 0
p.check(p.S.SDL_Init(0x230))
a = p.Sound()
v = p.Screen()
try:
    print(
        "Saved position", p.load(), "title", p.offset, "switch", p.boot_end, flush=True
    )
    if "--full" in sys.argv:
        start = 0
    else:
        start = p.offset - 5 * 48000
    end = p.at(p.info["first"] + 170)
    a.seek(start)
    a.pause(False)
    began = time.monotonic()
    last = start
    stalls = 0
    changes = 0
    previous = None
    while last < end:
        p.S.SDL_PollEvent((p.U * 16)())
        if p.S.SDL_GetQueuedAudioSize(a.dev) == 0:
            stalls += 1
        a.fill()
        pos = a.display_pos()
        assert pos >= last
        v.draw(pos, a.total, False)
        if v.stage.last != previous:
            changes += 1
            previous = v.stage.last
        for moment in (p.offset, p.boot_end, p.at(p.info["first"])):
            if last < moment <= pos:
                print("Crossed", moment, "at", pos, "image", previous, flush=True)
        last = pos
        time.sleep(0.0015)
    elapsed = time.monotonic() - began
    a.pause(True)
    print(
        "Clock",
        round((last - start) / 48000, 3),
        "wall",
        round(elapsed, 3),
        "frames",
        changes,
        "stalls",
        stalls,
        flush=True,
    )
    assert abs(elapsed - (last - start) / 48000) < 0.6 and not stalls
    assert previous[0] >= 0
finally:
    v.close()
    a.close()
    p.S.SDL_Quit()
