// Quality presets. Picked automatically from the GPU on first run, changeable on the pause card.
// Runtime knobs apply at once (render scale, shadow map size and refresh, point-light shadows, fur shells, atmosphere
// steps, motion blur taps); the world's density, draw distance and terrain texture size apply at the next start.
//
// (r9-look: the default look is now the v4 pixel presentation, see "the look" below; what follows is the r7/r8
// smooth look, still there behind look.smooth.)
// The look (round 7, "realistic low-poly"): the world renders at full resolution with realistic light (AgX, sky
// image-based light, SSAO, eye adaptation, FXAA: src/gfx/renderer.ts) and photo-sourced textures through the texture
// crunch (src/gfx/crunch.ts: ~128-256 texels per metre, nearest up close, mipmapped far; the pause card's "Texture
// crunch" slider: off / subtle / strong). The old pixel-art screen filter (low internal resolution, nearest texels,
// ordered dither and posterise) survives only as an opt-in player setting:
//   look.pixelArt is read by the renderer at every resize; setPixelLook({ pixelArt }) changes and stores it
//   (localStorage 'bushed.look'; '?pixelart' in the URL forces it on). Settings UI hook: a checkbox ->
//   setPixelLook({ pixelArt }) then game.onResize(). Its pixel size is Renderer.pixel (main.ts sets it from the
//   preset; the pause card no longer has a slider for it).
//   Texture filters are chosen when textures load, so switching the look fully applies at the next start.
//
// Frame budgets (renderer.info with autoReset off, shadow passes included, measured at the cabin yard, the store and
// the deep forest): high and medium stay under 1500 draw calls and 6M triangles a frame, low under 900 calls and 3M.
//
// Motion blur (camera + per-object, see src/gfx/renderer.ts) is a player setting, ON by default:
//   motionBlur.on / motionBlur.strength (0..2) are read by the renderer every frame; setMotionBlur() changes and
//   stores them (localStorage 'bushed.motionblur'). Settings UI hook: a checkbox -> setMotionBlur({ on }) and a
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
}

