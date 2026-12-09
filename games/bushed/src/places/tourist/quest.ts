// r10-tourist: "The Missing Cast", the tourist centre's little mystery.
//   1. The Grosnez Cast (the biggest track ever cast in Canada) is gone from its tray on the information counter
//      (r11-toys: the museum room is gone; the cast lived on a plinth there). There is a
//      note where it stood, signed with a J with a heart over it.
//   2. Gérard asks you to find it (a chain in the quests system, src/game/stories/quests.ts). The note points at the
//      campground: "by the lake, where HE walks".
//   3. Past the tent pads toward the lake: a line of big prints pressed into the mud, too regular, every one the
//      same foot. At the end, the cast itself, muddy, and a sign in felt pen. Somebody has been making proof.
//   4. And beside the fake trail, going the other way, a second line of prints that nobody pressed. When you lift
//      the cast, something knocks on a tree.
//   5. Carry the cast back (it is heavy: 9 kg; or wrap it and pack it, RMB) and set it in its tray. Gérard pays
//      and throws in a blind box. Jojo, if asked, "was just helping".
import * as THREE from 'three';
import type { Game } from '../../game/game';
import { CHAINS } from '../../game/stories/quests';
import { has, set, clear, think, noted, paperOn, pay } from '../../game/stories/kit';
import { makePhysical, removeProp, type PhysProp } from '../../game/physprops';
import type { Interactable } from '../../game/interact';
import { heightAt, SPOTS, WORLD } from '../../world/layout';

import { floatText } from '../../ui/float';
import { part } from './assets';
import type { Block } from '../../ui/paper';

export const castHome = (g: unknown): boolean => !!g && has(g as Game, 'cast_home');

let chained = false;
function chain(): void {
  if (chained) return;
  chained = true;
  CHAINS.push({
    id: 'cast', npc: 'gerard', who: 'Gérard', steps: [
      {
        id: 'find', todo: 'Find the Grosnez Cast and put it back in its tray on the tourist centre counter',
        requires: (g) => has(g, 'cast_note'),
        give: [
          '{close} You found the note. In the tray. Yes. My father poured that cast in 1964, on the Grosnez road, with two Mounties holding the flashlight.',
          '{think} A J with a heart over it. I know exactly one person who dots her J with a heart. She is nine and three-quarters, and her father is camped by the lake.',
          'I don\'t want trouble for anybody. I just want it back on the counter before the tour bus on Saturday. Will you go and look?',
        ],
        nag: ['The campground, by the lake. A J with a heart. And be gentle with the cast, it is older than me and it is plaster.'],
        done: (g) => has(g, 'cast_home'),
        ready: 'The Grosnez Cast is back in its tray. Gérard will want to know.',
        thanks: [
          '{happy} Back in the tray? Ha! The dust line fits. My father would have sat down on the floor.',
          '{think} Footprints, you say. A whole trail of them, all the same foot, and a sign... "PROOF". Ah, Jojo. She only wanted somebody to believe her.',
          '{close} And the other prints. The ones going the other way. ...We don\'t put those on the postcards.',
          'Here, for your trouble. And the next blind box is on the house. Tell Odile I said so, she won\'t believe you either.',
        ],
        reward: (g) => { pay(g, 30); set(g, 'bobble_free'); floatText.toast('Your next <b>BUSHED BOBBLERS</b> box is free.', 'card', 4); },
      },
    ],
  });
}

/** the plinth's say in the plinth-top interactable (index.ts): null label = the plain exhibit card */
export interface PlinthHook { label(): string | null; use(): boolean }

