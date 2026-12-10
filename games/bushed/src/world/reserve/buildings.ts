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
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { bldMat, bldLampMat } from './bmats';
import type { Site } from './kit';

const loaded = new Map<string, THREE.Object3D>();
const pending = new Map<string, Promise<void>>();
/** ?bld=0 keeps the old faceted kit (for comparisons) */
const ON = typeof location === 'undefined' || !/[?&]bld=0(&|$)/.test(location.search);

/** a collider of a model in its own frame (porch deck, treads, posts, stoops): centre, half sizes, heading */
export interface BuildingCol { c: [number, number, number]; h: [number, number, number]; ry: number }
interface BuildingMeta { cols: BuildingCol[]; doors: { x: number; y: number; z: number; ry: number; w: number; h: number }[]; R: number; F: number; E: number }
const metas = new Map<string, BuildingMeta>();

export const BUILDINGS = ['gate_booth', 'ranger', 'comfort', 'outhouse', 'home_marcel', 'home_lucien', 'home_hollis', 'home_gagnon', 'esko', 'motel', 'tower', 'ruins', 'trailer'] as const;
export type BuildingName = (typeof BUILDINGS)[number];
/** Main Street (src/places/town): the false-front shops, the houses, the church (tools/blender/buildings/town.py) */
export const TOWN_BUILDINGS = ['town_diner', 'town_hardware', 'town_post', 'town_hotel', 'town_bait', 'town_general', 'town_kiosk', 'town_house_w', 'town_house_e1', 'town_house_e2', 'town_church', 'town_canopy'] as const;

/** load the models (failures leave the old faceted kit in place for that building) */
export function preloadBuildings(names: readonly string[] = BUILDINGS): Promise<void> {
  if (!ON) return Promise.resolve();
  const loader = new GLTFLoader();
  return Promise.all(names.map((n) => {
    let p = pending.get(n);
    if (!p) {
      p = loader.loadAsync(`assets/models/buildings/${n}.glb`).then((gl) => {
        let meta: BuildingMeta = { cols: [], doors: [], R: 0, F: 0, E: 0 };
        gl.scene.traverse((o) => { if (typeof o.userData.bld === 'string') meta = JSON.parse(o.userData.bld) as BuildingMeta; });
        metas.set(n, meta);
        loaded.set(n, gl.scene);
      }).catch((e) => { console.warn('[buildings] no model', n, e); });
      pending.set(n, p);
    }
    return p;
  })).then(() => undefined);
}

export function hasBuilding(name: string): boolean { return loaded.has(name); }
/** the model's extra colliders (its own frame) */
export function buildingCols(name: string): BuildingCol[] { return metas.get(name)?.cols ?? []; }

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

/** a fresh copy of the building's shell (and its porch lamps; doors are separate), dressed, at the origin */
export function buildingObject(name: string, glass: THREE.Material | null): THREE.Group | null {
  const src = loaded.get(name);
  if (!src) return null;
  const g = new THREE.Group();
  g.name = `bld_${name}`;
  for (const c of src.children) {
    if (c.name.startsWith('door_')) continue;
    g.add(c.clone(true));
  }
  dress(g, glass);
  return g;
}

/** one named part of a model (a node of the glb: a ruin's wall, a footing), dressed, at the origin */
export function buildingPart(name: string, node: string, glass: THREE.Material | null = null): THREE.Object3D | null {
  const src = loaded.get(name)?.getObjectByName(node);
  if (!src) return null;
  const o = src.clone(true);
  o.position.set(0, 0, 0);
  o.rotation.set(0, 0, 0);
  const wrap = new THREE.Group();
  wrap.name = `bld_${name}_${node}`;
  wrap.add(o);
  dress(wrap, glass);
  return wrap;
}

/** the building's shell (and its porch lamps) in the site's base frame at (x, z) heading ry; doors are separate */
export function placeBuilding(s: Site, name: string, x: number, z: number, ry: number, glass: THREE.Material | null, y = 0): THREE.Group | null {
  const g = buildingObject(name, glass);
  if (!g) return null;
  g.userData.keepFar = true; // a building stays at any distance the site is drawn (its small parts do not)
  s.put(g, x, y, z, ry);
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

/** many placed buildings (in world space, no parent) as one mesh per material: a street of models draws in ~20 calls */
export function mergeByMaterial(objs: THREE.Object3D[], name: string): THREE.Group {
  const out = new THREE.Group();
  out.name = name;
  const by = new Map<THREE.Material, THREE.BufferGeometry[]>();
  for (const o of objs) {
    o.updateMatrixWorld(true);
    o.traverse((m) => {
      const mesh = m as THREE.Mesh;
      if (!mesh.isMesh || Array.isArray(mesh.material)) return;
      let list = by.get(mesh.material);
      if (!list) by.set(mesh.material, (list = []));
      list.push(mesh.geometry.clone().applyMatrix4(mesh.matrixWorld));
    });
  }
  for (const [mat, geos] of by) {
    const g = geos.length === 1 ? geos[0] : mergeGeometries(geos, false);
    if (!g) { console.warn('[buildings] could not merge', mat.name); continue; }
    const mesh = new THREE.Mesh(g, mat);
    mesh.name = `${name}_${mat.name}`;
    mesh.castShadow = mat !== bldLampMat();
    mesh.receiveShadow = true;
    out.add(mesh);
  }
  return out;
}
