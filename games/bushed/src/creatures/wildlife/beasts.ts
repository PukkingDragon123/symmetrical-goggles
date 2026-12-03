// THE BEASTS (round 7): the bush's bigger and odder mammals, with their own days and nights.
//   black bear    a sow (and sometimes cubs at her heels) ambling and nosing about logs and stumps by day, asleep
//                 in the heat of the afternoon, at the cabin's trash can at night. Curious: hears you, stands up on
//                 its hind legs to look and smell, drops and walks off. Surprised close it huffs, pops its jaw and
//                 bluff-charges a few steps, then runs. Gunshots, the truck and axe work send it off
//   red fox       trots its rounds at dusk and night and early morning; mouses in the clearings (stalk, freeze with
//                 the head cocked, the high pounce); sits and watches you from a safe distance; barks in the dark;
//                 bolts, stops at a distance and looks back
//   beaver        at its lodge by the lake shore from dusk to dawn: swims the shallows with only head and back
//                 showing, gnaws at the shore trees, swims sticks back to the lodge and dives with them (building);
//                 alarmed it slaps the water with its tail like a gunshot and dives
//   raccoon       a night prowler: straight to the cabin's trash can (it stands up to get into it), or washing its
//                 food at the water's edge; freezes in the flashlight with its eyes shining, then waddles off
//   porcupine     waddles, chews bark at the foot of a tree; crowded, it turns its back, raises its quills and
//                 chatters its teeth, and swats with its tail if you push it
//   chipmunk      dashes about logs and stumps by day, tail straight up; stops to stuff its cheeks; chips an
//                 alarm and dives into its burrow
// Bodies (realbody.ts): the bear from WildMesh's bear (bear/bear.glb); the porcupine is the bear reshaped and
// repainted (realVariant). Round 8: the red fox, raccoon, beaver and chipmunk are real-anatomy models (CC-BY Sketchfab
// sculpts, fox/raccoon/beaver/chipmunk.glb), decimated and fitted to the dog, bear and squirrel rigs by
// tools/blender/fauna/real8.py, so they play those rigs' clips. Each gait plays at the rate its measured foot plants
// call for (NAT), the body pitches and rolls with the ground, and the head scans, ears flick, chest breathes and tail
// sways on top of the clips.
//   const b = new Beasts(); scene.add(b.object); b.update(world); b.noise(pos, level, kind)
import * as THREE from 'three';
import { RealBody, realAsset, realAssetNow, realVariant, AX, type RealAsset, type VariantSpec } from '../game/realbody';
import { registerPreload } from '../preload';
import { addFur, type Fur } from '../fur';
import { clamp, damp, dampAngle, wrapAngle } from '../rig';

export type BeastKind = 'bear' | 'cub' | 'fox' | 'beaver' | 'raccoon' | 'porcupine' | 'chipmunk';
const TAU = Math.PI * 2;
const rnd = (a: number, b: number) => a + Math.random() * (b - a);

// ------------------------------------------------------------------------------------------------ bodies
const C = (h: number): [number, number, number] => [(h >> 16) & 255, (h >> 8) & 255, h & 255];
const VARIANTS: Record<Exclude<BeastKind, 'bear'>, VariantSpec> = {
  cub: { base: 'bear/bear_small.glb', scale: 0.42, reshape: [{ bones: ['head'], scale: [1.18, 1.18, 1.1] }, { bones: ['earL', 'earR'], scale: [1.3, 1.3, 1.3] }],
    paint: () => ({ style: 'fur', len: 0.045, bead: 0.006 }) },
  // round 8: real-anatomy bodies in the source rig's frame (scale = SIZE k); the photographed coats are kept as they are
  raccoon: { base: 'raccoon/raccoon.glb', scale: 0.33, paint: () => ({ style: 'fur' }) },
  beaver: { base: 'beaver/beaver.glb', scale: 0.36, paint: () => ({ style: 'fur' }) },
  porcupine: {
    base: 'bear/bear_small.glb', scale: 0.3,
    reshape: [{ bones: ['tail1', 'tail2'], scale: [2.4, 1.4, 2.4] }, { bones: ['spine1', 'spine2'], scale: [1.15, 1.2, 1] }],
    paint: (b) => {
      const H = b.max.y - b.min.y;
      return { style: 'hair', len: 0.05, bead: 0.004, coat: [
        { col: C(0x2a2420), mode: 'lum', mid0: 0.2 },
        { col: C(0xb8ac94), mode: 'lum', mid0: 0.2, k: 0.55, above: [b.min.y + H * 0.7, H * 0.08] },                   // pale quill tips over the back
      ] };
    },
  },
  fox: { base: 'fox/fox.glb', scale: 0.6, shineCol: 0xf0e0a0, paint: () => ({ style: 'fur' }) },
  chipmunk: { base: 'chipmunk/chipmunk.glb', scale: 0.72, paint: () => ({ style: 'fur' }) },
};
const BEAR_FILE = 'bear/bear.glb';
function asset(k: BeastKind): RealAsset | null { return k === 'bear' ? realAssetNow(BEAR_FILE) : realAssetNow(k); }
export function beastAssetsAsync(): Promise<unknown> {
  return Promise.all([realAsset(BEAR_FILE, { shineCol: 0xe8d890 }).catch(() => null), ...(Object.keys(VARIANTS) as (keyof typeof VARIANTS)[]).map((k) => realVariant(k, VARIANTS[k]).catch(() => null))]);
}
registerPreload('beasts', () => beastAssetsAsync());

/** each gait's ground speed at playback rate 1, in the rig's own frame (x SIZE k = m/s): measured from the clips' foot
 *  plants (tools/blender/fauna/real8.py measure: how fast a planted foot slides back under the body), so every gait
 *  plays at the rate that keeps its feet planted. (Round 8: the old hand-set table ran the bear's and dog's walks at
 *  about twice their stride, so the feet skated.) */
