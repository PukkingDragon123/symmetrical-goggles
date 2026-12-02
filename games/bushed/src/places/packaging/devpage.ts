// src/places/packaging/dev.html: a product photography table for the packaging (full resolution, ACES, soft key
// light, a pine shelf board). Playwright drives it with window.__shoot({ ids, cam, look, spacing, rows, ry }).
//   ?ids=coffee,beans  the products in a row (default: every packaged product)
import * as THREE from 'three';
import { buildProduct, productSize, GEN_PRODUCTS, DECOR_PRODUCTS } from '../products';
import { placeMat } from '../kit';
import { G } from '../../gfx/globals';
import { texturesReady, iconReady } from '../../ui/inventory/icons';
import { Hotbar } from '../../ui/inventory/hotbar';
import { registerGroceries } from '../../game/cooking/ingredients';
import { registerHuntItems } from '../../game/hunting/items';

const q = new URLSearchParams(location.search);
const W = window as unknown as { __ready?: boolean; __errors?: string[]; __shoot?: (s: Shot) => Promise<{ calls: number; tris: number }> };
W.__errors = [];
addEventListener('error', (e) => W.__errors!.push(String(e.message)));
const canvas = document.getElementById('game') as HTMLCanvasElement;
const R = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
R.setPixelRatio(1);
R.toneMapping = THREE.ACESFilmicToneMapping;
R.toneMappingExposure = 1.05;
R.outputColorSpace = THREE.SRGBColorSpace;
R.shadowMap.enabled = true;
R.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x231a14);
const camera = new THREE.PerspectiveCamera(32, 16 / 9, 0.01, 50);
G.uDarkness.value = 0;

scene.add(new THREE.HemisphereLight(0xf4e8d8, 0x3a2a1e, 0.9));
const key = new THREE.DirectionalLight(0xffe8cc, 2.6);
key.position.set(-1.2, 2.2, 1.8);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
key.shadow.camera.left = -1.5; key.shadow.camera.right = 1.5; key.shadow.camera.top = 1.5; key.shadow.camera.bottom = -1.5;
key.shadow.bias = -0.0004;
key.shadow.radius = 4;
scene.add(key);
const fill = new THREE.DirectionalLight(0xc8d8ff, 0.6); fill.position.set(1.5, 0.8, 1.2); scene.add(fill);
const rim = new THREE.DirectionalLight(0xffd8a0, 1.4); rim.position.set(1.2, 1.4, -1.6); scene.add(rim);
// a pine shelf board and a back panel of old boards
const bg = new THREE.BoxGeometry(6, 0.03, 1.2);
{ const uv = bg.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 4, uv.getY(i) * 0.8); }
const board = new THREE.Mesh(bg, placeMat('board_warm'));
board.position.y = -0.015; board.receiveShadow = true; scene.add(board);
const back = new THREE.Mesh(new THREE.PlaneGeometry(6, 2), placeMat('planks_grey'));
back.position.set(0, 1, -0.45); back.receiveShadow = true; scene.add(back);

interface Shot { ids?: string[]; cam?: [number, number, number]; look?: [number, number, number]; spacing?: number; ry?: number; fov?: number; rows?: number; w?: number; h?: number }
let group = new THREE.Group();
scene.add(group);

function layout(ids: string[], spacing: number, ry: number, rows: number): THREE.Box3 {
  scene.remove(group);
  group = new THREE.Group();
  scene.add(group);
  const per = Math.ceil(ids.length / rows);
  for (let r = 0; r < rows; r++) {
    const row = ids.slice(r * per, (r + 1) * per);
    const ws = row.map((id) => productSize(id)[0]);
    const total = ws.reduce((a, b) => a + b, 0) + spacing * (row.length - 1);
    let x = -total / 2;
    row.forEach((id, i) => {
      const o = buildProduct(id);
      o.position.set(x + ws[i] / 2, 0, -r * 0.3 + 0.05);
      o.rotation.y = ry;
      o.traverse((m) => { if ((m as THREE.Mesh).isMesh) { m.castShadow = true; m.receiveShadow = true; } });
      group.add(o);
      x += ws[i] + spacing;
    });
  }
  return new THREE.Box3().setFromObject(group);
}

