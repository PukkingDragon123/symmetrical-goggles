// THE FLOCKS (round 7): many birds with real lives, drawn as instanced flock birds (./flockmesh.ts, one draw call per
// species). Spawned in groups out of sight round the player by place, hour and season; despawned far off.
//   songbird flocks   pine siskins and evening grosbeaks in the conifer tops, cedar waxwings at the edges: they fly
//                     as a flock (each bird keeps its place in a loose ball and steers apart from its neighbours),
//                     with the bounding, closed-wing dips of finches, settle together over the branches of a real
//                     tree, hop and glean, flush together in a wave, wheel and land elsewhere; waxwings sally out
//                     after insects and back
//   ground birds      dark-eyed juncos hop and scratch on the forest floor and flash their white tail sides when
//                     they flush; American robins run, stop, cock the head, and pull at the ground in the clearings
//                     and the cabin yard, and lead the dawn chorus
//   crows             a gang of 3-7 walks the open ground, a sentinel on a tree top; they caw in rounds, flush to the
//                     tops, and MOB: an owl roosting by day or a hawk perched low draws them in to circle and dive
//                     at it, cawing, until it leaves (and they chase it off)
//   red-tailed hawk   soars on thermals in the middle of the day (wings set in a shallow V, circling, drifting),
//                     screams, perches on snag tops, stoops on prey; mornings it sits
//   barred owl        at night: perched low at the forest edge, the head swivelling, hooting, dropping on prey,
//                     flying silently between perches; by day it sits tight against a trunk
//   great blue heron  wades the lake shallows: slow steps, a long freeze, a lightning strike, a swallow; flushes
//                     with a croak and flies off low along the shore, legs trailing
//   mergansers        a hen with a line of ducklings along the shore (the young dive for a moment, scurry to catch
//                     up); hens and drakes dive for fish; alarmed, the brood hurries out to open water behind her
//   mallards          dabble (tip up, tail to the sky) by the shore; flush off the water with a run
//   hummingbirds      at the wildflowers: hover at a bloom, dart to the next, perch on a twig, come to look at you
// Everything listens: the player's approach (closer when crouched and still, farther when running), axe work,
// falling trees, gunshots (the forest goes quiet), the truck. Songs follow the clock: the dawn chorus, quiet hot
// afternoons, the dusk songs, the night's owls. No allocation per frame.
//   const fl = new Flocks(); scene.add(fl.object); fl.update(world);    // FlockWorld below
import * as THREE from 'three';
import { FlockMesh } from './flockmesh';
import { FLOCK_SPECIES, type BirdSpecies } from './flockspecies';
import { Body, loadBodies, type BodyId } from './assets';
import type { BirdWorld } from './index';

const TAU = Math.PI * 2;
const rnd = (a: number, b: number) => a + Math.random() * (b - a);
const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
const damp = (a: number, b: number, k: number, dt: number) => b + (a - b) * Math.exp(-k * dt);
const wrap = (a: number) => { while (a > Math.PI) a -= TAU; while (a < -Math.PI) a += TAU; return a; };
const dampAng = (a: number, b: number, k: number, dt: number) => a + wrap(b - a) * (1 - Math.exp(-k * dt));

/** a branch to sit on (world space); kind tells the landing */
export interface Perch { x: number; y: number; z: number; kind: 'branch' | 'top' | 'ground' | 'water' | 'shallows' | 'flower' | 'twig' | 'trunk' }
export interface FlockWorld extends BirdWorld {
  /** real branches near a point (forest TreeModel branches, world space); fills out, returns how many */
  branches?(x: number, z: number, r: number, out: Perch[]): number;
  /** wildflowers near a point (world space, at bloom height); fills out, returns how many */
  flowers?(x: number, z: number, r: number, out: Perch[]): number;
  /** the vehicle the player drives (null on foot) */
  vehicle?: { pos: THREE.Vector3; speed: number } | null;
  /** quality: 1 = High (40+ birds about), 0.4 low, 1.3 ultra */
  density: number;
}

type State = 'perch' | 'ground' | 'fly' | 'swim' | 'dive' | 'dabble' | 'wade' | 'strike' | 'soar' | 'hover' | 'gone';
interface Group {
  id: number; sp: BirdSpecies; members: Agent[];
  /** where the flock is headed (flying), or the tree / patch it sits in */
  goal: THREE.Vector3; home: THREE.Vector3;
  mode: 'rest' | 'travel' | 'flee' | 'mob';
  t: number; next: number;
  /** mob target (an owl or a hawk agent) */
  mob: Agent | null;
  /** last centre */
  c: THREE.Vector3;
}
class Agent {
  sp!: BirdSpecies; fm!: FlockMesh; grp: Group | null = null; leader: Agent | null = null; idx = 0;
  pos = new THREE.Vector3(); vel = new THREE.Vector3(); tgt = new THREE.Vector3(); off = new THREE.Vector3();
  perch: Perch = { x: 0, y: 0, z: 0, kind: 'ground' };
  dest: Perch = { x: 0, y: 0, z: 0, kind: 'ground' }; hasDest = false; leaving = false;
  state: State = 'gone'; st = 0; next = 0; t = 0; seed = Math.random();
  yaw = 0; pitch = 0; roll = 0; scale = 1;
  phase = 0; amp = 0; lift = 0; fold = 1; foldGoal = 1; hy = 0; hp = 0; hyG = 0; hpG = 0;
  called = 0; flushDelay = -1; prey = 0; dist = 0; far = 0; sub = 0;
}

const CALL_GAP = 0.12;
// round 8 (r8-wild): the flock birds most often seen up close wear the real rigged bodies within NEAR_BODY m (the
// instanced, shader-flapped bird beyond): the crow the goofus bird's crow ("Crow", Alexei Ostapenko, CC BY), the robin
// the songbird rig in an American robin coat. k: the body's size on the instanced bird's (matched side by side);
// flap: the fly clip's time scale (the instanced wingbeat)
const NEAR_BODY: Partial<Record<string, { id: BodyId; k: number; flap: number }>> = {
  crow: { id: 'raven', k: 0.65, flap: 1.7 }, robin: { id: 'robin', k: 1, flap: 10 / 1.5 },
};
const NEAR_BODY_M = 14, NEAR_BODY_MAX = 8;

export class Flocks {
  readonly object = new THREE.Group();
  readonly meshes = new Map<string, FlockMesh>();
  readonly agents: Agent[] = [];
  readonly groups: Group[] = [];
  private pool: Agent[] = [];
  private gid = 0; private spawnT = 0; private time = 0; private frame = 0; private lastCall = 0;
  private quiet: { x: number; z: number; r: number; until: number }[] = [];
  private buf: Perch[] = Array.from({ length: 96 }, () => ({ x: 0, y: 0, z: 0, kind: 'branch' as Perch['kind'] }));
  private _v = new THREE.Vector3(); private _w = new THREE.Vector3(); private _u = new THREE.Vector3();
  /** test pages: force groups per species (null = by place and hour) */
  forced: Partial<Record<string, number>> | null = null;
  /** test pages: nothing flushes */
  calm = false;
  /** test pages: new groups go here (null = out of sight round the player) */
  spawnAt: THREE.Vector3 | null = null;
  /** events: 'flush', 'mob', 'catch', 'call', 'dive', 'slap' with { who, pos } */
  onEvent: ((ev: string, d: { who: string; pos: THREE.Vector3 }) => void) | null = null;
  private world: FlockWorld | null = null;
  /** r8-wild: near birds in real bodies (agent -> body), spare bodies per model */
  private near = new Map<Agent, Body>();
  private nearSeen = new Set<Agent>();
  private bodyPool = new Map<BodyId, Body[]>();
  private bodiesOk = false;
  private dt = 0;
  private release = (b: Body, a: Agent): void => {
    if (this.nearSeen.has(a)) return;
    this.near.delete(a); this.object.remove(b.root); this.bodyPool.get(b.id)?.push(b);
  };

  constructor() {
    loadBodies(['raven', 'robin']).then(() => { this.bodiesOk = true; }, () => { /* the instanced birds stay */ });
    this.object.name = 'Flocks';
    const cap: Record<string, number> = { siskin: 48, grosbeak: 28, junco: 24, waxwing: 36, robin: 8, crow: 14, hawk: 3, owl: 2, heron: 3, merganser: 3, merganser_m: 8, duckling: 20, mallard: 8, hummer: 4 };
    for (const [id, s] of Object.entries(FLOCK_SPECIES)) {
      const fm = new FlockMesh(s, cap[id] ?? 16);
      this.meshes.set(id, fm); this.object.add(fm.mesh);
    }
  }
  /** birds out now (and drawn last frame) */
  get count(): number { return this.agents.length; }
  get drawn(): number { let n = 0; for (const m of this.meshes.values()) n += m.count; return n; }

