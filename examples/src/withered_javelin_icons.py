#!/usr/bin/env python3
"""The Withered Javelin's 2D icons: original 32 x 32 pixel art (mods/winterworks/docs/FIXES_0_4.md "The Withered
Javelin").

    python examples/src/withered_javelin_icons.py                 # the icons (written into the mod)
    python examples/src/withered_javelin_icons.py --preview DIR   # also the icons at 8x and in a hotbar strip, in DIR

* **withered_javelin_icon** (and _heat_1.._3): the javelin on the tool diagonal, point up and to the right: a leaf
  blade of blackened netherite (a honed, lit upper edge, a shaded lower half, a gold inlay down its middle), a
  netherite socket, a gold collar with two swept lugs, a haft of blaze rod (glowing core, ringed segments) wound with
  gold wire at the grip, a gold band and ferrule and a gold butt spike, and the Commander's little crimson
  swallow-tailed pennant hanging under the collar. With Soul Heat the blade takes soul fire: one stack lights its
  honed edge, two its inlay too, three set the whole blade burning teal.
* **withered_spearhead**: the head alone, bigger: the leaf blade with its inlay, the collar and lugs, and the socket,
  ringed in gold, where the haft would go.
* **gilded_binding**: a grip wrapping off its haft: a short sleeve of crimson leather wound with gold wire, its open
  end showing the dark inside, two loose wire ends curling off the other.

Drawn from shapes along the diagonal (u along the javelin, v across it) so every edge is a clean 45-degree stair; light
from the top left; every outline pixel is the darkest shade of the colour it borders (never black); no
anti-aliasing, no noise.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ITEMS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks/textures/item"
N = 32

# ramps, outline first (the darkest: what an outline next to this colour is drawn in), then dark -> light
RAMPS = {
    "netherite": ["#2a2127", "#3a2f35", "#4d4247", "#66595e", "#8e8185", "#c2b6b8"],
    "gold": ["#6b440e", "#a06c14", "#d39f26", "#efc844", "#fde78a", "#fffbe0"],
    "blaze": ["#6a2404", "#a03c04", "#cf5c08", "#ec8612", "#ffbe28", "#fff09a"],
    "crimson": ["#4a1018", "#6e1a24", "#93242e", "#b8343a", "#d4544c", "#e88a72"],
    "soul": ["#164e57", "#1d6a74", "#2fb3be", "#56d8d6", "#7af2ea", "#e6fff9"],
}


class Canvas:
    def __init__(self, n=N):
        self.n = n
        self.px = [[None] * n for _ in range(n)]     # (ramp, index)

    def set(self, x, y, ramp, i):
        if 0 <= x < self.n and 0 <= y < self.n:
            self.px[y][x] = (ramp, i)

    def get(self, x, y):
        return self.px[y][x] if 0 <= x < self.n and 0 <= y < self.n else None

    def paint(self, fn, centre=31.0):
        """fn(u, v) -> (ramp, index) or None, where u = x - y (along the diagonal, toward the top right) and
        v = x + y - centre (across it, + toward the bottom right)."""
        for y in range(self.n):
            for x in range(self.n):
                got = fn(x - y, x + y - centre)
                if got:
                    self.set(x, y, *got)

    def outline(self):
        """Every empty pixel touching the shape (4-neighbour) takes the darkest shade of the colour it touches."""
        add = []
        for y in range(self.n):
            for x in range(self.n):
                if self.px[y][x] is None:
                    for dx, dy in ((0, 1), (-1, 0), (1, 0), (0, -1)):
                        p = self.get(x + dx, y + dy)
                        if p and p[1] > 0:
                            add.append((x, y, p[0]))
                            break
        for x, y, ramp in add:
            self.px[y][x] = (ramp, 0)

    def recolour(self, ramp_from, ramp_to, keep=lambda x, y, i: True):
        for y in range(self.n):
            for x in range(self.n):
                p = self.px[y][x]
                if p and p[0] == ramp_from and keep(x, y, p[1]):
                    self.px[y][x] = (ramp_to, p[1])

    def image(self):
        im = Image.new("RGBA", (self.n, self.n), (0, 0, 0, 0))
        for y in range(self.n):
            for x in range(self.n):
                p = self.px[y][x]
                if p:
                    c = RAMPS[p[0]][p[1]]
                    im.putpixel((x, y), tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) + (255,))
        return im


def shade(v, lit=4, mid=3, dark=2, edge=None):
    """Index by the side of the diagonal a pixel is on: the upper-left lit, the middle mid, the lower-right dark."""
    if v < -0.5:
        return lit
    if v > 0.5:
        return dark
    return mid


# ====================================================================== the pieces (u along, v across)
def leaf(u, v, u0, u1, width, widest=0.35):
    """A leaf blade from u0 (its base) to u1 (its point): its half-width at u, or None outside it."""
    t = (u - u0) / (u1 - u0)
    if not 0.0 <= t <= 1.0:
        return None
    if t < widest:
        hw = width * (0.45 + 0.55 * math.sin(t / widest * math.pi / 2))
    else:
        hw = width * ((1 - t) / (1 - widest)) ** 0.9
    return hw


def blade(u, v, u0, u1, width, inlay_to):
    hw = leaf(u, v, u0, u1, width)
    if hw is None or abs(v) > hw:
        return None
    if abs(v) <= 1 and u < inlay_to:
        return ("gold", 4 if v <= 0 else 3)          # the gold inlay down the middle
    if abs(v) > hw - 1.0:
        return ("netherite", 5 if v < 0 else 1)      # the honed edge: lit above, dark below
    return ("netherite", 3 if v < 0 else 2)


def heat_blade(cv, stacks, inlay_to, u_of):
    """Soul Heat on a drawn blade: 1 lights the honed edge, 2 the inlay too, 3 the whole blade."""
    if stacks <= 0:
        return
    for y in range(N):
        for x in range(N):
            p = cv.px[y][x]
            if not p:
                continue
            u = u_of(x, y)
            if p[0] == "netherite" and u >= inlay_to - 12 and (stacks >= 3 or p[1] in (5,)):
                cv.px[y][x] = ("soul", {5: 5, 3: 4, 2: 2, 1: 1, 0: 0}.get(p[1], p[1]) if stacks >= 3 else 4)
            elif p[0] == "gold" and stacks >= 2 and u >= inlay_to - 12 and p[1] in (3, 4):
                cv.px[y][x] = ("soul", 5 if p[1] == 4 else 4)


# ====================================================================== the javelin
BLADE = (10, 30)        # the javelin's blade, base to point (u)
INLAY_TO = 23


def javelin(stacks=0):
    cv = Canvas()

    # the pennant first (the haft crosses in front of it): it hangs straight down from under the collar, a gold hem
    # along the top, a gold mark, a swallow tail
    for k, (x, length) in enumerate(((16, 7), (17, 6), (18, 6), (19, 7))):
        top = 33 - x                                   # just under the haft's lower edge
        cv.set(x, top, "gold", 3)
        for d in range(1, length):
            if k in (1, 2) and d == length - 1:
                continue                               # the notch of the swallow tail
            cv.set(x, top + d, "crimson", (4, 3, 3, 2)[k] if d < length - 2 else (3, 2, 2, 1)[k])
    cv.set(17, 18, "gold", 4)
    cv.set(18, 18, "gold", 3)

    def body(u, v):
        if -30 <= u < -26 and abs(v) <= (u + 30) * 0.5:              # the butt spike
            return ("gold", 4 if v < 0 else 2)
        if -26 <= u < -23 and abs(v) <= 2:                            # the ferrule
            return ("gold", shade(v, 4, 3, 2))
        if -20 <= u < -10 and abs(v) <= 2:                            # the grip: crimson leather wound with gold wire
            if (u + 20) % 3 == 0:
                return ("gold", 4 if v < 0 else (3 if v == 0 else 2))
            return ("crimson", 4 if v < -1 else (3 if v < 1 else 2))
        if -23 <= u < 8 and abs(v) <= 1:                              # the haft: blaze rod
            if u in (-9, -8, -1, 0):                                  # gold bands
                return ("gold", shade(v, 4, 3, 2))
            if (u + 23) % 6 == 5:
                return ("blaze", 1 if v >= 0 else 2)                  # the rod's segment rings
            return ("blaze", 3 if v < 0 else (4 if v == 0 else 2))
        if 6 <= u < 9 and abs(v) <= 2:                                # the collar
            return ("gold", shade(v, 5, 3, 2))
        if 8 <= u < 11 and abs(v) <= 1:                               # the socket
            return ("netherite", shade(v, 4, 3, 2))
        for s in (-1, 1):                                             # the lugs, swept toward the point
            if 8 <= u <= 11 and 3 <= s * v <= 3 + (u - 8) * 0.7 and s * v <= 5:
                return ("gold", 4 if s < 0 else 2)
        return blade(u, v, *BLADE, 5.2, INLAY_TO)

    cv.paint(body)
    cv.set(20, 12, "gold", 5)             # a glint on the collar
    heat_blade(cv, stacks, INLAY_TO, lambda x, y: x - y)
    if stacks:                            # soul flames licking off the point
        for x, y, i in ((30, 0, 4), (31, 1, 3), (29, 0, 2)):
            if cv.get(x, y) is None:
                cv.set(x, y, "soul", i if stacks >= 2 else 2)
    cv.outline()
    return cv.image()


# ====================================================================== the spearhead
def spearhead():
    cv = Canvas()

    def head(u, v):
        if -20 <= u < -6:                                              # the socket, tapering toward its mouth
            hw = 1.6 + (u + 20) * 0.05
            if abs(v) <= hw:
                if u in (-18, -17, -11, -10):
                    return ("gold", shade(v, 4, 3, 2))                 # rings
                if u < -18:
                    return ("netherite", 1)                            # the mouth: dark inside
                return ("netherite", shade(v, 4, 3, 2))
        if -6 <= u < -2 and abs(v) <= 3:                               # the collar
            return ("gold", shade(v, 5, 3, 2))
        for s in (-1, 1):                                              # the lugs
            if -4 <= u <= 2 and 4 <= s * v <= 4 + (u + 4) * 0.6 and s * v <= 7:
                return ("gold", 4 if s < 0 else 2)
        return blade(u, v, -3, 30, 7.2, 21)

    cv.paint(head)
    cv.set(14, 15, "gold", 5)             # a glint on the collar
    cv.outline()
    return cv.image()


# ====================================================================== the binding
def binding():
    cv = Canvas()

    # two loose wire ends curling off the lower-left end (drawn first: the sleeve covers their roots)
    for x, y, i in ((7, 22, 3), (6, 23, 4), (5, 23, 3), (4, 22, 2), (4, 21, 3), (5, 20, 4),
                    (9, 25, 3), (9, 26, 2), (8, 27, 3), (7, 27, 4), (6, 26, 3)):
        cv.set(x, y, "gold", i)

    def sleeve(u, v):
        if not (-14 <= u <= 14 and abs(v) <= 5):
            return None
        if u >= 12:                                                    # the open end: the dark inside, a lit rim
            if abs(v) <= 3 and u >= 13:
                return ("crimson", 1)
            return ("gold", 4 if v < 0 else 2)
        if (u + 14) % 4 in (0, 1):                                     # a turn of gold wire
            return ("gold", 5 if v < -2 else (4 if v < 1 else (3 if v < 4 else 2)))
        return ("crimson", 4 if v < -2 else (3 if v < 1 else (2 if v < 4 else 1)))

    cv.paint(sleeve)
    cv.outline()
    return cv.image()


# ====================================================================== writing
def icons():
    out = {"withered_javelin_icon": javelin(0)}
    for s in (1, 2, 3):
        out[f"withered_javelin_icon_heat_{s}"] = javelin(s)
    out["withered_spearhead"] = spearhead()
    out["gilded_binding"] = binding()
    return out


def preview(dst: Path, ims):
    dst.mkdir(parents=True, exist_ok=True)
    scale, pad = 8, 8
    row = list(ims.values())
    sheet = Image.new("RGBA", (len(row) * (N * scale + pad) + pad, N * scale + 2 * pad), (139, 139, 139, 255))
    for i, im in enumerate(row):
        sheet.alpha_composite(im.resize((N * scale, N * scale), Image.NEAREST), (pad + i * (N * scale + pad), pad))
    sheet.save(dst / "javelin_icons_8x.png")
    # as they sit in slots (16 px slots, the 32 px icon at half size, then the strip at 4x)
    slot = 18
    bar = Image.new("RGBA", (slot * len(row) + 2, slot + 2), (198, 198, 198, 255))
    for i, im in enumerate(row):
        x = i * slot + 1
        bar.paste((139, 139, 139, 255), (x, 1, x + 17, 18))
        bar.alpha_composite(im.resize((16, 16), Image.NEAREST), (x + 1, 2))
    bar.resize((bar.width * 4, bar.height * 4), Image.NEAREST).save(dst / "javelin_icons_hotbar_4x.png")
    return dst


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--preview", type=Path, help="also write enlarged previews into this folder")
    ap.add_argument("--no-write", action="store_true", help="do not write into the mod")
    a = ap.parse_args()
    ims = icons()
    if not a.no_write:
        ITEMS.mkdir(parents=True, exist_ok=True)
        for name, im in ims.items():
            im.save(ITEMS / f"{name}.png")
            print((ITEMS / f"{name}.png").relative_to(ROOT))
    if a.preview:
        print("preview:", preview(a.preview, ims))


if __name__ == "__main__":
    sys.exit(main())
