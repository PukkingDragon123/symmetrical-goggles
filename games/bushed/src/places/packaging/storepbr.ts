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
import { crunchTexture } from '../../gfx/crunch';

/** texels across each shipped store_pbr image (they are pre-sized to about 256 per metre) */
const PX: Record<string, number> = {
  wood_floor_worn: 512, stained_pine: 256, wood_cabinet_worn_long: 256, white_planks_clean: 512, wood_planks_grey: 384, weathered_brown_planks: 512,
  worn_corrugated_iron: 512, poly_wool_herringbone: 128, brown_leather: 128, rusty_metal_02: 256, rusty_painted_metal: 256, plywood: 256, blue_metal_plate: 256,
};

interface Pbr { tex: string; size: number; color?: number; rough?: number; metal?: number; normal?: number; env?: number; flatRough?: boolean }

/** kit material -> scanned set (size = metres the texture covers) */
const SWAP: Record<string, Pbr> = {
  floor: { tex: 'wood_floor_worn', size: 2.0, normal: 1.0, env: 0.35 },
  board_warm: { tex: 'stained_pine', size: 1.0, env: 0.4 }, // r9: 1.0/2.0 m lands crunch on 64 px/m
  board_dark: { tex: 'wood_cabinet_worn_long', size: 1.0, color: 0x8a7a6c, env: 0.3 },
  board_grey: { tex: 'wood_planks_grey', size: 1.5 },
  planks_grey: { tex: 'wood_planks_grey', size: 1.5 },
  trim_cream: { tex: 'white_planks_clean', size: 2.0, color: 0xefe2c4, env: 0.25 },
  boards_green: { tex: 'white_planks_clean', size: 2.0, color: 0x56705a, env: 0.25 },
  siding_red: { tex: 'weathered_brown_planks', size: 2.0 },
  corrugated: { tex: 'worn_corrugated_iron', size: 2.0, metal: 1, env: 0.6 },
  iron: { tex: 'rusty_metal_02', size: 0.6, color: 0x9a948c, env: 0.5 },
  rusty_red: { tex: 'rusty_painted_metal', size: 1.2, env: 0.5 },
};

const made = new Map<string, THREE.MeshStandardMaterial>();

function pbrMat(name: string, p: Pbr, side: THREE.Side = THREE.FrontSide): THREE.MeshStandardMaterial {
  const key = `${name}:${side}`;
  let m = made.get(key);
  if (m) return m;
  const T = (suf: string, srgb: boolean) => {
    const t = loadTex(`store_pbr/${p.tex}_${suf}.jpg`, { repeat: true, srgb, aniso: 8 }).clone();
    t.repeat.set(1 / p.size, 1 / p.size);
    return crunchTexture(t, (PX[p.tex] ?? 256) / p.size);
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

/** pegboard: brown hardboard (plywood grain flattened, satin) */
export function hardboardMat(): THREE.MeshStandardMaterial {
  return pbrMat('hardboard', { tex: 'plywood', size: 1.2, color: 0x7a5a40, normal: 0.25, env: 0.3, flatRough: true, rough: 0.62 });
}

let detailN: THREE.Texture | null = null;
/** flat painted / plastic props (store/inst.ts colorMat): a scanned micro-surface (scratches, dents, orange peel)
 *  and the store probe, so a plain colour reads as a real painted or moulded surface */
export function detailFlat(m: THREE.MeshStandardMaterial): THREE.MeshStandardMaterial {
  if (!detailN) {
    detailN = crunchTexture(loadTex('store_pbr/blue_metal_plate_nor.jpg', { repeat: true, srgb: false, aniso: 8 }).clone());
    detailN.repeat.set(2, 2);
  }
  m.normalMap = detailN;
  m.normalScale.set(0.35, 0.35);
  return envLit(m, 0.4, 0.6);
}

let fabricDone = false;
/** product materials on scanned fabric and leather */
export function ensureFabricMats(): void {
  if (fabricDone) return;
  fabricDone = true;
  defineMat('pbr_wool', pbrMat('wool', { tex: 'poly_wool_herringbone', size: 0.12, color: 0xc8b49a, env: 0.05, flatRough: true, rough: 0.97, normal: 1.6 }));
  defineMat('pbr_wool_red', pbrMat('wool_red', { tex: 'poly_wool_herringbone', size: 0.12, color: 0xc06450, env: 0.05, flatRough: true, rough: 0.97, normal: 1.6 }));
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
