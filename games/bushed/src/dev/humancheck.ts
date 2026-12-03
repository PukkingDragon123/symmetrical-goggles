// r8-humans: in-game asserts for the people (dev only, nothing in the game imports this). A test harness loads the
// real game (/?play), imports this module through the dev server and drives every person through their clips while
// check() looks for the ways a skinned person goes wrong:
//   nan       a bone (or the root) with a non-finite matrix
//   pose      the pose doesn't match the clip: the bind pose while walking, standing legs while sitting, arms out
//   frozen    no bone moved for a second while visible (the animator isn't running)
//   parts     a head, body, eye, hat, glasses or hair missing or not riding the right bone
//   seam      the head's neck ring more than 1.5 cm from the body's collar (after skinning: the head came off)
//   eyes      an eye turned backwards, cross-eyed or wall-eyed, or not on the look-at target it can reach
//   feet      the lower sole sinking (> 3 cm) into the ground or floating (> 4 cm) above it
//   lod       a face LOD above 0 or the LOD's camera lagging the real one in a close-up
//   hat       the crown not under the hat, or skull poking through the hat's shell
//
//   const hc = await import('/src/dev/humancheck.ts'); hc.people(); hc.check(person, 'idle', camera)
import * as THREE from 'three';
import { NPCS } from '../game/npcs';
import { talk } from '../game/talk';
import { physics } from '../physics/physics';
import { G } from '../gfx/globals';
import type { HumanModel } from '../humans';

export interface Issue { who: string; state: string; kind: string; detail: string }
export interface Person { id: string; model: HumanModel }

const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _d = new THREE.Vector3();
const _q = new THREE.Quaternion();
const DOWN = new THREE.Vector3(0, -1, 0);
const fwdOf = (o: THREE.Object3D, out: THREE.Vector3) => out.set(0, 0, 1).transformDirection(o.matrixWorld);

/** everybody with a body in the game right now: the NPCs, your stand-in in the reverse shots, the truck's driver */
export function people(extra: Record<string, HumanModel | null | undefined> = {}): Person[] {
  const out: Person[] = [...NPCS.entries()].map(([id, n]) => ({ id, model: n.model }));
  const you = talk.closeup?.you;
  if (you) out.push({ id: 'you', model: you });
  for (const [id, m] of Object.entries(extra)) if (m) out.push({ id, model: m });
  return out;
}

interface Track { last: Float32Array | null; still: number; thighMin: number; thighMax: number }
const tracks = new WeakMap<HumanModel, Track>();
const seamData = new WeakMap<HumanModel, { ring: number[]; near: number[][] }>();
const issues: Issue[] = [];
const counts = new Map<string, number>();
const report = (who: string, state: string, kind: string, detail: string) => {
  const k = who + '|' + state + '|' + kind;
  const n = (counts.get(k) ?? 0) + 1;
  counts.set(k, n);
  if (n <= 3) issues.push({ who, state, kind, detail });
};
export function log(): { issues: Issue[]; counts: Record<string, number> } { return { issues: issues.slice(), counts: Object.fromEntries(counts) }; }
export function clearLog(): void { issues.length = 0; counts.clear(); }

/** lowest skinned vertex (world y) among the vertices led by this bone, and its xz (the vertex list is cached) */
const footVerts = new WeakMap<THREE.SkinnedMesh, Map<number, number[]>>();
function lowest(mesh: THREE.SkinnedMesh, bone: number, out: THREE.Vector3): number {
  let per = footVerts.get(mesh);
  if (!per) { per = new Map(); footVerts.set(mesh, per); }
  let list = per.get(bone);
  if (!list) {
    list = [];
    const si = mesh.geometry.attributes.skinIndex, sw = mesh.geometry.attributes.skinWeight;
    for (let i = 0; i < si.count; i++) if (si.getX(i) === bone && sw.getX(i) >= 0.5) list.push(i);
    per.set(bone, list);
  }
  let best = Infinity;
  for (const i of list) {
    mesh.getVertexPosition(i, _a).applyMatrix4(mesh.matrixWorld);
    if (_a.y < best) { best = _a.y; out.copy(_a); }
  }
  return best;
}

