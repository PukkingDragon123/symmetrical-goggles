// A low-poly human: one rigidly skinned mesh + one painted atlas (1 draw call) and fluid procedural
// animation: speed-driven walk with IK-planted feet, idle breathing / weight shifts / glances, look-at,
// blended gestures (arm IK), painted expressions with blinks, eye darts and talking mouths, and spring-driven
// ponytails, bags and skirts.
import * as THREE from 'three';
import * as bodyMod from './body';
import * as meshMod from './mesh';
import { Pix } from './pix';
import * as faceMod from './face';
import * as paintMod from './paint';
import { GESTURES, FIDGETS, gesturePose } from './gestures';
import type { GestureOpts } from './gestures';
import './poses';
import { photosLoaded } from './photo'; // r9-humans
import type { Spec, Props, Joints, Expr, GPose, Plan } from './types';

// r10-humans: the remake's modules are untyped JavaScript ports (// @ts-nocheck); their surface, typed here
const BONES = bodyMod.BONES as unknown as [string, string | null][];
const BONE_INDEX = bodyMod.BONE_INDEX as unknown as Record<string, number>;
const buildPlan = bodyMod.buildPlan as unknown as (spec: Spec, adjust?: (P: Props) => void) => Plan;
interface MeshOut { geometry: THREE.BufferGeometry; geometryFar?: THREE.BufferGeometry; faces: unknown[]; block: unknown; tris: number; trisFar?: number; atlas: number; scale: number }
const buildMesh = meshMod.buildMesh as unknown as (plan: Plan, size?: number) => MeshOut;
const ATLAS = meshMod.ATLAS as number;
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type FacePainterT = any;
const FacePainter = (faceMod as unknown as { FacePainter: new (spec: Spec, P: Props, block: unknown, pix: Pix) => FacePainterT }).FacePainter;
const exprParams = faceMod.exprParams as unknown as (name: string, out?: Expr) => Expr;
const EXPRESSIONS = faceMod.EXPRESSIONS as unknown as Record<string, Partial<Expr>>;
const paintAtlas = paintMod.paintAtlas as unknown as (spec: Spec, P: Props, faces: unknown[], pix: Pix) => void;
const paintAtlasJob = paintMod.paintAtlasJob as unknown as (spec: Spec, P: Props, faces: unknown[], pix: Pix, coarse?: boolean) => Generator<unknown>;
const paintAtlasFlat = paintMod.paintAtlasFlat as unknown as (spec: Spec, P: Props, faces: unknown[], pix: Pix) => void;

interface Gest { name: string; t: number; w: number; v: number; dur: number; out: boolean; stop?: boolean; opts: GestureOpts; pose: GPose }
interface Spring { x: number; z: number; vx: number; vz: number }
/** what drives one frame: walking speed (m/s), a point to look at (world), talking, crouch 0..1 */
export interface HumanDrive { speed?: number; lookAt?: THREE.Vector3 | null; talking?: boolean; crouch?: number }

const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const smooth = (t: number) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const ALIAS: Record<string, string> = { wow: 'surprised', love: 'happy', annoyed: 'angry', mad: 'angry', joy: 'happy', shock: 'surprised', tired: 'sleepy' };
// gait styles: step length, bounce, arm swing, knee bend, forward lean, hunch, arm spread
const STYLE: Record<string, { step: number; bounce: number; swing: number; knee: number; lean: number; hunch: number; spread: number }> = {
  normal: { step: 1, bounce: 1, swing: 1, knee: 0.01, lean: 0.03, hunch: 0, spread: 0.07 },
  brisk: { step: 1.06, bounce: 0.9, swing: 0.9, knee: 0.008, lean: 0.05, hunch: 0, spread: 0.06 },
  dainty: { step: 0.82, bounce: 0.8, swing: 0.6, knee: 0.006, lean: 0.02, hunch: 0, spread: 0.045 },
  young: { step: 1.02, bounce: 1.2, swing: 1.1, knee: 0.008, lean: 0.02, hunch: 0, spread: 0.07 },
  kid: { step: 0.95, bounce: 2.2, swing: 1.5, knee: 0.012, lean: 0.01, hunch: 0, spread: 0.1 },
  elder: { step: 0.7, bounce: 0.5, swing: 0.45, knee: 0.03, lean: 0.06, hunch: 0.2, spread: 0.1 },
  slouch: { step: 0.92, bounce: 0.8, swing: 0.6, knee: 0.014, lean: 0.03, hunch: 0.1, spread: 0.09 },
  heavy: { step: 1, bounce: 0.9, swing: 0.85, knee: 0.016, lean: 0.03, hunch: 0.03, spread: 0.12 },
};

// body language per expression: head pitch, chest pitch, bounce
const MOOD: Record<string, number[]> = { neutral: [0, 0, 0], smile: [0, 0, 0], sad: [0.16, 0.06, 0], sleepy: [0.12, 0.04, 0], surprised: [-0.1, -0.05, 0], angry: [0.06, 0.03, 0], happy: [-0.06, -0.03, 1] };

// time-sliced texture painting shared by all humans: ~3 ms of painting per frame in total
const JOBS = new Set<Human>();
const WAIT = Symbol('wait'); // r9-humans: a paint job waiting for the photo detail
// talking mouth shapes: open, round, width
const MOUTHS = [[0, 0, 1], [1.3, 0, 1], [2.5, 0.1, 1.04], [2.1, 0.9, 0.8], [3.1, 0.3, 1]];
let pumpAt = -1;
// r10-humans: who paints first: the person nearest the camera among those drawn in the last second and a half (the
// rest after them, nearest first); a job waiting for the photos steps aside for a moment
function nextJob(now: number): Human | null {
  let best: Human | null = null, bs = Infinity;
  for (const h of JOBS) {
    if (h.waitUntil > now) continue;
    const s = h.camD2 + (now - h.seenAt > 1500 ? 1e7 : 0);
    if (s < bs) { bs = s; best = h; }
  }
  return best;
}
function runJobs(t0: number, budget: number) {
  for (let h = nextJob(t0); h && performance.now() - t0 < budget; h = nextJob(t0)) {
    while (performance.now() - t0 < budget) if (h.stepPaint()) break;
  }
}
function pump(budget = 3) {
  const now = performance.now();
  if (now - pumpAt < 6) return; // already pumped this frame
  pumpAt = now;
  // r10-humans: someone close by and still unpainted gets a bigger slice (a second or so, then back to 3 ms)
  const h = nextJob(now);
  runJobs(now, h && h.camD2 < 64 && now - h.seenAt < 500 ? Math.max(budget, 7) : budget);
  idlePump();
}
// r10-humans: and the time left over between frames paints too (requestIdleCallback): people finish even when the
// game's own frame never has a spare 3 ms, or isn't stepping at all (paused, menus, a gated capture)
let idleOn = false;
function idlePump() {
  if (idleOn || !JOBS.size || typeof window === 'undefined') return;
  idleOn = true;
  const run = (dl?: { timeRemaining(): number }) => {
    idleOn = false;
    if (!JOBS.size) return;
    runJobs(performance.now(), dl ? Math.min(12, Math.max(2, dl.timeRemaining() - 1)) : 4);
    idlePump();
  };
  const ric = (window as unknown as { requestIdleCallback?: (f: (dl: { timeRemaining(): number }) => void, o?: { timeout: number }) => number }).requestIdleCallback;
  if (ric) ric(run, { timeout: 400 }); else setTimeout(run, 40);
}

