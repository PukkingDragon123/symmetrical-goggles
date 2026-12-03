// The first hour, from the moment the opening (the drive into town with Boogle Maps) hands over at Pruneau's:
//
//   Pruneau's      meet Gérard (who knows you by the eyebrows, gives you Pépère's standing order, and tells you
//                  about the tab nobody can close: every Thursday since the funeral, jerky off the porch rail and the
//                  book signed "R.T.") and Odile (his last letter, and line one that clicks Thursdays at nine)
//   the road       up the logging road to his cabin
//   the cabin      his note on the door, the matches, his axe in the block; the flagged spruce: fell it, limb it,
//                  buck it, split it, fill the stove, light it; cook supper from his standing order
//   the night      something at the woodpile wants your axe handle (jerky, he said); his bunk
// Then Chapter One takes over (arc.ts). Each beat sets the objective (src/ui/objectives.ts) and something to DO.
//
//   import { runPrologue } from './stories/prologue';
//   await playOpening(game, d); await drivingLesson(...); await runPrologue(game, d);   // flow.ts runIntro
import * as THREE from 'three';
import type { Game } from '../game';
import type { Director } from '../director';
import { SPOTS, heightAt } from '../../world/layout';
import { registerInteractable, unregisterInteractable } from '../interact';
import { paintPaper, paperMesh } from '../../ui/paper';
import { RAY_NOTE } from '../story';
import { NPCS } from '../npcs';
import { ITEMS } from '../items';
import { installObjectives, setObjective, completeObjective, tickObjective } from '../../ui/objectives';
import { floatText } from '../../ui/float';
import { uiFlicker } from '../../ui/type';
import { think, mealsHeld, set, has } from './kit';
import { talk } from '../talk';

/** world position of a named place anchor, or a fallback */
function anchorPos(game: Game, name: string, fallback: THREE.Vector3): THREE.Vector3 {
  for (const p of [game.cabin, game.store]) {
    const a = p?.anchors?.[name] as THREE.Object3D | undefined;
    if (a) return a.getWorldPosition(new THREE.Vector3());
  }
  return fallback;
}
const anchorObj = (game: Game, place: 'cabin' | 'store', name: string): THREE.Object3D | null => (game[place]?.anchors?.[name] as THREE.Object3D | undefined) ?? null;
/** a person's head, for the objective pin */
const headOf = (id: string, out: THREE.Vector3): THREE.Vector3 | null => {
  const n = NPCS.get(id);
  if (!n || n.hidden) return null;
  out.copy(n.model.root.position); out.y += 1.75;
  return out;
};

/** Pépère's standing order at Pruneau's: what the first supper is made of (only what this build sells) */
export const STANDING_ORDER: [string, number][] = [['flour', 1], ['baking_powder', 1], ['lard', 1], ['salt', 1], ['bacon', 1], ['eggs', 1], ['beans', 2], ['coffee', 1], ['potatoes', 1], ['onions', 1]];
export function giveStandingOrder(g: Game): void {
  if (g.flags.has('st:standing_order')) return;
  g.flags.add('st:standing_order');
  // Rémi runs it up to the cabin: it waits in the crate (the stash), where the stove's kitchen can reach it
  const inv = g.inv as unknown as { stash?: Map<string, number>; changed?: () => void };
  const got: string[] = [];
  for (const [id, n] of STANDING_ORDER) {
    if (!ITEMS[id]) continue;
    if (inv.stash) inv.stash.set(id, (inv.stash.get(id) ?? 0) + n); else g.give(id, n);
    got.push(ITEMS[id].name.replace(/\s*\(.*\)$/, '').toLowerCase());
  }
  inv.changed?.();
  if (got.length) floatText.toast(`Pépère's standing order (${got.slice(0, 4).join(', ')}${got.length > 4 ? ', and more' : ''}) is waiting in the crate at the cabin.`, 'pin', 5.5);
}

