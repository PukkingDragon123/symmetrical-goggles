// r13-arc: the cabin as the night director's stage: where the door, the porch boards, the three windows, the bunk
// wall and Ray's radio are in the world (from the cabin plan, src/places/cabinplan.ts), what the player is doing
// (inside, at a window, looking at the door), and the small shared services every scare uses: the dt clock, the
// actor, the decals, words on screen, and tonight's log (what the trail camera and the morning report remember).
import * as THREE from 'three';
import type { Game } from '../game';
import { SPOTS, heightAt } from '../../world/layout';
import { CABIN } from '../../places/cabin';
import { NPCS } from '../npcs';
import { talk } from '../talk';
import { floatText } from '../../ui/float';
import { think } from '../stories/kit';
import { Clock, nightNo } from './state';
import { Puppet } from './puppet';
import { Decals } from './decals';
import { homeInstalled, type Sabotage } from '../../world/power/api';

export interface DoorCtl { open: boolean; use: (ctx?: unknown) => void; label: (ctx?: unknown) => string }
export interface Win { id: 'front' | 'left' | 'right'; /** the pane's centre */ at: THREE.Vector3; /** out of the cabin */ normal: THREE.Vector3; /** where something stands to look in */ stand: THREE.Vector3; floorY: number | null }
export interface LogEntry { id: string; hour: number; text: string; cam?: string }

const _v = new THREE.Vector3();
const _f = new THREE.Vector3();

export class Stage {
  readonly clock = new Clock();
  readonly puppet: Puppet;
  readonly decals: Decals;
  /** what happened tonight (night number -> entries) */
  readonly logs = new Map<number, LogEntry[]>();
  /** a cutscene or a set-piece has the screen */
  busy = false;
  radio: THREE.Object3D | null = null;
  /** r13-arc: where Ray's set (and the CB handset) is: his desk */
  radioPos(): THREE.Vector3 {
    const o = this.radio ?? (this.g.cabin?.anchors?.journal_desk as THREE.Object3D | undefined);
    return o ? o.getWorldPosition(new THREE.Vector3()) : this.stove.clone();
  }
  /** a set-piece's own objective (loop.ts shows it over the evening's): what to do right now, and where */
  goal: { text: string; kicker?: string; target?: THREE.Vector3 } | null = null;
  /** the lamps are down without game.home (the fallback while the power systems aren't installed) */
  private lampsDown: boolean | null = null;

  constructor(readonly g: Game) {
    this.puppet = new Puppet(g);
    this.decals = new Decals(g);
  }

