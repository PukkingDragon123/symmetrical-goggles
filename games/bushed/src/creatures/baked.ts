// BAKED CREATURES (round 7, art direction v3): the procedural creatures (Bigfoot, Granny, the Gumberoo, the Dingbat,
// the Squonk, the Hidebehind, the Agropelter and its snag, the Teakettler, the Snow Wasset) rebaked offline into
// low-poly skinned glbs (tools/blender/lowpoly/rebake.py: 5-15k triangles, the rig's own joints, the photo-sourced
// pages, the high-poly detail in a subtle normal map). cache.ts's loader() tries one of these first: a glb loads in
// a fraction of the time the runtime anatomy build took, and the creature keeps its clips (they drive bones by name).
//   assets/models/creatures/cryptids/baked/<id>.glb   (+ <id>_fur.png: the fur page, when the creature grows fur)
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import type { BoneDef } from './rig';

export const BAKED = { off: false, dir: 'assets/models/creatures/cryptids/baked/' };
/** the creatures that have a baked glb (named by their model version's name) */
export const BAKED_IDS = new Set(['bigfoot', 'granny', 'gumberoo', 'dingbat', 'squonk', 'hidebehind', 'agropelter', 'agrosnag', 'teakettler', 'wasset']);
export interface BakedModel {
  geo: THREE.BufferGeometry; tex: THREE.DataTexture; sd: THREE.DataTexture; fur?: THREE.DataTexture; bones: BoneDef[];
  tris: number; den: number; stats: string;
  /** the baked high-poly detail (tangent-space normal map, subtle) and its scale (glTF's y convention included) */
  normal?: THREE.Texture; normalScale?: THREE.Vector2;
}
let gltf: GLTFLoader | null = null;

function pagePixels(img: CanvasImageSource & { width: number; height: number }): Uint8Array {
  const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
  const cx = cv.getContext('2d', { willReadFrequently: true })!;
  cx.drawImage(img, 0, 0);
  return new Uint8Array(cx.getImageData(0, 0, img.width, img.height).data.buffer.slice(0));
}
function dataTex(px: Uint8Array, W: number, H: number, color: boolean): THREE.DataTexture {
  const d = new THREE.DataTexture(px, W, H, THREE.RGBAFormat);
  d.flipY = false; d.magFilter = THREE.NearestFilter; d.minFilter = THREE.LinearMipmapLinearFilter; d.generateMipmaps = true;
  if (color) d.colorSpace = THREE.SRGBColorSpace;
  d.needsUpdate = true;
  return d;
}

/** a baked creature as the model its class expects (bone order from its rig), or null when there is none */
export async function loadBaked(id: string, order: string[], withFur: boolean): Promise<BakedModel | null> {
  if (BAKED.off) return null;
  gltf ??= new GLTFLoader();
  const g = await gltf.loadAsync(BAKED.dir + id + '.glb');
  g.scene.updateMatrixWorld(true);
  let mesh: THREE.SkinnedMesh | null = null;
  g.scene.traverse((o) => { if ((o as THREE.SkinnedMesh).isSkinnedMesh && !mesh) mesh = o as THREE.SkinnedMesh; });
  if (!mesh) throw new Error(id + ': no skinned mesh');
  const sm = mesh as THREE.SkinnedMesh, sk = sm.skeleton, src = sk.bones.map((b) => b.name);
  const at = (n: string) => { const k = src.indexOf(n); if (k < 0) throw new Error(`${id}: no joint ${n}`); return k; };
  const m4 = new THREE.Matrix4();
  const restPos = (k: number) => new THREE.Vector3().setFromMatrixPosition(m4.copy(sk.boneInverses[k]).invert().premultiply(sm.bindMatrix));
  const bones: BoneDef[] = order.map((n) => {
    const b = sk.bones[at(n)];
    let p: THREE.Object3D | null = b.parent, parent = -1;
    while (p && (p as THREE.Bone).isBone) { const k = order.indexOf(p.name); if (k >= 0) { parent = k; break; } p = p.parent; }
    const pos = restPos(at(n));
    return { name: n, parent, pos: [pos.x, pos.y, pos.z] };
  });
  const geo = sm.geometry.clone();
  geo.applyMatrix4(sm.bindMatrix);
  const remap = src.map((n) => order.indexOf(n));
  const si = geo.attributes.skinIndex as THREE.BufferAttribute, sw = geo.attributes.skinWeight as THREE.BufferAttribute;
  const idx = new Uint16Array(si.count * 4);
  for (let i = 0; i < si.count; i++) for (let c = 0; c < 4; c++) {
    const r = remap[si.getComponent(i, c)];
    if (r < 0 && sw.getComponent(i, c) > 0.001) throw new Error(`${id}: vertex weighted to unlisted joint ${src[si.getComponent(i, c)]}`);
    idx[i * 4 + c] = Math.max(0, r);
  }
  geo.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(idx, 4));
  if (!geo.index) geo.setIndex([...Array(geo.attributes.position.count).keys()]);
  geo.computeBoundingSphere();
  const mat = sm.material as THREE.MeshStandardMaterial;
  const ci = mat.map!.image as CanvasImageSource & { width: number; height: number };
  const tex = dataTex(pagePixels(ci), ci.width, ci.height, true);
  const sdi = mat.roughnessMap?.image as (CanvasImageSource & { width: number; height: number }) | undefined;
  const sd = sdi ? dataTex(pagePixels(sdi), sdi.width, sdi.height, false) : dataTex(new Uint8Array([0, 220, 0, 255]), 1, 1, false);
  let fur: THREE.DataTexture | undefined;
  if (withFur) {
    const im = await new THREE.ImageLoader().loadAsync(BAKED.dir + id + '_fur.png').catch(() => null);
    if (im) { fur = dataTex(pagePixels(im), im.width, im.height, false); fur.colorSpace = THREE.NoColorSpace; fur.minFilter = THREE.NearestMipmapNearestFilter; }
  }
  const tris = geo.index!.count / 3;
  const normal = mat.normalMap ?? undefined;
  return { geo, tex, sd, fur, bones, tris, den: tex.image.width, stats: `${id}: baked low-poly glb, ${tris} tris`, normal, normalScale: normal ? mat.normalScale.clone().multiplyScalar(0.7) : undefined };
}
