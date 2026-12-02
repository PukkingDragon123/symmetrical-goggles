// The pickup's driving model (round 7): a real dynamic Rapier rigid body on four ray-cast (cylinder-cast) wheels.
//   * mass, centre of mass and inertia from the truck plus whatever rides in the bed (logs move the CoM back and up)
//   * per-wheel suspension: spring with a static preload, bump / rebound damping, a bump stop, anti-roll bars;
//     the wheels are cylinder casts against the terrain heightfield, rocks, buildings and logs (logs get pushed back),
//     with the analytic terrain (heightAt) under them where a heightfield patch hasn't streamed in yet
//   * tyres: a capped linear slip model saturating on a friction circle, per-wheel surface grip (gravel road, dirt
//     track, grass, bush, mud, water); no ABS (lock the wheels and it slides straight on), the handbrake locks the rear
//   * a tired 3-litre six through a torque converter and a 4-speed automatic (P R N D 2 1), 4x4 split by wheel load,
//     engine braking, idle creep, fuel and coolant temperature
//   * stability: fixed 60 Hz impulses, capped forces, CCD, angular-rate and speed caps, a sink-through guard and
//     sleeping while parked (no jitter at rest)
//   * impacts measured from the velocity change the contacts cause (crash speed, point and normal for the damage)
//   * an autopilot (pure pursuit on the road network, unchanged API) with a stuck-recovery for cinematics
// Frame: three.js, the truck faces +Z, +X is its left (the driver's side), body origin on the ground at rest.
// The field names (v, yaw, rpm, gear, engineOn, damage, cargoKg, input, groundRoll ...) are the old kinematic
// model's, so the cargo, damage, audio and cinematic code keeps working.
import * as THREE from 'three';
import { physics, RAPIER, GROUP, groups } from '../physics/physics';
import { heightAt, roadInfo, ROADS, WORLD } from '../world/layout';
import { Noise } from '../core/noise';

const G = 9.81;
const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));
const smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

export interface WheelDef { name: string; pos: THREE.Vector3; front: boolean; left: boolean }

/** the truck: a lifted mid-80s 4x4 pickup with a bed of logs behind it */
export const SPEC = {
  mass: 1680,
  com: new THREE.Vector3(0, 0.76, 0.22),
  /** principal inertia (kg m2): pitch (x), yaw (y), roll (z) */
  inertia: new THREE.Vector3(2650, 2950, 720),
  idle: 760, redline: 4800, limiter: 5050,
  final: 4.1, ratios: [2.84, 1.6, 1.0, 0.72], reverse: -2.6, eff: 0.84,
  /** total brake force at full pedal (N), front share */
  brake: 13500, brakeFront: 0.6, handbrake: 5200,
  cdA: 1.4, roll: 0.014,
  maxSteer: 0.6,
  /** suspension: spring N/m, bump/rebound damping N s/m, travel up/down from the modelled pose (m), anti-roll N/m */
  k: [37000, 42000], cBump: [2600, 2900], cReb: [3900, 4400], up: 0.2, down: 0.17, arb: [17000, 8000],
  tankL: 70,
};

/** torque (N m) of a tired 3-litre six: fat in the middle, breathless at the top */
export function torqueAt(rpm: number): number {
  const r = rpm / 1000;
  return Math.max(0, 170 + 85 * Math.sin(clamp((r - 0.4) / 4.2, 0, 1) * Math.PI) - Math.max(0, r - 4.6) * 120);
}

export type Surface = 'asphalt' | 'gravel' | 'dirt' | 'grass' | 'bush' | 'mud' | 'water';
/** grip: peak friction; stiff: cornering stiffness per unit load (1/rad); drag: extra N per (m/s) per wheel; bump: road texture (m) */
export const SURF: Record<Surface, { grip: number; slide: number; stiff: number; drag: number; bump: number; dust: number }> = {
  asphalt: { grip: 1.0, slide: 0.85, stiff: 11, drag: 0, bump: 0.002, dust: 0 },
  gravel: { grip: 0.74, slide: 0.82, stiff: 8.5, drag: 3.5, bump: 0.009, dust: 1 },
  dirt: { grip: 0.66, slide: 0.84, stiff: 7.5, drag: 8, bump: 0.016, dust: 0.7 },
  grass: { grip: 0.6, slide: 0.82, stiff: 7, drag: 14, bump: 0.02, dust: 0.2 },
  bush: { grip: 0.54, slide: 0.85, stiff: 6.5, drag: 30, bump: 0.03, dust: 0.3 },
  mud: { grip: 0.4, slide: 0.9, stiff: 5, drag: 70, bump: 0.02, dust: 0 },
  water: { grip: 0.34, slide: 0.9, stiff: 4.5, drag: 260, bump: 0.01, dust: 0 },
};

export interface AutopilotSpec {
  road: string;
  /** distance along the road to start from (projected from the truck's position when omitted) */
  from?: number;
  /** stop at this distance along the road (default: the road's end) */
  to?: number;
  /** cruise speed m/s (default 13) */
  speed?: number;
  /** lateral offset, + = right of travel (Canada drives on the right; default: half a lane) */
  lane?: number;
  /** drive the road backwards (toward t = 0) */
  reverse?: boolean;
  /** keep rolling at the end (the next leg of a route takes over) instead of stopping */
  through?: boolean;
}

interface RoadPath { pts: THREE.Vector3[]; s: number[]; len: number }
const PATHS = new Map<string, RoadPath>();
function roadPath(id: string): RoadPath | null {
  let p = PATHS.get(id);
  if (p) return p;
  const r = ROADS.find((x) => x.id === id);
  if (!r) return null;
  const pts = r.pts.map((q) => new THREE.Vector3(q.x, q.h, q.z));
  const s = [0];
  for (let i = 1; i < pts.length; i++) s.push(s[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].z - pts[i - 1].z));
  p = { pts, s, len: s[s.length - 1] };
  PATHS.set(id, p);
  return p;
}
function roadAt(p: RoadPath, t: number, pos: THREE.Vector3, tan: THREE.Vector3): void {
  t = clamp(t, 0, p.len);
  let lo = 0, hi = p.s.length - 1;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (p.s[m] <= t) lo = m; else hi = m; }
  const a = p.pts[lo], b = p.pts[hi];
  const f = (t - p.s[lo]) / Math.max(1e-6, p.s[hi] - p.s[lo]);
  pos.lerpVectors(a, b, f);
  tan.set(b.x - a.x, 0, b.z - a.z).normalize();
}
function roadProject(p: RoadPath, x: number, z: number, near: number): number {
  let best = 1e18, bt = near;
  const i0 = Math.max(0, p.s.findIndex((v) => v >= near - 60));
  for (let i = i0; i < p.s.length && p.s[i] <= near + 60; i++) {
    const q = p.pts[i];
    const d = (q.x - x) ** 2 + (q.z - z) ** 2;
    if (d < best) { best = d; bt = p.s[i]; }
  }
  return bt;
}

