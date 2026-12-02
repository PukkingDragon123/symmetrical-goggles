// FLOCK BIRDS (round 7): low-poly realistic birds built in code for the many birds of the bush (songbird flocks,
// crows, hawks, the owl, the heron, mergansers and mallards with ducklings, hummingbirds). One InstancedMesh per
// species (one draw call however many are out), animated in the vertex shader from per-instance attributes:
//   iA = (flap phase rad, fold 0..1, head yaw rad, head pitch rad)    fold 1 = perched (wings folded, legs down),
//                                                                       fold 0 = flying (wings out, legs tucked)
//   iB = (flap amplitude rad, wing lift rad (dihedral / glide set), tail spread 0..1, unused)
// The mesh: a lofted body-neck-head (elliptical rings along a spline), a bill, an optional crest, a fanned tail,
// two cambered wings (each vertex carries its spread and its folded position and normal), legs with toes, and two
// small dark bead eyes. Its texture is painted per species from field marks (birds/flockspecies.ts) with feather
// strokes, scalloped feather edges on the wings and a catch-light in each eye.
//   const fm = new FlockMesh(SPECIES.siskin, 64); scene.add(fm.mesh);
//   fm.begin(); fm.add(pos, yaw, pitch, roll, scale, iA0..3, iB0..3); fm.end();   // every frame
import * as THREE from 'three';
import { G } from '../../gfx/globals';
import { look } from '../../game/quality';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import type { BirdSpecies, Part } from './flockspecies';

type V3 = [number, number, number];
const TAU = Math.PI * 2;
const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

// texture regions (u0, v0, u1, v1) per part
const REG: Record<Part, [number, number, number, number]> = {
  body: [0, 0, 1, 0.5], wingTop: [0, 0.5, 0.5, 0.76], wingBot: [0.5, 0.5, 1, 0.76],
  tailTop: [0, 0.76, 0.25, 1], tailBot: [0.25, 0.76, 0.5, 1], bill: [0.5, 0.76, 0.66, 1], legs: [0.66, 0.76, 0.8, 1],
  eye: [0.8, 0.76, 0.9, 1], crest: [0.9, 0.76, 1, 1],
};
const PARTS: Part[] = ['body', 'wingTop', 'wingBot', 'tailTop', 'tailBot', 'bill', 'legs', 'eye', 'crest'];

interface Build {
  pos: number[]; fold: number[]; nrm: number[]; foldN: number[]; uv: number[]; part: number[]; idx: number[];
  /** paint params per vertex: part index, a, b */
  pp: number[];
}
function newBuild(): Build { return { pos: [], fold: [], nrm: [], foldN: [], uv: [], part: [], idx: [], pp: [] }; }
/** add a vertex: spread (flight) pose p, folded (perched) pose f, part tag (signed wing span, head weight), uv, paint */
function vert(B: Build, p: V3, f: V3, tag: [number, number], uv: [number, number], part: Part, a: number, b: number): number {
  const i = B.pos.length / 3;
  B.pos.push(p[0], p[1], p[2]); B.fold.push(f[0], f[1], f[2]); B.part.push(tag[0], tag[1]);
  const r = REG[part]; B.uv.push(lerp(r[0], r[2], uv[0]), lerp(r[1], r[3], uv[1]));
  B.pp.push(PARTS.indexOf(part), a, b);
  B.nrm.push(0, 0, 0); B.foldN.push(0, 0, 0);
  return i;
}
/** a grid of (nu+1) x (nv+1) vertices (made by fn) as quads; flip reverses the winding */
function grid(B: Build, nu: number, nv: number, fn: (i: number, j: number) => number, flip = false) {
  const ids: number[] = [];
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) ids.push(fn(i, j));
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
    const a = ids[j * (nu + 1) + i], b = ids[j * (nu + 1) + i + 1], c = ids[(j + 1) * (nu + 1) + i], d = ids[(j + 1) * (nu + 1) + i + 1];
    if (flip) B.idx.push(a, b, c, b, d, c); else B.idx.push(a, c, b, b, c, d);
  }
}
function catmull(p0: number, p1: number, p2: number, p3: number, t: number) {
  const t2 = t * t, t3 = t2 * t;
  return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
}

export interface BirdGeo { geo: THREE.BufferGeometry; shoulder: V3; headPivot: V3; headPivotPerch: V3; tris: number; tHead: number; tNeck: number; /** body bottom above the feet (m) */ legLen: number; /** height of the body's centre line */ yb: number; length: number }

