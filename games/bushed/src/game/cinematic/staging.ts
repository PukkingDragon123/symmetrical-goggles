// r13-opening: the first night's set dressing and stand-ins, placed beat by beat by the prologue (stories/prologue.ts):
//
//   cabinPt(g, x, y, z) / cabinGround(g, x, z)   the cabin's own frame (metres, +Z out of the front door) in the world
//   washTub(g)            Pépère's wash tub upside down by the porch steps; the spare key is under it
//   tableForTwo(g)        two enamel plates and two mugs on his table; one mug is still warm (a thread of steam)
//   Prints                long bare prints in the mud (narrow heel, three long toes, claw pricks) and a hand on a pane
//   Actor                 the Hidebehind (creatures/cryptids) held on a string: show / pose / hide; it never thinks
//   fuelCan(g)            Gérard's jerrycan in the truck bed, carried in both hands
//   powerRig(g)           the cabin's power as the night needs it: game.home (src/world/power, r13-night) when it is
//                         installed, else a stand-in breaker panel, lamp flicker and a generator by the woodshed
import * as THREE from 'three';
import type { Game } from '../game';
import { SPOTS, heightAt } from '../../world/layout';
import { registerInteractable, unregisterInteractable, registerDropTarget, unregisterDropTarget, type InteractCtx } from '../interact';
import { loadProp } from '../../places/props';
import { buildProduct } from '../../places/products';
import { Hidebehind, hidebehindModelAsync } from '../../creatures/cryptids';
import type { CreatureCtx } from '../../creatures/types';
import { puffs } from '../../gfx/particles';
import { homeInstalled } from '../../world/power/api';
import { cue, type Hum } from './sfx';
import { input } from '../../core/input'; // r13-opening: the real generator's cord pulls

// ---------------------------------------------------------------------------------------------- the cabin's frame
const _m = new THREE.Matrix4();
/** a point in the cabin's frame (cabin.json: +Z out of the door, y up from the ground under the cabin) */
export function cabinPt(g: Game, x: number, y: number, z: number, out = new THREE.Vector3()): THREE.Vector3 {
  const grp = g.cabin?.group;
  if (grp) { grp.updateWorldMatrix(true, false); return out.set(x, y, z).applyMatrix4(grp.matrixWorld); }
  const c = SPOTS.cabin, r = -0.6, cs = Math.cos(r), sn = Math.sin(r);
  return out.set(c.x + x * cs + z * sn, heightAt(c.x, c.z) + y, c.z - x * sn + z * cs);
}
/** the ground (terrain) under a point in the cabin's frame */
export function cabinGround(g: Game, x: number, z: number, lift = 0, out = new THREE.Vector3()): THREE.Vector3 {
  cabinPt(g, x, 0, z, out);
  out.y = heightAt(out.x, out.z) + lift;
  return out;
}
/** a direction in the cabin's frame, in the world */
export function cabinDir(g: Game, x: number, y: number, z: number, out = new THREE.Vector3()): THREE.Vector3 {
  const grp = g.cabin?.group;
  out.set(x, y, z);
  if (grp) { grp.updateWorldMatrix(true, false); out.transformDirection(_m.extractRotation(grp.matrixWorld)); }
  else out.applyAxisAngle(new THREE.Vector3(0, 1, 0), -0.6);
  return out.normalize();
}
/** the cabin's yaw (radians, about +Y) */
export const cabinYaw = (g: Game): number => g.cabin?.group.rotation.y ?? -0.6;

/** everything this module puts in the world, so the end of the night can take it away again */
const placed = new Set<THREE.Object3D>();
function put(g: Game, o: THREE.Object3D, parent?: THREE.Object3D): THREE.Object3D {
  (parent ?? g.scene).add(o);
  placed.add(o);
  return o;
}
export function strike(o: THREE.Object3D | null | undefined): void {
  if (!o) return;
  unregisterInteractable(o);
  unregisterDropTarget(o);
  o.removeFromParent();
  placed.delete(o);
}

