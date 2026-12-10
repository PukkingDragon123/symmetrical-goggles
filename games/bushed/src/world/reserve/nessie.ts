// r11-world: the Nessie of Lac des Brumes. Most of the time she is deep. Now and then (more in fog, at dawn and at
// dusk, more when someone is on the water) she rises a stone's throw from you: rings, a swell, a blow; she cruises with
// her neck up, the wake spreading behind her. Watch her too long and she dives. She can be photographed with the phone
// (userData.cryptid) and tasted by the Book of Cryptids (game.cryptids), which learns her rules from what you see her do.
// r12-nessie: remade properly (tools/blender/reserve/nessie.py + nessie_sculpt.py): a sculpted long-necked lake reptile,
// ~12 k tris, 2k PBR skin (wet mottled hide, algae, barnacles, scars; normal + roughness so she glistens), lidded eyes and
// needle teeth, a 22-bone rig and four clips (swim, surface, look, dive) played by an AnimationMixer. On top of the
// clips: her head turns to whoever is watching (the neck shares the turn), water streams off her as she rises and drips
// from her chin, a splash when she goes down, wake rings along the neck and the back.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone as skinClone } from 'three/addons/utils/SkeletonUtils.js';
import { SPOTS, WORLD, heightAt } from '../layout';
import { audio } from '../../audio/audio';
import { hud } from '../../ui/hud';
import { registerPortraitModel } from '../../ui/bookofcryptids/portrait';
import { TASTE_RANGE } from '../../ui/bookofcryptids';
import type { Rings } from './lake';

type G = any;
type State = 'deep' | 'rise' | 'cruise' | 'dive';
type Clip = 'swim' | 'surface' | 'look' | 'dive';
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
const UP = new THREE.Vector3(0, 1, 0);
// r12-nessie: her size in the game (the model is built at 11 m nose to tail) and how high the waterline sits on her
const SCALE = 0.9, WATERLINE = 0.12;
const RISE_T = 3.5, DIVE_T = 3.2;

interface Loaded { scene: THREE.Object3D; clips: THREE.AnimationClip[] }
let modelP: Promise<Loaded> | null = null;
function loadModel(): Promise<Loaded> {
  modelP ??= new GLTFLoader().loadAsync('assets/models/reserve/nessie.glb').then((g) => {
    g.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false;
      const mats = (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[];
      for (const mat of mats) {
        // r12-nessie: the baked roughness map does the wet sheen; just let the sky reflect in it
        mat.envMapIntensity = 1.0;
        for (const t of [mat.map, mat.normalMap, mat.roughnessMap]) if (t) t.anisotropy = 8;
        if (mat.map) mat.map.colorSpace = THREE.SRGBColorSpace;
        if (mat.name === 'nessie_eye') { mat.roughness = 0.08; mat.envMapIntensity = 1.4; }
      }
    });
    return { scene: g.scene, clips: g.animations };
  });
  return modelP;
}

/** r12-nessie: water drops shed by her neck and head (a small pool of points falling into the lake) */
class Drips {
  readonly points: THREE.Points;
  private pos: Float32Array;
  private vel: Float32Array;
  private life: Float32Array;
  private n = 0;
  constructor(private rings: Rings, private max = 220) {
    this.pos = new Float32Array(max * 3); this.vel = new Float32Array(max * 3); this.life = new Float32Array(max);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage));
    geo.setDrawRange(0, 0);
    const mat = new THREE.PointsMaterial({ color: 0xdfe8ea, size: 0.07, sizeAttenuation: true, transparent: true, opacity: 0.75, depthWrite: false });
    this.points = new THREE.Points(geo, mat);
    this.points.frustumCulled = false;
    this.points.name = 'nessie_drips';
  }
  add(p: THREE.Vector3, vx: number, vy: number, vz: number): void {
    if (this.n >= this.max) return;
    const i = this.n++;
    this.pos[i * 3] = p.x; this.pos[i * 3 + 1] = p.y; this.pos[i * 3 + 2] = p.z;
    this.vel[i * 3] = vx; this.vel[i * 3 + 1] = vy; this.vel[i * 3 + 2] = vz;
    this.life[i] = 3;
  }
  update(dt: number): void {
    const P = this.pos, V = this.vel, wy = WORLD.waterY;
    for (let i = 0; i < this.n; i++) {
      V[i * 3 + 1] -= 9.8 * dt;
      P[i * 3] += V[i * 3] * dt; P[i * 3 + 1] += V[i * 3 + 1] * dt; P[i * 3 + 2] += V[i * 3 + 2] * dt;
      this.life[i] -= dt;
      if (P[i * 3 + 1] < wy || this.life[i] <= 0) {
        if (P[i * 3 + 1] < wy && Math.random() < 0.12) this.rings.add(P[i * 3], P[i * 3 + 2], 0.18 + Math.random() * 0.15, 0.9);
        // swap-remove
        const j = --this.n;
        for (let k = 0; k < 3; k++) { P[i * 3 + k] = P[j * 3 + k]; V[i * 3 + k] = V[j * 3 + k]; }
        this.life[i] = this.life[j];
        i--;
      }
    }
    const geo = this.points.geometry;
    geo.setDrawRange(0, this.n);
    (geo.getAttribute('position') as THREE.BufferAttribute).needsUpdate = true;
  }
}

