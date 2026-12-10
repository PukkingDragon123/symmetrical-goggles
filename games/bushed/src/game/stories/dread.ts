// The dread between the chapters: small wrong things that climb as the story does, each once, each something you
// hear or see and can't quite explain until the supper. All of them are cheap (a sound, a thought, a light that
// isn't a light, the stove), all are saved as st:dread:<id>.
//
//   steps     on the line at dusk: footsteps behind you that stop when you stop
//   (r13-arc: the knocks and the radio moved to the night director, src/game/nights)
//   lantern   a night after you've found the camp: a lantern moving down at the old camp's shore
//   ring      sundown, near the camp, before you've found the hammer: the triangle rings once, down at the water
//   stove     the first time you come home after the bedroll page: the cabin stove is going, and his chair's warm
import * as THREE from 'three';
import type { Game } from '../game';
import { audio } from '../../audio/audio';
import { uiFlicker } from '../../ui/type';
import { heightAt, SPOTS } from '../../world/layout';
import { has, set, think, clang } from './kit';
import { CAMP, SETS } from './sites';
import type { StoryWorld } from './world';

interface Beat { id: string; when: (g: Game) => boolean; run: (g: Game) => void }

const near = (g: Game, x: number, z: number, r: number) => Math.hypot(g.player.pos.x - x, g.player.pos.z - z) < r;
const night = (g: Game) => g.hour >= 21 || g.hour < 4.5;
/** a point a few metres behind you (and a little to one side), on the ground */
function behind(g: Game, d: number, side = 0.4): THREE.Vector3 {
  const f = g.player.forward(new THREE.Vector3());
  const x = g.player.pos.x - f.x * d + f.z * side * d, z = g.player.pos.z - f.z * d - f.x * side * d;
  return new THREE.Vector3(x, heightAt(x, z) + 1, z);
}

export function installDread(g: Game, W: StoryWorld, radio: THREE.Object3D | null): void {
  void radio; // r13-arc: the radio's beat is the night director's now
  let away = 0;
  let still = 0;
  let moved = 0;
  let lantern: { m: THREE.Sprite; t: number; from: THREE.Vector3; to: THREE.Vector3 } | null = null;
  const beats: Beat[] = [
    // r13-arc: the knocks and the radio are the night director's now (src/game/nights/events.ts), with the rest of the night
    {
      id: 'steps',
      when: (gg) => has(gg, 'set:1') && !has(gg, 'camp') && gg.hour > 17.5 && gg.hour < 21.5 && SETS.some((s) => near(gg, s.x, s.z, 40)) && still > 1.2 && moved > 25,
      run: (gg) => {
        for (let i = 0; i < 2; i++) audio.play('foot_forest', { pos: behind(gg, 3.5 - i * 0.6, 0.1), vol: 0.7, delay: i * 0.55 });
        setTimeout(() => think('Something stopped when I stopped. Right behind me. ...Don\'t turn round. Always behind the tree you\'re not looking at, he wrote.', 6), 1500);
        gg.journal.sawCritter?.('hidebehind');
      },
    },
    {
      id: 'lantern',
      when: (gg) => has(gg, 'camp') && !has(gg, 'ending') && night(gg) && !gg.indoors && near(gg, CAMP.pos.x, CAMP.pos.z, 180) && !near(gg, CAMP.pos.x, CAMP.pos.z, 45),
      run: (gg) => {
        const mat = new THREE.SpriteMaterial({ color: 0xffc27a, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, fog: false });
        const m = new THREE.Sprite(mat);
        // r13-arc: a light, not a thing: never let a ray test it (the hands' focus ray has no camera set, and a Sprite's
        // raycast throws without one: the whole frame died the night the lantern walked)
        m.raycast = () => {};
        m.scale.setScalar(1.6);
        const from = W.doorOut.clone(), to = W.dockEnd.clone();
        from.y = heightAt(from.x, from.z) + 0.9; to.y = Math.max(to.y, heightAt(to.x, to.z)) + 0.9;
        m.position.copy(from);
        gg.scene.add(m);
        lantern = { m, t: 0, from, to };
        setTimeout(() => think('A light. Down at the old camp, by the water. A lantern, swinging. ...Moving.', 5), 1200);
      },
    },
    {
      id: 'ring',
      when: (gg) => has(gg, 'camp') && !has(gg, 'hammer') && gg.hour > 18.6 && gg.hour < 20.5 && near(gg, CAMP.pos.x, CAMP.pos.z, 260) && !near(gg, W.dockEnd.x, W.dockEnd.z, 25),
      run: (gg) => {
        clang(W.dockEnd, 0.9);
        setTimeout(() => think('Something rang, once. Down at the water. Like a dinner bell.', 4.5), 1800);
      },
    },
    {
      id: 'stove',
      when: (gg) => has(gg, 'bedroll') && !has(gg, 'ending') && away > 240 && near(gg, SPOTS.cabin.x, SPOTS.cabin.z, 14),
      run: (gg) => {
        const st = gg.stove as unknown as { fuel: number; lit: boolean; kindling?: number; light?: () => boolean };
        st.fuel = Math.max(st.fuel, 4);
        st.kindling = Math.max(st.kindling ?? 0, 0.6);
        if (!st.lit) st.light?.();
        setTimeout(() => think('The stove\'s going. I didn\'t light it. ...The kettle\'s warm. His chair is pulled up to it.', 6), 600);
      },
    },
  ];
  let t = 0;
  const _p = new THREE.Vector3();
  let lastX = g.player.pos.x, lastZ = g.player.pos.z;
  g.updaters.push((dt) => {
    // the lantern walks from the cookhouse door to the dock and goes out
    if (lantern) {
      const L = lantern;
      L.t += dt;
      const k = Math.min(1, L.t / 38);
      _p.copy(L.from).lerp(L.to, k);
      _p.y += Math.sin(L.t * 3.1) * 0.05;
      L.m.position.copy(_p);
      (L.m.material as THREE.SpriteMaterial).opacity = Math.min(1, L.t / 2) * Math.min(1, (40 - L.t) / 3) * (0.8 + 0.2 * Math.sin(L.t * 13));
      if (L.t > 40) { L.m.removeFromParent(); (L.m.material as THREE.SpriteMaterial).dispose(); lantern = null; }
    }
    t -= dt;
    if (t > 0) return;
    t = 0.5;
    const p = g.player.pos;
    const step = Math.hypot(p.x - lastX, p.z - lastZ);
    lastX = p.x; lastZ = p.z;
    moved = step > 0.3 ? moved + step : moved;
    still = step < 0.05 ? still + 0.5 : 0;
    if (step > 0.3 && still === 0 && moved > 200) moved = 200;
    away = near(g, SPOTS.cabin.x, SPOTS.cabin.z, 60) ? (away > 240 ? away : 0) : away + step;
    if (g.mode !== 'walk' && g.mode !== 'drive') return;
    for (const b of beats) {
      if (has(g, `dread:${b.id}`)) continue;
      let ok = false;
      try { ok = b.when(g); } catch { ok = false; }
      if (!ok) continue;
      set(g, `dread:${b.id}`);
      if (b.id === 'stove') away = 0;
      try { b.run(g); } catch (e) { console.warn('[story] dread', b.id, e); }
      // r8: a letter of the words on screen gutters once, a beat after (the thought is up by then)
      setTimeout(uiFlicker, 1600 + Math.random() * 1400);
      break;
    }
  });
}
