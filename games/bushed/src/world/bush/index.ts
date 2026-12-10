// r13-world: the bush. The small map's own things (src/world/layout.ts draws the land: the clearing, the logging
// road, the pond, the creek, the river, the ravine, the escarpment), built with the reserve's kit (low-poly, r_*
// scan materials, one merged mesh per material, distance culled):
//   worldWater(scene)   the river and the creek's water (boot: they are in the first view)
//   installBush(g)      the places' dressing: the hollow cedar (the bigfoot's), the ladder stand over the meadow, the
//                       rock cairn on the burn knoll (the gumberoo's), a log footbridge where the stand's path crosses
//                       the creek. The split rock, Ray's five trapline sets and Camp Kettle (src/game/stories) and the
//                       supply box and log bunks at the landing (src/game/nights) are the story's: their ground is
//                       kept clear and level here (layout PADS / CLEARINGS) and SPOTS / TRAP_SETS say where.
//   installEdge(g)      the soft edge: walking (or driving) out past the play area the bush closes in, the light
//                       goes and a thought says why; push on and you turn round (a fade, and you are back on this
//                       side facing home). Deep water (the pond's middle, the river) pushes you back to the bank.
// window.__bush = { sites } and window.__bushEdge = { state() } for QA.
import * as THREE from 'three';
import { SPOTS, WORLD, BIGWORLD, ROADS, CREEK, heightAt, edgeDist, riverZ, ravineX, roadInfo, insidePlay, type Spot } from '../layout';
import { Site, V, stump, logAB } from '../reserve/kit';
import { registerReserveMats } from '../reserve/mats';
import { huntingStand } from '../reserve/things';
import { makeRiver, makeCreek } from '../water';
import { buildTree } from '../../trees/build';
import { createTreeMaterials, ALWAYS } from '../../trees/materials';
import { registerInteractable } from '../../game/interact';
import { hud } from '../../ui/hud';

type G = any; // eslint-disable-line @typescript-eslint/no-explicit-any
const say = (t: string, d = 4.5) => hud.say(`<i>${t}</i>`, d);

// ---------------------------------------------------------------------------------------------- water
/** the river and the creek (the pond is game.ts's makeLake at SPOTS.lake), and the far treeline */
export function worldWater(scene: THREE.Scene): void {
  if (BIGWORLD) return;
  for (const m of [makeRiver(), makeCreek(), farTreeline()]) if (m) scene.add(m);
}

/** the end of the world: where the terrain stops (a square, WORLD.half) a dark jagged wall of spruce tops, one
 *  unlit mesh (~1k triangles) the fog turns into a far blue-black treeline, so no sight line down the road, the
 *  river or the ravine ever reaches the sky under the horizon */
function farTreeline(): THREE.Mesh {
  const s = WORLD.half - 6, stepL = 5;
  const pos: number[] = [];
  let k = 0;
  const top = (x: number, z: number, i: number) => {
    const n = Math.sin(i * 0.37) * 0.5 + Math.sin(i * 1.71 + 2) * 0.3 + Math.sin(i * 0.091) * 0.7;
    return heightAt(x, z) + 17 + n * 6 + (i % 2 ? 0 : 5 + Math.abs(Math.sin(i * 2.3)) * 6); // every other vertex a spire
  };
  for (const [ax, az, bx, bz] of [[-s, -s, s, -s], [s, -s, s, s], [s, s, -s, s], [-s, s, -s, -s]]) {
    const L = Math.hypot(bx - ax, bz - az), n = Math.ceil(L / stepL);
    for (let i = 0; i < n; i++, k++) {
      const x0 = ax + ((bx - ax) * i) / n, z0 = az + ((bz - az) * i) / n, x1 = ax + ((bx - ax) * (i + 1)) / n, z1 = az + ((bz - az) * (i + 1)) / n;
      const y0 = heightAt(x0, z0) - 8, y1 = heightAt(x1, z1) - 8, t0 = top(x0, z0, k), t1 = top(x1, z1, k + 1);
      pos.push(x0, y0, z0, x1, y1, z1, x1, t1, z1, x0, y0, z0, x1, t1, z1, x0, t0, z0);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.computeBoundingSphere();
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0x0a110c, side: THREE.DoubleSide }));
  m.name = 'bush_treeline';
  m.castShadow = m.receiveShadow = false;
  m.matrixAutoUpdate = false;
  return m;
}