  // ------------------------------------------------------------------ population
  private wants(w: FlockWorld): Record<string, number> {
    if (this.forced) return this.forced as Record<string, number>;
    const P = w.player.pos, h = ((w.hour % 24) + 24) % 24, day = h > 5.2 && h < 20.6, night = h < 4.8 || h > 21;
    const hb = w.habitat(P.x, P.z), lakeD = Math.hypot(P.x - w.lake.x, P.z - w.lake.z) - w.lake.r;
    const quiet = this.quiet.some((q) => q.until > this.time && Math.hypot(P.x - q.x, P.z - q.z) < q.r) ? 0 : 1;
    const k = quiet * (day ? 1 : 0), D = w.density, warm = w.warmth;
    const atLake = lakeD < 160 ? 1 : 0;
    return {
      siskin: Math.round(k * (hb.conifer > 0.35 ? 2 : 1) * Math.min(1.5, D)),
      grosbeak: Math.round(k * (hb.birch > 0.1 || hb.density < 0.6 ? 1 : 0.4) * D),
      junco: Math.round(k * 1 * Math.min(1, D + 0.2)),
      waxwing: Math.round(k * (hb.birch > 0.15 || hb.burn > 0.2 ? 1 : 0) * warm * D),
      robin: Math.round(k * (hb.density < 0.75 || hb.burn > 0.2 ? 1 : 0.4) * Math.min(1, D + 0.4)),
      crow: Math.round(k * (hb.density < 0.8 ? 1 : 0.5) * Math.min(1, D + 0.4)),
      hawk: Math.round(k * (h > 8.5 && h < 18 ? 1 : 0)),
      owl: night ? 1 : (quiet && day && Math.random() < 0.002 ? 1 : 0),
      heron: day || h < 6 || h > 19 ? atLake * quiet : 0,
      merganser: day ? atLake * quiet : 0,
      merganser_m: day ? atLake * quiet * (D > 0.6 ? 1 : 0) : 0,
      mallard: day ? atLake * quiet : 0,
      hummer: Math.round(k * (warm > 0.45 ? 1 : 0) * (hb.density < 0.8 ? 1 : 0.3) * Math.min(1.5, D + 0.3)),
    };
  }
  private take(sp: BirdSpecies): Agent {
    const a = this.pool.pop() ?? new Agent();
    a.sp = sp; a.fm = this.meshes.get(sp.id)!; a.grp = null; a.leader = null; a.state = 'perch';
    a.st = 0; a.next = rnd(0.5, 3); a.t = rnd(0, 10); a.seed = Math.random(); a.vel.set(0, 0, 0);
    a.fold = 1; a.foldGoal = 1; a.amp = 0; a.lift = 0; a.pitch = 0; a.roll = 0; a.hy = a.hp = a.hyG = a.hpG = 0;
    a.called = rnd(2, 15); a.flushDelay = -1; a.hasDest = false; a.leaving = false; a.prey = 0; a.far = 0;
    const r = Math.cbrt(Math.max(1, sp.group[1])) * 0.9; a.off.set(rnd(-r, r), rnd(-r, r) * 0.5, rnd(-r, r));
    a.scale = sp.life === 'duckling' ? rnd(0.85, 1.15) : rnd(0.92, 1.08);
    this.agents.push(a);
    return a;
  }
  private releaseGroup(g: Group) {
    for (const a of g.members) { a.state = 'gone'; const i = this.agents.indexOf(a); if (i >= 0) this.agents.splice(i, 1); this.pool.push(a); }
    g.members.length = 0;
    const i = this.groups.indexOf(g); if (i >= 0) this.groups.splice(i, 1);
  }
  private newGroup(sp: BirdSpecies, at: THREE.Vector3): Group {
    const g: Group = { id: ++this.gid, sp, members: [], goal: at.clone(), home: at.clone(), mode: 'rest', t: 0, next: rnd(8, 30), mob: null, c: at.clone() };
    this.groups.push(g);
    return g;
  }

  /** a spawn point out of sight (behind or beside the player), d m away */
  private outOfSight(w: FlockWorld, d0: number, d1: number, out: THREE.Vector3): THREE.Vector3 {
    const P = w.player.pos, back = Math.atan2(-w.player.dir.x, -w.player.dir.z), a = back + rnd(-1.5, 1.5), d = rnd(d0, d1);
    return out.set(P.x + Math.sin(a) * d, 0, P.z + Math.cos(a) * d);
  }
  /** branches near (x, z) (real ones from the forest when it can, else crown points of the stands) */
  private perches(w: FlockWorld, x: number, z: number, r: number, kind: 'any' | 'top' | 'low' = 'any'): number {
    let n = 0;
    if (w.branches) n = w.branches(x, z, r, this.buf);
    if (!n) {
      const st = w.stands(x, z, r);
      for (const s of st) {
        if (n >= this.buf.length) break;
        if (s.h < 3) continue;
        const p = this.buf[n++], a = rnd(0, TAU), out = Math.max(0.3, s.crown * rnd(0.3, 0.7));
        if (kind === 'top') { p.x = s.x; p.y = s.y + s.h * (s.dead ? 0.97 : 0.92); p.z = s.z; p.kind = 'top'; continue; }
        p.x = s.x + Math.sin(a) * out; p.y = s.y + s.h * (kind === 'low' ? rnd(0.15, 0.35) : rnd(0.35, 0.75)); p.z = s.z + Math.cos(a) * out; p.kind = 'branch';
      }
    } else if (kind !== 'any') {
      // keep the high (or low) ones first
      let m = 0;
      for (let i = 0; i < n; i++) { const p = this.buf[i], gy = w.heightAt(p.x, p.z), hh = p.y - gy; if (kind === 'low' ? hh < 7 && hh > 1.8 : hh > 6) { const t = this.buf[m]; this.buf[m] = p; this.buf[i] = t; m++; } }
      if (m) n = m;
    }
    return n;
  }
  private onLand(w: FlockWorld, x: number, z: number) { return w.heightAt(x, z) > w.waterY + 0.25; }
  private shallow(w: FlockWorld, x: number, z: number) { const h = w.heightAt(x, z); return h < w.waterY - 0.06 && h > w.waterY - 0.55; }
  private openWater(w: FlockWorld, x: number, z: number, depth = 0.6) { return w.heightAt(x, z) < w.waterY - depth; }

