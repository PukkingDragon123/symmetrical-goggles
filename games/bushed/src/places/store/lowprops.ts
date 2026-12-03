// Low-poly stand-ins for the heavy Poly Haven conversions the places used for set dressing (a lantern was 5,000
// triangles, a bench 3,000): each piece is a handful of boxes and coarse lathes on the places kit's painted pixel
// textures (planks, rusty paint, galvanised steel, enamel), written straight into a Mesher so they merge with
// everything else. Origin at the foot of the piece, front toward +Z. Matte throughout.
import * as THREE from 'three';
import { Mesher, Rand, V, box, boxAt, board, lathe, tube, extrude } from '../kit'; // r9-props: + extrude
import { LABELS } from '../signs';
import { card, PUV, PSUB } from './print';

const lUV = (k: string) => LABELS.uv(k);
type W = (ms: Mesher, x: number, y: number, z: number, ry?: number, seed?: number) => void;
const at = (ms: Mesher, x: number, y: number, z: number, ry: number, f: () => void) => { ms.pushT(x, y, z, ry); f(); ms.pop(); };

/** hurricane lantern: tin base and cap, a glass globe (chimney), wire bail */
export const lantern: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  lathe(ms, 'rusty_red', [[0.0001, 0], [0.06, 0], [0.065, 0.05], [0.04, 0.07]], 6);
  lathe(ms, 'lab_gloss', [[0.04, 0.07], [0.055, 0.12], [0.05, 0.18], [0.035, 0.21]], 6, { uNorm: true, vNorm: true, uv: lUV('glass_clear') });
  lathe(ms, 'rusty_red', [[0.035, 0.21], [0.05, 0.23], [0.03, 0.26], [0.0001, 0.27]], 6);
  tube(ms, 'iron', [V(-0.05, 0.24, 0), V(0, 0.33, 0), V(0.05, 0.24, 0)], 0.003, 3, { samples: 4 });
  for (const s of [-1, 1]) boxAt(ms, 'iron', s * 0.058, 0.14, 0, 0.006, 0.15, 0.006);
});

/** a pair of rubber boots (black, a red band at the top) */
export const boots: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  for (const s of [-0.065, 0.065]) {
    boxAt(ms, 'soot', s, 0.035, 0.03, 0.09, 0.07, 0.26);
    lathe(ms, 'soot', [[0.045, 0.06], [0.05, 0.3], [0.052, 0.34]], 6, { phase: 0.3 });
    ms.pushT(s, 0, -0.02); ms.pop();
    ms.pushT(s, 0.31, -0.02);
    lathe(ms, 'rusty_red', [[0.051, 0], [0.053, 0.035]], 6);
    ms.pop();
  }
});

/** a 20 lb propane cylinder: collar, body, foot ring */
export const propane: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  lathe(ms, 'enamel', [[0.14, 0], [0.15, 0.04], [0.155, 0.38], [0.12, 0.47], [0.05, 0.49], [0.0001, 0.49]], 8);
  lathe(ms, 'galv', [[0.06, 0.49], [0.07, 0.56], [0.06, 0.57]], 6);
  boxAt(ms, 'iron', 0, 0.52, 0, 0.03, 0.05, 0.03);
});

/** a creosote power pole with a crossarm and three glass insulators */
export const powerPole: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  lathe(ms, 'board_dark', [[0.14, -0.6], [0.13, 3], [0.11, 6.4], [0.0001, 6.45]], 7);
  boxAt(ms, 'board_dark', 0, 5.9, 0.12, 1.6, 0.1, 0.1);
  for (const dx of [-0.7, 0, 0.7]) { ms.pushT(dx, 5.95, 0.12); lathe(ms, 'lab_gloss', [[0.03, 0], [0.04, 0.05], [0.02, 0.1], [0.0001, 0.11]], 6, { uNorm: true, vNorm: true, uv: lUV('glass_clear') }); ms.pop(); }
  for (const s of [-1, 1]) boxAt(ms, 'iron', s * 0.35, 5.7, 0.12, 0.7, 0.03, 0.03, 0, {}, 0, s * -0.6);
  boxAt(ms, 'galv', 0, 5.2, 0.17, 0.3, 0.45, 0.25);
});

/** a rusted food tin, label half gone */
export const rustyCan: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  lathe(ms, 'sp_tin', [[0.0001, 0], [0.045, 0], [0.046, 0.11], [0.0001, 0.11]], 7, { uNorm: true, vNorm: true, uv: uvP('can_label') });
});
function uvP(k: string): [number, number, number, number] { return PUV(k); }

