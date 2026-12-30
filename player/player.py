"""Hamlet on ArkOS. Both live and cached pictures follow the SDL audio clock."""

import bisect
import ctypes as c
import json
import os
from pathlib import Path
import sys
import time
import zlib

os.chdir(os.path.dirname(os.path.realpath(__file__)))
os.environ.setdefault("SDL_AUDIODRIVER", "alsa")
os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "0")
S = c.CDLL("libSDL2-2.0.so.0")
live = Path("live.json").is_file()
O = None if live else c.CDLL("libopusfile.so.0")
T = c.CDLL("libSDL2_ttf-2.0.so.0")
P, I, U, L, C = c.c_void_p, c.c_int, c.c_uint32, c.c_int64, c.c_char_p
Rect = I * 4


class Spec(c.Structure):
    _fields_ = [
        ("freq", I),
        ("format", c.c_ushort),
        ("channels", c.c_ubyte),
        ("silence", c.c_ubyte),
        ("samples", c.c_ushort),
        ("padding", c.c_ushort),
        ("size", U),
        ("callback", P),
        ("userdata", P),
    ]


def bind(lib, name, ret, *args):
    f = getattr(lib, name)
    f.restype = ret
    f.argtypes = args
    return f


for name, ret, args in [
    ("GetError", C, ()),
    ("Init", I, (U,)),
    ("Quit", None, ()),
    ("CreateWindow", P, (C, I, I, I, I, U)),
    ("CreateRenderer", P, (P, I, U)),
    ("RenderSetLogicalSize", I, (P, I, I)),
    ("SetRenderDrawColor", I, (P, I, I, I, I)),
    ("RenderClear", I, (P,)),
    ("RenderFillRect", I, (P, P)),
    ("RenderCopy", I, (P, P, P, P)),
    ("RenderPresent", None, (P,)),
    ("CreateTexture", P, (P, U, I, I, I)),
    ("UpdateTexture", I, (P, P, P, I)),
    ("CreateTextureFromSurface", P, (P, P)),
    ("FreeSurface", None, (P,)),
    ("QueryTexture", I, (P, P, P, P, P)),
    ("DestroyTexture", None, (P,)),
    ("OpenAudioDevice", U, (C, I, P, P, I)),
    ("QueueAudio", I, (U, P, U)),
    ("GetQueuedAudioSize", U, (U,)),
    ("ClearQueuedAudio", None, (U,)),
    ("PauseAudioDevice", None, (U, I)),
    ("CloseAudioDevice", None, (U,)),
    ("GetCurrentAudioDriver", C, ()),
    ("GetCurrentVideoDriver", C, ()),
    ("JoystickOpen", P, (I,)),
    ("JoystickName", C, (P,)),
    ("JoystickGetButton", I, (P, I)),
    ("PollEvent", I, (P,)),
    ("DisableScreenSaver", None, ()),
]:
    bind(S, "SDL_" + name, ret, *args)
if O is not None:
    bind(O, "op_open_file", P, C, P)
    bind(O, "op_pcm_total", L, P, I)
    bind(O, "op_pcm_seek", I, P, L)
    bind(O, "op_read_stereo", I, P, P, I)
    bind(O, "op_free", None, P)
bind(T, "TTF_Init", I)
bind(T, "TTF_OpenFont", P, C, I)
bind(T, "TTF_RenderUTF8_Blended", P, P, C, U)
bind(T, "TTF_CloseFont", None, P)
bind(T, "TTF_Quit", None)


def good(x):
    if not x:
        raise RuntimeError(S.SDL_GetError())
    return x


def check(x):
    if x < 0:
        raise RuntimeError(S.SDL_GetError())
    return x


info = json.loads(Path("live.json" if live else "index.json").read_text())
fps = info["fps"]
# The emulator owns the first 336 stage frames too. Advance Opus by the
# same interval so that the title appears once and the audio clock never resets.
boot = None
if not live and Path("boot.json").exists() and "--stage-only" not in sys.argv:
    boot = json.loads(Path("boot.json").read_text())
    if boot["stats"] != [114801468, 94528, 1014] or boot["overlap"] != 336:
        raise RuntimeError("Unverified boot replay")
    if Path("boot.pcm").stat().st_size != boot["total"] * 4:
        raise RuntimeError("Opening audio is incomplete")
    if sum(boot["frames"][-1][1:]) != Path("boot.rgb").stat().st_size:
        raise RuntimeError("Opening images are incomplete")
