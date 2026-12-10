// r13-arc: the set-piece nights, one per chapter. Each is the chapter's scare, staged: it waits for its moment (late,
// at home), takes the night over from the director's ordinary events, plays them in an order that builds, gives the
// player one choice that matters (open the door or not, go out to the generator or not, keep the fire or lose it)
// and ends on a cinematic shot (the cutscene runner in scene.ts, on the cinematic toolkit). What it leaves behind
// (flags, prints, the stash, the fire) is what the morning report reads.
//
//   knock      Ch1 "Gone up the line"   odd     the bush goes silent; steps up onto the porch; three knocks. Open the
//                                               door and the camera follows the wet boot prints back to the trees:
//                                               they come, none go. Something at the treeline.
//   generator  Ch2 "The plates"         wrong   the generator dies; out in the dark to it, steps that walk when you
//                                               walk and stop a step after you stop; when the lights come back you see
//                                               from the yard the door open, and someone standing in it against the light.
//   storm      Ch3 "Camp Kettle"        hunted  a storm; his radio: "Don't open the door. It knocks like me." Three
//                                               flashes, three places, the last one at the glass. His knock, his voice.
//                                               Open the door and it's in; the bar holds if you set it.
//   siege      Ch4 "The lake"           truth   the generator drained; it walks round and round the cabin till first
//                                               light, trying everything (the glass, the door, your own voice). Keep
//                                               the stove burning. At dawn, the crane shot: a ring of prints.
import * as THREE from 'three';
import type { Game } from '../game';
import { audio } from '../../audio/audio';
import { heightAt } from '../../world/layout';
import { homeInstalled } from '../../world/power/api';
import { CABIN } from '../../places/cabin';
import { still, dolly, crane, easeOut } from '../cinematic/camera';
import { cineUI } from '../cinematic/overlay';
import { has, set, clear } from '../stories/kit';
import { chapter } from '../stories/arc';
import type { Stage } from './stage';
import type { NightDirector } from './director';
import { cutscene, up } from './scene';
import { knock, walk, flash, speak } from './events';
import { silence, endSilence, stinger, swell, sputter } from './sfx';
import { nightNo, addFear, setFear, fear, barred } from './state';

export interface SetPiece {
  id: string;
  title: string;
  /** the chapter it belongs to */
  ch: number;
  /** due (the story has got this far) */
  armed: (g: Game) => boolean;
  /** its moment has come tonight */
  ready: (g: Game, s: Stage) => boolean;
  run: (g: Game, s: Stage, d: NightDirector) => Promise<void>;
}

const late = (g: Game, from: number, to = 4.5): boolean => g.hour >= from || g.hour < to;
const ground = (p: THREE.Vector3): THREE.Vector3 => { p.y = heightAt(p.x, p.z); return p; };
const D2 = CABIN.D / 2;

/** the weather for a set-piece (game.home when installed; the game's own target weather until then) */
function storm(g: Game, rain: number, wind: number, fade = 12): void {
  g.home.weather.setRain(rain, fade);
  g.home.weather.setWind(wind);
  if (!homeInstalled()) {
    const t = (g as unknown as { targetWeather?: { cloud: number; rain: number; fog: number; storm: number } }).targetWeather;
    if (t) { t.rain = rain; t.storm = Math.max(0, wind - 0.2); t.cloud = Math.max(t.cloud, 0.6 + rain * 0.4); }
  }
}

/** the food in the crate goes (it came in): returns what went */
function raid(g: Game, ids: string[], n = 2): string[] {
  const took: string[] = [];
  for (const id of ids) if (g.inv.stashTake(id, n) > 0) took.push(id);
  return took;
}

/** steps that walk when you walk, and stop one step after you stop (outside, behind you) */
function echo(s: Stage): () => void {
  const g = s.g;
  let t = 0, moving = 0, last = g.player.pos.clone(), extra = 0;
  const f = (dt: number) => {
    if (g.mode !== 'walk' || g.indoors) return;
    const d = Math.hypot(g.player.pos.x - last.x, g.player.pos.z - last.z);
    last.copy(g.player.pos);
    const v = dt > 0 ? d / dt : 0;
    if (v > 0.8) { moving = 0.5; extra = 1; } else moving -= dt;
    t -= dt;
    if (t > 0) return;
    if (moving > 0 || extra > 0) {
      if (moving <= 0) extra--;
      audio.play('nt_step', { pos: s.behind(6.5, 0.12), vol: 0.55, rate: 0.78 });
      if (Math.random() < 0.25) audio.play('nt_twig', { pos: s.behind(7, 0.3), vol: 0.35 });
      t = 0.6;
    }
  };
  g.updaters.push(f);
  return () => { const i = g.updaters.indexOf(f); if (i >= 0) g.updaters.splice(i, 1); };
}

