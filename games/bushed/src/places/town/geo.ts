// A small mesh writer for the town: triangles accumulate per material (UVs in metres), each building writes in its
// own local frame through a matrix, and everything static merges into one mesh per material at the end.
import * as THREE from 'three';
import { townMat } from './mats';

const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _d = new THREE.Vector3();
const _n = new THREE.Vector3(), _e1 = new THREE.Vector3(), _e2 = new THREE.Vector3();
const _nm = new THREE.Matrix3();

interface Buf { p: number[]; n: number[]; uv: number[] }

export class TMesh {
  private bufs = new Map<string, Buf>();
  /** the current local frame (building space -> world) */
  m = new THREE.Matrix4();
  /** extra materials (canvas signs) by key */
  readonly extra = new Map<string, THREE.Material>();

  private buf(mat: string): Buf {
    let b = this.bufs.get(mat);
    if (!b) this.bufs.set(mat, (b = { p: [], n: [], uv: [] }));
    return b;
  }

  /** a triangle in local space with uvs */
  tri(mat: string, a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, ua: [number, number], ub: [number, number], uc: [number, number]): void {
    const B = this.buf(mat);
    _a.copy(a).applyMatrix4(this.m); _b.copy(b).applyMatrix4(this.m); _c.copy(c).applyMatrix4(this.m);
    _n.crossVectors(_e1.subVectors(_b, _a), _e2.subVectors(_c, _a)).normalize();
    B.p.push(_a.x, _a.y, _a.z, _b.x, _b.y, _b.z, _c.x, _c.y, _c.z);
    for (let i = 0; i < 3; i++) B.n.push(_n.x, _n.y, _n.z);
    B.uv.push(ua[0], ua[1], ub[0], ub[1], uc[0], uc[1]);
  }

  /**
   * a planar quad a-b-c-d (counter-clockwise seen from the front); UVs in metres: u along a->b, v along a->d,
   * offset by uv0 (or explicit 0..1 uvs when `unit` is set)
   */
  quad(mat: string, a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, d: THREE.Vector3, uv0: [number, number] = [0, 0], unit = false): void {
    let u1: number, v1: number;
    if (unit) { u1 = 1; v1 = 1; uv0 = [0, 0]; } else { u1 = a.distanceTo(b); v1 = a.distanceTo(d); }
    const A: [number, number] = [uv0[0], uv0[1]], Bu: [number, number] = [uv0[0] + u1, uv0[1]];
    const C: [number, number] = [uv0[0] + u1, uv0[1] + v1], D: [number, number] = [uv0[0], uv0[1] + v1];
    this.tri(mat, a, b, c, A, Bu, C);
    this.tri(mat, a, c, d, A, C, D);
  }

  /** a quad turned to face `n` (local space) whichever way its corners were listed */
  quadN(mat: string, a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, d: THREE.Vector3, n: THREE.Vector3, uv0: [number, number] = [0, 0]): void {
    _e1.subVectors(b, a); _e2.subVectors(c, a);
    if (_n.crossVectors(_e1, _e2).dot(n) >= 0) this.quad(mat, a, b, c, d, uv0);
    else this.quad(mat, b, a, d, c, uv0);
  }

  /** an axis-aligned box in local space (centre, size), all six faces (or a subset), uv in metres */
  box(mat: string, cx: number, cy: number, cz: number, sx: number, sy: number, sz: number, o: { skip?: string; top?: string } = {}): void {
    const x0 = cx - sx / 2, x1 = cx + sx / 2, y0 = cy - sy / 2, y1 = cy + sy / 2, z0 = cz - sz / 2, z1 = cz + sz / 2;
    const s = o.skip ?? '';
    const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
    if (!s.includes('f')) this.quad(mat, V(x0, y0, z1), V(x1, y0, z1), V(x1, y1, z1), V(x0, y1, z1), [x0, y0]);
    if (!s.includes('k')) this.quad(mat, V(x1, y0, z0), V(x0, y0, z0), V(x0, y1, z0), V(x1, y1, z0), [-x1, y0]);
    if (!s.includes('r')) this.quad(mat, V(x1, y0, z1), V(x1, y0, z0), V(x1, y1, z0), V(x1, y1, z1), [-z1, y0]);
    if (!s.includes('l')) this.quad(mat, V(x0, y0, z0), V(x0, y0, z1), V(x0, y1, z1), V(x0, y1, z0), [z0, y0]);
    if (!s.includes('t')) this.quad(o.top ?? mat, V(x0, y1, z1), V(x1, y1, z1), V(x1, y1, z0), V(x0, y1, z0), [x0, -z1]);
    if (!s.includes('b')) this.quad(mat, V(x0, y0, z0), V(x1, y0, z0), V(x1, y0, z1), V(x0, y0, z1), [x0, z0]);
  }

