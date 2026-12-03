// r9-story: pixel ink. The diegetic UI (pause notebook, slips, tags, speech notes, the menu papers) is painted at its
// final texel size, one canvas pixel per texel, and shown with nearest filtering: words in Alagard at its native 16 px
// (or 32 px, twice), set on whole pixels, then one pass (crisp) snaps every pixel to the UI's folk palette with a 4x4
// ordered dither in the gradients and a hard alpha. No antialiasing, no shadows, no blobs.
//
//   pxText(g, s, x, y, { size, color, align })   Alagard on the pixel grid (accented letters drawn on top)
//   pxWrap(g, s, x, y, maxW, { lh })              word-wrapped; returns the y under the last line
//   pxPaper(g, x, y, w, h, seed, { rule, margin }) aged paper in palette tones, dithered foxing, darker edges
//   pxLine / pxRect / pxBox / pxRing / pxSlider   pixel marks (Bresenham lines, ticks, a ring round a choice)
//   crisp(c)                                       palette snap + Bayer dither + hard alpha (call last)
//   pxTexture(c)                                   a nearest-filtered texture for a crisp canvas
import * as THREE from 'three';

export const PIXEL_FONT = 'Alagard';
/** the UI's folk palette (inkblack, bone, rust, amber, moss, pine, teal, dusk violet, leather) */
export const PAL = {
  ink: '#1b120c', ink2: '#4b3525', red: '#8c2a1c', red2: '#b5452c', pencil: '#5e5852', rule: '#8796a2',
  white: '#f6ecd2', paper: '#e6d6ae', paper2: '#cdb88a', paper3: '#a98d60', paper4: '#7a6143', paper5: '#54402c',
  leather: '#4a2418', leather2: '#6c3820', leather3: '#2a130b', amber: '#d29331', moss: '#5f6c36', pine: '#2e4838',
  teal: '#2f6868', violet: '#4c3c60', black: '#0d0907', bone: '#d9cfb8', slate: '#3a3a40',
} as const;
type Hex = string;
const rgb = (h: Hex): [number, number, number] => { const v = parseInt(h.slice(1), 16); return [(v >> 16) & 255, (v >> 8) & 255, v & 255]; };
const PAL_RGB = Object.values(PAL).map(rgb);
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16 - 0.5);

/** a seeded random (same page, same pixels) */
export class Rnd {
  private s: number;
  constructor(seed = 1) { this.s = (seed * 2654435761) >>> 0 || 1; }
  r(): number { this.s ^= this.s << 13; this.s ^= this.s >>> 17; this.s ^= this.s << 5; return ((this.s >>> 0) % 10000) / 10000; }
  i(n: number): number { return Math.floor(this.r() * n); }
}

export function pxCanvas(w: number, h: number): HTMLCanvasElement {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d', { willReadFrequently: true })!; g.imageSmoothingEnabled = false;
  return c;
}

// ------------------------------------------------------------------------------------------------ words
const ACCENT: Record<string, [string, 'acute' | 'grave' | 'circ' | 'uml' | 'ced' | 'tilde']> = {
  'é': ['e', 'acute'], 'è': ['e', 'grave'], 'ê': ['e', 'circ'], 'ë': ['e', 'uml'], 'à': ['a', 'grave'], 'â': ['a', 'circ'], 'ä': ['a', 'uml'],
  'ô': ['o', 'circ'], 'ö': ['o', 'uml'], 'ù': ['u', 'grave'], 'û': ['u', 'circ'], 'ü': ['u', 'uml'], 'î': ['i', 'circ'], 'ï': ['i', 'uml'],
  'ç': ['c', 'ced'], 'ñ': ['n', 'tilde'], 'É': ['E', 'acute'], 'È': ['E', 'grave'], 'Ê': ['E', 'circ'], 'À': ['A', 'grave'], 'Ç': ['C', 'ced'], 'Ô': ['O', 'circ'],
};
/** the characters Alagard lacks, in the ones it has */
const SUBST: Record<string, string> = { '’': "'", '‘': "'", '“': '"', '”': '"', '—': '-', '–': '-', '…': '...', '×': 'x', ' ': ' ' };
/** text as Alagard can set it: substitutes, and accented letters as their base letter (marks drawn on top) */
export function pxPlain(s: string): string {
  let o = '';
  for (const ch of s) o += ACCENT[ch]?.[0] ?? SUBST[ch] ?? (ch === '·' ? '·' : ch);
  return o;
}
const font = (size: number) => `${size}px ${PIXEL_FONT}, monospace`;
export function pxWidth(g: CanvasRenderingContext2D, s: string, size = 16): number {
  g.font = font(size);
  let w = 0;
  for (const part of pxPlain(s).split('·')) w += g.measureText(part).width;
  return Math.round(w + (pxPlain(s).split('·').length - 1) * (size / 16) * 5);
}

