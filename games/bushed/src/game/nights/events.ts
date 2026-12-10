// r13-arc: the night's events, one small scene each. The director (director.ts) picks them by chapter, fear,
// weather, the power and what you're doing; set-pieces (setpieces.ts) string them together. Each one:
//   minCh      the first chapter it can come in (the story escalates: odd things first, wrong things later)
//   cooldown   nights before it may come again (and its weight falls each time it has played: rarely repeats)
//   weight     how much it wants to happen now (0: it can't)
//   run        plays it (dt-timed through the stage clock; resolves when it's over)
//
//   knocks       three knocks on the door (or on a tree behind you, outside); boot prints on the porch that come
//                and never go
//   porch        heavy steps along the porch boards that stop at the door, or at the window
//   radio        Ray's set comes on by itself; his voice through the hiss, then off (the switch was off)
//   lightning    a flash, and in it a figure at the treeline (or at the woodpile, or at your window); then nothing
//   generator    the generator coughs and dies (sabotaged), the lights go
//   moved        something in the cabin isn't where it was: the door open, the stove door open, wet prints to his
//                bunk, the jerky gone from the crate
//   hidebehind   always just out of view: at the edge of your eye behind a trunk (or past the window), gone when you
//                look, a twig behind you instead
//   silence      the bush stops: no frogs, no wind in the spruce, no owls; then one thing, far off
//   tap          tapping on the glass of the window you're not looking at; a long hand print on it after
//   voice        his voice at the door: "Kid? It's cold. Let me in." It knocks like him. It isn't him.
//   scratch      nails dragged slowly down the log wall at the head of the bunk
//   glass        a window breaks
import * as THREE from 'three';
import type { Game } from '../game';
import { audio } from '../../audio/audio';
import { voice } from '../../audio/voice';
import { floatText } from '../../ui/float';
import { uiFlicker } from '../../ui/type';
import { talk } from '../talk';
import { heightAt } from '../../world/layout';
import { homeInstalled } from '../../world/power/api';
import { set } from '../stories/kit';
import { chapter } from '../stories/arc';
import type { Stage } from './stage';
import { radioHiss, swell, stinger, scratch, sputter, silence } from './sfx';
import { fear, barred, windowBroken, nightNo } from './state';

export interface NightEvent {
  id: string;
  title: string;
  minCh: number;
  cooldown: number;
  fear: number;
  weight: (s: Stage) => number;
  run: (s: Stage, forced: boolean) => Promise<void>;
}

