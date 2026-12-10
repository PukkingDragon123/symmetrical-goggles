// r13-night: Pépère's generator shed. A plank lean-to with a rusty tin roof 26 m from the cabin door, past the
// woodshed, at the end of a worn footpath: the portable generator (Poly Haven, CC0) on a pallet, a jerrycan, a caged
// bulb under the eave that only burns while the engine runs, and a rubber cable snaking over the ground to the
// cabin's wall. The engine is started by hand:
//
//   E / left click, held and released   pull the cord (a short tug is weak; a full ~0.3 s yank is strong)
//   right click                          the choke lever (on for a cold start, off once it runs or it floods)
//   E on the running engine              the kill switch
//   E on the jerrycan                    top up the tank (the can holds what it holds)
//
// Cold: choke on; the first pull primes it, the next ones cough and catch. Run it with the choke on and it hunts,
// smokes and floods. Warm: no choke, one or two pulls. Sabotage: 'fuel' (drained: it won't cough), 'spark' (plug
// pulled: it turns over clean and never fires), 'choke' (jammed shut: it starts, runs rough, floods and dies).
import * as THREE from 'three';
import type { Game } from '../../game/game';
import type { Generator, Sabotage } from './api';
import { Mesher, Rand, Cols, V, box, board, logAB, tube, anchor, defineMat, type Place } from '../../places/kit';
import { loadProp } from '../../places/props';
import { registerInteractable } from '../../game/interact';
import { audio, type Voice } from '../../audio/audio';
import { SOUNDS } from '../../audio/bank';
import { puffs } from '../../gfx/particles';
import { floatText } from '../../ui/float';
import { input } from '../../core/input';
import { SPOTS, CLEARINGS, heightAt } from '../layout';

const has = (id: string) => !!SOUNDS[id];
const think = (t: string, s = 2.6): void => floatText.say(`<i>${t}</i>`, { dur: s, priority: 2 });

/** the shed: SPOTS.shed (src/world/layout.ts), past the woodshed toward the trees; rot = its open front */
export function shedSpot(): { x: number; z: number; rot: number } {
  const s = SPOTS.shed;
  return { x: s.x, z: s.z, rot: s.rot ?? 0 };
}
// keep the trees off it (cleared at module load, before the forest is planted)
{ const s = shedSpot(); CLEARINGS.push({ x: s.x, z: s.z, r: SPOTS.shed.r }); }

const W = 2.7, D = 1.9, HF = 2.15, HB = 1.72;
/** the gauge as he'd say it */
const tank = (f: number) => (f < 0.03 ? 'empty' : f < 0.15 ? 'nearly empty' : f < 0.375 ? 'a quarter' : f < 0.625 ? 'half' : f < 0.875 ? 'three quarters' : 'full'); // nearest word

export class GenShed implements Generator {
  fuel = 0.5;
  running = false;
  readonly pos = new THREE.Vector3();
  readonly sabotaged = new Set<Sabotage>();
  /** the jerrycan's petrol, in tankfuls */
  can = 2.5;
  choke = false;
  /** engine temperature 0 cold .. 1 warm */
  warm = 0;
  flooded = 0;
  /** electrical output 0..1 (PowerGrid reads it) */
  out = 0;
  /** tank use per second at full output: a full tank lasts ~40 min of play */
  fuelRate = 1 / 2400;
  place: Place | null = null;
  lamp: THREE.PointLight | null = null;
  /** the shed bulb's intensity at full output (a bare 40 W bulb: close up in the mist a brighter one veils the view) */
  lampI = 3;
  private bulb: THREE.MeshStandardMaterial | null = null;
  private startFns: (() => void)[] = [];
  private stopFns: ((why: string) => void)[] = [];
  private loop: Voice | null = null;
  private runT = 0;
  private primed = 0;
  private dud = 0;
  private pullT = -1;
  private pullCool = 0;
  private dieT = -1;
  private dieWhy = '';
  private exhaust = new THREE.Vector3();
  private smokeT = 0;
  private rpm = 0;
  private group: THREE.Group | null = null;
  private chokeLever: THREE.Object3D | null = null;
  private pouring = 0;
  private gauge: THREE.Object3D | null = null;
  private engine: THREE.Object3D | null = null;
  get obj(): THREE.Object3D | null { return this.engine; }
  get shed(): THREE.Object3D | null { return this.group; }