async function shoot(s: Shot): Promise<{ calls: number; tris: number }> {
  const ids = s.ids ?? (q.get('ids')?.split(',') ?? [...new Set([...GEN_PRODUCTS, ...DECOR_PRODUCTS])]);
  const w = s.w ?? innerWidth, h = s.h ?? innerHeight;
  R.setSize(w, h, false);
  camera.aspect = w / h;
  camera.fov = s.fov ?? 32;
  const bb = layout(ids, s.spacing ?? 0.03, s.ry ?? 0.25, s.rows ?? 1);
  const c = bb.getCenter(new THREE.Vector3()), sz = bb.getSize(new THREE.Vector3());
  const look = s.look ? new THREE.Vector3(...s.look) : new THREE.Vector3(c.x, sz.y * 0.45, c.z);
  if (s.cam) camera.position.set(...s.cam);
  else {
    const dist = (Math.max(sz.x / camera.aspect, sz.y) * 0.62) / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    camera.position.set(look.x, look.y + dist * 0.28, look.z + dist);
  }
  camera.lookAt(look);
  camera.updateProjectionMatrix();
  await Promise.all(group.children.map((o) => (o.userData.ready as Promise<void> | undefined) ?? Promise.resolve()));
  await texturesReady(group, 20000);
  for (let i = 0; i < 3; i++) R.render(scene, camera);
  return { calls: R.info.render.calls, tris: R.info.render.triangles };
}
W.__shoot = shoot;
/** the inventory / hotbar icons (48 px canvases) as data URLs */
(window as unknown as { __icons: (ids: string[]) => Promise<string[]> }).__icons = async (ids) => {
  registerGroceries(); registerHuntItems();
  const out: string[] = [];
  for (const id of ids) out.push((await iconReady(id)).toDataURL());
  return out;
};
shoot({}).then(() => { W.__ready = true; });

/** the real hotbar drawn over a stub game (slots filled with `ids`) to check icon crispness at devicePixelRatio */
(window as unknown as { __hotbar: (ids: string[]) => Promise<void> }).__hotbar = async (ids) => {
  registerGroceries(); registerHuntItems();
  await Promise.all(ids.map((id) => iconReady(id)));
  const hb = new Hotbar() as unknown as Record<string, unknown> & { mount(): void; draw(): void };
  hb.g = { inv: { slots: ids.map((id, i) => ({ id, n: i === 1 ? 3 : 1 })), sel: 0 }, hands: { heldItem: ids[0], busy: false } };
  hb.mount();
  (hb.cv as HTMLCanvasElement).style.opacity = '1';
  hb.draw();
};

/** debug: build the store offscreen and report where its hung tools ended up (store-local) */
(window as unknown as { __probeStore: () => Promise<unknown> }).__probeStore = async () => {
  const { buildStore } = await import('../store');
  const st = await buildStore();
  const out: unknown[] = [];
  st.group.traverse((o) => {
    const id = o.userData?.itemId as string | undefined;
    if (id && ['axe_felling', 'axe_splitting', 'hatchet', 'bucksaw', 'maul', 'lantern'].includes(id)) {
      const bb = new THREE.Box3().setFromObject(o);
      out.push([id, o.position.toArray().map((v) => +v.toFixed(2)), bb.min.toArray().map((v) => +v.toFixed(2)), bb.max.toArray().map((v) => +v.toFixed(2)), o.visible, o.children.length]);
    }
  });
  return { pos: st.group.position.toArray(), out };
};

/** debug: the store's draw-call makers (meshes, shadow casters) by top-level child and by kind */
(window as unknown as { __storeCalls: () => Promise<unknown> }).__storeCalls = async () => {
  const { buildStore } = await import('../store');
  const st = await buildStore();
  await new Promise((r) => setTimeout(r, 4000));
  const by: Record<string, [number, number]> = {};
  let lightsShadow = 0;
  st.group.traverse((o) => { const l = o as THREE.PointLight; if (l.isLight && l.castShadow) lightsShadow++; });
  for (const c of st.group.children) {
    let n = 0, sh = 0;
    c.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh || !m.visible) return;
      const k = (Array.isArray(m.material) ? m.material : [m.material]).filter((x) => x.visible).length;
      n += k; if (m.castShadow) sh += k;
    });
    if (!n) continue;
    const key = c.name || c.type;
    const e = by[key] ?? (by[key] = [0, 0]);
    e[0] += n; e[1] += sh;
  }
  const top = Object.entries(by).sort((a, b) => b[1][0] - a[1][0]);
  const culled: string[] = [];
  st.group.traverse((o) => { if (o.userData.interiorCull) { let n = 0; o.traverse((c) => { if ((c as THREE.Mesh).isMesh) n++; }); culled.push(`${o.name || o.type}:${n}`); } });
  const detail: Record<string, string[]> = {};
  for (const name of ['store_clutter', 'store_static', 'Group']) {
    const c = st.group.children.filter((x) => (x.name || x.type) === name);
    const out: string[] = (detail[name] = []);
    for (const x of c) x.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      for (const mt of Array.isArray(m.material) ? m.material : [m.material]) {
        const s2 = mt as THREE.MeshStandardMaterial;
        out.push(`${o.name}|${mt.name}|${mt.type}|map:${s2.map ? 1 : 0}|n:${s2.normalMap ? 1 : 0}|em:${s2.emissive && s2.emissive.getHex() ? 1 : 0}|tr:${mt.transparent ? 1 : 0}|v:${(m.geometry as THREE.BufferGeometry).attributes.position.count}|sh:${m.castShadow ? 1 : 0}|vc:${mt.vertexColors ? 1 : 0}|side:${mt.side}`);
      }
    });
  }
  return { lightsShadow, total: top.reduce((s, e) => s + e[1][0], 0), shadow: top.reduce((s, e) => s + e[1][1], 0), top: top.slice(0, 60), detail, culled };
};

