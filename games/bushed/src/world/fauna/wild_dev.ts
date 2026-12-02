// The wildlife stage (src/world/fauna/wild.html): a little piece of bush (real generated trees with real branches,
// logs and stumps, a lake with shallows) where the flocks, the forest birds and the beasts live their lives round a
// stand-in player. For contact sheets and behaviour sims.
//   window.__wild.ready; .step(seconds, hour?); .shot({ cam, target, fov, w, h }) -> PNG data URL
//   .flocks / .beasts / .birds; .player (move it); .spawnFlock(id, x, z) / .spawnBeast(kind, x, z, state)
import * as THREE from 'three';
import { Flocks, type FlockWorld, type Perch } from '../../creatures/birds/flock';
import { Birds, type BirdWorld, type Stand, type Solid } from '../../creatures/birds';
import { Beasts, type BeastWorld, type BeastKind, beastAssetsAsync } from '../../creatures/wildlife/beasts';
import { Frogs } from '../../creatures/wildlife/frogs';
import { GameAnimal, type HuntCtx } from '../../creatures/game/animal';
import { buildTree, type TreeModel } from '../../trees/build';
import { paintsSettled } from '../../creatures/handpainted';
import { G } from '../../gfx/globals';

const qs = new URLSearchParams(location.search);
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.setSize(Number(qs.get('w') ?? 640), Number(qs.get('h') ?? 360));
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x9fb4c4); scene.fog = new THREE.Fog(0x9fb4c4, 60, 260);
const camera = new THREE.PerspectiveCamera(45, 16 / 9, 0.05, 600);
const hemi = new THREE.HemisphereLight(0xcfe0ee, 0x4a4430, 1.1); scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff0d8, 2.6); sun.position.set(30, 50, 20); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -45, right: 45, top: 45, bottom: -45, far: 200 }); sun.shadow.bias = -0.0005;
scene.add(sun, sun.target);

// ---- ground and the lake
const WATER_Y = 0;
const LAKE = { x: 45, z: -10, r: 30 };
function heightAt(x: number, z: number): number {
  const d = Math.hypot(x - LAKE.x, z - LAKE.z) / LAKE.r;
  const shore = d < 1.15 ? -2.7 * Math.min(1, (1.15 - d) / 0.5) : 0;
  return 0.6 + shore + Math.sin(x * 0.07) * 0.25 + Math.cos(z * 0.05 + x * 0.02) * 0.3;
}
{
  const g = new THREE.PlaneGeometry(400, 400, 200, 200).rotateX(-Math.PI / 2);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, heightAt(p.getX(i), p.getZ(i)));
  g.computeVertexNormals();
  const c = document.createElement('canvas'); c.width = c.height = 512; const x = c.getContext('2d')!;
  x.fillStyle = '#4a4a2c'; x.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 9000; i++) { x.fillStyle = ['#3e4426', '#5a5634', '#56482e', '#3a3a22', '#68603a', '#465a2c'][i % 6]; x.globalAlpha = 0.5; x.beginPath(); x.ellipse(Math.random() * 512, Math.random() * 512, 1 + Math.random() * 4, 1 + Math.random() * 2, Math.random() * 3, 0, 7); x.fill(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(60, 60); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: t, roughness: 0.95 })); m.receiveShadow = true; scene.add(m);
  const w = new THREE.Mesh(new THREE.CircleGeometry(LAKE.r * 1.2, 64).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x1c2e30, roughness: 0.08, metalness: 0.1, transparent: true, opacity: 0.86 }));
  w.position.set(LAKE.x, WATER_Y, LAKE.z); scene.add(w);
}
// ---- real trees
const stands: (Stand & { model: TreeModel; rotY: number })[] = [];
const SP = ['spruce', 'fir', 'birch', 'pine', 'spruce', 'birch', 'fir', 'spruce'] as const;
let seed = 11;
const rr = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const treeSpots: [number, number][] = [[-6, -14], [4, -18], [-14, -4], [12, -6], [-10, 10], [6, 14], [-20, -20], [18, 20], [-24, 6], [10, -30], [-2, -28], [22, -26], [-30, -10], [16, 2]];
for (let i = 0; i < treeSpots.length; i++) {
  const [x, z] = treeSpots[i];
  const sp = SP[i % SP.length], m = buildTree(sp, 100 + i, { age: 0.75 + rr() * 0.25 }), o = m.object();
  const rotY = rr() * Math.PI * 2;
  o.position.set(x, heightAt(x, z), z); o.rotation.y = rotY;
  o.traverse((c) => { if ((c as THREE.Mesh).isMesh) { c.castShadow = true; c.receiveShadow = true; } });
  scene.add(o);
  stands.push({ x, y: heightAt(x, z), z, r: m.dbh / 2, h: m.height, crown: 2, conifer: sp !== 'birch', dead: false, model: m, rotY });
}
// a snag for the woodpecker
{
  const m = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.24, 7, 10), new THREE.MeshStandardMaterial({ color: 0x8a8378, roughness: 1 }));
  m.position.set(-4, heightAt(-4, 4) + 3.5, 4); m.castShadow = true; scene.add(m);
  stands.push({ x: -4, y: heightAt(-4, 4), z: 4, r: 0.2, h: 7, crown: 0.4, conifer: true, dead: true, model: null as unknown as TreeModel, rotY: 0 });
}
const solids: Solid[] = [
  { kind: 'log', shape: 'capsule', x: -3, y: 0.9, z: -4, x2: 2, y2: 0.85, z2: -3, r: 0.25, h: 0 },
  { kind: 'stump', shape: 'cylinder', x: 3, y: 0.7, z: 2, r: 0.3, h: 0.45 },
];
for (const s of solids) {
  const bark = new THREE.MeshStandardMaterial({ color: 0x5b4a3a, roughness: 1 });
  if (s.kind === 'log') { const L = Math.hypot(s.x2! - s.x, s.z2! - s.z); const m = new THREE.Mesh(new THREE.CylinderGeometry(s.r, s.r, L, 12).rotateZ(Math.PI / 2), bark); m.position.set((s.x + s.x2!) / 2, s.y, (s.z + s.z2!) / 2); m.rotation.y = -Math.atan2(s.z2! - s.z, s.x2! - s.x); m.castShadow = true; scene.add(m); }
  else { const m = new THREE.Mesh(new THREE.CylinderGeometry(s.r, s.r * 1.1, s.h, 14), new THREE.MeshStandardMaterial({ color: 0xc8a878, roughness: 1 })); m.position.set(s.x, s.y + s.h / 2 - 0.2, s.z); scene.add(m); }
}

