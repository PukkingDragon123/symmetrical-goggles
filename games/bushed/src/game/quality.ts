// Quality presets. Picked automatically from the GPU on first run, changeable on the pause card.
// Runtime knobs apply at once (render scale, shadow map size and refresh, point-light shadows, fur shells, atmosphere
// steps, motion blur taps); the world's density, draw distance and terrain texture size apply at the next start.
//
// r10-look (ART DIRECTION v5, "Gacha Garage realism"): the default look is FULL NATIVE RESOLUTION with the Gacha
// Garage renderer's light (gg-latest src/core/renderer.js, ported into src/gfx/renderer.ts): the scene drawn into a 4x
// multisampled HDR target on High / Ultra (FXAA on Low / Medium), horizon-based ambient occlusion (GTAO) from the
// depth buffer, soft PCF sun shadows from a big map whose box follows you and leans toward where you look, bloom on
// real highlights only, eye adaptation, and the Gacha Garage grade: hue-true contrast round mid grey, a hint of warm
// highlights / cool shade, AgX with Blender's "punchy" look, a light lens vignette, almost no grain, then a
// contrast-adaptive sharpen and a triangular dither (no banding). Every texture is full resolution with trilinear
// mipmaps and anisotropic filtering (the texture crunch is OFF by default: src/gfx/crunch.ts). No pixel filter, no
// palette, no dither pattern, no ink.
// The round-9 pixel presentation survives only as hidden URL flags: '?pixel=N' (N >= 2 device pixels per art pixel),
// '?pixstyle=a|b|r', '?ink'; '?pixelart' is the rounds 1-6 look. Stored settings from round 9 (bushed.pixelsize2,
// bushed.crunch5, bushed.crunch) are no longer read, so no old player stays pixelated.
//
// Frame budgets (renderer.info with autoReset off, shadow passes included, measured at the cabin yard, the store and
// the deep forest): high and medium stay under 1500 draw calls and 6M triangles a frame, low under 900 calls and 3M.
//
// Motion blur (camera + per-object, see src/gfx/renderer.ts) is a player setting, OFF by default (r10-look: as in
// Gacha Garage, where the lens is off in play; a crisp full-resolution picture; stored under a new key so round 9's
// stored "on" does not carry over):
//   motionBlur.on / motionBlur.strength (0..2) are read by the renderer every frame; setMotionBlur() changes and
//   stores them (localStorage 'bushed.motionblur2'). Settings UI hook: a checkbox -> setMotionBlur({ on }) and a
//   slider 0..2 -> setMotionBlur({ strength }).
import * as THREE from 'three';

export type QualityName = 'low' | 'medium' | 'high' | 'ultra';

export interface Quality {
  name: QualityName;
  /** screen pixels per internal pixel (the opt-in pixel-art look only) */
  pixel: number;
  /** full-resolution look: internal resolution as a fraction of the drawing buffer (upscaled with FXAA) */
  renderScale: number;
  /** most device pixels per CSS pixel the drawing buffer uses (HiDPI screens) */
  maxDpr: number;
  /** terrain layer texture size (px; the photoreal HD set is 1024) */
  terrainTex: number;
  /** screen-space ambient occlusion strength (0 = off: the low preset) */
  ao: number;
  shadowMap: number;
  /** sun shadows re-render every N frames */
  shadowEvery: number;
  /** point / spot lights (fire, lamps, headlights) cast shadows */
  lampShadows: boolean;
  /** shadowed point lights (6-face cubes) refreshed per frame, round robin, nearest first (0 = none) */
  lampCubesPerFrame: number;
  /** lamps farther than this (m) keep their last shadow map */
  lampShadowDist: number;
  forest: { lod0: number; lod1: number; far: number; shadow: number; density: number };
  ground: number;
  /** ground cover (ferns, shrubs, rocks, logs) casts sun shadows within this distance (m) */
  groundShadow: number;
  /** fur shell multiplier (0 = no fur shells) */
  fur: number;
  /** ray-march steps of the half-res atmosphere (god rays, mist) */
  atmoSteps: number;
  /** most motion blur taps per pixel (fewer on short streaks) */
  blurTaps: number;
  /** r10-look: samples of the scene's multisampled HDR target (0 = none: FXAA in the last pass instead) */
  msaa: number;
  /** r10-look: the most pixels a frame is drawn at (a 4K / HiDPI screen renders about this many, scaled up) */
  maxPx: number;
  /** r10-look: ambient occlusion: horizon directions per pixel (GTAO) and the fraction of the resolution it runs at */
  aoDirs: number;
  aoScale: number;
  /** r10-look: soft-shadow kernel radius (shadow-map texels) and PCF taps (only the penumbra pays for the extra taps) */
  shadowSoft: number;
  shadowTaps: number;
  /** r10-look: the finishing contrast-adaptive sharpen (0..1) */
  sharp: number;
}

