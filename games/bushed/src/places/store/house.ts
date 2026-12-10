// r12-shop: Pruneau's general store is the front rooms of the Pruneau house, the way rural Quebec and northern Ontario
// general stores were (a magasin général on the ground floor of the family's house: the shop in the old parlours, the
// kitchen behind, the bedrooms upstairs). The house is a Blender model (tools/blender/store/house.py ->
// public/assets/models/store/house.glb: lapped clapboard, trim, a fieldstone foundation, standing-seam tin roofs,
// gutters, chimneys, the gallery, double-hung windows, the shop's and the kitchen's finishes and the upstairs rooms
// seen through the glass, on Poly Haven CC0 scans and real 1905-1915 Cooper Hewitt CC0 wallpapers). This file loads
// it, gives it its colliders, hangs its doors and furnishes the kitchen ell and the yard with real models (Poly Haven
// CC0, Sketchfab CC-BY: CREDITS.md).
//
// Store-local frame (store.ts): the shop front faces +Z, origin at the main footprint's centre on the ground.
import * as THREE from 'three';
import { Cols, Mesher, V, boxAt, tube, lathe, anchor } from '../kit';
import { storeModel, model } from './models';
import { glassMaterial } from '../fixtures';
import { posterAt } from '../posters';
import { hingedDoor } from '../../game/interact';
import type { DressStore } from './dress_ext';

const T35 = Math.tan((35 * Math.PI) / 180);
/** the house's plan (house.py's numbers) */
export const HOUSE = {
  W: 8.0, D: 11.0, T: 0.16, FLOOR: 0.42, CEIL: 3.52,
  EAVE: 6.55, HEEL: 0.24, OH: 0.3, RK: 0.3,
  /** the gallery: deck, posts, beam */
  DECK: 0.4, POSTS: [-4.08, -1.3, 1.3, 4.08], POST_Z: 5.5 + 2.5 - 0.12, BEAM0: 0.42 + 2.62, BEAM1: 0.42 + 2.78, PR_EDGE: 8.38,
  /** the kitchen ell behind */
  ELL: { x0: -0.9, x1: 3.7, z0: -5.5, z1: -10.3, eave: 3.3, ceil: 0.42 + 2.45, doorZ: -7.0, doorW: 0.9, doorH: 2.05 },
  /** the name board on the front wall (sg_store is laid in it) */
  BOARD: { w: 3.5, y: 4.52 },
};
const { W, D, T, FLOOR, EAVE, HEEL, OH, RK, ELL } = HOUSE;
const roofTop = (x: number): number => EAVE + HEEL + (W / 2 - Math.abs(x)) * T35;
const ECX = (ELL.x0 + ELL.x1) / 2, EHW = (ELL.x1 - ELL.x0) / 2;
const ellTop = (x: number): number => ELL.eave + 0.2 + (EHW - Math.abs(x - ECX)) * T35;
export const porchTop = (z: number): number => HOUSE.BEAM1 + 0.15 + (HOUSE.POST_Z - z) * 0.25;

export interface HouseParts {
  root: THREE.Object3D | null;
  /** the shop door's leaf (origin at its hinge, leaf along +x), the storm door's (leaf along +z), the mailbox */
  door?: THREE.Object3D; storm?: THREE.Object3D; mailbox?: THREE.Object3D;
  /** the upstairs rooms' materials (they glow at night) */
  up: THREE.MeshStandardMaterial[];
}

