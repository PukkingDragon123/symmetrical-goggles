// Shelf stock: the depth of a real general store's shelves. The store places one product of each facing as a
// pickup; everything else on the shelf (the other facings, the rows behind, cans stacked two high at the back)
// is drawn as instances, one InstancedMesh per product part, so a full store costs a few dozen draw calls.
//
//   const stock = new ShelfStock();
//   stock.facing(unit, id, x, y, zFront, depth, clearance, rnd)   // after the pickup at (x, y, zFront)
//   stock.extra(unit, id, x, y, z, ry)                            // one more copy anywhere in a unit frame
//   group.add(stock.build(group))                                 // once, after every row is filled
import * as THREE from 'three';
import { buildProduct, productSize, productScans } from '../products';
import { loadScan } from './scans';
import type { Rand } from '../kit';

/** products that stack (rigid, flat-topped): cans, tins, cartons, boxes */
const STACKS = new Set(['beans', 'tomatoes', 'soup_pea', 'soup_veg', 'evap', 'coffee', 'baking_powder', 'pepper', 'sardines', 'cartridges', 'shells',
  'macaroni', 'tea', 'bouillon', 'butter', 'lard', 'matches', 'cookies', 'cheese']);

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _s = new THREE.Vector3(1, 1, 1), _e = new THREE.Euler();

export class ShelfStock {
  private list = new Map<string, THREE.Matrix4[]>();
  private units: THREE.Object3D[] = [];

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
    if (!this.units.includes(unit)) this.units.push(unit);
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

  /** every recorded copy as instances under one group (positions in `root`'s frame) */
  build(root: THREE.Object3D): THREE.Group {
    const g = new THREE.Group();
    g.name = 'shelf_stock';
    g.userData.nearOnly = true;
    root.updateMatrixWorld(true);
    for (const [id, mats] of this.list) {
      const proto = buildProduct(id);
      proto.updateMatrixWorld(true);
      proto.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        const im = new THREE.InstancedMesh(mesh.geometry, mesh.material, mats.length);
        mats.forEach((m, i) => im.setMatrixAt(i, _m.multiplyMatrices(m, mesh.matrixWorld)));
        im.instanceMatrix.needsUpdate = true;
        im.computeBoundingSphere();
        im.castShadow = false;
        im.receiveShadow = true;
        im.renderOrder = mesh.renderOrder;
        im.name = `stock_${id}`;
        g.add(im);
      });
      // photoscanned parts arrive with their glb
      for (const slot of productScans(id)) {
        void loadScan(slot.id).then((src) => {
          src.traverse((o) => {
            const mesh = o as THREE.Mesh;
            if (!mesh.isMesh) return;
            const im = new THREE.InstancedMesh(mesh.geometry, mesh.material, mats.length);
            mats.forEach((m, i) => im.setMatrixAt(i, _m.multiplyMatrices(m, slot.m).multiply(mesh.matrixWorld)));
            im.instanceMatrix.needsUpdate = true;
            im.computeBoundingSphere();
            im.castShadow = false;
            im.receiveShadow = true;
            im.name = `stock_${id}_${slot.id}`;
            g.add(im);
          });
        }).catch(() => undefined);
      }
    }
    return g;
  }
}
