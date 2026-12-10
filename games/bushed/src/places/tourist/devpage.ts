// r10-tourist: src/places/tourist/dev.html, a quick look at Pruneau's with the tourist centre (statue, annex,
// museum, gift shop on display) through the game's renderer and sky, without booting the whole game.
// Playwright drives it:
//   window.__shoot({ at, look, hour, frames, local })  camera in store-local coordinates, or annex-local with local
//   window.__open()                                    start a blind-box opening in front of the camera (then shoot
//                                                      with frames to step through it; 30 frames = 1 s)
//   window.__hide(true)                                hide the tourist centre (the "before" shots)
import * as THREE from 'three';
import { Renderer } from '../../gfx/renderer';
import { Sky } from '../../gfx/sky';
import { G } from '../../gfx/globals';
import { loadTex } from '../../gfx/tex';
import { heightAt, SPOTS } from '../../world/layout';
import type { Place } from '../kit';
import { loadTourist, spots } from './assets';
import { BobbleShop } from '../../game/blindbox';
import { CritterShop } from '../../game/blindbox/critters'; // r12-toys2
import { loadFonts, paintPaper, type Block } from '../../ui/paper'; // r12-toys2 (the album page)

const q = new URLSearchParams(location.search);
const W = window as unknown as Record<string, unknown> & { __errors: string[] };
W.__errors = [];
addEventListener('error', (e) => W.__errors.push(String(e.message)));
const canvas = document.getElementById('game') as HTMLCanvasElement;
const R = new Renderer(canvas);
R.pixel = Number(q.get('pixel') ?? 1);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(68, 16 / 9, 0.05, 900);
const sky = new Sky(scene);
sky.shadowSize = 40;
let place: Place | null = null;
let hour = 13;
// a stand-in for the game, enough for the blind-box opening
const fake = {
  hour, day: 0, camera, scene, updaters: [] as ((dt: number) => void)[], flags: new Set<string>(), inv: { money: 99, items: new Map() },
  hands: { busy: false, grab: () => { /* no hands here */ } }, sound: () => { /* silent */ }, readPaper: () => { /* nothing */ },
};

function groundPatch(cx: number, cz: number, half: number, step: number): THREE.Mesh {
  const n = Math.round((half * 2) / step);
  const g = new THREE.PlaneGeometry(half * 2, half * 2, n, n);
  g.rotateX(-Math.PI / 2);
  const p = g.attributes.position as THREE.BufferAttribute, uv = g.attributes.uv as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i) + cx, z = p.getZ(i) + cz; p.setXYZ(i, x, heightAt(x, z) - 0.02, z); uv.setXY(i, x / 2, z / 2); }
  g.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ roughness: 0.95, map: loadTex('terrain/forest_floor_albedo.png', { repeat: true }), normalMap: loadTex('terrain/forest_floor_normal.png', { repeat: true, srgb: false }) });
  const m = new THREE.Mesh(g, mat);
  m.receiveShadow = true;
  return m;
}

function step(dt: number): void {
  G.uTime.value += dt;
  G.uCamPos.value.copy(camera.position);
  place?.update(dt);
  for (const u of [...fake.updaters]) { try { u(dt); } catch (e) { W.__errors.push(String(e)); fake.updaters.splice(fake.updaters.indexOf(u), 1); } }
  sky.update(hour, camera.position, { cloud: 0.3, rain: 0, fog: 0.05, storm: 0 }, R.grade, G.uTime.value);
  R.sunDir.copy(sky.sunDir); R.sunColor.copy(sky.sun.color); R.fogColor.copy(sky.fogColor);
  R.render(scene, camera);
}