  // ---------------------------------------------------------------------------------------------- the cabin
  private grp(): THREE.Object3D | null { return this.g.cabin?.group ?? null; }
  /** cabin-local (plan coordinates: door wall +Z, grade y = 0) to world */
  local(x: number, y: number, z: number, out = new THREE.Vector3()): THREE.Vector3 {
    const grp = this.grp();
    if (!grp) return out.set(SPOTS.cabin.x + x, heightAt(SPOTS.cabin.x, SPOTS.cabin.z) + y, SPOTS.cabin.z + z);
    grp.updateMatrixWorld();
    return grp.localToWorld(out.set(x, y, z));
  }
  /** a cabin-local direction to world */
  dir(x: number, y: number, z: number): THREE.Vector3 {
    const grp = this.grp();
    const v = new THREE.Vector3(x, y, z);
    if (grp) v.applyQuaternion(grp.getWorldQuaternion(new THREE.Quaternion()));
    return v.normalize();
  }
  get floorY(): number { return this.local(0, CABIN.FLOOR, 0).y; }
  get door(): DoorCtl | null { return ((this.g.cabin?.anchors?.door as THREE.Object3D | undefined)?.userData.interactable as DoorCtl | undefined) ?? null; }
  /** on the porch boards, just outside the door */
  get doorOut(): THREE.Vector3 { return this.local(-1.05, CABIN.FLOOR, CABIN.D / 2 + 0.55); }
  /** just inside the door */
  get doorIn(): THREE.Vector3 { return this.local(-1.05, CABIN.FLOOR, CABIN.D / 2 - 0.6); }
  /** the door leaf's middle, outside face */
  get doorFace(): THREE.Vector3 { return this.local(-1.05, CABIN.FLOOR + 1.1, CABIN.D / 2 + 0.2); }
  /** a walk along the porch boards from the steps to the door */
  porchPath(): THREE.Vector3[] {
    const z = CABIN.D / 2 + 1.1, y = CABIN.FLOOR;
    return [this.local(2.6, y, z + 0.6), this.local(1.8, y, z), this.local(0.9, y, z - 0.2), this.local(0, y, z - 0.3), this.local(-1.05, y, CABIN.D / 2 + 0.55)];
  }
  /** round the outside of the cabin (front, right side, back, left side), on the ground */
  aroundPath(): THREE.Vector3[] {
    const W = CABIN.W / 2 + 0.9, D = CABIN.D / 2 + 0.9;
    return [[W, D + 1.2], [W, 0], [W, -D], [0, -D], [-W, -D], [-W, 0], [-W, D + 1.2]].map(([x, z]) => { const p = this.local(x, 0, z); p.y = heightAt(p.x, p.z); return p; });
  }
  windows(): Win[] {
    const fy = CABIN.FLOOR;
    const front = { id: 'front' as const, at: this.local(1.3, 1.95, CABIN.D / 2 + 0.17), normal: this.dir(0, 0, 1), stand: this.local(1.3, fy, CABIN.D / 2 + 0.75), floorY: this.local(0, fy, 0).y };
    const left = { id: 'left' as const, at: this.local(-CABIN.W / 2 - 0.17, 1.81, -0.3), normal: this.dir(-1, 0, 0), stand: this.local(-CABIN.W / 2 - 0.75, 0, -0.3), floorY: null };
    const right = { id: 'right' as const, at: this.local(CABIN.W / 2 + 0.17, 1.81, 1.55), normal: this.dir(1, 0, 0), stand: this.local(CABIN.W / 2 + 0.75, 0, 1.55), floorY: null };
    return [front, left, right];
  }
  /** the log wall at the head of the bunk, outside, low to high (for nails dragged down it) */
  bunkWall(): [THREE.Vector3, THREE.Vector3] { return [this.local(-CABIN.W / 2 - 0.2, 2.1, -1.4), this.local(-CABIN.W / 2 - 0.2, 0.9, -2.7)]; }
  get stove(): THREE.Vector3 { return (this.g.cabin?.anchors?.stove as THREE.Object3D | undefined)?.getWorldPosition(new THREE.Vector3()) ?? this.local(1.74, 0.9, -2.35); }
  get bed(): THREE.Vector3 { return this.local(-2.04, CABIN.FLOOR, -2.1); }

  // ---------------------------------------------------------------------------------------------- the player
  /** inside Ray's cabin (not the store, not the outhouse) */
  inCabin(): boolean {
    const p = this.g.player.pos;
    return this.g.indoors && Math.hypot(p.x - SPOTS.cabin.x, p.z - SPOTS.cabin.z) < 9;
  }
  /** near home: in the clearing, on the porch, in the yard */
  atHome(r = 30): boolean { const p = this.g.player.pos; return Math.hypot(p.x - SPOTS.cabin.x, p.z - SPOTS.cabin.z) < r; }
  /** the angle between the view and a point (rad) */
  angleTo(p: THREE.Vector3): number {
    const cam = this.g.camera;
    cam.getWorldDirection(_f);
    _v.copy(p).sub(cam.position).normalize();
    return Math.acos(Math.max(-1, Math.min(1, _f.dot(_v))));
  }
  looking(p: THREE.Vector3, rad = 0.35): boolean { return this.angleTo(p) < rad; }
  /** the window the player is looking out of (or nearest to looking at), if any within `rad` */
  lookingOut(rad = 0.5): Win | null {
    let best: Win | null = null, ba = rad;
    for (const w of this.windows()) { const a = this.angleTo(w.at); if (a < ba && this.g.camera.position.distanceTo(w.at) < 7) { ba = a; best = w; } }
    return best;
  }
  /** a point d metres behind the player, a little to one side, on the ground */
  behind(d: number, side = 0.3): THREE.Vector3 {
    const f = this.g.player.forward(new THREE.Vector3());
    const x = this.g.player.pos.x - f.x * d + f.z * side * d, z = this.g.player.pos.z - f.z * d - f.x * side * d;
    return new THREE.Vector3(x, heightAt(x, z) + 1, z);
  }
  /** a point d metres ahead along the view, `off` radians to one side, on the ground */
  ahead(d: number, off = 0): THREE.Vector3 {
    const cam = this.g.camera;
    cam.getWorldDirection(_f);
    const yaw = Math.atan2(_f.x, _f.z) + off;
    const x = cam.position.x + Math.sin(yaw) * d, z = cam.position.z + Math.cos(yaw) * d;
    return new THREE.Vector3(x, heightAt(x, z), z);
  }