  private spawn(id: string, w: FlockWorld): boolean {
    const sp = FLOCK_SPECIES[id]; if (!sp) return false;
    const fm = this.meshes.get(id)!;
    const P = w.player.pos, at = this.spawnAt ? this._v.copy(this.spawnAt) : this.outOfSight(w, 45, 85, this._v);
    const life = sp.life;
    if (life === 'duck' || life === 'heron') {
      // the lake: a shore point out of sight, or anywhere along the near shore
      const L = w.lake;
      for (let i = 0; i < 24; i++) {
        const a = Math.atan2(P.x - L.x, P.z - L.z) + rnd(-1.2, 1.2), d = L.r * rnd(0.55, 1.05);
        const x = L.x + Math.sin(a) * d, z = L.z + Math.cos(a) * d;
        if (Math.hypot(x - P.x, z - P.z) < (this.spawnAt ? 8 : 30)) continue;
        const ok = life === 'heron' ? this.shallow(w, x, z) : this.openWater(w, x, z, 0.4);
        if (!ok) continue;
        const g = this.newGroup(sp, this._w.set(x, w.waterY, z));
        if (life === 'heron') { const a0 = this.take(sp); this.setState(a0, 'wade'); a0.pos.set(x, w.heightAt(x, z), z); a0.yaw = rnd(0, TAU); g.members.push(a0); a0.grp = g; return true; }
        const n = id === 'merganser' ? 1 : Math.round(rnd(sp.group[0], sp.group[1]));
        for (let k = 0; k < n; k++) { const a0 = this.take(sp); a0.grp = g; g.members.push(a0); this.setState(a0, 'swim'); a0.pos.set(x + rnd(-2, 2), w.waterY, z + rnd(-2, 2)); a0.yaw = rnd(0, TAU); }
        if (id === 'merganser') {
          // her brood
          const ds = FLOCK_SPECIES.duckling, nd = Math.round(rnd(4, 8));
          let prev = g.members[0];
          for (let k = 0; k < nd && !this.meshes.get('duckling')!.full; k++) {
            const d0 = this.take(ds); d0.grp = g; g.members.push(d0); this.setState(d0, 'swim'); d0.leader = prev; prev = d0;
            d0.pos.set(x - k * 0.3, w.waterY, z); d0.yaw = 0;
          }
        }
        return true;
      }
      return false;
    }
    if (life === 'hummer') {
      const n = w.flowers ? w.flowers(at.x, at.z, 30, this.buf) : 0;
      if (!n) return false;
      const f = this.buf[(Math.random() * n) | 0];
      const g = this.newGroup(sp, this._w.set(f.x, f.y, f.z));
      const a0 = this.take(sp); a0.grp = g; g.members.push(a0); this.setState(a0, 'hover');
      a0.pos.set(f.x, f.y + 0.4, f.z); a0.dest.x = f.x; a0.dest.y = f.y; a0.dest.z = f.z; a0.dest.kind = 'flower'; a0.hasDest = true;
      return true;
    }
    if (life === 'raptor') {
      const g = this.newGroup(sp, this._w.set(at.x, 0, at.z));
      const a0 = this.take(sp); a0.grp = g; g.members.push(a0);
      const h = w.hour;
      if (h > 9.5 && h < 16.5) { this.setState(a0, 'soar'); a0.pos.set(at.x, w.heightAt(at.x, at.z) + rnd(40, 65), at.z); g.goal.set(at.x, a0.pos.y, at.z); }
      else { const n = this.perches(w, at.x, at.z, 30, 'top'); if (!n) { this.releaseGroup(g); return false; } const p = this.buf[(Math.random() * n) | 0]; this.sitAt(a0, p); }
      return true;
    }
    if (life === 'owl') {
      // night: a low branch at the forest edge near the player; day: tight against a trunk
      const night = w.hour < 5 || w.hour > 20.5;
      const c = night && !this.spawnAt ? this.outOfSight(w, 25, 55, this._w) : at;
      const n = this.perches(w, c.x, c.z, 20, 'low');
      if (!n) return false;
      const p = this.buf[(Math.random() * n) | 0];
      const g = this.newGroup(sp, this._w.set(p.x, p.y, p.z));
      const a0 = this.take(sp); a0.grp = g; g.members.push(a0); this.sitAt(a0, p);
      return true;
    }
    // songbirds and crows: a group on the ground or in a tree
    const n = Math.min(Math.round(rnd(sp.group[0], sp.group[1]) * clamp(w.density, 0.5, 1.2)), fm.capacity - this.countOf(id));
    if (n < 1) return false;
    const ground = life === 'ground' || (life === 'corvid' && Math.random() < 0.6) || (id === 'grosbeak' && Math.random() < 0.25);
    const g = this.newGroup(sp, this._w.set(at.x, 0, at.z));
    if (ground) {
      for (let k = 0; k < n; k++) {
        const a0 = this.take(sp); a0.grp = g; g.members.push(a0);
        for (let i = 0; i < 6; i++) { const x = at.x + rnd(-4, 4), z = at.z + rnd(-4, 4); if (this.onLand(w, x, z)) { a0.pos.set(x, w.heightAt(x, z), z); break; } a0.pos.set(at.x, w.heightAt(at.x, at.z), at.z); }
        this.setState(a0, 'ground'); a0.yaw = rnd(0, TAU);
      }
    } else {
      const m = this.perches(w, at.x, at.z, 12, id === 'crow' ? 'top' : 'any');
      if (!m) { this.releaseGroup(g); return false; }
      for (let k = 0; k < n; k++) { const a0 = this.take(sp); a0.grp = g; g.members.push(a0); this.sitAt(a0, this.buf[(Math.random() * m) | 0]); }
    }
    g.home.copy(g.members[0].pos); g.c.copy(g.home);
    return true;
  }
  private countOf(id: string): number { let n = 0; for (const a of this.agents) if (a.sp.id === id) n++; return n; }

  // ------------------------------------------------------------------ state changes
  private setState(a: Agent, s: State) { a.state = s; a.st = 0; }
  private sitAt(a: Agent, p: Perch) {
    a.perch.x = p.x; a.perch.y = p.y; a.perch.z = p.z; a.perch.kind = p.kind;
    a.pos.set(p.x, p.y, p.z); a.vel.set(0, 0, 0);
    this.setState(a, p.kind === 'ground' ? 'ground' : p.kind === 'water' ? 'swim' : p.kind === 'shallows' ? 'wade' : p.kind === 'flower' ? 'hover' : 'perch');
    a.foldGoal = p.kind === 'flower' ? 0 : 1; a.next = rnd(1, 4);
  }
  /** take off toward a perch (or away and gone when p is null) */
  private flyTo(a: Agent, p: Perch | null, away?: THREE.Vector3, leave = false) {
    this.setState(a, 'fly');
    a.leaving = leave || !p; a.hasDest = !!p;
    if (p) { a.dest.x = p.x; a.dest.y = p.y; a.dest.z = p.z; a.dest.kind = p.kind; a.tgt.set(p.x, p.y, p.z); }
    else {
      const ang = away ? Math.atan2(a.pos.x - away.x, a.pos.z - away.z) + rnd(-0.6, 0.6) : rnd(0, TAU);
      a.tgt.set(a.pos.x + Math.sin(ang) * 140, a.pos.y + 25, a.pos.z + Math.cos(ang) * 140);
    }
    const dx = a.tgt.x - a.pos.x, dz = a.tgt.z - a.pos.z;
    a.yaw = Math.atan2(dx, dz);
    const sp = a.sp.speed;
    a.vel.set(Math.sin(a.yaw) * sp * 0.3, a.sp.life === 'heron' ? 1.6 : a.sp.life === 'duck' ? 1.2 : 2.4, Math.cos(a.yaw) * sp * 0.3);
    a.foldGoal = 0;
  }
  private emit(ev: string, a: Agent) { this.onEvent?.(ev, { who: a.sp.id, pos: a.pos }); }
  private call(a: Agent, w: FlockWorld, k = 1) {
    const c = a.sp.call; if (!c) return;
    if (this.time - this.lastCall < CALL_GAP) return;
    this.lastCall = this.time;
    w.sound(c.id, a.pos, c.vol * k, rnd(c.rate[0], c.rate[1]));
    this.emit('call', a);
  }

  /** something loud at pos: birds within r flush, the place stays quiet for a while */
  scare(pos: THREE.Vector3, r: number, quietFor = 40) {
    this.quiet.push({ x: pos.x, z: pos.z, r: r * 0.8, until: this.time + quietFor });
    if (this.quiet.length > 12) this.quiet.shift();
    for (const g of this.groups) {
      let hit = false;
      for (const a of g.members) if (a.pos.distanceTo(pos) < r) { hit = true; break; }
      if (hit) this.flush(g, pos, true);
    }
  }
  shot(pos: THREE.Vector3) { this.scare(pos, 110, 70); }

  /** a group takes fright: the flush runs through it in a wave */
  private flush(g: Group, from: THREE.Vector3, leave = false) {
    const life = g.sp.life;
    if (life === 'duck' || life === 'duckling') {
      // the brood paddles hard for open water; drakes and mallards fly
      g.mode = 'flee'; g.goal.set(this.world ? this.world.lake.x : g.c.x, 0, this.world ? this.world.lake.z : g.c.z); g.t = 0; g.next = rnd(25, 45);
      for (const a of g.members) {
        if (a.sp.id === 'merganser' || a.sp.life === 'duckling') { if (a.state === 'dive') a.next = 0; continue; }
        if (a.state === 'swim' || a.state === 'dabble' || a.state === 'dive') a.flushDelay = rnd(0, 0.6);
      }
      return;
    }
    if (g.mode === 'flee' && !leave) return;
    g.mode = 'flee'; g.t = 0; g.next = rnd(4, 9);
    // the new tree: away from the danger
    const W = this.world;
    const ax = g.c.x - from.x, az = g.c.z - from.z, l = Math.hypot(ax, az) || 1;
    g.goal.set(g.c.x + ax / l * rnd(35, 70), 0, g.c.z + az / l * rnd(35, 70));
    if (W) g.goal.y = W.heightAt(g.goal.x, g.goal.z) + rnd(8, 14);
    for (const a of g.members) {
      if (a.state === 'fly' || a.state === 'soar') continue;
      const d = a.pos.distanceTo(from);
      a.flushDelay = clamp(d * 0.02, 0, 0.5) + rnd(0, 0.25);
    }
    if (leave) for (const a of g.members) a.leaving = Math.random() < 0.6;
  }

