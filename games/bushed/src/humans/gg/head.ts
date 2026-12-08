// @ts-nocheck
// r10-humans: ported verbatim from the author's current Gacha Garage (gg-latest src/people/head.js, Dec 3); BUSHED changes are tagged r10-humans.
// The people's heads (the owner's remake: "low poly but looks good and realistic, no round head / face, a unique art
// style like the old one"): a sculpted, faceted low-poly head in the spirit of the blocky B humans. It is lofted from
// authored cross-sections (src/people/mesh.js tube, flat-shaded), every section a polygon of 14 points placed by hand
// like a low-poly sculptor's edge loops: a front centre line (the nose / mouth / chin ridge), an inner column through
// the eyes and the mouth corners, an outer column on the cheekbones and the jaw, the temple / jaw-angle corner, the side
// above the ear, the back corner and the back. So the face reads as planes: a forehead plate, a brow ridge over set-back
// eye sockets, cheekbone planes, a jaw line running to a squared chin, the skull base over the neck. Seeded face types
// (src/people/faceTypes.js) move the jaw, chin, cheekbones and brow; age and sex soften or sharpen them.
// The envelope matches every attach point (head units: chin -4, eyes 6, brows 8, hair line 13.2, crown 16, face plane
// z 10.8, half width P.hw at the ears), so hats, glasses, worn parts and cosmetics sit where they always did.
// Exports: headShape(spec, P) (the surface hair, hats and face gear sit on) and headTubes(spec, P) (head, nose, ears).
import { boxSection } from './anatomy';

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const W1 = (b) => [[b, 1]];

const HALF = 8; // points per half-section: front centre .. back centre on the +x side
export const HEAD_N = HALF * 2 - 2; // 14 points round

// The base sculpt: an adult man, head units (y from the chin; x half-width; z absolute with the skull centre at 0.03
// and the face plane at 0.45). Columns: 0 front centre, 1 inner (eyes, mouth corners), 2 outer (outer eye corner,
// cheekbone front, the jaw's front), 3 the corner (temple, cheekbone side, jaw side), 4 the side (above the ear, the jaw
// angle), 5 back corner, 6 back inner, 7 back centre. Below the skull base the back columns sit inside the neck.
const BASE = {
  chinB: [[0, 0.405], [0.05, 0.401], [0.092, 0.386], [0.108, 0.35], [0.104, 0.3], [0.078, 0.255], [0.035, 0.24], [0, 0.24]],
  chin: [[0, 0.448], [0.064, 0.446], [0.126, 0.428], [0.174, 0.364], [0.192, 0.25], [0.15, 0.13], [0.07, 0.08], [0, 0.08]],
  jaw: [[0, 0.432], [0.066, 0.431], [0.142, 0.412], [0.214, 0.33], [0.236, 0.13], [0.17, -0.04], [0.08, -0.08], [0, -0.08]],
  mouth: [[0, 0.455], [0.07, 0.448], [0.152, 0.418], [0.24, 0.322], [0.262, 0.04], [0.18, -0.15], [0.085, -0.2], [0, -0.2]],
  nose: [[0, 0.445], [0.08, 0.441], [0.172, 0.415], [0.282, 0.31], [0.302, 0.04], [0.2, -0.2], [0.09, -0.235], [0, -0.235]],
  cheek: [[0, 0.44], [0.085, 0.434], [0.19, 0.408], [0.3, 0.295], [0.318, 0.05], [0.292, -0.245], [0.15, -0.335], [0, -0.352]],
  eyeLo: [[0, 0.44], [0.118, 0.409], [0.215, 0.386], [0.304, 0.274], [0.33, 0.04], [0.312, -0.262], [0.16, -0.372], [0, -0.387]],
  eyeHi: [[0, 0.436], [0.122, 0.41], [0.228, 0.384], [0.31, 0.274], [0.335, 0.04], [0.32, -0.27], [0.165, -0.386], [0, -0.401]],
  brow: [[0, 0.452], [0.12, 0.436], [0.222, 0.403], [0.31, 0.288], [0.335, 0.04], [0.32, -0.272], [0.165, -0.392], [0, -0.406]],
  fore: [[0, 0.448], [0.11, 0.437], [0.21, 0.404], [0.3, 0.29], [0.33, 0.03], [0.315, -0.272], [0.16, -0.392], [0, -0.406]],
  hair: [[0, 0.412], [0.1, 0.402], [0.19, 0.371], [0.27, 0.262], [0.3, 0.02], [0.29, -0.252], [0.15, -0.362], [0, -0.376]],
  top: [[0, 0.332], [0.082, 0.322], [0.152, 0.292], [0.212, 0.2], [0.236, 0], [0.222, -0.2], [0.12, -0.29], [0, -0.302]],
  crown: [[0, 0.17], [0.05, 0.162], [0.09, 0.132], [0.12, 0.072], [0.13, -0.02], [0.12, -0.112], [0.062, -0.152], [0, -0.162]],
};
const ORDER = ['chinB', 'chin', 'jaw', 'mouth', 'nose', 'cheek', 'eyeLo', 'eyeHi', 'brow', 'fore', 'hair', 'top', 'crown'];
// a heavy body's double chin (P.jowl, src/people/bodyTypes.js): a soft wedge under the jaw, set back from the chin point
// and running back into the neck, plus fuller jaw angles; a section under the chin and the chin rows widened at the back
const DBL = [[0, 0.3], [0.06, 0.296], [0.112, 0.28], [0.142, 0.25], [0.152, 0.2], [0.124, 0.12], [0.062, 0.08], [0, 0.07]];
const CHINB_J = [null, null, null, [0.15, 0.34], [0.16, 0.25], [0.13, 0.16], [0.07, 0.1], [0, 0.1]];
// the rings the far level of detail keeps
const KEEP = { dbl: 1, chinB: 1, mouth: 1, brow: 1, crown: 1 };
const LOWER = { chinB: 1, chin: 1, jaw: 1, mouth: 1, nose: 1 };
// jaw face types: x multipliers on the jaw rows' columns 2, 3, 4 (front of the jaw, its side, the angle) and the chin
const JAW = {
  square: [1, 1.05, 1.05, 1.08], round: [1.03, 1.0, 0.93, 1.0], narrow: [0.95, 0.93, 0.93, 0.92], wide: [1.04, 1.08, 1.09, 1.1],
  heart: [0.95, 0.92, 0.93, 0.84], long: [0.96, 0.95, 0.96, 0.92],
};

