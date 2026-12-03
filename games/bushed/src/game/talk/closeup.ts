// The dialogue camera: talking to someone is shot like a scene in a film. The camera eases off your eyes into an
// establishing shot, then cuts with the lines: over your shoulder onto them (your stand-in's plaid shoulder soft in
// the foreground), the reverse over theirs onto you when you answer, a profile two-shot that racks focus from one
// face to the other when the speaker changes, and a slow dolly into a close-up on the lines that hurt. The camera
// keeps to one side of the line between the two faces (the 180-degree rule), so the cuts never flip who's on the
// left. Letterbox to 2.39:1, the grade drops a little, a shallow depth of field (a blur outside an ellipse around
// the face in focus, which racks between subjects), a breath of handheld drift. A cryptid's thought is a dark, tight
// beat on its face. Ported from the conversation framing and cinematic layer of หลอนยันปลายทาง
// (effective-octo-train/src/game/Cinematic.js converse(), src/game/Dialogue.js, src/game/systems/CameraFeel.js).
//
//   cu.person(model)               begin a conversation with a person (held until release())
//   cu.line('npc' | 'you', text, tags)   a line starts: the editor picks the next shot (and cuts, or racks)
//   cu.shot(kind, subject?)        a named shot for other cinematics ('wide' 'two' 'ots' 'rev' 'close' 'react'
//                                  'insert' 'creature'); subject: a person, a pair, an object or a point
//   cu.creature(obj, { hold })     a beat on a creature's face
//   cu.release()                   back to the player's eyes
import * as THREE from 'three';
import type { Game } from '../game';
import { buildHuman, makeLook, type HumanModel } from '../../humans';
import { heightAt } from '../../world/layout';
import { input } from '../../core/input';
import { physics, GROUP } from '../../physics/physics';

/** what blocks a lens: the ground, walls, counters, trunks (not people, props in hands or loose wood) */
const SOLID = GROUP.GROUND | GROUP.STATIC;

export type ShotKind = 'wide' | 'two' | 'ots' | 'rev' | 'close' | 'react' | 'insert' | 'creature';
export type Speaker = 'npc' | 'you';

const css = `
#talk-fx { position: fixed; inset: 0; pointer-events: none; z-index: 20; opacity: 0; }
#talk-fx .vig { position: absolute; inset: 0; background: radial-gradient(ellipse 70% 64% at 50% 46%, rgba(0,0,0,0) 44%, rgba(6,4,3,.42) 76%, rgba(2,1,1,.82) 100%); }
#talk-fx.creature .vig { background: radial-gradient(ellipse 52% 50% at 50% 48%, rgba(0,0,0,0) 34%, rgba(3,2,2,.7) 70%, rgba(0,0,0,.97) 96%); }
#talk-fx .dof { position: absolute; inset: 0; backdrop-filter: blur(5px) saturate(.9); -webkit-backdrop-filter: blur(5px) saturate(.9); }
#talk-fx .bar { position: absolute; left: 0; right: 0; height: max(56px, calc((100vh - 100vw / 2.39) / 2)); background: #050403; transform: scaleY(0); }
#talk-fx .bar.t { top: 0; transform-origin: top; } #talk-fx .bar.b { bottom: 0; transform-origin: bottom; }
body.talk-closeup #hotbar, body.talk-closeup #hud-dot, body.talk-closeup .bobj, body.talk-closeup .bobjm, body.talk-closeup .ft.label, body.talk-closeup .ft.toast, body.talk-closeup .ft.speech, body.talk-closeup .ft.pop { opacity: 0 !important; transition: opacity .3s; }
`;

const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const easeOut = (t: number) => 1 - Math.pow(1 - t, 3);
const _v = new THREE.Vector3(), _f = new THREE.Vector3(), _r = new THREE.Vector3(), _w = new THREE.Vector3(), _m = new THREE.Matrix4(), _q = new THREE.Quaternion();
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _l = new THREE.Vector3(), _s = new THREE.Vector3(), _l2 = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);
const mmToFov = (mm: number) => (2 * Math.atan(12 / mm) * 180) / Math.PI;
/** lines that land: the camera moves in and holds */
const HEAVY = /\b(died|dead|death|funeral|buried|grave|sorry|miss(ed)?|love[ds]?|alone|ghost|goodbye|never (came|told|said)|last (time|one)|april|cried|forgive|knew|afraid|remember)\b/i;

type Subj = { kind: 'person'; model: HumanModel } | { kind: 'thing'; obj: THREE.Object3D | null; at: THREE.Vector3 };
interface Shot { kind: ShotKind; on: Speaker; t: number; dur: number; heavy: boolean; drift: number; seed: number; v?: number }
/** where a close-up may stand if its first mark is blocked (sideways off the eyeline, height): still this side of the line */
// r7-faces: never from above (a camera over the till looked down on the storekeeper's scalp): sideways and a touch low
const CLOSE_MARKS: [side: number, up: number][] = [[0.26, -0.03], [0.12, 0.0], [0.4, -0.02], [0.2, -0.07], [0.55, -0.04], [0.06, -0.09]];

export class CloseUp {
  phase: 'off' | 'in' | 'hold' | 'out' = 'off';
  /** the eye point in focus (world), valid while active */
  readonly focus = new THREE.Vector3();
  /** E / click during a conversation (the next line) */
  onAdvance: (() => void) | null = null;
  /** the conversation is over, early or not */
  onEnd: (() => void) | null = null;
  /** a choice is up: E and the movement keys belong to it */
  choosing = false;
  /** the shallow depth of field; off on the low preset */
  dofEnabled = true;
  /** the shot on screen (tests, other cinematics) */
  get shotKind(): ShotKind | null { return this.phase === 'off' ? null : this.cur?.kind ?? null; }

