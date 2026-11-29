"""Shared paint for the Monolith boss (monolith.py) and its giant hands (monolith_hand.py), at density 2.

Glassy obsidian the way the first Monolith (git 7593339) painted it, richer: conchoidal facets bevelled by the light,
fine dark fractures with lit lips, worn and chipped glassy edges, a few hair-thin crying-obsidian seams, and wet glints
along the lit edges (the lowpix layer ops below); meteorite with magma seams; gold. Over that go the hand-placed
carvings, as stamps (one character per texel; the keys are below): engraved glowing runes, smooth inlay bands of gold
and crystal, great glowing fissures with black lips, crying-obsidian veins, the eye sockets, the gem eyes' irises, the
End-crystal cages and the serpents' eyes.

Every crying-obsidian, eye, magma and crystal texel is in a glow ramp (GLOW_RAMPS), so it also goes into the model's
_glow texture: the game draws it at full brightness and pulses it.

Units are Minecraft pixels; density 2 (two texels per pixel), so every stamp coordinate here is in texels.
"""
import math
import random

from obsidian_kit import GLYPHS, RAMPS, engrave

# ======================================================================= ramps (darkest first)
# obsidian a touch lifted from the block (so it reads in the End's dim light), plus a pale glassy glint at the top
OBSIDIAN = ["#07040d", "#100a1c", "#1a112d", "#25193d", "#31234f", "#402e63", "#513c79", "#654e90", "#7c64a8",
            "#9e8ac8"]
CRYING = RAMPS["crying"]            # runes, veins, cracks, seams (glow)
EYE = RAMPS["eye"]                  # the eyes (glow)
ENDSTONE = RAMPS["endstone"]
PURPUR = RAMPS["purpur"]
# meteorite (as the End blocks, winterworks_end_art.py): a scorched crust and its molten glow, violet to gold
METEOR = RAMPS["meteor"]
MOLTEN = RAMPS["molten"]            # seams in the meteorite (glow)
IRON = RAMPS["iron"]                # the End-crystal cages
# the End crystals' glowing hearts: the vanilla crystal's magenta-violet (glow)
CRYSTAL = ["#3e0c55", "#6c1a86", "#a12fb4", "#cf55d8", "#ee8ef0", "#ffc6fb", "#fff2fe"]
PALETTE = {"obsidian": OBSIDIAN, "crying": CRYING, "eye": EYE, "endstone": ENDSTONE, "purpur": PURPUR,
           "meteor": METEOR, "molten": MOLTEN, "iron": IRON, "crystal": CRYSTAL, "gold": RAMPS["gold"]}
GLOW_RAMPS = ["crying", "eye", "molten", "crystal"]

# ======================================================================= paint layers
OBS_RIM = {"light": 1, "dark": 1, "light_shift": 2.4, "dark_shift": -1.0, "outline": "dark"}
FLAT_RIM = {"light": 0, "dark": 0}
# glassy obsidian: big conchoidal facets bevelled by the light, smaller chips, fine dark fractures with lit lips
FACETS = {"id": "facets", "op": "patches", "scale": 5.5, "threshold": 0.56, "shift": 1.1,
          "bevel": {"shadow": 1, "highlight": 1, "shadow_shift": -1.2, "highlight_shift": 2.6}}