/** The head's half-sections in metres: [{ key, y, h: [[x, z] x 8], keep }] (chin to crown). Cached per spec / P. */
const cache = new WeakMap();
export function headSections(spec, P) {
  const hit = cache.get(P);
  if (hit && hit.spec === spec) return hit.rows;
  const hu = P.hu, f = P.f, kid = P.kid, F = spec.face || {}, age = spec.age;
  const kx = P.hw / (0.335 * hu), kz = P.hd / (0.42 * hu);
  const J = JAW[F.jaw] || JAW.square, chinW = (F.chinW ?? 1) * J[3], chinZ = F.chinZ ?? 0; // (chinZ: head units)
  const cheekK = F.cheekK ?? 1;
  const yOf = {
    chinB: P.chin, chin: P.chin + 0.045 * hu, jaw: lerp(P.chin, P.mouthY, 0.6), mouth: P.mouthY + 0.01 * hu, nose: P.noseY,
    cheek: lerp(P.noseY, P.eyeY, 0.33), eyeLo: P.eyeY - 0.04 * hu, eyeHi: P.eyeY + 0.03 * hu, brow: P.browY + 0.012 * hu,
    fore: lerp(P.browY, P.hairY, 0.55), hair: P.hairY + 0.01 * hu, top: P.crown - 0.05 * hu, crown: P.crown,
  };
  const elder = age === 'elder', teen = age === 'teen', jw = Math.min(1.4, P.jowl || 0), jw1 = Math.min(1, jw);
  if (jw > 0.05) yOf.dbl = P.chin - 0.036 * hu * jw;
  const rows = (jw > 0.05 ? ['dbl', ...ORDER] : ORDER).map((key) => {
    const h = (key === 'dbl' ? DBL : BASE[key]).map((p) => p.slice());
    // the double chin: the under-chin section reaches back into the neck, the jaw angles and lower cheeks fill out
    if (jw > 0.05) {
      if (key === 'chinB') CHINB_J.forEach((q, i) => { if (q) h[i] = [lerp(h[i][0], q[0], jw1) * (1 + 0.08 * (jw - jw1)), lerp(h[i][1], q[1], jw1)]; });
      if (key === 'chin') { h[4][0] *= 1 + 0.1 * jw; h[5][0] *= 1 + 0.16 * jw; h[3][0] *= 1 + 0.05 * jw; }
      if (key === 'jaw') { h[4][0] *= 1 + 0.07 * jw; h[3][0] *= 1 + 0.05 * jw; h[5][0] *= 1 + 0.08 * jw; }
      if (key === 'mouth') { h[4][0] *= 1 + 0.035 * jw; h[3][0] *= 1 + 0.03 * jw; }
      if (key === 'dbl') for (const p of h) p[0] *= lerp(0.8, 1, jw);
      if (key === 'cheek' || key === 'nose') { h[3][0] *= 1 + 0.035 * jw; h[4][0] *= 1 + 0.04 * jw; h[5][0] *= 1 + 0.03 * jw; } // (fuller cheeks)
    }
    const low = LOWER[key];
    // jaw type, chin
    if (low) {
      h[2][0] *= J[0]; h[3][0] *= J[1]; h[4][0] *= J[2];
      // r10-humans: women a softer, narrower jaw that tapers to the chin; children full round cheeks over a small soft jaw
      if (f && !kid) { h[2][0] *= 0.97; h[3][0] *= key === 'nose' ? 0.95 : 0.92; h[4][0] *= key === 'nose' ? 0.95 : key === 'mouth' ? 0.92 : 0.89; if (key === 'jaw' || key === 'chin') h[5][0] *= 0.93; }
      if (kid) {
        h[2][0] *= 1.03; h[3][0] *= 1.02; for (const p of h.slice(0, 3)) p[1] -= 0.006;
        if (key === 'nose' || key === 'mouth') { h[2][0] *= 1.05; h[3][0] *= 1.05; h[2][1] += 0.008; }
        if (key === 'jaw' || key === 'mouth') { h[3][0] *= 1.07; h[4][0] *= 1.05; h[3][1] += 0.008; } // full low cheeks
        if (key === 'chin' || key === 'chinB') { h[1][0] *= 0.95; h[2][0] *= 0.95; } // a small chin
      }
      if (elder) { h[3][0] *= 1.025; h[2][1] -= 0.004; }
    }
    if (key === 'chinB' || key === 'chin') {
      for (const i of [1, 2, 3]) h[i][0] *= chinW;
      for (const i of [0, 1, 2]) h[i][1] += chinZ;
      if (f) for (const i of [1, 2, 3]) h[i][0] *= 0.94;
    }
    if (key === 'jaw') for (const i of [0, 1, 2]) h[i][1] += 0.5 * chinZ;
    // cheekbones (wide / flat), soft young cheeks, hollow old ones
    if (key === 'cheek' || key === 'eyeLo') { h[2][0] *= cheekK; h[3][0] *= cheekK; }
    if (key === 'nose') h[3][0] *= (1 + cheekK) / 2;
    if ((kid || f) && (key === 'cheek' || key === 'nose')) { h[1][1] += kid ? 0.01 : 0.004; h[2][1] += kid ? 0.014 : 0.006; }
    if (elder && key === 'cheek') { h[2][1] -= 0.008; h[3][0] *= 0.98; }
    // the brow ridge and the depth of the eye sockets (strong on men, soft on women, flat on children)
    const ridge = kid ? 0.35 : f ? 0.62 : teen ? 0.85 : elder ? 1.1 : 1;
    if (key === 'brow') for (const i of [0, 1, 2]) h[i][1] -= (1 - ridge) * (i === 2 ? 0.02 : 0.016);
    if (key === 'eyeHi' || key === 'eyeLo') h[1][1] += (1 - ridge) * 0.014;
    // sex / age silhouettes of the skull: a fuller crown on women and children
    if (kid && (key === 'top' || key === 'crown')) for (const p of h) p[0] *= 1.06;
    // into metres
    return { key, y: yOf[key], keep: !!KEEP[key], h: h.map(([x, z]) => [x * kx * hu, (0.03 + (z - 0.03) * kz) * hu + (P.hcz - 0.03 * hu)]) };
  });
  roundHead(rows, P, f, kid, elder); // r10-humans
  cache.set(P, { spec, rows });
  return rows;
}