/** r7 perf: every pickup still pickable through its stand-in, taking one restores it and hides its batch copy */
(window as unknown as { __pickTest: () => Promise<unknown> }).__pickTest = async () => {
  const { buildStore } = await import('../store');
  const { findInteractable } = await import('../../game/interact');
  const { PROXY_MAT } = await import('./shelf');
  const st = await buildStore();
  await new Promise((r) => setTimeout(r, 3000));
  const scene = new THREE.Scene();
  scene.add(st.group);
  scene.updateMatrixWorld(true);
  const picks: THREE.Object3D[] = [];
  st.group.traverse((o) => { const f = findInteractable(o); if (f && f.obj === o && f.it.kind === 'pickup') picks.push(o); });
  const proxied = picks.filter((o) => { let p = false; o.traverse((c) => { if ((c as THREE.Mesh).isMesh && ((c as THREE.Mesh).material as THREE.Material).name === PROXY_MAT.name) p = true; }); return p; });
  // a ray from 0.6 m in front of each proxied pickup (toward its centre) must find it first
  const ray = new THREE.Raycaster();
  const hits: THREE.Intersection[] = [];
  let found = 0;
  const missed: string[] = [], dbg: unknown[] = [];
  const c = new THREE.Vector3(), from = new THREE.Vector3(), dir = new THREE.Vector3();
  const dirs = [new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, 1, 0), new THREE.Vector3(1, 0, 0), new THREE.Vector3(-1, 0, 0), new THREE.Vector3(0, 0, -1)];
  for (const o of proxied) for (let di = 0; di < dirs.length; di++) {
    new THREE.Box3().setFromObject(o).getCenter(c);
    const q = o.parent!.getWorldQuaternion(new THREE.Quaternion());
    dir.copy(dirs[di]).applyQuaternion(q); // the unit frames face +z toward the aisle; then from above, the sides, behind
    from.copy(c).addScaledVector(dir, 0.6);
    ray.set(from, dir.clone().negate());
    ray.far = 1.2;
    hits.length = 0;
    ray.intersectObject(st.group, true, hits);
    let ok = false, first = -1;
    for (const h of hits) {
      // as the hands do: only solid, shown things count
      const ob = h.object as THREE.Mesh & THREE.Points & THREE.Line & THREE.Sprite;
      if (ob.isPoints || ob.isLine || ob.isSprite) continue;
      let shown = true, airy = false;
      for (let p: THREE.Object3D | null = ob; p; p = p.parent) { if (!p.visible) shown = false; if (/dust|mote|puff|debris|rain|snow|spark|particle|breath|fly|insect|smoke|fog|mist|beam/i.test(p.name)) airy = true; }
      if (!shown || airy) continue;
      if (first < 0) first = h.distance;
      if (h.distance > first + 0.3) break;
      const f = findInteractable(h.object);
      if (f) { ok = f.obj === o; break; }
    }
    if (ok) { found++; break; }
    if (di < dirs.length - 1) continue;
    {
      missed.push(String(o.userData.itemId));
      if (missed.length <= 3) dbg.push({ id: o.userData.itemId, c: c.toArray().map((x) => +x.toFixed(2)), dir: dir.toArray().map((x) => +x.toFixed(2)), hits: hits.slice(0, 5).map((h) => `${h.object.name}|${((h.object as THREE.Mesh).material as THREE.Material)?.name}|${h.distance.toFixed(3)}|${findInteractable(h.object)?.obj.userData.itemId ?? '-'}`) });
    }
  }
  // take one: its own materials come back, its batch copy hides
  const o = proxied[0];
  const before = (() => { let n = 0; o.traverse((c2) => { if ((c2 as THREE.Mesh).isMesh && ((c2 as THREE.Mesh).material as THREE.Material).name === PROXY_MAT.name) n++; }); return n; })();
  const stockG = st.group;
  const visBefore = countVisible(stockG);
  o.removeFromParent();
  scene.add(o);
  const after = (() => { let n = 0; o.traverse((c2) => { if ((c2 as THREE.Mesh).isMesh && ((c2 as THREE.Mesh).material as THREE.Material).name === PROXY_MAT.name) n++; }); return n; })();
  const visAfter = countVisible(stockG);
  return { pickups: picks.length, proxied: proxied.length, rayFound: found, missed: missed.slice(0, 20), taken: o.userData.itemId, proxyMeshesBefore: before, proxyMeshesAfter: after, batchVisibleBefore: visBefore, batchVisibleAfter: visAfter, dbg };
};
function countVisible(g: THREE.Object3D): number {
  let n = 0;
  g.traverse((c) => {
    const b = c as THREE.BatchedMesh;
    if (b.isBatchedMesh) for (let i = 0; i < b.instanceCount; i++) { if (b.getVisibleAt(i)) n++; }
  });
  return n;
}