  private npc: Subj | null = null;
  private youM: HumanModel | null = null;
  private youShown = false;
  private side = 1;
  private cur: Shot | null = null;
  private last: ShotKind | null = null;
  private lastSpeaker: Speaker = 'npc';
  private lines = 0;
  private creatureBeat: { obj: THREE.Object3D; head: THREE.Object3D; size: number; fx: { shine: { value: number } } | null; hold: number } | null = null;
  private k = 0;
  private t = 0;
  private dur = { in: 0.9, out: 0.8 };
  private from = { pos: new THREE.Vector3(), q: new THREE.Quaternion(), fov: 68 };
  private camPos = new THREE.Vector3();
  private camLook = new THREE.Vector3();
  private fov = 40;
  private lastPos = new THREE.Vector3();
  private lastQ = new THREE.Quaternion();
  private lastFov = 40;
  private wasLocked = false;
  private grace = 0;
  private baseVig: number | null = null;
  private baseExp: number | null = null;
  private root: HTMLDivElement | null = null;
  private dofEl: HTMLDivElement | null = null;
  private bars: HTMLDivElement[] = [];
  private vigEl: HTMLDivElement | null = null;
  private lastMask = '';
  private lastE = -1;
  private bodyCls = false;
  // focus: the face it's on, and the rack between faces
  private focusOn: Speaker = 'npc';
  private rackFrom = new THREE.Vector3();
  private rackT = 1;
  private hh = Math.random() * 100;
  private chooseT = 0;
  /** the last framing test (tests) */
  lastProbe: { kind: ShotKind; clear: number; y: number } | null = null;

  constructor(private g: Game) {
    // r7-faces: the key light lives in the scene from the start (intensity 0 off-scene), so the light count never
    // changes mid-game and nothing recompiles when a conversation starts
    try {
      const k = (this.key = new THREE.SpotLight(0xffe8d6, 0, 4, 0.62, 1, 2));
      k.name = 'talk:key';
      k.castShadow = false;
      g.scene?.add(k, k.target);
    } catch { this.key = null; }
  }

  // ------------------------------------------------------------------------------------------------ r7-faces: lighting
  // Faces are lit for the shot the way a film crew would: a soft key from the camera's side of the line, and any lamp
  // close enough to blow the face out (a pendant right over the till) flagged down while the scene lasts.
  private key: THREE.SpotLight | null = null;
  private flags = new Map<THREE.Light, { base: number; set: number }>();
  private faceLight(e: number): void {
    const k = this.key, g = this.g;
    const on = this.phase !== 'off' && !this.creatureBeat && this.npc?.kind === 'person' && !!this.cur && this.cur.kind !== 'wide';
    const w = on ? e : 0;
    if (w > 0) {
      const places = g as unknown as { store?: { lights?: THREE.Light[] } | null; cabin?: { lights?: THREE.Light[] } | null };
      for (let li = 0; li < 2; li++) {
        const list = li === 0 ? places.store?.lights : places.cabin?.lights;
        if (!list) continue;
        for (const l of list) {
          const pl = l as THREE.PointLight;
          if (!pl.isPointLight && !(l as THREE.SpotLight).isSpotLight) continue;
          const f = this.flags.get(l);
          if (f && Math.abs(l.intensity - f.set) > 1e-4) f.base = l.intensity;   // its owner set it again this frame
          const base = f ? f.base : l.intensity;
          if (base <= 0) continue;
          l.getWorldPosition(_s);
          const d = Math.max(0.25, _s.distanceTo(this.focus));
          const irr = base / Math.pow(d, pl.decay || 2);
          const cap = 2.6;
          const factor = irr > cap ? 1 - w * (1 - cap / irr) : 1;
          if (factor < 0.999 || f) {
            const set = base * factor;
            l.intensity = set;
            if (f) { f.base = base; f.set = set; } else this.flags.set(l, { base, set });
          }
        }
      }
    } else if (this.flags.size) {
      for (const [l, f] of this.flags) if (Math.abs(l.intensity - f.set) < 1e-4) l.intensity = f.base;
      this.flags.clear();
    }
    if (!k) return;
    if (w <= 0) { if (k.intensity !== 0) k.intensity = 0; return; }
    // the key: up and off to the camera's side, aimed at the face in focus (a catchlight in the eyes)
    const cam = g.camera;
    _f.copy(cam.position).sub(this.focus).setY(0);
    if (_f.lengthSq() < 1e-6) _f.set(0, 0, 1);
    _f.normalize();
    _r.crossVectors(UP, _f).normalize();
    k.position.copy(this.focus).addScaledVector(_f, 0.85).addScaledVector(_r, 0.6 * this.side).addScaledVector(UP, 0.42);
    k.target.position.copy(this.focus);
    k.target.updateMatrixWorld();
    const d2 = k.position.distanceToSquared(this.focus);
    const night = (g as unknown as { sky?: { darkness?: number } }).sky?.darkness ?? 0;
    const indoors = !!this.placeAround(this.focus);
    k.intensity = w * d2 * (indoors || night > 0.5 ? 1.5 : 0.7);
  }

  get active(): boolean { return this.phase !== 'off'; }
  get blend(): number { return this.phase === 'off' ? 0 : ease(this.k); }
  get isCreature(): boolean { return !!this.creatureBeat; }
  /** your stand-in (the body the reverse shots see) */
  get you(): HumanModel | null { return this.youM; }

  // ------------------------------------------------------------------------------------------------ starting
  /** a conversation with a person; holds until release() */
  person(model: HumanModel, o: { first?: boolean } = {}): boolean {
    if (!this.begin()) return false;
    this.npc = { kind: 'person', model };
    this.placeYou(model.root.position);
    this.pickSide();
    this.lines = 0;
    this.last = null;
    // r9-story: the opening is over your shoulder onto their face, first meeting or not (an establishing wide or a
    // two-shot across a shop counter left the storekeeper small behind his till, your stand-in filling the frame)
    void o.first;
    this.cut('ots', 'npc', true);
    return true;
  }

