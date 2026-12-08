// r10-tourist: the tourist centre's Blender-built GLBs (tools/blender/tourist/*.py -> public/assets/models/tourist/).
// Every model is a set of named top-level nodes; empties named spot_* mark where the game puts things.
// Glass comes out of Blender as a plain material named glass*: it becomes one shared, thin, clean glass here.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const loader = new GLTFLoader();
const cache = new Map<string, Promise<THREE.Group>>();

let glass: THREE.MeshStandardMaterial | null = null;
export function touristGlass(): THREE.MeshStandardMaterial {
  if (!glass) {
    glass = new THREE.MeshStandardMaterial({
      name: 'tourist_glass', color: 0xe4ecea, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.14,
      depthWrite: false, side: THREE.DoubleSide, envMapIntensity: 1.6,
    });
  }
  return glass;
}

function prep(root: THREE.Object3D): void {
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const mats = Array.isArray(m.material) ? m.material : [m.material];
    const next = mats.map((mat) => {
      if (mat.name.startsWith('glass')) return touristGlass();
      const s = mat as THREE.MeshStandardMaterial;
      for (const t of [s.map, s.normalMap, s.roughnessMap, s.metalnessMap, s.emissiveMap]) if (t) t.anisotropy = 8;
      // matte by default: the scans' roughness stands, nothing reads as plastic
      if (s.isMeshStandardMaterial) s.envMapIntensity = 0.85;
      return mat;
    });
    m.material = Array.isArray(m.material) ? next : next[0];
    const isGlass = next.every((x) => x === glass);
    m.castShadow = !isGlass;
    m.receiveShadow = true;
  });
}

/** the whole GLB scene (cached; callers clone what they place) */
export function loadTourist(name: string): Promise<THREE.Group> {
  let p = cache.get(name);
  if (!p) {
    p = loader.loadAsync(`assets/models/tourist/${name}.glb`).then((g) => { prep(g.scene); return g.scene; });
    cache.set(name, p);
  }
  return p;
}

/** a clone of one named node (geometry and materials shared), its transform reset to the origin */
export function part(root: THREE.Object3D, name: string, keepPos = false): THREE.Object3D | null {
  const n = root.getObjectByName(name);
  if (!n) return null;
  const c = n.clone(true);
  if (!keepPos) { c.position.set(0, 0, 0); c.quaternion.identity(); }
  return c;
}

/** the spot_* empties under a root, by name (without the prefix) */
export function spots(root: THREE.Object3D): Record<string, THREE.Object3D> {
  const out: Record<string, THREE.Object3D> = {};
  root.traverse((o) => { if (o.name.startsWith('spot_')) out[o.name.slice(5)] = o; });
  return out;
}
