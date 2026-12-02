// Packaging geometry: the shapes real packages have, with UVs that follow the dielines the labels were drawn on
// (tools/designs.py). Sizes in millimetres in, metres out; products stand on y = 0 and face +Z.
//
//   wrap(ms, key, r, y0, y1)            a label wrapped round a can / tin / bottle (front panel at +Z)
//   cone(...)                            a wrapped band on a cone (bottle necks, tapered tins)
//   disc(ms, key, y, r)                  a printed lid, planar mapped
//   lathePiece(ms, mat, profile, key)    a turned part (rims, beads, caps) mapped across a swatch
//   boxDie(ms, key, w, h, d)             a carton on its dieline: [front][right][back][left], top and bottom flaps
//   bandBox(ms, key, w, h, d, cap)       four printed sides, the ends from another piece (tins, sleeves)
//   sleeve(ms, key, w, h, d, order)      a band round the X axis (match box sleeve, cheese band)
//   bag(ms, key, w, h, d, o)             a gusseted paper bag that bulges, creases and pinches shut at the top
//   pouch(ms, key, w, h, d, o)           a film or paper pouch: puffed, crimped seals, stand-up bottom
//   flat(ms, key, w, h)                  a sticker or card (a quad in the current frame, facing +Z)
import * as THREE from 'three';
import { Mesher, lathe, V } from '../kit';
import { PACK_RECTS, PACK_MM, PACK_SIZE } from './atlas';

const MM = 0.001;
export type UV = [number, number];

/** millimetres in a piece (x from its left, y from its top) -> atlas uv */
export function pieceUV(key: string): { w: number; h: number; uv: (x: number, y: number) => UV } {
  const r = PACK_RECTS[key], m = PACK_MM[key];
  if (!r || !m) throw new Error(`no packaging piece ${key}`);
  const S = PACK_SIZE;
  return { w: m[0], h: m[1], uv: (x, y) => [(r[0] + (x / m[0]) * r[2]) / S, 1 - (r[1] + (y / m[1]) * r[3]) / S] };
}

/** a piece's whole rect (or a sub rect in mm) as [u0, v0(bottom), u1, v1(top)] for kit.lathe */
export function rectUV(key: string, x0 = 0, y0 = 0, x1?: number, y1?: number): [number, number, number, number] {
  const p = pieceUV(key);
  const a = p.uv(x0, y1 ?? p.h), b = p.uv(x1 ?? p.w, y0);
  return [a[0], a[1], b[0], b[1]];
}

/** a cylindrical band, radius r (mm), from y0 to y1 (mm), the piece wrapped round it with its centre at +Z.
 *  a0/a1 (radians, 0 = +Z, positive toward +X) restrict it to an arc (a paper label on a bottle). */
export function wrap(ms: Mesher, key: string, r: number, y0: number, y1: number, o: { seg?: number; a0?: number; a1?: number; mat?: string; region?: [number, number, number, number]; r1?: number } = {}): void {
  const p = pieceUV(key);
  const a0 = o.a0 ?? -Math.PI, a1 = o.a1 ?? Math.PI;
  const seg = o.seg ?? Math.max(8, Math.ceil(((a1 - a0) / (Math.PI * 2)) * 44));
  const [rx0, ry0, rx1, ry1] = o.region ?? [0, 0, p.w, p.h];
  const rTop = o.r1 ?? r;
  const mat = o.mat ?? 'pk';
  const slope = (r - rTop) / Math.max(1e-6, y1 - y0);
  for (let k = 0; k < seg; k++) {
    const t0 = k / seg, t1 = (k + 1) / seg;
    const A0 = a0 + (a1 - a0) * t0, A1 = a0 + (a1 - a0) * t1;
    const P = (a: number, y: number, rr: number) => V(Math.sin(a) * rr * MM, y * MM, Math.cos(a) * rr * MM);
    const N = (a: number) => V(Math.sin(a), slope, Math.cos(a)).normalize();
    const u0 = rx0 + (rx1 - rx0) * t0, u1 = rx0 + (rx1 - rx0) * t1;
    const ua = p.uv(u0, ry1), ub = p.uv(u1, ry1), uc = p.uv(u1, ry0), ud = p.uv(u0, ry0);
    const pa = P(A0, y0, r), pb = P(A1, y0, r), pc = P(A1, y1, rTop), pd = P(A0, y1, rTop);
    ms.tri(mat, pa, pb, pc, N(A0), N(A1), N(A1), ua, ub, uc);
    ms.tri(mat, pa, pc, pd, N(A0), N(A1), N(A0), ua, uc, ud);
  }
}

