// Two small mesh helpers from the round-6 procedural cabin, still used by src/places/dressing.ts (the old cabin
// dressing, no longer built since the round-7 cabin is modelled in Blender: tools/blender/cabin/).
import * as THREE from 'three';
import { Mesher, Rand, tf, boxAt, log } from '../kit';

/** a lumpy fieldstone (jittered icosahedron) */
export function rock(ms: Mesher, rnd: Rand, x: number, y: number, z: number, sx: number, sy: number, sz: number, mat = 'stone'): void {
  const g = new THREE.IcosahedronGeometry(1, 1);
  const p = g.attributes.position as THREE.BufferAttribute;
  const seen = new Map<string, number>();
  for (let i = 0; i < p.count; i++) {
    const key = `${p.getX(i).toFixed(3)},${p.getY(i).toFixed(3)},${p.getZ(i).toFixed(3)}`;
    let k = seen.get(key);
    if (k == null) { k = rnd.range(0.82, 1.12); seen.set(key, k); }
    let yy = p.getY(i) * k;
    if (yy < -0.3) yy = -0.3 - (yy + 0.3) * 0.2;
    p.setXYZ(i, p.getX(i) * k, yy, p.getZ(i) * k);
  }
  g.computeVertexNormals();
  const uv = g.attributes.uv as THREE.BufferAttribute;
  const o = rnd.range(0, 2);
  for (let i = 0; i < uv.count; i++) uv.setXY(i, p.getX(i) * sx + p.getZ(i) * sz + o, p.getY(i) * sy + o);
  ms.geom(mat, g, tf(x, y + sy * 0.3, z, rnd.range(0, 6.28), 0, 0).multiply(new THREE.Matrix4().makeScale(sx / 2, sy / 2, sz / 2)));
  g.dispose();
}

/** a half log (flat face up) along +X, top at height y */
export function halfLog(ms: Mesher, rnd: Rand, len: number, r: number, y: number, seed: number, mat = 'planks_grey'): void {
  ms.pushT(0, y - 0.01, 0);
  log(ms, len, r, { seed, seg: 8, ring: 0.8, capA: 3, capB: 3, matFor: (_x, n) => (n.y > 0.2 ? mat : 'log_ext') });
  ms.pop();
  boxAt(ms, mat, len / 2, y + 0.0, 0, len, 0.02, r * 1.9, 0, { grain: 'x', uv: [rnd.range(0, 2), rnd.range(0, 2)], faces: { ny: null } });
}
