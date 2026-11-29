#!/usr/bin/env python3
"""Round-2 End art (mods/winterworks/docs/ROUND_2.md sections 3.3-3.4): the End Bloom and End Bulb redrawn as a weird
alien root bloom, End Pollen, the Stew of Eclipse, the asteroid glider's 2D icon and the glider trail and pollen
particles. 16 x 16, vanilla style (winterworks_end_pixels.py's rules: a few hand-picked tones per material, light from
the top-left, a 1-pixel outline in a darker shade of the thing's own colour, no blur, no noise soup).

    python examples/src/winterworks_end_pixels.py               # writes these along with every other End texture
    python examples/src/winterworks_end_gear_pixels.py DIR      # just these, previewed at 8x into DIR

Shapes are drawn as small signed-distance blobs shaded by a sphere normal against the top-left light and quantised
onto the ramps (the bulb, the bloom's flesh, pollen grains, the stew), and hand-placed pixel polylines (roots and
tendrils, each a pale bone ramp: dark underside, lit top, a darker outline where it crosses the bloom); the pixels that
must be exact (eyes of pollen glints, the eclipse in the stew, highlights) are stamped by hand.

* **End Bulb** (item): a plump violet bulb, ribbed into lobes, crowned with two curling tendrils and trailing a tangle
  of pale roots, dusted with glowing gold pollen.
* **End Bloom** (block, a cross): roots splay out of the ground and twist up as pale tendrils round the bloom. Closed
  (no eclipse): the bulb is shut tight in a cage of tendrils. Open (eclipse): the bulb has split into four fleshy
  violet petals curled back round a glowing heart of pollen. Open and bare (shorn): the petals round an empty dark cup.
  The glow overlay (emissive, 4 frames) is the pollen heart and the pollen dust alone. The inventory icon is the open
  bloom, as vanilla flowers use their block texture.
* **End Pollen**: a little heap of glowing gold pollen grains with violet-shadowed undersides and a twinkle.
* **Stew of Eclipse**: a wooden bowl of deep violet stew with the eclipse floating in it: a dark disc in a gold-violet
  ring, flecks of chorus and pollen.
* **End Glider icon**: the asteroid glider seen from the front: meteorite fragments strung on violet energy wings over a
  rocky bar.
* **Particles**: glider_rock (four tumbling chips of meteorite), glider_spark (a violet spark, shrinking), glider_ember
  (a hot ember, cooling; the game stretches it into a streak), end_pollen (a gold grain that twinkles).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

N = 16
YY, XX = np.mgrid[0:N, 0:N].astype(float)


def rgba(c):
    if c is None:
        return (0, 0, 0, 0)
    c = c.lstrip("#")
    if len(c) == 6:
        c += "ff"
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4, 6))


# ---------------------------------------------------------------------- palettes (dark -> light)
BULB = ["#240b3c", "#3c1462", "#561d86", "#7128a8", "#8e3ec6", "#ad62dc", "#cb91ec", "#e8c6f8"]   # violet flesh
ROOT = ["#2e2228", "#4b3b42", "#6f5e63", "#968489", "#bcabaa", "#ddd0c8", "#f3ece2"]              # pale bone roots
POLLEN = ["#6b3d12", "#a8661c", "#dc9a2c", "#f6c84c", "#ffe68a", "#fff8d0"]                       # glowing gold
STEW = ["#170722", "#2a0c3c", "#421458", "#5e1e74", "#7c2c8e", "#9b44a6"]                         # violet broth
WOOD = ["#2b170c", "#47270f", "#653913", "#87501d", "#a86a2b", "#c4863e"]                         # the bowl
ROCK = ["#120d0f", "#1e1719", "#2d2426", "#3e3335", "#544648", "#6e5f5f", "#8a7c78"]              # meteorite crust
ENERGY = ["#2a0f5c", "#4a1a98", "#6e2ccf", "#9452ec", "#b886f8", "#dcc0ff", "#f6ecff"]            # violet energy
HOT = ["#5a1206", "#a2280c", "#e0581c", "#ff9238", "#ffcf6a", "#fff4c4"]                          # embers
DIRT = ["#3a2f2a"]


def blank():
    return np.zeros((N, N, 4), np.uint8)


def put_px(A, x, y, c):
    x, y = int(x), int(y)
    if 0 <= x < A.shape[1] and 0 <= y < A.shape[0]:
        A[y, x] = rgba(c) if isinstance(c, str) else c


def stamp(A, x0, y0, rows, key):
    """Hand-placed pixels: rows of characters ('.' and ' ' skip) from (x0, y0)."""
    for dy, row in enumerate(r for r in rows.strip("\n").splitlines() if r.strip()):
        row = row.strip()
        for dx, ch in enumerate(row):
            if ch in ". ":
                continue
            put_px(A, x0 + dx, y0 + dy, key[ch])


def outline(A, col, diag=False):
    """A 1-pixel outline round the opaque pixels (in `col`)."""
    m = A[..., 3] > 0
    ring = np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    if diag:
        ring |= np.roll(np.roll(m, 1, 0), 1, 1) | np.roll(np.roll(m, -1, 0), -1, 1)
    ring &= ~m
    ring[0, :] &= m[1, :] | m[0, :]                      # (no wrap-around from the far edge)
    B = A.copy()
    B[ring] = rgba(col)
    return B


def lit_blob(mask, cx, cy, rx, ry, ramp, lo=1, hi=None, light=(-0.62, -0.72, 0.55), gain=1.0, bias=0.0):
    """Tones for a rounded blob: a sphere normal from the blob's centre and radii, lit from the top-left, mapped onto
    ramp indices lo..hi (inclusive). Returns an int array (-1 outside the mask)."""
    hi = len(ramp) - 1 if hi is None else hi
    u = (XX + 0.5 - cx) / rx
    v = (YY + 0.5 - cy) / ry
    z = np.sqrt(np.clip(1 - u * u - v * v, 0.05, 1))
    L = np.array(light, float)
    L /= np.linalg.norm(L)
    d = (u * L[0] + v * L[1] + z * L[2]) / np.sqrt(u * u + v * v + z * z)
    t = np.clip(0.5 + 0.5 * d * gain + bias, 0, 1)
    I = np.round(lo + t * (hi - lo)).astype(int)
    return np.where(mask, I, -1)


def paint(A, I, ramp):
    for k, c in enumerate(ramp):
        A[I == k] = rgba(c)
    return A


def line_px(x0, y0, x1, y1):
    pts, n = [], int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for k in range(n + 1):
        u = k / n
        p = (int(math.floor(x0 + (x1 - x0) * u + 0.5)), int(math.floor(y0 + (y1 - y0) * u + 0.5)))
        if not pts or pts[-1] != p:
            pts.append(p)
    return pts


def path_px(pts):
    out = []
    for a, b in zip(pts, pts[1:]):
        for p in line_px(*a, *b):
            if not out or out[-1] != p:
                out.append(p)
    return out


def root(A, pts, base=2, tip=5, shade_below=True, under=None):
    """A pale root or tendril along a polyline: darker at its base, paler toward its tip, with a shaded pixel under
    each step where it runs sideways (so it reads as round). `under`: only over transparent pixels (behind things)."""
    px = path_px(pts)
    n = max(1, len(px) - 1)
    for i, (x, y) in enumerate(px):
        if under and A[y % N, x % N, 3]:
            continue
        tone = int(round(base + (tip - base) * i / n))
        put_px(A, x, y, ROOT[tone])
    if shade_below:
        for i, (x, y) in enumerate(px):
            if 0 <= y + 1 < N and 0 <= x < N and not A[y + 1, x, 3] and (x, y + 1) not in px and i not in (0, len(px) - 1):
                if abs(px[min(i + 1, len(px) - 1)][1] - px[max(i - 1, 0)][1]) <= 1:
                    put_px(A, x, y + 1, ROOT[max(0, int(round(base + (tip - base) * i / n)) - 2)])
    return px


# ====================================================================== hand grids
def grid(rows, key):
    """An ASCII grid (one character per pixel, '.' transparent) -> RGBA; checks it is 16 x 16."""
    lines = [ln.strip() for ln in rows.strip("\n").splitlines() if ln.strip()]
    assert len(lines) == N and all(len(ln) == N for ln in lines), [len(ln) for ln in lines]
    A = blank()
    for y, ln in enumerate(lines):
        for x, ch in enumerate(ln):
            if ch != ".":
                A[y, x] = rgba(key[ch])
    return A


def ramp_key(**ramps):
    """key(b=("1234567", BULB)) -> {"1": BULB[1], ...}: each character names a ramp index (its position + offset)."""
    out = {}
    for _, (chars, ramp, first) in ramps.items():
        for i, ch in enumerate(chars):
            out[ch] = ramp[first + i]
    return out


# the shared key: o / 1-7 the bulb's violet flesh (o its outline), r / a-e pale bone roots (r their outline), p q P
# glowing gold pollen, k the dark of an empty cup
KEY = {**ramp_key(b=("o1234567", BULB, 0), r=("r.abcde", ROOT, 0), p=("pqP", POLLEN, 3)), "k": "#12061e",
       "s": "#5c4a52"}
del KEY["."]

# ====================================================================== the End Bulb
# A plump bulb in three lobes (a groove each side of the middle one), lit from the top-left, crowned by two pale
# tendrils springing from its tip and curling outward, a tangle of root hairs below, dusted with glowing pollen.
END_BULB = """
...de......ed...
..e..d....d..e..
......c..c......
.......cc.......
.......oo.......
......o65o......
.....o7653o.....
....o6754o3o....
...o6765p4o2o...
..o676544o3q2o..
..o5765p4o322o..
..o465443o221o..
..o4p4432o211o..
...o34332o11o...
....aoo2211oob..
...b.c.ab.c.b...
"""


def end_bulb():
    return grid(END_BULB, KEY)


# ====================================================================== the End Bloom (a cross)
# Every stage stands on the same tangle: pale roots splaying out of the ground from a short stalk, and tendrils
# twisting up round the bloom.
ROOTS = """
.......bc.......
......abba......
...cbc.ab.cbc...
.dc...a..b...cd.
"""
BLOOM_CLOSED = """
................
........dc......
.......c..d.....
......oob..c....
.....o765o..c...
....co7654o.b...
....bo6754ob....
...c.o6543oc....
...b.co543o.c...
....c.bo2ob..b..
.....c.oob..c...
......c.bc.c....
""" + ROOTS
BLOOM_OPEN = """
.....d....d.....
..p...c..c...p..
.3....oooo....3.
.43..o6576o..43.
.o53o66pPq7o365.
..o5o6pPPqp7o5o.
..o54opqPpqo45o.
...o54ppqqo45o..
...bo5444445oc..
....co332222oc..
.....bo2222ob...
......cooooc....
""" + ROOTS
BLOOM_BARE = """
.....d....d.....
..c...c..c...c..
.3....oooo....3.
.43..o6576o..43.
.o53o6kkkk7o365.
..o5o6kkkkk7o5o.
..o54okkkkko45o.
...o54kkkko45o..
...bo5444445oc..
....co332222oc..
.....bo2222ob...
......cooooc....
""" + ROOTS


def bloom_closed():
    return grid(BLOOM_CLOSED, KEY)


def bloom_open(bare=False):
    """The bulb split into petals curled back round a glowing heart of pollen (or, shorn, an empty dark cup)."""
    return grid(BLOOM_BARE if bare else BLOOM_OPEN, KEY)


def bloom_glow(frame):
    """The emissive overlay: the open bloom's pollen heart and dust, brightening and dimming over four frames."""
    A = blank()
    lines = [ln.strip() for ln in BLOOM_OPEN.strip("\n").splitlines() if ln.strip()]
    shift = (-1, 0, 1, 1)[frame]
    for y, ln in enumerate(lines):
        for x, ch in enumerate(ln):
            if ch in "pqP":
                k = {"p": 2, "q": 3, "P": 4}[ch] + shift
                if y < 3 and (x + frame) % 2:
                    continue   # the drifting dust twinkles
                A[y, x] = rgba(POLLEN[int(np.clip(k, 0, len(POLLEN) - 1))])
    return A


