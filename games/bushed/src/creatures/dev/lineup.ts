// The cryptid lineup (src/creatures/dev/lineup.html): every creature in the Book of Cryptids built the way the game
// builds it, posed in its idle, and rendered into one grid (a full-body 3/4 view and a face close-up per creature).
//   window.__lineup.ready                      true once every model has loaded
//   window.__lineup.grid({ tile, cols, view }) a PNG data URL of the whole grid (view 'body' | 'face' | 'both')
import * as THREE from 'three';
import { preloadCreatures } from '../preload';
import { paintSwitch, paintsSettled, paintLog } from '../handpainted';
import { BAKED } from '../baked';
import * as C from '../index';
import * as K from '../cryptids';
import type { CreatureCtx } from '../types';

const qs = new URLSearchParams(location.search);
if (qs.has('before')) paintSwitch.enabled = false;
// ?procedural: the runtime anatomy builds instead of the baked glbs (boot-time comparison)
if (qs.has('procedural')) BAKED.off = true;
const t0 = performance.now();
const IDS = ['hound', 'bigfoot', 'gumberoo', 'dingbat', 'granny', 'hidebehind', 'hodag', 'squonk', 'agropelter', 'teakettler', 'wasset',
  'gouger', 'hoopsnake', 'splintercat', 'goofus', 'roperite', 'hugag', 'billdad', 'wapaloosie'];

function ctx(dt: number, t: number): CreatureCtx {
  return {
    dt, time: t, hour: 13,
    player: { pos: new THREE.Vector3(3, 1.7, 40), dir: new THREE.Vector3(0, 0, -1), held: 'none', crouch: false, noise: 0, light: false, speed: 0 },
    heightAt: () => 0, emit: () => undefined, items: [], kindness: 0.6, threats: [], fog: 0.95, lost: false, fires: [],
  } as unknown as CreatureCtx;
}
interface Posable { object: THREE.Object3D; clips: string[]; play(c: string | null): void; update(c: CreatureCtx): void; pos?: THREE.Vector3; heading?: number }
function posed(inst: Posable, clips: string[], steps = 30, dt = 1 / 30): THREE.Object3D {
  const c = clips.find((k) => inst.clips.includes(k)) ?? inst.clips[0];
  if (c) inst.play(c);
  for (let i = 0; i < steps; i++) {
    try { inst.update(ctx(dt, 2 + i * dt)); } catch (e) { if (i === 0) console.warn('lineup pose', e); }
    inst.pos?.set(0, 0, 0);
    if (inst.heading !== undefined) inst.heading = 0;
  }
  inst.object.position.set(0, 0, 0); inst.object.rotation.set(0, 0, 0);
  inst.object.updateMatrixWorld(true);
  return inst.object;
}

async function make(id: string): Promise<THREE.Object3D> {
  const P = new THREE.Vector3();
  switch (id) {
    case 'hound': await C.houndModelAsync(); return posed(new C.AxehandleHound({ state: 'companion', trust: 1 }) as unknown as Posable, ['idle', 'stand', 'alert']);
    case 'bigfoot': return posed(new C.Bigfoot({}) as unknown as Posable, ['idle', 'watch', 'stand']);
    case 'gumberoo': return posed(new C.Gumberoo({ pos: P }) as unknown as Posable, ['idle', 'watch']);
    case 'granny': { const g = new C.GrannyTamarack({ pos: P, present: true }); const o = posed(g as unknown as Posable, ['idle', 'watch', 'stand']); g.fade.value = 1; g.object.visible = true; return o; }
    case 'dingbat': {
      const b = new C.Dingbat() as unknown as Posable & { hangW: number; vel: THREE.Vector3; place(dt: number): void; pose(dt: number, look?: THREE.Vector3): void };
      b.play(b.clips.includes('fly') ? 'fly' : b.clips[0]); b.hangW = 0;
      for (let i = 0; i < 9; i++) { b.pos!.set(0, 0, 0); b.vel.set(0, 0, 0.6); b.place(0.06); b.pose(0.06, new THREE.Vector3(1.5, 0.3, 3)); }
      b.object.position.set(0, 0, 0); b.object.updateMatrixWorld(true); return b.object;
    }
    default: {
      const cls: Record<string, string> = { hidebehind: 'Hidebehind', hodag: 'Hodag', squonk: 'Squonk', agropelter: 'Agropelter', teakettler: 'Teakettler', wasset: 'SnowWasset',
        gouger: 'SidehillGouger', hoopsnake: 'HoopSnake', splintercat: 'SplinterCat', goofus: 'GoofusBird', roperite: 'Roperite', hugag: 'Hugag', billdad: 'Billdad', wapaloosie: 'Wapaloosie' };
      if (id === 'hodag') await K.hodagModelAsync();
      const Ctor = (K as unknown as Record<string, new (o: { pos?: THREE.Vector3 }) => Posable>)[cls[id]];
      const inst = new Ctor({ pos: P.clone() });
      const o = posed(inst, ['idle', 'stand', 'look', 'watch']);
      // the hidebehind and anything else that fades in: fully visible for the camera
      o.traverse((m) => { m.visible = true; });
      return o;
    }
  }
}

