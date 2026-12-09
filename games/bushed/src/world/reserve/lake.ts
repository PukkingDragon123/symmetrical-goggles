// r11-world: Lac des Brumes. The water (the lake shader of src/world/water.ts on a second basin), ripple rings on its
// surface (stones, oars, Nessie's wake), the boat launch (a concrete ramp, a plank dock on piles, the moorings, the
// dock bell, a fishing spot, skipping stones, the Nessie legend and the warnings) and the lookout on the bank above it
// with a coin-operated telescope.
import * as THREE from 'three';
import { SPOTS, WORLD, BRUMES_LAUNCH, RESERVE_SPOTS, ROADS, heightAt, brumesRadius } from '../layout';
import { makeLake } from '../water';
import { input } from '../../core/input';
import { audio } from '../../audio/audio';
import { hud } from '../../ui/hud';
import { registerInteractable } from '../../game/interact';
import { Site, sign, bench, post, V, part, fence } from './kit';
import { fit } from './sites';
import * as T from './things';

type G = any;
const say = (t: string, d = 4) => hud.say(`<i>${t}</i>`, d);
const H = (x: number, z: number) => heightAt(x, z);

// ------------------------------------------------------------------------------------------------ rings
/** expanding ripple rings on the lake surface (a small pool, additive, no texture) */
export class Rings {
  readonly group = new THREE.Group();
  private pool: { m: THREE.Mesh; t: number; life: number; s: number }[] = [];
  private i = 0;
  constructor(n = 40) {
    const geo = new THREE.RingGeometry(0.9, 1.0, 24, 1);
    geo.rotateX(-Math.PI / 2);
    for (let k = 0; k < n; k++) {
      const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0xc8d4d0, transparent: true, opacity: 0, depthWrite: false }));
      m.visible = false; m.renderOrder = 2;
      this.group.add(m);
      this.pool.push({ m, t: 0, life: 1, s: 1 });
    }
    this.group.name = 'brumes_rings';
  }
  add(x: number, z: number, s = 1, life = 2.5): void {
    const r = this.pool[this.i++ % this.pool.length];
    r.t = 0; r.life = life; r.s = s;
    r.m.position.set(x, WORLD.waterY + 0.02, z);
    r.m.visible = true;
  }
  update(dt: number): void {
    for (const r of this.pool) {
      if (!r.m.visible) continue;
      r.t += dt;
      const k = r.t / r.life;
      if (k >= 1) { r.m.visible = false; continue; }
      const sc = r.s * (0.3 + k * 2.2);
      r.m.scale.set(sc, 1, sc);
      (r.m.material as THREE.MeshBasicMaterial).opacity = 0.32 * (1 - k) * (1 - k);
    }
  }
}

/** the water of Lac des Brumes */
export function brumesWater(): THREE.Mesh {
  const m = makeLake(SPOTS.brumes, { rMul: 1.5, global: false });
  m.name = 'lac_des_brumes';
  return m;
}