/** build a species' mesh (metres, +z forward, +y up, feet at y = 0 when perched) */
export function buildBird(S: BirdSpecies): BirdGeo {
  const B = newBuild();
  const s = S.shape;
  const L = s.len, Wd = s.width, Hb = s.depth, leg = s.leg;
  const yb = leg + Hb * 0.5;
  // ---- the spine: tail base -> rump -> belly -> breast -> neck -> head -> head front
  const up = s.neckUp, nx = Math.cos(up), ny = Math.sin(up);
  const neckBase: V3 = [0, yb + Hb * 0.22, L * 0.36];
  const headC: V3 = [0, neckBase[1] + ny * s.neck + s.head * 0.15, neckBase[2] + nx * s.neck];
  const ctrl: { p: V3; rx: number; ry: number; t: 'b' | 'n' | 'h' }[] = [
    { p: [0, yb + Hb * 0.12, -L * 0.5], rx: Wd * 0.2, ry: Hb * 0.16, t: 'b' },
    { p: [0, yb + Hb * 0.06, -L * 0.36], rx: Wd * 0.38, ry: Hb * 0.34, t: 'b' },
    { p: [0, yb, -L * 0.1], rx: Wd * 0.5, ry: Hb * 0.5, t: 'b' },
    { p: [0, yb + Hb * 0.02, L * 0.16], rx: Wd * 0.48, ry: Hb * 0.47, t: 'b' },
    { p: [0, yb + Hb * 0.12, L * 0.3], rx: Wd * 0.38, ry: Hb * 0.36, t: 'b' },
    { p: neckBase, rx: Math.max(s.neckR, Wd * 0.24), ry: Math.max(s.neckR, Hb * 0.24), t: 'n' },
    { p: [0, neckBase[1] + ny * s.neck * 0.55, neckBase[2] + nx * s.neck * 0.55], rx: s.neckR, ry: s.neckR, t: 'n' },
    { p: [headC[0], headC[1] - s.head * 0.15, headC[2] - s.head * 0.95], rx: s.head * 0.72, ry: s.head * 0.72, t: 'h' },
    { p: [headC[0], headC[1], headC[2] - s.head * 0.35], rx: s.head * 0.98, ry: s.head * 0.98, t: 'h' },
    { p: [headC[0], headC[1], headC[2] + s.head * 0.35], rx: s.head * 0.88, ry: s.head * 0.9, t: 'h' },
    { p: [headC[0], headC[1] - s.head * 0.05, headC[2] + s.head * 0.85], rx: Math.max(s.billR * s.billW * 1.15, s.head * 0.3 * Math.min(1.4, s.billW)), ry: Math.max(s.billR * 1.15, s.head * 0.3), t: 'h' },
  ];
  const nRing = 22, nSeg = 12;
  const rings: { p: V3; rx: number; ry: number; t: number; head: number; tg: V3 }[] = [];
  for (let i = 0; i <= nRing; i++) {
    const u = i / nRing * (ctrl.length - 1), k = Math.min(ctrl.length - 2, Math.floor(u)), f = u - k;
    const c = (j: number) => ctrl[clamp(j, 0, ctrl.length - 1)];
    const p: V3 = [0, catmull(c(k - 1).p[1], c(k).p[1], c(k + 1).p[1], c(k + 2).p[1], f), catmull(c(k - 1).p[2], c(k).p[2], c(k + 1).p[2], c(k + 2).p[2], f)];
    const rx = Math.max(0.0008, catmull(c(k - 1).rx, c(k).rx, c(k + 1).rx, c(k + 2).rx, f));
    const ry = Math.max(0.0008, catmull(c(k - 1).ry, c(k).ry, c(k + 1).ry, c(k + 2).ry, f));
    const head = c(k).t === 'h' || (c(k).t === 'n' && f > 0.5 && c(k + 1).t !== 'b') ? (c(k).t === 'h' ? 1 : 0.5 + (f - 0.5)) : c(k).t === 'n' ? f * 0.4 : 0;
    rings.push({ p, rx, ry, t: i / nRing, head: clamp(head, 0, 1), tg: [0, 0, 1] });
  }
  for (let i = 0; i <= nRing; i++) {
    const a = rings[Math.max(0, i - 1)].p, b = rings[Math.min(nRing, i + 1)].p, d = Math.hypot(b[1] - a[1], b[2] - a[2]) || 1;
    rings[i].tg = [0, (b[1] - a[1]) / d, (b[2] - a[2]) / d];
  }
  let tNeck = 1, tHead = 1;
  for (let i = 0; i <= nRing; i++) { const u = i / nRing * (ctrl.length - 1); if (u >= 5 && tNeck === 1) tNeck = i / nRing; if (u >= 7 && tHead === 1) tHead = i / nRing; }
  const ringV = (i: number, j: number) => {
    const R = rings[i], th = j / nSeg * TAU;
    // ring frame: x across, "up" perpendicular to the tangent in the yz plane
    const ux = 0, uy = R.tg[2], uz = -R.tg[1];
    const cx = Math.sin(th) * R.rx, cy = Math.cos(th) * R.ry;
    const p: V3 = [cx, R.p[1] + uy * cy, R.p[2] + uz * cy];
    void ux;
    return vert(B, p, p, [0, R.head], [j / nSeg, R.t], 'body', R.t, j / nSeg);
  };
  // caps: the tail end ring closes to a point
  grid(B, nSeg, nRing, (j, i) => ringV(i, j));
  const tip = vert(B, [0, rings[0].p[1], rings[0].p[2] - 0.002], [0, rings[0].p[1], rings[0].p[2] - 0.002], [0, 0], [0.5, 0], 'body', 0, 0.5);
  for (let j = 0; j < nSeg; j++) B.idx.push(tip, j, j + 1);
  const headFront = rings[nRing].p;
  // ---- bill: a cone (flattened for ducks), hooked for raptors and owls
  {
    const n = 8, segs = 4, base = rings[nRing], bl = s.bill;
    const ids: number[][] = [];
    for (let k = 0; k <= segs; k++) {
      const t = k / segs, row: number[] = [];
      const hook = s.billHook * Math.pow(t, 2.2) * bl;
      const cz = headFront[2] + t * bl, cy = headFront[1] - s.billDroop * t * bl - hook;
      const r = s.billR * (1 - t * 0.92);
      for (let j = 0; j <= n; j++) {
        const th = j / n * TAU;
        const p: V3 = [Math.sin(th) * r * s.billW * (k === 0 ? Math.max(1, base.rx / Math.max(1e-4, r * s.billW)) * 0.9 : 1), cy + Math.cos(th) * r * (s.billFlat ? 0.45 : 1), cz];
        row.push(vert(B, p, p, [0, 1], [j / n, t], 'bill', t, j / n));
      }
      ids.push(row);
    }
    for (let k = 0; k < segs; k++) for (let j = 0; j < n; j++) { const a = ids[k][j], b = ids[k][j + 1], c = ids[k + 1][j], d = ids[k + 1][j + 1]; B.idx.push(a, c, b, b, c, d); }
    const tp: V3 = [0, headFront[1] - s.billDroop * bl - s.billHook * bl - 0.0005, headFront[2] + bl * 1.02];
    const t0 = vert(B, tp, tp, [0, 1], [0.5, 1], 'bill', 1, 0.5);
    for (let j = 0; j < n; j++) B.idx.push(ids[segs][j], t0, ids[segs][j + 1]);
  }
  // ---- crest: a swept wedge on the back of the head
  if (s.crest > 0) {
    const h = s.head, c0: V3 = [0, headC[1] + h * 0.82, headC[2] - h * 0.1];
    const pts: V3[] = [[-h * 0.25, c0[1] - h * 0.1, c0[2] + h * 0.3], [h * 0.25, c0[1] - h * 0.1, c0[2] + h * 0.3], [0, c0[1] + s.crest * 0.35, c0[2] - s.crest * 1.05], [-h * 0.22, c0[1] - h * 0.15, c0[2] - h * 0.4], [h * 0.22, c0[1] - h * 0.15, c0[2] - h * 0.4]];
    const ids = pts.map((p, i) => vert(B, p, p, [0, 1], [i === 2 ? 0.5 : i % 2 ? 1 : 0, i === 2 ? 1 : i < 3 ? 0 : 0.5], 'crest', i === 2 ? 1 : 0, 0.5));
    B.idx.push(ids[0], ids[1], ids[2], ids[1], ids[4], ids[2], ids[0], ids[2], ids[3], ids[3], ids[2], ids[4]);
  }
  // ---- tail: a fan, top and bottom surfaces
  {
    const nu = 4, nv = 3, base = rings[1].p, tl = s.tail, tw = s.tailW, th = Math.max(0.0012, Hb * 0.04);
    for (const side of [1, -1]) {
      const part: Part = side > 0 ? 'tailTop' : 'tailBot';
      grid(B, nu, nv, (i, j) => {
        const a = j / nv, b = i / nu, w = tw * (0.45 + 0.55 * a);
        const z = base[2] - a * tl + (a > 0.9 ? s.tailFork * Math.abs(b - 0.5) * 2 * ((a - 0.9) / 0.1) : 0);
        const y = base[1] + a * tl * s.tailUp + side * th * (1 - a * 0.6);
        const p: V3 = [(b - 0.5) * w, y, z];
        return vert(B, p, p, [0, 0], [b, a], part, a, b);
      }, side < 0);
    }
  }
  // ---- wings: spread pose (flight) and folded pose (along the flank, primaries crossing over the rump)
  const shoulder: V3 = [Wd * 0.42, yb + Hb * 0.25, L * 0.12];
  /** the body's ring at a z (radii and centre height), held at the tail end past it */
  const ringAtZ = (z: number) => {
    let i = 0; while (i < nRing && rings[i + 1].p[2] < z) i++;
    const a = rings[i], b = rings[Math.min(nRing, i + 1)], f = b.p[2] > a.p[2] ? clamp((z - a.p[2]) / (b.p[2] - a.p[2]), 0, 1) : 0;
    const r1 = z < rings[0].p[2] ? rings[1] : a;
    return { rx: lerp(r1.rx, b.rx, f), ry: lerp(r1.ry, b.ry, f), y: lerp(a.p[1], b.p[1], f) };
  };
  {
    const nS = 6, nC = 3, span = s.span, ch = s.chord;
    for (const sideX of [1, -1]) for (const surf of [1, -1]) {
      const part: Part = surf > 0 ? 'wingTop' : 'wingBot';
      grid(B, nS, nC, (i, j) => {
        const sp = i / nS, c = j / nC;
        // planform: chord narrows to the tip by shape; the leading edge sweeps back past the wrist
        const tipK = s.wingTip === 'pointed' ? 1 - 0.78 * Math.pow(sp, 1.4) : s.wingTip === 'rounded' ? Math.sqrt(Math.max(0.02, 1 - Math.pow(sp, 2.6))) : 1 - 0.38 * Math.pow(sp, 2);
        const chord = ch * tipK;
        const le = shoulder[2] + ch * 0.18 - (sp > 0.45 ? (sp - 0.45) * ch * (s.wingTip === 'pointed' ? 0.9 : 0.5) : 0);
        const z = le - c * chord;
        const x = shoulder[0] + sp * span;
        const camber = Math.sin(c * Math.PI) * chord * 0.06;
        const thick = (1 - c) * (1 - sp * 0.7) * Math.max(0.0012, ch * 0.05);
        const y = shoulder[1] + sp * span * 0.06 + camber + surf * thick;
        const p: V3 = [x * sideX, y, z];
        // folded: span runs back along the flank (and over the rump), the chord hangs down the side
        const fl = s.foldLen ?? 0.62;
        const along = sp * span * fl;
        const fz = shoulder[2] + ch * 0.05 - along - c * ch * 0.22;
        const R = ringAtZ(fz);
        // round the body from high on the flank (leading edge) down the side (trailing edge); past the rump the
        // primaries close over the back toward the midline
        const past = clamp((rings[1].p[2] - fz) / Math.max(1e-4, s.tail * 0.6), 0, 1);
        const th = (0.3 + c * 0.22) * Math.PI * (1 - past * 0.75);
        const lift = 1.06 + surf * 0.012 + c * 0.02;
        const f: V3 = [Math.sin(th) * R.rx * lift * sideX, R.y + Math.cos(th) * R.ry * lift + past * Hb * 0.05, fz];
        return vert(B, p, f, [sideX * Math.max(0.001, sp), 0], [sp, c], part, sp, c);
      }, (sideX > 0) !== (surf > 0));
    }
  }
  // ---- legs: perched pose straight down with toes; flight pose tucked back under the tail (herons trail them)
  if (leg > 0.004) {
    const r = s.legR, toe = Math.max(0.004, s.toe);
    for (const sx of [1, -1]) {
      const hip: V3 = [sx * Wd * 0.2, leg + Hb * 0.12, L * 0.02];
      const foot: V3 = [sx * Wd * 0.22, 0.002, L * 0.06];
      const tuckFoot: V3 = s.trailLegs ? [sx * Wd * 0.12, yb - Hb * 0.1, -L * 0.5 - leg * 0.95] : [sx * Wd * 0.16, yb - Hb * 0.38, -L * 0.25];
      const n = 4;
      const ids: number[][] = [];
      for (let k = 0; k <= 1; k++) {
        const row: number[] = [];
        for (let j = 0; j <= n; j++) {
          const th = j / n * TAU, ox = Math.cos(th) * r, oz = Math.sin(th) * r;
          const perch: V3 = k ? [foot[0] + ox, foot[1], foot[2] + oz] : [hip[0] + ox, hip[1], hip[2] + oz];
          const fly: V3 = k ? [tuckFoot[0] + ox, tuckFoot[1] + oz, tuckFoot[2]] : [hip[0] + ox, hip[1], hip[2] + oz];
          row.push(vert(B, fly, perch, [0, 0], [j / n, k], 'legs', k, j / n));
        }
        ids.push(row);
      }
      for (let j = 0; j < n; j++) { const a = ids[0][j], b = ids[0][j + 1], c = ids[1][j], d = ids[1][j + 1]; B.idx.push(a, b, c, b, d, c); }
      // toes: three forward, one back (flat thin quads)
      for (const [ang, len] of [[-0.45, 1], [0, 1.15], [0.45, 1], [Math.PI, 0.7]] as const) {
        const dx = Math.sin(ang) * toe * len, dz = Math.cos(ang) * toe * len, w = r * 0.8;
        const px = -Math.cos(ang) * w, pz = Math.sin(ang) * w;
        const q: V3[] = [[foot[0] + px, 0.002, foot[2] + pz], [foot[0] - px, 0.002, foot[2] - pz], [foot[0] + dx + px * 0.4, 0.001, foot[2] + dz + pz * 0.4], [foot[0] + dx - px * 0.4, 0.001, foot[2] + dz - pz * 0.4]];
        const tf: V3 = tuckFoot;
        const qi = q.map((p, i) => vert(B, [tf[0] + (p[0] - foot[0]) * 0.5, tf[1] + (i > 1 ? -0.002 : 0), tf[2] - Math.abs(p[2] - foot[2]) * 0.6], p, [0, 0], [i % 2, i > 1 ? 1 : 0], 'legs', 1, 0.5));
        B.idx.push(qi[0], qi[2], qi[1], qi[1], qi[2], qi[3]);
        B.idx.push(qi[0], qi[1], qi[2], qi[1], qi[3], qi[2]);
      }
    }
  }
  // ---- bead eyes
  {
    const h = s.head, er = s.eye;
    for (const sx of [1, -1]) {
      const dir: V3 = [sx * 0.8, 0.28, s.eyeFwd ?? 0.45]; const dl = Math.hypot(dir[0], dir[1], dir[2]);
      const c: V3 = [headC[0] + dir[0] / dl * h * 0.86, headC[1] + dir[1] / dl * h * 0.86, headC[2] + dir[2] / dl * h * 0.86];
      const nu = 6, nv = 4;
      grid(B, nu, nv, (i, j) => {
        const th = i / nu * TAU, ph = j / nv * Math.PI;
        // the sphere's pole points out of the head
        const lx = Math.sin(ph) * Math.cos(th), ly = Math.sin(ph) * Math.sin(th), lz = Math.cos(ph);
        // basis: out = dir, side1 = up x out, side2
        const ox = dir[0] / dl, oy = dir[1] / dl, oz = dir[2] / dl;
        let ax = -oz, ay = 0, az = ox; const al = Math.hypot(ax, ay, az) || 1; ax /= al; az /= al;
        const bx = oy * az - oz * ay, by = oz * ax - ox * az, bz = ox * ay - oy * ax;
        const p: V3 = [c[0] + (ax * lx + bx * ly + ox * lz) * er, c[1] + (ay * lx + by * ly + oy * lz) * er, c[2] + (az * lx + bz * ly + oz * lz) * er];
        return vert(B, p, p, [0, 1], [i / nu, j / nv], 'eye', j / nv, (ly + 1) / 2);
      }, sx < 0);
    }
  }
  // ---- the perched posture: the body tips up about the hips (an owl sits bolt upright, a duck level), the head
  // stays level (the neck takes up the bend); the legs stay as they are
  const pp0 = s.perchPitch ?? 0.3, hip: V3 = [0, leg + Hb * 0.12, L * 0.02];
  const legPart = PARTS.indexOf('legs');
  const rotX = (P: number[], i: number, a: number, c: V3) => {
    const y = P[i * 3 + 1] - c[1], z = P[i * 3 + 2] - c[2], cs = Math.cos(a), sn = Math.sin(a);
    P[i * 3 + 1] = c[1] + y * cs + z * sn; P[i * 3 + 2] = c[2] - y * sn + z * cs;
  };
  const headPivot0: V3 = [0, neckBase[1] + ny * s.neck * 0.35, neckBase[2] + nx * s.neck * 0.35];
  const headPivot1: V3 = [...headPivot0];
  if (pp0) {
    for (let i = 0; i < B.fold.length / 3; i++) {
      if (B.pp[i * 3] === legPart) continue;
      rotX(B.fold, i, pp0 * (1 - 0.9 * B.part[i * 2 + 1]), hip);
    }
    const hp = [headPivot1[0], headPivot1[1], headPivot1[2]];
    rotX(hp, 0, pp0 * 0.6, hip); headPivot1[1] = hp[1]; headPivot1[2] = hp[2];
  }
  // ---- normals (both poses), from the triangles
  const nrmOf = (P: number[], out: number[]) => {
    for (let t = 0; t < B.idx.length; t += 3) {
      const a = B.idx[t] * 3, b = B.idx[t + 1] * 3, c = B.idx[t + 2] * 3;
      const e1 = [P[b] - P[a], P[b + 1] - P[a + 1], P[b + 2] - P[a + 2]], e2 = [P[c] - P[a], P[c + 1] - P[a + 1], P[c + 2] - P[a + 2]];
      const n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
      for (const v of [a, b, c]) { out[v] += n[0]; out[v + 1] += n[1]; out[v + 2] += n[2]; }
    }
    for (let i = 0; i < out.length; i += 3) { const l = Math.hypot(out[i], out[i + 1], out[i + 2]) || 1; out[i] /= l; out[i + 1] /= l; out[i + 2] /= l; }
  };
  nrmOf(B.pos, B.nrm); nrmOf(B.fold, B.foldN);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(B.pos, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(B.nrm, 3));
  geo.setAttribute('aFold', new THREE.Float32BufferAttribute(B.fold, 3));
  geo.setAttribute('aFoldN', new THREE.Float32BufferAttribute(B.foldN, 3));
  geo.setAttribute('aPart', new THREE.Float32BufferAttribute(B.part, 2));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(B.uv, 2));
  geo.setIndex(B.idx);
  geo.userData.pp = new Float32Array(B.pp);
  // bounds generous enough for flight poses (the instances are not frustum-culled anyway)
  geo.computeBoundingSphere(); geo.boundingSphere!.radius += s.span;
  return { geo, shoulder, headPivot: headPivot0, headPivotPerch: headPivot1, tris: B.idx.length / 3, tHead, tNeck, legLen: leg, yb, length: L * 0.5 + s.neck * nx + s.head + s.bill + s.tail };
}

