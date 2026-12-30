"""Drive the NES from the SDL audio clock, with no external audio or video."""

import bisect
from collections import deque
import ctypes as c
from pathlib import Path
import time
import zlib

from emulator import Console, PIXELS, TITLE_FRAME
from opening import corrected


def cartridge(root):
    path = (root / "cartridge.path").read_text().strip()
    return corrected(Path(path).read_bytes())


class Timeline:
    """Each checkpoint is the state just before the frame at its sample clock."""

    def __init__(self, root, info, machine):
        self.info = info
        self.m = machine
        self.keys = info["checkpoints"]
        self.times = [row[0] for row in self.keys]
        self.states = (root / "states.bin").open("rb")
        if (info["format"] != 1 or info["state_size"] != machine.size or
                info["title"] != TITLE_FRAME or self.times[0] != 0 or
                info["end"][1] != machine.inputs.length or
                sum(self.keys[-1][4:6]) != (root / "states.bin").stat().st_size):
            raise ValueError("Movie files and emulator do not match")
        self.index = 0
        self.clock = 0

    def jump(self, position):
        self.index = bisect.bisect_right(self.times, position) - 1
        row = self.keys[self.index]
        self.clock = row[0]
        # The first launch runs the cartridge from power-on without a state.
        if self.m.stats[0] or self.index:
            self.states.seek(row[4])
            self.m.restore(zlib.decompress(self.states.read(row[5])))
        if list(self.m.stats) != row[1:4]:
            raise RuntimeError("Invalid checkpoint at %d" % self.clock)

    def step(self, image=None, audit=False):
        n = self.m.step(image, audit)
        self.clock += n
        if self.index + 1 < len(self.keys):
            row = self.keys[self.index + 1]
            if self.m.stats[0] >= row[1]:
                if self.clock != row[0] or list(self.m.stats) != row[1:4]:
                    raise RuntimeError("Replay diverged at frame %d" % row[1])
                self.index += 1
        elif self.m.stats[0] >= self.info["end"][0]:
            if self.clock != self.info["total"] or list(self.m.stats) != self.info["end"]:
                raise RuntimeError("Incorrect replay endpoint")
        return n


class LiveSound:
    """Provide the same UI transport as the cached player, plus live pictures."""

    TARGET = 6400  # 133 ms. Keep only the few pending pictures for this queue.

    def __init__(self, info, sdl, spec):
        root = Path.cwd()
        self.sdl = sdl
        self.total = info["total"]
        self.m = Console(root, cartridge(root))
        self.timeline = Timeline(root, info, self.m)
        self.dev = sdl.SDL_OpenAudioDevice(None, 0, c.byref(spec), None, 0)
        if not self.dev:
            raise RuntimeError(sdl.SDL_GetError())
        self.frame = c.create_string_buffer(PIXELS * 2)
        self.pending = deque()
        self.end = 0
        self.origin = None
        self.eof = False
        self.underruns = 0
        self.presented = 0
        self.skipped = 0
        self.changes = 0
        self.last = None

    def pos(self):
        return max(0, self.end - self.sdl.SDL_GetQueuedAudioSize(self.dev) // 4)

    def display_pos(self):
        # ALSA drains the queue in chunks. Interpolate within a chunk to avoid
        # repeating/losing frames in the scrolling portions of the movie.
        actual = self.pos()
        if self.origin is None or actual >= self.total:
            return actual
        now = time.monotonic()
        tick = round((now - self.origin) * 48000)
        if abs(tick - actual) > 1920:
            self.origin = now - actual / 48000
            return actual
        return min(tick, self.end)

    def pause(self, paused):
        self.sdl.SDL_PauseAudioDevice(self.dev, int(paused))
        self.origin = None if paused else time.monotonic() - self.pos() / 48000

    def seek(self, pos):
        self.pause(True)
        self.sdl.SDL_ClearQueuedAudio(self.dev)
        self.pending.clear()
        self.last = None
        self.eof = False
        self.end = max(0, min(int(pos), self.total - 1))
        self.timeline.jump(self.end)
        # Emulate to the exact audio sample within the requested frame.
        while self.timeline.clock + 1024 <= self.end:
            self.timeline.step()
        self.fill()

    def fill(self):
        if self.eof:
            return
        queued = self.end - self.pos()
        if queued >= self.TARGET:
            return
        if self.origin is not None and not queued:
            self.underruns += 1
        # Fill the queue before unpausing. During playback, hand control back
        # to SDL after one frame unless the remaining queue is critically low.
        while queued < self.TARGET and not self.eof:
            start = self.timeline.clock
            n = self.timeline.step(self.frame)
            skip = self.end - start
            if skip >= n:
                continue
            if skip < 0:
                raise RuntimeError("Lost audio clock")
            rgb = self.frame.raw
            if self.last != rgb:
                self.pending.append((start, rgb))
                self.last = rgb
                self.changes += 1
            size = (n - skip) * 4
            buf = c.byref(self.m.audio, skip * 4)
            if self.sdl.SDL_QueueAudio(self.dev, buf, size) < 0:
                raise RuntimeError(self.sdl.SDL_GetError())
            self.end += n - skip
            self.eof = self.end >= self.total
            queued += n - skip
            if self.origin is not None and queued >= self.TARGET // 2:
                break

    def get(self, pos):
        img = None
        while self.pending and self.pending[0][0] <= pos:
            if img is not None:
                self.skipped += 1
            _, img = self.pending.popleft()
        if img is not None:
            self.presented += 1
        return img

    def close(self):
        self.sdl.SDL_CloseAudioDevice(self.dev)
        self.timeline.states.close()
        self.m.close()
        print("Live NES", list(self.m.stats), "underruns", self.underruns,
              "presented", self.presented, "late", self.skipped, flush=True)
