// The opening, as a film. r13-opening: playOpening is now the logging road at dusk (no town: see the end of this
// file). The round-12 film (golden hour in Grosnez, the crane down past Boog the roadside giant onto your truck outside
// the diner) is kept as playTownOpening for when the town comes back. Hold Space (or Esc) to skip either.
import * as THREE from 'three';
import type { Game } from '../game';
import type { Director } from '../director';
import { SPOTS, heightAt } from '../../world/layout';
import { physics } from '../../physics/physics';
import { G } from '../../gfx/globals';
import { input } from '../../core/input';
import { hud } from '../../ui/hud';
import { CineCam, flight, mounted, easeInOut, smooth } from './camera';
import { cineUI } from './overlay';
import { cineHooks } from './hooks';
import { env } from './scene'; // r13-opening
import { type VehicleLike, arrivalRoad, alongArrival } from './pilot'; // r13-opening
import { willOnSeat, willLocal, driverIn, tickDriver, removeDriver, setDriverVisible, kettleSign, cabOf } from './props';
import { installTown, TRUCK_PARK, type Town } from '../../places/town';
import { installPhone, dockIn, type Phone } from '../../phone';

/** Pépère's letter, in his words (narration, one line per beat) */
export const OPENING_LINES = [
  'Kid. If the notary found you, then I\'m gone, and you\'re holding the will.',
  'The cabin\'s yours. Lot fourteen, Rang Four. The stove, the roof, and the leak in the roof.',
  'And Délima\'s camp on the north shore, with what goes with it. You\'ll see what goes with it.',
  'I meant to show you all this myself. The knee went, then the rest of me. Don\'t be sad too long. I wasn\'t.',
  'Go see Gérard and Odile at Pruneau\'s store. They were my friends. They\'ll be yours, if you let them.',
  'Keep the stove fed, and keep jerky in your pocket after dark. Welcome home, kid.',
];

/** the voice system (src/audio/voice), loaded on first use; null if it isn't there */
type Line = { stop?(fade?: number): void };
type VoiceMod = { voice?: { say?(who: string, text: string, o?: { close?: boolean }): Line } };
let voiceMod: Promise<VoiceMod | null> | null = null;
let lastLine: Line | null = null;
/** bumped by every hush: a line whose voice arrives after it (the module or the render was slow) is stopped */
let narrGen = 0;
let narrOpen = false;
/** Pépère reads a line: through cineHooks.voice when it's wired, else straight to the voice system's 'grandpa' */
export function narrate(text: string, mood = 'letter'): void {
  if (!narrOpen) return;
  lastLine?.stop?.(0.3); lastLine = null;
  const gen = narrGen;
  try {
    if (cineHooks.voice) { void cineHooks.voice({ who: 'ray', text, mood }); return; }
    voiceMod ??= import('../../audio/voice').then((m) => m as unknown as VoiceMod).catch(() => null);
    void voiceMod.then((m) => {
      if (gen !== narrGen || !narrOpen) return;   // hushed meanwhile: don't start it at all
      lastLine = m?.voice?.say?.('grandpa', text, { close: true }) ?? null;
    });
  } catch (e) { console.warn('[cine] voice', e); }
}
/** stop the narration now and refuse more until the next opening */
export function hushNarration(fade = 0.4): void {
  narrGen++;
  narrOpen = false;
  lastLine?.stop?.(fade); lastLine = null;
  try { cineHooks.voice?.({ who: 'ray', text: '', mood: 'hush' }); } catch { /* a hook that can't hush */ }
}

/** whichever vehicle the game has (the logging truck keeps the Jeep's API) */
export function vehicleOf(g: Game): VehicleLike | null {
  return ((g as unknown as { truck?: VehicleLike }).truck ?? (g.jeep as unknown as VehicleLike | null)) ?? null;
}

/** where the drive ends: the parking spot in front of the store, nose to the porch */
export function storePark(g: Game): { x: number; z: number; heading: number } {
  const a = g.store?.anchors?.jeep_park as THREE.Object3D | undefined;
  if (a) {
    const p = a.getWorldPosition(new THREE.Vector3());
    const d = new THREE.Vector3(0, 0, 1).applyQuaternion(a.getWorldQuaternion(new THREE.Quaternion()));
    return { x: p.x, z: p.z, heading: Math.atan2(d.x, d.z) };
  }
  return { x: SPOTS.store.x, z: SPOTS.store.z - 14, heading: 0 };
}