const BEAR_NAT = { amble: 0.26, walk: 0.554, sneak: 0.108, trot: 2.4, run: 3.29, sprint: 6.39 };
const NAT: Record<BeastKind, Record<string, number>> = {
  bear: BEAR_NAT, cub: BEAR_NAT, porcupine: BEAR_NAT,
  raccoon: { amble: 0.271, walk: 0.651, sneak: 0.107, trot: 2.544, run: 3.557, sprint: 7.024 },
  beaver: { amble: 0.248, walk: 0.585, sneak: 0.069, trot: 1.96, run: 2.187, sprint: 4.173 },
  fox: { walk: 0.542, trot: 1.343, run: 3.202, stalk: 0.489 },
  chipmunk: { run: 0.927 },
};
/** the travelling gaits each rig picks from by speed (the one whose natural speed is nearest, in ratio) */
const GAITS: Record<string, string[]> = { bear: ['amble', 'walk', 'trot', 'run', 'sprint'], dog: ['walk', 'trot', 'run'], squirrel: ['run'] };
/** the procedural layers: tail sway (rad), its rate (Hz), ear flicks, the idle head scan (rad) */
const LIVE: Record<BeastKind, { tail: number; tailHz: number; ears: boolean; scan: number; breath: number }> = {
  bear: { tail: 0.05, tailHz: 0.3, ears: true, scan: 0.25, breath: 3.4 }, cub: { tail: 0.05, tailHz: 0.4, ears: true, scan: 0.35, breath: 2.2 },
  porcupine: { tail: 0.08, tailHz: 0.25, ears: false, scan: 0.2, breath: 2.2 }, raccoon: { tail: 0.12, tailHz: 0.35, ears: true, scan: 0.35, breath: 2 },
  beaver: { tail: 0.08, tailHz: 0.2, ears: true, scan: 0.25, breath: 2.6 }, fox: { tail: 0.14, tailHz: 0.3, ears: true, scan: 0.4, breath: 1.6 },
  chipmunk: { tail: 0.25, tailHz: 0.9, ears: false, scan: 0.5, breath: 0.6 },
};
const SIZE: Record<BeastKind, { base: string; k: number }> = {
  bear: { base: 'bear', k: 1 }, cub: { base: 'bear', k: 0.42 }, raccoon: { base: 'bear', k: 0.33 }, beaver: { base: 'bear', k: 0.36 }, porcupine: { base: 'bear', k: 0.3 },
  fox: { base: 'dog', k: 0.6 }, chipmunk: { base: 'squirrel', k: 0.72 },
};

export interface BeastWorld {
  dt: number; time: number; hour: number;
  player: { pos: THREE.Vector3; dir: THREE.Vector3; speed: number; crouch: boolean; still: number; busy: boolean; light: boolean; lightDir: THREE.Vector3 };
  heightAt(x: number, z: number): number;
  /** the ground as drawn (the terrain mesh's triangles), for small things that sit on it (frogs); heightAt if absent */
  groundAt?(x: number, z: number): number;
  waterY: number; lake: { x: number; z: number; r: number };
  habitat(x: number, z: number): { conifer: number; birch: number; burn: number; density: number };
  stands(x: number, z: number, r: number): { x: number; y: number; z: number; r: number; h: number; dead: boolean }[];
  solids(x: number, z: number, r: number): { kind: string; x: number; y: number; z: number; r: number; h: number }[];
  /** the cabin's trash can */
  trash: THREE.Vector3;
  sound(id: string, pos: THREE.Vector3, vol?: number, rate?: number): void;
  say(key: string, text: string): void;
  startle(k: number): void;
  warmth: number;
  density: number;
}

type St = 'idle' | 'walk' | 'forage' | 'eat' | 'rest' | 'stand' | 'huff' | 'flee' | 'watch' | 'stalk' | 'freeze' | 'pounce' | 'swim' | 'dive' | 'gnaw' | 'slap' | 'trash' | 'wash' | 'defend' | 'burrow' | 'gone';

export class Beast {
  readonly object = new THREE.Group();
  readonly body: RealBody;
  readonly fur: Fur | null = null;
  pos = new THREE.Vector3(); heading = 0; speed = 0; want = 0; gait = 'walk';
  state: St = 'idle'; st = 0; next = 0; t = Math.random() * 10; seed = Math.random();
  target = new THREE.Vector3(); home = new THREE.Vector3(); hasTarget = false;
  alarm = 0; dist = 0; mom: Beast | null = null; clip = ''; lookYaw = 0; lookPitch = 0; swimY = 0; stick: THREE.Object3D | null = null; carrying = false;
  quills = 0; toP = 0;
  /** the procedural layers' state: ground pitch / roll, the idle head scan, the last ear flick */
  tilt = 0; roll = 0; scan = 0; scanTo = 0; scanAt = 0; flickT = -9; flickAt = 0; flickSide = 1;
  /** turn the head to the player (bound once: no closure per frame) */
  readonly lookAtP = () => { this.lookYaw = clamp(wrapAngle(this.toP - this.heading), -1.1, 1.1); };
  constructor(readonly kind: BeastKind, a: RealAsset) {
    this.body = new RealBody(a);
    this.object.add(this.body.object);
    this.object.name = 'beast:' + kind;
    this.object.rotation.order = 'YXZ';   // heading, then the ground's pitch, then its roll
    this.object.userData.creature = true;
    this.body.play('idle', { fade: 0, at: Math.random() });
    if (kind === 'porcupine') {
      // the quills: long, sparse, stiff shell fur over the back, sides and tail, pale tipped
      this.fur = addFur(this.body.mesh, {
        length: 0.075, shells: 10, density: 0.45, clump: 2, clumpPull: 0.85, rootDark: 0.35, tip: 0xf4ecd8, tipK: 0.9, droop: 0.02, inertia: 0.005, wind: 0.05, fins: 0.3,
        where: (p, n) => (n[1] > -0.25 ? 1 : 0) * (p[1] > 0.12 ? 1 : 0.2), comb: [0, 0.25, -0.6], lod: [4, 14, 26], minShells: 3,
      });
    }
  }
  get nat(): Record<string, number> { return NAT[this.kind]; }
}

export class Beasts {
  readonly object = new THREE.Group();
  readonly active: Beast[] = [];
  private spawnT = 2; private time = 0;
  private noises: { x: number; z: number; level: number; kind: string; t: number }[] = [];
  private lodges: THREE.Object3D[] = [];
  /** test pages: new animals go here (null = out of sight round the player) */
  spawnAt: THREE.Vector3 | null = null;
  /** test pages: force numbers per kind (null = by place and hour) */
  forced: Partial<Record<BeastKind, number>> | null = null;
  /** events: 'huff', 'bark', 'slap', 'quills', 'chip', 'stand', 'flee', 'trash' with { who, pos } */
  onEvent: ((ev: string, d: { who: BeastKind; pos: THREE.Vector3 }) => void) | null = null;
  private _v = new THREE.Vector3();
  constructor() { this.object.name = 'Beasts'; }

  /** a loud thing: level 0..1 (a rifle 1, chopping 0.55, the truck 0.7) */
  noise(pos: THREE.Vector3, level: number, kind: string) {
    this.noises.push({ x: pos.x, z: pos.z, level, kind, t: this.time });
    if (this.noises.length > 16) this.noises.shift();
    for (const b of this.active) {
      const d = Math.hypot(b.pos.x - pos.x, b.pos.z - pos.z), reach = 60 + level * 400;
      if (d > reach) continue;
      const k = level * (1 - d / reach);
      if (b.kind === 'beaver' && (b.state === 'swim' || b.state === 'gnaw')) { if (k > 0.2) this.go(b, 'slap'); continue; }
      if (b.kind === 'porcupine') continue;
      if (k > 0.35 || (kind === 'gunshot' && k > 0.05)) { this.flee(b, pos); continue; }
      if (k > 0.08 && b.state !== 'flee') { if ((b.kind === 'bear' || b.kind === 'fox') && b.state !== 'stand') this.go(b, b.kind === 'bear' ? 'stand' : 'watch'); b.target.set(pos.x, 0, pos.z); b.alarm = Math.max(b.alarm, k * 2); }
    }
  }

