// r13-opening: THE FIRST NIGHT. From the moment Boog's lesson gets you rolling at the far end of the logging road (no
// town now: dusk under rain cloud, the first rain on the windshield) to Pépère's bunk. Most of it is played; short
// cutscenes (cinematic/scene.ts) punctuate it. Each beat sets the objective (src/ui/objectives.ts) and something to DO:
//
//   road      down the logging road into the dark: Gérard on the CB (a storm, a can of gas in your truck bed, Ray never
//             went out after dark); the rain comes in; Boog loses the signal, and something stands at the edge of the
//             headlights a long way down the road, gone in the next flash
//   arrive    cutscene: engine off, the headlights die, rain on the roof, black; lightning shows the cabin; the flashlight
//   key       the door is locked: his spare key under the wash tub by the steps
//   door      the door opens on black
//   breaker   the main breaker: the lights stutter up, the fridge hums, the radio comes on by itself (CKLK: outages)
//   wrong     his table is set for two; one mug is still warm; his jacket on the peg is wet
//   stove     his fire is laid (he always left one): the matches are in the table drawer
//   cook      supper from his standing order on his stove (the cooking station), rain on the roof
//   outage    mid-meal the power dies: flicker, brown-out, silence; something bangs out by the woodshed
//   out       out to the generator with the flashlight: prints in the mud that stood at the window you ate by; a
//             lightning flash shows something at the treeline; steps that keep pace with yours
//   gen       the generator is dry (drained): Gérard's can from the truck bed, pour, pull, pull
//   scare     it catches, the lights come back, and it is right behind you
//   run       back inside; the door slams
//   note      under the second plate: his note ("whatever knocks, don't open the door"); three knocks; a hand on the glass
//   bed       his bunk (a last shot from the pillow); sleep hands over to Chapter One (arc.ts: intro_done, ch:0)
//
//   import { runPrologue } from './stories/prologue';
//   await playOpening(game, d); await roadLesson(...); await runPrologue(game, d);   // flow.ts runIntro
import * as THREE from 'three';
import type { Game } from '../game';
import type { Director } from '../director';
import { SPOTS, heightAt } from '../../world/layout';
import { registerInteractable, unregisterInteractable, type InteractCtx } from '../interact';
import { paintPaper, paperMesh, type Block } from '../../ui/paper';
import { ITEMS } from '../items';
import { installObjectives, setObjective, completeObjective, tickObjective } from '../../ui/objectives';
import { floatText } from '../../ui/float';
import { audio } from '../../audio/audio';
import { think, mealsHeld, set, has } from './kit';
import { cutscene, lookToward, env, type Scene } from '../cinematic/scene';
import { cue, type Heart, type Handle } from '../cinematic/sfx';
import { cineUI } from '../cinematic/overlay';
import { still, mounted, easeIn, easeInOut, type ShotFn } from '../cinematic/camera';
import { ensurePhone, vehicleOf } from '../cinematic/opening';
import { arrivalRoad, alongArrival, arrivalProgress } from '../cinematic/pilot';
import { routeToCabin } from '../cinematic/tutorial';
import { cb } from '../cinematic/cb';
import { physics } from '../../physics/physics';
import { cabinPt, cabinGround, cabinDir, washTub, tableForTwo, Prints, Actor, fuelCan, powerRig, pourTarget, strike, type PowerRig } from '../cinematic/staging';

const anchorObj = (game: Game, place: 'cabin' | 'store', name: string): THREE.Object3D | null => (game[place]?.anchors?.[name] as THREE.Object3D | undefined) ?? null;
/** r13-opening: the cabin stove's own firelight (the unnamed point light by the stove), or null */
function coldStoveLight(game: Game): THREE.PointLight | null {
  const at = anchorObj(game, 'cabin', 'stove') ?? anchorObj(game, 'cabin', 'stove_origin');
  if (!at) return null;
  const p = at.getWorldPosition(new THREE.Vector3()), q = new THREE.Vector3();
  let best: THREE.PointLight | null = null, bd = 1.8;
  for (const l of (game.cabin?.lights ?? []) as THREE.Light[]) {
    if (l.name || !(l as THREE.PointLight).isPointLight) continue;
    const dd = l.getWorldPosition(q).distanceTo(p);
    if (dd < bd) { bd = dd; best = l as THREE.PointLight; }
  }
  return best;
}
/** a person's head, for the objective pin */

/** Pépère's standing order at Pruneau's: what the first supper is made of (only what this build sells) */
export const STANDING_ORDER: [string, number][] = [['flour', 1], ['baking_powder', 1], ['lard', 1], ['salt', 1], ['bacon', 1], ['eggs', 1], ['beans', 2], ['coffee', 1], ['potatoes', 1], ['onions', 1]];
export function giveStandingOrder(g: Game): void {
  if (g.flags.has('st:standing_order')) return;
  g.flags.add('st:standing_order');
  // Gérard boxed it and put it in the truck: it waits in the crate (the stash), where the stove's kitchen can reach it
  const inv = g.inv as unknown as { stash?: Map<string, number>; changed?: () => void };
  const got: string[] = [];
  for (const [id, n] of STANDING_ORDER) {
    if (!ITEMS[id]) continue;
    if (inv.stash) inv.stash.set(id, (inv.stash.get(id) ?? 0) + n); else g.give(id, n);
    got.push(ITEMS[id].name.replace(/\s*\(.*\)$/, '').toLowerCase());
  }
  inv.changed?.();
  if (got.length) floatText.toast(`Pépère's standing order (${got.slice(0, 4).join(', ')}${got.length > 4 ? ', and more' : ''}) goes in the crate at the cabin.`, 'pin', 5.5);
}

/** Gérard on the porch, locking up, the first night */
/** r13-opening: Gérard, on the CB in the truck (no town: he's a voice on the radio now). [line, pause after] */
const GERARD_CB: [string, number][] = [
  ['...Ray\'s truck, this is Pruneau. Ray\'s truck. ...You on the Rang yet, kid? Come back.', 0.6],
  ['Storm\'s coming in off the lake. Takes the line down up the Rang every time. I put a can of gas in your truck bed: his generator drinks like a jack on payday.', 0.7],
  ['One more thing. Ray never went out after dark. Not once, forty years. Didn\'t say why.', 1.0],
  ['...Sorry for your loss, kid. He was a pain in my neck for forty years. I\'ll miss it. Pruneau, out.', 0.2],
];

/** his note, under the second plate */
const STORM_NOTE: Block[] = [
  { t: 'h', text: 'Kid —', hand: 'caveat' },
  { t: 'p', text: 'If the power goes in a blow, leave it. Don\'t go out to the shed after dark. Not for the generator, not for anything. Wait for morning.', hand: 'caveat' },
  { t: 'p', text: 'The second plate isn\'t for company. Something has eaten off this porch since before I was born. Fill a plate, leave it on the rail, and it leaves you be.', hand: 'caveat' },
  { t: 'p', text: 'And whatever knocks, don\'t open the door.', hand: 'caveat' },
  { t: 'gap', h: 6 },
  { t: 'sig', text: '— Pépère', hand: 'caveat' },
];