  // ------------------------------------------------------------------ update
  update(w: FlockWorld): void {
    this.world = w;
    const dt = Math.min(0.1, Math.max(0, w.dt)); this.time += dt; this.frame++;
    const P = w.player.pos, h = ((w.hour % 24) + 24) % 24;
    const despawn = 170;
    // groups gone far, or whose members all left
    for (let i = this.groups.length - 1; i >= 0; i--) {
      const g = this.groups[i];
      let cx = 0, cy = 0, cz = 0, n = 0;
      for (let k = g.members.length - 1; k >= 0; k--) {
        const a = g.members[k];
        if (a.state === 'gone') { g.members.splice(k, 1); const j = this.agents.indexOf(a); if (j >= 0) this.agents.splice(j, 1); this.pool.push(a); continue; }
        cx += a.pos.x; cy += a.pos.y; cz += a.pos.z; n++;
      }
      if (!n) { this.releaseGroup(g); continue; }
      g.c.set(cx / n, cy / n, cz / n);
      const d = Math.hypot(g.c.x - P.x, g.c.z - P.z);
      // diurnal birds go to roost at night (when out of sight)
      const roost = !this.forced && g.sp.life !== 'owl' && (h < 4.6 || h > 21.2) && d > 35;
      const owlDay = !this.forced && g.sp.life === 'owl' && h > 6 && h < 19.5 && d > 60;
      if (d > despawn || roost || owlDay) this.releaseGroup(g);
    }
    // spawn toward the wanted population, one group every couple of seconds
    this.spawnT -= dt;
    if (this.spawnT <= 0) {
      this.spawnT = 1.6;
      const want = this.wants(w);
      const ids = Object.keys(want);
      const start = this.frame % ids.length;
      for (let i = 0; i < ids.length; i++) {
        const id = ids[(i + start) % ids.length];
        let have = 0; for (const g of this.groups) if (g.sp.id === id) have++;
        if (have >= (want[id] ?? 0)) continue;
        if (this.agents.length > 140 * w.density) break;
        if (this.spawn(id, w)) break;
      }
    }
    // the truck: engine noise flushes what is near the road
    if (w.vehicle && w.vehicle.speed > 2) {
      const r = 14 + w.vehicle.speed * 1.4;
      for (const g of this.groups) if (g.mode !== 'flee' && g.sp.life !== 'raptor' && Math.hypot(g.c.x - w.vehicle.pos.x, g.c.z - w.vehicle.pos.z) < r) this.flush(g, w.vehicle.pos);
    }
    // crows find the owl by day, or a hawk sitting low
    if (this.frame % 30 === 0) this.lookForMobs(w);
    for (const g of this.groups) this.groupThink(g, w, dt);
    for (const a of this.agents) {
      a.dist = Math.hypot(a.pos.x - P.x, a.pos.z - P.z);
      // far birds think at a third of the rate (they keep moving in between)
      if (a.dist > 75 && (this.frame + (a.seed * 3 | 0)) % 3 !== 0) { a.far += dt; a.pos.addScaledVector(a.vel, dt); continue; }
      const ddt = dt + a.far; a.far = 0;
      this.think(a, w, ddt);
    }
    this.dt = dt;
    this.draw(w);
  }

  private lookForMobs(w: FlockWorld) {
    for (const g of this.groups) {
      if (g.sp.life !== 'corvid' || g.mode === 'mob' || g.mode === 'flee') continue;
      for (const o of this.agents) {
        if ((o.sp.life !== 'owl' && o.sp.life !== 'raptor') || o.state !== 'perch') continue;
        if (o.sp.life === 'owl' && w.hour > 4.5 && w.hour < 20.5 || o.sp.life === 'raptor') {
          if (g.c.distanceTo(o.pos) < 110) { g.mode = 'mob'; g.mob = o; g.t = 0; g.next = rnd(25, 45); this.emit('mob', o); break; }
        }
      }
    }
  }

  private groupThink(g: Group, w: FlockWorld, dt: number) {
    g.t += dt;
    const life = g.sp.life;
    if (life === 'flock' || life === 'ground' || life === 'corvid') {
      if (g.mode === 'mob') {
        const o = g.mob;
        if (!o || o.state === 'gone' || g.t > g.next) { g.mode = 'travel'; g.mob = null; this.pickTree(g, w, g.c, 30, 60); return; }
        g.goal.copy(o.pos);
        // the owl (or hawk) puts up with it a while, then leaves, chased
        if (g.t > g.next * 0.6 && o.state === 'perch') { this.flyTo(o, null, g.c, true); }
        return;
      }
      if (g.mode === 'flee') {
        if (g.t > g.next) { g.mode = 'travel'; this.pickTree(g, w, g.goal, 0, 14); }
        return;
      }
      if (g.mode === 'travel') {
        // once everyone has landed, rest
        let flying = 0; for (const a of g.members) if (a.state === 'fly') flying++;
        if (!flying) { g.mode = 'rest'; g.t = 0; g.next = rnd(12, 40) * (life === 'ground' ? 1.5 : 1); }
        return;
      }
      // resting: now and then the whole flock moves on (ground flocks drift by short flights)
      if (g.t > g.next) {
        g.t = 0;
        if (life === 'ground' || (life === 'corvid' && Math.random() < 0.5)) this.pickGround(g, w, g.c, 6, life === 'corvid' ? 30 : 14);
        else this.pickTree(g, w, g.c, 15, 45);
      }
    }
    if (life === 'duck' && g.mode === 'flee' && g.t > g.next) g.mode = 'rest';
  }
  /** the flock's next tree: each member gets its own branch there */
  private pickTree(g: Group, w: FlockWorld, from: THREE.Vector3, d0: number, d1: number) {
    for (let tries = 0; tries < 4; tries++) {
      const a = rnd(0, TAU), d = rnd(d0, d1);
      const x = from.x + Math.sin(a) * d, z = from.z + Math.cos(a) * d;
      const n = this.perches(w, x, z, 9, g.sp.life === 'corvid' ? 'top' : 'any');
      if (!n) continue;
      g.mode = 'travel'; g.t = 0; g.goal.set(x, 0, z);
      for (const m of g.members) {
        const p = this.buf[(Math.random() * n) | 0];
        if (m.state === 'fly') { m.dest.x = p.x; m.dest.y = p.y; m.dest.z = p.z; m.dest.kind = p.kind; m.hasDest = true; m.tgt.set(p.x, p.y, p.z); m.leaving = false; }
        else { m.flushDelay = rnd(0, 1.2); m.dest.x = p.x; m.dest.y = p.y; m.dest.z = p.z; m.dest.kind = p.kind; m.hasDest = true; }
      }
      g.goal.y = w.heightAt(x, z) + 10;
      return;
    }
    this.pickGround(g, w, from, 5, 15);
  }
  private pickGround(g: Group, w: FlockWorld, from: THREE.Vector3, d0: number, d1: number) {
    const a0 = rnd(0, TAU), d = rnd(d0, d1);
    const cx = from.x + Math.sin(a0) * d, cz = from.z + Math.cos(a0) * d;
    if (!this.onLand(w, cx, cz)) return;
    g.mode = 'travel'; g.t = 0; g.goal.set(cx, w.heightAt(cx, cz) + 3, cz);
    for (const m of g.members) {
      const x = cx + rnd(-3, 3), z = cz + rnd(-3, 3);
      m.dest.x = x; m.dest.y = w.heightAt(x, z); m.dest.z = z; m.dest.kind = 'ground'; m.hasDest = true;
      if (m.state !== 'fly') m.flushDelay = rnd(0, 1.5);
      else m.tgt.set(x, m.dest.y, z);
    }
  }

