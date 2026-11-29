#!/usr/bin/env python3
"""The Withered Javelin's 2D icons: original 32 x 32 pixel art (mods/winterworks/docs/FIXES_0_4.md "The Withered
Javelin").

    python examples/src/withered_javelin_icons.py                 # the icons (written into the mod)
    python examples/src/withered_javelin_icons.py --preview DIR   # also the icons at 8x and in a hotbar strip, in DIR

The icons match the 3D model (examples/src/withered_javelin.py):

* **withered_javelin_icon** (and _heat_1.._3): the javelin on the tool diagonal, point up and to the right: a gold
  butt point and ferrule; a glowing blaze-rod haft (a hot core, segment seams, two white-hot ember bands, three tiny
  embers floating off it) wrapped at the grip in the Gilded Binding (crimson wound with gold wire between gold
  rings); a gold collar and a gold cage round a white-hot soul flame, two gold-edged crimson ribbons hanging from it;
  the charcoal wither-skull socket with soul-fire eyes; and the slender wither-black netherite blade: a honed edge
  wrapped in a soul-fire glow, gold trim along its lower edges, a dark channel of soul-fire runes down its middle.
  Soul Heat: one stack turns the edge white-hot, two fill the rune channel with soul fire (and brighten the eyes and
  the flame), three set the whole blade burning with flames licking off the point.
* **withered_spearhead**: the head alone, bigger: the skull socket (gem-like soul-fire eyes, a dark nose and shut
  mouth, a gold crown, small gold horns) and the blade with its glow, trim and runes; the socket's open mouth, ringed
  in gold, where the haft goes.
* **gilded_binding**: a grip wrapping off its haft: a short sleeve of crimson leather wound with gold wire, its open
  end showing the dark inside, two loose wire ends curling off the other.

Drawn from shapes along the diagonal (u along the javelin, v across it) so every edge is a clean 45-degree stair; light
from the top left; every outline pixel is the darkest shade of the colour it borders (never black; round the blade's
honed edge it is the soul-fire glow); no anti-aliasing, no noise.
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
    "bone": ["#302f33", "#3e3d42", "#525157", "#6a696f", "#8a898e", "#acabaf"],
    # the blade's honed edge: netherite tones whose "outline" is the soul-fire glow round the blade
    "edge": ["#2fb3be", "#3a2f35", "#4d4247", "#66595e", "#8e8185", "#c2b6b8"],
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
def leaf(u, u0, u1, width, widest=0.3):
    """A slender blade from u0 (its base) to u1 (its point): its half-width at u, or None outside it."""
    t = (u - u0) / (u1 - u0)
    if not 0.0 <= t <= 1.0:
        return None
    if t < widest:
        return width * (0.5 + 0.5 * math.sin(t / widest * math.pi / 2))
    return width * ((1 - t) / (1 - widest)) ** 0.85


def blade(u, v, u0, u1, width, stacks, trim_to=0.5, runes=()):
    """The wither-black netherite blade: a soul-fire edge (lit above, shaded below), gold trim inside it on the lower
    part, a dark channel down the middle with soul-fire runes at `runes` (u values), the netherite between.

    Soul Heat: 1 makes the edge white-hot and the honed upper edge catch; 2 fills the rune channel with soul fire;
    3 sets the whole blade burning teal."""
    hw = leaf(u, u0, u1, width)
    if hw is None or abs(v) > hw:
        return None
    t = (u - u0) / (u1 - u0)
    lit = v < 0
    edge = abs(v) > hw - 1.0
    inner = not edge and abs(v) > hw - 2.0
    chan = abs(v) <= 1 and t < 0.88
    if edge:                                                     # the honed edge (its outline is the soul glow)
        return ("soul", 5 if lit else 4) if stacks >= 1 else ("edge", 5 if lit else 3)
    if inner and t < trim_to:
        return ("gold", 4 if lit else 2)                         # gold trim along the lower edges
    if chan and u in runes:
        return ("soul", min(5, 3 + (1 if stacks >= 1 else 0) + (1 if stacks >= 2 else 0)))
    if stacks >= 3:
        return ("soul", 1 if chan else (3 if lit else 2))        # the whole blade burns
    if chan:
        return ("soul", 1) if stacks >= 2 else ("netherite", 1)  # the rune channel
    if inner:
        if stacks >= 1:
            return ("soul", 2 if lit else 1)                     # the honed edge catches the fire
        return ("netherite", 5 if lit else 2)                    # the honed upper edge
    return ("netherite", 3 if lit else 2)


def skull(u, v, u0, u1, half, eyes, dark, stacks, crown=True):
    """The wither-skull socket from u0 (its jaw) to u1 (|v| <= half), its face toward the viewer and its crown toward
    the point: charcoal bone lit from the top left, darker toward the jaw, gem-like soul-fire eyes at `eyes`
    ({(u, v): soul tone}, hotter with Soul Heat), the nose and mouth at `dark`, and a gold crown band on top."""
    if not (u0 <= u < u1 and abs(v) <= half):
        return None
    if (u, v) in eyes:
        return ("soul", min(5, eyes[(u, v)] + (1 if stacks >= 2 else 0)))
    if (u, v) in dark:
        return ("bone", 0)
    if crown and u >= u1 - 1:
        return ("gold", 4 if v < 0 else (3 if v == 0 else 2))   # the crown band
    return ("bone", (3 if v < -1 else (2 if v <= 1 else 1)) + (1 if u >= u1 - 3 and v < 0 else 0))


def horns(u, v, u0, length, base, rise=0.5, top=None):
    """Two small gold horns swept up from the skull's temples toward the point."""
    for s in (-1, 1):
        if u0 <= u <= u0 + length and base <= s * v <= base + (u - u0) * rise and (top is None or s * v <= top):
            return ("gold", 4 if s < 0 else 2)
    return None