/** a turned profile ([r, y] mm, bottom to top) mapped across a piece (u around, v along) */
export function lathePiece(ms: Mesher, mat: string, profile: [number, number][], key: string, seg = 28): void {
  lathe(ms, mat, profile.map(([r, y]) => [r * MM, y * MM] as [number, number]), seg, { uNorm: true, vNorm: true, uv: rectUV(key), phase: -Math.PI });
}

/** a flat printed disc facing up (or down) at height y, the piece's top toward -Z */
export function disc(ms: Mesher, key: string, y: number, r: number, o: { seg?: number; mat?: string; dome?: number; down?: boolean } = {}): void {
  const p = pieceUV(key);
  const seg = o.seg ?? 36;
  const mat = o.mat ?? 'pk';
  const dome = o.dome ?? 0;
  const U = (x: number, z: number) => p.uv(p.w / 2 + (x / (2 * r)) * p.w, p.h / 2 + (z / (2 * r)) * p.h);
  const rings = dome ? 3 : 1;
  const pt = (a: number, f: number) => V(Math.sin(a) * r * f * MM, (y + dome * (1 - f * f)) * MM, Math.cos(a) * r * f * MM);
  const nr = (a: number, f: number) => (dome ? V(Math.sin(a) * f * dome * 2 / r, 1, Math.cos(a) * f * dome * 2 / r).normalize() : V(0, 1, 0)).multiplyScalar(o.down ? -1 : 1);
  for (let k = 0; k < seg; k++) {
    const a0 = (k / seg) * Math.PI * 2, a1 = ((k + 1) / seg) * Math.PI * 2;
    for (let i = 0; i < rings; i++) {
      const f0 = i / rings, f1 = (i + 1) / rings;
      const A = pt(a0, f0), B = pt(a0, f1), C = pt(a1, f1), D = pt(a1, f0);
      const uA = U(A.x / MM, A.z / MM), uB = U(B.x / MM, B.z / MM), uC = U(C.x / MM, C.z / MM), uD = U(D.x / MM, D.z / MM);
      if (o.down) {
        ms.tri(mat, A, C, B, nr(a0, f0), nr(a1, f1), nr(a0, f1), uA, uC, uB);
        if (i > 0) ms.tri(mat, A, D, C, nr(a0, f0), nr(a1, f0), nr(a1, f1), uA, uD, uC);
      } else {
        ms.tri(mat, A, B, C, nr(a0, f0), nr(a0, f1), nr(a1, f1), uA, uB, uC);
        if (i > 0) ms.tri(mat, A, C, D, nr(a0, f0), nr(a1, f1), nr(a1, f0), uA, uC, uD);
      }
    }
  }
}

/** a quad facing +Z in the current frame (centred), the whole piece or a sub rect (mm) on it */
export function flat(ms: Mesher, key: string, w: number, h: number, o: { mat?: string; region?: [number, number, number, number]; back?: boolean } = {}): void {
  const p = pieceUV(key);
  const [x0, y0, x1, y1] = o.region ?? [0, 0, p.w, p.h];
  const mat = o.mat ?? 'pk';
  const W = (w * MM) / 2, H = (h * MM) / 2;
  ms.quad(mat, V(-W, -H, 0), V(W, -H, 0), V(W, H, 0), V(-W, H, 0), p.uv(x0, y1), p.uv(x1, y1), p.uv(x1, y0), p.uv(x0, y0));
  if (o.back) ms.quad(mat, V(W, -H, 0), V(-W, -H, 0), V(-W, H, 0), V(W, H, 0), p.uv(x0, y1), p.uv(x1, y1), p.uv(x1, y0), p.uv(x0, y0));
}