export const QUALITY: Record<QualityName, Quality> = {
  // r10-look: native resolution everywhere above Low (HiDPI capped by maxDpr / maxPx); MSAA 4x on High / Ultra; sun
  // shadows 4096 on High (2.9 cm texels over the 120 m box, like Gacha Garage's 2 cm), GTAO on Medium and up
  low: {
    name: 'low', pixel: 3, renderScale: 0.8, maxDpr: 1, terrainTex: 512, ao: 0, shadowMap: 2048, shadowEvery: 3, lampShadows: false, lampCubesPerFrame: 0, lampShadowDist: 0,
    forest: { lod0: 12, lod1: 40, far: 300, shadow: 22, density: 0.65 }, ground: 0.55, groundShadow: 0, fur: 0.4, atmoSteps: 8, blurTaps: 6,
    msaa: 0, maxPx: 1.2e6, aoDirs: 0, aoScale: 0.5, shadowSoft: 1.6, shadowTaps: 5, sharp: 0.5,
  },
  medium: {
    name: 'medium', pixel: 2, renderScale: 1, maxDpr: 1, terrainTex: 1024, ao: 0.6, shadowMap: 2048, shadowEvery: 2, lampShadows: true, lampCubesPerFrame: 0.34, lampShadowDist: 22,
    forest: { lod0: 18, lod1: 56, far: 420, shadow: 32, density: 0.85 }, ground: 0.95, groundShadow: 14, fur: 0.7, atmoSteps: 14, blurTaps: 10,
    msaa: 0, maxPx: 2.2e6, aoDirs: 2, aoScale: 0.5, shadowSoft: 1.8, shadowTaps: 8, sharp: 0.3,
  },
  high: {
    name: 'high', pixel: 2, renderScale: 1, maxDpr: 1.5, terrainTex: 1024, ao: 0.75, shadowMap: 4096, shadowEvery: 1, lampShadows: true, lampCubesPerFrame: 0.5, lampShadowDist: 30,
    forest: { lod0: 22, lod1: 68, far: 500, shadow: 40, density: 1 }, ground: 1.15, groundShadow: 22, fur: 1, atmoSteps: 18, blurTaps: 14,
    msaa: 4, maxPx: 3.7e6, aoDirs: 3, aoScale: 0.5, shadowSoft: 2.2, shadowTaps: 16, sharp: 0.2, // r10-look (polish): 16 taps, smooth penumbrae
  },
  ultra: {
    name: 'ultra', pixel: 2, renderScale: 1, maxDpr: 2, terrainTex: 1024, ao: 0.8, shadowMap: 4096, shadowEvery: 1, lampShadows: true, lampCubesPerFrame: 1, lampShadowDist: 40,
    forest: { lod0: 30, lod1: 90, far: 640, shadow: 56, density: 1.1 }, ground: 1.4, groundShadow: 32, fur: 1.2, atmoSteps: 24, blurTaps: 18,
    msaa: 4, maxPx: 8.4e6, aoDirs: 4, aoScale: 1, shadowSoft: 2.4, shadowTaps: 16, sharp: 0.15,
  },
};

let guessed: QualityName | null = null;
/** a first guess from the GPU string (integrated / software GPUs start low) */
export function guessQuality(gl: THREE.WebGLRenderer): QualityName {
  const ctx = gl.getContext();
  const dbg = ctx.getExtension('WEBGL_debug_renderer_info');
  const r = String(dbg ? ctx.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : ctx.getParameter(ctx.RENDERER)).toLowerCase();
  let q: QualityName = 'high';
  if (/swiftshader|llvmpipe|software|basic render/.test(r)) q = 'low';
  else if (/intel|uhd|iris|adreno|mali|apple m1|vega 8|radeon\(tm\) graphics/.test(r)) q = 'medium';
  else if (/rtx (40|50)|rx 7[89]|rx 9/.test(r)) q = 'ultra';
  guessed = q;
  return q;
}

