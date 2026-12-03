// Turns body segments into one rigidly-skinned BufferGeometry with a packed texture atlas layout.
// Every prism face gets its own texel rectangle with an exact planar mapping (square texels, no affine warp);
// the head's front faces and the nose front share one 'face block' so the face is painted as a single image.
// Painters receive, per texel, the rest-pose surface point, so patterns run continuously across faces.
import * as THREE from 'three';
import { BONE_INDEX } from './body';
import type { Seg, Sec, V3, MeshFace, FaceBlock, Plan } from './types';

// r9-humans: ART DIRECTION v4: rounder, denser low-poly people with pixel-art texel densities (px per metre). The face
// block stays fine enough for the painted face to read in the talk close-ups; the rest is chunkier. Dev overrides:
// ?ggface=&gghead=&ggbody= (px/m), ?ggsides= (a multiplier on the ring sides).
const _q = typeof location !== 'undefined' ? new URLSearchParams(location.search) : null;
const qn = (k: string, d: number) => { const v = Number(_q?.get(k)); return v > 0 ? v : d; };
export const ATLAS = 1024; // r9b-humans: smooth painted look, finer (was 512 in r9, 256 before)
export const DENS = { face: qn('ggface', 320), head: qn('gghead', 256), body: qn('ggbody', 192) }; // r9b-humans: finer, filtered smooth (r9: 240 / 190 / 128)
const FACE_DENS = DENS.face; // px per metre on the face block (r9-humans: was 430)
const PAD = 2; // r9b-humans: linear filtering and mipmaps sample past a rect's edge
const SIDE_K = qn('ggsides', 1);
// r9-humans: points per cross-section by part (a superellipse through them; boxes with no chamfer stay boxes)
const SIDES: Record<string, number> = {
  // r9b-humans: round everywhere (the user: "no lazy cubed assets"): heads 24+, torso 20, limbs 12+, hands 10
  cranium: 28, jaw: 28, nose: 6, scalp: 28, hairCap: 28, hatCrown: 28, hatCuff: 28, brim: 32, visor: 20, beard: 20, stache: 12,
  hipsLo: 20, hipsUp: 20, spine: 20, chestLo: 20, chestHi: 20, traps: 20, neck: 16, hairLong: 16, hairBack: 16, hairSide: 28,
  uarm: 14, farm: 14, thigh: 16, calf: 16, shin: 14, foot: 14, toe: 14, palm: 12, fingers: 12, thumb: 10, ear: 12,
  tail: 12, bun: 16, pom: 16, flap: 12, bangs: 16, fringe: 16, // the nose is a 6-point wedge (a point in front)
};
const SIDES_DEFAULT = 12; // r9b-humans: everything else (clothes, kit) rounded too (was an 8-point chamfered box)
/** r9b-humans: the superellipse exponent for a chamfer value (2 = an ellipse; was up to 4.5, which read as boxes) */
export function superP(ch: number): number { return Math.min(3, Math.max(2, 2 + (0.5 - ch) * 3)); }
/** r9-humans: the number of points round one of this segment's cross-sections */
export function sidesOf(s: Seg): number {
  // r9b-humans: no plain boxes any more (an unchamfered slab such as the apron gets the squarest superellipse)
  return Math.max(6, Math.round((SIDES[s.part] ?? SIDES_DEFAULT) * SIDE_K / 2) * 2);
}

function ring(y: number, r: Sec, ch: number, n = 8, point = false): V3[] {
  const [cx, cz, hx, hz] = r;
  // r9-humans: a superellipse (squarer for a small chamfer, an ellipse at 0.5), one face centred on the front
  if (n !== 8 || ch >= 0.05) { // r9b-humans: always (it was boxes or chamfered octagons)
    const p = superP(ch), e = 2 / p, out: V3[] = [];
    for (let k = 0; k < n; k++) {
      const t = Math.PI / 2 + (point ? 0 : Math.PI / n) + (2 * Math.PI * k) / n, co = Math.cos(t), si = Math.sin(t);
      out.push([cx + hx * Math.sign(co) * Math.abs(co) ** e, y, cz + hz * Math.sign(si) * Math.abs(si) ** e]);
    }
    return out;
  }
  const c = ch * Math.min(hx, hz);
  if (c < 1e-5) return [[cx + hx, y, cz + hz], [cx - hx, y, cz + hz], [cx - hx, y, cz - hz], [cx + hx, y, cz - hz]];
  return [[cx + hx, y, cz + hz - c], [cx + hx - c, y, cz + hz], [cx - hx + c, y, cz + hz], [cx - hx, y, cz + hz - c],
    [cx - hx, y, cz - hz + c], [cx - hx + c, y, cz - hz], [cx + hx - c, y, cz - hz], [cx + hx, y, cz - hz + c]];
}

