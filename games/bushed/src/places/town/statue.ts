// Boog's statue: the roadside giant of Grosnez (public/assets/models/town/boog_statue.glb, realistic low-poly ~15k
// triangles, built by tools/blender/mascot/build_boog.py) on a fieldstone plinth with a cast plaque. Painted fibreglass, as the real
// ones are: a smooth sculpted shell under thick glossy enamel (a clear coat that mirrors the sky), the paint chipped on
// the exposed edges down to grey primer and pale glass fibre, rain streaks running down from every ledge, the tops
// chalked by thirty summers of sun, green-black mildew creeping up from the plinth, the boogers and the eyes still wet
// from the last touch-up. One physical material per paint colour over the baked ambient occlusion in the vertex
// colours; the wear is procedural in object space (the model has no UVs).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { G } from '../../gfx/globals';
import { canvasMat, PROBE_GLSL } from './mats';
import { TMesh } from './geo';
import { paintPlaque } from './signs';

/** paint per part: enamel colour, base roughness, clear coat, how much the part chips */
const PAINT: Record<string, { color: number; rough: number; coat: number; chip: number; metal?: number }> = {
  skin: { color: 0xf0b62e, rough: 0.42, coat: 0.85, chip: 1 },
  nose: { color: 0xe98a4a, rough: 0.36, coat: 0.9, chip: 0.8 },
  cloth: { color: 0x2f6a62, rough: 0.5, coat: 0.6, chip: 1 },
  shirt: { color: 0xece4cf, rough: 0.48, coat: 0.6, chip: 0.7 },
  boot: { color: 0x4a2e1c, rough: 0.4, coat: 0.8, chip: 1.2 },
  eye: { color: 0x050403, rough: 0.12, coat: 1, chip: 0 },
  teeth: { color: 0xf2ead2, rough: 0.3, coat: 0.9, chip: 0.4 },
  mouth: { color: 0x3a1210, rough: 0.5, coat: 0.5, chip: 0.2 },
  booger: { color: 0x86a826, rough: 0.12, coat: 1, chip: 0 },
  hair: { color: 0x3e2414, rough: 0.45, coat: 0.7, chip: 0.6 },
  brass: { color: 0xb98a36, rough: 0.32, coat: 0, chip: 0, metal: 0.9 },
};

const mats = new Map<string, THREE.MeshPhysicalMaterial>();
function statueMat(name: string): THREE.MeshPhysicalMaterial {
  let m = mats.get(name);
  if (m) return m;
  const p = PAINT[name] ?? { color: 0xcccccc, rough: 0.5, coat: 0.5, chip: 0.5 };
  m = new THREE.MeshPhysicalMaterial({
    name: `boog_${name}`, color: p.color, roughness: p.rough, metalness: p.metal ?? 0, vertexColors: true,
    clearcoat: p.coat, clearcoatRoughness: 0.1,
  });
  const chipK = p.chip;
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uWet = G.uWet;
    sh.uniforms.tTownProbe = G.uSkyProbe;
    sh.uniforms.uSkyHorC = G.uSkyHor;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vSP; varying vec3 vSN; varying vec3 vSW;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvSP = position; vSN = normal;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvSW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vSP; varying vec3 vSN; varying vec3 vSW; uniform float uWet; uniform vec3 uSkyHorC;
${PROBE_GLSL}
float bH(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
float bN(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(bH(i), bH(i + vec3(1,0,0)), f.x), mix(bH(i + vec3(0,1,0)), bH(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(bH(i + vec3(0,0,1)), bH(i + vec3(1,0,1)), f.x), mix(bH(i + vec3(0,1,1)), bH(i + vec3(1,1,1)), f.x), f.y), f.z); }
float fbm3(vec3 p) { return bN(p) * 0.5 + bN(p * 2.07 + 1.3) * 0.28 + bN(p * 4.3 + 2.9) * 0.14 + bN(p * 9.1) * 0.08; }
float statueChip = 0.0;
// the wear is painted on a ~2.5 cm texel grid, the procedural match of the game's crunched textures (src/gfx/crunch.ts)
vec3 texel(vec3 p) { return floor(p * 40.0) / 40.0; }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
{
  // vColor (baked AO) multiplies in through color_fragment; exposure = how open to the weather this spot is
  float expo = clamp((vColor.r - 0.45) / 0.5, 0.0, 1.0);
  float up = clamp(vSN.y, 0.0, 1.0);
  // chips: on exposed convex spots, ragged, down to grey primer, a few through to the glass fibre
  vec3 tp = texel(vSP);
  float cn = fbm3(tp * 9.0);
  float edge = fbm3(tp * 1.7 + 4.0);   // weathered zones: where the chips cluster
  statueChip = smoothstep(0.765, 0.79, cn + expo * 0.05 + (edge - 0.5) * 0.18) * ${chipK.toFixed(2)};
  vec3 primer = mix(vec3(0.62, 0.62, 0.6), vec3(0.78, 0.72, 0.6), step(0.73, cn));
  diffuseColor.rgb = mix(diffuseColor.rgb, primer * (0.75 + 0.25 * vColor.r), clamp(statueChip, 0.0, 1.0));
  // sun: the tops chalky and faded
  diffuseColor.rgb = mix(diffuseColor.rgb, mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.333))), 0.35) * 1.08, up * up * 0.5);
  // rain streaks: dirt carried down from every ledge (stretched noise, only on the sides)
  float streak = smoothstep(0.55, 0.85, bN(vec3(tp.x * 11.0, tp.y * 0.6, tp.z * 11.0))) * (1.0 - up) * (0.5 + 0.5 * fbm3(tp * 2.0));
  diffuseColor.rgb *= 1.0 - streak * 0.28;
  // mildew and road dust from the plinth up
  float low = 1.0 - smoothstep(0.0, 1.1 + 0.4 * bN(vSP * 3.0), vSP.y);
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.16, 0.17, 0.11), low * 0.55);
  // grime gathered in the creases (the AO, deepened toward olive-brown)
  diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.55, 0.5, 0.4), (1.0 - vColor.r) * 0.6);
}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = clamp(roughnessFactor + 0.12 * (fbm3(texel(vSP) * 5.0) - 0.5) + statueChip * 0.45 - uWet * 0.2, 0.05, 1.0);`)
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
#ifdef USE_CLEARCOAT
material.clearcoat *= 1.0 - clamp(statueChip, 0.0, 1.0);
#endif`)
      .replace('#include <aomap_fragment>', `{
  // the enamel mirrors the evening sky (the renderer's sky probe; the game has no environment map)
  vec3 nW = inverseTransformDirection(normal, viewMatrix);
  vec3 vW = normalize(vSW - cameraPosition);
  vec3 rW = reflect(vW, nW); rW.y = abs(rW.y) * 0.9 + 0.02;
  float ndv = clamp(dot(nW, -vW), 0.0, 1.0);
  float fres = 0.04 + 0.96 * pow(1.0 - ndv, 5.0);
#ifdef USE_CLEARCOAT
  float coat = material.clearcoat;
#else
  float coat = 0.3;
#endif
  vec3 env = mix(uSkyHorC, townProbe(rW), 0.85);
  reflectedLight.indirectSpecular += env * fres * coat * 0.9 * vColor.r;
}
#include <aomap_fragment>`);
  };
  m.customProgramCacheKey = () => `boog:${name}`;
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