  // ------------------------------------------------------------------ population
  private wants(w: BeastWorld): Partial<Record<BeastKind, number>> {
    if (this.forced) return this.forced;
    const P = w.player.pos, h = ((w.hour % 24) + 24) % 24, hb = w.habitat(P.x, P.z);
    const night = h < 5 || h > 21, dusk = (h > 4.5 && h < 8.5) || (h > 18 && h < 22), day = !night;
    const lakeD = Math.hypot(P.x - w.lake.x, P.z - w.lake.z) - w.lake.r, cabinD = Math.hypot(P.x - w.trash.x, P.z - w.trash.z);
    const quiet = this.noises.some((n) => n.kind === 'gunshot' && this.time - n.t < 90) ? 0 : 1;
    return {
      bear: quiet * ((day && hb.density > 0.4 && Math.random() < 0.6) || (night && cabinD < 120) ? 1 : 0),
      fox: quiet * (night || dusk ? 1 : (hb.density < 0.7 ? 1 : 0)),
      beaver: lakeD < 140 && (night || dusk) ? Math.min(2, Math.round(1 + w.density * 0.5)) : lakeD < 140 && Math.random() < 0.5 ? 1 : 0,
      raccoon: night && cabinD < 150 ? 1 : night && lakeD < 120 ? 1 : 0,
      porcupine: quiet * (hb.conifer > 0.3 ? 1 : 0),
      chipmunk: day && w.warmth > 0.2 ? Math.round(clamp(w.density, 0.4, 1.3) * (2 + hb.density * 2)) : 0,
    };
  }
  private make(kind: BeastKind): Beast | null {
    const a = asset(kind); if (!a) return null;
    const b = new Beast(kind, a);
    this.object.add(b.object); this.active.push(b);
    return b;
  }
  private outOfSight(w: BeastWorld, d0: number, d1: number) {
    const P = w.player.pos, back = Math.atan2(-w.player.dir.x, -w.player.dir.z), a = back + rnd(-1.6, 1.6), d = rnd(d0, d1);
    return this._v.set(P.x + Math.sin(a) * d, 0, P.z + Math.cos(a) * d);
  }
  private dry(w: BeastWorld, x: number, z: number) { return w.heightAt(x, z) > w.waterY + 0.3; }
  private spawn(kind: BeastKind, w: BeastWorld): boolean {
    const h = w.hour;
    if (kind === 'beaver') {
      // a lodge on the shore (one per spot), the beaver swimming off it
      const L = w.lake, P = w.player.pos;
      for (let i = 0; i < 20; i++) {
        const a = Math.atan2(P.x - L.x, P.z - L.z) + rnd(-1.4, 1.4);
        let x = L.x + Math.sin(a) * L.r, z = L.z + Math.cos(a) * L.r;
        // walk in to the water's edge
        for (let k = 0; k < 40 && w.heightAt(x, z) > w.waterY - 0.15; k++) { x += (L.x - x) * 0.03; z += (L.z - z) * 0.03; }
        if (Math.hypot(x - P.x, z - P.z) < (this.spawnAt ? 10 : 35)) continue;
        const b = this.make('beaver'); if (!b) return false;
        b.home.set(x, w.waterY, z);
        b.pos.set(x + rnd(-3, 3), w.waterY, z + rnd(-3, 3)); b.heading = rnd(0, TAU);
        this.ensureLodge(b.home, w);
        this.go(b, 'swim');
        return true;
      }
      return false;
    }
    let at = this.spawnAt ? this._v.copy(this.spawnAt) : this.outOfSight(w, kind === 'chipmunk' ? 18 : 45, kind === 'chipmunk' ? 40 : 85);
    if (kind === 'raccoon' && (h < 5 || h > 21)) { at = this._v.copy(w.trash).add(new THREE.Vector3(rnd(-30, 30), 0, rnd(-30, 30))); }
    if (kind === 'bear' && (h < 5 || h > 21) && Math.random() < 0.6) { at = this._v.copy(w.trash).add(new THREE.Vector3(rnd(-60, 60), 0, rnd(-60, 60))); }
    if (!this.dry(w, at.x, at.z)) return false;
    if (!this.spawnAt && Math.hypot(at.x - w.player.pos.x, at.z - w.player.pos.z) < 15) return false;
    const b = this.make(kind); if (!b) return false;
    b.pos.set(at.x, w.heightAt(at.x, at.z), at.z); b.heading = rnd(0, TAU); b.home.copy(b.pos);
    this.go(b, kind === 'chipmunk' ? 'forage' : kind === 'raccoon' && (h < 5 || h > 21) ? 'trash' : kind === 'bear' && (h < 5 || h > 21) && Math.random() < 0.7 ? 'trash' : 'forage');
    // a sow with cubs, now and then
    if (kind === 'bear' && Math.random() < 0.45) {
      for (let i = 0; i < (Math.random() < 0.5 ? 1 : 2); i++) { const c = this.make('cub'); if (!c) break; c.mom = b; c.pos.set(b.pos.x + rnd(-2, 2), b.pos.y, b.pos.z - 2); c.heading = b.heading; this.go(c, 'forage'); }
    }
    return true;
  }
  private ensureLodge(at: THREE.Vector3, w: BeastWorld) {
    if (this.lodges.some((l) => l.position.distanceTo(at) < 25)) return;
    this.lodges.push(lodgeMesh(at, w)); this.object.add(this.lodges[this.lodges.length - 1]);
  }

  // ------------------------------------------------------------------ update
  update(w: BeastWorld): void {
    const dt = Math.min(0.1, Math.max(0, w.dt)); this.time += dt;
    const P = w.player.pos;
    for (let i = this.active.length - 1; i >= 0; i--) {
      const b = this.active[i];
      const d = Math.hypot(b.pos.x - P.x, b.pos.z - P.z);
      if (b.state === 'gone' || d > 170 || (b.mom && b.mom.state === 'gone')) { b.body.dispose(); b.fur?.shells.removeFromParent(); b.object.removeFromParent(); this.active.splice(i, 1); }
    }
    this.spawnT -= dt;
    if (this.spawnT <= 0) {
      this.spawnT = 3.5;
      const want = this.wants(w);
      for (const k of Object.keys(want) as BeastKind[]) {
        const have = this.active.filter((b) => b.kind === k).length;
        if (have >= (want[k] ?? 0)) continue;
        if (this.spawn(k, w)) break;
      }
    }
    for (const b of this.active) this.think(b, w, dt);
  }

  private emit(ev: string, b: Beast) { this.onEvent?.(ev, { who: b.kind, pos: b.pos }); }
  private go(b: Beast, s: St) { if (b.state !== s) { b.state = s; b.st = 0; b.next = 0; } }
  private flee(b: Beast, from: THREE.Vector3) {
    if (b.kind === 'porcupine') { this.go(b, 'defend'); return; }
    if (b.kind === 'beaver') { this.go(b, b.state === 'swim' || b.state === 'gnaw' ? 'slap' : 'flee'); return; }
    if (b.kind === 'chipmunk') { this.go(b, 'burrow'); b.next = rnd(0.6, 1.4); }
    else this.go(b, 'flee');
    const a = Math.atan2(b.pos.x - from.x, b.pos.z - from.z) + rnd(-0.5, 0.5);
    b.target.set(b.pos.x + Math.sin(a) * 120, 0, b.pos.z + Math.cos(a) * 120);
    b.alarm = 1;
    if (b.kind !== 'cub') this.emit('flee', b);
    // her cubs run with her
    for (const c of this.active) if (c.mom === b) { this.go(c, 'flee'); c.target.copy(b.target); }
  }

