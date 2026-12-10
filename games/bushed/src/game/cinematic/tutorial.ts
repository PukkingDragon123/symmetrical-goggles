// Boogle Maps' driving lesson: Boog, from the phone on the dash, teaches you the truck.
// r13-opening: roadLesson (the end of this file) is the lesson now: at the far end of the logging road in, no town.
// The round-12 drivingLesson below (out of Grosnez to Pruneau's) is kept for when the town comes back.
// Every step waits for you to really do it, read off the vehicle (truck.running / .phys.gear / .phys.handbrake /
// .headlights / .speed and truck.events 'ignition' and 'gear'), with a reminder now and then if you don't:
//   the key -> the lever into D -> gas down Main Street -> brake at the stop sign -> the handbrake while you wait ->
//   left onto Hwy 11 -> headlights as the sun goes -> the pavement ends at the town limit -> the mustard line to
//   Kettle Lake and Pruneau's store. Each step is the objective line (src/ui/objectives.ts) while it lasts.
// Lines are goofy and warm, with something faintly off about them.
import * as THREE from 'three';
import type { Game } from '../game';
import type { Director } from '../director';
import { SPOTS, heightAt, roadInfo } from '../../world/layout';
import { input } from '../../core/input';
import { setObjective, completeObjective } from '../../ui/objectives';
import { MX } from '../../places/town';
import type { Phone } from '../../phone';
import type { BoogPose } from '../../phone/boog';
import { vehicleOf, storePark } from './opening';
import { roadPath, arrivalRoad, type P2 } from './pilot'; // r13-opening: arrivalRoad
import { env } from './scene'; // r13-opening

interface Veh {
  root: THREE.Object3D; speed: number; running: boolean; headlights: boolean; occupied?: boolean;
  phys?: { gear?: string; handbrake?: boolean };
  events?: { on?(k: string, fn: (e: { on?: boolean; gear?: string }) => void): (() => void) | void };
}

const KICK = 'Boogle Maps · leçon de conduite';
const STOP_Z = -600.85;

/** the route out of town to Pruneau's: down Main Street in the right-hand lane, left onto the highway's eastbound
 *  lane, along the gravel to the store and into its lot */
export function routeToStore(g: Game, from: P2): P2[] {
  const lane = 1.7;
  const pts: P2[] = [from, { x: MX - 1.8, z: from.z + 8 }, { x: MX - 1.8, z: -603 }, { x: MX - 0.4, z: -598.4 }, { x: MX + 3, z: -596.6 }];
  const tJ = roadInfo(MX + 6, -594.5).t, tS = roadInfo(SPOTS.store.x - 30, SPOTS.store.z - 38).t;
  const hw = roadPath('highway', tJ, tS, 6);
  hw.forEach((p, i) => {
    const a = hw[Math.max(0, i - 1)], b = hw[Math.min(hw.length - 1, i + 1)];
    const dx = b.x - a.x, dz = b.z - a.z, l = Math.hypot(dx, dz) || 1;
    pts.push({ x: p.x - (dz / l) * lane, z: p.z + (dx / l) * lane });
  });
  // into the store's lot, nose to the porch
  const park = storePark(g);
  const back = 9, pre = { x: park.x - Math.sin(park.heading) * back, z: park.z - Math.cos(park.heading) * back };
  const last = pts[pts.length - 1];
  for (let k = 1; k <= 5; k++) {
    const t = k / 5, u = 1 - t, cx = (last.x + pre.x) / 2 + 6, cz = last.z;
    pts.push({ x: u * u * last.x + 2 * u * t * cx + t * t * pre.x, z: u * u * last.z + 2 * u * t * cz + t * t * pre.z });
  }
  pts.push({ x: park.x, z: park.z });
  return pts;
}