/** one wheel's state this step */
export interface WheelState {
  def: WheelDef;
  /** suspension length from the mount (0 = full bump .. up + down = full droop) */
  len: number;
  lenPrev: number;
  /** wheel centre offset from the modelled position along the body's up (m; + = up) */
  drop: number;
  load: number;
  grounded: boolean;
  contact: THREE.Vector3;
  normal: THREE.Vector3;
  surface: Surface;
  /** spin angle (rad) and rate (rad/s) */
  spin: number;
  omega: number;
  /** sliding speed at the contact patch (m/s): skids, tyre noise, marks */
  slide: number;
  locked: boolean;
  hitBody: RAPIER.RigidBody | null;
  driveF: number;
  /** road texture under the tyre (m): the wheel and the eye shake, the body doesn't */
  buzz: number;
}

const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
const _up = new THREE.Vector3(), _fw = new THREE.Vector3(), _lf = new THREE.Vector3();
const _p = new THREE.Vector3(), _m = new THREE.Vector3(), _hub = new THREE.Vector3(), _v = new THREE.Vector3(), _w = new THREE.Vector3();
const _f = new THREE.Vector3(), _s = new THREE.Vector3(), _r = new THREE.Vector3(), _com = new THREE.Vector3(), _av = new THREE.Vector3(), _lv = new THREE.Vector3();
const _t = new THREE.Vector3(), _tq = new THREE.Vector3(), _imp = { x: 0, y: 0, z: 0 }, _pt = { x: 0, y: 0, z: 0 };
const _vec = { x: 0, y: 0, z: 0 };
const _rot = { x: 0, y: 0, z: 0, w: 1 };
const Y = new THREE.Vector3(0, 1, 0);
const bumpNoise = new Noise(WORLD.seed + 913);

export class VehicleSim {
  // ---- the old model's public state (read by cargo, damage, audio, install, cinematics) ----
  readonly pos = new THREE.Vector3();
  yaw = 0;
  vLat = 0;
  yawRate = 0;
  wheelAngle = 0;
  rpm = 0;
  engineLoad = 0;
  autoGear = 1;
  /** the lever: P R N D 2 1 */
  gear: 'P' | 'R' | 'N' | 'D' | '2' | '1' = 'P';
  engineOn = false;
  handbrake = true;
  shiftTimer = 0;
  groundPitch = 0;
  groundRoll = 0;
  groundY = 0;
  accLong = 0;
  accLat = 0;
  /** surface under most of the truck */
  surface: Surface = 'gravel';
  offRoad = 0;
  bump = 0;
  slip = 0;
  inWater = 0;
  readonly input = { throttle: 0, brake: 0, steer: 0 };
  cargoKg = 0;
  readonly cargoAt = new THREE.Vector3(0, 1.0, -1.4);
  damage = { level: 0, pull: 0, flat: -1, engine: 1 };
  frozen = false;
  onShift: ((g: number) => void) | null = null;
  onBump: ((k: number) => void) | null = null;
  /** a hard contact this step: impact speed (m/s), world point and normal (pointing out of what was hit) */
  onImpact: ((speed: number, point: THREE.Vector3, normal: THREE.Vector3, landing: boolean) => void) | null = null;
  readonly wheelSpin = [0, 0, 0, 0];
  readonly wheelDrop = [0, 0, 0, 0];
  /** fuel 0..1 and coolant temperature (C) */
  fuel = 0.78;
  coolant = 18;
  /** all four in the air */
  airborne = false;
  /** how upright the cab is (1 = level, < 0 = on its roof) */
  upright = 1;
  // ---- the body ----
  body: RAPIER.RigidBody | null = null;
  readonly cols: RAPIER.Collider[] = [];
  tailgateCol: RAPIER.Collider | null = null;
  readonly wheels: WheelState[] = [];
  wheelR = 0.35;
  wheelW = 0.32;
  // autopilot
  auto: (AutopilotSpec & { t: number; done: boolean }) | null = null;
  private autoPath: RoadPath | null = null;
  private stuckT = 0;
  // internals
  private massKg = SPEC.mass;
  /** principal inertia now (with the load), body frame */
  private inertia = SPEC.inertia.clone();
  private massDirty = true;
  private vAfter = new THREE.Vector3();
  private haveAfter = false;
  private stillT = 0;
  private asleep = false;
  private cyl!: RAPIER.Cylinder;
  private surfT = 0;
  private dist = 0;
  private lastV = 0;
  private lastLat = 0;
  private sinkT = 0;
  /** set by the vehicle when somebody sits at the wheel (parked + empty = sleep) */
  occupied = false;
  readonly fwdVel = { v: 0 };

  constructor(defs: WheelDef[], wheelR: number, wheelW: number) {
    this.wheelR = wheelR; this.wheelW = wheelW;
    for (const def of defs) {
      this.wheels.push({
        def, len: SPEC.up, lenPrev: SPEC.up, drop: 0, load: 0, grounded: false, contact: new THREE.Vector3(), normal: new THREE.Vector3(0, 1, 0),
        surface: 'gravel', spin: 0, omega: 0, slide: 0, locked: false, hitBody: null, driveF: 0, buzz: 0,
      });
    }
  }