/** the town (built on first use when main.ts hasn't already) */
export async function ensureTown(g: Game): Promise<Town> {
  const t = (g as unknown as { town?: Town }).town;
  return t ?? installTown(g);
}
export function ensurePhone(g: Game): Phone {
  return (g as unknown as { phone?: Phone }).phone ?? installPhone(g);
}

/** sit the player in the driver's seat, engine off, the camera the truck's own (no engine start, unlike enterVehicle) */
export function seatPlayer(g: Game, v: VehicleLike): void {
  g.mode = 'drive';
  g.player.enabled = false;
  g.player.yaw = 0; g.player.pitch = -0.06;
  if (g.arms) g.arms.object.visible = false;
  g.hands?.equip(null);
  v.occupied = true;
  (v as unknown as { cameraEnabled?: boolean }).cameraEnabled = true;
  (v as unknown as { events?: { emit?(k: string): void } }).events?.emit?.('enter');
  g.events.emit('vehicle_enter', v);
}

/**
 * The round-12 opening in Grosnez (kept for when the town comes back; not called while the map is the forest only).
 * Resolves with the player in the driver's seat of the parked truck in Grosnez, engine off, the phone docked on the
 * dash showing Boogle Maps (also after a skip).
 */
export async function playTownOpening(g: Game, d: Director): Promise<void> { // r13-opening: was playOpening
  const v = vehicleOf(g);
  g.mode = 'cutscene';
  g.player.enabled = false;
  if (g.arms) g.arms.object.visible = false;
  g.hands?.equip(null);
  hud.setLabel(''); hud.showDot(false);
  cineUI.fade(true, 0);
  hud.fadeTo(false, 0.3);   // the menu left the HUD's black up; the cinematic's own black covers from here
  cineUI.open();
  cineUI.letterbox(true, 0.01);
  narrOpen = true; narrGen++;
  // the town, the phone and the world around them, behind the black
  const town = await ensureTown(g);
  const phone = ensurePhone(g);
  try { kettleSign(g); } catch (e) { console.warn('[opening] sign', e); }
  const gy = heightAt(TRUCK_PARK.x, TRUCK_PARK.z);
  const tp = new THREE.Vector3(TRUCK_PARK.x, gy, TRUCK_PARK.z);
  g.terrain.prime(tp);
  (g.forest as unknown as { prewarm?(x: number, z: number, r: number): void } | null)?.prewarm?.(tp.x, tp.z, 160);
  physics.ensureGround(tp.x, tp.z);
  g.player.teleport(tp.x + 2, null, tp.z, 0);
  g.timeScale = 1;
  g.hour = 18.55;   // late September, an hour before sunset: the long gold light down Main Street
  g.weather = { cloud: 0.28, rain: 0, fog: 0.06, storm: 0 };
  const tw = (g as unknown as { targetWeather?: { cloud: number; rain: number; fog: number; storm: number } }).targetWeather;
  if (tw) Object.assign(tw, { cloud: 0.3, rain: 0, fog: 0.12, storm: 0 });
  if (v) {
    v.spawn(TRUCK_PARK.x, TRUCK_PARK.z, TRUCK_PARK.heading);
    physics.ensureGround(TRUCK_PARK.x, TRUCK_PARK.z);
    v.running = false;
    v.headlights = false;
    v.occupied = false;
    willOnSeat(v);
    driverIn(v);
  }
  // a few frames so the streamed world (terrain chunks, forest impostors, ground cover) exists before we look
  for (let i = 0; i < 4; i++) await d.sleep(0.05);

  const cam = new CineCam(g);
  // ---- skip: hold Space or Esc
  let skipped = false, hold = 0, hintT = 4;
  let fill = 0;
  const flashCol = g.flashlight.color.clone();
  const onFrame = (dt: number) => {
    const held = input.held('Space') || input.held('Escape');
    hold = held ? hold + dt : Math.max(0, hold - dt * 2);
    if (held || input.pressed('KeyE') || input.pressed('Mouse0')) hintT = 3;
    hintT -= dt;
    cineUI.skip(skipped ? null : hold > 0 || hintT > 0 ? Math.min(1, hold / 0.9) : null);
    if (!skipped && hold >= 0.9) skipped = true;
    tickDriver(dt);
    if (v) g.player.pos.copy(v.root.position);
  };
  const late = () => {
    // golden hour as remembered: warmer, richer, the air a touch clearer for the long view down the street
    const gr = g.R.grade;
    gr.warm += 0.2; gr.saturation *= 1.1; gr.exposure *= 1.05;
    if (fill > 0) { g.flashlight.intensity = fill; g.flashlight.color.setRGB(1, 0.8, 0.55); }
    // clearer air than the sky gives a late-September evening: the end of Main Street, the church, the hills
    const sk = g.sky as unknown as { fog?: { density: number } };
    if (sk.fog) sk.fog.density *= 0.5;
    G.uMist.value *= 0.4; gr.air *= 0.75; gr.mie *= 0.8;
  };
  g.updaters.push(onFrame);
  g.lateUpdaters.push(late);
  const skipP = new Promise<void>((r) => { void d.until(() => skipped).then(r); });
  const beat = async (p: Promise<unknown>) => { if (!skipped) await Promise.race([p, skipP]); return !skipped; };
  const from = Number(new URLSearchParams(location.search).get('cine') ?? 0) || 0;
  /** which beat is on screen (tests and the contact sheet wait on globalThis.__cine.shot) */
  const mark = (shot: number) => { (globalThis as unknown as { __cine?: { shot: number } }).__cine = { shot }; g.events.emit('opening_shot', shot); };
  const at = (n: number) => { const ok = !skipped && n >= from; if (ok) mark(n); return ok; };
  const say = (i: number) => {
    if (skipped) return;
    const text = OPENING_LINES[i];
    cineUI.subtitle(text, i === 0 ? 'Pépère Ray' : '', Math.max(4, text.split(/\s+/).length * 0.42 + 1.6));
    narrate(text);
    g.events.emit('cine_voice', { who: 'ray', text, mood: 'letter' });
  };
  const music = (cue: string, fade = 2) => {
    try { cineHooks.music?.(cue, fade); } catch (e) { console.warn('[cine] music', e); }
    g.events.emit('music_cue', { cue, fade });
  };
  const V3 = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  const truck = v?.root ?? new THREE.Object3D();
  const statue = (town.anchors.statue as THREE.Object3D | undefined)?.position ?? V3(-680, gy, -605);
  const head = (town.anchors.statue_head as THREE.Object3D | undefined)?.position ?? V3(-680, gy + 6.4, -605);
  music('opening', 0.5);

  // 1. black: the card, the first words
  if (from <= 1) {
    cineUI.subtitle('Trois semaines plus tôt · Three weeks earlier', '', 2.4);
    await beat(d.sleep(2.6));
    say(0);
  }

  // 2. THE CRANE: high over the corner lot, looking up Main Street over Boog's shoulder; down past his face (the dot
  //    eyes, the nose, the booger), then on along the street and settling on the truck outside the diner
  if (at(2)) {
    const tr = truck.position;
    const pts = [
      V3(statue.x + 9, gy + 21, statue.z + 15),
      V3(statue.x + 6.5, gy + 12.5, statue.z + 8.5),
      V3(statue.x + 4.4, head.y + 0.3, statue.z + 5.6),
      V3(SPOTS.town.x - 3.2, gy + 4.4, statue.z - 3.5),
      V3(tr.x + 3.4, gy + 2.3, tr.z + 10.5),
      V3(tr.x + 3.0, gy + 1.8, tr.z + 7.2),
    ];
    const looks = [
      V3(SPOTS.town.x, gy + 3, -690),
      V3(head.x, head.y + 0.6, head.z - 4),
      V3(head.x, head.y - 0.3, head.z),
      V3(tr.x, gy + 2.2, tr.z - 2),
      V3(tr.x, gy + 1.3, tr.z),
      V3(tr.x - 0.2, gy + 1.35, tr.z - 0.6),
    ];
    const fl = flight(pts, looks, easeInOut);
    cineUI.fade(false, 2.4);
    void d.sleep(2.6).then(() => { if (!skipped) cineUI.title('BUSHED', 'Grosnez, Ontario du Nord · fin septembre', 5.6); });
    void d.sleep(7.6).then(() => say(1));
    await beat(cam.play((c, k, t, dt) => { fl(c, k, t, dt); c.focus = c.pos.distanceTo(c.look); c.mm = 24 + 14 * smooth(k); }, 14, { lens: { mm: 24, fstop: 4 }, handheld: 0.25 }));
  } else cineUI.fade(false, 0.6);

  // 3. THE CAB: from behind the passenger seat, past your shoulder to the dash, the street ahead; the will beside you
  if (at(3) && v) {
    const cab = cabOf(v);
    v.root.updateMatrixWorld(true);
    const eyeW = v.eye ? v.eye(new THREE.Vector3()) : truck.position.clone().add(V3(0, 1.6, 0));
    const eye = cab.worldToLocal(eyeW.clone());
    const wl = willLocal(v);
    const mount = (v as unknown as { mounts?: Record<string, THREE.Object3D> }).mounts?.phone;
    const pm = mount ? cab.worldToLocal(mount.getWorldPosition(new THREE.Vector3())) : V3(eye.x - 0.3, eye.y - 0.28, eye.z + 0.62);
    fill = 16;
    say(3);
    // the phone already sits in its cradle on the dash, dark
    dockIn(g as never, phone);
    phone.open('maps');
    // from the passenger seat: you at the wheel against the evening street, then a slow pan to the dash
    const p0 = V3(-eye.x * 0.78, eye.y - 0.04, eye.z + 0.02), p1 = V3(-eye.x * 0.7, eye.y - 0.07, eye.z + 0.1);
    await beat(cam.play(mounted(cab, p0, p1, V3(eye.x * 0.75, eye.y - 0.14, eye.z + 0.85), V3(pm.x, pm.y + 0.02, pm.z), easeInOut), 6.2, { lens: { mm: 24, focus: 0.9, fstop: 2.4 }, handheld: 0.3 }));
    // the will on the seat, the evening light moving on it
    if (!skipped) {
      mark(4);
      fill = 22;
      setDriverVisible(false);
      await beat(cam.play(mounted(cab, V3(wl.x + 0.02, wl.y + 0.48, wl.z - 0.14), V3(wl.x + 0.01, wl.y + 0.36, wl.z - 0.08), V3(wl.x, wl.y, wl.z), V3(wl.x, wl.y, wl.z + 0.01), easeInOut), 4.2, { lens: { mm: 45, focus: 0.38, fstop: 1.8 }, handheld: 0.25 }));
    }
    // 4. THE PHONE: in its cradle on the dash, dark; it lights up, and Boog waves
    if (!skipped) {
      mark(5);
      fill = 6;
      setDriverVisible(false);
      dockIn(g as never, phone);
      phone.open('maps');
      const look = V3(pm.x, pm.y, pm.z);
      const c0 = V3(eye.x - 0.05, eye.y - 0.05, eye.z + 0.05), c1 = V3(pm.x + (eye.x - pm.x) * 0.45, pm.y + (eye.y - pm.y) * 0.45, pm.z + (eye.z - pm.z) * 0.45);
      void d.sleep(1.1).then(() => { if (!skipped) phone.wake('Boogle Maps', 'Prêt à partir? Ready to roll!'); });
      await beat(cam.play(mounted(cab, c0, c1, look, look, easeInOut), 4.6, { lens: { mm: 50, focus: 0.45, fstop: 1.6 }, handheld: 0.18 }));
    }
    setDriverVisible(true);
  }
  fill = 0;
  g.flashlight.color.copy(flashCol);

  // ---- the hand-back (natural or skipped): you in the seat, engine off, the phone on the dash
  const wasSkipped = skipped;
  hushNarration(wasSkipped ? 0.2 : 0.6);
  cineUI.close();
  cineUI.skip(null);
  if (wasSkipped) { cineUI.fade(true, 0.35); await new Promise((r) => setTimeout(r, 400)); }
  g.updaters.splice(g.updaters.indexOf(onFrame), 1);
  g.lateUpdaters.splice(g.lateUpdaters.indexOf(late), 1);
  removeDriver();
  if (v) {
    if (wasSkipped) { v.spawn(TRUCK_PARK.x, TRUCK_PARK.z, TRUCK_PARK.heading); physics.ensureGround(TRUCK_PARK.x, TRUCK_PARK.z); }
    v.running = false;
    v.headlights = false;
    seatPlayer(g, v);
    dockIn(g as never, phone);
  } else {
    g.player.teleport(tp.x + 2, null, tp.z, 0);
    g.player.enabled = true;
    g.mode = 'walk';
  }
  phone.open('maps');
  phone.wake('Boogle Maps', 'Bonjour! Ready to roll?');
  mark(9);
  if (wasSkipped) {
    cam.stop();
    cineUI.letterbox(false, 0.01);
    cineUI.fade(false, 1.4);
    music('arrive', 1);
  } else {
    cineUI.letterbox(false, 1.2);
    await cam.release(1.2);
  }
  g.timeScale = 6;
}

