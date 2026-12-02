// FAUNA: the birds (src/creatures/birds) and the bugs (./bugs.ts) wired to the game; round 7 adds the flocks, the
// beasts and the frogs at the lake's edge (src/creatures/wildlife/frogs.ts).
//   import { installFauna } from './world/fauna';
//   const fauna = installFauna(game);          // after the forest, ground cover and creatures exist; returns at once,
//                                              // the bird models stream in (fauna.ready resolves when they have)
// It reads game.player, game.hands.heldItem, game.forest.stands, game.ground.solids, game.hour, game.weather,
// game.fires, game.flashOn / game.flashlight, game.camera, game.events ('gunshot', 'felled', 'offer') and the
// mouse (a click swats mosquitoes), and pushes its update onto game.updaters. Sounds go through game.sound; the
// mosquito whine and the slap are synthesised here (the bank has neither).
import * as THREE from 'three';
import { Birds, BIRD_FOODS, type BirdWorld, type GroundFood } from '../../creatures/birds';
import { Bugs, type BugWorld, type TreeLike } from './bugs';
import { Flocks, type FlockWorld, type Perch } from '../../creatures/birds/flock';
import { Beasts, type BeastWorld } from '../../creatures/wildlife/beasts';
import { Frogs } from '../../creatures/wildlife/frogs';
import { registerWildSounds } from './sounds';
import { currentQuality } from '../../game/quality';
import { webLight } from './webs';
import { WORLD, SPOTS, biome, clearance, heightAt } from '../layout';
import { outdoorTemp } from '../../game/survival';
import { propsNear, removeProp } from '../../game/physprops';
import { ITEMS } from '../../game/items';
import { input } from '../../core/input';
import { audio } from '../../audio/audio';
import { floatText } from '../../ui/float';

export { Birds, BIRD_FOODS } from '../../creatures/birds';
export { Bugs } from './bugs';
export { Flocks } from '../../creatures/birds/flock';
export { Beasts } from '../../creatures/wildlife/beasts';
export { Frogs } from '../../creatures/wildlife/frogs';

/** the slice of the Game this reads (all optional extras degrade gracefully) */
interface GameLike {
  scene: THREE.Scene; camera: THREE.Camera; hour: number; day: number;
  player: { pos: THREE.Vector3; speed: number; crouch: boolean; sprinting?: boolean; addShake(a: number): void };
  hands?: { heldItem: string; charging?: boolean; equip?(i: string | null): void } | null;
  forest?: unknown; ground?: { solids?(x: number, z: number, r: number): unknown[] } | null;
  weather?: { rain: number; fog: number; cloud: number };
  fires?: { pos: THREE.Vector3; level: () => number }[];
  flashOn?: boolean; mode?: string; indoors?: boolean;
  lastSwingAt?: number;
  events: { on(e: string, f: (d: any) => void): void };
  updaters: ((dt: number) => void)[];
  sound(id: string, pos?: THREE.Vector3, vol?: number, rate?: number): void;
  take(id: string, n?: number): boolean;
  owns?(id: string): boolean;
}

export interface Fauna { birds: Birds; bugs: Bugs; flocks: Flocks; beasts: Beasts; frogs: Frogs; ready: Promise<void>; update(dt: number): void; dispose(): void }

