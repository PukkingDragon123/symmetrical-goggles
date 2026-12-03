// Shelf stock: the depth of a real general store's shelves, drawn in a handful of calls. Every product part that
// shares a material (the packaging atlas, the glass, the film...) goes into one BatchedMesh (one multi-draw per
// material, culled per copy); the photoscanned parts are InstancedMeshes. Where the browser has no multi-draw, one
// InstancedMesh per product part instead.
//
// The pickable products (shelf facings, the jerky jar, the porch crate...) are drawn by the same batches: each stays
// its own Object3D (the pickup the player's ray hits, with every interactable and itemId on it), but its meshes
// render nothing (a shared invisible material that the ray still tests). When it leaves its place (picked up:
// removed from its parent) its copy in the batch hides and its own materials come back, so it looks the same in the
// hands.
//
//   const stock = new ShelfStock();
//   stock.pickable(parent, obj, id)                               // a pickable product (a buildProduct copy)
//   stock.facing(unit, id, x, y, zFront, depth, clearance, rnd)   // the rows behind a facing
//   stock.extra(unit, id, x, y, z, ry)                            // one more copy anywhere in a unit frame
//   group.add(stock.build(group))                                 // once, after everything is placed
//   stock.seal()                                                  // once the store's materials are final
import * as THREE from 'three';
import { buildProduct, productSize, productScans } from '../products';
import { loadScan } from './scans';
import type { Rand } from '../kit';

/** products that stack (rigid, flat-topped): cans, tins, cartons, boxes */
const STACKS = new Set(['stew', 'soup_tomato', 'coffee_dark', 'corned_beef', 'coils', 'soap_box', 'bandages', 'beans', // r9-pack 'tomatoes', 'soup_pea', 'soup_veg', 'evap', 'coffee', 'baking_powder', 'pepper', 'sardines', 'cartridges', 'shells',
  'macaroni', 'tea', 'bouillon', 'butter', 'lard', 'matches', 'cookies', 'cheese', 'pop_can']);

/** r9-pack: same-footprint products a loose copy (extra) may be swapped for, per column: the cooler's pop and milk */
const VARIANTS: Record<string, string[]> = {
  pop_can: ['pop_can', 'pop_ginger', 'pop_can', 'pop_grape'],
  milk: ['milk', 'milk', 'milk_choc'],
};

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _s = new THREE.Vector3(1, 1, 1), _e = new THREE.Euler();
const ZERO = new THREE.Matrix4().makeScale(0, 0, 0);
const noRay = (): void => undefined;

/** rendered by nothing, still hit by the interaction ray (one per face side, so rays hit what they hit before) */
export const PROXY_MAT = new THREE.MeshBasicMaterial({ name: 'shelf_proxy', visible: false });
const PROXY_SIDES: Record<number, THREE.Material> = {
  [THREE.FrontSide]: PROXY_MAT,
  [THREE.BackSide]: new THREE.MeshBasicMaterial({ name: 'shelf_proxy', visible: false, side: THREE.BackSide }),
  [THREE.DoubleSide]: new THREE.MeshBasicMaterial({ name: 'shelf_proxy', visible: false, side: THREE.DoubleSide }),
};
const isProxy = (m: THREE.Material | THREE.Material[]): boolean => !Array.isArray(m) && m.name === 'shelf_proxy' && !m.visible;
const saved = new WeakMap<THREE.Mesh, THREE.Material | THREE.Material[]>();

function proxy(o: THREE.Object3D): void {
  o.traverse((c) => {
    const m = c as THREE.Mesh;
    if (!m.isMesh || isProxy(m.material)) return;
    saved.set(m, m.material);
    const side = (Array.isArray(m.material) ? m.material.some((x) => x.side === THREE.DoubleSide) ? THREE.DoubleSide : m.material[0].side : m.material.side);
    m.material = PROXY_SIDES[side] ?? PROXY_MAT;
  });
}
function unproxy(o: THREE.Object3D): void {
  o.traverse((c) => {
    const m = c as THREE.Mesh;
    const s = m.isMesh ? saved.get(m) : undefined;
    if (s) { m.material = s; saved.delete(m); }
  });
}

