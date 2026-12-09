// Grosnez's materials: Poly Haven photo-scanned PBR sets (CC0: albedo with the scan's AO, normal, roughness; see
// tools/blender/town/fetch_textures.py) at the game's realistic low-poly density (~192 px/m), through the shared
// texture crunch (src/gfx/crunch.ts). Every town material shares one shader
// patch: soft large-scale variation (paint that faded unevenly), road grime and rain splash darkening the bottom 60 cm
// of walls, sky reflections from the renderer's sky probe (G.uSkyProbe) with a Fresnel term (the materials have no
// environment map of their own), and on the asphalt the damp of the last rain: darker, smoother, puddles that mirror
// the sky. UVs are in metres; each texture repeats at its real-world size.
import * as THREE from 'three';
import { loadTex } from '../../gfx/tex';
import { G } from '../../gfx/globals';
import { crunchTexture } from '../../gfx/crunch';

/** real-world size (m) of each texture in public/assets/textures/town */
const TILE: Record<string, number> = {
  asphalt: 3, sidewalk: 1.8, apron: 3, lot: 2.12, clapboard: 1, boards: 1.8, siding_old: 1.57, brick: 2, shingles: 3,
  tin: 2.7, tin_rust: 2, shutter: 2,
};

export interface TownMatDef {
  tex?: string; normal?: string; tile?: number; color?: THREE.ColorRepresentation; rough?: number; metal?: number;
  emissive?: THREE.ColorRepresentation; side?: THREE.Side; polygonOffset?: number; transparent?: boolean;
  /** 0..1 large-scale variation strength (default 0.5) */
  mottle?: number; normalScale?: number; vertexColors?: boolean;
  /** 0..1 damp ground and puddles (asphalt) */
  wet?: number;
  /** strength of the sky reflection (default 1; glossy paint and glass more) */
  spec?: number;
  /** use the scan's roughness map (default: when there is a texture) */
  roughMap?: boolean;
  /** only the scan's relief (normal, roughness): a flat paint colour over it (road markings) */
  mapless?: boolean;
}

