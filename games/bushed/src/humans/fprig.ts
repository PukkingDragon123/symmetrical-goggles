// The first-person arms on the Gacha Garage skeleton (ported from GG's src/game/FPBody.js): an arm rig with
// clavicles and a forearm twist bone, three-bone fingers and a three-bone thumb. Round 7 (photoreal hands): the
// hands are a photo-textured scanned hand (src/player/fp/handscan.ts, CC-BY, credited) re-skinned to this rig, whose
// knuckles are moved onto the scan's; the skin shader (src/player/fp/skin.ts) wraps light like skin and adds pores up
// close; the person's work gloves are the same hand a little fuller in leather on the same bones (setGloves); the
// sleeves are tubes of the look's own flannel sett (src/player/fp/handmesh.ts), sized from the painted arm, with
// folds at the elbow and above the cuff. No pixel filter anywhere: linear, mipmapped, full resolution.
//
//   const rig = new FPRig(makeLook('player'));
//   parent.add(rig.mesh);                       // body space: feet at y = 0, facing +z (rig.dims.eye = the eye)
//   rig.armIK('R', wrist, handQ);               // body-space wrist target + hand frame
//   applyFingers(rig.bones, 'R', fingers);      // src/player/fp/grip.ts
//   rig.socket('R').add(tool);                  // grip at the origin, handle +Y, edge +Z
//   rig.setGloves(true);                        // leather work gloves on (tools, logs, the forge)
import * as THREE from 'three';
import type { HumanLook } from './looks';
import { makeLook } from './looks';
import { lookToSpec } from './spec';
import { Human } from './gg/Human';
import { BONE_INDEX } from './gg/body';
import { FIST_C, fpDims, makeFPSkeleton, twoBone, setFrameRot, frameRot, framePos, twistAboutY } from './rig';
import type { Dims } from './rig';
import { sleeveGeometry } from '../player/fp/handmesh';
import { flannelMaterial, scanSkinMaterial, scanGloveMaterial } from '../player/fp/skin';
import { fitDims, scanGeometry, scanFist, scanThumbDir } from '../player/fp/handscan';
import { setThumbRest } from '../player/fp/grip';

// ---------------------------------------------------------------- shared per look: geometry and materials
interface Parts {
  human: Human; dims: Dims; sleeves: THREE.BufferGeometry; hands: THREE.BufferGeometry; gloves: THREE.BufferGeometry | null;
  skinMat: THREE.Material; gloveMat: THREE.Material | null; mat: THREE.Material;
}
const cache = new Map<string, Parts>();
const keyOf = (L: HumanLook) => L.name + ':' + L.seed + ':' + JSON.stringify(L).length;
const rgbC = (c: number[]) => new THREE.Color().setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace);

function partsFor(look: HumanLook): Parts {
  const key = keyOf(look);
  const hit = cache.get(key);
  if (hit) return hit;
  const human = new Human(lookToSpec(look), { lazy: false });
  human.faceOn = false;
  const dims = fpDims(human.P, human.J);
  // the photo-textured scanned hand: the rig's knuckles go where the scan's are (src/player/fp/handscan.ts)
  fitDims(dims);
  setThumbRest(scanThumbDir());
  const { bones, byName } = makeFPSkeleton(dims);
  const bi = (n: string) => bones.indexOf(byName[n]);
  const mirror = (b: number) => { const n = bones[b]?.name ?? ''; return /L$/.test(n) ? bi(n.replace(/L$/, 'R')) : b; };
  // the painted arm only sizes the new sleeves
  const ref = paintedArms(human, { armL: bi('uarmL'), foreL: bi('ftwL'), armR: bi('uarmR'), foreR: bi('ftwR') });
  const mat = flannelMaterial(look.shirt.sett, look.shirt.color ? new THREE.Color(look.shirt.color) : rgbC(human.spec.top?.col ?? [120, 40, 30]));
  const sleeves = sleeveGeometry({ dims, bi, ref, repeat: (mat.userData.repeat as number) ?? 0.07, mirror });
  ref.dispose();
  const skin = rgbC(human.spec.skin);
  const g = human.spec.gloves;
  // an outdoorsman's hands: weathered, a shade darker and warmer than the face's base tone
  void skin;
  const hands = scanGeometry(dims, bi);
  // worn work leather: a shade darker and browner than the painted swatch, so it never reads as skin
  const gloves = g ? scanGeometry(dims, bi, 0.0017) : null;
  const parts: Parts = { human, dims, sleeves, hands, gloves, skinMat: scanSkinMaterial(new THREE.Color(1.14, 1.05, 0.97)), gloveMat: g ? scanGloveMaterial(rgbC(g.col).multiplyScalar(0.5)) : null /* r9-humans: the painted gloves' own leather, darker (the old warm multiply went orange; 0.62 still read brighter than the painted ones) */, mat };
  cache.set(key, parts);
  return parts;
}