/** the ground under a point: the physics world (floors, porches, terrain) */
function groundUnder(p: THREE.Vector3): number | null {
  const o = _d.set(p.x, p.y + 0.6, p.z);
  const hit = physics.ray(o, DOWN, 2.5, undefined, undefined, (c) => !c.isSensor());
  return hit ? hit.point.y : null;
}

/** heavy checks (skinning on the CPU) only every so often */
export function check(p: Person, state: string, cam: THREE.Camera, heavy = true): Issue[] {
  const before = issues.length;
  const m = p.model, h = m.human, who = p.id;
  if (!m.root.visible || !m.root.parent) return [];
  m.root.updateMatrixWorld(true);
  // ---- NaN
  for (const bn of h.bones) {
    const e = bn.matrixWorld.elements;
    for (let i = 0; i < 16; i++) if (!Number.isFinite(e[i])) { report(who, state, 'nan', bn.name); break; }
  }
  if (!Number.isFinite(m.root.position.x + m.root.position.y + m.root.position.z)) report(who, state, 'nan', 'root');
  // ---- parts
  const face = h.faceRig as unknown as { mesh: THREE.SkinnedMesh; eyes: THREE.Mesh[]; extras: THREE.Object3D[]; lod: number; hair: THREE.Mesh | null } | null;
  const body = h.bodyRig as unknown as { mesh: THREE.SkinnedMesh } | null;
  // r9-humans: the Gacha Garage people carry their head and body in the one painted mesh (h.noHead / noBody false)
  if (!face && h.noHead) report(who, state, 'parts', 'no 3D head');
  if (!body && h.noBody) report(who, state, 'parts', 'no 3D body');
  const hb = h.b.head;
  const under = (o: THREE.Object3D, anc: THREE.Object3D) => { for (let x: THREE.Object3D | null = o; x; x = x.parent) if (x === anc) return true; return false; };
  if (!h.mesh.visible || !under(h.mesh, m.root)) report(who, state, 'parts', 'mesh hidden or off the root'); // r9-humans
  if (face) {
    if (face.mesh.skeleton !== h.mesh.skeleton) report(who, state, 'parts', 'head on another skeleton');
    if (!face.mesh.visible || !under(face.mesh, m.root)) report(who, state, 'parts', 'head hidden or off the root');
    for (const e of face.eyes) if (!under(e, hb)) report(who, state, 'parts', e.name + ' off the head bone');
    for (const x of face.extras) if (!under(x, hb)) report(who, state, 'parts', x.name + ' off the head bone');
    if (face.hair && !under(face.hair, hb)) report(who, state, 'parts', 'hair off the head bone');
  }
  if (body && (body.mesh.skeleton !== h.mesh.skeleton || !under(body.mesh, m.root))) report(who, state, 'parts', 'body off the skeleton');
  // ---- pose for the clip (vectors between joints, world)
  const dir = (a: THREE.Bone, b: THREE.Bone, out: THREE.Vector3) => out.copy(b.getWorldPosition(_c)).sub(a.getWorldPosition(_d)).normalize();
  const up = _b.set(0, 1, 0).transformDirection(m.root.matrixWorld);
  const thighL = dir(h.b.thighL, h.b.shinL, new THREE.Vector3()), thighR = dir(h.b.thighR, h.b.shinR, new THREE.Vector3());
  const armL = dir(h.b.armL, h.b.foreL, new THREE.Vector3()), armR = dir(h.b.armR, h.b.foreR, new THREE.Vector3());
  const side = new THREE.Vector3(1, 0, 0).transformDirection(m.root.matrixWorld);
  const anim = m.anim.state;
  if (anim === 'sit' && Math.max(thighL.dot(up), thighR.dot(up)) < -0.75) report(who, state, 'pose', `sitting with straight legs (thigh.up ${thighL.dot(up).toFixed(2)})`);
  if (anim !== 'sit' && anim !== 'chop' && Math.max(thighL.dot(up), thighR.dot(up)) > -0.35) report(who, state, 'pose', `${anim}: a thigh raised (thigh.up ${Math.max(thighL.dot(up), thighR.dot(up)).toFixed(2)})`);
  if (Math.abs(armL.dot(side)) > 0.9 && Math.abs(armR.dot(side)) > 0.9) report(who, state, 'pose', 'T-pose (both arms straight out)');
  // walking legs swing; a frozen skeleton doesn't
  let t = tracks.get(m);
  if (!t) { t = { last: null, still: 0, thighMin: 9, thighMax: -9 }; tracks.set(m, t); }
  const sw = thighL.dot(fwdOf(m.root, _c));
  if (anim === 'walk') { t.thighMin = Math.min(t.thighMin, sw); t.thighMax = Math.max(t.thighMax, sw); } else { t.thighMin = 9; t.thighMax = -9; }
  const snap = new Float32Array(h.bones.length * 4);
  h.bones.forEach((bn, i) => { snap[i * 4] = bn.quaternion.x; snap[i * 4 + 1] = bn.quaternion.y; snap[i * 4 + 2] = bn.quaternion.z; snap[i * 4 + 3] = bn.quaternion.w; });
  if (t.last) {
    let d = 0;
    for (let i = 0; i < snap.length; i++) d = Math.max(d, Math.abs(snap[i] - t.last[i]));
    t.still = d < 1e-6 ? t.still + 1 : 0;
    if (t.still === 30) report(who, state, 'frozen', 'no bone moved for 30 frames');
  }
  t.last = snap;
  // ---- eyes
  if (face && face.eyes.length === 2 && face.eyes[0].visible) {
    const hf = fwdOf(hb, new THREE.Vector3());
    const e0 = fwdOf(face.eyes[0], new THREE.Vector3()), e1 = fwdOf(face.eyes[1], new THREE.Vector3());
    for (const [i, e] of [e0, e1].entries()) if (e.dot(hf) < 0.5) report(who, state, 'eyes', `${face.eyes[i].name} turned ${(Math.acos(Math.max(-1, Math.min(1, e.dot(hf)))) * 57.3).toFixed(0)} deg off the face`);
    // convergence: the eyes' directions projected on the head's horizontal plane; + = crossing
    const hs = new THREE.Vector3(1, 0, 0).transformDirection(hb.matrixWorld);
    const yaw0 = Math.atan2(e0.dot(hs), e0.dot(hf)), yaw1 = Math.atan2(e1.dot(hs), e1.dot(hf));
    // eye 0 is the left (+x): crossing turns it toward -x
    const conv = (yaw1 - yaw0) * 57.3;
    if (conv > 7) report(who, state, 'eyes', `cross-eyed ${conv.toFixed(1)} deg`);
    if (conv < -2.5) report(who, state, 'eyes', `wall-eyed ${(-conv).toFixed(1)} deg`);
    const tgt = h.lookTarget as THREE.Vector3 | null;
    if (tgt && state.startsWith('look')) {
      // within reach of the eyes (and the head's turn), they should be on it
      const mid = face.eyes[0].getWorldPosition(new THREE.Vector3()).add(face.eyes[1].getWorldPosition(_c)).multiplyScalar(0.5);
      const want = tgt.clone().sub(mid).normalize();
      const inReach = want.dot(hf) > Math.cos(0.5);
      const off = Math.acos(Math.max(-1, Math.min(1, e0.clone().add(e1).normalize().dot(want)))) * 57.3;
      if (inReach && off > 14) report(who, state, 'eyes', `not on the target (${off.toFixed(0)} deg off)`);
    }
  }
  // ---- LOD in a close-up
  const camPos = cam.getWorldPosition(new THREE.Vector3());
  if (face && talk.closeup?.active && state.startsWith('talk') && hb.getWorldPosition(_c).distanceTo(camPos) < 4) {
    if (face.lod > 0) report(who, state, 'lod', `face LOD ${face.lod} in a close-up (${hb.getWorldPosition(_c).distanceTo(camPos).toFixed(2)} m)`);
    if (G.uCamPos.value.distanceTo(camPos) > 0.5) report(who, state, 'lod', `LOD camera ${G.uCamPos.value.distanceTo(camPos).toFixed(2)} m off the real one`);
  }
  if (!heavy) return issues.slice(before);
  // ---- feet: the lower sole on the ground (the physics floor under it)
  {
    const bm = body?.mesh ?? h.mesh; // r9-humans: the GG mesh's boots when there is no MakeHuman body
    bm.skeleton.update();
    const iL = h.bones.indexOf(h.b.footL), iR = h.bones.indexOf(h.b.footR);
    const pL = new THREE.Vector3(), pR = new THREE.Vector3();
    const yL = lowest(bm, iL, pL), yR = lowest(bm, iR, pR);
    const gL = groundUnder(pL), gR = groundUnder(pR);
    if (gL !== null && gR !== null) {
      const dL = yL - gL, dR = yR - gR, d = Math.min(dL, dR);
      {
        if (d < -0.03) report(who, state, 'feet', `sole ${(-d * 100).toFixed(1)} cm under the ground`);
        if (d > 0.04 && anim !== 'walk' && anim !== 'sit') report(who, state, 'feet', `soles ${(d * 100).toFixed(1)} cm over the ground`);
        if (d > 0.08 && anim === 'walk') report(who, state, 'feet', `walking ${(d * 100).toFixed(1)} cm over the ground`);
      }
    }
    // ---- the neck seam: the head's lowest ring against the body's top, posed vs the bind pose (a gap that opens)
    if (face) {
      const fm = face.mesh;
      fm.skeleton.update();
      let sd = seamData.get(m);
      if (!sd) {
        const fp = fm.geometry.attributes.position as THREE.BufferAttribute, idx = fm.geometry.index!;
        const groups = fm.geometry.groups, skinEnd = groups.length ? groups[0].start + groups[0].count : idx.count;
        const used = new Set<number>();
        for (let i = 0; i < skinEnd; i++) used.add(idx.getX(i));
        const ring = [...used].sort((a, b) => fp.getY(a) - fp.getY(b)).slice(0, 24);
        const bp = bm.geometry.attributes.position as THREE.BufferAttribute;
        const neckY = h.J.neck[1];
        const top: number[] = [];
        for (let i = 0; i < bp.count; i++) if (bp.getY(i) > neckY - 0.07) top.push(i);
        // the nearest body vertex to each ring vertex, and their distance, in the bind pose
        const near = ring.map((r) => { let bi = 0, bd = Infinity; for (const q of top) { const dd = _a.fromBufferAttribute(fp, r).distanceToSquared(_b.fromBufferAttribute(bp, q)); if (dd < bd) { bd = dd; bi = q; } } return [bi, Math.sqrt(bd)]; });
        sd = { ring, near };
        seamData.set(m, sd);
      }
      let worst = 0;
      sd.ring.forEach((r, k) => {
        fm.getVertexPosition(r, _a).applyMatrix4(fm.matrixWorld);
        bm.getVertexPosition(sd!.near[k][0], _b).applyMatrix4(bm.matrixWorld);
        worst = Math.max(worst, _a.distanceTo(_b) - sd!.near[k][1]);
      });
      if (worst > 0.01) report(who, state, 'seam', `neck seam opens ${(worst * 100).toFixed(1)} cm`);
    }
  }
  // ---- the hat: crown inside it, no skull through it (head-bone space)
  const hat = face?.extras.find((x) => x.name !== 'glasses');
  if (face && hat) {
    _q.copy(hb.getWorldQuaternion(_q));
    hb.updateMatrixWorld(true);
    const inv = hb.matrixWorld.clone().invert();
    const fm = face.mesh, fp = fm.geometry.attributes.position as THREE.BufferAttribute;
    let crown = -Infinity;
    const vs: THREE.Vector3[] = [];
    for (let i = 0; i < fp.count; i += 7) { fm.getVertexPosition(i, _a).applyMatrix4(fm.matrixWorld).applyMatrix4(inv); vs.push(_a.clone()); crown = Math.max(crown, _a.y); }
    const hbx = new THREE.Box3();
    hat.traverse((o) => { const mm = o as THREE.Mesh; if (!mm.isMesh) return; const ap = mm.geometry.attributes.position; for (let i = 0; i < ap.count; i++) { _a.fromBufferAttribute(ap, i).applyMatrix4(mm.matrixWorld).applyMatrix4(inv); hbx.expandByPoint(_a); } });
    if (hbx.min.y > crown - 0.03) report(who, state, 'hat', `hat floats: its rim ${((hbx.min.y - crown) * 100).toFixed(1)} cm vs the crown`);
    if (hbx.max.y < crown) report(who, state, 'hat', `crown ${((crown - hbx.max.y) * 100).toFixed(1)} cm through the top of the hat`);
  }
  return issues.slice(before);
}