/** CKLK's late bulletin (Rémi), when the radio comes on by itself */
const BULLETIN: [string, string][] = [
  ['Rémi', '...and that\'s the Habs, losing, again. Weather now. A rainfall warning for the Haute-Lièvre: forty to sixty millimetres overnight, gusts to eighty.'],
  ['Rémi', 'Hydro says expect outages up the Rang roads. Fill your lamps, folks. Stay in tonight.'],
  ['Rémi', '...And to whoever\'s up at Ray Tremblay\'s place tonight. Welcome home. Keep the door shut.'],
];

/** where the first night is (tests, the curious): the beat, and the note while it's out */
export const prologue: { beat: string; note: THREE.Object3D | null } = { beat: 'off', note: null };
/** every beat reached, with the time (s since the prologue began) and the game hour: the harness and the storyboard read this */
export const night: { beats: { id: string; t: number; hour: number }[]; clock: number; refs: Record<string, unknown> } = { beats: [], clock: 0, refs: {} };

/** something cooked (not a drink) since the watch began */
function watchSupper(g: Game): { done: () => boolean; off: () => void } {
  let ate = false;
  const onCook = (e?: { drink?: boolean }) => { if (!e?.drink) ate = true; };
  g.events.on('cooked', onCook);
  const meals0 = mealsHeld(g, ITEMS).length;
  return { done: () => ate || mealsHeld(g, ITEMS).length > meals0, off: () => { ate = ate || false; } };
}

type DoorIt = { open?: boolean; label: (c: unknown) => string; use: (c: unknown) => void };

