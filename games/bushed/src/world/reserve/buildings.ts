// r12-buildings: the realistic building models (tools/blender/buildings/build.py -> public/assets/models/buildings).
// Each model is built from the same spec as the gable() call that places it (w/d/e/pitch/found/porch/openings), so
// the site keeps its colliders, door hinges and knock targets; gable(s, { ..., model: 'ranger' }) skips the faceted
// shell and drops the model in instead (kit.ts). Materials are swapped by name for the shared scan set (bmats.ts),
// the window glass for the painted room of the old kit (lit at night), the porch-light glass for a glowing lamp.
// Door leaves are their own nodes (origin on the hinge) and replace the kit's slab in T.door.
//
//   await preloadBuildings(['ranger', ...]);   // once, before the sites are built (installReserve)
//   const b = placeBuilding(s, 'ranger', x, z, ry, glassMat);   // the shell, in the site's base frame
//   doorLeaf('ranger', 0)                                      // a fresh clone of door 0's leaf (or null)
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { bldMat, bldLampMat } from './bmats';
import type { Site } from './kit';

const loaded = new Map<string, THREE.Object3D>();
const pending = new Map<string, Promise<void>>();

export const BUILDINGS = ['gate_booth', 'ranger', 'comfort', 'outhouse', 'home_marcel', 'home_lucien', 'home_hollis', 'home_gagnon', 'esko', 'motel'] as const;
export type BuildingName = (typeof BUILDINGS)[number];

/** load the models (failures leave the old faceted kit in place for that building) */
export function preloadBuildings(names: readonly string[] = BUILDINGS): Promise<void> {
  const loader = new GLTFLoader();
  return Promise.all(names.map((n) => {
    let p = pending.get(n);
    if (!p) {
      p = loader.loadAsync(`assets/models/buildings/${n}.glb`).then((gl) => { loaded.set(n, gl.scene); }).catch((e) => { console.warn('[buildings] no model', n, e); });
      pending.set(n, p);
    }
    return p;
  })).then(() => undefined);
}

export function hasBuilding(name: string): boolean { return loaded.has(name); }

/** swap the glb's named materials for the shared ones (glass: the given window material) */
function dress(o: THREE.Object3D, glass: THREE.Material | null): void {
  o.traverse((m) => {
    const mesh = m as THREE.Mesh;
    if (!mesh.isMesh) return;
    const swap = (mt: THREE.Material): THREE.Material => {
      if (mt.name === 'bld_glass') return mesh.name.startsWith('lamps') ? bldLampMat() : glass ?? bldMat('bld_glass')!;
      return bldMat(mt.name) ?? mt;
    };
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(swap) : swap(mesh.material);
    const isLamp = mesh.name.startsWith('lamps');
    mesh.castShadow = !isLamp;
    mesh.receiveShadow = true;
  });
}

/** the building's shell (and its porch lamps) in the site's base frame at (x, z) heading ry; doors are separate */
export function placeBuilding(s: Site, name: string, x: number, z: number, ry: number, glass: THREE.Material | null): THREE.Group | null {
  const src = loaded.get(name);
  if (!src) return null;
  const g = new THREE.Group();
  g.name = `bld_${name}`;
  for (const c of src.children) {
    if (c.name.startsWith('door_')) continue;
    g.add(c.clone(true));
  }
  dress(g, glass);
  g.userData.keepFar = true; // a building stays at any distance the site is drawn (its small parts do not)
  s.put(g, x, 0, z, ry);
  return g;
}

/** a fresh leaf for door i of a building (origin on the hinge, unrotated), or null */
export function doorLeaf(name: string, i: number, glass: THREE.Material | null = null): THREE.Object3D | null {
  const src = loaded.get(name)?.getObjectByName(`door_${i}`);
  if (!src) return null;
  const leaf = src.clone(true);
  leaf.position.set(0, 0, 0);
  leaf.rotation.set(0, 0, 0);
  const wrap = new THREE.Group();
  wrap.name = 'reserve_door';
  wrap.add(leaf);
  dress(wrap, glass);
  return wrap;
}