/** every material the town builder can ask for by name */
export const TOWN_MATS: Record<string, TownMatDef> = {
  asphalt: { tex: 'asphalt', rough: 1, polygonOffset: -2, mottle: 0.4, wet: 0.5 },
  hwy_asphalt: { tex: 'asphalt', rough: 1, polygonOffset: -2, color: 0xd8d2c8, mottle: 0.5, wet: 0.4 },
  sidewalk: { tex: 'sidewalk', rough: 0.9, mottle: 0.5 },
  curb: { tex: 'sidewalk', rough: 0.9, color: 0xc8c4bc, mottle: 0.3 },
  apron: { tex: 'apron', rough: 0.85, polygonOffset: -2, mottle: 0.5 },
  lot: { tex: 'lot', rough: 1, polygonOffset: -2, color: 0xb8ad98, mottle: 0.8 },
  grass: { tex: '../terrain_hd/grass_albedo.jpg', normal: '../terrain_hd/grass_normal.jpg', tile: 2.5, rough: 1, polygonOffset: -2, color: 0xffffff, mottle: 0.6, roughMap: false },
  clap_red: { tex: 'clapboard_red', normal: 'clapboard', rough: 0.82 },
  clap_cream: { tex: 'clapboard_cream', normal: 'clapboard', rough: 0.82 },
  clap_green: { tex: 'clapboard_green', normal: 'clapboard', rough: 0.82 },
  clap_mustard: { tex: 'clapboard_mustard', normal: 'clapboard', rough: 0.82 },
  clap_blue: { tex: 'clapboard', rough: 0.82 },
  boards: { tex: 'boards', rough: 0.8, color: 0xf2efe6 },
  siding_old: { tex: 'siding_old', rough: 0.95 },
  brick: { tex: 'brick', rough: 0.9 },
  shingles: { tex: 'shingles', rough: 0.95, normalScale: 1.2 },
  tin: { tex: 'tin', rough: 0.55, metal: 0.45 },
  tin_rust: { tex: 'tin_rust', rough: 0.75, metal: 0.25 },
  shutter: { tex: 'shutter', rough: 0.6, metal: 0.3 },
  // painted trim, frames and doors: the clapboard's grain under a solid coat
  trim_white: { tex: 'clapboard_cream', normal: 'clapboard', tile: 3, rough: 0.6, color: 0xfff8ec, mottle: 0.4 },
  trim_red: { tex: 'clapboard_red', normal: 'clapboard', tile: 3, rough: 0.6, color: 0xffe0d8, mottle: 0.4 },
  trim_green: { tex: 'clapboard_green', normal: 'clapboard', tile: 3, rough: 0.6, mottle: 0.4 },
  trim_brown: { tex: 'siding_old', tile: 3, rough: 0.7, color: 0x9a7a60, mottle: 0.4 },
  door_wood: { tex: 'siding_old', tile: 2, rough: 0.7, color: 0xb08a6a, mottle: 0.3 },
  concrete: { tex: 'apron', rough: 0.9, color: 0xd8d2c8, mottle: 0.5 },
  canopy: { tex: 'apron', rough: 0.5, color: 0xf2eee6, mottle: 0.2 },
  steel: { tex: 'tin', tile: 2, rough: 0.45, metal: 0.7, color: 0x9aa0a4, mottle: 0.2 },
  steel_dark: { tex: 'tin', tile: 2, rough: 0.5, metal: 0.6, color: 0x46494c, mottle: 0.2 },
  paint_white: { tex: 'asphalt', mapless: true, rough: 0.8, color: 0xc9c5ba, polygonOffset: -4, mottle: 0.8, wet: 0.5 },
  paint_yellow: { tex: 'asphalt', mapless: true, rough: 0.8, color: 0xc99a2e, polygonOffset: -4, mottle: 0.8, wet: 0.5 },
  rubber: { rough: 0.9, color: 0x1e1c1a, mottle: 0 },
  wire: { rough: 0.6, color: 0x1a1816, mottle: 0 },
  stone: { tex: '../building/fieldstone_albedo.png', normal: '../building/fieldstone_normal.png', tile: 2, rough: 0.9, roughMap: false },
};

const cache = new Map<string, THREE.MeshStandardMaterial>();
/** a shared uniform: the town's ground height (dirt and splash on the walls key off it) */
export const uTownGround = { value: 0 };

/** a town texture: colour (sRGB), or a data map (linear) with suffix '_n' (normal, the default) or '_r' (roughness) */
function townTex(name: string, data: boolean, tile: number, suffix = '_n'): THREE.Texture {
  const path = name.startsWith('../') ? name.slice(3) : `town/${name}${data ? suffix : ''}.jpg`;
  const t = loadTex(path, { repeat: true, srgb: !data });
  t.repeat.set(1 / tile, 1 / tile);
  // the shared texture crunch (src/gfx/crunch.ts): nearest up close, trilinear + anisotropic far; the town's scans
  // are made at ~192 px/m (tools/blender/town/fetch_textures.py), so tell it their density
  const px = name.startsWith('../') ? 0 : Math.min(512, Math.max(128, 2 ** Math.round(Math.log2(tile * 192))));
  return crunchTexture(t, px ? px / tile : undefined);
}

/** GLSL: the renderer's equirect sky probe in a direction (linear HDR) */
export const PROBE_GLSL = /* glsl */`
uniform sampler2D tTownProbe;
vec3 townProbe(vec3 d) {
  vec2 uv = vec2(atan(d.z, d.x) / 6.2831853 + 0.5, asin(clamp(d.y, -1.0, 1.0)) / 3.14159265 + 0.5);
  return texture2D(tTownProbe, uv).rgb;
}`;

/**
 * the town patch: large-scale variation, ground grime, the damp street, and sky reflections (Fresnel-weighted probe
 * lookups added to the indirect specular, blurred toward the horizon colour as the surface gets rougher)
 */