/** a weathered picnic table: plank top and benches, splayed legs */
export const picnicTable: W = (ms, x, y, z, ry = 0, seed = 1) => at(ms, x, y, z, ry, () => {
  const r = new Rand(seed);
  for (let k = 0; k < 5; k++) board(ms, 'planks_grey', r, -0.36 + k * 0.18, 0.74, 0, 0.17, 0.04, 2.2, 0, { grain: 'z' });
  for (const sx of [-1, 1]) for (let k = 0; k < 2; k++) board(ms, 'planks_grey', r, sx * (0.62 + k * 0.17), 0.44, 0, 0.16, 0.04, 2.2, 0, { grain: 'z' });
  for (const zz of [-0.75, 0.75]) {
    boxAt(ms, 'board_grey', 0, 0.4, zz, 1.7, 0.08, 0.06);
    for (const s of [-1, 1]) boxAt(ms, 'board_grey', s * 0.32, 0.37, zz, 0.08, 0.8, 0.06, 0, {}, 0, s * 0.45);
  }
});

/** a plank crate with corner battens */
export const crate: W = (ms, x, y, z, ry = 0, seed = 1) => at(ms, x, y, z, ry, () => {
  const r = new Rand(seed);
  const w = 0.62, h = 0.4, d = 0.42;
  for (let k = 0; k < 3; k++) {
    board(ms, 'board_warm', r, 0, 0.07 + k * 0.13, d / 2, w, 0.12, 0.02, 0, { grain: 'x' });
    board(ms, 'board_warm', r, 0, 0.07 + k * 0.13, -d / 2, w, 0.12, 0.02, 0, { grain: 'x' });
    board(ms, 'board_warm', r, w / 2, 0.07 + k * 0.13, 0, 0.02, 0.12, d, 0, { grain: 'z' });
    board(ms, 'board_warm', r, -w / 2, 0.07 + k * 0.13, 0, 0.02, 0.12, d, 0, { grain: 'z' });
  }
  boxAt(ms, 'board_dark', 0, 0.01, 0, w, 0.02, d);
  for (const s of [-1, 1]) for (const t of [-1, 1]) boxAt(ms, 'board_dark', s * (w / 2 - 0.02), h / 2, t * (d / 2 + 0.005), 0.04, h, 0.02);
});

/** a 45-gallon drum, rust and old paint, two rolling hoops */
export const drum: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  lathe(ms, 'rusty_red', [[0.0001, 0.005], [0.28, 0.005], [0.28, 0.88], [0.27, 0.885], [0.0001, 0.87]], 10);
  for (const yy of [0.29, 0.59]) lathe(ms, 'rusty_red', [[0.28, yy - 0.015], [0.292, yy], [0.28, yy + 0.015]], 10);
  boxAt(ms, 'iron', 0.12, 0.88, 0.05, 0.05, 0.02, 0.05);
});

/** a galvanised garbage can with its lid */
export const trashCan: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  lathe(ms, 'galv', [[0.0001, 0], [0.22, 0], [0.26, 0.72], [0.27, 0.74]], 8);
  for (const yy of [0.2, 0.5]) lathe(ms, 'galv', [[0.235, yy - 0.012], [0.248, yy], [0.24, yy + 0.012]], 8);
  lathe(ms, 'galv', [[0.28, 0.73], [0.28, 0.76], [0.1, 0.8], [0.0001, 0.81]], 8);
  boxAt(ms, 'galv', 0, 0.84, 0, 0.12, 0.03, 0.02);
});

/** a painted porch bench: slatted seat and back, chunky legs */
export const bench: W = (ms, x, y, z, ry = 0, seed = 1) => at(ms, x, y, z, ry, () => {
  const r = new Rand(seed);
  for (let k = 0; k < 3; k++) board(ms, 'boards_green', r, 0, 0.44, -0.12 + k * 0.12, 1.15, 0.035, 0.11, 0, { grain: 'x' });
  for (let k = 0; k < 2; k++) board(ms, 'boards_green', r, 0, 0.62 + k * 0.15, -0.22, 1.15, 0.1, 0.03, 0, { grain: 'x' });
  for (const s of [-1, 1]) {
    boxAt(ms, 'boards_green', s * 0.52, 0.22, 0.1, 0.06, 0.44, 0.06);
    boxAt(ms, 'boards_green', s * 0.52, 0.44, -0.22, 0.06, 0.88, 0.06);
    boxAt(ms, 'boards_green', s * 0.55, 0.62, -0.02, 0.05, 0.04, 0.4);
  }
});