/** the cost of one person: draw calls (main pass) and triangles of everything visible under the root */
export function cost(m: HumanModel): { calls: number; tris: number; shadowCalls: number } {
  let calls = 0, tris = 0, shadowCalls = 0;
  m.root.traverseVisible((o) => {
    const mm = o as THREE.Mesh;
    if (!mm.isMesh) return;
    const g = mm.geometry, mats = Array.isArray(mm.material) ? mm.material : [mm.material];
    const n = g.index ? g.index.count : g.attributes.position.count;
    if (g.groups.length && Array.isArray(mm.material)) {
      for (const gr of g.groups) { const mt = mats[gr.materialIndex ?? 0]; if (mt && mt.visible) { calls++; tris += Math.min(gr.count, n - gr.start) / 3; if (mm.castShadow) shadowCalls++; } }
    } else if (mats[0].visible) { calls++; tris += n / 3; if (mm.castShadow) shadowCalls++; }
  });
  return { calls, tris: Math.round(tris), shadowCalls };
}

// ---------------------------------------------------------------------------------------------- the driven sweep
// The harness takes the game loop over (update and render become no-ops for the page's own frame loop) and steps it
// itself: fixed 1/30 s updates, a check of everybody after each, a render only when it wants a picture.
type GameT = import('../game/game').Game;
type NpcT = import('../game/npcs').Npc;
export interface Shot { name: string; img: string }