const sub = (a: V3 | number[], b: V3 | number[]): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a: V3 | number[], b: V3 | number[]) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (a: V3 | number[]): V3 => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };

/** Faces of one segment (rest pose) with their outward normal and an in-plane basis (U right, V up). */
function segFaces(s: Seg): MeshFace[] {
  const ns = sidesOf(s); // r9-humans
  const pt = s.part === 'nose'; // r9-humans: a ridge down the front
  const B = ring(s.y0, s.b, s.ch, ns, pt), T = ring(s.y1, s.t, s.ch, ns, pt);
  if (s.rot) {
    const m = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(s.rot.e[0], s.rot.e[1], s.rot.e[2], 'XYZ'));
    const v = new THREE.Vector3();
    for (const p of [...B, ...T]) {
      v.set(p[0] - s.rot.p[0], p[1] - s.rot.p[1], p[2] - s.rot.p[2]).applyMatrix4(m);
      p[0] = v.x + s.rot.p[0]; p[1] = v.y + s.rot.p[1]; p[2] = v.z + s.rot.p[2];
    }
  }
  const c: V3 = [0, 0, 0];
  for (const p of [...B, ...T]) { c[0] += p[0]; c[1] += p[1]; c[2] += p[2]; }
  c[0] /= B.length * 2; c[1] /= B.length * 2; c[2] /= B.length * 2;
  const avg = (R: V3[]) => R.reduce((a: number[], p) => [a[0] + p[0], a[1] + p[1], a[2] + p[2]], [0, 0, 0]).map((x) => x / R.length);
  const up: V3 = s.rot ? norm(sub(avg(T), avg(B))) : [0, 1, 0];
  const out: MeshFace[] = [];
  const n = B.length;
  const face = (o: Pick<MeshFace, 'kind' | 'pts' | 'N' | 'tris'>): MeshFace => ({ seg: s, ...o, U: [0, 0, 0], V: [0, 0, 0], o: o.pts[0], s0: 0, s1: 0, r0: 0, r1: 0, dens: 0, rect: { w: 0, h: 0, x: 0, y: 0 } });
  for (let i = 0; i < n; i++) {
    const a = B[i], b = B[(i + 1) % n], tb = T[(i + 1) % n], ta = T[i];
    let N = norm(cross(sub(b, a), sub(ta, a)));
    const mid: V3 = [(a[0] + b[0] + ta[0] + tb[0]) / 4, (a[1] + b[1] + ta[1] + tb[1]) / 4, (a[2] + b[2] + ta[2] + tb[2]) / 4];
    let pts = [a, b, tb, ta];
    // outward = away from the segment axis
    const rel = sub(mid, c); const ax = dot(rel, up); const radial = [rel[0] - up[0] * ax, rel[1] - up[1] * ax, rel[2] - up[2] * ax];
    if (dot(N, radial) < 0) { N = [-N[0], -N[1], -N[2]]; pts = [b, a, ta, tb]; }
    if (Math.hypot(...sub(a, b)) < 1e-6 && Math.hypot(...sub(ta, tb)) < 1e-6) continue;
    const fa = ((2 * Math.PI * (i + 1)) / n) % (2 * Math.PI);
    out.push({ ...face({ kind: 'side', pts, N, tris: [0, 1, 2, 0, 2, 3] }), ang: Math.min(fa, 2 * Math.PI - fa) }); // r9b-humans
  }
  const cap = (P: V3[], top: boolean) => {
    const N: V3 = top ? up : [-up[0], -up[1], -up[2]];
    const pts = top ? [...P] : [...P].reverse();
    // fan, checking winding against N
    const t: number[] = [];
    for (let i = 1; i < pts.length - 1; i++) t.push(0, i, i + 1);
    const w = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]));
    if (dot(w, N) < 0) for (let i = 0; i < t.length; i += 3) [t[i + 1], t[i + 2]] = [t[i + 2], t[i + 1]];
    out.push(face({ kind: top ? 'top' : 'bot', pts, N, tris: t }));
  };
  if (s.caps === 'both' || s.caps === 'top') cap(T, true);
  if (s.caps === 'both' || s.caps === 'bot') cap(B, false);
  for (const f of out) {
    // in-plane basis: V towards 'up' (for caps: towards -z / back), U = V x N... (right as seen from outside)
    let V: V3;
    if (f.kind === 'side') { V = sub(f.pts[3], f.pts[0]); const k = dot(V, f.N); V = norm([V[0] - f.N[0] * k, V[1] - f.N[1] * k, V[2] - f.N[2] * k]); }
    else V = f.kind === 'top' ? [0, 0, -1] : [0, 0, 1];
    if (f.kind !== 'side' && s.rot) { const k = dot(V, f.N); V = norm([V[0] - f.N[0] * k, V[1] - f.N[1] * k, V[2] - f.N[2] * k]); }
    f.V = V; f.U = norm(cross(V, f.N));
    f.o = f.pts[0];
    let s0 = Infinity, s1 = -Infinity, r0 = Infinity, r1 = -Infinity;
    for (const p of f.pts) { const d = sub(p, f.o); const u = dot(d, f.U), v = dot(d, f.V); s0 = Math.min(s0, u); s1 = Math.max(s1, u); r0 = Math.min(r0, v); r1 = Math.max(r1, v); }
    f.s0 = s0; f.s1 = s1; f.r0 = r0; f.r1 = r1;
  }
  return out;
}