/** the preset the game is about to pick, before it exists (the same order as main.ts: ?quality=, stored, GPU guess) */
export function presetHint(): QualityName {
  try {
    const u = typeof location !== 'undefined' ? new URLSearchParams(location.search).get('quality') as QualityName | null : null;
    if (u && u in QUALITY) return u;
  } catch { /* no location */ }
  return storedQuality() ?? guessed ?? 'high';
}

const KEY = 'bushed.quality';
export function storedQuality(): QualityName | null {
  try { const q = localStorage.getItem(KEY) as QualityName | null; return q && q in QUALITY ? q : null; } catch { return null; }
}
export function storeQuality(q: QualityName): void { try { localStorage.setItem(KEY, q); } catch { /* ignore */ } }

let applied: Quality | null = null;
/**
 * the preset in use: the game's (window.__game.quality), else the last one applied with applyRuntime, else the one
 * main.ts is about to pick (presetHint), else high. Lets the renderer, forest and ground cover read knobs main.ts does not pass.
 */
export function currentQuality(): Quality {
  const g = (globalThis as unknown as { __game?: { quality?: Quality } }).__game;
  return g?.quality ?? applied ?? QUALITY[presetHint()] ?? QUALITY.high;
}

/** apply the runtime knobs to a scene */
export function applyRuntime(q: Quality, gl: THREE.WebGLRenderer, scene: THREE.Scene, sun: THREE.DirectionalLight): void {
  applied = q;
  // r10-look: the preset's soft-shadow radius (texels of the map; the GG kernel, gfx/shadowkernel.ts)
  if (!look.pixelArt) sun.shadow.radius = q.shadowSoft ?? 2.2;
  if (sun.shadow.mapSize.x !== q.shadowMap) {
    sun.shadow.mapSize.set(q.shadowMap, q.shadowMap);
    sun.shadow.map?.dispose();
    (sun.shadow as unknown as { map: THREE.WebGLRenderTarget | null }).map = null;
  }
  scene.traverse((o) => {
    const l = o as THREE.Light & { isPointLight?: boolean; isSpotLight?: boolean };
    if (!(l.isPointLight || l.isSpotLight)) return;
    if (l.userData.wantsShadow === undefined) l.userData.wantsShadow = l.castShadow;
    l.castShadow = q.lampShadows && !!l.userData.wantsShadow;
  });
  void gl;
}

// ------------------------------------------------------------------------------------------------ motion blur
export interface MotionBlurSettings {
  /** off by default (r10-look) */
  on: boolean;
  /** 0..2: 1 = a 1/40 s shutter (strong, cinematic), 2 = twice that */
  strength: number;
}

const MB_KEY = 'bushed.motionblur2'; // r10-look: a new key (the default changed to off)
/** live settings, read by the renderer every frame */
export const motionBlur: MotionBlurSettings = { on: false, strength: 1 };
try {
  const s = JSON.parse(localStorage.getItem(MB_KEY) ?? 'null') as Partial<MotionBlurSettings> | null;
  if (s && typeof s.on === 'boolean') motionBlur.on = s.on;
  if (s && typeof s.strength === 'number' && isFinite(s.strength)) motionBlur.strength = Math.max(0, Math.min(2, s.strength));
} catch { /* defaults */ }

/** change (and remember) the motion blur settings: the settings UI's checkbox and strength slider call this */
export function setMotionBlur(p: Partial<MotionBlurSettings>): MotionBlurSettings {
  if (typeof p.on === 'boolean') motionBlur.on = p.on;
  if (typeof p.strength === 'number' && isFinite(p.strength)) motionBlur.strength = Math.max(0, Math.min(2, p.strength));
  try { localStorage.setItem(MB_KEY, JSON.stringify(motionBlur)); } catch { /* ignore */ }
  return motionBlur;
}