  /** a cryptid's face for a beat (seconds), then back */
  creature(obj: THREE.Object3D, o: { head?: THREE.Object3D | null; fx?: { shine: { value: number } } | null; hold?: number; size?: number } = {}): boolean {
    if (!this.begin()) return false;
    const head = o.head ?? findHead(obj) ?? obj;
    let size = o.size ?? 0;
    if (!size) { const b = new THREE.Box3().setFromObject(obj); size = b.isEmpty() ? 1.5 : b.getSize(_v).length(); }
    this.creatureBeat = { obj, head, size: THREE.MathUtils.clamp(size, 0.4, 6), fx: o.fx ?? null, hold: o.hold ?? 1.6 };
    this.dur = { in: 0.28, out: 0.4 };
    this.cur = { kind: 'creature', on: 'npc', t: 0, dur: this.creatureBeat.hold, heavy: false, drift: 0, seed: 0 };
    this.aim(0, true);
    return true;
  }

  /**
   * A named shot, for any cinematic: 'wide' 'two' 'ots' 'rev' 'close' 'react' on a person (or a pair: [them, you]),
   * 'insert' on an object or a point, 'creature' on a creature. Starts a scene if none is running (held until
   * release()). Resolves when the shot is on screen.
   */
  shot(kind: ShotKind, subject?: HumanModel | THREE.Object3D | THREE.Vector3 | [HumanModel, HumanModel | null], o: { cut?: boolean } = {}): Promise<void> {
    if (kind === 'creature' && subject instanceof THREE.Object3D) { this.creature(subject, { hold: 1e9 }); return this.settled(); }
    const pair = Array.isArray(subject) ? subject : null;
    const person = pair ? pair[0] : (subject as HumanModel | undefined)?.root && (subject as HumanModel).bones ? subject as HumanModel : null;
    if (!this.active) {
      if (!this.begin()) return Promise.resolve();
      if (person) { this.npc = { kind: 'person', model: person }; this.placeYou(person.root.position); this.pickSide(); }
    }
    if (person) this.npc = { kind: 'person', model: person };
    if (!person && subject && !pair) {
      const obj = subject instanceof THREE.Object3D ? subject : null;
      const at = subject instanceof THREE.Vector3 ? subject.clone() : obj!.getWorldPosition(new THREE.Vector3());
      this.npc = { kind: 'thing', obj, at };
      kind = 'insert';
    }
    this.cut(kind, kind === 'rev' || kind === 'react' ? 'you' : 'npc', o.cut === false);
    return this.settled();
  }

  private settled(): Promise<void> {
    return new Promise((res) => {
      const t0 = performance.now();
      const tick = () => { if (this.phase !== 'in' || performance.now() - t0 > 4000) res(); else requestAnimationFrame(tick); };
      tick();
    });
  }

  /** jump straight into the framed shot (tests, screenshots) */
  snap(): void {
    if (this.phase === 'off' || this.phase === 'out') return;
    this.phase = 'hold'; this.k = 1;
    if (this.cur) this.cur.t = Math.max(this.cur.t, 0.5);
    this.rackT = 1;
    this.aim(0, true);
    this.update(0);
  }

  /** ease back to the player's eyes */
  release(): void {
    if (this.phase === 'off' || this.phase === 'out') return;
    this.phase = 'out';
    this.k = 1;
    this.lastPos.copy(this.g.camera.position); this.lastQ.copy(this.g.camera.quaternion); this.lastFov = this.g.camera.fov;
  }

  private begin(): boolean {
    const g = this.g;
    if (this.phase !== 'off' || (g.mode !== 'walk' && g.mode !== 'cutscene')) return false;
    this.mount();
    const cam = g.camera;
    this.from.pos.copy(cam.position); this.from.q.copy(cam.quaternion); this.from.fov = cam.fov;
    this.phase = 'in'; this.k = 0; this.t = 0; this.grace = 0.4;
    this.dur = { in: 0.95, out: 0.8 };
    this.creatureBeat = null;
    this.wasLocked = input.locked;
    this.tookMode = g.mode === 'walk';
    if (this.tookMode) g.mode = 'cutscene';
    return true;
  }
  /** this scene put the game in 'cutscene' (and gives it back at the end) */
  private tookMode = false;

  // ------------------------------------------------------------------------------------------------ your stand-in
  /** build your stand-in ahead of the first conversation (painted in full, so it never shows a placeholder) */
  warm(): void {
    if (this.youM) return;
    try {
      this.youM = buildHuman(makeLook('player'));
      this.youM.root.name = 'talk:you';
      this.youM.root.visible = false;
      this.g.scene.add(this.youM.root);
      this.youM.human.finishPaint();
    } catch (e) { console.warn('[talk] stand-in', e); this.youM = null; }
  }

  /** you, as the reverse shots see you: built once, stood where you stand, turned to them */
  private placeYou(toward: THREE.Vector3): void {
    const g = this.g;
    this.warm();
    const y = this.youM;
    if (!y) return;
    y.root.position.copy(g.player.pos);
    y.root.position.y = Math.max(g.player.pos.y, heightAt(g.player.pos.x, g.player.pos.z) - 0.05);
    y.root.rotation.y = Math.atan2(toward.x - y.root.position.x, toward.z - y.root.position.z);
    y.anim.play('idle', { restart: true });
    y.anim.talking = false;
    y.root.updateMatrixWorld(true);
    y.anim.update(0);
    // what you hold, you hold in the shot too
    const held = g.hands?.heldItem;
    const sock = y.socket('R');
    for (const c of [...sock.children]) sock.remove(c);
    if (held) { const m = g.toolModel(held); if (m) sock.add(m); }
    this.youShown = false;
  }

