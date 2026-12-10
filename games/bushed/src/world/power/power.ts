// r13-night: Pépère's cabin on the wire. One line comes in from the road; a steel breaker panel inside by the door
// (a main and four circuits, his pencilled labels on masking tape) feeds the lamps (the wall switch by the door), the
// kitchen (the electric kettle on the counter), the fridge in the corner and his valve radio. The wood stove needs no
// power. When the line dies the lamps stutter, brown out amber, the fridge's hum sinks and stops, and the room goes
// quiet; the generator in the shed (generator.ts) can carry the cabin instead, an automatic transfer switch picks it.
//
//   power.cut('storm')       the line dies (a flicker, a brown-out, the dying hum, then dark and silence)
//   power.cut('breaker')     the main trips at the panel (it has to be reset there)
//   power.restore()          the line is back
//   power.setSwitch(id, on)  a breaker or the wall switch ('wall'), as if flipped by hand
import * as THREE from 'three';
import type { Game } from '../../game/game';
import type { Power, PowerSource, SwitchId } from './api';
import { SWITCH_IDS } from './api';
import { registerInteractable } from '../../game/interact';
import { physics, RAPIER, GROUP, groups } from '../../physics/physics';
import { audio, type Voice } from '../../audio/audio';
import { SOUNDS } from '../../audio/bank';
import { puffs } from '../../gfx/particles';
import { storeModel } from '../../places/store/models';
import { floatText } from '../../ui/float';
import { CABIN } from '../../places/cabinplan';
import { typeText, onFaces } from '../../ui/typeset';

const has = (id: string) => !!SOUNDS[id];
const think = (t: string, s = 3): void => floatText.say(`<i>${t}</i>`, { dur: s, priority: 2 });
type Key = [number, number];

/** where things stand in the cabin (cabin-local metres: +Z the door wall, y from grade) */
export const FIX = {
  panel: { x: -CABIN.W / 2 + CABIN.R + 0.005, y: CABIN.FLOOR + 1.42, z: 0.86, ry: Math.PI / 2 },
  wall: { x: -0.475, y: CABIN.FLOOR + 1.04, z: CABIN.D / 2 - CABIN.R - 0.004, ry: Math.PI },
  fridge: { x: -CABIN.W / 2 + CABIN.R + 0.34, y: CABIN.FLOOR, z: CABIN.D / 2 - CABIN.R - 0.36, ry: Math.PI / 2, s: 0.88 },
  kettle: { x: 2.2, y: 1.36, z: 0.98, ry: -Math.PI / 2 },
};

export class PowerGrid implements Power {
  on = true;
  source: PowerSource = 'grid';
  /** the line from the road */
  grid = true;
  /** the generator's output (set by generator.ts each frame): 0 stopped .. ~1 running, wobbling with its rpm */
  gen = 0;
  readonly sw: Record<string, boolean> = { main: true, lights: true, kitchen: true, fridge: true, radio: true, wall: true };
  /** the voltage in the cabin this frame 0..1 (flicker and brown-out included) */
  level = 1;
  private seq: { t: number; keys: Key[]; then: number } | null = null;
  private flickT = 0;
  private changeFns: ((on: boolean) => void)[] = [];
  private switchFns: ((id: string, on: boolean) => void)[] = [];
  breaker: THREE.Object3D | null = null;
  /** the breaker panel's door (the levers only work with it open) */
  readonly panelDoor = { open: false, a: 0 };
  private toggles = new Map<string, THREE.Object3D>();
  private wallNub: THREE.Object3D | null = null;
  private hum: Voice | null = null;
  private mains: Voice | null = null;
  private fridgePos = new THREE.Vector3();
  private kettle: { obj: THREE.Object3D; pos: THREE.Vector3; t: number; on: boolean; voice: Voice | null } | null = null;
  private radio: { it: { use(c: unknown): void; label(c: unknown): string }; wasOn: boolean } | null = null;
  private lastLive = new Map<string, boolean>();
  private cutReason = '';

  constructor(private g: Game) {}

