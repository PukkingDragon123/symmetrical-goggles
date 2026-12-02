// Grosnez's materials: Poly Haven scans (CC0) given a painted look offline (tools/blender/town/fetch_textures.py:
// a Kuwahara filter turns photo grain into brush-like patches), full-resolution and trilinear/anisotropic here.
// Every town material shares one shader patch: big soft colour mottling (paint that faded unevenly), road grime and
// rain splash darkening the bottom 60 cm of walls, and the lit windows of the town as dusk comes on (G.uDarkness).
// UVs are in metres; each texture repeats at its real-world size.
import * as THREE from 'three';
import { loadTex } from '../../gfx/tex';
import { G } from '../../gfx/globals';

/** real-world size (m) of each texture in public/assets/textures/town */
const TILE: Record<string, number> = {
  asphalt: 3, sidewalk: 1.8, apron: 3, lot: 2.12, clapboard: 1, boards: 1.8, siding_old: 1.57, brick: 2, shingles: 3,
  tin: 2.7, tin_rust: 2, shutter: 2,
};

export interface TownMatDef {
  tex?: string; normal?: string; tile?: number; color?: THREE.ColorRepresentation; rough?: number; metal?: number;
  emissive?: THREE.ColorRepresentation; side?: THREE.Side; polygonOffset?: number; transparent?: boolean;
  /** 0..1 mottling strength (default 1) */
  mottle?: number; normalScale?: number; vertexColors?: boolean;
}

/** every material the town builder can ask for by name */
export const TOWN_MATS: Record<string, TownMatDef> = {
  asphalt: { tex: 'asphalt', rough: 0.92, polygonOffset: -2, mottle: 0.6 },
  hwy_asphalt: { tex: 'asphalt', rough: 0.95, polygonOffset: -2, color: 0xd8d2c8, mottle: 0.8 },
  sidewalk: { tex: 'sidewalk', rough: 0.9, mottle: 0.5 },
  curb: { tex: 'sidewalk', rough: 0.9, color: 0xc8c4bc, mottle: 0.3 },
  apron: { tex: 'apron', rough: 0.85, polygonOffset: -2, mottle: 0.5 },
  lot: { tex: 'lot', rough: 1, polygonOffset: -2, color: 0xb8ad98, mottle: 0.8 },
  grass: { tex: '../terrain/grass_albedo.png', normal: '../terrain/grass_normal.png', tile: 2.5, rough: 1, polygonOffset: -2, color: 0xc8d0a0, mottle: 1 },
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
  paint_white: { rough: 0.7, color: 0xe8e4d8, polygonOffset: -4, mottle: 0.7 },
  paint_yellow: { rough: 0.7, color: 0xd8a830, polygonOffset: -4, mottle: 0.7 },
  rubber: { rough: 0.9, color: 0x1e1c1a, mottle: 0 },
  wire: { rough: 0.6, color: 0x1a1816, mottle: 0 },
  stone: { tex: '../building/fieldstone_albedo.png', normal: '../building/fieldstone_normal.png', tile: 2, rough: 0.9 },
};

const cache = new Map<string, THREE.MeshStandardMaterial>();
/** a shared uniform: the town's ground height (dirt and splash on the walls key off it) */
export const uTownGround = { value: 0 };

function townTex(name: string, normal: boolean, tile: number): THREE.Texture {
  const path = name.startsWith('../') ? name.slice(3) : `town/${name}${normal ? '_n' : ''}.jpg`;
  const t = loadTex(path, { repeat: true, srgb: !normal });
  t.repeat.set(1 / tile, 1 / tile);
  return t;
}

/** the painterly patch: mottling, ground grime, window glow */
export function patchTown(m: THREE.MeshStandardMaterial, mottle: number): void {
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uMottle = { value: mottle };
    sh.uniforms.uTownGround = uTownGround;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vTownW;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvTownW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vTownW; uniform float uMottle; uniform float uTownGround;
float tHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float tNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(tHash(i), tHash(i + vec2(1, 0)), f.x), mix(tHash(i + vec2(0, 1)), tHash(i + vec2(1, 1)), f.x), f.y); }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
{
  // big soft patches of faded and fresher paint, then grime splashed up the bottom of the walls
  vec2 q = vTownW.xz * 0.21 + vTownW.y * 0.13;
  float n = tNoise(q) * 0.6 + tNoise(q * 2.7 + 3.1) * 0.4;
  diffuseColor.rgb *= mix(1.0, 0.86 + 0.26 * n, uMottle);
  float h = vTownW.y - uTownGround;
  float grime = (1.0 - smoothstep(0.05, 0.65 + 0.25 * tNoise(vTownW.xz * 3.0 + vTownW.y), h)) * step(0.02, h);
  diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.62, 0.56, 0.5), grime * 0.55 * uMottle);
}`);
  };
  m.customProgramCacheKey = () => `town:${mottle.toFixed(2)}`;
}

export function townMat(name: string): THREE.MeshStandardMaterial {
  let m = cache.get(name);
  if (m) return m;
  const d = TOWN_MATS[name];
  if (!d) throw new Error(`no town material ${name}`);
  const tile = d.tile ?? TILE[d.tex ?? ''] ?? 1;
  m = new THREE.MeshStandardMaterial({
    name: `town_${name}`,
    map: d.tex ? townTex(d.tex, false, tile) : null,
    normalMap: d.tex ? townTex(d.normal ?? d.tex, true, tile) : null,
    color: d.color ?? 0xffffff, roughness: d.rough ?? 0.85, metalness: d.metal ?? 0, side: d.side ?? THREE.FrontSide,
    vertexColors: d.vertexColors ?? false,
  });
  if (d.normal?.startsWith('../')) m.normalMap = townTex(d.normal, true, tile);
  if (d.normalScale) m.normalScale.set(d.normalScale, d.normalScale);
  if (d.polygonOffset) { m.polygonOffset = true; m.polygonOffsetFactor = d.polygonOffset; m.polygonOffsetUnits = d.polygonOffset; }
  patchTown(m, d.mottle ?? 1);
  cache.set(name, m);
  return m;
}

/** a material from a painted canvas (signs, posters, window interiors); glow = emissive at dusk */
export function canvasMat(c: HTMLCanvasElement, o: { rough?: number; glow?: number; alpha?: boolean; day?: number } = {}): THREE.MeshStandardMaterial {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  const m = new THREE.MeshStandardMaterial({ map: t, roughness: o.rough ?? 0.75, transparent: !!o.alpha, alphaTest: o.alpha ? 0.5 : 0 });
  if (o.glow) {
    m.emissiveMap = t;
    m.emissive.setRGB(1, 1, 1);
    const glow = o.glow, day = o.day ?? 0.08;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uDark = G.uDarkness;
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uDark;')
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
totalEmissiveRadiance *= ${glow.toFixed(2)} * mix(${day.toFixed(2)}, 1.0, smoothstep(0.08, 0.5, uDark));`);
    };
    m.customProgramCacheKey = () => `townglow:${glow}:${day}`;
  }
  return m;
}
