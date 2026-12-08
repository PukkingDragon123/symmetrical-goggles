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

/** r10-shop: sets shipped at full resolution in public/assets/textures/store_hd */
const HD = new Set(['wood_floor_worn', 'stained_pine', 'wood_cabinet_worn_long', 'fine_grained_wood', 'white_planks_clean', 'weathered_brown_planks',
  'worn_corrugated_iron', 'rusty_metal_02', 'rusty_painted_metal', 'wood_planks_grey', 'plywood', 'wood_peeling_paint_weathered', 'old_planks_02', 'distressed_painted_planks', 'rusty_metal_sheet',
  'chipped_concrete', 'poly_wool_herringbone',
  // round 2 (tools/blender/store/derive_tex.py): lime chinking, the wool plaid, hemp rope, white and blue enamel
  'chink_lime', 'blanket_plaid', 'rope_hemp', 'enamel_white', 'blue_metal_plate']);

interface Pbr { tex: string; size: number; color?: number; rough?: number; metal?: number; normal?: number; env?: number; flatRough?: boolean; /** r10-shop: the scan's grain runs along the image's v: turn it 90 degrees so it runs along the kit's u (board length) */ vGrain?: boolean }

/** kit material -> scanned set (size = metres the texture covers)
 *  r10-shop: full-resolution Poly Haven sets (store_hd/, 1024 px, the floor 2048) at real-world scale, no crunch:
 *  worn amber varnish on the fixtures, dark oiled wood for the trim, a matte finish throughout */
const SWAP: Record<string, Pbr> = {
  floor: { tex: 'wood_floor_worn', size: 2.0, normal: 1.0, env: 0.3 },
  board_warm: { tex: 'wood_cabinet_worn_long', size: 1.2, color: 0xe0cbb0, env: 0.3, vGrain: true },
  board_dark: { tex: 'fine_grained_wood', size: 1.0, color: 0xc4ae9a, env: 0.25, vGrain: true },
  board_grey: { tex: 'wood_planks_grey', size: 1.5, vGrain: true },
  planks_grey: { tex: 'wood_planks_grey', size: 1.5, vGrain: true },
  trim_cream: { tex: 'white_planks_clean', size: 2.0, color: 0xefe2c4, env: 0.2, vGrain: true },
  boards_green: { tex: 'distressed_painted_planks', size: 1.5, color: 0x9ab49a, env: 0.2, vGrain: true }, // old green paint, chipped to red primer
  galv: { tex: 'rusty_metal_sheet', size: 1.0, color: 0xd8d8d4, env: 0.45 },
  stone: { tex: 'chipped_concrete', size: 1.5, env: 0.2 },
  wool_grey: { tex: 'poly_wool_herringbone', size: 0.4, color: 0x5a6a58, env: 0.05, flatRough: true, rough: 0.97, normal: 1.2 }, // the display case's baize
  siding_red: { tex: 'weathered_brown_planks', size: 2.0 },
  corrugated: { tex: 'worn_corrugated_iron', size: 2.0, metal: 1, env: 0.5 },
  iron: { tex: 'rusty_metal_02', size: 0.6, color: 0x9a948c, env: 0.4 },
  rusty_red: { tex: 'rusty_painted_metal', size: 1.2, env: 0.4 },
  // r10-shop (round 2): the last pixel kit textures in the store, on scans
  chink: { tex: 'chink_lime', size: 0.8, env: 0.15, flatRough: true, rough: 0.95 },
  blanket: { tex: 'blanket_plaid', size: 0.45, env: 0.05, flatRough: true, rough: 0.97 },
  rope: { tex: 'rope_hemp', size: 0.06, env: 0.05, flatRough: true, rough: 0.95, normal: 1.4 },
  enamel: { tex: 'enamel_white', size: 0.5, env: 0.6 },
  enamel_blue: { tex: 'blue_metal_plate', size: 0.5, env: 0.6, rough: 0.6 },
};

const made = new Map<string, THREE.MeshStandardMaterial>();

function pbrMat(name: string, p: Pbr, side: THREE.Side = THREE.FrontSide): THREE.MeshStandardMaterial {
  const key = `${name}:${side}`;
  let m = made.get(key);
  if (m) return m;
  const T = (suf: string, srgb: boolean) => {
    // r10-shop: the full-resolution set when there is one (store_hd/), else the old 256-512 px scan
    const dir = HD.has(p.tex) ? 'store_hd' : 'store_pbr';
    const t = loadTex(`${dir}/${p.tex}_${suf}.jpg`, { repeat: true, srgb, aniso: 16 }).clone();
    t.repeat.set(1 / p.size, 1 / p.size);
    if (p.vGrain) t.rotation = Math.PI / 2; // r10-shop: grain along the board, not across it (the old look's grid)
    return crunchTexture(t, (HD.has(p.tex) ? 1024 * (p.tex === 'wood_floor_worn' && suf === 'diff' ? 2 : 1) : (PX[p.tex] ?? 256)) / p.size);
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