// ------------------------------------------------------------------------------------------------ the launch
export interface Launch { site: Site; mooring: THREE.Vector3; mooringRot: number; dockEnd: THREE.Vector3 }
export function launch(g: G, rings: Rings): Launch {
  // the frame: where the Brumes road (the ramp) meets the water, facing out along it
  const rd = ROADS.find((r) => r.id === 'brumes_road')!.pts;
  let wi = rd.length - 1;
  while (wi > 1 && H(rd[wi].x, rd[wi].z) < WORLD.waterY + 0.05) wi--;
  const L = rd[wi], Le = rd[rd.length - 1], y = WORLD.waterY;
  const s = new Site('launch', L.x, L.z, 420).frame(L.x, y, L.z, Math.atan2(Le.x - L.x, Le.z - L.z));
  // the concrete ramp from the lot down under the water
  const ramp: [number, number][] = [];
  for (let k = -14; k <= 8; k += 2) { const p = s.w(0, 0, k); ramp.push([p.x, p.z]); }
  s.ms.ribbon('r_concrete', ramp, -2.2, 2.2, H, 0.05);
  // the parking lot (gravel), its bumper logs
  const P = RESERVE_SPOTS.parking;
  const lot: [number, number][] = [];
  for (let k = 0; k < 12; k++) { const a = (k / 12) * Math.PI * 2; lot.push([P.x + Math.cos(a) * 8.5, P.z + Math.sin(a) * 8.5]); }
  s.ms.groundPoly('r_gravel', lot, H, 0.04);
  // the dock: 2 m wide, 16 m out from the bank, a T at the end; piles down to the bed
  const DX = 4.2, D0 = -3, D1 = 15, DY = 0.55;
  s.at(DX, DY, (D0 + D1) / 2);
  s.ms.box('r_deck', 0, 0, 0, 2.0, 0.1, D1 - D0);
  s.at(DX, DY, D1 + 1.2);
  s.ms.box('r_deck', 0, 0, 0, 6, 0.1, 2.4);
  for (let z = D0 + 1; z <= D1 + 2; z += 2.5) for (const sx of [-1, 1]) {
    const px = DX + sx * (z > D1 ? 2.9 : 0.95), bed = s.gy(px, z);
    s.at(px, 0, z);
    s.ms.box('r_logs', 0, (DY + bed) / 2 - 0.1, 0, 0.18, DY - bed + 0.3, 0.18);
  }
  s.at(DX, DY, (D0 + D1) / 2); for (const sx of [-1, 1]) s.ms.box('r_planks', sx * 1.02, -0.12, 0, 0.06, 0.2, D1 - D0);
  s.col(DX, DY - 0.05, (D0 + D1) / 2, 1.0, 0.07, (D1 - D0) / 2);
  s.col(DX, DY - 0.05, D1 + 1.2, 3.0, 0.07, 1.2);
  // cleats, a life ring on a post, the dock bell, a fishing spot at the end
  for (const z of [4, 9, 14]) { s.at(DX + 0.85, DY + 0.05, z); s.ms.box('r_iron', 0, 0.04, 0, 0.06, 0.06, 0.25); }
  post(s, DX - 0.9, 0.2, 1.6, 0.12, 'r_logs');
  const ring = part((ms) => { const n = 10, R = 0.32; for (let i = 0; i < n; i++) ms.tube(i % 2 ? 'r_white' : 'r_orange', [V(Math.cos((i / n) * 6.283) * R, Math.sin((i / n) * 6.283) * R, 0), V(Math.cos(((i + 1) / n) * 6.283) * R, Math.sin(((i + 1) / n) * 6.283) * R, 0)], 0.07, 5); }, 'lifering');
  s.put(ring, DX - 0.9, DY + 0.95 + (s.gy(DX - 0.9, 0.2) > DY ? s.gy(DX - 0.9, 0.2) - DY : 0), 0.32, 0);
  registerInteractable(ring, { kind: 'custom', reach: 2.2, label: () => 'Life ring', use: () => say('A life ring, sun-bleached. Somebody has written on it in marker: "for when, not if".') });
  T.bell(s, DX + 2.6, DY + 2.1, D1 + 2.2, 0, { label: 'Ring the dock bell', onRing: () => { if (!g.flags.has('r11:dockbell')) { g.flags.add('r11:dockbell'); say('The sound goes out over the water and doesn\'t come back.'); } g.events.emit('reserve:bell', { at: s.w(DX, DY, D1) }); } });
  s.at(DX + 2.6, DY, D1 + 2.2); s.ms.box('r_logs', 0, 1.1, 0, 0.12, 2.3, 0.12); s.ms.box('r_logs', 0, 2.2, -0.25, 0.08, 0.08, 0.6);
  T.fishingSpot(s, g, DX - 2.2, DY + 0.06, D1 + 2.2, 0);
  // skipping stones on the shingle beside the ramp, a canoe rack, picnic table, bench
  T.skipStones(s, g, -4.0, 0.6, 0, (x, z, k) => rings.add(x, z, k));
  for (const sx of [-1, 1]) post(s, -7 + sx * 1.4, -6, 1.6, 0.12, 'r_logs');
  s.at(-7, s.gy(-7, -6), -6); for (const yy of [0.7, 1.3]) s.ms.box('r_logs', 0, yy, 0, 3.2, 0.1, 0.1);
  bench(s, 6.5, -5.5, Math.PI + 0.3, 1.6);
  // the moorings for the rowboat (on the outer side of the dock)
  const mooring = s.w(DX + 2.2, y, 8);
  // signs: the launch, the warnings, the legend
  sign(s, { x: -5.0, z: -12, y: 1.6, w: 2.8, h: 1.1, posts: 2, ry: Math.PI - 0.35, board: 'r_signbrown', ppm: 64, spec: { border: 3, lines: [fit('LAC DES BRUMES', 'big', 170, 2, { y: 18 }), { text: 'BOAT LAUNCH  -  DESCENTE', face: 'label', y: 40 }, { text: 'NO MOTORS OVER 10 HP', face: 'small', y: 56 }], icons: [{ kind: 'boat', x: 6, y: 47, s: 2 }, { kind: 'fish', x: 156, y: 47, s: 2 }] } });
  sign(s, { x: 2.6, z: -3.5, y: 1.4, w: 1.2, h: 1.0, posts: 1, ry: Math.PI + 0.3, board: 'r_yellow', ppm: 72, spec: { ink: '#1a1410', border: 2, lines: [{ text: 'DANGER', face: 'big', y: 13 }, { text: 'DEEP COLD WATER', face: 'label', y: 30 }, { text: 'NO SWIMMING', face: 'label', y: 42 }, { text: 'BAIGNADE INTERDITE', face: 'small', y: 54 }] } });
  sign(s, {
    x: -4.3, z: -7.5, ry: Math.PI / 2 + 0.5, y: 1.55, w: 2.6, h: 1.8, posts: 2, roof: true, board: 'r_signgreen', ppm: 72, spec: {
      ink: '#f0ebe0', border: 3, lines: [
        fit('THE NESSIE OF LAC DES BRUMES', 'label', 170, 1, { y: 10 }),
        { text: 'First seen 1871 by a survey', face: 'small', y: 26, align: 'left', x: 54 },
        { text: 'crew: "a neck like a stovepipe,', face: 'small', y: 34, align: 'left', x: 54 },
        { text: 'a head like a horse, black,', face: 'small', y: 42, align: 'left', x: 54 },
        { text: 'and wet." Seen most in fog,', face: 'small', y: 50, align: 'left', x: 54 },
        { text: 'at dawn and at dusk.', face: 'small', y: 58, align: 'left', x: 54 },
        { text: 'Sightings: 1871, 1912, 1938, 1958, 1977, 1987, 1994, 2003...', face: 'small', y: 74 },
        fit('DO NOT APPROACH. DO NOT FEED.', 'label', 176, 1, { y: 88 }),
        { text: 'Stare too long and she dives.', face: 'small', y: 101 },
        { text: 'Report sightings at the Ranger Station.', face: 'small', y: 114, color: '#e8c25a' },
      ], icons: [{ kind: 'nessie', x: 10, y: 22, s: 4, color: '#e8c25a' }],
    },
  });
  { const LR = Math.PI / 2 + 0.5, [px, pz] = s.sub(-4.3, -7.5, LR, 0.9, 0.05); T.pin(s, g, px, s.gy(-4.3, -7.5) + 0.75, pz, LR, 'nessie'); }
  return { site: s, mooring, mooringRot: s.rot, dockEnd: s.w(DX, DY, D1) };
}