FACETS2 = {"id": "facets2", "op": "patches", "scale": 2.6, "threshold": 0.63, "shift": -0.7, "seed": 5,
           "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.6}}
FRACTURES = {"id": "fractures", "op": "cracks", "scale": 7.0, "width": 0.02, "shift": -1.9,
             "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.5}}
SEAMS = {"id": "seams", "op": "cracks", "scale": 13.0, "width": 0.014, "threshold": 0.66, "ramp": "crying", "tone": 3.0,
         "seed": 9, "bevel": {"shadow": 1, "highlight": 0, "shadow_shift": -1.5}}
WEAR = {"id": "wear", "op": "wear", "width": 2, "density": 0.3, "shift": 2.2}
GLINT = {"id": "glint", "op": "gloss", "post": True, "dash": True, "length": 3, "inset": 1, "density": 0.55,
         "shift": 3.0, "ramps": ["obsidian"]}
SHADE_LOW = {"id": "shade_low", "op": "gradient", "axis": "y", "amount": 0.7}


def obsidian(tone=3.4, extra=(), stamps=None, seams=True, rim=None, **kw):
    """A paint style: glassy obsidian (facets, chips, fractures, worn edges, glints), optional crying seams."""
    layers = [FACETS, FACETS2, FRACTURES] + ([SEAMS] if seams else []) + [WEAR] + list(extra) + [GLINT]
    d = {"ramp": "obsidian", "tone": tone, "rim": rim or OBS_RIM, "layers": layers}
    if stamps:
        d["stamps"] = stamps
    d.update(kw)
    return d


# ======================================================================= stamp keys
# runes: glowing strokes (r, hot R) in a dark groove (g), channel walls (w)
RUNE_KEY = {"r": "crying:3", "R": "crying:5", "g": "obsidian:0", "w": "obsidian:1"}
# fissures and veins: black lips (k), a dark rim (K), crying tones 1..7 (hottest 7)
CRACK_KEY = {"k": "obsidian:0", "K": "obsidian:1"}
CRACK_KEY.update({str(i): f"crying:{i}" for i in range(8)})


def scale_art(rows, k):
    """Each texel becomes k x k."""
    return ["".join(ch * k for ch in row) for row in rows for _ in range(k)]


def rune_row(n, seed, scale=2, gap=2, bright_every=3):
    """`n` engraved glyphs side by side (an inscription), each `scale` x its 7 x 9 engraving, `gap` texels apart."""
    rng = random.Random(seed)
    picks = list(range(len(GLYPHS)))
    rng.shuffle(picks)
    gl = [scale_art(engrave(GLYPHS[picks[k % len(picks)]], stroke="R" if (k + seed) % bright_every == 0 else "r"),
                    scale) for k in range(n)]
    return [("." * gap).join(g[y] for g in gl) for y in range(len(gl[0]))]


def rune_column(n, seed, scale=1, walls=True):
    """`n` engraved glyphs stacked in a carved channel (dark walls `w` left and right)."""
    rng = random.Random(seed)
    picks = list(range(len(GLYPHS)))
    rng.shuffle(picks)
    rows = []
    for k in range(n):
        g = scale_art(engrave(GLYPHS[picks[k % len(picks)]], stroke="R" if (k + seed) % 3 == 0 else "r"), scale)
        rows += g if k == 0 else g[scale:]
    return ["w" + r + "w" for r in rows] if walls else rows


def groove_row(w, h=3):
    """A carved channel: a dark slot with a lit lip under it (stamp rows, keys k / L)."""
    return ["k" * w] * (h - 1) + ["L" * w]


def _walk(rng, x, y, length, h, w, drift, sway=0.55):
    pts = []
    for _ in range(length):
        if not (0 <= y < h):
            break
        pts.append((x, y))
        y += 1
        if rng.random() < sway:
            x += rng.choice((-1, 1)) if rng.random() < 0.5 else drift
            x = max(2, min(w - 3, x))
    return pts


def fissure(w, h, seed, x0=None, branches=2, width=2, hot=6, cool=2, rise=False):
    """A great glowing crack down a w x h stamp (from the top row; `rise`: from the bottom): a jagged walk `width`
    texels wide, its crying-obsidian core hottest a third of the way along and cooling to `cool` at the ends, a black
    lip each side and a dark rim beyond, and side branches that thin out. Keys: CRACK_KEY."""
    rng = random.Random(seed)
    g = [["."] * w for _ in range(h)]
    main = _walk(rng, x0 if x0 is not None else w // 2, 0, h, h, w, rng.choice((-1, 1)))
    lines = [(main, width, hot)]
    for _ in range(branches):
        if len(main) > 8:
            bx, by = main[rng.randrange(3, len(main) - 4)]
            lines.append((_walk(rng, bx, by, rng.randrange(6, max(7, h // 2)), h, w, rng.choice((-1, 1)), 0.7),
                          max(1, width - 1), max(cool + 1, hot - 2)))
    core = set()
    for pts, wd, hh in lines:
        n = max(1, len(pts) - 1)
        for i, (x, y) in enumerate(pts):
            t = i / n
            v = cool + (hh - cool) * max(0.0, 1.0 - abs(t - 0.35) / 0.65)
            for dx in range(wd if t < 0.85 else 1):
                xx = x + dx
                if 0 <= xx < w:
                    cur = g[y][xx]
                    val = int(round(v)) if dx == 0 or wd == 1 else int(round(v)) - 1
                    if cur in "kK." or (cur.isdigit() and int(cur) < val):
                        g[y][xx] = str(max(1, min(7, val)))
                    core.add((xx, y))
    for (x, y) in list(core):
        for dx, dy in ((-1, 0), (1, 0), (0, 1), (-2, 0), (2, 0)):
            xx, yy = x + dx, y + dy
            if 0 <= xx < w and 0 <= yy < h and (xx, yy) not in core:
                if g[yy][xx] == "." or (g[yy][xx] == "K" and abs(dx) == 1):
                    g[yy][xx] = "k" if abs(dx) <= 1 and dy == 0 else "K"
    rows = ["".join(r) for r in g]
    return rows[::-1] if rise else rows


def veins(w, h, seed, n=3, hot=4):
    """A web of thin glowing veins over a w x h stamp (branching walks from the bottom up). Keys: CRACK_KEY."""
    rng = random.Random(seed)
    g = [["."] * w for _ in range(h)]
    for k in range(n):
        x, y = rng.randrange(2, w - 2), h - 1
        while y > 0:
            v = hot if rng.random() < 0.3 else hot - 1
            g[y][x] = str(v)
            if 0 < x + 1 < w and g[y][x + 1] == ".":
                g[y][x + 1] = "k"
            y -= 1
            if rng.random() < 0.5:
                x = max(1, min(w - 2, x + rng.choice((-1, 1))))
            if rng.random() < 0.04 and y > 4:
                bx, by = x, y
                for _ in range(rng.randrange(3, 9)):
                    bx = max(1, min(w - 2, bx + rng.choice((-1, 1))))
                    by -= 1
                    if by < 0:
                        break
                    g[by][bx] = str(hot - 2)
    return ["".join(r) for r in g]


# ======================================================================= the eyes
def socket_art(W, H):
    """The carved socket round an eye: a dark hollow stepping in, its lower rim bleeding violet light, a lit ridge
    over the top. W x H texels, transparent outside the oval. Keys: k K hollow, d dim rim, 1 2 glow rim, M lit ridge."""
    rows = []
    cx, cy = W / 2.0, H / 2.0
    for y in range(H):
        row = []
        for x in range(W):
            u = (x + 0.5 - cx) / cx
            v = (y + 0.5 - cy) / cy
            d = u * u + v * v
            if d > 1.0:
                row.append(".")
            elif d > 0.8:
                row.append("M" if v < -0.45 else ("2" if (x + y) % 4 else "1") if v > 0.3 else "d")
            elif d > 0.62:
                row.append("K" if v < 0 else "1" if v > 0.5 and (x * 7 + y) % 5 == 0 else "k")
            else:
                row.append("k")
        rows.append("".join(row))
    return rows


SOCKET_KEY = {"k": "obsidian:0", "K": "obsidian:1", "d": "obsidian:2", "1": "crying:1", "2": "crying:2",
              "M": "obsidian:7"}


# ======================================================================= the rune rings
def glyph_card(k, scale=3):
    """A rune glyph for a floating ring: strokes `scale` texels thick, hot in the middle (R), cooler at the edges
    (r), wrapped in a 1-texel haze (h). Transparent elsewhere."""
    g = GLYPHS[k % len(GLYPHS)]
    big = scale_art(["".join("#" if ch == "#" else "." for ch in row) for row in g], scale)
    H, W = len(big) + 2, len(big[0]) + 2
    out = [["."] * W for _ in range(H)]
    for y, row in enumerate(big):
        for x, ch in enumerate(row):
            if ch == "#":
                inner = all(0 <= y + dy < len(big) and 0 <= x + dx < len(row) and big[y + dy][x + dx] == "#"
                            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                out[y + 1][x + 1] = "R" if inner else "r"
    for y in range(H):
        for x in range(W):
            if out[y][x] == "." and any(0 <= y + dy < H and 0 <= x + dx < W and out[y + dy][x + dx] in "rR"
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = "h"
    return ["".join(r) for r in out]


GLYPH_KEY = {"R": "crying:6", "r": "crying:4", "h": "crying:1"}


# ======================================================================= meteorite, the eyeballs, the End-crystal cages
CRUST = {"id": "crust", "op": "patches", "scale": 4.0, "threshold": 0.55, "shift": 1.0,
         "bevel": {"shadow": 1, "highlight": 1, "shadow_shift": -1.2, "highlight_shift": 1.6}}
PITS = {"id": "pits", "op": "spots", "count": 7, "radius": [0.08, 0.2], "shift": -1.6,
        "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.4}}
MAGMA = {"id": "magma", "op": "cracks", "scale": 9.0, "width": 0.028, "threshold": 0.42, "ramp": "molten", "tone": 1.4,
         "seed": 31, "bevel": {"shadow": 1, "highlight": 0, "shadow_shift": -1.6}}
MAGMA_HOT = {"id": "magma_hot", "op": "cracks", "scale": 9.0, "width": 0.009, "threshold": 0.55, "ramp": "molten",
             "tone": 5.6, "seed": 31}
IRON_GLINT = {"id": "glint", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0, "density": 0.4,
              "shift": 2.0, "ramps": ["meteor"]}


def meteorite(tone=3.6, extra=(), stamps=None, small=False, **kw):
    """A paint style: meteorite fused into the obsidian: a scorched, pitted crust split by glowing magma seams
    (violet and rose, white-hot where they are narrowest)."""
    d = {"ramp": "meteor", "tone": tone, "rim": {"light": 1, "dark": 1, "light_shift": 1.8, "dark_shift": -1.0,
                                                  "outline": "dark"},
         "layers": [CRUST, PITS, FRACTURES] + ([dict(MAGMA, scale=3.5), dict(MAGMA_HOT, scale=3.5)] if small
                                              else [MAGMA, MAGMA_HOT]) + list(extra) + [IRON_GLINT]}
    if stamps:
        d["stamps"] = stamps
    d.update(kw)
    return d


def frame_art(n, bar=2):
    """An n x n face of an End-crystal cage: an iron-dark frame `bar` texels wide (lit on its top and left edge, dark
    on its inner lip), the middle punched out ('_')."""
    rows = []
    for y in range(n):
        row = []
        for x in range(n):
            d = min(x, y, n - 1 - x, n - 1 - y)
            if d >= bar:
                row.append("_")
            elif d == bar - 1:
                row.append("i")                    # the inner lip
            elif x == 0 or y == 0:
                row.append("L")                    # the lit outer edge
            elif d == 1:
                row.append("m")
            else:
                row.append("F")
        rows.append("".join(row))
    return rows


FRAME_KEY = {"F": "iron:2", "L": "iron:5", "i": "obsidian:1", "m": "iron:3"}


def snake_eye(w, h, x0, y0):
    """Stamp rows for a snake's eye on a head side face: a glowing slit (crying) under a dark brow ridge."""
    rows = [["."] * w for _ in range(h)]
    for dx in range(-1, 4):
        if 0 <= x0 + dx < w and 0 <= y0 - 1 < h:
            rows[y0 - 1][x0 + dx] = "k"
    for dx, dy, ch in ((0, 0, "6"), (1, 0, "5"), (2, 0, "4"), (0, 1, "4"), (1, 1, "k"), (2, 1, "3")):
        if 0 <= x0 + dx < w and 0 <= y0 + dy < h:
            rows[y0 + dy][x0 + dx] = ch
    return ["".join(r) for r in rows]


def gem_iris(D):
    """D x D texels: the iris of a gem eye: a clean glowing disc, lighter towards a soft ring round a simple dark slit,
    a thin darker rim, a polished highlight up and to the left. Keys: o J c h p W w (eye ramp; the slit obsidian)."""
    rows = []
    c = D / 2.0
    for y in range(D):
        row = []
        for x in range(D):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            d = math.hypot(dx, dy) / c
            if d > 1.0:
                row.append(".")
                continue
            ny = abs(dy) / (c * 0.8)
            half = 0.0 if ny >= 1 else (D * 0.06) * (1.0 - ny ** 2) ** 0.5
            if abs(dx) < half:
                row.append("p")
            elif d > 0.9:
                row.append("o")
            elif abs(dx) < half + 1.5 and ny < 1.05:
                row.append("h")
            elif d < 0.55:
                row.append("c")
            else:
                row.append("J")
        rows.append(row)
    gx, gy = int(c - D * 0.32), int(c - D * 0.34)
    for ox, oy, ch in ((0, 0, "W"), (1, 0, "W"), (2, 0, "w"), (0, 1, "W"), (1, 1, "w"), (0, 2, "w")):
        if rows[gy + oy][gx + ox] not in ".p":
            rows[gy + oy][gx + ox] = ch
    return ["".join(r) for r in rows]


GEM_IRIS_KEY = {"o": "eye:2", "J": "eye:4", "c": "eye:5", "h": "eye:6", "p": "obsidian:0", "W": "eye:7", "w": "eye:6"}


def inlay_band(W, runes=0, seed=0):
    """A smooth carved band W texels wide: gold trims either side of a glowing crystal line (with `runes` engraved
    glyphs between two lines when asked), a lit lip under it. No teeth, no zigzags. Keys: k K G Y 5 6 L and the rune
    keys (r R g w)."""
    top = ["k" * W, "G" * W, "Y" * W, "6" * W, "k" * W]
    mid = []
    if runes:
        r = rune_row(runes, seed=seed, scale=1, gap=4)
        pad = (W - len(r[0])) // 2
        mid = [("K" * pad + row.replace(".", "K") + "K" * W)[:W] for row in r]
        mid += ["k" * W, "6" * W, "Y" * W, "G" * W]
    return top + mid + ["k" * W, "L" * W]


INLAY_KEY = {"k": "obsidian:0", "K": "obsidian:1", "G": "gold:5", "Y": "gold:3", "g": "obsidian:0", "5": "crying:5", "6": "crying:6",
             "L": "obsidian:7", "r": "crying:4", "R": "crying:6", "w": "obsidian:1"}