// r7-faces: GG's head parts a 3D head replaces (cranium, face block, ears, neck, hair shells, beard blocks, hats)
const HEAD_PARTS = new Set(['neck', 'cranium', 'jaw', 'nose', 'ear', 'hairCap', 'hairSide', 'hairBack', 'bangs', 'fringe', 'tail', 'bun', 'hairLong',
  'beard', 'stache', 'scalp', 'hatCrown', 'hatCuff', 'pom', 'visor', 'flap', 'brim', 'headband',
  // r10-humans: the remake's tube head and what grows on it
  'head', 'hairShell', 'quiff', 'spike', 'tuft', 'cuff', 'furBand', 'fullBeard', 'sideburn', 'mask', 'maskLoop', 'cigar']);
/** r10-humans: beyond this distance (metres) the far mesh (about a third of the triangles, same atlas) is drawn */
const LOD_FAR = 11;
/** r10-humans: nearer than this (metres) an unpainted face is painted at once (Human.lod) */
const FACE_NOW = 4.5;
/** r10-humans: a hidden prop's bone scale (not 0: zero-size triangles give NaN skinned normals, which bloom spreads) */
const HIDE = 1e-4;

// r7-faces: what a real body keeps of GG's segments (the props the gestures show)
const KEEP_PROPS = new Set(['axeHandle', 'axeHead', 'parcel']);