// ---- the worlds
const player = { pos: new THREE.Vector3(0, 1.7, 30), dir: new THREE.Vector3(0, 0, -1), speed: 0, crouch: false, held: '', hand: new THREE.Vector3(0, 1.4, 29.5), still: 0, busy: false };
const habitat = () => ({ conifer: 0.6, birch: 0.3, burn: 0, density: 0.6 });
const branches = (x: number, z: number, r: number, out: Perch[]) => {
  let n = 0;
  for (const s of stands) {
    if (!s.model || Math.hypot(s.x - x, s.z - z) > r) continue;
    const br = s.model.branches, cs = Math.cos(s.rotY), sn = Math.sin(s.rotY);
    for (let k = 0; k < 10 && n < out.length && br.length; k++) {
      const b = br[(Math.random() * br.length) | 0]; if (b.len < 0.6 || b.base.y < 1.4) continue;
      const u = 0.55 + Math.random() * 0.4, dl = b.dir.length() || 1;
      const lx = b.base.x + b.dir.x / dl * b.len * u, ly = b.base.y + b.dir.y / dl * b.len * u + b.r * (1 - u) * 0.9, lz = b.base.z + b.dir.z / dl * b.len * u;
      const p = out[n++]; p.x = s.x + lx * cs + lz * sn; p.y = s.y + ly; p.z = s.z - lx * sn + lz * cs; p.kind = 'branch';
    }
  }
  return n;
};
const flowers = (x: number, z: number, r: number, out: Perch[]) => {
  let n = 0;
  for (const [fx, fz] of [[2, 8], [3.2, 9], [1.2, 9.6], [4, 7.4], [2.6, 10.4], [0.4, 8.2]]) { if (Math.hypot(fx - x, fz - z) > r + 8) continue; const p = out[n++]; p.x = fx; p.y = heightAt(fx, fz) + 0.45; p.z = fz; p.kind = 'flower'; }
  return n;
};
const sound = () => undefined;
const bw: BirdWorld = {
  dt: 0, time: 0, hour: 10, player, heightAt, waterY: WATER_Y, lake: LAKE, stands: (x, z, r) => stands.filter((s) => Math.hypot(s.x - x, s.z - z) < r),
  solids: (x, z, r) => solids.filter((s) => Math.hypot(s.x - x, s.z - z) < r), food: () => [], take: () => false, sound, say: () => undefined, startle: () => undefined,
  habitat, warmth: 1,
};
const fw: FlockWorld = { ...bw, branches, flowers, vehicle: null, density: 1 };
const btw: BeastWorld = {
  dt: 0, time: 0, hour: 10, player: { pos: player.pos, dir: player.dir, speed: 0, crouch: false, still: 10, busy: false, light: false, lightDir: new THREE.Vector3(0, 0, -1) },
  heightAt, waterY: WATER_Y, lake: LAKE, habitat, stands: bw.stands, solids: bw.solids, trash: new THREE.Vector3(-8, 0, 22), sound, say: () => undefined, startle: () => undefined, warmth: 1, density: 1,
};
const flocks = new Flocks(); flocks.forced = {}; scene.add(flocks.object);
const beasts = new Beasts(); beasts.forced = {}; scene.add(beasts.object);
const birds = new Birds({ max: 12, radius: [6, 20], despawn: 200 }); birds.forced = {}; scene.add(birds.object);
const frogs = new Frogs(); frogs.forced = 16; scene.add(frogs.object); // placed by hand (frogs.place)
// the frogs sit on the ground as drawn (the 2 m grid's triangles, not the smooth shore under them)
const meshHeight = (x: number, z: number) => {
  const gx = (x + 200) / 2, gz = (z + 200) / 2, ix = Math.floor(gx), iz = Math.floor(gz), fx = gx - ix, fz = gz - iz;
  const h = (i: number, j: number) => heightAt(-200 + 2 * i, -200 + 2 * j);
  return fx + fz <= 1 ? h(ix, iz) + (h(ix + 1, iz) - h(ix, iz)) * fx + (h(ix, iz + 1) - h(ix, iz)) * fz
    : h(ix + 1, iz + 1) + (h(ix, iz + 1) - h(ix + 1, iz + 1)) * (1 - fx) + (h(ix + 1, iz) - h(ix + 1, iz + 1)) * (1 - fz);
};
const ftw: BeastWorld = Object.assign(Object.create(btw) as BeastWorld, { heightAt: meshHeight });
const cervids: GameAnimal[] = [];