  // ------------------------------------------------------------------ the API
  onChange(fn: (on: boolean) => void): void { this.changeFns.push(fn); }
  onSwitch(fn: (id: string, on: boolean) => void): void { this.switchFns.push(fn); }
  switchOn(id: SwitchId | string): boolean { return !!this.sw[id]; }

  cut(reason = 'storm'): void {
    this.cutReason = reason;
    if (reason === 'breaker') { this.setSwitch('main', false, true); return; }
    if (!this.grid) return;
    this.grid = false;
    if (this.gen > 0.05) { this.flicker(0.8); return; }
    this.dying();
  }

  restore(): void {
    if (this.grid && this.sw.main) return;
    this.grid = true;
    if (!this.sw.main && this.cutReason === 'breaker') this.setSwitch('main', true, true);
    this.cutReason = '';
    this.comingOn();
  }

  flicker(sec = 1.2): void { this.flickT = Math.max(this.flickT, sec); }

  setSwitch(id: string, on: boolean, quiet = false): void {
    if (id === 'wall' && !this.wallManual) this.sw.wall = this.autoLamps() > 0.5;
    if (!(id in this.sw) || this.sw[id] === on) { if (id === 'wall') this.wallManual = true; return; }
    const wasLive = this.supply() > 0 && this.sw.main;
    this.sw[id] = on;
    if (id === 'wall') this.wallManual = true;
    const at = id === 'wall' ? this.wallNub?.getWorldPosition(new THREE.Vector3()) : this.toggles.get(id)?.getWorldPosition(new THREE.Vector3());
    { void quiet;
      if (id === 'wall') { if (has('light_switch')) audio.play('light_switch', { pos: at, vol: 0.8 }); else this.g.sound('flashlight_click', at, 0.7, 0.8); }
      else if (has('breaker_switch')) audio.play('breaker_switch', { pos: at, vol: id === 'main' ? 1 : 0.7, rate: id === 'main' ? 0.85 : 1 });
      else this.g.sound('flashlight_click', at, 0.9, 0.6);
    }
    // the main going off takes everything with it (a brown-out would be wrong: it's a clean break)
    if (id === 'main' && !on && wasLive) this.seq = { t: 0, keys: [[0, 1], [0.04, 0.3], [0.08, 0]], then: 0 };
    if (id === 'main' && on && this.supply() > 0) this.comingOn();
    for (const f of this.switchFns) f(id, on);
  }

  /** a circuit has power (main and its breaker on, the cabin supplied; a flicker's dips don't count) */
  live(c: SwitchId | 'lights'): boolean { return this.sw.main && this.sw[c] && this.held > 0.04; }
  /** the voltage as the motors and valves feel it (follows the level, rides over the flicker's dips) */
  held = 1;

  /** the cabin's lamp level this frame (cabin.ts reads it through group.userData.lampPower) */
  lamps(): number {
    if (!this.sw.main || !this.sw.lights) return 0;
    if (this.wallManual) return this.sw.wall ? this.level : 0;
    return this.level * this.autoLamps();
  }
  /** until somebody touches the wall switch, Pépère's habit: lit from dusk to dawn */
  wallManual = false;
  private autoLamps(): number {
    const h = this.g.hour;
    return Math.max(0, Math.min(1, h > 19.2 || h < 5.6 ? 1 : h > 18.2 ? h - 18.2 : h < 6.6 ? 6.6 - h : 0));
  }

  private supply(): number { return this.grid ? 1 : this.gen; }

  // ------------------------------------------------------------------ sequences
  private dying(): void {
    // a stutter, an amber brown-out with the hum sinking, a last flare, dark
    const k: Key[] = [[0, 1], [0.05, 0.12], [0.11, 1], [0.17, 0], [0.24, 0.85], [0.33, 0.2], [0.42, 0.7], [0.55, 0.38], [0.8, 0.3], [1.1, 0.36], [1.35, 0.24], [1.6, 0.3], [1.85, 0.16], [2.0, 0.42], [2.08, 0.05], [2.3, 0]];
    this.seq = { t: 0, keys: k, then: 0 };
    if (has('bulb_flicker')) audio.play('bulb_flicker', { pos: this.lampPos(), vol: 0.7 });
  }

