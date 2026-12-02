// The photo-textured hand: "Male Hand" by Lassi Kaukonen (sketchfab.com/3d-models/male-hand-26b30d91fa114254a8defeca49042434,
// CC-BY 4.0), a sculpted hand with a projected photographic skin texture (a weathered 40-something man's hand: hair,
// veins, creases, nails). It was fitted offline (scratchpad r7-hands/bl/fit_hand.py, Blender): turned into the rig's
// rest frame for a LEFT hand (wrist at the origin, fingers -y, palm -x, thumb +z), scaled to an 18.8 cm hand, its
// finger and thumb joints measured from the finger centrelines, and skinned to the rig's bone names with Blender's
// bone-heat weights. ./handscan.json holds the result (positions, normals, UVs, skin, joints).
//
// fitDims() moves the first-person rig's finger and thumb joints (and the hand scale) onto the scan's joints, so the
// mesh bends exactly where its knuckles are; scanGeometry() builds both hands (the right one mirrored) for the rig's
// bone list; the skin material is ./skin.ts scanSkinMaterial (the photo, a normal map derived from it, wrapped
// subsurface-like diffuse).
import * as THREE from 'three';
import type { Dims } from '../../humans/rig';
import SCAN from './handscan.json';

interface ScanData { pos: number[]; nrm: number[]; uv: number[]; idx: number[]; bones: string[]; si: number[]; sw: number[]; joints: Record<string, number[]> }
const D = SCAN as unknown as ScanData;

/** scanned joint (left hand, relative to the wrist) */
const J = (n: string) => new THREE.Vector3(...(D.joints[n] as [number, number, number]));

/** the scanned thumb's rest direction (left hand) */
export function scanThumbDir(): THREE.Vector3 { return J('th3').sub(J('th1')).normalize(); }

/** palm-centre socket (left hand, wrist-relative): inside a closed fist, under the middle finger's first phalanx */
export function scanFist(): THREE.Vector3 {
  const md = J('md1'), ix = J('ix1'), pk = J('pk1');
  return new THREE.Vector3(md.x - 0.032, md.y + 0.02, (ix.z + pk.z) / 2 + 0.004);
}

/** put the rig's finger / thumb joints where the scan's are (both sides) and size the hand like the scan */
export function fitDims(d: Dims): void {
  // the reference hand (wrist to middle fingertip) is ~0.169 hand units long; the scan is 0.188 m
  d.hand = 0.188 / 0.169;
  for (const [sd, k] of [['L', 1], ['R', -1]] as const) {
    const h = d.rest['hand' + sd];
    for (const f of ['ix', 'md', 'rg', 'pk', 'th']) for (const j of [1, 2, 3]) {
      const p = J(f + j);
      d.rest[f + j + sd] = [h[0] + k * p.x, h[1] + p.y, h[2] + p.z];
    }
    for (const f of ['ix', 'md', 'rg', 'pk', 'th']) {
      const r1 = d.rest[f + '1' + sd], r2 = d.rest[f + '2' + sd], r3 = d.rest[f + '3' + sd];
      d.off[f + '1' + sd] = [r1[0] - h[0], r1[1] - h[1], r1[2] - h[2]];
      d.off[f + '2' + sd] = [r2[0] - r1[0], r2[1] - r1[1], r2[2] - r1[2]];
      d.off[f + '3' + sd] = [r3[0] - r2[0], r3[1] - r2[1], r3[2] - r2[2]];
    }
  }
}