// ------------------------------------------------------------------------------------------------ the lookout
export interface Lookout { site: Site; eye: THREE.Vector3; dir: number }
/** the lookout: a deck on the highest bank near the launch, a coin telescope and an interpretive board */
export function lookout(g: G, scope: (eye: THREE.Vector3, yaw: number) => void): Lookout {
  const B = SPOTS.brumes, aL = Math.atan2(BRUMES_LAUNCH.z - B.z, BRUMES_LAUNCH.x - B.x);
  let best = { s: -1e9, x: 0, z: 0, a: 0 };
  for (let a = aL - 0.7; a <= aL + 0.7; a += 0.02) {
    if (Math.abs(a - aL) < 0.18) continue;
    // the shoreline along this ray, then 5 m back from it
    let r = brumesRadius(a) * 0.6;
    while (r < B.r * 2.2 && H(B.x + Math.cos(a) * r, B.z + Math.sin(a) * r) < WORLD.waterY + 0.3) r += 0.5;
    const x = B.x + Math.cos(a) * (r + 5), z = B.z + Math.sin(a) * (r + 5);
    const sc = H(x, z) - Math.abs(a - aL) * 3;
    if (sc > best.s) best = { s: sc, x, z, a };
  }
  const y = H(best.x, best.z);
  const rot = Math.atan2(B.x - best.x, B.z - best.z);
  const s = new Site('lookout', best.x, best.z, 420).frame(best.x, y, best.z, rot);
  // a deck on posts, out over the bank
  const DY = 0.5;
  s.at(0, DY, 1.5); s.ms.box('r_deck', 0, 0, 0, 4.2, 0.12, 4.2);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const gy = s.gy(sx * 1.9, 1.5 + sz * 1.9); s.at(sx * 1.9, gy, 1.5 + sz * 1.9); s.ms.box('r_logs', 0, (DY - gy) / 2 + 0.5, 0, 0.16, DY - gy + 1.5, 0.16, { skip: 'b' }); }
  s.col(0, DY - 0.06, 1.5, 2.1, 0.08, 2.1);
  // railings on three sides (rails as colliders)
  s.at(0, DY, 1.5);
  for (const [x0, z0, x1, z1] of [[-2.05, 3.55, 2.05, 3.55], [-2.05, -0.55, -2.05, 3.55], [2.05, -0.55, 2.05, 3.55]]) {
    s.ms.tube('r_logs', [V(x0, 1.0, z0 - 1.5), V(x1, 1.0, z1 - 1.5)], 0.05, 5);
    s.ms.tube('r_logs', [V(x0, 0.5, z0 - 1.5), V(x1, 0.5, z1 - 1.5)], 0.04, 5);
  }
  s.col(0, DY + 0.55, 3.55, 2.1, 0.55, 0.06); s.col(-2.05, DY + 0.55, 1.5, 0.06, 0.55, 2.1); s.col(2.05, DY + 0.55, 1.5, 0.06, 0.55, 2.1);
  // the telescope: a pedestal and a swivelling head
  s.at(0.6, DY, 3.0); s.ms.box('r_bluemetal', 0, 0.55, 0, 0.18, 1.1, 0.18); s.ms.box('r_bluemetal', 0, 0.05, 0, 0.5, 0.1, 0.5);
  const head = part((ms) => {
    ms.box('r_bluemetal', 0, 0, 0, 0.36, 0.3, 0.42);
    ms.box('r_chrome', 0, 0.05, 0.32, 0.16, 0.16, 0.24);
    for (const sx of [-1, 1]) ms.box('r_black', sx * 0.07, 0.04, -0.24, 0.07, 0.07, 0.08);
    ms.box('r_chrome', 0.19, -0.02, 0, 0.02, 0.08, 0.06);
  }, 'telescope');
  s.put(head, 0.6, DY + 1.3, 3.0);
  sign(s, { x: 0.6, z: 3.0 - 0.22, y: DY + 0.85, w: 0.24, h: 0.3, posts: 0, ry: Math.PI, board: 'r_yellow', ppm: 120, spec: { ink: '#1a1410', lines: [{ text: '25¢', face: 'big', y: 12 }, { text: '30 SEC', face: 'label', y: 28 }] } });
  const eye = s.w(0.6, DY + 1.3 + 0.05, 2.7);
  registerInteractable(head, {
    kind: 'custom', reach: 2.4, label: () => 'Look through the telescope (25¢)',
    use: (ctx) => {
      if (g.inv.money < 0.25) { say('It wants a quarter. I don\'t have one.'); return; }
      g.inv.money = Math.round((g.inv.money - 0.25) * 100) / 100;
      audio.play('coin_slot', { pos: ctx.point, vol: 0.8 });
      setTimeout(() => audio.play('metal_clank', { pos: ctx.point, vol: 0.4, rate: 1.8 }), 400);
      scope(eye, s.rot);
    },
  });
  // the interpretive board and a bench
  sign(s, {
    x: -1.2, z: 3.2, y: DY + 0.9, w: 1.4, h: 0.8, posts: 0, ry: Math.PI + 0.0, board: 'r_signbrown', ppm: 90, spec: {
      border: 2, lines: [{ text: 'LAC DES BRUMES', face: 'label', y: 8 }, { text: '4.1 km long, 46 m deep', face: 'small', y: 20 }, { text: 'Lake trout, pike, perch', face: 'small', y: 30 }, { text: 'Common loon nests: May', face: 'small', y: 40 }, { text: 'Mist: most mornings', face: 'small', y: 50 }, { text: 'Nessie: ask Hollis', face: 'small', y: 60, color: '#f4e9a8' }],
      icons: [{ kind: 'binoc', x: 104, y: 50, s: 1 }],
    },
  });
  s.at(-1.2, DY, 3.2); s.ms.box('r_logs', 0, 0.45, 0.05, 0.08, 0.9, 0.08);
  bench(s, -0.8, -2.2, 0, 1.8);
  sign(s, { x: 0, z: -3.0, y: 1.4, w: 1.6, h: 0.5, posts: 2, ry: Math.PI, board: 'r_signbrown', ppm: 80, spec: { lines: [{ text: 'LOOKOUT  BELVÉDÈRE', face: 'label', s: 2 }], icons: [] } });
  fence(s, [[s.w(-2.1, 0, -0.6).x, s.w(-2.1, 0, -0.6).z], [s.w(-5, 0, -1).x, s.w(-5, 0, -1).z]], { rails: 2 });
  return { site: s, eye, dir: rot };
}