  private comingOn(): void {
    const k: Key[] = [[0, 0], [0.08, 0.7], [0.13, 0], [0.35, 0.5], [0.4, 0.1], [0.55, 0.9], [0.62, 0.6], [0.8, 1]];
    this.seq = { t: 0, keys: k, then: 1 };
    if (has('bulb_flicker')) audio.play('bulb_flicker', { pos: this.lampPos(), vol: 0.5, rate: 1.1 });
  }

  private lampPos(): THREE.Vector3 { return this.g.cabin?.group.localToWorld(new THREE.Vector3(-2.07, 2.4, -0.5)) ?? this.g.camera.position.clone(); }

  private prevSup = 1;
  private t = 0;

  update(dt: number): void {
    this.t += dt;
    const sup = this.supply();
    // the supply itself changing (the generator catching or dying, the transfer switch): a stutter either way
    if (!this.seq && this.sw.main) {
      if (this.prevSup < 0.05 && sup > 0.3) this.comingOn();
      else if (this.prevSup > 0.3 && sup < 0.05) this.dying();
    }
    this.prevSup = sup;
    if (!this.wallManual) this.sw.wall = this.autoLamps() > 0.5;
    let lv: number;
    if (this.seq) {
      const s = this.seq, k = s.keys;
      s.t += dt;
      if (s.t >= k[k.length - 1][0]) { this.seq = null; lv = sup; }
      else {
        let j = 0;
        while (j < k.length - 2 && k[j + 1][0] <= s.t) j++;
        const u = (s.t - k[j][0]) / Math.max(1e-4, k[j + 1][0] - k[j][0]);
        lv = k[j][1] + (k[j + 1][1] - k[j][1]) * u;
        if (s.then > 0) lv *= sup;
        lv *= 0.9 + 0.1 * Math.sin(s.t * 90);
      }
    } else lv = sup;
    if (!this.sw.main) lv = 0;
    // random flicker (a gust on the line, the generator surging)
    this.flickT = Math.max(0, this.flickT - dt);
    if (this.flickT > 0 && lv > 0) { const n = Math.sin(this.t * 47) * Math.sin(this.t * 13 + 2); lv *= n > 0.3 ? 1 : n > -0.5 ? 0.55 : 0.12; }
    // the generator's lights breathe with its rpm
    if (!this.grid && this.gen > 0.05) lv *= 0.94 + 0.06 * Math.sin(this.t * 9.1) * Math.sin(this.t * 2.3);
    this.level = lv;
    this.held += (lv - this.held) * Math.min(1, dt * (lv > this.held ? 12 : 5));
    // on / source: the cabin has power (the main on and something feeding it); flicker doesn't count
    const on = this.sw.main && sup > 0.05;
    this.source = sup <= 0.05 ? 'none' : this.grid ? 'grid' : 'generator';
    if (on !== this.on) { this.on = on; for (const f of this.changeFns) f(on); }
    this.appliances(dt);
  }

  /** after the game's own ambience calls: with the power off the room tone drops away (the silence) */
  late(_dt: number): void {
    const g = this.g;
    const inCabin = g.indoors && !!g.cabin && g.player.pos.distanceTo(g.cabin.group.position) < 8;
    if (inCabin) audio.ambience('cabin', this.level > 0.05 && this.sw.main ? 1 : 0.28);
  }