  constructor(private g: Game) {}

  // ------------------------------------------------------------------ API
  onStart(fn: () => void): void { this.startFns.push(fn); }
  onStop(fn: (why: string) => void): void { this.stopFns.push(fn); }

  sabotage(kind: Sabotage): void {
    this.sabotaged.add(kind);
    if (kind === 'fuel') { this.fuel = 0; if (this.running) this.dying('fuel', 2.5); }
    if (kind === 'spark' && this.running) this.stop('spark');
    if (kind === 'choke') { this.choke = true; if (this.running) this.dying('flooded', 5); }
  }

  repair(kind: Sabotage): void {
    this.sabotaged.delete(kind);
    if (kind === 'fuel' && this.fuel < 0.5) this.fuel = 0.5;
    if (kind === 'choke') this.flooded = 0;
  }

  /** start at once (no minigame) */
  start(): void { if (this.running) return; if (!this.sabotaged.has('choke')) this.choke = false; this.caught(true); }

  stop(why = 'stopped'): void {
    if (!this.running) return;
    this.running = false;
    this.dieT = -1;
    this.loop?.stop(0.35); this.loop = null;
    if (has('gen_stop')) audio.play('gen_stop', { pos: this.pos, vol: 0.9, rate: why === 'stopped' ? 1 : 0.92 });
    for (const f of this.stopFns) f(why);
    this.g.events.emit('generator', { running: false, why });
  }

  // ------------------------------------------------------------------ the engine
  private dying(why: string, sec: number): void { if (this.dieT < 0) { this.dieT = sec; this.dieWhy = why; } }

  private caught(quiet = false): void {
    this.running = true;
    this.runT = 0; this.primed = 0; this.dud = 0; this.dieT = -1;
    if (has('gen_start')) audio.play('gen_start', { pos: this.pos, vol: 1, delay: quiet ? 0 : 0.25 });
    if (has('gen_run')) this.loop = audio.play('gen_run', { pos: this.pos, loop: true, vol: 0.0001, delay: quiet ? 0.6 : 0.9, fadeIn: 1.4 });
    this.loop?.setVol(0.95, 1.6);
    for (const f of this.startFns) f();
    this.g.events.emit('generator', { running: true });
  }

  /** one pull on the cord; strength 0..1 */
  pull(strength: number): void {
    if (this.running) return;
    if (has('gen_pull')) audio.play('gen_pull', { pos: this.pos, vol: 0.55 + 0.45 * strength, rate: 0.85 + 0.3 * strength });
    if (strength < 0.4) { think('Too gentle. Hold it, then let go: a proper yank.', 2.2); return; }
    const fuelled = this.fuel > 0.002;
    const spark = !this.sabotaged.has('spark');
    if (!fuelled || !spark) {
      this.dud++;
      if (this.dud === 2 || this.dud % 4 === 0) {
        if (!fuelled) think(this.sabotaged.has('fuel') ? 'Not even a cough. The tank\'s bone dry... it was half full.' : 'Not even a cough. Out of gas?', 3);
        else think(this.dud >= 4 ? 'The plug lead\'s hanging loose. The spark plug is gone.' : 'It turns over clean. No spark at all.', 3);
      }
      return;
    }
    const cold = this.warm < 0.35;
    if (this.choke && !cold) this.flooded = Math.min(1, this.flooded + 0.3);
    let p: number;
    if (cold) p = this.choke ? [0.05, 0.5, 0.8][Math.min(2, this.primed)] : 0.05;
    else p = this.choke ? 0.1 : 0.8;
    if (this.flooded > 0.5) p *= 0.1;
    if (this.choke) this.primed++;
    if (Math.random() < p * (0.6 + 0.4 * strength)) { this.caught(); return; }
    // a cough: it fired, not enough to run
    const coughs = (this.choke && cold && this.primed >= 2) || (!cold && !this.choke) || Math.random() < 0.25;
    if (coughs && has('gen_sputter')) { audio.play('gen_sputter', { pos: this.pos, vol: 0.9, delay: 0.3 }); this.smoke(4, 0.18); }
    this.dud++;
    if (this.flooded > 0.5 && this.dud % 3 === 0) think('Smells of gas. Flooded it. Choke off, give it a minute.', 3);
    else if (cold && !this.choke && this.dud % 3 === 0) think('Cold engine. Needs the choke.', 2.6);
  }

