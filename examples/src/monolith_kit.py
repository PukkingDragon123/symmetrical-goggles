"""Shared paint for the Monolith boss (monolith.py) and its giant hands (monolith_hand.py), at density 2.

Glassy obsidian the way the first Monolith (git 7593339) painted it, richer: conchoidal facets bevelled by the light,
fine dark fractures with lit lips, worn and chipped glassy edges, a few hair-thin crying-obsidian seams, and wet glints
along the lit edges (the lowpix layer ops below). Over that go the hand-placed carvings, as stamps (one character per
texel; the keys are below): engraved glowing runes, great glowing fissures with black lips, crying-obsidian veins and
tear trails, the eye sockets, and the flat-painted eyes themselves (an almond of violet fire under a heavy lid, a
glowing iris with a slit pupil).

Every crying-obsidian and eye texel is in a glow ramp (`crying`, `eye`), so it also goes into the model's _glow
texture: the game draws it at full brightness and pulses it.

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
PALETTE = {"obsidian": OBSIDIAN, "crying": CRYING, "eye": EYE, "endstone": ENDSTONE, "purpur": PURPUR}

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


def tear(h, seed, width=2):
    """Crying obsidian running down: a bright head, a trail that thins and breaks up, a drop at its end (w = width + 2
    texels; a dark wet shadow on its right). Keys: CRACK_KEY."""
    rng = random.Random(seed)
    w = width + 3
    g = [["."] * w for _ in range(h)]
    x = 1
    for y in range(h - 2):
        t = y / max(1, h - 3)
        if t > 0.25 and rng.random() < 0.12:
            continue                                    # a break in the trail
        v = 6 if y < 2 else 5 if t < 0.2 else 4 if t < 0.55 else 3 if t < 0.8 else 2
        wd = width if t < 0.6 else 1
        for dx in range(wd):
            g[y][x + dx] = str(v - dx)
        g[y][x + wd] = "k"
        if y % 6 == 5 and rng.random() < 0.4:
            x = max(1, min(w - wd - 2, x + rng.choice((-1, 1))))
    g[h - 2][x] = "5"
    g[h - 1][x] = "4"
    return ["".join(r) for r in g]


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
def eye_art(W, H, dip=0.26):
    """W x H texels: an almond of violet fire under a heavy lid. The upper edge dips in the middle (a glare), a dark
    crease all round, the top darkened in the lid's shadow, hottest low in the middle, a lit lower rim, the corners
    sunk. Keys: k crease, l m lid shadow, s S T body (T hottest), L lower rim; all but k in the `eye` ramp."""
    rows = []
    for y in range(H):
        row = []
        for x in range(W):
            u = (x + 0.5 - W / 2) / (W / 2)
            v = (y + 0.5 - H / 2) / (H / 2)
            lim = (1.0 - min(1.0, abs(u)) ** 1.55) ** 0.85 if abs(u) < 1 else 0.0
            top = -lim + dip * max(0.0, 1.0 - abs(u) * 1.25) * lim
            bot = lim * 0.94
            if v < top or v > bot:
                row.append(".")
                continue
            span = max(bot - top, 1e-6)
            f = (v - top) / span                                   # 0 at the lid, 1 at the lower edge
            edge = min(v - top, bot - v) * H / 2                     # texels from the outline
            if edge < 1.0 or abs(u) > 0.94:
                row.append("k")
            elif f < 0.2:
                row.append("l")
            elif f < 0.34 or abs(u) > 0.8:
                row.append("m")
            elif edge < 2.0 and f > 0.7:
                row.append("L")
            elif abs(u) > 0.55 or f < 0.48:
                row.append("s")
            elif abs(u) > 0.3:
                row.append("S")
            else:
                row.append("T")
        rows.append("".join(row))
    return rows


EYE_KEY = {"k": "obsidian:0", "l": "eye:1", "m": "eye:2", "s": "eye:3", "S": "eye:4", "T": "eye:5", "L": "eye:6"}


def iris_art(D):
    """D x D texels: a glowing iris disc: a dark limbal ring, fibred violet, a hot collarette, a black slit pupil with
    a white-hot rim, a catch-light up and to the left. Keys: o i j J c h p W (eye ramp, pupil obsidian)."""
    rows = []
    c = D / 2.0
    R = D / 2.0
    for y in range(D):
        row = []
        for x in range(D):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            d = math.hypot(dx, dy) / R
            if d > 1.0:
                row.append(".")
                continue
            ny = abs(dy) / (R * 0.86)
            half = 0.0 if ny >= 1 else (D * 0.07) * (1.0 - ny ** 2) ** 0.6
            if abs(dx) < half:
                row.append("p")
            elif abs(dx) < half + 1.4 and ny < 1.04:
                row.append("h")
            elif d > 0.88:
                row.append("o")
            elif d > 0.66:
                sector = int((math.atan2(dy, dx) + math.pi) / (2 * math.pi) * D * 1.4)
                row.append("j" if sector % 2 else "i")
            elif d > 0.4 or dy < 0:
                row.append("J")
            else:
                row.append("c")
        rows.append(row)
    # the catch-light: a 3 x 3 soft blob over the pupil's upper left
    gx, gy = int(c - D * 0.2), int(c - D * 0.26)
    for ox, oy, ch in ((0, 0, "W"), (1, 0, "W"), (0, 1, "W"), (1, 1, "w"), (2, 0, "w"), (0, 2, "w")):
        if rows[gy + oy][gx + ox] not in ".p":
            rows[gy + oy][gx + ox] = ch
    return ["".join(r) for r in rows]


IRIS_KEY = {"o": "eye:0", "i": "eye:2", "j": "eye:3", "J": "eye:4", "c": "eye:5", "h": "eye:6", "p": "obsidian:0",
            "W": "eye:7", "w": "eye:6"}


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