export async function runPrologue(game: Game, d: Director): Promise<void> {
  const W = window as unknown as { __prologue: unknown; __night: unknown };
  W.__prologue = prologue; W.__night = night;
  night.clock = 0; night.beats = [];
  const beat = (id: string) => {
    prologue.beat = id;
    night.beats.push({ id, t: +night.clock.toFixed(1), hour: +game.hour.toFixed(2) });
    console.info(`[night] beat ${id} @${game.hour.toFixed(2)}`);
  };
  installObjectives(game);
  game.flags.add('opening_seen');
  const pin = new THREE.Vector3();
  const v = vehicleOf(game) as unknown as (THREE.EventDispatcher & {
    root: THREE.Object3D; speed: number; running: boolean; headlights: boolean; occupied?: boolean;
    phys?: { handbrake?: boolean; v?: number }; exitSeat?: (g: Game) => boolean; shift?: (gear: string) => void;
    tmeta?: { bed?: { z0: number; z1: number; deckY: number } };
  }) | null;

  // what the night needs, placed now (the cabin is dark until you throw the main)
  const rig = powerRig(game);
  if (rig.real) rig.setMain(false);
  // r13-opening: his stove has been cold for weeks; its light keeps a banked-fire floor (places/stove.ts) that glowed
  // in the window at the end of the road and spilled on the mud. Dark (colour only: no light count change) until lit
  const stoveLight = coldStoveLight(game);
  const emberCol = stoveLight ? stoveLight.color.clone() : null;
  if (stoveLight && !game.stove.lit) stoveLight.color.setRGB(0, 0, 0);
  const warmStove = () => { if (stoveLight && emberCol) stoveLight.color.copy(emberCol); };
  /** the stove's firelight to k of its own over secs (in the outage a shut barrel stove glows; it doesn't light the room) */
  const fadeStove = (k: number, secs: number) => {
    if (!stoveLight || !emberCol) return;
    const from = stoveLight.color.r / Math.max(1e-4, emberCol.r);
    let t = 0, done = false;
    const u = (dt: number) => {
      if (done) return;
      t += dt;
      const e = Math.min(1, t / Math.max(1e-3, secs));
      stoveLight.color.copy(emberCol).multiplyScalar(from + (k - from) * e);
      if (e >= 1) { done = true; queueMicrotask(() => { const i = game.updaters.indexOf(u); if (i >= 0) game.updaters.splice(i, 1); }); }
    };
    game.updaters.push(u);
  };
  const actor = new Actor(game);
  void actor.ready();
  /** r13-opening: the lightning's spill on it at the treeline (under the storm's sky flash alone it stayed a black shape
   *  in the fog, front-lit or backlit); added in the outage, dark, so the light-count recompile hides in the power
   *  dying rather than hitching the reveal */
  let boltLamp: THREE.PointLight | null = null;
  const prints = new Prints(game);
  const tub = washTub(game);
  const table = tableForTwo(game);
  night.refs = { rig, actor, prints, tub, table };
  // the night can't kill you (cold, hunger) before it's done with you
  const guard = (dt: number) => {
    night.clock += dt;
    if (prologue.beat === 'done') return;
    const s = game.survival as unknown as { warmth: number; kcal: number; stamina: number };
    s.warmth = Math.max(0.35, s.warmth); s.kcal = Math.max(700, s.kcal); s.stamina = Math.max(0.25, s.stamina);
  };
  game.updaters.push(guard);
  // seconds since the last call, on the night's own clock (director polls don't get a dt)
  let lastClock = 0, frameDtLast = 0;
  const frameDt = (): number => { const dt = Math.max(0, night.clock - lastClock); lastClock = night.clock; frameDtLast = Math.min(dt, 0.25); return frameDtLast; };
  // no hound on the first night (critters gate it on first_fire: set at the end)
  game.flags.delete('first_fire');
  game.inv.items.set('flashlight', 0);
  if (game.flashOn) game.flashOn = false;

  // ======================================================================== the road in: the radio, the rain, the dark
  // r13-opening (no town): Gérard is a voice on the CB; his can of gas rides in the truck bed, his order in the crate
  beat('road');
  giveStandingOrder(game);
  const can = fuelCan(game, v);
  night.refs.can = can;
  const cabinDoor = anchorObj(game, 'cabin', 'door');
  const doorPos = () => (cabinDoor ? cabinDoor.getWorldPosition(new THREE.Vector3()) : new THREE.Vector3(SPOTS.cabin.x, heightAt(SPOTS.cabin.x, SPOTS.cabin.z) + 1.5, SPOTS.cabin.z));
  setObjective({ id: 'intro:road', kicker: 'Lot 14, Rang 4', text: 'Drive down the logging road to Pépère\'s cabin', target: cabinDoor, reach: 30 });
  const phone = ensurePhone(game);
  const maps = phone.apps.maps;
  // r13-opening: where you are on the road: the truck while you drive it (player.pos lags a seat-in by a frame)
  const here = (): { x: number; z: number } => (game.mode === 'drive' && v ? v.root.position : game.player.pos);
  const toCabin = () => Math.hypot(here().x - SPOTS.cabin.x, here().z - SPOTS.cabin.z);
  const road = arrivalRoad();
  const far0 = Math.max(60, toCabin());
  if (v) void maps.setRoute(routeToCabin({ x: v.root.position.x, z: v.root.position.z }), { name: 'Lot 14 · Rang 4', arrive: 14 });
  /** 0 at the road's far end .. 1 at the cabin */
  const progress = (): number => {
    const p = here();
    if (road && road.length > 1) return THREE.MathUtils.clamp(arrivalProgress(road, p.x, p.z) / road.length, 0, 1);
    return THREE.MathUtils.clamp(1 - (toCabin() - 34) / (far0 - 34), 0, 1);
  };
  const hour0 = Math.min(game.hour > 12 ? game.hour : 19.9, 20.0);
  let roadT = 0, said = 0, nextBolt = 12, rainAt = -1, cbDone = false, cbOn = false, cbCut = false, darkened = false;
  let figure: 'no' | 'up' | 'gone' = 'no', figT = 0, figAt: THREE.Vector3 | null = null;
  const fig0 = 0.5 + Math.random() * 0.1;
  // Gérard on the CB as you roll (overs one after another, static between); whatever is on the road takes the signal
  const cbCall = async () => {
    cbOn = true;
    await cb.open(game, v?.root ?? null);
    for (const [line, gap] of GERARD_CB) {
      if (cbCut) break;
      await cb.say(game, 'gerard', 'Gérard · CB', line);
      if (cbCut) break;
      await d.sleep(gap);
    }
    if (!cbCut) cb.close(game);
    cbDone = true;
  };
  await d.until(() => {
    roadT += frameDt();
    // r13-opening: his panel was left off: no lit window waits at the end of the road (as soon as the wiring exists)
    if (!darkened && rig.real) { darkened = true; rig.setMain(false); }
    const p = progress();
    // night comes down on the logging road (the clock follows you down it) and the rain comes in with it
    const want = hour0 + (20.45 - hour0) * THREE.MathUtils.smoothstep(p, 0, 0.8);
    if (game.hour > 12 && game.hour < want) game.hour = want;
    const r = Math.round((0.25 + 0.6 * THREE.MathUtils.smoothstep(p, 0.05, 0.75)) * 20) / 20;
    if (r !== rainAt) { rainAt = r; env.rain(game, r, 10); env.wind(game, 0.35 + r * 0.4); }
    const driving = game.mode === 'drive';
    if (!cbOn && roadT > 8 && driving) void cbCall();   // after Boog's last lesson line
    if (said === 0 && cbDone && p < fig0 - 0.08) { said = 1; void maps.say('The signal is getting thin. Like soup. If I go quiet, friend, it\'s not you. It\'s the trees.', { pose: 'wipe' }); }
    // something stands at the edge of the headlights, a long way down the road; it's gone in the next flash
    if (figure === 'no' && roadT > 8 && p > fig0 && driving && v?.headlights && road && actor.loaded) {
      const m = p * road.length + 27;   // inside the headlights' reach
      if (m < road.length - 30) {
        const at = alongArrival(road, m);
        const side = Math.random() < 0.5 ? -1 : 1;
        const x = at.p.x + at.dir.z * 1.35 * side, z = at.p.z - at.dir.x * 1.35 * side;   // the road's edge, in the beams
        figAt = new THREE.Vector3(x, heightAt(x, z), z);
        actor.show(figAt, v.root.position.clone(), 'freeze');
        figure = 'up'; figT = 0; said = 2;
        night.refs.figureAt = figAt;
        // the radio goes first: Gérard's voice breaks up into a squelch, then nothing
        if (cbOn && !cbDone) { cbCut = true; cb.cut(game); }
        void maps.say('Re...calcul... Friend? There\'s someone standing on the ro—', { pose: 'point' }).then(() => { maps.clearRoute(); });
        setTimeout(() => cue.ring(1.6, 0.25), 2400);
      }
    }
    if (figure === 'up' && figAt) {
      figT += frameDtLast;
      const near = v ? v.root.position.distanceTo(figAt) : 99;
      if (near < 12 || figT > 4.2 || !v?.headlights) {
        figure = 'gone';
        env.lightning(game, false);
        cineUI.flash(0.18, 0.35);
        actor.hide();
        game.sound('branch_snap', figAt, 0.5, 0.8);
        setTimeout(() => think('...A deer. Big deer. Standing up.', 3.5), 1800);
      }
    }
    if (roadT > nextBolt) { nextBolt = roadT + 16 + Math.random() * 14; env.lightning(game, false); }
    return roadT > 1.5 && toCabin() < 34 && ((game.mode === 'drive' && Math.abs(v?.speed ?? 0) < 3) || game.mode === 'walk');
  });
  actor.hide();
  if (!cbDone && !cbCut) cb.close(game);
  completeObjective();

  // ======================================================================== arrival: the engine off, the dark
  beat('arrive');
  if (rig.real) rig.setMain(false);   // dark when you get there, whatever touched the panel meanwhile
  game.timeScale = 4;
  env.night(game, true);
  env.rain(game, 0.9, 6); env.wind(game, 0.75);
  const inCab = game.mode === 'drive' && !!v;
  const cab = v?.root ?? null;
  const cabinC = cabinPt(game, 0, 1.6, 0);
  const giveTorch = () => { game.inv.items.set('flashlight', 1); game.hands?.equip('flashlight'); game.flashOn = true; };
  await cutscene(game, d, 'arrive', async (s: Scene) => {
    if (inCab && v && cab) {
      if (v.phys) v.phys.handbrake = true;
      // 1. the cab: the engine stops, the lights die, rain drums on the roof
      const de = (v as unknown as { tmeta?: { anchors?: { driverEye?: number[] } } }).tmeta?.anchors?.driverEye;
      const eye = de ? new THREE.Vector3(de[0], de[1], de[2]) : new THREE.Vector3(0.36, 1.75, 0.1);
      const ahead = new THREE.Vector3(eye.x * 0.6, eye.y - 0.25, 20);
      // the driver's eyes, looking out at where the cabin is (the dark first, then the lightning shows it)
      const atCabin: ShotFn = (c, k) => { cab.updateWorldMatrix(true, false); c.pos.copy(eye).applyMatrix4(cab.matrixWorld); c.look.copy(ahead).applyMatrix4(cab.matrixWorld).lerp(cabinC, 0.85 + 0.15 * k); };
      void s.shot(atCabin, 30, { lens: { mm: 28 }, handheld: 0.2 });
      await s.wait(0.6);
      v.running = false;
      game.sound('veh_stop', cab.position, 0.7);
      await s.wait(1.1);
      for (const [on, t] of [[false, 0.12], [true, 0.08], [false, 0.25], [true, 0.06]] as const) { v.headlights = on; await s.wait(t); }
      v.headlights = false;
      cue.duck(0.55, 1.5);
      await s.wait(1.6);
      s.think('...Okay.', 2);
      await s.wait(2.2);
      // 2. lightning: the cabin, for a moment, through the rain on the glass
      env.lightning(game, true, cabinC);
      s.flash(0.5, 0.55);
      await s.wait(0.25);
      await s.shot(atCabin, 1.6, { lens: { mm: 45 }, handheld: 0.25 });
      s.cam.shake(0.25);
      // 3. the glovebox: the flashlight, dead, then not
      const glove = new THREE.Vector3(-0.42, eye.y - 0.62, eye.z + 0.62);
      void s.shot(mounted(cab, eye, eye.clone().add(new THREE.Vector3(-0.08, -0.08, 0.05)), glove, glove), 3.2, { lens: { mm: 35 }, handheld: 0.5, cut: false, blend: 0.6 });
      game.sound('drawer_open', cab.position, 0.6);
      await s.wait(0.9);
      game.sound('flashlight_click', undefined, 0.6); await s.wait(0.45);
      game.sound('flashlight_click', undefined, 0.6); await s.wait(0.6);
      s.think('Come on...', 1.4);
      game.sound('flashlight_click', undefined, 0.7);
      game.flashOn = true;
      await s.wait(1.0);
    } else {
      // on foot already: one look at the black shape of it in the rain
      game.flashOn = false;
      const eye = game.camera.position.clone();
      void s.shot(still(eye, cabinC), 30, { lens: { mm: 40 }, handheld: 0.6 });
      cue.duck(0.55, 1.5);
      await s.wait(2.4);
      env.lightning(game, true, cabinC); s.flash(0.5, 0.55);
      await s.wait(1.2);
      game.sound('flashlight_click', undefined, 0.7);
      game.flashOn = true;
      await s.wait(0.8);
    }
    // 4. outside: the cabin from the yard, low, the rain in the beam (the camera is yours again after this)
    const yard = cabinGround(game, -6.5, 12, 1.3), porch = cabinPt(game, -1.0, 2.0, 3.6);
    void s.shot((c, k) => { c.pos.copy(yard).lerp(cabinGround(game, -5.6, 10.2, 1.45), easeInOut(k)); c.look.copy(porch); }, 4.2, { lens: { mm: 32 }, handheld: 0.7 });
    if (inCab && v) {
      let ok = false;
      for (let i = 0; i < 6 && !ok; i++) { ok = v.exitSeat?.(game) ?? false; if (!ok) await s.wait(0.5); }
      game.mode = 'cutscene';
    }
    giveTorch();
    game.mode = 'cutscene';
    s.think('The porch light\'s out. Everything\'s out.', 3);
    await s.wait(3.6);
  }, {
    restore: 'walk', blendOut: 1.1,
    onSkip: () => {
      if (inCab && v) { v.running = false; v.headlights = false; for (let i = 0; i < 3 && game.mode !== 'walk'; i++) v.exitSeat?.(game); }
      giveTorch();
    },
  });
  if (game.mode !== 'walk') game.mode = 'walk';
  giveTorch();
  cue.unduck(3);

  // ======================================================================== the key under the tub
  beat('key');
  const doorObj = cabinDoor;
  const doorIt = doorObj?.userData.interactable as DoorIt | undefined;
  const doorLabel = doorIt?.label, doorUse = doorIt?.use;
  let rattled = false, unlocked = false;
  if (doorIt && doorLabel && doorUse) {
    doorIt.label = (c) => (unlocked ? doorLabel.call(doorIt, c) : tub.taken() ? 'Unlock the door' : 'Try the door');
    doorIt.use = (c) => {
      if (unlocked) { doorUse.call(doorIt, c); return; }
      if (tub.taken()) { unlocked = true; game.sound('drawer_close', doorPos(), 0.6, 1.6); setTimeout(() => doorUse.call(doorIt, c), 350); return; }
      game.sound('door_creak_close', doorPos(), 0.5, 1.7);
      if (!rattled) { rattled = true; think('Locked. ...He kept a spare. Under something by the steps. Always under something.', 5); }
      else think('Still locked.', 1.5);
    };
  }
  const tubAt = tub.tub.getWorldPosition(new THREE.Vector3()).setY(tub.tub.position.y + 0.4);
  setObjective({ id: 'intro:in', kicker: 'Lot 14, Rang 4', text: 'Get inside', target: () => (rattled ? (tub.lifted() ? tub.key.getWorldPosition(pin) : tubAt) : doorPos()), reach: 1.6 });
  let hintT = 0;
  await d.until(() => {
    hintT += frameDt();
    if (rattled && !tub.lifted() && hintT > 28) { hintT = 0; think('Under something. That old wash tub, by the steps?', 3.5); }
    return tub.taken() || (!doorIt && hintT > 3);
  });
  think('Same key since 1971. Same twine.', 3);
  setObjective({ id: 'intro:unlock', kicker: 'Lot 14, Rang 4', text: 'Unlock the door', target: doorPos, reach: 1.4 });
  await d.until(() => unlocked || !doorIt || (doorIt.open ?? false));
  unlocked = true;
  completeObjective();

  // ======================================================================== the door opens on black
  beat('door');
  await d.sleep(0.5);
  void cue.stinger('swell', { vol: 0.32, secs: 3.2 });
  game.sound('breath_cold', undefined, 0.5);
  await d.sleep(1.2);
  think('Smells like him. Pipe smoke and wet wool.', 3.5);
  const panelPos = rig.breakerPos();
  setObjective({ id: 'intro:breaker', kicker: 'Lot 14, Rang 4', text: 'Find the breaker panel and throw the main', target: () => rig.breakerPos(), reach: 1.4 });
  hintT = 0;
  await d.until(() => {
    hintT += frameDt();
    if (hintT > 30) { hintT = 0; think('The panel. He kept it by the door, left side. A grey box.', 3.5); }
    return rig.lit();
  });
  completeObjective();
  void panelPos;

  // ======================================================================== the lights come up: the radio comes on by itself
  beat('breaker');
  await d.sleep(1.6);
  const radioSet = radioOn(game);
  if (radioSet) setTimeout(() => radioSay(game, BULLETIN), 1400);
  await d.sleep(1.4);
  think('There you are, old place.', 3);

  // ======================================================================== wrong things
  beat('wrong');
  let sawTable = false, sawCoat = false;
  registerInteractable(table.second, {
    kind: 'custom', reach: 2.2,
    label: () => 'Look',
    use: () => {
      sawTable = true;
      think(prologue.beat === 'note' || prologue.beat === 'bed' ? 'His plate.' : 'Two plates. Two mugs. Laid out, like he was expecting someone. ...This one\'s still warm.', 5);
    },
  });
  const coats = game.cabin?.group.getObjectByName('hit_coats') ?? findHit(game, 'coats');
  const coatIt = coats?.userData.__interact as DoorIt | undefined;
  const coatUse = coatIt?.use;
  if (coatIt && coatUse) coatIt.use = () => { sawCoat = true; think('His jacket. It\'s wet. Dripping on the boards. ...He\'s been gone since April.', 5); };
  setObjective({ id: 'intro:look', kicker: 'Pépère\'s cabin', text: 'Have a look around', steps: [{ id: 'table', text: 'His table', done: false }], target: () => table.second.getWorldPosition(pin).setY(pin.y + 0.1), reach: 1.8 });
  await d.either(() => sawTable, 50);
  if (sawTable) tickObjective('table');
  else think('His table\'s set. Two places.', 3);
  await d.sleep(2.6);
  completeObjective();

  // ======================================================================== his laid fire, a match
  beat('stove');
  const st = game.stove as unknown as { kindling: number; fuel: number; lit: boolean; addWood: (kg: number, k: 'split' | 'round' | 'kindling') => void };
  if (!st.lit && st.kindling < 0.5) st.addWood(1.0, 'kindling');
  if (!st.lit && st.fuel < 2) st.addWood(3, 'split');
  game.inv.items.set('matches', 0);
  const drawer = game.cabin?.group.getObjectByName('drawer_0') ?? null;
  const box = game.toolModel('matches');
  if (box) {
    box.scale.setScalar(1);
    if (drawer) { drawer.add(box); box.position.set(0.05, 0.03, 0.05); }
    else { box.position.copy(cabinPt(game, -1.9, 1.34, -0.2)); game.scene.add(box); }
    registerInteractable(box, { kind: 'pickup', label: () => 'Take the matches', use: () => { game.give('matches'); box.removeFromParent(); game.sound('pickup', undefined, 0.5); } });
  } else game.give('matches');
  think('He always left a fire laid. Paper, kindling, splits. Just add a match.', 4.5);
  const stoveObj = anchorObj(game, 'cabin', 'stove') ?? anchorObj(game, 'cabin', 'stove_origin');
  const stoveSteps = [{ id: 'matches', text: 'Matches, in the table drawer', done: game.owns('matches') }, { id: 'light', text: 'Light his stove', done: false }];
  setObjective({
    id: 'intro:stove', kicker: 'Pépère\'s cabin', text: 'Light the stove', steps: stoveSteps, reach: 1.5,
    target: () => (!stoveSteps[0].done ? (box?.parent ? box.getWorldPosition(pin) : null) : stoveObj?.getWorldPosition(pin) ?? null),
  });
  await d.until(() => {
    if (game.owns('matches') && !stoveSteps[0].done) { stoveSteps[0].done = true; tickObjective('matches'); }
    if (game.stove.lit && !stoveSteps[1].done) { stoveSteps[1].done = true; tickObjective('light'); }
    return game.stove.lit;
  });
  warmStove();
  completeObjective();
  think('The stove ticks as it warms. Best sound in the world.', 4);

  // ======================================================================== supper
  beat('cook');
  giveStandingOrder(game);
  const sup = watchSupper(game);
  setObjective({ id: 'intro:supper', kicker: 'The first night', text: 'Cook supper on his stove: bacon and eggs (his order\'s in the crate)', target: stoveObj, reach: 1.4 });
  await d.sleep(2.5);
  think('"Hot, and enough of it." Bacon. Eggs. The rain can do what it likes.', 4.5);
  await d.either(() => sup.done(), 480);
  sup.off();
  const cooked = sup.done();
  if (cooked) { completeObjective(); set(game, 'first_supper'); }
  else setObjective(null);
  await d.sleep(cooked ? 3.2 : 0.5);

  // ======================================================================== the power dies
  beat('outage');
  table.steam(false);
  rig.flicker(1.2);
  await d.sleep(1.3);
  rig.cut();
  radioOff(game);
  fadeStove(0.35, 2.3);   // r13-opening: with the lamps (NIGHT's brown-out runs 2.3 s)
  boltLamp = new THREE.PointLight(0xcdd6ff, 0, 18, 2);
  boltLamp.name = 'r13_bolt_lamp';
  game.scene.add(boltLamp);
  const cooking = (game as unknown as { cooking?: { active?: boolean; exit?: () => void } }).cooking;
  await d.sleep(0.6);
  if (cooking?.active) cooking.exit?.();
  cue.duck(0.4, 2.5);
  await d.sleep(2.2);
  think('...', 1.6);
  await d.sleep(1.8);
  think('Storm took the line. Gérard said it would.', 3.5);
  rig.drain();
  // the night lays its prints: from the treeline to the window he ate by, then round the back to the generator
  const P = (x: number, z: number) => cabinGround(game, x, z);
  prints.walk(P(-17, -11), P(-3.55, -0.7), { stride: 1.4 });
  prints.walk(P(-3.6, -0.35), P(-3.6, 0.05), { stride: 0.4 });
  prints.walk(P(-3.4, -1.5), P(1.5, -6.6), { stride: 1.45 });
  {
    // on to the generator (NIGHT's shed, or the stand-in), stopping a stride short of it
    const g0 = P(1.5, -6.6), g1 = rig.genPos();
    const dir = new THREE.Vector3(g1.x - g0.x, 0, g1.z - g0.z);
    const L = dir.length();
    if (L > 3) prints.walk(g0, cabinGroundAt(game, g0.x + dir.x * (L - 1.4) / L, g0.z + dir.z * (L - 1.4) / L), { stride: 1.45 });
  }
  await d.sleep(2.2);
  // something bangs out by the woodshed, again and again
  const gp = rig.genPos();
  let bangs = 0, bangT = 0;
  const bang = (dt: number) => {
    bangT -= dt;
    if (bangT > 0 || bangs > 14 || prologue.beat !== 'outage') return;
    bangT = 2.6 + Math.random() * 3; bangs++;
    game.sound('door_shut', gp, 0.55, 0.9 + Math.random() * 0.15);
  };
  game.updaters.push(bang);
  await d.sleep(0.4);
  think('The generator. He had one, in the lean-to by the woodpile. And Gérard\'s gas is in the truck.', 5);
  setObjective({ id: 'intro:gen', kicker: 'The first night', text: 'Go out and start the generator', target: () => gp.clone().setY(gp.y + 0.8), reach: 2.6 });
  await d.until(() => !game.indoors && game.mode === 'walk');
  game.updaters.splice(game.updaters.indexOf(bang), 1);

  // ======================================================================== out in it
  beat('out');
  const drone: Handle = cue.drone(0.3, 6);
  const t0 = night.clock;
  // his axe, in the block, left out in the rain (pull it if you want something in your hands)
  const blockPt = anchorObj(game, 'cabin', 'chopping_block')?.getWorldPosition(new THREE.Vector3()) ?? cabinGround(game, 12.6, 2.2, 0.52);
  if (!game.owns('axe_old')) game.axeInBlock(blockPt);
  let saidPrints = false, flashed = false, paced = false;
  const firstPrint = P(-3.55, -0.7);
  // the steps that keep pace: a step for each of yours, 9 m off to the side and a little behind; one more after you stop
  const pace = pacer(game);
  await d.until(() => {
    const secs = night.clock - t0;
    const dGen = Math.hypot(game.player.pos.x - gp.x, game.player.pos.z - gp.z);
    if (!saidPrints && (game.player.pos.distanceTo(firstPrint) < 5 || (secs > 6 && nearPrints(game, prints, 3.5)))) {
      saidPrints = true;
      think('Prints. Bare feet? ...Too long. Too far apart. They come right up to the window. Where I was sitting.', 5.5);
    }
    if (!flashed && (secs > 14 || dGen < 16) && game.mode === 'walk') {
      // r13-opening: only where you'd see it (not into his wall, a trunk or the woodpile in front of your face)
      const at = flashSpot(game);
      if (at) { flashed = true; void treelineFlash(game, d, actor, at, boltLamp); }
    }
    if ((flashed || secs > 30) && !paced && secs > 3) { paced = true; pace.start(); }
    return dGen < 3.2 || can.carried();
  });

  // ======================================================================== the generator: dry
  beat('gen');
  const heart: Heart = cue.heartbeat(64, 0.0);
  heart.vol(0.35, 3);
  let poured = false;
  pourTarget(rig, can.can, () => { poured = true; can.markGone(); });
  if (!can.carried()) {
    think(rig.real ? 'Bone dry. And his can\'s empty, kicked over in the mud. ...He\'d never leave it dry.' : 'Cap\'s off. It\'s dry. Bone dry. ...He\'d never leave it dry.', 4.5);
    void cue.stinger('sting', { vol: 0.25 });
    setObjective({ id: 'intro:can', kicker: 'The first night', text: 'Get Gérard\'s gas can from the truck bed', target: () => (can.carried() ? null : can.can.getWorldPosition(pin).setY(pin.y + 0.4)), reach: 1.8 });
    await d.until(() => can.carried() || poured);
    completeObjective();
    think('Heavy. Full. Go.', 2);
    heart.rate(84);
  }
  setObjective({ id: 'intro:pour', kicker: 'The first night', text: 'Pour the gas into the generator', target: () => gp.clone().setY(gp.y + 0.6), reach: 2 });
  // the torch gutters on the way back
  let gutterT = 0;
  const gutter = (dt: number) => {
    if (poured || gutterT > 2) return;
    const dg = game.player.pos.distanceTo(gp);
    if (dg < 9) { gutterT += dt; if (gutterT < 0.9 && Math.random() < 0.5) game.flashlight.intensity *= 0.1; }
  };
  game.lateUpdaters.push(gutter);
  await d.until(() => poured);
  game.lateUpdaters.splice(game.lateUpdaters.indexOf(gutter), 1);
  completeObjective();
  rig.refill();
  for (let i = 0; i < 3; i++) game.sound('drink_gulp', gp, 0.6, 0.55 + i * 0.05);
  await d.sleep(1.4);
  heart.rate(96);
  setObjective({ id: 'intro:pull', kicker: 'The first night', text: 'Start it: pull the cord', target: () => gp.clone().setY(gp.y + 0.6), reach: 2 });
  // each pull that doesn't catch, a step behind you, closer
  let pulls = 0;
  const offPull = game.events.on('r13_gen_pull', () => { pulls++; stepBehind(game, 7 - pulls * 2.2); heart.rate(100 + pulls * 12); });
  let started = rig.genRunning();
  rig.onGenStart(() => { started = true; });
  // the first night doesn't make you fight the choke for ever: it catches on the fourth pull, whatever you did
  let forceAt = -1;
  await d.until(() => {
    if (!started && forceAt < 0 && rig.pulls() >= 4) forceAt = night.clock + 0.9;
    if (forceAt > 0 && night.clock > forceAt && !rig.genRunning()) { forceAt = 1e9; rig.forceStart(); }
    return started || rig.genRunning();
  });
  if (typeof offPull === 'function') (offPull as () => void)();
  completeObjective();
  pace.stop();

  // ======================================================================== the scare
  beat('scare');
  heart.rate(120);
  await d.sleep(1.1);
  game.sound('breath_heavy', behind(game, 1.4), 0.7, 0.7);
  await d.sleep(0.9);
  await scare(game, d, actor, rig);

  // ======================================================================== run
  beat('run');
  fadeStove(1, 0.8);   // the lamps are back on the generator
  heart.rate(150); heart.vol(0.6, 0.5);
  setObjective({ id: 'intro:run', kicker: 'The first night', text: 'Get inside', target: doorPos, reach: 1.2 });
  const chase = chaser(game);
  await d.until(() => game.indoors && game.mode === 'walk');
  chase.stop();
  completeObjective();
  // the door slams behind you
  if (doorIt?.open) doorUse?.call(doorIt, { held: '', point: doorPos(), game } as InteractCtx);
  game.sound('door_shut', doorPos(), 1);
  cineUI.flash(0.12, 0.25, '#000000');
  game.player.addShake?.(0.5);
  await d.sleep(0.7);
  game.sound('log_thud', doorPos(), 0.9, 0.7);
  await d.sleep(2.4);
  drone.stop(4);
  heart.rate(92); heart.vol(0.25, 4);
  cue.unduck(4);
  think('Okay. Okay. ...Lights are on. Stove\'s going. Okay.', 4);

  // ======================================================================== his note, and the knocking
  beat('note');
  const note = paperMesh(paintPaper(STORM_NOTE, { style: 'notebook', seed: 77 }), 0.15);
  note.position.copy(cabinPt(game, -2.18, 1.325, -0.12));
  note.rotation.set(-Math.PI / 2, 0, -0.5 + cabinYawOf(game));
  game.scene.add(note);
  prologue.note = note;
  let read = false;
  registerInteractable(note, { kind: 'paper', label: () => 'Read his note', use: () => { game.readPaper(STORM_NOTE, 77); read = true; } });
  await d.sleep(1.5);
  think('There\'s paper under his plate. That wasn\'t there before. ...Was it?', 4.5);
  setObjective({ id: 'intro:note', kicker: 'The first night', text: 'Read what\'s under the second plate', target: note, reach: 1.4 });
  await d.until(() => read);
  await d.until(() => !(game as unknown as { reading?: unknown }).reading);
  completeObjective();
  game.flags.add('ray_note');
  await d.sleep(2.2);
  // three slow knocks at the door
  heart.rate(110); heart.vol(0.45, 1);
  await cue.knock(doorPos(), 3, 1.15, 1);
  await d.sleep(3.2);
  rig.flicker(0.6);
  await d.sleep(1.6);
  // a tap at the window he ate by; a hand on the glass when you look
  const win = cabinPt(game, -2.72, 1.95, -0.3), winOut = cabinDir(game, -1, 0, 0);
  await cue.tap(win, 2, 0.45);
  let handShown = false;
  // r13-opening: on the room side of NIGHT's rain-glass overlay (cabin-local x -2.711): behind it, the lit wet pane hid it
  const showHand = () => { if (!handShown) { handShown = true; prints.hand(cabinPt(game, -2.698, 1.95, -0.3), winOut.clone().negate()); } };
  const tWin = night.clock;
  let dipAt = -1;
  await d.either(() => {
    // it's there by the time you've turned to look (it arrives while you aren't looking); if you were already
    // staring at the glass, the lamps dip and it's there when they come back (r13-opening: it used to wait 14 s)
    const f = new THREE.Vector3(); game.camera.getWorldDirection(f);
    const to = win.clone().sub(game.camera.position).normalize();
    const look = f.dot(to);
    if (!handShown && look < 0.6) showHand();
    else if (!handShown && night.clock - tWin > 3.5) {
      if (dipAt < 0) { dipAt = night.clock; rig.flicker(0.6); }
      else if (night.clock - dipAt > 0.25) showHand();
      return false;
    }
    return handShown && look > 0.92;
  }, 14);
  showHand();
  think('Whatever knocks, he said.', 3.5);
  // open the door anyway and there's nothing there: only wet prints on the boards, coming, not going
  let opened = false;
  if (doorIt && doorUse) {
    doorIt.use = (c) => {
      doorUse.call(doorIt, c);
      if (!opened && doorIt.open) {
        opened = true;
        const fl = (game.cabin?.group.position.y ?? 0) + 0.56;
        prints.walk(cabinGround(game, -1.05, 8.2), cabinPt(game, -1.05, 0.56, 3.7), { stride: 1.2, floorY: fl, floorFrom: 0.55 });
        setTimeout(() => think('Nothing. ...Wet prints on the boards. Coming. Not going.', 5), 900);
      }
    };
  }
  heart.stop(6);

  // ======================================================================== his bunk
  beat('bed');
  const bedHit = game.cabin?.group.getObjectByName('hit_bed') ?? findHit(game, 'bed');
  const bedIt = bedHit?.userData.__interact as DoorIt | undefined;
  const bedUse = bedIt?.use;
  let toBed = false;
  if (bedIt && bedUse) bedIt.use = (c) => { if (prologue.beat === 'bed') toBed = true; else bedUse.call(bedIt, c); };
  setObjective({ id: 'intro:sleep', kicker: 'The first night', text: 'Don\'t open the door. Sleep in his bunk till morning.', target: anchorObj(game, 'cabin', 'bed'), reach: 1.6 });
  await d.until(() => toBed);
  completeObjective();
  if (doorIt?.open) doorUse?.call(doorIt, { held: '', point: doorPos(), game } as InteractCtx);
  await cutscene(game, d, 'bunk', async (s) => {
    const pillow = cabinPt(game, -2.15, 1.42, -2.75), across = cabinPt(game, -1.2, 1.25, 2.6);
    void s.shot((c, k) => { c.pos.copy(pillow); c.look.copy(across).setY(across.y + Math.sin(k * 3) * 0.02); }, 14, { lens: { mm: 30 }, handheld: 0.25, cut: false, blend: 1.4 });
    await s.wait(2.4);
    s.think('Wait for morning, he said.', 3);
    await s.wait(4);
    game.sound('fire_ember_pop', anchorObj(game, 'cabin', 'stove_origin')?.getWorldPosition(new THREE.Vector3()) ?? across, 0.6);
    await s.wait(2.2);
    game.sound('floor_creak', doorPos(), 0.35, 0.8);   // on the porch boards, outside
    await s.wait(1.6);
    s.fade(true, 2.8);
    await s.wait(3);
  }, { blendOut: 0.01, onSkip: () => cineUI.fade(true, 0.2) });
  // into the night: Chapter One takes over in the morning (arc.ts)
  let slept = false;
  game.events.on('slept', () => {
    if (slept) return;
    slept = true;
    game.flags.add('intro_done');
    game.flags.add('first_fire');
    if (!has(game, 'ch:0')) set(game, 'ch:0');
    setTimeout(() => cineUI.fade(false, 2.5), 200);
  });
  beat('done');
  env.night(game, null);
  if (bedIt && bedUse) bedIt.use = bedUse;
  if (coatIt && coatUse) coatIt.use = coatUse;
  if (doorIt && doorLabel && doorUse) { doorIt.label = doorLabel; doorIt.use = doorUse; }
  bedUse?.call(bedIt, { held: '', point: game.player.pos.clone(), game } as InteractCtx);
  await d.either(() => slept || game.day >= 2, 12);
  if (!slept) {
    // sleep was refused (or there is no bunk): the night still ends
    game.flags.add('intro_done'); game.flags.add('first_fire');
    if (!has(game, 'ch:0')) set(game, 'ch:0');
    cineUI.fade(false, 2);
  }
  setObjective(null);
  unregisterInteractable(note); note.removeFromParent(); prologue.note = null;
  unregisterInteractable(table.second);
  strike(tub.tub); strike(tub.key);
  table.dispose();
  actor.dispose();
  boltLamp?.removeFromParent();
  rig.dispose();
  game.updaters.splice(game.updaters.indexOf(guard), 1);
  cue.unduck(2);
  env.rain(game, 0.25, 30); env.wind(game, 0.3);
  game.timeScale = 30;
  void radioSet;
}