  get mass(): number { return this.massKg; }
  get loadK(): number { return clamp(this.cargoKg / 1200, 0, 1.4); }
  /** forward speed (m/s, signed) */
  get v(): number { return this.fwdVel.v; }
  /** set the forward speed (cinematics start a shot rolling) */
  set v(s: number) {
    this.fwdVel.v = s;
    if (!this.body) return;
    this.forward(_fw);
    const lv = this.body.linvel();
    _vec.x = _fw.x * s; _vec.y = lv.y; _vec.z = _fw.z * s;
    this.body.setLinvel(_vec, true);
    for (const w of this.wheels) w.omega = s / this.wheelR;
  }
  forward(out = _f): THREE.Vector3 { return out.set(Math.sin(this.yaw), 0, Math.cos(this.yaw)); }
  left(out = _r): THREE.Vector3 { return out.set(Math.cos(this.yaw), 0, -Math.sin(this.yaw)); }

  /** create the rigid body and its colliders (once) */
  build(colliders: { half: [number, number, number]; at: [number, number, number]; fr?: number; round?: number; tag?: string }[], hubs: THREE.Vector3[]): void {
    const desc = RAPIER.RigidBodyDesc.dynamic().setCanSleep(true).setCcdEnabled(true).setLinearDamping(0.02).setAngularDamping(0.25)
      .setAdditionalMassProperties(SPEC.mass, { x: SPEC.com.x, y: SPEC.com.y, z: SPEC.com.z }, { x: SPEC.inertia.x, y: SPEC.inertia.y, z: SPEC.inertia.z }, { x: 0, y: 0, z: 0, w: 1 });
    const b = physics.world.createRigidBody(desc);
    this.body = b;
    for (const c of colliders) {
      const d = (c.round ? RAPIER.ColliderDesc.roundCuboid(c.half[0] - c.round, c.half[1] - c.round, c.half[2] - c.round, c.round) : RAPIER.ColliderDesc.cuboid(c.half[0], c.half[1], c.half[2]))
        .setTranslation(c.at[0], c.at[1], c.at[2]).setDensity(0).setFriction(c.fr ?? 0.5).setRestitution(0.05)
        .setCollisionGroups(groups(GROUP.VEHICLE, 0xffff & ~GROUP.HELD));
      const col = physics.world.createCollider(d, b);
      this.cols.push(col);
      if (c.tag === 'tailgate') this.tailgateCol = col;
    }
    // the hubs: small balls that only touch the ground when the suspension bottoms out (and on side hits)
    for (const h of hubs) {
      const col = physics.world.createCollider(RAPIER.ColliderDesc.ball(0.19).setTranslation(h.x, h.y + 0.05, h.z).setDensity(0).setFriction(0.6)
        .setCollisionGroups(groups(GROUP.VEHICLE, 0xffff & ~GROUP.HELD)), b);
      this.cols.push(col);
    }
    this.cyl = new RAPIER.Cylinder(this.wheelW * 0.42, this.wheelR);
    this.massDirty = true;
  }

  /** teleport onto the ground at (x, z) facing yaw, at rest */
  place(x: number, z: number, yaw: number): void {
    this.yaw = yaw;
    if (!this.body) { this.pos.set(x, heightAt(x, z), z); return; }
    physics.ensureGround(x, z);
    // settle height: the lowest of the four wheel patches, so the tyres start just touching
    let y = -1e9;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    for (const w of this.wheels) {
      const p = w.def.pos;
      const wx = x + p.x * c + p.z * s, wz = z - p.x * s + p.z * c;
      y = Math.max(y, heightAt(wx, wz));
    }
    _q.setFromAxisAngle(Y, yaw);
    _vec.x = x; _vec.y = y + 0.06; _vec.z = z;
    this.body.setTranslation(_vec, true);
    _rot.x = _q.x; _rot.y = _q.y; _rot.z = _q.z; _rot.w = _q.w;
    this.body.setRotation(_rot, true);
    _vec.x = 0; _vec.y = 0; _vec.z = 0;
    this.body.setLinvel(_vec, true); this.body.setAngvel(_vec, true);
    this.body.wakeUp();
    this.asleep = false; this.stillT = 0; this.haveAfter = false;
    for (const w of this.wheels) { w.len = w.lenPrev = SPEC.up; w.omega = 0; }
    this.readPose();
  }

  gearRatio(): number {
    if (this.gear === 'R') return SPEC.reverse;
    if (this.gear === 'D' || this.gear === '2' || this.gear === '1') return SPEC.ratios[this.autoGear - 1];
    return 0;
  }

  /** mass properties follow the cargo (call after cargoKg / cargoAt change) */
  markMass(): void { this.massDirty = true; }

  private updateMass(): void {
    const b = this.body;
    if (!b) return;
    this.massDirty = false;
    const kg = this.cargoKg, m = SPEC.mass + kg;
    this.massKg = m;
    const cx = (SPEC.com.x * SPEC.mass + this.cargoAt.x * kg) / m;
    const cy = (SPEC.com.y * SPEC.mass + this.cargoAt.y * kg) / m;
    const cz = (SPEC.com.z * SPEC.mass + this.cargoAt.z * kg) / m;
    // parallel axis for the load (a lump of logs) about the new CoM
    const dy = this.cargoAt.y - cy, dz = this.cargoAt.z - cz, dx = this.cargoAt.x - cx;
    const ix = SPEC.inertia.x + kg * (dy * dy + dz * dz) + kg * 0.4;
    const iy = SPEC.inertia.y + kg * (dx * dx + dz * dz) + kg * 0.4;
    const iz = SPEC.inertia.z + kg * (dx * dx + dy * dy) + kg * 0.15;
    b.setAdditionalMassProperties(m, { x: cx, y: cy, z: cz }, { x: ix, y: iy, z: iz }, { x: 0, y: 0, z: 0, w: 1 }, true);
    this.inertia.set(ix, iy, iz);
  }

  /** pose, speeds and attitude from the body (for the old fields) */
  readPose(): void {
    const b = this.body!;
    const t = b.translation(), r = b.rotation();
    this.pos.set(t.x, t.y, t.z);
    _q.set(r.x, r.y, r.z, r.w);
    _fw.set(0, 0, 1).applyQuaternion(_q);
    _up.set(0, 1, 0).applyQuaternion(_q);
    _lf.set(1, 0, 0).applyQuaternion(_q);
    this.yaw = Math.atan2(_fw.x, _fw.z);
    this.groundPitch = Math.asin(clamp(_fw.y, -1, 1));
    this.groundRoll = Math.atan2(-_lf.y, _up.y);
    this.upright = _up.y;
    const lv = b.linvel();
    _lv.set(lv.x, lv.y, lv.z);
    this.fwdVel.v = _lv.dot(_fw);
    this.vLat = _lv.dot(_lf);
    this.yawRate = b.angvel().y;
    this.groundY = heightAt(t.x, t.z);
  }