export const QUALITY: Record<QualityName, Quality> = {
  low: {
    name: 'low', pixel: 3, renderScale: 0.75, maxDpr: 1, terrainTex: 512, ao: 0, shadowMap: 1024, shadowEvery: 3, lampShadows: false, lampCubesPerFrame: 0, lampShadowDist: 0,
    forest: { lod0: 12, lod1: 40, far: 300, shadow: 22, density: 0.65 }, ground: 0.55, groundShadow: 0, fur: 0.4, atmoSteps: 8, blurTaps: 6,
  },
  medium: {
    name: 'medium', pixel: 2, renderScale: 0.9, maxDpr: 1, terrainTex: 1024, ao: 0.6, shadowMap: 2048, shadowEvery: 2, lampShadows: true, lampCubesPerFrame: 0.34, lampShadowDist: 22,
    forest: { lod0: 18, lod1: 56, far: 420, shadow: 32, density: 0.85 }, ground: 0.95, groundShadow: 14, fur: 0.7, atmoSteps: 14, blurTaps: 10,
  },
  high: {
    name: 'high', pixel: 2, renderScale: 1, maxDpr: 1.25, terrainTex: 1024, ao: 0.7, shadowMap: 2048, shadowEvery: 1, lampShadows: true, lampCubesPerFrame: 0.5, lampShadowDist: 30,
    forest: { lod0: 22, lod1: 68, far: 500, shadow: 40, density: 1 }, ground: 1.15, groundShadow: 22, fur: 1, atmoSteps: 18, blurTaps: 14,
  },
  ultra: {
    name: 'ultra', pixel: 2, renderScale: 1, maxDpr: 2, terrainTex: 1024, ao: 0.75, shadowMap: 4096, shadowEvery: 1, lampShadows: true, lampCubesPerFrame: 1, lampShadowDist: 40,
    forest: { lod0: 30, lod1: 90, far: 640, shadow: 56, density: 1.1 }, ground: 1.4, groundShadow: 32, fur: 1.2, atmoSteps: 24, blurTaps: 18,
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
  /** on by default */
  on: boolean;
  /** 0..2: 1 = a 1/40 s shutter (strong, cinematic), 2 = twice that */
  strength: number;
}

const MB_KEY = 'bushed.motionblur';
/** live settings, read by the renderer every frame */
export const motionBlur: MotionBlurSettings = { on: true, strength: 1 };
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
// r9-look: the default presentation (v4 retuned after the user's "not that pixelated, no black outline, more realistic
// light and texture, no shiny surface"): the r8 light (AgX, sky light, soft shadows, AO, height fog, shafts, bloom)
// rendered at about 540 px tall (an integer pixel size: 2 at 1080p, 1 below 900p) and scaled up nearest-neighbour, the
// photo textures crunched lightly (crunch.ts 'strong': about 64 px/m props, 48 terrain, 128 plants and faces), a faint
// folk-palette grade, no banding, a whisper of dither in smooth gradients only and NO ink outlines (style 'R').
// Every material is matte (gfx/matte.ts). The stylised round-9 variants stay behind flags.
//   look.smooth     the r8 full-resolution realistic look instead (no pixel presentation; '?smooth' in the URL)
//   look.pixelSize  screen pixels per art pixel, 1..5, or 0 = automatic from the window height (about 540 px tall);
//                   setPixelSize(n) changes and stores it ('bushed.pixelsize2'), then game.onResize(). Settings: the
//                   "Pixel size" slider (pause host key 'pixel')
//   look.style      the post: 'R' (default) photo-real with pixel crispness; 'A' subtler / 'B' stronger stylised
//                   pixel art with palette, banding, dither and outlines ('?pixstyle=a|b|r')
//   look.ink        1 px ink outlines on silhouettes ('?ink'; on in the A and B variants)
//   look.pixelArt   the OLD opt-in pixel look of rounds 1-6 (its own hand-painted textures, '?pixelart'); unchanged
export interface LookSettings {
  /** opt-in: the old pixel-art filter (low internal resolution, nearest texels, dither + posterise). Off by default */
  pixelArt: boolean;
  /** r9-look: the r8 smooth full-resolution look instead of the v4 pixel presentation */
  smooth: boolean;
  /** r9-look: screen pixels per art pixel (2..5), 0 = automatic */
  pixelSize: number;
  /** r9-look: post variant */
  style: 'A' | 'B' | 'R';
  /** r9-look: ink outlines on the default 'R' variant too ('?ink') */
  ink: boolean;
}

const LOOK_KEY = 'bushed.look';
const PIX_KEY = 'bushed.pixelsize2'; // (r9-look: a new key, so the old chunky sizes saved in round 9 do not stick)
/** live look settings, read by the renderer (every resize), the texture helpers and the matte pass (at load) */
export const look: LookSettings = { pixelArt: false, smooth: false, pixelSize: 0, style: 'R', ink: false };
try {
  const s = JSON.parse(localStorage.getItem(LOOK_KEY) ?? 'null') as Partial<LookSettings> | null;
  if (s && typeof s.pixelArt === 'boolean') look.pixelArt = s.pixelArt;
  const n = Number(localStorage.getItem(PIX_KEY) ?? 0);
  if (n >= 1 && n <= 5) look.pixelSize = Math.round(n);
} catch { /* defaults */ }
try {
  if (typeof location !== 'undefined') {
    const u = new URLSearchParams(location.search);
    if (u.has('pixelart')) look.pixelArt = true;
    if (u.has('smooth')) look.smooth = true;
    const ps = Number(u.get('pixel') ?? 0);
    if (ps >= 1 && ps <= 6) look.pixelSize = Math.round(ps);
    const st = (u.get('pixstyle') ?? '').toUpperCase();
    if (st === 'A' || st === 'B' || st === 'R') look.style = st;
    if (u.has('ink')) look.ink = true;
  }
} catch { /* no location */ }

/** r9-look: true while the v4 pixel presentation is on (the default: not the smooth look, not the old pixel look) */
export function pixelPresentation(): boolean { return !look.smooth && !look.pixelArt; }

/** r9-look: the pixel size for a window this many CSS pixels tall (the setting, or about 540 art pixels tall: 1 below
 * 900 px, 2 at 1080p) */
export function pixelSizeFor(cssHeight: number): number {
  if (look.pixelSize > 0) return look.pixelSize;
  return cssHeight < 900 ? 1 : Math.max(1, Math.min(5, Math.round(cssHeight / 540)));
}

/** r9-look: set (and remember) the pixel size, 1..5 (0 = automatic); call game.onResize() after it */
export function setPixelSize(n: number): number {
  look.pixelSize = n >= 1 ? Math.max(1, Math.min(5, Math.round(n))) : 0;
  try { localStorage.setItem(PIX_KEY, String(look.pixelSize)); } catch { /* ignore */ }
  return look.pixelSize;
}

/** change (and remember) the look; call game.onResize() after it so the renderer picks the new resolution */
export function setPixelLook(p: Partial<LookSettings>): LookSettings {
  if (typeof p.pixelArt === 'boolean') look.pixelArt = p.pixelArt;
  if (p.style === 'A' || p.style === 'B' || p.style === 'R') look.style = p.style;
  try { localStorage.setItem(LOOK_KEY, JSON.stringify({ pixelArt: look.pixelArt })); } catch { /* ignore */ }
  return look;
}
