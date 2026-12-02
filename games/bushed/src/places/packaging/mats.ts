// Materials for the packaging atlas (public/assets/textures/packaging, made by tools/make_packaging.py):
//   pk        printed packaging: colour + normal (folds, crinkle, embossing, paper tooth) + roughness / metalness
//             (G / B of pack_orm: varnished tinplate, gold ink, matte kraft, glossy film) with a store-interior
//             reflection probe so tins and film catch light the way they do on a real shelf
//   pk_ds     the same, double sided (bag tops, film, leaves)
//   pk_glass_amber / pk_glass_clear / pk_glass_green, pk_oil, pk_film, pk_jam: glass, PET and cling film
// Texture crunch (art direction v3): Nearest up close, mipmapped and anisotropic at distance (// r7-crunch). High and
// ultra load the 2048 colour atlas, low and medium the 1024 one.
import * as THREE from 'three';
import { loadTex } from '../../gfx/tex';
import { G } from '../../gfx/globals';
import { defineMat } from '../kit';
import { storedQuality } from '../../game/quality';

let done = false;
let env: THREE.CubeTexture | null = null;

function qualityHigh(): boolean {
  let q: string | null = null;
  try { q = new URLSearchParams(location.search).get('quality'); } catch { /* no location */ }
  q = q ?? storedQuality() ?? 'high';
  return q === 'high' || q === 'ultra';
}

/** a small painted cube of a general store's interior (warm lamps overhead, wood, a bright window, stocked shelves) */
export function packagingEnv(): THREE.CubeTexture {
  if (env) return env;
  const N = 64;
  const face = (paint: (g: CanvasRenderingContext2D) => void): HTMLCanvasElement => {
    const c = document.createElement('canvas');
    c.width = c.height = N;
    paint(c.getContext('2d')!);
    return c;
  };
  const wall = (g: CanvasRenderingContext2D, win: boolean, shelves: boolean) => {
    const gr = g.createLinearGradient(0, 0, 0, N);
    gr.addColorStop(0, '#6a5442'); gr.addColorStop(0.55, '#4a3626'); gr.addColorStop(1, '#2a1e16');
    g.fillStyle = gr; g.fillRect(0, 0, N, N);
    if (shelves) {
      const cols = ['#a83a2a', '#d8b04a', '#2a4a7a', '#e8e0c8', '#3a6a3a', '#7a2a1a'];
      for (let r = 0; r < 4; r++) for (let i = 0; i < 16; i++) { g.fillStyle = cols[(i * 7 + r * 3) % cols.length]; g.fillRect(i * 4, 14 + r * 11, 3, 7); }
    }
    if (win) {
      const w = g.createRadialGradient(N * 0.5, N * 0.38, 2, N * 0.5, N * 0.38, N * 0.4);
      w.addColorStop(0, '#fff6e0'); w.addColorStop(0.5, '#d8d4c8'); w.addColorStop(1, 'rgba(120,110,100,0)');
      g.fillStyle = w; g.fillRect(0, 0, N, N);
    }
  };
  const ceil = (g: CanvasRenderingContext2D) => {
    g.fillStyle = '#3a2a1e'; g.fillRect(0, 0, N, N);
    for (const [x, y] of [[0.3, 0.4], [0.7, 0.6]]) {
      const l = g.createRadialGradient(N * x, N * y, 1, N * x, N * y, N * 0.3);
      l.addColorStop(0, '#fffbe8'); l.addColorStop(0.25, '#ffd890'); l.addColorStop(1, 'rgba(60,40,20,0)');
      g.fillStyle = l; g.fillRect(0, 0, N, N);
    }
  };
  const floor = (g: CanvasRenderingContext2D) => { g.fillStyle = '#2e2218'; g.fillRect(0, 0, N, N); g.fillStyle = '#3a2a1e'; for (let i = 0; i < N; i += 8) g.fillRect(0, i, N, 3); };
  env = new THREE.CubeTexture([
    face((g) => wall(g, true, false)), face((g) => wall(g, false, true)),
    face(ceil), face(floor),
    face((g) => wall(g, false, true)), face((g) => wall(g, false, false)),
  ]);
  env.colorSpace = THREE.SRGBColorSpace;
  env.needsUpdate = true;
  return env;
}