/** The person's painted arm triangles (upper arm + forearm) in body space: the new sleeves take their size from it. */
function paintedArms(h: Human, map: Record<string, number>): THREE.BufferGeometry {
  const src = h.mesh.geometry, si = src.attributes.skinIndex, idx = src.index!.array;
  const want = new Map<number, number>(Object.entries(map).map(([n, i]) => [BONE_INDEX[n], i]));
  const pos: number[] = [], nrm: number[] = [], uv: number[] = [], sk: number[] = [], out: number[] = [];
  const P = src.attributes.position, N = src.attributes.normal, U = src.attributes.uv;
  const remap = new Map<number, number>();
  for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i], b = idx[i + 1], c = idx[i + 2];
    if (!want.has(si.getX(a)) || !want.has(si.getX(b)) || !want.has(si.getX(c))) continue;
    for (const v of [a, b, c]) {
      let n = remap.get(v);
      if (n === undefined) {
        n = pos.length / 3; remap.set(v, n);
        pos.push(P.getX(v), P.getY(v), P.getZ(v)); nrm.push(N.getX(v), N.getY(v), N.getZ(v)); uv.push(U.getX(v), U.getY(v));
        sk.push(want.get(si.getX(v))!, 0, 0, 0);
      }
      out.push(n);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(sk, 4));
  g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(new Float32Array(sk.length).map((_, i) => (i % 4 ? 0 : 1)), 4));
  g.setIndex(out);
  return g;
}

// ---------------------------------------------------------------- the rig
const _q = new THREE.Quaternion(), _qU = new THREE.Quaternion(), _qL = new THREE.Quaternion(), _qC = new THREE.Quaternion(), _qF = new THREE.Quaternion();
const _base = new THREE.Vector3(), _pole = new THREE.Vector3(), _ax = new THREE.Vector3(0, 1, 0);
const _tq = new THREE.Quaternion(), _tx = new THREE.Vector3(), _tv = new THREE.Vector3();
const _hd = new THREE.Vector3(), _axs = new THREE.Vector3(), _pl2 = new THREE.Vector3(), _mid = new THREE.Vector3(), _fd = new THREE.Vector3();
const POLE_SWING = [-1.2, -0.8, -0.4, 0, 0.4, 0.8, 1.2];

export class FPRig {
  /** the sleeves (body space: feet at y = 0, facing +z); the hands mesh rides along as its child */
  readonly mesh: THREE.SkinnedMesh;
  readonly hands: THREE.SkinnedMesh;
  /** the work gloves (null when the look has none): the same bones, shown instead of the bare hands */
  readonly gloves: THREE.SkinnedMesh | null;
  gloved = false;
  readonly bones: Record<string, THREE.Bone>;
  readonly dims: Dims;
  readonly look: HumanLook;
  private sockets: { L: THREE.Object3D; R: THREE.Object3D };

