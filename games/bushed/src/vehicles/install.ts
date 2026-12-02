// installTruck(game): the per-frame side of the pickup (call once after the 'jeep' boot step; main.ts does).
//   * the cab's 3D controls (./cab.ts), the driver's hands on the wheel (./driverhands.ts), the radio (./radio.ts),
//     mirrors that reflect (./mirrors.ts, by quality)
//   * the cameras: the driver's seat with a lived-in feel (engine tremor, road sway, the head trailing fast turns and
//     leaning into them, braking dip, bump jolts, a flinch on impacts, the neck keeping the horizon steadier than the
//     cab), a chase camera (C) that swings wide in turns and never goes through the ground, and the moves in and out
//     of the seat through the driver's door
//   * keys while driving: C camera, L light bar, K work lights, G horn, X hazards, H lights (game.ts), R (hold) to
//     right it after a roll; W with the engine off turns the key, the lever follows the pedals (hold S at a stop for R)
//   * engine sound, repair jobs, winch and unload animations
//   * the repair parts join the item catalogue (TRUCK_ITEMS) when items.ts doesn't list them
import * as THREE from 'three';
import { input } from '../core/input';
import { hud } from '../ui/hud';
import { floatText } from '../ui/float';
import { audio } from '../audio/audio';
import { Noise } from '../core/noise';
import { ITEMS } from '../game/items';
import { physics, GROUP } from '../physics/physics';
import { heightAt } from '../world/layout';
import { TRUCK_ITEMS } from './truckitems';
import { Truck } from './truck';
import { Cab } from './cab';
import { DriverHands } from './driverhands';
import { TruckRadio } from './radio';
import { Mirrors } from './mirrors';

const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));
const ease = (t: number) => t * t * (3 - 2 * t);
const nz = new Noise(4242);
const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _q3 = new THREE.Quaternion(), _e = new THREE.Euler();
const _v = new THREE.Vector3(), _o = new THREE.Vector3(), _w = new THREE.Vector3(), _d = new THREE.Vector3();
const IDQ = new THREE.Quaternion();
const Y = new THREE.Vector3(0, 1, 0);

