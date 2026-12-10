// Texture crunch: the one shared helper for BUSHED's "realistic low-poly" texture look (round 7, art direction v3).
// Photo-sourced albedo, downsampled to roughly 128-256 texels per metre in the world, magnified with NEAREST so a
// close-up shows crisp texels, minified with trilinear mipmaps + anisotropy so the distance never shimmers. No
// dither, no posterise, no screen-space pixel filter: the picture itself renders at full resolution.
//
//   crunchTexture(tex, pxPerMetre?)  filters (and, given the texture's density in the world, a power-of-two
//                                    downsample so it lands at or under the level's target); returns tex
//   crunchMaterial(mat, pxPerMetre?) the same for every map a material samples (colour, normal, roughness, ...)
//   crunch.level                     'off' | 'subtle' (default) | 'strong'; setCrunch(level) changes it live and
//                                    stores it (localStorage 'bushed.crunch'); onCrunch(fn) hears about changes
//   crunchTarget()                   texels per metre the level aims for (0 = off: full resolution)
//   crunchFlush()                    the Renderer calls it every frame: textures whose image arrived since are
//                                    downsampled before their first upload
//
// pxPerMetre is the texture's density as used in the world (texels per metre of surface: a 1024 px tile laid over
// 2 m is 512). Levels: subtle aims at 256 px/m, strong at 128; off restores the full image with linear magnification.
// Without pxPerMetre only the filters change. Textures that must stay smooth (UI, decals with text, the sky) are
// simply never passed in; set userData.keepSmooth = true to make the central material pass leave one alone.
// r9-look (ART DIRECTION v4, pixel art again): under the default pixel presentation (quality.ts) the levels aim much
// lower and 'strong' is the default: strong 32 px/m (terrain 24, faces and hands 64), subtle 64 (48 / 128). The kind
// argument picks the column: crunchTexture(t, ppm, 'face') for heads and hands (and 'plant' for the ground cover seen
// at the feet: 64), 'terrain' for ground layers. The
// level is stored under 'bushed.crunch4' (the r7 'bushed.crunch' keeps the smooth look's choice).
// Usage: import { crunchTexture, crunchMaterial } from '../gfx/crunch';
//        crunchTexture(loadTex('props/crate_albedo.jpg'), 256); crunchMaterial(gltfMesh.material, 200);
import * as THREE from 'three';
import { pixelPresentation } from '../game/quality';

export type CrunchLevel = 'off' | 'subtle' | 'strong';
export const CRUNCH_LEVELS: CrunchLevel[] = ['off', 'subtle', 'strong'];
/** r9-look: what a texture is, for its density (faces and hands keep more texels, the ground fewer) */
export type CrunchKind = 'prop' | 'terrain' | 'face' | 'plant';
const PIX = pixelPresentation();
// r9-look (retuned): photo texture with a slight pixel crispness, not chunky blocks: props 64 px/m, terrain 48,
// plants and faces 128 ('subtle' doubles them)
const TARGET: Record<CrunchLevel, number> = PIX ? { off: 0, subtle: 128, strong: 64 } : { off: 0, subtle: 256, strong: 128 };
const KIND: Record<CrunchKind, number> = { prop: 1, terrain: PIX ? 0.75 : 1, face: PIX ? 2 : 1, plant: PIX ? 2 : 1 };

// r10-look: the full-resolution default keeps every texture whole (level 'off': full resolution, linear
// magnification, trilinear mipmaps, anisotropy); 'subtle' / 'strong' stay as player opt-ins. A new key, so the
// round 7-9 choices stored under 'bushed.crunch' / 'bushed.crunch5' never keep anyone's textures crunched.
const KEY = PIX ? 'bushed.crunch5' : 'bushed.crunch6';
export const crunch: { level: CrunchLevel } = { level: PIX ? 'strong' : 'off' };
try {
  const s = localStorage.getItem(KEY) as CrunchLevel | null;
  if (s && CRUNCH_LEVELS.includes(s)) crunch.level = s;
} catch { /* defaults */ }
try { const u = new URLSearchParams(location.search).get('crunch') as CrunchLevel | null; if (u && CRUNCH_LEVELS.includes(u)) crunch.level = u; } catch { /* no location */ }

/** texels per metre the current level aims for (0 = off) */
export function crunchTarget(kind: CrunchKind = 'prop'): number { return TARGET[crunch.level] * KIND[kind]; }

const listeners: ((l: CrunchLevel) => void)[] = [];
/** be told when the level changes (the terrain rebuilds its layer arrays, the impostor atlas changes filter) */
export function onCrunch(fn: (l: CrunchLevel) => void): void { listeners.push(fn); }

interface Src { img: TexImageSource & { width: number; height: number }; ppm: number }
const reg = new Set<WeakRef<THREE.Texture>>();
const pending = new Set<THREE.Texture>();
const MIPPED = new Set<THREE.TextureFilter>([THREE.LinearMipmapLinearFilter, THREE.LinearMipmapNearestFilter, THREE.NearestMipmapLinearFilter, THREE.NearestMipmapNearestFilter]);
let maxAniso = 8;
/** the Renderer tells the helper what the GPU allows */
export function setCrunchAnisotropy(n: number): void { maxAniso = Math.max(1, n); }

function ready(img: unknown): img is TexImageSource & { width: number; height: number } {
  if (!img) return false;
  if (typeof HTMLImageElement !== 'undefined' && img instanceof HTMLImageElement) return img.complete && img.naturalWidth > 0;
  const i = img as { width?: number; height?: number; data?: unknown };
  return !!i.width && !!i.height && !i.data; // canvases and bitmaps (data textures are left alone)
}