export class Sweep {
  private upd: (dt: number) => void;
  private rnd: () => void;
  state = 'boot';
  frame = 0;
  private lastT = 0;
  extra: Record<string, HumanModel | null> = {};
  tick: ((dt: number) => void) | null = null;
  /** only these people are checked (null: everybody) */
  focus: Set<string> | null = null;
  constructor(readonly game: GameT) {
    this.upd = game.update.bind(game); this.rnd = game.render.bind(game);
    game.update = () => {}; game.render = () => {};
  }
  /** step the game (seconds of game time), checking everybody after every update */
  step(secs: number, dt = 1 / 30): void {
    const n = Math.max(1, Math.round(secs / dt));
    for (let i = 0; i < n; i++) {
      if (this.frame % 30 === 0) { const t = performance.now(); console.log(`[r8] ${this.state} frame ${this.frame} (${this.lastT ? ((t - this.lastT) / 30).toFixed(0) : '-'} ms/frame)`); this.lastT = t; }
      this.upd(dt);
      this.tick?.(dt);
      this.frame++;
      for (const p of people(this.extra)) if (!this.focus || this.focus.has(p.id)) check(p, this.state, this.game.camera, this.frame % 12 === 0);
    }
  }
  /** a picture: from the game's own camera, or from a point looking at a point */
  shot(pos?: THREE.Vector3, look?: THREE.Vector3, fov?: number, q = 0.88): string {
    const c = this.game.camera as THREE.PerspectiveCamera;
    const f0 = c.fov;
    if (pos && look) { c.position.copy(pos); c.lookAt(look); if (fov) { c.fov = fov; c.updateProjectionMatrix(); } c.updateMatrixWorld(true); G.uCamPos.value.copy(pos); }
    this.rnd();
    const img = this.game.R.gl.domElement.toDataURL('image/jpeg', q);
    if (fov) { c.fov = f0; c.updateProjectionMatrix(); }
    return img;
  }
  npc(id: string): NpcT { const n = NPCS.get(id); if (!n) throw new Error('no npc ' + id); return n; }
  /** stand the player at (x, z) looking at a point */
  playerAt(x: number, z: number, look: THREE.Vector3): void {
    const pl = this.game.player;
    pl.teleport(x, null, z, Math.atan2(-(look.x - x), -(look.z - z)));
    pl.pitch = 0;
  }
}