/** the museum side and the trail; called once when the tourist centre goes live */
export function installCastQuest(g: Game, annex: THREE.Object3D, plinthTop: THREE.Vector3, ex: THREE.Object3D): PlinthHook {
  chain();
  annex.updateWorldMatrix(true, false);
  const plinthWorld = () => annex.localToWorld(plinthTop.clone());
  const annexYaw = () => new THREE.Euler().setFromQuaternion(annex.getWorldQuaternion(new THREE.Quaternion()), 'YXZ').y;
  let cast: { obj: THREE.Object3D; prop: PhysProp } | null = null;

  // ---- the note on the empty plinth
  let note: THREE.Mesh | null = null;
  const NOTE: Block[] = [
    { t: 'h', text: 'DEAR TOURIST CENTRE', hand: 'patrick' },
    { t: 'p', text: 'I BORROWED IT. I will bring it back. I need it for PROOF because NOBODY believes me about what I saw by the lake.', hand: 'patrick' },
    { t: 'p', text: 'It is by the lake where HE walks. Don\'t tell my dad.', hand: 'patrick' },
    { t: 'gap', h: 6 },
    { t: 'p', text: '♥\nJ.', hand: 'patrick' },
  ];
  const readNote = () => { if (set(g, 'cast_note')) { think('A J with a heart over it. Gérard will know whose that is.', 4); noted(g, 'The Grosnez Cast is missing from the tourist centre counter. A note, signed J.'); } };
  if (!has(g, 'cast_home')) {
    note = paperOn(g, NOTE, 641, plinthWorld().add(new THREE.Vector3(0, 0.004, 0)), annexYaw() + 0.35, {
      width: 0.15, label: 'Read the note in the tray', style: 'notebook', take: readNote,
    });
  }

  // ---- the trail by the lake: fake prints (one foot, pressed again and again), the real ones, the cast
  const C = SPOTS.campsite, L = SPOTS.lake;
  const dir = new THREE.Vector2(L.x - C.x, L.z - C.z).normalize();
  const side = new THREE.Vector2(-dir.y, dir.x);
  const dry = (x: number, z: number) => heightAt(x, z) > WORLD.waterY + 0.35;
  const along = (d: number, s = 0) => new THREE.Vector2(C.x + dir.x * d + side.x * s, C.z + dir.y * d + side.y * s);
  // walk out from the camp until the shore is near, keep the end on dry ground
  let end = 38;
  while (end > 20 && !dry(along(end).x, along(end).y)) end -= 2;
  const mud = new THREE.MeshStandardMaterial({ color: 0x3a2d22, roughness: 0.95, metalness: 0 });
  const printSrc = ex.getObjectByName('ex_grosnez_cast') as THREE.Mesh | undefined;
  const prints = new THREE.Group();
  prints.name = 'cast_trail';
  g.scene.add(prints);
  const printAt = (x: number, z: number, yaw: number, scale: number, darker = 1) => {
    if (!printSrc || !dry(x, z)) return;
    // the print is the cast turned inside out: a flattened negative in a puddle of dark mud
    const m = (printSrc.clone(true) as THREE.Mesh);
    m.traverse((o) => { const mm = o as THREE.Mesh; if (mm.isMesh) { mm.material = mud; mm.castShadow = false; mm.receiveShadow = true; } });
    m.scale.set(scale, -0.25, scale);
    m.position.set(x, heightAt(x, z) + 0.028 * darker, z);
    m.rotation.y = yaw;
    prints.add(m);
  };
  const fwdYaw = Math.atan2(dir.x, dir.y) + Math.PI / 2;
  // the fake trail: every print the same left foot, dead straight, evenly spaced (Jojo's stride with a 9 kg cast)
  for (let d = 14, k = 0; d < end - 1.5; d += 1.25, k++) printAt(along(d, (k % 2 ? 0.28 : -0.28)).x, along(d, (k % 2 ? 0.28 : -0.28)).y, fwdYaw + (k % 2 ? 0.05 : -0.04), 1);
  // the real ones: longer stride, wandering, toes turned out, going back into the trees
  for (let d = end + 2, k = 0; d > 6; d -= 1.9, k++) {
    const wob = Math.sin(d * 0.37) * 1.2 + 3.4;
    printAt(along(d, wob + (k % 2 ? 0.4 : -0.4)).x, along(d, wob + (k % 2 ? 0.4 : -0.4)).y, fwdYaw + Math.PI + (k % 2 ? 0.25 : -0.25), 1.12, 1.4);
  }

  // ---- the cast (at the trail's end, on the plinth if it is home, nowhere if it is in the pack)
  const castAt = along(end, 0.5);
  const spawnCast = (p: THREE.Vector3, yaw: number) => {
    const src = part(ex, 'ex_grosnez_cast');
    if (!src) return;
    const o = new THREE.Group();
    o.name = 'grosnez_cast';
    o.add(src);
    o.position.copy(p);
    o.rotation.y = yaw;
    g.scene.add(o);
    const prop = makePhysical(o, { mass: 9, label: 'the Grosnez Cast' });
    o.userData.grosnezCast = true;
    o.userData.onCastHome = () => castBack();
    cast = { obj: o, prop };
    const it = o.userData.__interact as Interactable;
    const base = it.label;
    const baseUse = it.use;
    it.label = (c) => { const l = base(c); return l && !has(g, 'cast_home') ? `${l} (heavy)  ·  RMB wrap it and pack it` : l; };
    it.use = (c) => {
      baseUse(c);
      if (!has(g, 'cast_home') && set(g, 'cast_found')) found();
    };
    it.alt = () => {
      if (has(g, 'cast_home')) return;
      if (set(g, 'cast_found')) found();
      removeProp(prop);
      cast = null;
      set(g, 'cast_packed');
      g.sound('bag_rustle', undefined, 0.6);
      floatText.say('<i>You wrap it in your coat and work it into the pack. It weighs as much as a small dog and it is colder than one.</i>', { dur: 5 });
    };
  };
  const found = () => {
    const at = cast?.obj.position.clone() ?? new THREE.Vector3(castAt.x, heightAt(castAt.x, castAt.y), castAt.y);
    // something in the trees answers
    const knockAt = at.clone().add(new THREE.Vector3(side.x * 28 - dir.x * 10, 2, side.y * 28 - dir.y * 10));
    setTimeout(() => g.sound('bigfoot_wood_knock', knockAt, 0.9), 1600);
    setTimeout(() => g.sound('bigfoot_wood_knock', knockAt, 0.7), 2500);
    setTimeout(() => think('Two knocks. Wood on wood, out past the second line of prints. The ones nobody made with a cast.', 5), 3400);
    noted(g, 'Found the Grosnez Cast by the lake, at the end of a trail of fake prints. Not all the prints were fake.');
  };
  const castBack = () => {
    if (!set(g, 'cast_home')) return;
    clear(g, 'cast_packed');
    note?.removeFromParent();
    if (note) delete note.userData.__interact;
    g.sound('log_thud', plinthWorld(), 0.5);
    think('Back where the dust says it belongs. Gérard will want to know.', 4);
  };
  if (has(g, 'cast_home')) spawnCast(plinthWorld().add(new THREE.Vector3(0, 0.002, 0)), annexYaw()); // (lengthwise in the tray)
  else if (!has(g, 'cast_packed')) spawnCast(new THREE.Vector3(castAt.x, heightAt(castAt.x, castAt.y) + 0.02, castAt.y), fwdYaw + 0.4);

  // the felt-pen sign beside it
  if (!has(g, 'cast_home')) {
    const s = along(end + 0.6, -0.5);
    paperOn(g, [
      { t: 'h', text: 'PROOF', hand: 'patrick' },
      { t: 'p', text: 'BIGFOOT WAS HERE. These are HIS footprints. I saw him with my own eyes on Tuesday.', hand: 'patrick' },
      { t: 'p', text: 'signed, a witness', hand: 'patrick' },
    ], 642, new THREE.Vector3(s.x, heightAt(s.x, s.y) + 0.03, s.y), fwdYaw, { width: 0.2, style: 'kraft', label: 'Read the sign' });
  }

  // the plinth top (index.ts asks first): unwrap the packed cast, or read the note
  return {
    label: () => {
      if (has(g, 'cast_home')) return null;
      if (has(g, 'cast_packed')) return 'Unwrap the Grosnez Cast and set it in its tray';
      if (note?.parent) return 'Read the note in the tray';
      return null;
    },
    use: () => {
      if (has(g, 'cast_home')) return false;
      if (has(g, 'cast_packed')) { spawnCast(plinthWorld().add(new THREE.Vector3(0, 0.002, 0)), annexYaw()); castBack(); return true; }
      if (note?.parent) { g.readPaper(NOTE, 641); readNote(); return true; }
      return false;
    },
  };
}