// ------------------------------------------------------------------------------------------------ the painter
/** round-7 art override: photoreal (no painted dabs or scallops; photographed feather detail; real dark eyes) */
const PHOTO = true;
let featherP: Promise<{ data: Uint8Array; W: number; H: number } | null> | null = null;
/** the photographed feather detail (assets/textures/creatures/detail_feather.png, from the loon scan) */
export function featherDetail(): Promise<{ data: Uint8Array; W: number; H: number } | null> {
  featherP ??= fetch(new URL('assets/textures/creatures/detail_feather.png', document.baseURI).href)
    .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status))))).then((b) => createImageBitmap(b))
    .then((im) => { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d', { willReadFrequently: true })!; x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, im.width, im.height).data, o = new Uint8Array(im.width * im.height); for (let i = 0; i < o.length; i++) o[i] = d[i * 4]; return { data: o, W: im.width, H: im.height }; })
    .catch(() => null);
  return featherP;
}
function hash2(x: number, y: number, s: number) { let h = (x * 374761393 + y * 668265263 + s * 2246822519) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
/** a species' texture: each texel's colour from the species' field marks at its paint coordinates, then feather
 *  strokes, scalloped edges on the wings and back, and the bead eyes */
export function paintBird(S: BirdSpecies, bg: BirdGeo, size: number, detail?: { data: Uint8Array; W: number; H: number } | null, into?: THREE.DataTexture): THREE.DataTexture {
  const Wt = size, Ht = size, N = Wt * Ht;
  const data = new Uint8Array(N * 4);
  const col = new Float32Array(N * 3), part = new Int8Array(N).fill(-1), A = new Float32Array(N), Bv = new Float32Array(N);
  const geo = bg.geo, uv = geo.attributes.uv.array as Float32Array, pp = geo.userData.pp as Float32Array, idx = geo.index!.array as ArrayLike<number>;
  // rasterise the paint coordinates into UV space
  for (let t = 0; t < idx.length; t += 3) {
    const ia = idx[t], ib = idx[t + 1], ic = idx[t + 2];
    const ax = uv[ia * 2] * Wt, ay = uv[ia * 2 + 1] * Ht, bx = uv[ib * 2] * Wt, by = uv[ib * 2 + 1] * Ht, cx = uv[ic * 2] * Wt, cy = uv[ic * 2 + 1] * Ht;
    const den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
    if (Math.abs(den) < 1e-9) continue;
    const x0 = Math.max(0, Math.floor(Math.min(ax, bx, cx)) - 1), x1 = Math.min(Wt - 1, Math.ceil(Math.max(ax, bx, cx)) + 1);
    const y0 = Math.max(0, Math.floor(Math.min(ay, by, cy)) - 1), y1 = Math.min(Ht - 1, Math.ceil(Math.max(ay, by, cy)) + 1);
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const px = x + 0.5, py = y + 0.5;
      const l1 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / den, l2 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / den, l3 = 1 - l1 - l2;
      if (l1 < -0.15 || l2 < -0.15 || l3 < -0.15) continue;
      const k = y * Wt + x; if (part[k] >= 0 && (l1 < 0 || l2 < 0 || l3 < 0)) continue;
      part[k] = pp[ia * 3];
      A[k] = clamp(pp[ia * 3 + 1] * l1 + pp[ib * 3 + 1] * l2 + pp[ic * 3 + 1] * l3, 0, 1);
      Bv[k] = clamp(pp[ia * 3 + 2] * l1 + pp[ib * 3 + 2] * l2 + pp[ic * 3 + 2] * l3, 0, 1);
    }
  }
  const info = { tHead: bg.tHead, tNeck: bg.tNeck };
  for (let k = 0; k < N; k++) {
    if (part[k] < 0) continue;
    const c = S.paint(PARTS[part[k]], A[k], Bv[k], info);
    col[k * 3] = c[0]; col[k * 3 + 1] = c[1]; col[k * 3 + 2] = c[2];
  }
  // feather strokes: short dabs along each part's feather direction (texture space), lighter feather tips
  const seed = S.id.length * 131 + S.id.charCodeAt(0);
  let rs = seed >>> 0 || 7; const R = () => { rs ^= rs << 13; rs ^= rs >>> 17; rs ^= rs << 5; return (rs >>> 0) / 4294967296; };
  const base = col.slice();
  const count = PHOTO ? 0 : (N * 0.5) | 0;
  for (let n = 0; n < count; n++) {
    const k0 = (R() * N) | 0, pt = part[k0];
    if (pt < 0 || PARTS[pt] === 'eye' || PARTS[pt] === 'bill' || PARTS[pt] === 'legs') continue;
    const pn = PARTS[pt];
    // feathers lie toward the tail on the body (-v), toward the trailing edge on wings (+v), to the tip on the tail
    const dx = pn === 'body' ? 0 : 0, dy = pn === 'body' ? -1 : 1;
    const len = (pn === 'body' ? 3.5 : 5) * size / 256, w = 1.2 * size / 256 + R() * 0.8;
    const j = 1 + (R() - 0.5) * 0.22;
    let x = k0 % Wt + R(), y = ((k0 / Wt) | 0) + R();
    for (let i = 0; i < len / 0.6; i++) {
      const u = i * 0.6 / len, tipK = 0.92 + 0.2 * u;
      for (let yy = Math.floor(y - w); yy <= Math.ceil(y + w); yy++) for (let xx = Math.floor(x - w); xx <= Math.ceil(x + w); xx++) {
        if (xx < 0 || yy < 0 || xx >= Wt || yy >= Ht) continue;
        const k = yy * Wt + xx; if (part[k] !== pt) continue;
        const d = Math.hypot(xx + 0.5 - x, yy + 0.5 - y), cov = clamp(w + 0.5 - d, 0, 1) * 0.5;
        if (cov <= 0) continue;
        for (let c = 0; c < 3; c++) col[k * 3 + c] += (base[k0 * 3 + c] * j * tipK - col[k * 3 + c]) * cov;
      }
      x += dx * 0.6; y += dy * 0.6;
    }
  }
  // scalloped feather edges: rows of pale-edged feathers on the wing coverts and the back
  for (let k = 0; k < N; k++) {
    const pn = part[k] >= 0 ? PARTS[part[k]] : null;
    if (PHOTO || (pn !== 'wingTop' && !(pn === 'body' && Math.abs(Bv[k] - 0.5) > 0.32 && A[k] < info.tNeck))) continue;
    const a = A[k], b = Bv[k];
    const rows = pn === 'wingTop' ? 7 : 9, cols = pn === 'wingTop' ? 9 : 14;
    const ry = (pn === 'wingTop' ? b : 1 - a) * rows, rx = (pn === 'wingTop' ? a : b) * cols + (Math.floor(ry) % 2) * 0.5;
    const fy = ry - Math.floor(ry), fx = rx - Math.floor(rx);
    const edge = fy * (1 - 0.6 * Math.pow(Math.abs(fx - 0.5) * 2, 2));
    const e = clamp((edge - 0.72) / 0.2, 0, 1) * S.scallop;
    const sh = clamp((0.25 - edge) / 0.25, 0, 1) * S.scallop * 0.5;
    for (let c = 0; c < 3; c++) col[k * 3 + c] = col[k * 3 + c] * (1 - sh * 0.35) + (Math.min(1, col[k * 3 + c] * 1.35 + 0.06) - col[k * 3 + c]) * e;
  }
  // photographed feather detail (from a real bird's scan), laid along each part's feathers
  if (detail) {
    const D = detail;
    const rep: Record<string, [number, number]> = { body: [5, 9], wingTop: [5, 2.2], wingBot: [5, 2.2], tailTop: [2, 2.5], tailBot: [2, 2.5], crest: [1, 1] };
    for (let k = 0; k < N; k++) {
      if (part[k] < 0) continue;
      const pn = PARTS[part[k]], r = rep[pn]; if (!r) continue;
      const u = (pn === 'body' ? Bv[k] : A[k]) * r[0], v = (pn === 'body' ? A[k] : Bv[k]) * r[1];
      const x = ((u % 1) + 1) % 1 * D.W, y = ((v % 1) + 1) % 1 * D.H;
      const d = D.data[(y | 0) * D.W + (x | 0)] / 255 - 0.5;
      const f = Math.max(0.4, 1 + d * 1.7);
      col[k * 3] *= f; col[k * 3 + 1] *= f; col[k * 3 + 2] *= f;
    }
  }
  // eyes: glossy near-black beads with one catch-light
  for (let k = 0; k < N; k++) {
    if (part[k] < 0 || PARTS[part[k]] !== 'eye') continue;
    const a = A[k], b = Bv[k];
    // a real eye: dark, the shine from the light (no painted highlight)
    let v = 0.03 + 0.04 * a;
    if (!PHOTO && a < 0.32 && b > 0.55 && b < 0.85) v = 0.9;
    col[k * 3] = v; col[k * 3 + 1] = v * 0.96; col[k * 3 + 2] = v * 0.92;
  }
  // value noise so nothing is flat, then out (and grow into the gutters)
  for (let k = 0; k < N; k++) {
    if (part[k] < 0) continue;
    const x = k % Wt, y = (k / Wt) | 0;
    const n = (hash2(x >> 2, y >> 2, seed) - 0.5) * 0.06 + (hash2(x, y, seed + 1) - 0.5) * 0.04;
    for (let c = 0; c < 3; c++) data[k * 4 + c] = clamp((col[k * 3 + c] * (1 + n)) * 255, 0, 255);
    data[k * 4 + 3] = 255;
  }
  const m = new Uint8Array(N); for (let k = 0; k < N; k++) m[k] = part[k] >= 0 ? 1 : 0;
  for (let it = 0; it < 4; it++) {
    const nm = m.slice();
    for (let y = 0; y < Ht; y++) for (let x = 0; x < Wt; x++) {
      const k = y * Wt + x; if (m[k]) continue;
      let r = 0, g = 0, b = 0, c = 0;
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= Wt || yy >= Ht) continue; const kk = yy * Wt + xx; if (!m[kk]) continue; r += data[kk * 4]; g += data[kk * 4 + 1]; b += data[kk * 4 + 2]; c++; }
      if (c) { data[k * 4] = r / c; data[k * 4 + 1] = g / c; data[k * 4 + 2] = b / c; data[k * 4 + 3] = 255; nm[k] = 1; }
    }
    m.set(nm);
  }
  if (into) { (into.image.data as Uint8Array).set(data); into.needsUpdate = true; return into; }
  const tex = new THREE.DataTexture(data, Wt, Ht, THREE.RGBAFormat);
  tex.flipY = false; tex.colorSpace = THREE.SRGBColorSpace; tex.generateMipmaps = true;
  tex.magFilter = look.pixelArt ? THREE.NearestFilter : THREE.LinearFilter; tex.minFilter = THREE.LinearMipmapLinearFilter; tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