/** the lesson; resolves when you've arrived at Pruneau's (or when the lesson is skipped with ?play) */
export async function drivingLesson(g: Game, d: Director, phone: Phone): Promise<void> {
  const v = vehicleOf(g) as unknown as Veh | null;
  if (!v) return;
  const maps = phone.apps.maps;
  phone.pinned = true;
  let gearEv = '', ignEv = false;
  const offs: (() => void)[] = [];
  const offA = v.events?.on?.('gear', (e) => { gearEv = e?.gear ?? gearEv; });
  const offB = v.events?.on?.('ignition', (e) => { if (e?.on) ignEv = true; });
  if (typeof offA === 'function') offs.push(offA);
  if (typeof offB === 'function') offs.push(offB);
  const gear = (): string => v.phys?.gear ?? (gearEv || (v.speed < -0.3 ? 'R' : v.speed > 0.3 ? 'D' : 'P'));
  const fwd = new THREE.Vector3();
  const heading = () => { fwd.set(0, 0, 1).applyQuaternion(v.root.quaternion); return fwd; };
  const inCab = () => g.mode === 'drive' && v.occupied !== false;
  const say = (text: string, pose: BoogPose = 'talk') => maps.say(text, { pose });
  const lesson = { t: 0 };
  const tick = (dt: number) => { lesson.t += dt; };
  g.updaters.push(tick);

  /** wait for `cond` while you're in the truck; nag with the reminders every so often; get back in if you got out */
  const step = async (cond: () => boolean, nags: string[], every = 14, nagPose: BoogPose = 'point'): Promise<void> => {
    let n = 0, next = lesson.t + every, out = false;
    await d.until(() => {
      if (!inCab()) {
        if (!out) { out = true; void say('Hey! Come back! The truck misses you. I miss you. We all miss you.', 'wipe'); setObjective({ id: 'tut:back', kicker: KICK, text: 'Get back in the truck', target: v.root, reach: 3 }); }
        return false;
      }
      if (out) { out = false; next = lesson.t + 4; if (cur) obj(...cur); }
      if (cond()) return true;
      if (lesson.t > next && nags.length) { void say(nags[n % nags.length], nagPose); n++; next = lesson.t + every; }
      return false;
    });
  };
  let cur: [string, string, (THREE.Vector3 | THREE.Object3D | null)?, number?] | null = null;
  const obj = (id: string, text: string, target?: THREE.Vector3 | THREE.Object3D | null, reach = 3) => {
    cur = [id, text, target, reach];
    (globalThis as unknown as { __tut?: { step: string } }).__tut = { step: id };
    setObjective({ id, kicker: KICK, text, target: target ?? null, reach });
  };

  // the route goes up first, so the line is already there while you learn the controls
  const start = { x: v.root.position.x, z: v.root.position.z };
  // r13-opening: dusk goes to night on the road. The clock follows the route east (the golden hour the film ended on
  // is deep blue by Kettle Lake, ~19:55), and the first rain comes in off the lake past the town limit
  const h0 = g.hour, x0 = start.x, x1 = SPOTS.store.x;
  let rainSet = -1, rainSaid = false;
  const dusk = () => {
    const p = THREE.MathUtils.clamp((v.root.position.x - x0) / (x1 - x0), 0, 1);
    const want = h0 + (19.95 - h0) * THREE.MathUtils.smoothstep(p, 0, 1);
    if (want > g.hour && g.hour > 12) g.hour = want;
    const r = p < 0.4 ? 0 : Math.round((0.08 + 0.3 * (p - 0.4) / 0.6) * 20) / 20;
    if (r !== rainSet) {
      rainSet = r;
      env.rain(g, r, 12); env.wind(g, 0.2 + r);
      if (r > 0 && !rainSaid && inCab()) { rainSaid = true; void say('Ooh, rain! The bush is giving you a free car wash. That\'s how it says hello. Mostly.', 'cheer'); }
    }
  };
  g.updaters.push(dusk);
  g.timeScale = 1;
  const arrived = maps.setRoute(routeToStore(g, start), { name: 'Pruneau\'s · Kettle Lake', arrive: 13 });
  let done = false;
  void arrived.then(() => { done = true; });

  await d.sleep(1.2);
  await say('Bonjour, friend! It\'s me, Boog, from Boogle Maps. I live in your phone now. It\'s roomy in here.', 'cheer');
  await d.sleep(0.6);

  // 1. the key
  if (!v.running) {
    obj('tut:key', 'Turn the key to start the engine  (click the key · R)');
    void say('First, the key. Turn it, and the truck wakes up. Like me in the morning, but louder.', 'point');
    await step(() => v.running || ignEv, [
      'The key is by your right knee. Click it. Or press R. I would press it, but my hands are very far away.',
      'Turn the key, friend. Hold it a second. Old trucks like to think about it first.',
    ]);
    completeObjective();
    await say('Listen to that! A happy engine. Mine sounds like that when I see a sandwich.', 'cheer');
  }
  // 2. the lever
  obj('tut:gear', 'Put it in Drive: the lever to D  (drag or scroll the lever · or just W)');
  void say('Now the lever. Pull it down to D. D is for Drive. Also for Delicious.', 'point');
  await step(() => ['D', '2', '1'].includes(gear()) || v.speed > 1, [
    'The gear lever is behind the wheel. Drag it, or scroll on it, down to D.',
    'Or press W. The truck is clever. Cleverer than some maps I know. Not me. Other maps.',
  ]);
  completeObjective();
  // 3. gas
  obj('tut:gas', 'Pull out and go down Main Street  (W gas · A / D steer)', new THREE.Vector3(MX - 2, heightAt(MX, -606) + 1, -606), 6);
  void say('Gas! Gently, with W. Steer out with A and D. I\'ll check the mirrors. I\'m always checking.', 'point');
  await step(() => v.speed > 2.2 && v.root.position.z > start.z + 3, [
    'Hold W to go. Just a little. The diner isn\'t going anywhere. Neither am I.',
    'Steer away from the curb with A and D. The curb has feelings.',
  ]);
  completeObjective();
  // 4. the brake at the stop sign
  obj('tut:stop', 'Stop at the STOP sign  (S brake)', new THREE.Vector3(MX - 3, heightAt(MX, STOP_Z) + 1, STOP_Z), 5);
  void say('See the red sign? Arrêt, STOP. Squeeze the brake with S and stop right at the white line.', 'point');
  let blew = false;
  await step(() => {
    const z = v.root.position.z;
    if (z > STOP_Z + 2.5 && Math.abs(v.speed) > 1.5) { blew = true; return true; }
    return z > STOP_Z - 14 && Math.abs(v.speed) < 0.35;
  }, ['Brake with S. Slow, slow, and stop at the line.', 'The sign is waiting for you. Signs are very patient. Like me.'], 10);
  completeObjective();
  if (blew) await say('That was a stop sign. It\'s okay. Nobody saw. ...I saw.', 'wipe');
  else {
    await say('Beautiful stop! The sign is so proud of you.', 'cheer');
    // 5. the handbrake, while you wait (pulled now: Space, or the handle under the dash)
    const hbWas = v.phys?.handbrake ?? false;
    obj('tut:hand', 'Hold the handbrake while you wait  (Space)');
    void say('While we wait: the handbrake. Hold Space. That\'s how a truck sits still and thinks about things.', 'point');
    await step(() => Math.abs(v.speed) < 0.6 && (input.held('Space') || (v.phys?.handbrake === true && hbWas === false)), [
      'Space is the handbrake. Hold it. Feel the truck settle. Mm.',
    ], 9);
    completeObjective();
    await say('Good! Gas lets it go again. Look both ways. Nothing coming. There\'s never anything coming. Almost never.', 'talk');
  }
  // 6. left onto the highway
  obj('tut:turn', 'Turn left onto Hwy 11, toward Kettle Lake  (A)', new THREE.Vector3(MX + 14, heightAt(MX + 14, -596) + 1, -596), 6);
  void say('Now left onto Highway Eleven. Left is the hand that makes an L. Mostly.', 'point');
  let wrongWay = false;
  await step(() => {
    const f = heading();
    if (f.x < -0.7 && v.root.position.x < MX - 6 && !wrongWay) { wrongWay = true; void say('Other left! It\'s okay. Turn around somewhere wide. I\'ll wait. I\'m recalculating. I\'m always recalculating.', 'wipe'); }
    return f.x > 0.72 && v.root.position.x > MX + 4 && Math.abs(v.root.position.z + 595) < 8;
  }, ['Steer left with A, onto the highway. East. Toward the lake.', 'Kettle Lake is to the east. That way. The sunny way. The sun is behind you.'], 12);
  completeObjective();
  void say('Look at you! A real highway person.', 'cheer');
  // 7. headlights
  await d.sleep(2.5);
  if (!v.headlights) {
    obj('tut:lights', 'Headlights on  (H · or the light knob)');
    void say('The sun\'s going to sleep. Lights on, friend: press H. So the deer can see you coming. And the other things.', 'point');
    await step(() => v.headlights, ['Headlights: H. Or turn the knob left of the wheel.', 'Lights, please. It gets dark fast out here. Faster than it should.'], 12);
    completeObjective();
    void say('Ooh, pretty. Now everyone knows where we are.', 'talk');
  }
  // 8. the route: the pavement ends at the town limit, then gravel to Kettle Lake
  obj('tut:route', 'Follow the mustard line to Pruneau\'s store', storeTarget(g), 14);
  const hwEnd = -600;
  await d.until(() => done || (inCab() && v.root.position.x > hwEnd));
  if (!done) await say('Here the pavement ends and the gravel begins. Like cereal! Slow down on the bends.', 'point');
  const quips = [
    'Recalculating. ...No. No, you\'re fine. Keep going.',
    'Fun fact: Grosnez has four hundred and twelve people. Four hundred and thirteen, if you count me. Please count me.',
    'Don\'t drive into the trees past the hollow. The map doesn\'t go there. I don\'t go there.',
    'You\'re doing so well. Your grandpa drove this road. He waved at me every time. I waved back. On the inside.',
  ];
  let q = 0, nextQ = lesson.t + 16, signSaid = false, nearSaid = false;
  const kettle = SPOTS.store;
  await d.until(() => {
    if (done) return true;
    if (!inCab()) return false;
    const p = v.root.position;
    if (!signSaid && p.x > -400) { signSaid = true; void say('Kettle Lake! Population: you. Plus some others.', 'cheer'); nextQ = lesson.t + 18; }
    else if (!nearSaid && Math.hypot(p.x - kettle.x, p.z - kettle.z) < 110) { nearSaid = true; void say('Your destination is on the right. It is a store. I love stores. They have doors.', 'point'); nextQ = lesson.t + 60; }
    else if (lesson.t > nextQ && q < quips.length) { void say(quips[q++], q === 3 ? 'wipe' : 'talk'); nextQ = lesson.t + 22; }
    return false;
  });
  completeObjective();
  // parked at Pruneau's: the prologue picks up at the shop (stories/prologue.ts)
  obj('tut:park', 'Park in front of Pruneau\'s  (S to stop)', storeTarget(g), 6);
  void say('You have arrived! Park it, friend. Grandpa\'s friends are inside. I\'ll wait here. I\'m very good at waiting.', 'cheer');
  await d.either(() => !inCab() || Math.abs(v.speed) < 0.4, 20);
  completeObjective();
  g.updaters.splice(g.updaters.indexOf(tick), 1);
  g.updaters.splice(g.updaters.indexOf(dusk), 1); // r13-opening
  if (g.hour < 19.9 && g.hour > 12) g.hour = 19.9;
  for (const f of offs) f();
  phone.pinned = false;
  g.flags.add('driving_lesson');
}