  // ------------------------------------------------------------------------------------------------ the step
  step(dt: number): void {
    const b = this.body;
    if (!b || this.frozen || dt <= 0) return;
    if (this.massDirty) this.updateMass();
    if (this.auto && !this.auto.done) this.autopilotStep(dt);
    // parked and nobody aboard: let it sleep (no impulses, no jitter) until something hits it
    if (b.isSleeping()) {
      this.asleep = true;
      this.readPose();
      this.haveAfter = false;
      if (!this.occupied && !this.auto) { this.engine(dt, 0); return; }
      b.wakeUp();
    }
    this.asleep = false;
    const t = b.translation(), r = b.rotation(), lv = b.linvel(), av = b.angvel();
    _q.set(r.x, r.y, r.z, r.w);
    _p.set(t.x, t.y, t.z);
    _up.set(0, 1, 0).applyQuaternion(_q);
    _fw.set(0, 0, 1).applyQuaternion(_q);
    _lf.set(1, 0, 0).applyQuaternion(_q);
    _lv.set(lv.x, lv.y, lv.z);
    _av.set(av.x, av.y, av.z);
    const wc = b.worldCom();
    _com.set(wc.x, wc.y, wc.z);
    this.readPose();
    // ---- impacts: the velocity change nobody but the contacts explains
    if (this.haveAfter) {
      _v.copy(_lv).sub(this.vAfter);
      _v.y += G * dt;
      const dv = _v.length();
      if (dv > 2.2) this.impact(dv, _v);
    }
    // ---- sink guard: never below the terrain (a patch streamed out under it, or a deep penetration)
    const gy = heightAt(t.x, t.z);
    if (t.y < gy - 0.6 && this.upright > 0.2) {
      this.sinkT += dt;
      if (this.sinkT > 0.1) { _vec.x = t.x; _vec.y = gy + 0.3; _vec.z = t.z; b.setTranslation(_vec, true); if (lv.y < 0) { _vec.x = lv.x; _vec.y = 0; _vec.z = lv.z; b.setLinvel(_vec, true); } this.sinkT = 0; }
    } else this.sinkT = 0;
    // ---- surfaces (staggered: one wheel a step)
    this.surfT = (this.surfT + 1) & 3;
    this.surfaceFor(this.wheels[this.surfT]);
    // ---- suspension
    const m = this.massKg, mq = m / 4;
    let grounded = 0;
    const hb = this.handbrake;
    for (let i = 0; i < 4; i++) {
      const w = this.wheels[i];
      const fr = w.def.front ? 0 : 1;
      const k = SPEC.k[fr], L = SPEC.up + SPEC.down;
      // mount: the wheel centre at full bump, on the body
      _m.copy(w.def.pos).setY(w.def.pos.y + SPEC.up).applyQuaternion(_q).add(_p);
      w.lenPrev = w.len;
      w.hitBody = null;
      let len = L, hit = false;
      if (this.upright > 0.05) {
        _vec.x = _m.x; _vec.y = _m.y; _vec.z = _m.z;
        _q2.copy(_q).multiply(_tqz);
        _rot.x = _q2.x; _rot.y = _q2.y; _rot.z = _q2.z; _rot.w = _q2.w;
        _imp.x = -_up.x; _imp.y = -_up.y; _imp.z = -_up.z;
        const h = physics.world.castShape(_vec, _rot, _imp, this.cyl, 0, L, true, undefined, groups(0xffff, GROUP.GROUND | GROUP.STATIC | GROUP.DYNAMIC), undefined, b);
        if (h) {
          len = Math.max(0, h.time_of_impact);
          hit = true;
          const col = h.collider;
          // World.castShape: witness1 / normal1 are on the hit collider, in world space
          w.normal.set(h.normal1.x, h.normal1.y, h.normal1.z).normalize();
          if (w.normal.dot(_up) < 0) w.normal.negate();
          if (w.normal.dot(_up) < 0.3) w.normal.copy(_up);   // a side touch on a log end: push along the strut
          const par = col.parent();
          if (par && par.isDynamic() && par.handle !== b.handle) w.hitBody = par;
        } else {
          // no collider there (a patch still streaming): the analytic terrain
          const gy2 = heightAt(_m.x, _m.z);
          if (_up.y > 0.4) {
            const d = (_m.y - this.wheelR - gy2) / _up.y;
            if (d < L) {
              len = Math.max(0, d); hit = true;
              const e = 0.5, hx = heightAt(_m.x + e, _m.z) - heightAt(_m.x - e, _m.z), hz = heightAt(_m.x, _m.z + e) - heightAt(_m.x, _m.z - e);
              w.normal.set(-hx / (2 * e), 1, -hz / (2 * e)).normalize();
            }
          }
        }
      }
      // road texture (washboard, stones): the tyre swallows it, so it only shakes the wheel and the eye, not the body
      w.buzz = hit && Math.abs(this.fwdVel.v) > 1 ? (bumpNoise.n2(this.dist * 1.7 + i * 13.1, _m.x * 0.11) * 0.7 + bumpNoise.n2(this.dist * 5.3 + i * 7.7, 3.1) * 0.3) * SURF[w.surface].bump : 0;
      // the tyre and the axle's own mass filter the ground: the wheel follows a bump up quickly, drops into a hole a
      // little slower, so the springs see a road and not every triangle of the terrain at 60 km/h
      if (hit && len < L) {
        const up = len < w.len;
        len = w.len + (len - w.len) * (1 - Math.exp(-dt * (up ? 70 : 30)));
        if (w.len >= L - 1e-4) len = Math.min(len, L - 0.002);   // touchdown from full droop
      }
      w.len = len;
      w.grounded = hit && len < L;
      if (!w.grounded) { w.load = 0; w.drop = SPEC.up - L; continue; }
      grounded++;
      // spring (with preload so the modelled pose is the static ride height) + damper + bump stop
      const pre = (this.massKg * 9.81 * (w.def.front ? 0.54 : 0.46)) / 2;
      const comp = SPEC.up - len;               // + = compressed past the modelled pose
      let F = pre + k * comp;
      const vComp = clamp((w.lenPrev - len) / dt, -2.5, 2.5);
      F += (vComp > 0 ? SPEC.cBump[fr] : SPEC.cReb[fr]) * vComp;
      if (len < 0.04) F += 160000 * (0.04 - len);
      w.load = clamp(F, 0, pre * 6);
      w.drop = SPEC.up - len;
      _hub.copy(_m).addScaledVector(_up, -len);
      w.contact.copy(_hub).addScaledVector(w.normal, -this.wheelR);
    }
    this.airborne = grounded === 0;
    // anti-roll bars: load moves to the more compressed side
    for (let a = 0; a < 2; a++) {
      const L = this.wheels[a * 2], R = this.wheels[a * 2 + 1];
      if (!L.grounded || !R.grounded) continue;
      const d = (SPEC.arb[a]) * (R.len - L.len);   // left more compressed (shorter) -> + to left
      L.load = Math.max(0, L.load + d); R.load = Math.max(0, R.load - d);
    }
    // ---- engine and gearbox -> drive force at the wheels
    const driveTotal = this.engine(dt, grounded);
    let loadSum = 0;
    for (const w of this.wheels) if (w.grounded) loadSum += w.load * (w.def.front ? 0.8 : 1.2);
    // ---- tyres
    const steer = this.wheelAngle;
    // how many grounded wheels brake (the pedal: all; the handbrake and the park pawl: the rear)
    let nBraking = 0, loadAll = 0, loadBrk = 0, gLat = 0, gLong = 0;
    for (const w of this.wheels) {
      if (!w.grounded) continue;
      loadAll += w.load;
      if (this.input.brake > 0.01 || (!w.def.front && (this.handbrake || this.gear === 'P'))) { nBraking++; loadBrk += w.load; }
    }
    loadAll = Math.max(1, loadAll);
    const pull = this.damage.pull;
    const brakeIn = this.input.brake;
    const parkLock = this.gear === 'P';
    let slipSum = 0, slideMax = 0;
    for (let i = 0; i < 4; i++) {
      const w = this.wheels[i];
      w.slide = 0; w.locked = false; w.driveF = 0;
      if (!w.grounded) {
        // free wheel: spins with the drivetrain or coasts down
        const target = (driveTotal !== 0 ? Math.sign(driveTotal) * Math.min(60, Math.abs(this.rpm / 60 * 2 * Math.PI / Math.max(0.5, Math.abs(this.gearRatio() * SPEC.final)))) : w.omega * 0.98);
        w.omega = damp(w.omega, (hb && !w.def.front) || parkLock ? 0 : target, 3, dt);
        w.spin += w.omega * dt;
        continue;
      }
      const n = w.normal;
      // wheel heading on the ground plane
      _f.copy(_fw);
      if (w.def.front) _f.applyAxisAngle(_up, steer);
      _f.addScaledVector(n, -_f.dot(n)).normalize();
      _s.crossVectors(n, _f).normalize();    // left
      // contact point velocity (rigid body) relative to the ground (a log rolling under the wheel moves too)
      _r.copy(w.contact).sub(_com);
      _v.crossVectors(_av, _r).add(_lv);
      if (w.hitBody) { const hv = w.hitBody.linvel(); _v.x -= hv.x; _v.y -= hv.y; _v.z -= hv.z; }
      const vl = _v.dot(_f), vs = _v.dot(_s);
      const S = SURF[w.surface];
      const flat = this.damage.flat === i;
      const mu = S.grip * (1 - 0.18 * this.damage.level) * (flat ? 0.7 : 1);
      const N = w.load, Fmax = mu * N;
      // longitudinal: drive share by load, brakes hold to a stop, rolling resistance and the ground's drag
      const share = loadSum > 0 ? (w.load * (w.def.front ? 0.8 : 1.2)) / loadSum : 0;
      const Fd = driveTotal * share;
      w.driveF = Fd;
      const brakeCap = brakeIn * SPEC.brake * (w.def.front ? SPEC.brakeFront : 1 - SPEC.brakeFront) * 0.5 * (1 - 0.15 * this.damage.level)
        + (!w.def.front && hb ? SPEC.handbrake * 0.5 : 0) + (!w.def.front && parkLock ? 9000 : 0);
      // what one step can take out of the contact's motion along a direction: the body's effective mass there,
      // shared by the wheels on the ground (the contacts sit far below the centre of mass, so rotation counts)
      const mLong = this.effMass(_r, _f) / grounded, mLat = this.effMass(_r, _s) / grounded;
      const hold = -vl * (mLong * grounded / Math.max(1, nBraking)) * 0.95 / dt;
      // standing still on a slope: the tyres hold against the pull of gravity along the ground (static friction;
      // without it a damped grip only ever slows the creep down). The braking wheels take the slope's pull, all
      // four the side-slope's.
      const stick = 1 - smooth(0.25, 1.0, Math.hypot(vl, vs));
      if (stick > 0) {
        _g.set(0, -G * this.massKg, 0).addScaledVector(n, (G * this.massKg) * n.y);
        gLat = -_g.dot(_s) * (N / loadAll) * stick;
        gLong = brakeCap > 0 && loadBrk > 0 ? -_g.dot(_f) * (N / loadBrk) * stick : 0;
      } else { gLat = 0; gLong = 0; }
      let Fx = Fd + clamp(hold + gLong, -brakeCap, brakeCap);
      Fx += -vl * (S.drag + (flat ? 40 : 0)) - Math.sign(vl) * Math.min(1, Math.abs(vl)) * SPEC.roll * N;
      const lockDemand = brakeCap > Fmax * 1.02 && Math.abs(vl) > 0.8;
      // lateral: linear in slip, its damping capped at what one step can take (no low-speed wobble)
      const Ca = S.stiff * N * (w.def.front ? 1 : 1.18);   // a touch more grip behind: it understeers, it doesn't spin
      const cDamp = Math.min(Ca / Math.max(Math.abs(vl), 0.6), (mLat * 0.9) / dt);
      let Fy = -vs * cDamp + gLat;
      if (w.def.front) Fy += pull * N * 0.6 * Math.min(1, Math.abs(vl) / 5);
      // friction circle: past it the tyre slides (and grips a little less while it does)
      let cap = Fmax;
      if (lockDemand) {
        w.locked = true;
        const sl = Math.hypot(vl, vs) || 1;
        Fx = (-vl / sl) * S.slide * Fmax + Fd * 0;
        Fy = (-vs / sl) * S.slide * Fmax;
        cap = Fmax * S.slide;
      }
      const Fm = Math.hypot(Fx, Fy);
      if (Fm > cap) {
        const k2 = (cap * (Fm > cap * 1.25 ? S.slide : 1)) / Fm;
        Fx *= k2; Fy *= k2;
        w.slide = Math.max(Math.abs(vs) * 0.6, Math.abs(Fd) > cap ? Math.abs(vl) * 0.2 + (Math.abs(Fd) - cap) / Math.max(1, N) * 4 : 0) + (w.locked ? Math.abs(vl) : 0);
      }
      slideMax = Math.max(slideMax, w.slide);
      slipSum += Math.abs(vs);
      // apply: tyre forces at the contact patch, the strut force along the body's up at the hub
      _imp.x = (_f.x * Fx + _s.x * Fy) * dt; _imp.y = (_f.y * Fx + _s.y * Fy) * dt; _imp.z = (_f.z * Fx + _s.z * Fy) * dt;
      _pt.x = w.contact.x; _pt.y = w.contact.y; _pt.z = w.contact.z;
      b.applyImpulseAtPoint(_imp, _pt, true);
      _hub.copy(w.contact).addScaledVector(n, this.wheelR);
      _imp.x = _up.x * N * dt; _imp.y = _up.y * N * dt; _imp.z = _up.z * N * dt;
      _pt.x = _hub.x; _pt.y = _hub.y; _pt.z = _hub.z;
      b.applyImpulseAtPoint(_imp, _pt, true);
      // what the wheel stands on is pushed back (logs roll and settle under the tyres)
      if (w.hitBody) {
        _imp.x = -n.x * N * dt * 0.35; _imp.y = -n.y * N * dt * 0.35; _imp.z = -n.z * N * dt * 0.35;
        _pt.x = w.contact.x; _pt.y = w.contact.y; _pt.z = w.contact.z;
        w.hitBody.applyImpulseAtPoint(_imp, _pt, true);
      }
      // wheel spin: rolls with the ground, spins up past the grip, stops when locked
      const roll = vl / this.wheelR;
      const spinUp = Math.abs(Fd) > cap ? Math.sign(Fd) * Math.min(25, (Math.abs(Fd) - cap) / Math.max(200, N) * 30) : 0;
      w.omega = w.locked || (parkLock && !w.def.front) ? 0 : damp(w.omega, roll + spinUp, 12, dt);
      w.spin += w.omega * dt;
    }
    this.slip = slideMax;
    // ---- air: drag, and a little help to keep the nose level over jumps (the driver lifts off)
    const sp = _lv.length();
    if (sp > 0.5) {
      const k = 0.5 * 1.2 * SPEC.cdA * sp * dt;
      _imp.x = -_lv.x * k; _imp.y = -_lv.y * k * 0.3; _imp.z = -_lv.z * k;
      b.applyImpulse(_imp, true);
    }
    // water: drag and some lift
    this.inWater = clamp((WORLD.waterY - gy) / 0.9, 0, 1);
    if (this.inWater > 0.05) {
      const k = this.inWater * 900 * dt;
      _imp.x = -_lv.x * k; _imp.y = (this.inWater * 0.18 * m * G * dt) - _lv.y * k; _imp.z = -_lv.z * k;
      b.applyImpulse(_imp, true);
    }
    // ---- caps: never spin up like a top or leave at orbital velocity
    const avl = _av.length();
    if (avl > 5) { _vec.x = av.x * 5 / avl; _vec.y = av.y * 5 / avl; _vec.z = av.z * 5 / avl; b.setAngvel(_vec, true); }
    if (sp > 42) { const k = 42 / sp; _vec.x = lv.x * k; _vec.y = lv.y * k; _vec.z = lv.z * k; b.setLinvel(_vec, true); }
    // remember what our own forces left, to see what the contacts add next step
    const la = b.linvel();
    this.vAfter.set(la.x, la.y, la.z);
    this.haveAfter = true;
    // ---- bookkeeping for the old fields and the effects
    const vNow = this.fwdVel.v;
    this.accLong = damp(this.accLong, (vNow - this.lastV) / dt, 8, dt);
    this.lastV = vNow;
    this.accLat = damp(this.accLat, vNow * this.yawRate, 8, dt);
    this.dist += Math.abs(vNow) * dt;
    let bumpK = 0;
    for (let i = 0; i < 4; i++) {
      const w = this.wheels[i];
      this.wheelSpin[i] = w.spin;
      this.wheelDrop[i] = w.drop + w.buzz;
      bumpK = Math.max(bumpK, Math.abs(w.len - w.lenPrev) / dt);
    }
    let buzz = 0;
    for (const w of this.wheels) buzz = Math.max(buzz, Math.abs(w.buzz));
    this.bump = clamp(bumpK * 0.5 - 0.15 + buzz * 25, 0, 1.5);
    if (bumpK > 1.6) this.onBump?.(clamp(bumpK * 0.25, 0, 1));
    this.lastLat = slipSum;
    // the most-used surface (sound, dust)
    let cnt = 0;
    for (const w of this.wheels) if (w.surface === this.wheels[0].surface) cnt++;
    this.surface = cnt >= 2 ? this.wheels[0].surface : this.wheels[2].surface;
    // parked + empty: count to sleep
    const still = sp < 0.1 && avl < 0.08 && grounded >= 3;
    this.stillT = still && !this.occupied && !this.auto && (this.handbrake || this.gear === 'P') ? this.stillT + dt : 0;
    // (resting partly on the frame on a mound, the solver's push-back reads as a few cm/s: still counts as still)
    if (this.stillT > 1.2) { b.sleep(); this.asleep = true; this.stillT = 0; this.haveAfter = false; }
  }