  private setChoke(on: boolean): void {
    if (this.sabotaged.has('choke') && !on) {
      think('The choke lever won\'t budge. Jammed shut.', 2.6);
      this.g.sound('flashlight_click', this.pos, 0.6, 0.5);
      return;
    }
    this.choke = on;
    this.g.sound('flashlight_click', this.pos, 0.7, 0.75);
  }

  private smoke(n: number, a: number): void {
    const dir = new THREE.Vector3(0, 0, 1).applyQuaternion(this.group?.quaternion ?? new THREE.Quaternion());
    puffs.emit(this.exhaust, dir.multiplyScalar(0.35).add(new THREE.Vector3(0, 0.25, 0)), {
      size: 0.06, grow: 3.2, life: 2.2, color: new THREE.Color(this.choke ? 0.18 : 0.42, this.choke ? 0.18 : 0.43, this.choke ? 0.18 : 0.46), alpha: a, rise: 0.3, n, spread: 0.04,
    });
  }

  update(dt: number): void {
    const g = this.g;
    // the cord: hold to draw it out, release to yank
    if (this.pullT >= 0) {
      this.pullT += dt;
      if (!(input.held('KeyE') || input.held('Mouse0')) || this.pullT > 0.7) {
        const s = Math.min(1, this.pullT / 0.3);
        this.pullT = -1; this.pullCool = 0.7;
        this.pull(s);
      }
    }
    this.pullCool = Math.max(0, this.pullCool - dt);
    if (this.running) {
      this.runT += dt;
      this.warm = Math.min(1, this.warm + dt / 50);
      this.fuel = Math.max(0, this.fuel - dt * this.fuelRate * (0.6 + 0.4 * this.out));
      if (this.fuel <= 0) this.dying('fuel', 1.6);
      // choke left on once it's warm (or jammed): it hunts, smokes black and floods
      if (this.choke && this.runT > 4) {
        const f0 = this.flooded;
        this.flooded = Math.min(1, this.flooded + dt / (this.sabotaged.has('choke') ? 5 : 14));
        if (f0 < 0.4 && this.flooded >= 0.4) think(this.sabotaged.has('choke') ? 'It\'s hunting and the choke won\'t open. Jammed.' : 'It\'s hunting. Ease the choke off.', 2.6);
        if (this.flooded >= 1) this.dying('flooded', 1.4);
      }
      const hunt = this.choke ? 0.12 * Math.sin(this.runT * 2.7) * Math.sin(this.runT * 0.9) : 0;
      let rpm = Math.min(1, this.runT / 1.2) * (1 + hunt + 0.015 * Math.sin(this.runT * 23));
      if (this.dieT >= 0) {
        this.dieT -= dt;
        rpm *= 0.55 + 0.45 * (Math.sin(this.runT * 17) > -0.2 ? 1 : 0.2);
        if (this.dieT <= 0) { const why = this.dieWhy; this.stop(why); if (why === 'fuel') think('It coughs and dies. Out of gas.', 2.6); else if (why === 'flooded') think('It floods and stalls. Stinks of gas.', 2.6); }
      }
      this.rpm = rpm;
      this.loop?.setRate(0.82 + 0.18 * rpm, 0.08);
      // the transfer switch waits for the engine to settle
      const want = this.runT > 1.6 ? rpm : 0;
      this.out += (want - this.out) * Math.min(1, dt * 3);
      this.smokeT -= dt;
      if (this.smokeT <= 0) { this.smokeT = this.choke ? 0.08 : 0.16; this.smoke(1, this.choke ? 0.35 : 0.12); }
      // the frame shakes on its rubber feet
      if (this.engine) { this.engine.position.y = this.engineY + 0.002 * Math.sin(this.runT * 95); this.engine.rotation.z = 0.004 * Math.sin(this.runT * 71); }
    } else {
      this.rpm = 0;
      this.out += (0 - this.out) * Math.min(1, dt * 6);
      this.warm = Math.max(0, this.warm - dt / 400);
      this.flooded = Math.max(0, this.flooded - dt / (this.choke ? 400 : 45));
    }
    // the shed lamp burns on the engine's own power
    if (this.lamp) {
      const k = this.out * (0.93 + 0.07 * Math.sin(this.runT * 31) * Math.sin(this.runT * 7.3));
      this.lamp.intensity = this.lampI * k;
      if (this.bulb) this.bulb.emissiveIntensity = 0.02 + 3.2 * k;
    }
    if (this.chokeLever) this.chokeLever.rotation.z += ((this.choke ? 0.9 : -0.2) - this.chokeLever.rotation.z) * Math.min(1, dt * 14);
    if (this.gauge) this.gauge.rotation.z = (0.5 - this.fuel) * 2.2;
    // pouring from the jerrycan
    if (this.pouring > 0) {
      this.pouring -= dt;
      const d = Math.min(this.can, Math.min(1 - this.fuel, dt * 0.25));
      this.fuel += d; this.can -= d;
      if (this.fuel >= 0.999 || this.can <= 0) this.pouring = 0;
      if (this.pouring <= 0) { if (this.fuel > 0.01) this.sabotaged.delete('fuel'); think(this.fuel >= 0.99 ? 'Tank\'s full.' : this.can <= 0 ? 'The can\'s empty.' : `That'll do. Tank ${tank(this.fuel)}.`, 2); }
    }
    void g;
  }
  private engineY = 0;