let T = 0;
function step(sec: number, hour?: number) {
  if (hour !== undefined) { bw.hour = fw.hour = btw.hour = hour; }
  const n = Math.round(sec * 30);
  for (let i = 0; i < n; i++) {
    const dt = 1 / 30; T += dt;
    G.uTime.value = T;
    bw.dt = fw.dt = btw.dt = dt; bw.time = fw.time = btw.time = T;
    flocks.update(fw); beasts.update(btw); birds.update(bw); frogs.update(ftw);
    for (const c of cervids) c.update(huntCtx(dt));
  }
}
function huntCtx(dt: number): HuntCtx {
  return { dt, time: T, hour: bw.hour, player: { pos: player.pos, speed: 0, crouch: true, light: false, sprint: false }, noises: [], wind: { x: 1, z: 0, k: 0.1 }, heightAt, waterY: WATER_Y, emit: () => undefined };
}
function shot(o: { cam: [number, number, number]; target: [number, number, number]; fov?: number; w?: number; h?: number }): string {
  const w = o.w ?? 640, h = o.h ?? 360;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = o.fov ?? 45; camera.updateProjectionMatrix();
  camera.position.set(...o.cam); camera.lookAt(new THREE.Vector3(...o.target));
  G.uCamPos?.value?.copy?.(camera.position);
  sun.target.position.set(o.target[0], 0, o.target[2]); sun.position.set(o.target[0] + 30, 50, o.target[2] + 20);
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL('image/png');
}
async function cervid(species: 'deer' | 'moose', male: boolean, x: number, z: number, heading: number, clip?: string) {
  const a = await GameAnimal.create(species, male);
  a.place(x, z, heading, heightAt(x, z));
  scene.add(a.object); cervids.push(a);
  if (clip) a.anim.play(clip);
  return a;
}
/** a flock group placed now (forced spawn) round (x, z) */
function spawnFlock(id: string, n = 1) { flocks.forced = { ...(flocks.forced ?? {}), [id]: n }; }
function spawnBeast(kind: BeastKind, n = 1) { beasts.forced = { ...(beasts.forced ?? {}), [kind]: n }; }

function light(mode: 'day' | 'dusk' | 'night') {
  const L = { day: [0x9fb4c4, 1.1, 2.6, 0xfff0d8], dusk: [0x8a7a8a, 0.7, 1.3, 0xffa060], night: [0x1a2230, 0.35, 0.25, 0x8aa0d0] }[mode] as [number, number, number, number];
  (scene.background as THREE.Color).setHex(L[0]); (scene.fog as THREE.Fog).color.setHex(L[0]);
  hemi.intensity = L[1]; sun.intensity = L[2]; sun.color.setHex(L[3]);
}
const api = { light, ready: false, step, shot, flocks, beasts, birds, frogs, ftw, player, fw, btw, bw, scene, camera, cervid, cervids, spawnFlock, spawnBeast, heightAt, LAKE, stands, paintsSettled };
(window as unknown as { __wild: typeof api }).__wild = api;
Promise.all([beastAssetsAsync(), birds.load()]).then(() => { api.ready = true; });