// ---------------------------------------------------------------------------------------------- the key under the tub
/** the wash tub, upside down left of the porch steps, the spare key under it. `lifted` resolves when it's turned over */
export function washTub(g: Game): { tub: THREE.Object3D; key: THREE.Object3D; lifted: () => boolean; taken: () => boolean } {
  const at = cabinGround(g, -2.15, 6.25);
  const tub = put(g, new THREE.Group());
  tub.name = 'r13_washtub';
  tub.position.copy(at);
  tub.rotation.y = cabinYaw(g) + 0.4;
  // a stand-in hull (the real tub arrives from the prop cache a moment later): the ray can find it from the start
  const hit = new THREE.Mesh(new THREE.CylinderGeometry(0.31, 0.27, 0.36, 10), new THREE.MeshBasicMaterial({ visible: false }));
  hit.position.y = 0.18;
  tub.add(hit);
  loadProp('wooden_bucket_02' as never).then((m) => {
    m.rotation.x = Math.PI;               // upside down: the rim in the mud
    m.position.y = 0.35;
    m.traverse((o) => { const me = o as THREE.Mesh; if (me.isMesh) { me.castShadow = true; me.receiveShadow = true; } });
    tub.add(m);
  }).catch(() => {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.26, 0.34, 12, 1, true), new THREE.MeshStandardMaterial({ color: 0x5a4330, roughness: 0.8, side: THREE.DoubleSide }));
    m.position.y = 0.17;
    tub.add(m);
  });
  // the key: a little brass key on a loop of baler twine
  const key = put(g, new THREE.Group());
  key.name = 'r13_key';
  const brass = new THREE.MeshStandardMaterial({ color: 0xb08a3c, metalness: 0.7, roughness: 0.35 });
  const bow = new THREE.Mesh(new THREE.TorusGeometry(0.014, 0.004, 5, 10), brass);
  const shank = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.006, 0.006), brass);
  shank.position.x = 0.038;
  const bit = new THREE.Mesh(new THREE.BoxGeometry(0.008, 0.006, 0.014), brass);
  bit.position.set(0.058, 0, 0.008);
  const twine = new THREE.Mesh(new THREE.TorusGeometry(0.03, 0.002, 4, 12), new THREE.MeshStandardMaterial({ color: 0xc9a46a, roughness: 1 }));
  twine.position.x = -0.03;
  key.add(bow, shank, bit, twine);
  for (const c of key.children) c.rotation.x = -Math.PI / 2;
  // a bigger invisible grip so the ray finds it in the mud
  const kh = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.06, 0.12), new THREE.MeshBasicMaterial({ visible: false }));
  key.add(kh);
  key.position.copy(at).add(new THREE.Vector3(0, 0.012, 0));
  key.rotation.y = 0.7;
  key.visible = false;
  let lifted = false, taken = false;
  registerInteractable(tub, {
    kind: 'custom', reach: 2.4,
    label: () => (lifted ? '' : 'Lift the wash tub'),
    use: () => {
      if (lifted) return;
      lifted = true;
      g.sound('wood_pickup', at, 0.8);
      // it tips over onto its side, away from you
      const away = new THREE.Vector3().subVectors(at, g.player.pos).setY(0).normalize();
      const t0 = performance.now();
      const p0 = tub.position.clone(), r0 = tub.rotation.clone();
      const axis = new THREE.Vector3(away.z, 0, -away.x);
      const q0 = tub.quaternion.clone();
      const tick = () => {
        const k = Math.min(1, (performance.now() - t0) / 450);
        const e = k * k * (3 - 2 * k);
        tub.quaternion.copy(q0).premultiply(new THREE.Quaternion().setFromAxisAngle(axis, e * 1.35));
        tub.position.copy(p0).addScaledVector(away, e * 0.45).setY(p0.y + Math.sin(e * Math.PI) * 0.12);
        if (k < 1) requestAnimationFrame(tick); else { void r0; g.sound('foot_mud', tub.position, 0.7); }
      };
      tick();
      key.visible = true;
    },
  });
  registerInteractable(key, {
    kind: 'pickup', reach: 2.2,
    label: () => (key.visible && !taken ? 'Take the key' : ''),
    use: () => { if (!key.visible || taken) return; taken = true; strike(key); g.sound('pickup', undefined, 0.6); },
  });
  return { tub, key, lifted: () => lifted, taken: () => taken };
}

