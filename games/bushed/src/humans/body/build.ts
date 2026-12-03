// r7-faces pass 2: a real body for a person. The MakeHuman CC0 body below the neck (~4.5k triangles), shaped per
// person from sparse shape deltas (sex, age, weight, muscle, belly), straightened out of its A-pose into the Gacha
// Garage skeleton's rest pose (arms down, legs straight, fingers relaxed) by retargeting MakeHuman's own skinning
// weights onto GG's bones, then dressed: each triangle takes the outermost garment that covers it (shirt, undershirt
// at the open collar, jacket, trousers, boots, gloves, bare skin), pushed out by that garment's thickness, with a
// rim wherever one layer ends on another (cuffs, hems, boot tops) and real geometry for collars, belts, suspenders
// and aprons. Fabrics are photo scans tinted with the look's colours, or the look's plaid.
//
//   const fit = prepareBody(data, look, spec);              // before the Human: proportions come from the body
//   const human = new Human(spec, { noHead: true, noBody: true, adjust: fit.adjust });
//   buildBody(human, fit);                                  // a SkinnedMesh on the human's own skeleton
import * as THREE from 'three';
import type { Human } from '../gg/Human';
import type { Props, Spec, RGB } from '../gg/types';
import type { HumanLook } from '../looks';
import { BONE_INDEX } from '../gg/body';
import type { BodyData } from './data';
import { clothMat, TILE, type Fabric } from './cloth';
import { crunchTexture } from '../../gfx/crunch';

const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const DOWN = V(0, -1, 0);

export interface BodyFit {
  d: BodyData; rows: Float32Array; s: number; zc: number; g0: number; dy: number;
  /** landmarks after the uniform scale (feet on y = 0, shoulders on z = 0), metres */
  lm: Record<string, THREE.Vector3>;
  /** patch GG's proportions to this body (called by the Human before its skeleton is made) */
  adjust(P: Props): void;
}

/** the person's MakeHuman shape and the proportions GG's skeleton should take from it */
export function prepareBody(d: BodyData, L: HumanLook, spec: Spec): BodyFit {
  const b = L.build, kid = b.s < 0.82, fem = clamp(b.fem, 0, 1), age = kid ? 0 : clamp(L.age, 0, 1);
  const w: Record<string, number> = {};
  const add = (k: string, v: number) => { if (Math.abs(v) > 1e-3) w[k] = (w[k] || 0) + v; };
  const old = kid ? 0 : clamp((age - 0.08) / 0.95, 0, 1) ** 1.15;
  for (const [sx, k] of [['m', 1 - fem], ['f', fem]] as [string, number][]) {
    if (kid) { add(sx + '_child', k * 0.85); add(sx + '_young', k * 0.15); }
    else { add(sx + '_young', k * (1 - old * 0.85)); add(sx + '_old', k * old * 0.85); }
  }
  const heavy = clamp((b.mass - 1.0) * 2.6 + b.belly * 0.3, 0, 1.3);
  add(fem > 0.5 ? 'fatF' : 'fat', heavy);
  add('thin', clamp((0.95 - b.mass) * 3, 0, 1) * 0.6);
  add('muscle', clamp((b.chest || 0) * 0.7 + (b.shoulders - 1) * 4, 0, 1));
  add('belly', clamp(b.belly * 0.85, 0, 1));
  add('wide+', clamp((b.bw - 1) * 3, 0, 0.8));
  add('vshape', clamp((b.shoulders - 1) * 6 + (b.chest || 0) * 0.4, 0, 0.8) * (1 - fem));
  add('chest+', clamp(b.chest || 0, 0, 1) * 0.4);
  const rows = new Float32Array(d.arr('neutral') as Float32Array);
  for (const [k, wt] of Object.entries(w)) {
    const dd = d.deltas.get(k);
    if (!dd) continue;
    for (let n = 0; n < dd.i.length; n++) { const r = dd.i[n] * 3, q = n * 3; rows[r] += dd.v[q] * wt; rows[r + 1] += dd.v[q + 1] * wt; rows[r + 2] += dd.v[q + 2] * wt; }
  }
  const raw = (n: string) => { const r = d.lm[n] * 3; return V(rows[r], rows[r + 1], rows[r + 2]); };
  const g0 = raw('ground').y, s = spec.H / (raw('crown').y - g0);
  const zc = (raw('shoulderL').z + raw('shoulderR').z) / 2;
  const lm: Record<string, THREE.Vector3> = {};
  for (const n of d.man.landmarks) { const p = raw(n); lm[n] = V(p.x * s, (p.y - g0) * s, (p.z - zc) * s); }
  const fit: BodyFit = {
    d, rows, s, zc, g0, dy: 0, lm,
    adjust(P: Props) {
      const H = P.H, sh = lm.shoulderL, el = lm.elbowL, ha = lm.handL, tip = lm['finger3-4L'], hip = lm['upper-legL'], kn = lm.kneeL, an = lm.ankleL;
      const Lua = sh.distanceTo(el), Lfa = el.distanceTo(ha), Lh = ha.distanceTo(tip), Lth = hip.distanceTo(kn), Lsh = kn.distanceTo(an);
      P.ankleY = an.y; P.kneeY = an.y + Lsh; P.hipY = P.kneeY + Lth; P.hipX = Math.abs(hip.x);
      const dy = fit.dy = P.hipY - hip.y;
      P.shX = Math.abs(sh.x); P.shoulderY = sh.y + dy; P.elbowY = P.shoulderY - Lua;
      P.wristY = P.elbowY - Math.sqrt(Math.max(1e-6, Lfa * Lfa - (0.004 * H) ** 2));
      P.tipY = P.wristY - Lh * 0.9;
      P.neckBase = lm.neck.y + dy + 0.012 * H;
      P.crotchY = Math.min(P.crotchY, P.hipY - 0.03 * H);
    },
  };
  return fit;
}

// retarget bone -> GG bone
function ggBone(rb: string): number {
  if (rb === 'hips' || rb === 'spine' || rb === 'chest' || rb === 'neck') return BONE_INDEX[rb];
  const s = /L\d*$/.test(rb) ? 'L' : 'R'; // r8-humans: 'foreL1' / 'foreL2' end in a digit (the left forearm went to foreR)
  if (rb.startsWith('fore')) return BONE_INDEX['fore' + s];
  if (rb.startsWith('f')) return rb.startsWith('foot') ? BONE_INDEX['foot' + s] : BONE_INDEX['hand' + s];
  return BONE_INDEX[rb.replace(/[0-9]/g, '')];
}

type Region = 'skin' | 'hand' | 'arm' | 'torso' | 'leg' | 'foot';
function regionOf(rb: string): Region {
  if (rb === 'hips' || rb === 'spine' || rb === 'chest' || rb === 'neck') return 'torso';
  if (rb.startsWith('arm') || rb.startsWith('fore')) return 'arm';
  if (rb.startsWith('hand') || /^f\d/.test(rb)) return 'hand';
  if (rb.startsWith('thigh') || rb.startsWith('shin')) return 'leg';
  return 'foot';
}

interface Layer { key: string; t: number; mat: THREE.Material; uv: 'skin' | 'cyl'; dark?: number }

export class BodyRig {
  readonly mesh: THREE.SkinnedMesh;
  readonly tris: number;
  private mats: THREE.Material[];
  constructor(mesh: THREE.SkinnedMesh, mats: THREE.Material[], private skin: THREE.MeshStandardMaterial) { this.mesh = mesh; this.mats = mats; this.tris = (mesh.geometry.attributes.position.count / 3) | 0; }
  /** the bare skin's tone (the head's skin photo got the same) */
  tint(c: THREE.Color): void { this.skin.color.copy(c); }
  dispose(): void { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); this.skin.dispose(); void this.mats; }
}

const skinTexs = new Map<string, THREE.Texture>();
function bodySkin(key: string): THREE.Texture {
  let t = skinTexs.get(key);
  if (!t) {
    t = new THREE.TextureLoader().load('assets/humans/body_' + key + '.jpg');
    t.colorSpace = THREE.SRGBColorSpace;
    crunchTexture(t);
    skinTexs.set(key, t);
  }
  return t;
}