  /** your stand-in's mouth and hands while you say something */
  youTalk(on: boolean): void {
    const y = this.youM;
    if (!y) return;
    y.anim.talking = on;
    if (on && Math.random() < 0.6) y.human.gesture(Math.random() < 0.5 ? 'talk' : 'shrug', { dur: 2 });
  }

  /** the side of the line the camera keeps to: the one with more room */
  private pickSide(): void {
    const A = this.eyeOf('you', _a), B = this.eyeOf('npc', _b);
    _f.copy(B).sub(A).setY(0).normalize();
    _r.crossVectors(_f, UP).normalize();
    let best = 1, bestRoom = -1;
    for (const s of [1, -1]) {
      _w.copy(_r).multiplyScalar(s);
      _c.copy(A).lerp(B, 0.5);
      let room = 3;
      try { const h = physics.ray(_c, _w, 3, SOLID); if (h) room = h.toi; } catch { /* no physics */ }
      if (room > bestRoom + 0.2) { bestRoom = room; best = s; }
    }
    this.side = best;
  }

  // ------------------------------------------------------------------------------------------------ the editor
  /**
   * A line starts: pick the shot. A new line is a cut (the film way), except a held close-up on lines that land
   * (the dolly keeps going) and a two-shot when the other one answers (the focus racks across instead).
   */
  line(who: Speaker, text: string, tags: Set<string> = new Set()): void {
    if (!this.active || this.creatureBeat || this.phase === 'out') return;
    const words = text.split(/\s+/).length;
    const heavy = tags.has('close') || tags.has('sad') || HEAVY.test(text);
    const q = /\?\s*$/.test(text);
    const first = this.lines === 0;
    this.lines++;
    const cur = this.cur;
    let want: ShotKind;
    const forced = (['wide', 'two', 'ots', 'rev', 'close', 'react'] as ShotKind[]).find((k) => tags.has(k));
    if (forced) want = forced;
    // r8b-story: the opening is only the blend in; the first line is already on the speaker's face (a wide over a shop
    // counter left the storekeeper small behind his till)
    else if (first) want = who === 'you' ? 'rev' : heavy ? 'close' : 'ots';
    else if (who === 'you') want = heavy ? 'close' : cur?.kind === 'two' && this.lastSpeaker === 'npc' && Math.random() < 0.5 ? 'two' : 'rev';
    else if (heavy) want = 'close';
    else if (q) want = this.last === 'ots' ? 'close' : 'ots';
    else if (words <= 6 && this.lastSpeaker === 'npc' && Math.random() < 0.3) want = 'react';
    else if (words >= 16) want = this.last === 'ots' ? 'two' : 'ots';
    else want = this.last === 'ots' ? (Math.random() < 0.5 ? 'two' : 'close') : 'ots';
    if (this.npc?.kind !== 'person') want = 'insert';
    // r9-story: in a conversation the faces stay large: a {wide} direction is over the shoulder instead, and a two-shot
    // only when the two stand close enough for both faces to read (not across a counter)
    else if (want === 'wide' || (want === 'two' && (first || this.apart() > 1.3))) want = heavy ? 'close' : who === 'you' ? 'rev' : !first && this.last === 'ots' ? 'close' : 'ots';
    const on: Speaker = want === 'rev' || want === 'react' ? 'you' : want === 'ots' ? 'npc' : who;
    // keep the shot: a close-up held through the lines that land, or a two-shot racking to the new speaker
    if (cur && cur.kind === want && want === 'close' && cur.on === on && heavy) { cur.heavy = true; cur.dur += 4; this.lastSpeaker = who; return; }
    if (cur && cur.kind === 'two' && want === 'two' && !first) { this.rackTo(who); cur.dur += 4; this.lastSpeaker = who; return; }
    if (cur && first && cur.kind === want) { this.focusOn = who; this.lastSpeaker = who; return; }
    this.cut(want, on, false, heavy);
    this.focusOn = want === 'two' ? who : on; // r9-story: (no wide here any more)
    this.lastSpeaker = who;
  }

  /** how far apart the two faces stand (metres, across the floor) */
  private apart(): number {
    const A = this.eyeOf('you', _a), B = this.eyeOf('npc', _b);
    return Math.hypot(B.x - A.x, B.z - A.z);
  }

  private rackTo(who: Speaker): void {
    if (this.focusOn === who) return;
    this.rackFrom.copy(this.focus);
    this.focusOn = who;
    this.rackT = 0;
  }

  /** a hard cut to a shot (or, the first one, a blend from the player's eyes) */
  private cut(kind: ShotKind, on: Speaker, keepBlend: boolean, heavy = false): void {
    // a person who isn't there (a thing): everything is an insert
    if (this.npc?.kind === 'thing' && kind !== 'insert') kind = 'insert';
    const prev = this.cur;
    this.cur = { kind, on, t: 0, dur: kind === 'close' ? 7 : 5, heavy, drift: (Math.random() - 0.5) * 2, seed: Math.random() * 10 };
    this.unhide(); // r7-faces: props hidden for the last shot come back
    this.last = kind;
    this.focusOn = on;
    this.rackT = 1;
    // a shot that can't see its subject (a wall, a shelf, a trunk) gives way to one that can
    const order: ShotKind[] = [kind, ...(['ots', 'close', 'rev', 'two', 'wide'] as ShotKind[]).filter((k) => k !== kind)]; // r9-story: faces before the two-shot
    search: for (const k of order) {
      if (this.npc?.kind !== 'person' && k !== 'insert') break;
      // a new line is a cut: a stand-in for a blocked shot must not be the shot already on screen
      if (k !== kind && prev && k === prev.kind) continue;
      this.cur.kind = k;
      const marks = k === 'close' || k === 'react' ? CLOSE_MARKS.length : 1;
      // r7-faces: a mark with a clear view first; failing that, the least blocked one (the lens widens to keep the head)
      for (const need of marks > 1 ? [0.88, 0.5] : [0.55]) {
        this.needClear = need;
        for (let v = 0; v < marks; v++) { this.cur.v = v; if (this.aim(0, true, true)) break search; }
      }
      this.cur.v = 0;
    }
    this.last = this.cur.kind;
    void keepBlend;
  }