export function installFauna(game: GameLike): Fauna {
  const birds = new Birds();
  const bugs = new Bugs();
  // r7-wild: the flocks (many instanced birds with real lives) and the beasts (bear, fox, beaver, raccoon,
  // porcupine, chipmunk); synthesised calls for the ones the sound bank lacks
  const flocks = new Flocks();
  const beasts = new Beasts();
  // the frogs at the lake's edge (they share the beasts' view of the world)
  const frogs = new Frogs();
  registerWildSounds();
  game.scene.add(birds.object, bugs.object, flocks.object, beasts.object, frogs.object);
  const ready = birds.load().catch((e) => console.warn('[fauna] bird models failed', e));
  const said = new Map<string, number>();
  const say = (key: string, text: string, every = 120) => {
    const now = performance.now() / 1000, t = said.get(key);
    if (t !== undefined && now - t < every) return;
    said.set(key, now);
    floatText.say(text, { kind: 'thought', dur: 3.5 });
  };
  birds.onEvent = (ev, d) => {
    if (ev === 'hand') say('hand:' + d.who, d.who === 'jay' ? 'A whisky jack. It\'s looking at the food. It\'s looking at me.' : 'A chickadee! Right there. Don\'t breathe.', 90);
    if (ev === 'dive') say('loon', 'The loon slid under without a ripple.', 300);
  };

  // ---- the world as the birds and bugs see it (built once, refreshed in place)
  const forest = () => game.forest as { stands?(x: number, z: number, r: number): { x: number; y: number; z: number; r: number; h: number; crown: number; conifer: boolean; dead: boolean }[] } | null;
  const stands = (x: number, z: number, r: number) => forest()?.stands?.(x, z, r) ?? [];
  const trees = (x: number, z: number, r: number) => ((game.forest as { near?(x: number, z: number, r: number): TreeLike[] } | null)?.near?.(x, z, r) ?? []);
  const solids = (x: number, z: number, r: number) => (game.ground?.solids?.(x, z, r) ?? []) as { kind: string; shape: string; x: number; y: number; z: number; r: number; h: number; x2?: number; y2?: number; z2?: number }[];
  const habitat = (x: number, z: number) => {
    const b = biome(x, z), tot = b.spruce + b.fir + b.pine + b.birch + b.cedar + 1e-6;
    return { conifer: (b.spruce + b.fir + b.pine) / tot, birch: b.birch / tot, burn: b.burn, density: b.density };
  };
  const open = (x: number, z: number) => {
    const b = biome(x, z), cl = clearance(x, z);
    return Math.min(1, b.burn * 1.3 + (cl > 0.25 && cl < 0.9 ? 0.55 : 0) + (1 - b.density) * 0.5 + (stands(x, z, 3).length ? -0.3 : 0.2));
  };
  const food = (x: number, z: number, r: number): GroundFood[] => {
    const out: GroundFood[] = [];
    for (const p of propsNear(new THREE.Vector3(x, heightAt(x, z), z), r)) {
      if (!p.itemId || p.obj.userData.unpaid || !ITEMS[p.itemId]?.food) continue;
      let root: THREE.Object3D = p.obj; while (root.parent) root = root.parent;
      if (root !== game.scene) continue;
      out.push({ kind: p.itemId, pos: p.obj.getWorldPosition(new THREE.Vector3()), take: () => { removeProp(p); return true; } });
    }
    return out;
  };
  const cam = game.camera;
  const fwd = new THREE.Vector3(), right = new THREE.Vector3(), up = new THREE.Vector3(), eye = new THREE.Vector3(), hand = new THREE.Vector3(), flashPos = new THREE.Vector3(), flashDir = new THREE.Vector3();
  const lastPos = new THREE.Vector3(1e9, 0, 0);
  let still = 0, speed = 0, lastSwing = -1e9;
  const player = { pos: new THREE.Vector3(), dir: fwd, speed: 0, crouch: false, held: '', hand, still: 0, busy: false };
  const warmth = () => THREE.MathUtils.clamp((outdoorTemp(15, game.day ?? 0, 0) - 5) / 8, 0, 1);
  const bw: BirdWorld = {
    dt: 0, time: 0, hour: 12, player, heightAt, waterY: WORLD.waterY, lake: SPOTS.lake,
    stands, solids, food, habitat, warmth: 1,
    take: (item) => {
      if (!game.take(item)) return false;
      if (game.owns && !game.owns(item) && game.hands?.heldItem === item) game.hands.equip?.(null);
      return true;
    },
    sound: (id, pos, vol = 1, rate) => game.sound(id, pos, vol, rate),
    say: (key, text) => say(key, text),
    startle: (k) => game.player.addShake(k),
  };
  // real branches to perch on: the nearest trees' own limbs (TreeModel.branches), in world space
  const branches = (x: number, z: number, r: number, out: Perch[]): number => {
    const near = (game.forest as { near?(x: number, z: number, r: number): { x: number; y: number; z: number; rotY: number; model(): { branches: { base: THREE.Vector3; dir: THREE.Vector3; len: number; r: number }[] } }[] } | null)?.near?.(x, z, r);
    if (!near) return 0;
    let n = 0;
    for (let t = 0; t < near.length && t < 5 && n < out.length; t++) {
      const ref = near[t], br = ref.model().branches, cs = Math.cos(ref.rotY), sn = Math.sin(ref.rotY);
      if (!br.length) continue;
      for (let k = 0; k < 10 && n < out.length; k++) {
        const b = br[(Math.random() * br.length) | 0];
        if (b.len < 0.6 || b.base.y < 1.4) continue;
        const u = 0.5 + Math.random() * 0.45, dl = Math.hypot(b.dir.x, b.dir.y, b.dir.z) || 1;
        const lx = b.base.x + b.dir.x / dl * b.len * u, ly = b.base.y + b.dir.y / dl * b.len * u + b.r * (1 - u) * 0.9, lz = b.base.z + b.dir.z / dl * b.len * u;
        const p = out[n++]; p.x = ref.x + lx * cs + lz * sn; p.y = ref.y + ly; p.z = ref.z - lx * sn + lz * cs; p.kind = 'branch';
      }
    }
    return n;
  };
  // wildflowers: drifts in the open (clearings, edges, the burn, the cabin yard), at bloom height
  const hsh = (a: number, b: number) => { let h = (a * 374761393 + b * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
  const flowers = (x: number, z: number, r: number, out: Perch[]): number => {
    let n = 0; const st = 2.5;
    for (let gx = Math.floor((x - r) / st); gx <= Math.floor((x + r) / st) && n < out.length; gx++) for (let gz = Math.floor((z - r) / st); gz <= Math.floor((z + r) / st) && n < out.length; gz++) {
      const h = hsh(gx, gz); if (h > 0.3) continue;
      const px = (gx + hsh(gx + 7, gz)) * st, pz = (gz + hsh(gx, gz + 7)) * st;
      if (Math.hypot(px - x, pz - z) > r) continue;
      const gy = heightAt(px, pz); if (gy < WORLD.waterY + 0.4) continue;
      const nearCabin = Math.hypot(px - SPOTS.cabin.x, pz - SPOTS.cabin.z) < SPOTS.cabin.r;
      if (!nearCabin && open(px, pz) < 0.45) continue;
      const p = out[n++]; p.x = px; p.y = gy + 0.35 + h; p.z = pz; p.kind = 'flower';
    }
    return n;
  };
  const vehicle = { pos: new THREE.Vector3(), speed: 0 };
  const densityOf = () => ({ low: 0.45, medium: 0.75, high: 1, ultra: 1.3 } as Record<string, number>)[currentQuality().name] ?? 1;
  const fw: FlockWorld = Object.assign(Object.create(null), bw, { branches, flowers, vehicle: null, density: 1 }) as FlockWorld;
  // the cabin's trash can (yard.ts puts it at (3.45, 4.15) in the cabin's frame)
  const cab = SPOTS.cabin, cr = Math.cos(cab.rot ?? 0), sr = Math.sin(cab.rot ?? 0);
  const trash = new THREE.Vector3(cab.x + 3.45 * cr + 4.15 * sr, 0, cab.z - 3.45 * sr + 4.15 * cr);
  const lightDir = new THREE.Vector3();
  const beastPlayer = { pos: player.pos, dir: fwd, speed: 0, crouch: false, still: 0, busy: false, light: false, lightDir };
  // the ground as the terrain draws it near the player (terrain.ts: 1 m grid, the diagonal alternating by cell), so a
  // frog sits on the drawn surface rather than a centimetre above or below it
  const groundAt = (x: number, z: number) => {
    const ix = Math.floor(x), iz = Math.floor(z), fx = x - ix, fz = z - iz;
    const h00 = heightAt(ix, iz), h11 = heightAt(ix + 1, iz + 1);
    if ((ix + iz) & 1) {
      if (fx + fz <= 1) { const h10 = heightAt(ix + 1, iz), h01 = heightAt(ix, iz + 1); return h00 + (h10 - h00) * fx + (h01 - h00) * fz; }
      const h10 = heightAt(ix + 1, iz), h01 = heightAt(ix, iz + 1); return h11 + (h01 - h11) * (1 - fx) + (h10 - h11) * (1 - fz);
    }
    if (fx >= fz) { const h10 = heightAt(ix + 1, iz); return h00 + (h10 - h00) * fx + (h11 - h10) * fz; }
    const h01 = heightAt(ix, iz + 1); return h00 + (h11 - h01) * fx + (h01 - h00) * fz;
  };
  const btw: BeastWorld = {
    dt: 0, time: 0, hour: 12, player: beastPlayer, heightAt, groundAt, waterY: WORLD.waterY, lake: SPOTS.lake, habitat, stands, solids, trash,
    sound: (id, pos, vol = 1, rate) => game.sound(id, pos, vol, rate),
    say: (key, text) => say('beast:' + key, text, 180),
    startle: (k) => game.player.addShake(k), warmth: 1, density: 1,
  };
  flocks.onEvent = (ev, d) => {
    if (ev === 'mob') say('mob', 'Crows, a whole mob of them, raising Cain over something in the trees. An owl, I bet.', 240);
    if (ev === 'catch' && d.who === 'heron' && d.pos.distanceTo(game.player.pos) < 70) say('heron', 'The heron struck like a spring. Came up with a fish crossways in its bill.', 300);
  };
  beasts.onEvent = (ev, d) => {
    if (ev === 'bark' && d.pos.distanceTo(game.player.pos) > 25) say('fox', 'A fox barking out there. Sounds like somebody being murdered. It\'s just a fox.', 400);
  };
  const lights: THREE.Vector3[] = [];
  const bgw: BugWorld = {
    dt: 0, time: 0, hour: 12, player: { pos: player.pos, eye, dir: fwd, speed: 0 }, heightAt, waterY: WORLD.waterY, lake: SPOTS.lake,
    lights, flash: null, stands, solids, open, warmth: 1, rain: 0, swat: false, trees,
    say: (key, text) => say(key, text, 60),
    swatted: (n) => {
      slap();
      if (n > 1) floatText.pop(`x${n}`, eye.clone().addScaledVector(fwd, 0.5), '#e8d0c0');
      say('swat', n > 2 ? 'Got a handful of them. A drop in the bucket.' : 'Got one. Ten more where it came from.', 90);
    },
  };

  // ---- events: gunshots, falling trees, food held out
  game.events.on('gunshot', (e: { pos?: THREE.Vector3 }) => { const p = e?.pos ?? game.player.pos; birds.shot(p); flocks.shot(p); beasts.noise(p, 1, 'gunshot'); frogs.noise(p, 1); });
  game.events.on('felled', (t: { ref?: { x: number; y: number; z: number }; group?: THREE.Object3D }) => {
    const p = t?.ref ? new THREE.Vector3(t.ref.x, t.ref.y, t.ref.z) : game.player.pos.clone();
    birds.scare(p, 45, 30); flocks.scare(p, 50, 30); beasts.noise(p, 0.6, 'tree'); frogs.noise(p, 0.6);
    bugs.freshStump(p.x, heightAt(p.x, p.z) + 0.3, p.z, 0.2);
  });
  game.events.on('offer', (o: { item: string; obj: THREE.Object3D; taken: boolean }) => {
    if (!o || o.taken) return;
    if (birds.offer(o.item, o.obj)) o.taken = true;
  });

  // ---- the mosquito whine and the slap (Web Audio; the sound bank has neither)
  let whine: { g: GainNode; pan: StereoPannerNode; o1: OscillatorNode; o2: OscillatorNode; lfo: OscillatorNode } | null = null;
  const ensureWhine = () => {
    if (whine || !audio.unlocked || !audio.buses.sfx) return;
    const ctx = audio.init();
    const o1 = ctx.createOscillator(), o2 = ctx.createOscillator(), lfo = ctx.createOscillator(), lg = ctx.createGain();
    o1.type = 'sawtooth'; o2.type = 'sawtooth'; o1.frequency.value = 610; o2.frequency.value = 655;
    lfo.frequency.value = 5.3; lg.gain.value = 28; lfo.connect(lg); lg.connect(o1.frequency); lg.connect(o2.frequency);
    const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 1300; bp.Q.value = 1.4;
    const g = ctx.createGain(); g.gain.value = 0;
    const pan = ctx.createStereoPanner();
    o1.connect(bp); o2.connect(bp); bp.connect(g); g.connect(pan); pan.connect(audio.buses.sfx);
    o1.start(); o2.start(); lfo.start();
    whine = { g, pan, o1, o2, lfo };
  };
  let slapBuf: AudioBuffer | null = null;
  const slap = () => {
    if (!audio.unlocked || !audio.buses.sfx) return;
    const ctx = audio.init();
    if (!slapBuf) {
      const n = Math.floor(ctx.sampleRate * 0.12);
      slapBuf = ctx.createBuffer(1, n, ctx.sampleRate);
      const d = slapBuf.getChannelData(0);
      for (let i = 0; i < n; i++) { const t = i / ctx.sampleRate; d[i] = (Math.random() * 2 - 1) * Math.exp(-t * 55) * 0.9 + Math.sin(t * 2 * Math.PI * 140) * Math.exp(-t * 40) * 0.5; }
    }
    const s = ctx.createBufferSource(); s.buffer = slapBuf;
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 2400;
    const g = ctx.createGain(); g.gain.value = 0.55;
    s.connect(lp); lp.connect(g); g.connect(audio.buses.sfx); s.start();
  };

  const update = (dt: number) => {
    const P = game.player.pos;
    // the player, as the birds see them
    cam.getWorldDirection(fwd);
    right.set(1, 0, 0).applyQuaternion(cam.quaternion); up.set(0, 1, 0).applyQuaternion(cam.quaternion);
    cam.getWorldPosition(eye);
    hand.copy(eye).addScaledVector(fwd, 0.5).addScaledVector(right, 0.13).addScaledVector(up, -0.2);
    const moved = lastPos.x < 1e8 ? Math.hypot(P.x - lastPos.x, P.z - lastPos.z) : 0;
    lastPos.copy(P);
    speed = THREE.MathUtils.lerp(speed, moved / Math.max(dt, 1e-3), 1 - Math.exp(-8 * dt));
    still = speed < 0.25 ? still + dt : 0;
    const walking = game.mode === undefined || game.mode === 'walk';
    player.pos.copy(P); player.speed = walking ? speed : 30; player.crouch = game.player.crouch; player.still = walking ? still : 0;
    player.held = game.hands?.heldItem ?? '';
    const swing = game.lastSwingAt ?? -1e9;
    player.busy = !!game.hands?.charging || performance.now() - swing < 500;
    // axe work carries: every blow scares the birds near it
    if (swing > lastSwing + 1) { lastSwing = swing; if (performance.now() - swing < 600) { birds.scare(P, 16, 12); flocks.scare(P, 14, 10); beasts.noise(P, 0.55, 'chop'); } }
    const h = game.hour;
    bw.dt = dt; bw.time += dt; bw.hour = h; bw.warmth = warmth();
    if (!game.indoors) birds.update(bw);
    // the flocks and the beasts (the truck counts as a noise; quality sets how many are about)
    const jeep = (game as { jeep?: { root?: THREE.Object3D; speed?: number; running?: boolean } | null }).jeep;
    if (jeep?.root && jeep.running && Math.abs(jeep.speed ?? 0) > 1) {
      vehicle.pos.copy(jeep.root.position); vehicle.speed = Math.abs(jeep.speed ?? 0); fw.vehicle = vehicle;
      if (Math.random() < dt * 1.5) beasts.noise(vehicle.pos, 0.7, 'engine');
    } else fw.vehicle = null;
    fw.dt = dt; fw.time = bw.time; fw.hour = h; fw.warmth = bw.warmth; fw.density = densityOf();
    flocks.update(fw);
    beastPlayer.speed = player.speed; beastPlayer.crouch = player.crouch; beastPlayer.still = player.still; beastPlayer.busy = player.busy;
    beastPlayer.light = !!game.flashOn; lightDir.copy(fwd);
    btw.dt = dt; btw.time = bw.time; btw.hour = h; btw.warmth = bw.warmth; btw.density = fw.density;
    beasts.update(btw);
    frogs.update(btw);
    // bugs
    lights.length = 0;
    for (const f of game.fires ?? []) if (f.level() > 0.15) lights.push(f.pos);
    if (game.flashOn) { flashPos.copy(eye); flashDir.copy(fwd); bgw.flash = { pos: flashPos, dir: flashDir }; } else bgw.flash = null;
    // every web (the woods', the porches', the cabin corners') reads the flashlight, the hour and the wet
    webLight(!!game.flashOn, eye, fwd, h, game.weather?.rain ?? 0, (game as { R?: { internalSize?: [number, number] } }).R?.internalSize?.[1] ?? 360);
    bgw.dt = dt; bgw.time += dt; bgw.hour = h; bgw.warmth = bw.warmth; bgw.rain = game.weather?.rain ?? 0;
    bgw.player.speed = speed;
    bgw.swat = input.pressed('Mouse0');
    if (!game.indoors) bugs.update(bgw);
    // the whine: loud at the ear, panned to the side the nearest one is on
    if (bugs.nearEar > 0.05) ensureWhine();
    if (whine) {
      const ctx = audio.init(), t = ctx.currentTime;
      const v = Math.min(0.07, bugs.nearEar * 0.03) * (game.indoors ? 0 : 1);
      whine.g.gain.setTargetAtTime(v, t, 0.08);
      whine.pan.pan.setTargetAtTime(Math.sin(performance.now() / 700) * 0.7, t, 0.2);
      whine.o1.frequency.setTargetAtTime(600 + Math.sin(performance.now() / 310) * 40, t, 0.1);
    }
  };
  game.updaters.push(update);
  const fauna: Fauna = {
    birds, bugs, flocks, beasts, frogs, ready, update,
    dispose() {
      const i = game.updaters.indexOf(update); if (i >= 0) game.updaters.splice(i, 1);
      birds.object.removeFromParent(); bugs.dispose();
      if (whine) { whine.o1.stop(); whine.o2.stop(); whine.lfo.stop(); whine.g.disconnect(); whine = null; }
      flocks.object.removeFromParent(); beasts.object.removeFromParent(); frogs.dispose();
    },
  };
  // test hooks (headless shots and sims read window.__game.fauna)
  (game as unknown as { fauna: Fauna }).fauna = fauna;
  return fauna;
}
