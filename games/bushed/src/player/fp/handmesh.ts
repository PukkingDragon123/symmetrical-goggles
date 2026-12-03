// Lofted shirt sleeves for the round-7 photo-scanned first-person hand (?fphand=scan, src/humans/fprig.ts): tubes
// along the arm bones sized from the person's own painted arm, with fabric folds at the elbow and bunching above the
// cuff, a cuff band, and an inner wall so the opening has thickness. Built for the LEFT side in body space at rest
// (bones hang along -y, +x is the body's left) and mirrored for the right.
// r9-fp: the default first-person arms are Gacha Garage's again (the sleeves cut from the painted GG human and GG's
// articulated low-poly hands, src/humans/fprig.ts); the round-7 lofted procedural hand that lived here is gone.
import * as THREE from 'three';
import type { Dims } from '../../humans/rig';

type BW = [number, number, number, number];
const sm = (t: number) => { t = t < 0 ? 0 : t > 1 ? 1 : t; return t * t * (3 - 2 * t); };
const gs = (x: number, w: number) => Math.exp(-(x * x) / (w * w));

class Geo {
  P: number[] = []; C: number[] = []; UV: number[] = []; SI: number[] = []; SW: number[] = []; D: number[] = []; K: number[] = []; I: number[] = [];
  seams: [number, number][] = [];
  get n() { return this.P.length / 3; }
  v(p: THREE.Vector3, c: THREE.Color, uv: [number, number], bw: BW, det: number[], cr: [number, number]): number {
    this.P.push(p.x, p.y, p.z); this.C.push(c.r, c.g, c.b); this.UV.push(uv[0], uv[1]);
    // normalise and keep the two strongest influences
    const s = bw[1] + bw[3] || 1;
    this.SI.push(bw[0], bw[2], 0, 0); this.SW.push(bw[1] / s, bw[3] / s, 0, 0);
    this.D.push(det[0], det[1], det[2], det[3]); this.K.push(cr[0], cr[1]);
    return this.n - 1;
  }
  /** mirror everything onto the right side (x -> -x, winding flipped, bones remapped) */
  mirror(boneMap: (b: number) => number) {
    const n = this.n, t = this.I.length;
    for (let i = 0; i < n; i++) {
      this.P.push(-this.P[i * 3], this.P[i * 3 + 1], this.P[i * 3 + 2]);
      this.C.push(this.C[i * 3], this.C[i * 3 + 1], this.C[i * 3 + 2]);
      this.UV.push(this.UV[i * 2], this.UV[i * 2 + 1]);
      this.SI.push(boneMap(this.SI[i * 4]), boneMap(this.SI[i * 4 + 1]), 0, 0);
      this.SW.push(this.SW[i * 4], this.SW[i * 4 + 1], 0, 0);
      this.D.push(this.D[i * 4], this.D[i * 4 + 1], this.D[i * 4 + 2], this.D[i * 4 + 3]);
      this.K.push(this.K[i * 2], this.K[i * 2 + 1]);
    }
    for (let i = 0; i < t; i += 3) this.I.push(this.I[i] + n, this.I[i + 2] + n, this.I[i + 1] + n);
    const sl = this.seams.length;
    for (let i = 0; i < sl; i++) this.seams.push([this.seams[i][0] + n, this.seams[i][1] + n]);
  }
  geometry(): THREE.BufferGeometry {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.P, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.C, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.UV, 2));
    g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(this.SI, 4));
    g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(this.SW, 4));
    g.setAttribute('aDet', new THREE.Float32BufferAttribute(this.D, 4));
    g.setAttribute('aCrease', new THREE.Float32BufferAttribute(this.K, 2));
    g.setIndex(this.I);
    g.computeVertexNormals();
    const N = g.attributes.normal as THREE.BufferAttribute;
    const a = new THREE.Vector3(), b = new THREE.Vector3();
    for (const [i, j] of this.seams) {
      a.fromBufferAttribute(N, i).add(b.fromBufferAttribute(N, j)).normalize();
      N.setXYZ(i, a.x, a.y, a.z); N.setXYZ(j, a.x, a.y, a.z);
    }
    g.computeBoundingSphere();
    return g;
  }
}