  /** a conversation, a close-up, a page held up, the book or the phone: no scares now */
  inDialogue(): boolean {
    if (talk.closeup?.active) return true;
    if ((this.g as unknown as { reading?: unknown }).reading) return true;
    if (this.g.journal.open || this.g.phone?.isUp) return true;
    if (floatText.holding) return true;
    const p = this.g.player.pos;
    for (const n of NPCS.values()) if (!n.hidden && n.busy && n.model.root.position.distanceTo(p) < 14) return true;
    return false;
  }

  // ---------------------------------------------------------------------------------------------- words and the log
  think(text: string, secs = 4): void { think(text, secs); }
  log(id: string, text: string, cam?: string): void {
    const n = nightNo(this.g);
    (this.logs.get(n) ?? this.logs.set(n, []).get(n)!).push({ id, hour: this.g.hour, text, cam });
  }
  tonight(n = nightNo(this.g)): LogEntry[] { return this.logs.get(n) ?? []; }

  // ---------------------------------------------------------------------------------------------- the power
  /** the power's out (the lights die), or back. Through game.home when it's installed; the cabin's lamps if not */
  dark(on: boolean, why = 'storm', sab: Sabotage | null = null): void {
    const h = this.g.home;
    if (homeInstalled()) {
      // the line dies; with `sab` the generator is got at too (so it can't carry the cabin: the plug lead, the tank)
      if (on) { if (sab) h.generator.sabotage(sab); else if (h.generator.running) h.generator.sabotage('spark'); if (h.power.on) h.power.cut(why); }
      else { for (const k of ['spark', 'fuel', 'choke'] as const) if (h.generator.sabotaged?.has(k)) h.generator.repair?.(k); if (!h.power.on) { if (h.power.source === 'none' && h.generator.start) h.generator.start(); else h.power.restore(); } }
      return;
    }
    this.lampsDown = on;
  }
  /** the lights are on (a lit cabin) */
  get lit(): boolean { return homeInstalled() ? this.g.home.power.on : this.lampsDown !== true; }
  /** a flicker of the lights (a few seconds) */
  flicker(sec = 2): void {
    if (homeInstalled()) { this.g.home.power.flicker?.(sec); return; }
    const c = this.g.cabin; if (!c?.setLamps) return;
    let t = 0;
    const f = (dt: number) => { t += dt; c.setLamps!(Math.random() < 0.45 ? 0.15 : 1); if (t > sec) { const i = this.g.updaters.indexOf(f); if (i >= 0) this.g.updaters.splice(i, 1); this.lampsDown ??= false; } };
    this.g.updaters.push(f);
  }

  update(dt: number): void {
    this.clock.tick(dt);
    this.puppet.update(dt);
    // the fallback lamps (once touched, the cabin's override sticks: keep driving it): down while dark, else the
    // cabin's own dusk-to-dawn level
    if (this.lampsDown !== null && this.g.cabin?.setLamps) {
      const h = this.g.hour, auto = h > 19.2 || h < 5.6 ? 1 : h > 18.2 ? h - 18.2 : h < 6.6 ? 6.6 - h : 0;
      this.g.cabin.setLamps(this.lampsDown ? 0 : Math.max(0, Math.min(1, auto)));
    }
  }
}
