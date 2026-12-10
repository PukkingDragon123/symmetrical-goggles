// The material pass: one shading model for everything in the world, applied centrally after load (the Renderer runs
// it on new materials as they appear, so every place, prop, creature and tool is covered).
// Round 7, photoreal (the default look):
//   - every texture a world material uses is upgraded to linear magnification, trilinear mipmaps and anisotropic
//     filtering; colour maps sample with a slight negative mip bias
//   - plausible PBR: dielectrics no glossier than roughness 0.5 unless a roughness map says so, bare metal (named
//     steel, iron, axe, saw... or metal in a surface map) 0.35; physical Lambert diffuse; the sky's image-based
//     light (Renderer.updateEnvironment) reaches every standard material
//   - intentional small highlights survive: very low roughness from a roughness map (eyes, wet noses), and
//     materials named eye / glint / nose / glass / water / lake, or marked userData.keepGloss
// r9-look retune (the user: "no shiny surface"): every dielectric at roughness >= 0.75 and metal >= 0.45 (no mirror
// look), the sky's reflected light (IBL specular) down to 0.3 on dielectrics and 0.6 on metal while its diffuse fill
// stays whole, direct highlights eased, no clearcoat or sheen, specularIntensity <= 0.3. The lake and the KEEP list
// (eyes, glass) are left alone.
// The opt-in pixel-art look keeps the old chalk-matte model: roughness >= 0.85, environment reflections down to a
// whisper, soft wrapped diffuse, nearest texels and a faint world-space paint grain.
import * as THREE from 'three';
import { G } from './globals';
import { look } from '../game/quality';
import { crunchTexture } from './crunch';
import { paintMaterial, patchLight } from './paint'; // r13-look

const KEEP = /eye|glint|cornea|pupil|nose|glass|window|bottle|jar|water|lake|ice|lens|mirror|chrome_keep/i;
const METAL = /metal|steel|iron|blade|axe|saw|knife|tin\b|chrome|brass|copper|rifle|barrel|gun|anvil|tong|hammer|nail|wire|bolt|hinge|kettle|pot\b|pan\b|stove|tool/i;
/** materials that own their look: the terrain and lake shaders, the kitchen's food, fat and liquids */
const SKIP = /^(terrain|water)$|cook|fat|produce|liquid|food|broth|soup|stew/i;

const done = new WeakSet<THREE.Material>();
const upTex = new WeakSet<THREE.Texture>();

const GRAIN = /* glsl */`
varying vec3 vMatteW;
float mtH(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float mtN(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(mtH(i), mtH(i + vec3(1, 0, 0)), f.x), mix(mtH(i + vec3(0, 1, 0)), mtH(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(mtH(i + vec3(0, 0, 1)), mtH(i + vec3(1, 0, 1)), f.x), mix(mtH(i + vec3(0, 1, 1)), mtH(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
`;

const MAP_KEYS = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap', 'bumpMap', 'specularMap', 'lightMap', 'clearcoatNormalMap'] as const;
const MIPPED = new Set<THREE.TextureFilter>([THREE.LinearMipmapLinearFilter, THREE.LinearMipmapNearestFilter, THREE.NearestMipmapLinearFilter, THREE.NearestMipmapNearestFilter]);

function imageReady(t: THREE.Texture): boolean {
  const img = t.image as { complete?: boolean; width?: number; data?: unknown } | null | undefined;
  if (!img) return false;
  if (typeof HTMLImageElement !== 'undefined' && img instanceof HTMLImageElement) return img.complete && img.naturalWidth > 0;
  return true;
}

/**
 * the central texture upgrade: linear magnification, trilinear mipmaps and anisotropic filtering for every map a
 * world material samples (nearest texels only in the opt-in pixel-art look, or where a texture asks with
 * userData.keepNearest). Render targets, depth, compressed and float data textures are left alone.
 */