  // ------------------------------------------------------------------------------------------------ engine
  /** rpm, gearbox, fuel, coolant; returns the total drive force at the ground (N, along the truck) */
  private engine(dt: number, grounded: number): number {
    const inp = this.input, dmg = this.damage;
    const speed = Math.abs(this.fwdVel.v);
    // steering: quick in the yard, calm at speed, heavier with logs on; the rack moves at a finite rate
    const maxA = this.steerLimit(speed);
    const target = clamp(inp.steer * maxA, -SPEC.maxSteer, SPEC.maxSteer);
    const rate = 2.4 / (1 + this.loadK * 0.4);
    this.wheelAngle += clamp(target - this.wheelAngle, -rate * dt, rate * dt);
    const on = this.engineOn;
    const ratio = this.gearRatio();
    const total = ratio * SPEC.final;
    const R = this.wheelR;
    // driven wheel speed (the grounded ones; airborne, the drivetrain is free)
    let ws = 0, wn = 0;
    for (const w of this.wheels) if (w.grounded) { ws += w.omega; wn++; }
    const wheelOmega = wn ? ws / wn : this.fwdVel.v / R;
    const wheelRpm = (wheelOmega * 60) / (2 * Math.PI);
    let throttle = on && this.fuel > 0 ? inp.throttle : 0;
    this.shiftTimer = Math.max(0, this.shiftTimer - dt);
    if (this.shiftTimer > 0) throttle *= 0.25;
    const health = 0.45 + 0.55 * dmg.engine;
    let driveF = 0, targetRpm = 0;
    if (on && total !== 0) {
      const coupled = Math.abs(wheelRpm * total);
      const stall = 1050 + throttle * 1250;
      const slipping = coupled < stall;
      targetRpm = slipping ? Math.max(coupled, lerp(SPEC.idle, stall, Math.min(1, throttle * 1.3))) : coupled;
      let tq = torqueAt(this.rpm) * throttle * health * (1 - 0.2 * dmg.level);
      if (this.rpm > SPEC.limiter) tq = 0;
      if (!slipping) tq -= (1 - throttle) * (16 + this.rpm * 0.007);   // engine braking
      const mult = slipping ? lerp(2.0, 1, coupled / stall) : 1;     // the converter multiplies torque at a stall
      driveF = (tq * mult * total * SPEC.eff) / R;
      if (slipping && throttle < 0.05 && this.input.brake < 0.05) driveF += Math.sign(total) * 650 * (1 - Math.min(1, speed / 2)); // idle creep
    } else if (on) targetRpm = SPEC.idle + throttle * (SPEC.redline - SPEC.idle) * 0.95;
    // the automatic: early shifts cruising, holds gears under load, uphill and with logs on
    if ((this.gear === 'D' || this.gear === '2' || this.gear === '1') && on && grounded > 0) {
      const top = this.gear === 'D' ? 4 : this.gear === '2' ? 2 : 1;
      const hill = clamp(this.groundPitch * 6 + this.loadK * 0.15, 0, 0.45);
      const up = lerp(2000, 4200, clamp(inp.throttle + hill, 0, 1));
      const dn = lerp(1100, 2300, clamp(inp.throttle + hill, 0, 1));
      // the box reads road speed (a locked wheel under hard braking mustn't drop it into first at 50 km/h)
      const rpmNow = Math.abs((this.fwdVel.v / R) * (60 / (2 * Math.PI)) * SPEC.ratios[this.autoGear - 1] * SPEC.final);
      if (this.autoGear > top) { this.autoGear = top; this.shiftTimer = 0.25; this.onShift?.(this.autoGear); }
      else if (rpmNow > up && this.autoGear < top && this.shiftTimer <= 0) { this.autoGear++; this.shiftTimer = 0.35; this.onShift?.(this.autoGear); }
      else if (rpmNow < dn && this.autoGear > 1 && this.shiftTimer <= 0) { this.autoGear--; this.shiftTimer = 0.25; this.onShift?.(this.autoGear); }
    }
    if (!(this.gear === 'D' || this.gear === '2' || this.gear === '1')) this.autoGear = 1;
    const rpmRate = targetRpm > this.rpm ? 4200 : 2800;
    if (on) this.rpm += clamp(targetRpm - this.rpm, -rpmRate * dt, rpmRate * dt);
    else this.rpm = Math.max(0, this.rpm - 2600 * dt);
    this.rpm = clamp(this.rpm, 0, SPEC.limiter + 150);
    if (on && this.rpm > SPEC.limiter) this.rpm -= 300; // the limiter's stutter
    this.engineLoad = damp(this.engineLoad, throttle, 8, dt);
    if (this.handbrake && speed < 1.5) driveF *= 0.15;
    // fuel (about two hours of hard driving in a tank) and the coolant
    if (on) this.fuel = Math.max(0, this.fuel - dt * (0.000012 + this.engineLoad * this.rpm * 0.000000018));
    const tT = on ? 88 + (1 - dmg.engine) * 40 + this.engineLoad * 4 : 12;
    this.coolant = damp(this.coolant, tT, on ? 0.012 + this.engineLoad * 0.01 : 0.004, dt);
    if (on && this.fuel <= 0) { this.engineOn = false; }
    return driveF;
  }