// ------------------------------------------------------------------------------------------------ the shader
const VERT_PARS = /* glsl */ `
attribute vec3 aFold; attribute vec3 aFoldN; attribute vec2 aPart;
attribute vec4 iA; attribute vec4 iB;
uniform vec3 uShoulder; uniform vec3 uHeadPivot; uniform vec3 uHeadPivot1;
mat2 birdRot(float a) { float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }
// the wing's angle about the body axis at this vertex: the flap (the hand lags the arm) and the set
float birdWingAng() {
  float w = abs(aPart.x), side = sign(aPart.x), open = 1.0 - iA.y;
  return side * open * (iB.x * sin(iA.x - w * 1.1) * (0.55 + 0.75 * w) + iB.y * (0.6 + 0.4 * w));
}
vec3 birdPos() {
  vec3 p = mix(position, aFold, iA.y);
  if (abs(aPart.x) > 0.0) { vec2 d = p.xy - uShoulder.xy * vec2(sign(aPart.x), 1.0); p.xy = uShoulder.xy * vec2(sign(aPart.x), 1.0) + birdRot(birdWingAng()) * d; }
  if (aPart.y > 0.0) {
    vec3 hp = mix(uHeadPivot, uHeadPivot1, iA.y);
    vec3 d = p - hp;
    d.yz = birdRot(iA.w * aPart.y) * d.yz;
    d.xz = birdRot(-iA.z * aPart.y) * d.xz;
    p = hp + d;
  }
  return p;
}
vec3 birdNrm() {
  vec3 n = normalize(mix(normal, aFoldN, iA.y));
  if (abs(aPart.x) > 0.0) n.xy = birdRot(birdWingAng()) * n.xy;
  if (aPart.y > 0.0) { n.yz = birdRot(iA.w * aPart.y) * n.yz; n.xz = birdRot(-iA.z * aPart.y) * n.xz; }
  return n;
}
`;
function patch(m: THREE.Material, sh: BirdGeo, depth: boolean) {
  const U = { uShoulder: { value: new THREE.Vector3(...sh.shoulder) }, uHeadPivot: { value: new THREE.Vector3(...sh.headPivot) }, uHeadPivot1: { value: new THREE.Vector3(...sh.headPivotPerch) } };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + VERT_PARS)
      .replace('#include <begin_vertex>', 'vec3 transformed = birdPos();');
    if (!depth) s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', 'vec3 objectNormal = birdNrm();');
    if (!depth) {
      // a soft sheen on the plumage from the sky, so dark birds never read as holes
      s.uniforms.uWet = G.uWet;
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uWet;')
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, roughnessFactor * 0.6, uWet);');
    }
  };
  m.customProgramCacheKey = () => (depth ? 'bushed-flockbird-depth' : 'bushed-flockbird');
}