  // ------------------------------------------------------------------ one bird
  private flushDist(a: Agent, w: FlockWorld): number {
    if (this.calm) return 0;
    const P = w.player, base: Record<string, number> = { flock: 9, ground: 7, corvid: 18, raptor: 40, owl: 14, heron: 24, duck: 20, duckling: 12, hummer: 2.5 };
    const k = (P.speed > 4.5 ? 2 : P.speed > 2.2 ? 1.35 : 1) * (P.crouch ? 0.55 : 1) * (P.busy ? 2 : 1) * (P.still > 6 ? 0.7 : 1);
    return base[a.sp.life] * k;
  }
  private think(a: Agent, w: FlockWorld, dt: number) {
    a.t += dt; a.st += dt;
    const g = a.grp!;
    const h = ((w.hour % 24) + 24) % 24;
    // songs: by the clock (the dawn chorus, the dusk songs; owls at night)
    a.called -= dt;
    if (a.called <= 0) {
      const life = a.sp.life;
      const dawn = h > 4.3 && h < 8 ? 3.5 : h > 18 && h < 20.5 ? 1.6 : h > 12.5 && h < 16 ? 0.4 : 1;
      let every = 0;
      if (life === 'owl') every = h < 5 || h > 20 ? rnd(14, 40) : 0;
      else if (h > 4.3 && h < 21) every = life === 'ground' || life === 'flock' ? rnd(6, 22) / dawn : life === 'corvid' ? rnd(6, 20) : life === 'raptor' ? rnd(25, 70) : life === 'duck' ? rnd(20, 60) : life === 'heron' ? 0 : life === 'hummer' ? rnd(3, 6) : 0;
      if (every > 0 && a.dist < 140) {
        if (life === 'corvid') { this.call(a, w); if (Math.random() < 0.6) a.called = 0.45; else a.called = every; }   // caws come in runs
        else { this.call(a, w, a.sp.id === 'robin' ? 1 : 0.8); a.called = every; }
        if (a.state === 'perch' || a.state === 'ground') { a.hpG = -0.35; a.next = Math.max(a.next, a.st + 0.6); }
      } else a.called = every || rnd(15, 40);
    }
    // the flush
    if (a.flushDelay >= 0) {
      a.flushDelay -= dt;
      if (a.flushDelay < 0) {
        a.flushDelay = -1;
        if (a.state !== 'fly' && a.state !== 'soar') {
          if (g.mode === 'flee' || a.leaving) { this.flyTo(a, null, w.player.pos, a.leaving); if (!a.leaving) { a.tgt.copy(g.goal); a.hasDest = false; } }
          else if (a.hasDest) this.flyTo(a, a.dest);
          if (a.sp.life === 'ground' && a.sp.id === 'junco') this.call(a, w, 0.6);
        }
      }
    }
    switch (a.state) {
      case 'perch': this.perchThink(a, w, dt); break;
      case 'ground': this.groundThink(a, w, dt); break;
      case 'fly': this.flight(a, w, dt); break;
      case 'soar': this.soar(a, w, dt); break;
      case 'swim': case 'dabble': case 'dive': this.swim(a, w, dt); break;
      case 'wade': case 'strike': this.wade(a, w, dt); break;
      case 'hover': this.hover(a, w, dt); break;
    }
    // the head: quick snaps to its goals (birds move their heads in jerks), the wings to their fold
    const hk = a.sp.life === 'owl' ? 4 : 14;
    a.hy = dampAng(a.hy, a.hyG, hk, dt); a.hp = damp(a.hp, a.hpG, hk, dt);
    a.fold = damp(a.fold, a.foldGoal, a.foldGoal > a.fold ? 7 : 14, dt);
  }

  /** sitting in a tree: looks about, preens, sings, hops along, flushes */
  private perchThink(a: Agent, w: FlockWorld, dt: number) {
    const g = a.grp!, P = w.player;
    a.foldGoal = 1; a.amp = 0; a.pos.set(a.perch.x, a.perch.y, a.perch.z);
    a.pitch = damp(a.pitch, 0, 6, dt); a.roll = damp(a.roll, 0, 6, dt);
    const fd = this.flushDist(a, w);
    if (a.dist < fd && a.flushDelay < 0) {
      if (a.sp.life === 'owl') { this.flyTo(a, null, P.pos); return; }
      this.flush(g, P.pos);
      return;
    }
    // mobbing crows sit round the owl, cawing, and swoop at it
    if (g.mode === 'mob' && g.mob && a.st > a.next) {
      const o = g.mob, ang = rnd(0, TAU), r = rnd(2, 6);
      const n = this.perches(w, o.pos.x, o.pos.z, 8);
      const p = n ? this.buf[(Math.random() * n) | 0] : null;
      if (Math.random() < 0.4 || !p) { this.flyTo(a, { x: o.pos.x + Math.sin(ang) * r, y: o.pos.y + rnd(0.5, 3), z: o.pos.z + Math.cos(ang) * r, kind: 'branch' }); a.leaving = false; }
      else this.flyTo(a, p);
      a.next = rnd(1, 4); this.call(a, w);
      return;
    }
    if (a.st > a.next) {
      a.next = a.st + (a.sp.life === 'owl' ? rnd(2, 6) : rnd(0.4, 2.2));
      const r = Math.random();
      if (a.sp.life === 'owl') {
        // the owl's slow head swivels; at night it drops on prey now and then
        a.hyG = rnd(-2.0, 2.0); a.hpG = rnd(-0.2, 0.35);
        const night = w.hour < 5 || w.hour > 20;
        if (night && r < 0.12) { const x = a.pos.x + rnd(-8, 8), z = a.pos.z + rnd(-8, 8); if (this.onLand(w, x, z)) { this.flyTo(a, { x, y: w.heightAt(x, z), z, kind: 'ground' }); a.prey = 1; } }
        else if (night && r < 0.2) { const n = this.perches(w, a.pos.x, a.pos.z, 25, 'low'); if (n) this.flyTo(a, this.buf[(Math.random() * n) | 0]); }
        return;
      }
      if (a.sp.life === 'raptor') {
        a.hyG = rnd(-1.2, 1.2); a.hpG = rnd(0, 0.5);
        if (r < 0.06) { const x = a.pos.x + rnd(-25, 25), z = a.pos.z + rnd(-25, 25); if (this.onLand(w, x, z)) { this.flyTo(a, { x, y: w.heightAt(x, z), z, kind: 'ground' }); a.prey = 1; } }
        else if (r < 0.1 && w.hour > 9.5 && w.hour < 16.5) { this.setState(a, 'soar'); a.foldGoal = 0; g.goal.set(a.pos.x, a.pos.y + 30, a.pos.z); a.vel.set(Math.sin(a.yaw) * 5, 2, Math.cos(a.yaw) * 5); }
        return;
      }
      // songbirds: look round in jerks, preen, glean, hop to the next twig in the same tree
      if (r < 0.55) { a.hyG = rnd(-1.1, 1.1); a.hpG = rnd(-0.3, 0.5); }
      else if (r < 0.7) { a.hyG = rnd(-2.4, 2.4) * 0.8; a.hpG = 0.9; a.next = a.st + rnd(0.8, 1.6); }                  // preening
      else if (r < 0.85 || a.sp.id === 'crow') { a.hpG = 0.7; a.hyG = rnd(-0.5, 0.5); }                                   // gleaning
      else {
        // a hop to a near branch (a waxwing sallies out after a fly and back)
        if (a.sp.id === 'waxwing' && Math.random() < 0.5) {
          a.tgt.set(a.pos.x + rnd(-4, 4), a.pos.y + rnd(0.5, 2.5), a.pos.z + rnd(-4, 4));
          const back: Perch = { x: a.perch.x, y: a.perch.y, z: a.perch.z, kind: 'branch' };
          this.flyTo(a, back); a.tgt.set(a.pos.x + rnd(-4, 4), a.pos.y + rnd(0.8, 2.5), a.pos.z + rnd(-4, 4)); a.prey = 2;
          return;
        }
        const n = this.perches(w, a.pos.x, a.pos.z, 4);
        if (n) { const p = this.buf[(Math.random() * n) | 0]; if (Math.hypot(p.x - a.pos.x, p.z - a.pos.z) < 6) this.flyTo(a, p); }
      }
    }
  }