/** r10-humans: real resolution instead of GG's planes. Each half-section is pulled part way onto a superellipse through
 *  its own extents (the cheek / jaw / temple corners soften, the planes between them bow out), more on women and
 *  children, and the skull above the forehead row is replaced by a dome closing to a pole at P.crown (GG capped it with
 *  a flat disc: the 'cylinder skull'). Every consumer (hair, hats, glasses, the face block) reads these rows, so they
 *  all follow the rounder head. */
function roundHead(rows, P, f, kid, elder) {
  const soft = kid ? 0.5 : f ? 0.46 : elder ? 0.3 : 0.34;
  const SE = kid ? 2.25 : f ? 2.3 : 2.45; // superellipse exponent (2 = ellipse)
  for (const r of rows) {
    const h = r.h, cz = (h[0][1] + h[HALF - 1][1]) / 2;
    let a = 0;
    for (const p of h) a = Math.max(a, p[0]);
    const bF = h[0][1] - cz, bB = cz - h[HALF - 1][1];
    if (a < 1e-5 || bF < 1e-5 || bB < 1e-5) continue;
    const al = r.key === 'chinB' || r.key === 'dbl' ? soft * 0.6 : r.key === 'nose' || r.key === 'mouth' ? soft * 0.85 : soft;
    for (let i = 1; i < HALF - 1; i++) {
      const [x, z] = h[i], b = z > cz ? bF : bB, u = x / a, v = (z - cz) / b, rr = Math.hypot(u, v) || 1e-6;
      const cu = Math.abs(u) / rr, cv = Math.abs(v) / rr, rt = (cu ** SE + cv ** SE) ** (-1 / SE);
      const k = lerp(rr, rt, al) / rr;
      h[i] = [x * k, cz + (z - cz) * k];
    }
  }
  // the dome: from the forehead row up, a superellipse profile closing at the crown
  const iF = rows.findIndex((r) => r.key === 'fore');
  if (iF < 0) return;
  const F = rows[iF], yF = F.y, yC = P.crown, czF = (F.h[0][1] + F.h[HALF - 1][1]) / 2;
  const old = rows.splice(iF + 1), hairR = old.find((r) => r.key === 'hair'), crownR = old[old.length - 1];
  const czC = (crownR.h[0][1] + crownR.h[HALF - 1][1]) / 2, pE = kid ? 2.1 : 2.25;
  const prof = (t) => Math.pow(Math.max(0, 1 - Math.pow(t, pE)), 1 / pE);
  const dome = (key, t, keep) => {
    const s = prof(t), cz = lerp(czF, czC, t);
    return { key, y: lerp(yF, yC, t), keep, h: F.h.map(([x, z]) => [x * s, cz + (z - czF) * s]) };
  };
  if (hairR) {
    // the hairline row: halfway between the authored row and the dome
    const t = (hairR.y - yF) / (yC - yF), d = dome('hair', t, false);
    rows.push({ ...hairR, h: hairR.h.map((p, i) => [lerp(p[0], d.h[i][0], 0.5), lerp(p[1], d.h[i][1], 0.5)]) });
  }
  for (const [key, t] of [['top', 0.78], ['cap1', 0.89], ['cap2', 0.955], ['cap3', 0.99]]) if (lerp(yF, yC, t) > rows[rows.length - 1].y + 1e-4) rows.push(dome(key, t, key === 'cap1'));
  rows.push({ ...dome('crown', 1, true), y: yC });
}

