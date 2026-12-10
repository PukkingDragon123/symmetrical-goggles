// r12-snacks: the impulse-buy end of Pruneau's: three counter trays by the till (Sasquatch bars, Hodag sticks,
// Squonk Tears), the Gumberoo wire chip rack on the floor and a cut-down case of Brumes soda beside it. Every
// product in them is a pickup with its price (the same 'pickup' action as the shelves: lift it, carry it to the
// register, or put it back down and it is a physics prop); the copies draw through their own ShelfStock batches.
// The trays are placed from the store's anchors (counter, register), so they follow the counter; the rack stands on
// the floor between the door and the counter's end, facing the path in.
import * as THREE from 'three';
import { ITEMS } from '../../game/items';
import { registerInteractable } from '../../game/interact';
import { buildProduct } from '../products';
import { ShelfStock } from '../packaging/shelf';
import { snackTexReady } from '../packaging/snacks';
import { Rand } from '../kit';
import type { DressStore } from './dress_ext';

const MM = 0.001;

export function dressSnacks(c: DressStore): void {
  const { group, anchors, dims, cols } = c;
  const F = dims.FLOOR;
  const stock = new ShelfStock();
  const picks: { obj: THREE.Object3D; itemId: string }[] = [];
  const r = new Rand(1212);

  /** a frame in the store: x, y, z store-local, ry */
  const unit = (x: number, y: number, z: number, ry: number): THREE.Group => {
    const g = new THREE.Group();
    g.name = 'snack_unit';
    g.position.set(x, y, z);
    g.rotation.y = ry;
    group.add(g);
    g.updateMatrixWorld(true);
    return g;
  };
  /** a display (not for sale): drawn on its own */
  const decor = (u: THREE.Object3D, id: string, x = 0, y = 0, z = 0): THREE.Object3D => {
    const o = buildProduct(id);
    o.position.set(x, y, z);
    o.traverse((m) => { if ((m as THREE.Mesh).isMesh) { m.castShadow = true; m.receiveShadow = true; } });
    u.add(o);
    return o;
  };
  /** a product for sale (mm in the unit frame) */
  const put = (u: THREE.Object3D, id: string, x: number, y: number, z: number, ry = 0, rx = 0, rz = 0): void => {
    const o = buildProduct(id);
    o.position.set(x * MM, y * MM, z * MM);
    o.rotation.set(rx, ry, rz, 'YXZ');
    u.add(o);
    stock.pickable(u, o, id);
    o.traverse((m) => { if ((m as THREE.Mesh).isMesh) m.castShadow = false; });
    const itemId = o.userData.itemId as string;
    if (ITEMS[itemId]) picks.push({ obj: o, itemId });
  };

  // ---------------------------------------------------------------------------- the counter trays
  const counter = anchors.counter, reg = anchors.register;
  if (counter && reg) {
    const ch = counter.position.y;
    // the counter runs along z; the customer stands on its -X side (the anchors face the customer, local +Z = -X)
    const xEdge = counter.position.x - 0.26;              // the customer's edge of the counter top
    const zr = reg.position.z;
    // Sasquatch bars: between the post wicket and the receipt spike, toward the customer
    {
      const u = unit(xEdge + 0.1, ch, zr - 1.22, -Math.PI / 2);
      decor(u, 'snkd_sas_tray');
      for (let i = 0; i < 9; i++) {
        if (i === 6) continue; // one sold
        put(u, 'snk_sasquatch', r.range(-3, 3), 1.6, 58 - i * 14.5, 0, -0.14 + r.range(-0.03, 0.03));
      }
      cols.box(u.position.x, ch + 0.03, u.position.z, 0.08, 0.03, 0.1);
    }
    // Squonk Tears: just past the register
    {
      const u = unit(xEdge + 0.08, ch, zr + 0.3, -Math.PI / 2 + 0.12);
      decor(u, 'snkd_squonk_tray');
      for (let row = 0; row < 4; row++) for (let col = 0; col < 2; col++) {
        if (row === 1 && col === 1) continue;
        put(u, 'snk_squonk', (col - 0.5) * 66, 1.6, 38 - row * 25.5, r.range(-0.04, 0.04), -0.08);
      }
    }
    // Hodag sticks: by the jerky jar, standing up in their box
    {
      const u = unit(xEdge + 0.08, ch, zr + 0.98, -Math.PI / 2 - 0.1);
      decor(u, 'snkd_hodag_tray');
      for (let row = 0; row < 3; row++) for (let col = 0; col < 5; col++) {
        if ((row === 0 && col === 3) || (row === 1 && col === 1)) continue;
        put(u, 'snk_hodag', (col - 2) * 25.5 + r.range(-1, 1), 1.6, 22 - row * 17, r.range(-0.1, 0.1), r.range(-0.05, 0.05), r.range(-0.06, 0.06));
      }
    }
  }

  // ---------------------------------------------------------------------------- the chip rack and the soda case
  // on the floor between the door and the counter's end, facing the path in (impulse-buy alley); the soda case beside
  // it. (Not at the centre gondola's end: that face carries the seed-packet board.)
  const rx = 1.5, rz = 3.85, rry = -Math.PI / 2;
  {
    const u = unit(rx, F, rz, rry);
    decor(u, 'snkd_gum_rack');
    for (let k = 0; k < 4; k++) {
      for (const sx of [-1, 1]) {
        if (k === 2 && sx > 0) continue; // a gap where one sold
        put(u, 'snk_gumberoo', sx * 128 + r.range(-6, 6), 140 + k * 290 - 30, 40, r.range(-0.05, 0.05), -0.42 + r.range(-0.04, 0.04));
      }
    }
    cols.box(rx, F + 0.75, rz, 0.19, 0.75, 0.28);
  }
  {
    const u = unit(rx + 0.02, F, rz + 0.62, rry + 0.35);
    decor(u, 'snkd_brumes_case');
    for (let row = 0; row < 4; row++) for (let col = 0; col < 3; col++) {
      if ((row === 0 && col === 0) || (row === 1 && col === 2)) continue;
      put(u, 'snk_brumes', (col - 1) * 67.5, 3, (row - 1.5) * 67.5, r.range(0, Math.PI * 2));
    }
    cols.box(u.position.x, F + 0.06, u.position.z, 0.16, 0.06, 0.16);
  }

  group.add(stock.build(group));
  c.pending.push(snackTexReady()); // the store opens once the snack atlas has arrived (no black packets)
  Promise.all([...c.pending]).then(() => stock.seal()).catch(() => stock.seal());

  // every product a pickup with its price, as the shelves' are
  for (const { obj, itemId } of picks) {
    const it = ITEMS[itemId];
    obj.userData.itemId = itemId;
    registerInteractable(obj, {
      kind: 'pickup',
      label: () => (it.price > 0 ? `${it.name}  $${it.price}` : it.name),
      use: (ctx) => ctx.game?.placeAction?.('pickup', { ...ctx, itemId, object: obj }),
      reach: 2.4,
    });
  }
}