  // ------------------------------------------------------------------------------------------------ the shots
  private eyeOf(who: Speaker, out: THREE.Vector3): THREE.Vector3 {
    if (who === 'npc') {
      const n = this.npc;
      if (!n) return out.copy(this.g.player.pos).setY(this.g.player.pos.y + 1.6);
      if (n.kind === 'thing') return n.obj ? n.obj.getWorldPosition(out) : out.copy(n.at);
      return headEye(n.model, out);
    }
    const y = this.youM;
    if (y) return headEye(y, out);
    return out.copy(this.g.player.pos).setY(this.g.player.pos.y + 1.62);
  }

  /** where the camera wants to be (camPos, camLook, fov); false when the subject can't be seen from there */
  private aim(dt: number, snap = false, probe = false): boolean {
    const s = this.cur;
    if (!s) return false;
    if (this.creatureBeat) return this.aimCreature(dt, snap);
    const A = this.eyeOf('you', _a), B = this.eyeOf('npc', _b);
    _f.copy(B).sub(A).setY(0);
    const L = Math.max(0.6, _f.length());
    _f.multiplyScalar(1 / L);
    _r.crossVectors(_f, UP).normalize().multiplyScalar(this.side);
    const k = Math.min(1, s.t / Math.max(1, s.dur));
    const sc = 1;
    let mm = 50;
    const pos = _c, look = _l;
    const subj = s.on === 'you' ? A : B;
    switch (s.kind) {
      case 'wide': {
        // establishing: back and up, both of them small against where they are; a slow crane down
        _s.copy(A).lerp(B, 0.5);
        pos.copy(_s).addScaledVector(_r, L * 0.8 + 3.1).addScaledVector(_f, -1.2);
        pos.y = _s.y + 0.55 - 0.3 * easeOut(k);
        look.copy(_s).addScaledVector(UP, -0.3);
        mm = 26 + 4 * easeOut(k);
        break;
      }
      case 'two': {
        // profile two-shot: both faces at the edges of the frame, a slow push
        _s.copy(A).lerp(B, 0.5);
        // r8b-story: closer and longer, so the faces read (two people across a counter are not a landscape)
        const d = L * 0.7 + 0.85 - 0.2 * easeOut(k);
        pos.copy(_s).addScaledVector(_r, d);
        pos.y = _s.y - 0.06;
        look.copy(_s).addScaledVector(UP, -0.06);
        mm = 38;
        break;
      }
      case 'ots': {
        // over your shoulder onto them: your stand-in's shoulder soft at the frame edge, them on the far third
        pos.copy(A).addScaledVector(_f, -0.46).addScaledVector(_r, 0.38 * sc).addScaledVector(UP, 0.03);
        pos.addScaledVector(_f, 0.12 * easeOut(k));
        look.copy(B).addScaledVector(_r, -0.3).addScaledVector(UP, -0.05);
        mm = 46;
        break;
      }
      case 'rev': {
        // the reverse: over their shoulder onto you (same side of the line)
        pos.copy(B).addScaledVector(_f, 0.46).addScaledVector(_r, 0.38 * sc).addScaledVector(UP, 0.03);
        pos.addScaledVector(_f, -0.12 * easeOut(k));
        look.copy(A).addScaledVector(_r, -0.3).addScaledVector(UP, -0.05);
        mm = 46;
        break;
      }
      case 'close':
      case 'react': {
        // a close-up from just off the other one's eyeline; on lines that land, a slow dolly in
        const other = s.on === 'you' ? B : A;
        _w.copy(other).sub(subj).setY(0).normalize();
        const push = s.heavy ? 0.28 * ease(Math.min(1, s.t / 7)) : 0.07 * easeOut(k);
        const dist = (s.kind === 'react' ? 1.2 : 1.12) - push; // r7-faces: room for the whole head inside the letterbox
        const [ms, mu] = CLOSE_MARKS[s.v ?? 0] ?? CLOSE_MARKS[0];
        pos.copy(subj).addScaledVector(_w, dist).addScaledVector(_r, ms).addScaledVector(UP, mu);
        look.copy(subj).addScaledVector(_r, 0.04).addScaledVector(UP, -0.03); // r7-faces: the crown stays in frame
        mm = s.kind === 'react' ? 62 : 68;
        break;
      }
      case 'insert': {
        // on a thing: from your side, close, a slow push
        const at = B;
        _w.copy(A).sub(at).setY(0);
        if (_w.lengthSq() < 1e-4) _w.set(0, 0, 1);
        _w.normalize();
        const dist = 0.9 - 0.15 * easeOut(k);
        pos.copy(at).addScaledVector(_w, dist).addScaledVector(UP, 0.35);
        look.copy(at);
        mm = 50;
        break;
      }
      default: break;
    }
    // while you decide what to say, the camera leans in on them
    if (this.chooseT > 0) pos.lerp(look, Math.min(0.14, ease(Math.min(1, this.chooseT / 5)) * 0.14));
    // a breath of handheld
    const ht = this.hh + this.t;
    pos.x += Math.sin(ht * 0.61 + s.seed) * 0.006 + Math.sin(ht * 1.37) * 0.003;
    pos.y += Math.sin(ht * 0.83 + s.seed * 2) * 0.005;
    look.x += Math.sin(ht * 0.47 + s.seed) * 0.008;
    look.y += Math.sin(ht * 0.71) * 0.005;
    // never into the ground, never through a wall
    // (indoors the floor is the floor: a store dug into a slope has the hillside above its back room)
    if (!this.placeAround(pos)) pos.y = Math.max(pos.y, heightAt(pos.x, pos.z) + 0.35);
    const target = s.kind === 'two' || s.kind === 'wide' ? (this.focusOn === 'you' ? A : B) : subj;
    // r7-faces: a small prop in the way of a face shot (a till, a jar, a lamp) is hidden for the shot, the way a crew
    // would move it; a close-up that would still be pulled in (and crop the head) gives way to another mark or shot
    const faceShot = s.kind === 'close' || s.kind === 'react' || s.kind === 'ots' || s.kind === 'rev' || s.kind === 'two'; // r8b-story: 'two' too
    if (probe) this.toHide.length = 0;
    let clear = this.clearSight(target, pos, probe && faceShot);
    // a face is more than its eyes: on a close framing the mouth must be clear too (a till, a shelf, a jar)
    if (probe && faceShot && clear > 0.55) {
      _s.copy(target); _s.y -= 0.085;
      _l2.copy(pos); _l2.y -= 0.085;
      clear = Math.min(clear, this.clearSight(_s, _l2, true));
      // r8b-story: face and shoulders: what stands in front of the chest (a till, the jars on a counter) is lifted out
      // too (it does not move the lens: a counter edge below the face is fine to shoot over)
      _s.copy(target); _s.y -= 0.3;
      _l2.copy(pos); _l2.y -= 0.3;
      this.clearSight(_s, _l2, true);
    }
    this.lastProbe = { kind: s.kind, clear, y: pos.y };
    // a close-up the set pulls the lens in on keeps its framing with a wider lens (never a cropped head)
    const closeKind = s.kind === 'close' || s.kind === 'react';
    if (closeKind && clear < 0.999) {
      mm = Math.max(20, mm * Math.max(clear, 0.3) * 0.85);
      // up close the lens sees less above the eyes (and the letterbox takes more): aim at the eyes, so the crown stays in
      look.addScaledVector(UP, 0.1 * (1 - clear));
      this.camLook.copy(look);
    }
    const need = closeKind ? this.needClear : 0.55;
    if (probe && clear < need && s.kind !== 'insert') { this.toHide.length = 0; return false; }
    if (probe) for (const o of this.toHide) if (o.visible) { o.visible = false; this.hiddenNow.push(o); }
    this.camPos.copy(pos); this.camLook.copy(look);
    this.fov = mmToFov(mm);
    if (snap) this.fovNow = this.fov;
    return true;
  }
  private fovNow = 40;

