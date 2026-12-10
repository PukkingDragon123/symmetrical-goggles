// r13-arc: the two endings' cinematics. The finale at Camp Kettle (arc.ts, Finale) asks the last question over
// supper: it's still hungry; somebody has to cook for it. Your answer is st:end:cook or st:end:gone; the finale emits
// 'ending' and holds (st:ending_cine) while this plays, then fades him and puts up the title.
//
//   The Cook          You keep the plate. Set it behind you; don't look round. Something eats at your back, slow,
//                     in the edge of the lantern light, while he watches it over your shoulder. The eyes in the
//                     treeline go out one by one. (After: quiet nights, as long as the plate's out. Hot.)
//   Gone up the line  You won't. He takes the lantern and goes down to the water to feed it one last time himself,
//                     and for the first time you see it whole, walking behind him in his light. The lantern goes out
//                     over the pond. (After: the nights get worse; his Thursday parcel is signed for in your hand.)
import * as THREE from 'three';
import type { Game } from '../game';
import { audio } from '../../audio/audio';
import { heightAt } from '../../world/layout';
import { still, dolly, crane, easeInOut } from '../cinematic/camera';
import { cineUI } from '../cinematic/overlay';
import { NPCS } from '../npcs';
import { has, set, clear, think } from '../stories/kit';
import { SHORE, CAMP } from '../stories/sites';
import type { StoryWorld } from '../stories/world';
import type { Stage } from './stage';
import type { NightDirector } from './director';
import { cutscene, up } from './scene';
import { stinger, swell } from './sfx';

const ground = (p: THREE.Vector3): THREE.Vector3 => { p.y = heightAt(p.x, p.z); return p; };

export function installEnding(g: Game, s: Stage, d: NightDirector, W: StoryWorld): void {
  g.events.on('ending', (e: { kind: 'cook' | 'gone' }) => {
    set(g, 'ending_cine');
    const run = e.kind === 'gone' ? gone : cook;
    void s.puppet.ready().then(() => run(g, s, W)).catch((err) => console.warn('[nights] ending', err)).finally(() => { clear(g, 'ending_cine'); s.puppet.hide(); });
  });
  // after "Gone up the line": the first Thursday, Gérard's tab book has a new line in it, in your hand (the big world's
  // store; in the small world the Friday slip in the supply box says it: src/game/nights/supply.ts)
  let tabT = 5;
  g.updaters.push((dt) => {
    tabT -= dt;
    if (tabT > 0) return;
    tabT = 5;
    if (!has(g, 'end:gone') || has(g, 'tab_yours')) return;
    if (g.day % 7 !== 3 || g.hour < 8 || g.hour > 18) return;
    const st = g.store?.group.position;
    if (!st || Math.hypot(g.player.pos.x - st.x, g.player.pos.z - st.z) > 25) return;
    set(g, 'tab_yours');
    think('Gérard\'s tab book is open on the counter. Last night: two packs of jerky, and initials. ...Mine. My hand. I was asleep.', 7);
  });
  void d;
}

/** The Cook: the plate behind you, and you don't look round */
async function cook(g: Game, s: Stage, W: StoryWorld): Promise<void> {
  const ray = NPCS.get('ray');
  const rp = ray?.model.root.position.clone() ?? W.rayChair.clone();
  const me = g.player.pos.clone();
  const fwd = rp.clone().sub(me).setY(0).normalize();
  const behindMe = ground(me.clone().addScaledVector(fwd, -1.7).add(new THREE.Vector3(fwd.z, 0, -fwd.x).multiplyScalar(0.5)));
  await cutscene(g, s, async (sc) => {
    // the table from the cookhouse door: him on the bench, the lantern, you
    sc.sub('Set it down behind you. On the bench. ...Don\'t look round.', 'Pépère', 4);
    if (!await sc.shot(dolly(up(W.doorOut, 1.7), up(W.doorOut.clone().lerp(W.table, 0.25), 1.6), up(W.table, 0.5)), 4.4, { lens: { mm: 32 }, handheld: 0.3 })) return;
    // over your shoulder at him; behind you, at the edge of the light, it leans in
    s.puppet.show(behindMe, me, 'eat');
    swell(9, 0.22);
    const sh = up(me.clone().addScaledVector(fwd, -0.55).add(new THREE.Vector3(-fwd.z, 0, fwd.x).multiplyScalar(0.35)), 1.55);
    const eat = setInterval(() => { audio.play('nt_breath', { pos: behindMe, vol: 0.35, rate: 0.7 }); audio.play('nt_twig', { pos: behindMe, vol: 0.4, rate: 0.55 }); }, 1500);
    sc.sub('Something behind me. Eating. Slowly. Like it has all the time there is.', '', 5);
    const ok = await sc.shot(still(sh, up(rp, 1.2)), 5.4, { lens: { mm: 40 }, handheld: 0.35 });
    if (!ok) { clearInterval(eat); return; }
    // the reverse: him, looking past you at it, and the long shape in the dark at your back
    sc.sub('Good. ...Good. Now it\'ll sleep a while. Every night, kid. Hot. Never scraps.', 'Pépère', 5);
    // framed on its head bent to the plate (the bone, when there is one), a little under it so the shoulders are in
    const hd = s.puppet.headPos()?.add(new THREE.Vector3(0, -0.18, 0)) ?? up(behindMe, 1.3);
    await sc.shot(still(up(rp.clone().addScaledVector(fwd, -0.4), 1.25), hd), 5, { lens: { mm: 60 }, handheld: 0.4 });
    clearInterval(eat);
    // up and out over the camp: the eyes in the treeline going out (they sit all round but the water side, so the
    // crane looks along the clearing, not over the cookhouse roof and not at the lake; r13-arc: it went to the ground)
    s.puppet.hide();
    sc.sub('One by one, the eyes in the trees went out.', '', 5);
    set(g, 'eyes_out');
    const side = CAMP.yaw + Math.PI * 0.5, trees = ground(W.doorOut.clone().add(new THREE.Vector3(Math.sin(side) * 15, 0, Math.cos(side) * 15)));
    await sc.shot(crane(up(W.doorOut, 0), 1.8, 6.5, up(W.table, 0.6), up(trees, 1.4)), 7, { lens: { mm: 28 }, handheld: 0.15 });
  }, { name: 'ending_cook', onSkip: () => s.puppet.hide() });
}

