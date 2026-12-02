// Draw-call savers for a built place (round 7 perf pass): fold small flat-colour materials into one vertex-coloured
// mesh, and bake the static shadow casters into one depth-only stand-in per face side, so a point light's six
// shadow faces draw the building once instead of once per material. Nothing here changes how anything looks.
//
//   mergeFlatColours(store_static)                 // place_c_* paints, candy glazes: one mesh per material class
//   bakeShadowCasters(group, [store_static, ...])  // the casters stop casting; the stand-in casts for them
import * as THREE from 'three';
import { findInteractable } from '../../game/interact';

/** something in this subtree (or above it) is an interactable */
export function hasInteractable(o: THREE.Object3D): boolean {
  let any = false;
  o.traverse((c) => { if (!any && findInteractable(c)) any = true; });
  return any;
}

/** materials that differ only in colour, roughness and metalness merge; anything textured, glowing or see-through stays */
function flatKey(mesh: THREE.Mesh): string | null {
  if (Array.isArray(mesh.material) || (mesh as unknown as THREE.InstancedMesh).isInstancedMesh || (mesh as unknown as THREE.SkinnedMesh).isSkinnedMesh) return null;
  const s = mesh.material as THREE.MeshPhysicalMaterial;
  if (!s.isMeshStandardMaterial || !s.visible || s.transparent || s.alphaTest > 0 || s.vertexColors || s.wireframe) return null;
  if (s.map || s.roughnessMap || s.metalnessMap || s.aoMap || s.lightMap || s.alphaMap || s.emissiveMap || s.bumpMap || s.displacementMap) return null;
  if (s.emissive.getHex() !== 0 && s.emissiveIntensity > 0) return null;
  const g = mesh.geometry as THREE.BufferGeometry;
  if (!g.attributes.position || !g.attributes.normal || !g.attributes.uv || g.morphAttributes.position) return null;
  const phys = s.isMeshPhysicalMaterial
    ? [s.clearcoat, s.clearcoatRoughness, s.sheen, s.sheenRoughness, s.sheenColor.getHex(), s.transmission, s.iridescence, s.specularIntensity, s.ior, s.clearcoatNormalMap?.uuid ?? '-'].join(',')
    : '';
  return [s.type, s.side, s.normalMap?.uuid ?? '-', s.normalScale.x, s.normalScale.y, s.envMap?.uuid ?? '-', s.envMapIntensity, s.flatShading, s.fog,
    s.customProgramCacheKey(), s.polygonOffset, s.depthWrite, s.depthTest, phys, mesh.castShadow, mesh.receiveShadow, mesh.renderOrder].join('|');
}

/** a copy of `src` that takes its colour from the vertices and roughness / metalness from the `rm` attribute */
function vertexPaint(src: THREE.MeshStandardMaterial): THREE.MeshStandardMaterial {
  const m = src.clone();
  m.name = `${src.name}+flat`;
  m.vertexColors = true;
  m.color.setRGB(1, 1, 1);
  m.roughness = 1;
  m.metalness = 1;
  const prev = src.onBeforeCompile, prevKey = src.customProgramCacheKey.bind(src);
  m.onBeforeCompile = (sh, r) => {
    prev.call(m, sh, r);
    sh.vertexShader = 'attribute vec2 rm;\nvarying vec2 vRM;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n  vRM = rm;');
    sh.fragmentShader = 'varying vec2 vRM;\n' + sh.fragmentShader
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vRM.x;')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vRM.y;');
  };
  m.customProgramCacheKey = () => `${prevKey()}|vrm`;
  return m;
}