// scratch objects (no per-frame allocation)
const _e = new THREE.Euler(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _m = new THREE.Matrix4();
const _v = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3(), _v4 = new THREE.Vector3(), _v5 = new THREE.Vector3();
const _bx = new THREE.Vector3(), _by = new THREE.Vector3(), _bz = new THREE.Vector3();

export class Human {
  spec: Spec; preset: string; height: number; P: Props; J: Joints; tris: number;
  pix: Pix; face: FacePainterT; E: Expr; tex: THREE.CanvasTexture; job: Generator<unknown> | null = null;
  /** r10-humans: paint order: squared distance to the camera when last drawn, when that was, a photo wait (ms) */
  camD2 = 1e6; seenAt = -1e9; waitUntil = 0;
  /** r10-humans: the detailed face is up (the job got past it, or there is no painted face) */
  faceUp = false;
  mat: THREE.MeshStandardMaterial; bones: THREE.Bone[] = []; b: Record<string, THREE.Bone>;
  mesh: THREE.SkinnedMesh; root: THREE.Group; rest: Record<string, THREE.Vector3>;
  geoNear!: THREE.BufferGeometry; geoFar: THREE.BufferGeometry | null = null; trisFar = 0;
  boxPos: number[]; hasCam: boolean;
  /** 0..1 per human (idle phases) */
  seedF: number;
  /** palm sockets: parent held things here (origin in the fist, +Y along a gripped handle out of the thumb side, +Z the knuckles) */
  sockets: { L: THREE.Object3D; R: THREE.Object3D };
  style!: (typeof STYLE)[string];
  t = 0; phase = 0; spd = 0; walkW = 0; walkV = 0; thighLen = 0; shinLen = 0; hipOff = 0; hipsY = 0; hipsYV = 0;
  prevYaw: number | null = null; yawRate = 0; prevPos = new THREE.Vector3(); vel = new THREE.Vector3(); acc = new THREE.Vector3(); hasPrev = false;
  shiftT = 0; shift = 0; shiftTarget = 0; shiftV = 0; glanceT = 0; glance = [0, 0]; glanceTarget = [0, 0]; fidgetT = 0;
  look = [0, 0]; lookV = [0, 0]; eyes = [0, 0]; saccT = 0; sacc = [0, 0];
  expr = 'neutral'; exprPrev = 'neutral'; exprK = 1; exprHold = 0; blinkT = 0; talkHold = 0; mouthT = 0; mouth = [0, 0, 1]; talkAmt = 0;
  Ea!: Expr; Eb!: Expr; Ef!: Expr;
  gestures: Gest[] = [];
  mood = [0, 0, 0];
  tails: Spring[] = []; bagS!: Spring; skirtS = { x: 0, s: 1, v: 0 };
  feet: { x: number; y: number; z: number; p: number }[] = [];
  thighFwd = [0, 0];
  dnc = { w: 0, fw: 0, hips: [0, 0, 0], rot: [0, 0, 0], feet: [[0, 0, 0, 0], [0, 0, 0, 0]] };
  hpPrev: THREE.Vector3 | null = null; hpV = new THREE.Vector3(); hpA = new THREE.Vector3();
  eyeLead = 0; eyeLeadY = 0; propAt: number[] = [0, 0, 0]; _holdL: string | null | undefined = undefined;
  faceExprKey: string | null = null; faceEyeKey = 0; faceMouthKey = 0;
  /** BUSHED: 0..1 crouch (hips drop, the leg IK keeps the feet planted) */
  crouch = 0;
  /** BUSHED: the fist poses (0 open .. 1 fist) the gestures ask for; read by a finger rig when there is one */
  grip = [0.3, 0.3];
  /** set false to skip the face (a first-person body nobody sees the face of) */
  faceOn = true;
  /** r7-faces: a real 3D head (../head/rig.ts) drives the face instead of the painted one */
  faceRig: { update(E: Expr, blink: number, eyeX: number, eyeY: number, dt: number, target: THREE.Vector3 | null): void; dispose(): void } | null = null;
  /** r7-faces: the point the person is looking at this frame (world), if any */
  lookTarget: THREE.Vector3 | null = null;
  /** r8-humans: how much lower than the sit pose's ~0.47 m the seat is (a log by the fire): the feet stay on the ground */
  seatDrop = 0;
  /** r7-faces: built without GG's box head (cranium, face block, hair, hats), for a 3D head to be attached */
  readonly noHead: boolean;
  /** r7-faces: built without GG's box body (a MakeHuman body, ../body/build.ts, is skinned to this skeleton) */
  readonly noBody: boolean;
  /** r7-faces: the real body, when there is one */
  bodyRig: { dispose(): void } | null = null;

  constructor(spec: Spec, opts: { lazy?: boolean; noHead?: boolean; noBody?: boolean; adjust?: (P: Props) => void } = {}) {
    this.spec = spec;
    this.preset = spec.id;
    this.height = spec.H;
    this.noHead = !!opts.noHead;
    this.faceUp = this.noHead; // r10-humans: no painted face to wait for
    const plan = buildPlan(spec, opts.adjust);
    // r7-faces: the 3D head replaces the box head, its hair and hat (the neck too: the head mesh has its own)
    if (this.noHead) plan.segs = plan.segs.filter((sg) => !HEAD_PARTS.has(sg.part));
    // r7-faces: a real body replaces every box; only the gesture props (an axe in the fist, a carried crate) stay
    this.noBody = !!opts.noBody;
    if (this.noBody) plan.segs = plan.segs.filter((sg) => KEEP_PROPS.has(sg.part));
    this.P = plan.P; this.J = plan.J;
    const m = buildMesh(plan);
    this.tris = m.tris;
    this.pix = new Pix(ATLAS, ATLAS);
    // r9-humans: the unused atlas is opaque (it was transparent black): coarse mip levels of sliver faces averaged
    // it in and the alpha test cut holes (a light dashed line down the nose)
    { const d = this.pix.d; for (let i = 0; i < d.length; i += 4) { d[i] = 64; d[i + 1] = 54; d[i + 2] = 50; d[i + 3] = 255; } this.pix.dirty = true; }
    this.face = new FacePainter(spec, this.P, m.block, this.pix);
    this.E = exprParams('neutral');
    this.tex = this.pix.texture();
    if (opts.lazy === false) { paintAtlas(spec, this.P, m.faces, this.pix); this.face.paint(this.E); this.pix.flush(); }
    else {
      // instant flat-coloured placeholder; the detailed atlas is painted over the next frames (time-sliced)
      paintAtlasFlat(spec, this.P, m.faces, this.pix);
      this.face.paintFlat();
      this.pix.flush();
      this.job = (function* (h) {
        // r9-humans: give the photo detail (gg/photo.ts) a moment to arrive; finishPaint() doesn't wait
        const t0 = performance.now();
        while (!photosLoaded() && !h.noWait && performance.now() - t0 < 5000) yield WAIT;
        // r10-humans: a coarse pass first, then the face (what people look at), then the body's full detail
        const it = paintAtlasJob(spec, h.P, m.faces, h.pix, true);
        for (let r = it.next(); !r.done; r = it.next()) {
          yield r.value;
          if (r.value === 'coarse' && !h.noHead) { yield* h.face.bakeJob(); yield 'face'; }
        }
      })(this); // r7-faces: no painted face under a 3D head
      JOBS.add(this);
      idlePump();
    }
    this.mat = new THREE.MeshStandardMaterial({ map: this.tex, roughness: 1, metalness: 0, alphaTest: 0.5, envMapIntensity: 0.35 }); // r9b-humans: matte (no shine)
    // skeleton (rest pose = the modelled pose; all bones axis-aligned)
    for (const [name, parent] of BONES) {
      const bn = new THREE.Bone();
      bn.name = name;
      const p = this.J[name], pp = parent ? this.J[parent] : [0, 0, 0];
      bn.position.set(p[0] - pp[0], p[1] - pp[1], p[2] - pp[2]);
      if (parent) this.bones[BONE_INDEX[parent]].add(bn);
      this.bones.push(bn);
    }
    const b = this.b = Object.fromEntries(this.bones.map((bn) => [bn.name, bn])) as Record<string, THREE.Bone>;
    this.mesh = new THREE.SkinnedMesh(m.geometry, this.mat);
    // r10-humans: level of detail (the remake's far mesh): picked per camera just before the person is drawn
    this.geoNear = m.geometry; this.geoFar = m.geometryFar || null; this.trisFar = m.trisFar || m.tris;
    this.mesh.onBeforeRender = (_r, _sc, cam) => this.lod(cam); // r10-humans: always (it also ranks the paint jobs)
    this.mesh.add(this.bones[0]);
    this.mesh.updateMatrixWorld(true);
    this.mesh.bind(new THREE.Skeleton(this.bones));
    this.mesh.castShadow = true; this.mesh.receiveShadow = true;
    this.mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, spec.H * 0.5, 0), spec.H * 0.8);
    this.mesh.userData.human = this;
    this.root = new THREE.Group();
    this.root.name = 'human:' + spec.id;
    this.root.add(this.mesh);
    this.rest = Object.fromEntries(this.bones.map((bn) => [bn.name, bn.position.clone()]));
    b.prop.scale.setScalar(HIDE); b.box.scale.setScalar(HIDE); b.tool.scale.setScalar(HIDE);
    this.seedF = ((spec.seed * 2654435761) >>> 0) / 4294967296;
    // palm sockets (BUSHED): in the hollow of the fist, +Y along a gripped handle out of the thumb side, +Z the knuckles
    const sock = (side: 'L' | 'R') => {
      const o = new THREE.Object3D(), k = side === 'L' ? 1 : -1, hs = spec.H / 1.72;
      o.name = 'socket' + side;
      o.position.set(-k * 0.026 * hs, this.P.tipY + 0.03 * spec.H - this.P.wristY, 0.006 * spec.H);
      o.quaternion.setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2);
      b['hand' + side].add(o);
      return o;
    };
    this.sockets = { L: sock('L'), R: sock('R') };
    this.boxPos = [0, 0.07 * spec.H, this.P.chestZ + 0.2];
    this.hasCam = spec.acc.some((a) => a.kind === 'camera');
    this.initAnim();
  }

  // ------------------------------------------------------------------ public API
  /** Show an expression ('neutral', 'smile', 'happy', 'surprised', 'sad', 'angry', 'sleepy'; aliases wow/love/annoyed). hold 0 = until changed. */
  setExpression(name: string, hold = 0) {
    if (name === 'blink') { this.blinkT = 0; return; }
    if (name === 'talk') { this.talkHold = Math.max(this.talkHold, hold || 1.5); return; }
    name = ALIAS[name] || name;
    if (!EXPRESSIONS[name]) name = 'neutral';
    if (name !== this.expr) { this.exprPrev = this.expr; this.expr = name; this.exprK = 0; }
    this.exprHold = hold;
  }
  /** Start a gesture (see GESTURES). opts: { dur, hold, at: Vector3 (for 'point') }; 'dance': { bpm, phase, style, ... }
   *  (see dancePose in gestures.js). A dance being replaced finishes its step first. */
  gesture(name: string, opts: GestureOpts = {}) {
    const G = GESTURES[name];
    if (!G) return;
    for (const g of this.gestures) this.endGesture(g);
    const dur = opts.hold ? Infinity : opts.dur ?? G.dur;
    this.gestures.push({ name, t: 0, w: 0, v: 0, dur, out: false, opts, pose: newPose() });
    if (G.legs) { if (G.expr) this.setExpression(G.expr, 0); } // happy for as long as it lasts
    else if (G.expr && this.expr === 'neutral') this.setExpression(G.expr, Math.min(dur, 2.5));
  }
  /** Fade out the current gesture(s); a dance first finishes its step (both feet home), then fades. */
  clearGesture() { for (const g of this.gestures) this.endGesture(g); }
  stopDance() { for (const g of this.gestures) if (g.name === 'dance') this.endGesture(g); }
  endGesture(g: Gest) { if (GESTURES[g.name]?.legs) g.stop = true; else g.out = true; }
  get dancing() { return this.gestures.some((g) => g.name === 'dance' && !g.out && !g.stop); }
  get currentGesture() { const g = this.gestures.find((x) => !x.out && x.name[0] !== '_'); return g ? g.name : null; }
  /** World position ~0.25 m above the head (speech bubbles). */
  headTop(out = new THREE.Vector3()): THREE.Vector3 {
    this.b.head.updateWorldMatrix(true, false);
    out.set(0, this.P.crown - this.J.head[1] + 0.05, this.P.hcz - this.J.head[2]).applyMatrix4(this.b.head.matrixWorld);
    out.y += 0.22;
    return out;
  }
  /** Advance the detailed paint job a little; returns true when finished. */
  stepPaint() {
    if (!this.job) return true;
    const r = this.job.next();
    if (r.value === WAIT && !r.done) { this.waitUntil = performance.now() + 100; return true; } // r9-humans: waiting for the photos: let the next person paint
    if (r.value === 'coarse' && !r.done) { this.pix.flush(); this.tex.needsUpdate = true; return true; } // r10-humans: the quick first pass is up
    if (r.value === 'face' && !r.done) { this.faceUp = true; this.face.paint(this.E); this.pix.flush(); this.tex.needsUpdate = true; this.faceExprKey = null; return true; } // r10-humans: and the face
    if (!r.done) return false;
    this.job = null; this.faceUp = true;
    JOBS.delete(this);
    this.face.paint(this.E);
    this.pix.flush();
    this.tex.needsUpdate = true;
    this.faceExprKey = null;
    return true;
  }
  /** Finish painting the detailed atlas now (e.g. for a close-up right after creation). */
  finishPaint() { this.noWait = true; while (this.job) this.stepPaint(); return this; }
  /** r10-humans: paint up to the detailed face now (the coarse body pass, the face), the body's detail stays time-sliced */
  finishFace() { this.noWait = true; while (this.job && !this.faceUp) this.stepPaint(); return this; }
  /** r9-humans: paint without waiting for the photo detail */
  noWait = false;

  dispose() {
    JOBS.delete(this); this.job = null;
    this.faceRig?.dispose(); this.faceRig = null; // r7-faces
    this.bodyRig?.dispose(); this.bodyRig = null; // r7-faces
    this.root.removeFromParent();
    this.geoNear.dispose(); this.geoFar?.dispose(); this.tex.dispose(); this.mat.dispose(); // r10-humans: both levels
    this.mesh.skeleton.dispose();
  }

  // ------------------------------------------------------------------ animation
  initAnim() {
    const P = this.P, sp = this.spec;
    this.style = { ...STYLE.normal, ...(STYLE[sp.walk?.style] || {}) };
    if (sp.walk?.hunch) this.style.hunch += sp.walk.hunch * 0.15;
    this.t = Math.random() * 100;
    this.phase = 0.05;
    this.spd = 0; this.walkW = 0; this.walkV = 0;
    this.thighLen = P.hipY - P.kneeY; this.shinLen = P.kneeY - P.ankleY;
    this.hipOff = this.J.hips[1] - P.hipY; // hips bone above the hip joints
    this.hipsY = this.J.hips[1] - this.style.knee * P.H; this.hipsYV = 0;
    this.prevYaw = null; this.yawRate = 0;
    this.prevPos = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.acc = new THREE.Vector3(); this.hasPrev = false;
    // idle
    this.shiftT = 2 + Math.random() * 4; this.shift = 0; this.shiftTarget = Math.random() < 0.5 ? -0.6 : 0.6; this.shiftV = 0;
    this.glanceT = 1 + Math.random() * 3; this.glance = [0, 0]; this.glanceTarget = [0, 0];
    this.fidgetT = 5 + Math.random() * 12;
    // look
    this.look = [0, 0]; this.lookV = [0, 0]; this.eyes = [0, 0];
    this.saccT = 1; this.sacc = [0, 0];
    // face
    this.expr = 'neutral'; this.exprPrev = 'neutral'; this.exprK = 1; this.exprHold = 0;
    this.blinkT = 1 + Math.random() * 3;
    this.talkHold = 0; this.mouthT = 0; this.mouth = [0, 0, 1]; this.talkAmt = 0;
    this.Ea = exprParams('neutral'); this.Eb = exprParams('neutral'); this.Ef = exprParams('neutral');
    this.gestures = [];
    this.mood = [0, 0, 0]; // head pitch, chest pitch, bounce (expression body language)
    // secondary motion
    this.tails = [{ x: 0, z: 0, vx: 0, vz: 0 }, { x: 0, z: 0, vx: 0, vz: 0 }];
    this.bagS = { x: 0, z: 0, vx: 0, vz: 0 };
    this.skirtS = { x: 0, s: 1, v: 0 };
    this.feet = [{ x: 0, y: 0, z: 0, p: 0 }, { x: 0, y: 0, z: 0, p: 0 }];
    this.thighFwd = [0, 0];
    // full-body gesture offsets (dance): weight, hips [dx, dy, dz], hips rotation, feet [dx, dz, lift, pitch]
    this.dnc = { w: 0, fw: 0, hips: [0, 0, 0], rot: [0, 0, 0], feet: [[0, 0, 0, 0], [0, 0, 0, 0]] };
    this.hpPrev = null; this.hpV = new THREE.Vector3(); this.hpA = new THREE.Vector3();
  }

  update(dt: number, { speed = 0, lookAt = null, talking = false, crouch = 0 }: HumanDrive = {}) {
    dt = Math.min(dt, 0.1);
    if (dt <= 0) return;
    this.lookTarget = lookAt; // r7-faces
    if (JOBS.size) pump();
    this.t += dt;
    const P = this.P, b = this.b, st = this.style, H = P.H, R = this.rest;
    // --- root motion tracking (turn rate, acceleration for the dangly bits)
    const yaw = this.root.rotation.y;
    if (this.prevYaw === null) this.prevYaw = yaw;
    const yr = wrap(yaw - this.prevYaw) / dt; this.prevYaw = yaw;
    this.yawRate = lerp(this.yawRate, yr, 1 - Math.exp(-dt * 8));
    const pos = this.root.position;
    if (this.hasPrev) {
      _v.subVectors(pos, this.prevPos).divideScalar(dt);
      this.acc.subVectors(_v, this.vel).divideScalar(dt).clampLength(0, 30);
      this.vel.lerp(_v, 1 - Math.exp(-dt * 20));
    }
    this.prevPos.copy(pos); this.hasPrev = true;
    // --- idle fidgets: only while standing around with nothing else to do
    const busy = this.gestures.some((g) => !g.out && g.name[0] !== '_');
    if (this.spd < 0.05 && !busy && !talking && !lookAt) {
      this.fidgetT -= dt;
      if (this.fidgetT < 0) {
        this.fidgetT = 7 + Math.random() * 14;
        const f = FIDGETS[Math.floor(Math.random() * FIDGETS.length)];
        if (!(f === '_watch' && this.holdL)) { for (const g of this.gestures) g.out = true; this.gestures.push({ name: f, t: 0, w: 0, v: 0, dur: GESTURES[f].dur, out: false, opts: {}, pose: newPose() }); }
      }
    } else if (this.spd > 0.12 || busy) for (const g of this.gestures) if (g.name[0] === '_') g.out = true;
    // --- gestures (spring weights; finished ones fade out). Full-body ones (dance) also drive the hips and feet.
    let gW = 0;
    const D = this.dnc;
    D.w = D.fw = 0; D.hips.fill(0); D.rot.fill(0); D.feet[0].fill(0); D.feet[1].fill(0);
    for (let i = this.gestures.length - 1; i >= 0; i--) {
      const g = this.gestures[i], G: Partial<typeof GESTURES[string]> = GESTURES[g.name] || {}, Q = g.pose;
      g.t += dt;
      if (g.t > g.dur) this.endGesture(g);
      if (g.stop && Q.home) g.out = true; // a stopped dance ends once its feet are home
      g.v += (((g.out ? 0 : 1) - g.w) * 110 - g.v * 21) * dt; g.w = clamp(g.w + g.v * dt, 0, 1);
      if (g.out && g.w < 0.01 && g.v <= 0.05 && !(Q.fw > 0)) { this.gestures.splice(i, 1); if (G.legs && this.expr === G.expr) this.setExpression('neutral'); continue; }
      if (G.loop && g.t > 1e4) g.t -= 1e4;
      gesturePose(g.name, g.t, this, Q, g.opts);
      if (!G.legs) { gW = Math.max(gW, g.w); continue; }
      // the feet only join in / drop out while the step pattern is home, so they never slide
      if (Q.home) Q.fw = g.out ? 0 : 1;
      const w = smooth(g.w);
      D.w += w; D.fw += Q.fw;
      for (let j = 0; j < 3; j++) { D.hips[j] += Q.hips[j] * w; D.rot[j] += Q.hipsR[j] * w; }
      for (let s = 0; s < 2; s++) for (let j = 0; j < 4; j++) D.feet[s][j] += Q.feet[s][j] * Q.fw;
    }
    if (D.fw > 1) for (const f of D.feet) for (let j = 0; j < 4; j++) f[j] /= D.fw;
    if (D.w > 1) { for (let j = 0; j < 3; j++) { D.hips[j] /= D.w; D.rot[j] /= D.w; } D.w = 1; }
    // --- locomotion: the gait phase advances with the distance travelled
    const turnStep = Math.min(0.32, Math.abs(this.yawRate) * 0.14) * (1 - smooth(speed / 0.4));
    const spd = Math.max(0, speed) + turnStep;
    this.spd = lerp(this.spd, spd, 1 - Math.exp(-dt * 9));
    const wT = smooth((this.spd - 0.04) / 0.3);
    this.walkV += ((wT - this.walkW) * 90 - this.walkV * 19) * dt; this.walkW = clamp(this.walkW + this.walkV * dt, 0, 1);
    const W = this.walkW;
    const legLen = this.thighLen + this.shinLen;
    const inPlace = turnStep > 0.05 && speed < 0.2;
    const stepLen = clamp(legLen * (0.3 + 0.42 * this.spd), 0.16, legLen * 1.15) * st.step * (inPlace ? 0.3 : 1);
    if (this.spd > 0.01) this.phase = (this.phase + this.spd * dt / (2 * stepLen * (inPlace ? 3.3 : 1))) % 1;
    else if (W < 0.02) this.phase = 0.05; // ready to step off with the left foot
    const SS = 0.6, half = SS * stepLen;
    const fl = P.footL, ah = P.ankleY, heel = 0.22 * fl, ball = 0.56 * fl;
    const liftH = (0.04 + 0.03 * this.spd) * (H / 1.7) * (st.bounce > 1.5 ? 1.3 : 1) * (st.hunch > 0.15 ? 0.7 : 1);
    // idle weight shift (pelvis moves over one leg; the feet stay planted thanks to the IK)
    this.shiftT -= dt;
    if (this.shiftT < 0) { this.shiftT = 3 + Math.random() * 6; this.shiftTarget = Math.random() < 0.25 ? 0 : (Math.random() < 0.5 ? -1 : 1) * (0.6 + Math.random() * 0.4); }
    this.shiftV += ((this.shiftTarget - this.shift) * 5 - this.shiftV * 4.2) * dt; this.shift += this.shiftV * dt;
    const idleW = 1 - W, sh = this.shift * idleW * (1 - D.w);
    for (let s = 0; s < 2; s++) {
      const sd = s === 0 ? 1 : -1;
      const q = (this.phase + (s === 0 ? 0 : 0.5)) % 1;
      let fz, pitch = 0, lift = 0;
      if (q < SS) {
        const u = q / SS;
        fz = half * (1 - 2 * u);
        pitch = u < 0.14 ? -0.24 * (1 - smooth(u / 0.14)) : u > 0.6 ? 0.6 * smooth((u - 0.6) / 0.4) : 0;
      } else {
        const u = (q - SS) / (1 - SS);
        fz = lerp(-half, half, smooth(u));
        lift = liftH * Math.sin(Math.PI * Math.pow(u, 0.8));
        pitch = u < 0.4 ? lerp(0.6, 0.12, smooth(u / 0.4)) : lerp(0.12, -0.24, smooth((u - 0.4) / 0.6));
      }
      // ankle from the contact pivot (heel while toe-up, ball of the foot while heel-up): no foot sliding
      let ay = ah, az = fz;
      const cp = Math.cos(pitch), sp = Math.sin(pitch);
      if (pitch < 0) { ay = ah * cp - heel * sp; az = fz - heel + heel * cp + ah * sp; }
      else if (pitch > 0) { ay = ah * cp + ball * sp; az = fz + ball - ball * cp + ah * sp; }
      ay += lift;
      // idle stance: feet slightly apart and turned out, one a touch forward
      const ix = sd * P.hipX * 1.05, iz = (sd > 0 ? 0.03 : -0.012) * (H / 1.7);
      const F = this.feet[s];
      F.x = lerp(ix, sd * P.hipX * 0.9, W); F.y = lerp(ah, ay, W); F.z = lerp(iz, az, W); F.p = pitch * W;
      // dance steps on top of the stance: offset, lift, heel / toe raise (pivoting on the ball / heel: no sliding)
      const d = D.feet[s];
      if (d[0] || d[1] || d[2] || d[3]) {
        const p = d[3] * idleW, cp = Math.cos(p), spp = Math.sin(p), lv = p > 0 ? ball : -heel;
        F.x += d[0] * idleW; F.z += d[1] * idleW + (p > 0 ? ball : heel) * (1 - cp) * Math.sign(p) + ah * spp; F.p += p;
        F.y += d[2] * idleW + ah * (cp - 1) + lv * spp;
      }
    }
    // pelvis: sway over the stance leg, rotate with the stride, roll with the swing leg
    const sway = Math.cos(Math.PI * 2 * (this.phase - 0.3)) * W;
    const fwdL = (this.feet[0].z - this.feet[1].z) / Math.max(0.05, 2 * half);
    const hipsYaw = -0.12 * fwdL * W * Math.min(1, 0.3 + this.spd) + D.rot[1];
    const hipsRoll = 0.035 * sway + sh * 0.04 + D.rot[2];
    const hipsX = (0.014 * sway + sh * 0.024) * (H / 1.7) + D.hips[0];
    const hunch = st.hunch;
    // hip height: the highest that keeps both legs reachable (gives the natural bob) + a style bounce
    let hy = this.J.hips[1] - st.knee * H - hunch * 0.03 * H;
    const Lmax = legLen * 0.992;
    for (let s = 0; s < 2; s++) {
      const F = this.feet[s], sd = s === 0 ? 1 : -1;
      const dx = F.x - (hipsX + sd * P.hipX), dz = F.z;
      hy = Math.min(hy, F.y + Math.sqrt(Math.max(0, Lmax * Lmax - dx * dx - dz * dz)) + this.hipOff);
    }
    if (st.bounce > 1.5) hy += W * 0.01 * H * Math.abs(Math.sin(this.phase * Math.PI * 2)) * (st.bounce - 1);
    hy -= Math.abs(sh) * 0.006 * H;
    // BUSHED crouch: the hips drop and go back, the leg IK keeps both feet planted
    this.crouch = lerp(this.crouch, clamp(crouch, 0, 1), 1 - Math.exp(-dt * 10));
    hy -= this.crouch * 0.26 * H;
    this.hipsYV += ((hy - this.hipsY) * 1200 - this.hipsYV * 60) * dt; this.hipsY += this.hipsYV * dt;
    if (Math.abs(this.hipsY - hy) > 0.04) { this.hipsY = hy; this.hipsYV = 0; }
    // --- breathing, idle glances, turning
    const breath = Math.sin(this.t * 1.6) * (1 - W * 0.5);
    this.glanceT -= dt;
    if (this.glanceT < 0) {
      this.glanceT = 1.5 + Math.random() * 4;
      const away = Math.random() < 0.5 * idleW + 0.12;
      this.glanceTarget[0] = away ? (Math.random() * 2 - 1) * (0.7 - W * 0.45) : 0;
      this.glanceTarget[1] = away ? (Math.random() * 2 - 1) * 0.14 - 0.03 : 0;
    }
    this.glance[0] = lerp(this.glance[0], this.glanceTarget[0], 1 - Math.exp(-dt * 2.5));
    this.glance[1] = lerp(this.glance[1], this.glanceTarget[1], 1 - Math.exp(-dt * 2.5));
    // --- look-at (yaw / pitch relative to the body)
    let ly = this.glance[0] * (1 - D.w * 0.5) + clamp(this.yawRate * 0.2, -0.55, 0.55), lp = this.glance[1];
    if (lookAt) {
      this.root.updateWorldMatrix(true, false);
      _v.copy(lookAt);
      this.root.worldToLocal(_v);
      const yaw0 = Math.atan2(_v.x, _v.z), pitch0 = Math.atan2(_v.y - P.eyeY, Math.hypot(_v.x, _v.z));
      if (Math.abs(yaw0) < 2.1) { ly = clamp(yaw0, -1.3, 1.3); lp = clamp(pitch0, -0.6, 0.45); }
    }
    for (let i = 0; i < 2; i++) { this.lookV[i] += (((i ? lp : ly) - this.look[i]) * 42 - this.lookV[i] * 12) * dt; this.look[i] += this.lookV[i] * dt; }
    const lookYaw = this.look[0], lookPitch = this.look[1];
    // --- expression timing + body language
    if (this.exprHold > 0) { this.exprHold -= dt; if (this.exprHold <= 0) { this.exprPrev = this.expr; this.expr = 'neutral'; this.exprK = 0; } }
    this.exprK = Math.min(1, this.exprK + dt / 0.16);
    const ex = this.expr;
    const mt = MOOD[ex] || MOOD.neutral, mk = 1 - Math.exp(-dt * 6);
    for (let i = 0; i < 3; i++) this.mood[i] = lerp(this.mood[i], mt[i] + (ex === 'sleepy' && i === 0 ? Math.sin(this.t * 0.8) * 0.05 : 0), mk);
    const talkNow = !!talking || this.talkHold > 0;
    this.talkHold = Math.max(0, this.talkHold - dt);
    this.talkAmt = lerp(this.talkAmt, talkNow ? 1 : 0, 1 - Math.exp(-dt * 8));
    // ================================================================ pose the bones
    b.hips.position.set(R.hips.x + hipsX, this.hipsY + this.mood[2] * Math.abs(Math.sin(this.t * 9)) * 0.008 * H * (1 - D.w) + D.hips[1], R.hips.z - hunch * 0.02 * H + D.hips[2]);
    b.hips.position.z -= this.crouch * 0.05 * H;
    const hipsPitch = 0.03 * this.spd * W - hunch * 0.1 + D.rot[0] + this.crouch * 0.35;
    setQ(b.hips, hipsPitch, hipsYaw, hipsRoll);
    const lean = st.lean * Math.min(1.5, this.spd) * W;
    const talkNod = this.talkAmt * Math.sin(this.t * 5.3) * 0.025;
    // big turns are shared with the chest
    const chestYawN = lookYaw * 0.08 + (lookYaw > 0.8 ? lookYaw - 0.8 : lookYaw < -0.8 ? lookYaw + 0.8 : 0) * 0.7;
    setQ(b.spine, 0.02 + lean + hunch * 0.5 + breath * 0.008 + 0.0, -hipsYaw * 0.4 + lookYaw * 0.04, -hipsRoll * 0.55);
    setQ(b.chest, 0.01 + hunch * 0.55 + this.mood[1] - breath * 0.012, -hipsYaw * 1.15 + chestYawN, -hipsRoll * 0.4 - this.yawRate * this.spd * 0.03);
    // head stabilised against the torso, then turned toward the look target
    const torsoYaw = hipsYaw * (1 - 0.4 - 1.15) + lookYaw * 0.04 + chestYawN;
    const headYaw = clamp(lookYaw - torsoYaw, -1.0, 1.0);
    const torsoPitch = hipsPitch + 0.03 + lean + hunch * 1.05 + this.mood[1];
    const bob = W * Math.sin(this.phase * Math.PI * 4 + 0.6) * 0.015 * st.bounce;
    setQ(b.neck, -torsoPitch * 0.4 + this.mood[0] * 0.4, headYaw * 0.35, hipsRoll * 0.3);
    setQ(b.head, -torsoPitch * 0.5 - lookPitch * 0.85 + this.mood[0] * 0.6 + bob + talkNod, headYaw * 0.65, hipsRoll * 0.3 + Math.sin(this.t * 0.37) * 0.02 * idleW);
    this.eyeLead = clamp((ly - lookYaw) * 4 + (lookYaw - torsoYaw - headYaw) * 3, -2.2, 2.2);
    this.eyeLeadY = clamp((lp - lookPitch) * 4 - lookPitch * 1.5, -1, 1.5);
    // --- legs: IK to the planted feet
    for (let s = 0; s < 2; s++) this.legIK(s, hipsPitch);
    // --- arms: swing with the opposite leg (base pose), then gestures blend over
    for (let s = 0; s < 2; s++) {
      const sd = s === 0 ? 1 : -1, side = s === 0 ? 'L' : 'R';
      const otherFwd = (this.feet[1 - s].z - this.feet[s].z) / Math.max(0.05, 2 * half);
      let swing = st.swing * (0.26 + 0.24 * Math.min(1.6, this.spd)) * W;
      const hold = side === 'L' ? this.holdL : null;
      if (hold === 'case') swing *= 0.5;
      const fw = otherFwd * swing;
      const abd = st.spread + (hold === 'case' ? 0.1 : 0) + breath * 0.008 + (P.belly ? P.belly * 2 : 0) - sh * sd * 0.03;
      const elbow = 0.14 + hunch * 0.5 + Math.max(0, fw) * 0.85 + Math.max(0, -fw) * 0.1 + (hold === 'case' ? -0.1 : 0);
      setQ(b['arm' + side], -(fw + 0.03 + hunch * 0.3), sd * -0.1 * (1 - W * 0.5), sd * abd, 'ZXY');
      b['arm' + side].position.copy(R['arm' + side]); b['arm' + side].position.y += breath * 0.0015 * H;
      setQ(b['fore' + side], -Math.max(0.02, elbow), sd * 0.3, 0);
      setQ(b['hand' + side], 0.08, sd * 0.12, sd * 0.06);
    }
    // gestures (slerp toward the gesture pose)
    b.prop.scale.setScalar(HIDE); b.box.scale.setScalar(HIDE);
    let lift = 0, tool = 0, gl = 0.3, gr = 0.3, gw = 0;
    for (const g of this.gestures) {
      const w = smooth(g.w), G = g.pose;
      if (w <= 0.001) continue;
      if (G.L && (!this.holdL || g.name === 'carry' || g.name === 'dance')) this.armIK('L', G.L, w);
      if (G.R) this.armIK('R', G.R, w);
      addQ(b.spine, G.spine, w); addQ(b.chest, G.chest, w); addQ(b.neck, G.neck, w); addQ(b.head, G.head, w);
      if (!GESTURES[g.name]?.legs) { b.hips.position.y += G.hips[1] * w; b.hips.position.z += G.hips[2] * w; }
      lift += G.lift * w;
      if (G.prop && w > 0.55) { b.prop.scale.setScalar(1); this.propAt = G.prop; }
      if (G.box && w > 0.25) b.box.scale.setScalar(1);
      if (G.eyes) { this.eyes[0] = lerp(this.eyes[0], G.eyes[0], w); this.eyes[1] = lerp(this.eyes[1], G.eyes[1], w); }
      if (G.hands) this.handsTo(G.hands, w, g.name);
      if (G.tool) tool = Math.max(tool, w);
      if (G.grip) { gl = lerp(gl, G.grip[0], w); gr = lerp(gr, G.grip[1], w); gw = Math.max(gw, w); }
    }
    b.tool.scale.setScalar(tool > 0.35 ? 1 : HIDE);
    this.grip[0] = lerp(this.grip[0], gl, 1 - Math.exp(-dt * 12)); this.grip[1] = lerp(this.grip[1], gr, 1 - Math.exp(-dt * 12));
    void gw;
    if (lift) { b.armL.position.y += lift; b.armR.position.y += lift; }
    if (b.box.scale.x) { b.box.position.set(this.boxPos[0], this.boxPos[1], this.boxPos[2]); b.box.quaternion.identity(); }
    if (b.prop.scale.x > 0.5) this.placeProp(); // r10-humans: hidden = HIDE, not 0
    // the camera on the neck strap is the one in the hands while photographing
    if (this.hasCam) b.bag.scale.setScalar(b.prop.scale.x > 0.5 ? HIDE : 1);
    // --- secondary motion: tails, bag, skirt
    this.secondary(dt);
    // --- face
    if (this.faceOn) this.updateFace(dt, talkNow, headYaw, lookYaw, lookPitch, gW);
  }

  /** Put the phone / camera at a chest-space point (upright, screen toward the face) though it hangs off the right hand. */
  placeProp() {
    const b = this.b, p = this.propAt;
    b.hips.updateMatrixWorld(true);
    // chest-space target -> hand-local transform
    _m.copy(b.handR.matrixWorld).invert().multiply(b.chest.matrixWorld);
    _v.set(p[0], p[1], p[2]).applyMatrix4(_m);
    _q.setFromRotationMatrix(_m);
    b.prop.position.copy(_v); b.prop.quaternion.copy(_q);
    b.prop.updateMatrixWorld(true);
  }

  /** Chest-space hand orientations from a pose (finger direction + palm normal), blended by w (Gacha Garage posePost). */
  handsTo(hands: NonNullable<GPose['hands']>, w: number, name: string) {
    const b = this.b;
    for (const s of ['L', 'R'] as const) {
      const d = hands[s];
      if (!d || (s === 'L' && this.holdL && name !== 'carry')) continue;
      _by.set(-d[0], -d[1], -d[2]).normalize(); // the bone's +y runs from the fingertips back to the wrist
      _bx.set(d[3], d[4], d[5]); if (s === 'L') _bx.negate(); // left palms face -x, right palms +x (rest pose)
      _bx.addScaledVector(_by, -_bx.dot(_by)).normalize();
      _bz.crossVectors(_bx, _by);
      _q.setFromRotationMatrix(_m.makeBasis(_bx, _by, _bz));
      _q2.copy(b['arm' + s].quaternion).multiply(b['fore' + s].quaternion).invert().multiply(_q);
      b['hand' + s].quaternion.slerp(_q2, w);
    }
  }

  get holdL(): string | null {
    if (this._holdL === undefined) this._holdL = this.spec.acc.some((a) => ['briefcase', 'handbag', 'ecobag'].includes(a.kind)) ? 'case' : this.spec.acc.some((a) => a.kind === 'cane') ? 'cane' : null;
    return this._holdL;
  }

  /** Two-bone leg IK (in the pelvis frame) + ankle pitch so the foot keeps its planned angle. */
  legIK(s: number, hipsPitch: number) {
    const b = this.b, side = s === 0 ? 'L' : 'R', sd = s === 0 ? 1 : -1;
    const F = this.feet[s], hips = b.hips;
    _v.copy(this.rest['thigh' + side]).applyQuaternion(hips.quaternion).add(hips.position); // hip joint
    _v2.set(F.x, F.y, F.z).sub(_v);
    _q.copy(hips.quaternion).invert();
    _v2.applyQuaternion(_q); // hip -> ankle in the pelvis frame
    const a = this.thighLen, c = this.shinLen;
    const l = clamp(_v2.length(), (a + c) * 0.35, (a + c) * 0.9995);
    const abd = Math.atan2(_v2.x, -_v2.y);
    const fwd = Math.atan2(_v2.z, Math.hypot(_v2.y, _v2.x));
    const cosA = clamp((a * a + l * l - c * c) / (2 * a * l), -1, 1);
    const cosK = clamp((a * a + c * c - l * l) / (2 * a * c), -1, 1);
    const thighFwd = fwd + Math.acos(cosA), knee = Math.PI - Math.acos(cosK);
    setQ(b['thigh' + side], -thighFwd, sd * 0.03, abd, 'ZXY');
    setQ(b['shin' + side], knee, 0, 0);
    setQ(b['foot' + side], F.p + thighFwd - knee - hipsPitch, sd * 0.1, -abd * 0.6);
    this.thighFwd[s] = thighFwd;
  }

  /** Two-bone arm IK in chest space. A: { t: wrist target, p: elbow pole, hand: euler }, w: blend weight. */
  armIK(side: 'L' | 'R', A: { t: number[]; p: number[]; hand: number[] }, w: number) {
    const b = this.b, P = this.P;
    const up = b['arm' + side], fore = b['fore' + side], hand = b['hand' + side];
    const a = P.shoulderY - P.elbowY, c = P.elbowY - P.wristY;
    _v.set(A.t[0], A.t[1], A.t[2]).sub(up.position); // shoulder -> wrist
    const dn = _v2.copy(_v).normalize();
    const l = clamp(_v.length(), (a + c) * 0.25, (a + c) * 0.999);
    const cosA = clamp((a * a + l * l - c * c) / (2 * a * l), -1, 1), sinA = Math.sqrt(1 - cosA * cosA);
    const pn = _v3.set(A.p[0], A.p[1], A.p[2]);
    pn.addScaledVector(dn, -pn.dot(dn)).normalize();
    const u1 = _v4.copy(dn).multiplyScalar(cosA).addScaledVector(pn, sinA).normalize(); // upper arm direction
    const u2 = _v.copy(dn).multiplyScalar(l).sub(_v5.copy(u1).multiplyScalar(a)).normalize(); // forearm direction
    const fwd = _bz.copy(u2).addScaledVector(u1, -u2.dot(u1));
    if (fwd.lengthSq() < 1e-6) fwd.copy(pn).negate(); else fwd.normalize();
    _by.copy(u1).negate(); _bx.crossVectors(_by, fwd);
    _m.makeBasis(_bx, _by, fwd);
    _q.setFromRotationMatrix(_m);
    up.quaternion.slerp(_q, w);
    _q2.setFromEuler(_e.set(-Math.acos(clamp(u1.dot(u2), -1, 1)), 0, 0, 'YXZ'));
    fore.quaternion.slerp(_q2, w);
    _q2.setFromEuler(_e.set(A.hand[0], A.hand[1], A.hand[2], 'YXZ'));
    hand.quaternion.slerp(_q2, w);
  }

  secondary(dt: number) {
    const b = this.b;
    // body-frame acceleration of the root + gait bounce drive damped springs
    const yaw = this.root.rotation.y, c = Math.cos(yaw), s = Math.sin(yaw);
    const ax = this.acc.x * c - this.acc.z * s, az = this.acc.x * s + this.acc.z * c;
    const W = this.walkW, bounce = W * Math.sin(this.phase * Math.PI * 4) * (0.5 + this.spd);
    const sway = W * Math.cos(Math.PI * 2 * (this.phase - 0.3)) * this.spd;
    const spring = (S: Spring, fx: number, fz: number, k: number, d: number) => {
      S.vx += (-S.x * k - S.vx * d + fx) * dt; S.vz += (-S.z * k - S.vz * d + fz) * dt;
      S.x = clamp(S.x + S.vx * dt, -0.9, 0.9); S.z = clamp(S.z + S.vz * dt, -0.7, 0.7);
    };
    const turn = this.yawRate;
    // the hips' own bounce / sway (dancing) shakes them too
    const hp = b.hips.position, hv = _v.set(0, 0, 0);
    if (this.hpPrev) { hv.subVectors(hp, this.hpPrev).divideScalar(dt); this.hpA.subVectors(hv, this.hpV).divideScalar(dt).clampLength(0, 20); this.hpV.copy(hv); }
    else this.hpPrev = new THREE.Vector3();
    this.hpPrev.copy(hp);
    const hay = this.hpA.y * this.dnc.w, hax = this.hpA.x * this.dnc.w;
    for (let i = 0; i < 2; i++) {
      const T = this.tails[i];
      spring(T, az * 0.9 + bounce * 2.5 + hay * 0.8, -ax * 0.8 + sway * 5 + turn * 1.5 - hax * 0.8, 40, 5);
      setQ(i === 0 ? b.tailL : b.tailR, T.x * 0.6 + W * this.spd * 0.18, 0, T.z * 0.6);
    }
    spring(this.bagS, az * 0.6 + bounce * 1.6 + hay * 0.6, -ax * 0.6 + sway * 3 + turn - hax * 0.6, 30, 4.5);
    setQ(b.bag, this.bagS.x * 0.3, 0, this.bagS.z * 0.3);
    // skirt follows the thighs and widens when the legs spread
    const tl = this.thighFwd[0], tr = this.thighFwd[1];
    const S = this.skirtS;
    S.v += (((tl + tr) * 0.25 - S.x) * 120 - S.v * 16) * dt; S.x += S.v * dt;
    S.s = lerp(S.s, 1 + Math.abs(tl - tr) * 0.7, 1 - Math.exp(-dt * 14));
    setQ(b.skirt, -S.x, 0, 0);
    b.skirt.scale.set(1 + Math.abs(tl - tr) * 0.08, 1, S.s);
  }

  updateFace(dt: number, talking: boolean, _headYaw: number, _lookYaw: number, _lookPitch: number, gW: number) {
    const f = this.face;
    // blink: ~0.16 s, every 2-6.5 s (sometimes a double blink)
    this.blinkT -= dt;
    let blink = 0;
    if (this.blinkT < 0) {
      const u = -this.blinkT / 0.16;
      blink = u < 0.4 ? u / 0.4 : u < 1 ? 1 - (u - 0.4) / 0.6 : 0;
      if (u >= 1) this.blinkT = Math.random() < 0.15 ? 0.22 : 2 + Math.random() * 4.5;
    }
    // eyes lead the head (the part of the look the head hasn't covered yet) + small saccades
    this.saccT -= dt;
    if (this.saccT < 0) { this.saccT = 0.7 + Math.random() * 2.4; this.sacc[0] = Math.random() < 0.55 ? 0 : Math.random() < 0.5 ? -1 : 1; this.sacc[1] = Math.random() < 0.85 ? 0 : 0.5; }
    let ex = clamp(this.eyeLead + this.sacc[0], -2.2, 2.2);
    let ey = this.eyeLeadY + this.sacc[1];
    if (gW > 0.3) { ex = this.eyes[0]; ey = this.eyes[1]; }
    this.eyes[0] = lerp(this.eyes[0], 0, 1 - Math.exp(-dt * 4)); this.eyes[1] = lerp(this.eyes[1], 0, 1 - Math.exp(-dt * 4));
    // talking: syllable mouth shapes with little pauses
    let mo = 0, mr = 0, mw = 1;
    if (talking) {
      this.mouthT -= dt;
      if (this.mouthT < 0) {
        this.mouthT = 0.065 + Math.random() * 0.07;
        const r = Math.random();
        this.mouth = r < 0.16 ? MOUTHS[0] : r < 0.42 ? MOUTHS[1] : r < 0.68 ? MOUTHS[2] : r < 0.84 ? MOUTHS[3] : MOUTHS[4];
        if (Math.random() < 0.07) { this.mouth = MOUTHS[0]; this.mouthT += 0.22; }
      }
      [mo, mr, mw] = this.mouth;
    }
    // previous -> current expression (one in-between frame)
    exprParams(this.exprPrev, this.Ea); exprParams(this.expr, this.Eb);
    const k = this.exprK < 0.5 ? 0.5 : 1;
    const E = this.Ef;
    for (const key in this.Eb) { const q = key as keyof Expr; E[q] = lerp(this.Ea[q], this.Eb[q], k); }
    if (talking) { E.open = Math.max(E.open * 0.4, mo); E.round = Math.max(E.round * 0.5, mr); E.mouthW *= mw; E.teeth = mo > 2.2 ? 1 : E.teeth; }
    // r7-faces: a 3D head takes the continuous values (eased morphs, eyeballs) and nothing is painted
    if (this.faceRig) { this.faceRig.update(E, blink, ex, ey + (E.lookY || 0), dt, this.lookTarget); return; }
    E.blink = blink > 0.7 ? 1 : blink > 0.2 ? 0.55 : 0;
    E.lookX = Math.round(ex);
    E.lookY = Math.round(clamp(ey + (E.lookY || 0), -1, 2) * 2) / 2;
    // repaint only what changed
    const exprKey = this.exprPrev + '>' + this.expr + k;
    const eyeKey = E.blink * 100 + E.lookX * 10 + E.lookY;
    const mouthKey = E.open * 1e4 + E.round * 100 + E.mouthW + E.teeth * 1e6;
    if (this.job) return;
    if (exprKey !== this.faceExprKey) { this.faceExprKey = exprKey; this.faceEyeKey = eyeKey; this.faceMouthKey = mouthKey; f.paint(E); this.flushFace(null); return; }
    if (eyeKey !== this.faceEyeKey) { this.faceEyeKey = eyeKey; this.flushFace(f.paint(E, f.eyeRect())); }
    if (mouthKey !== this.faceMouthKey) { this.faceMouthKey = mouthKey; this.flushFace(f.paint(E, f.mouthRect())); }
  }

  /** r10-humans: the level of detail for this camera (takes effect from the next frame) */
  lod(cam: THREE.Camera) {
    const e = this.mesh.matrixWorld.elements, c = cam.matrixWorld.elements;
    const dx = e[12] - c[12], dy = e[13] - c[13], dz = e[14] - c[14];
    const zoom = (cam as THREE.PerspectiveCamera).zoom || 1;
    const d2 = (dx * dx + dy * dy + dz * dz) / Math.max(0.3, zoom) ** 2;
    if (this.job) {
      // r10-humans: paint order; and a face this close is never left unpainted: if the time-sliced job hasn't got to
      // it yet (a slow machine, a paused or gated game, someone spawned at your elbow), finish it now (~0.3 s, once)
      this.camD2 = d2; this.seenAt = performance.now();
      if (!this.faceUp && d2 < FACE_NOW * FACE_NOW) this.finishFace();
    }
    const far = this.mesh.geometry === this.geoFar;
    const want = d2 > (far ? LOD_FAR * 0.9 : LOD_FAR) ** 2;
    if (want === far || !this.geoFar) return;
    const g = want ? this.geoFar : this.geoNear;
    this.mesh.geometry = g;
    for (const ch of this.mesh.children) if ((ch as THREE.SkinnedMesh).isSkinnedMesh && ((ch as THREE.SkinnedMesh).geometry === this.geoNear || (ch as THREE.SkinnedMesh).geometry === this.geoFar)) (ch as THREE.SkinnedMesh).geometry = g;
  }

  flushFace(r: number[] | null) {
    const B = this.face.B;
    const [x, y, w, h] = r || [B.x - 1, B.y - 1, B.w + 2, B.h + 2];
    this.pix.ctx.putImageData(this.pix.img, 0, 0, x, y, w, h);
    this.pix.dirty = false;
    this.tex.needsUpdate = true;
  }
}

function setQ(bone: THREE.Bone, x: number, y: number, z: number, order: THREE.EulerOrder = 'YXZ') { bone.quaternion.setFromEuler(_e.set(x, y, z, order)); }
function addQ(bone: THREE.Bone, a: number[], w: number) {
  if (!a[0] && !a[1] && !a[2]) return;
  _q.setFromEuler(_e.set(a[0] * w, a[1] * w, a[2] * w, 'YXZ'));
  bone.quaternion.multiply(_q);
}
function newPose(): GPose { return { L: null, R: null, spine: [0, 0, 0], chest: [0, 0, 0], neck: [0, 0, 0], head: [0, 0, 0], hips: [0, 0, 0], hipsR: [0, 0, 0], feet: [[0, 0, 0, 0], [0, 0, 0, 0]], home: true, fw: 0, lift: 0, prop: null, box: false, eyes: null }; }
