"""Run in a scratch package on ArkOS to exercise SDL events and live bookmarks."""

import os
from pathlib import Path
import sys
import threading
import time

os.environ["SDL_VIDEODRIVER"] = "offscreen"
os.environ["SDL_RENDER_DRIVER"] = "software"
sys.path.insert(0, str(Path.cwd()))
import player as p
from transport import LiveSound

assert Path("scratch-test").is_file() and p.live
assert not Path("position-live").exists()
p.check(p.S.SDL_Init(0x230))
p.bind(p.S, "SDL_PushEvent", p.I, p.P)
# Keep simulated controls silent. The hardware display test covers normal audio.
queue = p.S.SDL_QueueAudio
silence = bytes(4096)
p.S.SDL_QueueAudio = lambda dev, buf, size: queue(dev, silence, size)
a = LiveSound(p.info, p.S, p.Spec(48000, 0x8010, 2, 0, 512))
v = p.Screen(a)


def drive(actions):
    for delay, button in actions:
        time.sleep(delay)
        evt = (p.U * 16)()
        evt[0] = 0x603
        evt[3] = 256 + button
        p.S.SDL_PushEvent(evt)


def press(*actions):
    t = threading.Thread(target=drive, args=(actions,))
    t.start()
    p.run(v, a)
    t.join()
    return p.load()


try:
    start, accept, cancel, scenes, reset, next_scene, forward = 13, 1, 0, 2, 3, 5, 11
    pos = press((0.85, next_scene), (0.45, cancel), (0.2, cancel))
    assert p.offset < pos < p.offset + 48000, pos
    print("R1 from power-on reached the title. Saved", pos, flush=True)
    resumed = press((0.6, start), (0.95, start), (0.2, cancel))
    assert pos < resumed < pos + 2 * 48000, resumed
    print("Start resumed the saved position", resumed, flush=True)
    pos = press(
        (0.6, accept),
        (0.85, scenes),
        (0.2, 9),
        (0.2, 9),
        (0.2, accept),
        (0.45, start),
        (0.18, forward),
        (0.25, cancel),
    )
    scene = p.menu[2][0]
    assert scene + 720000 < pos < scene + 768000, (scene, pos)
    print("A restarted. X, D-pad, A and 15-second seek reached", pos, flush=True)
    pos = press((0.6, start), (1.7, start), (0.2, reset), (0.3, cancel))
    assert pos == 0, pos
    print("Y on pause rewound to power-on. Button test PASS", flush=True)
finally:
    v.close()
    a.close()
    p.S.SDL_Quit()