// ---------------------------------------------------------------------------------------------- the table set for two
/** two plates, two mugs, two forks on his table; the far mug steams. Returns the second place (the note goes under it) */
export function tableForTwo(g: Game): { group: THREE.Object3D; second: THREE.Object3D; steam: (on: boolean) => void; dispose: () => void } {
  const grp = put(g, new THREE.Group());
  grp.name = 'r13_table_for_two';
  const top = 1.32;                       // the table's top (cabin frame)
  const place = (x: number, z: number, mugX: number, mugZ: number): THREE.Group => {
    const p = new THREE.Group();
    const plate = buildProduct('enamel_plate');
    plate.position.copy(cabinPt(g, x, top + 0.004, z));
    plate.rotation.y = cabinYaw(g);
    const mug = buildProduct('enamel_mug');
    mug.position.copy(cabinPt(g, mugX, top + 0.002, mugZ));
    mug.rotation.y = cabinYaw(g) + 1.1;
    const fork = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.004, 0.17), new THREE.MeshStandardMaterial({ color: 0x9aa0a6, metalness: 0.8, roughness: 0.35 }));
    fork.position.copy(cabinPt(g, x + 0.02, top + 0.004, z + 0.15));
    fork.rotation.y = cabinYaw(g) + 0.05;
    p.add(plate, mug, fork);
    for (const o of [plate, mug, fork]) o.traverse((q) => { const me = q as THREE.Mesh; if (me.isMesh) { me.castShadow = true; me.receiveShadow = true; } });
    return p;
  };
  // the table runs along the left wall (x -2.49..-1.69, z -1.0..0.36): one place faces the window, one the room
  const mine = place(-1.92, -0.62, -1.8, -0.86);
  const second = place(-2.26, 0.0, -2.38, 0.22);
  grp.add(mine, second);
  const mugPos = cabinPt(g, -2.38, top + 0.11, 0.22);
  let steaming = true, t = 0;
  const tick = (dt: number) => {
    t -= dt;
    if (!steaming || t > 0) return;
    t = 0.32;
    puffs.emit(mugPos, new THREE.Vector3(0, 0.05, 0), { size: 0.035, grow: 2.6, life: 2.4, color: new THREE.Color(0.86, 0.86, 0.88), alpha: 0.18, rise: 0.12, spread: 0.01 });
  };
  g.updaters.push(tick);
  return {
    group: grp, second,
    steam: (on) => { steaming = on; },
    dispose: () => { const i = g.updaters.indexOf(tick); if (i >= 0) g.updaters.splice(i, 1); },
  };
}

// ---------------------------------------------------------------------------------------------- prints and a hand
let footTex: THREE.CanvasTexture | null = null;
let handTex: THREE.CanvasTexture | null = null;
function canvasTex(w: number, h: number, paint: (c: CanvasRenderingContext2D) => void): THREE.CanvasTexture {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  paint(cv.getContext('2d')!);
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  t.magFilter = THREE.NearestFilter; t.minFilter = THREE.LinearMipmapLinearFilter;
  return t;
}
/** a bare, long, narrow foot pressed into wet mud: a pinched heel, a long sole, three long toes ending in claw pricks */
function foot(): THREE.CanvasTexture {
  return footTex ??= canvasTex(16, 48, (c) => {
    c.fillStyle = 'rgba(16,11,8,0.88)';
    c.beginPath(); c.ellipse(8, 41, 3.2, 5, 0, 0, Math.PI * 2); c.fill();           // heel
    c.beginPath(); c.ellipse(8.5, 29, 3.4, 9, 0.05, 0, Math.PI * 2); c.fill();      // sole
    c.beginPath(); c.ellipse(8.5, 19, 5.2, 4, 0, 0, Math.PI * 2); c.fill();         // ball
    for (const [x0, a, len] of [[4.5, -0.32, 12], [8.5, -0.02, 15], [12.5, 0.3, 12]] as const) {
      c.save(); c.translate(x0, 17); c.rotate(a);
      c.fillRect(-1.2, -len, 2.4, len);
      c.fillStyle = 'rgba(6,4,3,0.95)'; c.fillRect(-0.5, -len - 3, 1, 3);          // a claw prick past the toe
      c.fillStyle = 'rgba(16,11,8,0.88)';
      c.restore();
    }
    // standing water in the deepest part, catching the light
    c.fillStyle = 'rgba(150,160,172,0.45)';
    c.fillRect(7, 26, 1, 6); c.fillRect(9, 38, 1, 3); c.fillRect(8, 18, 2, 1);
  });
}
/** a long hand smeared on glass: four long fingers, a narrow palm, mud and wet */
function hand(): THREE.CanvasTexture {
  return handTex ??= canvasTex(32, 72, (c) => {
    c.fillStyle = 'rgba(52,40,30,0.86)'; // r13-opening: denser mud (0.7 read as a smudge against the lit pane)
    c.beginPath(); c.ellipse(16, 54, 6.5, 10, 0, 0, Math.PI * 2); c.fill();
    for (const [x, top, a] of [[9, 4, -0.16], [14, 0, -0.04], [19, 2, 0.06], [24, 8, 0.18]] as const) {
      c.save(); c.translate(x, 46); c.rotate(a);
      c.fillRect(-1.5, -(46 - top), 3, 46 - top);
      c.beginPath(); c.arc(0, -(46 - top), 1.5, 0, Math.PI * 2); c.fill();
      c.restore();
    }
    c.save(); c.translate(9, 56); c.rotate(-0.95); c.fillRect(-1.4, -15, 2.8, 15); c.restore();
    // runs where the rain washed it
    c.fillStyle = 'rgba(52,40,30,0.6)';
    for (const x of [12, 15, 19, 22]) c.fillRect(x, 62, 1, 5 + (x % 5));
  });
}
function decal(tex: THREE.Texture, w: number, h: number, opacity: number, unlit = false): THREE.Mesh {
  const base = { map: tex, transparent: true, opacity, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), unlit ? new THREE.MeshBasicMaterial(base) // r13-opening: unlit option
    : new THREE.MeshStandardMaterial({ ...base, roughness: 0.18, metalness: 0 }));
  m.renderOrder = 2;
  m.castShadow = false; m.receiveShadow = true;
  m.raycast = () => {};
  return m;
}