/** the scanned body (perched / swimming / wading): a static photographed mesh with head-turn weights */
interface ScanBody { mesh: THREE.InstancedMesh; iA: THREE.InstancedBufferAttribute; iB: THREE.InstancedBufferAttribute; n: number }
let gltfLoader: GLTFLoader | null = null;
async function loadScan(S: BirdSpecies, cap: number): Promise<ScanBody | null> {
  if (!S.scan) return null;
  gltfLoader ??= new GLTFLoader();
  const g = await gltfLoader.loadAsync('assets/models/creatures/birds/' + S.scan.file);
  let src: THREE.Mesh | null = null;
  g.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh && !src) src = o as THREE.Mesh; });
  if (!src) return null;
  const m0 = src as THREE.Mesh;
  m0.updateWorldMatrix(true, false);
  const geo = (m0.geometry as THREE.BufferGeometry).clone(); geo.applyMatrix4(m0.matrixWorld);
  if (!geo.attributes.normal) geo.computeVertexNormals();
  geo.computeBoundingBox();
  const b = geo.boundingBox!, Hh = b.max.y - b.min.y, L = b.max.z - b.min.z;
  // the head turn: weights rise from the neck base to the head (the heron's whole neck swings)
  const nY = b.min.y + Hh * S.scan.neckY, nZ = b.min.z + L * S.scan.neckZ, hZ = b.min.z + L * S.scan.headZ;
  const P = geo.attributes.position as THREE.BufferAttribute, part = new Float32Array(P.count * 2);
  const sm = (a: number, c: number, x: number) => { const t = clamp((x - a) / (c - a), 0, 1); return t * t * (3 - 2 * t); };
  for (let i = 0; i < P.count; i++) part[i * 2 + 1] = sm(nY - Hh * 0.05, nY + Hh * 0.08, P.getY(i)) * sm(nZ - L * 0.05, hZ, P.getZ(i));
  geo.setAttribute('aPart', new THREE.BufferAttribute(part, 2));
  geo.setAttribute('aFold', geo.attributes.position.clone()); geo.setAttribute('aFoldN', geo.attributes.normal.clone());
  const sm0 = m0.material as THREE.MeshStandardMaterial;
  const mat = new THREE.MeshStandardMaterial({ map: sm0.map ?? null, normalMap: sm0.normalMap ?? null, roughness: 0.85, metalness: 0 });
  if (mat.map) { mat.map.magFilter = look.pixelArt ? THREE.NearestFilter : THREE.LinearFilter; mat.map.anisotropy = 8; }
  const bg: BirdGeo = { geo, shoulder: [0, 0, 0], headPivot: [0, nY, nZ], headPivotPerch: [0, nY, nZ], tris: 0, tHead: 1, tNeck: 1, legLen: 0, yb: 0, length: L };
  patch(mat, bg, false);
  const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); patch(depth, bg, true);
  const iA = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); iA.setUsage(THREE.DynamicDrawUsage);
  const iB = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); iB.setUsage(THREE.DynamicDrawUsage);
  geo.setAttribute('iA', iA); geo.setAttribute('iB', iB);
  const mesh = new THREE.InstancedMesh(geo, mat, cap);
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); mesh.customDepthMaterial = depth;
  mesh.castShadow = true; mesh.frustumCulled = false; mesh.count = 0; mesh.name = 'flockscan:' + S.id;
  return { mesh, iA, iB, n: 0 };
}