/** load the house: the panes get the store's glass, the upstairs its own (emissive) copies of its materials */
export async function loadHouse(): Promise<HouseParts> {
  const root = await storeModel('house').catch((e) => { console.warn('store house', e); return null; });
  const out: HouseParts = { root, up: [] };
  if (!root) return out;
  root.name = 'store_house';
  const glass = glassMaterial('store');
  const take = (n: string): THREE.Object3D | undefined => { const o = root.getObjectByName(n); o?.removeFromParent(); return o ?? undefined; };
  out.door = take('house_door'); out.storm = take('house_storm'); out.mailbox = take('house_mailbox');
  const upMat = new Map<THREE.Material, THREE.MeshStandardMaterial>();
  const fix = (o: THREE.Object3D, up: boolean): void => o.traverse((c) => {
    const m = c as THREE.Mesh;
    if (!m.isMesh) return;
    const swap = (x: THREE.Material): THREE.Material => {
      if (/^glass/i.test(x.name)) { m.castShadow = false; m.renderOrder = 2; return glass; }
      if (!up) return x;
      let u = upMat.get(x);
      if (!u) {
        u = (x as THREE.MeshStandardMaterial).clone();
        u.emissive = new THREE.Color(1.0, 0.78, 0.52);
        u.emissiveMap = u.map;
        u.emissiveIntensity = 0;
        upMat.set(x, u);
        out.up.push(u);
      }
      return u;
    };
    m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material);
    m.receiveShadow = true;
  });
  for (const c of [...root.children]) fix(c, c.name.startsWith('house_up'));
  for (const o of [out.door, out.storm, out.mailbox]) if (o) fix(o, false);
  // the interior finishes and the upstairs cast nothing (the shell does): fewer casters in the lamp's cube map
  for (const n of ['house_int', 'house_up', 'house_glass']) root.getObjectByName(n)?.traverse((c) => { c.castShadow = false; });
  return out;
}