function filters(t: THREE.Texture, on: boolean): boolean {
  let changed = false;
  const mag = on ? THREE.NearestFilter : THREE.LinearFilter;
  if (t.magFilter !== mag) { t.magFilter = mag; changed = true; }
  const floatData = !!(t as THREE.DataTexture).isDataTexture && t.type !== THREE.UnsignedByteType;
  if (!floatData && !MIPPED.has(t.minFilter)) { t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; changed = true; }
  if (MIPPED.has(t.minFilter) && t.anisotropy < maxAniso) { t.anisotropy = maxAniso; changed = true; }
  return changed;
}

/** the image at the level's density: halve (box-filtered by the canvas) while it is denser than the target */
function resample(t: THREE.Texture): boolean {
  const s = t.userData.crunchSrc as Src | undefined;
  if (!s) return false;
  const target = crunchTarget((t.userData.crunchKind as CrunchKind | undefined) ?? 'prop');
  let k = 1;
  if (target > 0) while (s.ppm / k > target * 1.001 && s.img.width / (k * 2) >= 16 && s.img.height / (k * 2) >= 16) k *= 2;
  if (k === 1) { if (t.image !== s.img) { t.image = s.img; return true; } return false; }
  const w = Math.max(1, Math.round(s.img.width / k)), h = Math.max(1, Math.round(s.img.height / k));
  const cur = t.image as { width?: number; height?: number } | null;
  if (cur && cur !== s.img && cur.width === w && cur.height === h) return false;
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d')!;
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
  // step down by halves (each a clean 2:1 average) so fine detail averages instead of aliasing
  let src = s.img as CanvasImageSource, sw = s.img.width, sh = s.img.height;
  while (sw / 2 >= w * 1.5) {
    const m = document.createElement('canvas');
    m.width = Math.round(sw / 2); m.height = Math.round(sh / 2);
    const mg = m.getContext('2d')!;
    mg.imageSmoothingEnabled = true; mg.imageSmoothingQuality = 'high';
    mg.drawImage(src, 0, 0, m.width, m.height);
    src = m; sw = m.width; sh = m.height;
  }
  g.drawImage(src, 0, 0, w, h);
  t.image = c;
  return true;
}

function apply(t: THREE.Texture): void {
  if (t.userData.painted) return; // r13-look: painted textures keep the paint's own size and filters
  const on = crunch.level !== 'off';
  let changed = filters(t, on);
  if (t.userData.crunchPpm && !t.userData.crunchSrc && ready(t.image)) {
    t.userData.crunchSrc = { img: t.image, ppm: t.userData.crunchPpm } as Src;
    pending.delete(t);
  }
  if (resample(t)) changed = true;
  if (changed && ready(t.image)) t.needsUpdate = true;
}

/**
 * Crunch a world texture: NEAREST magnification, trilinear mipmaps and anisotropy (linear magnification when the
 * level is off), and with pxPerMetre (its density in the world) a power-of-two downsample to the level's target.
 * Safe to call before the image has loaded (it is resampled before its first upload) and more than once.
 */
export function crunchTexture<T extends THREE.Texture>(tex: T, pxPerMetre?: number, kind?: CrunchKind): T {
  if (!tex || !tex.isTexture) return tex;
  const tt = tex as THREE.Texture & { isRenderTargetTexture?: boolean; isCompressedTexture?: boolean; isDepthTexture?: boolean };
  if (tt.isRenderTargetTexture || tt.isCompressedTexture || tt.isDepthTexture) return tex;
  if (!tex.userData.crunch) { tex.userData.crunch = true; reg.add(new WeakRef(tex)); }
  if (kind && !tex.userData.crunchKind) tex.userData.crunchKind = kind;
  if (pxPerMetre && pxPerMetre > 0 && !tex.userData.crunchPpm) {
    tex.userData.crunchPpm = pxPerMetre;
    if (!ready(tex.image)) pending.add(tex);
  }
  apply(tex);
  return tex;
}

const MAPS = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap', 'bumpMap', 'specularMap'] as const;
/** crunch every map of a material (or of each material in an array); pxPerMetre as for crunchTexture */
export function crunchMaterial<M extends THREE.Material | THREE.Material[]>(mat: M, pxPerMetre?: number, kind?: CrunchKind): M {
  for (const m of (Array.isArray(mat) ? mat : [mat]) as THREE.Material[]) {
    if (!m) continue;
    const r = m as unknown as Record<string, THREE.Texture | null | undefined>;
    for (const k of MAPS) if (r[k]) crunchTexture(r[k]!, pxPerMetre, kind);
  }
  return mat;
}

/** per frame (the Renderer): downsample the textures whose images have arrived, before they are first drawn */
export function crunchFlush(): void {
  if (!pending.size) return;
  for (const t of pending) if (ready(t.image)) apply(t);
}

/** change the level (the Settings slider): every crunched texture is re-filtered and re-sampled at once */
export function setCrunch(level: CrunchLevel): CrunchLevel {
  if (!CRUNCH_LEVELS.includes(level) || level === crunch.level) return crunch.level;
  crunch.level = level;
  try { localStorage.setItem(KEY, level); } catch { /* ignore */ }
  for (const w of reg) { const t = w.deref(); if (!t) { reg.delete(w); continue; } apply(t); }
  for (const fn of listeners) fn(level);
  return level;
}