// ------------------------------------------------------------------------------------------------ the telescope view
/** 30 seconds of a narrow, steady view through the coin telescope (mouse to pan, E or Esc to step back) */
export class Scope {
  active = false;
  private t = 0; private grace = 0; private yaw = 0; private pitch = -0.04; private base = 0; private fov = 68;
  private eye = new THREE.Vector3();
  private prevMode = 'walk';
  private ring: HTMLDivElement;
  constructor(private g: G) {
    this.ring = document.createElement('div');
    Object.assign(this.ring.style, { position: 'fixed', inset: '0', pointerEvents: 'none', display: 'none', zIndex: '5', background: 'radial-gradient(circle at 50% 50%, rgba(0,0,0,0) 0, rgba(0,0,0,0) 33vmin, rgba(0,0,0,0.92) 35vmin, #000 60vmin)' });
    document.body.appendChild(this.ring);
  }
  enter(eye: THREE.Vector3, yaw: number): void {
    const g = this.g;
    if (this.active) return;
    this.active = true; this.t = 30; this.grace = 0.4; this.eye.copy(eye); this.base = yaw; this.yaw = 0; this.pitch = -0.04;
    this.prevMode = g.mode; g.mode = 'cutscene';
    this.fov = g.camera.fov;
    if (g.arms) g.arms.object.visible = false;
    this.ring.style.display = 'block';
  }
  exit(): void {
    const g = this.g;
    if (!this.active) return;
    this.active = false;
    g.mode = this.prevMode === 'cutscene' ? 'walk' : this.prevMode;
    g.camera.fov = this.fov; g.camera.updateProjectionMatrix();
    if (g.arms) g.arms.object.visible = true;
    this.ring.style.display = 'none';
    audio.play('metal_clank', { pos: this.eye, vol: 0.5, rate: 1.4 });
  }
  /** after the game's own update: the camera is ours */
  late(dt: number): void {
    if (!this.active) return;
    const g = this.g, cam = g.camera as THREE.PerspectiveCamera;
    this.t -= dt; this.grace -= dt;
    if (input.locked) { this.yaw = THREE.MathUtils.clamp(this.yaw - input.mouseDX * input.sensitivity * 0.25, -1.1, 1.1); this.pitch = THREE.MathUtils.clamp(this.pitch - input.mouseDY * input.sensitivity * 0.25, -0.35, 0.25); }
    this.yaw += input.axis('KeyA', 'KeyD') * -dt * 0.25;
    cam.position.copy(this.eye);
    cam.rotation.set(this.pitch, this.base + Math.PI + this.yaw, 0, 'YXZ');
    cam.fov = 9; cam.updateProjectionMatrix();
    if (g.arms) g.arms.object.visible = false;
    if (this.t <= 0 || (this.grace <= 0 && (input.pressed('KeyE') || input.pressed('Escape')))) this.exit();
  }
}