  // ------------------------------------------------------------------ building it
  async build(): Promise<void> {
    const g = this.g;
    const s = shedSpot();
    const gAt = (lx: number, lz: number) => { const c = Math.cos(s.rot), sn = Math.sin(s.rot); return heightAt(s.x + c * lx + sn * lz, s.z - sn * lx + c * lz); };
    let gMax = -1e9, gMin = 1e9;
    for (let ix = -2; ix <= 2; ix++) for (let iz = -2; iz <= 2; iz++) { const h = gAt(ix * W / 4.2, iz * D / 4.2); gMax = Math.max(gMax, h); gMin = Math.min(gMin, h); }
    const floorY = gMax + 0.06;
    const group = new THREE.Group();
    group.name = 'generator_shed';
    group.position.set(s.x, floorY, s.z);
    group.rotation.y = s.rot;
    this.group = group;
    const ms = new Mesher();
    const cols = new Cols();
    const rnd = new Rand(4417);
    const gh = (lx: number, lz: number) => gAt(lx, lz) - floorY;
    const hw = W / 2, hd = D / 2;
    // ---- a plank floor on sleepers, a log sill at the front
    const padDrop = Math.max(0.12, floorY - gMin + 0.1);
    for (const z of [-hd + 0.15, 0, hd - 0.15]) logAB(ms, V(-hw - 0.05, -0.09, z), V(hw + 0.05, -0.09, z), 0.08, { seed: 10 + z, seg: 7, capA: 0, capB: 0 });
    for (const x of [-hw + 0.1, hw - 0.1]) { ms.pushT(x, -padDrop / 2 - 0.06, 0); box(ms, 'stone', 0.32, padDrop, D * 0.9, { uv: [rnd.range(0, 2), 0.3] }); ms.pop(); }
    for (let i = 0; i < 9; i++) board(ms, i % 3 === 1 ? 'board_dark' : 'board_grey', rnd, -hw + (i + 0.5) * (W / 9), -0.012, 0, W / 9 - 0.012, 0.025, D, 0, { grain: 'z' });
    cols.box(0, -padDrop / 2, 0, hw + 0.05, padDrop / 2, hd);
    // ---- posts, plates, rafters
    const posts: [number, number, number][] = [[-hw, hd - 0.06, HF], [hw, hd - 0.06, HF], [-hw, -hd + 0.06, HB], [hw, -hd + 0.06, HB]];
    for (const [x, z, h] of posts) {
      logAB(ms, V(x, gh(x, z) - 0.1, z), V(x, h, z), 0.07, { seed: 30 + x * 3 + z, seg: 8, capA: -1, capB: 0, taper: 0.1 });
      cols.box(x, h / 2, z, 0.08, h / 2, 0.08);
    }
    logAB(ms, V(-hw - 0.2, HF, hd - 0.06), V(hw + 0.2, HF, hd - 0.06), 0.09, { seed: 40, seg: 8, capA: 0, capB: 0, bend: 0.004 });
    logAB(ms, V(-hw - 0.2, HB, -hd + 0.06), V(hw + 0.2, HB, -hd + 0.06), 0.07, { seed: 41, seg: 8, capA: 0, capB: 0 });
    for (const x of [-hw, 0, hw]) logAB(ms, V(x, HF + 0.08, hd + 0.4), V(x, HB + 0.08, -hd - 0.3), 0.05, { seed: 50 + x, seg: 7, capA: 0, capB: 0 });
    // ---- the corrugated roof (rusty tin, both faces)
    const ya = HF + 0.14, yb = HB + 0.14, za = hd + 0.45, zb = -hd - 0.35;
    const roofY = (z: number) => yb + (ya - yb) * ((z - zb) / (za - zb));
    {
      const n = 48;
      for (let i = 0; i < n; i++) {
        const xa = -hw - 0.3 + (W + 0.6) * (i / n), xb = -hw - 0.3 + (W + 0.6) * ((i + 1) / n);
        const wa = 0.016 * Math.sin(i * Math.PI / 2), wb = 0.016 * Math.sin((i + 1) * Math.PI / 2);
        const A = V(xa, roofY(za) + wa, za), B = V(xb, roofY(za) + wb, za), C = V(xb, roofY(zb) + wb, zb), Dd = V(xa, roofY(zb) + wa, zb);
        ms.quad('corrugated', A, B, C, Dd, [0, xa], [0, xb], [za - zb, xb], [za - zb, xa]);
        ms.quad('corrugated', B, A, Dd, C, [0, xb], [0, xa], [za - zb, xa], [za - zb, xb]);
      }
      cols.box(0, (ya + yb) / 2, (za + zb) / 2, hw + 0.3, 0.05, (za - zb) / 2);
    }
    // ---- a back wall and a side wall of grey slab boards (the weather side); the other side open to the path
    for (let i = 0; i < 6; i++) board(ms, 'board_grey', rnd, 0, gh(0, -hd) * 0.3 + 0.13 + i * 0.28, -hd - 0.02, W + 0.08, 0.26, 0.03, 0, { grain: 'x' });
    cols.box(0, 0.9, -hd - 0.02, hw, 0.9, 0.05);
    for (let i = 0; i < 6; i++) board(ms, 'board_grey', rnd, hw + 0.02, 0.13 + i * 0.28, -0.25, 0.03, 0.26, D - 0.55, 0, { grain: 'z' });
    cols.box(hw + 0.02, 0.85, -0.25, 0.05, 0.85, (D - 0.55) / 2);
    // ---- a pallet under the generator, a shelf on the back wall with a can of oil and rags
    const GX = -0.35, GZ = -0.12;
    for (let i = 0; i < 5; i++) board(ms, 'board_warm', rnd, GX, 0.105, GZ - 0.4 + i * 0.2, 1.05, 0.022, 0.13, 0, { grain: 'x' });
    for (const z of [GZ - 0.4, GZ, GZ + 0.4]) board(ms, 'board_dark', rnd, GX, 0.05, z, 1.05, 0.09, 0.08, 0, { grain: 'x' });
    cols.box(GX, 0.06, GZ, 0.53, 0.06, 0.48);
    board(ms, 'board_dark', rnd, 0.55, 1.25, -hd + 0.14, 1.1, 0.03, 0.24, 0, { grain: 'x' });
    for (const x of [0.1, 1.0]) board(ms, 'board_dark', rnd, x, 1.17, -hd + 0.09, 0.04, 0.14, 0.12, 0, { grain: 'y' });
    // ---- the cable: out under the side wall, over the ground to the cabin's wall
    defineMat('gen_cable', new THREE.MeshStandardMaterial({ name: 'gen_cable', color: 0x161616, roughness: 0.55 }));
    defineMat('gen_bulb', (this.bulb = new THREE.MeshStandardMaterial({ name: 'gen_bulb', color: 0xfff0d0, emissive: 0xffc070, emissiveIntensity: 0.02, roughness: 0.3 })));
    {
      const cab = SPOTS.cabin, cr = cab.rot ?? 0;
      const toW = (lx: number, lz: number) => new THREE.Vector3(cab.x + Math.cos(cr) * lx + Math.sin(cr) * lz, 0, cab.z - Math.sin(cr) * lx + Math.cos(cr) * lz);
      group.updateMatrixWorld(true);
      const end = toW(2.8, -1.6);
      const pts: THREE.Vector3[] = [];
      const inv = new THREE.Matrix4().copy(group.matrixWorld).invert();
      pts.push(new THREE.Vector3(GX + 0.4, 0.22, GZ - 0.1));
      pts.push(new THREE.Vector3(GX + 0.6, 0.02, -hd + 0.15));
      const out = new THREE.Vector3(hw + 0.4, 0, -hd + 0.2).applyMatrix4(group.matrixWorld);
      const n = Math.ceil(Math.hypot(end.x - out.x, end.z - out.z) / 1.2);
      for (let i = 0; i <= n; i++) {
        const t = i / n;
        const x = out.x + (end.x - out.x) * t + Math.sin(t * 9.1) * 0.35 * Math.sin(t * Math.PI);
        const z = out.z + (end.z - out.z) * t + Math.cos(t * 7.3) * 0.35 * Math.sin(t * Math.PI);
        const p = new THREE.Vector3(x, heightAt(x, z) + 0.025, z).applyMatrix4(inv);
        if (i === 0) pts.push(new THREE.Vector3(hw - 0.1, -0.03, -hd + 0.2));
        pts.push(p);
      }
      // up the cabin wall to a junction box
      const top = new THREE.Vector3(end.x, heightAt(end.x, end.z) + 0.75, end.z).applyMatrix4(inv);
      pts.push(top);
      tube(ms, 'gen_cable', pts, 0.014, 5, { smooth: true, samples: pts.length * 3 });
    }
    // ---- the caged bulb under the front plate (burns only while the engine runs)
    const bulbPos = V(0.35, HF - 0.2, hd - 0.1);
    {
      const bms = ms;
      bms.pushT(bulbPos.x, bulbPos.y, bulbPos.z);
      bms.geom('gen_bulb', new THREE.SphereGeometry(0.045, 10, 8));
      bms.geom('iron', new THREE.CylinderGeometry(0.03, 0.03, 0.1, 8), new THREE.Matrix4().makeTranslation(0, 0.1, 0));
      for (let k = 0; k < 4; k++) bms.geom('iron', new THREE.TorusGeometry(0.06, 0.004, 4, 12), new THREE.Matrix4().makeRotationY(k * Math.PI / 4).multiply(new THREE.Matrix4().makeRotationX(Math.PI / 2 * 0)).multiply(new THREE.Matrix4().makeRotationY(Math.PI / 2)));
      bms.pop();
    }
    group.add(ms.build({ name: 'shed_mesh' }));
    const lamp = new THREE.PointLight(0xffc98a, 0, 7, 1.6);
    lamp.name = 'gen_shed_lamp';
    lamp.position.copy(bulbPos).add(V(0, -0.08, 0));
    group.add(lamp);
    this.lamp = lamp;
    // anchors: the footpath (terrain wear) and the camera
    const anchors: Record<string, THREE.Object3D> = {};
    anchors.gen_shed = anchor(group, 'gen_shed', 0, 0, hd + 1.4);
    anchors.generator = anchor(group, 'generator', GX, 0.12, GZ);
    // ---- the generator
    try {
      const m = await loadProp('portable_generator');
      m.position.set(GX, 0.118, GZ);
      m.rotation.y = 0;
      group.add(m);
      this.engine = m; this.engineY = m.position.y;
      group.updateMatrixWorld(true);
      this.pos.set(GX, 0.4, GZ).applyMatrix4(group.matrixWorld);
      this.exhaust.set(GX + 0.3, 0.5, GZ - 0.05).applyMatrix4(group.matrixWorld);
      // the choke lever and the fuel gauge (small additions on the engine's front)
      const lever = new THREE.Group();
      lever.position.set(GX - 0.12, 0.47, GZ + 0.26);
      const knob = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.05, 0.01), new THREE.MeshStandardMaterial({ name: 'choke_lever', color: 0xb02818, roughness: 0.5 }));
      knob.position.y = 0.022; lever.add(knob);
      group.add(lever); this.chokeLever = lever;
      const dial = new THREE.Mesh(new THREE.CircleGeometry(0.022, 12), new THREE.MeshStandardMaterial({ name: 'gauge_face', color: 0xe8e2cf, roughness: 0.6 }));
      dial.position.set(GX + 0.05, 0.585, GZ); dial.rotation.x = -Math.PI / 2;
      group.add(dial);
      const needle = new THREE.Group(); needle.position.set(0, 0, 0.001); dial.add(needle);
      const nd = new THREE.Mesh(new THREE.PlaneGeometry(0.003, 0.018), new THREE.MeshBasicMaterial({ color: 0x8a1010 }));
      nd.position.y = 0.008; needle.add(nd);
      this.gauge = needle;
      registerInteractable(m, {
        kind: 'custom', reach: 2.2,
        // (short: the prompt slip folds anything longer to one line; the tank shows on the dial and when you pour)
        label: () => (this.running ? 'Stop the engine' : this.pullCool > 0 || this.pullT >= 0 ? '' : 'Pull the cord (hold)'),
        use: () => {
          if (this.running) { this.g.sound('flashlight_click', this.pos, 0.8, 0.6); this.stop('stopped'); return; }
          if (this.pullT < 0 && this.pullCool <= 0) this.pullT = 0;
        },
        altLabel: () => (this.choke ? 'Choke off' : 'Choke on'),
        alt: () => this.setChoke(!this.choke),
      });
    } catch (e) { console.warn('[generator] model', e); }
    // ---- the jerrycan
    try {
      const c = await loadProp('metal_jerrycan');
      c.position.set(GX + 0.85, 0, GZ - 0.35);
      c.rotation.y = 0.35;
      group.add(c);
      const cp = new THREE.Vector3(GX + 0.85, 0.25, GZ - 0.35).applyMatrix4(group.matrixWorld);
      registerInteractable(c, {
        kind: 'custom', reach: 2.2,
        label: () => (this.can <= 0.01 ? 'Jerrycan (empty)' : this.fuel > 0.97 ? 'Jerrycan (tank\'s full)' : 'Fill the tank'),
        use: () => {
          if (has('fuel_can')) audio.play('fuel_can', { pos: cp, vol: 0.8 });
          if (this.can <= 0.01) { think('Empty. It sloshes with nothing.', 2); return; }
          if (this.fuel > 0.97) { think('The tank\'s full.', 1.8); return; }
          if (this.running) { think('Not with it running. Not on a hot engine.', 2.4); return; }
          this.pouring = 4;
          if (has('fuel_pour')) audio.play('fuel_pour', { pos: this.pos, vol: 0.8, delay: 0.4 });
        },
      });
    } catch (e) { console.warn('[generator] can', e); }
    this.place = {
      group, colliders: cols.toWorld(s.x, floorY, s.z, s.rot), anchors, lights: [lamp],
      update: (dt) => this.update(dt), interior: [],
    };
    g.addPlace(this.place);
  }
}