# ====================================================================== End Pollen
# A little heap of glowing gold grains, rounder and paler on top, violet-brown in the hollows, a twinkle above.
END_POLLEN = """
................
................
........w.......
.......wWw......
........w.......
................
.....oo.........
....o43o..oo....
....o32ooo43o...
...oo21o433o2o..
..o432oo32ooo2o.
..o321o4322o21o.
.o4321o3221o1o..
.o3211o2111oo...
..oooooooooo....
................
"""


def end_pollen():
    key = {"o": POLLEN[0], "1": "#8a4a2c", "2": POLLEN[2], "3": POLLEN[3], "4": POLLEN[4], "w": POLLEN[4],
           "W": POLLEN[5]}
    return grid(END_POLLEN, key)


# ====================================================================== Stew of Eclipse
# A wooden bowl (lit rim, shaded belly) of deep violet stew with the eclipse floating in it: a black disc ringed with
# gold, a rim of violet light, flecks of chorus; two wisps of violet steam.
STEW_GRID = """
................
....v.....V.....
.....V...v......
......aYa.......
.....Y000Y......
..ooY00000Yooo..
.oHHY00000YhhGo.
oh223Y000Y33221o
oh2334aYa344321o
.ow1223443322wo.
.oW1112222111wo.
..oWWwwwwwwwwo..
...oWwwwwwwwo...
....ooWwwwoo....
......oooo......
................
"""