/** dress the fitted body and skin it to the human's skeleton */
export function buildBody(human: Human, fit: BodyFit, skinKey: string, skinTint: THREE.Color): BodyRig {
  const { d, rows, s, zc, g0 } = fit;
  const P = human.P, J = human.J, spec = human.spec, H = P.H, dy = fit.dy;
  const lm = fit.lm;
  const ND = d.man.counts.verts;
  const RB = d.man.rb;
  const T0 = new THREE.Matrix4().makeTranslation(0, -g0 * s, -zc * s).multiply(new THREE.Matrix4().makeScale(s, s, s));
  // ---- transforms per retarget bone, in the uniformly scaled space (Mt) -> GG's rest pose
  const Mt: THREE.Matrix4[] = RB.map(() => new THREE.Matrix4());
  const set = (rb: string, m: THREE.Matrix4) => { const i = RB.indexOf(rb); if (i >= 0) Mt[i].copy(m); };
  const torso = new THREE.Matrix4().makeTranslation(0, dy, 0);
  for (const k of ['hips', 'spine', 'chest', 'neck']) set(k, torso);
  const limb = (pivot: THREE.Vector3, joint: number[], q: THREE.Quaternion) =>
    new THREE.Matrix4().makeTranslation(joint[0], joint[1], joint[2]).multiply(new THREE.Matrix4().makeRotationFromQuaternion(q)).multiply(new THREE.Matrix4().makeTranslation(-pivot.x, -pivot.y, -pivot.z));
  const align = (a: THREE.Vector3, b: THREE.Vector3) => new THREE.Quaternion().setFromUnitVectors(a.clone().normalize(), b.clone().normalize());
  for (const S of ['L', 'R']) {
    const sx = S === 'L' ? 1 : -1;
    const sh = lm['shoulder' + S], el = lm['elbow' + S], ha = lm['hand' + S], k3 = lm['finger3-1' + S];
    const jA = J['arm' + S], jF = J['fore' + S], jH = J['hand' + S];
    const qUA = align(el.clone().sub(sh), DOWN);
    const qFA = align(ha.clone().sub(el), V(jH[0] - jF[0], jH[1] - jF[1], jH[2] - jF[2]));
    const qHA = align(k3.clone().sub(ha), DOWN);
    // the palm toward the thigh: twist the hand about its long axis (spread down the forearm)
    const across = lm['finger2-1' + S].clone().sub(lm['finger5-1' + S]);
    const pn = k3.clone().sub(ha).cross(across).normalize().multiplyScalar(sx).applyQuaternion(qHA);
    pn.y = 0;
    let phi = 0;
    if (pn.lengthSq() > 1e-6) { pn.normalize(); const want = V(-sx, 0, 0); phi = Math.atan2(pn.clone().cross(want).dot(DOWN), pn.dot(want)); }
    const tw = (f: number) => new THREE.Quaternion().setFromAxisAngle(DOWN, phi * f);
    set('arm' + S, limb(sh, jA, qUA));
    set('fore' + S + '1', limb(el, jF, tw(0.2).multiply(qFA)));
    set('fore' + S + '2', limb(el, jF, tw(0.6).multiply(qFA)));
    const hand = limb(ha, jH, tw(1).multiply(qHA));
    set('hand' + S, hand);
    // fingers: relaxed, curled toward the palm at every knuckle
    for (let f = 1; f <= 5; f++) {
      let prev = hand;
      for (let k = 1; k <= 3; k++) {
        const piv = lm[`finger${f}-${k}${S}`].clone().applyMatrix4(prev);
        // r8-humans: a relaxed hand bends most at the knuckles and the middle joints, least at the tips (tips bent
        // more than the knuckles read as a claw), a little more toward the little finger, the fingers fanned a touch
        const RELAX = [[0.3, 0.5, 0.26], [0.36, 0.55, 0.28], [0.42, 0.58, 0.3], [0.48, 0.6, 0.32]];
        const c = f === 1 ? [0.12, 0.18, 0.15][k - 1] : RELAX[f - 2][k - 1];
        const axis = f === 1 ? V(0, 1, 0.4).normalize() : V(0, 0, 1);
        const rot = new THREE.Matrix4().makeRotationAxis(axis, -c * sx);
        if (f > 1 && k === 1) rot.premultiply(new THREE.Matrix4().makeRotationAxis(V(1, 0, 0), [-0.05, 0, 0.04, 0.09][f - 2]));
        const m = new THREE.Matrix4().makeTranslation(piv.x, piv.y, piv.z).multiply(rot).multiply(new THREE.Matrix4().makeTranslation(-piv.x, -piv.y, -piv.z)).multiply(prev);
        set(`f${f}${k}${S}`, m);
        prev = m;
      }
    }
    // legs straight down from the hip, the foot turned to face +z with its sole kept flat
    const hip = lm['upper-leg' + S], kn = lm['knee' + S], an = lm['ankle' + S];
    set('thigh' + S, limb(hip, J['thigh' + S], align(kn.clone().sub(hip), DOWN)));
    set('shin' + S, limb(kn, J['shin' + S], align(an.clone().sub(kn), DOWN)));
    const toe = lm['foot-2' + S].clone().sub(an); toe.y = 0;
    set('foot' + S, limb(an, J['foot' + S], toe.lengthSq() > 1e-8 ? align(toe, V(0, 0, 1)) : new THREE.Quaternion()));
  }
  // ---- linear blend into the rest pose
  const wi = d.arr('wi') as Uint16Array, ww = d.arr('ww') as Float32Array;
  const P0 = new Float32Array(ND * 3);
  const vr: Region[] = new Array(ND);
  const _p = V(), _q = V();
  for (let i = 0; i < ND; i++) {
    _p.set(rows[i * 3], rows[i * 3 + 1], rows[i * 3 + 2]).applyMatrix4(T0);
    let x = 0, y = 0, z = 0;
    for (let k = 0; k < 4; k++) {
      const wk = ww[i * 4 + k];
      if (wk <= 0) continue;
      _q.copy(_p).applyMatrix4(Mt[wi[i * 4 + k]]);
      x += _q.x * wk; y += _q.y * wk; z += _q.z * wk;
    }
    P0[i * 3] = x; P0[i * 3 + 1] = y; P0[i * 3 + 2] = z;
    vr[i] = regionOf(RB[wi[i * 4]]);
  }
  const tris = d.arr('tris') as Uint16Array, tuv = d.arr('uv') as Float32Array;
  const NT = tris.length / 3;
  const N0 = new Float32Array(ND * 3);
  for (let t = 0; t < NT; t++) {
    const a = tris[t * 3] * 3, b = tris[t * 3 + 1] * 3, c = tris[t * 3 + 2] * 3;
    const e1x = P0[b] - P0[a], e1y = P0[b + 1] - P0[a + 1], e1z = P0[b + 2] - P0[a + 2];
    const e2x = P0[c] - P0[a], e2y = P0[c + 1] - P0[a + 1], e2z = P0[c + 2] - P0[a + 2];
    const nx = e1y * e2z - e1z * e2y, ny = e1z * e2x - e1x * e2z, nz = e1x * e2y - e1y * e2x;
    for (const v of [a, b, c]) { N0[v] += nx; N0[v + 1] += ny; N0[v + 2] += nz; }
  }
  for (let i = 0; i < ND * 3; i += 3) { const l = Math.hypot(N0[i], N0[i + 1], N0[i + 2]) || 1; N0[i] /= l; N0[i + 1] /= l; N0[i + 2] /= l; }

  // ---- the wardrobe
  const top = spec.top, out = spec.outer || null, bot = spec.bottom, shoes = spec.shoes, gloves = spec.gloves || null;
  const tk = top.kind;
  const topFab: Fabric = tk === 'henley' || tk === 'tee' ? 'jersey' : tk === 'thermal' ? 'waffle' : tk === 'coveralls' ? 'linen' : tk === 'wool' ? 'wool' : 'poplin';
  const mTop = clothMat(topFab, top.col, top.check);
  const mUnder = clothMat('jersey', top.under || [214, 206, 190]);
  const ok = out?.kind;
  const outFab: Fabric = ok === 'cardigan' ? 'knit' : ok === 'chore' ? 'linen' : ok === 'mackinaw' ? 'wool' : 'poplin';
  const mOut = out ? clothMat(outFab, out.col, out.check) : null;
  const bk = bot.kind;
  const botFab: Fabric = bk === 'jeans' ? 'denim' : bk === 'wool' ? 'herringbone' : bk === 'canvas' || bk === 'coveralls' ? 'linen' : 'poplin';
  const mBot = bk === 'coveralls' ? mTop : clothMat(botFab, bot.col);
  const mBoot = clothMat(shoes.kind === 'oxford' ? 'hide' : 'leather', shoes.col, null, { rough: 0.6 });
  const mGlove = gloves ? clothMat(gloves.kind === 'knit' ? 'knit' : 'leather', gloves.col) : null;
  const skinTex = bodySkin(skinKey);
  const mSkin = new THREE.MeshStandardMaterial({ map: skinTex, color: skinTint, roughness: 0.62, vertexColors: true });
  mSkin.name = 'body:skin';
  const L: Record<string, Layer> = {
    skin: { key: 'skin', t: 0, mat: mSkin, uv: 'skin' },
    under: { key: 'under', t: 0.003, mat: mUnder, uv: 'cyl' },
    top: { key: 'top', t: tk === 'coveralls' ? 0.006 : tk === 'wool' ? 0.005 : tk === 'flannel' ? 0.0045 : 0.003, mat: mTop, uv: 'cyl' },
    outer: { key: 'outer', t: ok === 'parka' ? 0.028 : ok === 'quiltVest' ? 0.012 : ok === 'mackinaw' ? 0.016 : ok === 'chore' ? 0.012 : ok === 'blazeVest' ? 0.009 : 0.0085, mat: mOut ?? mTop, uv: 'cyl' },
    pants: { key: 'pants', t: bk === 'coveralls' ? 0.008 : 0.007, mat: mBot, uv: 'cyl' },
    boots: { key: 'boots', t: shoes.kind === 'oxford' ? 0.004 : 0.008, mat: mBoot, uv: 'cyl' },
    gloves: { key: 'gloves', t: gloves?.kind === 'knit' ? 0.004 : 0.003, mat: mGlove ?? mSkin, uv: 'cyl' },
  };
  const sleeveOut = !!out && ok !== 'quiltVest' && ok !== 'blazeVest';
  const waistLine = P.pelvisY + 0.022 * H;
  const shirtHem = top.tuck ? waistLine : P.hipY - 0.03 * H;
  const outerHem = !out ? 0 : ok === 'parka' ? P.hipY - 0.1 * H : ok === 'mackinaw' || ok === 'chore' ? P.hipY - 0.045 * H : ok === 'cardigan' ? P.hipY - 0.025 * H : P.hipY + 0.005 * H;
  const sleeveEnd = top.sleeve === 'rolled' ? P.elbowY - 0.045 : top.sleeve === 'short' ? P.elbowY + 0.07 : P.wristY + 0.012;
  const bootTop = P.ankleY + (shoes.kind === 'logger' ? (bot.stagged ? 0.13 : 0.05) : shoes.kind === 'hiker' ? 0.06 : shoes.kind === 'work' ? 0.05 : 0.012);
  const vDepth = tk === 'flannel' || tk === 'wool' ? 0.085 : tk === 'henley' ? 0.055 : 0.018;
  const neckTop = P.neckBase;
  const layerOf = (r: Region, x: number, y: number, z: number): string => {
    if (r === 'hand') return gloves ? 'gloves' : 'skin';
    if (r === 'foot') return 'boots';
    if (r === 'arm') {
      if (gloves && y < P.wristY + 0.03) return 'gloves';
      // a vest covers the shoulder cap down to the armhole
      if (out && !sleeveOut && y > P.shoulderY - 0.035 && y > outerHem) return 'outer';
      if (sleeveOut && y > P.wristY + 0.014) return 'outer';
      return y > sleeveEnd ? 'top' : 'skin';
    }
    if (r === 'leg') {
      if (out && (ok === 'parka' || ok === 'mackinaw' || ok === 'chore') && y > outerHem) return 'outer';
      if (!top.tuck && y > shirtHem) return 'top';
      return y > bootTop ? 'pants' : 'boots';
    }
    // torso: the open collar's V, the jacket (its open front showing the shirt), the shirt, the trousers
    const vd = neckTop - y;
    if (z > 0 && vd < vDepth && Math.abs(x) < (vDepth - vd) * 0.6 + 0.006) return top.under ? 'under' : 'skin';
    if (out && y > outerHem) {
      const open = out.open && z > 0 && Math.abs(x) < (y > P.bustY ? 0.045 + (y - P.bustY) * 0.5 : 0.045);
      if (!open) return 'outer';
    }
    return y > shirtHem ? 'top' : 'pants';
  };
  // per triangle: its layer
  const tl: Layer[] = new Array(NT);
  for (let t = 0; t < NT; t++) {
    const a = tris[t * 3], b = tris[t * 3 + 1], c = tris[t * 3 + 2];
    const cx = (P0[a * 3] + P0[b * 3] + P0[c * 3]) / 3, cy = (P0[a * 3 + 1] + P0[b * 3 + 1] + P0[c * 3 + 1]) / 3, cz = (P0[a * 3 + 2] + P0[b * 3 + 2] + P0[c * 3 + 2]) / 3;
    const rr = vr[a] === vr[b] || vr[a] === vr[c] ? vr[a] : vr[b];
    tl[t] = L[layerOf(rr, cx, cy, cz)];
  }
  // ---- the dressed surface of each layer: the body pushed out by the cloth's thickness (looser down sleeves and
  // trouser legs, a roll at a rolled cuff, a boot's toe box), then smoothed (Taubin) so cloth hides the anatomy
  const nb: number[][] = Array.from({ length: ND }, () => []);
  for (let t = 0; t < NT; t++) for (let k = 0; k < 3; k++) { const a = tris[t * 3 + k], b = tris[t * 3 + ((k + 1) % 3)]; if (!nb[a].includes(b)) nb[a].push(b); if (!nb[b].includes(a)) nb[b].push(a); }
  const extraT = (key: string, i: number) => {
    const y = P0[i * 3 + 1], r = vr[i];
    if (key === 'top' && r === 'arm') return 0.003 + (top.sleeve === 'rolled' && y < sleeveEnd + 0.045 ? 0.007 : 0);
    if (key === 'outer' && r === 'arm') return 0.004;
    if (key === 'pants' && r === 'leg') return 0.005 + 0.014 * clamp((P.kneeY + 0.12 - y) / 0.35, 0, 1);
    if (key === 'boots') return 0.004 + (y < P.ankleY ? 0.003 : 0);
    return 0;
  };
  const ITER: Record<string, number> = { skin: 0, under: 1, top: 3, outer: 3, pants: 4, boots: 6, gloves: 1 };
  const Q: Record<string, Float32Array> = {}, QN: Record<string, Float32Array> = {};
  const owners: Set<string>[] = Array.from({ length: ND }, () => new Set());
  for (let t = 0; t < NT; t++) for (let k = 0; k < 3; k++) owners[tris[t * 3 + k]].add(tl[t].key);
  for (const key of Object.keys(L)) {
    const Lk = L[key];
    const inS = new Uint8Array(ND);
    let any = false;
    for (let i = 0; i < ND; i++) if (owners[i].has(key)) { inS[i] = 1; any = true; }
    if (!any) continue;
    const q = new Float32Array(ND * 3);
    for (let i = 0; i < ND; i++) { const t = Lk.t + (inS[i] ? extraT(key, i) : 0); q[i * 3] = P0[i * 3] + N0[i * 3] * t; q[i * 3 + 1] = P0[i * 3 + 1] + N0[i * 3 + 1] * t; q[i * 3 + 2] = P0[i * 3 + 2] + N0[i * 3 + 2] * t; }
    // pinned: where the layer meets another (cuffs and hems stay where the rims are)
    const free = (i: number) => inS[i] && owners[i].size === 1;
    const tmp = new Float32Array(ND * 3);
    for (let it = 0; it < (ITER[key] ?? 0) * 2; it++) {
      // (boots: plain smoothing, it is meant to melt the toes into one toe box)
      const lam = key === 'boots' ? 0.6 : it % 2 ? -0.53 : 0.5;
      tmp.set(q);
      for (let i = 0; i < ND; i++) {
        if (!free(i) || !nb[i].length) continue;
        let x = 0, y = 0, z = 0, n = 0;
        for (const j of nb[i]) { if (!inS[j]) continue; x += tmp[j * 3]; y += tmp[j * 3 + 1]; z += tmp[j * 3 + 2]; n++; }
        if (!n) continue;
        q[i * 3] += lam * (x / n - tmp[i * 3]); q[i * 3 + 1] += lam * (y / n - tmp[i * 3 + 1]); q[i * 3 + 2] += lam * (z / n - tmp[i * 3 + 2]);
      }
    }
    if (key === 'boots') for (let i = 0; i < ND; i++) {
      if (!inS[i]) continue;
      // back out to a boot's girth after the melt
      const w0 = free(i) ? 0.007 : 0;
      q[i * 3] += N0[i * 3] * w0; q[i * 3 + 1] += N0[i * 3 + 1] * w0 * 0.5; q[i * 3 + 2] += N0[i * 3 + 2] * w0;
      // a flat sole with a welt, the toe box rounded out
      if (q[i * 3 + 1] < 0.022) {
        const ax = Math.sign(P0[i * 3]) * P.hipX, dx = q[i * 3] - ax, dz = q[i * 3 + 2] - 0.03, l = Math.hypot(dx, dz) || 1;
        q[i * 3] += (dx / l) * 0.003; q[i * 3 + 2] += (dz / l) * 0.003;
        q[i * 3 + 1] = Math.max(0, q[i * 3 + 1] - 0.004);
      }
    }
    if (key === 'boots') {
      // r8-humans: the MakeHuman sole rests ~1.2-1.6 cm over its ground landmark (the feet floated): a deeper sole takes
      // the lowest ring down to y = 0, fading out 2 cm up (monotonic, so the sole band only stretches)
      let fmin = Infinity;
      for (let i = 0; i < ND; i++) if (inS[i]) fmin = Math.min(fmin, q[i * 3 + 1]);
      if (fmin > 0 && fmin < 0.03) for (let i = 0; i < ND; i++) {
        if (!inS[i]) continue;
        const y = q[i * 3 + 1];
        if (y < fmin + 0.02) q[i * 3 + 1] = y - fmin * (1 - (y - fmin) / 0.02);
      }
    }
    // normals of the dressed surface
    const qn = new Float32Array(ND * 3);
    for (let t = 0; t < NT; t++) {
      if (tl[t].key !== key) continue;
      const a = tris[t * 3] * 3, b = tris[t * 3 + 1] * 3, c = tris[t * 3 + 2] * 3;
      const e1x = q[b] - q[a], e1y = q[b + 1] - q[a + 1], e1z = q[b + 2] - q[a + 2], e2x = q[c] - q[a], e2y = q[c + 1] - q[a + 1], e2z = q[c + 2] - q[a + 2];
      const nx = e1y * e2z - e1z * e2y, ny = e1z * e2x - e1x * e2z, nz = e1x * e2y - e1y * e2x;
      for (const v of [a, b, c]) { qn[v] += nx; qn[v + 1] += ny; qn[v + 2] += nz; }
    }
    for (let i = 0; i < ND * 3; i += 3) { const l = Math.hypot(qn[i], qn[i + 1], qn[i + 2]); if (l > 0) { qn[i] /= l; qn[i + 1] /= l; qn[i + 2] /= l; } else { qn[i] = N0[i]; qn[i + 1] = N0[i + 1]; qn[i + 2] = N0[i + 2]; } }
    Q[key] = q; QN[key] = qn;
  }
  const dp = (key: string, i: number) => V(Q[key][i * 3], Q[key][i * 3 + 1], Q[key][i * 3 + 2]);

  // ---- geometry (non-indexed: every triangle its own corners; rims where a layer ends on another)
  const groups = new Map<THREE.Material, { pos: number[]; nrm: number[]; uv: number[]; col: number[]; si: number[]; sw: number[] }>();
  const buf = (m: THREE.Material) => { let g = groups.get(m); if (!g) { g = { pos: [], nrm: [], uv: [], col: [], si: [], sw: [] }; groups.set(m, g); } return g; };
  const gw = (i: number, si: number[], sw: number[]) => {
    const acc = new Map<number, number>();
    for (let k = 0; k < 4; k++) { const wk = ww[i * 4 + k]; if (wk > 0) { const gb = ggBone(RB[wi[i * 4 + k]]); acc.set(gb, (acc.get(gb) || 0) + wk); } }
    const e = [...acc.entries()].sort((a, b) => b[1] - a[1]).slice(0, 4);
    const tot = e.reduce((a, x) => a + x[1], 0) || 1;
    for (let k = 0; k < 4; k++) { si.push(e[k]?.[0] ?? 0); sw.push(e[k] ? e[k][1] / tot : 0); }
  };
  const axisOf = (r: Region, x: number): [number, number, number] => {
    // cylinder axes (x, z) and a reference radius for the cloth UVs
    if (r === 'arm' || r === 'hand') return [Math.sign(x) * P.shX, 0, 0.045];
    if (r === 'leg' || r === 'foot') return [Math.sign(x) * P.hipX, 0, 0.07];
    return [0, 0, 0.16];
  };
  const corner = (g: ReturnType<typeof buf>, i: number, _t: number, lay: Layer, uvx: number, uvy: number, shade: number) => {
    const n0 = i * 3, q = Q[lay.key], qn = QN[lay.key];
    const x = q[n0], y = q[n0 + 1], z = q[n0 + 2];
    g.pos.push(x, y, z); g.nrm.push(qn[n0], qn[n0 + 1], qn[n0 + 2]); g.uv.push(uvx, uvy);
    const sole = lay.key === 'boots' && y < 0.013 ? 0.3 : 1;
    g.col.push(shade * sole, shade * sole, shade * sole);
    gw(i, g.si, g.sw);
  };
  for (let t = 0; t < NT; t++) {
    const lay = tl[t], g = buf(lay.mat);
    const ids = [tris[t * 3], tris[t * 3 + 1], tris[t * 3 + 2]];
    if (lay.uv === 'skin') {
      for (let k = 0; k < 3; k++) corner(g, ids[k], 0, lay, tuv[(t * 3 + k) * 2], tuv[(t * 3 + k) * 2 + 1], 1);
      continue;
    }
    const r = vr[ids[0]];
    const [ax, az, rref] = axisOf(r, P0[ids[0] * 3]);
    const us = ids.map((i) => (Math.atan2(P0[i * 3] - ax, P0[i * 3 + 2] - az) * rref) / TILE);
    const span = (Math.PI * 2 * rref) / TILE;
    const mx = Math.max(...us);
    for (let k = 0; k < 3; k++) if (mx - us[k] > span / 2) us[k] += span;
    for (let k = 0; k < 3; k++) corner(g, ids[k], lay.t, lay, us[k], P0[ids[k] * 3 + 1] / TILE, 1);
  }
  // rims: an edge between two layers of different thickness gets a step in the thicker one's cloth
  const edges = new Map<number, number[]>();
  for (let t = 0; t < NT; t++) for (let k = 0; k < 3; k++) {
    const a = tris[t * 3 + k], b = tris[t * 3 + ((k + 1) % 3)];
    const key = a < b ? a * 65536 + b : b * 65536 + a;
    const l = edges.get(key); if (l) l.push(t); else edges.set(key, [t]);
  }
  const rimQuad = (a: number, b: number, thinKey: string, lay: Layer, towards: THREE.Vector3 | null) => {
    const g = buf(lay.mat);
    const pa = V(P0[a * 3], P0[a * 3 + 1], P0[a * 3 + 2]), pb = V(P0[b * 3], P0[b * 3 + 1], P0[b * 3 + 2]);
    const A1 = dp(lay.key, a), B1 = dp(lay.key, b), A2 = dp(thinKey, a), B2 = dp(thinKey, b);
    let quad = [A1, B1, B2, A2];
    const fn = B1.clone().sub(A1).cross(A2.clone().sub(A1));
    if (towards && fn.dot(towards) < 0) quad = [B1, A1, A2, B2];
    const fnn = quad[1].clone().sub(quad[0]).cross(quad[3].clone().sub(quad[0])).normalize();
    const len = pa.distanceTo(pb) / TILE;
    const ii = [0, 1, 2, 0, 2, 3];
    const vid = [quad[0] === A1 || quad[0] === A2 ? a : b, quad[1] === A1 || quad[1] === A2 ? a : b, quad[2] === A1 || quad[2] === A2 ? a : b, quad[3] === A1 || quad[3] === A2 ? a : b];
    const uvq = [[0, 0], [len, 0], [len, 0.03], [0, 0.03]];
    for (const k of ii) {
      const p = quad[k];
      g.pos.push(p.x, p.y, p.z); g.nrm.push(fnn.x, fnn.y, fnn.z); g.uv.push(uvq[k][0], uvq[k][1]); g.col.push(0.72, 0.72, 0.72);
      gw(vid[k], g.si, g.sw);
    }
  };
  const ring: [number, number][] = [];
  for (const [key, ts] of edges) {
    const a = Math.floor(key / 65536), b = key % 65536;
    if (ts.length === 1) { ring.push([a, b]); continue; }
    if (ts.length !== 2) continue;
    const [t1, t2] = ts, l1 = tl[t1], l2 = tl[t2];
    if (Math.abs(l1.t - l2.t) < 1e-4) continue;
    const [thick, thin] = l1.t > l2.t ? [t1, t2] : [t2, t1];
    const c = (t: number) => V((P0[tris[t * 3] * 3] + P0[tris[t * 3 + 1] * 3] + P0[tris[t * 3 + 2] * 3]) / 3, (P0[tris[t * 3] * 3 + 1] + P0[tris[t * 3 + 1] * 3 + 1] + P0[tris[t * 3 + 2] * 3 + 1]) / 3, (P0[tris[t * 3] * 3 + 2] + P0[tris[t * 3 + 1] * 3 + 2] + P0[tris[t * 3 + 2] * 3 + 2]) / 3);
    const towards = c(thin).sub(c(thick));
    rimQuad(a, b, tl[thin].key, tl[thick], towards);
  }
  // the neckline: the open top edge turned in toward the neck (a neckband), and a shirt or coat collar on it
  const neckEdges = ring.filter(([a, b]) => P0[a * 3 + 1] > P.shoulderY - 0.06 && P0[b * 3 + 1] > P.shoulderY - 0.06);
  const zNeck = J.neck[2];
  const collarKind = ok === 'chore' || ok === 'mackinaw' || ok === 'parka' ? 'coat' : tk === 'flannel' || tk === 'wool' ? 'shirt' : null;
  for (const [a, b] of neckEdges) {
    // which triangle owns the edge: its layer
    const key = a < b ? a * 65536 + b : b * 65536 + a;
    const lay = tl[edges.get(key)![0]];
    const pa = dp(lay.key, a), pb = dp(lay.key, b);
    const inA = V(pa.x * 0.72, pa.y + 0.006, zNeck + (pa.z - zNeck) * 0.72), inB = V(pb.x * 0.72, pb.y + 0.006, zNeck + (pb.z - zNeck) * 0.72);
    const g = buf(lay.mat);
    const quad = (q: THREE.Vector3[], ids: number[], uv: number[][], shade: number) => {
      const n = q[1].clone().sub(q[0]).cross(q[3].clone().sub(q[0])).normalize();
      for (const k of [0, 1, 2, 0, 2, 3]) { const p = q[k]; g.pos.push(p.x, p.y, p.z); g.nrm.push(n.x, n.y, n.z); g.uv.push(uv[k][0], uv[k][1]); g.col.push(shade, shade, shade); gw(ids[k], g.si, g.sw); }
    };
    const len = pa.distanceTo(pb) / TILE;
    // facing up and in (seen from above it closes the gap to the neck)
    const up = inB.clone().sub(pa).cross(inA.clone().sub(pa));
    quad(up.y > 0 ? [pa, pb, inB, inA] : [pb, pa, inA, inB], up.y > 0 ? [a, b, b, a] : [b, a, a, b], [[0, 0], [len, 0], [len, 0.02], [0, 0.02]], 0.7);
    if (!collarKind || lay.key === 'skin' || lay.key === 'under') continue;
    // the collar: a stand up the neck, then the leaf folded down over the shoulders, open at the front with points
    const th = (p: THREE.Vector3) => Math.atan2(p.x, p.z - zNeck);
    const tha = th(pa), thb = th(pb);
    if (Math.abs(tha) < 0.32 || Math.abs(thb) < 0.32) continue;
    // only round the neck itself (the cut can run out over the trapezius)
    if (Math.hypot(pa.x, pa.z - zNeck) > 0.085 || Math.hypot(pb.x, pb.z - zNeck) > 0.085) continue;
    const big = collarKind === 'coat' ? 1.45 : 1;
    const leaf = (p: THREE.Vector3, t: number) => {
      const h = V(p.x, 0, p.z - zNeck).normalize();
      const point = Math.abs(t) < 0.85 ? (0.85 - Math.abs(t)) * 0.045 : 0;
      return [
        p.clone().add(V(0, 0.023 * big, 0)).addScaledVector(h, 0.002),
        p.clone().add(V(0, -(0.008 + point) * big, 0)).addScaledVector(h, (0.024 + point * 0.4) * big),
      ];
    };
    const [sa, la] = leaf(pa, tha), [sb, lb] = leaf(pb, thb);
    const cm = collarKind === 'coat' ? (mOut ?? mTop) : mTop;
    const cg = buf(cm);
    const both = (q: THREE.Vector3[], ids: number[], uv: number[][], shade: number) => {
      for (const flip of [false, true]) {
        const qq = flip ? [q[1], q[0], q[3], q[2]] : q, ii = flip ? [ids[1], ids[0], ids[3], ids[2]] : ids, uu = flip ? [uv[1], uv[0], uv[3], uv[2]] : uv;
        const n = qq[1].clone().sub(qq[0]).cross(qq[3].clone().sub(qq[0])).normalize();
        for (const k of [0, 1, 2, 0, 2, 3]) { const p = qq[k]; cg.pos.push(p.x, p.y, p.z); cg.nrm.push(n.x, n.y, n.z); cg.uv.push(uu[k][0], uu[k][1]); cg.col.push(flip ? shade * 0.75 : shade, flip ? shade * 0.75 : shade, flip ? shade * 0.75 : shade); gw(ii[k], cg.si, cg.sw); }
      }
    };
    both([pa, pb, sb, sa], [a, b, b, a], [[tha * 0.3, 0], [thb * 0.3, 0], [thb * 0.3, 0.09], [tha * 0.3, 0.09]], 0.92);
    both([sa, sb, lb, la], [a, b, b, a], [[tha * 0.3, 0.09], [thb * 0.3, 0.09], [thb * 0.3, 0.2], [tha * 0.3, 0.2]], 1);
  }

  // belts, suspenders and aprons need the dressed surface: the outer offset of each body vertex
  const torsoIds: number[] = [];
  for (let i = 0; i < ND; i++) if (vr[i] === 'torso' || vr[i] === 'leg') torsoIds.push(i);
  const nearest = (p: THREE.Vector3) => { let best = 0, bd = 1e9; for (const i of torsoIds) { const dd = (P0[i * 3] - p.x) ** 2 + (P0[i * 3 + 1] - p.y) ** 2 + (P0[i * 3 + 2] - p.z) ** 2; if (dd < bd) { bd = dd; best = i; } } return best; };
  /** the front (+1) or back (-1) surface z at (x, y) */
  const surfZ = (x: number, y: number, side: number, lay: string) => {
    let best = side > 0 ? -1 : 1;
    for (const i of torsoIds) {
      if (Math.abs(P0[i * 3] - x) > 0.03 || Math.abs(P0[i * 3 + 1] - y) > 0.03) continue;
      const z = Q[lay] ? Q[lay][i * 3 + 2] : P0[i * 3 + 2] + N0[i * 3 + 2] * L[lay].t;
      if (side > 0 ? z > best : z < best) best = z;
    }
    return Math.abs(best) === 1 ? null : best;
  };
  const strip = (pts: THREE.Vector3[], outs: THREE.Vector3[], width: number, mat: THREE.Material, shade = 1, boneOf?: (p: THREE.Vector3) => [number, number][]) => {
    const g = buf(mat);
    let acc = 0;
    for (let k = 0; k + 1 < pts.length; k++) {
      const a = pts[k], b = pts[k + 1];
      const tan = b.clone().sub(a).normalize();
      const sa = tan.clone().cross(outs[k]).normalize().multiplyScalar(width / 2), sb = tan.clone().cross(outs[k + 1]).normalize().multiplyScalar(width / 2);
      const q = [a.clone().sub(sa), a.clone().add(sa), b.clone().add(sb), b.clone().sub(sb)];
      const l2 = acc + a.distanceTo(b) / TILE;
      const uv = [[0, acc], [width / TILE, acc], [width / TILE, l2], [0, l2]];
      acc = l2;
      const n = q[1].clone().sub(q[0]).cross(q[3].clone().sub(q[0])).normalize();
      const fl = n.dot(outs[k]) < 0;
      const order = fl ? [0, 2, 1, 0, 3, 2] : [0, 1, 2, 0, 2, 3];
      if (fl) n.negate();
      for (const kk of order) {
        const p = q[kk];
        g.pos.push(p.x, p.y, p.z); g.nrm.push(n.x, n.y, n.z); g.uv.push(uv[kk][0], uv[kk][1]); g.col.push(shade, shade, shade);
        if (boneOf) { const bw = boneOf(p); for (let j = 0; j < 4; j++) { g.si.push(bw[j]?.[0] ?? 0); g.sw.push(bw[j]?.[1] ?? 0); } }
        else gw(nearest(p), g.si, g.sw);
      }
    }
  };
  const outerAt = (y: number) => (out && y > outerHem ? 'outer' : y > shirtHem ? 'top' : 'pants');
  // a belt round the trouser top (under an untucked shirt or a coat it is hidden, so only when it shows)
  if (bot.belt && top.tuck && !(out && outerHem < waistLine && !out.open)) {
    const pts: THREE.Vector3[] = [], outs: THREE.Vector3[] = [];
    for (let k = 0; k <= 40; k++) {
      const th = (k / 40) * Math.PI * 2, dx = Math.sin(th), dz = Math.cos(th);
      // the surface along this azimuth at the belt line
      let r = 0;
      for (const i of torsoIds) {
        if (Math.abs(P0[i * 3 + 1] - (waistLine - 0.012)) > 0.022) continue;
        const px = P0[i * 3], pz = P0[i * 3 + 2], rr = Math.hypot(px, pz);
        if (rr > 1e-4 && (px * dx + pz * dz) / rr > 0.97) r = Math.max(r, rr + L.pants.t);
      }
      pts.push(V(dx * (r + 0.003), waistLine - 0.014, dz * (r + 0.003))); outs.push(V(dx, 0, dz));
    }
    const ring2 = pts.map((p) => p.clone()), outs2 = outs.map((o) => o.clone());
    // the belt is a band: a vertical strip around (width = its height)
    const g = buf(clothMat('leather', bot.belt, null, { rough: 0.5 }));
    const bh = 0.034;
    for (let k = 0; k + 1 < ring2.length; k++) {
      const a = ring2[k], b = ring2[k + 1];
      const q = [a.clone().add(V(0, -bh / 2, 0)), b.clone().add(V(0, -bh / 2, 0)), b.clone().add(V(0, bh / 2, 0)), a.clone().add(V(0, bh / 2, 0))];
      const n = outs2[k];
      const buckle = Math.abs(Math.atan2(a.x, a.z)) < 0.12;
      for (const kk of [0, 1, 2, 0, 2, 3]) {
        const p = q[kk];
        g.pos.push(p.x, p.y, p.z); g.nrm.push(n.x, n.y, n.z); g.uv.push(k * 0.02, kk >= 2 ? 0.1 : 0); g.col.push(buckle ? 1.6 : 1, buckle ? 1.35 : 1, buckle ? 0.8 : 1);
        g.si.push(BONE_INDEX.hips, 0, 0, 0); g.sw.push(1, 0, 0, 0);
      }
    }
  }
  // suspenders: from the trouser top up the chest, over the shoulders, down the back into a Y
  if (spec.suspenders) {
    const m = clothMat('poplin', spec.suspenders, null, { side: THREE.DoubleSide });
    const lay = outerAt(P.bustY);
    for (const sx of [1, -1]) {
      const pts: THREE.Vector3[] = [], outs: THREE.Vector3[] = [];
      const y0 = waistLine - 0.01, y1 = P.shoulderY - 0.015;
      for (let k = 0; k <= 6; k++) {
        const t = k / 6, y = y0 + (y1 - y0) * t, x = sx * (0.07 + 0.025 * t);
        const z = surfZ(x, y, 1, lay); if (z === null) continue;
        pts.push(V(x, y, z + 0.0025)); outs.push(V(0, 0, 1));
      }
      // over the top of the shoulder
      const xs = sx * 0.1;
      let ymax = -1;
      for (const i of torsoIds) if (Math.abs(P0[i * 3] - xs) < 0.025 && Math.abs(P0[i * 3 + 2]) < 0.05) ymax = Math.max(ymax, P0[i * 3 + 1] + N0[i * 3 + 1] * L[lay].t);
      if (ymax > 0) { pts.push(V(xs, ymax + 0.003, 0.0)); outs.push(V(0, 1, 0)); }
      for (let k = 0; k <= 6; k++) {
        const t = k / 6, y = y1 - (y1 - (P.waistY + 0.02)) * t, x = sx * (0.09 * (1 - t) + 0.012);
        const z = surfZ(x, y, -1, lay); if (z === null) continue;
        pts.push(V(x, y, z - 0.0025)); outs.push(V(0, 0, -1));
      }
      if (pts.length > 3) strip(pts, outs, 0.03, m, 1);
    }
  }
  // an apron (storekeeper, camp cook): a bib on the chest, a skirt down to the knees that hangs from the hips
  const apron = spec.acc.find((a) => a.kind === 'apron');
  if (apron) {
    const m = clothMat('linen', apron.col, null, { side: THREE.DoubleSide });
    const g = buf(m);
    const yTop = P.bustY + 0.02 * H, yWaist = waistLine, yHem = P.kneeY + 0.05 * H;
    const rowsY: number[] = [];
    for (let y = yTop; y > yHem; y -= 0.035) rowsY.push(y);
    rowsY.push(yHem);
    // the panel hangs from what sticks out most (chest, then belly) and falls straight past the thighs
    const zf: number[] = rowsY.map((y) => { let z = -1; for (let x = -0.09; x <= 0.091; x += 0.03) { const zz = surfZ(x, y, 1, outerAt(y)); if (zz !== null && zz > z) z = zz; } return z; });
    let zMax = -1;
    for (let r = 0; r < rowsY.length; r++) {
      if (zf[r] < 0) zf[r] = r ? zf[r - 1] : 0.12;
      if (rowsY[r] < yWaist) { zMax = Math.max(zMax, zf[r]); zf[r] = Math.max(zf[r], zMax - (yWaist - rowsY[r]) * 0.08); }
    }
    // r8-humans: cloth, not a board. The skirt is gathered at the waist tie and falls in soft vertical folds that
    // deepen and widen toward the hem (which flares a little); the bib stays taut. Smooth normals across the grid, the
    // fold valleys a shade darker than the ridges, a sewn hem round the edges, a patch pocket, the tie round the back
    const CC = 22;
    const span = rowsY[0] - rowsY[rowsY.length - 1];
    const below = (y: number) => clamp((yWaist - y) / Math.max(0.05, yWaist - yHem), 0, 1);
    const fold = (u: number, y: number) => {
      const k = below(y), t = Math.pow(k, 0.75);
      return t * (0.0075 * Math.sin(u * Math.PI * 2 * 3.2 + 0.7 + k * 0.9) + 0.0035 * Math.sin(u * Math.PI * 2 * 6.7 + 2.2 - k * 1.3)) * (1 - 0.35 * Math.abs(u * 2) ** 3);
    };
    // r8-humans: the apron lies ON the clothes as they are drawn (every layer's dressed surface, not the body plus a
    // thickness): a 1 cm grid of the outermost dressed z over the front, and a push-out for the straps and the tie.
    // Before, the bib's sides, the waist and the neck straps dipped under a thick jacket or cardigan and showed
    // through it as irregular pale patches under the store lamps
    const HM = 0.01, hx0 = -0.4, hy0 = yHem - 0.1, hnx = 80, hny = Math.ceil((P.neckBase + 0.15 - hy0) / HM);
    const hz = new Float32Array(hnx * hny).fill(-1);
    const dressed: number[] = [];
    for (let t = 0; t < NT; t++) {
      const q = Q[tl[t].key];
      if (!q) continue;
      for (let k = 0; k < 3; k++) {
        const i = tris[t * 3 + k], x = q[i * 3], y = q[i * 3 + 1], z = q[i * 3 + 2];
        if (y < hy0 || vr[i] === 'hand' || vr[i] === 'foot') continue;
        if (y > yWaist - 0.12) dressed.push(x, y, z);
        const cx = Math.floor((x - hx0) / HM), cy = Math.floor((y - hy0) / HM);
        if (cx >= 0 && cx < hnx && cy >= 0 && cy < hny && z > hz[cy * hnx + cx]) hz[cy * hnx + cx] = z;
      }
    }
    const frontAt = (x: number, y: number) => {
      const cx = Math.floor((x - hx0) / HM), cy = Math.floor((y - hy0) / HM);
      let z = -1;
      for (let j = cy - 2; j <= cy + 2; j++) for (let i = cx - 2; i <= cx + 2; i++) if (i >= 0 && i < hnx && j >= 0 && j < hny) z = Math.max(z, hz[j * hnx + i]);
      return z;
    };
    /** push p out along o until it clears every dressed point within 2.5 cm of that line (plus a margin) */
    const clearOf = (p: THREE.Vector3, o: THREE.Vector3, margin = 0.005) => {
      let need = -Infinity;
      for (let k = 0; k < dressed.length; k += 3) {
        const dx = dressed[k] - p.x, dy = dressed[k + 1] - p.y, dz = dressed[k + 2] - p.z;
        const al = dx * o.x + dy * o.y + dz * o.z;
        if (al < -0.06 || al > 0.08) continue;
        const lx = dx - o.x * al, ly = dy - o.y * al, lz = dz - o.z * al;
        if (lx * lx + ly * ly + lz * lz < 0.025 * 0.025 && al > need) need = al;
      }
      if (need + margin > 0) p.addScaledVector(o, need + margin);
      return p;
    };
    const zAt = (y: number) => {
      const fy = clamp((rowsY[0] - y) / span, 0, 1) * (rowsY.length - 1), r0 = Math.floor(fy), r1 = Math.min(rowsY.length - 1, r0 + 1);
      return zf[r0] + (zf[r1] - zf[r0]) * (fy - r0);
    };
    const halfAt = (y: number) => (y > yWaist ? 0.11 + Math.max(0, 0.02 - (y - yWaist)) * 1.5 : 0.2 + Math.min(0.03, (yWaist - y) * 0.15) + 0.018 * below(y) ** 2);
    /** a point on the apron: u -0.5..0.5 across, at height y (folds, the wrap round the sides, the flared hem) */
    const apronAt = (u: number, y: number, out = V()) => {
      // r8-humans: gathered by the tie at the waist (narrower, wrapping round the hips) and opening out below it; the
      // flat 40 cm top edge stuck out past the hips at the sides like a plate under the arms
      const gth = y > yWaist ? 0 : 1 - clamp((yWaist - y) / 0.09, 0, 1) ** 1.5;
      const half = halfAt(y) * (1 - 0.28 * gth), x = u * 2 * half;
      const curve = (y > yWaist ? 0.03 : 0.06 + 0.045 * gth) * (u * 2) ** 2;
      const flare = 0.012 * below(y) ** 3;
      const zf0 = frontAt(x, y);
      return out.set(x, y, Math.max(zAt(y) + 0.007 - curve + flare + fold(u, y), zf0 > 0 ? zf0 + 0.006 : -1));
    };
    const grid: THREE.Vector3[][] = rowsY.map((y) => Array.from({ length: CC + 1 }, (_, c) => apronAt(c / CC - 0.5, y)));
    const nrmAt = (u: number, y: number) => {
      const e = 0.01, du = apronAt(u + e, y).sub(apronAt(u - e, y)), dv = apronAt(u, y + 0.02).sub(apronAt(u, y - 0.02));
      const n = du.cross(dv).normalize();
      return n.z < 0 ? n.negate() : n;
    };
    const shadeAt = (u: number, y: number) => clamp(1 + (fold(u, y) / 0.011) * 0.13 - (y < yWaist && y > yWaist - 0.03 ? 0.08 : 0), 0.78, 1.14);
    const bones = (p: THREE.Vector3): [number, number][] => {
      if (p.y > yWaist) { const i = nearest(p); const si: number[] = [], sw: number[] = []; gw(i, si, sw); return si.map((b, k) => [b, sw[k]] as [number, number]); }
      const k = clamp((P.hipY - p.y) / 0.15, 0, 1);
      return [[BONE_INDEX.hips, 1 - k], [BONE_INDEX.skirt, k]];
    };
    const quads = (pts: THREE.Vector3[][], uvs: [number, number][][], off: number, shade: number) => {
      for (let r = 0; r + 1 < pts.length; r++) for (let c = 0; c + 1 < pts[r].length; c++) {
        for (const [rr, cc] of [[r, c], [r + 1, c + 1], [r, c + 1], [r, c], [r + 1, c], [r + 1, c + 1]]) {
          const [u, y] = uvs[rr][cc], n = nrmAt(u, y), p = pts[rr][cc].clone().addScaledVector(n, off);
          const sh = shadeAt(u, y) * shade;
          g.pos.push(p.x, p.y, p.z); g.nrm.push(n.x, n.y, n.z); g.uv.push(p.x / TILE, p.y / TILE); g.col.push(sh, sh, sh);
          const bw = bones(p); for (let j = 0; j < 4; j++) { g.si.push(bw[j]?.[0] ?? 0); g.sw.push(bw[j]?.[1] ?? 0); }
        }
      }
    };
    quads(grid, rowsY.map((y) => Array.from({ length: CC + 1 }, (_, c) => [c / CC - 0.5, y] as [number, number])), 0, 1);
    // a patch pocket on the skirt, following its folds
    {
      const py0 = yWaist - 0.05, py1 = yWaist - 0.17, pu0 = -0.3, pu1 = 0.3, R = 4, C2 = 8;
      const pts: THREE.Vector3[][] = [], uvs: [number, number][][] = [];
      for (let r = 0; r <= R; r++) { const y = py0 + (py1 - py0) * (r / R); pts.push([]); uvs.push([]); for (let c = 0; c <= C2; c++) { const u = pu0 + (pu1 - pu0) * (c / C2); pts[r].push(apronAt(u, y)); uvs[r].push([u, y]); } }
      quads(pts, uvs, 0.0022, 0.97);
      // its stitched top edge
      const top = pts[0].map((p, c) => p.clone().addScaledVector(nrmAt(uvs[0][c][0], py0), 0.0032)), outs = top.map((_, c) => nrmAt(uvs[0][c][0], py0));
      strip(top, outs, 0.007, m, 0.8, bones);
    }
    // the sewn hem round the sides and the bottom
    for (const side of [-1, 1]) {
      const pts: THREE.Vector3[] = [], outs: THREE.Vector3[] = [];
      for (const y of rowsY) { const u = side * 0.5 - side * 0.012; pts.push(apronAt(u, y).addScaledVector(nrmAt(u, y), 0.0012)); outs.push(nrmAt(u, y)); }
      strip(pts, outs, 0.014, m, 0.86, bones);
    }
    {
      const pts: THREE.Vector3[] = [], outs: THREE.Vector3[] = [];
      for (let c = 0; c <= CC; c++) { const u = c / CC - 0.5, y = yHem + 0.008; pts.push(apronAt(u, y).addScaledVector(nrmAt(u, y), 0.0012)); outs.push(nrmAt(u, y)); }
      strip(pts, outs, 0.016, m, 0.84, bones);
    }
    // the tie: from the skirt's top corners round the back of the waist, the ends hanging in a bow at the back
    {
      const yT = yWaist - 0.004, pts: THREE.Vector3[] = [], outs: THREE.Vector3[] = [];
      for (let k = 0; k <= 32; k++) {
        const th = 1.15 + (k / 32) * (Math.PI * 2 - 2.3), dx = Math.sin(th), dz = Math.cos(th);
        // the body's surface in this direction: the nearest shell only (r8-humans: the max over the cone also caught
        // stray vertices out by the bind-pose hands, and the tie stuck out sideways to the wrist)
        let r = 0, rmin = Infinity;
        const rs: number[] = [];
        for (const i of torsoIds) {
          if (Math.abs(P0[i * 3 + 1] - yT) > 0.022) continue;
          const px = P0[i * 3], pz = P0[i * 3 + 2], rr = Math.hypot(px, pz);
          if (rr > 1e-4 && (px * dx + pz * dz) / rr > 0.97) { rs.push(rr); rmin = Math.min(rmin, rr); }
        }
        for (const rr of rs) if (rr <= rmin + 0.035) r = Math.max(r, rr + L[outerAt(yT)].t);
        if (r > 0) { pts.push(V(dx * (r + 0.004), yT, dz * (r + 0.004))); outs.push(V(dx, 0, dz)); }
      }
      // r8-humans: and no spikes: a point well out of the ring is dropped (the strip takes the chord)
      if (pts.length > 4) {
        const rad = pts.map((p) => Math.hypot(p.x, p.z)), med = [...rad].sort((a, b) => a - b)[rad.length >> 1];
        for (let k = pts.length - 1; k >= 0; k--) if (rad[k] > med * 1.3) { pts.splice(k, 1); outs.splice(k, 1); }
      }
      for (let k = 0; k < pts.length; k++) clearOf(pts[k], outs[k], 0.003); // r8-humans: on the coat, not through it
      if (pts.length > 3) strip(pts, outs, 0.016, m, 0.9, () => [[BONE_INDEX.hips, 1]]);
      const back = pts[Math.floor(pts.length / 2)];
      if (back) for (const s of [-1, 1]) {
        const tail = [back.clone().add(V(0, -0.004, -0.004)), back.clone().add(V(s * 0.03, -0.09, -0.012)), back.clone().add(V(s * 0.045, -0.2, -0.016))];
        strip(tail, tail.map(() => V(0, 0, -1)), 0.015, m, 0.88, () => [[BONE_INDEX.hips, 1]]);
      }
    }
    // the neck strap from the bib's corners round the back of the neck
    for (const sx of [1, -1]) {
      const a = grid[0][sx > 0 ? CC : 0];
      const ctrl = [a, V(sx * 0.07, P.shoulderY + 0.01, 0.02), V(sx * 0.06, P.neckBase + 0.01, zNeck - 0.02), V(0, P.neckBase + 0.005, zNeck - 0.055)];
      // (r8-humans: 14 points along it, each out of the collar and the coat by its own outward direction)
      const ctr = V(0, P.shoulderY - 0.06, zNeck - 0.03);
      const pts = new THREE.CatmullRomCurve3(ctrl).getPoints(13);
      const outs = pts.map((q, k) => (k === 0 ? V(0, 0, 1) : q.clone().sub(ctr).normalize()));
      for (let k = 1; k < pts.length; k++) clearOf(pts[k], outs[k], 0.004);
      strip(pts, outs, 0.016, m, 0.95);
    }
  }

  // ---- r8-humans: where the cloth wrinkles (drawn per pixel by the cloth shader as a bump, cloth.ts): compression
  // rings in the crook of the elbow and behind the knee, the sleeve bunching above the cuff, the shirt blousing over
  // the waistband, trouser legs stacking over the boots, whiskers at the crotch. Per vertex: the fold's phase, the
  // angle round the limb (the rings wobble with it) and how strong they are there
  const TAU = Math.PI * 2;
  const tops = new Set<THREE.Material>([L.top.mat, L.outer.mat, mUnder]), legs = new Set<THREE.Material>([L.pants.mat]);
  const ph0 = (spec.seed % 97) * 0.37;
  const gs = (v: number, w: number) => Math.exp(-((v / w) ** 2));
  const boneKind = (si4: number[], sw4: number[], o: number) => {
    let bi = 0, bw = -1;
    for (let k = 0; k < 4; k++) if (sw4[o + k] > bw) { bw = sw4[o + k]; bi = si4[o + k]; }
    return bi;
  };
  const armB = new Set([BONE_INDEX.armL, BONE_INDEX.foreL, BONE_INDEX.armR, BONE_INDEX.foreR]);
  const legB = new Set([BONE_INDEX.thighL, BONE_INDEX.shinL, BONE_INDEX.thighR, BONE_INDEX.shinR]);
  const foldAt = (m: THREE.Material, x: number, y: number, z: number, bone: number, o: number[]) => {
    const isTop = tops.has(m), isPants = legs.has(m);
    if (!isTop && !isPants) { o.push(0, 0, 0); return; }
    if (armB.has(bone) && isTop) {
      const S = x > 0 ? 'L' : 'R', e = J['fore' + S], t = Math.atan2(x - e[0], z - e[2]);
      const el = gs(y - e[1], 0.065) * (0.4 + 0.6 * Math.max(0, Math.cos(t)));
      const cuff = top.sleeve === 'rolled' || top.sleeve === 'short' ? 0 : gs(y - (sleeveEnd + 0.04), 0.035) * 0.8;
      if (el >= cuff) o.push((y - e[1]) * TAU / 0.024 + ph0, t, el);
      else o.push((y - sleeveEnd) * TAU / 0.02 + ph0, t, cuff);
      return;
    }
    if (legB.has(bone) && (isPants || bk === 'coveralls')) {
      const S = x > 0 ? 'L' : 'R', k = J['shin' + S], t = Math.atan2(x - k[0], z - k[2]);
      const knee = gs(y - k[1], 0.075) * (0.35 + 0.65 * Math.max(0, -Math.cos(t)) + 0.25 * Math.max(0, Math.cos(t)));
      const stack = gs(y - (bootTop + 0.05), 0.045) * 0.9;
      const crotch = gs(y - (P.crotchY - 0.04), 0.05) * Math.max(0, Math.cos(t)) * 0.8;
      const best = Math.max(knee, stack, crotch);
      if (best === knee) o.push((y - k[1]) * TAU / 0.03 + ph0, t, knee);
      else if (best === stack) o.push((y - bootTop) * TAU / 0.026 + ph0, t, stack);
      else o.push((y + Math.abs(x) * 0.9) * TAU / 0.032 + ph0, t, crotch);
      return;
    }
    if (isTop) {
      const t = Math.atan2(x, z);
      const blouse = gs(y - (waistLine + 0.035), 0.035) * (top.tuck && !(out && outerHem < waistLine) ? 1 : 0.35) * (0.55 + 0.45 * (1 - Math.cos(t)) / 2);
      o.push((y - waistLine) * TAU / 0.028 + ph0, t * 1.5, blouse);
      return;
    }
    o.push(0, 0, 0);
  };

  // ---- one skinned mesh, a group per material
  const pos: number[] = [], nrm: number[] = [], uv: number[] = [], col: number[] = [], si: number[] = [], sw: number[] = [], fold: number[] = [];
  const geo = new THREE.BufferGeometry();
  const mats: THREE.Material[] = [];
  for (const [m, g] of groups) {
    if (!g.pos.length) continue;
    geo.addGroup(pos.length / 3, g.pos.length / 3, mats.length);
    mats.push(m);
    pos.push(...g.pos); nrm.push(...g.nrm); uv.push(...g.uv); col.push(...g.col); si.push(...g.si); sw.push(...g.sw);
    for (let v = 0; v < g.pos.length / 3; v++) foldAt(m, g.pos[v * 3], g.pos[v * 3 + 1], g.pos[v * 3 + 2], boneKind(g.si, g.sw, v * 4), fold);
  }
  geo.setAttribute('fold', new THREE.Float32BufferAttribute(fold, 3));
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  geo.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(si, 4));
  geo.setAttribute('skinWeight', new THREE.Float32BufferAttribute(sw, 4));
  geo.boundingSphere = new THREE.Sphere(V(0, H * 0.5, 0), H * 0.85);
  const mesh = new THREE.SkinnedMesh(geo, mats);
  mesh.name = 'body';
  mesh.castShadow = true; mesh.receiveShadow = true;
  human.root.add(mesh);
  mesh.bind(human.mesh.skeleton, human.mesh.bindMatrix);
  return new BodyRig(mesh, mats, mSkin);
}

/** the GG colour of a garment as RGB 0..255 (for callers that want it) */
export type { RGB };