interface Ring {
  c: THREE.Vector3; X: THREE.Vector3; Z: THREE.Vector3;
  a: number; b: number; p: number;
  /** m along the tube (UV v, stitching) */
  s: number;
  bw: BW;
}
interface TubeOpts {
  N: number;
  /** angle of the first (seam) vertex, radians from X */
  th0?: number;
  /** radial multiplier at a ring for a direction (cx = cos from X, sz = sin) */
  bulge?: (r: Ring, i: number, cx: number, sz: number) => number;
  /** extra offset (body space) of a vertex: used for the knuckle arc on the palm */
  shift?: (r: Ring, i: number, p: THREE.Vector3) => void;
  color: (r: Ring, i: number, cx: number, sz: number, p: THREE.Vector3) => THREE.Color;
  det: (r: Ring, i: number, cx: number, sz: number, p: THREE.Vector3, th: number) => number[];
  crease: (r: Ring, i: number, cx: number, sz: number) => [number, number];
  bones?: (r: Ring, i: number, cx: number, sz: number, p: THREE.Vector3) => BW;
  uv?: (r: Ring, i: number, th: number) => [number, number];
  cap0?: boolean; cap1?: number;
}
const _p = new THREE.Vector3(), _q = new THREE.Vector3(), _e1 = new THREE.Vector3(), _e2 = new THREE.Vector3();
const se = (c: number, p: number) => Math.sign(c) * Math.pow(Math.abs(c), 2 / p);

function tube(G: Geo, rings: Ring[], o: TubeOpts): void {
  const N = o.N, th0 = o.th0 ?? 0;
  const base = G.n, i0 = G.I.length;
  for (let i = 0; i < rings.length; i++) {
    const r = rings[i];
    for (let j = 0; j <= N; j++) {
      const th = th0 + (j / N) * Math.PI * 2;
      const cx = Math.cos(th), sz = Math.sin(th);
      const m = o.bulge ? o.bulge(r, i, cx, sz) : 1;
      _p.copy(r.c).addScaledVector(r.X, r.a * se(cx, r.p) * m).addScaledVector(r.Z, r.b * se(sz, r.p) * m);
      o.shift?.(r, i, _p);
      const p = _p.clone();
      G.v(p, o.color(r, i, cx, sz, p), o.uv ? o.uv(r, i, th) : [0, 0], o.bones ? o.bones(r, i, cx, sz, p) : r.bw, o.det(r, i, cx, sz, p, th), o.crease(r, i, cx, sz));
    }
    G.seams.push([base + i * (N + 1), base + i * (N + 1) + N]);
  }
  for (let i = 0; i + 1 < rings.length; i++) for (let j = 0; j < N; j++) {
    const a = base + i * (N + 1) + j, b = a + 1, c = a + N + 1, d = c + 1;
    G.I.push(a, b, d, a, d, c);
  }
  const ring = (i: number) => base + i * (N + 1);
  const pole = (i: number, nb: number, len: number) => {
    const r = rings[i];
    const t = r.c.clone().sub(rings[nb].c).normalize();
    const p = r.c.clone().addScaledVector(t, len);
    const det = o.det(r, i, 1, 0, p, 0);
    det[2] = 0;
    return G.v(p, o.color(r, i, 1, 0, p), o.uv ? o.uv(r, i, 0) : [0, 0], o.bones ? o.bones(r, i, 1, 0, p) : r.bw, det, o.crease(r, i, 1, 0));
  };
  if (o.cap0) {
    const pi = pole(0, 1, Math.min(rings[0].a, rings[0].b) * 0.3);
    for (let j = 0; j < N; j++) G.I.push(ring(0) + j + 1, ring(0) + j, pi);
  }
  if (o.cap1 !== undefined) {
    const L = rings.length - 1;
    const pi = pole(L, L - 1, o.cap1);
    for (let j = 0; j < N; j++) G.I.push(ring(L) + j, ring(L) + j + 1, pi);
  }
  // outward winding: test the first quad against the radial direction, flip the tube if needed
  const P = G.P, A = base + (N >> 2), B = A + 1, C = A + N + 1;
  const pa = _p.set(P[A * 3], P[A * 3 + 1], P[A * 3 + 2]);
  _e1.set(P[B * 3] - pa.x, P[B * 3 + 1] - pa.y, P[B * 3 + 2] - pa.z);
  _e2.set(P[C * 3] - pa.x, P[C * 3 + 1] - pa.y, P[C * 3 + 2] - pa.z);
  const nrm = _e1.clone().cross(_e2);
  if (nrm.dot(_q.copy(pa).sub(rings[0].c)) < 0) for (let k = i0; k < G.I.length; k += 3) { const t = G.I[k + 1]; G.I[k + 1] = G.I[k + 2]; G.I[k + 2] = t; }
}