export class Nessie {
  readonly id = 'nessie';
  readonly object = new THREE.Group();
  readonly rules = [
    { id: 'r0', text: 'She lives in Lac des Brumes, deep. Most days nobody sees a thing.' },
    { id: 'r1', text: 'She rises most in fog, and at dawn and dusk. Mist on the water is the time to watch.' },
    { id: 'r2', text: 'Stare at her too long and she dives. Look away now and then and she stays up.' },
    { id: 'r3', text: 'A boat on the water brings her up close. The swell she makes can rock it.' },
    { id: 'r4', text: 'She answers the dock bell, sometimes, from far out. A low moan.' },
  ];
  state: State = 'deep';
  private t = 20 + Math.random() * 30;
  private stare = 0;
  private heading = 0;
  private sink = 6;
  private blowT = 4;
  private wakeT = 0;
  private dripT = 0;
  private lookW = 0;
  private lookYaw = 0;
  private splashed = false;
  private bones: Record<string, THREE.Bone> = {};
  private model: THREE.Object3D | null = null;
  private mixer: THREE.AnimationMixer | null = null;
  private actions = new Map<Clip, THREE.AnimationAction>();
  private drips: Drips;
  private seen = false;
  constructor(private g: G, private rings: Rings, private boat: () => { pos: THREE.Vector3; aboard: boolean; rock(p: THREE.Vector3, k: number): void } | null) {
    this.object.name = 'nessie';
    this.object.userData.cryptid = 'nessie';
    this.object.visible = false;
    g.scene.add(this.object);
    this.drips = new Drips(rings);
    g.scene.add(this.drips.points);
    loadModel().then(({ scene, clips }) => {
      const c = skinClone(scene);
      c.scale.setScalar(SCALE);
      this.object.add(c);
      this.model = c;
      c.traverse((o) => { const b = o as THREE.Bone; if (b.isBone) this.bones[b.name] = b; });
      // r12-nessie: the clips
      this.mixer = new THREE.AnimationMixer(c);
      for (const clip of clips) {
        const a = this.mixer.clipAction(clip);
        const once = clip.name === 'surface' || clip.name === 'dive';
        a.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, Infinity);
        a.clampWhenFinished = once;
        this.actions.set(clip.name as Clip, a);
      }
      // r12-nessie: the model can arrive mid-rise or mid-dive: start the clip of the state she is in, at its place
      const cur: Clip = this.state === 'rise' ? 'surface' : this.state === 'dive' ? 'dive' : 'swim';
      this.play(cur, 0);
      const ca = this.actions.get(cur);
      if (ca && cur !== 'swim') ca.time = Math.max(0, (cur === 'surface' ? RISE_T : DIVE_T) - this.t);
    });
    registerPortraitModel('nessie', () => loadModel().then((m) => skinClone(m.scene)));
    (TASTE_RANGE as Record<string, number>).nessie = 140;
    const list = (g.cryptids ??= []) as unknown[];
    if (Array.isArray(list)) list.push(this);
    g.events?.on?.('photo', (p: { cryptids?: string[] }) => {
      if (!p?.cryptids?.includes('nessie')) return;
      g.journal?.observe?.('nessie', { dist: this.object.position.distanceTo(g.camera.position) });
      g.journal?.learn?.('nessie', 'r0');
      if (!g.flags.has('r11:nessie_photo')) { g.flags.add('r11:nessie_photo'); hud.say('<i>Got her. Blurry, but it\'s her. Megan will want to see this.</i>', 5); }
    });
    g.events?.on?.('reserve:bell', () => { if (this.state === 'deep' && Math.random() < 0.6) { this.t = Math.min(this.t, 8 + Math.random() * 10); setTimeout(() => this.moan(0.7), 2500); g.journal?.learn?.('nessie', 'r4', { silent: false }); } });
  }

  /** r12-nessie: cross-fade to a clip (the once-clips restart from their first frame) */
  private play(name: Clip, fade = 0.5): void {
    const next = this.actions.get(name);
    if (!next) return;
    for (const [n, a] of this.actions) {
      if (n === name) continue;
      if (a.isRunning() && a.getEffectiveWeight() > 0) a.fadeOut(fade);
    }
    next.reset();
    next.setEffectiveTimeScale(1);
    next.setEffectiveWeight(1);
    next.play();
    if (fade > 0) next.fadeIn(fade);
  }

  private moan(v = 1): void {
    const L = SPOTS.brumes;
    audio.play('nessie_moan', { pos: this.state === 'deep' ? _v.set(L.x, WORLD.waterY, L.z) : this.object.position, vol: v });
  }

  /** how inviting the lake is for her right now (fog, dawn, dusk, a boat) */
  private mood(): number {
    const g = this.g, h = g.hour as number;
    const twilight = Math.max(0, 1 - Math.abs(h - 6.5) / 2) + Math.max(0, 1 - Math.abs(h - 19) / 2);
    const night = h > 21 || h < 5 ? 0.4 : 0;
    const fog = g.weather?.fog ?? 0;
    const boat = this.boat()?.aboard ? 1 : 0;
    return 0.35 + twilight + fog * 1.5 + boat * 0.8 + night;
  }

  /** a deep spot 30..80 m from the watcher (or anywhere deep if nobody is near) */
  private pickSpot(): THREE.Vector3 | null {
    const L = SPOTS.brumes, cam = this.g.camera.position as THREE.Vector3;
    const near = Math.hypot(cam.x - L.x, cam.z - L.z) < L.r * 2.2;
    for (let k = 0; k < 40; k++) {
      let x: number, z: number;
      if (near) { const a = Math.random() * Math.PI * 2, r = 30 + Math.random() * 50; x = cam.x + Math.cos(a) * r; z = cam.z + Math.sin(a) * r; }
      else { const a = Math.random() * Math.PI * 2, r = Math.random() * L.r * 0.6; x = L.x + Math.cos(a) * r; z = L.z + Math.sin(a) * r; }
      if (heightAt(x, z) < WORLD.waterY - 5 && heightAt(x + 8, z) < WORLD.waterY - 3 && heightAt(x - 8, z) < WORLD.waterY - 3 && heightAt(x, z + 8) < WORLD.waterY - 3 && heightAt(x, z - 8) < WORLD.waterY - 3) return new THREE.Vector3(x, WORLD.waterY, z);
    }
    return null;
  }

  private go(s: State): void {
    this.state = s;
    const g = this.g, p = this.object.position;
    if (s === 'rise') {
      this.t = RISE_T;
      this.object.visible = true;
      this.sink = 6;
      this.play('surface', 0); // r12-nessie
      audio.play('nessie_surface', { pos: p, vol: 1 });
      for (let i = 0; i < 4; i++) setTimeout(() => this.rings.add(p.x + (Math.random() - 0.5) * 3, p.z + (Math.random() - 0.5) * 3, 2.5 + i, 4), i * 350);
      this.boat()?.rock(p, 1);
      g.journal?.learn?.('nessie', 'r1', { silent: true });
      if (this.boat()?.aboard) g.journal?.learn?.('nessie', 'r3');
    } else if (s === 'cruise') {
      this.t = 22 + Math.random() * 25;
      this.blowT = 2;
      this.play('swim', 0.8); // r12-nessie
    } else if (s === 'dive') {
      this.t = DIVE_T;
      this.splashed = false;
      this.play('dive', 0.35); // r12-nessie
      audio.play('nessie_dive', { pos: p, vol: 1 });
      if (this.stare > 4) { g.journal?.learn?.('nessie', 'r2'); if (!g.flags.has('r11:nessie_dive')) { g.flags.add('r11:nessie_dive'); hud.say('<i>She knew I was watching. Down she went, like a stone.</i>', 4.5); } }
    } else {
      this.object.visible = false;
      this.t = (90 + Math.random() * 160) / this.mood();
      this.stare = 0;
      this.lookW = 0; this.lookYaw = 0;
      for (const a of this.actions.values()) a.stop();
    }
  }

  /** r12-nessie: the world position of a bone (or of the model's origin before it has loaded) */
  private at(name: string, out: THREE.Vector3): THREE.Vector3 {
    const b = this.bones[name];
    return b ? b.getWorldPosition(out) : out.copy(this.object.position);
  }

  update(dt: number): void {
    const g = this.g, p = this.object.position;
    this.t -= dt;
    this.drips.update(dt);
    const cam = g.camera as THREE.PerspectiveCamera;
    // looking at her: within the centre of view, in range, above the water
    let looking = false;
    if (this.object.visible && this.state !== 'deep') {
      cam.getWorldDirection(_w);
      _v.copy(p).setY(p.y + 2.5).sub(cam.position);
      const d = _v.length();
      const ang = _w.angleTo(_v);
      // the telescope narrows the view: anything in it counts
      const lim = cam.fov < 20 ? 0.12 : 0.22;
      looking = d < 260 && ang < lim;
      if (looking && !this.seen) { this.seen = true; g.journal?.sawCritter?.('nessie'); g.journal?.learn?.('nessie', 'r0', { silent: true }); }
    }
    this.stare = looking ? this.stare + dt : Math.max(0, this.stare - dt * 0.6);
    switch (this.state) {
      case 'deep': {
        if (this.t > 0) break;
        // only when someone could see the lake (nobody is around: try later)
        const L = SPOTS.brumes;
        if (Math.hypot(cam.position.x - L.x, cam.position.z - L.z) > L.r * 3.2) { this.t = 20; break; }
        const at = this.pickSpot();
        if (!at) { this.t = 15; break; }
        p.copy(at);
        // swim roughly across the watcher's view
        this.heading = Math.atan2(at.x - cam.position.x, at.z - cam.position.z) + (Math.random() < 0.5 ? 1.3 : -1.3);
        this.go('rise');
        break;
      }
      case 'rise': this.sink = Math.max(0, this.sink - dt * 2.2); if (this.t <= 0) this.go('cruise'); break;
      case 'cruise': {
        if (this.t <= 0 || this.stare > 5.5) { this.go('dive'); break; }
        // swim on, turning away from the shallows
        const ahead = _v.set(p.x + Math.sin(this.heading) * 14, 0, p.z + Math.cos(this.heading) * 14);
        if (heightAt(ahead.x, ahead.z) > WORLD.waterY - 4) this.heading += dt * 0.9;
        else this.heading += Math.sin(performance.now() * 0.0003) * dt * 0.08;
        // r12-nessie: she slows while she looks at you
        const spd = 1.4 * (1 - this.lookW * 0.6);
        p.x += Math.sin(this.heading) * spd * dt; p.z += Math.cos(this.heading) * spd * dt;
        this.blowT -= dt;
        if (this.blowT <= 0) { this.blowT = 9 + Math.random() * 12; if (Math.random() < 0.5) this.moan(0.8); else audio.play('nessie_blow', { pos: p, vol: 0.9 }); }
        const b = this.boat();
        if (b && b.pos.distanceTo(p) < 18 && Math.random() < dt * 0.3) b.rock(p, 0.6);
        break;
      }
      case 'dive': this.sink += dt * 2.6; if (this.t <= 0) this.go('deep'); break;
    }
    if (!this.object.visible) return;
    // pose: sink under the water line
    p.y = WORLD.waterY - WATERLINE - this.sink;
    this.object.rotation.set(0, this.heading, 0);
    // r12-nessie: the clips; in cruise, being watched brings up the 'look' clip (she raises her head to see you)
    if (this.state === 'cruise') {
      const want = this.stare > 0.8 ? 1 : 0;
      this.lookW += (want - this.lookW) * Math.min(1, dt * 1.5);
      const sw = this.actions.get('swim'), lk = this.actions.get('look');
      if (sw && lk && sw.isRunning()) {
        if (this.lookW > 0.01) {
          if (!lk.isRunning()) { lk.reset(); lk.play(); }
          lk.setEffectiveWeight(this.lookW); sw.setEffectiveWeight(1 - this.lookW);
        } else if (lk.isRunning()) { lk.stop(); sw.setEffectiveWeight(1); }
      }
    }
    this.mixer?.update(dt);
    this.lookAt(dt);
    this.water(dt);
  }

  /** r12-nessie: turn her head to the watcher, the turn shared down the upper neck (on top of the clip) */
  private lookAt(dt: number): void {
    const head = this.bones.head;
    if (!head || !this.model) return;
    const cam = this.g.camera.position as THREE.Vector3;
    const want = this.state === 'cruise' ? Math.max(this.lookW, this.stare > 0.3 ? 0.35 : 0) : 0;
    let yaw = 0;
    if (want > 0.01) {
      head.getWorldPosition(_v);
      const toCam = Math.atan2(cam.x - _v.x, cam.z - _v.z);
      // her forward is the group's heading
      yaw = toCam - this.heading;
      yaw = Math.atan2(Math.sin(yaw), Math.cos(yaw));
      yaw = THREE.MathUtils.clamp(yaw, -1.3, 1.3) * want;
    }
    this.lookYaw += (yaw - this.lookYaw) * Math.min(1, dt * 2.0);
    if (Math.abs(this.lookYaw) < 1e-3) return;
    const share: [string, number][] = [['neck4', 0.08], ['neck5', 0.14], ['neck6', 0.2], ['neck7', 0.26], ['head', 0.32]];
    for (const [n, k] of share) {
      const b = this.bones[n];
      if (!b || !b.parent) continue;
      b.parent.getWorldQuaternion(_q2);
      const axis = _w.copy(UP).applyQuaternion(_q2.invert());
      b.quaternion.premultiply(_q.setFromAxisAngle(axis, this.lookYaw * k));
      b.updateMatrixWorld(true);
    }
  }

  /** r12-nessie: wake along the neck and the back, water streaming off her as she rises, chin drips, the splash */
  private water(dt: number): void {
    const p = this.object.position, wy = WORLD.waterY;
    // wake: where the neck and the back cut the surface
    this.wakeT -= dt;
    if (this.wakeT <= 0 && this.state !== 'rise') {
      this.wakeT = this.state === 'dive' ? 0.25 : 0.45;
      const n = this.at('neck1', _v);
      if (Math.abs(n.y - wy) < 1.2) this.rings.add(n.x, n.z, 1.1, 2.6);
      const bx = p.x - Math.sin(this.heading) * 4.5, bz = p.z - Math.cos(this.heading) * 4.5;
      this.rings.add(bx, bz, 1.6, 4.5);
      this.rings.add(p.x + Math.sin(this.heading) * 0.5, p.z + Math.cos(this.heading) * 0.5, 1.0, 2.5);
    }
    // water streaming off the neck as it comes up, and off the head when she shakes it
    const names = ['neck2', 'neck3', 'neck4', 'neck5', 'neck6', 'neck7', 'head'];
    let rate = 0;
    if (this.state === 'rise') rate = 70;
    else if (this.state === 'cruise') rate = 2.5;
    else if (this.state === 'dive') rate = 10;
    this.dripT += dt * rate;
    while (this.dripT >= 1) {
      this.dripT -= 1;
      const n = this.state === 'cruise' ? 'head' : names[(Math.random() * names.length) | 0];
      const b = this.at(n, _v);
      if (b.y < wy + 0.15) continue;
      const r = this.state === 'cruise' ? 0.05 : 0.16;
      b.x += (Math.random() - 0.5) * r * 2; b.z += (Math.random() - 0.5) * r * 2; b.y -= Math.random() * 0.15;
      const shake = this.state === 'rise' && this.t < 1.4 && this.t > 0.2 ? 2.2 : 0.3;
      this.drips.add(b, (Math.random() - 0.5) * shake, -0.3 - Math.random() * 0.5, (Math.random() - 0.5) * shake);
    }
    // the plunge: one splash when her head goes under
    if (this.state === 'dive' && !this.splashed) {
      const h = this.at('head', _v);
      if (h.y < wy + 0.25 && this.t < DIVE_T - 0.6) {
        this.splashed = true;
        for (let i = 0; i < 46; i++) {
          const a = Math.random() * Math.PI * 2, s = 1 + Math.random() * 2.5;
          _w.set(h.x + Math.cos(a) * 0.4, wy + 0.05, h.z + Math.sin(a) * 0.4);
          this.drips.add(_w, Math.cos(a) * s, 2.5 + Math.random() * 3, Math.sin(a) * s);
        }
        for (let i = 0; i < 3; i++) this.rings.add(h.x, h.z, 0.8 + i * 0.9, 2 + i);
      }
    }
  }
}