type Pt = [number, number];
/** quad with piece-mm uv corners (a b c d counter-clockwise seen from outside) */
function q(ms: Mesher, mat: string, p: ReturnType<typeof pieceUV>, a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, d: THREE.Vector3, ua: Pt, ub: Pt, uc: Pt, ud: Pt): void {
  ms.quad(mat, a.multiplyScalar(MM), b.multiplyScalar(MM), c.multiplyScalar(MM), d.multiplyScalar(MM), p.uv(...ua), p.uv(...ub), p.uv(...uc), p.uv(...ud));
}

/** a carton on its dieline, standing on y = 0: [front w][right d][back w][left d] x [top d][body h][bottom d].
 *  bevel (mm) rounds the vertical edges with a narrow strip so they catch the light. */
export function boxDie(ms: Mesher, key: string, w: number, h: number, d: number, o: { mat?: string; top?: boolean; bottom?: boolean; bevel?: number } = {}): void {
  const p = pieceUV(key), mat = o.mat ?? 'pk';
  const x = w / 2, z = d / 2;
  const T = d, B = d + h;
  const b = Math.min(o.bevel ?? 0.8, w * 0.1, d * 0.1);
  // sides, inset by the bevel; the bevel strips share the panel edge texels
  q(ms, mat, p, V(-x + b, 0, z), V(x - b, 0, z), V(x - b, h, z), V(-x + b, h, z), [b, B], [w - b, B], [w - b, T], [b, T]);
  q(ms, mat, p, V(x, 0, z - b), V(x, 0, -z + b), V(x, h, -z + b), V(x, h, z - b), [w + b, B], [w + d - b, B], [w + d - b, T], [w + b, T]);
  q(ms, mat, p, V(x - b, 0, -z), V(-x + b, 0, -z), V(-x + b, h, -z), V(x - b, h, -z), [w + d + b, B], [2 * w + d - b, B], [2 * w + d - b, T], [w + d + b, T]);
  q(ms, mat, p, V(-x, 0, -z + b), V(-x, 0, z - b), V(-x, h, z - b), V(-x, h, -z + b), [2 * w + d + b, B], [2 * w + 2 * d - b, B], [2 * w + 2 * d - b, T], [2 * w + d + b, T]);
  if (b > 0) {
    const corner = (cx: number, cz: number, ax: number, az: number, bx: number, bz: number, uA: number, uB: number) => {
      // a 45 degree chamfer from (ax, az) to (bx, bz) around the corner (cx, cz)
      void cx; void cz;
      const nA = V(ax, 0, az), nB = V(bx, 0, bz);
      const n = V((nA.x + nB.x), 0, (nA.z + nB.z)).normalize();
      ms.tri(mat, nA.clone().multiplyScalar(MM), nB.clone().multiplyScalar(MM), V(bx, h, bz).multiplyScalar(MM), n, n, n, p.uv(uA, B), p.uv(uB, B), p.uv(uB, T));
      ms.tri(mat, nA.clone().multiplyScalar(MM), V(bx, h, bz).multiplyScalar(MM), V(ax, h, az).multiplyScalar(MM), n, n, n, p.uv(uA, B), p.uv(uB, T), p.uv(uA, T));
    };
    corner(x, z, x - b, z, x, z - b, w - b, w + b);
    corner(x, -z, x, -z + b, x - b, -z, w + d - b, w + d + b);
    corner(-x, -z, -x + b, -z, -x, -z + b, 2 * w + d - b, 2 * w + d + b);
    corner(-x, z, -x, z - b, -x + b, z, 2 * w + 2 * d - b, 2 * w + 2 * d);
  }
  if (o.top !== false) q(ms, mat, p, V(-x, h, z), V(x, h, z), V(x, h, -z), V(-x, h, -z), [0, T], [w, T], [w, 0], [0, 0]);
  if (o.bottom !== false) q(ms, mat, p, V(-x, 0, -z), V(x, 0, -z), V(x, 0, z), V(-x, 0, z), [0, B + d], [w, B + d], [w, B], [0, B]);
}

