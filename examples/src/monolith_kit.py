"""Block-resolution obsidian painting for the Monolith boss (monolith.py) and its giant hands (monolith_hand.py).

The Monolith is made of the blocks it rules: every face of every mass is tiled with 16 x 16 obsidian "blocks" painted
like the vanilla block (deep purple-blacks, glassy fractures with a crisp dark edge under them and a pale glint at the
head, mid-violet chips), a few of them crying obsidian with glowing violet drips. On top of the tiles each face gets
its carving: a lit lip along its top edge and a dark seam along its bottom, rune bands, glowing fissures, chips and
tear trails. Everything is a texel grid that becomes a lowpix stamp (one character per texel):

    "0".."7"   obsidian tones (darkest first)
    "a".."g"   crying-obsidian tones (a glow ramp: these texels also go into the _glow layer)

Units are Minecraft pixels, density 1: one texel per pixel, like the vanilla blocks.
"""
import math
import random

OBSIDIAN = ["#050309", "#0c0815", "#150e24", "#211636", "#33244f", "#4c3a70", "#6f5c97", "#a597c8"]
CRYING = ["#3c0b78", "#5a14a8", "#7b23d3", "#9a3bf0", "#b65efd", "#d08eff", "#e8c2ff", "#fbefff"]
EYEGLOW = ["#5b1a87", "#8a2bc0", "#b244e6", "#cf6ef7", "#e49cfb", "#f4cdfd", "#fdf1ff"]

KEY = {str(k): f"obsidian:{k}" for k in range(8)}
KEY.update({c: f"crying:{k}" for k, c in enumerate("abcdefgh")})


def _value_noise(rng, w, h, cell):
    gw, gh = w // cell + 2, h // cell + 2
    g = [[rng.random() for _ in range(gw)] for _ in range(gh)]
    out = []
    for y in range(h):
        row = []
        for x in range(w):
            fx, fy = x / cell, y / cell
            x0, y0 = int(fx), int(fy)
            tx, ty = fx - x0, fy - y0
            tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
            a = g[y0][x0] * (1 - tx) + g[y0][x0 + 1] * tx
            b = g[y0 + 1][x0] * (1 - tx) + g[y0 + 1][x0 + 1] * tx
            row.append(a * (1 - ty) + b * ty)
        out.append(row)
    return out


