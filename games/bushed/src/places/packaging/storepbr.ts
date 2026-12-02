// Photoreal surfaces for Pruneau's (round 7 art override): scanned Poly Haven PBR sets (albedo, OpenGL normal,
// AO/roughness/metal) replace the store's hand-made place textures on the store's own meshes, at real-world scale.
// The shared kit materials (also used by the cabin) are not touched: photorealStore(group) swaps materials on the
// store's meshes only. Also registers 'pbr_wool' and 'pbr_leather' for the products (the rolled sleeping bag).
//
//   photorealStore(store.group)     // once, after the store is built
import * as THREE from 'three';
import { loadTex } from '../../gfx/tex';
import { defineMat, placeMat } from '../kit';
import { envLit } from './mats';

interface Pbr { tex: string; size: number; color?: number; rough?: number; metal?: number; normal?: number; env?: number; flatRough?: boolean }

/** kit material -> scanned set (size = metres the texture covers) */
const SWAP: Record<string, Pbr> = {
  floor: { tex: 'wood_floor_worn', size: 2.0, normal: 1.0, env: 0.35 },
  board_warm: { tex: 'stained_pine', size: 0.9, env: 0.4 },
  board_dark: { tex: 'wood_cabinet_worn_long', size: 1.0, color: 0x8a7a6c, env: 0.3 },
  board_grey: { tex: 'wood_planks_grey', size: 1.5 },
  planks_grey: { tex: 'wood_planks_grey', size: 1.5 },
  trim_cream: { tex: 'white_planks_clean', size: 1.8, color: 0xefe2c4, env: 0.25 },
  boards_green: { tex: 'white_planks_clean', size: 1.8, color: 0x56705a, env: 0.25 },
  siding_red: { tex: 'weathered_brown_planks', size: 1.8 },
  corrugated: { tex: 'worn_corrugated_iron', size: 1.8, metal: 1, env: 0.6 },
  iron: { tex: 'rusty_metal_02', size: 0.6, color: 0x9a948c, env: 0.5 },
};

const made = new Map<string, THREE.MeshStandardMaterial>();

function pbrMat(name: string, p: Pbr, side: THREE.Side = THREE.FrontSide): THREE.MeshStandardMaterial {
  const key = `${name}:${side}`;
  let m = made.get(key);
  if (m) return m;
  const T = (suf: string, srgb: boolean) => {
    const t = loadTex(`store_pbr/${p.tex}_${suf}.jpg`, { repeat: true, srgb, nearest: false, aniso: 8 }).clone();
    t.repeat.set(1 / p.size, 1 / p.size);
    t.needsUpdate = true;
    return t;
  };
  const arm = T('arm', false);
  m = new THREE.MeshStandardMaterial({
    name: `pbr_${name}`, map: T('diff', true), normalMap: T('nor', false), aoMap: arm, roughnessMap: arm, metalnessMap: arm,
    roughness: p.rough ?? 1, metalness: p.metal ?? 1, color: p.color ?? 0xffffff, side,
  });
  if (p.flatRough) { m.roughnessMap = null; m.metalnessMap = null; m.roughness = p.rough ?? 0.95; m.metalness = 0; }
  m.normalScale.setScalar(p.normal ?? 1);
  m.aoMapIntensity = 0.8;
  envLit(m, 0.35, p.env ?? 0.3);
  made.set(key, m);
  return m;
}

let fabricDone = false;
/** product materials on scanned fabric and leather */
export function ensureFabricMats(): void {
  if (fabricDone) return;
  fabricDone = true;
  defineMat('pbr_wool', pbrMat('wool', { tex: 'poly_wool_herringbone', size: 0.12, color: 0xc8b49a, env: 0.05, flatRough: true, rough: 0.97, normal: 1.6 }));
  defineMat('pbr_wool_red', pbrMat('wool_red', { tex: 'poly_wool_herringbone', size: 0.12, color: 0x9a4a3c, env: 0.05, flatRough: true, rough: 0.97, normal: 1.6 }));
  defineMat('pbr_leather', pbrMat('leather', { tex: 'brown_leather', size: 0.35, env: 0.5 }));
}

/** swap the store's place materials for the scanned sets (meshes built by the Mesher are named after their material) */
export function photorealStore(root: THREE.Object3D): void {
  const kit = new Map<THREE.Material, string>();
  for (const k of Object.keys(SWAP)) { try { kit.set(placeMat(k), k); } catch { /* not defined */ } }
  root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    const next = mats.map((m) => {
      const k = kit.get(m);
      return k ? pbrMat(k, SWAP[k], m.side) : m;
    });
    if (next.some((m, i) => m !== mats[i])) mesh.material = Array.isArray(mesh.material) ? next : next[0];
  });
}