interface Shot { at: [number, number, number]; look: [number, number, number]; hour: number; frames?: number; local?: boolean; fov?: number }
async function main(): Promise<void> {
  const { buildStore } = await import('../store');
  const st = await buildStore();
  place = st;
  scene.add(st.group);
  scene.add(groundPatch(SPOTS.store.x, SPOTS.store.z, 60, 1));
  st.group.traverse((o) => { o.userData.game = { hour }; });
  await Promise.all(['annex', 'bigfoot_statue', 'exhibits', 'souvenirs', 'bobble', 'museum2', 'shop2', 'critters'].map((n) => loadTourist(n).catch(() => new THREE.Group()))); // r12-toys2: + critters
  let shop: BobbleShop | null = null;
  W.__shoot = async (v: Shot) => {
    hour = v.hour;
    st.group.traverse((o) => { if (o.userData.game) o.userData.game.hour = v.hour; });
    const annex = scene.getObjectByName('tourist_annex')!;
    const f = v.local ? annex : st.group;
    f.updateMatrixWorld(true);
    const at = new THREE.Vector3(...v.at).applyMatrix4(f.matrixWorld), look = new THREE.Vector3(...v.look).applyMatrix4(f.matrixWorld);
    camera.position.copy(at); camera.lookAt(look);
    camera.fov = v.fov ?? 68; camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    for (let i = 0; i < (v.frames ?? 8); i++) { step(1 / 30); await new Promise((r) => setTimeout(r, 0)); }
    // read back in the same task as the last render (no compositor round trip: SwiftShader screenshots are slow)
    step(0);
    return { errors: W.__errors.slice(-5), png: canvas.toDataURL('image/png') };
  };
  W.__open = async () => {
    if (!shop) {
      const [an, bb] = await Promise.all([loadTourist('annex'), loadTourist('bobble')]);
      shop = new BobbleShop(fake as never, new THREE.Group(), spots(an), bb); // display meshes off-scene
    }
    const from = camera.position.clone().add(new THREE.Vector3(0, -0.6, 0).add(camera.getWorldDirection(new THREE.Vector3()).multiplyScalar(0.8)));
    shop.openAt(from);
  };
  // r12-toys2: window.__open2() opens a FEARSOME CRITTERS box the same way
  let shop2: CritterShop | null = null;
  W.__open2 = async () => {
    if (!shop2) shop2 = new CritterShop(fake as never, new THREE.Group(), await loadTourist('critters'), new THREE.Vector3(), 0);
    const from = camera.position.clone().add(new THREE.Vector3(0, -0.6, 0).add(camera.getWorldDirection(new THREE.Vector3()).multiplyScalar(0.8)));
    shop2.openAt(from);
  };
  // r12-toys2: window.__album(series, flags) -> the collector's album page (as the game paints it) for a set of
  // collection flags ('bobble:<id>=n' / 'critter:<id>=n', 'critters_complete'), a PNG data URL
  W.__album = async (series: number, flags: string[]) => {
    fake.flags = new Set(flags);
    if (series === 2) {
      if (!shop2) shop2 = new CritterShop(fake as never, new THREE.Group(), await loadTourist('critters'), new THREE.Vector3(), 0);
    } else if (!shop) {
      const [an, bb] = await Promise.all([loadTourist('annex'), loadTourist('bobble')]);
      shop = new BobbleShop(fake as never, new THREE.Group(), spots(an), bb);
    }
    await loadFonts();
    await new Promise((r) => setTimeout(r, 1500)); // (the album sheet loads)
    const blocks = ((series === 2 ? shop2 : shop) as unknown as { checklist(): Block[] }).checklist();
    return paintPaper(blocks, { style: 'notebook', seed: 910 }).toDataURL('image/png');
  };
  W.__hide = (h: boolean) => { const t = scene.getObjectByName('tourist'); if (t) t.visible = !h; };
  setTimeout(() => { W.__ready = true; }, 1500);
}

function onResize(): void { R.resize(); const [w, h] = R.internalSize; camera.aspect = w / h; camera.updateProjectionMatrix(); }
addEventListener('resize', onResize);
onResize();
main().catch((e) => { W.__errors.push(String(e?.stack ?? e)); W.__ready = true; });
