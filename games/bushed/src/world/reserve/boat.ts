// r11-world: the rowboat at the Lac des Brumes dock. A low-poly plank hull (about 300 triangles) on a Rapier dynamic
// body that floats: four buoyancy points push it up by how far under the water line they sit, with heave damping, so
// it bobs, rolls when you lean on an oar and grounds on the shore (the terrain colliders stream around it while you
// row). Board it with E; W/S row ahead and astern, A/D pull one oar; E near the dock or the shore gets you out.
import * as THREE from 'three';
import { physics, RAPIER, GROUP, groups } from '../../physics/physics';
import { input } from '../../core/input';
import { audio } from '../../audio/audio';
import { hud } from '../../ui/hud';
import { registerInteractable } from '../../game/interact';
import { heightAt, WORLD } from '../layout';
import { part, V } from './kit';
import type { Rings } from './lake';

type G = any;
const say = (t: string, d = 4) => hud.say(`<i>${t}</i>`, d);
const _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _f = new THREE.Vector3(), _e = new THREE.Euler();

/** the hull: lofted from five cross-sections, plank sides, a painted sheer strake, three thwarts */
function hull(): THREE.Group {
  return part((ms) => {
    // half-sections (x half-width at the gunwale, x at the chine, gunwale y, keel y), z from stern (-) to bow (+)
    const S: [number, number, number, number, number][] = [
      [-1.75, 0.55, 0.42, 0.62, 0.12], [-0.9, 0.66, 0.5, 0.6, 0.05], [0, 0.7, 0.52, 0.6, 0.02], [0.9, 0.6, 0.38, 0.63, 0.06], [1.75, 0.05, 0.03, 0.78, 0.3],
    ];
    for (let i = 0; i < S.length - 1; i++) {
      const [z0, w0, c0, g0, k0] = S[i], [z1, w1, c1, g1, k1] = S[i + 1];
      for (const sx of [-1, 1]) {
        // outside: topside (gunwale to chine), bottom (chine to keel)
        ms.quadN('r_signgreen', V(sx * w0, g0, z0), V(sx * w1, g1, z1), V(sx * c1, 0.22 + k1, z1), V(sx * c0, 0.22 + k0, z0), V(sx, 0.2, 0));
        ms.quadN('r_planks', V(sx * c0, 0.22 + k0, z0), V(sx * c1, 0.22 + k1, z1), V(0, k1, z1), V(0, k0, z0), V(sx * 0.4, -1, 0));
        // inside
        ms.quadN('r_planks_grey', V(sx * w0 * 0.94, g0, z0), V(sx * w1 * 0.94, g1, z1), V(sx * c1 * 0.92, 0.24 + k1, z1), V(sx * c0 * 0.92, 0.24 + k0, z0), V(-sx, 0.3, 0));
        ms.quadN('r_planks_grey', V(sx * c0 * 0.92, 0.24 + k0, z0), V(sx * c1 * 0.92, 0.24 + k1, z1), V(0, k1 + 0.04, z1), V(0, k0 + 0.04, z0), V(-sx * 0.2, 1, 0));
        // the gunwale rail
        ms.quadN('r_white', V(sx * w0, g0, z0), V(sx * w1, g1, z1), V(sx * w1 * 0.94, g1, z1), V(sx * w0 * 0.94, g0, z0), V(0, 1, 0));
      }
    }
    // the transom
    const [zt, wt, ct, gt, kt] = S[0];
    ms.quadN('r_signgreen', V(-wt, gt, zt), V(wt, gt, zt), V(ct, 0.22 + kt, zt), V(-ct, 0.22 + kt, zt), V(0, 0, -1));
    ms.quadN('r_signgreen', V(-ct, 0.22 + kt, zt), V(ct, 0.22 + kt, zt), V(0, kt, zt), V(0, kt, zt), V(0, 0, -1));
    ms.quadN('r_planks_grey', V(wt * 0.94, gt, zt + 0.03), V(-wt * 0.94, gt, zt + 0.03), V(-ct, 0.24 + kt, zt + 0.03), V(ct, 0.24 + kt, zt + 0.03), V(0, 0, 1));
    // thwarts (seats) and the oarlocks
    for (const [z, w] of [[-1.2, 0.56], [-0.1, 0.66], [0.9, 0.56]]) ms.box('r_planks', 0, 0.42, z, w * 2 - 0.1, 0.04, 0.26);
    for (const sx of [-1, 1]) ms.box('r_iron', sx * 0.66, 0.66, 0.15, 0.04, 0.08, 0.04);
    ms.box('r_rope', 0, 0.7, 1.72, 0.05, 0.05, 0.1);
  }, 'rowboat_hull');
}
function oar(): THREE.Group {
  return part((ms) => {
    ms.box('r_freshwood', 0, 0, 0, 0.04, 0.04, 2.3);
    ms.box('r_freshwood', 0, 0, 1.25, 0.16, 0.02, 0.5);
    ms.box('r_black', 0, 0, -1.05, 0.05, 0.05, 0.25);
  }, 'oar');
}

