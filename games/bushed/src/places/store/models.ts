// r10-shop: the store's modelled props. CC0 Poly Haven models prepared in Blender (tools/blender/store/props.py:
// joined, decimated to a game budget with the bevels kept, weighted normals, origin at the bottom centre, metric)
// with their full-resolution 1k PBR maps (albedo, OpenGL normal, AO/roughness/metal), in public/assets/models/store.
//
//   await model(group, 'CashRegister_01', x, y, z, ry)            // static: merged per material by mergeModels()
//   await model(group, 'can_rusted', x, y, z, ry, { loose: 0.3 }) // a loose prop: a Rapier body in the game
//   mergeModels(group)                                            // after every static model has loaded
//   makeLoose(group)                                              // in the game (physics up): bodies for the loose ones
//
// Materials stay matte (no plastic shine: roughness floor, the store's warm probe at low strength); glass is plain
// alpha glass. Static copies of one model share their materials, so mergeModels() folds them into one draw each.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { envLit } from '../packaging/mats';

const loader = new GLTFLoader();
const cache = new Map<string, Promise<THREE.Object3D>>();

// r12-shop: the house brought the store to ~70 GLBs. At most six fetches in flight, and a load that failed, or that
// came back with a texture missing (a busy browser answers a burst of parallel loads, the GLB's embedded images
// included, with net::ERR_INSUFFICIENT_RESOURCES: the drinks cooler vanished, the house came out untextured), is
// tried again; after the last try it is used as it came
let inFlight = 0;
const waiting: (() => void)[] = [];
type Loaded = Awaited<ReturnType<GLTFLoader['loadAsync']>>;
/** a glTF material with a base-colour or normal texture that came back without it */
function texturesMissing(g: Loaded): boolean {
  const json = g.parser.json as { materials?: { pbrMetallicRoughness?: { baseColorTexture?: unknown }; normalTexture?: unknown }[] };
  let missing = false;
  g.scene.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || missing) return;
    for (const mat of Array.isArray(m.material) ? m.material : [m.material]) {
      const idx = (g.parser.associations.get(mat) as { materials?: number } | undefined)?.materials;
      const def = idx === undefined ? undefined : json.materials?.[idx];
      const s = mat as THREE.MeshStandardMaterial;
      if (def && ((def.pbrMetallicRoughness?.baseColorTexture && !s.map) || (def.normalTexture && !s.normalMap))) missing = true;
    }
  });
  return missing;
}
async function loadGlb(url: string): Promise<Loaded> {
  const TRIES = 5;
  for (let attempt = 0; ; attempt++) {
    while (inFlight >= 6) await new Promise<void>((r) => waiting.push(r));
    inFlight++;
    try {
      const g = await loader.loadAsync(url);
      if (attempt >= TRIES - 1 || !texturesMissing(g)) return g;
      console.warn('[store] textures missing, loading again:', url);
    } catch (e) {
      if (attempt >= TRIES - 1) throw e;
    } finally {
      inFlight--;
      waiting.shift()?.();
    }
    await new Promise((r) => setTimeout(r, 600 * (attempt + 1)));
  }
}

function fixMat(mat: THREE.Material): THREE.Material {
  const s = mat as THREE.MeshStandardMaterial;
  if (!s.isMeshStandardMaterial || s.userData.r10fixed) return mat;
  s.userData.r10fixed = true;
  for (const t of [s.map, s.normalMap, s.roughnessMap, s.metalnessMap, s.aoMap]) {
    if (!t) continue;
    t.anisotropy = 16;
    t.minFilter = THREE.LinearMipmapLinearFilter;
    t.magFilter = THREE.LinearFilter;
    t.userData.keepSmooth = true;
  }
  const ph = s as THREE.MeshPhysicalMaterial;
  const glassy = /glass|lens|bulb/i.test(s.name) || s.transparent || (ph.isMeshPhysicalMaterial && ph.transmission > 0);
  if (glassy) {
    if (ph.isMeshPhysicalMaterial) ph.transmission = 0;
    s.transparent = true;
    s.opacity = Math.min(s.opacity, 0.3);
    s.depthWrite = false;
    s.roughness = Math.max(0.12, s.roughness);
    return envLit(s, 0.5, 1.2);
  }
  // matte: nothing in a dusty store is glossier than old varnish
  if (!s.roughnessMap) s.roughness = Math.max(0.55, s.roughness);
  if (s.aoMap) s.aoMapIntensity = 0.85;
  return envLit(s, 0.45, s.metalness > 0.5 || s.metalnessMap ? 0.55 : 0.3);
}

/** a store model (cached; every call returns a clone sharing geometry and materials) */
export function storeModel(id: string): Promise<THREE.Object3D> {
  let p = cache.get(id);
  if (!p) {
    p = loadGlb(`assets/models/store/${id}.glb`).then((g) => { // r12-shop: queued, retried
      const root = g.scene;
      root.name = id;
      root.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        m.material = Array.isArray(m.material) ? m.material.map(fixMat) : fixMat(m.material);
        const transp = (Array.isArray(m.material) ? m.material : [m.material]).some((x) => x.transparent);
        m.castShadow = !transp;
        m.receiveShadow = true;
        if (transp) m.renderOrder = 2;
      });
      return root;
    });
    cache.set(id, p);
  }
  return p.then((o) => {
    const c = o.clone(true);
    c.userData = { modelId: id };
    return c;
  });
}