/** merge the direct-child meshes of `root` whose materials are plain colours (same shading otherwise) */
export function mergeFlatColours(root: THREE.Object3D): number {
  const groups = new Map<string, THREE.Mesh[]>();
  for (const c of root.children) {
    const mesh = c as THREE.Mesh;
    if (!mesh.isMesh || !mesh.visible) continue;
    const k = flatKey(mesh);
    if (!k) continue;
    let l = groups.get(k);
    if (!l) groups.set(k, (l = []));
    l.push(mesh);
  }
  let saved = 0;
  for (const list of groups.values()) {
    if (list.length < 2) continue;
    const geos: THREE.BufferGeometry[] = [];
    let n = 0;
    for (const mesh of list) {
      mesh.updateMatrix();
      let g = (mesh.geometry as THREE.BufferGeometry);
      g = g.index ? g.toNonIndexed() : g.clone();
      g.applyMatrix4(mesh.matrix);
      geos.push(g);
      n += g.attributes.position.count;
    }
    const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), uv = new Float32Array(n * 2), col = new Float32Array(n * 3), rm = new Float32Array(n * 2);
    let o = 0;
    list.forEach((mesh, i) => {
      const g = geos[i], k = g.attributes.position.count;
      const s = mesh.material as THREE.MeshStandardMaterial;
      pos.set(g.attributes.position.array as Float32Array, o * 3);
      nor.set(g.attributes.normal.array as Float32Array, o * 3);
      uv.set(g.attributes.uv.array as Float32Array, o * 2);
      for (let v = 0; v < k; v++) {
        col[(o + v) * 3] = s.color.r; col[(o + v) * 3 + 1] = s.color.g; col[(o + v) * 3 + 2] = s.color.b;
        rm[(o + v) * 2] = s.roughness; rm[(o + v) * 2 + 1] = s.metalness;
      }
      o += k;
      g.dispose();
    });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    geo.setAttribute('rm', new THREE.BufferAttribute(rm, 2));
    geo.computeBoundingSphere(); geo.computeBoundingBox();
    const first = list[0];
    const merged = new THREE.Mesh(geo, vertexPaint(first.material as THREE.MeshStandardMaterial));
    merged.name = `flat_${list.map((m) => m.name).join('+')}`.slice(0, 120);
    merged.castShadow = first.castShadow;
    merged.receiveShadow = first.receiveShadow;
    merged.renderOrder = first.renderOrder;
    for (const mesh of list) { root.remove(mesh); mesh.geometry.dispose(); }
    root.add(merged);
    saved += list.length - 1;
  }
  return saved;
}

const noRay = (): void => undefined;

/** every static shadow caster under `sources` as one depth-only stand-in per face side (in `root`'s frame); the
 *  sources stop casting. Draws nothing in the main pass (no colour, no depth), is invisible to rays. */
export function bakeShadowCasters(root: THREE.Object3D, sources: THREE.Object3D[]): THREE.Group {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const sides = new Map<THREE.Side, { geos: THREE.BufferGeometry[]; n: number }>();
  const m = new THREE.Matrix4();
  for (const src of sources) src.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh || !mesh.castShadow || Array.isArray(mesh.material)) return;
    if ((mesh as unknown as THREE.InstancedMesh).isInstancedMesh || (mesh as unknown as THREE.SkinnedMesh).isSkinnedMesh || (mesh as unknown as THREE.BatchedMesh).isBatchedMesh) return;
    const mat = mesh.material as THREE.Material;
    if (!mat.visible || mat.alphaTest > 0 || (mat as THREE.MeshStandardMaterial).alphaMap || (mat as THREE.MeshStandardMaterial).displacementMap || mat.shadowSide !== null) return;
    for (let p: THREE.Object3D | null = mesh; p && p !== root; p = p.parent) if (!p.visible) return;
    const g0 = mesh.geometry as THREE.BufferGeometry;
    if (!g0.attributes.position || g0.morphAttributes.position) return;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', g0.attributes.position.clone());
    if (g0.index) g.setIndex(g0.index.clone());
    g.applyMatrix4(m.multiplyMatrices(inv, mesh.matrixWorld));
    const side = mat.side;
    let e = sides.get(side);
    if (!e) sides.set(side, (e = { geos: [], n: 0 }));
    e.geos.push(g.index ? g.toNonIndexed() : g);
    e.n += g.index ? g.index.count : g.attributes.position.count;
    mesh.castShadow = false;
  });
  const out = new THREE.Group();
  out.name = 'shadow_casters';
  for (const [side, e] of sides) {
    const pos = new Float32Array(e.n * 3);
    let o = 0;
    for (const g of e.geos) { pos.set(g.attributes.position.array as Float32Array, o); o += g.attributes.position.array.length; g.dispose(); }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.computeBoundingSphere(); geo.computeBoundingBox();
    const mat = new THREE.MeshBasicMaterial({ name: 'shadow_only', colorWrite: false, depthWrite: false, side });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = 'shadow_only';
    mesh.castShadow = true;
    mesh.receiveShadow = false;
    mesh.raycast = noRay;
    out.add(mesh);
  }
  return out;
}