def stew_of_eclipse():
    key = {"o": WOOD[0], "H": WOOD[5], "h": WOOD[4], "G": WOOD[3], "W": WOOD[3], "w": WOOD[2],
           "1": STEW[1], "2": STEW[2], "3": STEW[3], "4": STEW[4], "Y": POLLEN[3], "a": "#c58a3a", "0": "#0b0412",
           "v": "#9b6cc8", "V": "#c7a6e8"}
    return grid(STEW_GRID, key)


# ====================================================================== the asteroid glider icon
# Seen from the front: lumps of meteorite along the leading edges of two violet energy wings in a shallow V, the core
# crystal glowing at the keel, two rock struts down to a rocky bar. Drawn as the left half, mirrored.
GLIDER_HALF = """
........
LQ......
Qqr.....
qrE.....
.EEeLQ..
.eEEQqr.
..eeeqrL
...eEeQq
....eeVW
.....eUs
......s.
.....s..
....s...
..LQQQQQ
..qrrrrr
........
"""


def glider_icon():
    key = {"L": ROCK[6], "Q": ROCK[5], "q": ROCK[4], "r": ROCK[3], "e": ENERGY[2], "E": ENERGY[4], "s": ROCK[4],
           "U": ENERGY[3], "V": ENERGY[5], "W": ENERGY[6]}
    half = [ln.strip() for ln in GLIDER_HALF.strip("\n").splitlines()]
    return outline(grid("\n".join(h + h[::-1] for h in half), key), "#140a1e")