// r9-humans: round tops instead of flat lids: hair caps, hat crowns, buns, pom-poms and the deltoids get a dome
const DOME: Record<string, number> = { hairCap: 0.34, hatCrown: 0.3, scalp: 0.3, bun: 0.45, pom: 0.45 };
const scaleSec = (c: Sec, k: number): Sec => [c[0], c[1], c[2] * k, c[3] * k];
function domed(segs: Seg[]): Seg[] {
  const out: Seg[] = [];
  for (const s of segs) {
    const k = DOME[s.part];
    if (!k || s.rot || (s.caps !== 'top' && s.caps !== 'both') || sidesOf(s) <= 8) { out.push(s); continue; }
    const dh = k * Math.min(s.t[2], s.t[3]);
    // hair and hats keep about their height: the lid comes down a little, the dome rises from there
    const drop = s.part === 'uarm' ? 0 : Math.min(dh * 0.45, (s.y1 - s.y0) * 0.3);
    const y1 = s.y1 - drop, f = (y1 - s.y0) / (s.y1 - s.y0);
    const top: Sec = [s.b[0] + (s.t[0] - s.b[0]) * f, s.b[1] + (s.t[1] - s.b[1]) * f, s.b[2] + (s.t[2] - s.b[2]) * f, s.b[3] + (s.t[3] - s.b[3]) * f];
    out.push({ ...s, y1, t: top, caps: s.caps === 'both' ? 'bot' : 'none' });
    // cut 'dome': the painters leave these pieces' lower edges whole (no ragged hairline at the seam)
    out.push({ ...s, y0: y1, y1: y1 + dh * 0.55, b: top, t: scaleSec(top, 0.84), caps: 'none', cut: 'dome' });
    out.push({ ...s, y0: y1 + dh * 0.55, y1: y1 + dh, b: scaleSec(top, 0.84), t: scaleSec(top, 0.4), caps: 'top', cut: 'dome' });
  }
  return out;
}

// the face image takes the front faces of the head's block parts and the nose's flanks (a light dashed line in pixel art otherwise)
// r9b-humans: on the round head pieces the block is the same front columns of facets all the way down (by angle, not
// by normal: the normal rule ended at a different facet on each piece, a staircase down the cheek)
const BLOCK_ANG = 1.0; // radians either side of the front
const isBlock = (f: MeshFace) => f.seg.block === 'face' && f.kind !== 'bot' && (f.seg.part === 'nose' ? f.N[2] > -0.2 : f.kind === 'side' && f.ang !== undefined && sidesOf(f.seg) >= 20 ? f.ang < BLOCK_ANG && f.N[2] > 0.2 : f.N[2] > 0.45);
const NOSE_N = (n: V3): V3 => norm([n[0] * 0.6, n[1] * 0.6 + 0.04, n[2] * 0.6 + 0.4]); // r9-humans: part real, part face plane

