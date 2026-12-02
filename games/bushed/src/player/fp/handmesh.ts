// Shirt sleeves (used) and a procedural lofted hand (kept as a fallback: the rig now wears the photo-textured scanned
// hand, ./handscan.ts) for the FP rig (src/humans/fprig.ts). The procedural hand replaced the faceted Gacha Garage
// prism hands with lofted, smooth-shaded skin over the same skeleton:
//   - every finger is one continuous tube from inside the palm to a rounded tip, its cross-section a superellipse
//     that is flatter under the nail, padded on the palm side, bulging at the knuckles; joints are skinned with
//     blended weights so the skin bends instead of cracking
//   - the palm is lofted from the wrist (inside the cuff) to the knuckle line, with the thenar and hypothenar pads,
//     the hollow between them, tendon ridges on the back, the distal edge following the knuckle arc
//   - the thumb runs from its base in the thenar pad; its metacarpal blends from the hand into the thumb bone
//   - per-vertex attributes feed the skin shader (./skin.ts): aDet (along, dorsal factor, nail u / v or palm z / y)
//     and aCrease (distance to the nearest joint, strength), so knuckle wrinkles, palm lines and nails are drawn
//     per pixel, crisp at any distance
//   - the glove is the same hand a little fuller, plus a gauntlet cuff, in leather
//   - the sleeves are tubes along the arm bones sized from the person's own painted arm, with fabric folds at the
//     elbow and bunching above the cuff, a cuff band, and an inner wall so the opening has thickness
// Everything is built for the LEFT side in body space at rest (bones hang along -y, +x is the body's left, the left
// palm faces -x) and mirrored for the right.
import * as THREE from 'three';
import type { Dims } from '../../humans/rig';
import { FINGERS, FING, THUMB } from '../../humans/rig';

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

// ================================================================== the hand
export interface HandBuild {
  dims: Dims;
  /** bone index by FP rig name */
  bi: (name: string) => number;
  /** linear skin (or leather) colour */
  color: THREE.Color;
  glove: boolean;
  /** bone index of the right-side twin of a left bone */
  mirror: (b: number) => number;
}

/** the rounded fingertip: rings over a quarter sphere [offset / radius, scale] */
const TIP = [[0.25, 0.97], [0.5, 0.87], [0.7, 0.72], [0.85, 0.53], [0.95, 0.31]] as const;
const LIN = (c: THREE.Color, r: number, g: number, b: number) => new THREE.Color(c.r * r, c.g * g, c.b * b);