/** a three-legged stool */
export const stool: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  lathe(ms, 'board_warm', [[0.0001, 0.42], [0.17, 0.42], [0.17, 0.45], [0.0001, 0.45]], 8);
  for (let k = 0; k < 3; k++) { const a = k * 2.09; tube(ms, 'board_warm', [V(Math.cos(a) * 0.11, 0.42, Math.sin(a) * 0.11), V(Math.cos(a) * 0.18, 0, Math.sin(a) * 0.18)], 0.018, 5, { samples: 1 }); }
});

/** a rocking chair: rockers, seat, spindle back, arms */
export const rocker: W = (ms, x, y, z, ry = 0, seed = 1) => at(ms, x, y, z, ry, () => {
  const r = new Rand(seed);
  for (const s of [-0.24, 0.24]) {
    tube(ms, 'board_dark', [V(s, 0.06, -0.45), V(s, 0.0, -0.1), V(s, 0.0, 0.2), V(s, 0.07, 0.45)], 0.018, 4, { samples: 6 });
    boxAt(ms, 'board_dark', s, 0.22, 0.15, 0.04, 0.4, 0.04);
    boxAt(ms, 'board_dark', s, 0.5, -0.2, 0.04, 0.98, 0.04, 0, {}, -0.12);
    boxAt(ms, 'board_dark', s, 0.63, 0.0, 0.05, 0.03, 0.42);
  }
  board(ms, 'board_warm', r, 0, 0.44, -0.0, 0.5, 0.04, 0.44, 0, { grain: 'x' });
  for (let k = 0; k < 5; k++) boxAt(ms, 'board_warm', -0.16 + k * 0.08, 0.72, -0.25, 0.025, 0.55, 0.025, 0, {}, -0.12);
  board(ms, 'board_dark', r, 0, 0.99, -0.29, 0.52, 0.08, 0.04, 0, { grain: 'x' });
});

/** an old car tyre */
export const tyre: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  lathe(ms, 'soot', [[0.18, -0.08], [0.28, -0.08], [0.3, 0], [0.28, 0.08], [0.18, 0.08], [0.17, 0]], 10);
});

/** a wooden step ladder lying / leaning (rails along +Y) */
export const ladder: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  for (const s of [-0.22, 0.22]) boxAt(ms, 'board_grey', s, 1.2, 0, 0.05, 2.4, 0.08);
  for (let k = 0; k < 8; k++) boxAt(ms, 'board_grey', 0, 0.2 + k * 0.29, 0, 0.44, 0.04, 0.05);
});

/** a tall cabinet of small drawers (the store's mail drawers), each drawer a pull and a card slot */
export function drawerCabinet(ms: Mesher, x: number, y: number, z: number, ry = 0): void {
  at(ms, x, y, z, ry, () => {
    const w = 1.1, h = 1.85, d = 0.46;
    boxAt(ms, 'board_dark', 0, h / 2, 0, w, h, d);
    for (let i = 0; i < 6; i++) for (let j = 0; j < 9; j++) {
      const dx = -w / 2 + 0.1 + i * 0.18, dy = 0.15 + j * 0.19;
      boxAt(ms, 'board_warm', dx, dy, d / 2 + 0.008, 0.165, 0.17, 0.016);
      boxAt(ms, 'galv', dx, dy - 0.03, d / 2 + 0.02, 0.05, 0.012, 0.012);
      ms.pushT(dx, dy + 0.04, d / 2 + 0.0175);
      card(ms, 'mail_names', 0.07, 0.022, 'sp', subName((i + j * 3) % 8));
      ms.pop();
    }
    boxAt(ms, 'board_dark', 0, h + 0.03, 0.01, w + 0.06, 0.06, d + 0.06);
    // r9-props: a proud plinth and a cap moulding, so the carcass reads as joinery, not a box
    boxAt(ms, 'board_dark', 0, 0.03, 0.006, w + 0.03, 0.06, d + 0.012);
    boxAt(ms, 'board_dark', 0, h + 0.075, 0.02, w + 0.1, 0.03, d + 0.09);
  });
}
function subName(k: number): [number, number, number, number] { return PSUB('mail_names', k / 8, (k + 1) / 8); }

/** a cast-iron cash register: keys, the drawer, the crank, the number flags.
 *  r9-props: modelled, not stacked boxes: a plinth and a cash drawer with a pull and a keyhole, the body one extruded
 *  side silhouette (sloped key bed, upright back, rounded crown) with chamfered edges, round keys on stems in four
 *  stepped rows, the amount window with its flag plate, a side crank with a wooden knob. Same 0.42 m footprint. */