/** WEBGL_multi_draw (one call per BatchedMesh); without it a BatchedMesh draws every copy on its own */
let multiDraw: boolean | null = null;
function canMultiDraw(): boolean {
  if (multiDraw !== null) return multiDraw;
  multiDraw = false;
  try {
    const gl = document.createElement('canvas').getContext('webgl2');
    multiDraw = !!gl?.getExtension('WEBGL_multi_draw');
    gl?.getExtension('WEBGL_lose_context')?.loseContext();
  } catch { /* no webgl2 here */ }
  return multiDraw;
}

/** a plain indexed copy with exactly these attributes (missing normals computed, missing uvs zero, colours white) */
function normGeo(src: THREE.BufferGeometry, names: string[]): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry();
  const n = src.attributes.position.count;
  let withNormals = src;
  if (!src.attributes.normal && names.includes('normal')) { withNormals = src.clone(); withNormals.computeVertexNormals(); }
  for (const name of names) {
    const size = name === 'uv' ? 2 : 3;
    const a = new Float32Array(n * size);
    const s = withNormals.getAttribute(name) as THREE.BufferAttribute | THREE.InterleavedBufferAttribute | undefined;
    if (s) {
      for (let i = 0; i < n; i++) {
        a[i * size] = s.getX(i); a[i * size + 1] = s.getY(i);
        if (size === 3) a[i * size + 2] = s.getZ(i);
      }
    } else if (name === 'color') a.fill(1);
    g.setAttribute(name, new THREE.BufferAttribute(a, size));
  }
  if (src.index) g.setIndex(Array.from(src.index.array as ArrayLike<number>));
  else { const idx = new Array<number>(n); for (let i = 0; i < n; i++) idx[i] = i; g.setIndex(idx); }
  return g;
}

interface Front { obj: THREE.Object3D; parent: THREE.Object3D }
interface Extra { unit: THREE.Object3D; m: THREE.Matrix4 }
interface Part { id: string; geo: THREE.BufferGeometry; mat: THREE.Material; m: THREE.Matrix4; order: number }
interface Copies { mats: THREE.Matrix4[]; nExtra: number; fronts: Front[]; hide: (() => void)[][]; inst: THREE.InstancedMesh[]; gone: boolean[] }

export class ShelfStock {
  private list = new Map<string, Extra[]>();
  private fronts = new Map<string, Front[]>();
  private built = false;
  private sealers: (() => void)[] = [];

  /** one copy at a unit-frame position; a product with same-footprint variants (VARIANTS) picks one per column */
  extra(unit: THREE.Object3D, id: string, x: number, y: number, z: number, ry = 0): void {
    const vs = VARIANTS[id]; // r9-pack: no wall of one identical product in the cooler
    if (vs) id = vs[Math.abs(Math.round(x * 97 + y * 13)) % vs.length];
    this.add(unit, id, x, y, z, ry);
  }

  private add(unit: THREE.Object3D, id: string, x: number, y: number, z: number, ry = 0): void {
    _e.set(0, ry, 0);
    _q.setFromEuler(_e);
    const m = new THREE.Matrix4().compose(_p.set(x, y, z), _q, _s);
    let l = this.list.get(id);
    if (!l) this.list.set(id, (l = []));
    l.push({ unit, m });
  }

  /** a pickable product (a buildProduct copy of `id`, already placed under `parent`); ignored once built */
  pickable(parent: THREE.Object3D, obj: THREE.Object3D, id: string): void {
    if (this.built) return;
    let l = this.fronts.get(id);
    if (!l) this.fronts.set(id, (l = []));
    l.push({ obj, parent });
  }