/** one species' birds: an InstancedMesh and its per-instance animation attributes */
export class FlockMesh {
  readonly mesh: THREE.InstancedMesh;
  readonly bird: BirdGeo;
  /** the scanned body for sitting birds, once loaded (null: none, or still loading) */
  scan: ScanBody | null = null;
  private iA: THREE.InstancedBufferAttribute; private iB: THREE.InstancedBufferAttribute;
  private n = 0;
  private static _m = new THREE.Matrix4(); private static _q = new THREE.Quaternion(); private static _e = new THREE.Euler(0, 0, 0, 'YXZ'); private static _s = new THREE.Vector3(); private static _p = new THREE.Vector3();
  constructor(readonly species: BirdSpecies, readonly capacity: number) {
    this.bird = buildBird(species);
    // small birds are a few cm across: 128 texels is plenty; the big ones set their own
    const tsz = species.tex ?? (species.shape.len < 0.13 ? 128 : 256);
    const map = paintBird(species, this.bird, tsz);
    void featherDetail().then((d) => { if (d) paintBird(species, this.bird, tsz, d, map); });
    const mat = new THREE.MeshStandardMaterial({ map, roughness: species.rough ?? 0.88, metalness: 0, side: THREE.DoubleSide });
    patch(mat, this.bird, false);
    const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
    patch(depth, this.bird, true);
    const g = this.bird.geo.clone();
    this.iA = new THREE.InstancedBufferAttribute(new Float32Array(capacity * 4), 4); this.iA.setUsage(THREE.DynamicDrawUsage);
    this.iB = new THREE.InstancedBufferAttribute(new Float32Array(capacity * 4), 4); this.iB.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('iA', this.iA); g.setAttribute('iB', this.iB);
    this.mesh = new THREE.InstancedMesh(g, mat, capacity);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.customDepthMaterial = depth;
    this.mesh.castShadow = true; this.mesh.receiveShadow = false;
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
    this.mesh.name = 'flock:' + species.id;
    this.mesh.userData.creature = true;
    if (species.scan) void loadScan(species, capacity).then((sc) => { if (sc) { this.scan = sc; this.mesh.add(sc.mesh); } }).catch((e) => console.warn('[flock] scan', species.id, e));
  }
  begin() { this.n = 0; if (this.scan) this.scan.n = 0; }
  get full() { return this.n >= this.capacity; }
  /** one bird this frame (no allocation); a sitting bird with a scanned body wears that */
  add(x: number, y: number, z: number, yaw: number, pitch: number, roll: number, scale: number, a0: number, a1: number, a2: number, a3: number, b0: number, b1: number, b2 = 0, b3 = 0) {
    const sc = this.scan && a1 > 0.85 ? this.scan : null;
    const n = sc ? sc.n : this.n;
    if (n >= this.capacity) return;
    if (sc) sc.n++; else this.n++;
    FlockMesh._e.set(pitch, yaw, roll, 'YXZ');
    FlockMesh._q.setFromEuler(FlockMesh._e);
    FlockMesh._m.compose(FlockMesh._p.set(x, y, z), FlockMesh._q, FlockMesh._s.set(scale, scale, scale));
    (sc ? sc.mesh : this.mesh).setMatrixAt(n, FlockMesh._m);
    const A = (sc ? sc.iA : this.iA).array as Float32Array, B = (sc ? sc.iB : this.iB).array as Float32Array;
    A[n * 4] = a0; A[n * 4 + 1] = a1; A[n * 4 + 2] = a2; A[n * 4 + 3] = a3;
    B[n * 4] = b0; B[n * 4 + 1] = b1; B[n * 4 + 2] = b2; B[n * 4 + 3] = b3;
  }
  end() {
    const fin = (mesh: THREE.InstancedMesh, iA: THREE.InstancedBufferAttribute, iB: THREE.InstancedBufferAttribute, n: number) => {
      mesh.count = n;
      if (!n) return;
      mesh.instanceMatrix.clearUpdateRanges(); mesh.instanceMatrix.addUpdateRange(0, n * 16); mesh.instanceMatrix.needsUpdate = true;
      iA.clearUpdateRanges(); iA.addUpdateRange(0, n * 4); iA.needsUpdate = true;
      iB.clearUpdateRanges(); iB.addUpdateRange(0, n * 4); iB.needsUpdate = true;
    };
    fin(this.mesh, this.iA, this.iB, this.n);
    if (this.scan) fin(this.scan.mesh, this.scan.iA, this.scan.iB, this.scan.n);
  }
  get count() { return this.n + (this.scan ? this.scan.n : 0); }
}