  private aimCreature(dt: number, snap: boolean): boolean {
    const c = this.creatureBeat!, s = this.cur!;
    c.head.getWorldPosition(this.focus);
    c.obj.getWorldDirection(_f); _f.y = 0;
    if (_f.lengthSq() < 1e-4) _f.set(0, 0, 1);
    _f.normalize();
    _w.copy(this.g.player.pos); _w.y += 1.6;
    _w.sub(this.focus).setY(0).normalize();
    const dir = _f.dot(_w) < -0.3 ? _w : _f.multiplyScalar(0.55).addScaledVector(_w, 0.45).normalize();
    const dist = THREE.MathUtils.clamp(c.size * 0.75, 1.1, 3.6) * THREE.MathUtils.lerp(1, 0.86, Math.min(1, s.t / Math.max(0.5, c.hold)));
    const want = _c.copy(this.focus).addScaledVector(dir, dist);
    want.y += 0.16 * dist + 0.12;
    want.y = Math.max(want.y, heightAt(want.x, want.z) + 0.8);
    this.clearSight(this.focus, want);
    this.camPos.copy(want); this.camLook.copy(this.focus);
    this.fov = THREE.MathUtils.lerp(24, 19, Math.min(1, s.t / Math.max(0.5, c.hold)));
    if (snap) this.fovNow = this.fov;
    void dt;
    return true;
  }

  /** a counter, a shelf, a wall or a trunk between the face and the lens pulls the camera in; the share left (0..1) */
  private toHide: THREE.Object3D[] = [];
  private needClear = 0.88;
  private hiddenNow: THREE.Object3D[] = [];
  private unhide(): void { for (const o of this.hiddenNow) o.visible = true; this.hiddenNow.length = 0; }
  private clearSight(subject: THREE.Vector3, want: THREE.Vector3, hideSmall = false): number {
    _w.copy(want).sub(subject);
    const L = _w.length();
    if (L < 1e-3) return 1;
    _w.multiplyScalar(1 / L);
    let toi = Infinity;
    // inside a building, what the lens would SEE in the way (a place's own meshes: walls, shelves, beams), not its
    // colliders (an invisible barrier keeps you out from behind the counter, and must not shove the camera into
    // the storekeeper's face); outdoors, the world's solid colliders (trunks, rocks, the ground)
    const place = this.placeAround(subject);
    if (place) {
      this.ray.set(subject, _w); this.ray.near = 0.05; this.ray.far = L;
      this.hits.length = 0;
      this.ray.intersectObject(place, true, this.hits);
      for (const h of this.hits) {
        if (h.distance >= toi) continue;
        // r7-faces: a prop in front of the face (even one too small to stop the lens) is lifted out of a face shot
        if (hideSmall && smallProp(h.object)) { if (!this.toHide.includes(h.object)) this.toHide.push(h.object); continue; }
        if (!seen(h.object)) continue;
        toi = h.distance; break;
      }
    } else {
      try { const hit = physics.ray(subject, _w, L, SOLID); if (hit) toi = hit.toi; } catch { /* no physics */ }
    }
    if (!isFinite(toi)) return 1;
    const keep = Math.max(0.25, toi - 0.15) / L;
    want.sub(subject).multiplyScalar(Math.min(1, keep)).add(subject);
    return keep;
  }
  private ray = new THREE.Raycaster();
  private hits: THREE.Intersection[] = [];
  /** the building group a point is in or right by (the store, the cabin), if any */
  private placeAround(p: THREE.Vector3): THREE.Object3D | null {
    const g = this.g as unknown as { store?: { group: THREE.Group } | null; cabin?: { group: THREE.Group } | null };
    for (const pl of [g.store, g.cabin]) {
      const grp = pl?.group;
      if (!grp) continue;
      const b = (grp.userData.__bounds as THREE.Box3 | undefined) ?? (grp.userData.__bounds = new THREE.Box3().setFromObject(grp).expandByScalar(1.5));
      if (b.containsPoint(p)) return grp;
    }
    return null;
  }