  // ------------------------------------------------------------------ what runs on it
  private appliances(dt: number): void {
    const g = this.g;
    const lv = this.held;
    // the fridge hum (its pitch and level follow the voltage: a brown-out sinks it; then nothing)
    const fridge = this.live('fridge');
    if (has('fridge_hum')) {
      if (fridge && !this.hum) this.hum = audio.play('fridge_hum', { pos: this.fridgePos, loop: true, vol: 0.0001, fadeIn: 0.8 });
      if (this.hum) {
        this.hum.setRate(0.55 + 0.45 * Math.min(1, lv), 0.08);
        this.hum.setVol(fridge ? 0.85 * Math.min(1, lv * 1.4) : 0, 0.12);
        if (!fridge) { this.hum.stop(0.35); this.hum = null; }
      }
    }
    // a faint mains buzz in the room while the lamps are on
    const lampsOn = this.live('lights') && (this.wallManual ? this.sw.wall : this.autoLamps() > 0.05);
    if (has('power_hum')) {
      if (lampsOn && !this.mains) this.mains = audio.play('power_hum', { pos: this.lampPos(), loop: true, vol: 0.0001, fadeIn: 0.5 });
      if (this.mains) {
        this.mains.setRate(0.6 + 0.4 * Math.min(1, lv), 0.08);
        this.mains.setVol(lampsOn ? 0.4 * Math.min(1, lv) : 0, 0.1);
        if (!lampsOn) { this.mains.stop(0.3); this.mains = null; }
      }
    }
    // the kettle
    const k = this.kettle;
    if (k && k.on) {
      if (!this.live('kitchen')) { this.kettleOff(false); }
      else {
        k.t += dt;
        const boil = Math.min(1, k.t / 28);
        if (Math.random() < dt * (1 + 10 * boil * boil)) puffs.emit(k.pos.clone().add(new THREE.Vector3(0.1, 0.27, 0)), new THREE.Vector3(0.05, 0.25 + 0.3 * boil, 0), { size: 0.025, grow: 2.6, life: 1.6, color: new THREE.Color(0.92, 0.92, 0.92), alpha: 0.06 + 0.16 * boil, rise: 0.25 });
        if (k.t > 30) this.kettleOff(true);
      }
    }
    // the radio: dies with the power, comes back with it if it was left on
    const r = this.radio;
    if (r) {
      const live = this.live('radio');
      const was = this.lastLive.get('radio');
      if (was && !live) { r.wasOn = r.it.label({}).startsWith('Turn off'); if (r.wasOn) r.it.use({ game: g, held: '', point: new THREE.Vector3() }); }
      if (was === false && live && r.wasOn) { r.wasOn = false; r.it.use({ game: g, held: '', point: new THREE.Vector3() }); }
      this.lastLive.set('radio', live);
    }
  }

  private kettleOff(boiled: boolean): void {
    const k = this.kettle!;
    k.on = false;
    k.voice?.stop(boiled ? 0.4 : 0.15); k.voice = null;
    this.g.sound('flashlight_click', k.pos, 0.6, 0.7);
    if (boiled) { think('The kettle clicks off. Tea, then.', 2.5); this.g.flags.add('kettle_boiled'); this.g.events.emit('kettle', { boiled: true }); }
    else if (k.t > 1) think('The kettle ticks as it cools. No power.', 2.5);
  }

  /** the radio (stories/index.ts puts Ray's set on the desk): it needs the radio circuit */
  hookRadio(obj: THREE.Object3D): void {
    const it = obj.userData.__interact as { use(c: unknown): void; label(c: unknown): string; enabled?: () => boolean } | undefined;
    if (!it || obj.userData.r13power) return;
    obj.userData.r13power = true;
    const use0 = it.use.bind(it), label0 = it.label.bind(it);
    const wrapped = { use: use0, label: label0 };
    it.use = (c: unknown) => {
      if (!this.live('radio') && !label0(c).startsWith('Turn off')) { this.g.sound('flashlight_click', undefined, 0.5, 0.7); think('Click. Nothing. No power to it.', 2.5); return; }
      use0(c);
    };
    this.radio = { it: wrapped, wasOn: false };
    this.lastLive.set('radio', this.live('radio'));
  }