// ---------------------------------------------------------------------------------------------- helpers
/** a world point on the ground */
const cabinGroundAt = (_g: Game, x: number, z: number): THREE.Vector3 => new THREE.Vector3(x, heightAt(x, z), z);
const cabinYawOf = (g: Game): number => g.cabin?.group.rotation.y ?? -0.6;
/** a hit volume of the cabin's by its cabin.json name */
function findHit(g: Game, name: string): THREE.Object3D | null {
  let hit: THREE.Object3D | null = null;
  g.cabin?.group.traverse((o) => { if (!hit && (o.name === name || o.name === `hit_${name}`) && o.userData.__interact) hit = o; });
  return hit;
}
/** a point `d` m behind the player at ear height */
function behind(g: Game, d: number): THREE.Vector3 {
  const f = new THREE.Vector3(); g.camera.getWorldDirection(f); f.y = 0; f.normalize();
  return g.player.pos.clone().addScaledVector(f, -d).setY(g.player.pos.y + 1.2);
}
/** a heavy step somewhere behind you */
function stepBehind(g: Game, dist: number): void {
  const p = behind(g, Math.max(1.6, dist));
  p.y = heightAt(p.x, p.z);
  audio.play('foot_mud', { pos: p, vol: 0.85, rate: 0.7 });
}
function nearPrints(g: Game, prints: Prints, r: number): boolean {
  for (const m of prints.group.children) if (m.position.distanceTo(g.player.pos) < r) return true;
  return false;
}

