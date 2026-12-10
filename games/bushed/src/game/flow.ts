// The opening of the game, written as scripted beats on the Director:
//   menu   - a night on the porch with a beer by the fire; the options are things on the stump beside you
//   intro  - three weeks earlier: golden hour in Grosnez, the town at the far end of the highway, as a film
//            (cinematic/opening.ts: the crane down past Boog the roadside giant onto your truck, the will on the
//            seat, Pépère's letter read over it, the phone on the dash lighting up), then Boogle Maps' driving lesson
//            out of town (cinematic/tutorial.ts: key, gears, gas, brake, handbrake, turning, headlights, the route
//            east along the gravel to Kettle Lake, dusk going to night and the first rain), Pruneau's store (Gérard
//            locking up), then up the Rang 4 road in the dark to his cabin: the first night (stories/prologue.ts,
//            r13-opening: the key, the breaker, a table set for two, supper, the power cut, the generator, the thing
//            behind you, his note, the knocking). Each beat puts its objective up top-left (src/ui/objectives.ts).
import * as THREE from 'three';
import type { Game } from './game';
import type { Director } from './director';
import { hud } from '../ui/hud';
import { input } from '../core/input';
import { SPOTS, heightAt } from '../world/layout';
import { registerInteractable, unregisterInteractable } from './interact';
import { paintPaper, paperMesh } from '../ui/paper';
import { RAY_NOTE } from './story';
import { NPCS } from './npcs';
import { playOpening, ensurePhone, vehicleOf, storePark, seatPlayer } from './cinematic/opening';
import { env } from './cinematic/scene'; // r13-opening
import { physics } from '../physics/physics';
import { dockIn } from '../phone';
import { drivingLesson } from './cinematic/tutorial';
import { runPrologue } from './stories/prologue';
import { kettleSign } from './cinematic/props';
import { installObjectives, setObjective, completeObjective, tickObjective } from '../ui/objectives';
import { hasSave } from './save';
import { debris, puffs } from '../gfx/particles';
import { flameCards } from '../places/fixtures';
import { loadProp } from '../places/props';
import { buildPieceGeometry, barkMaterial } from '../chop/wood';
import { woodMaterial } from '../chop/woodtex';

const think = (t: string, s = 3.5) => hud.say(`<i>${t}</i>`, s);

/** world position of a named place anchor, or a fallback */
export function anchorPos(game: Game, name: string, fallback: THREE.Vector3): THREE.Vector3 {
  for (const p of [game.cabin, game.store]) {
    const a = p?.anchors?.[name] as THREE.Object3D | undefined;
    if (a) return a.getWorldPosition(new THREE.Vector3());
  }
  return fallback;
}