export class Prints {
  readonly group = new THREE.Group();
  constructor(private g: Game) { this.group.name = 'r13_prints'; put(g, this.group); }
  /** prints walking from a to b (alternating feet); `floorY` from `floorFrom` (0..1) on: the porch boards */
  walk(a: THREE.Vector3, b: THREE.Vector3, o: { stride?: number; size?: number; floorY?: number; floorFrom?: number } = {}): THREE.Vector3 {
    const stride = o.stride ?? 1.35, size = o.size ?? 1;
    const dx = b.x - a.x, dz = b.z - a.z, L = Math.hypot(dx, dz) || 1;
    const yaw = Math.atan2(dx, dz), sx = dz / L, sz = -dx / L;
    const n = Math.max(1, Math.floor(L / stride));
    const last = new THREE.Vector3();
    for (let i = 0; i <= n; i++) {
      const k = i / n, side = i % 2 ? 1 : -1;
      const x = a.x + dx * k + sx * side * 0.2, z = a.z + dz * k + sz * side * 0.2;
      const onFloor = o.floorY !== undefined && k >= (o.floorFrom ?? 0);
      const y = onFloor ? o.floorY! + 0.006 : heightAt(x, z) + 0.03;
      const m = decal(foot(), 0.17 * size, 0.5 * size, onFloor ? 0.75 : 0.95);
      m.rotation.set(-Math.PI / 2, yaw + Math.PI + side * 0.12, 0, 'YXZ');
      m.position.set(x, y, z);
      this.group.add(m);
      last.set(x, y, z);
    }
    return last;
  }
  /** a hand on a pane at `at`, facing along `normal` (out of the glass, toward whoever looks at it) */
  hand(at: THREE.Vector3, normal: THREE.Vector3, size = 0.42): THREE.Mesh {
    // r13-opening: unlit: mud pressed on a pane with the light behind it reads as a dark shape whatever the lamps do
    // (lit, the room's lamps turned it a faint tan against the bright glass)
    const m = decal(hand(), size * 0.45, size, 0.95, true);
    m.position.copy(at).addScaledVector(normal, 0.014);
    m.lookAt(at.clone().add(normal));
    m.rotateZ(0.12);
    this.group.add(m);
    return m;
  }
  clear(): void { for (const c of [...this.group.children]) { c.removeFromParent(); const me = c as THREE.Mesh; (me.material as THREE.Material).dispose(); me.geometry.dispose(); } }
}

// ---------------------------------------------------------------------------------------------- the thing
/** the Hidebehind held on a string: it stands where it's put, posed with one of its clips (idle, peek, freeze, walk,
 *  run, vanish), lit only by what lights it; it never runs its own AI */