  /** walk toward the target in a gait; false when there (within r) */
  private walk(b: Beast, w: BeastWorld, dt: number, speed: number, r = 0.6): boolean {
    const dx = b.target.x - b.pos.x, dz = b.target.z - b.pos.z, d = Math.hypot(dx, dz);
    if (d < r) { b.want = 0; return false; }
    let h = Math.atan2(dx, dz);
    // feel ahead for water (all but the beaver)
    if (b.kind !== 'beaver') {
      const ax = b.pos.x + Math.sin(h) * 2, az = b.pos.z + Math.cos(h) * 2;
      if (!this.dry(w, ax, az)) h += Math.PI * 0.5 * (b.seed > 0.5 ? 1 : -1);
    }
    b.heading = dampAngle(b.heading, h, 3.5, dt);
    b.want = speed * clamp(d / 2, 0.3, 1);
    return true;
  }
  private say(w: BeastWorld, key: string, text: string, b: Beast) { if (b.dist < 40) w.say(key, text); }

  private think(b: Beast, w: BeastWorld, dt: number) {
    b.t += dt; b.st += dt;
    const P = w.player, dx = P.pos.x - b.pos.x, dz = P.pos.z - b.pos.z, d = Math.hypot(dx, dz);
    b.dist = d;
    const toP = Math.atan2(dx, dz), h = ((w.hour % 24) + 24) % 24, night = h < 5 || h > 21;
    // how near you may come: closer crouched and still, farther running or swinging an axe
    const k = (P.speed > 4.5 ? 1.8 : P.speed > 2 ? 1.3 : P.still > 4 ? 0.6 : 1) * (P.crouch ? 0.6 : 1) * (P.busy ? 1.6 : 1);
    b.want = 0; b.lookYaw = damp(b.lookYaw, 0, 3, dt); b.lookPitch = damp(b.lookPitch, 0, 3, dt);
    let clip = '';
    b.toP = toP;
    const lookAtP = b.lookAtP;
    switch (b.kind) {
      case 'bear': case 'cub': clip = this.bear(b, w, dt, d, k, toP, night, lookAtP); break;
      case 'fox': clip = this.fox(b, w, dt, d, k, toP, night, lookAtP); break;
      case 'beaver': clip = this.beaver(b, w, dt, d, k); break;
      case 'raccoon': clip = this.raccoon(b, w, dt, d, k, lookAtP); break;
      case 'porcupine': clip = this.porcupine(b, w, dt, d, toP, lookAtP); break;
      case 'chipmunk': clip = this.chipmunk(b, w, dt, d, k); break;
    }
    // move
    b.speed = damp(b.speed, b.want, b.want > b.speed ? 3 : 5, dt);
    b.pos.x += Math.sin(b.heading) * b.speed * dt; b.pos.z += Math.cos(b.heading) * b.speed * dt;
    const swim = b.kind === 'beaver' && (b.state === 'swim' || b.state === 'slap' || b.state === 'dive');
    if (swim) b.pos.y = damp(b.pos.y, b.state === 'dive' ? w.waterY - 1.2 : w.waterY - 0.24, 4, dt);
    else b.pos.y = w.heightAt(b.pos.x, b.pos.z);
    // stand on the slope: pitch to the ground under the fore and hind feet, roll half the side slope (a body stays
    // nearer level than the ground), the feet at both ends on it; far animals skip the probes
    let tp = 0, tr = 0;
    if (!swim && b.dist < 70) {
      const box = b.body.asset.box, hl = (box.max.z - box.min.z) * 0.3, hw = (box.max.x - box.min.x) * 0.35;
      const sx = Math.sin(b.heading), cz = Math.cos(b.heading);
      const hf = w.heightAt(b.pos.x + sx * hl, b.pos.z + cz * hl), hb = w.heightAt(b.pos.x - sx * hl, b.pos.z - cz * hl);
      const hL = w.heightAt(b.pos.x + cz * hw, b.pos.z - sx * hw), hR = w.heightAt(b.pos.x - cz * hw, b.pos.z + sx * hw);
      tp = Math.atan2(hb - hf, 2 * hl); tr = 0.5 * Math.atan2(hL - hR, 2 * hw);
      b.pos.y = (hf + hb) * 0.5;
    }
    b.tilt = damp(b.tilt, clamp(tp, -0.5, 0.5), 8, dt); b.roll = damp(b.roll, clamp(tr, -0.2, 0.2), 8, dt);
    b.object.position.copy(b.pos); b.object.rotation.set(b.tilt, b.heading, b.roll);
    b.object.visible = b.state !== 'dive' || b.st < 0.6;
    // clips: the gait from the speed unless the AI asked for a clip
    const nat = b.nat, sk = SIZE[b.kind].k;
    if (!clip) {
      const sp = b.speed / sk;
      const base = SIZE[b.kind].base;
      // the gait whose natural speed is nearest (in ratio): its feet stay planted within the rate clamp below
      if (sp < (base === 'squirrel' ? 0.12 : 0.15)) clip = 'idle';
      else {
        let best = 1e9;
        for (const g of GAITS[base]) { const n = nat[g]; if (!n) continue; const e = Math.abs(Math.log(sp / n)); if (e < best) { best = e; clip = g; } }
      }
    }
    // a raccoon stands about head up (the bear's idle is a head-low hunch that read as a hump on it)
    if (clip === 'idle' && b.kind === 'raccoon') clip = 'alert';
    const body = b.body;
    if (clip !== body.current) body.play(clip, { fade: 0.3, once: ONCE.has(clip), at: ONCE.has(clip) ? 0 : Math.random() * 0.5 });
    const n = nat[clip];
    body.speed = n ? clamp(b.speed / (n * sk), 0.55, 2.3) : 1;
    // far animals tick their clips at a lower rate
    if (b.dist < 60 || Math.floor(b.t * 20) % 3 === 0) body.update(b.dist < 60 ? dt : dt * 3);
    // the head turns to what it watches
    const head = body.bone('head'), neck = body.bone('neck2') ?? body.bone('neck1') ?? body.bone('neck');
    // alive on top of the clips (near animals): standing, the head looks about in held glances; the chest breathes;
    // an ear flicks now and then; the tail sways
    const lv = LIVE[b.kind], near = b.dist < 45, still = near && b.speed < 0.1 * sk && !ONCE.has(clip);
    if (still && Math.abs(b.lookYaw) < 0.01) {
      if (b.t > b.scanAt) { b.scanAt = b.t + rnd(1.5, 4.5); b.scanTo = Math.random() < 0.35 ? 0 : rnd(-1, 1) * lv.scan; }
    } else b.scanTo = 0;
    b.scan = damp(b.scan, b.scanTo, 5, dt);
    const yaw = b.lookYaw + b.scan;
    if (Math.abs(yaw) > 0.01) { body.turn(neck, AX.y, yaw * 0.45); body.turn(head, AX.y, yaw * 0.55); }
    if (Math.abs(b.lookPitch) > 0.01) body.turn(head, AX.x, b.lookPitch);
    if (near) {
      const tt = b.t + b.seed * 17;
      if (still) {
        const br = 0.018 * Math.sin(TAU * tt / lv.breath);
        body.turn(body.bone('spine1') ?? body.bone('spine'), AX.x, br); body.turn(body.bone('chest'), AX.x, -br);
      }
      if (lv.ears) {
        if (b.t > b.flickAt) { b.flickAt = b.t + rnd(2, 7); b.flickT = b.t; b.flickSide = Math.random() < 0.5 ? 1 : -1; }
        const e = b.t - b.flickT, f = e < 0.6 ? Math.sin(Math.PI * Math.min(1, e / 0.12)) * Math.exp(-e * 6) : 0;
        if (f > 0.01) body.turn(body.bone(b.flickSide > 0 ? 'earL' : 'earR'), AX.y, b.flickSide * 0.6 * f);
      }
      const sw = Math.sin(TAU * lv.tailHz * tt) * lv.tail * (b.speed > 0.5 * sk ? 0.5 : 1);
      body.turn(body.bone('tail1'), AX.y, sw); body.turn(body.bone('tail2'), AX.y, Math.sin(TAU * lv.tailHz * tt - 0.9) * lv.tail * 0.7);
    }
    // the porcupine's quills rise
    if (b.fur) b.fur.update(dt);
    // night eyes in the flashlight
    const fx = body.asset.fx;
    if (fx) fx.shine.value = night || h > 20 || h < 6 ? (P.light ? 1.2 : 0.3) : 0;
  }

