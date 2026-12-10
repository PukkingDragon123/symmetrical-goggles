// r13-arc: the nights after the first one. installNights(game, W, raySet, arc) is called by the story's installer
// (src/game/stories/index.ts) once the story world is up; it wires:
//
//   stage.ts      the cabin as a stage: the door, the porch, the windows, the bunk wall, the player's whereabouts
//   events.ts     twelve small night events (knocks, steps on the porch, the radio, a figure in the lightning, the
//                 generator, things moved, the Hidebehind just out of view, the silence, tapping, his voice at the
//                 door, scratching, the window)
//   setpieces.ts  a staged night per chapter (three knocks, the generator, the storm, the siege), with cutscenes
//   director.ts   picks and spaces them each night by chapter, fear, weather, power and what you're doing
//   loop.ts       the evening chores, the porch plate, the bar, the morning after, sleep, the trail camera
//   ending.ts     the two endings' cinematics (the finale in arc.ts hands over to them)
//   supply.ts     no town: the end of the road (the supply box, the landing, the CB to Pruneau's, the truck's run,
//                 his Thursday parcel and the Wednesday call)
//   debug.ts      ?nights overlay, ?scare=<id>, window.__nights
import type * as THREE from 'three';
import type { Game } from '../game';
import type { Arc } from '../stories/arc';
import type { StoryWorld } from '../stories/world';
import { has } from '../stories/kit';
import { chapter } from '../stories/arc';
import { registerNightSounds } from './sfx';
import { Stage } from './stage';
import { NightDirector } from './director';
import { Loop } from './loop';
import { installDebug } from './debug';
import { installEnding } from './ending';
import { Supply } from './supply';

export function installNights(g: Game, W: StoryWorld, raySet: THREE.Object3D | null, arc: Arc): void {
  registerNightSounds();
  const s = new Stage(g);
  s.radio = raySet;
  const d = new NightDirector(g, s);
  // the finale's evening and night belong to the story
  d.hold = () => arc.finaleRunning || (chapter(g) === 5 && has(g, 'supper') && !has(g, 'ending'));
  const supply = new Supply(g, s, raySet);
  supply.d = d;
  const loop = new Loop(g, s, d);
  loop.supply = supply;
  installEnding(g, s, d, W);
  g.updaters.push((dt) => {
    s.update(dt);
    supply.update(dt);
    loop.update(dt);
    d.update(dt);
  });
  installDebug(g, s, d, loop, supply);
}