export function patchTown(m: THREE.MeshStandardMaterial, mottle: number, wet = 0, spec = 1): void {
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uMottle = { value: mottle };
    sh.uniforms.uTownGround = uTownGround;
    sh.uniforms.tTownProbe = G.uSkyProbe;
    sh.uniforms.uTownWet = { value: wet };
    sh.uniforms.uRainWet = G.uWet;
    sh.uniforms.uSkyHorC = G.uSkyHor;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vTownW;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvTownW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vTownW; uniform float uMottle; uniform float uTownGround; uniform float uTownWet; uniform float uRainWet; uniform vec3 uSkyHorC;
${PROBE_GLSL}
float tHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float tNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(tHash(i), tHash(i + vec2(1, 0)), f.x), mix(tHash(i + vec2(0, 1)), tHash(i + vec2(1, 1)), f.x), f.y); }
float townPuddle = 0.0;`)
      .replace('#include <map_fragment>', `#include <map_fragment>
{
  vec2 q = vTownW.xz * 0.21 + vTownW.y * 0.13;
  float n = tNoise(q) * 0.6 + tNoise(q * 2.7 + 3.1) * 0.4;
  diffuseColor.rgb *= mix(1.0, 0.9 + 0.2 * n, uMottle);
  float h = vTownW.y - uTownGround;
  float grime = (1.0 - smoothstep(0.05, 0.65 + 0.25 * tNoise(vTownW.xz * 3.0 + vTownW.y), h)) * step(0.02, h);
  diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.62, 0.56, 0.5), grime * 0.5);
  // the damp street: a darker film everywhere wet, standing water in the low patches (puddles)
  float wetAmt = clamp(uTownWet + uRainWet * 0.6, 0.0, 1.0);
  if (wetAmt > 0.0) {
    float pn = tNoise(vTownW.xz * 0.23 + 7.0) * 0.65 + tNoise(vTownW.xz * 0.9) * 0.35;
    // standing water only in the lowest few patches: dark, smooth, the sky in it
    townPuddle = smoothstep(0.8 - 0.04 * wetAmt, 0.83 - 0.04 * wetAmt, pn) * min(1.0, wetAmt * 1.4);
    diffuseColor.rgb *= mix(1.0, 0.72, wetAmt * 0.6) * mix(1.0, 0.35, townPuddle);
  }
}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = mix(roughnessFactor, roughnessFactor * (1.0 - 0.35 * clamp(uTownWet + uRainWet * 0.6, 0.0, 1.0)), 1.0);
roughnessFactor = mix(roughnessFactor, 0.04, townPuddle);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
normal = normalize(mix(normal, normalize(vNormal), townPuddle * 0.92));`)
      .replace('#include <aomap_fragment>', `{
  // sky reflections (Fresnel), sharper on smooth surfaces, the horizon colour when rough
  vec3 nW = inverseTransformDirection(normal, viewMatrix);
  vec3 vW = normalize(vTownW - cameraPosition);
  vec3 rW = reflect(vW, nW);
  rW.y = abs(rW.y) * 0.85 + 0.03;
  float ndv = clamp(dot(nW, -vW), 0.0, 1.0);
  float fres = 0.04 + 0.96 * pow(1.0 - ndv, 5.0);
  float gloss = (1.0 - roughnessFactor) * (1.0 - roughnessFactor);
  vec3 env = mix(uSkyHorC, townProbe(rW), gloss);
  // the probe holds only the sky (no buildings, no trees): keep it a reflection, not a mirror
  reflectedLight.indirectSpecular += env * fres * gloss * ${spec.toFixed(2)} * mix(1.0, 0.28, townPuddle);
}
#include <aomap_fragment>`);
  };
  m.customProgramCacheKey = () => `town:${mottle.toFixed(2)}:${wet.toFixed(2)}:${spec.toFixed(2)}`;
}