export function handGeometry(h: HandBuild): THREE.BufferGeometry {
  const G = new Geo();
  const d = h.dims, K = d.hand, S = (x: number) => x * K, bi = h.bi;
  const hr = d.rest.handL;
  const H = new THREE.Vector3(hr[0], hr[1], hr[2]);
  const rest = (n: string) => new THREE.Vector3(...d.rest[n]);
  const inflate = h.glove ? 0.0016 : 0;
  const base = h.color;
  const X = new THREE.Vector3(1, 0, 0), Z = new THREE.Vector3(0, 0, 1), DOWN = new THREE.Vector3(0, -1, 0);
  // colour regions
  const palmC = h.glove ? LIN(base, 0.84, 0.82, 0.8) : LIN(base, 1.12, 1.02, 0.96);
  const backC = h.glove ? base.clone() : LIN(base, 0.97, 0.95, 0.94);
  const knuckC = h.glove ? LIN(base, 1.08, 1.05, 1.0) : LIN(base, 1.04, 0.86, 0.84);
  const tipC = h.glove ? LIN(base, 0.72, 0.68, 0.64) : LIN(base, 1.07, 0.9, 0.9);
  const col = new THREE.Color();
  const tone = (dors: number, knuck: number, tip: number) => {
    col.copy(backC).lerp(palmC, sm((0.15 - dors) / 0.75));
    col.lerp(knuckC, knuck * sm((dors + 0.1) / 0.6) * 0.8);
    col.lerp(tipC, tip * 0.75);
    return col.clone();
  };

  // ---------------------------------------------------------------- fingers
  const knuckleY: [number, number][] = [];
  FINGERS.forEach((fn) => {
    const F = FING[fn];
    const k1 = rest(fn + '1L'), k2 = rest(fn + '2L'), k3 = rest(fn + '3L');
    const L0 = k1.distanceTo(k2), L1 = k2.distanceTo(k3), L2 = S(F.len[2]);
    const w = S(F.w) * 1.06, t = S(F.t) * 1.03;
    knuckleY.push([k1.z - H.z, k1.y - H.y]);
    const J = [0, L0, L0 + L1];
    const send = L0 + L1 + L2;
    const b0 = bi('handL'), b1 = bi(fn + '1L'), b2 = bi(fn + '2L'), b3 = bi(fn + '3L');
    const bonesAt = (s: number): BW => {
      if (s < L0 * 0.5) { const k = sm((s + 0.0065) / 0.013); return [b0, 1 - k, b1, k]; }
      if (s < L0 + L1 * 0.5) { const k = sm((s - L0 + 0.0042) / 0.0084); return [b1, 1 - k, b2, k]; }
      const k = sm((s - L0 - L1 + 0.0036) / 0.0072); return [b2, 1 - k, b3, k];
    };
    const sizeAt = (s: number): [number, number] => {
      let a: number, b: number;
      if (s < L0) { const u = Math.max(0, s / L0); a = t * (1.0 - 0.06 * u); b = w * (1.03 - 0.08 * u); }
      else if (s < L0 + L1) { const u = (s - L0) / L1; a = t * (0.93 - 0.06 * u); b = w * (0.94 - 0.07 * u); }
      else { const u = Math.min(1, (s - L0 - L1) / L2); a = t * (0.85 - 0.05 * u); b = w * (0.87 - 0.05 * u); }
      // knuckles are a touch wider
      const kn = gs(s - L0, 0.004) * 0.07 + gs(s - L0 - L1, 0.0035) * 0.05;
      return [a * (1 + kn) + inflate, b * (1 + kn) + inflate];
    };
    const ss = [-0.017, -0.009, -0.004, 0, 0.004, 0.009, L0 * 0.4, L0 * 0.7, L0 - 0.004, L0, L0 + 0.004, L0 + L1 * 0.5, L0 + L1 - 0.0032, L0 + L1, L0 + L1 + 0.0032,
      L0 + L1 + L2 * 0.35, L0 + L1 + L2 * 0.65, send - 0.001];
    const rings: Ring[] = ss.map((s) => {
      const [a, b] = sizeAt(s);
      return { c: k1.clone().addScaledVector(DOWN, s), X, Z, a, b, p: s > L0 + L1 ? 2.25 : 2.05, s, bw: bonesAt(s) };
    });
    // the rounded tip: rings shrinking over a quarter sphere, leaning to the pad
    const [ae, be] = sizeAt(send);
    const rr = (ae + be) / 2;
    for (const [f, k] of TIP) {
      const s = send + rr * f;
      rings.push({ c: k1.clone().addScaledVector(DOWN, s).addScaledVector(X, -ae * 0.18 * f), X, Z, a: ae * k, b: be * k, p: 2.1, s, bw: bonesAt(send) });
    }
    const n0 = L0 + L1 + L2 * 0.22, n1 = send + rr * 0.55;
    tube(G, rings, {
      N: 16, th0: Math.PI / 2, cap0: true, cap1: rr * 0.06,
      bulge: (r, _i, cx) => {
        const s = r.s;
        let m = 1;
        // the big knuckle on the back, smaller ones at the finger joints
        m += 0.2 * Math.pow(Math.max(0, cx), 3) * gs(s, 0.0065) + 0.07 * Math.pow(Math.max(0, cx), 3) * (gs(s - L0, 0.0035) + gs(s - L0 - L1, 0.003) * 0.7);
        // the pads on the palm side, fullest at the tip
        const pc = Math.pow(Math.max(0, -cx), 2);
        m += pc * (0.09 * gs(s - L0 * 0.5, L0 * 0.32) + 0.07 * gs(s - L0 - L1 * 0.5, L1 * 0.32) + 0.14 * gs(s - L0 - L1 - L2 * 0.72, L2 * 0.35));
        // the creases pinch in a little on the palm side
        m -= pc * (0.05 * gs(s - L0, 0.0018) + 0.05 * gs(s - L0 - L1, 0.0016));
        return m;
      },
      color: (r, _i, cx) => {
        const s = r.s;
        const kn = gs(s, 0.006) + gs(s - L0, 0.0045) * 0.8 + gs(s - L0 - L1, 0.004) * 0.6;
        return tone(cx, Math.min(1, kn), sm((s - (L0 + L1 + L2 * 0.4)) / (L2 * 0.6)));
      },
      det: (r, _i, cx, _sz, _p, th) => {
        const s = r.s;
        // nail u: the angle from the back of the finger, continuous except at the ring seam (on the side)
        const nu = (th - Math.PI * 2) / 0.98;
        const nv = !h.glove && s > L0 + L1 - 0.006 ? Math.max(-0.9, (s - n0) / (n1 - n0)) : -1;
        return [Math.max(0, s + 0.017), cx, nu, nv];
      },
      crease: (r) => {
        const s = r.s;
        let best = 1e9, str = 0;
        for (let k = 0; k < 3; k++) { const dd = s - J[k]; if (Math.abs(dd) < Math.abs(best)) { best = dd; str = k === 0 ? 0.65 : k === 1 ? 1 : 0.85; } }
        return [best, str];
      },
    });
  });

  // ---------------------------------------------------------------- palm
  knuckleY.sort((a, b) => a[0] - b[0]);
  const kyAt = (z: number) => {
    if (z <= knuckleY[0][0]) return knuckleY[0][1];
    for (let i = 0; i + 1 < knuckleY.length; i++) { const [z0, y0] = knuckleY[i], [z1, y1] = knuckleY[i + 1]; if (z <= z1) return y0 + (y1 - y0) * (z - z0) / (z1 - z0); }
    return knuckleY[knuckleY.length - 1][1];
  };
  const kMean = knuckleY.reduce((a, k) => a + k[1], 0) / knuckleY.length;
  // [y, cx, hx, hz, cz] in reference hand units (hand-bone space)
  const st = [
    [0.034, 0.0, 0.0168, 0.0236, 0.001], [0.022, 0.0, 0.0158, 0.0228, 0.001], [0.009, -0.0002, 0.0138, 0.0232, 0.001], [-0.005, -0.0006, 0.0134, 0.0262, 0.0015],
    [-0.02, -0.0009, 0.0142, 0.0302, 0.0012], [-0.035, -0.001, 0.0148, 0.0336, 0.0004], [-0.05, -0.001, 0.0147, 0.036, -0.0004], [-0.062, -0.001, 0.0142, 0.0376, -0.0008],
    [-0.071, -0.0009, 0.0134, 0.0384, -0.001], [-0.078, -0.0007, 0.0122, 0.0378, -0.0012], [-0.083, -0.0004, 0.0104, 0.0358, -0.0014], [-0.0865, 0.0, 0.0078, 0.032, -0.0014],
  ];
  const fz = FINGERS.map((fn) => rest(fn + '1L').z - H.z);
  const fb = FINGERS.map((fn) => bi(fn + '1L'));
  const bh = bi('handL'), bt = bi('ftwL');
  // the palm reaches the knuckles wherever the rig put them (a scanned hand's are further down)
  const ys = Math.max(1, (kMean / K) / -0.0798);
  const prings: Ring[] = st.map(([y0, cx, hx, hz, cz]) => { const y = y0 < 0 ? y0 * ys : y0; return { c: H.clone().add(new THREE.Vector3(S(cx), S(y), S(cz))), X, Z, a: S(hx) * 1.06 + inflate, b: S(hz) * 1.04 + inflate, p: 2.35, s: S(0.034 - y), bw: [bh, 1, bh, 0] as BW }; });
  const yTop = H.y + S(0.034);
  tube(G, prings, {
    N: 32, th0: Math.PI, cap1: S(0.004),
    bulge: (r, _i, cx, sz) => {
      const y = (r.c.y - H.y) / K, zl = sz;          // zl: -1 pinky side .. +1 thumb side
      let m = 1;
      const palm = Math.max(0, -cx);
      // thenar (thumb side) and hypothenar pads, the hollow between
      m += palm * (0.26 * gs(zl - 0.7, 0.45) * gs(y + 0.028, 0.028) + 0.12 * gs(zl + 0.6, 0.35) * gs(y + 0.04, 0.03) - 0.06 * gs(zl, 0.35) * gs(y + 0.045, 0.02));
      m += 0.08 * gs(zl - 0.95, 0.3) * gs(cx, 0.6) * gs(y + 0.025, 0.03);
      // the fleshy ridge under the knuckles
      m += palm * palm * 0.07 * gs(y + 0.074, 0.008);
      // tendons on the back of the hand
      const back = Math.pow(Math.max(0, cx), 2);
      for (let f = 0; f < 4; f++) m += back * 0.025 * gs(zl * 0.036 - fz[f] / K * (0.4 + 0.6 * sm(-y / 0.07)), 0.0025) * sm((-y + 0.005) / 0.03) * (1 - sm((-y - 0.07) / 0.01));
      // the wrist: the two forearm bones make it wider than thick, rounder near the cuff
      return m;
    },
    shift: (r, i, p) => {
      // the distal end follows the knuckle arc
      if (i >= 8) { const z = p.z - H.z; const k = sm((i - 7) / 2); p.y += (kyAt(z) - kMean) * k; }
      void r;
    },
    bones: (r, i, cx, sz, p) => {
      const y = (r.c.y - H.y) / K;
      // the wrist bends partly with the forearm
      if (y > 0.002) { const k = sm((y - 0.002) / 0.03) * 0.7; return [bh, 1 - k, bt, k]; }
      // the knuckle edge follows its finger a little
      if (i >= 8) {
        const z = p.z - H.z;
        let best = 0, bd = 1e9;
        for (let f = 0; f < 4; f++) { const dd = Math.abs(z - fz[f]); if (dd < bd) { bd = dd; best = f; } }
        const k = 0.42 * sm((i - 7.5) / 3) * gs(bd, S(0.011)) * (0.5 + 0.5 * Math.max(0, cx));
        return [bh, 1 - k, fb[best], k];
      }
      void sz;
      return [bh, 1, bh, 0];
    },
    color: (r, _i, cx, sz) => {
      const y = (r.c.y - H.y) / K;
      return tone(cx, gs(y + 0.08, 0.008) * 0.6 * (0.6 + 0.4 * Math.abs(Math.cos(sz * 6))), 0);
    },
    det: (r, _i, cx, _sz, p) => [Math.max(0, yTop - r.c.y), cx, (p.z - H.z) / K, (p.y - H.y) / K],
    crease: () => [0, 2],
  });

  // ---------------------------------------------------------------- thumb
  {
    // along the rig's own thumb bones (the reference direction, or a scanned hand's)
    const T = rest('th3L').sub(rest('th1L')).normalize();
    const TX = new THREE.Vector3(1, 0, 0).addScaledVector(T, -T.x).normalize();       // the nail side
    const TZ = new THREE.Vector3().crossVectors(T, TX).normalize();
    const t1 = rest('th1L');
    const L0 = rest('th2L').distanceTo(rest('th1L')), L1 = rest('th3L').distanceTo(rest('th2L')), L2 = S(THUMB.len[2]);
    const w = S(THUMB.w), t = S(THUMB.t);
    const b0 = bi('handL'), b1 = bi('th1L'), b2 = bi('th2L'), b3 = bi('th3L');
    const bonesAt = (s: number): BW => {
      if (s < L0 * 0.75) { const k = 0.3 + 0.7 * sm(s / (L0 * 0.7)); return [b0, 1 - k, b1, k]; }
      if (s < L0 + L1 * 0.5) { const k = sm((s - L0 + 0.005) / 0.01); return [b1, 1 - k, b2, k]; }
      const k = sm((s - L0 - L1 + 0.004) / 0.008); return [b2, 1 - k, b3, k];
    };
    const sizeAt = (s: number): [number, number] => {
      let a: number, b: number;
      if (s < L0) { const u = Math.max(0, s / L0); a = t * (1.38 - 0.3 * u); b = w * (1.3 - 0.22 * u); }
      else if (s < L0 + L1) { const u = (s - L0) / L1; a = t * (1.04 - 0.08 * u); b = w * (1.02 - 0.06 * u); }
      else { const u = Math.min(1, (s - L0 - L1) / L2); a = t * (0.96 - 0.08 * u); b = w * (1.0 - 0.07 * u); }
      const kn = gs(s - L0, 0.005) * 0.08 + gs(s - L0 - L1, 0.004) * 0.06;
      return [a * (1 + kn) + inflate, b * (1 + kn) + inflate];
    };
    const send = L0 + L1 + L2;
    const ss = [-0.008, 0, L0 * 0.3, L0 * 0.6, L0 - 0.005, L0, L0 + 0.005, L0 + L1 * 0.5, L0 + L1 - 0.004, L0 + L1, L0 + L1 + 0.004, L0 + L1 + L2 * 0.4, L0 + L1 + L2 * 0.75, send - 0.001];
    const palmC = H.clone().add(new THREE.Vector3(S(-0.002), S(-0.03), S(0.008)));
    const rings: Ring[] = ss.map((s) => {
      const [a, b] = sizeAt(s);
      const c = t1.clone().addScaledVector(T, s);
      const sink = 0.38 * (1 - sm(s / (L0 * 0.8)));
      c.lerp(palmC, sink);
      return { c, X: TX, Z: TZ, a, b, p: s > L0 + L1 ? 2.25 : 2.05, s, bw: bonesAt(s) };
    });
    const [ae, be] = sizeAt(send);
    const rr = (ae + be) / 2;
    for (const [f, k] of TIP) {
      const s = send + rr * f;
      rings.push({ c: t1.clone().addScaledVector(T, s).addScaledVector(TX, -ae * 0.15 * f), X: TX, Z: TZ, a: ae * k, b: be * k, p: 2.1, s, bw: bonesAt(send) });
    }
    const n0 = L0 + L1 + L2 * 0.25, n1 = send + rr * 0.55;
    tube(G, rings, {
      N: 16, th0: Math.PI / 2, cap0: true, cap1: rr * 0.06,
      bulge: (r, _i, cx) => {
        const s = r.s, pc = Math.pow(Math.max(0, -cx), 2);
        return 1 + 0.07 * Math.pow(Math.max(0, cx), 3) * gs(s - L0, 0.005) + pc * (0.1 * gs(s - L0 - L1 * 0.5, L1 * 0.3) + 0.15 * gs(s - L0 - L1 - L2 * 0.7, L2 * 0.35)) - pc * 0.05 * gs(s - L0 - L1, 0.0018);
      },
      color: (r, _i, cx) => {
        const s = r.s;
        // the back of the thumb faces out of the palm: shade it by the palm normal as well
        return tone(cx * 0.7 - 0.2 * Math.max(0, -cx), gs(s - L0, 0.005) * 0.7 + gs(s - L0 - L1, 0.004) * 0.6, sm((s - (L0 + L1 + L2 * 0.4)) / (L2 * 0.6)));
      },
      det: (r, _i, cx, _sz, _p, th) => {
        const s = r.s;
        const nu = (th - Math.PI * 2) / 0.98;
        const nv = !h.glove && s > L0 + L1 - 0.006 ? Math.max(-0.9, (s - n0) / (n1 - n0)) : -1;
        return [Math.max(0, s + 0.008), cx, nu, nv];
      },
      crease: (r) => {
        const s = r.s;
        const a = s - L0, b = s - L0 - L1;
        return Math.abs(a) < Math.abs(b) ? [a, 0.7] : [b, 1];
      },
    });
  }

  // ---------------------------------------------------------------- the glove's gauntlet cuff
  if (h.glove) {
    const cuffSt = [[-0.004, 0.0158, 0.0262], [0.012, 0.018, 0.027], [0.03, 0.0205, 0.0288], [0.05, 0.0222, 0.0302], [0.062, 0.0228, 0.0308], [0.064, 0.0205, 0.0286], [0.05, 0.0198, 0.028]];
    const rings: Ring[] = cuffSt.map(([y, hx, hz], i) => ({ c: H.clone().add(new THREE.Vector3(0, S(y), S(0.001))), X, Z, a: S(hx), b: S(hz), p: 2.2, s: i * 0.01, bw: [bh, 1, bh, 0] as BW }));
    const cuffC = LIN(base, 0.78, 0.72, 0.66);
    tube(G, rings, {
      N: 28, th0: Math.PI,
      bones: (r) => { const y = (r.c.y - H.y) / K; const k = sm((y + 0.004) / 0.04) * 0.85; return [bh, 1 - k, bt, k]; },
      bulge: (r, i, cx, sz) => 1 + (i >= 1 && i <= 3 ? 0.03 * Math.sin(sz * 9 + cx * 3 + i) : 0),
      color: (_r, i) => (i >= 5 ? LIN(cuffC, 0.55, 0.55, 0.55) : cuffC.clone()),
      det: (r, _i, cx) => [r.s, cx * 0.3 + 0.5, 9, -1],
      crease: () => [0.01, 0],
    });
  }

  // ---------------------------------------------------------------- the right hand mirrors the left
  G.mirror(h.mirror);
  return G.geometry();
}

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