/** four printed sides ([front w][right d][back w][left d] x h) and caps from another piece (tinplate) */
export function bandBox(ms: Mesher, key: string, w: number, h: number, d: number, capKey: string, o: { mat?: string; y0?: number; caps?: boolean } = {}): void {
  const p = pieceUV(key), c = pieceUV(capKey), mat = o.mat ?? 'pk';
  const x = w / 2, z = d / 2, y0 = o.y0 ?? 0, y1 = y0 + h;
  q(ms, mat, p, V(-x, y0, z), V(x, y0, z), V(x, y1, z), V(-x, y1, z), [0, h], [w, h], [w, 0], [0, 0]);
  q(ms, mat, p, V(x, y0, z), V(x, y0, -z), V(x, y1, -z), V(x, y1, z), [w, h], [w + d, h], [w + d, 0], [w, 0]);
  q(ms, mat, p, V(x, y0, -z), V(-x, y0, -z), V(-x, y1, -z), V(x, y1, -z), [w + d, h], [2 * w + d, h], [2 * w + d, 0], [w + d, 0]);
  q(ms, mat, p, V(-x, y0, -z), V(-x, y0, z), V(-x, y1, z), V(-x, y1, -z), [2 * w + d, h], [2 * w + 2 * d, h], [2 * w + 2 * d, 0], [2 * w + d, 0]);
  if (o.caps === false) return;
  q(ms, mat, c, V(-x, y1, z), V(x, y1, z), V(x, y1, -z), V(-x, y1, -z), [0, c.h], [c.w, c.h], [c.w, 0], [0, 0]);
  q(ms, mat, c, V(-x, y0, -z), V(x, y0, -z), V(x, y0, z), V(-x, y0, z), [0, c.h], [c.w, c.h], [c.w, 0], [0, 0]);
}

/** a box with every face mapped to a whole swatch piece (trays, bricks, parcels), standing on y0 */
export function boxSw(ms: Mesher, key: string, w: number, h: number, d: number, o: { mat?: string; y0?: number; ends?: string } = {}): void {
  const p = pieceUV(key), mat = o.mat ?? 'pk';
  const e = o.ends ? pieceUV(o.ends) : p;
  const x = w / 2, z = d / 2, y0 = o.y0 ?? 0, y1 = y0 + h;
  const A: Pt = [0, p.h], Bq: Pt = [p.w, p.h], C: Pt = [p.w, 0], D: Pt = [0, 0];
  const eA: Pt = [0, e.h], eB: Pt = [e.w, e.h], eC: Pt = [e.w, 0], eD: Pt = [0, 0];
  q(ms, mat, p, V(-x, y0, z), V(x, y0, z), V(x, y1, z), V(-x, y1, z), A, Bq, C, D);
  q(ms, mat, p, V(x, y0, -z), V(-x, y0, -z), V(-x, y1, -z), V(x, y1, -z), A, Bq, C, D);
  q(ms, mat, e, V(x, y0, z), V(x, y0, -z), V(x, y1, -z), V(x, y1, z), eA, eB, eC, eD);
  q(ms, mat, e, V(-x, y0, -z), V(-x, y0, z), V(-x, y1, z), V(-x, y1, -z), eA, eB, eC, eD);
  q(ms, mat, p, V(-x, y1, z), V(x, y1, z), V(x, y1, -z), V(-x, y1, -z), A, Bq, C, D);
  q(ms, mat, p, V(-x, y0, -z), V(x, y0, -z), V(x, y0, z), V(-x, y0, z), A, Bq, C, D);
}

export type SleeveFace = 'top' | 'front' | 'bottom' | 'back';
/** a band round the X axis (w along x), its rows in `order` (each row as tall as that face), open ends */
export function sleeve(ms: Mesher, key: string, w: number, h: number, d: number, order: SleeveFace[], o: { mat?: string; y0?: number } = {}): void {
  const p = pieceUV(key), mat = o.mat ?? 'pk';
  const x = w / 2, z = d / 2, y0 = o.y0 ?? 0, y1 = y0 + h;
  let row = 0;
  for (const f of order) {
    const sz = f === 'top' || f === 'bottom' ? d : h;
    const r0 = row, r1 = row + sz;
    // each row reads top-to-bottom as you roll the box toward you from the top
    if (f === 'top') q(ms, mat, p, V(-x, y1, z), V(x, y1, z), V(x, y1, -z), V(-x, y1, -z), [0, r1], [w, r1], [w, r0], [0, r0]);
    if (f === 'front') q(ms, mat, p, V(-x, y0, z), V(x, y0, z), V(x, y1, z), V(-x, y1, z), [0, r1], [w, r1], [w, r0], [0, r0]);
    if (f === 'bottom') q(ms, mat, p, V(-x, y0, -z), V(x, y0, -z), V(x, y0, z), V(-x, y0, z), [0, r1], [w, r1], [w, r0], [0, r0]);
    if (f === 'back') q(ms, mat, p, V(-x, y1, -z), V(x, y1, -z), V(x, y0, -z), V(-x, y0, -z), [0, r1], [w, r1], [w, r0], [0, r0]);
    row = r1;
  }
}