/** the house's colliders: walls to the eaves (door gaps open), floors, roofs, the gallery and the kitchen ell */
export function houseColliders(cols: Cols, door: { c: number; w: number; y1: number }, pass: { x: number; w: number }): void {
  const hy = EAVE / 2;
  // front wall either side of the door and over it, the side walls
  const da = door.c - door.w / 2, db = door.c + door.w / 2;
  cols.box((-W / 2 + da) / 2, hy, D / 2 - T / 2, (da + W / 2) / 2, hy, T / 2);
  cols.box((W / 2 + db) / 2, hy, D / 2 - T / 2, (W / 2 - db) / 2, hy, T / 2);
  cols.box(door.c, (door.y1 + EAVE) / 2, D / 2 - T / 2, door.w / 2, (EAVE - door.y1) / 2, T / 2);
  cols.box(-W / 2 + T / 2, hy, 0, T / 2, hy, D / 2);
  cols.box(W / 2 - T / 2, hy, 0, T / 2, hy, D / 2);
  // back wall round the pass door into the kitchen
  const pa = pass.x - pass.w / 2, pb = pass.x + pass.w / 2;
  cols.box((pb + W / 2) / 2, hy, -D / 2 + T / 2, (W / 2 - pb) / 2, hy, T / 2);
  cols.box((pa - W / 2) / 2, hy, -D / 2 + T / 2, (pa + W / 2) / 2, hy, T / 2);
  cols.box(pass.x, (FLOOR + 2.1 + EAVE) / 2, -D / 2 + T / 2, pass.w / 2, (EAVE - FLOOR - 2.1) / 2, T / 2);
  // the gables and the roof slopes
  for (const zs of [1, -1]) {
    const z = zs * (D / 2 - T / 2), pts: number[] = [];
    for (const [x, y] of [[-W / 2, EAVE], [W / 2, EAVE], [0, roofTop(0) - 0.3]] as [number, number][]) pts.push(x, y, z - T / 2, x, y, z + T / 2);
    cols.hull(pts);
  }
  for (const s of [-1, 1]) {
    const pts: number[] = [];
    for (const [x, y] of [[0, roofTop(0) + 0.04], [s * (W / 2 + OH), roofTop(W / 2 + OH) + 0.04]] as [number, number][]) for (const z of [-D / 2 - RK, D / 2 + RK]) pts.push(x, y, z, x, y - 0.2, z);
    cols.hull(pts);
  }
  cols.box(0, FLOOR / 2, 0, W / 2, FLOOR / 2, D / 2);
  // ---- the kitchen ell: walls (the side door's gap), floor, roof
  const ezc = (ELL.z0 + ELL.z1) / 2, ehz = (ELL.z0 - ELL.z1) / 2, eh = ELL.eave / 2;
  cols.box(ELL.x0 + T / 2, eh, ezc, T / 2, eh, ehz);
  const d0 = ELL.doorZ - ELL.doorW / 2, d1 = ELL.doorZ + ELL.doorW / 2;
  cols.box(ELL.x1 - T / 2, eh, (ELL.z1 + d0) / 2, T / 2, eh, (d0 - ELL.z1) / 2);
  cols.box(ELL.x1 - T / 2, eh, (d1 + ELL.z0) / 2, T / 2, eh, (ELL.z0 - d1) / 2);
  cols.box(ELL.x1 - T / 2, (FLOOR + ELL.doorH + ELL.eave) / 2, ELL.doorZ, T / 2, (ELL.eave - FLOOR - ELL.doorH) / 2, ELL.doorW / 2);
  cols.box(ECX, eh, ELL.z1 + T / 2, EHW, eh, T / 2);
  cols.box(ECX, FLOOR / 2, ezc, EHW, FLOOR / 2, ehz);
  for (const s of [-1, 1]) {
    const pts: number[] = [];
    for (const [x, y] of [[ECX, ellTop(ECX) + 0.04], [ECX + s * (EHW + 0.3), ellTop(ELL.x1 + 0.3) + 0.04]] as [number, number][]) for (const z of [ELL.z1 - 0.25, ELL.z0]) pts.push(x, y, z, x, y - 0.2, z);
    cols.hull(pts);
  }
  // the kitchen's fixed furniture: base cabinets and the sink along the back wall
  cols.box(1.57, (FLOOR + 0.9) / 2 + 0.0, ELL.z1 + T + 0.3, 1.37, (0.9 + FLOOR) / 2, 0.3);
  // the side door's stoop and steps, the ell's chimney
  cols.box(ELL.x1 + 0.575, FLOOR / 2 - 0.01, ELL.doorZ, 0.575, FLOOR / 2 - 0.01, 0.75);
  cols.box(ELL.x1 + 1.29, 0.135, ELL.doorZ, 0.14, 0.135, 0.6);
  cols.box(ELL.x1 + 1.57, 0.07, ELL.doorZ, 0.14, 0.07, 0.6);
  cols.box(2.92, 2.9, ELL.z1 - 0.225, 0.3, 2.9, 0.22);
  // ---- the gallery: deck, steps, posts, railings (the steps' bay open), the roof
  const x0 = -W / 2 - 0.2, x1 = W / 2 + 0.2, z0 = D / 2, z1 = D / 2 + 2.5, deck = HOUSE.DECK;
  cols.box(0, deck / 2, (z0 + z1) / 2, (x1 - x0) / 2, deck / 2, (z1 - z0) / 2);
  for (let i = 0; i < 2; i++) {
    const y = deck - 0.14 * (i + 1), z = z1 + 0.15 + i * 0.28;
    cols.box(0, y / 2, z, 1.1, y / 2 + 0.02, 0.15);
  }
  const P = HOUSE.POSTS, pz = HOUSE.POST_Z, ry = deck + 0.45;
  for (const x of P) cols.box(x, (deck + HOUSE.BEAM0) / 2, pz, 0.07, (HOUSE.BEAM0 - deck) / 2, 0.07);
  for (const [a, b] of [[P[0], P[1]], [P[2], P[3]]]) cols.box((a + b) / 2, ry, pz, (b - a) / 2, 0.45, 0.045);
  for (const x of [P[0], P[3]]) cols.box(x, ry, (z0 + pz) / 2, 0.045, 0.45, (pz - z0) / 2);
  {
    const pts: number[] = [];
    for (const x of [x0 - 0.15, x1 + 0.15]) for (const z of [z0, HOUSE.PR_EDGE]) pts.push(x, porchTop(z) + 0.03, z, x, porchTop(z) - 0.2, z);
    cols.hull(pts);
  }
}

/** the shop door's leaf from the house (null: store.ts builds its own) */
export function houseDoorLeaf(p: HouseParts): THREE.Object3D | null {
  if (!p.door) return null;
  p.door.position.set(0, 0, 0);
  return p.door;
}