// ================================================================================================ r13-opening
// The opening without a town (owner, round 13: "just in the middle of the forest, not big at all, no town"): the end
// of the one dirt logging road in, at dusk, the first rain. The camera comes down out of the grey over the treetops,
// down the road's cut through the spruce to your truck pulled over at the road's end; inside the cab, the will on the
// seat and Pépère's letter read over it; the phone in its cradle lights up. Then the wheel is yours, engine off, and
// Boog's short lesson (./tutorial.ts roadLesson) gets you rolling down the road; the night itself is stories/prologue.ts.

/** Pépère's letter, in his words: nobody to go and see now, only the radio */
export const ROAD_LINES = [
  'Kid. If the notary found you, then I\'m gone, and you\'re holding the will.',
  'The cabin\'s yours. Lot fourteen, at the end of the Rang Four road. The stove, the roof, and the leak in the roof.',
  'There\'s nobody out there. That was the point of it. Gérard keeps an ear on the radio, nights. Answer him.',
  'Keep the stove fed, and keep the door shut after dark. Welcome home, kid.',
];

/** where the truck waits: pulled over at the far end of the road in, facing down it (read from layout.ts) */
export function roadStart(): { x: number; z: number; heading: number } {
  const r = arrivalRoad();
  if (r) return { x: r.start.x, z: r.start.z, heading: r.heading };
  // no road at all: a little way out from the cabin, facing it
  const c = SPOTS.cabin, a = (c.rot ?? 0) + Math.PI * 0.75;
  const x = c.x + Math.sin(a) * (c.r + 40), z = c.z + Math.cos(a) * (c.r + 40);
  return { x, z, heading: Math.atan2(c.x - x, c.z - z) };
}