// ---------------------------------------------------------------------------------------------- places
const frameAt = (name: string, s: Spot, far = 220): Site => new Site(`bush_${name}`, s.x, s.z, far).frame(s.x, heightAt(s.x, s.z), s.z, s.rot ?? 0);

/** the hollow cedar: an old-growth giant (the tree generator's cedar at twice the age, one instance) with a black
 *  slot of a hollow at its foot, big enough to crawl into */
function hollowCedar(s: Site): void {
  const model = buildTree('cedar', 9131, { age: 1.35, moss: 0.9 });
  const lod = model.lod(0);
  const mats = createTreeMaterials('cedar', ALWAYS);
  const S = 1.3;
  const grp = new THREE.Group();
  grp.name = 'hollow_cedar';
  const y = s.gy(0, 0) - 0.1;
  const add = (geo: THREE.BufferGeometry, mat: THREE.Material, depth: THREE.Material) => {
    const im = new THREE.InstancedMesh(geo, mat, 1);
    im.setMatrixAt(0, new THREE.Matrix4().makeScale(S, S, S));
    im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array([0.92, 0.95, 0.9]), 3);
    im.customDepthMaterial = depth;
    im.castShadow = im.receiveShadow = true;
    im.frustumCulled = false;
    grp.add(im);
  };
  add(lod.bark, mats.bark, mats.barkDepth);
  if (lod.foliage) add(lod.foliage, mats.foliage, mats.foliageDepth);
  grp.userData.keepFar = true;
  s.put(grp, 0, y, 0, 0);
  const r0 = model.radiusAt(0.4) * S;
  // the hollow: a dark slot on the side away from the creek (local -Z), rimmed with rotten wood
  // a split in the trunk, wide at the foot and pointed at the top (frost and fire opened it), black inside
  const hw = r0 * 0.42, sh = new THREE.Shape();
  sh.moveTo(-hw, 0); sh.quadraticCurveTo(-hw * 0.95, 0.9, -hw * 0.35, 1.45); sh.quadraticCurveTo(-0.04, 1.72, 0.02, 1.78);
  sh.quadraticCurveTo(hw * 0.2, 1.5, hw * 0.55, 1.2); sh.quadraticCurveTo(hw * 0.98, 0.7, hw * 0.9, 0); sh.closePath();
  const slot = new THREE.Mesh(new THREE.ShapeGeometry(sh, 8), new THREE.MeshBasicMaterial({ color: 0x040302, side: THREE.DoubleSide }));
  slot.name = 'cedar_hollow';
  const sp = new THREE.Group();
  sp.add(slot);
  slot.position.set(0, 0, 0);
  sp.userData.keepFar = true;
  s.put(sp, 0, y + 0.02, -(r0 * 0.93), Math.PI);
  s.at(0, y, -(r0 * 0.9), 0);
  // (the slot's group is turned round: its x is the frame's -x)
  s.ms.tube('r_endgrain', [V(hw * 1.04, 0, -0.03), V(hw * 0.98, 0.9, -0.04), V(hw * 0.36, 1.5, -0.04), V(-0.02, 1.84, -0.04), V(-hw * 0.58, 1.24, -0.04), V(-hw * 0.95, 0.7, -0.04), V(-hw * 0.94, 0, -0.03)], 0.05, 4);
  s.col(0, y + 3, 0, r0 * 0.75, 3, r0 * 0.75);
  registerInteractable(sp, {
    kind: 'custom', reach: 2.4,
    label: () => 'Look into the hollow',
    use: () => say('Dry in there, and deep, deeper than the tree is wide. It smells of old smoke and of something that sleeps a lot.'),
  });
}

/** the rock cairn on the burn knoll: flat stones stacked chest high, lichen-grey; a charred stump beside it */
function cairn(s: Site): void {
  const y = s.gy(0, 0);
  let h = 0;
  for (let i = 0; i < 11; i++) {
    const w = 0.95 - i * 0.065, t = 0.11 + (i % 3) * 0.03;
    s.at(Math.sin(i * 2.3) * 0.05, y + h, Math.cos(i * 1.7) * 0.05, i * 0.9);
    s.ms.box('r_fieldstone', 0, t / 2, 0, w, t, w * (0.8 + (i % 2) * 0.15));
    h += t * 0.97;
  }
  s.at(0, y + h, 0, 0.3);
  s.ms.box('r_fieldstone', 0, 0.12, 0, 0.22, 0.24, 0.16);
  s.col(0, y + h / 2, 0, 0.45, h / 2 + 0.1, 0.45);
  stump(s, 1.9, -0.6, 0.32, 0.7, 'r_black');
  stump(s, -2.4, 1.2, 0.26, 1.4, 'r_black');
}