export function upgradeTexture(t: THREE.Texture | null | undefined, aniso: number, smooth = false): void {
  if (!t || !t.isTexture || upTex.has(t)) return;
  upTex.add(t);
  if (t.userData.painted) return; // r13-look: the paint set its own filters (linear + the shader snap, mipmaps)
  const tt = t as THREE.Texture & { isRenderTargetTexture?: boolean; isCompressedTexture?: boolean; isDepthTexture?: boolean; isDataTexture?: boolean; isData3DTexture?: boolean };
  if (tt.isRenderTargetTexture || tt.isCompressedTexture || tt.isDepthTexture || tt.isData3DTexture || t.userData.keepNearest) return;
  // the world's textures get the texture crunch (crunch.ts: nearest texels up close, mipmaps far, live with the
  // Settings slider); the viewmodel and anything marked keepSmooth stay smooth
  if (!look.pixelArt && !smooth && !t.userData.keepSmooth) { crunchTexture(t); return; }
  let changed = false;
  if (!look.pixelArt) {
    if (t.magFilter !== THREE.LinearFilter) { t.magFilter = THREE.LinearFilter; changed = true; }
    const floatData = !!tt.isDataTexture && t.type !== THREE.UnsignedByteType;
    if (!floatData && !MIPPED.has(t.minFilter)) { t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; changed = true; }
  }
  if (MIPPED.has(t.minFilter) && t.generateMipmaps !== false && t.anisotropy < aniso) { t.anisotropy = aniso; changed = true; }
  // a texture already on the GPU re-uploads with the new sampler; one still loading picks it up on its first upload
  if (changed && t.version > 0 && imageReady(t)) t.needsUpdate = true;
}

function upgradeMaps(m: THREE.Material, aniso: number, smooth: boolean): void {
  const r = m as unknown as Record<string, THREE.Texture | null | undefined>;
  for (const k of MAP_KEYS) if (r[k]) upgradeTexture(r[k], aniso, smooth);
}

/** mip bias of colour maps: a touch crisper at game distance (less in the full-resolution look: no shimmer) */
const MAP_BIAS = look.pixelArt ? '-0.45' : '-0.2';