  // ------------------------------------------------------------------ the species
  private bear(b: Beast, w: BeastWorld, dt: number, d: number, k: number, toP: number, night: boolean, lookAtP: () => void): string {
    const cub = b.kind === 'cub';
    if (cub && b.mom) {
      // a cub: at her heels, tumbling about when she stops, sitting up when she stands
      const m = b.mom;
      if (b.state === 'flee' || m.state === 'flee') { b.target.set(m.pos.x - Math.sin(m.heading) * 1.5, 0, m.pos.z - Math.cos(m.heading) * 1.5); this.walk(b, w, dt, 7, 0.5); return ''; }
      if (m.state === 'stand' || m.state === 'huff') { b.want = 0; return 'sit'; }
      const side = b.seed > 0.5 ? 1 : -1;
      b.target.set(m.pos.x - Math.sin(m.heading) * 1.4 + Math.cos(m.heading) * side * 0.8, 0, m.pos.z - Math.cos(m.heading) * 1.4 - Math.sin(m.heading) * side * 0.8);
      if (!this.walk(b, w, dt, Math.max(1.2, m.speed * 1.2), 0.6)) { if (b.st > b.next) { b.next = b.st + rnd(2, 5); b.heading += rnd(-1.5, 1.5); } return m.state === 'rest' ? 'lie' : Math.sin(b.t * 0.7 + b.seed * 5) > 0.3 ? 'eat' : 'idle'; }
      return '';
    }
    // surprised close: huff, pop the jaw, bluff a few steps; then go
    if (b.state !== 'flee' && b.state !== 'huff' && d < 9 * k) { this.go(b, 'huff'); this.emit('huff', b); w.sound('syn_bear', b.pos, 1, rnd(0.9, 1.05)); this.say(w, 'bear', 'A bear. Close. Don\'t run. Talk low, back off slow.', b); }
    switch (b.state) {
      case 'huff': {
        lookAtP(); b.heading = dampAngle(b.heading, toP, 3, dt);
        if (b.st < 0.6) return 'bluff';
        if (b.st < 1.4 && d > 4) { b.want = 3.5; return 'charge'; }                     // the bluff: a few bounding steps
        if (b.st < 3.2) { if (Math.random() < dt * 1.5) w.sound('syn_bear', b.pos, 0.8, rnd(1.05, 1.2)); return 'huff'; }
        this.flee(b, P_(w)); return '';
      }
      case 'flee': {
        if (!this.walk(b, w, dt, 7.5) || b.st > 25) { this.go(b, 'forage'); b.alarm = 0.5; }
        return '';
      }
      case 'stand': {
        // up on the hind legs to look and smell
        lookAtP(); b.heading = dampAngle(b.heading, toP, 2, dt);
        if (b.st < 1.2) return 'rise';
        if (b.st < 5) { if (b.st > 1.3 && b.st < 1.35) this.emit('stand', b); return 'stand'; }
        if (b.st < 6.2) return 'drop';
        // decides: walks off (most), or carries on if you kept well back
        if (d < 35 * k) { const a = toP + Math.PI + rnd(-0.6, 0.6); b.target.set(b.pos.x + Math.sin(a) * 80, 0, b.pos.z + Math.cos(a) * 80); this.go(b, 'walk'); }
        else this.go(b, 'forage');
        return '';
      }
      case 'walk': { if (!this.walk(b, w, dt, 1.1) || b.st > 40) this.go(b, 'forage'); return ''; }
      case 'trash': {
        // the cabin's trash can at night: walk over, stand up into it, eat what spills
        b.target.copy(w.trash);
        if (this.walk(b, w, dt, 1.0, 1.1)) return '';
        b.heading = dampAngle(b.heading, Math.atan2(w.trash.x - b.pos.x, w.trash.z - b.pos.z), 3, dt);
        if (b.st > b.next) { b.next = b.st + rnd(4, 9); if (Math.random() < 0.5) { this.emit('trash', b); this.say(w, 'beartrash', 'Something big is in the trash can. Bear. Of course it\'s a bear.', b); } }
        if (d < 30 * k && w.player.light) { this.go(b, 'stand'); return ''; }
        return Math.sin(b.st * 0.4) > 0.3 ? 'stand2' : 'eat';
      }
      case 'rest': {
        if (d < 25 * k || b.st > b.next) { this.go(b, d < 25 * k ? 'stand' : 'forage'); return 'rise_lie'; }
        return b.st < 2 ? 'liedown' : 'sleep';
      }
      default: {
        // foraging: amble from log to stump, nose down, tearing and licking; a nap in the afternoon heat
        if (d < 40 * k && b.alarm < 0.3 && w.player.speed > 0.5) { b.alarm += dt * 0.25 * (40 * k - d) / (40 * k); if (b.alarm > 0.3) { this.go(b, 'stand'); return ''; } }
        b.alarm = Math.max(0, b.alarm - dt * 0.02);
        const h = w.hour;
        if (!night && h > 12.5 && h < 15.5 && b.st > 30 && Math.random() < dt * 0.02) { this.go(b, 'rest'); b.next = rnd(60, 180); return ''; }
        if (night && b.st > 20 && Math.hypot(b.pos.x - w.trash.x, b.pos.z - w.trash.z) < 140 && Math.random() < dt * 0.02) { this.go(b, 'trash'); return ''; }
        if (!b.hasTarget || b.st > b.next) {
          b.next = b.st + rnd(8, 20); b.hasTarget = true;
          const s = w.solids(b.pos.x, b.pos.z, 25).filter((x) => x.kind === 'log' || x.kind === 'stump');
          if (s.length && Math.random() < 0.7) { const o = s[(Math.random() * s.length) | 0]; b.target.set(o.x, 0, o.z); }
          else { const a = b.heading + rnd(-1.2, 1.2); b.target.set(b.pos.x + Math.sin(a) * rnd(8, 20), 0, b.pos.z + Math.cos(a) * rnd(8, 20)); }
        }
        if (this.walk(b, w, dt, 0.9, 1.4)) return '';
        b.lookPitch = 0.25;
        return Math.sin(b.st * 0.5 + b.seed * 6) > -0.2 ? 'eat' : 'idle2';
      }
    }
  }