/** something cooked and eaten (or packed) since `since` (the cooking module's own events, or the signs of it) */
function watchSupper(g: Game): { done: () => boolean; off: () => void } {
  let ate = false;
  const s = g.survival as unknown as { eat?: (kcal: number, warmth: number) => void };
  const orig = s.eat?.bind(s);
  const stove = anchorPos(g, 'stove', new THREE.Vector3(SPOTS.cabin.x, 0, SPOTS.cabin.z));
  if (orig) s.eat = (kcal: number, warmth: number) => { orig(kcal, warmth); if (kcal >= 150 && g.player.pos.distanceTo(stove) < 7) ate = true; };
  // r8-qa: a cup of coffee is not supper (the coffee pot emits 'cooked' too, with drink: true)
  const onCook = (e?: { drink?: boolean }) => { if (!e?.drink) ate = true; };
  g.events.on('cooked', onCook);
  const meals0 = mealsHeld(g, ITEMS).length;
  return {
    done: () => ate || mealsHeld(g, ITEMS).length > meals0,
    off: () => { if (orig && s.eat !== orig) s.eat = orig; },
  };
}

/** where the first hour is (tests, the curious): the beat, and the note on the door while it's up */
export const prologue: { beat: string; note: THREE.Object3D | null } = { beat: 'off', note: null };