export interface ModelOpts {
  /** uniform scale */
  s?: number;
  /** extra tilt (x then z, radians) */
  rx?: number;
  rz?: number;
  /** casts shadows (default true; small things off: the counter lamp's cube map draws casters six times) */
  cast?: boolean;
  /** a loose prop: its mass in kg (a Rapier body you can pick up, knock over and throw, once the game is up) */
  loose?: number;
  /** label for the pickup prompt */
  label?: string;
  /** keep it a separate object (not merged): something the story or the camera needs by name */
  keep?: boolean;
  name?: string;
}

/** load and place a model in `parent` (local coords: x, y = the floor it stands on, z, yaw); null if it is missing */
export async function model(parent: THREE.Object3D, id: string, x: number, y: number, z: number, ry = 0, o: ModelOpts = {}): Promise<THREE.Object3D | null> {
  try {
    const m = await storeModel(id);
    m.position.set(x, y, z);
    m.rotation.set(o.rx ?? 0, ry, o.rz ?? 0, 'YXZ');
    if (o.s) m.scale.setScalar(o.s);
    if (o.cast === false) m.traverse((c) => { c.castShadow = false; });
    if (o.name) m.name = o.name;
    if (o.loose) m.userData.loose = { mass: o.loose, label: o.label };
    else if (!o.keep) m.userData.mergeable = true;
    parent.add(m);
    return m;
  } catch (e) {
    console.warn('store model', id, e);
    return null;
  }
}

/** fold every mergeable model under `root` into one mesh per material (positions in root's frame); returns the
 *  merged meshes. Draw calls: one per distinct material instead of one per placed copy. */
export function mergeModels(root: THREE.Object3D, bucket: (o: THREE.Object3D) => string = () => ''): THREE.Mesh[] {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const byMat = new Map<string, { mat: THREE.Material; geos: THREE.BufferGeometry[]; cast: boolean; order: number }>();
  const done: THREE.Object3D[] = [];
  for (const top of [...root.children]) {
    if (!top.userData.mergeable) continue;
    top.traverse((c) => {
      const m = c as THREE.Mesh;
      if (!m.isMesh || Array.isArray(m.material)) return;
      const g = m.geometry.clone();
      g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld));
      for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
      if (!g.attributes.uv || !g.attributes.normal) return;
      const key = `${bucket(top)}|${m.material.uuid}|${m.castShadow ? 1 : 0}`;
      let e = byMat.get(key);
      if (!e) { e = { mat: m.material, geos: [], cast: m.castShadow, order: m.renderOrder }; byMat.set(key, e); }
      e.geos.push(g.index ? g : g.setIndex([...Array(g.attributes.position.count).keys()]));
    });
    done.push(top);
  }
  const out: THREE.Mesh[] = [];
  for (const [, e] of byMat) {
    const g = mergeGeometries(e.geos, false);
    if (!g) continue;
    g.computeBoundingBox(); g.computeBoundingSphere();
    const mesh = new THREE.Mesh(g, e.mat);
    mesh.name = `store_models:${(e.mat as THREE.Material).name}`;
    mesh.castShadow = e.cast;
    mesh.receiveShadow = true;
    mesh.renderOrder = e.order;
    mesh.userData.storeModels = true;
    out.push(mesh);
  }
  for (const o of done) o.removeFromParent();
  for (const m of out) root.add(m);
  return out;
}

/** in the game (physics running): every loose model under `root` becomes a real Rapier prop you can pick up, knock
 *  over and throw (src/game/physprops.ts); asleep until something touches it */
export async function makeLoose(root: THREE.Object3D): Promise<number> {
  const loose: THREE.Object3D[] = [];
  root.traverse((o) => { if (o.userData.loose && !o.userData.physProp) loose.push(o); });
  if (!loose.length) return 0;
  const { makePhysical } = await import('../../game/physprops');
  for (const o of loose) {
    const { mass, label } = o.userData.loose as { mass: number; label?: string };
    // a convex hull from the model's own vertices (thinned), in its local frame
    const pts: number[] = [];
    o.updateWorldMatrix(true, true);
    const inv = new THREE.Matrix4().copy(o.matrixWorld).invert();
    const v = new THREE.Vector3();
    o.traverse((c) => {
      const m = c as THREE.Mesh;
      if (!m.isMesh) return;
      const p = m.geometry.attributes.position as THREE.BufferAttribute;
      const rel = new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld);
      const step = Math.max(1, Math.floor(p.count / 160));
      for (let i = 0; i < p.count; i += step) { v.fromBufferAttribute(p, i).applyMatrix4(rel); pts.push(v.x, v.y, v.z); }
    });
    makePhysical(o, { mass, hull: pts, asleep: true, label });
  }
  return loose.length;
}