export function installTruck(game: any): Truck | null {
  for (const [k, d] of Object.entries(TRUCK_ITEMS)) if (!ITEMS[k]) ITEMS[k] = d;
  const truck = game.jeep as Truck | null;
  if (!(truck instanceof Truck) || !truck.phys) return null;
  truck.cargo.game = game;
  game.truck = truck;
  truck.lowQuality = game.quality?.name === 'low';
  truck.env.gl = game.R?.gl ?? null;
  // ---- the cab: controls, hands, radio, mirrors
  const cab = new Cab(truck);
  const hands = new DriverHands(truck);
  const radio = new TruckRadio(truck);
  cab.hands = hands; cab.radio = radio;
  truck.cab = cab; truck.radio = radio; truck.hands = hands;
  const qn = game.quality?.name ?? 'high';
  const mirrors = game.R?.gl ? new Mirrors(truck, game.R.gl, game.scene, qn === 'low' ? 0 : qn === 'medium' ? 3 : 2, qn === 'ultra' ? 176 : qn === 'high' ? 144 : 112) : null;
  truck.mirrors = mirrors;
  truck.onWantStart = () => cab.turnKey();
  truck.onWantShift = (g) => cab.shiftTo(g);
  const feel = { t: 0, lastYaw: null as number | null, yawRate: 0, lag: 0, lean: 0, dip: 0, kick: 0, kickV: 0, flinch: 0, flinchV: 0 };
  const chase = { pos: new THREE.Vector3(), vel: new THREE.Vector3(), look: new THREE.Vector3(), init: false, idle: 0, side: 0 };
  let hinted = false, hornT = 0, recoverHold = 0;
  truck.onCollision = (c) => {
    const k = clamp(c.speed / 9, 0.15, 1);
    feel.flinchV += k * 2.5;
    if (truck.occupied) { game.player?.addShake?.(k * 0.8); if (c.speed > 6 && game.R) game.R.fx.damage = Math.max(game.R.fx.damage ?? 0, k * 0.6); }
  };
  truck.phys.onBump = (k) => { feel.kickV -= k * 0.35; if (k > 0.55 && Math.random() < 0.5) audio.play('veh_suspension', { pos: truck.root.position, vol: 0.25 + k * 0.3 }); };
  truck.events.on('enter', () => {
    if (!hinted && !truck.autopiloting) {
      hinted = true;
      setTimeout(() => floatText.toast('W/S drive · A/D steer · Space handbrake · E get out · click the dash (key, lever, lights, radio) · C view', 'pin', 7), 900);
    }
  });

  const driveCam = (dt: number, seated: boolean): void => {
    const cam = game.camera as THREE.PerspectiveCamera;
    const P = truck.phys;
    // ---- getting in / out: the camera moves through the door
    if (truck.transition >= 0) {
      truck.transition = Math.min(1, truck.transition + dt / (truck.transDir > 0 ? 0.85 : 0.6));
      const k = ease(truck.transition);
      const door = truck.doorWorld(_d);
      door.y = Math.max(door.y + 0.65, heightAt(door.x, door.z) + 1.5);
      if (truck.transDir > 0) {
        // from where you stood, past the door, down into the seat
        const eye = truck.eye(_w);
        bez(truck.enterFrom, door, eye, k, cam.position);
        seatQuat(truck, game.player, _q, 0);
        cam.quaternion.copy(truck.enterQ).slerp(_q, ease(clamp(k * 1.3 - 0.15, 0, 1)));
      } else {
        const pl = game.player;
        _w.copy(truck.exitTo); _w.y += 1.62;
        bez(truck.enterFrom, door, _w, k, cam.position);
        _q.setFromEuler(_e.set(pl.pitch, pl.yaw, 0, 'YXZ'));
        cam.quaternion.copy(truck.enterQ).slerp(_q, k);
      }
      if (truck.transition >= 1) truck.transition = -1;
      if (Math.abs(cam.fov - 68) > 0.05) { cam.fov = damp(cam.fov, 68, 6, dt); cam.updateProjectionMatrix(); }
      return;
    }
    // ---- the drive cameras
    if (!seated || !truck.cameraEnabled) { feel.lastYaw = null; chase.init = false; return; }
    feel.t += dt;
    const kmh = Math.abs(P.v) * 3.6;
    if (truck.camMode === 'chase') { chaseCam(truck, game, cam, chase, dt, kmh); return; }
    const o = _o.set(0, 0, 0);
    let yaw = 0, pitch = 0, roll = 0;
    if (truck.running) {
      const trem = (0.0004 + Math.min(kmh, 90) * 0.000004) * (P.damage.engine < 0.6 ? 2.2 : 1);
      o.x += nz.n2(feel.t * 23, 1.7) * trem; o.y += nz.n2(feel.t * 29, 5.3) * trem;
    }
    const sway = Math.min(kmh / 50, 1.3) * (P.surface === 'gravel' ? 0.8 : 1.3);
    o.x += nz.n2(feel.t * 0.9, 11.1) * 0.004 * sway;
    o.y += nz.n2(feel.t * 1.7, 2.9) * 0.0026 * sway;
    roll += nz.n2(feel.t * 0.6, 7.7) * 0.002 * sway;
    // yaw rate of the cab, smoothed: the head trails the turn and leans into it
    const y = P.yaw;
    if (feel.lastYaw !== null) {
      let d = y - feel.lastYaw;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      feel.yawRate = damp(feel.yawRate, clamp(d / Math.max(dt, 1e-3), -3, 3), 6, dt);
    }
    feel.lastYaw = y;
    feel.lag = damp(feel.lag, clamp(-feel.yawRate * 0.035 * (kmh > 8 ? 1 : kmh / 8), -0.045, 0.045), 4, dt);
    feel.lean = damp(feel.lean, clamp(feel.yawRate * Math.min(kmh, 80) * 0.0004, -0.03, 0.03), 3, dt);
    // the eyes look a little into the bend (where you'll be in a second)
    yaw += feel.lag + clamp(P.wheelAngle * 0.35 * Math.min(1, kmh / 25), -0.12, 0.12);
    roll += feel.lean; o.x += feel.lean * 0.4;
    feel.dip = damp(feel.dip, clamp(-P.accLong * 0.006, -0.03, 0.04), 5, dt);
    pitch -= feel.dip; o.z += feel.dip * 0.6;
    feel.kickV += (-feel.kick * 160 - feel.kickV * 14) * dt;
    feel.kick += feel.kickV * dt;
    o.y += feel.kick * 0.06; pitch += feel.kick * 0.03;
    feel.flinchV += (-feel.flinch * 120 - feel.flinchV * 16) * dt;
    feel.flinch += feel.flinchV * dt;
    o.z += feel.flinch * 0.05; o.y += feel.flinch * 0.015; pitch += feel.flinch * 0.04;
    const fovT = 68 + Math.min(kmh, 110) * 0.03 - feel.flinch * 3;
    if (Math.abs(cam.fov - fovT) > 0.05) { cam.fov = damp(cam.fov, fovT, 3, dt); cam.updateProjectionMatrix(); }
    truck.eye(cam.position);
    _v.copy(o).applyQuaternion(truck.root.quaternion);
    cam.position.add(_v);
    seatQuat(truck, game.player, cam.quaternion, 0.55, pitch, yaw, roll);
    const pl = game.player;
    pl.pos.set(cam.position.x, cam.position.y - 1.2, cam.position.z);
  };

  game.updaters.push((dt: number) => {
    if (!truck.body) return;
    const cam = game.camera as THREE.PerspectiveCamera;
    truck.frame(dt, cam);
    truck.damage.frame(dt);
    truck.cargo.frame(dt);
    const seated = game.mode === 'drive' && truck.occupied;
    // ---- keys
    if (seated && truck.transition < 0) {
      if (input.pressed('KeyL')) { truck.lightBar = !truck.lightBar; audio.play('flashlight_click', { vol: 0.5 }); }
      if (input.pressed('KeyK')) { truck.workLights = !truck.workLights; audio.play('flashlight_click', { vol: 0.5 }); }
      if (input.pressed('KeyX')) truck.damage.hazards = !truck.damage.hazards;
      if (input.pressed('KeyC')) { truck.camMode = truck.camMode === 'cab' ? 'chase' : 'cab'; chase.init = false; }
      hornT -= dt;
      if (input.held('KeyG') && hornT <= 0) { hornT = 0.55; audio.play('veh_horn', { pos: truck.root.position, vol: 0.9 }); game.events?.emit?.('horn', truck.root.position); }
      if (!truck.running && input.pressed('KeyR') && !truck.isFlipped) cab.turnKey();
      if (truck.isFlipped) {
        recoverHold = input.held('KeyR') ? recoverHold + dt : 0;
        if (recoverHold > 0.8) { recoverHold = 0; truck.recover(); }
      }
    }
    driveCam(dt, seated);
    // ---- the cab, the hands, the radio, the mirrors (after the camera: the dash is aimed at from where you look)
    cam.updateMatrixWorld();
    const camIn = seated && truck.cameraEnabled && truck.camMode === 'cab';
    const dark = clamp((game.sky?.darkness ?? 0) * 1.4, 0, 1);
    cab.update(dt, cam, seated && camIn, dark);
    hands.update(dt, (camIn && (truck.transition < 0 || (truck.transDir > 0 && truck.transition > 0.55))) || (seated && !truck.cameraEnabled && cam.position.distanceTo(truck.eye(_v)) < 0.4));
    radio.update(dt, game.hour ?? 12, seated);
    mirrors?.update(camIn && truck.transition < 0);
  });
  // the dash's word and dot after the game's HUD block
  game.lateUpdaters?.push(() => {
    cab.hud(game.mode === 'drive' && truck.occupied && truck.camMode === 'cab');
    if (recoverHold > 0) hud.setCharge(clamp(recoverHold / 0.8, 0, 1));
  });
  return truck;
}