# ====================================================================== particles
def glider_rock_frames():
    shapes = ["""
        .ab.
        abcb
        bcbd
        .dd.
        """, """
        ab.
        bcb
        .bd
        """, """
        .ab
        abd
        bd.
        """, """
        abb.
        bcbd
        .bd.
        """]
    out = []
    for art in shapes:
        A = blank()
        stamp(A, 6, 6, art, {"a": ROCK[6], "b": ROCK[4], "c": ROCK[5], "d": ROCK[2]})
        rows = [r.strip() for r in art.strip("\n").splitlines()]
        put_px(A, 6 + len(rows[0]) - 2, 6 + len(rows) - 2, ENERGY[3])      # a violet glint in a crack
        out.append(outline(A, ROCK[0]))
    return out


def spark_frames(ramp):
    arts = [("""
        ...a...
        ...b...
        .abcba.
        ...b...
        ...a...
        """, {"a": ramp[1], "b": ramp[3], "c": ramp[5]}),
            ("""
        ..a..
        .abа.
        ..a..
        """.replace("а", "a"), {"a": ramp[2], "b": ramp[5]}),
            ("""
        .a.
        aba
        .a.
        """, {"a": ramp[1], "b": ramp[4]}),
            ("""
        ab
        ba
        """, {"a": ramp[1], "b": ramp[3]}),
            ("""
        a
        """, {"a": ramp[2]})]
    out = []
    for art, key in arts:
        A = blank()
        rows = [r.strip() for r in art.strip("\n").splitlines()]
        stamp(A, 8 - (len(rows[0]) + 1) // 2, 8 - (len(rows) + 1) // 2, art, key)
        out.append(A)
    return out


def pollen_frames():
    out = []
    for k, art in enumerate(["""
        .a.
        abc
        .b.
        """, """
        ..a..
        .abc.
        acXca
        .cbc.
        ..a..
        """, """
        .a.
        acb
        .b.
        """, """
        ab
        bb
        """]):
        A = blank()
        rows = [r.strip() for r in art.strip("\n").splitlines()]
        stamp(A, 8 - (len(rows[0]) + 1) // 2, 8 - (len(rows) + 1) // 2, art,
              {"a": POLLEN[2], "b": POLLEN[3], "c": POLLEN[4], "X": POLLEN[5]})
        out.append(A)
    return out


PARTICLES = {}


def particles():
    PARTICLES["glider_rock"] = glider_rock_frames()
    PARTICLES["glider_spark"] = spark_frames(ENERGY)
    PARTICLES["glider_ember"] = spark_frames(HOT)
    PARTICLES["end_pollen"] = pollen_frames()
    return PARTICLES


# ====================================================================== into winterworks_end_pixels
def register(P):
    """Draws everything into winterworks_end_pixels' OUT / JSON (module `P`)."""
    P.item("end_bulb", end_bulb())
    P.block("end_bloom_closed", bloom_closed(), tiles=False)
    opened = bloom_open()
    P.block("end_bloom_open", opened, tiles=False)
    P.block("end_bloom_open_bare", bloom_open(bare=True), tiles=False)
    P.item("end_bloom", opened)
    P.animated("textures/block/end_bloom_glow.png", [bloom_glow(f) for f in range(4)], frametime=4,
               order=[0, 1, 2, 3, 3, 2, 1, 0], interpolate=True, tiles=False)
    P.item("end_pollen", end_pollen())
    P.item("stew_of_eclipse", stew_of_eclipse())
    P.item("end_glider_icon", glider_icon())
    for name, frames in particles().items():
        for i, F in enumerate(frames):
            P.put(f"textures/particle/{name}_{i}.png", F)
        P.JSON[f"particles/{name}.json"] = {"textures": [f"winterworks:{name}_{i}" for i in range(len(frames))]}


def preview(dst):
    from PIL import Image
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    cells = [("end_bulb", end_bulb()), ("bloom_closed", bloom_closed()), ("bloom_open", bloom_open()),
             ("bloom_bare", bloom_open(bare=True)), ("bloom_glow", bloom_glow(2)), ("end_pollen", end_pollen()),
             ("stew_of_eclipse", stew_of_eclipse()), ("end_glider_icon", glider_icon())]
    for name, frames in particles().items():
        for i, F in enumerate(frames):
            cells.append((f"{name}_{i}", F))
    s, cols = 8, 4
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * (N * s * 2 + 24), rows * (N * s + 24)), (34, 32, 40, 255))
    for k, (name, A) in enumerate(cells):
        im = Image.fromarray(np.ascontiguousarray(A), "RGBA").resize((N * s, N * s), Image.NEAREST)
        x, y = (k % cols) * (N * s * 2 + 24), (k // cols) * (N * s + 24)
        chk = Image.new("RGBA", (N * s, N * s), (90, 90, 96, 255))
        for cy in range(0, N * s, s * 2):
            for cx in range(0, N * s, s * 2):
                chk.paste((120, 120, 126, 255), (cx, cy, cx + s, cy + s))
                chk.paste((120, 120, 126, 255), (cx + s, cy + s, cx + 2 * s, cy + 2 * s))
        chk.alpha_composite(im)
        sheet.paste(chk, (x, y))
        sheet.alpha_composite(im, (x + N * s + 4, y))
    sheet.save(dst / "end_gear_pixels.png")
    print(dst / "end_gear_pixels.png")


if __name__ == "__main__":
    preview(sys.argv[1] if len(sys.argv) > 1 else "out/end_gear_pixels")