  // ------------------------------------------------------------------ building the fixtures
  async build(): Promise<void> {
    const g = this.g, cabin = g.cabin;
    if (!cabin) return;
    const root = cabin.group;
    root.userData.lampPower = () => this.lamps();
    this.breaker = this.buildPanel(root);
    this.buildWallSwitch(root);
    root.updateMatrixWorld(true);
    // the fridge in the front corner by the door (the old store fridge, a little smaller: a cabin model)
    const F = FIX.fridge;
    this.fridgePos.copy(root.localToWorld(new THREE.Vector3(F.x, F.y + 0.6, F.z)));
    try {
      const m = await storeModel('old_fridge');
      m.scale.setScalar(F.s);
      m.position.set(F.x, F.y, F.z); m.rotation.y = F.ry;
      m.name = 'cabin_fridge';
      root.add(m);
      registerInteractable(m, {
        kind: 'custom', reach: 2.4,
        label: () => (this.live('fridge') ? 'Fridge (humming)' : 'Fridge (silent)'),
        use: () => {
          if (has('fridge_door')) audio.play('fridge_door', { pos: this.fridgePos, vol: 0.8 });
          think(this.live('fridge') ? 'Beer, butter, a jar of his pickled beets. Cold.' : 'Still cool inside. Keep it shut, it won\'t last.', 3);
        },
      });
      this.staticBox(root, F.x, F.y + 1.62 * F.s / 2, F.z, 0.381 * F.s, 0.81 * F.s, 0.376 * F.s, F.ry);
    } catch (e) { console.warn('[power] fridge', e); }
    // the electric kettle on the counter under the side window
    const K = FIX.kettle;
    try {
      const m = await storeModel('vintage_electric_kettle');
      m.position.set(K.x, K.y, K.z); m.rotation.y = K.ry;
      m.name = 'cabin_kettle';
      root.add(m);
      const pos = root.localToWorld(new THREE.Vector3(K.x, K.y, K.z));
      this.kettle = { obj: m, pos, t: 0, on: false, voice: null };
      registerInteractable(m, {
        kind: 'switch', reach: 2.2,
        label: () => (this.kettle!.on ? 'Kettle (heating)' : 'Boil the kettle'),
        use: () => {
          const k = this.kettle!;
          if (k.on) { this.kettleOff(false); return; }
          this.g.sound('flashlight_click', pos, 0.7, 0.9);
          if (!this.live('kitchen')) { think(this.on && this.sw.main ? 'Nothing. The kitchen breaker\'s off.' : 'Nothing. No power.', 2.5); return; }
          k.on = true; k.t = 0;
          if (has('kettle_boil')) k.voice = audio.play('kettle_boil', { pos, vol: 0.9 });
        },
      });
    } catch (e) { console.warn('[power] kettle', e); }
  }