/** env reflections fade at night (the probe is a lit store) */
function nightAware(m: THREE.MeshStandardMaterial, irr = 0.45): THREE.MeshStandardMaterial {
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uDarkness = G.uDarkness;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uDarkness;')
      .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
      #if defined( USE_ENVMAP )
        radiance *= 1.0 - 0.75 * uDarkness;
        iblIrradiance *= ${irr.toFixed(2)} * (1.0 - 0.8 * uDarkness);
      #endif`);
  };
  m.customProgramCacheKey = () => `pk_night_${irr}`;
  return m;
}

/** give a loaded material (scans, PBR store surfaces) the store-probe reflections that fade at night */
export function envLit<T extends THREE.MeshStandardMaterial>(m: T, irr = 0.45, intensity = 0.8): T {
  m.envMap = packagingEnv();
  m.envMapIntensity = intensity;
  nightAware(m, irr);
  m.needsUpdate = true;
  return m;
}

/** r7-crunch (art direction v3, until src/gfx/crunch.ts lands): mildly pixelated texels up close (Nearest
 *  magnification), mipmapped and anisotropic with distance so nothing shimmers */
export function crunchTex<T extends THREE.Texture>(t: T): T {
  t.magFilter = THREE.NearestFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}

/** the packaging atlas: 2048 (about 1350 px per metre of label) on high and ultra, 1024 on low and medium. Denser
 *  than the 128-256 px/m of the world so brand names stay readable at arm's length; still visibly texel-crisp. */
export function packTex(): { map: THREE.Texture; normal: THREE.Texture; orm: THREE.Texture } {
  const hi = qualityHigh();
  return {
    map: crunchTex(loadTex(hi ? 'packaging/pack_2k.jpg' : 'packaging/pack_1k.jpg', { nearest: true, aniso: 8 })), // r7-crunch
    normal: crunchTex(loadTex('packaging/pack_n.jpg', { nearest: true, srgb: false, aniso: 4 })), // r7-crunch
    orm: crunchTex(loadTex('packaging/pack_orm.jpg', { nearest: true, srgb: false, aniso: 4 })), // r7-crunch
  };
}

/** register the packaging materials (idempotent) */
export function ensurePackMats(): void {
  if (done) return;
  done = true;
  const t = packTex();
  const e = packagingEnv();
  const pk = (name: string, side: THREE.Side) => nightAware(new THREE.MeshStandardMaterial({
    name, map: t.map, normalMap: t.normal, normalScale: new THREE.Vector2(1.15, 1.15), roughnessMap: t.orm, metalnessMap: t.orm,
    roughness: 1, metalness: 1, envMap: e, envMapIntensity: 0.9, side,
  }));
  defineMat('pk', pk('pack', THREE.FrontSide));
  defineMat('pk_ds', pk('pack_ds', THREE.DoubleSide));
  const glass = (name: string, color: number, opacity: number, extra: Partial<THREE.MeshStandardMaterialParameters> = {}) => nightAware(new THREE.MeshStandardMaterial({
    name, color, roughness: 0.06, metalness: 0, envMap: e, envMapIntensity: 1.5, transparent: opacity < 1, opacity, depthWrite: opacity >= 0.6, ...extra,
  }), 0.3);
  defineMat('pk_glass_amber', glass('pack_glass_amber', 0x2c1204, 1, { roughness: 0.05, envMapIntensity: 2.2 }));
  defineMat('pk_glass_green', glass('pack_glass_green', 0x1e3a1a, 1));
  defineMat('pk_glass_clear', glass('pack_glass_clear', 0xe8f0ec, 0.2));
  defineMat('pk_oil', glass('pack_oil', 0xe0a828, 0.82, { roughness: 0.12 }));
  defineMat('pk_film', glass('pack_film', 0xffffff, 0.16, { roughness: 0.15, side: THREE.DoubleSide }));
  defineMat('pk_jam', glass('pack_jam', 0x2a0c28, 1, { roughness: 0.2 }));
  defineMat('pk_pickle', glass('pack_pickle', 0x6a7a2a, 1, { roughness: 0.25 }));
}
