// r13-look dev page (paint.html): the painted look on a handful of real assets without booting the game: a ranger
// building, store models, imported props, Nessie and a stump on a ground plane, through the game's Renderer (matte +
// paint + post) and Sky. ?look=0 shows round 12's look; ?hour=h; ?night adds a lamp and a flashlight.
// window.__view(eye[3], look[3]); window.__shot() -> JPEG data URL; window.__ready when every model is in and painted.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Renderer } from '../renderer';
import { Sky } from '../sky';
import { G } from '../globals';
import { loadTex } from '../tex';
import { paintStats } from '../paint';
import { Site, windowMat } from '../../world/reserve/kit';
import { preloadBuildings, placeBuilding } from '../../world/reserve/buildings';

const q = new URLSearchParams(location.search);
const W = window as unknown as Record<string, unknown>;
const canvas = document.getElementById('game') as HTMLCanvasElement;
const R = new Renderer(canvas);
R.pixel = 1;
R.adaptSpeed = 1e4;
const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x9aa6b0, 0.004);
const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.05, 900);
const sky = new Sky(scene);
sky.shadowSize = 40;
let hour = Number(q.get('hour') ?? 10.5);

const gmat = new THREE.MeshStandardMaterial({ name: 'lab_ground', roughness: 1, map: loadTex('terrain_hd/dirt_albedo.jpg', { repeat: true }), normalMap: loadTex('terrain_hd/dirt_normal.jpg', { repeat: true, srgb: false }) });
gmat.map!.userData.crunchPpm = 512; gmat.normalMap!.userData.crunchPpm = 512;
const gg = new THREE.PlaneGeometry(120, 120); gg.rotateX(-Math.PI / 2);
const uv = gg.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 60, uv.getY(i) * 60);
const ground = new THREE.Mesh(gg, gmat); ground.receiveShadow = true; scene.add(ground);

const loader = new GLTFLoader();
async function glb(url: string, x: number, z: number, ry = 0, s = 1): Promise<THREE.Object3D | null> {
  try {
    const g = await loader.loadAsync(url);
    const o = g.scene;
    o.position.set(x, 0, z); o.rotation.y = ry; o.scale.setScalar(s);
    o.traverse((c) => { if ((c as THREE.Mesh).isMesh) { c.castShadow = true; c.receiveShadow = true; } });
    scene.add(o);
    return o;
  } catch (e) { console.warn('lab: no', url, e); return null; }
}

const PROPS: [string, number, number, number?][] = [
  ['store/CashRegister_01', -3, 2], ['store/barrel_03', -1.6, 2.4], ['store/wine_barrel_01', -0.2, 2.6], ['store/painted_wooden_cabinet', 1.6, 2.8],
  ['store/old_fridge', 3.2, 2.8], ['store/propane_tank', 4.6, 2.4], ['store/rubber_boots', -3.6, 3.6], ['store/wicker_basket_01', -2.4, 3.8],
  ['imports/canoe_red', 0, 6, 0.3], ['imports/firewood_pile', 3.6, 5.6], ['imports/camp_chair', -3.4, 5.4, 0.6], ['imports/cooler_blue', -1.6, 5.0],
  ['imports/dome_tent', 6.5, 8, -0.4], ['imports/elk_skull', 1.6, 4.2], ['imports/bucket_rusty', 2.6, 4.4], ['imports/apple_crate', -0.8, 4.2],
];

async function main(): Promise<void> {
  const jobs: Promise<unknown>[] = PROPS.map(([p, x, z, r]) => glb(`assets/models/${p}.glb`, x, z, r ?? 0));
  jobs.push(glb('assets/models/reserve/nessie.glb', -4, 26, 2.2, 0.9));
  jobs.push((async () => {
    await preloadBuildings(['ranger']);
    const s = new Site('v_ranger', 12, -6).frame(12, 0, -6, -0.5);
    placeBuilding(s, 'ranger', 0, 0, 0, s.ms.extra.get(windowMat(s.ms, 'house', 0)) ?? null);
    scene.add(s.group);
  })());
  if (q.has('night')) {
    const lamp = new THREE.PointLight(0xffb060, 6, 14, 2); lamp.position.set(-1, 2.2, 3.4); lamp.castShadow = true; scene.add(lamp);
    const fl = new THREE.SpotLight(0xfff0d8, 40, 30, 0.42, 0.5, 2); fl.castShadow = true; scene.add(fl, fl.target);
    W.__flash = fl;
  }
  await Promise.all(jobs);
  // draw until every texture is painted
  for (let i = 0; i < 30; i++) { R.paintAll = true; draw(); if (paintStats().queued === 0 && i > 3) break; await new Promise((r) => setTimeout(r, 50)); }
  W.__ready = true;
}
W.__view = (eye: number[], look: number[], h?: number) => {
  if (h !== undefined) hour = h;
  camera.position.set(eye[0], eye[1], eye[2]);
  camera.lookAt(look[0], look[1], look[2]);
  const fl = W.__flash as THREE.SpotLight | undefined;
  if (fl) { fl.position.copy(camera.position).add(new THREE.Vector3(0.25, -0.3, 0)); fl.target.position.set(look[0], look[1], look[2]); }
};
function draw(): void {
  G.uCamPos.value.copy(camera.position);
  sky.update(hour, camera.position, { cloud: 0.3, rain: 0, fog: 0.02, storm: 0 }, R.grade, G.uTime.value);
  R.sunDir.copy(sky.sunDir); R.sunColor.copy(sky.sun.color); R.fogColor.copy(sky.fogColor);
  R.gl.shadowMap.needsUpdate = true;
  R.render(scene, camera);
}
W.__shot = () => { draw(); draw(); draw(); return canvas.toDataURL('image/jpeg', 0.92); };
W.__scene = scene; W.__R = R;
W.__stats = () => ({ paint: paintStats(), mem: R.gl.info.memory, calls: R.gl.info.render.calls });
function onResize(): void { R.resize(); const [w, h] = R.internalSize; camera.aspect = w / h; camera.updateProjectionMatrix(); }
onResize();
window.addEventListener('resize', onResize);
(W.__view as (e: number[], l: number[]) => void)([0, 1.7, -3], [0, 1, 4]);
void main();