  // ------------------------------------------------------------------------------------------------ every frame
  /** late update: after the world moved, before the frame renders */
  update(dt: number): void {
    if (this.phase === 'off') { this.fx(0); return; }
    const g = this.g, cam = g.camera;
    this.t += dt;
    if (this.cur) this.cur.t += dt;
    this.chooseT = this.choosing ? this.chooseT + dt : Math.max(0, this.chooseT - dt * 4);
    this.aim(dt);
    if (this.phase === 'in') { this.k = Math.min(1, this.k + dt / this.dur.in); if (this.k >= 1) this.phase = 'hold'; }
    else if (this.phase === 'out') this.k = Math.max(0, this.k - dt / this.dur.out);
    else if (this.creatureBeat && this.cur && this.cur.t > this.creatureBeat.hold + this.dur.in) this.release();
    const e = ease(this.k);
    // the shot's own pose; cuts are hard, the lens eases a touch within a shot
    _m.lookAt(this.camPos, this.camLook, UP);
    _q.setFromRotationMatrix(_m);
    this.fovNow += (this.fov - this.fovNow) * Math.min(1, dt * 3);
    if (this.phase === 'out') {
      // back to your eyes from wherever the last shot was
      cam.position.copy(this.from.pos).lerp(this.lastPos, e);
      cam.quaternion.copy(this.from.q).slerp(this.lastQ, e);
      const f = THREE.MathUtils.lerp(this.from.fov, this.lastFov, e);
      if (Math.abs(cam.fov - f) > 1e-3) { cam.fov = f; cam.updateProjectionMatrix(); }
    } else {
      cam.position.copy(this.from.pos).lerp(this.camPos, e);
      cam.quaternion.copy(this.from.q).slerp(_q, e);
      const f = THREE.MathUtils.lerp(this.from.fov, this.fovNow, e);
      if (Math.abs(cam.fov - f) > 1e-3) { cam.fov = f; cam.updateProjectionMatrix(); }
    }
    cam.updateMatrixWorld(true);
    // your stand-in shows once the lens is out of its head
    const y = this.youM;
    if (y && this.npc?.kind === 'person') {
      const show = cam.position.distanceTo(this.eyeOf('you', _v)) > 0.42;
      if (show !== this.youShown) { this.youShown = show; y.root.visible = show; }
      if (show) {
        const n = this.npc.model;
        y.anim.lookAt(headEye(n, _v));
        const yaw = Math.atan2(n.root.position.x - y.root.position.x, n.root.position.z - y.root.position.z);
        y.root.rotation.y += wrap(yaw - y.root.rotation.y) * Math.min(1, dt * 4);
        y.anim.update(dt);
      }
    } else if (y && this.youShown) { this.youShown = false; y.root.visible = false; }
    // the focus: on the face that matters, racking across when the speaker changes
    const fp = this.creatureBeat ? this.focus : this.eyeOf(this.focusOn, _v);
    if (this.rackT < 1) { this.rackT = Math.min(1, this.rackT + dt / 0.7); this.focus.copy(this.rackFrom).lerp(fp, ease(this.rackT)); }
    else this.focus.copy(fp);
    // the viewmodel stays out of the shot
    const arms = g.arms as unknown as { object?: THREE.Object3D } | null;
    if (arms?.object && e > 0.02) arms.object.visible = false;
    // the grade: a cryptid darker; a person a touch richer
    if (this.creatureBeat) {
      g.R.grade.saturation *= 1 - 0.3 * e;
      if (this.creatureBeat.fx) this.creatureBeat.fx.shine.value = Math.max(this.creatureBeat.fx.shine.value, 2.6 * e);
    }
    const fl = g.flashlight;
    if (fl) fl.intensity = Math.max(fl.intensity, (this.creatureBeat ? 45 : g.sky.darkness > 0.5 ? 5 : 0) * e);
    this.faceLight(e); // r7-faces
    this.fx(e);
    // input: E / click for the next line; step away (WASD, Esc, losing the mouse) to leave
    if (this.phase === 'hold' && this.npc && !this.creatureBeat && !this.choosing) {
      this.grace -= dt;
      if (this.grace <= 0) {
        if (input.pressed('KeyE') || input.pressed('Mouse0') || input.pressed('Space') || input.pressed('Enter')) this.onAdvance?.();
        else if (input.pressed('Escape') || input.pressed('KeyW') || input.pressed('KeyS') || input.pressed('KeyA') || input.pressed('KeyD') || (this.wasLocked && !input.locked)) this.release();
      }
    }
    if (this.phase === 'out' && this.k <= 0) this.end();
  }

  private end(): void {
    const g = this.g, cam = g.camera;
    cam.position.copy(this.from.pos); cam.quaternion.copy(this.from.q); cam.fov = this.from.fov; cam.updateProjectionMatrix();
    this.phase = 'off';
    this.faceLight(0); // r7-faces: lamps back as they were, the key off
    this.unhide(); // r7-faces
    this.npc = null; this.cur = null; this.creatureBeat = null; this.choosing = false;
    if (this.youM) { this.youM.root.visible = false; this.youShown = false; this.youM.anim.talking = false; }
    if (this.tookMode && g.mode === 'cutscene') g.mode = 'walk';
    this.tookMode = false;
    this.fx(0);
    const cb = this.onEnd; this.onEnd = null; this.onAdvance = null;
    cb?.();
  }

