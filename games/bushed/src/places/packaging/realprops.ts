// Realistic re-exports of the Poly Haven props the store uses (round 7 photoreal pass): the original CC0 models
// with their scanned PBR textures (256-512 px, texel-crisp), decimated to realistic low poly (500-4k tris) by
// tools/scans_blender.py (tools/real_props.json) into public/assets/models/real/<id>_real.glb. Same scale, origin
// and facing as the shared pixel-converted props (src/places/props.ts), which stay untouched for the cabin and
// everyone else; only the store switches, through prop() below.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { loadProp, PROP_META, type PropId } from '../props';
import { envLit } from './mats';
import { crunchMaterial } from '../../gfx/crunch';

export const REAL_PROPS = new Set(['Lantern_01', 'pot_enamel_01', 'medical_box', 'garden_gloves_01', 'brass_pan_01', 'fish_knife', 'vintage_flashlight',
  'wooden_axe', 'wooden_axe_02', 'hatchet', 'handsaw_wood', 'sledgehammer_01', 'wall_clock', 'CheeseBox_01', 'metal_jerrycan', 'Barrel_01',
  'Rockingchair_01', 'wooden_crate_01', 'wooden_crate_02', 'wooden_stool_01']);

const loader = new GLTFLoader();
const cache = new Map<string, Promise<THREE.Object3D>>();

/** a realistic prop (cached; every call returns a clone sharing geometry and materials), else the shared one */
export function loadRealProp(id: string): Promise<THREE.Object3D> {
  if (!REAL_PROPS.has(id)) return loadProp(id as PropId);
  let p = cache.get(id);
  if (!p) {
    p = loader.loadAsync(`assets/models/real/${id}_real.glb`).then((g) => {
      const root = g.scene;
      root.name = id;
      root.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        const fix = (mat: THREE.Material) => {
          const s = mat as THREE.MeshStandardMaterial;
          if (!s.isMeshStandardMaterial) return mat;
          // glass (the lantern's chimney, the clock face): plain alpha glass, not transmission, which re-renders the
          // whole opaque scene into a second target every frame the glass is on screen (+250 draw calls at the door)
          const ph = s as THREE.MeshPhysicalMaterial;
          if (ph.isMeshPhysicalMaterial && ph.transmission > 0) {
            ph.opacity = Math.min(ph.opacity, 0.12 + 0.3 * (1 - ph.transmission));
            ph.transmission = 0;
            ph.transparent = true;
            ph.depthWrite = false;
          }
          crunchMaterial(s); // texture crunch, filters only (the re-exports ship 256-512 px)
          return envLit(s, 0.5, s.transparent ? 1.4 : 0.7);
        };
        m.material = Array.isArray(m.material) ? m.material.map(fix) : fix(m.material);
        const transp = (Array.isArray(m.material) ? m.material : [m.material]).some((x) => x.transparent);
        m.castShadow = !transp;
        m.receiveShadow = true;
        if (transp) m.renderOrder = 1;
      });
      root.userData.propId = id;
      root.userData.meta = PROP_META[id as PropId];
      return root;
    }).catch(() => loadProp(id as PropId));
    cache.set(id, p);
  }
  return p.then((o) => {
    const c = o.clone(true);
    c.userData = { ...o.userData };
    return c;
  });
}

/** store/inst.ts prop() with the realistic versions: load a prop and place it (local coords); null if missing */
export async function prop(parent: THREE.Object3D, id: string, x: number, y: number, z: number, ry = 0, s = 1): Promise<THREE.Object3D | null> {
  try {
    const o = await loadRealProp(id);
    o.position.set(x, y, z);
    o.rotation.y = ry;
    o.scale.setScalar(s);
    parent.add(o);
    return o;
  } catch {
    return null;
  }
}