  // ------------------------------------------------------------------------------------------------ helpers
  private surfaceFor(w: WheelState): void {
    _w.copy(w.def.pos).applyQuaternion(_q).add(_p);
    const ri = roadInfo(_w.x, _w.z);
    const gy = heightAt(_w.x, _w.z);
    if (WORLD.waterY - gy > 0.15) { w.surface = 'water'; return; }
    const half = ri.road >= 0 ? ri.w : 0;
    const off = ri.road >= 0 ? clamp((ri.d + 0.6 - half) / 1.0, 0, 1) : 1;
    if (w === this.wheels[0]) this.offRoad = off;
    if (off < 0.5) { w.surface = ri.id === 'main_street' ? 'asphalt' : ri.id === 'highway' || ri.id === 'cabin_road' ? 'gravel' : 'dirt'; return; }
    if (WORLD.waterY - gy > -0.6) { w.surface = 'mud'; return; }
    if (ri.road >= 0 && ri.d < half + 3) { w.surface = 'dirt'; return; }
    // the bush: grass in the open, scrub where it's rough
    const n = bumpNoise.n2(_w.x * 0.05, _w.z * 0.05);
    w.surface = n > 0.25 ? 'bush' : 'grass';
  }

  /** a hard contact: find where (the chassis contact with the deepest penetration) and tell the truck */
  private impact(dv: number, dir: THREE.Vector3): void {
    const b = this.body!;
    let best = -1;
    const pt = _t.set(0, 0, 0), nrm = _tq.copy(dir).normalize();
    for (const c of this.cols) {
      physics.world.contactPairsWith(c, (other) => {
        if (other.parent()?.handle === b.handle) return;
        physics.world.contactPair(c, other, (man, flipped) => {
          const n = man.numSolverContacts();
          if (!n) return;
          const p = man.solverContactPoint(0);
          const nn = man.normal();
          // normal points from collider 1 to 2: we want it pointing out of the obstacle, toward the truck
          const s = flipped ? 1 : -1;
          const depth = -man.contactDist(0);
          if (p && depth > best) { best = depth; pt.set(p.x, p.y, p.z); nrm.set(nn.x * s, nn.y * s, nn.z * s); }
        });
      });
    }
    if (best < 0) { pt.copy(this.pos).y += 0.8; }
    const landing = this.upright > 0.6 && nrm.y > 0.75;
    this.onImpact?.(dv, pt, nrm, landing);
  }

