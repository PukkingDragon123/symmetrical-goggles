// Shelf stock: the depth of a real general store's shelves, drawn as instances (one InstancedMesh per product part,
// photoscanned parts included), so a full store costs a few dozen draw calls.
//
// The pickable front facings are drawn by the same instances: each front stays its own Object3D (the pickup the
// player's ray hits, with every interactable and itemId on it), but its meshes render nothing (a shared invisible
// material that the ray still tests). When the front leaves the shelf (picked up: removed from its parent) its
// instance hides and its own materials come back, so it looks the same in the hands.
//
//   const stock = new ShelfStock();
//   stock.pickable(unit, obj, id)                                 // a front facing (a buildProduct copy)
//   stock.facing(unit, id, x, y, zFront, depth, clearance, rnd)   // the rows behind it
//   stock.extra(unit, id, x, y, z, ry)                            // one more copy anywhere in a unit frame
//   group.add(stock.build(group))                                 // once, after every row is filled
//   stock.seal()                                                  // once the store's materials are final
import * as THREE from 'three';
import { buildProduct, productSize, productScans } from '../products';
import { loadScan } from './scans';
import type { Rand } from '../kit';

/** products that stack (rigid, flat-topped): cans, tins, cartons, boxes */
const STACKS = new Set(['beans', 'tomatoes', 'soup_pea', 'soup_veg', 'evap', 'coffee', 'baking_powder', 'pepper', 'sardines', 'cartridges', 'shells',
  'macaroni', 'tea', 'bouillon', 'butter', 'lard', 'matches', 'cookies', 'cheese', 'pop_can']);

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _s = new THREE.Vector3(1, 1, 1), _e = new THREE.Euler();
const ZERO = new THREE.Matrix4().makeScale(0, 0, 0);

/** rendered by nothing, still hit by the interaction ray */
export const PROXY_MAT = new THREE.MeshBasicMaterial({ name: 'shelf_proxy', visible: false });
const saved = new WeakMap<THREE.Mesh, THREE.Material | THREE.Material[]>();

function proxy(o: THREE.Object3D): void {
  o.traverse((c) => {
    const m = c as THREE.Mesh;
    if (!m.isMesh || m.material === PROXY_MAT) return;
    saved.set(m, m.material);
    m.material = PROXY_MAT;
  });
}
function unproxy(o: THREE.Object3D): void {
  o.traverse((c) => {
    const m = c as THREE.Mesh;
    const s = m.isMesh ? saved.get(m) : undefined;
    if (s) { m.material = s; saved.delete(m); }
  });
}

interface Front { obj: THREE.Object3D; unit: THREE.Object3D }

export class ShelfStock {
  private list = new Map<string, THREE.Matrix4[]>();
  private fronts = new Map<string, Front[]>();
  private built = false;
  private sealers: (() => void)[] = [];

  /** one copy at a unit-frame position (the unit's matrix is applied at build time) */
  extra(unit: THREE.Object3D, id: string, x: number, y: number, z: number, ry = 0): void {
    unit.updateMatrix();
    _e.set(0, ry, 0);
    _q.setFromEuler(_e);
    _m.compose(_p.set(x, y, z), _q, _s);
    const m = new THREE.Matrix4().multiplyMatrices(unit.matrix, _m);
    let l = this.list.get(id);
    if (!l) this.list.set(id, (l = []));
    l.push(m);
  }

  /** a pickable front facing (a buildProduct copy already placed in `unit`); ignored once built */
  pickable(unit: THREE.Object3D, obj: THREE.Object3D, id: string): void {
    if (this.built) return;
    let l = this.fronts.get(id);
    if (!l) this.fronts.set(id, (l = []));
    l.push({ obj, unit });
  }