export class Actor {
  h: Hidebehind | null = null;
  private loading: Promise<void> | null = null;
  private on = false;
  private t = 0;
  private floorY: number | null = null;
  private ctx: CreatureCtx;
  private readonly tick = (dt: number) => this.update(dt);
  /** seconds on show */
  shown = 0;
  constructor(private g: Game) {
    this.ctx = {
      dt: 0, time: 0, hour: 0,
      player: { pos: new THREE.Vector3(), dir: new THREE.Vector3(0, 0, -1), held: 'none', crouch: false, noise: 0, light: false },
      heightAt: (x, z) => this.floorY ?? heightAt(x, z),
      emit: () => {},
    };
    g.updaters.push(this.tick);
  }
  /** load the model (once) and make the actor, hidden */
  ready(): Promise<void> {
    this.loading ??= hidebehindModelAsync().then(() => {
      const h = new Hidebehind({ pos: new THREE.Vector3(0, -60, 0) });
      h.deep = true;
      h.object.visible = false;
      h.object.name = 'r13_hidebehind';
      h.object.userData.storyHidden = true;
      this.g.scene.add(h.object);
      this.h = h;
    }).catch((e) => { console.warn('[r13-opening] hidebehind', e); });
    return this.loading;
  }
  get visible(): boolean { return this.on && !!this.h; }
  /** the model is in (show() does nothing before) */
  get loaded(): boolean { return !!this.h; }
  /** stand it at p facing `face` (a point or a yaw), posed with `clip` */
  show(p: THREE.Vector3, face: THREE.Vector3 | number, clip = 'idle', floorY: number | null = null): void {
    const h = this.h;
    if (!h) return;
    this.floorY = floorY;
    h.pos.set(p.x, floorY ?? heightAt(p.x, p.z), p.z);
    h.heading = typeof face === 'number' ? face : Math.atan2(face.x - p.x, face.z - p.z);
    h.play(clip);
    h.fade.value = 1;
    this.on = true;
    this.shown = 0;
    this.update(0);
  }
  pose(clip: string): void { this.h?.play(clip); }
  face(p: THREE.Vector3): void { const h = this.h; if (h) h.heading = Math.atan2(p.x - h.pos.x, p.z - h.pos.z); }
  hide(): void {
    const h = this.h;
    this.on = false;
    if (!h) return;
    h.object.visible = false;
    h.pos.set(0, -60, 0);
    h.object.position.copy(h.pos);
  }
  /** the angle (rad) between the middle of the view and its chest */
  viewAngle(): number {
    const h = this.h;
    if (!h || !this.on) return Math.PI;
    const cam = this.g.camera, f = new THREE.Vector3(), d = new THREE.Vector3();
    cam.getWorldDirection(f);
    d.copy(h.pos).setY(h.pos.y + 1.6).sub(cam.position).normalize();
    return Math.acos(Math.max(-1, Math.min(1, f.dot(d))));
  }
  dispose(): void {
    this.hide();
    const i = this.g.updaters.indexOf(this.tick);
    if (i >= 0) this.g.updaters.splice(i, 1);
    this.h?.object.removeFromParent();
    this.h = null;
  }
  private update(dt: number): void {
    const h = this.h;
    if (!h || !this.on) return;
    const g = this.g, c = this.ctx;
    this.t += dt; this.shown += dt;
    c.dt = dt; c.time = this.t; c.hour = g.hour;
    c.player.pos.copy(g.player.pos);
    g.camera.getWorldDirection(c.player.dir);
    c.player.light = g.flashOn;
    try { h.update(c); } catch (e) { console.warn('[r13-opening] actor', e); this.hide(); return; }
    h.object.visible = this.on;
  }
}