export function register(ms: Mesher, x: number, y: number, z: number, ry = 0): void {
  at(ms, x, y, z, ry, () => {
    // plinth and cash drawer
    boxAt(ms, 'iron', 0, 0.012, 0, 0.44, 0.024, 0.44);
    boxAt(ms, 'iron', 0, 0.075, -0.01, 0.41, 0.105, 0.4);
    boxAt(ms, 'iron', 0, 0.075, 0.195, 0.37, 0.078, 0.014);                       // the drawer front, proud of the case
    tube(ms, 'galv', [V(-0.07, 0.07, 0.203), V(-0.065, 0.07, 0.222), V(0.065, 0.07, 0.222), V(0.07, 0.07, 0.203)], 0.005, 5, { samples: 6 });
    ms.pushT(0.13, 0.085, 0.203, 0, Math.PI / 2); lathe(ms, 'galv', [[0.0001, 0], [0.011, 0], [0.011, 0.004], [0.0001, 0.005]], 8); ms.pop();
    // the body: an extruded side silhouette (front at +Z), chamfered all round
    const bv = 0.008, sh = new THREE.Shape();
    const P = (zz: number, yy: number) => [-zz, yy] as const;
    sh.moveTo(...P(0.19 - bv, 0.128));
    sh.lineTo(...P(0.19 - bv, 0.16));
    sh.lineTo(...P(-0.01, 0.31));
    sh.lineTo(...P(-0.01, 0.43));
    sh.quadraticCurveTo(...P(-0.03, 0.5), ...P(-0.11, 0.5));
    sh.quadraticCurveTo(...P(-0.19 + bv, 0.5), ...P(-0.19 + bv, 0.43));
    sh.lineTo(...P(-0.19 + bv, 0.128));
    sh.lineTo(...P(0.19 - bv, 0.128));
    ms.pushT(-0.2 + bv, 0, 0, Math.PI / 2);
    extrude(ms, 'iron', sh, 0.4 - 2 * bv, { bevel: bv, curveSegments: 5 });
    ms.pop();
    // the amount window: a dark recess with the flag plate, a moulded frame
    boxAt(ms, 'soot', 0, 0.395, -0.006, 0.3, 0.075, 0.012, 0, { bevel: 0.002 });
    boxAt(ms, 'lab_metal', 0, 0.395, -0.0005, 0.27, 0.055, 0.004, 0, { uvs: 0.2, bevel: 0 });
    for (const yy of [0.352, 0.438]) boxAt(ms, 'iron', 0, yy, 0.0, 0.32, 0.014, 0.02);
    // four stepped rows of round keys on stems (the bed rises 0.15 over 0.2 m)
    const slope = Math.atan2(0.15, 0.2);
    for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) {
      const zz = 0.165 - j * 0.045, yy = 0.16 + (0.19 - zz) * 0.75 - 0.012;
      ms.pushT(-0.12 + i * 0.08, yy, zz);
      tube(ms, 'iron', [V(0, 0, 0), V(0, 0.03, 0)], 0.003, 4, { samples: 1 });
      ms.pushT(0, 0.03, 0, 0, -slope * 0.5);
      lathe(ms, 'enamel', [[0.0001, 0], [0.015, 0], [0.016, 0.006], [0.013, 0.011], [0.0001, 0.012]], 9);
      ms.pop();
      ms.pop();
    }
    // the crank on the right side, a turned wooden knob
    tube(ms, 'iron', [V(0.205, 0.22, 0.02), V(0.235, 0.22, 0.02), V(0.245, 0.27, 0.06), V(0.26, 0.31, 0.08)], 0.007, 5, { samples: 6 });
    ms.pushT(0.26, 0.31, 0.08, 0, 0, -Math.PI / 2); lathe(ms, 'board_dark', [[0.0001, 0], [0.012, 0.004], [0.014, 0.03], [0.009, 0.045], [0.0001, 0.046]], 8); ms.pop();
    ms.pushT(0.2, 0.22, 0.02, 0, 0, -Math.PI / 2); lathe(ms, 'iron', [[0.0001, 0], [0.026, 0], [0.026, 0.012], [0.0001, 0.012]], 10); ms.pop();
  });
}

export function rad(seed: number): Rand { return new Rand(seed); }
void THREE;