/** a crackling campfire: flame cards from the places kit when present, light flicker, sparks, smoke */
export function campfire(game: Game, pos: THREE.Vector3, own = false): { level: number; update(dt: number): void; light: THREE.PointLight } {
  const light = new THREE.PointLight(0xff9a4a, 0, 14, 1.6);
  light.position.copy(pos).add(new THREE.Vector3(0, 0.6, 0));
  light.castShadow = true;
  light.shadow.mapSize.set(512, 512);
  light.shadow.bias = -0.002;
  game.scene.add(light);
  const pitAnchor = own ? undefined : game.cabin?.anchors?.firepit as THREE.Object3D | undefined;
  let setFire = pitAnchor?.userData.setFire as ((l: number) => void) | undefined;
  if (own) {
    // a stone ring and its own flames
    const flames = flameCards(0.55, 0.75, 11);
    flames.position.copy(pos);
    game.scene.add(flames);
    setFire = (l: number) => flames.userData.tick(1 / 60, l);
    loadProp('stone_fire_pit' as never).then((m) => { m.position.copy(pos); game.scene.add(m); }).catch(() => {});
  }
  let t = 0, sparkT = 0, smokeT = 0;
  const fire = {
    level: 1, light,
    update(dt: number) {
      t += dt;
      const f = 0.82 + 0.1 * Math.sin(t * 13.1) + 0.06 * Math.sin(t * 23.7 + 1) + 0.05 * Math.sin(t * 5.3);
      light.intensity = (setFire ? 14 : 26) * fire.level * f;
      setFire?.(fire.level);
      light.position.x = pos.x + Math.sin(t * 7) * 0.03;
      sparkT -= dt; smokeT -= dt;
      if (sparkT <= 0 && fire.level > 0.2) {
        sparkT = 0.12 + Math.random() * 0.4;
        debris.emit('ember', pos.clone().add(new THREE.Vector3(0, 0.3, 0)), new THREE.Vector3(0, 1.6, 0), 1, { spread: 0.6, color: new THREE.Color(1, 0.55, 0.2) });
      }
      if (smokeT <= 0 && fire.level > 0.05) {
        smokeT = 0.35;
        puffs.emit(pos.clone().add(new THREE.Vector3(0, 0.9, 0)), new THREE.Vector3(0, 0.5, 0), { size: 0.4, grow: 3, life: 4, color: new THREE.Color(0.32, 0.3, 0.29), alpha: 0.22, rise: 0.25 });
      }
    },
  };
  game.updaters.push((dt) => fire.update(dt));
  game.fires.push({ pos, level: () => fire.level });
  return fire;
}