// ---- the stage
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = false;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x5d6658);
scene.add(new THREE.HemisphereLight(0xcfdbe4, 0x4a4030, 1.15));
const sun = new THREE.DirectionalLight(0xfff0d8, 2.4); sun.position.set(3, 6, 5); scene.add(sun);
const fill = new THREE.DirectionalLight(0xa8c0ff, 0.5); fill.position.set(-4, 2, -3); scene.add(fill);
const cam = new THREE.PerspectiveCamera(28, 1, 0.01, 200);
const built = new Map<string, THREE.Object3D>();

function bounds(o: THREE.Object3D): THREE.Box3 {
  const box = new THREE.Box3(), b = new THREE.Box3();
  let any = false;
  o.updateMatrixWorld(true);
  o.traverse((m) => {
    const s = m as THREE.SkinnedMesh;
    if (!s.isSkinnedMesh || !s.visible) return;
    s.computeBoundingBox(); b.copy(s.boundingBox!).applyMatrix4(s.matrixWorld); box.union(b); any = true;
  });
  if (!any) box.setFromObject(o);
  return box;
}
function frame(id: string, o: THREE.Object3D, view: 'body' | 'face') {
  const box = bounds(o), c = box.getCenter(new THREE.Vector3()), sz = box.getSize(new THREE.Vector3());
  let tgt = c.clone(), r = Math.max(sz.x, sz.y, sz.z) * 0.62;
  let dir = new THREE.Vector3(Math.sin(0.75), 0.28, Math.cos(0.75)).normalize();
  if (view === 'face') {
    const tall = sz.y > sz.z * 1.3;
    tgt = tall ? new THREE.Vector3(c.x, box.min.y + sz.y * 0.88, c.z + sz.z * 0.15) : new THREE.Vector3(c.x, box.min.y + sz.y * 0.72, box.max.z - sz.z * 0.16);
    // the head joint, when the rig has one
    let head: THREE.Object3D | null = null;
    o.traverse((m) => { if (!head && (m as THREE.Bone).isBone && /^(head|Head)(_|$)/.test(m.name)) head = m; });
    if (!head) o.traverse((m) => { if (!head && (m as THREE.Bone).isBone && /head/i.test(m.name)) head = m; });
    if (head) (head as THREE.Object3D).getWorldPosition(tgt);
    r = Math.max(0.06, Math.max(sz.x, sz.y, sz.z) * 0.16);
    const F = FACE[id]; if (F) { tgt.set(F[0], F[1], F[2]); r = F[3]; }
    if (head && !F) tgt.z += r * 0.5;
    dir = new THREE.Vector3(Math.sin(0.45), 0.12, Math.cos(0.45)).normalize();
  }
  const dist = r / Math.sin(THREE.MathUtils.degToRad(cam.fov / 2));
  cam.position.copy(tgt).addScaledVector(dir, dist); cam.near = dist * 0.05; cam.far = dist * 10; cam.updateProjectionMatrix();
  cam.lookAt(tgt);
}
/** face close-ups that the heuristic misses: [x, y, z, radius] */
const FACE: Record<string, [number, number, number, number]> = {};