/** an iron bed frame, rusted: head and foot rails of tube, a sagging spring of wire mesh (frame along Z, 2 m) */
export const bedFrame: W = (ms, x, y, z, ry = 0) => at(ms, x, y, z, ry, () => {
  const w = 0.9, L = 1.95;
  for (const zz of [-L / 2, L / 2]) {
    const hgt = zz < 0 ? 1.1 : 0.8;
    tube(ms, 'rusty_red', [V(-w / 2, 0, zz), V(-w / 2, hgt, zz), V(w / 2, hgt, zz), V(w / 2, 0, zz)], 0.016, 5, { smooth: false });
    for (let k = 1; k < 5; k++) tube(ms, 'rusty_red', [V(-w / 2 + k * w / 5, 0.38, zz), V(-w / 2 + k * w / 5, hgt, zz)], 0.008, 4, { smooth: false });
  }
  for (const s of [-1, 1]) boxAt(ms, 'rusty_red', s * w / 2, 0.38, 0, 0.03, 0.05, L);
  ms.quad('wiremesh', V(-w / 2, 0.36, L / 2), V(w / 2, 0.36, L / 2), V(w / 2, 0.3, -L / 2), V(-w / 2, 0.3, -L / 2), [0, 0], [w, 0], [w, L], [0, L]);
});

/** r9-props: a plank crate (origin at the foot, centred): a dark core seen through the gaps, three planks a face with
 *  ~6 mm gaps, end battens at the corners, a plank lid (lid: 0 = none, 1 = on, 2 = askew) with two cleats. Overall:
 *  w + 0.044 x (y0 + h + 0.04 + 0.022) x d + 0.04. Use it for any crate instead of a solid box. */
export function plankCrate(ms: Mesher, mat: string, w: number, h: number, d: number, r: Rand, o: { y0?: number; lid?: 0 | 1 | 2; rows?: number; core?: string } = {}): void {
  const y0 = o.y0 ?? 0, rows = o.rows ?? 3, gap = 0.006, ph = (h - gap * (rows - 1)) / rows;
  boxAt(ms, o.core ?? 'board_dark', 0, y0 + h / 2, 0, w - 0.05, h - 0.02, d - 0.05, 0, { bevel: 0 });
  for (let k = 0; k < rows; k++) {
    const yy = y0 + ph / 2 + k * (ph + gap);
    for (const sz of [-1, 1]) board(ms, mat, r, 0, yy, sz * (d / 2 - 0.01), w, ph, 0.02, 0, { grain: 'x' });
    for (const sx of [-1, 1]) board(ms, mat, r, sx * (w / 2 - 0.01), yy, 0, 0.02, ph, d - 0.04, 0, { grain: 'z' });
  }
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) board(ms, mat, r, sx * (w / 2 + 0.011), y0 + h / 2, sz * (d / 2 - 0.03), 0.022, h, 0.06, 0, { grain: 'y' });
  const lid = o.lid ?? 1;
  if (!lid) return;
  ms.pushT(lid === 2 ? 0.05 : 0, lid === 2 ? 0.018 : 0, lid === 2 ? -0.04 : 0, lid === 2 ? 0.08 : 0, 0, lid === 2 ? 0.04 : 0); // askew: rests on one edge
  const n = Math.max(2, Math.round((d + 0.04) / 0.135)), pw = (d + 0.04) / n;
  for (let k = 0; k < n; k++) board(ms, mat, r, 0, y0 + h + 0.02, -(d + 0.04) / 2 + (k + 0.5) * pw, w + 0.04, 0.04, pw - 0.005, 0, { grain: 'x' });
  for (const sx of [-1, 1]) board(ms, mat, r, sx * (w / 2 - 0.13), y0 + h + 0.051, 0, 0.07, 0.022, d + 0.04, 0, { grain: 'z' });
  ms.pop();
}

/** an army surplus crate with rope handles and a stencil */
export const armyCrate: W = (ms, x, y, z, ry = 0, seed = 1) => at(ms, x, y, z, ry, () => {
  // r9-props: built from planks (was one solid block), same 1.24 x 0.49 x 0.54 envelope
  plankCrate(ms, 'planks_grey', 1.2, 0.44, 0.5, new Rand(seed), { y0: 0.01 });
  for (const s of [-1, 1]) tube(ms, 'rope', [V(s * 0.623, 0.32, -0.08), V(s * 0.67, 0.28, 0), V(s * 0.623, 0.32, 0.08)], 0.012, 4, { samples: 4 });
  ms.pushT(0, 0.25, 0.252); card(ms, 'kettle_stencil', 0.8, 0.2); ms.pop();
});