/** Full ring (14 points [x, z], back centre first, then the right side, front centre, the left side) of half h. */
function fullRing(h) {
  const out = [h[HALF - 1]];
  for (let i = HALF - 2; i >= 1; i--) out.push([-h[i][0], h[i][1]]);
  out.push(h[0]);
  for (let i = 1; i <= HALF - 2; i++) out.push(h[i]);
  return out;
}
/** The half-section at height y (linear between the authored sections, clamped to the chin / crown). */
function halfAt(rows, y) {
  if (y <= rows[0].y) return rows[0].h;
  for (let i = 0; i < rows.length - 1; i++) {
    const a = rows[i], b = rows[i + 1];
    if (y <= b.y) { const t = (y - a.y) / (b.y - a.y || 1); return a.h.map((p, k) => [lerp(p[0], b.h[k][0], t), lerp(p[1], b.h[k][1], t)]); }
  }
  return rows[rows.length - 1].h;
}

/**
 * The head surface for hair, hats and face gear: sec(y) -> { hx, hz, cz, p }; at(a, y, off) -> [x, y, z] on the head at
 * angle a (0 = front, PI/2 = the left side) pushed out by `off` along the surface normal; half(y) the half-section
 * ([x, z] x 8, front centre to back centre); faceZ(y, x) the front of the face at height y, x from the centre line;
 * sideX(y, z) the head's side (+x) at height y and depth z.
 */