const W = (n: number) => (n > 0 ? n : 0);
const night = (g: Game) => g.hour >= 20.5 || g.hour < 5.5;
const storm = (g: Game) => Math.max(g.weather.storm, g.weather.rain * 0.6, g.home.weather.rain ?? 0);
const thunder = (g: Game, delay: number) => { if (homeInstalled()) g.home.weather.thunder(delay); else setTimeout(() => g.sound('weather_thunder', undefined, 0.9), delay * 1000); };
/** a flash of lightning (the real sky's, or the renderer's flash when the weather isn't installed) */
export function flash(g: Game, near = true): void {
  if (homeInstalled()) g.home.weather.lightning({ near, thunder: true });
  else { g.R.fx.flash = 1; thunder(g, near ? 0.4 : 2.5); }
}
/** a voice line out of a thing (the radio, the door): voiced, and floated over it */
export function speak(s: Stage, who: string, name: string, text: string, at: THREE.Object3D | THREE.Vector3, o: { tone?: 'whisper' | ''; dur?: number; vol?: number } = {}): void {
  try { voice.say(who, text, { at, maxDur: o.dur ?? 5, volume: o.vol ?? 0.85, tone: o.tone ?? '' }); } catch { /* no voice */ }
  talk.quiet = true;
  const p = at instanceof THREE.Vector3 ? at : at.getWorldPosition(new THREE.Vector3());
  floatText.say(text, { at: p, who: name, kind: 'speech', dur: (o.dur ?? 5) + 1.5, priority: 3 });
  talk.quiet = false;
}
/** three knocks at a point (his rhythm: one, a breath, two) */
export async function knock(s: Stage, at: THREE.Vector3, o: { n?: number; gap?: number; ray?: boolean; vol?: number } = {}): Promise<void> {
  const n = o.n ?? 3, gap = o.gap ?? 0.62;
  for (let i = 0; i < n; i++) {
    audio.play('nt_knock', { pos: at, vol: o.vol ?? 1, rate: 0.92 });
    await s.clock.wait(o.ray && i === 0 ? gap * 1.7 : gap);
  }
}
/** steps along a path of points (one every `pace` s); resolves at the end */
export async function walk(s: Stage, pts: THREE.Vector3[], o: { pace?: number; sound?: string; vol?: number; stopIf?: () => boolean } = {}): Promise<void> {
  const pace = o.pace ?? 0.78;
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1], L = a.distanceTo(b), n = Math.max(1, Math.round(L / 0.75));
    for (let k = 0; k < n; k++) {
      if (o.stopIf?.()) return;
      const p = a.clone().lerp(b, k / n);
      audio.play(o.sound ?? 'nt_step', { pos: p.setY(p.y + 0.1), vol: o.vol ?? 0.9, rate: 0.85 });
      if (Math.random() < 0.3) s.g.sound('floor_creak', p, 0.4);
      await s.clock.wait(pace * (0.9 + Math.random() * 0.25));
    }
  }
}
/** the cold comes in (the cabin loses heat) */
function draught(g: Game, k: number): void { g.stove.roomTemp = Math.max(-2, g.stove.roomTemp - k); }

// ---------------------------------------------------------------------------------------------- texts by chapter
const RADIO: string[][] = [
  ['...Cookee here. Cold up at the camp tonight. ...Kid? You awake?', 'You found the can. Good. Keep jerky in your pocket.'],
  ['...plates are empty, kid. It\'s hungry. Put something out. Hot.', 'Thursday. Gérard leaves it on the rail. I can\'t carry much any more.'],
  ['Don\'t open the door tonight. It knocks like me.', '...It learned my knock. Forty years it listened to me knock.'],
  ['It\'s round the back. Keep the fire up. Keep the fire up. Keep the—', 'Hollis knows. Ask Hollis what we did in \'51.'],
  ['Supper\'s at sundown, kid. Ring it once.', 'I\'ll be along. ...So will it.'],
];
const VOICE_OUT: string[][] = [
  ['Kid? ...It\'s me.'],
  ['Kid? It\'s cold out here. Let me in.', '...I can see the stove through the window. Let me in.'],
  ['Kid. Open the door. It\'s Pépère.', 'Open the door, kid. I\'m cold. I\'m so cold.'],
];

