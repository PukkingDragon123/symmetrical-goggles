// r11-world: the Nessie of Lac des Brumes. An original long-necked lake cryptid (faceted low-poly from Blender,
// tools/blender/reserve/nessie.py: 1328 triangles, a baked wet-skin texture, a bone chain from snout to tail). Most of
// the time she is deep. Now and then (more in fog, at dawn and at dusk, more when someone is on the water) she rises a
// stone's throw from you: rings, a swell, a blow; she cruises with her neck up, the wake spreading behind her. Watch
// her too long and she dives. She can be photographed with the phone (userData.cryptid) and tasted by the Book of
// Cryptids (game.cryptids), which learns her rules from what you see her do.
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
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), _e = new THREE.Euler();

let modelP: Promise<THREE.Object3D> | null = null;
function loadModel(): Promise<THREE.Object3D> {
  modelP ??= new GLTFLoader().loadAsync('assets/models/reserve/nessie.glb').then((g) => {
    g.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false;
      const mat = m.material as THREE.MeshStandardMaterial;
      // wet skin: glossy, a touch of clear sheen
      mat.roughness = 0.32; mat.metalness = 0.0; mat.envMapIntensity = 0.9;
      if (mat.map) { mat.map.anisotropy = 8; mat.map.colorSpace = THREE.SRGBColorSpace; }
    });
    return g.scene;
  });
  return modelP;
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
  private bones: Record<string, { b: THREE.Bone; rest: THREE.Quaternion }> = {};
  private model: THREE.Object3D | null = null;
  private seen = false;
  constructor(private g: G, private rings: Rings, private boat: () => { pos: THREE.Vector3; aboard: boolean; rock(p: THREE.Vector3, k: number): void } | null) {
    this.object.name = 'nessie';
    this.object.userData.cryptid = 'nessie';
    this.object.visible = false;
    g.scene.add(this.object);
    loadModel().then((m) => {
      const c = skinClone(m);
      c.scale.setScalar(0.8);
      this.object.add(c);
      this.model = c;
      c.traverse((o) => { const b = o as THREE.Bone; if (b.isBone) this.bones[b.name] = { b, rest: b.quaternion.clone() }; });
    });
    registerPortraitModel('nessie', () => loadModel().then((m) => skinClone(m)));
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
      this.t = 3.5;
      this.object.visible = true;
      this.sink = 6;
      audio.play('nessie_surface', { pos: p, vol: 1 });
      for (let i = 0; i < 4; i++) setTimeout(() => this.rings.add(p.x + (Math.random() - 0.5) * 3, p.z + (Math.random() - 0.5) * 3, 2.5 + i, 4), i * 350);
      this.boat()?.rock(p, 1);
      g.journal?.learn?.('nessie', 'r1', { silent: true });
      if (this.boat()?.aboard) g.journal?.learn?.('nessie', 'r3');
    } else if (s === 'cruise') {
      this.t = 22 + Math.random() * 25;
      this.blowT = 2;
    } else if (s === 'dive') {
      this.t = 3.2;
      audio.play('nessie_dive', { pos: p, vol: 1 });
      if (this.stare > 4) { g.journal?.learn?.('nessie', 'r2'); if (!g.flags.has('r11:nessie_dive')) { g.flags.add('r11:nessie_dive'); hud.say('<i>She knew I was watching. Down she went, like a stone.</i>', 4.5); } }
    } else {
      this.object.visible = false;
      this.t = (90 + Math.random() * 160) / this.mood();
      this.stare = 0;
    }
  }

  update(dt: number): void {
    const g = this.g, p = this.object.position;
    this.t -= dt;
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
        p.x += Math.sin(this.heading) * 1.4 * dt; p.z += Math.cos(this.heading) * 1.4 * dt;
        this.wakeT -= dt;
        if (this.wakeT <= 0) { this.wakeT = 0.45; const bx = p.x - Math.sin(this.heading) * 5, bz = p.z - Math.cos(this.heading) * 5; this.rings.add(bx, bz, 1.6, 4.5); this.rings.add(p.x + Math.sin(this.heading) * 1.5, p.z + Math.cos(this.heading) * 1.5, 1.0, 2.5); }
        this.blowT -= dt;
        if (this.blowT <= 0) { this.blowT = 9 + Math.random() * 12; if (Math.random() < 0.5) this.moan(0.8); else audio.play('nessie_blow', { pos: p, vol: 0.9 }); }
        const b = this.boat();
        if (b && b.pos.distanceTo(p) < 18 && Math.random() < dt * 0.3) b.rock(p, 0.6);
        break;
      }
      case 'dive': this.sink += dt * 2.6; if (this.t <= 0) this.go('deep'); break;
    }
    if (!this.object.visible) return;
    // pose: sink under the water line; the chain undulates
    p.y = WORLD.waterY - 0.25 - this.sink;
    this.object.rotation.set(0, this.heading, 0);
    const t = performance.now() * 0.001;
    const dive = this.state === 'dive' ? Math.min(1, (3.2 - this.t) / 2.5) : this.state === 'rise' ? Math.max(0, this.t / 3.5) : 0;
    const pose = (n: string, x: number, y: number, z = 0) => { const B = this.bones[n]; if (!B) return; B.b.quaternion.copy(B.rest).multiply(_q.setFromEuler(_e.set(x, y, z))); };
    for (let i = 0; i < 5; i++) pose(`neck${i}`, Math.sin(t * 0.7 - i * 0.5) * 0.05 + dive * 0.22, Math.sin(t * 0.45 - i * 0.6) * 0.08 + (this.stare > 2 ? 0.05 : 0));
    pose('head', Math.sin(t * 0.9) * 0.08 - dive * 0.3, Math.sin(t * 0.5 + 1) * 0.2);
    pose('chest', 0, Math.sin(t * 0.6) * 0.03);
    pose('tail0', 0, Math.sin(t * 1.1) * 0.25); pose('tail1', 0, Math.sin(t * 1.1 - 0.8) * 0.35);
    for (const [n, s] of [['finFL', 1], ['finFR', -1], ['finBL', 1], ['finBR', -1]] as [string, number][]) pose(n, 0, Math.sin(t * 1.4 + (n.endsWith('L') ? 0 : Math.PI)) * 0.35 * s, Math.sin(t * 1.4) * 0.15);
  }
}