  /** the rows behind a front product (and a second tier on the back rows of things that stack) */
  facing(unit: THREE.Object3D, id: string, x: number, y: number, zFront: number, depth: number, clearance: number, r: Rand): void {
    const [, h, d] = productSize(id);
    const back = -depth / 2 + 0.012;
    let z = zFront - d - 0.004;
    let row = 0;
    while (z - d / 2 > back && row < 4) {
      this.add(unit, id, x + r.range(-0.004, 0.004), y, z, r.range(-0.06, 0.06));
      if (STACKS.has(id) && h * 2 + 0.01 < clearance && r.next() < 0.75) this.add(unit, id, x + r.range(-0.003, 0.003), y + h + 0.0005, z, r.range(-0.08, 0.08));
      z -= d + 0.004;
      row++;
    }
  }

  /** every recorded copy (and pickable) in `root`'s frame, batched under one group */
  build(root: THREE.Object3D): THREE.Group {
    this.built = true;
    const g = new THREE.Group();
    g.name = 'shelf_stock';
    g.userData.nearOnly = true;
    root.updateMatrixWorld(true);
    const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
    const ids = [...new Set([...this.list.keys(), ...this.fronts.keys()])];
    // every copy's frame in the root's frame: the extra rows first, then the pickables
    const copies = new Map<string, Copies>();
    // a unit frame under the root: its frame in the root's; a detached one: its own matrix is in the root's frame
    const units = new Map<THREE.Object3D, THREE.Matrix4>();
    const unitFrame = (u: THREE.Object3D): THREE.Matrix4 => {
      let m = units.get(u);
      if (m) return m;
      let p = u.parent;
      while (p && p !== root) p = p.parent;
      if (p === root) m = new THREE.Matrix4().multiplyMatrices(inv, u.matrixWorld);
      else { u.updateMatrix(); m = u.matrix.clone(); }
      units.set(u, m);
      return m;
    };
    for (const id of ids) {
      const extras = this.list.get(id) ?? [], fronts = this.fronts.get(id) ?? [];
      const mats = extras.map((x) => new THREE.Matrix4().multiplyMatrices(unitFrame(x.unit), x.m));
      for (const f of fronts) mats.push(new THREE.Matrix4().multiplyMatrices(inv, f.obj.matrixWorld));
      copies.set(id, { mats, nExtra: extras.length, fronts, hide: fronts.map(() => []), inst: [], gone: fronts.map(() => false) });
    }
    // the product parts (one prototype each)
    const parts: Part[] = [];
    for (const id of ids) {
      const proto = buildProduct(id);
      proto.updateMatrixWorld(true);
      proto.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (mesh.isMesh) parts.push({ id, geo: mesh.geometry as THREE.BufferGeometry, mat: mesh.material as THREE.Material, m: mesh.matrixWorld.clone(), order: mesh.renderOrder });
      });
    }
    const instanced = (p: Part): void => {
      const C = copies.get(p.id)!;
      const im = new THREE.InstancedMesh(p.geo, p.mat, C.mats.length);
      C.mats.forEach((m, i) => im.setMatrixAt(i, _m.multiplyMatrices(m, p.m)));
      im.instanceMatrix.needsUpdate = true;
      im.computeBoundingSphere();
      im.castShadow = false;
      im.receiveShadow = true;
      im.renderOrder = p.order;
      im.name = `stock_${p.id}`;
      im.raycast = noRay;
      g.add(im);
      C.inst.push(im);
    };
    if (!canMultiDraw()) parts.forEach(instanced);
    else {
      const byMat = new Map<THREE.Material, Part[]>();
      for (const p of parts) {
        if (Array.isArray(p.mat) || !p.geo.attributes.position) { instanced(p); continue; }
        let l = byMat.get(p.mat);
        if (!l) byMat.set(p.mat, (l = []));
        l.push(p);
      }
      for (const [mat, list] of byMat) {
        const names = ['position', 'normal', 'uv', ...(mat.vertexColors ? ['color'] : [])];
        const geos = list.map((p) => normGeo(p.geo, names));
        let nv = 0, ni = 0, nInst = 0;
        list.forEach((p, i) => { nv += geos[i].attributes.position.count; ni += geos[i].index!.count; nInst += copies.get(p.id)!.mats.length; });
        const bm = new THREE.BatchedMesh(nInst, nv, ni, mat);
        bm.name = `stock_${mat.name || 'mat'}`;
        bm.sortObjects = mat.transparent;
        bm.perObjectFrustumCulled = true;
        bm.castShadow = false;
        bm.receiveShadow = true;
        bm.renderOrder = Math.max(...list.map((p) => p.order));
        bm.raycast = noRay;
        // r9-pack: the batch is culled by its own bounds (every copy), never by its merged geometry's (the prototypes
        // at the origin): gfx/cull.ts's size cull leaves meshes with their own intersectsFrustum alone
        bm.intersectsFrustum = function (this: THREE.BatchedMesh, f: THREE.Frustum): boolean { return f.intersectsObject(this); };
        list.forEach((p, i) => {
          const gid = bm.addGeometry(geos[i]);
          geos[i].dispose();
          const C = copies.get(p.id)!;
          C.mats.forEach((m, k) => {
            const iid = bm.addInstance(gid);
            bm.setMatrixAt(iid, _m.multiplyMatrices(m, p.m));
            if (k >= C.nExtra) C.hide[k - C.nExtra].push(() => bm.setVisibleAt(iid, false));
          });
        });
        bm.computeBoundingBox();
        bm.computeBoundingSphere();
        g.add(bm);
      }
    }
    for (const id of ids) {
      const C = copies.get(id)!;
      // photoscanned parts arrive with their glb
      for (const slot of productScans(id)) {
        void loadScan(slot.id).then((src) => {
          src.updateMatrixWorld(true);
          src.traverse((o) => {
            const mesh = o as THREE.Mesh;
            if (!mesh.isMesh) return;
            const im = new THREE.InstancedMesh(mesh.geometry, mesh.material, C.mats.length);
            C.mats.forEach((m, i) => im.setMatrixAt(i, _m.multiplyMatrices(m, slot.m).multiply(mesh.matrixWorld)));
            C.gone.forEach((gone, k) => { if (gone) im.setMatrixAt(C.nExtra + k, ZERO); });
            im.instanceMatrix.needsUpdate = true;
            im.computeBoundingSphere();
            im.castShadow = false;
            im.receiveShadow = true;
            im.name = `stock_${id}_${slot.id}`;
            im.raycast = noRay;
            g.add(im);
            C.inst.push(im);
          });
        }).catch(() => undefined);
      }
      // the pickables become invisible stand-ins once sealed; taken away, they show themselves and their copy goes
      this.sealers.push(() => C.fronts.forEach((f, k) => {
        const idx = C.nExtra + k;
        const hide = (): void => {
          C.gone[k] = true;
          for (const h of C.hide[k]) h();
          for (const im of C.inst) { im.setMatrixAt(idx, ZERO); im.instanceMatrix.needsUpdate = true; }
        };
        if (!f.obj.parent) { hide(); return; }
        proxy(f.obj);
        f.obj.userData.onShelf = true;
        const ready = f.obj.userData.ready as Promise<void> | undefined;
        ready?.then(() => { if (f.obj.userData.onShelf) proxy(f.obj); });
        const off = (): void => {
          f.obj.removeEventListener('removed', off);
          f.obj.userData.onShelf = false;
          unproxy(f.obj);
          hide();
        };
        f.obj.addEventListener('removed', off);
      }));
    }
    return g;
  }

  /** after the store's materials are final: the pickables stop drawing themselves (the batches draw them) and stay
   *  pickable; taken away, a pickable gets its own materials back and its copy in the batch hides */
  seal(): void {
    for (const f of this.sealers) f();
    this.sealers.length = 0;
  }
}