  /** a wall in the local XY plane at z, facing +z (or -z when back), from x0..x1, y0..y1, minus rectangular holes */
  wall(mat: string, x0: number, x1: number, y0: number, y1: number, z: number, holes: [number, number, number, number][] = [], back = false): void {
    for (const [a0, a1, b0, b1] of rectsMinus(x0, x1, y0, y1, holes)) {
      const V = (x: number, y: number) => new THREE.Vector3(x, y, z);
      if (!back) this.quad(mat, V(a0, b0), V(a1, b0), V(a1, b1), V(a0, b1), [a0, b0]);
      else this.quad(mat, V(a1, b0), V(a0, b0), V(a0, b1), V(a1, b1), [-a1, b0]);
    }
  }

  /** a tube along points (wires, rails), radius r, `seg` sides */
  tube(mat: string, pts: THREE.Vector3[], r: number, seg = 5): void {
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i], b = pts[i + 1];
      const dir = _d.subVectors(b, a).normalize().clone();
      const up = Math.abs(dir.y) > 0.9 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0);
      const s1 = new THREE.Vector3().crossVectors(dir, up).normalize(), s2 = new THREE.Vector3().crossVectors(s1, dir);
      for (let k = 0; k < seg; k++) {
        const t0 = (k / seg) * Math.PI * 2, t1 = ((k + 1) / seg) * Math.PI * 2;
        const o0 = s1.clone().multiplyScalar(Math.cos(t0) * r).addScaledVector(s2, Math.sin(t0) * r);
        const o1 = s1.clone().multiplyScalar(Math.cos(t1) * r).addScaledVector(s2, Math.sin(t1) * r);
        this.quad(mat, a.clone().add(o0), a.clone().add(o1), b.clone().add(o1), b.clone().add(o0), [0, 0], true);
      }
    }
  }

  /** a quad with explicit uvs, turned to face up (+y) whatever order the corners came in */
  quadUp(mat: string, a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, d: THREE.Vector3, ua: [number, number], ub: [number, number], uc: [number, number], ud: [number, number]): void {
    const ny = (b.z - a.z) * (c.x - a.x) - (b.x - a.x) * (c.z - a.z);
    if (ny >= 0) { this.tri(mat, a, b, c, ua, ub, uc); this.tri(mat, a, c, d, ua, uc, ud); }
    else { this.tri(mat, a, c, b, ua, uc, ub); this.tri(mat, a, d, c, ua, ud, uc); }
  }

  /** a flat ground polygon (world xz, convex) at h(x,z) + lift, uv = world metres */
  groundPoly(mat: string, pts: [number, number][], h: (x: number, z: number) => number, lift = 0.03): void {
    const save = this.m.clone();
    this.m.identity();
    const P = pts.map(([x, z]) => new THREE.Vector3(x, h(x, z) + lift, z));
    const U = (v: THREE.Vector3): [number, number] => [v.x, -v.z];
    for (let i = 1; i < P.length - 1; i++) this.quadUp(mat, P[0], P[i], P[i + 1], P[i + 1], U(P[0]), U(P[i]), U(P[i + 1]), U(P[i + 1]));
    this.m.copy(save);
  }

  /** a ground ribbon along a polyline (world xz) between lateral offsets w0 and w1 (+ = left of travel), following
   *  the ground; u across, v along (m) */
  ribbon(mat: string, line: [number, number][], w0: number, w1: number, h: (x: number, z: number) => number, lift = 0.03): void {
    const save = this.m.clone();
    this.m.identity();
    let acc = 0;
    const rows: { l: THREE.Vector3; r: THREE.Vector3; v: number }[] = [];
    for (let i = 0; i < line.length; i++) {
      const p = line[i], q = line[Math.min(line.length - 1, i + 1)], o = line[Math.max(0, i - 1)];
      const dx = q[0] - o[0], dz = q[1] - o[1], l = Math.hypot(dx, dz) || 1;
      const nx = dz / l, nz = -dx / l;   // left of travel (x east, z south: travelling +z, left is +x)
      if (i > 0) acc += Math.hypot(p[0] - line[i - 1][0], p[1] - line[i - 1][1]);
      const L = [p[0] + nx * w0, p[1] + nz * w0], R = [p[0] + nx * w1, p[1] + nz * w1];
      rows.push({ l: new THREE.Vector3(L[0], h(L[0], L[1]) + lift, L[1]), r: new THREE.Vector3(R[0], h(R[0], R[1]) + lift, R[1]), v: acc });
    }
    const wl = Math.abs(w1 - w0);
    for (let i = 0; i < rows.length - 1; i++) {
      const a = rows[i], b = rows[i + 1];
      this.quadUp(mat, a.l, a.r, b.r, b.l, [0, a.v], [wl, a.v], [wl, b.v], [0, b.v]);
    }
    this.m.copy(save);
  }

  /** one mesh per material */
  build(o: { cast?: boolean; noCast?: string[]; name?: string } = {}): THREE.Group {
    const g = new THREE.Group();
    g.name = o.name ?? 'town_static';
    for (const [mat, B] of this.bufs) {
      if (!B.p.length) continue;
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(B.p, 3));
      geo.setAttribute('normal', new THREE.Float32BufferAttribute(B.n, 3));
      geo.setAttribute('uv', new THREE.Float32BufferAttribute(B.uv, 2));
      geo.computeBoundingSphere();
      const material = this.extra.get(mat) ?? townMat(mat);
      const mesh = new THREE.Mesh(geo, material);
      mesh.name = `town_${mat}`;
      mesh.castShadow = (o.cast ?? true) && !(o.noCast ?? []).includes(mat);
      mesh.receiveShadow = true;
      g.add(mesh);
    }
    void _nm;
    return g;
  }
}