  private fox(b: Beast, w: BeastWorld, dt: number, d: number, k: number, toP: number, night: boolean, lookAtP: () => void): string {
    if (b.state !== 'flee' && d < 14 * k) { this.flee(b, P_(w)); if (Math.random() < 0.5) this.emit('bark', b); }
    switch (b.state) {
      case 'flee': {
        // bolts, then stops at a distance and looks back
        if (d > 55 || !this.walk(b, w, dt, 7)) { this.go(b, 'watch'); b.next = rnd(3, 6); }
        return '';
      }
      case 'watch': {
        lookAtP(); b.heading = dampAngle(b.heading, toP, 1.5, dt);
        if (d < 20 * k) { this.flee(b, P_(w)); return ''; }
        if (b.st > (b.next || 6)) { this.go(b, 'forage'); return ''; }
        return b.st < 1 ? 'alert' : 'sit';
      }
      case 'stalk': {
        // mousing: a slow creep, the freeze with the head cocked, the high pounce
        b.target.copy(b.home);
        if (this.walk(b, w, dt, 0.35, 0.8)) { b.lookPitch = 0.35; return 'stalk'; }
        this.go(b, 'freeze'); return 'alert';
      }
      case 'freeze': { b.lookPitch = 0.5; b.lookYaw = Math.sin(b.st * 2) * 0.3; if (b.st > rnd(1.5, 3)) this.go(b, 'pounce'); return 'alert'; }
      case 'pounce': {
        if (b.st < 0.3) { b.want = 2.5; }
        if (b.st > 1.8) { this.go(b, Math.random() < 0.4 ? 'eat' : 'forage'); }
        return 'lunge';
      }
      case 'eat': { if (b.st > 4) this.go(b, 'forage'); return 'chew'; }
      case 'rest': { if (d < 30 * k || b.st > b.next) { this.go(b, d < 30 * k ? 'watch' : 'forage'); return ''; } return 'sleep'; }
      default: {
        // curious: a fox sits and watches a quiet person from a safe distance
        if (d < 32 && d > 16 * k && P_still(w) && Math.random() < dt * 0.4) { this.go(b, 'watch'); b.next = rnd(8, 18); return ''; }
        if (!night && w.hour > 11 && w.hour < 15.5 && Math.random() < dt * 0.01) { this.go(b, 'rest'); b.next = rnd(60, 160); return ''; }
        if (night && Math.random() < dt * 0.02) { this.emit('bark', b); w.sound('syn_fox', b.pos, 0.9, rnd(0.92, 1.08)); }
        if (!b.hasTarget || b.st > b.next) {
          b.next = b.st + rnd(6, 16); b.hasTarget = true;
          const a = b.heading + rnd(-1, 1); b.target.set(b.pos.x + Math.sin(a) * rnd(10, 30), 0, b.pos.z + Math.cos(a) * rnd(10, 30));
          // open ground: a mouse under the grass
          const hb = w.habitat(b.pos.x, b.pos.z);
          if (hb.density < 0.75 && Math.random() < 0.45) { b.home.set(b.pos.x + Math.sin(b.heading) * rnd(2, 4), 0, b.pos.z + Math.cos(b.heading) * rnd(2, 4)); this.go(b, 'stalk'); return 'stalk'; }
        }
        if (this.walk(b, w, dt, 1.6, 1)) { b.lookPitch = 0.2; return ''; }
        return 'idle';
      }
    }
  }

  private beaver(b: Beast, w: BeastWorld, dt: number, d: number, k: number): string {
    // on land it shuffles; in water it swims low (the walk clip, slowed, under the surface line)
    if ((b.state === 'swim' || b.state === 'gnaw') && d < 22 * k) this.go(b, 'slap');
    switch (b.state) {
      case 'slap': {
        // the tail slap: crack! and down it goes
        if (b.st < 0.05) { w.sound('syn_slap', b.pos, 1, rnd(0.9, 1.1)); this.emit('slap', b); this.say(w, 'beaver', 'CRACK -- a beaver, slapping the water with its tail. Telling the whole lake about me.', b); }
        if (b.st > 0.7) { this.go(b, 'dive'); b.next = rnd(15, 35); }
        return 'flinch';
      }
      case 'dive': {
        const a = Math.atan2(b.pos.x - w.player.pos.x, b.pos.z - w.player.pos.z);
        b.heading = a; b.want = 0.6;
        if (b.st > b.next && d > 30) { this.go(b, 'swim'); b.pos.set(b.home.x + rnd(-6, 6), w.waterY - 0.6, b.home.z + rnd(-6, 6)); }
        if (!this.wet(w, b.pos.x + Math.sin(b.heading), b.pos.z + Math.cos(b.heading))) b.want = 0;
        return 'walk';
      }
      case 'gnaw': {
        // at a shore tree: the chiselling; then a stick to carry home
        b.target.copy(b.home);
        if (b.st > b.next) { b.carrying = true; this.attachStick(b); this.go(b, 'swim'); }
        b.lookPitch = -0.1;
        return 'gnaw';   // up on its haunches on the paddle, chiselling (real8.py)
      }
      default: {
        // swimming: along the shore, to a tree to gnaw, home to the lodge with a stick (and down with it)
        if (!b.hasTarget || b.st > b.next) {
          b.next = b.st + rnd(12, 30); b.hasTarget = true;
          if (b.carrying) b.target.copy(b.home);
          else if (Math.random() < 0.45) {
            // a shore tree near the lodge
            const st = w.stands(b.home.x, b.home.z, 25).filter((s) => !s.dead && s.r < 0.3);
            if (st.length) { const s = st[(Math.random() * st.length) | 0]; b.target.set(s.x, 0, s.z); }
            else b.target.set(b.home.x + rnd(-12, 12), 0, b.home.z + rnd(-12, 12));
          } else b.target.set(b.home.x + rnd(-20, 20), 0, b.home.z + rnd(-20, 20));
        }
        const going = this.walk(b, w, dt, 0.7, b.carrying ? 1.5 : 1.2);
        const ahead = b.pos.x + Math.sin(b.heading) * 0.6, aheadZ = b.pos.z + Math.cos(b.heading) * 0.6;
        if (!going || (!this.wet(w, ahead, aheadZ) && !b.carrying)) {
          if (b.carrying && b.pos.distanceTo(b.home) < 2.5) { this.dropStick(b); b.carrying = false; this.go(b, 'dive'); b.next = rnd(8, 20); this.emit('build', b); return 'walk'; }
          if (!this.wet(w, ahead, aheadZ)) { b.want = 0; this.go(b, 'gnaw'); b.next = rnd(6, 14); return 'gnaw'; }
        }
        if (!this.wet(w, b.pos.x, b.pos.z)) b.state = 'gnaw';
        return b.speed > 0.05 ? 'walk' : 'idle';
      }
    }
  }
  private wet(w: BeastWorld, x: number, z: number) { return w.heightAt(x, z) < w.waterY - 0.05; }
  private attachStick(b: Beast) {
    if (b.stick) return;
    b.stick = stickMesh();
    (b.body.bone('jaw') ?? b.body.bone('head') ?? b.body.object).add(b.stick);
  }
  private dropStick(b: Beast) { b.stick?.removeFromParent(); b.stick = null; }