  /** on the ground: hops (finches, juncos), runs and stops (robins), walks (crows), pecks and scratches */
  private groundThink(a: Agent, w: FlockWorld, dt: number) {
    const g = a.grp!, P = w.player, id = a.sp.id;
    a.foldGoal = 1; a.amp = 0;
    const fd = this.flushDist(a, w);
    if (a.dist < fd && a.flushDelay < 0) {
      // a crow walks off first if you're not too close; the rest fly to the trees
      if (a.sp.life === 'corvid' && a.dist > fd * 0.6 && w.player.speed < 2.5) { a.yaw = Math.atan2(a.pos.x - P.pos.x, a.pos.z - P.pos.z); a.vel.set(Math.sin(a.yaw) * 1.1, 0, Math.cos(a.yaw) * 1.1); }
      else { this.flush(g, P.pos); if (!g.members.some((m) => m.hasDest)) this.pickTree(g, w, g.c, 8, 25); return; }
    }
    if (a.st > a.next) {
      const r = Math.random();
      if (id === 'robin') {
        // run - stop - cock the head - (sometimes) pull a worm
        if (a.vel.lengthSq() > 0.01) { a.vel.set(0, 0, 0); a.next = a.st + rnd(0.8, 2.2); a.hyG = rnd(-0.7, 0.7); a.hpG = 0.15; }
        else if (r < 0.35) { a.hpG = 1.1; a.next = a.st + rnd(0.5, 1.2); }
        else { a.yaw += rnd(-1.2, 1.2); a.vel.set(Math.sin(a.yaw) * 1.6, 0, Math.cos(a.yaw) * 1.6); a.next = a.st + rnd(0.3, 0.7); a.hpG = -0.1; a.hyG = 0; }
      } else if (a.sp.life === 'corvid') {
        if (r < 0.45) { a.yaw += rnd(-1, 1); a.vel.set(Math.sin(a.yaw) * 0.7, 0, Math.cos(a.yaw) * 0.7); a.next = a.st + rnd(1, 3); a.hpG = 0.1; }
        else { a.vel.set(0, 0, 0); a.hpG = r < 0.75 ? 0.9 : -0.2; a.hyG = rnd(-1, 1); a.next = a.st + rnd(0.6, 2); }
      } else {
        // hops: a short bound, then pecking / scratching; drift with the flock
        if (r < 0.5) {
          const c = g.c; const toC = Math.atan2(c.x - a.pos.x, c.z - a.pos.z);
          a.yaw = Math.hypot(c.x - a.pos.x, c.z - a.pos.z) > 3 ? toC + rnd(-0.6, 0.6) : a.yaw + rnd(-1.4, 1.4);
          a.vel.set(Math.sin(a.yaw) * 0.9, 1.1, Math.cos(a.yaw) * 0.9);
          a.next = a.st + rnd(0.2, 0.9);
        } else { a.hpG = r < 0.85 ? 0.85 : 0; a.hyG = rnd(-0.8, 0.8); a.next = a.st + rnd(0.3, 1.2); }
      }
    }
    // move (hops arc up and drop)
    if (a.vel.lengthSq() > 1e-4) {
      a.pos.x += a.vel.x * dt; a.pos.z += a.vel.z * dt;
      const gy = w.heightAt(a.pos.x, a.pos.z);
      if (a.vel.y !== 0) { a.pos.y += a.vel.y * dt; a.vel.y -= 9 * dt; if (a.pos.y <= gy) { a.pos.y = gy; a.vel.set(0, 0, 0); } }
      else a.pos.y = gy;
      if (!this.onLand(w, a.pos.x, a.pos.z)) { a.yaw += Math.PI; a.vel.set(0, 0, 0); }
      if (a.vel.lengthSq() > 0.01) a.hpG = Math.min(a.hpG, 0.1);
    } else a.pos.y = w.heightAt(a.pos.x, a.pos.z);
    // a hop's bob of the head
    a.pitch = damp(a.pitch, 0, 8, dt); a.roll = 0;
  }

  /** flight: take-off, the cruise in the species' style (flock birds in a loose ball), the flare and landing */
  private flight(a: Agent, w: FlockWorld, dt: number) {
    const g = a.grp!, s = a.sp;
    const v = this._v, want = this._w;
    // where to: the destination, or with the flock toward its goal (keeping its place in the ball)
    if (!a.hasDest) {
      if (g.members.length > 2 && g.mode !== 'rest' && !a.leaving) { a.tgt.copy(g.goal).add(a.off); }
    } else if (a.dest.kind === 'ground' || a.dest.kind === 'branch' || a.dest.kind === 'top' || a.dest.kind === 'water' || a.dest.kind === 'shallows') a.tgt.set(a.dest.x, a.dest.y, a.dest.z);
    if (a.prey === 2 && a.st > 0.7) a.prey = 0;     // the waxwing's sally: out, snap, back
    v.subVectors(a.tgt, a.pos);
    if (a.prey === 2) v.set(a.dest.x - a.pos.x + Math.sin(a.t * 3) * 2, a.dest.y + 1.5 - a.pos.y, a.dest.z - a.pos.z);
    const dh = Math.hypot(v.x, v.z), dd = v.length();
    const gy = w.heightAt(a.pos.x, a.pos.z);
    const cruise = s.life === 'heron' || s.life === 'duck' ? 4 : s.life === 'corvid' ? 14 : s.life === 'owl' ? 5 : 11;
    const wantY = dh > 12 ? Math.max(a.tgt.y, gy + cruise) : a.tgt.y + (dh > 2 ? 0.6 : 0);
    const spd = s.speed * (dh < 6 ? Math.max(0.3, dh / 6) : 1) * (g.mode === 'flee' ? 1.2 : 1);
    want.set(v.x / Math.max(dh, 1e-3) * spd, (wantY - a.pos.y) * (dh < 4 ? 2.4 : 1.1), v.z / Math.max(dh, 1e-3) * spd);
    if (a.st < 0.35) want.y = Math.max(want.y, s.life === 'heron' || s.life === 'duck' ? 1.4 : 2.8);
    // a flock: steer apart from close neighbours and along with the rest
    if (g.members.length > 2 && (s.life === 'flock' || s.life === 'ground' || s.life === 'corvid')) {
      // the flock: apart from the nearest, along with the rest, and in toward the middle (a tight, turning ball)
      let sx = 0, sy = 0, sz = 0, ax = 0, ay = 0, az = 0, cx = 0, cy = 0, cz = 0, n = 0;
      for (const o of g.members) {
        if (o === a || o.state !== 'fly') continue;
        const dx = a.pos.x - o.pos.x, dy = a.pos.y - o.pos.y, dz = a.pos.z - o.pos.z, d2 = dx * dx + dy * dy + dz * dz;
        if (d2 < 0.6) { const k = 1 / Math.max(0.05, d2); sx += dx * k; sy += dy * k; sz += dz * k; }
        if (d2 < 100) { ax += o.vel.x; ay += o.vel.y; az += o.vel.z; cx += o.pos.x; cy += o.pos.y; cz += o.pos.z; n++; }
      }
      want.x += clamp(sx, -6, 6) * 0.3; want.y += clamp(sy, -4, 4) * 0.25; want.z += clamp(sz, -6, 6) * 0.3;
      if (n && dh > 3) {
        const coh = 0.9;
        want.x = want.x * 0.6 + ax / n * 0.4 + (cx / n - a.pos.x) * coh;
        want.y = want.y * 0.7 + ay / n * 0.3 + (cy / n - a.pos.y) * coh * 0.6;
        want.z = want.z * 0.6 + az / n * 0.4 + (cz / n - a.pos.z) * coh;
      }
    }
    // the style: finches bound (bursts of flaps and closed-wing dips), the rest flap or flap-and-glide
    let flapping = true;
    if (s.flight === 'undulate' && dh > 3 && a.st > 0.4) {
      const cyc = (a.t * 1.8 + a.seed) % 1;
      flapping = cyc < 0.55;
      want.y += flapping ? 1.3 : -1.6;
      a.foldGoal = flapping ? 0 : 0.85;
    } else if (s.flight === 'flapglide' && dh > 4 && a.st > 0.6) {
      flapping = (a.t * 0.45 + a.seed) % 1 < 0.4; a.foldGoal = 0;
    } else if (s.life === 'corvid' && dh > 6) { flapping = (a.t * 0.25 + a.seed) % 1 < 0.8; a.foldGoal = 0; }
    else a.foldGoal = 0;
    const kAcc = dh < 3 ? 6 : 2.6;
    a.vel.x = damp(a.vel.x, want.x, kAcc, dt); a.vel.y = damp(a.vel.y, want.y, kAcc, dt); a.vel.z = damp(a.vel.z, want.z, kAcc, dt);
    a.pos.addScaledVector(a.vel, dt);
    if (a.pos.y < gy + 0.08 && a.dest.kind !== 'ground' && a.dest.kind !== 'water' && a.dest.kind !== 'shallows') a.pos.y = gy + 0.08;
    if (a.pos.y < gy) a.pos.y = gy;
    const hs = Math.hypot(a.vel.x, a.vel.z);
    if (hs > 0.3) { const ny = Math.atan2(a.vel.x, a.vel.z); a.roll = damp(a.roll, clamp(-wrap(ny - a.yaw) * 6, -0.7, 0.7), 4, dt); a.yaw = dampAng(a.yaw, ny, 6, dt); }
    // the flare: nose up, wings beating hard, as it comes in
    const flare = !a.leaving && a.hasDest && dd < 2.2 ? 1 - dd / 2.2 : 0;
    a.pitch = damp(a.pitch, -Math.atan2(a.vel.y, Math.max(hs, 0.6)) * 0.55 - flare * 0.7, 6, dt);
    // wingbeat depth: deep in small birds, shallower in the big ones (a crow's rowing beat, a heron's slow bow)
    const depth = s.shape.len < 0.13 ? 0.95 : s.life === 'duck' ? 0.75 : 0.62;
    a.amp = flapping || flare > 0 ? depth + flare * 0.25 : 0.05;
    a.lift = flapping ? 0 : (s.life === 'raptor' || s.life === 'corvid' || s.life === 'owl' ? 0.1 : 0.02);
    a.phase += s.hz * TAU * dt * (flapping ? 1 : 0.15) * (1 + flare * 0.4) * (s.life === 'duck' ? 1.25 : 1);
    a.hyG = 0; a.hpG = s.life === 'heron' ? -0.9 : 0;           // the heron folds its neck back in flight
    // arrived
    if (!a.leaving && a.hasDest && dd < Math.max(0.15, spd * dt * 1.5)) {
      a.hasDest = false;
      if (a.prey === 1) { this.emit('catch', a); a.prey = 0; }
      this.sitAt(a, a.dest);
      a.pitch = 0;
      if (a.dest.kind === 'water') a.pos.y = w.waterY;
      return;
    }
    // leaving: it goes when well away (or the flock re-forms on a new tree)
    if (a.leaving && (a.st > 30 || a.dist > 160)) a.state = 'gone';
    if (!a.hasDest && !a.leaving && g.mode === 'rest' && a.st > 2) { this.pickTree(g, w, a.pos, 5, 20); }
    if (!a.hasDest && !a.leaving && dh < 3 && g.mode !== 'flee') { this.pickTree(g, w, a.pos, 2, 12); }
  }