export class Rowboat {
  readonly root = new THREE.Group();
  body: RAPIER.RigidBody;
  aboard = false;
  private oars: THREE.Object3D[] = [];
  private ph = [0, 0];
  private stroke = [0, 0];
  private yaw = 0; private pitch = -0.1;
  private prevMode = 'walk';
  private wake = 0;
  private grace = 0;
  private last = new THREE.Vector3();
  constructor(private g: G, at: THREE.Vector3, rot: number, private rings: Rings, private dock: THREE.Vector3) {
    this.root.name = 'rowboat';
    this.root.add(hull());
    for (const sx of [-1, 1]) {
      const o = oar();
      const piv = new THREE.Group();
      piv.position.set(sx * 0.66, 0.7, 0.15);
      // the oar rests along the boat, handle inboard
      o.rotation.y = sx * (Math.PI / 2);
      o.position.set(sx * 0.3, 0, 0);
      piv.add(o);
      this.root.add(piv);
      this.oars.push(piv);
    }
    this.root.traverse((m) => { if ((m as THREE.Mesh).isMesh) { m.castShadow = true; m.receiveShadow = true; } });
    g.scene.add(this.root);
    const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), rot);
    this.body = physics.world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(at.x, WORLD.waterY - 0.15, at.z).setRotation({ x: q.x, y: q.y, z: q.z, w: q.w })
      .setLinearDamping(0.5).setAngularDamping(1.6).setCanSleep(true));
    const col = RAPIER.ColliderDesc.cuboid(0.62, 0.3, 1.7).setTranslation(0, 0.3, 0).setMass(140).setFriction(0.6)
      .setCollisionGroups(groups(GROUP.VEHICLE, GROUP.GROUND | GROUP.STATIC | GROUP.DYNAMIC));
    physics.world.createCollider(col, this.body);
    physics.sync(this.body, this.root);
    this.root.position.set(at.x, WORLD.waterY - 0.15, at.z); this.root.quaternion.copy(q);
    registerInteractable(this.root, {
      kind: 'vehicle', reach: 3.2, enabled: () => !this.aboard,
      label: () => 'Get in the rowboat',
      use: () => this.board(),
    });
  }

  board(): void {
    const g = this.g;
    if (this.aboard || g.mode !== 'walk') return;
    if (g.hands?.busy) { say('Hands full.'); return; }
    this.aboard = true;
    this.prevMode = g.mode; g.mode = 'cutscene';
    g.player.enabled = false;
    g.hands?.equip?.(null);
    if (g.arms) g.arms.object.visible = false;
    this.yaw = 0; this.pitch = -0.08; this.grace = 0.5;
    this.body.wakeUp();
    this.body.applyImpulse({ x: 0, y: -60, z: 0 }, true);
    audio.play('foot_land_wood', { pos: this.root.position, vol: 0.8 });
    audio.play('water_plop', { pos: this.root.position, vol: 0.5, rate: 0.7 });
    if (!g.flags.has('r11:boat_tip')) { g.flags.add('r11:boat_tip'); say('W and S row, A and D pull one oar. E by the dock or the shore to get out.', 6); }
  }

  /** out onto the dock or the nearest dry ground, if there is any close */
  private leave(): boolean {
    const g = this.g, p = this.root.position;
    let to: THREE.Vector3 | null = null;
    if (p.distanceTo(this.dock) < 9) to = this.dock.clone().setY(this.dock.y + 0.1);
    else {
      for (let a = 0; a < Math.PI * 2 && !to; a += Math.PI / 8) for (const r of [2, 3, 4]) {
        const x = p.x + Math.cos(a) * r, z = p.z + Math.sin(a) * r;
        if (heightAt(x, z) > WORLD.waterY + 0.1) { to = new THREE.Vector3(x, heightAt(x, z), z); break; }
      }
    }
    if (!to) { say('Too far from the shore to get out.', 2.5); return false; }
    this.aboard = false;
    g.player.teleport(to.x, to.y + 0.05, to.z, g.player.yaw);
    g.player.enabled = true;
    g.mode = this.prevMode === 'cutscene' ? 'walk' : this.prevMode;
    if (g.arms) g.arms.object.visible = true;
    audio.play('foot_land_wood', { pos: to, vol: 0.8 });
    return true;
  }

  /** forces (before the next physics steps) and rowing */
  update(dt: number): void {
    const b = this.body, g = this.g;
    if (!b) return;
    const t = b.translation(), r = b.rotation();
    _q.set(r.x, r.y, r.z, r.w);
    b.resetForces(false); b.resetTorques(false);
    // buoyancy at four points along the keel line, heave and roll damped
    const lv = b.linvel();
    let wet = 0;
    for (const [px, pz] of [[-0.5, -1.3], [0.5, -1.3], [-0.5, 1.2], [0.5, 1.2]]) {
      _p.set(px, 0.05, pz).applyQuaternion(_q).add(_f.set(t.x, t.y, t.z));
      const depth = WORLD.waterY - _p.y + 0.0;
      if (depth <= 0) continue;
      wet++;
      const av = b.angvel();
      // point velocity = v + w x r
      const rx = _p.x - t.x, ry = _p.y - t.y, rz = _p.z - t.z;
      const vy = lv.y + (av.z * rx - av.x * rz);
      void ry;
      const F = Math.min(depth, 0.45) * 3400 - vy * 260;
      b.addForceAtPoint({ x: 0, y: F, z: 0 }, { x: _p.x, y: _p.y, z: _p.z }, false);
    }
    // water drag: little along the keel, a lot sideways (the keel tracks)
    if (wet) {
      const fwd = _f.set(0, 0, 1).applyQuaternion(_q); fwd.y = 0; fwd.normalize();
      const along = lv.x * fwd.x + lv.z * fwd.z;
      const sx = lv.x - fwd.x * along, sz = lv.z - fwd.z * along;
      b.addForce({ x: -fwd.x * along * 25 - sx * 260, y: 0, z: -fwd.z * along * 25 - sz * 260 }, false);
    }
    // the hull's rest pose: no tumbling (a righting torque against pitch and roll)
    const up = _f.set(0, 1, 0).applyQuaternion(_q);
    b.addTorque({ x: -up.z * 900, y: 0, z: up.x * 900 }, false);
    // rowing
    if (this.aboard) {
      const fw = input.held('KeyW'), bk = input.held('KeyS'), lt = input.held('KeyA'), rt = input.held('KeyD');
      for (const side of [0, 1]) {
        const pull = fw || bk || (side === 0 ? rt : lt);
        if (pull && this.stroke[side] <= 0) {
          this.stroke[side] = 1.05;
          const dir = bk ? -1 : 1;
          const fwd = _f.set(0, 0, 1).applyQuaternion(_q); fwd.y = 0; fwd.normalize();
          const imp = (fw || bk) && !(lt || rt) ? 75 : 45;
          b.applyImpulse({ x: fwd.x * imp * dir, y: 0, z: fwd.z * imp * dir }, true);
          if (!(fw || bk) || lt || rt) b.applyTorqueImpulse({ x: 0, y: (side === 0 ? -1 : 1) * 40 * (bk ? -1 : 1), z: 0 }, true);
          const tip = new THREE.Vector3((side ? 1 : -1) * 1.9, 0, 0.1).applyQuaternion(_q).add(this.root.position);
          setTimeout(() => { audio.play('oar_stroke', { pos: tip, vol: 0.7 }); this.rings.add(tip.x, tip.z, 0.5, 1.8); }, 200);
        }
      }
      this.grace -= dt;
      if (this.grace <= 0 && (input.pressed('KeyE') || input.pressed('Escape'))) this.leave();
    }
    // the oars sweep with the stroke
    for (const side of [0, 1]) {
      this.stroke[side] = Math.max(0, this.stroke[side] - dt);
      const k = this.stroke[side] > 0 ? 1 - this.stroke[side] / 1.05 : 0;
      this.ph[side] = k;
      const piv = this.oars[side], sx = side ? 1 : -1;
      piv.rotation.set(0, 0, 0);
      if (this.aboard) {
        // out: the blades over the water, sweeping from bow to stern while dipped, feathered back
        const sweep = Math.cos(k * Math.PI * 2) * 0.55;
        const dip = k > 0 && k < 0.5 ? -0.18 : 0.12;
        piv.rotation.set(0, sx * (-Math.PI / 2) + sx * sweep, sx * dip, 'YXZ');
      }
    }
    // wake rings when moving
    const sp = Math.hypot(lv.x, lv.z);
    this.wake -= dt;
    if (sp > 0.5 && this.wake <= 0) { this.wake = 0.5; this.rings.add(t.x, t.z, 0.6 + sp * 0.15, 2.2); }
    this.last.set(t.x, t.y, t.z);
  }

  /** the camera from the middle thwart, after everything else */
  late(): void {
    if (!this.aboard) return;
    const g = this.g, cam = g.camera as THREE.PerspectiveCamera;
    if (input.locked) { this.yaw = THREE.MathUtils.clamp(this.yaw - input.mouseDX * input.sensitivity, -2.2, 2.2); this.pitch = THREE.MathUtils.clamp(this.pitch - input.mouseDY * input.sensitivity, -1.0, 0.9); }
    if (g.arms) g.arms.object.visible = false;
    const seat = V(0, 1.12, -0.35).applyQuaternion(this.root.quaternion).add(this.root.position);
    cam.position.copy(seat);
    cam.quaternion.copy(this.root.quaternion).multiply(new THREE.Quaternion().setFromEuler(_e.set(this.pitch, Math.PI + this.yaw, 0, 'YXZ')));
    // the player rides along (terrain colliders stream round the boat; the indoors test and the ambience follow)
    g.player.pos.set(seat.x, seat.y - 1.1, seat.z);
  }

  /** a wave from something big surfacing close by */
  rock(from: THREE.Vector3, k: number): void {
    const d = this.root.position.distanceTo(from);
    if (d > 40) return;
    const s = k * (1 - d / 40);
    this.body.wakeUp();
    this.body.applyTorqueImpulse({ x: (Math.random() - 0.5) * 300 * s, y: 0, z: (Math.random() - 0.5) * 500 * s }, true);
    this.body.applyImpulse({ x: (this.root.position.x - from.x) / d * 120 * s, y: 60 * s, z: (this.root.position.z - from.z) / d * 120 * s }, true);
  }
}
