"""Builds examples/hermit_crab.json: the Hermit Crab (Winterworks, Tides & Treasures; mods/winterworks/docs/OCEAN_UPDATE.md
section 13).

    python examples/src/hermit_crab.py examples/hermit_crab.json
    PYTHONHASHSEED=0 python -m lowpix mc export examples/hermit_crab.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/hermit_crab

A real hermit crab, cute by proportion and pose (a big borrowed shell, a small face, eyes up on long stalks), true to
the animal in anatomy:

* the **front body**: a hard orange shield (the cephalothorax, with its grooves) over a pale underside, hairy
  mouthparts, a small rostrum;
* **stalked eyes** ending in simple glossy black eyes (a little black ball with one highlight texel), short forked
  **antennules** between them and two long, banded **antennae** sweeping back;
* an **asymmetric pair of claws** (the big one on the left, as in land hermit crabs) of jointed segments (merus,
  carpus, a granular palm, a fixed finger and a hinged dactyl with dark tips);
* **four walking legs** of jointed segments, banded orange and red, ending in pointed dark tips;
* a **soft curled abdomen** (pale, wrinkled), tucked into the shell: it shows only when the crab hops out (`swap`);
* one of three **spiral gastropod shells** (the renderer shows one), each with a proper body whorl, spire, painted
  helical sutures and an aperture with a lip the crab sits in: `shell_nautilus` (a globose moon shell, glossy cream
  with rust flames, a white callus), `shell_conch` (a tall spired whelk, sandy with brown spiral bands, shoulder knobs
  and a flared rosy lip) or `shell_turtle` (a green turban, olive with tortoiseshell mottling, spiral cords and a pearly
  mouth).

Units are Minecraft pixels, density 4 (big masses on half pixels, details on quarter pixels); faces +Z, ground at
y = 0, "left" is +X. The root `crab` holds the `body` (everything that pulls into the shell) and the `shell`. Locator
`item` (a child of `claw_l`): between the big claw's fingers, where a carried item is held. Clips: idle 2.0, walk 0.5
(loops: a sideways scuttle, the legs rippling), hide 0.5 (one-shot, hold the last frame: legs, claws, eyes and
antennae drawn into the shell, the big claw over the mouth), swap 1.2 (it hops out of its shell and back), pick 0.4
(the big claw snaps something up), drop 0.4 (it holds it out and lets go).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import LR, ROOT, Rig, add, dump, osc, pos, r, rest_on_ground, rounded, timeline  # noqa: E402
from sea_life_kit import local_marks, marks  # noqa: E402

DENSITY = 4
R = Rig(density=DENSITY, bone_style="crab")
part, bone = R.part, R.bone
LIGHT = np.array([-0.45, 1.0, 0.6]) / np.linalg.norm([-0.45, 1.0, 0.6])
FACE_N = {"front": (0, 0, 1), "back": (0, 0, -1), "right": (1, 0, 0), "left": (-1, 0, 0), "top": (0, 1, 0),
          "bottom": (0, -1, 0)}


def lit(pid, face):
    """How much a face of a part faces the light (-1..1), in the rest pose."""
    return float((R.F[pid][0] @ np.array(FACE_N[face], float)) @ LIGHT)


bone("crab", None, at=(0, 0, 0))
bone("body", "crab", at=(0, 2.5, 1.75))

# ======================================================================= the front body
rounded(R, "shield", "body", [3.5, 2.0, 3.0], "shield", centre=(0, 2.85, 2.0), cut=(0.75, 0.84), steps=4)
part("sternum", "body", [2.75, 1.0, 2.5], "belly", centre=(0, 1.85, 1.9))
part("rostrum", "body", [0.75, 0.5, 0.5], "shield", centre=(0, 3.35, 3.55))
part("face", "body", [1.75, 0.75, 0.5], "mouthparts", centre=(0, 2.25, 3.5))
part("maxilliped", "body", [1.25, 0.5, 0.5], "mouthparts", centre=(0, 1.75, 3.55))

# stalked eyes: a long orange stalk, a pale collar, a slightly thicker tip with a small flat black eye painted on it
for s in (1, -1):
    n = LR(s)
    bone(f"eye_{n}", "body", at=(s * 0.6, 3.6, 3.2), rot=(14, 0, -s * 12))
    part(f"stalk_{n}", f"eye_{n}", [0.5, 2.25, 0.5], "stalk", rel=(0, 0, 0), offset=(0, 1.125, 0))
    part(f"collar_{n}", f"eye_{n}", [0.75, 0.5, 0.75], "collar", rel=(0, 2.1, 0))
    part(f"eyetip_{n}", f"eye_{n}", [0.75, 0.75, 0.75], "stalk", rel=(0, 2.6, 0.05))
    # antennules: short, forked, between the eyes
    bone(f"antennule_{n}", "body", at=(s * 0.2, 3.1, 3.7), rot=(38, 0, -s * 14))
    part(f"antennule_{n}_base", f"antennule_{n}", [0.25, 1.25, 0.25], "antennule", rel=(0, 0, 0), offset=(0, 0.625, 0))
    bone(f"antennule_{n}_tip", f"antennule_{n}", rel=(0, 1.25, 0), rot=(-55, 0, -s * 10))
    part(f"antennule_{n}_flag", f"antennule_{n}_tip", [0.25, 0.75, 0.25], "antennule_tip", rel=(0, 0, 0), offset=(0, 0.375, 0))
    part(f"antennule_{n}_fork", f"antennule_{n}_tip", [0.25, 0.5, 0.25], "antennule_tip", rel=(0, 0.25, 0),
         offset=(0, 0.25, 0), rot=(0, 0, s * 35))
    # the long antennae: three segments sweeping forward, out and back
    bone(f"antenna_{n}", "body", at=(s * 1.0, 3.05, 3.55), rot=(-48, s * 18, 0))
    part(f"antenna_{n}_a", f"antenna_{n}", [0.25, 0.25, 2.5], "antenna", rel=(0, 0, 0), offset=(0, 0, 1.25))
    bone(f"antenna_{n}_mid", f"antenna_{n}", rel=(0, 0, 2.5), rot=(26, s * 46, 0))
    part(f"antenna_{n}_b", f"antenna_{n}_mid", [0.25, 0.25, 3.0], "antenna", rel=(0, 0, 0), offset=(0, 0, 1.5))
    bone(f"antenna_{n}_end", f"antenna_{n}_mid", rel=(0, 0, 3.0), rot=(24, s * 48, 0))
    part(f"antenna_{n}_c", f"antenna_{n}_end", [0.25, 0.25, 2.5], "antenna_tip", rel=(0, 0, 0), offset=(0, 0, 1.25))

# ======================================================================= the claws: a big one on the left, a small one
# (merus, carpus, palm, fixed finger, dactyl on a hinge); sizes: merus, carpus, palm, finger
CLAWS = {1: ([1.0, 1.0, 1.75], [1.25, 1.25, 1.25], [1.5, 1.75, 2.25], [0.75, 0.5, 1.5]),
         -1: ([0.75, 0.75, 1.5], [0.75, 0.75, 1.0], [1.0, 1.25, 1.5], [0.5, 0.5, 1.0])}
for s, (mer, car, palm, fin) in CLAWS.items():
    n = LR(s)
    bone(f"claw_{n}", "body", at=(s * 1.3, 2.0, 3.1), rot=(0, 0, 0))
    part(f"merus_{n}", f"claw_{n}", mer, "claw_arm", rel=(0, 0, 0), offset=(0, 0, mer[2] / 2), rot=(38, s * 42, 0))
    part(f"carpus_{n}", f"merus_{n}", car, "claw_arm", rel=(0, 0, mer[2]), offset=(0, 0, car[2] / 2 - 0.25),
         rot=(-26, -s * 72, 0))
    pid = f"palm_{n}"
    part(pid, f"carpus_{n}", palm, "claw", rel=(0, 0.05, car[2] - 0.25), offset=(0, 0, palm[2] / 2 - 0.25),
         rot=(-4, -s * 22, s * -10))
    part(f"{pid}_y", pid, [palm[0] - 0.5, palm[1] + 0.5, palm[2] - 0.5], "claw", rel=(0, 0, 0), offset=(0, 0, palm[2] / 2 - 0.25))
    part(f"{pid}_x", pid, [palm[0] + 0.5, palm[1] - 0.5, palm[2] - 0.5], "claw", rel=(0, 0, 0), offset=(0, 0, palm[2] / 2 - 0.25))
    front = palm[2] - 0.5
    part(f"finger_{n}", pid, fin, "finger", rel=(s * 0.1, -palm[1] / 2 + fin[1] / 2 + 0.1, front), offset=(0, 0, fin[2] / 2),
         rot=(-6, 0, 0))
    part(f"finger_{n}_tip", f"finger_{n}", [fin[0] - 0.25, 0.25, 0.5], "claw_tip", rel=(0, 0.0, fin[2]), offset=(0, 0, 0.25))
    bone(f"pincer_{n}", pid, rel=(s * 0.1, palm[1] / 2 - fin[1] / 2 - 0.1, front - 0.25), rot=(10, 0, 0))
    part(f"dactyl_{n}", f"pincer_{n}", fin, "finger", rel=(0, 0, 0), offset=(0, 0, fin[2] / 2 + 0.25))
    part(f"dactyl_{n}_tip", f"dactyl_{n}", [fin[0] - 0.25, 0.25, 0.5], "claw_tip", rel=(0, 0.0, fin[2] / 2 + 0.25),
         offset=(0, 0, fin[2] / 2 - 0.0))
    if s > 0:
        # the carried item sits between the big claw's fingers; the locator hangs straight off the claw bone
        bone("item", f"claw_{n}", at=tuple(R.wpos(pid, (0.0, 0.0, palm[2] + 0.5))))

# ======================================================================= four walking legs, banded, with pointed tips
LEGS = {0: (2.35, -30, 34), 1: (1.35, 16, 30)}      # z of the hip, swing (forward < 0 on the left), lift
for s in (1, -1):
    n = LR(s)
    for k, (z, yaw, lift) in LEGS.items():
        lid = f"leg_{n}{k}"
        bone(lid, "body", at=(s * 1.35, 1.95, z), rot=(0, s * yaw, s * lift))
        part(f"{lid}_upper", lid, [2.25, 0.75, 0.75], "leg", rel=(0, 0, 0), offset=(s * 1.125, 0, 0))
        bone(f"{lid}_knee", lid, rel=(s * 2.25, 0, 0), rot=(0, 0, -s * 92))
        part(f"{lid}_lower", f"{lid}_knee", [1.75, 0.5, 0.5], "leg_mid", rel=(0, 0, 0), offset=(s * 0.875, 0, 0))
        bone(f"{lid}_ankle", f"{lid}_knee", rel=(s * 1.75, 0, 0), rot=(0, 0, -s * 24))
        part(f"{lid}_dactyl", f"{lid}_ankle", [1.25, 0.5, 0.5], "leg_tip", rel=(0, 0, 0), offset=(s * 0.625, 0, 0))
        part(f"{lid}_point", f"{lid}_dactyl", [0.5, 0.25, 0.25], "claw_tip", rel=(s * 1.25, 0, 0), offset=(s * 0.25, 0, 0))

# ======================================================================= the soft abdomen, curling into the shell
bone("abdomen", "body", at=(0, 2.85, 0.9), rot=(-24, -8, 0))
part("abdomen_a", "abdomen", [2.0, 1.75, 1.75], "abdomen", rel=(0, 0, 0), offset=(0, 0, -0.8))
bone("abdomen_mid", "abdomen", rel=(0, 0.1, -1.6), rot=(-34, -14, 0))
part("abdomen_b", "abdomen_mid", [1.75, 1.5, 1.5], "abdomen", rel=(0, 0, 0), offset=(0, 0, -0.65))
bone("abdomen_end", "abdomen_mid", rel=(0, 0.1, -1.3), rot=(-42, -20, 0))
part("abdomen_c", "abdomen_end", [1.25, 1.0, 1.25], "abdomen", rel=(0, 0, 0), offset=(0, 0, -0.5))
part("telson", "abdomen_end", [0.75, 0.5, 0.5], "abdomen_tip", rel=(0, 0, -1.0), offset=(0, 0, -0.25))

# ======================================================================= the shells
# Each shell is turned on a lathe of boxes along its coiling axis (the bone's local +Y, pointing back and up to the
# apex): slices of a plus-shaped cross-section, each turned a little further round the axis than the last, so the
# corners spiral up the shell. Whorls: (widest diameter, from, to) along the axis, the body whorl first; the body
# whorl's own profile (base, belly, shoulder) is listed apart. The aperture opens on the base, forward and down.
bone("shell", "crab", at=(0, 2.6, 0.85))
SHELLS = {
    # bone: (tilt of the axis above level, yaw, roll, body-whorl slices [(width, from, to)], spire whorls, style)
    "shell_moon": (20, 10, -5, [(4.0, 0.0, 0.75), (5.5, 0.5, 1.5), (6.5, 1.25, 2.5), (7.0, 2.25, 3.75), (6.5, 3.5, 4.75),
                                    (5.25, 4.5, 5.5)],
                       [(3.75, 5.25, 6.25), (2.25, 6.0, 6.75), (1.0, 6.5, 7.0)], "moon"),
    "shell_conch": (24, 9, -6, [(3.5, 0.0, 1.0), (4.75, 0.75, 1.75), (5.5, 1.5, 2.75), (6.0, 2.5, 3.75), (5.5, 3.5, 4.25),
                                (4.5, 4.0, 4.75)],
                    [(4.25, 4.5, 5.75), (3.25, 5.5, 6.75), (2.5, 6.5, 7.5), (1.75, 7.25, 8.25), (1.0, 8.0, 8.75),
                     (0.5, 8.5, 9.25)], "conch"),
    "shell_turban": (26, -8, 5, [(4.5, 0.0, 0.75), (5.75, 0.5, 1.5), (6.5, 1.25, 2.75), (6.5, 2.5, 3.5), (5.75, 3.25, 4.25),
                                 (5.0, 4.0, 4.75)],
                     [(4.5, 4.5, 5.75), (3.25, 5.5, 6.75), (2.25, 6.5, 7.5), (1.25, 7.25, 8.0), (0.5, 7.75, 8.25)], "turban"),
}
SHELL_PARTS = {}
TWIST = (6.0, 16.0)      # degrees each slice turns past the one below: body whorl, spire


def slice_(sid, sl_id, w, h0, h1, turn, style):
    """One lathe slice: two crossing boxes round the axis, turned `turn` degrees."""
    c = R.wpos(sid, (0.0, (h0 + h1) / 2, 0.0))
    hh = h1 - h0
    q = lambda v: max(0.25, round(v * 4) / 4)  # noqa: E731
    part(sl_id, sid, [q(w), q(hh), q(w * 0.8)], style, at=tuple(c), rot=(0, turn, 0))
    part(sl_id + "_x", sl_id, [q(w * 0.8), q(hh - 0.25) if hh > 0.5 else q(hh), q(w)], style, rel=(0, 0, 0))
    return [sl_id, sl_id + "_x"]


for sid, (tilt, yaw, roll, body_sl, spire, st) in SHELLS.items():
    bone(sid, "shell", at=(0, 2.6, 0.85), rot=(tilt - 90, yaw, roll))
    tag = sid[6:]
    ids, turn = [], 0.0
    for i, (w, h0, h1) in enumerate(body_sl):
        ids += slice_(sid, f"{tag}_b{i}", w, h0, h1, turn, st)
        turn += TWIST[0]
    for j, (w, h0, h1) in enumerate(spire):
        mid = h0 + 0.55 * (h1 - h0)
        ids += slice_(sid, f"{tag}_s{j}", w, h0, mid, turn, st)
        ids += slice_(sid, f"{tag}_s{j}u", w * 0.8 if w > 1 else w, mid, h1, turn + TWIST[1], st)
        turn += 2 * TWIST[1]
    # the aperture: a lip plate on the body whorl's base, facing forward and down; the crab sits in it
    lip = {"moon": [4.5, 0.5, 4.25], "conch": [4.0, 0.5, 3.75], "turban": [4.5, 0.5, 4.25]}[st]
    part(f"{tag}_lip", sid, lip, st, rel=(0, -0.1, 0.15))
    ids.append(f"{tag}_lip")
    if st == "conch":
        # a flared outer lip down the right side, a short siphonal canal, knobs on the shoulder
        part("conch_flare", sid, [0.5, 3.0, 3.0], "conch", rel=(-2.6, 1.3, 0.9), rot=(0, 0, -12))
        part("conch_canal", sid, [1.25, 1.25, 1.25], "conch", rel=(0.75, -0.55, 0.6), rot=(0, 0, 14))
        ids += ["conch_flare", "conch_canal"]
        for i in range(6):
            a = math.radians(-125 + i * 50)
            for kk, (rr, hh, sz) in enumerate(((2.8, 3.95, 0.75), (2.0, 5.2, 0.5))):
                kid = f"conch_knob{kk}_{i}"
                part(kid, sid, [sz, sz, sz], "conch", rel=(rr * math.sin(a), hh, rr * math.cos(a)), rot=(0, math.degrees(a), 0))
                ids.append(kid)
    elif st == "moon":
        # a glossy white callus over the inner lip, a dark umbilicus beside it
        part("moon_callus", sid, [1.5, 0.75, 3.0], "moon_callus", rel=(2.1, 0.3, 0.5))
        ids.append("moon_callus")
    SHELL_PARTS[sid] = ids
# the chambered nautilus (a Nautilus Shell given to the crab): a fat disc coiled round a sideways axis, turned on a
# lathe along x: plus-shaped slices round x, the coil's edge painted on its flanks, tiger stripes over the older whorl
NAUT_C, NAUT_R = (0.0, 4.6, -2.6), 4.25          # the disc's centre (world) and radius
bone("shell_nautilus", "shell", at=(0, 2.6, 0.85))
NAUT_PARTS = []
for i, (w, x0, x1) in enumerate(((6.5, -2.5, -1.75), (8.0, -2.0, -0.75), (8.5, -1.0, 1.0), (8.0, 0.75, 2.0), (6.5, 1.75, 2.5))):
    q = lambda v: max(0.25, round(v * 4) / 4)  # noqa: E731
    c = (NAUT_C[0] + (x0 + x1) / 2, NAUT_C[1], NAUT_C[2])
    for j, turn in enumerate((0.0, 45.0)):   # two crossing bars at 0 and 45 degrees: a near-round disc
        nid = f"naut_s{i}_{j}"
        dx = q(x1 - x0 - 0.25 * j) if x1 - x0 > 0.5 else q(x1 - x0)
        part(nid, "shell_nautilus", [dx, q(w * 0.42), q(w)], "nautilus", at=c, rot=(turn, 0, 0))
        part(nid + "_x", nid, [dx, q(w), q(w * 0.42)], "nautilus", rel=(0, 0, 0))
        NAUT_PARTS += [nid, nid + "_x"]
# the hood of the aperture: a lip where the crab sits, low at the front
part("naut_lip", "shell_nautilus", [4.0, 3.0, 0.5], "nautilus", centre=(0, 2.6, 1.55), rot=(-20, 0, 0))
NAUT_PARTS.append("naut_lip")
# the seat of a borrowed block or a Heart of the Sea: the bottom centre of what the renderer draws on the crab's back
bone("shell_seat", "shell", at=(0, 1.4, -2.2), rot=(-8, 0, 0))
SHELL_TOPS = {sid: [v[3][-1][2]] + [h1 for _, _, h1 in v[4][:-1]] for sid, v in SHELLS.items()}
SHELL_HEIGHTS = {sid: [v[3][-1][2]] + [h1 - h0 for _, h0, h1 in v[4]] for sid, v in SHELLS.items()}

# ======================================================================= palette
RAMPS = {
    "crab": ["#3a0e0a", "#57170e", "#782412", "#9a3416", "#ba4a1d", "#d56628", "#e98a3e", "#f5ad5e", "#fcd08f"],
    "red": ["#2b0709", "#470c0f", "#661316", "#861d1b", "#a52a20", "#c23c28"],
    "belly": ["#6e4a3c", "#906652", "#b2856c", "#cfa688", "#e5c4a6", "#f4dfc6", "#fcf1e2"],
    "soft": ["#6a3f3e", "#8d5652", "#b0736a", "#cb9386", "#e0b2a2", "#efcfc0", "#f9e8dc"],
    "tip": ["#1c0b07", "#2e140c", "#452013", "#5e2e1b"],
    "eye": ["#040406", "#0a0a0f", "#121219", "#1c1d27", "#2a2c39"],
    "glint": ["#e8eef8", "#ffffff"],
    # the moon shell: glossy cream, rust flames, a white callus
    "cream": ["#5a4634", "#7c654c", "#a08867", "#c2aa86", "#dbc7a4", "#ede0c4", "#f8f1e0", "#fffbf2"],
    "rust": ["#3d150a", "#5a210f", "#7a3015", "#99431c", "#b45a26", "#c97436"],
    # the whelk: sand, brown spiral bands, a rosy flared lip
    "sand": ["#5a4130", "#7a5a43", "#9a7859", "#b89672", "#d0b28c", "#e3caa7", "#f1e1c6", "#faf2e2"],
    "umber": ["#2c1a10", "#432818", "#5d3a22", "#774d2e", "#90623c"],
    "rose": ["#6e333c", "#93464f", "#b56166", "#d18382", "#e6a8a2", "#f4cdc5", "#fce8e2"],
    # the turban: olive green with tortoiseshell mottling, pearly inside
    "olive": ["#151b0d", "#212b14", "#2f3c1b", "#3f4f23", "#51632d", "#647838", "#7a8e46", "#93a65a", "#adbd75"],
    "tort": ["#1f1006", "#331a0a", "#4a280f", "#623816", "#7c4b1f"],
    "nacre": ["#4f4866", "#706c8c", "#9799b4", "#bac6d6", "#d6e6e6", "#ece6f0", "#fff6f4"],
    "hole": ["#0b0607", "#160c0c", "#221512", "#301e18"],
}
RIM = {"light": 1, "dark": 1, "light_shift": 1.4, "dark_shift": -1.3}
GRAIN = {"id": "grain", "op": "noise", "scale": 0.7, "amount": 0.6}
GRANULES = {"id": "granules", "op": "spots", "count": 9, "radius": [0.18, 0.3], "shift": 1.3, "min_gap": 0.45}
BANDS = {"id": "bands", "op": "stripes", "axis": "x", "period": 1.0, "width": 0.45, "ramp": "red", "tone": 3.4, "wobble": 0.15}
styles = {
    "crab": {"ramp": "crab", "tone": 5.0},
    "shield": {"ramp": "crab", "tone": 5.0, "rim": RIM, "layers": [
        {"id": "under", "op": "band", "axis": "y", "from": -1.01, "to": -0.55, "ramp": "belly", "tone": 3.6, "faces": ["sides", "front"]},
        {"id": "groove", "op": "band", "axis": "z", "from": -0.2, "to": -0.05, "shift": -1.3, "faces": ["top", "sides"],
         "wobble": 0.15},
        {"id": "speck", "op": "spots", "count": 4, "radius": [0.15, 0.25], "shift": 1.0, "min_gap": 0.6, "faces": ["top"]},
        {"id": "shade", "op": "gradient", "axis": "z", "amount": 0.7}]},
    "belly": {"ramp": "belly", "tone": 3.6, "rim": RIM},
    "mouthparts": {"ramp": "crab", "tone": 3.8, "rim": RIM, "brush": {"off": True}, "layers": [
        {"id": "hair", "op": "noise", "scale": 0.4, "amount": 0.8}]},
    "stalk": {"ramp": "crab", "tone": 5.6, "rim": RIM, "brush": {"off": True},
              "layers": [{"id": "ring", "op": "stripes", "axis": "y", "period": 0.75, "width": 0.25, "shift": -1.0}]},
    "collar": {"ramp": "belly", "tone": 4.6, "rim": RIM, "brush": {"off": True}},
    "eye": {"ramp": "eye", "tone": 1.2, "light": 1.4, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}},
    "antennule": {"ramp": "crab", "tone": 5.4, "light": 0.4, "brush": {"off": True}},
    "antennule_tip": {"ramp": "red", "tone": 3.0, "light": 0.4, "brush": {"off": True}},
    "antenna": {"ramp": "crab", "tone": 5.6, "light": 0.3, "brush": {"off": True}, "layers": [
        {"id": "bands", "op": "stripes", "axis": "z", "period": 0.75, "width": 0.4, "ramp": "red", "tone": 3.6}]},
    "antenna_tip": {"ramp": "crab", "tone": 6.0, "light": 0.3, "brush": {"off": True}, "layers": [
        {"id": "bands", "op": "stripes", "axis": "z", "period": 0.75, "width": 0.3, "ramp": "red", "tone": 4.0}]},
    "claw_arm": {"ramp": "crab", "tone": 4.6, "rim": RIM, "layers": [
        GRANULES, {"id": "under", "op": "band", "axis": "y", "from": -1.01, "to": -0.45, "ramp": "belly", "tone": 3.2,
                   "faces": ["sides", "bottom"]}]},
    "claw": {"ramp": "crab", "tone": 4.8, "rim": RIM, "layers": [
        dict(GRANULES, count=16), {"id": "inner", "op": "band", "axis": "y", "from": -1.01, "to": -0.4, "ramp": "belly",
                                   "tone": 3.8, "faces": ["sides", "bottom", "front"]},
        {"id": "blush", "op": "gradient", "axis": "z", "amount": -0.6}]},
    "finger": {"ramp": "crab", "tone": 5.4, "rim": RIM, "brush": {"off": True}, "layers": [
        {"id": "teeth", "op": "band", "axis": "y", "from": -1.01, "to": -0.4, "ramp": "belly", "tone": 4.4, "faces": ["sides"]}]},
    "claw_tip": {"ramp": "tip", "tone": 2.0, "rim": RIM, "brush": {"off": True}},
    "leg": {"ramp": "crab", "tone": 5.2, "rim": RIM, "brush": {"off": True}, "layers": [
        BANDS, {"id": "joint", "op": "band", "axis": "x", "from": -1.01, "to": -0.82, "ramp": "belly", "tone": 4.2}]},
    "leg_mid": {"ramp": "crab", "tone": 5.4, "rim": RIM, "brush": {"off": True}, "layers": [
        dict(BANDS, period=0.75), {"id": "joint", "op": "band", "axis": "x", "from": -1.01, "to": -0.8, "ramp": "belly", "tone": 4.2},
        {"id": "joint2", "op": "band", "axis": "x", "from": 0.8, "to": 1.01, "ramp": "belly", "tone": 4.2}]},
    "leg_tip": {"ramp": "red", "tone": 4.0, "rim": RIM, "brush": {"off": True}, "layers": [
        {"id": "bands", "op": "stripes", "axis": "x", "period": 0.75, "width": 0.4, "ramp": "crab", "tone": 6.0}]},
    "abdomen": {"ramp": "soft", "tone": 4.0, "rim": RIM, "brush": {"off": True}, "layers": [
        {"id": "wrinkle", "op": "stripes", "axis": "z", "period": 0.5, "width": 0.3, "shift": -0.9, "wobble": 0.3}]},
    "abdomen_tip": {"ramp": "crab", "tone": 4.6, "rim": RIM, "brush": {"off": True}},
    # shells: the base paint here; the spiral sutures, bands, flames and the aperture are painted below
    "nautilus": {"ramp": "cream", "tone": 5.6, "rim": RIM, "brush": {"off": True}, "layers": [
        {"id": "grain", "op": "noise", "scale": 0.9, "amount": 0.3}]},
    "moon": {"ramp": "cream", "tone": 5.0, "rim": RIM, "brush": {"off": True}, "layers": [
        {"id": "grain", "op": "noise", "scale": 0.9, "amount": 0.35}]},
    "moon_lip": {"ramp": "cream", "tone": 6.0, "rim": RIM, "brush": {"off": True}},
    "moon_callus": {"ramp": "cream", "tone": 6.4, "rim": RIM, "brush": {"off": True}},
    "conch": {"ramp": "sand", "tone": 4.6, "rim": RIM, "brush": {"off": True}, "layers": [GRAIN]},
    "conch_lip": {"ramp": "rose", "tone": 4.4, "rim": RIM, "brush": {"off": True}},
    "turban": {"ramp": "olive", "tone": 4.6, "rim": RIM, "brush": {"off": True}, "layers": [
        {"id": "mottle", "op": "patches", "scale": 0.8, "threshold": 0.55, "ramp": "tort", "tone": 2.8}]},
    "turban_lip": {"ramp": "nacre", "tone": 4.6, "rim": RIM, "brush": {"off": True}},
}

# ======================================================================= painted detail (world space, after lighting)
KEY = {}
for ramp, chars in (("cream", "abcdefgh"), ("rust", "ABCDEF"), ("sand", "ijklmnop"), ("umber", "IJKLM"),
                    ("olive", "qrstuvwxy"), ("tort", "QRSTU"), ("rose", "0123456"), ("nacre", "789!@#$"),
                    ("hole", "%^&*"), ("glint", "W+"), ("eye", "Z")):
    for i, ch in enumerate(chars):
        KEY[ch] = f"{ramp}:{i}"
CH = {"cream": "abcdefgh", "rust": "ABCDEF", "sand": "ijklmnop", "umber": "IJKLM", "olive": "qrstuvwxy", "tort": "QRSTU",
      "rose": "0123456", "nacre": "789!@#$", "hole": "%^&*"}


def tone_ch(ramp, base, light):
    """The char of `ramp` at tone `base`, lit by `light` (-1..1) roughly as lowpix lights its base paint."""
    chars = CH[ramp]
    t = base + 1.7 * light - 0.3
    return chars[int(min(len(chars) - 1, max(0, round(t))))]


def shell_local(sid, x, y, z):
    Rw, at = R.F[sid]
    return Rw.T @ (np.array([x, y, z]) - at)


def shell_paint(sid):
    """Sutures that spiral round the spire, spiral bands, flames or cords, per shell."""
    st = SHELLS[sid][5]
    tops, heights = SHELL_TOPS[sid], SHELL_HEIGHTS[sid]
    apex = SHELLS[sid][4][-1][2]

    def whorl_at(h, th):
        """(whorl index, 0..1 up the whorl between its spiralling sutures) at axial height h, angle th."""
        k = 0
        for i, t in enumerate(tops):
            if h > t + 0.35 * heights[i + 1] * (th / math.pi):
                k = i + 1
        lo = 0.0 if k == 0 else tops[k - 1] + 0.35 * heights[k] * (th / math.pi)
        hi = (tops[k] + 0.35 * heights[min(k + 1, len(heights) - 1)] * (th / math.pi)) if k < len(tops) else apex
        return k, (h - lo) / max(0.25, hi - lo)

    def fn_for(pid):
        def fn(x, y, z, face):
            p = shell_local(sid, x, y, z)
            h, th = p[1], math.atan2(p[0], p[2])
            if pid.endswith("_lip") or h < 0.3:
                return "."
            L = lit(pid, face)
            k, u = whorl_at(h, th)
            seam = 0.25 / max(0.75, heights[k])
            if k > 0 and u < seam:
                return tone_ch({"moon": "rust", "conch": "umber", "turban": "tort"}[st], 0.6, 0.0)   # the suture
            if k > 0 and u < 2.2 * seam:
                return tone_ch({"moon": "cream", "conch": "sand", "turban": "olive"}[st], 6.4, L)   # the whorl's lit shoulder
            if st == "moon":
                # rust flames: wavy streaks hanging from the suture, thinning toward the base
                f = (th / (2 * math.pi)) * 9 + 0.22 * math.sin(u * 5.0 + k * 1.7) + 0.08 * math.sin(h * 3.1)
                w = 0.34 * (1.0 - 0.65 * u) if k > 0 else 0.32 * min(1.0, u * 1.6)
                if (f % 1.0) < w:
                    return tone_ch("rust", 3.6, L)
                return "."
            if st == "conch":
                # brown spiral bands and fine spiral cords
                if 0.45 < u < 0.6 or (k == 0 and (0.16 < u < 0.24 or 0.74 < u < 0.8)):
                    return tone_ch("umber", 3.2, L)
                if k == 0 and (u * heights[k] * 2.5) % 1.0 < 0.3:
                    return tone_ch("sand", 4.2, L)
                return "."
            # turban: rounded spiral cords, a lit crest over a dark groove
            cord = (u * heights[k] * 1.6) % 1.0
            if cord < 0.2:
                return tone_ch("olive", 2.6, L)
            if cord < 0.4:
                return tone_ch("olive", 5.8, L)
            return "."
        return fn

    for pid in SHELL_PARTS[sid]:
        marks(R, pid, fn_for(pid), KEY)


def aperture(pid, ramp, inner_ramp, lip_tone):
    """The shell's mouth on the lip plate's base face: a lip ring round a dark opening, darker inside."""
    def fn(u, v, face, W, H):
        if face != "bottom":
            return "."
        cx, cy = (W - 1) / 2.0, (H - 1) / 2.0
        dx, dy = (u - cx) / (W / 2.0), (v - cy) / (H / 2.0)
        d = math.hypot(dx, dy)
        if d > 1.02:
            return "."
        if d > 0.74:
            return tone_ch(ramp, lip_tone + (0.6 if dx < 0 else -0.4), 0.0)
        if d > 0.6:
            return tone_ch(inner_ramp, 2.4, 0.0)
        return CH["hole"][min(3, int((1.0 - d) * 2.0 + (0 if dy < 0 else 1)))]
    local_marks(R, pid, fn, KEY, faces=("bottom",))


for sid in SHELLS:
    shell_paint(sid)


def nautilus_paint(pid):
    Rw = R.F[pid][0]

    def fn(x, y, z, face):
        n = Rw @ np.array(FACE_N[face], float)
        L = float(n @ LIGHT)
        dy, dz = y - NAUT_C[1], z - NAUT_C[2]
        r, phi = math.hypot(dy, dz) / NAUT_R, math.atan2(dy, dz)     # phi 0 at the front, +pi/2 on top
        if pid == "naut_lip":
            if face == "front":
                return CH["hole"][1] if abs(x) < 1.5 and y < 3.6 else tone_ch("cream", 6.4, 0.0)
            return "."
        if n[2] > 0.6 and dy < -0.6 and abs(x) < 1.75:
            return CH["hole"][0 if dy < -2.0 else 1]                   # the aperture, the crab inside
        if abs(n[0]) > 0.6:                                           # the flanks: umbilicus and the coil's edge
            if r < 0.13:
                return tone_ch("rust", 0.8, 0.0)
            u = ((math.pi - phi) % (2 * math.pi)) / (2 * math.pi)       # 0 at the back, round over the top
            edge = 0.4 + 0.18 * u
            if abs(r - edge) < 0.045 and 0.1 < u < 0.6:
                return tone_ch("rust", 1.6, 0.0)
        # tiger flames over the top and back, fading toward the mouth
        back = -dz / NAUT_R
        if back > -0.35 or dy > 0.5:
            f = (phi / (2 * math.pi)) * 13 + 0.35 * math.sin(r * 6.0 + phi * 2.0)
            if (f % 1.0) < 0.36 * min(1.0, (back + 0.6) * 1.2) and r > 0.3:
                return tone_ch("rust", 3.8, L)
        return "."
    return fn


for pid in NAUT_PARTS:
    marks(R, pid, nautilus_paint(pid), KEY)
aperture("moon_lip", "cream", "cream", 6.2)
aperture("conch_lip", "rose", "rose", 4.8)
aperture("turban_lip", "nacre", "nacre", 5.0)
# the conch's flared outer lip: rosy on the inside
local_marks(R, "conch_flare", lambda u, v, f, W, H: tone_ch("rose", 4.4 + 0.8 * (v < H / 2) - 0.8 * (u > W - 3), 0.0),
            KEY, faces=("right",))
# the moon shell's umbilicus: a dark pit beside the callus
local_marks(R, "moon_callus", lambda u, v, f, W, H: ("%" if (u - W + 2) ** 2 + (v - H * 0.5) ** 2 < 2.5 else ".")
            if f in ("left", "right") else ".", KEY, faces=("left", "right"))
# the eyes: a 2 x 2 texel black square at each stalk tip (front, outer side and top), one highlight texel


def eye_px(s):
    outer = "right" if s > 0 else "left"

    def fn(u, v, f, W, H):
        if f == "front":
            c0 = W - 2 if s > 0 else 0
            if v < 2 and c0 <= u < c0 + 2:
                return "W" if (u, v) == (c0, 0) else "Z"
        elif f == outer:
            if v < 2 and u >= W - 2:
                return "Z"
        elif f == "top":
            c0 = W - 2 if s > 0 else 0
            if v >= H - 1 and c0 <= u < c0 + 2:
                return "Z"
        return "."
    return fn


for s_, n in ((1, "l"), (-1, "r")):
    local_marks(R, f"eyetip_{n}", eye_px(s_), KEY, faces=("front", "top", "right" if s_ > 0 else "left"))

# ======================================================================= animation
REST = {}
LEG_IDS = [f"leg_{n}{k}" for n in ("l", "r") for k in (0, 1)]
ANIM = {}
L = 2.0
ANIM["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, lock=False, extra=[
    osc("antenna_l", "x", 7, 2, 0.0), osc("antenna_r", "x", 7, 2, 0.35), osc("antenna_l", "y", 6, 1, 0.2),
    osc("antenna_r", "y", -6, 1, 0.6), osc("antenna_l_mid", "y", 8, 2, 0.3), osc("antenna_r_mid", "y", -8, 2, 0.55),
    osc("antennule_l_tip", "x", -22, 4, 0.0), osc("antennule_r_tip", "x", -22, 4, 0.5),
    osc("eye_l", "z", 5, 1, 0.1), osc("eye_r", "z", -5, 1, 0.55), osc("eye_l", "x", 4, 1, 0.4), osc("eye_r", "x", 4, 1, 0.8),
    osc("pincer_l", "x", -10, 1, 0.3, bias=-5), osc("pincer_r", "x", -14, 2, 0.0, bias=-6),
    osc("body", None, [0, 0.12, 0], 1, 0.0, ch="position"), osc("claw_l", "x", 3, 1, 0.5), osc("claw_r", "y", 6, 2, 0.25),
])
# walk: a quick sideways scuttle: the legs ripple front to back, each side out of step with the other
L = 0.5
walk = []
for s, n in ((1, "l"), (-1, "r")):
    for k in (0, 1):
        ph = (0.0 if s > 0 else 0.5) + k * 0.25
        walk.append(osc(f"leg_{n}{k}", "y", 18, 1, ph))
        walk.append(osc(f"leg_{n}{k}", "z", s * 14, 1, ph + 0.25, bias=s * 5))
        walk.append(osc(f"leg_{n}{k}_knee", "z", s * 10, 1, ph + 0.4))
ANIM["walk"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, lock=False, extra=walk + [
    osc("body", None, [0, 0.2, 0], 2, 0.0, ch="position"), osc("body", "z", 3, 1, 0.1),
    osc("shell", "z", 4, 1, 0.3), osc("shell", None, [0, 0.15, 0], 2, 0.2, ch="position"),
    osc("antenna_l", "x", 9, 2, 0.0), osc("antenna_r", "x", 9, 2, 0.2),
    osc("claw_l", "x", 5, 2, 0.1), osc("claw_r", "x", 6, 2, 0.4), osc("eye_l", "z", 4, 2, 0.0), osc("eye_r", "z", -4, 2, 0.0),
])
# hide: everything pulled into the shell, the big claw over the mouth like a door
IN = add(pos("body", 0, 0.9, -2.6), r("body", -14),
         *[r(lid, 0, 0, (1 if lid[4] == "l" else -1) * 34) for lid in LEG_IDS],
         *[r(f"{lid}_knee", 0, 0, (1 if lid[4] == "l" else -1) * -40) for lid in LEG_IDS],
         r("claw_l", -20, -18, 0), r("claw_r", -30, 25, 0), r("eye_l", -70), r("eye_r", -70),
         r("antennule_l", -60), r("antennule_r", -60), r("antenna_l", 50, -30), r("antenna_r", 50, 30), pos("shell", 0, -0.6, 0))
ANIM["hide"] = timeline(0.5, [(0.0, REST, None), (0.15, add(pos("shell", 0, 0.35, 0)), "out"), (0.5, IN, "in")], lock=False)
# swap: out of the old shell (the soft abdomen shows), a look round, back in
OUT = add(pos("body", 0, 0.4, 3.0), r("body", 8), r("claw_l", 0, -15, 0), r("claw_r", 0, 15, 0), r("abdomen", 22),
          r("abdomen_mid", 14))
ANIM["swap"] = timeline(1.2, [(0.0, REST, None), (0.25, OUT, "out_back"), (0.75, add(OUT, r("eye_l", 0, 0, 20), r("eye_r", 0, 0, 20)),
                                                                            "ease"), (1.2, REST, "ease")],
                        lock=False, extra=[osc("shell", "x", 6, 2, 0.0)])
# pick: the big claw dips and snaps shut
DIP = add(r("claw_l", 30, 0, 0), r("pincer_l", 30), r("body", 6))
ANIM["pick"] = timeline(0.4, [(0.0, REST, None), (0.15, DIP, "out"), (0.25, add(DIP, r("pincer_l", -36)), "in"), (0.4, REST, "ease")],
                        lock=False)
REACH = add(r("claw_l", -15, -10, 0), pos("body", 0, 0.2, 0.6))
ANIM["drop"] = timeline(0.4, [(0.0, REST, None), (0.15, REACH, "out"), (0.25, add(REACH, r("pincer_l", 34)), "out"), (0.4, REST, "ease")],
                        lock=False)
for clip in ANIM.values():
    clip["grounded"] = False

spec = {
    "name": "Hermit Crab",
    "description": "The Winterworks hermit crab: a real hermit crab, cute by proportion: an orange shield, glossy black "
                   "eyes on long stalks, antennules and long banded antennae, a big and a small jointed claw, four "
                   "banded walking legs with pointed tips, a soft curled abdomen and a borrowed spiral shell (a moon "
                   "shell, a whelk or a green turban). Minecraft pixel units, density 4: exports 1:1 to a vanilla "
                   "entity model.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": DENSITY,
    "grounded": False,
    "budget": {"tris": 2600, "colors": 96},   # four shells in the model, one shown at a time
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.8, "gradient": 0.5, "ao": 0.5, "ao_height": 4.0},
    "brush": {"flow": "vertical", "length": 0.8, "width": 0.4, "rough": 0.4, "overshoot": 0.2},
    "minecraft": {"fps": 20},
    "render": {"background": "#2c5560", "hero": [35, 20], "shadow": 0.4},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "hermit_crab.json")
    only = os.environ.get("HERMIT_SHELL")   # previews: keep one shell (moon, conch, turban or nautilus; "none")
    if only:
        def under(pid, root):
            p = next(q for q in R.P if q["id"] == pid)
            return pid == root or ("parent" in p and under(p["parent"], root))
        spec["parts"] = [p for p in R.P if not any(under(p["id"], s) for s in list(SHELLS) + ["shell_nautilus"]
                                                   if s != "shell_" + only)]
    rest_on_ground(spec["parts"], DENSITY)
    dump(spec, out)