/** quadratic bezier a -> (via c) -> b */
function bez(a: THREE.Vector3, c: THREE.Vector3, b: THREE.Vector3, t: number, out: THREE.Vector3): THREE.Vector3 {
  const u = 1 - t;
  return out.set(u * u * a.x + 2 * u * t * c.x + t * t * b.x, u * u * a.y + 2 * u * t * c.y + t * t * b.y, u * u * a.z + 2 * u * t * c.z + t * t * b.z);
}

/** the driver's view: the cab's heading, and its tilt softened by the neck (neck 0: all of it; 0.55: ~60 % of it) */
function seatQuat(truck: Truck, pl: { yaw: number; pitch: number }, out: THREE.Quaternion, neck: number, dp = 0, dy = 0, dr = 0): THREE.Quaternion {
  const rq = truck.root.quaternion;
  _v.set(0, 0, 1).applyQuaternion(rq);
  _q2.setFromAxisAngle(Y, Math.atan2(_v.x, _v.z));     // heading only
  _q3.copy(_q2).invert().multiply(rq);                  // the tilt (pitch and roll) in the heading frame
  _q3.copy(IDQ).slerp(_q3, 1 - neck * 0.73);
  out.copy(_q2).multiply(_q3).multiply(_q.setFromEuler(_e.set(pl.pitch + dp, Math.PI + pl.yaw + dy, dr, 'YXZ')));
  return out;
}