/**
 * Play the opening (r13-opening: the logging road at dusk). Resolves with the player in the driver's seat of the
 * truck at the road's end, engine off, the phone docked on the dash showing Boogle Maps (also after a skip).
 */
export async function playOpening(g: Game, d: Director): Promise<void> {
  const v = vehicleOf(g);
  g.mode = 'cutscene';
  g.player.enabled = false;
  if (g.arms) g.arms.object.visible = false;
  g.hands?.equip(null);
  hud.setLabel(''); hud.showDot(false);
  cineUI.fade(true, 0);
  hud.fadeTo(false, 0.3);
  cineUI.open();
  cineUI.letterbox(true, 0.01);
  narrOpen = true; narrGen++;
  const phone = ensurePhone(g);
  const S0 = roadStart();
  const road = arrivalRoad();
  const gy = heightAt(S0.x, S0.z);
  const tp = new THREE.Vector3(S0.x, gy, S0.z);
  g.terrain.prime(tp);
  (g.forest as unknown as { prewarm?(x: number, z: number, r: number): void } | null)?.prewarm?.(tp.x, tp.z, 160);
  physics.ensureGround(tp.x, tp.z);
  g.player.teleport(tp.x + 2, null, tp.z, 0);
  g.timeScale = 1;
  g.hour = 19.9;   // late September, the sun long gone behind the spruce: the last grey-blue under rain cloud
  g.weather = { cloud: 0.8, rain: 0, fog: 0.1, storm: 0.1 };
  const tw = (g as unknown as { targetWeather?: { cloud: number; rain: number; fog: number; storm: number } }).targetWeather;
  if (tw) Object.assign(tw, { cloud: 0.85, rain: 0, fog: 0.12, storm: 0.15 });
  if (v) {
    v.spawn(S0.x, S0.z, S0.heading);
    physics.ensureGround(S0.x, S0.z);
    v.running = false;
    v.headlights = false;
    v.occupied = false;
    willOnSeat(v);
    driverIn(v);
  }
  for (let i = 0; i < 4; i++) await d.sleep(0.05);

  const cam = new CineCam(g);
  let skipped = false, hold = 0, hintT = 4;
  let fill = 0;
  const flashCol = g.flashlight.color.clone();
  const onFrame = (dt: number) => {
    const held = input.held('Space') || input.held('Escape');
    hold = held ? hold + dt : Math.max(0, hold - dt * 2);
    if (held || input.pressed('KeyE') || input.pressed('Mouse0')) hintT = 3;
    hintT -= dt;
    cineUI.skip(skipped ? null : hold > 0 || hintT > 0 ? Math.min(1, hold / 0.9) : null);
    if (!skipped && hold >= 0.9) skipped = true;
    tickDriver(dt);
    if (v) g.player.pos.copy(v.root.position);
  };
  const late = () => {
    // dusk under rain cloud: cold, a little desaturated; the cab gets a faint warm fill for the close shots
    // r13-opening: no first-person hands in the film (game.update shows the arms every frame it isn't driving)
    if (g.arms) g.arms.object.visible = false;
    const gr = g.R.grade;
    gr.warm -= 0.12; gr.saturation *= 0.9;
    if (fill > 0) { g.flashlight.intensity = fill; g.flashlight.color.setRGB(1, 0.8, 0.55); }
  };
  g.updaters.push(onFrame);
  g.lateUpdaters.push(late);
  const skipP = new Promise<void>((r) => { void d.until(() => skipped).then(r); });
  const beat = async (p: Promise<unknown>) => { if (!skipped) await Promise.race([p, skipP]); return !skipped; };
  const from = Number(new URLSearchParams(location.search).get('cine') ?? 0) || 0;
  const mark = (shot: number) => { (globalThis as unknown as { __cine?: { shot: number } }).__cine = { shot }; g.events.emit('opening_shot', shot); };
  const at = (n: number) => { const ok = !skipped && n >= from; if (ok) mark(n); return ok; };
  const say = (i: number) => {
    if (skipped) return;
    const text = ROAD_LINES[i];
    cineUI.subtitle(text, i === 0 ? 'Pépère Ray' : '', Math.max(4, text.split(/\s+/).length * 0.42 + 1.6));
    narrate(text);
    g.events.emit('cine_voice', { who: 'ray', text, mood: 'letter' });
  };
  const music = (c: string, fade = 2) => {
    try { cineHooks.music?.(c, fade); } catch (e) { console.warn('[cine] music', e); }
    g.events.emit('music_cue', { cue: c, fade });
  };
  const V3 = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  music('opening', 0.5);

  // 1. black: rain on a roof you can't see yet, the card, the first words
  if (from <= 1) {
    cineUI.subtitle('Fin septembre · Late September', '', 2.4);
    await beat(d.sleep(2.6));
    say(0);
  }

  // 2. DOWN THROUGH THE RAIN: high over the road's cut through the spruce, looking down it into the dark; the camera
  //    sinks along the cut to the truck pulled over at the road's end, and comes round to its windshield
  if (at(2)) {
    const F = new THREE.Vector3(Math.sin(S0.heading), 0, Math.cos(S0.heading));
    const R = new THREE.Vector3(F.z, 0, -F.x);
    const P = (f: number, r: number, up: number) => {
      // along the road itself where it bends (so the camera stays in the cut, not in the crowns)
      const a = road ? alongArrival(road, Math.max(0, f + 6)) : null;
      const x = a ? a.p.x + R.x * r : S0.x + F.x * f + R.x * r, z = a ? a.p.z + R.z * r : S0.z + F.z * f + R.z * r;
      return V3(x, heightAt(x, z) + up, z);
    };
    const T = (f: number, up: number) => P(f, 0, up);
    const pts = [P(8, 0, 28), P(20, 0.4, 15), P(12, 0.8, 5.5), P(5.5, 1.3, 2.0), P(4.6, 1.2, 1.75)];
    const looks = [T(110, 0), T(50, 0), T(0, 1.2), T(-6, 1.45), T(-6.2, 1.5)];
    // the first rain comes as the camera reaches the truck (on its windshield by the cab shots)
    void d.sleep(8.5).then(() => { env.rain(g, 0.16, 6); env.wind(g, 0.35); });
    const fl = flight(pts, looks, easeInOut);
    cineUI.fade(false, 2.4);
    void d.sleep(2.6).then(() => { if (!skipped) cineUI.title('BUSHED', 'Rang 4 · fin septembre', 5.6); });
    void d.sleep(7.6).then(() => say(1));
    await beat(cam.play((c, k, t, dt) => { fl(c, k, t, dt); c.focus = c.pos.distanceTo(c.look); c.mm = 24 + 16 * smooth(k); }, 13, { lens: { mm: 24, fstop: 4 }, handheld: 0.3 }));
  } else cineUI.fade(false, 0.6);

  // 3. THE CAB: past your shoulder to the dash and the rain on the glass; the will beside you; the phone lights up
  if (at(3) && v) {
    const cab = cabOf(v);
    v.root.updateMatrixWorld(true);
    const eyeW = v.eye ? v.eye(new THREE.Vector3()) : v.root.position.clone().add(V3(0, 1.6, 0));
    const eye = cab.worldToLocal(eyeW.clone());
    const wl = willLocal(v);
    const mount = (v as unknown as { mounts?: Record<string, THREE.Object3D> }).mounts?.phone;
    const pm = mount ? cab.worldToLocal(mount.getWorldPosition(new THREE.Vector3())) : V3(eye.x - 0.3, eye.y - 0.28, eye.z + 0.62);
    fill = 12;
    say(2);
    dockIn(g as never, phone);
    phone.open('maps');
    const p0 = V3(-eye.x * 0.78, eye.y - 0.04, eye.z + 0.02), p1 = V3(-eye.x * 0.7, eye.y - 0.07, eye.z + 0.1);
    await beat(cam.play(mounted(cab, p0, p1, V3(eye.x * 0.75, eye.y - 0.14, eye.z + 0.85), V3(pm.x, pm.y + 0.02, pm.z), easeInOut), 5.6, { lens: { mm: 24, focus: 0.9, fstop: 2.4 }, handheld: 0.3 }));
    if (!skipped) {
      mark(4);
      fill = 18;
      setDriverVisible(false);
      say(3);
      await beat(cam.play(mounted(cab, V3(wl.x + 0.02, wl.y + 0.48, wl.z - 0.14), V3(wl.x + 0.01, wl.y + 0.36, wl.z - 0.08), V3(wl.x, wl.y, wl.z), V3(wl.x, wl.y, wl.z + 0.01), easeInOut), 4.6, { lens: { mm: 45, focus: 0.38, fstop: 1.8 }, handheld: 0.25 }));
    }
    if (!skipped) {
      mark(5);
      fill = 5;
      setDriverVisible(false);
      dockIn(g as never, phone);
      phone.open('maps');
      const look = V3(pm.x, pm.y, pm.z);
      const c0 = V3(eye.x - 0.05, eye.y - 0.05, eye.z + 0.05), c1 = V3(pm.x + (eye.x - pm.x) * 0.45, pm.y + (eye.y - pm.y) * 0.45, pm.z + (eye.z - pm.z) * 0.45);
      void d.sleep(1.1).then(() => { if (!skipped) phone.wake('Boogle Maps', 'Signal: 1 bar. Ready to roll!'); });
      await beat(cam.play(mounted(cab, c0, c1, look, look, easeInOut), 4.4, { lens: { mm: 50, focus: 0.45, fstop: 1.6 }, handheld: 0.18 }));
    }
    setDriverVisible(true);
  }
  fill = 0;
  g.flashlight.color.copy(flashCol);

  // ---- the hand-back (natural or skipped): you in the seat, engine off, the phone on the dash
  const wasSkipped = skipped;
  hushNarration(wasSkipped ? 0.2 : 0.6);
  cineUI.close();
  cineUI.skip(null);
  if (wasSkipped) { cineUI.fade(true, 0.35); await new Promise((r) => setTimeout(r, 400)); }
  g.updaters.splice(g.updaters.indexOf(onFrame), 1);
  g.lateUpdaters.splice(g.lateUpdaters.indexOf(late), 1);
  removeDriver();
  if (v) {
    if (wasSkipped) { v.spawn(S0.x, S0.z, S0.heading); physics.ensureGround(S0.x, S0.z); }
    v.running = false;
    v.headlights = false;
    seatPlayer(g, v);
    dockIn(g as never, phone);
  } else {
    g.player.teleport(tp.x + 2, null, tp.z, 0);
    g.player.enabled = true;
    g.mode = 'walk';
  }
  phone.open('maps');
  phone.wake('Boogle Maps', 'Bonjour! Ready to roll?');
  mark(9);
  if (wasSkipped) {
    cam.stop();
    cineUI.letterbox(false, 0.01);
    cineUI.fade(false, 1.4);
    music('arrive', 1);
  } else {
    cineUI.letterbox(false, 1.2);
    await cam.release(1.2);
  }
  g.timeScale = 1;
}