// ---------------------------------------------------------------------------------------------- Gérard's gas can
interface Truckish { root: THREE.Object3D; tmeta?: { bed?: { z0: number; z1: number; deckY: number } } }
/** the jerrycan Gérard put in the truck bed: carried in the hands (19 kg); `carried()` while it's in them */
export function fuelCan(g: Game, truck: Truckish | null): { can: THREE.Object3D; carried: () => boolean; gone: () => boolean; markGone: () => void } {
  const can = new THREE.Group();
  can.name = 'r13_jerrycan';
  can.userData.itemId = 'jerrycan';
  const hit = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.46, 0.18), new THREE.MeshBasicMaterial({ visible: false }));
  hit.position.y = 0.23;
  can.add(hit);
  loadProp('metal_jerrycan' as never).then((m) => {
    m.traverse((o) => { const me = o as THREE.Mesh; if (me.isMesh) { me.castShadow = true; me.receiveShadow = true; } });
    can.add(m);
    hit.visible = false;
  }).catch(() => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.44, 0.16), new THREE.MeshStandardMaterial({ color: 0x8a2a1c, roughness: 0.6, metalness: 0.3 }));
    m.position.y = 0.22;
    can.add(m);
  });
  if (truck) {
    const B = truck.tmeta?.bed;
    const z = B ? B.z0 + 0.35 : -2.2, y = B ? B.deckY : 0.95;
    can.position.set(0.48, y, z);
    can.rotation.y = 0.25;
    put(g, can, truck.root);
  } else {
    can.position.copy(cabinGround(g, -11.5, 2.2));
    put(g, can);
  }
  const isCarried = () => {
    const h = (g.hands as unknown as { held?: { kind: string; obj?: THREE.Object3D } } | undefined)?.held;
    return h?.kind === 'carry' && h.obj === can;
  };
  let gone = false;
  registerInteractable(can, {
    kind: 'pickup', reach: 2.6,
    label: () => (isCarried() || gone ? '' : 'Take the gas can'),
    use: (ctx: InteractCtx) => { if (!isCarried() && !gone) ctx.game.hands?.grab(can, undefined, 19); },
  });
  return { can, carried: isCarried, gone: () => gone, markGone: () => { gone = true; unregisterInteractable(can); placed.delete(can); } };
}

// ---------------------------------------------------------------------------------------------- the power, as the night needs it
export interface PowerRig {
  /** true when NIGHT's systems (game.home) are in */
  readonly real: boolean;
  /** the cabin has power (grid or generator) and the main is on */
  lit(): boolean;
  /** the main breaker */
  mainOn(): boolean;
  setMain(on: boolean): void;
  /** the grid goes down (flicker, brown-out, dark) */
  cut(): void;
  flicker(secs?: number): void;
  /** where the breaker panel and the generator are */
  breakerPos(): THREE.Vector3;
  genPos(): THREE.Vector3;
  genRunning(): boolean;
  onGenStart(fn: () => void): void;
  /** drained (the night's sabotage) and refilled (Gérard's can) */
  drain(): void;
  refill(): void;
  /** cord pulls so far (that didn't catch), and a start that doesn't wait for the cord (the night decides) */
  pulls(): number;
  forceStart(): void;
  /** the generator's object for the pour (a drop target), the panel's for the camera */
  genObj(): THREE.Object3D;
  breakerObj(): THREE.Object3D | null;
  /** the lights' level right now (0..1, with the flicker) */
  level(): number;
  dispose(): void;
}

const LAMP_NAMES = new Set(['win_front_spill', 'win_left_spill', 'win_right_spill', 'desk_lamp', 'lantern', 'porch_lamp']);