export function headShape(spec, P) {
  const hu = P.hu, all = headSections(spec, P);
  // hair and hats sit on the skull: from the skull base up (below it the polygon is the jaw)
  const rows = all.filter((r) => r.key !== 'chinB' && r.key !== 'chin');
  const half = (y) => halfAt(rows, Math.min(P.crown, y));
  const sec = (y) => {
    const h = half(y);
    let hx = 0;
    for (const p of h) hx = Math.max(hx, p[0]);
    return { hx, hz: (h[0][1] - h[HALF - 1][1]) / 2, cz: (h[0][1] + h[HALF - 1][1]) / 2, p: 6 };
  };
  const pt = (a, y) => {
    const h = half(y), poly = fullRing(h), cz = (h[0][1] + h[HALF - 1][1]) / 2, dx = Math.sin(a), dz = Math.cos(a);
    let best = 0;
    for (let i = 0; i < poly.length; i++) {
      const p = poly[i], q = poly[(i + 1) % poly.length], px = p[0], pz = p[1] - cz, ex = q[0] - p[0], ez = q[1] - p[1];
      const den = dx * ez - dz * ex;
      if (Math.abs(den) < 1e-12) continue;
      const t = (px * ez - pz * ex) / den, u = (px * dz - pz * dx) / den;
      if (t > 0 && u >= -1e-6 && u <= 1 + 1e-6) best = Math.max(best, t);
    }
    return [dx * best, Math.min(P.crown, y), cz + dz * best];
  };
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const at = (a, y, off = 0) => {
    const p = pt(a, y);
    if (y > P.crown) p[1] = y;
    if (!off) return p;
    const e = 0.006 * hu, pa = pt(a, y + e), pb = pt(a, y - e), sa = pt(a + 0.03, y), sb = pt(a - 0.03, y);
    let n = cross(sub(sa, sb), sub(pa, pb));
    const out = [p[0], 0, p[2] - sec(y).cz];
    if (n[0] * out[0] + n[1] * out[1] + n[2] * out[2] < 0) n = n.map((x) => -x);
    if (y >= P.crown - 1e-4) n = [0, 1, 0];
    const l = Math.hypot(n[0], n[1], n[2]) || 1;
    return [p[0] + n[0] / l * off, p[1] + n[1] / l * off, p[2] + n[2] / l * off];
  };
  const faceZ = (y, x = 0) => {
    const h = halfAt(all, clamp(y, P.chin, P.crown)), ax = Math.abs(x);
    for (let i = 0; i < HALF - 1; i++) {
      const p = h[i], q = h[i + 1];
      if (ax <= q[0] || i === HALF - 2) { const t = clamp((ax - p[0]) / ((q[0] - p[0]) || 1e-6), 0, 1); return lerp(p[1], q[1], t); }
    }
    return h[0][1];
  };
  const sideX = (y, z) => {
    const h = halfAt(all, clamp(y, P.chin, P.crown));
    for (let i = 0; i < HALF - 1; i++) {
      const p = h[i], q = h[i + 1];
      if ((z <= p[1] && z >= q[1]) || (z >= p[1] && z <= q[1])) { const t = (z - p[1]) / ((q[1] - p[1]) || 1e-6); return lerp(p[0], q[0], clamp(t, 0, 1)); }
    }
    return P.hw;
  };
  /** The angle (0 = front, + = left) of ring vertex k (0 = back centre, then the right side, front centre HALF - 1, the
   *  left side) at height y: hair columns follow the head's own columns so the shell lies parallel to its facets. */
  const ang = (k, y) => {
    const h = half(y), poly = fullRing(h), cz = (h[0][1] + h[HALF - 1][1]) / 2, p = poly[((k % HEAD_N) + HEAD_N) % HEAD_N];
    return Math.atan2(p[0], p[1] - cz);
  };
  return { sec, at, half, faceZ, sideX, ang, N: HEAD_N };
}

/** The nose's size from the face type (metres): wing half-width wW, bridge half-width wB, tip projection projB, its
 *  bottom nb (at the subnasale) and top nt (the nasion); also read by the face painter. */