/** Skyline bottom-left packing of rectangles ({w, h}) into ATLAS x ATLAS; returns false on overflow. */
function pack(rects: { w: number; h: number; x?: number; y?: number }[]): boolean {
  const sky = new Int16Array(ATLAS);
  const order = [...rects].sort((a, b) => b.h - a.h || b.w - a.w);
  for (const r of order) {
    if (r.w > ATLAS) return false;
    let bx = -1, by = 1e9;
    // candidate x: where the skyline steps (left-aligned) and where a step ends (right-aligned)
    for (let x = 0; x + r.w <= ATLAS; x++) {
      const left = x === 0 || sky[x] !== sky[x - 1];
      const right = x + r.w === ATLAS || sky[x + r.w] !== sky[x + r.w - 1];
      if (!left && !right) continue;
      let y = 0;
      for (let i = x; i < x + r.w; i++) if (sky[i] > y) { y = sky[i]; if (y >= by) break; }
      if (y < by) { by = y; bx = x; }
    }
    if (by + r.h > ATLAS) return false;
    r.x = bx; r.y = by;
    for (let i = bx; i < bx + r.w; i++) sky[i] = by + r.h;
  }
  return true;
}

/**
 * Build the skinned geometry. Returns { geometry, faces, block } where faces carry their atlas rect and
 * basis so painters can walk texels, and block describes the face image ({ x, y, w, h, x0, y1, dens }).
 */