async function grid(o: { tile?: number; cols?: number; view?: 'body' | 'face' | 'both'; only?: string[] } = {}): Promise<string> {
  const tile = o.tile ?? 256, ids = o.only ?? IDS, views: ('body' | 'face')[] = o.view === 'both' || !o.view ? ['body', 'face'] : [o.view];
  const per = views.length, cols = o.cols ?? 5, cells = ids.length * per, rows = Math.ceil(cells / (cols * per)) * 1;
  const W = cols * per * tile, H = Math.ceil(ids.length / cols) * tile;
  // build everything first, then let the paint workers finish
  for (const id of ids) if (!built.has(id)) { try { built.set(id, await make(id)); } catch (e) { console.error('lineup ' + id, e); } }
  await paintsSettled();
  renderer.setSize(W, H, false);
  renderer.setScissorTest(true);
  renderer.setClearColor(0x000000, 1); renderer.clear();
  for (let i = 0; i < ids.length; i++) {
    const id = ids[i];
    let obj = built.get(id);
    if (!obj) { try { obj = await make(id); } catch (e) { console.error('lineup ' + id, e); continue; } built.set(id, obj); }
    scene.add(obj);
    for (let v = 0; v < per; v++) {
      const col = (i % cols) * per + v, row = Math.floor(i / cols);
      frame(id, obj, views[v]); cam.aspect = 1; cam.updateProjectionMatrix();
      const x = col * tile, y = H - (row + 1) * tile;
      renderer.setViewport(x, y, tile, tile); renderer.setScissor(x, y, tile, tile);
      renderer.render(scene, cam);
    }
    scene.remove(obj);
  }
  renderer.setScissorTest(false);
  void rows;
  return renderer.domElement.toDataURL('image/png');
}

/** a creature's colour page as a PNG data URL (the first skinned mesh's map), downscaled to at most `max` */
async function atlas(id: string, max = 1024): Promise<string> {
  let obj = built.get(id); if (!obj) { obj = await make(id); built.set(id, obj); }
  await paintsSettled();
  let map: THREE.Texture | null = null;
  obj.traverse((m) => { const s = m as THREE.SkinnedMesh; if (!map && s.isSkinnedMesh) map = (s.material as THREE.MeshStandardMaterial).map; });
  const t = map as THREE.Texture | null; if (!t) return '';
  const img = t.image as { data?: Uint8Array; width: number; height: number };
  const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
  const cx = cv.getContext('2d')!;
  if (img.data) cx.putImageData(new ImageData(new Uint8ClampedArray(img.data.buffer.slice(0) as ArrayBuffer), img.width, img.height), 0, 0);
  else cx.drawImage(img as unknown as CanvasImageSource, 0, 0);
  const k = Math.min(1, max / Math.max(img.width, img.height));
  const c2 = document.createElement('canvas'); c2.width = img.width * k; c2.height = img.height * k;
  c2.getContext('2d')!.drawImage(cv, 0, 0, c2.width, c2.height);
  return c2.toDataURL('image/png');
}
/** triangles per creature (skinned meshes; fur shells counted apart) */
async function stats(): Promise<Record<string, string>> {
  const out: Record<string, string> = {};
  for (const id of IDS) {
    let obj = built.get(id); if (!obj) { try { obj = await make(id); built.set(id, obj); } catch { continue; } }
    let tris = 0, fur = 0;
    obj.traverse((m) => { const g = (m as THREE.Mesh).geometry as THREE.BufferGeometry | undefined; if (!g || !(m as THREE.Mesh).isMesh) return; const t = (g.index ? g.index.count : g.attributes.position.count) / 3; if ((g as THREE.InstancedBufferGeometry).isInstancedBufferGeometry || /fur|shell|fin/i.test(m.name)) fur += t; else tris += t; });
    out[id] = `${Math.round(tris)} tris` + (fur ? ` (+${Math.round(fur)} fur-shell base tris)` : '');
  }
  return out;
}
const api = { stats, atlas, ready: false, ids: IDS, grid, built, make, FACE, scene, renderer, paintLog };
(window as unknown as { __lineup: typeof api }).__lineup = api;
preloadCreatures({ cache: !qs.has('nocache') }).then(() => { api.ready = true; (api as unknown as { loadMs: number }).loadMs = Math.round(performance.now() - t0); });