  /** a hawk on a thermal: wide slow circles in a shallow V, drifting; screams; stoops; comes down to a snag */
  private soar(a: Agent, w: FlockWorld, dt: number) {
    const g = a.grp!;
    a.foldGoal = 0; a.lift = 0.12 + 0.03 * Math.sin(a.t * 0.7); a.amp = 0.03;
    a.phase += 0.6 * dt;
    // circle the thermal's centre, which drifts with the breeze
    g.goal.x += dt * 0.6; g.goal.z += dt * 0.25;
    const r = 28 + 6 * Math.sin(a.seed * 9), cx = g.goal.x - a.pos.x, cz = g.goal.z - a.pos.z;
    const tang = Math.atan2(cx, cz) + Math.PI / 2 * (Math.hypot(cx, cz) > r ? 0.75 : 1.05);
    a.yaw = dampAng(a.yaw, tang, 0.8, dt);
    const gy = w.heightAt(a.pos.x, a.pos.z), alt = 45 + 15 * Math.sin(a.t * 0.05 + a.seed * 6);
    a.vel.set(Math.sin(a.yaw) * 8.5, (gy + alt - a.pos.y) * 0.15, Math.cos(a.yaw) * 8.5);
    a.pos.addScaledVector(a.vel, dt);
    a.roll = damp(a.roll, -0.35, 2, dt); a.pitch = damp(a.pitch, 0, 2, dt);
    a.hyG = 0.25 * Math.sin(a.t * 0.4); a.hpG = 0.35;
    // a few flaps now and then
    if (Math.sin(a.t * 0.37 + a.seed * 4) > 0.93) { a.amp = 0.7; a.phase += 2.6 * TAU * dt; a.lift = 0; }
    if (a.st > a.next + 40) {
      a.next = rnd(20, 60);
      const r2 = Math.random();
      if (r2 < 0.35 || w.hour > 17 || w.hour < 9) { const n = this.perches(w, a.pos.x, a.pos.z, 60, 'top'); if (n) { this.flyTo(a, this.buf[(Math.random() * n) | 0]); return; } }
      else if (r2 < 0.6) { const x = a.pos.x + rnd(-20, 20), z = a.pos.z + rnd(-20, 20); if (this.onLand(w, x, z)) { this.flyTo(a, { x, y: w.heightAt(x, z), z, kind: 'ground' }); a.prey = 1; return; } }
      a.st = 0;
    }
  }

  /** ducks: paddling about, the brood in a line behind the hen, dabbling, diving; fleeing to open water */
  private swim(a: Agent, w: FlockWorld, dt: number) {
    const g = a.grp!, s = a.sp, P = w.player;
    a.foldGoal = 1; a.amp = 0; a.roll = Math.sin(a.t * 1.1 + a.seed * 7) * 0.03;
    const sink = s.sink ?? (s.life === 'duckling' ? 0.035 : s.shape.depth * 0.45 + s.shape.leg);
    if (a.state === 'dive') {
      // under: gone for a while, up again a few metres on
      a.pos.y = w.waterY - 1;
      a.pos.x += Math.sin(a.yaw) * dt * 1.3; a.pos.z += Math.cos(a.yaw) * dt * 1.3;
      if (!this.openWater(w, a.pos.x, a.pos.z, 0.3)) a.yaw += Math.PI * dt;
      if (a.st > a.next) { this.setState(a, 'swim'); a.pos.y = w.waterY - sink; a.next = rnd(4, 12); if (Math.random() < 0.3 && s.id === 'merganser') this.emit('catch', a); }
      return;
    }
    if (a.state === 'dabble') {
      a.pitch = damp(a.pitch, 1.35, 5, dt); a.pos.y = w.waterY - sink;
      if (a.st > a.next) { this.setState(a, 'swim'); a.next = rnd(3, 9); }
      return;
    }
    a.pitch = damp(a.pitch, 0, 4, dt);
    // the threat
    const fd = this.flushDist(a, w);
    if (a.dist < fd && g.mode !== 'flee') { this.flush(g, P.pos); if (s.id === 'merganser') this.call(a, w); }
    if (a.flushDelay >= 0) return;
    let speed = 0.25, wantYaw = a.yaw;
    if (a.leader && a.leader.state !== 'gone') {
      // a duckling: keep in line behind the one ahead, darting after insects now and then
      const L = a.leader, bx = L.pos.x - Math.sin(L.yaw) * 0.32, bz = L.pos.z - Math.cos(L.yaw) * 0.32;
      const dx = bx - a.pos.x, dz = bz - a.pos.z, d = Math.hypot(dx, dz);
      wantYaw = Math.atan2(dx, dz); speed = clamp(d * 2.2, 0, g.mode === 'flee' ? 2.2 : 1.4);
      if (a.st > a.next) { a.next = a.st + rnd(4, 14); if (Math.random() < 0.25 && g.mode !== 'flee') { this.setState(a, 'dive'); a.next = rnd(1.2, 2.5); return; } a.hyG = rnd(-0.8, 0.8); }
      if (L.state === 'dive') speed *= 0.4;
    } else {
      // an adult: a slow paddle along the shore (or out to open water when alarmed)
      if (g.mode === 'flee') { wantYaw = Math.atan2(w.lake.x - a.pos.x, w.lake.z - a.pos.z) + Math.sin(a.t * 0.7) * 0.3; speed = 1.1; }
      else if (a.st > a.next) {
        a.next = a.st + rnd(3, 9);
        const r = Math.random(), hasBrood = g.members.some((m) => m.leader === a);
        if (s.id === 'mallard' && r < 0.35) { this.setState(a, 'dabble'); a.next = rnd(2, 5); return; }
        if ((s.id === 'merganser_m' || (s.id === 'merganser' && !hasBrood)) && r < 0.4) { this.setState(a, 'dive'); a.next = rnd(10, 22); this.emit('dive', a); return; }
        a.hyG = rnd(-0.9, 0.9);
        a.yaw += rnd(-0.9, 0.9);
      }
      wantYaw = a.yaw;
      // keep in water deep enough, and (the hen) near the shore
      const nx = a.pos.x + Math.sin(a.yaw) * 2, nz = a.pos.z + Math.cos(a.yaw) * 2;
      if (!this.openWater(w, nx, nz, 0.35)) wantYaw = Math.atan2(w.lake.x - a.pos.x, w.lake.z - a.pos.z) + rnd(-0.8, 0.8);
      const toC = Math.hypot(a.pos.x - w.lake.x, a.pos.z - w.lake.z) / w.lake.r;
      if (g.mode !== 'flee' && toC < 0.6 && s.id === 'merganser') wantYaw = Math.atan2(a.pos.x - w.lake.x, a.pos.z - w.lake.z);
      // the drakes keep together
      if (g.members.length > 1 && s.id !== 'merganser') { const c = g.c; if (Math.hypot(c.x - a.pos.x, c.z - a.pos.z) > 3) wantYaw = Math.atan2(c.x - a.pos.x, c.z - a.pos.z); }
      speed = g.mode === 'flee' ? 1.1 : 0.3;
    }
    a.yaw = dampAng(a.yaw, wantYaw, 2.5, dt);
    a.vel.set(Math.sin(a.yaw) * speed, 0, Math.cos(a.yaw) * speed);
    a.pos.x += a.vel.x * dt; a.pos.z += a.vel.z * dt;
    a.pos.y = w.waterY - sink + Math.sin(a.t * 2 + a.seed * 5) * 0.006;
  }