function matteOne(m: THREE.Material, owner: THREE.Object3D, aniso: number, smooth = false): void {
  done.add(m);
  const std = m as THREE.MeshStandardMaterial & THREE.MeshPhysicalMaterial;
  if (!(m as THREE.ShaderMaterial).isShaderMaterial) upgradeMaps(m, aniso, smooth);
  // r13-look (ART DIRECTION v8): the texture paint (queued; painted before first upload by the Renderer's paintFlush)
  // and the painted light (stepped bands, hue-shifted shade, night rim) on every lit material but glass, water, eyes
  if (!(m as THREE.ShaderMaterial).isShaderMaterial) {
    paintMaterial(m, owner, smooth);
    const seeThrough = m.transparent && m.opacity < 0.9;
    if (!seeThrough && !/^water$|lake/i.test(m.name)) patchLight(m);
  }
  if (SKIP.test(m.name) || (m as THREE.ShaderMaterial).isShaderMaterial || m.userData.noMatte) return;
  const keep = !!m.userData.keepGloss || KEEP.test(m.name) || KEEP.test(owner.name) || (m.transparent && m.opacity < 0.9);
  if ((m as THREE.MeshPhongMaterial).isMeshPhongMaterial) {
    const p = m as THREE.MeshPhongMaterial;
    if (!keep) { p.shininess = Math.min(p.shininess, 6); p.specular.multiplyScalar(0.15); }
    return;
  }
  if (!std.isMeshStandardMaterial) return;
  if (keep) return;
  const metal = METAL.test(m.name) || METAL.test(owner.name);
  const hasRMap = !!std.roughnessMap, hasMMap = !!std.metalnessMap;
  // photoreal: plausible PBR (dielectrics no glossier than 0.5 unless a roughness map says so, bare metal 0.35); the
  // pixel-art look keeps everything chalk-matte
  const PH = !look.pixelArt;
  const minR = PH ? (metal ? 0.45 : 0.75) : (metal ? 0.6 : 0.85); // r9-look: matte everywhere
  std.roughness = Math.max(std.roughness, hasRMap ? std.roughness : minR);
  if (!metal && !hasMMap) std.metalness = 0;
  else if (metal && !hasMMap) std.metalness = Math.min(std.metalness, 0.6);
  // (the sky's image-based light reaches everything in the photoreal look; the pixel-art look keeps it a whisper)
  std.envMapIntensity = Math.min(std.envMapIntensity ?? 1, PH ? 1 : 0.25);
  if (std.isMeshPhysicalMaterial) { std.clearcoat = 0; std.sheen = 0; std.specularIntensity = Math.min(std.specularIntensity ?? 1, PH ? 0.3 : 0.4); }
  const prev = std.onBeforeCompile;
  const prevKey = std.customProgramCacheKey;
  // the default key is the hook's source: capture it now, before the hook is wrapped
  const baseKey = prevKey === THREE.Material.prototype.customProgramCacheKey ? prev.toString() : null;
  const tag = `|matte2${metal ? 'M' : ''}${hasRMap ? 'R' : ''}${hasMMap ? 'm' : ''}${look.pixelArt ? 'P' : ''}`;
  std.onBeforeCompile = (sh, r) => {
    prev.call(std, sh, r);
    sh.uniforms.uMatteWet = G.uWet;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vMatteW;')
      .replace('#include <project_vertex>', `#include <project_vertex>
        {
          vec4 mtW = vec4(transformed, 1.0);
          #ifdef USE_INSTANCING
            mtW = instanceMatrix * mtW;
          #endif
          vMatteW = (modelMatrix * mtW).xyz;
        }`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform float uMatteWet;\n${GRAIN}`)
      .replace('vec4 sampledDiffuseColor = texture2D( map, vMapUv );', `vec4 sampledDiffuseColor = texture( map, vMapUv, ${MAP_BIAS} );`)
      .replace('#include <normal_fragment_begin>', `
        // matte: rough, non-metallic, except the tiny glossy bits a roughness map asks for (eyes, noses)
        ${hasRMap ? 'roughnessFactor = roughnessFactor < 0.1 ? roughnessFactor : max(roughnessFactor, ' + minR.toFixed(2) + ' - 0.12 * uMatteWet);'
          : 'roughnessFactor = max(roughnessFactor, ' + minR.toFixed(2) + ' - 0.12 * uMatteWet);'}
        ${hasMMap ? 'metalnessFactor = metalnessFactor > 0.6 ? min(metalnessFactor, 0.7) : 0.0;' : ''}
        ${PH ? '' : `{
          // paint grain up close (fades out with the pixel footprint, so it never shimmers)
          vec3 gp = vMatteW * 18.0;
          float fw = length(fwidth(gp));
          float gn = mtN(gp) * 0.65 + mtN(gp * 2.3 + 5.0) * 0.35;
          diffuseColor.rgb *= 1.0 + (gn - 0.5) * 0.1 * (1.0 - smoothstep(0.35, 1.1, fw));
        }`}
        #include <normal_fragment_begin>`)
      // r9-look: reflections and highlights eased (no shiny surfaces); the sky's diffuse fill stays whole
      .replace('#include <lights_fragment_end>', PH ? `
        #if defined( RE_IndirectSpecular )
        radiance *= ${metal ? '0.6' : '0.3'};
        #endif
        #include <lights_fragment_end>
        reflectedLight.directSpecular *= ${metal ? '0.8' : '0.55'};` : '#include <lights_fragment_end>')
      // pixel-art look only: soft wrapped diffuse (the light rolls round forms); photoreal keeps physical Lambert
      .replace('#include <lights_physical_pars_fragment>', PH ? '#include <lights_physical_pars_fragment>' : THREE.ShaderChunk.lights_physical_pars_fragment.replace(
        'float dotNL = saturate( dot( geometryNormal, directLight.direction ) );\n\n\tvec3 irradiance = dotNL * directLight.color;',
        'float dotNL = saturate( dot( geometryNormal, directLight.direction ) );\n\n\tvec3 irradiance = saturate( ( dot( geometryNormal, directLight.direction ) + 0.3 ) / 1.3 ) * directLight.color;'));
  };
  std.customProgramCacheKey = () => (baseKey ?? prevKey.call(std)) + tag;
  std.needsUpdate = true;
}

/**
 * Watch a scene: objects added to it are queued and given the matte model on the next flush (no per-frame sweeps
 * over the whole scene; a slow safety sweep catches children added deeper inside groups later).
 */
export class MatteWatcher {
  private queue: [THREE.Object3D, boolean][] = [];
  private roots = new Map<THREE.Object3D, boolean>();
  private sweepAt = 0;
  /** smooth: the root's textures keep linear magnification (the viewmodel) instead of the world's texture crunch */
  watch(root: THREE.Object3D, smooth = false): void {
    if (this.roots.has(root)) return;
    this.roots.set(root, smooth);
    this.queue.push([root, smooth]);
    root.addEventListener('childadded', (e) => { this.queue.push([(e as unknown as { child: THREE.Object3D }).child, smooth]); });
  }
  flush(frame: number, aniso: number): void {
    if (frame >= this.sweepAt) { this.sweepAt = frame + 900; for (const [r, sm] of this.roots) this.queue.push([r, sm]); }
    while (this.queue.length) { const [o, sm] = this.queue.pop()!; mattePass(o, aniso, sm); }
  }
}

/** apply the matte model to every not-yet-seen material under root */
export function mattePass(root: THREE.Object3D, aniso = 8, smooth = false): number {
  let n = 0;
  root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh && !(o as THREE.SkinnedMesh).isSkinnedMesh) return;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const m of mats) if (m && !done.has(m)) { matteOne(m, o, aniso, smooth); n++; }
  });
  return n;
}