// ---------------------------------------------------------------------------------------------------- menu
export async function runMenu(game: Game, d: Director): Promise<'new' | 'continue'> {
  game.mode = 'menu';
  // the objective line (hidden on the porch) and the township sign on the highway, for new and saved games alike
  installObjectives(game);
  try { kettleSign(game); } catch (e) { console.warn('[flow] sign', e); }
  game.hour = 23.3;
  game.weather = { cloud: 0.45, rain: 0, fog: 0.7, storm: 0 };
  const chair = anchorPos(game, 'porch_chair', new THREE.Vector3(SPOTS.cabin.x + 2, heightAt(SPOTS.cabin.x + 2, SPOTS.cabin.z + 5), SPOTS.cabin.z + 5));
  const pit = anchorPos(game, 'firepit', new THREE.Vector3(SPOTS.cabin.x + 5, heightAt(SPOTS.cabin.x + 5, SPOTS.cabin.z + 10), SPOTS.cabin.z + 10));
  const fire = campfire(game, pit);
  const look = pit.clone().sub(chair); look.y = 0; look.normalize();
  const baseYaw = Math.atan2(-look.x, -look.z);
  game.player.teleport(chair.x, chair.y - 0.45, chair.z, baseYaw);
  game.player.pitch = -0.05;
  game.arms?.setHeld('bottle', game.toolModel('beer') ?? undefined);
  const cam = game.camera;
  const eye = chair.clone().add(new THREE.Vector3(0, 0.75, 0));
  // menu objects sit on a stump to the right of the chair
  const right = new THREE.Vector3(-look.z, 0, look.x);
  const table = chair.clone().addScaledVector(right, 0.75).addScaledVector(look, 0.25);
  // a big spruce round stood on end beside the chair is the side table
  const groundY = Math.max(heightAt(table.x, table.z), chair.y - 0.45);
  const rg = buildPieceGeometry({ species: 'spruce', stem: [{ y: 0, r: 0.3, x: 0, z: 0 }, { y: 1, r: 0.29, x: 0, z: 0 }], y0: 0, y1: 0.46, seed: 77 });
  const stump = new THREE.Mesh(rg.geo, [barkMaterial('spruce'), woodMaterial('end', 'spruce', 3), woodMaterial('split', 'spruce')]);
  stump.position.set(table.x, groundY + 0.23, table.z);
  stump.castShadow = stump.receiveShadow = true;
  game.scene.add(stump);
  table.y = groundY + 0.465;
  const options: { obj: THREE.Object3D; label: string; act: string }[] = [];
  const mk = (canvasBlocks: Parameters<typeof paintPaper>[0], label: string, act: string, off: THREE.Vector3, rot: number, style: 'notebook' | 'kraft' | 'card') => {
    const m = paperMesh(paintPaper(canvasBlocks, { style, w: 192, h: 256, seed: options.length + 3 }), 0.12);
    m.rotation.set(-Math.PI / 2 + 0.05, 0, rot);
    m.position.copy(table).add(off);
    game.scene.add(m);
    registerInteractable(m, { kind: 'custom', label: () => label, use: () => {}, reach: 3 });
    options.push({ obj: m, label, act });
  };
  mk([{ t: 'h', text: 'Kettle Lake' }, { t: 'p', text: 'Hwy 11 / Rang 4' }, { t: 'sketch', h: 110, draw: (g, x, y, w, h) => { g.strokeStyle = '#7a3a2a'; g.lineWidth = 3; g.beginPath(); g.moveTo(x, y + h * 0.2); g.bezierCurveTo(x + w * 0.4, y, x + w * 0.5, y + h, x + w, y + h * 0.7); g.stroke(); g.fillStyle = '#3b5d7a'; g.beginPath(); g.ellipse(x + w * 0.7, y + h * 0.35, 26, 16, 0.3, 0, 7); g.fill(); } }], 'Start the season', 'new', right.clone().multiplyScalar(-0.12), 0.3, 'kraft');
  if (hasSave()) mk([{ t: 'h', text: 'Field journal' }, { t: 'p', text: 'R. Tremblay' }], 'Pick up where you left off', 'continue', right.clone().multiplyScalar(0.1).addScaledVector(look, 0.08), -0.2, 'card');
  mk([{ t: 'h', text: 'BUSHED' }, { t: 'small', text: 'a game about wood, cold, and the things in the bush' }, { t: 'gap', h: 8 }, { t: 'small', text: 'Sounds: BigSoundBank, Radio Aporee, NPS. Models & textures: Poly Haven (CC0). Fonts: Inter, Source Serif 4, Overpass, Oswald, Courier Prime, Caveat, Alfa Slab One, Lilita One (SIL OFL). Code: lowpix, Limbophobia, Oddworld.' }], 'Credits', 'credits', right.clone().multiplyScalar(0.02).addScaledVector(look, -0.12), 0.05, 'notebook'); // r12-fonts: the font credits (all SIL OFL)

  let choice: 'new' | 'continue' | null = null;
  let yaw = baseYaw, pitch = -0.08, t = 0, eventT = 12;
  hud.fadeTo(false, 3);
  const ray = new THREE.Raycaster();
  const tick = (dt: number) => {
    if (game.mode !== 'menu') return;
    t += dt;
    if (input.locked) { yaw -= input.mouseDX * 0.0018; pitch -= input.mouseDY * 0.0018; }
    yaw = THREE.MathUtils.clamp(yaw, baseYaw - 1.2, baseYaw + 1.2);
    pitch = THREE.MathUtils.clamp(pitch, -0.9, 0.5);
    cam.position.copy(eye).add(new THREE.Vector3(0, Math.sin(t * 0.8) * 0.006, 0));
    cam.rotation.set(pitch + Math.sin(t * 0.37) * 0.004, yaw + Math.sin(t * 0.23) * 0.006, 0, 'YXZ');
    ray.setFromCamera(new THREE.Vector2(0, 0), cam);
    const hit = ray.intersectObjects(options.map((o) => o.obj))[0];
    const opt = hit ? options.find((o) => o.obj === hit.object) : null;
    hud.setLabel(opt ? opt.label : '');
    hud.showDot(true);
    if (opt && input.pressed('Mouse0')) {
      if (opt.act === 'credits') hud.say('Made with lowpix. Every sound is a real recording, every model was converted or built for this game.', 5);
      else choice = opt.act as 'new' | 'continue';
    }
    if (Math.random() < dt * 0.04) game.arms?.play('drink');
    // things in the dark
    eventT -= dt;
    if (eventT <= 0) {
      eventT = 18 + Math.random() * 25;
      game.events.emit('menu_scare', { pos: pit.clone().addScaledVector(look, 22 + Math.random() * 12).addScaledVector(right, (Math.random() - 0.5) * 30) });
    }
  };
  game.updaters.push(tick);
  await d.until(() => choice !== null);
  hud.setLabel('');
  game.arms?.play('drop');
  game.sound('bottle_set', table, 0.7);
  game.arms?.setHeld('none');
  await d.sleep(0.8);
  hud.fadeTo(true, 1.6);
  await d.sleep(1.8);
  for (const o of options) { unregisterInteractable(o.obj); o.obj.removeFromParent(); }
  if (choice !== 'continue') stump.removeFromParent();
  game.updaters.splice(game.updaters.indexOf(tick), 1);
  fire.level = choice === 'continue' ? 1 : 0;
  return choice!;
}