export function buildMesh(plan: Plan): { geometry: THREE.BufferGeometry; faces: MeshFace[]; block: FaceBlock; tris: number } {
  const { P } = plan;
  const faces: MeshFace[] = [];
  for (const s of domed(plan.segs)) for (const f of segFaces(s)) faces.push(f);
  // face block: everything front-facing on segments marked block:'face', planar-projected on x / y
  const loose: MeshFace[] = [];
  // r9-humans: the block spans whatever the face's front faces span (the cheekbones and jaw are wider than hw now)
  let bx = P.hw;
  for (const f of faces) if (isBlock(f)) for (const p of f.pts) bx = Math.max(bx, Math.abs(p[0]) + 0.001);
  const fd = Math.round(bx * 2 * FACE_DENS) | 1; // odd width -> centre column
  const dens = fd / (bx * 2);
  const block: FaceBlock = { x: 0, y: 0, rect: { w: 0, h: 0, x: 0, y: 0 }, w: fd, h: Math.ceil((P.crown - P.chin) * dens) + 1, x0: -bx, y1: P.crown, dens };
  for (const f of faces) {
    // r9-humans: the nose's flanks too (they showed as a light dashed line in the pixel-art close-ups)
    if (isBlock(f)) { f.block = true; continue; }
    loose.push(f);
  }
  // r9b-humans: how far the block reaches on each row, so the face image can feather into the head's sides there
  const edge = new Float32Array(block.h);
  for (const f of faces) if (f.block && f.seg.part !== 'nose') {
    let ya = Infinity, yb = -Infinity, mx = 0;
    for (const p of f.pts) { ya = Math.min(ya, p[1]); yb = Math.max(yb, p[1]); mx = Math.max(mx, Math.abs(p[0])); }
    const j0 = Math.max(0, Math.floor((block.y1 - yb) * block.dens)), j1 = Math.min(block.h - 1, Math.ceil((block.y1 - ya) * block.dens));
    for (let j = j0; j <= j1; j++) edge[j] = Math.max(edge[j], mx * block.dens);
  }
  block.edge = edge;
  const blockRect = { w: block.w + PAD * 2, h: block.h + PAD * 2, x: 0, y: 0 };
  const sizeAt = (f: MeshFace, scale: number) => {
    // r9-humans: pixel-art densities: the head's sides near the face's, hair a little finer than clothes
    const m = f.seg.mat;
    f.dens = scale * (f.seg.dens || 1) * (m === 'head' || m === 'ear' || m === 'nose' ? DENS.head : m === 'hair' ? DENS.body * 1.3 : DENS.body) * (f.kind === 'side' ? 1 : 0.7);
    f.rect = { x: 0, y: 0, w: Math.max(1, Math.ceil((f.s1 - f.s0) * f.dens - 0.01)) + PAD * 2, h: Math.max(1, Math.ceil((f.r1 - f.r0) * f.dens - 0.01)) + PAD * 2 };
  };
  // first guess from the area budget, then shrink until everything packs
  let area = 0;
  for (const f of loose) { sizeAt(f, 1); area += f.rect.w * f.rect.h; }
  let scale = Math.min(1, Math.sqrt((ATLAS * ATLAS * 0.86 - blockRect.w * blockRect.h) / area)); // r9-humans: never above the set density
  for (let tries = 0; tries < 60; tries++) {
    const rects = [blockRect];
    for (const f of loose) { sizeAt(f, scale); rects.push(f.rect); }
    if (pack(rects)) break;
    scale *= 0.975;
  }
  block.x = blockRect.x + PAD; block.y = blockRect.y + PAD;
  block.rect = blockRect;
  // geometry
  const pos: number[] = [], nrm: number[] = [], uv: number[] = [], si: number[] = [], sw: number[] = [], idx: number[] = [];
  const emit = (f: MeshFace, mirror: boolean) => {
    const base = pos.length / 3;
    const bone = BONE_INDEX[mirror ? f.seg.bone.replace(/L$/, 'R') : f.seg.bone];
    for (let pi = 0; pi < f.pts.length; pi++) {
      const p = f.pts[pi];
      let U: number, Vv: number;
      if (f.block) { U = block.x + (p[0] - block.x0) * block.dens; Vv = block.y + (block.y1 - p[1]) * block.dens; }
      else { const d = sub(p, f.o); U = f.rect.x + PAD + (dot(d, f.U) - f.s0) * f.dens; Vv = f.rect.y + PAD + (f.r1 - dot(d, f.V)) * f.dens; }
      pos.push(mirror ? -p[0] : p[0], p[1], p[2]);
      // r9-humans: the nose is lit as the face plane (its painted relief does the shading): a sharp lit flank read
      // as a bright dashed line down the nose in pixel art
      const N = f.vn ? f.vn[pi] : f.seg.part === 'nose' ? NOSE_N(f.N) : f.N;
      nrm.push(mirror ? -N[0] : N[0], N[1], N[2]);
      uv.push(U / ATLAS, 1 - Vv / ATLAS);
      si.push(bone, 0, 0, 0); sw.push(1, 0, 0, 0);
    }
    for (let i = 0; i < f.tris.length; i += 3) {
      if (mirror) idx.push(base + f.tris[i], base + f.tris[i + 2], base + f.tris[i + 1]);
      else idx.push(base + f.tris[i], base + f.tris[i + 1], base + f.tris[i + 2]);
    }
  };
  // r9b-humans: smooth shading: each corner takes the average normal of the faces meeting there (within a crease
  // angle, so brims, soles and cuffs keep their edges) instead of its own flat face's
  const fN = (f: MeshFace): V3 => (f.seg.part === 'nose' ? NOSE_N(f.N) : f.N);
  const key = (p: V3) => Math.round(p[0] * 2e4) + ',' + Math.round(p[1] * 2e4) + ',' + Math.round(p[2] * 2e4);
  const at = new Map<string, V3[]>();
  for (const f of faces) { const N = fN(f); for (const p of f.pts) { const k = key(p); const l = at.get(k); if (l) l.push(N); else at.set(k, [N]); } }
  for (const f of faces) {
    const N = fN(f), crease = f.kind === 'side' ? 0.45 : 0.8;
    f.vn = f.pts.map((p) => { const s: V3 = [0, 0, 0]; for (const n of at.get(key(p))!) if (dot(n, N) > crease) { s[0] += n[0]; s[1] += n[1]; s[2] += n[2]; } return norm(s); });
  }
  for (const f of faces) { emit(f, false); if (f.seg.mirror) emit(f, true); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(si, 4));
  g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(sw, 4));
  g.setIndex(idx);
  return { geometry: g, faces: loose, block, tris: idx.length / 3 };
}