/** Alagard on the pixel grid, baseline at y; returns the width */
export function pxText(g: CanvasRenderingContext2D, s: string, x: number, y: number, o: { size?: 16 | 32; color?: Hex; align?: 'left' | 'center' | 'right'; max?: number } = {}): number {
  const size = o.size ?? 16, k = size / 16;
  let txt = s;
  let w = pxWidth(g, txt, size);
  if (o.max && w > o.max) { while (txt.length > 1 && pxWidth(g, txt + '.', size) > o.max) txt = txt.slice(0, -1); txt = txt.trimEnd() + '.'; w = pxWidth(g, txt, size); }
  let x0 = Math.round(x - (o.align === 'center' ? w / 2 : o.align === 'right' ? w : 0));
  const yb = Math.round(y);
  g.save(); g.font = font(size); g.textAlign = 'left'; g.textBaseline = 'alphabetic'; g.fillStyle = o.color ?? PAL.ink;
  // the run, with the middle dot as a drawn 2x2 (Alagard has none) and the accents on top
  const plain = pxPlain(txt);
  let cx = x0, i = 0;
  const chars = [...txt];
  for (const ch of plain) {
    const src = chars[i++] ?? ch;
    if (ch === '·') { g.fillRect(cx + 2 * k, yb - 5 * k, k, k); cx += 5 * k; continue; }
    const cw = g.measureText(ch).width;
    g.fillText(ch, cx, yb);
    const acc = ACCENT[src];
    if (acc) {
      const up = src === src.toUpperCase();
      const top = yb - (up ? 13 : 10) * k, mid = Math.round(cx + cw / 2 - k);
      const P = (dx: number, dy: number) => g.fillRect(mid + dx * k, top + dy * k, k, k);
      if (acc[1] === 'acute') { P(0, 1); P(1, 0); }
      else if (acc[1] === 'grave') { P(0, 0); P(1, 1); }
      else if (acc[1] === 'circ') { P(-1, 1); P(0, 0); P(1, 0); P(2, 1); }
      else if (acc[1] === 'uml') { P(-1, 1); P(2, 1); }
      else if (acc[1] === 'tilde') { P(-1, 1); P(0, 0); P(1, 1); P(2, 0); }
      else if (acc[1] === 'ced') { g.fillRect(mid, yb, k, k); g.fillRect(mid + k, yb + k, k, k); g.fillRect(mid - k, yb + 2 * k, 2 * k, k); }
    }
    cx += cw;
  }
  g.restore();
  return w;
}

/** words wrapped to maxW; returns the y below the last line */
export function pxWrap(g: CanvasRenderingContext2D, s: string, x: number, y: number, maxW: number, o: { size?: 16 | 32; color?: Hex; lh?: number; maxLines?: number; align?: 'left' | 'center' } = {}): number {
  const size = o.size ?? 16, lh = o.lh ?? (size === 32 ? 30 : 15);
  const lines = pxLines(g, s, maxW, size);
  const n = Math.min(lines.length, o.maxLines ?? 99);
  for (let i = 0; i < n; i++) {
    let t = lines[i];
    if (i === n - 1 && n < lines.length) t = t.replace(/[\s.,;:]*$/, '') + '...';
    pxText(g, t, o.align === 'center' ? x + maxW / 2 : x, y, { size, color: o.color, align: o.align === 'center' ? 'center' : 'left' });
    y += lh;
  }
  return y;
}
export function pxLines(g: CanvasRenderingContext2D, s: string, maxW: number, size = 16): string[] {
  const out: string[] = [];
  for (const para of s.split('\n')) {
    let line = '';
    for (const w of para.split(/\s+/).filter(Boolean)) {
      const t = line ? line + ' ' + w : w;
      if (line && pxWidth(g, t, size) > maxW) { out.push(line); line = w; } else line = t;
    }
    out.push(line);
  }
  return out;
}