export function noseDims(spec, P) {
  const hu = P.hu, F = spec.face || {};
  const NT = { // [wing width, tip projection, bridge width, length (down past noseY), hump, tip lift]
    straight: [1, 1, 1, 0, 0, 0], button: [0.88, 0.7, 0.82, -0.008, 0, 0.004], broad: [1.24, 0.88, 1.16, 0, 0, 0], long: [0.92, 1.1, 0.9, 0.016, 0, -0.004],
    hooked: [0.96, 1.16, 1.0, 0.01, 0.012, -0.007], snub: [0.94, 0.74, 0.86, -0.005, -0.003, 0.01], small: [0.8, 0.7, 0.76, -0.008, 0, 0.002], roman: [1.04, 1.08, 1.08, 0.006, 0.008, 0],
  }[F.nose || 'straight'] || [1, 1, 1, 0, 0, 0];
  const nz = (P.kid ? 0.74 : P.f ? 0.86 : 1) * (F.noseK ?? 1);
  // r10-humans: a child's nose starts lower between the eyes on a broad, flat bridge (a button nose, not a ridge)
  const nb = P.noseY - (0.004 + NT[3]) * hu, nt = P.eyeY + (P.kid ? -0.006 : 0.02) * hu;
  return { NT, nb, nt, tipY: nb + 0.024 * hu, projB: 0.05 * hu * nz * NT[1], wW: 0.05 * hu * nz * NT[0], wB: 0.024 * hu * NT[2] * (P.kid ? 1.3 : 1) };
}

/** The head (one faceted tube on the head bone, its front in the face block), a modest nose and the ears. */
export function headTubes(spec, P) {
  const hu = P.hu, F = spec.face || {};
  const S = headSections(spec, P), shape = headShape(spec, P);
  const ring = (r) => ({ pts: fullRing(r.h).map(([x, z]) => [x, r.y, z]), c: [0, r.y, (r.h[0][1] + r.h[HALF - 1][1]) / 2], w: W1('head'), keep: r.keep });
  const cap = (r) => {
    const n = r.h.length; let cx = 0;
    for (const p of r.h) cx += p[1];
    const cz = cx / n;
    return { pts: fullRing(r.h).map(() => [0, r.y, cz]), c: [0, r.y, cz], w: W1('head'), keep: true };
  };
  const rings = [cap(S[0]), ...S.map(ring), cap(S[S.length - 1])];
  const head = {
    // (far level of detail: every other column, every third ring + the jaw line, cheekbones, brow and crown)
    tube: true, closed: true, part: 'head', mat: 'head', N: HEAD_N, lodMinN: 12, lodStep: 3, rings, block: 'face', blockNz: 0.64, blockNy: -0.45, dens: 1.25,
    partAt: (c) => (c.y < P.noseY ? 'jaw' : 'cranium'),
  };
  // ---- the nose: a small wedge (narrow bridge from the nasion, wings and a tip), shaped by the face type; its back sits
  // inside the face so it reads as part of it
  const { NT, nb, nt, projB, wW, wB } = noseDims(spec, P);
  const tipY = nb + 0.024 * hu, tipF = shape.faceZ(tipY) + projB, nasion = shape.faceZ(nt);
  const back = (y, hx) => Math.min(shape.faceZ(y, 0), shape.faceZ(y, hx)) - 0.01 * hu;
  const nrow = (y, hx, front, ch = 0.45) => { const zb = back(y, hx); return { y, hx, hzF: (front - zb) / 2, hzB: (front - zb) / 2, cz: (front + zb) / 2, ch }; };
  const mid = lerp(tipY, nt, 0.5);
  // r10-humans: a rounder nose (12 sides, refined): a narrower bulb over the tip, a soft bridge, the wings separate
  const nrows = [
    { ...nrow(nb + NT[5] * hu, 0, tipF - 0.016 * hu), hzF: 0, hzB: 0, cz: tipF - 0.028 * hu },
    nrow(nb + NT[5] * hu, wW * 0.5, tipF - 0.011 * hu, 0.8),
    nrow(tipY - 0.004 * hu, wW * 0.62, tipF, 0.85),
    nrow(tipY + 0.012 * hu, wW * 0.56, tipF - 0.004 * hu, 0.8),
    nrow(mid, lerp(wW * 0.6, wB, 0.62), lerp(tipF, nasion + 0.01 * hu, 0.56) + NT[4] * hu, 0.75),
    nrow(nt, wB * 0.92, nasion + 0.004 * hu, 0.75),
    { ...nrow(nt + 0.014 * hu, 0, nasion + 0.001 * hu), hzF: 0, hzB: 0 },
  ];
  const nose = lofted({ part: 'nose', mat: 'nose', N: 12, tipZ: tipF, block: 'face', blockNz: 0.3, blockNy: -0.45, dens: 1.4 }, nrows, 0.75, [0, 2, 4, 6]);
  // the nostril wings (left; mirrored): a soft bean either side of the tip, set back into the cheek
  const wy = nb + NT[5] * hu + 0.008 * hu, wx = wW * 0.6, wz = Math.max(shape.faceZ(wy, wx), shape.faceZ(wy, 0) - 0.004 * hu) + projB * 0.2;
  const wing = blob({ part: 'nose', mat: 'nose', mirror: true, wing: true, tipZ: tipF, block: 'face', blockNz: 0.3, blockNy: -0.45, dens: 1.4 }, [wx, wy, wz], wW * 0.3, 0.0095 * hu, projB * 0.34, projB * 0.46, 12, 6);
  // ---- ears (left; mirrored): a flat shell tilted back, its inner edge on the side of the head, a narrower lobe
  const ek = F.earK ?? 1, ez = P.hcz - 0.11 * hu;
  const eb = P.earBot - 0.01 * hu * ek, et = P.earTop + 0.012 * hu * ek, eh = et - eb;
  const erow = (t, k, w) => {
    const y = eb + eh * t, side = shape.sideX(y, ez - 0.014 * hu * t);
    return { y, hx: 0.014 * hu * k, hzF: 0.046 * hu * ek * w, hzB: 0.05 * hu * ek * w, cx: side + 0.011 * hu * k + 0.006 * hu * t, cz: ez - 0.016 * hu * t, ch: 0.45 };
  };
  // r10-humans: rounder ears (12 sides, soft rim), a fuller helix at the top, the lobe rounded off
  const ear = lofted({ part: 'ear', mat: 'ear', N: 12, mirror: true, dens: 1.5, a0: -Math.PI / 2 }, [{ ...erow(-0.04, 0, 0.3), ch: 0.9 }, { ...erow(0.06, 0.6, 0.58), ch: 0.85 }, { ...erow(0.4, 1, 1), ch: 0.8 }, { ...erow(0.8, 1.08, 1.04), ch: 0.8 }, { ...erow(0.95, 0.8, 0.86), ch: 0.85 }, { ...erow(1, 0, 0.5), ch: 0.9 }], 0.8, [0, 2, 3, 5]);
  return [head, nose, wing, ear];
}