  /** the rows behind a front product (and a second tier on the back rows of things that stack) */
  facing(unit: THREE.Object3D, id: string, x: number, y: number, zFront: number, depth: number, clearance: number, r: Rand): void {
    const [, h, d] = productSize(id);
    const back = -depth / 2 + 0.012;
    let z = zFront - d - 0.004;
    let row = 0;
    while (z - d / 2 > back && row < 4) {
      this.extra(unit, id, x + r.range(-0.004, 0.004), y, z, r.range(-0.06, 0.06));
      if (STACKS.has(id) && h * 2 + 0.01 < clearance && r.next() < 0.75) this.extra(unit, id, x + r.range(-0.003, 0.003), y + h + 0.0005, z, r.range(-0.08, 0.08));
      z -= d + 0.004;
      row++;
    }
  }

  /** every recorded copy (and front) as instances under one group (positions in `root`'s frame) */
  build(root: THREE.Object3D): THREE.Group {
    this.built = true;
    const g = new THREE.Group();
    g.name = 'shelf_stock';
    g.userData.nearOnly = true;
    root.updateMatrixWorld(true);
    const ids = new Set([...this.list.keys(), ...this.fronts.keys()]);
    for (const id of ids) {
      const extras = this.list.get(id) ?? [];
      const fronts = this.fronts.get(id) ?? [];
      // the fronts' frames in the root's frame
      const fm = fronts.map((f) => { f.unit.updateMatrix(); f.obj.updateMatrix(); return new THREE.Matrix4().multiplyMatrices(f.unit.matrix, f.obj.matrix); });
      const mats = [...extras, ...fm];
      const n = mats.length;
      const parts: THREE.InstancedMesh[] = [];
      const proto = buildProduct(id);
      proto.updateMatrixWorld(true);
      proto.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        const im = new THREE.InstancedMesh(mesh.geometry, mesh.material, n);
        mats.forEach((m, i) => im.setMatrixAt(i, _m.multiplyMatrices(m, mesh.matrixWorld)));
        im.instanceMatrix.needsUpdate = true;
        im.computeBoundingSphere();
        im.castShadow = false;
        im.receiveShadow = true;
        im.renderOrder = mesh.renderOrder;
        im.name = `stock_${id}`;
        g.add(im);
        parts.push(im);
      });
      // photoscanned parts arrive with their glb
      for (const slot of productScans(id)) {
        void loadScan(slot.id).then((src) => {
          src.traverse((o) => {
            const mesh = o as THREE.Mesh;
            if (!mesh.isMesh) return;
            const im = new THREE.InstancedMesh(mesh.geometry, mesh.material, n);
            mats.forEach((m, i) => im.setMatrixAt(i, _m.multiplyMatrices(m, slot.m).multiply(mesh.matrixWorld)));
            fronts.forEach((f, k) => { if (!f.obj.parent) im.setMatrixAt(extras.length + k, ZERO); });
            im.instanceMatrix.needsUpdate = true;
            im.computeBoundingSphere();
            im.castShadow = false;
            im.receiveShadow = true;
            im.name = `stock_${id}_${slot.id}`;
            g.add(im);
            parts.push(im);
          });
        }).catch(() => undefined);
      }
      this.sealers.push(() => fronts.forEach((f, k) => {
        const idx = extras.length + k;
        if (!f.obj.parent) { for (const im of parts) { im.setMatrixAt(idx, ZERO); im.instanceMatrix.needsUpdate = true; } return; }
        proxy(f.obj);
        f.obj.userData.onShelf = true;
        const ready = f.obj.userData.ready as Promise<void> | undefined;
        ready?.then(() => { if (f.obj.userData.onShelf) proxy(f.obj); });
        const off = () => {
          f.obj.removeEventListener('removed', off);
          f.obj.userData.onShelf = false;
          unproxy(f.obj);
          for (const im of parts) { im.setMatrixAt(idx, ZERO); im.instanceMatrix.needsUpdate = true; }
        };
        f.obj.addEventListener('removed', off);
      }));
    }
    return g;
  }

  /** after the store's materials are final: the fronts stop drawing themselves (the instances draw them) and stay
   *  pickable; taken off the shelf, a front gets its own materials back and its instance hides */
  seal(): void {
    for (const f of this.sealers) f();
    this.sealers.length = 0;
  }
}