export const EVENTS: NightEvent[] = [
  // ------------------------------------------------------------------ knocks
  {
    id: 'knocks', title: 'Three knocks', minCh: 1, cooldown: 1, fear: 0.12,
    weight: (s) => (night(s.g) ? (s.inCabin() ? 1.2 : s.atHome(60) ? 0.6 : 0.3) : 0),
    run: async (s) => {
      const g = s.g;
      if (s.inCabin() || s.atHome(12)) {
        const ch = chapter(g);
        await knock(s, s.doorFace, { ray: ch >= 3, gap: ch >= 4 ? 0.48 : 0.66 });
        // the prints on the porch: from the trees to the door, and none going back
        const from = s.local(-6, 0, 18); from.y = heightAt(from.x, from.z);
        s.decals.clear('porch');
        s.decals.prints('porch', from, s.doorOut, { floorY: s.floorY, floorFrom: 0.82 });
        s.log('knocks', 'Three knocks at the door.', 'door');
        await s.clock.wait(2.2);
        s.think(ch >= 3 ? 'Three knocks. His knock. ...He\'s dead. He\'s DEAD.' : ch >= 2 ? 'Three knocks again. Polite. Patient.' : 'Somebody knocked. Three times. It\'s three in the morning and there\'s nobody for nine miles.', 5);
      } else {
        const p = s.behind(22, 0.5);
        for (let i = 0; i < 3; i++) audio.play('bigfoot_wood_knock', { pos: p, vol: 0.9, delay: 0.2 + i * 0.8 });
        s.log('knocks', 'Three knocks on a tree, out in the dark.');
        await s.clock.wait(3);
        s.think('Three knocks. From the trees, behind me. Wood on wood.', 4.5);
      }
    },
  },
  // ------------------------------------------------------------------ steps on the porch
  {
    id: 'porch', title: 'Footsteps on the porch', minCh: 1, cooldown: 1, fear: 0.1,
    weight: (s) => (night(s.g) && s.inCabin() ? 1 : 0),
    run: async (s) => {
      const path = s.porchPath();
      const toWin = Math.random() < 0.5;
      if (toWin) { path.pop(); path.push(s.windows()[0].stand); }
      await walk(s, path, { pace: 0.9 });
      s.g.sound('floor_creak', path[path.length - 1], 0.6, 0.8);
      s.log('porch', toWin ? 'Steps on the porch, to the window.' : 'Steps on the porch, to the door.', toWin ? 'window' : 'door');
      await s.clock.wait(1.6);
      s.think(toWin ? 'Boots on the porch boards. They stopped. At the window.' : 'Somebody walked up onto the porch. And stopped at the door. ...No knock.', 4.5);
      if (toWin) audio.play('nt_breath', { pos: s.windows()[0].at, vol: 0.5, rate: 0.82, delay: 2.4 });
    },
  },
  // ------------------------------------------------------------------ the radio
  {
    id: 'radio', title: 'The radio, by itself', minCh: 1, cooldown: 2, fear: 0.1,
    weight: (s) => (s.radio && s.inCabin() && night(s.g) ? 1 + (s.g.day % 7 === 3 ? 1.5 : 0) : 0),
    run: async (s) => {
      const g = s.g, r = s.radio;
      if (!r) return;
      const at = r.getWorldPosition(new THREE.Vector3());
      g.sound('flashlight_click', at, 0.8, 0.7);
      audio.play('nt_crackle', { pos: at, vol: 0.7 });
      radioHiss(at, 9, 0.4);
      await s.clock.wait(1.6);
      const lines = RADIO[Math.min(RADIO.length - 1, Math.max(0, chapter(g) - 1))];
      speak(s, 'ray', 'Ray\'s radio', lines[0], r, { dur: 4.5 });
      await s.clock.wait(5.5);
      audio.play('nt_crackle', { pos: at, vol: 0.6 });
      if (lines[1]) { speak(s, 'grandpa', 'Ray\'s radio', lines[1], r, { dur: 4.5, vol: 0.7 }); await s.clock.wait(5); }
      g.sound('flashlight_click', at, 0.7, 0.6);
      s.log('radio', 'His radio came on by itself: "' + lines[0] + '"');
      await s.clock.wait(1.5);
      s.think(g.home.power.on ? 'The set is off. The switch is off. I didn\'t touch it.' : 'The power\'s out. The radio\'s on the power. ...It spoke anyway.', 5);
      set(g, 'heard_radio');
    },
  },
  // ------------------------------------------------------------------ a figure in a lightning flash
  {
    id: 'lightning', title: 'A figure in the lightning', minCh: 2, cooldown: 1, fear: 0.16,
    weight: (s) => (night(s.g) && (s.lookingOut(0.7) || !s.g.indoors) ? 0.4 + storm(s.g) * 2 : 0),
    run: async (s, forced) => {
      const g = s.g, P = s.puppet;
      await P.ready();
      const win = s.lookingOut(0.9);
      // somewhere it will be seen: past the window you're at, or ahead of you at the treeline
      const far = win ? win.at.clone().addScaledVector(win.normal, 26 + Math.random() * 8) : s.ahead(28 + Math.random() * 6, (Math.random() - 0.5) * 0.4);
      far.y = heightAt(far.x, far.z);
      if (!forced && storm(g) < 0.2) swell(4, 0.2);
      P.show(far, g.player.pos, 'freeze');
      flash(g, true);
      await s.clock.wait(0.22);
      P.hide();
      await s.clock.wait(2.6 + Math.random());
      // the second flash: closer (half way), or gone
      const closer = Math.random() < 0.6 || chapter(g) >= 3;
      if (closer) { const mid = far.clone().lerp(g.player.pos, 0.55); mid.y = heightAt(mid.x, mid.z); P.show(mid, g.player.pos, 'idle'); }
      flash(g, true);
      await s.clock.wait(0.18);
      P.hide();
      s.log('lightning', closer ? 'In the lightning: something tall at the treeline. Then closer.' : 'In the lightning: something tall at the treeline.', 'tree');
      await s.clock.wait(1.4);
      s.think(closer ? 'There was somebody at the trees. Then— halfway. Halfway to me.' : 'In the flash. At the trees. Something standing. Too tall. Too thin.', 5);
    },
  },
  // ------------------------------------------------------------------ the generator dies
  {
    id: 'generator', title: 'The generator dies', minCh: 2, cooldown: 2, fear: 0.08,
    weight: (s) => (night(s.g) && s.atHome(60) ? (s.g.home.power.on ? 1 : 0.1) : 0),
    run: async (s) => {
      const g = s.g, h = g.home;
      const kinds = ['spark', 'fuel', 'choke'] as const;
      const kind = kinds[nightNo(g) % 3];
      if (homeInstalled() && h.generator.running) { h.power.flicker?.(2.5); await s.clock.wait(2.6); h.generator.sabotage(kind); }
      else if (homeInstalled() && h.power.on) { h.power.flicker?.(2); await s.clock.wait(2); h.power.cut('storm'); }
      else { sputter(s.local(-6, 1, -6), 0.8); await s.clock.wait(3.5); }
      set(g, 'power_out_tonight');
      s.log('generator', kind === 'fuel' ? 'The generator ran dry. The tank was full at supper.' : kind === 'spark' ? 'The generator died. The plug lead was pulled off.' : 'The generator choked and died.', 'shed');
      await s.clock.wait(1.2);
      s.think(kind === 'fuel' ? 'The generator. ...I filled it at supper. I FILLED it.' : 'The lights. ...The generator\'s stopped.', 4.5);
    },
  },
  // ------------------------------------------------------------------ things moved
  {
    id: 'moved', title: 'Things moved', minCh: 2, cooldown: 1, fear: 0.1,
    weight: (s) => (s.inCabin() ? 0.9 : s.atHome(40) ? 0.5 : 0),
    run: async (s) => {
      const g = s.g, door = s.door;
      const can: string[] = [];
      if (door && !door.open && !barred(g) && !s.looking(s.doorIn, 0.9) && s.inCabin()) can.push('door');
      if (!g.stove.doorOpen && !s.looking(s.stove, 0.9)) can.push('stove');
      if (!s.decals.has('inside')) can.push('prints');
      if (g.inv.stashed('jerky') > 0) can.push('jerky');
      const pick = can[Math.floor(Math.random() * can.length)] ?? 'prints';
      if (pick === 'door') {
        audio.play('nt_creak', { pos: s.doorIn, vol: 0.9 });
        door!.use();
        draught(g, 2);
        s.log('moved', 'The door opened by itself.', 'door');
        await s.clock.wait(2.5);
        s.think('The door. It\'s open. ...I closed it. I know I closed it.', 4.5);
      } else if (pick === 'stove') {
        g.stove.doorOpen = true;
        g.sound('stove_door_open', s.stove, 0.8, 0.85);
        s.log('moved', 'The stove door swung open.');
        await s.clock.wait(2);
        s.think('The stove door\'s open. Like somebody wanted to see the fire.', 4);
      } else if (pick === 'jerky') {
        g.inv.stashTake('jerky', 1);
        s.log('moved', 'A pack of jerky gone from the crate.');
        s.think('Something rustled at the crate. ...Paper.', 3);
      } else {
        s.decals.clear('inside');
        s.decals.prints('inside', s.doorIn, s.bed, { floorY: s.floorY, floorFrom: 0, stride: 0.7 });
        s.log('moved', 'Wet boot prints on the floor, from the door to his bunk.', 'inside');
        await s.clock.wait(1);
        if (s.inCabin()) s.think('...The floor\'s wet. Prints. From the door. To his bunk.', 5);
      }
    },
  },
  // ------------------------------------------------------------------ the hidebehind, always just out of view
  {
    id: 'hidebehind', title: 'Just out of view', minCh: 1, cooldown: 0, fear: 0.12,
    weight: (s) => (night(s.g) ? (!s.g.indoors ? 1.6 : s.lookingOut(0.9) ? 0.5 : 0) : 0),
    run: async (s) => {
      const g = s.g, P = s.puppet;
      await P.ready();
      let seen = false;
      // up to three hops, closer each time, each at the edge of your eye
      for (let hop = 0; hop < 3 && !seen; hop++) {
        const d = [17, 11, 6.5][hop];
        const side = Math.random() < 0.5 ? -1 : 1;
        const win = g.indoors ? s.lookingOut(1.2) : null;
        let at: THREE.Vector3;
        if (win) { at = win.at.clone().addScaledVector(win.normal, d * 0.6).add(new THREE.Vector3((Math.random() - 0.5) * 4, 0, (Math.random() - 0.5) * 4)); at.y = heightAt(at.x, at.z); }
        else at = s.ahead(d, side * (0.95 + Math.random() * 0.25));
        P.show(at, g.player.pos, 'peek', { shy: 0.42 });
        P.onSeen = () => { seen = true; };
        const ok = await s.clock.until(() => seen, 14);
        if (!ok) { P.hide(); await s.clock.wait(1.5); }
      }
      if (seen) {
        audio.play('nt_twig', { pos: s.behind(5, 0.2), vol: 1 });
        s.log('hidebehind', 'Something at the edge of my eye, behind a tree. Gone when I looked.', 'tree');
        await s.clock.wait(1.4);
        s.think(['There. Behind the— ...nothing. A twig, behind me.', 'Something was looking round that trunk. Was.', 'Always behind the tree I\'m not looking at, he wrote.'][Math.floor(Math.random() * 3)], 4.5);
      } else {
        P.hide();
        audio.play('nt_breath', { pos: s.behind(2.2, 0), vol: 0.45, rate: 0.8 });
        s.log('hidebehind', 'Breathing, close behind me. Nothing there.');
        await s.clock.wait(2.5);
        s.think('Breathing. Right behind me. ...Don\'t turn round. Don\'t.', 4);
      }
    },
  },
  // ------------------------------------------------------------------ animal silence
  {
    id: 'silence', title: 'The bush goes quiet', minCh: 1, cooldown: 1, fear: 0.08,
    weight: (s) => (night(s.g) ? 0.8 : 0),
    run: async (s) => {
      const g = s.g;
      silence(42);
      s.log('silence', 'Everything went quiet. The frogs, the owls. All at once.');
      await s.clock.wait(7);
      s.think(g.weather.rain > 0.3 ? 'Even the rain sounds far away. ...The frogs stopped. All of them. At once.' : 'It\'s gone quiet. Not quiet. Silent. Nothing\'s moving out there.', 5);
      const hound = (g.critters as unknown as { hound?: { state: string; object: THREE.Object3D } } | null)?.hound;
      if (hound?.state === 'companion') { await s.clock.wait(5); g.sound('hound_whine', hound.object.position, 0.7); }
      await s.clock.wait(20);
      audio.play('creature_distant_scream', { pos: s.behind(160, 0.8), vol: 0.5 });
    },
  },
  // ------------------------------------------------------------------ tapping on the glass
  {
    id: 'tap', title: 'Tapping on the glass', minCh: 2, cooldown: 2, fear: 0.12,
    weight: (s) => (night(s.g) && s.inCabin() ? 0.9 : 0),
    run: async (s) => {
      const g = s.g;
      const wins = s.windows().filter((w) => !s.looking(w.at, 0.7));
      const w = wins[Math.floor(Math.random() * wins.length)] ?? s.windows()[1];
      audio.play('nt_tap', { pos: w.at, vol: 0.85 });
      await s.clock.wait(2.4);
      audio.play('nt_tap', { pos: w.at, vol: 0.7, rate: 0.9 });
      s.decals.handprint('glass', w.at.clone().add(new THREE.Vector3(0, -0.05, 0)), w.normal);
      s.log('tap', `Tapping on the ${w.id} window. A hand print on the glass, outside.`, 'window');
      await s.clock.wait(1.6);
      s.think(`Tapping. On the ${w.id === 'front' ? 'front' : w.id === 'left' ? 'side' : 'kitchen'} window. Fingernails. Patient.`, 4.5);
      void g;
    },
  },
  // ------------------------------------------------------------------ his voice at the door
  {
    id: 'voice', title: 'His voice at the door', minCh: 3, cooldown: 2, fear: 0.16,
    weight: (s) => (night(s.g) && s.inCabin() ? 0.8 + fear(s.g) : 0),
    run: async (s) => {
      const g = s.g;
      const set3 = VOICE_OUT[Math.min(VOICE_OUT.length - 1, Math.max(0, chapter(g) - 3))];
      await knock(s, s.doorFace, { ray: true });
      await s.clock.wait(1.8);
      for (const line of set3) {
        speak(s, 'grandpa', 'At the door', line, s.doorOut.clone().setY(s.doorOut.y + 1.6), { dur: 4, tone: 'whisper', vol: 0.75 });
        await s.clock.wait(5.2);
        if (s.door?.open) break;
      }
      s.log('voice', 'His voice at the door. Asking to come in.', 'door');
      await s.clock.wait(1);
      if (!s.door?.open) s.think('That\'s his voice. That\'s his voice and he is in the ground in Hearst.', 5);
    },
  },
  // ------------------------------------------------------------------ nails on the logs
  {
    id: 'scratch', title: 'Scratching on the wall', minCh: 2, cooldown: 2, fear: 0.1,
    weight: (s) => (night(s.g) && s.inCabin() ? 0.7 : 0),
    run: async (s) => {
      const [a, b] = s.bunkWall();
      scratch(a, b, 3.2, 0.6);
      await s.clock.wait(4.2);
      scratch(b.clone().add(new THREE.Vector3(0, 0.6, 0)), a.clone().add(new THREE.Vector3(0, -0.4, 0)), 2.2, 0.45);
      s.decals.claws('claws', a.clone().lerp(b, 0.4), s.dir(-1, 0, 0));
      s.log('scratch', 'Scratching down the wall at the head of the bunk. Outside.', 'wall');
      await s.clock.wait(2.6);
      s.think('Something dragged its nails down the logs. Right where I sleep.', 4.5);
    },
  },
  // ------------------------------------------------------------------ the window breaks
  {
    id: 'glass', title: 'The window breaks', minCh: 4, cooldown: 3, fear: 0.22,
    weight: (s) => (night(s.g) && s.inCabin() && !windowBroken(s.g) ? 0.2 + fear(s.g) * 0.5 : 0),
    run: async (s) => {
      const g = s.g;
      const w = s.windows()[1];
      audio.play('nt_glass', { pos: w.at, vol: 1 });
      stinger(0.45);
      set(g, 'win_broken');
      draught(g, 4);
      g.player.addShake(0.4);
      s.log('glass', 'The side window broke inwards. Glass on the floor.', 'window');
      await s.clock.wait(1.5);
      s.think('The side window. In. ...Cold air. Rain coming in. Board it, board it, BOARD it.', 5);
    },
  },
];
export const EVENT_IDS = EVENTS.map((e) => e.id);
export const eventById = (id: string): NightEvent | undefined => EVENTS.find((e) => e.id === id);

/** a gutter of the words on screen, a beat after a scare (the thought is up by then) */
export function gutter(): void { setTimeout(uiFlicker, 1600 + Math.random() * 1400); }