/** a log footbridge where a path crosses the creek: two split logs bank to bank */
function footbridges(g: G): Site[] {
  const out: Site[] = [];
  for (const id of ['blind_path', 'hollow_path', 'trapline', 'lake_trail', 'burn_path']) {
    const r = ROADS.find((q) => q.id === id);
    if (!r) continue;
    // where the path comes closest to the creek's centreline
    let best = { d: 1e9, x: 0, z: 0, c: CREEK[0] };
    for (const p of r.pts) for (const c of CREEK) { const d = Math.hypot(p.x - c.x, p.z - c.z); if (d < best.d) best = { d, x: p.x, z: p.z, c }; }
    if (!best.c || best.d > 2.5) continue;
    const c = best.c, ax = c.x - c.dz * 3.6, az = c.z + c.dx * 3.6, bx = c.x + c.dz * 3.6, bz = c.z - c.dx * 3.6;
    const s = new Site(`bush_bridge_${id}`, c.x, c.z, 160).frame(c.x, heightAt(c.x, c.z), c.z, 0);
    for (const off of [-0.22, 0.22]) {
      const ox = c.dx * off, oz = c.dz * off;
      logAB(s, V(ax + ox, heightAt(ax, az) + 0.12, az + oz), V(bx + ox, heightAt(bx, bz) + 0.12, bz + oz), 0.2, 'r_logs');
    }
    const len = Math.hypot(bx - ax, bz - az), mid = V((ax + bx) / 2, (heightAt(ax, az) + heightAt(bx, bz)) / 2 + 0.12, (az + bz) / 2);
    s.cols.push({ kind: 'box', pos: [mid.x, mid.y, mid.z], half: [0.42, 0.2, len / 2], rotY: Math.atan2(bx - ax, bz - az) });
    out.push(s);
    void g;
  }
  return out;
}

export function installBush(g: G): { sites: Site[] } {
  if (BIGWORLD) return { sites: [] };
  registerReserveMats();
  const sites: Site[] = [];
  const S = SPOTS;
  { const s = frameAt('cedar', S.cedar, 400); hollowCedar(s); sites.push(s); }
  { const s = frameAt('blind', S.blind, 260); huntingStand(s, g, 0, 0, 0); sites.push(s); }
  { const s = frameAt('cairn', S.cairn, 260); cairn(s); sites.push(s); }
  sites.push(...footbridges(g));
  for (const s of sites) g.addPlace(s.place(g.camera));
  (window as unknown as { __bush?: object }).__bush = { sites };
  return { sites };
}

// ---------------------------------------------------------------------------------------------- the edge
const LINES = {
  bush: [
    'Past here it\'s deadfall and black spruce for forty kilometres. Every tree looks the same.',
    'You\'d get lost out there. Turn back while you can still see the way you came.',
    'The bush closes in. No trail, no light, no sound but your own breathing.',
  ],
  river: ['The river runs high and black and cold. Not without a boat.', 'The far bank is a wall of spruce. The current would take your legs out from under you.'],
  ravine: ['The ravine drops away into the dark. Nobody climbs out of that with a bad ankle.', 'Rock and roots and a long fall. Back from the edge.'],
  road: ['Forty kilometres of gravel to the highway, and nothing on it. Turn back.', 'The road out goes on and on into the dark. Everything you have is back at the cabin.'],
  turned: ['You turn round before you lose the way. The cabin\'s back there.', 'You stop. You turn round. You walk back toward the cabin, faster than you meant to.'],
  deep: ['Too deep, too cold. The bottom drops away. Not without a boat.', 'The current pulls at your legs. Back. Back to the bank.'],
};
const pick = (a: string[]) => a[Math.floor(Math.random() * a.length)];

/** which boundary (x, z) is nearest to */
function edgeKind(x: number, z: number): keyof typeof LINES {
  const r = roadInfo(x, z);
  if (r.road >= 0 && r.id === 'cabin_road' && r.d < r.w + 4) return 'road';
  const dRiver = riverZ(x) + 10 - z, dRav = z > -230 && z < 340 ? x - (ravineX(z) - 8) : -1e9;
  if (dRiver > dRav && dRiver > -25) return 'river';
  if (dRav > -25) return 'ravine';
  return 'bush';
}