/** the steps that keep pace with yours: one of theirs for each of yours, off to the side; one more after you stop */
function pacer(g: Game): { start(): void; stop(): void } {
  let on = false, acc = 0, still = 0, owed = false;
  const last = new THREE.Vector3();
  const side = Math.random() < 0.5 ? 1 : -1;
  const tick = (dt: number) => {
    if (!on || g.mode !== 'walk' || g.indoors) return;
    const p = g.player.pos, moved = Math.hypot(p.x - last.x, p.z - last.z);
    last.copy(p);
    if (moved / Math.max(dt, 1e-3) > 0.6) {
      acc += moved; still = 0; owed = true;
      if (acc > 1.25) {
        acc = 0;
        const f = new THREE.Vector3(); g.camera.getWorldDirection(f); f.y = 0; f.normalize();
        const r = new THREE.Vector3(-f.z, 0, f.x).multiplyScalar(side * 9).addScaledVector(f, -2.5);
        const at = p.clone().add(r); at.y = heightAt(at.x, at.z);
        audio.play('foot_mud', { pos: at, vol: 0.55, rate: 0.75, delay: 0.12 });
      }
    } else {
      still += dt;
      if (owed && still > 0.45) {
        owed = false;
        const f = new THREE.Vector3(); g.camera.getWorldDirection(f); f.y = 0; f.normalize();
        const at = p.clone().add(new THREE.Vector3(-f.z, 0, f.x).multiplyScalar(side * 8.5)); at.y = heightAt(at.x, at.z);
        audio.play('foot_mud', { pos: at, vol: 0.65, rate: 0.7 });
      }
    }
  };
  return {
    start() { if (on) return; on = true; last.copy(g.player.pos); g.updaters.push(tick); },
    stop() { on = false; const i = g.updaters.indexOf(tick); if (i >= 0) g.updaters.splice(i, 1); },
  };
}

