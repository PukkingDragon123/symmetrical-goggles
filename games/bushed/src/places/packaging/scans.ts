// Photoscanned goods (public/assets/models/store_scans/*.glb, made by tools/scans_blender.py from Poly Haven and
// Sketchfab CC-BY scans, credited in CREDITS.md): onions, potatoes, carrots, garlic, the bannock loaf, raw beef,
// pork sausages, the canvas rucksack.
//
// Products stay synchronous: a builder calls scan(ms, id, x, y, z, ...) to leave a slot (a matrix in the product's
// frame); buildProduct() fills every copy's slots as soon as the glb is in (instantly once loaded) and exposes
// userData.ready, a promise that settles when the copy is complete (icons wait on it). Shelf instancing reads the
// slots too (scanSlots()).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Mesher } from '../kit';
import { envLit } from './mats';
import { crunchMaterial } from '../../gfx/crunch';

/** [x, y, z] metres of each scan as exported (three.js axes) */
export const SCAN_DIMS: Record<string, [number, number, number]> = {
  onion: [0.065, 0.078, 0.062], potato: [0.08, 0.091, 0.095], carrot: [0.19, 0.07, 0.186], garlic: [0.062, 0.061, 0.062],
  bread: [0.188, 0.08, 0.19], meat: [0.15, 0.083, 0.061], rucksack: [0.529, 0.6, 0.37], sausage: [0.13, 0.054, 0.056],
};

export interface ScanSlot { id: string; m: THREE.Matrix4 }

const loader = new GLTFLoader();
const pending = new Map<string, Promise<THREE.Object3D>>();
const loaded = new Map<string, THREE.Object3D>();
let collecting: ScanSlot[] | null = null;

/** load (once) a scan's scene: shared geometry and materials, store-probe reflections, shadows */
export function loadScan(id: string): Promise<THREE.Object3D> {
  let p = pending.get(id);
  if (!p) {
    p = loader.loadAsync(`assets/models/store_scans/${id}.glb`).then((g) => {
      const root = g.scene;
      root.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        m.castShadow = true; m.receiveShadow = true;
        const fix = (src: THREE.Material): THREE.Material => {
          // some scans ship unlit (KHR_materials_unlit): light them like everything else
          let mat = src as THREE.MeshStandardMaterial;
          if (!(mat as THREE.MeshStandardMaterial).isMeshStandardMaterial) {
            const b = src as THREE.MeshBasicMaterial;
            mat = new THREE.MeshStandardMaterial({ name: b.name, map: b.map, color: b.color, roughness: 0.85, metalness: 0, side: b.side });
          }
          if (!mat.metalnessMap) mat.metalness = Math.min(mat.metalness, 0.05);
          // texture crunch, filters only: the scans already carry 256-512 px for a 6-60 cm object
          crunchMaterial(mat);
          return envLit(mat, 0.6, 0.5);
        };
        m.material = Array.isArray(m.material) ? m.material.map(fix) : fix(m.material);
      });
      root.updateMatrixWorld(true);
      loaded.set(id, root);
      return root;
    });
    pending.set(id, p);
  }
  return p;
}

/** a scan slot at a transform in the builder's current frame (s = uniform scale) */
export function scan(ms: Mesher, id: string, x: number, y: number, z: number, ry = 0, rx = 0, rz = 0, s = 1): void {
  if (!collecting) return;
  const local = new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')), new THREE.Vector3(s, s, s));
  collecting.push({ id, m: ms.m.clone().multiply(local) });
  void loadScan(id);
}

/** run a builder while collecting its scan slots */
export function collectScans(f: () => void): ScanSlot[] {
  const prev = collecting;
  const list: ScanSlot[] = [];
  collecting = list;
  try { f(); } finally { collecting = prev; }
  return list;
}

/** put the scans into a product copy; returns a promise that settles when all are in */
export function attachScans(o: THREE.Object3D, slots: ScanSlot[]): Promise<void> {
  if (!slots.length) return Promise.resolve();
  const add = (slot: ScanSlot, src: THREE.Object3D) => {
    const c = src.clone(true);
    c.matrixAutoUpdate = false;
    c.matrix.copy(slot.m);
    c.name = `scan_${slot.id}`;
    o.add(c);
  };
  const waits: Promise<void>[] = [];
  for (const slot of slots) {
    const src = loaded.get(slot.id);
    if (src) add(slot, src);
    else waits.push(loadScan(slot.id).then((s) => add(slot, s)).catch(() => undefined));
  }
  return Promise.all(waits).then(() => undefined);
}

/** the box (product frame) the slots will fill, for sizes before the glbs arrive */
export function slotBounds(slots: ScanSlot[], box: THREE.Box3): THREE.Box3 {
  for (const s of slots) {
    const d = SCAN_DIMS[s.id];
    if (!d) continue;
    const b = new THREE.Box3(new THREE.Vector3(-d[0] / 2, 0, -d[2] / 2), new THREE.Vector3(d[0] / 2, d[1], d[2] / 2)).applyMatrix4(s.m);
    box.union(b);
  }
  return box;
}