  // ------------------------------------------------------------------------------------------------ autopilot
  setAutopilot(spec: AutopilotSpec | null): void {
    if (!spec) { this.auto = null; this.autoPath = null; return; }
    const p = roadPath(spec.road);
    if (!p) { this.auto = null; return; }
    this.autoPath = p;
    // where we are on it: the nearest point of the whole road (the truck may be anywhere along it)
    let t = spec.from ?? 0;
    if (spec.from === undefined) {
      let best = 1e18;
      for (let i = 0; i < p.pts.length; i++) { const q = p.pts[i], d = (q.x - this.pos.x) ** 2 + (q.z - this.pos.z) ** 2; if (d < best) { best = d; t = p.s[i]; } }
    }
    this.auto = { ...spec, t, done: false };
    this.stuckT = 0;
    this.body?.wakeUp();
  }

  private autopilotStep(dt: number): void {
    const a = this.auto!, p = this.autoPath!;
    const dir = a.reverse ? -1 : 1;
    a.t = roadProject(p, this.pos.x, this.pos.z, a.t);
    const speed = Math.abs(this.fwdVel.v);
    const look = 5 + speed * 0.75;
    roadAt(p, a.t + dir * look, _t, _tq);
    _tq.multiplyScalar(dir);
    const lane = a.lane ?? (a.road === 'highway' ? 1.7 : 0.55);
    const hd = Math.atan2(_tq.x, _tq.z);
    _t.x -= Math.cos(hd) * lane; _t.z -= -Math.sin(hd) * lane;
    const fw = this.forward(_f), lf = this.left(_r);
    const dx = _t.x - this.pos.x, dz = _t.z - this.pos.z;
    const x = dx * lf.x + dz * lf.z, z = dx * fw.x + dz * fw.z;
    const ld = Math.max(0.5, Math.hypot(x, z));
    const curv = (2 * x) / (ld * ld);
    const L = 2.9;
    const wheel = Math.atan(curv * L);
    const maxA = this.steerLimit(speed);
    this.input.steer = clamp(wheel / Math.max(0.03, maxA), -1, 1);
    let vT = a.speed ?? 13;
    const end = a.to ?? (a.reverse ? 0 : p.len);
    const dist = (end - a.t) * dir;
    if (!a.through) vT = Math.min(vT, Math.sqrt(Math.max(0, 2 * 2.2 * Math.max(0, dist - 1))));
    else vT = Math.min(vT, Math.sqrt(36 + 2 * 2.4 * Math.max(0, dist - 2)));
    roadAt(p, a.t, _p, _t);
    roadAt(p, a.t + dir * (14 + speed * 1.2), _p, _tq);
    const ang = Math.acos(clamp(_t.dot(_tq), -1, 1));
    vT = Math.min(vT, Math.max(5, 27 - ang * 26));
    const err = vT - this.fwdVel.v;
    this.gear = 'D';
    this.handbrake = false;
    this.input.throttle = clamp(err * 0.55 + (err > 0 ? 0.15 : 0), 0, 1);
    this.input.brake = clamp(-err * 0.35, 0, 0.55);   // a chauffeur's brake: firm, never locking the wheels
    // stuck (a log across the road, a ditch): after a while, lift it back onto the road a few metres on
    this.stuckT = vT > 2 && speed < 0.6 ? this.stuckT + dt : 0;
    if (this.stuckT > 3.5 && this.body) {
      this.stuckT = 0;
      roadAt(p, a.t + dir * 4, _p, _tq);
      _tq.multiplyScalar(dir);
      this.place(_p.x - Math.cos(Math.atan2(_tq.x, _tq.z)) * lane, _p.z + Math.sin(Math.atan2(_tq.x, _tq.z)) * lane, Math.atan2(_tq.x, _tq.z));
      this.v = 4;
    }
    if (a.through && dist <= 2.5) a.done = true;
    else if (dist <= 1.2 && speed < 0.4) { this.input.throttle = 0; this.input.brake = 1; a.done = true; }
  }

  get sleeping(): boolean { return this.asleep; }

  /**
   * the most the front wheels turn at this speed: full lock in the yard, and at speed no more than asks the tyres for
   * a little past their grip (a keyboard can't saw the wheel into a slide you can't catch; the handbrake still can)
   */
  steerLimit(speed: number): number {
    const L = 2.9, aMax = 7.2 + this.slipAssist;
    return Math.min(SPEC.maxSteer, Math.atan((aMax * L) / Math.max(1, speed * speed)) + 0.035);
  }
  /** extra steering past the grip (m/s2): the handbrake opens it up for a slide */
  slipAssist = 0;

  /** effective mass of the body at offset r (from the CoM, world) along unit direction d (world) */
  private effMass(r: THREE.Vector3, d: THREE.Vector3): number {
    _em.crossVectors(r, d).applyQuaternion(_qi.copy(_q).invert());
    const I = this.inertia;
    return 1 / (1 / this.massKg + (_em.x * _em.x) / I.x + (_em.y * _em.y) / I.y + (_em.z * _em.z) / I.z);
  }
}

const _em = new THREE.Vector3(), _qi = new THREE.Quaternion(), _g = new THREE.Vector3();
const _tqz = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.PI / 2);
