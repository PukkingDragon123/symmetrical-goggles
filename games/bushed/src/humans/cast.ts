// r10-humans: BUSHED's named people as plain data (no three.js, no game state): who they are, their HumanLook (build,
// skin, hair, face, clothes and their colours, as authored in ./looks.ts) and the Spec the people renderer builds them
// from (./spec.ts: RGB colours, hair style, hat, top / outer / bottoms / boots, body and face types).
// For anything that has to draw the cast without spawning them: the bobblehead blind-box series, posters, menus.
//   import { CAST, castLook, castSpec } from '../humans/cast';
//   castLook('gerard').hair.color  -> '#e8e4dc'      castSpec('odile').outer?.col -> [106, 58, 72]
import { makeLook, variant, type HumanLook, type LookId } from './looks';
import { lookToSpec } from './spec';
import type { Spec } from './gg/types';

/** Odile Pruneau: Gérard's wife, from the same store (cardigan, reading glasses on a chain) */
export function odileLook(): HumanLook {
  const b = makeLook('shopkeeper');
  return {
    ...b, name: 'Odile Pruneau', seed: 2031, age: 0.82, skin: { tone: 0.17, ruddy: 0.4 }, // r10-humans: her own skin (was Gérard's)
    build: { ...b.build, fem: 0.92, belly: 0.3, s: 0.9, shoulders: 0.86, hunch: 0.25, mass: 0.98 },
    facial: 'none', hair: { style: 'perm', color: '#d4cfc6', grey: 1 }, // r10-humans: a set grey perm with volume (was a tight ponytail that read as a man's crop)
    outer: { kind: 'cardigan', color: '#6a3a48', color2: '#3a2028', open: true },
    shirt: { kind: 'henley', color: '#d8cdb8', sleeve: 'long', tucked: true },
    extras: undefined,
  };
}
/** Ray Tremblay: the player's build, forty years on (the eyebrows, mostly) */
export function rayLook(): HumanLook {
  const b = makeLook('player');
  return {
    ...b, name: 'Ray Tremblay', seed: 1923, age: 0.93,
    build: { ...b.build, hunch: 0.35, belly: 0.4, mass: 1.05 },
    hair: { style: 'thin', color: '#e6e2da', grey: 1 }, facial: 'fullBeard',
    outer: { kind: 'chore', color: '#7a5a34', color2: '#3a2818', open: true },
  };
}

export interface CastMember {
  /** the NPC id the game uses (game/npcs.ts, game/stories/people.ts) */
  id: string;
  name: string;
  role: string;
  look: () => HumanLook;
}
const L = (id: LookId) => () => makeLook(id);

/** Every named person, in the order they matter to the story. */
export const CAST: Record<string, CastMember> = {
  gerard: { id: 'gerard', name: 'Gérard Pruneau', role: 'the storekeeper', look: L('shopkeeper') },
  odile: { id: 'odile', name: 'Odile Pruneau', role: 'the post wicket by day, the radio show by night', look: odileLook },
  ray: { id: 'ray', name: 'Ray Tremblay', role: 'the late uncle (flashbacks, photos)', look: rayLook },
  lucien: { id: 'lucien', name: 'Lucien', role: 'the retired camp cook', look: L('camp_cook') },
  hollis: { id: 'hollis', name: 'Hollis', role: 'the last cookee of the Kettle camp', look: L('old_timer') },
  esko: { id: 'esko', name: 'Esko', role: 'the Finnish trapper', look: L('trapper') },
  megan: { id: 'megan', name: 'Megan Kowalchuk', role: 'the conservation officer', look: L('ranger') },
  doug: { id: 'doug', name: 'Doug', role: 'a dad at the campground', look: L('campDad') },
  jojo: { id: 'jojo', name: 'Jojo', role: "Doug's kid", look: L('kid') },
  marcel: { id: 'marcel', name: 'Marcel', role: 'the old logger', look: L('oldLogger') },
  hunter: { id: 'hunter', name: 'Hunter', role: 'a hunter passing through', look: L('hunter') },
  mechanic: { id: 'mechanic', name: 'Mechanic', role: 'the garage', look: L('mechanic') },
  camper: { id: 'camper', name: 'Camper', role: 'a camper', look: () => variant(makeLook('camper'), 4242) },
  player: { id: 'player', name: 'The Lumberjack', role: 'you', look: L('player') },
};
export const CAST_IDS = Object.keys(CAST);

/** A cast member's look (a fresh copy: safe to change). */
export function castLook(id: string): HumanLook { return (CAST[id] ?? CAST.player).look(); }
/** A cast member's renderer spec: RGB colours, hair / hat / clothes kinds, body and face types. */
export function castSpec(id: string): Spec { return lookToSpec(castLook(id)); }