function storeTarget(g: Game): THREE.Vector3 {
  const p = storePark(g);
  return new THREE.Vector3(p.x, heightAt(p.x, p.z) + 1.2, p.z);
}


// ================================================================================================ r13-opening
/** the route down the logging road to his cabin, from where the truck is (read from layout.ts: the map moves) */
export function routeToCabin(from: P2): P2[] {
  const r = arrivalRoad();
  if (!r) return [from, { x: SPOTS.cabin.x, z: SPOTS.cabin.z }];
  // join the road at its nearest point ahead of you
  let best = 0, bd = 1e18;
  r.pts.forEach((p, i) => { const d = (p.x - from.x) ** 2 + (p.z - from.z) ** 2; if (d < bd) { bd = d; best = i; } });
  const rest = r.pts.slice(Math.min(best + 1, r.pts.length - 1));
  const pts: P2[] = [from];
  for (let i = 0; i < rest.length; i++) {
    const p = rest[i], q = pts[pts.length - 1];
    if (Math.hypot(p.x - q.x, p.z - q.z) > 7 || i === rest.length - 1) pts.push({ x: p.x, z: p.z });
  }
  return pts;
}

/**
 * Boog's lesson at the end of the logging road, short: the key, the lever, the lights (it's dark under the trees
 * already), the gas. Resolves when you're rolling down the road with your lights on; the drive itself (the radio,
 * the rain, the dark, what's on the road) is the prologue's first beat (stories/prologue.ts).
 */