  constructor(look: HumanLook = makeLook('player')) {
    this.look = look;
    const parts = partsFor(look);
    const d = this.dims = parts.dims;
    const { bones, byName } = makeFPSkeleton(d);
    this.bones = byName;
    this.mesh = new THREE.SkinnedMesh(parts.sleeves, parts.mat);
    this.mesh.add(bones[0]);
    this.mesh.updateMatrixWorld(true);
    const skel = new THREE.Skeleton(bones);
    this.mesh.bind(skel);
    this.hands = new THREE.SkinnedMesh(parts.hands, parts.skinMat);
    this.hands.bind(skel, this.mesh.matrixWorld);
    this.mesh.add(this.hands);
    this.gloves = parts.gloves && parts.gloveMat ? new THREE.SkinnedMesh(parts.gloves, parts.gloveMat) : null;
    if (this.gloves) { this.gloves.bind(skel, this.mesh.matrixWorld); this.mesh.add(this.gloves); this.gloves.visible = false; }
    for (const m of [this.mesh, this.hands, this.gloves]) if (m) { m.frustumCulled = false; m.castShadow = false; m.receiveShadow = true; }
    const sock = (side: 'L' | 'R') => {
      const k = side === 'L' ? 1 : -1, o = new THREE.Object3D();
      o.name = 'socket' + side;
      // inside the closed fist of the scanned hand
      const f = scanFist();
      o.position.set(k * f.x, f.y, f.z);
      void FIST_C;
      o.quaternion.setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2);
      byName['hand' + side].add(o);
      return o;
    };
    this.sockets = { L: sock('L'), R: sock('R') };
  }

  socket(side: 'L' | 'R'): THREE.Object3D { return this.sockets[side]; }

  /**
   * The torso stays upright while the head pitches: the rig hangs off the eye, so looking down would tip the shoulders
   * forward with the view (forearms reaching in from the screen edge like long cones). This turns the body back
   * about the eye by the pitch (looking down only, mostly) and draws the shoulders in a little, so the upper arms stay
   * low and out of view and the forearms come up from below at their real length. pitch: radians, + up.
   */
  setTorso(pitch: number) {
    const d = this.dims, h = this.bones.hips;
    const a = Math.min(0, pitch) * 0.92 + Math.max(0, pitch) * 0.25;
    if (Math.abs(a - this.torsoA) < 1e-5) return;
    this.torsoA = a;
    // about the eye: hips = eye + R (hipsRest - eye)
    _tq.setFromAxisAngle(_tx.set(1, 0, 0), a);
    const r = d.rest.hips, e = d.eye;
    _tv.set(r[0] - e[0], r[1] - e[1], r[2] - e[2]).applyQuaternion(_tq);
    h.position.set(e[0] + _tv.x, e[1] + _tv.y, e[2] + _tv.z);
    h.quaternion.copy(_tq);
    // the shoulders draw in a touch as you look down (arms closer to the body)
    const k = Math.min(1, Math.max(0, -pitch) / 1.2);
    for (const [sd, s] of [['L', 1], ['R', -1]] as const) { const o = d.off['clav' + sd]; this.bones['clav' + sd].position.set(o[0] - s * 0.012 * k, o[1], o[2]); }
  }
  private torsoA = 0;

  /** shoulder (upper arm root) position in mesh space, with the torso as set */
  shoulder(side: 'L' | 'R', out: THREE.Vector3): THREE.Vector3 { return framePos(this.bones['uarm' + side], this.mesh, out); }

  /** work gloves on or off (a look without gloves stays bare) */
  setGloves(on: boolean) {
    this.gloved = on && !!this.gloves;
    this.hands.visible = !this.gloved;
    if (this.gloves) this.gloves.visible = this.gloved;
  }

  /**
   * Two-bone arm IK in body (mesh) space: the wrist onto `wrist`, the hand frame onto `handQ` (blended by w). The
   * elbow points down, out and back; the wrist's twist about the forearm is shared between the forearm and the hand.
   */
  armIK(side: 'L' | 'R', wrist: THREE.Vector3, handQ: THREE.Quaternion, w = 1) {
    const b = this.bones, k = side === 'L' ? 1 : -1;
    const clav = b['clav' + side], uarm = b['uarm' + side], farm = b['farm' + side], ftw = b['ftw' + side], hand = b['hand' + side];
    framePos(uarm, this.mesh, _base);
    frameRot(clav, this.mesh, _qC);
    _pole.set(k * 0.6, -1, -0.5).normalize();
    // swing the elbow round the shoulder-wrist line so the forearm lines up with the hand: a wrist never bends or
    // twists further than a real one (the photo-scanned skin would pinch), the hand keeps its exact pose
    _hd.set(0, -1, 0).applyQuaternion(handQ);
    _axs.subVectors(wrist, _base).normalize();
    let best = -Infinity, bestA = 0;
    for (const ang of POLE_SWING) {
      _pl2.copy(_pole).applyAxisAngle(_axs, ang * k);
      twoBone(_base, wrist, _pl2, this.dims.L.uarm, this.dims.L.farm, _qU, _qL, _mid);
      const fore = _fd.subVectors(wrist, _mid).normalize();
      // aligned forearm, a little preference for the natural (down and out) elbow
      const sc = fore.dot(_hd) - Math.abs(ang) * 0.12 - Math.max(0, _mid.y - _base.y) * 4;
      if (sc > best) { best = sc; bestA = ang; }
    }
    _pole.applyAxisAngle(_axs, bestA * k);
    twoBone(_base, wrist, _pole, this.dims.L.uarm, this.dims.L.farm, _qU, _qL);
    setFrameRot(uarm, _qC, _qU, w);
    frameRot(uarm, this.mesh, _qU);
    setFrameRot(farm, _qU, _qL, w);
    frameRot(farm, this.mesh, _qF);
    const tw = twistAboutY(_q.copy(_qF).invert().multiply(handQ));
    ftw.quaternion.setFromAxisAngle(_ax, tw * 0.6);
    _qF.multiply(ftw.quaternion);
    setFrameRot(hand, _qF, handQ, w);
  }

  dispose() { this.mesh.removeFromParent(); this.mesh.skeleton.dispose(); }
}