// ------------------------------------------------------------------------------------------------ marks
export function pxRect(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, c: Hex): void { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); }
/** a 1-px line (Bresenham), optionally with a hand wobble every few pixels */
export function pxLine(g: CanvasRenderingContext2D, x0: number, y0: number, x1: number, y1: number, c: Hex, o: { seed?: number; wob?: boolean; dash?: number } = {}): void {
  x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
  const R = new Rnd(o.seed ?? x0 * 7 + y0);
  g.fillStyle = c;
  const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
  let err = dx + dy, x = x0, y = y0, n = 0, off = 0;
  for (;;) {
    if (o.wob && n % 9 === 0) off = R.r() < 0.25 ? (dx > -dy ? (R.r() < 0.5 ? -1 : 1) : 0) : 0;
    if (!o.dash || Math.floor(n / o.dash) % 2 === 0) g.fillRect(x, y + (dx > -dy ? off : 0), 1, 1);
    n++;
    if (x === x1 && y === y1) break;
    const e2 = 2 * err;
    if (e2 >= dy) { err += dy; x += sx; }
    if (e2 <= dx) { err += dx; y += sy; }
  }
}
/** an inked box (8x8), with a red tick when on */
export function pxBox(g: CanvasRenderingContext2D, x: number, y: number, on: boolean): void {
  x = Math.round(x); y = Math.round(y);
  g.fillStyle = PAL.ink;
  g.fillRect(x, y, 9, 1); g.fillRect(x, y + 8, 9, 1); g.fillRect(x, y, 1, 9); g.fillRect(x + 8, y, 1, 9);
  if (on) {
    g.fillStyle = PAL.red;
    for (const [a, b] of [[1, 4], [2, 5], [3, 6], [4, 5], [5, 4], [6, 3], [7, 2], [8, 1], [9, 0], [10, -1]]) g.fillRect(x + a, y + b, 1, 2);
  }
}
/** a hand-drawn pixel loop round a word */
export function pxRing(g: CanvasRenderingContext2D, cx: number, cy: number, rx: number, ry: number, c: Hex = PAL.red, seed = 1): void {
  g.fillStyle = c;
  const R = new Rnd(seed), steps = Math.ceil((rx + ry) * 4);
  let lx = -999, ly = -999;
  for (let i = 0; i <= steps * 1.08; i++) {
    const a = -2.3 + (i / steps) * Math.PI * 2, k = 1 + (i / steps) * 0.07;
    const x = Math.round(cx + Math.cos(a) * rx * k), y = Math.round(cy + Math.sin(a) * ry * k);
    if (x !== lx || y !== ly) g.fillRect(x, y, 1, 1);
    lx = x; ly = y;
  }
  void R;
}
/** a pencil slider: a graphite rule with end ticks and an inked notch at t (0..1) */
export function pxSlider(g: CanvasRenderingContext2D, x: number, y: number, w: number, t: number): void {
  x = Math.round(x); y = Math.round(y); w = Math.round(w);
  pxRect(g, x, y, w, 1, PAL.pencil);
  pxRect(g, x, y - 2, 1, 5, PAL.pencil); pxRect(g, x + w - 1, y - 2, 1, 5, PAL.pencil);
  for (let i = 1; i < 4; i++) pxRect(g, x + Math.round((w * i) / 4), y - 1, 1, 3, PAL.paper3);
  const p = x + Math.round((w - 1) * Math.min(1, Math.max(0, t)));
  pxRect(g, p - 1, y - 4, 3, 9, PAL.ink); pxRect(g, p, y - 5, 1, 11, PAL.ink);
}

