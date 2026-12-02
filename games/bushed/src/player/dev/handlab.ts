// Hand lab (src/player/dev/handlab.html): the FP arms alone under soft studio light, seen from a free orbit camera,
// for close-up work on the hand mesh, skin, grips and actions. Query:
//   item=<ITEMS id> | kind=<HeldKind>   what to hold;  action=<ArmsAction>&at=s   play an action at s
//   t=s          simulate this long;     gloves=1   the leather gloves
//   cam=fp | orbit (default orbit): yaw / pitch (degrees) / dist (m) / tx ty tz (look-at in view space)
//   grip=c,i,t,s,u  override the right hand's grip channels (empty hands)
import * as THREE from 'three';
import { FPArms, fitTool, type HeldKind, type ArmsAction } from '../arms';
import { ITEMS } from '../../game/items';
import { loadProp } from '../../places/props';
import { buildProduct } from '../../places/products';

const Q = new URLSearchParams(location.search);
const num = (k: string, d: number) => (Q.has(k) ? parseFloat(Q.get(k)!) : d);
const D = Math.PI / 180;
declare global { interface Window { __ready?: boolean } }

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(1);
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(Q.get('bg') ?? '#59605d');
scene.add(new THREE.HemisphereLight(0xc4ccd8, 0x4a3e34, 0.9));
const key = new THREE.DirectionalLight(0xfff0de, 2.2); key.position.set(0.6, 1, 0.5); scene.add(key);
const rim = new THREE.DirectionalLight(0xbfd0ff, 0.7); rim.position.set(-0.8, 0.4, -1); scene.add(rim);
const arms = new FPArms();
scene.add(arms.object);
const cam = new THREE.PerspectiveCamera(Q.get('cam') === 'fp' ? 58 : num('fov', 32), innerWidth / innerHeight, 0.005, 20);

async function model(id: string): Promise<THREE.Object3D | null> {
  const def = ITEMS[id];
  if (!def) return null;
  let m: THREE.Object3D;
  try { m = def.model.startsWith('gen:') ? buildProduct(id) : await loadProp(def.model as never); } catch { return null; }
  const c = m.clone();
  return def.tool || id === 'flashlight' ? fitTool(c) : id === 'beer' ? fitTool(c, 0.3) : c;
}
function kindFor(id: string): HeldKind {
  const def = ITEMS[id];
  if (def?.tool) return (def.tool.kind === 'splitter' ? 'axe' : def.tool.kind === 'chainsaw' ? 'saw' : def.tool.kind) as HeldKind;
  return id === 'flashlight' ? 'flashlight' : id === 'beer' ? 'bottle' : id === 'jerky' ? 'jerky' : 'item';
}

async function main() {
  if (Q.has('item')) { const id = Q.get('item')!; arms.setHeld(kindFor(id), (await model(id)) ?? undefined, { instant: true }); }
  else if (Q.has('kind')) arms.setHeld(Q.get('kind') as HeldKind, undefined, { instant: true });
  if (Q.get('gloves') === '1') (arms as unknown as { rig: { setGloves(b: boolean): void } }).rig?.setGloves?.(true);
  (arms as unknown as { setGloves?(b: boolean): void }).setGloves?.(Q.get('gloves') === '1');
  await new Promise((r) => setTimeout(r, 600));
  const T = num('t', 1.2), at = num('at', 0.2);
  let t = 0, played = !Q.has('action');
  const s = { speed: 0, sprint: false, crouch: false, breath: 0.1, shiver: 0, aimPitch: 0, swingCharge: num('charge', 0) };
  while (t < T) {
    if (!played && t >= at) { arms.play(Q.get('action') as ArmsAction, { power: 1 }); played = true; }
    arms.update(1 / 60, s);
    t += 1 / 60;
  }
  if (Q.has('grip')) {
    const g = Q.get('grip')!.split(',').map(Number);
    const { setGrip } = await import('../fp/grip');
    setGrip(arms.bones, 'R', g[0], g[1], g[2], g[3], g[4]);
  }
  if (Q.get('cam') === 'fp') { cam.position.set(0, 0, 0); cam.lookAt(0, 0, -1); }
  else {
    const tgt = new THREE.Vector3(num('tx', 0.18), num('ty', -0.12), num('tz', -0.42));
    const yaw = num('yaw', 30) * D, pitch = num('pitch', 15) * D, dist = num('dist', 0.45);
    cam.position.set(tgt.x + Math.sin(yaw) * Math.cos(pitch) * dist, tgt.y + Math.sin(pitch) * dist, tgt.z + Math.cos(yaw) * Math.cos(pitch) * dist);
    cam.lookAt(tgt);
  }
  renderer.render(scene, cam);
  (window as unknown as { __info: unknown }).__info = { L: arms.dims.L, hand: arms.dims.hand, s: arms.dims.s };
  requestAnimationFrame(() => { renderer.render(scene, cam); window.__ready = true; });
}
void main();