  private mount(): void {
    if (this.root || typeof document === 'undefined') return;
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    const r = (this.root = document.createElement('div'));
    r.id = 'talk-fx';
    this.dofEl = document.createElement('div'); this.dofEl.className = 'dof';
    const vig = document.createElement('div'); vig.className = 'vig';
    const bt = document.createElement('div'); bt.className = 'bar t';
    const bb = document.createElement('div'); bb.className = 'bar b';
    this.vigEl = vig;
    this.bars = [bt, bb];
    r.append(this.dofEl, vig, bt, bb);
    document.body.appendChild(r);
  }

  /** the overlay: vignette, depth of field around the face in focus, letterbox, the grade */
  private fx(e: number): void {
    const g = this.g;
    if (e > 0) {
      if (this.baseVig === null) { this.baseVig = g.R.grade.vignette; this.baseExp = g.R.grade.exposure; }
      g.R.grade.vignette = this.baseVig + e * (this.isCreature ? 0.6 : 0.25);
      if (this.isCreature) g.R.grade.exposure = (this.baseExp ?? 1) * (1 - 0.15 * e);
    } else if (this.baseVig !== null) { g.R.grade.vignette = this.baseVig; g.R.grade.exposure = this.baseExp ?? g.R.grade.exposure; this.baseVig = null; this.baseExp = null; }
    if (e === 0 && this.lastE === 0) return;
    this.lastE = e;
    const cls = e > 0.05;
    if (cls !== this.bodyCls && typeof document !== 'undefined') { this.bodyCls = cls; document.body.classList.toggle('talk-closeup', cls); }
    if (!this.root) return;
    this.root.style.opacity = e > 0 ? '1' : '0';
    const rc = this.isCreature ? 'creature' : '';
    if (this.root.className !== rc) this.root.className = rc;
    const bs = `scaleY(${e.toFixed(3)})`;
    for (const b of this.bars) if (b.style.transform !== bs) b.style.transform = bs;
    if (this.vigEl) this.vigEl.style.opacity = e.toFixed(2);
    if (this.dofEl) {
      const on = this.dofEnabled && e > 0.01 && this.cur?.kind !== 'wide';
      this.dofEl.style.display = on ? '' : 'none';
      if (on) {
        const cam = g.camera;
        _v.copy(this.focus).project(cam);
        const x = ((_v.x * 0.5 + 0.5) * 100).toFixed(1), y = ((-_v.y * 0.5 + 0.5) * 100).toFixed(1);
        // the sharp ellipse: about a head and shoulders at the focus distance
        const d = Math.max(0.3, this.focus.distanceTo(cam.position));
        const frac = 0.34 / (2 * d * Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2));
        const ry = THREE.MathUtils.clamp(frac * 100 * 1.25, 10, 140), rx = THREE.MathUtils.clamp(ry * 0.85 * (innerHeight / innerWidth), 7, 110);
        const r = this.isCreature ? '30% 34%' : `${rx.toFixed(1)}% ${ry.toFixed(1)}%`;
        const mask = `radial-gradient(ellipse ${r} at ${x}% ${y}%, transparent 60%, rgba(0,0,0,.6) 82%, black 100%)`;
        if (mask !== this.lastMask) { this.lastMask = mask; this.dofEl.style.maskImage = mask; this.dofEl.style.setProperty('-webkit-mask-image', mask); }
        const o = Math.min(1, e * 1.4).toFixed(2);
        if (this.dofEl.style.opacity !== o) this.dofEl.style.opacity = o;
      }
    }
  }
}

const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const _bs = new THREE.Sphere();
/** something the lens would really be stopped by: drawn, and bigger than a jar on a shelf */
function seen(o: THREE.Object3D): boolean {
  for (let p: THREE.Object3D | null = o; p; p = p.parent) if (!p.visible) return false;
  const m = o as THREE.Mesh;
  if (!m.isMesh || !m.geometry) return false;
  // dust motes, light shafts, glass, decals: the lens sees through them
  const mat = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.Material | undefined;
  if (!mat || mat.transparent || !mat.depthWrite || !mat.visible) return false; // r7-faces: hit boxes don't block a lens
  if (!m.geometry.boundingSphere) m.geometry.computeBoundingSphere();
  _bs.copy(m.geometry.boundingSphere!).applyMatrix4(m.matrixWorld);
  return _bs.radius > 0.35;
}

/** r7-faces: a prop a crew could lift out of the shot (not a wall, shelf or counter, not an instanced crowd of things) */
function smallProp(o: THREE.Object3D): boolean {
  const m = o as THREE.Mesh;
  if (!m.isMesh || (m as THREE.InstancedMesh).isInstancedMesh || (m as THREE.SkinnedMesh).isSkinnedMesh || !m.visible) return false;
  const mat = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.Material | undefined;
  if (!mat || mat.transparent || !mat.visible || /^human|^head|^body|^hair|^eye/.test(m.name)) return false;
  if (!m.geometry.boundingSphere) m.geometry.computeBoundingSphere();
  _bs.copy(m.geometry.boundingSphere!).applyMatrix4(m.matrixWorld);
  return _bs.radius < 0.6;
}

/** a person's eyes: a little above the head joint, a little forward */
function headEye(m: HumanModel, out: THREE.Vector3): THREE.Vector3 {
  const sc = m.height / 1.75;
  m.bones.head.getWorldPosition(out);
  out.y += 0.085 * sc;
  const yaw = m.root.rotation.y;
  out.x += Math.sin(yaw) * 0.04 * sc; out.z += Math.cos(yaw) * 0.04 * sc;
  return out;
}

/** a creature's head: a bone or object named like one */
export function findHead(obj: THREE.Object3D): THREE.Object3D | null {
  let best: THREE.Object3D | null = null;
  obj.traverse((o) => { if (!best && /^head$/i.test(o.name)) best = o; });
  if (!best) obj.traverse((o) => { if (!best && /head|skull/i.test(o.name)) best = o; });
  return best;
}