  private staticBox(root: THREE.Object3D, x: number, y: number, z: number, hx: number, hy: number, hz: number, ry: number): void {
    const make = () => {
      if (!physics.world) { setTimeout(make, 500); return; }
      const p = root.localToWorld(new THREE.Vector3(x, y, z));
      const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), ry).premultiply(root.getWorldQuaternion(new THREE.Quaternion()));
      const body = physics.world.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(p.x, p.y, p.z).setRotation({ x: q.x, y: q.y, z: q.z, w: q.w }));
      physics.world.createCollider(RAPIER.ColliderDesc.cuboid(hx, hy, hz).setCollisionGroups(groups(GROUP.STATIC, 0xffff)).setFriction(0.8), body);
    };
    make();
  }

  /** the breaker panel: a grey steel box, a door on a hinge, the main and four breakers with tape labels */
  private buildPanel(root: THREE.Object3D): THREE.Object3D {
    const P = FIX.panel;
    const grp = new THREE.Group();
    grp.name = 'breaker_panel';
    grp.position.set(P.x, P.y, P.z); grp.rotation.y = P.ry;
    root.add(grp);
    const steel = new THREE.MeshStandardMaterial({ name: 'panel_steel', color: 0x7d8286, roughness: 0.55, metalness: 0.55, map: scuffTex() });
    const dark = new THREE.MeshStandardMaterial({ name: 'panel_inside', color: 0x2c2f31, roughness: 0.7, metalness: 0.3 });
    const black = new THREE.MeshStandardMaterial({ name: 'breaker_black', color: 0x141414, roughness: 0.45, metalness: 0.0 });
    const W = 0.34, H = 0.5, D = 0.09, T = 0.008;
    const box = (w: number, h: number, d: number, m: THREE.Material, x: number, y: number, z: number) => {
      const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.castShadow = true; b.receiveShadow = true; grp.add(b); return b;
    };
    // the can: back, sides, top, bottom (open front)
    box(W, H, T, dark, 0, 0, T / 2);
    box(T, H, D, steel, -W / 2 + T / 2, 0, D / 2); box(T, H, D, steel, W / 2 - T / 2, 0, D / 2);
    box(W, T, D, steel, 0, H / 2 - T / 2, D / 2); box(W, T, D, steel, 0, -H / 2 + T / 2, D / 2);
    // conduit up to the ceiling
    const pipe = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 1.1, 8), steel);
    pipe.position.set(0.1, H / 2 + 0.55, 0.03); grp.add(pipe);
    // the breakers
    const rows: [SwitchId, string, number][] = [['main', 'PRINCIPAL', 0.15], ['lights', 'LUMIÈRES', 0.04], ['kitchen', 'CUISINE', -0.04], ['fridge', 'FRIGO', -0.12], ['radio', 'RADIO', -0.2]];
    for (const [id, text, y] of rows) {
      const big = id === 'main';
      box(big ? 0.11 : 0.06, big ? 0.07 : 0.05, 0.03, black, -0.05, y, 0.025);
      const pivot = new THREE.Group();
      pivot.position.set(-0.05, y, 0.04);
      const lever = new THREE.Mesh(new THREE.BoxGeometry(big ? 0.07 : 0.022, 0.028, 0.03), black);
      lever.position.set(0, 0.012, 0.012);
      pivot.add(lever);
      grp.add(pivot);
      pivot.rotation.x = this.sw[id] ? -0.55 : 0.55;
      this.toggles.set(id, pivot);
      const tape = new THREE.Mesh(new THREE.PlaneGeometry(0.11, 0.024), new THREE.MeshStandardMaterial({ name: 'tape_label', map: tapeTex(text), roughness: 0.9 }));
      tape.position.set(0.06, y, 0.031);
      grp.add(tape);
      const hit = new THREE.Mesh(new THREE.BoxGeometry(0.2, big ? 0.075 : 0.07, 0.05), new THREE.MeshBasicMaterial({ visible: false }));
      hit.position.set(0.0, y, 0.05);
      hit.name = `breaker_${id}`;
      grp.add(hit);
      registerInteractable(hit, {
        kind: 'switch', reach: 2,
        enabled: () => door.open,
        label: () => `${text.charAt(0)}${text.slice(1).toLowerCase()}: ${this.sw[id] ? 'on' : 'off'}`,
        use: () => this.setSwitch(id, !this.sw[id]),
      });
    }
    // the door (hinged on the left), with a little latch
    const hinge = new THREE.Group();
    hinge.position.set(-W / 2, 0, D + 0.004);
    grp.add(hinge);
    const leaf = new THREE.Mesh(new THREE.BoxGeometry(W, H, 0.008), steel);
    leaf.position.set(W / 2, 0, 0); leaf.castShadow = true; leaf.receiveShadow = true;
    hinge.add(leaf);
    const latch = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.05, 0.012), black);
    latch.position.set(W - 0.03, 0, 0.008); hinge.add(latch);
    const label = new THREE.Mesh(new THREE.PlaneGeometry(0.09, 0.03), new THREE.MeshStandardMaterial({ name: 'tape_label', map: tapeTex('DANGER 120V'), roughness: 0.9 }));
    label.position.set(W / 2, 0.15, 0.0045); hinge.add(label);
    const door = this.panelDoor;
    registerInteractable(leaf, {
      kind: 'door', reach: 2,
      label: () => (door.open ? 'Close the panel' : 'Breaker panel'),
      use: () => {
        door.open = !door.open;
        if (has('panel_door')) audio.play('panel_door', { pos: grp.getWorldPosition(new THREE.Vector3()), vol: 0.7, rate: door.open ? 1 : 1.15 });
        else this.g.sound('drawer_open', grp.getWorldPosition(new THREE.Vector3()), 0.6, 1.4);
      },
    });
    // animate the door and the levers
    this.g.updaters.push((dt) => {
      const t = door.open ? -1.95 : 0;
      door.a += (t - door.a) * Math.min(1, dt * 10);
      hinge.rotation.y = door.a;
      for (const [id, pv] of this.toggles) { const want = this.sw[id] ? -0.55 : 0.55; pv.rotation.x += (want - pv.rotation.x) * Math.min(1, dt * 25); }
      if (this.wallNub) { const want = this.sw.wall ? -0.45 : 0.45; this.wallNub.rotation.x += (want - this.wallNub.rotation.x) * Math.min(1, dt * 25); }
    });
    grp.userData.door = door;
    return grp;
  }

  /** the light switch by the door: a cream plate with a toggle */
  private buildWallSwitch(root: THREE.Object3D): void {
    const S = FIX.wall;
    const grp = new THREE.Group();
    grp.name = 'light_switch';
    grp.position.set(S.x, S.y, S.z); grp.rotation.y = S.ry;
    root.add(grp);
    const cream = new THREE.MeshStandardMaterial({ name: 'switch_plate', color: 0xd8ccb0, roughness: 0.5 });
    const plate = new THREE.Mesh(new THREE.BoxGeometry(0.075, 0.12, 0.008), cream);
    plate.position.z = 0.004; grp.add(plate);
    const pv = new THREE.Group(); pv.position.set(0, 0, 0.009); grp.add(pv);
    const nub = new THREE.Mesh(new THREE.BoxGeometry(0.014, 0.032, 0.016), cream);
    nub.position.set(0, 0.008, 0.007); pv.add(nub);
    pv.rotation.x = this.sw.wall ? -0.45 : 0.45;
    this.wallNub = pv;
    const hit = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.2, 0.06), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.z = 0.03; hit.name = 'light_switch_hit'; grp.add(hit);
    registerInteractable(hit, {
      kind: 'switch', reach: 2.2,
      label: () => (this.sw.wall ? 'Lights off' : 'Lights on'),
      use: () => {
        this.setSwitch('wall', !this.sw.wall);
        if (this.sw.wall && this.lamps() <= 0.05) think(this.sw.main ? 'Click. Nothing.' : 'Click. Nothing. The panel\'s off.', 2.2);
      },
    });
  }
}