/** something follows you back to the door: heavy steps behind, closing, never quite there */
function chaser(g: Game): { stop(): void } {
  let t = 0, gap = 5.5;
  const tick = (dt: number) => {
    t -= dt;
    if (t > 0 || g.indoors) return;
    t = 0.42 + Math.random() * 0.1;
    gap = Math.max(2.6, gap - 0.12);
    stepBehind(g, gap);
  };
  g.updaters.push(tick);
  return { stop() { const i = g.updaters.indexOf(tick); if (i >= 0) g.updaters.splice(i, 1); } };
}

/** a lightning flash shows it at the treeline, where you're looking; the next flash it's gone */
/** r13-opening: where it shows in the flash: out in front of you (18 m, away from the cabin), and where the eye can
 *  reach it: a ray from the camera to its chest; when a trunk or the woodpile is in the way, it stands just this side
 *  of it, half out from behind (what a hidebehind does). Null while a wall or a trunk is right in front of your face */
function flashSpot(g: Game): THREE.Vector3 | null {
  const f = new THREE.Vector3(); g.camera.getWorldDirection(f); f.y = 0;
  if (f.lengthSq() < 1e-4) return null;
  f.normalize();
  const cabin = new THREE.Vector3(SPOTS.cabin.x, 0, SPOTS.cabin.z), eye = g.camera.position, up = new THREE.Vector3(0, 1, 0);
  let best: THREE.Vector3 | null = null, bs = -1e9;
  for (const a of [-0.45, -0.25, 0, 0.25, 0.45]) {
    const dir = f.clone().applyAxisAngle(up, a);
    const far = g.player.pos.clone().addScaledVector(dir, 18); // r13-opening: 24 m was lost in the black fog
    const to = new THREE.Vector3(far.x, heightAt(far.x, far.z) + 1.5, far.z).sub(eye);
    const len = to.length();
    if (len < 1) continue;
    to.divideScalar(len);
    let hit = -1;
    try { hit = physics.rayToi(eye, to, len - 0.8); } catch { hit = -1; }
    const reach = hit < 0 ? len : hit - 0.8;
    if (reach < 10) continue;
    const p = eye.clone().addScaledVector(to, reach);
    p.y = heightAt(p.x, p.z);
    const s = reach * 0.6 + Math.min(p.distanceTo(cabin), 30) - Math.abs(a) * 8;
    if (s > bs) { bs = s; best = p; }
  }
  return best;
}

