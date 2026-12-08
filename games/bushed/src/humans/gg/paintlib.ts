// Shared painting helpers for the humans: hashing, colour maths, hair strands, fabric.
// Colours are [r, g, b] arrays in sRGB 0..255; painters write into a reusable Float32Array(4) (r, g, b, a).
import type { RGB, Hair } from './types';
type C3 = RGB | number[] | Float32Array;

export const hex = (c: number): RGB => [(c >> 16) & 255, (c >> 8) & 255, c & 255];
export const clamp01 = (t: number) => (t < 0 ? 0 : t > 1 ? 1 : t);
export const sstep = (a: number, b: number, x: number) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const mixc = (a: C3, b: C3, t: number): RGB => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
// r10-humans: GG's scratch-ring mixc (no garbage in the per-texel painters; use the result right away)
const _ring = Array.from({ length: 64 }, () => [0, 0, 0]);
let _ri = 0;
export const mixT = (a: C3, b: C3, t: number): number[] => { const o = _ring[_ri = (_ri + 1) & 63]; o[0] = a[0] + (b[0] - a[0]) * t; o[1] = a[1] + (b[1] - a[1]) * t; o[2] = a[2] + (b[2] - a[2]) * t; return o; };
/** r10-humans: GG quantises every channel to pixel-art steps here; BUSHED v5 is full resolution: a clamp, plus a
 *  sub-step of ordered noise so smooth gradients never band */
export const q8 = (v: number, i = 0, j = 0) => { v += (((i * 7 + j * 13) & 3) - 1.5) * 0.25; return v < 0 ? 0 : v > 255 ? 255 : v; };
export const POST = 14;
export const mulc = (a: C3, k: number): RGB => [a[0] * k, a[1] * k, a[2] * k];
export const G = (x: number, y: number, sx: number, sy: number) => { const e = (x * x) / (2 * sx * sx) + (y * y) / (2 * sy * sy); return e > 9 ? 0 : Math.exp(-e); };

/** Integer hash -> [0, 1). */
export function h2(x: number, y: number, s = 0): number {
  let h = (x * 374761393 + y * 668265263 + s * 2246822519) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
/** Smooth value noise in 2D (bilinear between hashed lattice points). */
export function vnoise(x: number, y: number, s = 0): number {
  const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi;
  const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  const a = h2(xi, yi, s), b = h2(xi + 1, yi, s), c = h2(xi, yi + 1, s), d = h2(xi + 1, yi + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}

/** out = colour c * k (with a warm shadow shift so skin / fabric shadows don't go grey). */
export function shadeInto(o: Float32Array, c: C3, k: number, warm = 0.12): Float32Array {
  const d = 1 - k;
  o[0] = c[0] * k * (1 + d * warm); o[1] = c[1] * k * (1 + d * warm * 0.2); o[2] = c[2] * k * (1 - d * warm * 0.9);
  return o;
}
/** Blend colour c over o with alpha t. */
export function over(o: Float32Array, c: C3, t: number): Float32Array {
  if (t <= 0) return o;
  if (t > 1) t = 1;
  o[0] += (c[0] - o[0]) * t; o[1] += (c[1] - o[1]) * t; o[2] += (c[2] - o[2]) * t;
  return o;
}

/**
 * Hair strands: u runs across strands (texels), v along them. k = light (1 normal). Returns into o.
 * hair: { col, hi } — base colour and sheen colour.
 */
export function hairPx(o: Float32Array, hair: Hair, u: number, v: number, k = 1, sheen = 0): Float32Array {
  // r9b-humans: soft painted strands (it was two-texel locks with hard gaps: pixel clusters): fine streaks of value
  // noise stretched along the hair, broader locks over them, and soft shadowed partings between the locks
  const fine = vnoise(u * 1.15, v * 0.045, 3), mid = vnoise(u * 0.42, v * 0.022, 5), lock = vnoise(u * 0.13, v * 0.012, 7);
  const strand = fine * 0.6 + mid * 0.4;
  const along = mid;
  let t = 0.8 + (fine - 0.5) * 0.2 + (mid - 0.5) * 0.16 + (lock - 0.5) * 0.14;
  const gap = Math.abs(Math.sin(u * 0.21 + lock * 4.5));
  t -= 0.09 * (1 - sstep(0.0, 0.35, gap));
  const c = hair.col, kt = t * k;
  o[0] = c[0] * kt; o[1] = c[1] * kt; o[2] = c[2] * kt; o[3] = 255;
  if (sheen > 0) {
    const sh = sheen * (0.55 + strand * 0.9) * (0.6 + along * 0.8);
    over(o, hair.hi || hair.col, sh < 0.85 ? sh : 0.85);
  }
  return o;
}
/** o *= k (with the same warm shadow shift as shadeInto). */
export function scaleO(o: Float32Array, k: number, warm = 0.12): Float32Array {
  const d = 1 - k;
  o[0] *= k * (1 + d * warm); o[1] *= k * (1 + d * warm * 0.2); o[2] *= k * (1 - d * warm * 0.9);
  return o;
}

export const SKIN_SHADOW: RGB = [150, 70, 60];