// ------------------------------------------------------------------------------------------------ paper
/** aged paper in palette tones: mottled (dithered by crisp), foxing toward the edges, faint rules and a red margin */
export function pxPaper(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, seed: number, o: { rule?: number; y0?: number; margin?: number; tint?: Hex; edge?: number } = {}): void {
  x = Math.round(x); y = Math.round(y); w = Math.round(w); h = Math.round(h);
  const R = new Rnd(seed);
  const [tr, tg, tb] = rgb(o.tint ?? PAL.paper);
  const img = g.getImageData(x, y, w, h), d = img.data;
  // low-frequency mottling from a few soft blots, a fibre speckle, darker toward the edges
  const blots: [number, number, number, number][] = [];
  for (let i = 0; i < 10; i++) blots.push([R.r() * w, R.r() * h, 8 + R.r() * 26, R.r() < 0.55 ? -1 : 1]);
  const edge = o.edge ?? 1;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    let v = 0;
    for (const [bx, by, br, s] of blots) { const q = ((i - bx) ** 2 + (j - by) ** 2) / (br * br); if (q < 1) v += s * (1 - q) * 0.09; }
    const ex = Math.min(i, w - 1 - i), ey = Math.min(j, h - 1 - j), e = Math.min(ex, ey);
    v -= edge * (e < 2 ? 0.34 : e < 5 ? 0.16 : e < 9 ? 0.06 : 0);
    if (((i * 73856093) ^ (j * 19349663) ^ seed) % 97 === 0) v -= 0.12;
    const k = 1 + v, o4 = (j * w + i) * 4;
    d[o4] = tr * k; d[o4 + 1] = tg * k; d[o4 + 2] = tb * k * (1 + Math.min(0, v) * 0.3); d[o4 + 3] = 255;
  }
  g.putImageData(img, x, y);
  if (o.rule) for (let ry = y + (o.y0 ?? o.rule * 2); ry < y + h - 4; ry += o.rule) pxLine(g, x + 2, ry, x + w - 3, ry, PAL.rule, { dash: 0 });
  if (o.margin !== undefined) pxLine(g, x + o.margin, y + 1, x + o.margin, y + h - 2, PAL.red2);
}

// ------------------------------------------------------------------------------------------------ the crisp pass
/** snap every pixel to the palette (a 4x4 ordered dither between neighbours) and make alpha hard */
export function crisp(c: HTMLCanvasElement, o: { dither?: number; alpha?: number } = {}): HTMLCanvasElement {
  const g = c.getContext('2d', { willReadFrequently: true })!;
  const img = g.getImageData(0, 0, c.width, c.height), d = img.data, W = c.width;
  const dk = (o.dither ?? 1) * 30, at = o.alpha ?? 128;
  for (let p = 0, n = d.length / 4; p < n; p++) {
    const q = p * 4;
    if (d[q + 3] < at) { d[q + 3] = 0; continue; }
    const x = p % W, y = (p / W) | 0, b = BAYER[(y & 3) * 4 + (x & 3)] * dk;
    const r = d[q] + b, gg = d[q + 1] + b, bb = d[q + 2] + b;
    let best = 0, bd = 1e9;
    for (let i = 0; i < PAL_RGB.length; i++) {
      const c2 = PAL_RGB[i], e = (c2[0] - r) ** 2 * 0.3 + (c2[1] - gg) ** 2 * 0.59 + (c2[2] - bb) ** 2 * 0.11;
      if (e < bd) { bd = e; best = i; }
    }
    const c2 = PAL_RGB[best];
    d[q] = c2[0]; d[q + 1] = c2[1]; d[q + 2] = c2[2]; d[q + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  return c;
}

/** a nearest-filtered texture for a crisp canvas */
export function pxTexture(c: HTMLCanvasElement): THREE.CanvasTexture {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
  t.userData.keepSmooth = false;
  return t;
}
/** make an existing canvas texture nearest-filtered */
export function nearest(t: THREE.Texture): void { t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.anisotropy = 1; t.needsUpdate = true; }