/** a far bolt's strokes (NIGHT's storm.ts): a leader flicker, the main stroke, a re-strike, the afterglow */
const BOLT_KEYS: [number, number][] = [[0, 0], [0.03, 0.45], [0.09, 0.08], [0.14, 0.75], [0.24, 0.2], [0.31, 0.5], [0.5, 0.1], [0.8, 0]];
async function treelineFlash(g: Game, d: Director, actor: Actor, at: THREE.Vector3, lamp: THREE.PointLight | null): Promise<void> {
  await actor.ready();
  // r13-opening: the bolt behind you, so the flash lights its front (a bolt beyond it left a black shape on black trees)
  env.lightning(g, false, g.player.pos.clone().multiplyScalar(2).sub(at));
  if (lamp) {
    // its share of the flash: cold light from high on your side of it, on the strokes of the bolt
    const toYou = g.player.pos.clone().sub(at).setY(0).normalize();
    lamp.position.copy(at).addScaledVector(toYou, 2.5); lamp.position.y += 3.5;
    let t = 0;
    const u = (dt: number) => {
      t += dt;
      let k = 0;
      for (let i = 1; i < BOLT_KEYS.length; i++) {
        const [t0, v0] = BOLT_KEYS[i - 1], [t1, v1] = BOLT_KEYS[i];
        if (t <= t1) { k = v0 + (v1 - v0) * (t - t0) / (t1 - t0); break; }
      }
      lamp.intensity = 70 * k;
      if (t >= BOLT_KEYS[BOLT_KEYS.length - 1][0]) { lamp.intensity = 0; queueMicrotask(() => { const i = g.updaters.indexOf(u); if (i >= 0) g.updaters.splice(i, 1); }); }
    };
    g.updaters.push(u);
  }
  actor.show(at, g.player.pos, 'idle');
  night.refs.flashAt = at.toArray();
  await d.sleep(0.45);
  actor.hide();
  await d.sleep(1.2);
  think('...Was that—', 2.5);
  await d.sleep(1.4);
  g.sound('branch_snap', at, 0.7);
}