// r10-humans: a closed ellipsoid tube (rings of ellipse points, back first like boxSection) round c
function blob(o, c, rx, ry, rzF, rzB, N = 12, M = 6) {
  const rings = [];
  for (let i = 0; i <= M; i++) {
    const ph = -Math.PI / 2 + (i / M) * Math.PI, s = Math.cos(ph), y = c[1] + ry * Math.sin(ph), pts = [];
    for (let k = 0; k < N; k++) {
      const a = Math.PI + (k / N) * Math.PI * 2, z = Math.cos(a);
      pts.push([c[0] + rx * s * Math.sin(a), y, c[2] + (z > 0 ? rzF : rzB) * s * z]);
    }
    rings.push({ pts, c: [c[0], y, c[2]], w: W1('head'), keep: i === 0 || i === M || i === M / 2 });
  }
  return { tube: true, closed: true, lodMinN: 99, lodStep: 99, ...o, N, rings };
}

// a box-section tube from rows { y, hx, hzF, hzB, cx, cz, ch } (the same chamfered sections as the body)
function lofted(o, rows, box, farRows = null) {
  const N = o.N, a0 = o.a0 ?? Math.PI;
  const rings = rows.map((r, i) => {
    const cx = r.cx || 0, cz = r.cz || 0;
    const pts = boxSection(N, { hx: r.hx, hzF: r.hzF, hzB: r.hzB ?? r.hzF, box: r.ch ?? box }, a0).map(([x, z]) => [cx + x, r.y, cz + z]);
    return { pts, c: [cx, r.y, cz], w: W1('head'), keep: !farRows || farRows.includes(i) };
  });
  return { tube: true, closed: true, lodMinN: 99, lodStep: farRows ? 99 : 2, ...o, rings };
}