  private raccoon(b: Beast, w: BeastWorld, dt: number, d: number, k: number, lookAtP: () => void): string {
    const P = w.player;
    // caught in the flashlight: it freezes, eyes shining, then waddles off
    const lit = P.light && d < 25 && this.inBeam(b, w);
    if (lit && b.state !== 'flee' && b.state !== 'freeze') { this.go(b, 'freeze'); this.say(w, 'raccoon', 'Two green eyes in the light. A raccoon, caught red-handed.', b); }
    if (b.state !== 'flee' && d < 7 * k) { this.flee(b, P_(w)); w.sound('animal_red_squirrel', b.pos, 0.7, 0.55); }
    switch (b.state) {
      case 'freeze': { lookAtP(); if (b.st > 2.5 || !lit) this.flee(b, P_(w)); return b.st < 1.2 ? 'stand' : 'idle'; }
      case 'flee': { if (!this.walk(b, w, dt, 3.5) || b.st > 15) this.go(b, 'forage'); return ''; }
      case 'trash': {
        b.target.copy(w.trash);
        if (this.walk(b, w, dt, 0.9, 0.6)) return '';
        b.heading = dampAngle(b.heading, Math.atan2(w.trash.x - b.pos.x, w.trash.z - b.pos.z), 3, dt);
        if (b.st > b.next) { b.next = b.st + rnd(3, 8); if (Math.random() < 0.5) { w.sound('animal_red_squirrel', b.pos, 0.6, 0.5); this.emit('trash', b); } }
        if (b.st > 90) this.go(b, 'forage');
        return Math.sin(b.st * 0.6) > 0 ? 'stand' : 'eat';
      }
      case 'wash': {
        // sat up at the water's edge, rubbing its food between its hands (real8.py)
        if (b.st > b.next) this.go(b, 'forage');
        return 'wash';
      }
      default: {
        const night = w.hour < 5 || w.hour > 21;
        if (night && Math.random() < dt * 0.03 && Math.hypot(b.pos.x - w.trash.x, b.pos.z - w.trash.z) < 120) { this.go(b, 'trash'); return ''; }
        if (!b.hasTarget || b.st > b.next) {
          b.next = b.st + rnd(8, 18); b.hasTarget = true;
          // the water's edge, to wash and feel for crayfish
          const L = w.lake, toL = Math.hypot(b.pos.x - L.x, b.pos.z - L.z);
          if (toL < L.r + 60 && Math.random() < 0.5) { const a = Math.atan2(b.pos.x - L.x, b.pos.z - L.z); b.target.set(L.x + Math.sin(a) * (L.r + 1), 0, L.z + Math.cos(a) * (L.r + 1)); b.home.set(1, 0, 0); }
          else { const a = b.heading + rnd(-1.4, 1.4); b.target.set(b.pos.x + Math.sin(a) * rnd(6, 16), 0, b.pos.z + Math.cos(a) * rnd(6, 16)); b.home.set(0, 0, 0); }
        }
        if (this.walk(b, w, dt, 0.8, 1)) return '';
        if (b.home.x === 1 && w.heightAt(b.pos.x + Math.sin(b.heading), b.pos.z + Math.cos(b.heading)) < w.waterY + 0.1) { this.go(b, 'wash'); b.next = rnd(5, 12); }
        return 'idle';
      }
    }
  }
  private inBeam(b: Beast, w: BeastWorld) {
    const P = w.player, dx = b.pos.x - P.pos.x, dy = b.pos.y + 0.2 - P.pos.y, dz = b.pos.z - P.pos.z, l = Math.hypot(dx, dy, dz) || 1;
    return (dx * P.lightDir.x + dy * P.lightDir.y + dz * P.lightDir.z) / l > 0.93;
  }

  private porcupine(b: Beast, w: BeastWorld, dt: number, d: number, toP: number, lookAtP: () => void): string {
    const P = w.player;
    if (b.state !== 'defend' && d < 6) { this.go(b, 'defend'); this.emit('quills', b); this.say(w, 'porcupine', 'A porcupine. It\'s turned its back on me and bristled up. Fair enough.', b); }
    b.quills = damp(b.quills, b.state === 'defend' ? 1 : 0, 2.5, dt);
    switch (b.state) {
      case 'defend': {
        // the back to you, the quills up, the teeth chattering; a swat with the tail if pushed
        b.heading = dampAngle(b.heading, toP + Math.PI, 2.5, dt);
        if (Math.random() < dt * 2) w.sound('syn_chip', b.pos, 0.35, 0.45);
        if (d < 1.8 && b.next < b.st) {
          b.next = b.st + 2.5; w.startle(0.5);
          this.say(w, 'quills', 'Ow -- OW. Quills in my shin. Note to self: leave the porcupine alone.', b);
          return 'swat';
        }
        if (d > 9 && b.st > 4) this.go(b, 'forage');
        void P; void lookAtP;
        return b.st - (b.next - 2.5) < 1.5 && b.next > 0 ? 'swat' : 'huff';
      }
      default: {
        // a waddle from tree to tree; chewing bark at the foot of one
        if (!b.hasTarget || b.st > b.next) {
          b.next = b.st + rnd(15, 35); b.hasTarget = true;
          const st = w.stands(b.pos.x, b.pos.z, 15);
          if (st.length) { const s = st[(Math.random() * st.length) | 0]; const a = rnd(0, TAU); b.target.set(s.x + Math.sin(a) * (s.r + 0.25), 0, s.z + Math.cos(a) * (s.r + 0.25)); }
          else { const a = b.heading + rnd(-1, 1); b.target.set(b.pos.x + Math.sin(a) * 6, 0, b.pos.z + Math.cos(a) * 6); }
        }
        if (this.walk(b, w, dt, 0.35, 0.4)) return '';
        b.lookPitch = -0.2;
        return 'eat';
      }
    }
  }