def cage(u, v, u0, u1, stacks):
    """The gold cage (two bars, bowed out in the middle) round a soul flame, white-hot at its heart."""
    if not u0 <= u < u1:
        return None
    mid = abs(u - (u0 + u1 - 1) / 2) < 1.6
    bar = 3 if mid else 2
    if abs(v) == bar:
        return ("gold", 4 if v < 0 else 2)
    if abs(v) < bar:
        if abs(v) <= 1 and mid:
            return ("soul", 5 if v <= 0 or stacks >= 1 else 4)
        return ("soul", 3 + (1 if stacks >= 2 else 0) if v < 0 else 2 + (1 if stacks >= 1 else 0))
    return None


# ====================================================================== the javelin
# u: the butt point -30 .. the blade's point 31
BUTT, FERRULE, HAFT, BINDING = (-30, -27), (-27, -25), (-25, 0), (-22, -13)
EMBER_BANDS = (-10, -4)
COLLAR_LO, CAGE, COLLAR_HI, SKULL, BLADE = (0, 2), (2, 7), (7, 9), (9, 13), (13, 31)
RUNES = (17, 20, 23, 26)


def ribbons(cv):
    """Two gold-edged crimson ribbons hanging from under the collar, the near one longer, their tails drifting back
    toward the butt."""
    for x0, length, lit in ((17, 7, 1), (19, 5, 0)):
        for d in range(length):
            dx = -1 if d >= length - 2 else 0                    # the tail drifts back
            cv.set(x0 + dx, 17 + d, "gold", 3 + lit)             # the gold edge
            cv.set(x0 + 1 + dx, 17 + d, "crimson", (4 if d < 2 else (3 if d < length - 2 else 2)) - (1 - lit))


def javelin(stacks=0):
    cv = Canvas()
    ribbons(cv)

    def body(u, v):
        if BUTT[0] <= u < BUTT[1] and abs(v) <= (u - BUTT[0]) * 0.6:            # the gold butt point
            return ("gold", 4 if v < 0 else 2)
        if FERRULE[0] <= u < FERRULE[1] and abs(v) <= 2:                       # the ferrule
            return ("gold", shade(v, 4, 3, 2))
        if BINDING[0] <= u < BINDING[1] and abs(v) <= 2:                       # the Gilded Binding
            if u in (BINDING[0], BINDING[1] - 1):
                return ("gold", shade(v, 5, 3, 2))                             # its rings
            if (u - BINDING[0]) % 3 == 0:
                return ("gold", 4 if v < 0 else (3 if v == 0 else 2))          # a turn of gold wire
            return ("crimson", 4 if v < -1 else (3 if v < 1 else 2))
        if any(b <= u < b + 2 for b in EMBER_BANDS) and HAFT[0] <= u < HAFT[1] and abs(v) <= 2:
            return ("blaze", 5 if abs(v) <= 1 else (4 if v < 0 else 2))        # an ember band, white-hot
        if HAFT[0] <= u < HAFT[1] and abs(v) <= 1:                             # the haft: a glowing blaze rod
            if (u - HAFT[0]) % 6 == 5:
                return ("blaze", 2 if v < 0 else (3 if v == 0 else 1))         # a segment seam
            return ("blaze", 3 if v < 0 else (4 if v == 0 else 2))
        if COLLAR_LO[0] <= u < COLLAR_LO[1] and abs(v) <= 2:
            return ("gold", shade(v, 5, 3, 2))
        got = cage(u, v, *CAGE, stacks)
        if got:
            return got
        if COLLAR_HI[0] <= u < COLLAR_HI[1] and abs(v) <= 2:
            return ("gold", shade(v, 5, 3, 2))
        got = skull(u, v, *SKULL, 3, {(11, -2): 5, (11, 2): 4}, {(9, 0)}, stacks, crown=False)
        if got:
            return got
        return blade(u, v, *BLADE, 5.6, stacks, runes=RUNES)

    cv.paint(body)
    cv.set(16, 15, "gold", 5)             # a glint on the lower collar
    if stacks >= 3:                       # soul flames licking off the point
        for x, y, i in ((31, 0, 4), (30, 0, 3), (31, 1, 2)):
            if cv.get(x, y) is None:
                cv.set(x, y, "soul", i)
    cv.outline()
    for x, y in ((6, 18), (9, 16), (12, 13)):     # tiny blaze embers floating off the haft (no outline: sparks)
        if cv.get(x, y) is None:
            cv.set(x, y, "blaze", 5 if (x + y) % 2 else 4)
    return cv.image()


# ====================================================================== the spearhead
def spearhead():
    cv = Canvas()

    def head(u, v):
        if -24 <= u < -20 and abs(v) <= 2:                             # the socket's mouth, ringed in gold
            if u < -22:
                return ("bone", 1) if abs(v) <= 1 else ("gold", 3 if v < 0 else 2)
            return ("gold", shade(v, 5, 3, 2))
        eyes = {(-13, -4): 5, (-12, -3): 4, (-14, -3): 4, (-13, -2): 3,      # two gem eyes (2 x 2), lit top left
                (-13, 2): 5, (-12, 3): 4, (-14, 3): 4, (-13, 4): 3}
        dark = {(-16, -1), (-16, 1), (-18, -3), (-18, -1), (-18, 1), (-18, 3)}   # the nose and the shut mouth
        got = skull(u, v, -20, -9, 4, eyes, dark, 0)
        if got:
            return got
        got = horns(u, v, -12, 4, 5, 0.5, 7)
        if got:
            return got
        return blade(u, v, -9, 30, 7.4, 0, trim_to=0.5, runes=(-3, 1, 5, 9, 13, 17))

    cv.paint(head)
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