/** the chase camera: behind and above, swinging wide in turns, looking ahead; mouse orbits, it drifts back */
function chaseCam(truck: Truck, game: any, cam: THREE.PerspectiveCamera, C: { pos: THREE.Vector3; vel: THREE.Vector3; look: THREE.Vector3; init: boolean; idle: number; side: number }, dt: number, kmh: number): void {
  const P = truck.phys, pl = game.player;
  if (input.mouseDX || input.mouseDY) C.idle = 0; else C.idle += dt;
  if (C.idle > 2.2) { pl.yaw = damp(pl.yaw, 0, 1.5, dt); pl.pitch = damp(pl.pitch, -0.08, 1.5, dt); }
  const hy = P.yaw + Math.PI + pl.yaw;
  C.side = damp(C.side, clamp(-P.yawRate * 0.9, -1.4, 1.4), 2, dt);
  const dist = 7.2 + Math.min(kmh, 100) * 0.02, h = 2.3 - pl.pitch * 3;
  const want = _w.set(Math.sin(hy + C.side * 0.25) * dist, h, Math.cos(hy + C.side * 0.25) * dist).add(truck.root.position);
  want.y = Math.max(want.y, heightAt(want.x, want.z) + 0.9);
  const look = _d.copy(truck.root.position).add(_v.set(0, 1.3, 0)).addScaledVector(_o.set(Math.sin(P.yaw), 0, Math.cos(P.yaw)), 2 + Math.min(kmh, 80) * 0.05);
  // never through a tree, a rock or a wall: pull in along the line from the truck
  _o.copy(want).sub(look);
  const len = _o.length();
  _o.normalize();
  const hit = physics.ray(look, _o, len, GROUP.STATIC | GROUP.GROUND);
  if (hit) want.copy(look).addScaledVector(_o, Math.max(1.5, hit.toi - 0.35));
  if (!C.init) { C.pos.copy(want); C.vel.set(0, 0, 0); C.look.copy(look); C.init = true; }
  // lead the target by the truck's motion so the spring doesn't trail at speed
  const bv = truck.body.linvel();
  want.x += bv.x * 0.12; want.z += bv.z * 0.12;
  const om = 10, z = 1;
  _o.copy(want).sub(C.pos).multiplyScalar(om * om).addScaledVector(C.vel, -2 * z * om);
  C.vel.addScaledVector(_o, dt);
  C.pos.addScaledVector(C.vel, dt);
  C.look.lerp(look, 1 - Math.exp(-dt * 10));
  cam.position.copy(C.pos);
  cam.lookAt(C.look);
  const fovT = 62 + Math.min(kmh, 110) * 0.06;
  if (Math.abs(cam.fov - fovT) > 0.05) { cam.fov = damp(cam.fov, fovT, 3, dt); cam.updateProjectionMatrix(); }
  pl.pos.set(truck.root.position.x, truck.root.position.y, truck.root.position.z);
}
