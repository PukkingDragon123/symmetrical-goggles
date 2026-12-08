// Odile's orange cat, asleep on the counter. r10-shop (round 2): the low-poly cat of the Gacha Garage (Mikan's
// body, head and skeleton: "3d modelling my cat: Fripouille" by guillaume bolis, CC BY 4.0, rigged by GG's CatRig),
// posed in CatRig's curled sleep (on her side, the tail round the paws, eyes shut) and exported skinned with that
// pose; her coat repainted as a ginger tabby (the scan-soft coat, cream belly and paws, pink nose and pads) with a
// fleece scan's grain. The skeleton stays live, so she still breathes, flicks an ear now and then and stirs the tip
// of her tail. Frame: origin on the surface she sleeps on; she lies along +Z (head toward +Z).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { envLit } from '../packaging/mats';

let catGlb: Promise<THREE.Group> | null = null;
function loadCat(): Promise<THREE.Group> {
  if (!catGlb) catGlb = new GLTFLoader().loadAsync('assets/models/store/cat_orange.glb').then((g) => g.scene);
  return catGlb;
}

/** the cat, origin on the surface it sleeps on; returns the group and its tick (one cat: the glb is not cloned) */
export function sleepingCat(seed = 1): { group: THREE.Group; tick(dt: number): void } {
  const group = new THREE.Group();
  group.name = 'cat';
  const breathe = new THREE.Group();
  group.add(breathe);
  const B: Record<string, THREE.Bone> = {};
  const rest = new Map<THREE.Bone, THREE.Quaternion>();
  loadCat().then((root) => {
    root.position.y = 0.024; // her tucked paws dip under the body line of the pose: lift them onto the counter
    root.traverse((o) => {
      const b = o as THREE.Bone;
      if (b.isBone) { B[b.name] = b; rest.set(b, b.quaternion.clone()); }
      const m = o as THREE.SkinnedMesh;
      if (!m.isMesh) return;
      m.castShadow = true; m.receiveShadow = true;
      m.frustumCulled = false; // a skinned mesh's bind-pose bounds are not where she lies
      for (const mat of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) {
        if (mat.map) {
          mat.map.minFilter = THREE.LinearMipmapLinearFilter; mat.map.magFilter = THREE.LinearFilter;
          mat.map.anisotropy = 8; mat.map.userData.keepSmooth = true; mat.map.needsUpdate = true;
        }
        mat.roughness = Math.max(0.85, mat.roughness); // fur: no sheen (the eyes are shut)
        envLit(mat, 0.45, 0.25);
      }
    });
    breathe.add(root);
  }).catch((e) => console.warn('cat model failed to load', e));
  let t = seed * 3.1, twitch = 4 + seed;
  const q = new THREE.Quaternion(), e = new THREE.Euler();
  const turn = (b: THREE.Bone | undefined, x: number, y: number, z: number): void => {
    if (!b) return;
    b.quaternion.copy(rest.get(b)!).multiply(q.setFromEuler(e.set(x, y, z)));
  };
  return {
    group,
    tick(dt: number) {
      t += dt;
      const b = Math.sin(t * 1.6);
      // the ribs rise and fall (the chest bone carries the head with it, a little)
      if (B.body) B.body.scale.set(1 + 0.012 * b, 1 + 0.03 * b, 1 + 0.008 * b);
      twitch -= dt;
      if (twitch < 0) twitch = 5 + ((t * 37) % 9);
      turn(B.earL, 0, twitch < 0.25 ? Math.sin(twitch * 60) * 0.35 : 0, twitch < 0.25 ? Math.sin(twitch * 60) * 0.2 : 0);
      // the tip of the tail stirs, slowly, now and then
      const s = Math.max(0, Math.sin(t * 0.37 + seed)) ** 3;
      turn(B.tail3, 0, Math.sin(t * 1.3) * 0.12 * s, 0);
      turn(B.tail4, 0, Math.sin(t * 1.3 - 0.6) * 0.22 * s, 0);
    },
  };
}