/** rectangles covering [x0,x1]x[y0,y1] minus holes (each hole [x0,x1,y0,y1]) */
export function rectsMinus(x0: number, x1: number, y0: number, y1: number, holes: [number, number, number, number][]): [number, number, number, number][] {
  const xs = [x0, x1], ys = [y0, y1];
  for (const h of holes) { xs.push(h[0], h[1]); ys.push(h[2], h[3]); }
  const X = [...new Set(xs.map((v) => Math.min(x1, Math.max(x0, v))))].sort((a, b) => a - b);
  const Y = [...new Set(ys.map((v) => Math.min(y1, Math.max(y0, v))))].sort((a, b) => a - b);
  const out: [number, number, number, number][] = [];
  for (let j = 0; j < Y.length - 1; j++) {
    // merge runs along x for each band
    let run: [number, number] | null = null;
    for (let i = 0; i < X.length - 1; i++) {
      const cx = (X[i] + X[i + 1]) / 2, cy = (Y[j] + Y[j + 1]) / 2;
      const inHole = holes.some((h) => cx > h[0] && cx < h[1] && cy > h[2] && cy < h[3]);
      if (!inHole) { if (run) run[1] = X[i + 1]; else run = [X[i], X[i + 1]]; }
      else if (run) { out.push([run[0], run[1], Y[j], Y[j + 1]]); run = null; }
    }
    if (run) out.push([run[0], run[1], Y[j], Y[j + 1]]);
  }
  return out;
}