// ------------------------------------------------------------------------------------------------ the look
// r10-look: the default is the full-resolution realistic look (see the top of this file). The round-9 pixel
// presentation (low internal resolution at an integer pixel size, nearest upscale, palette / dither / banding / ink in
// the composite, crunched textures) is a hidden opt-in only:
//   look.pixelSize  device pixels per art pixel: 0 or 1 = native resolution (the default); 2..6 turns the pixel
//                   presentation on, from the URL only ('?pixel=N'): nothing stored is read (round 9's
//                   'bushed.pixelsize2' is ignored, so nobody keeps the old chunky look), and the settings' old "Pixel
//                   size" slider (setPixelSize) no longer switches it on
//   look.style      the pixel presentation's post: 'R' photo-real, 'A' subtler / 'B' stronger stylised ('?pixstyle=')
//   look.ink        1 px ink outlines in the pixel presentation ('?ink'; never in the default look)
//   look.smooth     true unless the pixel presentation is on (kept for code that still reads it)
//   look.pixelArt   the OLD opt-in pixel look of rounds 1-6 (its own hand-painted textures, '?pixelart'); unchanged
export interface LookSettings {
  /** opt-in: the old pixel-art filter (low internal resolution, nearest texels, dither + posterise). Off by default */
  pixelArt: boolean;
  /** the full-resolution look (r10-look: the default; false only while the pixel presentation is on) */
  smooth: boolean;
  /** device pixels per art pixel; 0 / 1 = native resolution (r10-look default), 2..6 = the pixel presentation */
  pixelSize: number;
  /** r9-look: the pixel presentation's post variant */
  style: 'A' | 'B' | 'R';
  /** r9-look: ink outlines in the pixel presentation ('?ink') */
  ink: boolean;
}

const LOOK_KEY = 'bushed.look2'; // (r10-look: a new key: an old stored opt-in to the rounds 1-6 pixel look is not kept)
/** live look settings, read by the renderer (every resize), the texture helpers and the matte pass (at load) */
export const look: LookSettings = { pixelArt: false, smooth: true, pixelSize: 0, style: 'R', ink: false };
try {
  const s = JSON.parse(localStorage.getItem(LOOK_KEY) ?? 'null') as Partial<LookSettings> | null;
  if (s && typeof s.pixelArt === 'boolean') look.pixelArt = s.pixelArt;
} catch { /* defaults */ }
try {
  if (typeof location !== 'undefined') {
    const u = new URLSearchParams(location.search);
    if (u.has('pixelart')) look.pixelArt = true;
    const ps = Number(u.get('pixel') ?? 0);
    if (u.has('pixel')) look.pixelSize = ps >= 1 && ps <= 6 ? Math.round(ps) : 0;
    const st = (u.get('pixstyle') ?? '').toUpperCase();
    if (st === 'A' || st === 'B' || st === 'R') { look.style = st; if (look.pixelSize < 2) look.pixelSize = 2; }
    if (u.has('ink')) look.ink = true;
    if (u.has('smooth')) look.pixelSize = 0;
  }
} catch { /* no location */ }
look.smooth = !(look.pixelSize >= 2) || look.pixelArt;

/** r9-look: true while the pixel presentation is on (r10-look: only by the hidden opt-in, never by default) */
export function pixelPresentation(): boolean { return !look.pixelArt && look.pixelSize >= 2; }

/** device pixels per art pixel for a window this many CSS pixels tall: r10-look 1 (native) unless opted in */
export function pixelSizeFor(cssHeight: number): number {
  void cssHeight;
  return look.pixelSize >= 2 ? look.pixelSize : 1;
}

/** r10-look: the old settings slider's hook. The pixel presentation is a hidden URL opt-in now ('?pixel=N'), so this
 * changes nothing and stores nothing; it returns the pixel size in use (1 = native resolution) */
export function setPixelSize(n: number): number {
  void n;
  return pixelSizeFor(0);
}

/** change (and remember) the look; call game.onResize() after it so the renderer picks the new resolution */
export function setPixelLook(p: Partial<LookSettings>): LookSettings {
  if (typeof p.pixelArt === 'boolean') look.pixelArt = p.pixelArt;
  if (p.style === 'A' || p.style === 'B' || p.style === 'R') look.style = p.style;
  try { localStorage.setItem(LOOK_KEY, JSON.stringify({ pixelArt: look.pixelArt })); } catch { /* ignore */ }
  return look;
}

/**
 * r10-look (polish): alpha-to-coverage for the cut-out foliage and plant cards while the frame is multisampled (High /
 * Ultra MSAA, or '?msaa=N'): each leaf's and blade's edge becomes 4 coverage samples instead of a hard alpha cut, so
 * near sprays have smooth, anti-aliased outlines and far ones shimmer less. The pixel looks and the single-sampled
 * presets keep the plain alpha test (three's shader does the same cut there).
 */
export function alphaToCoverage(): boolean {
  if (look.pixelArt || pixelPresentation()) return false;
  let ms = currentQuality().msaa ?? 0;
  try { const u = new URLSearchParams(location.search).get('msaa'); if (u !== null) ms = Number(u) || 0; } catch { /* no location */ }
  return ms > 0;
}