export async function roadLesson(g: Game, d: Director, phone: Phone): Promise<void> {
  const v = vehicleOf(g) as unknown as Veh | null;
  if (!v) return;
  const KICK2 = 'Boogle Maps · Rang 4';
  const maps = phone.apps.maps;
  phone.pinned = true;
  let gearEv = '', ignEv = false;
  const offs: (() => void)[] = [];
  const offA = v.events?.on?.('gear', (e) => { gearEv = e?.gear ?? gearEv; });
  const offB = v.events?.on?.('ignition', (e) => { if (e?.on) ignEv = true; });
  if (typeof offA === 'function') offs.push(offA);
  if (typeof offB === 'function') offs.push(offB);
  const gear = (): string => v.phys?.gear ?? (gearEv || (v.speed < -0.3 ? 'R' : v.speed > 0.3 ? 'D' : 'P'));
  const inCab = () => g.mode === 'drive' && v.occupied !== false;
  const say = (text: string, pose: BoogPose = 'talk') => maps.say(text, { pose });
  const lesson = { t: 0 };
  const tick = (dt: number) => { lesson.t += dt; };
  g.updaters.push(tick);
  let cur: [string, string] | null = null;
  const obj = (id: string, text: string) => {
    cur = [id, text];
    (globalThis as unknown as { __tut?: { step: string } }).__tut = { step: id };
    setObjective({ id, kicker: KICK2, text, target: null });
  };
  const step = async (cond: () => boolean, nags: string[], every = 14): Promise<void> => {
    let n = 0, next = lesson.t + every, out = false;
    await d.until(() => {
      if (!inCab()) {
        if (!out) { out = true; void say('Hey! Come back! It\'s getting dark, friend. The truck is the safe part.', 'wipe'); setObjective({ id: 'tut:back', kicker: KICK2, text: 'Get back in the truck', target: v.root, reach: 3 }); }
        return false;
      }
      if (out) { out = false; next = lesson.t + 4; if (cur) obj(...cur); }
      if (cond()) return true;
      if (lesson.t > next && nags.length) { void say(nags[n % nags.length], 'point'); n++; next = lesson.t + every; }
      return false;
    });
  };
  g.timeScale = 1;
  const start = { x: v.root.position.x, z: v.root.position.z };
  void maps.setRoute(routeToCabin(start), { name: 'Lot 14 · Rang 4', arrive: 14 });

  await d.sleep(1.0);
  await say('Bonjour, friend! It\'s me, Boog, from Boogle Maps. I live in your phone. One bar of signal. Cozy.', 'cheer');
  await d.sleep(0.4);
  // 1. the key
  if (!v.running) {
    obj('tut:key', 'Turn the key to start the engine  (click the key · R)');
    void say('The key first. Turn it and the truck wakes up. Like me in the morning, but louder.', 'point');
    await step(() => v.running || ignEv, [
      'The key is by your right knee. Click it. Or press R. Hold it a second: old trucks like to think first.',
    ]);
    completeObjective();
  }
  // 2. the lights: under the trees it's night already
  if (!v.headlights) {
    obj('tut:lights', 'Headlights on  (H · or the light knob)');
    void say('Lights, friend: press H. It gets dark fast under the trees. Faster than it should.', 'point');
    await step(() => v.headlights, ['Headlights: H. Or the knob left of the wheel. So the deer can see you coming. And the other things.'], 12);
    completeObjective();
  }
  // 3. the lever
  obj('tut:gear', 'Put it in Drive: the lever to D  (drag or scroll the lever · or just W)');
  void say('Now the lever, down to D. D is for Drive. Also for Delicious.', 'point');
  await step(() => ['D', '2', '1'].includes(gear()) || v.speed > 1, [
    'The gear lever is behind the wheel. Drag it, or scroll on it, down to D. Or press W. The truck is clever.',
  ]);
  completeObjective();
  // 4. the gas, down the road
  obj('tut:gas', 'Down the road to his cabin  (W gas · A / D steer · S brake)');
  void say('Gas, gently, with W. Steer with A and D, brake with S. Follow the mustard line. It\'s the only road there is.', 'point');
  await step(() => v.speed > 2.2 && Math.hypot(v.root.position.x - start.x, v.root.position.z - start.z) > 5, [
    'Hold W to go. Just a little. The road isn\'t going anywhere. Neither am I.',
  ]);
  completeObjective();
  g.updaters.splice(g.updaters.indexOf(tick), 1);
  for (const f of offs) f();
  phone.pinned = false;
  g.flags.add('driving_lesson');
}
