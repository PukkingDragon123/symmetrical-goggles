// The dread between the chapters: small wrong things that climb as the story does, each once, each something you
// hear or see and can't quite explain until the supper. All of them are cheap (a sound, a thought, a light that
// isn't a light, the stove), all are saved as st:dread:<id>.
//
//   knocks    the first night after you've fed a plate: three knocks from the trees behind you
//   steps     on the line at dusk: footsteps behind you that stop when you stop
//   radio     a Thursday at nine, in the cabin: his radio comes on by itself. "Cookee here."
//   lantern   a night after you've found the camp: a lantern moving down at the old camp's shore
//   ring      sundown, near the camp, before you've found the hammer: the triangle rings once, down at the water
//   stove     the first time you come home after the bedroll page: the cabin stove is going, and his chair's warm
import * as THREE from 'three';
import type { Game } from '../game';
import { audio } from '../../audio/audio';
import { voice } from '../../audio/voice';
import { floatText } from '../../ui/float';
import { uiFlicker } from '../../ui/type';
import { talk } from '../talk';
import { heightAt, SPOTS } from '../../world/layout';
import { has, set, count, think, clang } from './kit';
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
  let away = 0;
  let still = 0;
  let moved = 0;
  let lantern: { m: THREE.Sprite; t: number; from: THREE.Vector3; to: THREE.Vector3 } | null = null;
  const beats: Beat[] = [
    {
      id: 'knocks',
      when: (gg) => count(gg, 'plate:fed:') > 0 && night(gg) && !gg.indoors && gg.mode === 'walk',
      run: (gg) => {
        const p = behind(gg, 26, 0.6);
        for (let i = 0; i < 3; i++) audio.play('bigfoot_wood_knock', { pos: p, vol: 0.9, delay: 0.2 + i * 0.85 });
        setTimeout(() => think('Three knocks. From the trees, behind me. ...His notes said knock back. Politely.', 5), 3200);
      },
    },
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
      id: 'radio',
      when: (gg) => has(gg, 'cache2') && gg.day % 7 === 3 && gg.hour >= 21 && gg.hour < 22 && gg.indoors && near(gg, SPOTS.cabin.x, SPOTS.cabin.z, 14) && !!radio,
      run: (gg) => {
        const r = radio!;
        const at = r.getWorldPosition(new THREE.Vector3());
        gg.sound('flashlight_click', at, 0.8, 0.7);
        audio.play('amb_drone', { pos: at, vol: 0.25 });
        setTimeout(() => {
          voice.say('radio', 'Cookee here. ...Cold up at the camp tonight, Odile. Kid got the stove lit.', { at: r, maxDur: 4.5, volume: 0.8 });
          talk.quiet = true;
          floatText.say('...Cookee here. Cold up at the camp tonight, Odile. Kid got the stove lit.', { at: r, who: 'Ray\'s radio', kind: 'speech', dur: 6, priority: 3 });
          talk.quiet = false;
        }, 1500);
        setTimeout(() => think('The set is off. The switch is off. It\'s nine o\'clock. It\'s Thursday.', 5.5), 8500);
      },
    },
    {
      id: 'lantern',
      when: (gg) => has(gg, 'camp') && !has(gg, 'ending') && night(gg) && !gg.indoors && near(gg, CAMP.pos.x, CAMP.pos.z, 180) && !near(gg, CAMP.pos.x, CAMP.pos.z, 45),
      run: (gg) => {
        const mat = new THREE.SpriteMaterial({ color: 0xffc27a, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, fog: false });
        const m = new THREE.Sprite(mat);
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