// r9-fp: the lofted procedural hand that was here (round 7) is gone: the first-person hand is Gacha Garage's
// articulated low-poly hand again (src/humans/fprig.ts); the scanned hand (?fphand=scan) keeps these sleeves.

// ================================================================== sleeves
export interface SleeveBuild {
  dims: Dims;
  bi: (name: string) => number;
  /** the person's painted arm (body space, at rest): used to size the sleeve */
  ref?: THREE.BufferGeometry;
  /** pattern repeat (m) for UVs */
  repeat: number;
  mirror: (b: number) => number;
}

export function sleeveGeometry(o: SleeveBuild): THREE.BufferGeometry {
  const G = new Geo();
  const d = o.dims;
  const rest = (n: string) => new THREE.Vector3(...d.rest[n]);
  const Sh = rest('uarmL'), E = rest('farmL'), W = rest('handL');
  const up = Sh.clone().sub(E).normalize(), fa = W.clone().sub(E).normalize();
  const top = Sh.clone().addScaledVector(up, 0.045 * d.s);
  const cuffEnd = W.clone().addScaledVector(fa, -0.026 * d.s);
  const lenU = top.distanceTo(E), lenF = E.distanceTo(cuffEnd), total = lenU + lenF;
  // centre line: top -> elbow -> cuff, sampled by arc length
  const at = (s: number) => (s <= lenU ? top.clone().lerp(E, s / lenU) : E.clone().lerp(cuffEnd, (s - lenU) / lenF));
  const tan = (s: number) => {
    const a = at(Math.max(0, s - 0.02)), b = at(Math.min(total, s + 0.02));
    return b.sub(a).normalize();
  };
  // the painted arm's radius along the arm (median distance from the centre line), else a burly default
  const refR = (s: number): number | null => {
    const g = o.ref;
    if (!g) return null;
    const P = g.attributes.position as THREE.BufferAttribute, c = at(s), t = tan(s), v = new THREE.Vector3();
    const rs: number[] = [];
    for (let i = 0; i < P.count; i++) {
      v.fromBufferAttribute(P, i);
      if (v.x < 0) continue;
      v.sub(c);
      const along = v.dot(t);
      if (Math.abs(along) > 0.012) continue;
      rs.push(v.addScaledVector(t, -along).length());
    }
    if (rs.length < 6) return null;
    rs.sort((a, b) => a - b);
    return rs[Math.floor(rs.length * 0.6)];
  };
  // a shirt sleeve is a cylinder that narrows only a little toward the cuff (never a cone)
  const defR = (s: number) => d.s * (s <= lenU ? 0.05 - 0.004 * (s / lenU) : 0.046 - 0.005 * ((s - lenU) / lenF));
  // ring stations: denser at the elbow and the cuff
  const ss: number[] = [];
  // low-poly (art direction v3): ~800 triangles a sleeve
  for (let s = 0; s < lenU - 0.05; s += 0.05) ss.push(s);
  for (let s = lenU - 0.05; s < lenU + 0.05; s += 0.025) ss.push(s);
  for (let s = lenU + 0.05; s < total - 0.06; s += 0.045) ss.push(s);
  for (const s of [total - 0.06, total - 0.036, total - 0.026, total - 0.017, total - 0.008, total]) ss.push(s);
  const cuffS = total - 0.042;
  const out0 = new THREE.Vector3(1, 0, 0);
  const front = new THREE.Vector3(0, 0, 1);
  const bc = o.bi('clavL'), bu = o.bi('uarmL'), bf = o.bi('farmL'), btw = o.bi('ftwL'), bh = o.bi('handL');
  const rad: number[] = ss.map((s) => {
    const r = refR(s);
    // the painted arm only nudges it (a burly arm fills the sleeve a little more)
    const base = r !== null ? THREE.MathUtils.clamp(r * 1.04, defR(s) * 0.96, defR(s) * 1.04) : defR(s);
    return base;
  });
  // smooth the measured profile, then shape the cuff band
  const sm3 = rad.map((r, i) => (rad[Math.max(0, i - 1)] + r * 2 + rad[Math.min(rad.length - 1, i + 1)]) / 4);
  const rings: Ring[] = ss.map((s, i) => {
    const t = tan(s);
    const X = out0.clone().addScaledVector(t, -out0.dot(t)).normalize();
    const Z = new THREE.Vector3().crossVectors(t, X).normalize();
    let r = sm3[i];
    // the cuff rolled back once: a soft roll of doubled flannel over the last few centimetres
    const roll = gs(s - (total - 0.018), 0.012);
    r = r + 0.0065 * d.s * roll;
    let bw: BW;
    if (s < 0.05) { const k = sm(s / 0.05); bw = [bc, 0.35 * (1 - k), bu, 0.65 + 0.35 * k]; }
    else if (s < lenU + 0.045) { const k = sm((s - lenU + 0.035) / 0.07); bw = [bu, 1 - k, bf, k]; }
    else { const k = 0.15 + 0.85 * sm((s - lenU - 0.03) / (lenF - 0.03)); bw = [bf, 1 - k, btw, k]; }
    if (s > total - 0.008) bw = [btw, 0.9, bh, 0.1];
    return { c: at(s), X, Z, a: r, b: r * 0.93, p: 2.0, s, bw };
  });
  // the cuff folds back into an inner wall
  const last = rings[rings.length - 1];
  for (const [back, k] of [[0.003, 0.92], [0.025, 0.88]] as const) {
    rings.push({ ...last, c: last.c.clone().addScaledVector(tan(total), -back), a: last.a * k, b: last.b * k, s: total + back, bw: last.bw });
  }
  const nIn = 2;
  const circ = 2 * Math.PI * 0.045 * d.s;
  tube(G, rings, {
    N: 16, th0: Math.PI,
    bulge: (r, i, cx, sz) => {
      if (i >= rings.length - nIn) return 1;
      const s = r.s, th = Math.atan2(sz, cx);
      // which way is the front of the arm (the elbow folds toward it)
      const fr = r.X.clone().multiplyScalar(cx).addScaledVector(r.Z, sz).dot(front);
      let m = 1;
      m += 0.05 * gs(s - lenU, 0.025) * Math.max(0, -fr);                                    // the point of the elbow
      m += 0.05 * gs(s - lenU, 0.035) * Math.pow(Math.max(0, fr), 2) * Math.sin(th * 3 + s * 70);   // folds inside the elbow
      const bunch = sm((s - (cuffS - 0.075)) / 0.03) * (1 - sm((s - (cuffS - 0.004)) / 0.006));
      m += 0.04 * bunch * (0.55 + 0.45 * Math.sin(th * 3 + s * 160 + 1.3));                // bunched above the cuff
      m += 0.018 * Math.sin(th * 3 + s * 22) + 0.012 * Math.sin(th * 2 - s * 9 + 0.7);       // drape
      m -= 0.02 * Math.max(0, -cx) * gs(s - lenU * 0.6, 0.06);                              // tucked against the body side
      return m;
    },
    color: (r, i) => {
      // the inside of the sleeve is shadowed; the rolled cuff shows the fabric's paler back
      if (i >= rings.length - nIn) return new THREE.Color(0.32, 0.32, 0.32);
      const k = 1 + 0.12 * gs(r.s - (total - 0.016), 0.01);
      return new THREE.Color(k, k * 0.97, k * 0.95);
    },
    uv: (r, _i, th) => [((th - Math.PI) / (Math.PI * 2)) * circ / o.repeat, r.s / o.repeat],
    det: () => [0, 0, 9, -1],
    crease: () => [0, 0],
  });
  G.mirror(o.mirror);
  return G.geometry();
}