export async function runPrologue(game: Game, d: Director): Promise<void> {
  (window as unknown as { __prologue: unknown }).__prologue = prologue;
  prologue.beat = 'shop';
  // r8-qa: a blackout (cold, exhaustion) wakes you on the porch at 7:30: the night beat doesn't then wait a whole day
  let blackedOut = false;
  game.events.on('blackout', () => { blackedOut = true; });
  installObjectives(game);
  game.flags.add('opening_seen');
  game.journal.sawCritter('hound');
  const pin = new THREE.Vector3();

  // ---- Pruneau's: Gérard behind the counter, Odile at the post wicket with what Pépère left her for you
  const metGerard = () => game.flags.has('met_gerard');
  const gotLetter = () => game.flags.has('st:letter') || game.flags.has('st:mail:ray');
  const shopSteps = [
    { id: 'gerard', text: 'Gérard, behind the counter', done: metGerard() },
    { id: 'odile', text: 'Odile, at the post wicket', done: gotLetter() },
  ];
  const storeDoor = anchorObj(game, 'store', 'door');
  setObjective({
    id: 'intro:shop', kicker: 'Kettle Lake', text: 'Go to the shop to meet Grandpa\'s friends', steps: shopSteps, reach: 1.5,
    target: () => {
      const inside = game.indoors && Math.hypot(game.player.pos.x - SPOTS.store.x, game.player.pos.z - SPOTS.store.z) < 30;
      if (inside) return (!metGerard() ? headOf('gerard', pin) : headOf('odile', pin)) ?? null;
      return storeDoor ? storeDoor.getWorldPosition(pin) : pin.set(SPOTS.store.x, heightAt(SPOTS.store.x, SPOTS.store.z) + 1, SPOTS.store.z);
    },
  });
  // the driving lesson may hand over with you still behind the wheel: the first word waits till you're on your feet
  await d.until(() => game.mode === 'walk');
  await d.sleep(0.8);
  if (!metGerard()) think('Pruneau\'s. The lights are on. His friends are expecting me, the notary said.', 4);
  await d.until(() => {
    if (metGerard() && !shopSteps[0].done) { shopSteps[0].done = true; tickObjective('gerard'); }
    if (gotLetter() && !shopSteps[1].done) { shopSteps[1].done = true; tickObjective('odile'); }
    return shopSteps[0].done && shopSteps[1].done;
  });
  await d.until(() => !(game as unknown as { reading?: unknown }).reading && !talk.closeup?.active);
  completeObjective();
  giveStandingOrder(game);
  await d.sleep(3);
  think('Jerky off the porch rail. Signed for in his hand. ...Somebody in this town has a sense of humour.', 5);
  await d.sleep(1.5);

  // ---- up the logging road to the cabin
  prologue.beat = 'road';
  const cabinDoor = anchorObj(game, 'cabin', 'door');
  setObjective({ id: 'intro:cabin', kicker: 'Lot 14, Rang 4', text: 'Drive up the logging road to Grandpa\'s cabin', target: cabinDoor ?? new THREE.Vector3(SPOTS.cabin.x, heightAt(SPOTS.cabin.x, SPOTS.cabin.z) + 1, SPOTS.cabin.z), reach: 24 });
  think('Left at the junction, Gérard said, then the logging road till it gives up.', 4.5);
  const near = (x: number, z: number, r: number) => Math.hypot(game.player.pos.x - x, game.player.pos.z - z) < r;
  await d.until(() => near(SPOTS.cabin.x, SPOTS.cabin.z, 30));
  completeObjective();
  think('That must be it. His smoke used to come out of that chimney.', 3.5);
  // r8-qa: you arrive near sunset (the film is at 18:30, the shop and the road take an hour): a slower clock keeps the
  // last of the light for the note, the axe and the tree (20x had it pitch dark before the first swing)
  game.timeScale = 10;
  await d.until(() => game.mode === 'walk');
  think('Cold. Colder than the letter made it sound.', 3.5);

  // ---- Pépère's note on the door
  prologue.beat = 'note';
  const door = anchorPos(game, 'door', new THREE.Vector3(SPOTS.cabin.x, heightAt(SPOTS.cabin.x, SPOTS.cabin.z) + 1.5, SPOTS.cabin.z + 3));
  const note = paperMesh(paintPaper(RAY_NOTE, { style: 'notebook', seed: 42 }), 0.18);
  note.position.copy(door).add(new THREE.Vector3(0, 0.1, 0));
  const doorObj = (game.cabin?.anchors?.door as THREE.Object3D | undefined);
  if (doorObj) { doorObj.add(note); note.position.set(0, 0.15, 0.06); note.rotation.set(0, 0, 0.04); } else game.scene.add(note);
  let read = false;
  prologue.note = note;
  const readNote = () => { game.readPaper(RAY_NOTE, 42); read = true; };
  registerInteractable(note, { kind: 'paper', label: () => 'Read his note', use: readNote });
  // r8-qa: the door's invisible hit slab stands 2 cm proud of the leaf, so it always took the ray before the note
  // pinned on it: E said "Open the door", swung the note away inside and the beat could not be finished. Until the
  // note is read, the door itself reads it (then it is a door again).
  type DoorIt = { label: (c: unknown) => string; use: (c: unknown) => void };
  const doorIt = doorObj?.userData.interactable as DoorIt | undefined;
  const doorLabel = doorIt?.label, doorUse = doorIt?.use;
  if (doorIt && doorLabel && doorUse) {
    doorIt.label = (c) => (read ? doorLabel.call(doorIt, c) : 'Read his note');
    doorIt.use = (c) => (read ? doorUse.call(doorIt, c) : readNote());
  }
  setObjective({ id: 'intro:note', kicker: 'Lot 14, Rang 4', text: 'Read the note pinned to the door', target: note, reach: 1.2 });
  await d.either(() => read, 60);
  if (!read) think('There\'s a note on the door. His hand.', 3);
  await d.until(() => read);
  await d.until(() => !(game as unknown as { reading?: unknown }).reading);
  if (doorIt && doorLabel && doorUse) { doorIt.label = doorLabel; doorIt.use = doorUse; }
  completeObjective();
  unregisterInteractable(note);
  note.removeFromParent();
  prologue.note = null;
  prologue.beat = 'kit';
  game.flags.add('ray_note');
  // the matches really are in the table drawer
  game.inv.items.set('matches', 0);
  const drawer = game.cabin?.group.getObjectByName('drawer_0') ?? null;
  const box = game.toolModel('matches');
  if (box) {
    box.scale.setScalar(1);
    if (drawer) { drawer.add(box); box.position.set(0.05, 0.03, 0.05); }
    else { box.position.copy(anchorPos(game, 'table', door)); game.scene.add(box); }
    registerInteractable(box, { kind: 'pickup', label: () => 'Take the matches', use: () => { game.give('matches'); box.removeFromParent(); game.sound('pickup', undefined, 0.5); } });
  } else game.give('matches');
  // the axe in the block (Pépère's axe is held until pulled)
  game.take('axe_old');
  const block = anchorPos(game, 'chopping_block', new THREE.Vector3(SPOTS.woodyard.x, heightAt(SPOTS.woodyard.x, SPOTS.woodyard.z) + 0.55, SPOTS.woodyard.z));
  const axeInBlock = game.axeInBlock(block);
  // r8-qa: the block's hit volume (a little larger than the block) takes the ray before the axe head buried in it, so
  // E at the objective's marker said "Chopping block"; while the axe is in it, the block hands you the axe
  const blockIt = game.cabin?.group.getObjectByName('hit_block')?.userData.__interact as DoorIt | undefined;
  const axeIt = axeInBlock?.userData.__interact as DoorIt | undefined;
  const blockLabel = blockIt?.label, blockUse = blockIt?.use;
  if (blockIt && blockLabel && blockUse && axeIt) {
    blockIt.label = (c) => (axeInBlock?.parent ? 'Pull the axe out' : blockLabel.call(blockIt, c));
    blockIt.use = (c) => (axeInBlock?.parent ? axeIt.use(c) : blockUse.call(blockIt, c));
  }
  const kitSteps = [
    { id: 'matches', text: 'Matches, in the table drawer', done: game.owns('matches') },
    { id: 'axe', text: 'His axe, stuck in the chopping block', done: game.owns('axe_old') },
  ];
  const tablePin = anchorObj(game, 'cabin', 'table');
  setObjective({
    id: 'intro:kit', kicker: 'First thing: wood', text: 'Find the matches and Pépère\'s axe', steps: kitSteps, reach: 1.6,
    target: () => (!kitSteps[0].done ? (box?.parent ? box.getWorldPosition(pin) : tablePin?.getWorldPosition(pin) ?? null) : pin.copy(block)),
  });
  await d.until(() => {
    if (game.owns('matches') && !kitSteps[0].done) { kitSteps[0].done = true; tickObjective('matches'); }
    if (game.owns('axe_old') && !kitSteps[1].done) { kitSteps[1].done = true; tickObjective('axe'); }
    return game.owns('axe_old') && (game.owns('matches') || !box);
  });
  axeInBlock?.removeFromParent();
  if (blockIt && blockLabel && blockUse) { blockIt.label = blockLabel; blockIt.use = blockUse; } // r8-qa
  completeObjective();
  think('Right. A little spruce with orange tape, behind the shed.', 4);
  game.flagIntroTree();
  const tree = game.introTree as { x: number; z: number } | null;
  const treePin = tree ? new THREE.Vector3(tree.x, heightAt(tree.x, tree.z) + 1.4, tree.z) : null;
  prologue.beat = 'fell';
  setObjective({ id: 'intro:fell', kicker: 'First thing: wood', text: 'Fell the little spruce with the orange tape', target: treePin, reach: 2.5 });
  // fell, buck, split, burn (a nudge if the axe has been idle a while: the notch, high then low)
  const nudge = setInterval(() => { if (game.felledCount === 0 && game.mode === 'walk') think('Notch on the side it should fall. High and angled, then low and flat, then the back cut.', 5); }, 150000);
  await d.until(() => game.felledCount > 0);
  clearInterval(nudge);
  completeObjective();
  think('Timber. Branches off, then rounds a forearm long.', 4);
  const stoveObj = anchorObj(game, 'cabin', 'stove');
  const splitSteps = [
    { id: 'limb', text: 'Limb it and buck it into rounds', done: false },
    { id: 'split', text: 'Split the rounds on the block', done: false },
    { id: 'fill', text: 'Fill the stove', done: false },
  ];
  setObjective({ id: 'intro:split', kicker: 'First thing: wood', text: 'Turn the tree into firewood', steps: splitSteps, target: () => (splitSteps[1].done ? stoveObj?.getWorldPosition(pin) ?? null : pin.copy(block)), reach: 2 });
  // what's lying about: rounds (bucked) and halves or splits (split on the block)
  const wood = () => { let r = 0, sp = 0; for (const p of game.chop.pieces) { if (p.kind === 'round') r++; else if (p.kind === 'half' || p.kind === 'split') sp++; } return { r, sp }; };
  await d.until(() => {
    const fuel = game.stove.fuel > 2 || game.stove.lit, w = wood();
    if (!splitSteps[0].done && (w.r > 0 || w.sp > 0 || fuel)) { splitSteps[0].done = true; tickObjective('limb'); }
    if (!splitSteps[1].done && (w.sp > 0 || fuel)) { splitSteps[1].done = true; tickObjective('split'); }
    if (fuel && !splitSteps[2].done) { splitSteps[2].done = true; tickObjective('fill'); }
    return fuel;
  });
  completeObjective();
  setObjective({ id: 'intro:light', kicker: 'First thing: wood', text: 'Light the stove: kindling first, then splits', target: stoveObj, reach: 1.6 });
  await d.until(() => game.stove.lit);
  completeObjective();
  think('There. The stove ticks as it warms. That sound is the best sound in the world.', 5);
  game.flags.add('first_fire');

  // ---- supper, from his standing order (in the crate; the stove top is the kitchen)
  prologue.beat = 'supper';
  giveStandingOrder(game);
  game.timeScale = 30;
  const sup = watchSupper(game);
  setObjective({ id: 'intro:supper', kicker: 'The first night', text: 'Cook supper on his stove: bacon and eggs, or bannock (his groceries are in the crate)', target: stoveObj, reach: 1.4 });
  await d.sleep(2);
  think('He never measured anything. "Hot, and enough of it." Bacon, eggs. Bannock if I\'m brave.', 5);
  // a supper, or the night comes on regardless (jerky is supper too)
  // r8-qa: the wood beat ends well after 20:30 in a real playthrough, so the old "or past 20:18" gave up on supper the
  // moment it was set; now you get seven minutes at the stove, whatever the clock says
  await d.either(() => sup.done(), 420);
  sup.off();
  if (sup.done()) { completeObjective(); set(game, 'first_supper'); think('Not bad. He\'d have put more salt on it and said nothing.', 4); }
  else { setObjective(null); think('No supper. Jerky in the pocket and a lot of dark outside.', 4); }
  await d.sleep(2.5);

  // ---- night falls properly now, and something comes to the woodpile
  prologue.beat = 'night';
  game.timeScale = 40;
  setObjective({ id: 'intro:night', kicker: 'The first night', text: 'Keep the fire up. Night\'s coming on.', target: stoveObj, reach: 3 });
  await d.until(() => game.hour > 20.4 || game.hour < 5 || blackedOut); // r8-qa: or straight on after a blackout
  // it comes when you go out to the woodpile (no waiting forever indoors: the growl brings you out)
  await d.either(() => !game.indoors, 50);
  game.events.emit('intro_hound');
  setTimeout(uiFlicker, 2200); // r8: the words on screen gutter once
  completeObjective();
  setObjective({ id: 'intro:hound', kicker: 'The first night', text: 'Something at the woodpile. Jerky, he said: hold it out and stand still.', target: block.clone().setY(block.y + 0.4), reach: 2 });
  await d.until(() => game.flags.has('hound_fed'));
  completeObjective();
  await d.sleep(2);
  think('...Good dog?', 3);
  await d.sleep(4);
  think('His bunk. Sleep. Tomorrow: the woodshed, his letter said. Under the bottom row, by the block.', 5.5);
  const bed = anchorObj(game, 'cabin', 'bed');
  setObjective({ id: 'intro:sleep', kicker: 'The first night', text: 'Sleep in Pépère\'s bunk', target: bed, reach: 1.6 });
  // r8-qa: done when you really sleep (cabinplay emits 'slept'), not when the clock passes midnight on the way to bed
  let slept = false;
  game.events.on('slept', () => { if (slept || prologue.beat === 'done') return; slept = true; game.flags.add('intro_done'); if (!has(game, 'ch:0')) set(game, 'ch:0'); });
  await d.until(() => slept || game.day >= 2);
  completeObjective();
  game.flags.add('intro_done');
  if (!has(game, 'ch:0')) set(game, 'ch:0');
  setObjective(null);
  prologue.beat = 'done';
}