/** the side door: an aluminium storm door on the stoop (the kitchen's own door stands open behind it) */
export function stormDoor(c: DressStore, p: HouseParts): void {
  if (!p.storm) return;
  const { group, anchors, updaters } = c;
  const pivot = new THREE.Group();
  pivot.name = 'storm_door';
  pivot.position.set(ELL.x1 + 0.043, FLOOR + 0.012, ELL.doorZ - ELL.doorW / 2);
  p.storm.position.set(0, 0, 0);
  pivot.add(p.storm);
  group.add(pivot);
  const ctl = hingedDoor(pivot, {
    openAngle: 1.45,
    onSound: (open) => (group.userData.game as { sound?: (id: string, p?: THREE.Vector3, v?: number) => void } | undefined)?.sound?.(open ? 'door_creak_open' : 'door_creak_close', pivot.getWorldPosition(new THREE.Vector3()), 0.6),
  });
  updaters.push((dt) => ctl.update(dt));
  anchors.side_door = anchor(group, 'side_door', ELL.x1 + 0.9, FLOOR, ELL.doorZ, -Math.PI / 2);
  anchors.side_door.userData.interactable = ctl;
}

/** the kitchen ell's furniture and things, the snack rack on the counter, the yard; returns the kitchen's lamp */
export function dressHouse(c: DressStore, p: HouseParts): { light: THREE.PointLight; base: number }[] {
  const { ms, dms, cols, group, anchors, pending, ground } = c;
  const F = FLOOR, kz1 = ELL.z1 + T;
  const lamps: { light: THREE.PointLight; base: number }[] = [];
  // ================================================================== the kitchen
  // the back wall: fridge in the corner, the cabinets and sink (house.glb), the electric range; a kettle and a pot on it
  pending.push(model(group, 'old_fridge', -0.3, F, kz1 + 0.42, 0));
  cols.box(-0.3, F + 0.8, kz1 + 0.42, 0.4, 0.8, 0.4);
  pending.push(model(group, 'electric_stove', 3.2, F, kz1 + 0.33, 0));
  cols.box(3.2, F + 0.43, kz1 + 0.33, 0.26, 0.43, 0.33);
  pending.push(model(group, 'vintage_electric_kettle', 3.1, F + 0.86, kz1 + 0.24, 0.5, { loose: 1.2, label: 'kettle' }));
  pending.push(model(group, 'pot_enamel_01', 3.3, F + 0.86, kz1 + 0.46, -0.3, { loose: 1.0, label: 'enamel pot' }));
  pending.push(model(group, 'wooden_cutting_board', 2.35, F + 0.9, kz1 + 0.3, 0.15, { loose: 0.8, label: 'cutting board', cast: false }));
  // the table in the middle and three chairs round it (chairs: loose), the hutch on the wall by the shop door
  pending.push(model(group, 'painted_wooden_table', 1.0, F, -7.7, Math.PI / 2, { s: 0.78 }));
  cols.box(1.0, F + 0.37, -7.7, 0.45, 0.37, 0.94);
  for (const [x, z, a] of [[1.75, -7.25, -Math.PI / 2 + 0.2], [1.82, -8.15, -Math.PI / 2 - 0.12], [0.25, -7.9, Math.PI / 2 + 0.15]] as [number, number, number][]) {
    pending.push(model(group, 'painted_wooden_chair_02', x, F, z, a, { loose: 4.5, label: 'kitchen chair' }));
  }
  pending.push(model(group, 'painted_wooden_cabinet', 0.75, F, ELL.z0 - 0.33, Math.PI));
  cols.box(0.75, F + 0.6, ELL.z0 - 0.33, 0.6, 0.6, 0.31);
  pending.push(model(group, 'mantel_clock_01', 0.55, F + 1.182, ELL.z0 - 0.3, Math.PI, { cast: false }));
  pending.push(model(group, 'potted_plant_02', 1.05, F + 1.182, ELL.z0 - 0.3, 0.6, { s: 0.42, cast: false }));
  // the sitting corner: an armchair, a side table, a big plant under the window
  pending.push(model(group, 'ArmChair_01', -0.25, F, -6.45, (3 * Math.PI) / 4));
  cols.box(-0.25, F + 0.4, -6.45, 0.42, 0.4, 0.42, Math.PI / 4);
  pending.push(model(group, 'side_table_01', -0.42, F, -7.3, Math.PI / 2));
  pending.push(model(group, 'potted_plant_01', -0.4, F, -8.95, 0.4, { s: 0.85 }));
  // boots on a rubber tray under the coats (the peg rail and the coats are the house's)
  boxAt(ms, 'iron', ELL.x1 - T - 0.24, F + 0.008, -8.15, 0.4, 0.016, 0.8);
  pending.push(model(group, 'rubber_boots', ELL.x1 - T - 0.26, F + 0.016, -8.15, -Math.PI / 2 + 0.1, { cast: false }));
  // the calendar by the shop door (a real postcard, public domain: posters.ts), a broom
  posterAt(dms, 'kettle_cal', 3.1, F + 1.55, ELL.z0 - 0.003, Math.PI, { w: 0.27, curl: 0.25, corner: 'br', wave: 0.25, pins: 'none' }, 0.015);
  boxAt(dms, 'galv', 3.1, F + 1.55 + 0.205, ELL.z0 - 0.008, 0.006, 0.006, 0.014);
  // the ceiling light: a schoolhouse globe
  {
    const x = 1.2, z = -7.7, y = ELL.ceil;
    tube(ms, 'galv', [V(x, y, z), V(x, y - 0.12, z)], 0.012, 6);
    ms.pushT(x, y - 0.12, z);
    lathe(ms, 'enamel', [[0.0001, -0.26], [0.06, -0.255], [0.12, -0.22], [0.15, -0.16], [0.14, -0.08], [0.09, -0.02], [0.08, 0.0], [0.0001, 0.0]], 16);
    ms.pop();
    const l = new THREE.PointLight(0xffd29a, 0, 7, 1.6);
    l.position.set(x, y - 0.45, z);
    group.add(l);
    lamps.push({ light: l, base: 3.5 });
  }
  // ================================================================== the snack rack hung on the counter's front
  // (r12-shop: for the snacks: a wire rack under the counter's lip by the till, three shelves; anchors snack_rack,
  // snack_shelf_0..2 (top down; userData len / depth) and snack_slot_0..4 (userData w, d, h: a facing's room))
  {
    const x = 1.58, z = 1.55, len = 0.6, dep = 0.24;
    const levels = [F + 0.74, F + 0.48, F + 0.22];
    const rack = anchor(group, 'snack_rack', x, F, z, -Math.PI / 2);
    anchors.snack_rack = rack;
    for (const s of [-1, 1]) {
      tube(ms, 'galv', [V(x + dep / 2, F + 0.1, z + s * len / 2), V(x + dep / 2, F + 0.86, z + s * len / 2)], 0.006, 5);
      tube(ms, 'galv', [V(x - dep / 2, F + 0.1, z + s * len / 2), V(x - dep / 2, F + 0.84, z + s * len / 2)], 0.005, 5);
    }
    levels.forEach((y, i) => {
      boxAt(ms, 'galv', x, y - 0.008, z, dep, 0.012, len, 0, {}, 0, 0.1);
      tube(ms, 'galv', [V(x - dep / 2 - 0.005, y + 0.05, z - len / 2), V(x - dep / 2 - 0.005, y + 0.05, z + len / 2)], 0.004, 4);
      tube(ms, 'galv', [V(x + dep / 2, y + 0.18, z - len / 2), V(x + dep / 2, y + 0.18, z + len / 2)], 0.004, 4);
      const sh = anchor(rack, `snack_shelf_${i}`, 0, y - F, 0, 0);
      sh.userData = { len: len - 0.02, depth: dep - 0.02 };
      anchors[`snack_shelf_${i}`] = sh;
    });
    const slots: [number, number][] = [[0, -0.15], [0, 0.15], [1, -0.15], [1, 0.15], [2, 0]];
    slots.forEach(([si, sx], k) => {
      const a = anchor(rack, `snack_slot_${k}`, sx, levels[si] - F, 0, 0);
      a.userData = { w: 0.26, d: dep - 0.03, h: si === 2 ? 0.24 : 0.23 };
      anchors[`snack_slot_${k}`] = a;
    });
  }
  // ================================================================== the yard
  // two 100 lb propane cylinders chained to the ell's wall (a stretched Poly Haven LPG tank)
  for (const z of [-6.35, -6.85]) {
    const gy = ground(ELL.x0 - 0.32, z);
    pending.push(model(group, 'small_lpg_tank', ELL.x0 - 0.32, gy, z, 0.4 + z).then((o) => { o?.scale.set(0.95, 1.8, 0.95); }));
    cols.box(ELL.x0 - 0.32, gy + 0.6, z, 0.2, 0.6, 0.2);
  }
  tube(ms, 'galv', [V(ELL.x0 - 0.02, 1.0, -6.1), V(ELL.x0 - 0.42, 1.0, -6.35), V(ELL.x0 - 0.42, 1.0, -6.85), V(ELL.x0 - 0.02, 1.0, -7.1)], 0.005, 4);
  // the woodpile behind the kitchen (a scanned pile, three of them), the axe's chopping block
  for (const [x, z, a] of [[0.1, -11.45, 0.12], [-1.45, -11.2, -0.35], [1.75, -11.7, 0.42]] as [number, number, number][]) {
    pending.push(model(group, 'firewood_pile', x, ground(x, z) - 0.03, z, a));
    cols.box(x, ground(x, z) + 0.4, z, 0.9, 0.4, 1.0, a);
  }
  // the satellite dish on the left wall between the upstairs windows
  pending.push(model(group, 'sat_dish', -W / 2 - 0.03, 4.3, -2.5, 0, { rz: Math.PI / 2, cast: true }));
  // flower boxes under the ground floor's side windows (on iron brackets), a watering can
  for (const [x, z, y, s] of [[-W / 2 - 0.24, 2.15, F + 1.1 - 0.47, -1], [-W / 2 - 0.24, -4.5, F + 1.1 - 0.47, -1], [W / 2 + 0.24, -3.0, F + 1.3 - 0.47, 1]] as [number, number, number, number][]) {
    pending.push(model(group, 'planter_box_01', x, y, z, Math.PI / 2, { cast: true }));
    for (const dz of [-0.3, 0.3]) tube(ms, 'iron', [V(s * (W / 2 + 0.02), y - 0.25, z + dz), V(s * (W / 2 + 0.02), y, z + dz), V(x + s * 0.18, y, z + dz)], 0.008, 4);
  }
  pending.push(model(group, 'watering_can_metal_01', -W / 2 - 0.55, ground(-W / 2 - 0.55, 1.5), 1.5, 0.8, { loose: 1.5, label: 'watering can' }));
  // a potted plant by the shop door, a yard light on the ell
  pending.push(model(group, 'potted_plant_02', -0.85, HOUSE.DECK, D / 2 + 0.36, 0.3, { s: 0.8, loose: 9, label: 'potted plant' }));
  pending.push(model(group, 'security_light', ELL.x1 + 0.05, 2.75, ELL.z1 + 0.55, Math.PI / 2, { cast: false }));
  // the rural mailbox at the road
  if (p.mailbox) {
    const mx = 5.2, mz = 30.5;
    p.mailbox.position.set(mx, ground(mx, mz), mz);
    p.mailbox.rotation.y = 0.05;
    group.add(p.mailbox);
    cols.box(mx, ground(mx, mz) + 0.6, mz, 0.12, 0.6, 0.3);
  }
  return lamps;
}

/** the kitchen as an interior volume (mist, indoors) */
export const KITCHEN_BOX = { x0: ELL.x0 + T, x1: ELL.x1 - T, z0: ELL.z1 + T, z1: ELL.z0, y1: ELL.ceil };
export { roofTop, ellTop };
// (Mesher is re-exported for the store's sign over the gallery)
export type { Mesher };