/** Gone up the line: he feeds it one last time himself, and goes with it */
async function gone(g: Game, s: Stage, W: StoryWorld): Promise<void> {
  const ray = NPCS.get('ray');
  const edge = SHORE.edge.distanceTo(W.doorOut) < 60 ? SHORE.edge.clone() : W.dockEnd.clone();
  ground(edge);
  const lamp = W.lamp;
  let follow: ((dt: number) => void) | null = null;
  await cutscene(g, s, async (sc) => {
    const rp = ray?.model.root.position.clone() ?? W.rayChair.clone();
    // he stands; he takes the lantern; he says his piece to you before he goes (r13-arc: he used to set off at once,
    // out of the shot before his line)
    if (ray) {
      try { ray.model.socket('L').add(lamp.obj); lamp.obj.position.set(0, -0.3, 0); lamp.obj.rotation.set(0, 0, 0); lamp.obj.scale.setScalar(0.85); } catch { /* no socket */ }
      const me = g.player.pos;
      ray.override = { at: rp.clone(), face: Math.atan2(me.x - rp.x, me.z - rp.z), anim: 'idle', speed: 0.9 };
    }
    sc.sub('Keep the stove going, kid. Keep the door barred. ...And don\'t you dare come after me.', 'Pépère', 5);
    if (!await sc.shot(still(up(W.table.clone().lerp(W.doorOut, 0.6), 1.5), up(rp, 1.3)), 4.6, { lens: { mm: 35 }, handheld: 0.4 })) return;
    if (ray) ray.override = { at: edge.clone(), face: Math.atan2(edge.x - rp.x, edge.z - rp.z), anim: 'walk', speed: 0.9 };
    // down to the water in his light, and behind him, for the first time, all of it
    let k = 0;
    follow = (dt: number) => {
      k += dt;
      if (!ray) return;
      lamp.obj.getWorldPosition(lamp.light.position); lamp.light.position.y += 0.2; lamp.level = 1;
      const p = ray.model.root.position, back = p.clone().sub(edge).setY(0).normalize();
      if (k > 1.5) s.puppet.show(ground(p.clone().addScaledVector(back, 3.2)), p, 'walk');
    };
    g.updaters.push(follow);
    // side on, tracking them down to the water, away from the cookhouse: him and the lantern, and it behind him (from
    // behind him, as it was, it walked behind the camera)
    const dir = edge.clone().sub(W.doorOut).setY(0).normalize(), side = new THREE.Vector3(-dir.z, 0, dir.x);
    if (side.dot(W.table.clone().sub(W.doorOut)) > 0) side.negate();
    const along = (f: number) => up(ground(W.doorOut.clone().lerp(edge, f).addScaledVector(side, 5.5)), 1.6);
    sc.sub('It came out of the dark behind him. All of it. It walked behind him like a dog.', '', 6);
    if (!await sc.shot(dolly(along(0.22), along(0.6), () => up((ray?.model.root.position ?? edge).clone().addScaledVector(dir, -1.6), 1.3), easeInOut), 8, { lens: { mm: 35 }, handheld: 0.45 })) return;
    // the long lens from the cookhouse: the lantern at the water; then it isn't
    if (ray) { ray.model.root.position.copy(edge); }
    await sc.shot(still(up(W.doorOut, 1.6), up(edge, 1.2)), 3, { lens: { mm: 135 }, handheld: 0.6 });
    stinger(0.35);
    lamp.level = 0; lamp.light.intensity = 0;
    if (ray) ray.hidden = true;
    s.puppet.hide();
    cineUI.fade(true, 0.08);
    sc.sub('The lantern went out over the water. I didn\'t see it go out. I saw it not be there.', '', 6);
    await sc.wait(5.5);
    cineUI.fade(false, 1.6);
  }, { name: 'ending_gone', onSkip: () => { s.puppet.hide(); if (ray) ray.hidden = true; cineUI.fade(false, 0.4); } });
  if (follow) { const i = g.updaters.indexOf(follow); if (i >= 0) g.updaters.splice(i, 1); }
  // the lantern comes home to the table, cold
  lamp.obj.removeFromParent(); lamp.obj.position.copy(lamp.home).add(new THREE.Vector3(0, -0.42, 0)); lamp.obj.scale.setScalar(1); g.scene.add(lamp.obj);
  lamp.light.position.copy(lamp.home); lamp.level = 0;
}