def obsidian_block(seed, crying=0, calm=False):
    """One 16 x 16 obsidian block face: tones (0..7) and crying tones (0..7 or None). `calm`: fewer fractures (for
    the faces carvings go on)."""
    rng = random.Random(seed)
    n = _value_noise(rng, 16, 16, 4)
    t = [[0 if v < 0.24 else 1 if v < 0.6 else 2 for v in row] for row in n]
    cry = [[None] * 16 for _ in range(16)]

    def put(x, y, v, only_below=None):
        if 0 <= x < 16 and 0 <= y < 16 and (only_below is None or t[y][x] < only_below):
            t[y][x] = v

    for _ in range(rng.randint(2, 4)):                     # mid-violet chips
        x, y = rng.randrange(16), rng.randrange(16)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1))[:rng.randint(2, 4)]:
            put(x + dx, y + dy, 3)
    for _ in range(rng.randint(1, 2) if calm else rng.randint(2, 4)):   # glassy fractures, lit, a black edge under
        x, y = rng.randrange(16), rng.randrange(16)
        dx, dy = rng.choice(((1, 1), (1, 1), (1, 0), (2, 1), (1, -1)))
        L = rng.randint(3, 6)
        pts = [(x + k * dx // (2 if dx == 2 else 1), y + k * dy // (2 if dx == 2 else 1)) for k in range(L)]
        for k, (px, py) in enumerate(pts):
            put(px, py, 4 if k < L - 1 else 3)
            put(px, py + 1, 0, only_below=4)
        hx, hy = pts[0]
        put(hx, hy, 6 if rng.random() < 0.35 else 5)
        if rng.random() < 0.4:
            put(hx - 1, hy, 5, only_below=5)
    if rng.random() < 0.45:
        put(rng.randrange(16), rng.randrange(16), 7)
    for _ in range(crying):                                 # crying obsidian: a glowing drip
        x, y = rng.randrange(2, 14), rng.randrange(1, 10)
        blob = [(0, 0), (1, 0), (0, 1), (1, 1)][:rng.randint(2, 4)] + [(-1, 0), (0, -1)][:rng.randint(0, 2)]
        for bx, by in blob:
            if 0 <= x + bx < 16 and 0 <= y + by < 16:
                cry[y + by][x + bx] = 3
        cry[y][x] = 5
        cry[y][x + 1] = 4
        for k in range(1, rng.randint(2, 5)):
            if y + 1 + k < 16:
                cry[y + 1 + k][x] = 2 if k < 3 else 1
    return t, cry


class Face:
    """A w x h texel grid for one face of a box (row 0 at the top for side faces)."""

    def __init__(self, w, h, seed, crying=None, calm=False, shift=0):
        self.w, self.h = w, h
        self.t = [[0] * w for _ in range(h)]
        self.c = [[None] * w for _ in range(h)]
        crying = crying or {}
        for by in range((h + 15) // 16):
            for bx in range((w + 15) // 16):
                bt, bc = obsidian_block(seed * 131 + bx * 17 + by * 7919, crying.get((bx, by), 0), calm)
                for y in range(16):
                    for x in range(16):
                        X, Y = bx * 16 + x, by * 16 + y
                        if X < w and Y < h:
                            self.t[Y][X] = max(0, min(7, bt[y][x] + shift))
                            self.c[Y][X] = bc[y][x]
        self.rng = random.Random(seed * 7 + 3)

    # ---- basic access
    def ok(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def put(self, x, y, v):
        if self.ok(x, y):
            self.t[y][x] = max(0, min(7, v))
            self.c[y][x] = None

    def add(self, x, y, dv, lo=0, hi=7):
        if self.ok(x, y) and self.c[y][x] is None:
            self.t[y][x] = max(lo, min(hi, self.t[y][x] + dv))

    def glow(self, x, y, v):
        if self.ok(x, y):
            self.c[y][x] = max(0, min(7, v))

    # ---- block edges
    def side_edges(self, lip=2, seam=2, corners=True):
        """A side face of a mass: lit lip along the top, a dark seam along the bottom, darker vertical corners."""
        for x in range(self.w):
            for k in range(lip):
                self.add(x, k, lip - k, lo=2 + (1 if k == 0 else 0))
            if self.c[0][x] is None and self.rng.random() < 0.12:     # chipped: a few glassy texels on the lip
                self.t[0][x] = 6
            for k in range(seam):
                y = self.h - 1 - k
                if self.ok(x, y) and self.c[y][x] is None:
                    self.t[y][x] = min(self.t[y][x], k)
        if corners:
            for y in range(lip, self.h - seam):
                self.add(0, y, 1)
                self.add(self.w - 1, y, -1)

    def top_edges(self, ring=1):
        """A top face: lit all over, a brighter rim, a few pebbles."""
        for y in range(self.h):
            for x in range(self.w):
                self.add(x, y, 1)
                if x < ring or y < ring or x >= self.w - ring or y >= self.h - ring:
                    self.add(x, y, 1, lo=3)

    # ---- carvings
    def groove(self, x0, y0, x1, y1, lit_below=True):
        """A carved channel (inclusive rect) cut dark, its lower lip lit."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, 0 if y > y0 else 1)
        if lit_below:
            for x in range(x0, x1 + 1):
                self.put(x, y1 + 1, 4)

    def stamp(self, art, x0, y0, key):
        """Pixel art: key maps a char to ("t", tone) or ("c", crying tone)."""
        for ry, row in enumerate(art):
            for rx, ch in enumerate(row):
                if ch in key:
                    kind, v = key[ch]
                    (self.put if kind == "t" else self.glow)(x0 + rx, y0 + ry, v)

    def fissure(self, pts, width=1, hot=4, seed=0):
        """A glowing crack along a polyline: a black rim, a crying-obsidian core, brightest in the middle."""
        rng = random.Random(seed)
        cells = []
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n = max(abs(xb - xa), abs(yb - ya), 1)
            for k in range(n + 1):
                cells.append((round(xa + (xb - xa) * k / n), round(ya + (yb - ya) * k / n)))
        seen = set()
        for x, y in cells:
            for dx in range(-1, width + 1):
                for dy in (-1, 0, 1):
                    if (x + dx, y + dy) not in cells:
                        if self.ok(x + dx, y + dy) and self.c[y + dy][x + dx] is None:
                            self.t[y + dy][x + dx] = min(self.t[y + dy][x + dx], 0 if dy >= 0 else 1)
        for i, (x, y) in enumerate(cells):
            mid = 1.0 - abs(i / max(1, len(cells) - 1) - 0.5) * 2
            v = 1 + int(round(mid * (hot - 1))) + (1 if rng.random() < 0.15 else 0)
            for dx in range(width):
                if (x + dx, y) not in seen:
                    self.glow(x + dx, y, v)
                    seen.add((x + dx, y))

    def tear(self, x, y0, length, seed=0):
        """Crying obsidian running down from (x, y0): a bright head, a trail that breaks up as it goes."""
        rng = random.Random(seed)
        y = y0
        for k in range(length):
            if k > 2 and rng.random() < 0.18:
                y += 1
                continue
            v = 5 if k == 0 else 4 if k < 3 else 3 if k < length * 0.6 else 2
            self.glow(x, y, v)
            self.add(x + 1, y, -2)
            if k % 5 == 4 and rng.random() < 0.5:
                x += rng.choice((-1, 1))
            y += 1
        self.glow(x, y, 3)
        self.glow(x, y + 1, 4)            # the drop at its end

    def rows(self):
        return ["".join("abcdefgh"[self.c[y][x]] if self.c[y][x] is not None else str(self.t[y][x])
                        for x in range(self.w)) for y in range(self.h)]


def box_stamps(size, faces):
    """lowpix stamps for a box from {face name: Face}."""
    return [{"face": n, "at": "top-left", "art": f.rows(), "key": KEY} for n, f in faces.items()]


FACE_DIMS = {"front": lambda w, h, d: (w, h), "back": lambda w, h, d: (w, h), "left": lambda w, h, d: (d, h),
             "right": lambda w, h, d: (d, h), "top": lambda w, h, d: (w, d), "bottom": lambda w, h, d: (w, d)}
# a little face shading baked in (the game shades faces as well)
FACE_SHIFT = {"front": 0, "back": -1, "left": 0, "right": -1, "top": 1, "bottom": -2}


def mass(size, seed, crying=None, carve=None, calm=False, lip=2, seam=2):
    """Stamps for one obsidian mass: every face tiled and edged, then `carve(face_name, Face)` for its carvings."""
    w, h, d = size
    faces = {}
    for k, (name, dims) in enumerate(FACE_DIMS.items()):
        fw, fh = dims(w, h, d)
        f = Face(fw, fh, seed * 13 + k * 101, (crying or {}).get(name), calm and name not in ("top", "bottom"),
                 FACE_SHIFT[name])
        if name in ("top",):
            f.top_edges()
        elif name != "bottom":
            f.side_edges(lip, seam)
        if carve:
            carve(name, f)
        faces[name] = f
    return box_stamps(size, faces)


# ======================================================================= glyphs (original, 5 x 7)
GLYPHS = [
    ["#.#.#", "#.#.#", "#####", "..#..", "..#..", ".###.", "..#.."],
    [".....", ".###.", "#.#.#", ".###.", "..#..", "..#..", ".###."],
    ["###..", "..#..", "..###", "....#", "..###", "..#..", "###.."],
    ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    ["####.", "...#.", ".#.#.", ".#.#.", ".###.", ".#...", ".#..."],
    ["..#..", ".#.#.", "#.#.#", ".#.#.", "..#..", "..#..", "#####"],
    ["..#..", ".###.", "#.#.#", "..#..", "..#..", ".#.#.", "#...#"],
    ["#####", "#.#.#", "#.#.#", ".....", "..#..", ".###.", "#.#.#"],
    ["#....", "##...", "#.#..", "#..#.", "#.#..", "##...", "#...."],
    [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
    ["..#..", "..#..", "#.#.#", "#####", "#.#.#", "..#..", "..#.."],
    ["###.#", "#...#", "#.###", "#....", "#.###", "#...#", "###.#"],
]


def rune_band(f, y0, seed, step=9, x_pad=4, bright=(1, 4)):
    """A carved band of glowing glyphs across a side face, rows y0..y0+10: a dark channel with lit lips."""
    rng = random.Random(seed)
    f.groove(0, y0, f.w - 1, y0 + 10)
    picks = list(range(len(GLYPHS)))
    rng.shuffle(picks)
    x, k = x_pad, 0
    while x + 5 <= f.w - x_pad + 1:
        g = GLYPHS[picks[k % len(picks)]]
        v = bright[1] if k % 3 == 1 else bright[0] + 2
        for gy, row in enumerate(g):
            for gx, ch in enumerate(row):
                if ch == "#":
                    f.glow(x + gx, y0 + 2 + gy, v - (1 if gy in (0, 6) else 0))
        x += step
        k += 1