  /** the heron in the shallows: stalk, freeze, strike, swallow; it flies off down the shore when crowded */
  private wade(a: Agent, w: FlockWorld, dt: number) {
    const P = w.player;
    a.foldGoal = 1; a.amp = 0;
    a.pos.y = w.heightAt(a.pos.x, a.pos.z);
    const fd = this.flushDist(a, w);
    if (a.dist < fd) {
      this.call(a, w);
      // a new stretch of shallows 60-160 m along the shore
      const L = w.lake, a0 = Math.atan2(a.pos.x - L.x, a.pos.z - L.z);
      for (let i = 0; i < 20; i++) {
        const ang = a0 + (Math.random() < 0.5 ? -1 : 1) * rnd(0.5, 1.4), d = L.r * rnd(0.7, 1.05);
        const x = L.x + Math.sin(ang) * d, z = L.z + Math.cos(ang) * d;
        if (this.shallow(w, x, z) && Math.hypot(x - P.pos.x, z - P.pos.z) > 40) { this.flyTo(a, { x, y: w.heightAt(x, z), z, kind: 'shallows' }); this.emit('flush', a); return; }
      }
      this.flyTo(a, null, P.pos); return;
    }
    if (a.state === 'strike') {
      // the lunge and back
      const u = a.st / 0.55;
      a.hpG = u < 0.3 ? 1.35 : u < 1 ? 1.35 : -0.25;
      if (a.st > 0.55 && a.st < 0.6 && Math.random() < 0.45) this.emit('catch', a);
      if (a.st > 1.6) { this.setState(a, 'wade'); a.next = rnd(2, 6); a.hpG = 0.4; }
      return;
    }
    if (a.st > a.next) {
      const r = Math.random();
      if (r < 0.25) { this.setState(a, 'strike'); a.hpG = 1.35; return; }
      if (r < 0.65) {
        // a slow step or two, the head forward and low
        const ny = a.yaw + rnd(-0.6, 0.6), nx = a.pos.x + Math.sin(ny) * 0.35, nz = a.pos.z + Math.cos(ny) * 0.35;
        if (this.shallow(w, nx, nz)) { a.yaw = ny; a.vel.set(Math.sin(ny) * 0.14, 0, Math.cos(ny) * 0.14); } else a.yaw += Math.PI * 0.5;
        a.next = a.st + rnd(1.5, 3.5); a.hpG = 0.45; a.hyG = rnd(-0.3, 0.3);
      } else { a.vel.set(0, 0, 0); a.next = a.st + rnd(3, 9); a.hpG = r < 0.9 ? 0.55 : -0.2; a.hyG = rnd(-0.6, 0.6); }   // the freeze
    }
    if (a.vel.lengthSq() > 1e-4) { a.pos.x += a.vel.x * dt; a.pos.z += a.vel.z * dt; if (a.st > a.next - 0.5) a.vel.set(0, 0, 0); }
    a.pitch = damp(a.pitch, 0, 4, dt);
  }

  /** a hummingbird: hovers at a bloom, darts to the next, perches on a twig, comes to look at you */
  private hover(a: Agent, w: FlockWorld, dt: number) {
    const P = w.player;
    a.foldGoal = 0; a.amp = 1.15; a.lift = 0; a.phase = a.t * 53 * TAU;
    if (a.st > a.next) {
      a.st = 0; a.next = rnd(0.8, 2.6);
      const r = Math.random();
      if (r < 0.12 && a.dist < 9 && P.speed < 0.5) {
        // a look at the player's face
        a.dest.x = P.hand.x + rnd(-0.2, 0.2); a.dest.y = P.hand.y + 0.35; a.dest.z = P.hand.z + rnd(-0.2, 0.2); a.dest.kind = 'flower';
      } else {
        const n = w.flowers ? w.flowers(a.pos.x, a.pos.z, 4, this.buf) : 0;
        if (n) { const f = this.buf[(Math.random() * n) | 0]; a.dest.x = f.x; a.dest.y = f.y; a.dest.z = f.z; a.dest.kind = 'flower'; }
      }
    }
    if (P.speed > 3 && a.dist < 4) { a.dest.x = a.pos.x + (a.pos.x - P.pos.x) * 3; a.dest.z = a.pos.z + (a.pos.z - P.pos.z) * 3; a.dest.y = w.heightAt(a.dest.x, a.dest.z) + 2; }
    // hold 8 cm off the bloom, bill to it; dart there fast
    const ang = Math.atan2(a.dest.x - a.pos.x, a.dest.z - a.pos.z);
    const tx = a.dest.x - Math.sin(ang) * 0.1, tz = a.dest.z - Math.cos(ang) * 0.1, ty = a.dest.y + 0.02;
    const k = 5;
    a.vel.set((tx - a.pos.x) * k, (ty - a.pos.y) * k, (tz - a.pos.z) * k);
    const sp = a.vel.length(); if (sp > a.sp.speed) a.vel.multiplyScalar(a.sp.speed / sp);
    a.pos.addScaledVector(a.vel, dt);
    a.pos.x += Math.sin(a.t * 7.3) * 0.002; a.pos.y += Math.sin(a.t * 5.1) * 0.002;
    a.yaw = dampAng(a.yaw, ang, 10, dt);
    a.pitch = damp(a.pitch, -0.75 + clamp(sp * 0.08, 0, 0.6), 8, dt);   // upright in the hover, flatter when darting
    a.roll = 0; a.hyG = 0; a.hpG = 0.2;
    if (a.dist > 90) a.state = 'gone';
  }

  // ------------------------------------------------------------------ drawing
  private draw(w: FlockWorld) {
    for (const m of this.meshes.values()) m.begin();
    const P = w.player.pos;
    for (const a of this.agents) {
      if (a.state === 'gone' || a.state === 'dive') continue;
      const d = Math.hypot(a.pos.x - P.x, a.pos.z - P.z);
      if (d > 150) continue;
      // a perched bird sits 'on' its perch: the model's feet are its origin
      if (d < NEAR_BODY_M && this.bodiesOk && this.wearBody(a)) continue;
      a.fm.add(a.pos.x, a.pos.y, a.pos.z, a.yaw, a.pitch, a.roll, a.scale, a.phase, a.fold, a.hy, a.hp, a.amp, a.lift, 0, 0);
    }
    for (const m of this.meshes.values()) m.end();
    // bodies of birds gone out of range (or away) go back to the spares
    this.near.forEach(this.release);
    this.nearSeen.clear();
  }
  /** r8-wild: draw a near crow or robin as its real rigged body: placed like the instanced bird, clip from its state */
  private wearBody(a: Agent): boolean {
    const nb = NEAR_BODY[a.sp.id];
    if (!nb) return false;
    let b = this.near.get(a);
    if (!b) {
      if (this.near.size >= NEAR_BODY_MAX) return false;
      let pool = this.bodyPool.get(nb.id);
      if (!pool) { pool = []; this.bodyPool.set(nb.id, pool); }
      b = pool.pop() ?? new Body(nb.id);
      b.root.rotation.order = 'YXZ';
      this.near.set(a, b); this.object.add(b.root);
    }
    this.nearSeen.add(a);
    b.root.position.copy(a.pos);
    b.root.rotation.set(a.pitch, a.yaw, a.roll);
    b.root.scale.setScalar(a.scale * nb.k);
    const s = a.state;
    if (s === 'perch' || s === 'ground') {
      if (a.hp > 0.6 && b.has('eat')) b.play('eat', 0.2);
      else if (s === 'ground' && a.vel.lengthSq() > 0.04 && b.has('walk')) b.play('walk', 0.15, 1.5);
      else b.play('idle', 0.3);
    } else if (a.amp > 0.12 || s === 'hover') b.play('fly', 0.12, nb.flap);
    else b.play('glide', 0.25);
    b.update(this.dt);
    return true;
  }
}