void SWITCH_IDS;

/** a small painted steel texture: a few scuffs and rust spots, chunky texels */
function scuffTex(): THREE.Texture {
  const c = document.createElement('canvas'); c.width = c.height = 32;
  const x = c.getContext('2d')!;
  x.fillStyle = '#9aa0a3'; x.fillRect(0, 0, 32, 32);
  let s = 7;
  const r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 40; i++) { x.fillStyle = r() < 0.5 ? '#8a8f93' : '#a9aeb0'; x.fillRect(Math.floor(r() * 32), Math.floor(r() * 32), 1 + Math.floor(r() * 3), 1); }
  for (let i = 0; i < 5; i++) { x.fillStyle = r() < 0.5 ? '#6e5a48' : '#7c6650'; x.fillRect(Math.floor(r() * 32), Math.floor(r() * 32), 1, 1); }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
  return t;
}

/** masking tape with his pencilled label (the shared 'hand' face from src/ui/typeset.ts, drawn small and blown up:
 *  pixel handwriting; redrawn once the faces have loaded) */
function tapeTex(text: string): THREE.Texture {
  const c = document.createElement('canvas'); c.width = 96; c.height = 20;
  const x = c.getContext('2d')!;
  const t = new THREE.CanvasTexture(c);
  const draw = () => {
    x.clearRect(0, 0, 96, 20);
    x.fillStyle = '#d9c89a'; x.fillRect(0, 2, 96, 16);
    x.fillStyle = '#c9b585'; for (let i = 0; i < 96; i += 7) x.fillRect(i, 2, 1, 16);
    typeText(x, text, 4, 10, { face: 'hand', s: 0.9, color: '#2a2520', baseline: 'middle', maxW: 88 });
    t.needsUpdate = true;
  };
  draw();
  onFaces(draw);
  t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
  return t;
}