/** both hands for a rig: the scan placed on each wrist, the right one mirrored; bone indices from the rig's list */
/** inflate: push the skin out along its normals (m), for the work glove made from the same hand */
export function scanGeometry(d: Dims, bi: (name: string) => number, inflate = 0): THREE.BufferGeometry {
  const n = D.pos.length / 3;
  const pos = new Float32Array(n * 6), nrm = new Float32Array(n * 6), uv = new Float32Array(n * 4);
  const si = new Uint16Array(n * 8), sw = new Float32Array(n * 8);
  const idxL = D.bones.map((b) => bi(b));
  const idxR = D.bones.map((b) => bi(b.replace(/L$/, 'R')));
  const hl = d.rest.handL, hr = d.rest.handR;
  for (let i = 0; i < n; i++) {
    const x = D.pos[i * 3] + D.nrm[i * 3] * inflate, y = D.pos[i * 3 + 1] + D.nrm[i * 3 + 1] * inflate, z = D.pos[i * 3 + 2] + D.nrm[i * 3 + 2] * inflate;
    pos.set([hl[0] + x, hl[1] + y, hl[2] + z], i * 3);
    pos.set([hr[0] - x, hr[1] + y, hr[2] + z], (n + i) * 3);
    nrm.set([D.nrm[i * 3], D.nrm[i * 3 + 1], D.nrm[i * 3 + 2]], i * 3);
    nrm.set([-D.nrm[i * 3], D.nrm[i * 3 + 1], D.nrm[i * 3 + 2]], (n + i) * 3);
    uv.set([D.uv[i * 2], D.uv[i * 2 + 1]], i * 2);
    uv.set([D.uv[i * 2], D.uv[i * 2 + 1]], (n + i) * 2);
    let tot = 0;
    for (let k = 0; k < 4; k++) tot += D.sw[i * 4 + k];
    // the wrist: bone heat leaves a short hand / forearm seam that pinches when the wrist bends and twists; spread
    // the share those two bones have over 7 cm (fingers and thumb keep theirs)
    const ws = [0, 0, 0, 0];
    let hf = 0;
    for (let k = 0; k < 4; k++) { ws[k] = D.sw[i * 4 + k] / (tot || 1); const bn = D.bones[D.si[i * 4 + k]]; if (ws[k] > 0 && (bn === 'handL' || bn === 'ftwL')) hf += ws[k]; }
    const kHand = 1 - THREE.MathUtils.smoothstep(y, -0.03, 0.04);
    const bones = [D.si[i * 4], D.si[i * 4 + 1], D.si[i * 4 + 2], D.si[i * 4 + 3]];
    if (hf > 0.01) {
      let slot = 0;
      const out: [number, number][] = [];
      for (let k = 0; k < 4; k++) { const bn = D.bones[bones[k]]; if (ws[k] > 0 && bn !== 'handL' && bn !== 'ftwL') out.push([bones[k], ws[k]]); }
      out.push([D.bones.indexOf('handL'), hf * kHand], [D.bones.indexOf('ftwL'), hf * (1 - kHand)]);
      out.sort((p, q) => q[1] - p[1]);
      for (slot = 0; slot < 4; slot++) { bones[slot] = out[slot]?.[0] ?? 0; ws[slot] = out[slot]?.[1] ?? 0; }
    }
    let t2 = ws[0] + ws[1] + ws[2] + ws[3] || 1;
    for (let k = 0; k < 4; k++) {
      const w = ws[k] / t2, b = bones[k];
      si[i * 4 + k] = w > 0 ? idxL[b] : 0; sw[i * 4 + k] = w;
      si[(n + i) * 4 + k] = w > 0 ? idxR[b] : 0; sw[(n + i) * 4 + k] = w;
    }
    t2 = 0;
  }
  const t = D.idx.length, idx = new Uint32Array(t * 2);
  for (let i = 0; i < t; i += 3) {
    idx[i] = D.idx[i]; idx[i + 1] = D.idx[i + 1]; idx[i + 2] = D.idx[i + 2];
    // mirrored: winding reversed
    idx[t + i] = D.idx[i] + n; idx[t + i + 1] = D.idx[i + 2] + n; idx[t + i + 2] = D.idx[i + 1] + n;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nrm, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4));
  g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  // (no tangents: the normal map is applied with screen-space derivatives, which also handles the mirrored hand)
  g.computeBoundingSphere();
  return g;
}