  private chipmunk(b: Beast, w: BeastWorld, dt: number, d: number, k: number): string {
    if (b.state !== 'burrow' && d < 5 * k) { this.go(b, 'burrow'); b.next = rnd(0.5, 1.2); w.sound('syn_chip', b.pos, 0.6, rnd(0.95, 1.1)); this.emit('chip', b); const a = Math.atan2(b.pos.x - w.player.pos.x, b.pos.z - w.player.pos.z); b.target.set(b.pos.x + Math.sin(a) * 4, 0, b.pos.z + Math.cos(a) * 4); }
    switch (b.state) {
      case 'burrow': {
        // a dash, and down the hole
        this.walk(b, w, dt, 4.5, 0.2);
        if (b.st > b.next) b.state = 'gone';
        return '';
      }
      case 'freeze': { if (b.st > b.next) this.go(b, 'forage'); if (Math.random() < dt * 1.5) w.sound('syn_chip', b.pos, 0.4, rnd(0.95, 1.15)); return 'alert'; }
      case 'eat': { if (b.st > b.next) this.go(b, 'forage'); return 'eat'; }
      default: {
        if (d < 12 * k && Math.random() < dt * 0.5) { this.go(b, 'freeze'); b.next = rnd(1.5, 4); return 'alert'; }
        if (!b.hasTarget || b.st > b.next) {
          b.next = b.st + rnd(1, 4); b.hasTarget = true;
          const s = w.solids(b.pos.x, b.pos.z, 8).filter((x) => x.kind === 'log' || x.kind === 'stump' || x.kind === 'rock');
          if (s.length && Math.random() < 0.6) { const o = s[(Math.random() * s.length) | 0]; b.target.set(o.x + rnd(-0.4, 0.4), 0, o.z + rnd(-0.4, 0.4)); }
          else { const a = rnd(0, TAU); b.target.set(b.pos.x + Math.sin(a) * rnd(1, 4), 0, b.pos.z + Math.cos(a) * rnd(1, 4)); }
        }
        if (this.walk(b, w, dt, 2.2, 0.2)) return '';
        if (Math.random() < dt * 0.6) { this.go(b, 'eat'); b.next = rnd(1.5, 4); }
        return 'idle';
      }
    }
  }
}

const ONCE = new Set(['rise', 'drop', 'bluff', 'swat', 'charge', 'flinch', 'liedown', 'rise_lie', 'sitdown', 'getup', 'lunge', 'catch', 'death']);
const P_ = (w: BeastWorld) => w.player.pos;
const P_still = (w: BeastWorld) => w.player.speed < 0.6;

// ------------------------------------------------------------------------------------------------ props
let stickGeo: THREE.BufferGeometry | null = null, stickMat: THREE.Material | null = null;
function stickMesh(): THREE.Object3D {
  if (!stickGeo) {
    // a peeled aspen stick, slightly bent (a lofted tube, not a bare cylinder)
    const pts = [new THREE.Vector3(-0.22, 0, 0.02), new THREE.Vector3(-0.07, 0.01, 0), new THREE.Vector3(0.08, 0.005, -0.01), new THREE.Vector3(0.24, -0.01, 0.015)];
    stickGeo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 8, 0.012, 6, false);
    stickMat = new THREE.MeshStandardMaterial({ color: 0xc8b48a, roughness: 0.85 });
  }
  const m = new THREE.Mesh(stickGeo, stickMat!); m.castShadow = true;
  m.position.set(0, -0.02, 0.06); m.scale.setScalar(2.8);
  return m;
}
/** a beaver lodge: a low dome of peeled and grey sticks and mud at the water's edge (one draw: merged sticks) */
function lodgeMesh(at: THREE.Vector3, w: BeastWorld): THREE.Object3D {
  const g = new THREE.Group(); g.name = 'beaverLodge';
  const parts: THREE.BufferGeometry[] = [];
  let s = 1234 + Math.round(at.x * 7 + at.z * 3);
  const r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const y0 = w.waterY - 0.4;
  for (let i = 0; i < 130; i++) {
    const a = r() * TAU, u = Math.sqrt(r());
    const rad = 2.3 * u, h = 1.25 * Math.sqrt(Math.max(0, 1 - u * u));
    const len = 0.6 + r() * 1.4, thick = 0.012 + r() * 0.028;
    const c = new THREE.Vector3(Math.sin(a) * rad, y0 + h, Math.cos(a) * rad);
    const dir = new THREE.Vector3(r() - 0.5, (r() - 0.5) * 0.6, r() - 0.5).normalize();
    const p0 = c.clone().addScaledVector(dir, -len / 2), p1 = c.clone().addScaledVector(dir, len / 2);
    const mid = c.clone().add(new THREE.Vector3(0, 0.05 * (r() - 0.5), 0));
    const geo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3([p0, mid, p1]), 3, thick, 4, false);
    // weathered grey-brown sticks, a few freshly peeled pale ones, dark wet ones low down
    const col = r() < 0.12 ? [0.42, 0.34, 0.22] : h < 0.4 ? [0.045, 0.036, 0.028] : r() < 0.6 ? [0.13, 0.11, 0.09] : [0.08, 0.065, 0.05];
    const n = geo.attributes.position.count, cc = new Float32Array(n * 3);
    for (let k = 0; k < n; k++) { cc[k * 3] = col[0]; cc[k * 3 + 1] = col[1]; cc[k * 3 + 2] = col[2]; }
    geo.setAttribute('color', new THREE.BufferAttribute(cc, 3));
    parts.push(geo);
  }
  // the mud core: a squashed, lumpy dome
  const dome = new THREE.SphereGeometry(2.1, 14, 8, 0, TAU, 0, Math.PI / 2);
  { const p = dome.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); const n = 1 + 0.12 * Math.sin(x * 3.1 + z * 2.3) * Math.cos(z * 2.7 - x); p.setXYZ(i, x * n, y0 + y * 0.52 * n, z * n); } }
  const n = dome.attributes.position.count, cc = new Float32Array(n * 3); for (let k = 0; k < n; k++) { cc[k * 3] = 0.05; cc[k * 3 + 1] = 0.04; cc[k * 3 + 2] = 0.03; }
  dome.setAttribute('color', new THREE.BufferAttribute(cc, 3));
  dome.deleteAttribute('uv');
  for (const p of parts) p.deleteAttribute('uv');
  parts.push(dome.toNonIndexed());
  const merged = mergeGeos(parts.map((p) => (p.index ? p.toNonIndexed() : p)));
  merged.computeVertexNormals();
  const m = new THREE.Mesh(merged, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 }));
  m.castShadow = true; m.receiveShadow = true;
  g.add(m); g.position.set(at.x, 0, at.z);
  return g;
}
function mergeGeos(gs: THREE.BufferGeometry[]): THREE.BufferGeometry {
  let n = 0; for (const g of gs) n += g.attributes.position.count;
  const pos = new Float32Array(n * 3), col = new Float32Array(n * 3);
  let o = 0;
  for (const g of gs) { pos.set(g.attributes.position.array as Float32Array, o * 3); col.set(g.attributes.color.array as Float32Array, o * 3); o += g.attributes.position.count; }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3)); out.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return out;
}