/** game.home when NIGHT's systems are installed; a stand-in panel, lamp flicker and generator while they aren't */
export function powerRig(g: Game): PowerRig {
  const H = g.home;
  // a hit volume at the generator for the pour (the real generator keeps its own controls; this is only enabled
  // while the gas can is carried)
  const genHit = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.8, 0.7), new THREE.MeshBasicMaterial({ visible: false }));
  genHit.name = 'r13_gen_pour';
  put(g, genHit);
  const syncGen = () => { const p = (homeInstalled() ? H.generator.pos : standInGen.position); genHit.position.copy(p).setY(p.y + 0.4); };
  // ---- the stand-ins
  const standInGen = new THREE.Group();
  standInGen.name = 'r13_standin_generator';
  const panel = new THREE.Group();
  panel.name = 'r13_standin_breaker';
  let main = false, grid = true, gen = false, fuel = 1, k = 0, flickT = 0, tt = 0, upT = -1;
  let standPulls = 0;
  const starters: (() => void)[] = [];
  let hum: Hum | null = null, genHum: Hum | null = null;
  const lamps: THREE.Light[] = [];
  if (!homeInstalled()) {
    // the panel: a grey steel box left of the door, inside
    const steel = new THREE.MeshStandardMaterial({ color: 0x6d7276, metalness: 0.5, roughness: 0.55 });
    const box = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.46, 0.09), steel);
    const lever = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.12, 0.04), new THREE.MeshStandardMaterial({ color: 0x2a2a2a, roughness: 0.6 }));
    lever.position.set(0.12, 0.0, 0.06);
    lever.rotation.x = 0.5;
    box.add(lever);
    panel.add(box);
    panel.position.copy(cabinPt(g, -2.05, 1.62, 3.06));
    panel.rotation.y = cabinYaw(g) + Math.PI;
    put(g, panel);
    registerInteractable(panel, {
      kind: 'switch', reach: 2.2,
      label: () => (main ? 'Main breaker (on)' : 'Throw the main breaker'),
      use: () => { setMain(!main); lever.rotation.x = main ? -0.5 : 0.5; },
    });
    // the generator: a red frame and tank by the woodshed (only a stand-in)
    const red = new THREE.MeshStandardMaterial({ color: 0x8e2b20, roughness: 0.55, metalness: 0.35 });
    const black = new THREE.MeshStandardMaterial({ color: 0x1c1c1c, roughness: 0.7 });
    const tank = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.2, 0.4), red); tank.position.y = 0.52;
    const engine = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.3, 0.36), black); engine.position.set(-0.08, 0.27, 0);
    const frame = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.04, 0.46), black); frame.position.y = 0.05;
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.03, 10), black); cap.position.set(0.18, 0.64, 0);
    standInGen.add(tank, engine, frame, cap);
    standInGen.position.copy(cabinGround(g, 15.9, -1.75));
    standInGen.rotation.y = cabinYaw(g);
    put(g, standInGen);
    registerInteractable(standInGen, {
      kind: 'custom', reach: 2.2,
      label: () => (gen ? 'Generator (running)' : fuel <= 0 ? 'Check the generator' : 'Pull the cord'),
      use: () => {
        if (gen) return;
        if (fuel <= 0) { g.events.emit('r13_gen_dry'); return; }
        standPulls++;
        g.sound('grunt_effort', undefined, 0.5);
        if (standPulls >= 3) { g.sound('chainsaw_start', standInGen.position, 0.9, 0.7); setTimeout(() => startGen(), 900); }
        else { g.sound('veh_crank_fail', standInGen.position, 0.8, 1.5); g.events.emit('r13_gen_pull', { n: standPulls }); }
      },
    });
    for (const l of g.cabin?.lights ?? []) if (LAMP_NAMES.has(l.name)) lamps.push(l);
  }
  const lit = () => (homeInstalled() ? H.power.on && (H.power.switchOn?.('main') ?? true) : main && (grid || gen));
  const setMain = (on: boolean) => {
    if (homeInstalled()) { H.power.setSwitch?.('main', on); return; }
    if (on === main) return;
    main = on;
    cue.clunk(panel.position, 1);
    if (on && (grid || gen)) { upT = 0; void cue.powerUp(panel.position); }
  };
  const startGen = () => {
    if (gen) return;
    gen = true;
    genHum = cue.hum(standInGen.position, 0.7);
    genHum.pitch(0.55, 0.01); genHum.pitch(1, 1.2);
    if (main) upT = 0;
    for (const f of starters) f();
  };
  // the real generator (NIGHT's GenShed) has its own cord: a pull is E / the mouse held and let go beside it; the night
  // hears each one that doesn't catch (r13_gen_pull, as the stand-in emits)
  let cordHeld = false, realPulls = 0;
  const cordWatch = () => {
    const held = input.held('KeyE') || input.held('Mouse0');
    if (cordHeld && !held && !H.generator.running && g.mode === 'walk') {
      const gp = H.generator.pos;
      if (Math.hypot(g.player.pos.x - gp.x, g.player.pos.z - gp.z) < 2.8) {
        realPulls++;
        setTimeout(() => { if (!H.generator.running) g.events.emit('r13_gen_pull', { n: realPulls }); }, 700);
      }
    }
    cordHeld = held;
  };
  // the stand-in lights: the cabin's own lamp level follows, and a multiplier on top does the flicker
  const tick = (dt: number) => {
    syncGen();
    if (homeInstalled()) { cordWatch(); return; }
    tt += dt;
    const want = main && (grid || gen) ? 1 : 0;
    if (upT >= 0) {
      // the lights come up in a stutter: a buzz, two false starts, then on
      upT += dt;
      k = upT < 0.12 ? 0.6 : upT < 0.3 ? 0 : upT < 0.42 ? 0.8 : upT < 0.9 ? 0.15 : Math.min(1, 0.5 + (upT - 0.9) * 2);
      if (upT > 1.4) upT = -1;
    } else k += (want - k) * Math.min(1, dt * 14);
    let f = k;
    if (flickT > 0) { flickT -= dt; f *= Math.random() < 0.18 ? 0.05 : 0.65 + 0.35 * Math.sin(tt * 47) * Math.sin(tt * 13); }
    g.cabin?.setLamps?.(f > 0.5 ? 1 : f);
    for (const l of lamps) l.intensity *= f;
    if (!hum && want && k > 0.8 && g.cabin) hum = cue.hum(cabinPt(g, 2.2, 1.0, -2.9), 0.25);    // the fridge (where his icebox stands)
    if (hum && !want) { hum.stop(0.1); hum = null; }
  };
  g.lateUpdaters.push(tick);
  if (!homeInstalled()) g.cabin?.setLamps?.(0);
  return {
    get real() { return homeInstalled(); },
    lit,
    mainOn: () => (homeInstalled() ? (H.power.switchOn?.('main') ?? H.power.on) : main),
    setMain,
    cut: () => {
      if (homeInstalled()) { H.power.cut('storm'); return; }
      flickT = 1.3;
      setTimeout(() => { grid = false; void cue.powerDown(cabinPt(g, 0, 1.6, 0), 1.4); }, 1300);
    },
    flicker: (secs = 1) => { if (homeInstalled()) H.power.flicker?.(secs); else flickT = Math.max(flickT, secs); },
    breakerPos: () => (homeInstalled() && H.breaker ? H.breaker.getWorldPosition(new THREE.Vector3()) : panel.getWorldPosition(new THREE.Vector3())),
    genPos: () => (homeInstalled() ? H.generator.pos.clone() : standInGen.getWorldPosition(new THREE.Vector3())),
    genRunning: () => (homeInstalled() ? H.generator.running : gen),
    onGenStart: (fn) => { H.generator.onStart(fn); starters.push(fn); },
    drain: () => {
      if (!homeInstalled()) { fuel = 0; return; }
      H.generator.sabotage('fuel');
      // and his can in the shed is empty too (kicked over, the cap gone): the facade has no can yet, so through the
      // home's console handle when it is there (NIGHT: window.__home.gen.can, tankfuls)
      const shed = (window as unknown as { __home?: { gen?: { can?: number } } }).__home?.gen;
      if (shed && typeof shed.can === 'number') shed.can = 0;
    },
    refill: () => { if (homeInstalled()) { H.generator.repair?.('fuel'); H.generator.fuel = Math.max(H.generator.fuel, 0.8); } else fuel = 1; },
    genObj: () => genHit,
    breakerObj: () => (homeInstalled() ? H.breaker ?? null : panel),
    level: () => (homeInstalled() ? (H.power.on ? 1 : 0) : k),
    pulls: () => (homeInstalled() ? realPulls : standPulls),
    forceStart: () => { if (homeInstalled()) H.generator.start?.(); else startGen(); },
    dispose: () => {
      const i = g.lateUpdaters.indexOf(tick);
      if (i >= 0) g.lateUpdaters.splice(i, 1);
      hum?.stop(1); genHum?.stop(2);
      strike(genHit);
      // the cabin's lamps go back to the clock (its own rule: lit from dusk to dawn) once the stand-in lets go
      if (!homeInstalled() && g.cabin?.setLamps) g.updaters.push(() => { const h = g.hour; g.cabin?.setLamps?.(h > 19.2 || h < 5.6 ? 1 : h > 18.2 ? h - 18.2 : h < 6.6 ? 6.6 - h : 0); });
    },
  };
}

/** a drop target on the generator for Gérard's can: pour it in (hold) */
export function pourTarget(rig: PowerRig, can: THREE.Object3D, onPour: () => void): void {
  registerDropTarget(rig.genObj(), {
    accepts: (_id, obj) => obj === can,
    label: () => 'Pour the gas in',
    into: true,
    reach: 2.6,
    onDrop: (_id, _obj, ctx) => { ctx?.game?.hands?.consumeCarried(); onPour(); },
  });
}

/** take down everything the night put up (the morning after) */
export function strikeAll(): void { for (const o of [...placed]) strike(o); }