export const SETPIECES: SetPiece[] = [
  // ============================================================================================== Ch1: three knocks
  {
    id: 'knock', title: 'Three knocks', ch: 1,
    armed: (g) => nightNo(g) >= 2,
    ready: (g, s) => late(g, 23) && s.inCabin(),
    run: async (g, s) => {
      silence(95, 0.05);
      await s.clock.wait(4);
      s.think('It\'s gone quiet. Not the quiet you get up here. Like the whole bush is holding its breath.', 5);
      await s.clock.wait(9);
      swell(10, 0.18);
      await walk(s, s.porchPath(), { pace: 1.05, vol: 1 });
      await s.clock.wait(2.6);
      await knock(s, s.doorFace, { vol: 1 });
      // wet boot prints: from the trees to the door, none going back
      const from = ground(s.local(-5.5, 0, D2 + 17));
      s.decals.clear('porch');
      s.decals.prints('porch', from, s.doorOut, { floorY: s.floorY, floorFrom: 0.82 });
      s.log('sp_knock', 'Steps up onto the porch, three knocks. Wet prints from the trees to the door; none going back.', 'door');
      await s.clock.wait(1.4);
      s.think('Three knocks. Three in the morning, and nobody for nine miles. ...Do I open it?', 5);
      s.goal = { text: 'Somebody knocked', kicker: 'Open the door, or don\'t' };
      const opened = await s.clock.until(() => !!s.door?.open, 32);
      s.goal = null;
      if (opened) {
        set(g, 'sp_knock_opened');
        await s.puppet.ready();
        await cutscene(g, s, async (sc) => {
          const step = s.doorOut, door = up(s.local(-1.05, CABIN.FLOOR, D2 + 0.1), 1.62);
          // the doorstep: the last print, right at the sill
          sc.sub('Nobody.', '', 2.4);
          if (!await sc.shot(still(door, up(step, 0)), 2.8, { lens: { mm: 32 }, handheld: 0.5 })) return;
          // low along the prints, out toward the trees
          const lowA = up(s.local(-1.3, 0, D2 + 1.6), 0.55), lowB = up(ground(s.local(-3.6, 0, D2 + 9)), 0.45);
          sc.sub('Boot prints. Wet. Coming up out of the trees, right to the door.', '', 4.6);
          if (!await sc.shot(dolly(lowA, lowB, () => up(from, 0.6)), 5, { lens: { mm: 24 }, handheld: 0.35 })) return;
          // turned round on the trail: the cabin, the door open, the light on the boards; no prints going back
          const back = up(ground(s.local(-4.4, 0, D2 + 12)), 0.7);
          sc.sub('None going back.', '', 3.4);
          if (!await sc.shot(dolly(back, up(ground(s.local(-3.9, 0, D2 + 10.5)), 0.9), up(s.doorOut, 0.9)), 4, { lens: { mm: 40 }, handheld: 0.3 })) return;
          // the long lens on the treeline from the doorway: something there, between two trunks; then it isn't
          s.puppet.show(ground(from.clone().add(s.dir(0.2, 0, 1).multiplyScalar(5))), step, 'peek');
          await sc.shot(still(door, up(from, 1.6)), 2.6, { lens: { mm: 85 }, handheld: 0.7 });
          s.puppet.pose('vanish');
          await sc.wait(0.6);
          s.puppet.hide();
        }, { name: 'sp_knock', onSkip: () => s.puppet.hide() });
        s.puppet.hide();
        addFear(g, 0.1);
        s.think('Shut it. Shut the door. ...Bar it. There\'s a plank for it, Pépère said. Use the plank.', 5);
      } else {
        await s.clock.wait(9);
        g.sound('floor_creak', s.windows()[0].stand, 0.8, 0.7);
        audio.play('nt_breath', { pos: s.windows()[0].at, vol: 0.5, rate: 0.8 });
        set(g, 'sp_knock_held');
        await s.clock.wait(2);
        s.think('It never walked away. It\'s still standing out there on the boards. Waiting.', 5);
      }
      await s.clock.wait(20);
      endSilence(12);
    },
  },

  // ============================================================================================== Ch2: the generator
  {
    id: 'generator', title: 'The generator', ch: 2,
    armed: (g) => chapter(g) >= 2,
    ready: (g, s) => late(g, 22) && s.atHome(28),
    run: async (g, s) => {
      const h = g.home;
      const gen = (): THREE.Vector3 => (homeInstalled() && h.generator.pos.lengthSq() > 1 ? h.generator.pos.clone() : ground(s.local(-5.5, 0, -5.5)));
      s.flicker(2.4);
      await s.clock.wait(2.5);
      if (!homeInstalled()) sputter(gen().setY(gen().y + 0.6), 0.9);
      s.dark(true, 'generator', 'spark');
      set(g, 'power_out_tonight');
      s.log('sp_generator', 'The generator died. Somebody had pulled the plug lead.', 'shed');
      await s.clock.wait(1.6);
      s.think('The lights. ...The generator\'s quit. It\'s out back, in the dark. Take the flashlight.', 5);
      s.goal = { text: 'Get the generator going', kicker: 'The power\'s out', target: gen() };
      const stopEcho = echo(s);
      await s.puppet.ready();
      let peeked = false;
      const restored = () => s.lit;
      // out to it: the steps that walk when you walk; one glimpse at the edge of the light
      const reached = await s.clock.until(() => {
        if (!peeked && !g.indoors && s.atHome(30) && Math.random() < 0.004) {
          peeked = true;
          s.puppet.show(s.ahead(13, (Math.random() < 0.5 ? -1 : 1) * 1.05), g.player.pos, 'peek', { shy: 0.45 });
        }
        return restored() || g.player.pos.distanceTo(gen()) < 2.8;
      }, 220);
      // at the generator: it's yours to start (the power systems' own pull cord) ... or it starts itself
      let itself = false;
      if (reached && !restored()) {
        s.think('The lead\'s off the plug. ...Pulled off. Not shaken loose. Pulled.', 4.5);
        if (homeInstalled()) h.generator.repair?.('spark');
        const mine = await s.clock.until(restored, homeInstalled() ? 40 : 4);
        if (!mine) { itself = true; s.dark(false); }
      } else if (!restored()) { itself = true; s.dark(false); }
      stopEcho();
      s.goal = null;
      s.puppet.hide();
      // the lights come back, and from the yard: the door's open, and somebody is standing in it against the light
      const wasBarred = barred(g);
      if (wasBarred) clear(g, 'barred');
      if (s.door && !s.door.open) s.door.use();
      const sill = s.local(-1.05, CABIN.FLOOR, D2 - 0.45), mid = s.local(-1.05, CABIN.FLOOR + 1.25, D2);
      await cutscene(g, s, async (sc) => {
        s.puppet.show(sill, s.local(-1.05, 0, D2 + 10), 'idle', { floorY: s.floorY, maxH: 2.05 });
        const yard = up(ground(s.local(-0.2, 0, D2 + 12)), 1.62);
        sc.sub(itself ? 'It caught. By itself. ...The lights came back on.' : 'The lights came back on.', '', 3.4);
        if (!await sc.shot(still(yard, mid), 3.6, { lens: { mm: 40 }, handheld: 0.55 })) return;
        const near = up(ground(s.local(-0.9, 0, D2 + 9)), 1.7), nearer = up(ground(s.local(-1.0, 0, D2 + 6.2)), 1.7);
        sc.sub(wasBarred ? 'The door was open. The bar was off. ...From the inside.' : 'The door was open. And somebody was standing in it.', '', 4.2);
        const push = sc.shot(dolly(near, nearer, () => mid.clone(), easeOut), 4.6, { lens: { mm: 70 }, handheld: 0.4 });
        await sc.wait(2.4);
        s.puppet.pose('peek');
        audio.play('nt_breath', { pos: mid, vol: 0.3, rate: 0.7 });
        await push;
        // the lights stutter, and it's gone
        s.flicker(0.7);
        sc.flash(0.25, 0.25);
        await sc.wait(0.35);
        s.puppet.hide();
        await sc.shot(still(nearer, mid.clone()), 2.2, { lens: { mm: 70 }, handheld: 0.4 });
        sc.sub('Gone. ...It was waiting for me to get the lights back on.', '', 3.6);
        await sc.wait(3.4);
      }, { name: 'sp_generator', onSkip: () => s.puppet.hide() });
      s.puppet.hide();
      s.decals.clear('inside');
      s.decals.prints('inside', s.doorIn, s.bed, { floorY: s.floorY, floorFrom: 0, stride: 0.7 });
      s.log('sp_generator', 'When the lights came back, somebody was standing in the open door. Wet prints from the door to his bunk.', 'door');
      addFear(g, 0.12);
      s.think('The door\'s open. Wet prints. From the door. To his bunk. ...It sat on his bunk.', 5.5);
    },
  },

  // ============================================================================================== Ch3: the storm
  {
    id: 'storm', title: 'The storm', ch: 3,
    armed: (g) => has(g, 'camp'),
    ready: (g, s) => late(g, 22.5) && s.inCabin(),
    run: async (g, s, d) => {
      storm(g, 1, 0.9, 18);
      await s.clock.wait(6);
      flash(g, false);
      await s.clock.wait(5);
      await d.play('radio');
      await s.clock.wait(3);
      // three flashes from the front window: the treeline, the woodpile, the glass
      const front = s.windows()[0];
      await s.puppet.ready();
      const eye = front.at.clone().addScaledVector(front.normal, -1.1).setY(front.at.y - 0.12);
      const out = front.at.clone().addScaledVector(front.normal, 22);
      const p1 = ground(front.at.clone().addScaledVector(front.normal, 24).add(s.dir(-1, 0, 0).multiplyScalar(3)));
      const p2 = ground(front.at.clone().addScaledVector(front.normal, 10).add(s.dir(1, 0, 0).multiplyScalar(2.2)));
      await cutscene(g, s, async (sc) => {
        if (!await sc.shot(still(eye, out), 1.6, { lens: { mm: 35 }, handheld: 0.5 })) return;
        for (const [i, p] of [p1, p2].entries()) {
          s.puppet.show(p, eye, i ? 'idle' : 'freeze');
          sc.flash(0.35, 0.8); flash(g, i > 0);
          await sc.wait(0.2);
          s.puppet.hide();
          if (!await sc.wait(2.3 + i * 0.4)) return;
        }
        // the last one: at the glass, close enough to fog it
        s.puppet.show(front.stand, eye, 'idle', { floorY: front.floorY });
        sc.flash(0.5, 1); flash(g, true);
        stinger(0.55); sc.jolt(1.2);
        await sc.wait(0.42);
        s.puppet.hide();
        cineUI.fade(true, 0.05);
        await sc.wait(0.9);
        cineUI.fade(false, 0.6);
      }, { name: 'sp_storm', blendIn: 0.6, onSkip: () => { s.puppet.hide(); cineUI.fade(false, 0.3); } });
      s.puppet.hide();
      s.decals.handprint('glass', front.at.clone().add(new THREE.Vector3(0.12, -0.08, 0)), front.normal);
      s.log('sp_storm', 'In three flashes: at the treeline, at the woodpile, at the glass.', 'window');
      addFear(g, 0.12);
      s.think('It was at the glass. RIGHT at the glass. ...Where is it now?', 4.5);
      await s.clock.wait(8);
      // his knock, his voice
      await d.play('voice');
      s.goal = { text: 'It\'s at the door', kicker: 'Don\'t open it' };
      const opened = await s.clock.until(() => !!s.door?.open, 26);
      s.goal = null;
      if (barred(g) && !opened) {
        audio.play('nt_rattle', { pos: s.doorIn, vol: 1 });
        await s.clock.wait(1.2);
        audio.play('nt_rattle', { pos: s.doorIn, vol: 1, rate: 0.9 });
        set(g, 'sp_storm_held');
        s.log('sp_storm', 'It tried the door. The bar held.', 'door');
        await s.clock.wait(1.5);
        s.think('It tried the latch. The bar held. ...The bar held.', 4.5);
      } else if (opened) {
        // the scare that lands: it's on the step, and then it's in
        s.puppet.show(s.doorOut, g.player.pos, 'lunge', { floorY: s.floorY });
        stinger(0.8); flash(g, true);
        g.player.addShake(1.3);
        g.R.fx.flash = 1;
        await s.clock.wait(0.55);
        s.puppet.hide();
        if (s.door?.open) s.door.use();
        g.stove.lit = false; g.stove.level = 0; g.stove.fuel = Math.max(0, g.stove.fuel - 3);
        const took = raid(g, ['jerky', 'bacon', 'bread', 'beans'], 3);
        g.stove.roomTemp = Math.max(-2, g.stove.roomTemp - 6);
        set(g, 'sp_storm_opened');
        addFear(g, 0.3);
        s.log('sp_storm', `I opened the door. It came in. The fire's out${took.length ? '; the food from the crate is gone' : ''}.`, 'inside');
        await s.clock.wait(2.5);
        s.think('...The fire\'s out. The crate\'s open. It was IN here. It was in here and I let it in.', 6);
      } else {
        await d.play('scratch');
        set(g, 'sp_storm_held');
      }
      await s.clock.wait(40);
      storm(g, 0.5, 0.4, 60);
    },
  },

  // ============================================================================================== Ch4: the siege
  {
    id: 'siege', title: 'Till first light', ch: 4,
    armed: (g) => has(g, 'hammer'),
    ready: (g, s) => g.hour >= 2.3 && g.hour < 4 && s.inCabin(),
    run: async (g, s, d) => {
      const h = g.home;
      silence(400, 0.04);
      s.flicker(1.5);
      await s.clock.wait(1.6);
      if (!homeInstalled()) sputter(ground(s.local(-5.5, 0, -5.5)).setY(heightAt(0, 0) + 0.6), 0.9);
      s.dark(true, 'siege', 'fuel');
      set(g, 'power_out_tonight');
      await s.clock.wait(2);
      s.think('The line\'s dead. The generator didn\'t catch. ...Its tank. I filled it at supper. I\'m not going out there. Not tonight. Keep the fire up till it\'s light.', 7);
      s.log('sp_siege', 'The line went dead at half past two and the generator wouldn\'t take over: the tank was dry. I filled it at supper.', 'shed');
      s.goal = { text: 'Keep the stove burning till first light', kicker: 'Don\'t go out' };
      const waves = ['around', 'tap', 'rattle', 'around', 'scratch', 'myvoice', 'glass', 'around', 'knocks', 'around', 'breath'];
      let wi = 0, cold = 0, outside = 0, lost = false, circuits = 0, next = 6;
      const ring = s.aroundPath();
      while (g.hour < 5.5 || g.hour > 12) {
        await s.clock.wait(0.5);
        // the fire is what keeps it out
        cold = g.stove.lit && g.stove.level > 0.06 ? Math.max(0, cold - 1) : cold + 0.5;
        outside = s.inCabin() ? 0 : outside + 0.5;
        if (cold > 28 || outside > 14) { lost = true; break; }
        if (cold === 8) s.think('The fire. The fire\'s going out. FEED IT.', 3.5);
        if (outside === 3) s.think('Get back inside. Get back INSIDE.', 3);
        next -= 0.5;
        if (next > 0) continue;
        next = 32 + Math.random() * 14 - fear(g) * 8;
        const w = waves[wi++ % waves.length];
        if (w === 'around') {
          circuits++;
          await walk(s, circuits % 2 ? ring : [...ring].reverse(), { pace: 0.8, vol: 0.85 });
          s.decals.prints(`ring${circuits}`, ring[0], ring[3], { size: 1.05 });
          s.decals.prints(`ring${circuits}b`, ring[3], ring[6], { size: 1.05 });
        } else if (w === 'rattle') {
          audio.play('nt_rattle', { pos: s.doorIn, vol: 1 });
          await s.clock.wait(1.4);
          audio.play('nt_rattle', { pos: s.doorIn, vol: 1, rate: 0.85 });
          if (!barred(g) && s.door && !s.door.open) { s.door.use(); g.stove.roomTemp -= 3; s.think('The door. It opened the DOOR. Shut it. Bar it!', 4); }
          else s.think('The bar jumps in its brackets. ...Hold. Hold.', 3.5);
        } else if (w === 'myvoice') {
          const at = s.doorOut.clone().setY(s.doorOut.y + 1.6);
          speak(s, 'player', 'At the door', 'Let me in. It\'s me. Let me in.', at, { tone: 'whisper', dur: 4, vol: 0.75 });
          await s.clock.wait(5);
          s.think('That\'s... that\'s MY voice. It\'s wearing my voice now.', 5);
          s.log('sp_siege', 'My own voice at the door, asking to be let in.', 'door');
        } else if (w === 'breath') {
          audio.play('nt_breath', { pos: s.windows()[2].at, vol: 0.6, rate: 0.75 });
        } else await d.play(w);
      }
      s.goal = null;
      if (lost) {
        // it came in
        await s.puppet.ready();
        await cutscene(g, s, async (sc) => {
          s.dark(true);
          if (s.door && !s.door.open) s.door.use();
          s.puppet.show(s.doorIn, g.player.pos, 'walk', { floorY: s.floorY });
          sc.jolt(0.6);
          if (!await sc.shot(still(up(s.local(0.6, CABIN.FLOOR, -1.4), 1.2), up(s.doorIn, 1.6)), 2.2, { lens: { mm: 28 }, handheld: 0.9, roll: 0.12 })) return;
          stinger(0.9); sc.flash(0.6, 1); sc.jolt(1.6);
          s.puppet.pose('lunge');
          await sc.wait(0.5);
          cineUI.fade(true, 0.05);
          s.puppet.hide();
          audio.play('nt_breath', { pos: g.player.pos, vol: 0.9, rate: 0.7 });
          await sc.wait(4);
        }, { name: 'sp_siege_lost', skippable: false, onSkip: () => s.puppet.hide() });
        s.puppet.hide();
        g.hour = 6.2;
        raid(g, ['jerky', 'bacon', 'bread', 'beans', 'fish', 'trout', 'meat', 'venison', 'stew'], 99);
        g.survival.stamina = Math.min(g.survival.stamina, 0.25);
        setFear(g, 1);
        if (s.door?.open) s.door.use();
        s.dark(false);
        set(g, 'sp_siege_lost');
        cineUI.fade(false, 2.2);
        s.log('sp_siege', 'The fire went out and it came in. I woke on the floor at six. The food is gone. The plates are stacked on the table, licked clean.', 'inside');
        await s.clock.wait(2.5);
        s.think('Alive. ...I\'m alive. The plates are stacked on the table. Licked clean. It let me live. Why did it let me live.', 7);
      } else {
        endSilence(6);
        set(g, 'sp_siege_held');
        s.dark(false);
        // every circuit it walked, in the mud: a ring round the cabin
        for (let k = 0; k < 3; k++) {
          const r2 = s.aroundPath().map((p) => ground(p.add(s.dir(1, 0, 0).multiplyScalar((k - 1) * 0.35))));
          for (let i = 0; i < r2.length - 1; i++) s.decals.prints(`dawn${k}_${i}`, r2[i], r2[i + 1], { size: 1.05, stride: 0.85 });
        }
        await cutscene(g, s, async (sc) => {
          const c = s.local(0, 0, 0);
          sc.sub('First light.', '', 2.6);
          if (!await sc.shot(still(up(s.doorOut, 1.6), up(ground(s.local(0, 0, D2 + 14)), 2)), 2.8, { lens: { mm: 35 }, handheld: 0.3 })) return;
          sc.sub('It walked round the cabin all night. Round and round and round.', '', 5);
          if (!await sc.shot(crane(ground(s.local(4, 0, D2 + 5)), 1.4, 15, up(s.doorOut, 0.4), up(c, 0)), 7, { lens: { mm: 24 }, handheld: 0.2 })) return;
          sc.sub('It could have come in. It wanted me to know it could.', '', 4);
          await sc.wait(3.6);
        }, { name: 'sp_siege_dawn' });
        s.log('sp_siege', 'I kept the fire till first light. A ring of prints all round the cabin, worn into the mud.', 'ring');
        s.think('Hollis knew. Délima knew. ...Supper. It wants supper. It always did.', 5);
      }
    },
  },
];