// ---------------------------------------------------------------------------------------------- soft packages
/** a deterministic hash noise in -1..1 */
function hn(i: number, j: number, s: number): number {
  const v = Math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453;
  return (v - Math.floor(v)) * 2 - 1;
}

interface SoftOpts {
  mat?: string; seed?: number; puff?: number; crumple?: number;
  /** fraction of the height (from the top) that is pinched flat (folded / heat-sealed top) */
  pinch?: number;
  /** stand-up pouch: the bottom keeps its depth */
  standUp?: boolean;
  /** gusset fold depth (fraction of d) */
  fold?: number;
  bottomKey?: string;
  rows?: number;
}

/**
 * Shared soft-package mesher: a grid round the perimeter ([front w][side d][back w][side d] in piece mm along u)
 * and up the height, puffed, pinched and crumpled, with smooth normals.
 * uOf(edge, t) maps a perimeter position to piece x.
 */
function soft(ms: Mesher, key: string, w: number, h: number, d: number, o: SoftOpts, uOf: (side: number, t: number) => number): void {
  const p = pieceUV(key), mat = o.mat ?? 'pk';
  const seed = o.seed ?? 1, puff = o.puff ?? d * 0.12, crumple = o.crumple ?? 0.8, pinch = o.pinch ?? 0, fold = o.fold ?? 0.3;
  const segs = [10, 6, 10, 6];
  const rows = o.rows ?? 16;
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const cols: { side: number; t: number }[] = [];
  for (let s = 0; s < 4; s++) for (let k = 0; k < segs[s]; k++) cols.push({ side: s, t: k / segs[s] });
  cols.push({ side: 0, t: 0 }); // closing column (duplicate of the first with u at the far end)
  const nc = cols.length;
  for (let j = 0; j <= rows; j++) {
    const ty = j / rows, y = ty * h;
    const top = pinch > 0 ? Math.max(0, (ty - (1 - pinch)) / pinch) : 0;
    const depthK = 1 - Math.min(1, top * 1.25) * 0.97;
    const bot = o.standUp ? 1 : Math.min(1, ty * 6 + 0.25);
    for (let c = 0; c < nc; c++) {
      const { side, t } = cols[c];
      const last = c === nc - 1;
      let X = 0, Z = 0, nx = 0, nz = 0;
      const hd = (d / 2) * depthK;
      if (side === 0) { X = -w / 2 + w * t; Z = hd; nz = 1; }
      else if (side === 1) { X = w / 2; Z = hd - 2 * hd * t; nx = 1; }
      else if (side === 2) { X = w / 2 - w * t; Z = -hd; nz = -1; }
      else { X = -w / 2; Z = -hd + 2 * hd * t; nx = -1; }
      // gusset folds in (more near the pinched top)
      if (side === 1 || side === 3) X -= Math.sign(X) * (fold + top * 0.5) * d * 0.5 * Math.sin(Math.PI * t) * depthK;
      // front/back puff
      if (side === 0 || side === 2) {
        const bulge = Math.pow(Math.sin(Math.PI * t), 0.7) * Math.pow(Math.sin(Math.PI * Math.min(1, ty * 1.05)), 0.5) * bot;
        Z += Math.sign(Z || 1) * puff * bulge * depthK;
      }
      // crumple: hash noise along the normal, stronger in the middle of panels
      const cr = crumple * (0.5 + 0.5 * Math.sin(Math.PI * t)) * (j === 0 ? 0.2 : 1);
      const nn = hn(last ? 0 : c, j, seed) * cr;
      X += nx * nn; Z += nz * nn;
      if (side === 0 || side === 2) X += hn(c, j + 50, seed) * crumple * 0.3;
      pos.push(X * MM, y * MM, Z * MM);
      const ux = last ? uOf(4, 0) : uOf(side, t);
      const [u, v] = p.uv(ux, h - y);
      uv.push(u, v);
    }
  }
  for (let j = 0; j < rows; j++) for (let c = 0; c < nc - 1; c++) {
    const a = j * nc + c, b = a + 1, cc = a + nc + 1, dd = a + nc;
    idx.push(a, b, cc, a, cc, dd);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  ms.geom(mat, g);
  g.dispose();
  // the seal / fold along the top
  if (pinch > 0) {
    const yT = h * MM, th = 0.0012;
    const u0 = p.uv(uOf(0, 0), 0), u1 = p.uv(uOf(0, 1) - 0.01, 0), u2 = p.uv(uOf(0, 1) - 0.01, Math.min(8, h * 0.05)), u3 = p.uv(uOf(0, 0), Math.min(8, h * 0.05));
    const W = (w / 2) * MM;
    ms.quad(mat, V(-W, yT - 0.006, th), V(W, yT - 0.006, th), V(W, yT + 0.002, th * 0.5), V(-W, yT + 0.002, th * 0.5), u3, u2, u1, u0);
    ms.quad(mat, V(W, yT - 0.006, -th), V(-W, yT - 0.006, -th), V(-W, yT + 0.002, -th * 0.5), V(W, yT + 0.002, -th * 0.5), u3, u2, u1, u0);
  }
  if (o.bottomKey) {
    const b = pieceUV(o.bottomKey);
    const W = (w / 2) * MM, D = (d / 2) * MM;
    ms.quad(mat, V(-W, 0.0005, -D), V(W, 0.0005, -D), V(W, 0.0005, D), V(-W, 0.0005, D), b.uv(0, b.h), b.uv(b.w, b.h), b.uv(b.w, 0), b.uv(0, 0));
  }
}

/** a gusseted paper bag on the bag dieline [front w][gusset d][back w][gusset d] */
export function bag(ms: Mesher, key: string, w: number, h: number, d: number, o: SoftOpts = {}): void {
  soft(ms, key, w, h, d, { fold: 0.35, pinch: 0.12, bottomKey: 'kraft', ...o }, (side, t) => {
    if (side === 4) return 2 * w + 2 * d;
    return side === 0 ? w * t : side === 1 ? w + d * t : side === 2 ? w + d + w * t : 2 * w + d + d * t;
  });
}

/** a pouch on [front w][back w]: the narrow sides take the edge of each panel */
export function pouch(ms: Mesher, key: string, w: number, h: number, d: number, o: SoftOpts = {}): void {
  soft(ms, key, w, h, d, { fold: 0.9, pinch: 0.1, puff: d * 0.35, standUp: true, ...o }, (side, t) => {
    if (side === 4) return 2 * w;
    return side === 0 ? w * t : side === 1 ? w + 0.5 * t : side === 2 ? w + w * t : 2 * w - 0.5 + 0.5 * t;
  });
}

/** a gable-top carton: body on [front][right][back][left] rows below `gable` mm, the roof slopes and the fin above */
export function gableCarton(ms: Mesher, key: string, w: number, h: number, gable: number, gH: number, o: { mat?: string } = {}): void {
  const p = pieceUV(key), mat = o.mat ?? 'pk';
  const x = w / 2, z = w / 2, G = gable;
  const B = G + h;
  q(ms, mat, p, V(-x, 0, z), V(x, 0, z), V(x, h, z), V(-x, h, z), [0, B], [w, B], [w, G], [0, G]);
  q(ms, mat, p, V(x, 0, z), V(x, 0, -z), V(x, h, -z), V(x, h, z), [w, B], [2 * w, B], [2 * w, G], [w, G]);
  q(ms, mat, p, V(x, 0, -z), V(-x, 0, -z), V(-x, h, -z), V(x, h, -z), [2 * w, B], [3 * w, B], [3 * w, G], [2 * w, G]);
  q(ms, mat, p, V(-x, 0, -z), V(-x, 0, z), V(-x, h, z), V(-x, h, -z), [3 * w, B], [4 * w, B], [4 * w, G], [3 * w, G]);
  // roof: front and back slopes meet at the ridge; the side gussets are triangles
  const yr = h + gH;
  q(ms, mat, p, V(-x, h, z), V(x, h, z), V(x, yr, 1), V(-x, yr, 1), [0, G], [w, G], [w, 0], [0, 0]);
  q(ms, mat, p, V(x, h, -z), V(-x, h, -z), V(-x, yr, -1), V(x, yr, -1), [2 * w, G], [3 * w, G], [3 * w, 0], [2 * w, 0]);
  for (const s of [1, -1]) {
    const x0 = s > 0 ? w : 3 * w;
    const a = V(s * x, h, s * z), b = V(s * x, h, -s * z), c = V(s * x * 0.96, yr, 0);
    const n = V(s, 0.25, 0).normalize();
    ms.tri(mat, a.clone().multiplyScalar(MM), b.clone().multiplyScalar(MM), c.clone().multiplyScalar(MM), n, n, n, p.uv(x0, G), p.uv(x0 + w, G), p.uv(x0 + w / 2, 4));
  }
  // the sealed fin
  const fin = (sz: number) => q(ms, mat, p, V(-x, yr, sz), V(x, yr, sz), V(x, yr + 9, sz), V(-x, yr + 9, sz), [w, 8], [2 * w, 8], [2 * w, 0], [w, 0]);
  fin(1);
  q(ms, mat, p, V(x, yr, -1), V(-x, yr, -1), V(-x, yr + 9, -1), V(x, yr + 9, -1), [3 * w, 8], [4 * w, 8], [4 * w, 0], [3 * w, 0]);
  void fin;
}

/** a closed, puffed parcel (butcher paper, film over a tray, a moulded lid): a subdivided box whose faces bulge out,
 *  every face mapped to the whole swatch, crumpled a little. Stands on y0 (mm). */
export function pillow(ms: Mesher, key: string, w: number, h: number, d: number, o: { mat?: string; puff?: number; crumple?: number; seed?: number; y0?: number; topPuff?: number } = {}): void {
  const p = pieceUV(key), mat = o.mat ?? 'pk';
  const puff = o.puff ?? Math.min(w, d) * 0.04, topPuff = o.topPuff ?? puff * 1.5, cr = o.crumple ?? 0.5, seed = o.seed ?? 1, y0 = o.y0 ?? 0;
  const g = new THREE.BoxGeometry(w, h, d, 8, 3, 6);
  const pos = g.attributes.position as THREE.BufferAttribute, uv = g.attributes.uv as THREE.BufferAttribute, nrm = g.attributes.normal as THREE.BufferAttribute;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const nx = nrm.getX(i), ny = nrm.getY(i), nz = nrm.getZ(i);
    const fx = 1 - (2 * x / w) ** 2, fy = 1 - (2 * y / h) ** 2, fz = 1 - (2 * z / d) ** 2;
    let X = x, Y = y, Z = z;
    if (ny > 0.5) Y += topPuff * fx * fz;
    else if (ny < -0.5) Y -= puff * 0.2 * fx * fz;
    else if (Math.abs(nz) > 0.5) Z += Math.sign(nz) * puff * fx * Math.max(0, fy);
    else X += Math.sign(nx) * puff * fz * Math.max(0, fy);
    const k = Math.min(fx, fz, Math.max(0, fy)) > 0 ? 1 : 0.3;
    X += hn(i, 1, seed) * cr * k; Y += hn(i, 2, seed) * cr * 0.5 * k; Z += hn(i, 3, seed) * cr * k;
    pos.setXYZ(i, X * MM, (Y + h / 2 + y0) * MM, Z * MM);
    const [u, v] = p.uv(uv.getX(i) * p.w, (1 - uv.getY(i)) * p.h);
    uv.setXY(i, u, v);
  }
  g.computeVertexNormals();
  ms.geom(mat, g);
  g.dispose();
}