// ---------------------------------------------------------------------------------------------------- intro
/** the intro's objective targets: a store or cabin anchor, else a fallback point */
const anchorObj = (game: Game, place: 'cabin' | 'store', name: string): THREE.Object3D | null => (game[place]?.anchors?.[name] as THREE.Object3D | undefined) ?? null;
/** a person's head, for the objective pin */
const headOf = (id: string, out: THREE.Vector3): THREE.Vector3 | null => {
  const n = NPCS.get(id);
  if (!n || n.hidden) return null;
  out.copy(n.model.root.position); out.y += 1.75;
  return out;
};

export async function runIntro(game: Game, d: Director): Promise<void> {
  installObjectives(game);
  game.day = 0;
  // r8-qa: a new season starts without Pépère's axe and matches on your belt: they wait at his cabin (the axe in the
  // chopping block, the matches in the table drawer; prologue.ts), so you don't drive into town carrying "his" axe
  game.hands?.equip(null);
  game.inv.items.set('axe_old', 0);
  game.inv.items.set('matches', 0);
  // Grosnez at golden hour, as a film (cinematic/opening.ts): it ends with you in the driver's seat, engine off,
  // the phone lit up on the dash; then Boog's driving lesson takes you out of town and east to Pruneau's
  // r13-opening: ?intro&night starts the first night at Pruneau's (the film and the lesson as if played: dusk going to
  // night, the first rain, the truck parked at the porch): tests and the storyboard
  if (new URLSearchParams(location.search).has('night')) await skipToNight(game);
  else {
    await playOpening(game, d);
    game.flags.add('opening_seen');
    game.journal.sawCritter('hound');
    await drivingLesson(game, d, ensurePhone(game));
  }
  // r13-opening: the first night (shop, road, arrive, key, door, breaker, wrong, stove, cook, outage, out, gen, scare,
  // run, note, bed) is played, with short cutscenes; it hands over to Chapter One when you sleep
  await runPrologue(game, d);
}

/** r13-opening: the state the driving lesson leaves you in (parked at Pruneau's, 19:55, the first rain), for ?night */
async function skipToNight(game: Game): Promise<void> {
  const v = vehicleOf(game);
  const phone = ensurePhone(game);
  game.hour = 19.95;
  game.timeScale = 1;
  env.rain(game, 0.38, 0.1); env.wind(game, 0.55);
  game.flags.add('opening_seen'); game.flags.add('driving_lesson');
  if (v) {
    const p = storePark(game);
    v.spawn(p.x, p.z, p.heading);
    physics.ensureGround(p.x, p.z);
    v.running = false;
    v.headlights = true;
    seatPlayer(game, v);
    dockIn(game as never, phone);
    phone.open('maps');
  } else {
    game.player.teleport(SPOTS.store.x, null, SPOTS.store.z - 12, 0);
    game.player.enabled = true;
    game.mode = 'walk';
  }
  hud.fadeTo(false, 1.2);
}