/** it catches, the lights come back, and it is right behind you */
async function scare(g: Game, d: Director, actor: Actor, rig: PowerRig): Promise<void> {
  await actor.ready();
  const eye = g.camera.position.clone();
  const f = new THREE.Vector3(); g.camera.getWorldDirection(f); f.y = 0; f.normalize();
  const yaw0 = Math.atan2(f.x, f.z);
  // r13-opening: it stands in the mouth of his generator shed, on the path home (NIGHT's shed has a back wall, a side
  // wall and a roof: straight behind you was a wall). Without the shed: behind you, between you and the cabin
  const shed = g.home.generator.shed ?? null;
  const mouth = shed?.getObjectByName('gen_shed')?.getWorldPosition(new THREE.Vector3()) ?? null;
  const toward = (mouth ?? (g.cabin?.anchors?.door as THREE.Object3D | undefined)?.getWorldPosition(new THREE.Vector3()) ?? g.player.pos.clone().addScaledVector(f, -3))
    .clone().sub(g.player.pos).setY(0);
  if (toward.lengthSq() < 0.04 || (!mouth && toward.clone().normalize().dot(f) > 0.3)) toward.copy(f).multiplyScalar(-1);
  const reach = THREE.MathUtils.clamp((mouth ? toward.length() + 0.9 : 2.3), 2.3, 4.6);
  toward.normalize();
  const at = g.player.pos.clone().addScaledVector(toward, reach);
  at.y = heightAt(at.x, at.z);
  actor.show(at, g.player.pos, 'freeze');
  g.flashOn = true;
  // the shortest way round to it, always more than a half turn's worth of whip
  let turn = Math.atan2(toward.x, toward.z) - yaw0;
  while (turn > Math.PI) turn -= Math.PI * 2;
  while (turn < -Math.PI) turn += Math.PI * 2;
  const whip = (c: Parameters<ShotFn>[0], k: number) => {
    const e = easeIn(Math.min(1, k * 1.15));
    const y = yaw0 + turn * e;
    c.pos.copy(eye);
    c.look.set(eye.x + Math.sin(y) * 4, eye.y + 0.25 * e, eye.z + Math.cos(y) * 4);
  };
  await cutscene(g, d, 'scare', async (s) => {
    await s.shot(whip, 0.42, { lens: { mm: 30 }, handheld: 0.8 });
    // the hit: stinger, a white flash, the camera jolts; it's there, in the torch beam, too tall, not moving
    void cue.stinger('hit', { vol: 1 });
    cue.whoosh(0.5);
    s.flash(0.18, 0.5);
    s.cam.shake(1.6);
    const face = at.clone().setY(at.y + 2.0);
    void s.shot(still(eye, face), 1.4, { lens: { mm: 34 }, handheld: 0.9 });
    rig.flicker(0.8);
    await s.wait(0.75);
    // the torch dies for a breath; when it comes back, nothing
    g.flashOn = false;
    await s.wait(0.32);
    actor.hide();
    g.flashOn = true;
    g.sound('flashlight_click', undefined, 0.6);
    await s.wait(0.9);
    // you're left facing where it stood: the way home
    g.player.yaw = Math.atan2(-toward.x, -toward.z);
    g.player.pitch = -0.04;
  }, { skippable: false, blendIn: 0, blendOut: 0.35, letterbox: false });
  actor.hide();
}

// ---------------------------------------------------------------------------------------------- the radio (Ray's set)
interface RadioLike { sets?: { on: boolean; obj: THREE.Object3D; name?: string }[]; queue?: [string, string][]; gapT?: number; lineT?: number }
const radioOf = (g: Game): RadioLike | null => ((window as unknown as { __stories?: { radio?: RadioLike } }).__stories?.radio ?? null) ?? (void g, null);
/** Ray's set comes on (its own switch, as if the power woke it) */
function radioOn(g: Game): RadioLike | null {
  const r = radioOf(g);
  const set0 = r?.sets?.find((x) => /ray/i.test(x.name ?? '')) ?? r?.sets?.[0];
  if (!r || !set0) return null;
  if (!set0.on) (set0.obj.userData.__interact as DoorIt | undefined)?.use({ held: '', point: set0.obj.position, game: g });
  return r;
}
function radioSay(g: Game, lines: [string, string][]): void {
  const r = radioOf(g);
  if (!r || !r.sets?.some((s) => s.on)) return;
  r.queue = lines.map((l) => [l[0], l[1]] as [string, string]);
  r.gapT = 0.3; r.lineT = 0;
}
function radioOff(g: Game): void {
  const r = radioOf(g);
  for (const s of r?.sets ?? []) if (s.on) (s.obj.userData.__interact as DoorIt | undefined)?.use({ held: '', point: s.obj.position, game: g });
}
void lookToward;