export function townMat(name: string): THREE.MeshStandardMaterial {
  let m = cache.get(name);
  if (m) return m;
  const d = TOWN_MATS[name];
  if (!d) throw new Error(`no town material ${name}`);
  const tile = d.tile ?? TILE[d.tex ?? ''] ?? 1;
  const useRough = d.tex && (d.roughMap ?? !d.tex.startsWith('../'));
  m = new THREE.MeshStandardMaterial({
    name: `town_${name}`,
    map: d.tex && !d.mapless ? townTex(d.tex, false, tile) : null,
    normalMap: d.tex ? townTex(d.normal ?? d.tex, true, tile) : null,
    roughnessMap: useRough ? townTex(baseOf(d.normal ?? d.tex!), true, tile, '_r') : null,
    color: d.color ?? 0xffffff, roughness: d.rough ?? 0.85, metalness: d.metal ?? 0, side: d.side ?? THREE.FrontSide,
    vertexColors: d.vertexColors ?? false,
  });
  if (d.normal?.startsWith('../')) m.normalMap = townTex(d.normal, true, tile);
  if (d.normalScale) m.normalScale.set(d.normalScale, d.normalScale);
  if (d.polygonOffset) { m.polygonOffset = true; m.polygonOffsetFactor = d.polygonOffset; m.polygonOffsetUnits = d.polygonOffset; }
  patchTown(m, d.mottle ?? 0.5, d.wet ?? 0, d.spec ?? 1);
  cache.set(name, m);
  return m;
}
/** the scan a recoloured texture came from (its roughness map is shared) */
const baseOf = (t: string) => t.replace(/_(red|cream|green|mustard)$/, '');

/** a material from a painted canvas (signs, posters, window interiors); glow = emissive at dusk */
export function canvasMat(c: HTMLCanvasElement, o: { rough?: number; glow?: number; alpha?: boolean; day?: number; glass?: boolean; gloss?: number } = {}): THREE.MeshStandardMaterial {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  // lettered signs stay smooth (text); the rooms behind the shop glass take the crunch like the walls around them
  if (o.glass) crunchTexture(t); else { t.userData.keepSmooth = true; t.magFilter = THREE.NearestFilter; } // r11-fonts: pixel lettering stays hard up close (mipmapped far)
  const m = new THREE.MeshStandardMaterial({ map: t, roughness: o.glass ? 0.04 : o.rough ?? 0.75, transparent: !!o.alpha, alphaTest: o.alpha ? 0.5 : 0 });
  const glow = o.glow ?? 0, day = o.day ?? 0.08;
  // glass (shop windows): the room behind is only what the reflection lets through; painted signs: a little gloss
  const refl = o.glass ? 1.6 : o.gloss ?? 0.35;
  if (glow) { m.emissiveMap = t; m.emissive.setRGB(1, 1, 1); }
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uDark = G.uDarkness;
    sh.uniforms.tTownProbe = G.uSkyProbe;
    sh.uniforms.uSkyHorC = G.uSkyHor;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vTownW;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvTownW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uDark; uniform vec3 uSkyHorC; varying vec3 vTownW;
${PROBE_GLSL}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
totalEmissiveRadiance *= ${glow.toFixed(2)} * mix(${day.toFixed(2)}, 1.0, smoothstep(0.08, 0.5, uDark));`)
      .replace('#include <aomap_fragment>', `{
  vec3 nW = inverseTransformDirection(normal, viewMatrix);
  vec3 vW = normalize(vTownW - cameraPosition);
  vec3 rW = reflect(vW, nW); rW.y = abs(rW.y) * 0.85 + 0.03;
  float ndv = clamp(dot(nW, -vW), 0.0, 1.0);
  float fres = 0.04 + 0.96 * pow(1.0 - ndv, 5.0);
  float gloss = (1.0 - roughnessFactor) * (1.0 - roughnessFactor);
  reflectedLight.indirectSpecular += mix(uSkyHorC, townProbe(rW), gloss) * fres * gloss * ${refl.toFixed(2)};
  ${o.glass ? '// what the glass reflects, it does not let through\n  reflectedLight.indirectDiffuse *= 1.0 - fres; reflectedLight.directDiffuse *= 1.0 - fres;' : ''}
}
#include <aomap_fragment>`);
  };
  m.customProgramCacheKey = () => `towncanvas:${glow}:${day}:${refl}:${o.glass ? 1 : 0}`;
  return m;
}