boot_end = boot["total"] if boot else 0
offset = boot_end - round(boot["overlap"] * 48000 / fps) if boot else 0
has_opening = bool(boot) or live
if live:
    offset = info["clocks"]["0"]


def at(k):
    if live and str(k) in info["clocks"]:
        return info["clocks"][str(k)]
    return offset + int(k * 48000 / fps + 0.99999)


chapters = list(info["chapters"])
marks = [at(k) for k, _ in chapters]
if has_opening:
    chapters.insert(0, (0, "Hamlet title"))
    marks.insert(0, offset)
menu = sorted(
    [(0, "Mario opening" if has_opening else "Title", False)]
    + [(pos, label, False) for pos, (_, label) in zip(marks, chapters)]
    + [(at(k), label, True) for k, label in info.get("highlights", [])]
)
groups = info.get("groups", [])
keys = [g[2][0] for g in groups]


def stamp(p):
    s = int(p // 48000)
    return "%d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60)


class Stage:
    def __init__(self):
        self.file = open("stage.bin", "rb")
        if boot:
            self.boot_file = open("boot.rgb", "rb")
            self.times = [x[0] for x in boot["frames"]]
        self.group = -1
        self.last = None

    def get(self, pos):
        if pos < boot_end:
            i = bisect.bisect_right(self.times, pos) - 1
            if self.last == (-1, i):
                return None
            self.last = (-1, i)
            _, pointer, size = boot["frames"][i]
            self.boot_file.seek(pointer)
            img = zlib.decompress(self.boot_file.read(size))
            if len(img) != 122880:
                raise ValueError("Invalid opening frame")
            return img
        k = int((pos - offset) * fps / 48000)
        g = bisect.bisect_right(keys, k) - 1
        file_pointer, size, ticks, crc = groups[g]
        i = bisect.bisect_right(ticks, k) - 1
        if self.last == (g, i):
            return None
        if self.group != g:
            self.file.seek(file_pointer)
            data = zlib.decompress(self.file.read(size))
            assert zlib.crc32(data) == crc and len(data) == 122880 * len(ticks)
            self.images = []
            v = 0
            for j in range(0, len(data), 122880):
                v ^= int.from_bytes(data[j : j + 122880], "little")
                self.images.append(v.to_bytes(122880, "little"))
            self.group = g
        self.last = (g, i)
        return self.images[i]


class Sound:
    def __init__(self):
        self.f = O.op_open_file(b"play.opus", None)
        if not self.f:
            raise RuntimeError("Cannot read play.opus")
        self.total = O.op_pcm_total(self.f, -1)
        assert abs(self.total - info["frames"] * 48000 / fps) < 5500
        self.total += offset
        if boot:
            self.pcm = open("boot.pcm", "rb")
        self.buf = c.create_string_buffer(5760 * 4)
        spec = Spec(48000, 0x8010, 2, 0, 512)
        self.dev = good(S.SDL_OpenAudioDevice(None, 0, c.byref(spec), None, 0))
        self.anchor = None
        self.end = 0
        self.eof = False

    def pos(self):
        return max(0, self.end - S.SDL_GetQueuedAudioSize(self.dev) // 4)

    def display_pos(self):
        """Interpolate between coarse ALSA buffer updates during scrolling."""
        pos = self.pos()
        if self.anchor is None or pos >= boot_end:
            return pos
        estimated = round((time.monotonic() - self.anchor) * 48000)
        # Resync after a suspend or real underrun. Do not follow each individual
        # chunk, which can be longer than a 60 Hz video frame on this handheld.
        if abs(pos - estimated) > 1920:
            self.anchor = time.monotonic() - pos / 48000
            return pos
        return min(self.end, estimated, boot_end - 1)

    def fill(self):
        if self.eof or self.end - self.pos() > 11000:
            return
        target = self.pos() + 20500
        while self.end < target:
            if self.end < boot_end:
                n = min(4096, boot_end - self.end)
                buf = self.pcm.read(n * 4)
                if len(buf) != n * 4:
                    raise IOError("Short PCM read")
                check(S.SDL_QueueAudio(self.dev, buf, n * 4))
                self.end += n
                continue
            n = O.op_read_stereo(self.f, self.buf, 11520)
            if not n:
                self.eof = True
                break
            if n < 0:
                raise ValueError("Opus decode error %d" % n)
            check(S.SDL_QueueAudio(self.dev, self.buf, n * 4))
            self.end += n

    def pause(self, paused):
        S.SDL_PauseAudioDevice(self.dev, int(paused))
        self.anchor = None if paused else time.monotonic() - self.pos() / 48000

    def seek(self, pos):
        self.pause(True)
        S.SDL_ClearQueuedAudio(self.dev)
        self.end = min(max(0, int(pos)), self.total - 1)
        if self.end < boot_end:
            self.pcm.seek(4 * self.end)
        if O.op_pcm_seek(self.f, max(boot_end, self.end) - offset):
            raise ValueError("Opus seek error")
        self.eof = False
        self.fill()

    def close(self):
        S.SDL_CloseAudioDevice(self.dev)
        O.op_free(self.f)
        if boot:
            self.pcm.close()


class Screen:
    def __init__(self, stage=None):
        self.stage = stage if stage is not None else Stage()
        self.win = good(
            S.SDL_CreateWindow(
                b"Hamlet",
                0,
                0,
                640,
                480,
                1 if os.getenv("SDL_VIDEODRIVER") != "dummy" else 0,
            )
        )
        self.r = good(
            S.SDL_CreateRenderer(self.win, -1, 2)
            or S.SDL_CreateRenderer(self.win, -1, 1)
        )
        check(S.SDL_RenderSetLogicalSize(self.r, 640, 480))
        S.SDL_DisableScreenSaver()
        self.tex = good(S.SDL_CreateTexture(self.r, 0x15151002, 1, 256, 240))
        self.fonts = {}
        check(T.TTF_Init())
        self.joy = good(S.SDL_JoystickOpen(0))
        print(
            "Output",
            S.SDL_GetCurrentVideoDriver(),
            S.SDL_GetCurrentAudioDriver(),
            S.SDL_JoystickName(self.joy),
            flush=True,
        )

    def rect(self, x, y, w, h, col):
        S.SDL_SetRenderDrawColor(self.r, *col, 255)
        S.SDL_RenderFillRect(self.r, Rect(x, y, w, h))

    def label(self, x, y, text, size=18, col=(245, 242, 224)):
        if size not in self.fonts:
            self.fonts[size] = good(
                T.TTF_OpenFont(
                    b"/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size
                )
            )
        rgba = col[0] + (col[1] << 8) + (col[2] << 16) + 0xFF000000
        surf = good(T.TTF_RenderUTF8_Blended(self.fonts[size], text.encode(), rgba))
        tex = good(S.SDL_CreateTextureFromSurface(self.r, surf))
        S.SDL_FreeSurface(surf)
        w, h = I(), I()
        S.SDL_QueryTexture(tex, None, None, c.byref(w), c.byref(h))
        check(S.SDL_RenderCopy(self.r, tex, None, Rect(x, y, w.value, h.value)))
        S.SDL_DestroyTexture(tex)

    def draw(self, pos, total, paused, force=False):
        img = self.stage.get(pos)
        if img is None and not force:
            return
        if img:
            check(S.SDL_UpdateTexture(self.tex, None, img, 512))
        S.SDL_SetRenderDrawColor(self.r, 0, 0, 0, 255)
        S.SDL_RenderClear(self.r)
        check(S.SDL_RenderCopy(self.r, self.tex, None, Rect(64, 0, 512, 480)))
        if paused:
            gold = (255, 199, 86)
            mint = (120, 225, 192)
            self.rect(48, 88, 544, 330, gold)
            self.rect(51, 91, 538, 324, (15, 21, 38))
            self.label(76, 111, "HAMLET   /   PAUSED", 17, gold)
            i = bisect.bisect_right(marks, pos) - 1
            self.label(
                76,
                145,
                chapters[i][1] if i >= 0 else ("Mario opening" if has_opening else "Overture"),
                23,
            )
            self.rect(76, 193, 488, 5, (61, 66, 84))
            self.rect(76, 193, int(488 * pos / total), 5, mint)
            self.label(76, 208, stamp(pos) + "    /    " + stamp(total), 16, mint)
            for y, key, action in [
                (248, "A  /  START", "Play"),
                (274, "LEFT  /  RIGHT", "Seek 15 seconds"),
                (300, "L1  /  R1", "Previous / next scene"),
                (326, "Y", "Restart play"),
                (352, "X", "Scenes and lines"),
                (378, "B", "Save and exit"),
            ]:
                self.label(76, y, key, 16, gold)
                self.label(284, y, action, 16)
        S.SDL_RenderPresent(self.r)

    def welcome(self, bookmark):
        gold = (255, 199, 86)
        mint = (120, 225, 192)
        self.rect(0, 0, 640, 480, (15, 21, 38))
        self.rect(60, 72, 520, 3, gold)
        self.label(60, 100, "HAMLET", 43, gold)
        self.label(62, 167, "PRINCE OF DENMARK    /    ALL FIVE ACTS", 17, mint)
        for y, key, action in [
            (237, "A", "Play from Mario opening"),
            (287, "START", "Resume at " + stamp(bookmark)),
            (337, "B", "Exit"),
        ]:
            self.label(62, y, key, 19, gold)
            self.label(198, y, action, 21)
        self.rect(60, 405, 520, 3, gold)
        S.SDL_RenderPresent(self.r)

    def browse(self, selected):
        gold = (255, 199, 86)
        mint = (120, 225, 192)
        ink = (15, 21, 38)
        self.rect(0, 0, 640, 480, ink)
        self.label(30, 22, "HAMLET   /   SCENES & LINES", 21, gold)
        self.label(530, 24, "%02d / %02d" % (selected + 1, len(menu)), 17, mint)
        top = max(0, min(selected - 4, len(menu) - 9))
        for j, (p, label, line) in enumerate(menu[top : top + 9]):
            focus = top + j == selected
            y = 73 + j * 37
            if focus:
                self.rect(21, y - 6, 598, 35, gold)
            self.label(33, y, stamp(p), 17, ink if focus else mint)
            self.label(
                154 if line else 135,
                y,
                ("“" + label + "”") if line else label,
                17 if line else 18,
                ink if focus else gold if line else (245, 242, 224),
            )
        self.rect(30, 416, 580, 2, (61, 66, 84))
        self.label(30, 434, "D-PAD   Browse", 16, mint)
        self.label(284, 434, "A   Play", 16)
        self.label(516, 434, "B   Back", 16)
        S.SDL_RenderPresent(self.r)

    def close(self):
        for f in self.fonts.values():
            T.TTF_CloseFont(f)
        T.TTF_Quit()
        if not live:
            self.stage.file.close()
        if boot:
            self.stage.boot_file.close()


def save(pos):
    name = "position-live" if live else ("position-v2" if boot else "position")
    tmp = Path(name + ".new")
    tmp.write_text(str(max(0, int(pos))))
    tmp.replace(name)


def load():
    try:
        if live:
            return int(Path("position-live").read_text())
        if boot and Path("position-v2").exists():
            return int(Path("position-v2").read_text())
        old = int(Path("position").read_text())
        return old + offset if old > 0 else 0
    except (OSError, ValueError):
        return 0


def skip(pos, direction):
    i = bisect.bisect_right(marks, pos) - 1
    if direction < 0:
        return marks[i - 1] if i > 0 else 0
    return marks[i + 1] if i + 1 < len(marks) else pos


def run(v, a):
    paused = False
    selected = None
    bookmark = load()
    if has_opening and 0 < bookmark < a.total:
        v.welcome(bookmark)
        evt = (U * 16)()
        ready = time.monotonic() + 0.35
        while True:
            if not S.SDL_PollEvent(evt):
                time.sleep(0.012)
                continue
            if evt[0] == 0x100:
                return
            if evt[0] != 0x603 or time.monotonic() < ready:
                continue
            btn = evt[3] & 255
            if btn == 0:
                return
            if btn == 1:
                bookmark = 0
            if btn in (1, 13):
                break
    a.seek(bookmark if 0 <= bookmark < a.total else 0)
    v.draw(a.pos(), a.total, paused, True)
    a.pause(False)
    evt = (U * 16)()
    lastsave = time.monotonic()
    # Ignore the button release from launching the port.
    ready = lastsave + 0.45
    while True:
        force = False
        while S.SDL_PollEvent(evt):
            if evt[0] == 0x100:
                return save(a.pos())
            if evt[0] != 0x603 or time.monotonic() < ready:
                continue
            btn = evt[3] & 255
            if btn in (12, 13) and S.SDL_JoystickGetButton(v.joy, 25 - btn):
                return save(a.pos())
            if selected is not None:
                if btn in (8, 9, 10, 11, 4, 5):
                    step = {8: -1, 9: 1, 10: -8, 11: 8, 4: -8, 5: 8}[btn]
                    selected = max(0, min(len(menu) - 1, selected + step))
                    v.browse(selected)
                    continue
                if btn in (1, 13):
                    a.seek(menu[selected][0])
                    paused = False
                elif btn not in (0, 2):
                    continue
                selected = None
                force = True
                a.pause(paused)
                continue
            if btn == 2:
                a.pause(True)
                selected = max(
                    0, bisect.bisect_right([m[0] for m in menu], a.pos()) - 1
                )
                v.browse(selected)
                continue
            if btn == 0 and paused:
                return save(a.pos())
            if btn in (0, 1, 13):
                paused = not paused
                a.pause(paused)
            elif btn in (4, 5):
                a.seek(skip(a.pos(), 1 if btn == 5 else -1))
            elif btn in (10, 11):
                a.seek(
                    min(a.total - 48000, a.pos() + (1 if btn == 11 else -1) * 720000)
                )
            elif btn == 3 and paused:
                a.seek(0)
            else:
                continue
            force = True
            a.pause(paused)
        if selected is not None:
            time.sleep(0.025)
            continue
        if not paused:
            a.fill()
        p = a.display_pos()
        if a.eof and p >= a.end:
            return save(0)
        if not paused or force:
            v.draw(p, a.total, paused, force)
        if time.monotonic() - lastsave > 60 and not paused:
            save(p)
            lastsave = time.monotonic()
        time.sleep((0.0015 if live or p < boot_end else 0.012) if not paused else 0.025)


def test(v, a):
    print("Duration", stamp(a.total), "groups", len(groups))
    if boot:
        v.welcome(offset)
        for pos in [
            0,
            480000,
            offset - 1000,
            offset,
            boot_end - 160,
            boot_end,
            boot_end + 1000,
        ]:
            a.seek(pos)
            assert a.pos() == pos
            v.draw(pos, a.total, False, True)
    for k in (
        [0]
        + [k for k, _ in chapters + info.get("highlights", [])]
        + [info["frames"] - 10, info["first"] + 8]
    ):
        a.seek(at(k))
        if os.getenv("SDL_VIDEODRIVER") == "offscreen":
            v.draw(a.pos(), a.total, True, True)
        else:
            v.stage.get(a.pos())
        assert abs((a.pos() - offset) * fps / 48000 - k) < 1
    # Include the first caption even if the validation pass touched the same frame.
    v.stage.last = None
    print("All scene jumps OK", flush=True)
    t = time.monotonic()
    initial = a.pos()
    v.draw(initial, a.total, False, True)
    a.pause(False)
    while time.monotonic() - t < 3:
        a.fill()
        v.draw(a.pos(), a.total, False)
        time.sleep(0.012)
    a.pause(True)
    elapsed = (a.pos() - initial) / 48000
    print("Audio playback seconds", elapsed, flush=True)
    assert 2.6 < elapsed < 3.35
    before = a.pos()
    time.sleep(0.2)
    assert a.pos() == before


def main():
    check(S.SDL_Init(0x230))
    try:
        if live:
            from transport import LiveSound

            a = LiveSound(info, S, Spec(48000, 0x8010, 2, 0, 512))
        else:
            a = Sound()
        try:
            v = Screen(a if live else None)
            try:
                if live and ("--check" in sys.argv or "--check-display" in sys.argv):
                    from check_live import test_player

                    test_player(v, a, menu, info, "--check-display" in sys.argv)
                elif "--check" in sys.argv:
                    test(v, a)
                else:
                    run(v, a)
            finally:
                v.close()
        finally:
            a.close()
    finally:
        S.SDL_Quit()


if __name__ == "__main__":
    main()