export function installEdge(g: G): { state: () => object } {
  if (BIGWORLD) return { state: () => ({ off: true }) };
  // the dark that closes in at the edge: a vignette over the view (under the HUD)
  const veil = document.createElement('div');
  veil.id = 'bush-veil';
  veil.style.cssText = 'position:absolute;inset:0;pointer-events:none;opacity:0;transition:opacity 0.6s linear;'
    + 'background:radial-gradient(ellipse at center, rgba(0,0,0,0) 25%, rgba(2,3,4,0.85) 70%, rgba(0,0,0,0.98) 100%);z-index:0;';
  (document.getElementById('ui') ?? document.body).prepend(veil);
  let warnedAt = -1e9, turning = false, deepAt = -1e9, t = 0, last = 0;
  const free = () => (g.flags.has('intro_done') || g.flags.has('free')) && (g.mode === 'walk' || g.mode === 'drive') && !g.reading;
  const turnBack = (x: number, z: number, driving: boolean) => {
    turning = true;
    hud.fadeTo(true, 0.9);
    setTimeout(() => {
      // back inside, on this side of the edge, facing home
      const ins = insidePlay(x, z, driving ? 26 : 12);
      const yaw = Math.atan2(-(SPOTS.cabin.x - ins.x), -(SPOTS.cabin.z - ins.z));
      if (driving && g.jeep) {
        // the truck turned round: on the road, along it toward the cabin; off it, nose to the cabin
        const ri = roadInfo(ins.x, ins.z);
        const home = Math.atan2(SPOTS.cabin.x - ins.x, SPOTS.cabin.z - ins.z);
        const along = ri.road >= 0 && ri.d < 12 ? Math.atan2(ri.dirX, ri.dirZ) : home;
        g.jeep.spawn(ins.x, ins.z, Math.cos(along - home) > 0 ? along : along + Math.PI);
      } else g.player.teleport(ins.x, null, ins.z, yaw);
      setTimeout(() => { hud.fadeTo(false, 1.4); say(pick(LINES.turned), 4.5); turning = false; }, 450);
    }, 950);
  };
  g.updaters.push((dt: number) => {
    t += dt;
    if ((last -= dt) > 0) return;
    last = 0.1;
    if (turning) return;
    if (!free()) { if (veil.style.opacity !== '0') veil.style.opacity = '0'; return; }
    const driving = g.mode === 'drive' && g.jeep;
    if (driving && g.jeep.autopiloting) return;
    const p = driving ? g.jeep.root.position : g.player.pos;
    const d = edgeDist(p.x, p.z);
    // the dark closes in over the last few metres
    const k = Math.max(0, Math.min(1, (d + 10) / 20));
    const o = (k * 0.95).toFixed(2);
    if (veil.style.opacity !== o) veil.style.opacity = o;
    if (d > -5 && t - warnedAt > 35) { warnedAt = t; say(pick(LINES[edgeKind(p.x, p.z)]), 5); }
    // past the bush edge a little way, or down over the ravine's lip at all (its walls are too steep to climb back)
    const dRav = p.z > -230 && p.z < 340 ? p.x - (ravineX(p.z) - 8) : -1e9;
    if (d > (driving ? 22 : 13) || dRav > 4) turnBack(p.x, p.z, !!driving);
    // deep water: the pond's middle, the river: pushed back up the bank
    if (!driving) {
      const pp = g.player.pos as THREE.Vector3, h = heightAt(pp.x, pp.z);
      if (h < WORLD.waterY - 1.0 && pp.y < WORLD.waterY - 0.35) {
        // up the bottom's slope; where it is flat, out from the pond's middle, or south across the river (the map's side)
        const e = 1.5, P = SPOTS.pond;
        let gx = heightAt(pp.x + e, pp.z) - heightAt(pp.x - e, pp.z), gz = heightAt(pp.x, pp.z + e) - heightAt(pp.x, pp.z - e);
        if (Math.hypot(gx, gz) < 0.3) {
          if (Math.hypot(pp.x - P.x, pp.z - P.z) < P.r * 1.8) { gx = pp.x - P.x; gz = pp.z - P.z; } else { gx = 0; gz = 1; }
        }
        const l = Math.hypot(gx, gz) || 1;
        g.player.teleport(pp.x + (gx / l) * 0.45, null, pp.z + (gz / l) * 0.45);
        if (t - deepAt > 20) { deepAt = t; say(pick(LINES.deep), 4); }
      }
    }
  });
  const api = { state: () => ({ veil: veil.style.opacity, turning, warnedAt }) };
  (window as unknown as { __bushEdge?: object }).__bushEdge = api;
  return api;
}
