// Boog's statue: the roadside giant of Grosnez (public/assets/models/town/boog_statue.glb, built by
// tools/blender/mascot/build_boog.py) on a fieldstone plinth with a bronze-lettered plaque. Painted fibreglass:
// each paint colour is its own material over the baked ambient occlusion in the vertex colours, with brushwork,
// sun-chalked paint on the upper surfaces, rain streaks and road grime low down (a triplanar patch, the model has
// no UVs), and the boogers and eyes still glossy from the last repaint.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { G } from '../../gfx/globals';
import { townMat, canvasMat } from './mats';
import { TMesh } from './geo';
import { paintPlaque } from './signs';

/** paint colour per part (linear-ish base colours picked by eye under the golden-hour sun) */
const PAINT: Record<string, { color: number; rough: number; metal?: number; gloss?: number }> = {
  skin: { color: 0xf2bb3a, rough: 0.48 },
  nose: { color: 0xf0985a, rough: 0.4 },
  cloth: { color: 0x4a8478, rough: 0.6 },
  shirt: { color: 0xe8dcc0, rough: 0.6 },
  boot: { color: 0x5a3a26, rough: 0.5 },
  eye: { color: 0x0c0806, rough: 0.12, gloss: 1 },
  teeth: { color: 0xf4ecd6, rough: 0.35 },
  mouth: { color: 0x4a1814, rough: 0.6 },
  booger: { color: 0x9ab832, rough: 0.12, gloss: 1 },
  hair: { color: 0x5a3418, rough: 0.6 },
  brass: { color: 0xc8963a, rough: 0.3, metal: 0.8 },
};

const mats = new Map<string, THREE.MeshStandardMaterial>();
function statueMat(name: string): THREE.MeshStandardMaterial {
  let m = mats.get(name);
  if (m) return m;
  const p = PAINT[name] ?? { color: 0xcccccc, rough: 0.6 };
  m = new THREE.MeshStandardMaterial({ name: `boog_${name}`, color: p.color, roughness: p.rough, metalness: p.metal ?? 0, vertexColors: true });
  const gloss = p.gloss ?? 0;
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uWet = G.uWet;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vSP; varying vec3 vSN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvSP = position; vSN = normal;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vSP; varying vec3 vSN; uniform float uWet;
float bH(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
float bN(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(bH(i), bH(i + vec3(1,0,0)), f.x), mix(bH(i + vec3(0,1,0)), bH(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(bH(i + vec3(0,0,1)), bH(i + vec3(1,0,1)), f.x), mix(bH(i + vec3(0,1,1)), bH(i + vec3(1,1,1)), f.x), f.y), f.z); }
// brush strokes: noise stretched along a direction that turns slowly over the surface
float strokes(vec3 p, vec3 n) {
  vec3 w = abs(n); w /= (w.x + w.y + w.z);
  float a = bN(vec3(p.y * 3.0, p.z * 40.0, p.x)) * w.x + bN(vec3(p.x * 40.0, p.z * 3.0, p.y)) * w.y + bN(vec3(p.x * 3.0, p.y * 40.0, p.z)) * w.z;
  return a;
}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
{
  // vertex colour = baked AO; brush strokes and soft mottling in the paint; sun-chalked tops; rain streaks; road grime
  float s = strokes(vSP * vec3(1.0, 1.0, 1.0), vSN);
  float mott = bN(vSP * 1.3) * 0.6 + bN(vSP * 4.1) * 0.4;
  diffuseColor.rgb *= 0.88 + 0.18 * s * (1.0 - ${gloss.toFixed(1)}) + 0.1 * (mott - 0.5);
  float up = clamp(vSN.y, 0.0, 1.0);
  diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * 0.75 + vec3(0.2, 0.19, 0.17), up * up * 0.35 * (1.0 - ${gloss.toFixed(1)}));
  float streak = smoothstep(0.62, 0.95, bN(vec3(vSP.x * 9.0, vSP.y * 0.35, vSP.z * 9.0))) * (1.0 - up);
  diffuseColor.rgb *= 1.0 - streak * 0.22;
  float low = 1.0 - smoothstep(0.0, 1.2, vSP.y);
  diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.62, 0.55, 0.48), low * 0.5);
}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = clamp(roughnessFactor + 0.18 * (bN(vSP * 6.0) - 0.5) - uWet * 0.3, 0.05, 1.0);`);
  };
  m.customProgramCacheKey = () => `boog:${gloss}`;
  mats.set(name, m);
  return m;
}

let modelP: Promise<THREE.Object3D> | null = null;
export function loadBoogModel(): Promise<THREE.Object3D> {
  modelP ??= new GLTFLoader().loadAsync('assets/models/town/boog_statue.glb').then((g) => {
    const root = g.scene;
    root.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      const name = (Array.isArray(mesh.material) ? mesh.material[0] : mesh.material).name.replace(/\.\d+$/, '');
      mesh.material = statueMat(name);
      mesh.castShadow = true; mesh.receiveShadow = true;
    });
    return root;
  });
  return modelP;
}

/**
 * Boog on his plinth, origin at the ground under the plinth's centre, facing +Z.
 * Returns the group, the plinth's colliders (local) and the head position (local) for camera work.
 */
export async function buildBoogStatue(): Promise<{ group: THREE.Group; head: THREE.Vector3; top: number }> {
  const g = new THREE.Group();
  g.name = 'boog_statue';
  const PH = 1.45;
  // the plinth: a fieldstone block with a concrete cap and footing, the plaque on its face
  const ms = new TMesh();
  ms.box('concrete', 0, -0.2, 0, 3.6, 0.6, 3.0, { skip: 'b' });
  ms.box('stone', 0, PH / 2, 0, 3.2, PH - 0.2, 2.6, { skip: 'b' });
  ms.box('concrete', 0, PH - 0.08, 0, 3.4, 0.18, 2.8);
  const plaque = canvasMat(paintPlaque(), { rough: 0.45 });
  plaque.metalness = 0.3;
  ms.extra.set('plaque', plaque);
  const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  ms.quad('plaque', V(-0.85, 0.42, 1.312), V(0.85, 0.42, 1.312), V(0.85, 1.27, 1.312), V(-0.85, 1.27, 1.312), [0, 0], true);
  g.add(ms.build({ name: 'boog_plinth' }));
  const fig = await loadBoogModel();
  const f = fig.clone(true);
  f.position.y = PH;
  g.add(f);
  return { group: g, head: new THREE.Vector3(0, PH + 4.95, 0.06), top: PH + 7 };
}
