// r9-story: the diegetic UI's ink kit (slips, tags, speech notes). The layout is in "texels" (the slips' design units)
// and every canvas is K times larger with the scale set on its context. r13-fonts: the words are high-res pixel art
// again, one font pixel per texel (Pixel Operator for the voice and the small print, Jacquard 24 for titles), crisp;
// the pen marks stay smooth strokes; textures magnify nearest so the letters keep their pixels.
//
//   pxText(g, s, x, y, { size, color, align })   size 16: Pixel Operator; 11: Pixel Operator 8; 32: Jacquard 24
//   pxWrap(g, s, x, y, maxW, { lh })              word-wrapped; returns the y under the last line
//   pxPaper(g, x, y, w, h, seed, { rule, margin }) aged paper: mottled, foxed toward the edges
//   pxLine / pxRect / pxBox / pxRing / pxSlider   pen and pencil marks (smooth strokes)
//   crisp(c)                                       r12-fonts: a no-op (kept for callers)
//   pxTexture(c)                                   a smooth texture for an ink canvas
import * as THREE from 'three';
import { typeText, typeWidth, type PixKey, type TypeFace } from '../typeset'; // r13-fonts

/** r12-fonts: canvas pixels per layout texel */
export const INK_K = 4;
export const PIXEL_FONT = 'Pixel Operator'; // r13-fonts
/** the UI's folk palette (inkblack, bone, rust, amber, moss, pine, teal, dusk violet, leather) */
export const PAL = {
  ink: '#1b120c', ink2: '#4b3525', red: '#8c2a1c', red2: '#b5452c', pencil: '#5e5852', rule: '#8796a2',
  white: '#f6ecd2', paper: '#e6d6ae', paper2: '#cdb88a', paper3: '#a98d60', paper4: '#7a6143', paper5: '#54402c',
  leather: '#4a2418', leather2: '#6c3820', leather3: '#2a130b', amber: '#d29331', moss: '#5f6c36', pine: '#2e4838',
  teal: '#2f6868', violet: '#4c3c60', black: '#0d0907', bone: '#d9cfb8', slate: '#3a3a40',
} as const;
type Hex = string;
const rgb = (h: Hex): [number, number, number] => { const v = parseInt(h.slice(1), 16); return [(v >> 16) & 255, (v >> 8) & 255, v & 255]; };

/** a seeded random (same page, same pixels) */
export class Rnd {
  private s: number;
  constructor(seed = 1) { this.s = (seed * 2654435761) >>> 0 || 1; }
  r(): number { this.s ^= this.s << 13; this.s ^= this.s >>> 17; this.s ^= this.s << 5; return ((this.s >>> 0) % 10000) / 10000; }
  i(n: number): number { return Math.floor(this.r() * n); }
}

export function pxCanvas(w: number, h: number): HTMLCanvasElement {
  const c = document.createElement('canvas'); c.width = Math.round(w * INK_K); c.height = Math.round(h * INK_K);
  const g = c.getContext('2d')!; g.setTransform(INK_K, 0, 0, INK_K, 0, 0); g.imageSmoothingEnabled = true; // r12-fonts
  return c;
}

// ------------------------------------------------------------------------------------------------ words
export function pxPlain(s: string): string { return s.replace(/[\u2009\u202f]/g, ' '); }
// r13-fonts: high-res pixel faces on the layout's texel grid (one font pixel = one texel = INK_K canvas pixels):
// 16: the voice (Pixel Operator, caps 9); 11: the small print (Pixel Operator 8, caps 7); 32: a title (Jacquard 24,
// blackletter, caps 25). Set through src/ui/typeset.ts (hard masks, nearest, whole pixels).
const PIXOF: Record<number, { pf: PixKey; face: TypeFace }> = { 11: { pf: 'po8', face: 'small' }, 16: { pf: 'po', face: 'ui' }, 32: { pf: 'jq24', face: 'title' } };
const pixOf = (size: number) => PIXOF[size] ?? PIXOF[16];
export const SMALL_FONT = 'Pixel Operator 8';
/** the body size of the in-view paper (slips, notes, tags): the small print by default; a bigger Text size puts it
 *  back to the 16 voice. asc: units above the baseline; lh: line pitch */
export function pxSmall(): { size: 11 | 16; lh: number; asc: number; big: boolean } {
  const big = (() => { try { return JSON.parse(localStorage.getItem('bushed.ui') || '{}').scale > 1.05; } catch { return false; } })();
  return big ? { size: 16, lh: 14, asc: 9, big } : { size: 11, lh: 10, asc: 7, big };
}
export function pxWidth(g: CanvasRenderingContext2D, s: string, size = 16): number {
  void g;
  const P = pixOf(size);
  return typeWidth(pxPlain(s), P.face, 0, 0, { pf: P.pf, k: 1 });
}
/** a line of pixel type in layout units, baseline at y; returns the width */
export function pxText(g: CanvasRenderingContext2D, s: string, x: number, y: number, o: { size?: 11 | 16 | 32; color?: Hex; align?: 'left' | 'center' | 'right'; max?: number } = {}): number {
  const size = o.size ?? 16, P = pixOf(size);
  let txt = pxPlain(s);
  let w = pxWidth(g, txt, size);
  if (o.max && w > o.max) { while (txt.length > 1 && pxWidth(g, txt + '…', size) > o.max) txt = txt.slice(0, -1); txt = txt.trimEnd() + '…'; w = pxWidth(g, txt, size); }
  typeText(g, txt, x, Math.round(y), { face: P.face, px: { pf: P.pf, k: 1 }, color: o.color ?? PAL.ink, align: o.align ?? 'left' });
  return w;
}

/** words wrapped to maxW; returns the y below the last line */
export function pxWrap(g: CanvasRenderingContext2D, s: string, x: number, y: number, maxW: number, o: { size?: 11 | 16 | 32; color?: Hex; lh?: number; maxLines?: number; align?: 'left' | 'center' } = {}): number {
  const size = o.size ?? 16, lh = o.lh ?? (size === 32 ? 32 : size === 11 ? 11 : 17);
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
// r12-fonts: smooth pen and pencil strokes in layout units (a stroke is 0.9 units wide)
export function pxRect(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, c: Hex): void { g.fillStyle = c; g.fillRect(x, y, w, h); }
/** a pen line, optionally with a hand wobble and dashes */
export function pxLine(g: CanvasRenderingContext2D, x0: number, y0: number, x1: number, y1: number, c: Hex, o: { seed?: number; wob?: boolean; dash?: number } = {}): void {
  const R = new Rnd(o.seed ?? Math.round(x0 * 7 + y0));
  g.save(); g.strokeStyle = c; g.lineWidth = 0.9; g.lineCap = 'round';
  if (o.dash) g.setLineDash([o.dash, o.dash]);
  const n = Math.max(1, Math.round(Math.hypot(x1 - x0, y1 - y0) / 8));
  g.beginPath(); g.moveTo(x0 + 0.5, y0 + 0.5);
  for (let i = 1; i <= n; i++) { const t = i / n; g.lineTo(x0 + (x1 - x0) * t + 0.5, y0 + (y1 - y0) * t + 0.5 + (o.wob ? (R.r() - 0.5) * 0.8 : 0)); }
  g.stroke(); g.restore();
}
/** an inked box (9 units), with a red tick when on */
export function pxBox(g: CanvasRenderingContext2D, x: number, y: number, on: boolean): void {
  g.save(); g.strokeStyle = PAL.ink; g.lineWidth = 0.9; g.strokeRect(x + 0.5, y + 0.5, 8, 8);
  if (on) { g.strokeStyle = PAL.red; g.lineWidth = 1.4; g.lineCap = 'round'; g.beginPath(); g.moveTo(x + 1.5, y + 4.5); g.lineTo(x + 4, y + 7.5); g.lineTo(x + 10, y - 0.5); g.stroke(); }
  g.restore();
}
/** a hand-drawn loop round a word */
export function pxRing(g: CanvasRenderingContext2D, cx: number, cy: number, rx: number, ry: number, c: Hex = PAL.red, seed = 1): void {
  void seed;
  g.save(); g.strokeStyle = c; g.lineWidth = 1; g.lineCap = 'round';
  g.beginPath();
  const steps = 48;
  for (let i = 0; i <= steps * 1.08; i++) { const a = -2.3 + (i / steps) * Math.PI * 2, k = 1 + (i / steps) * 0.07; const px = cx + Math.cos(a) * rx * k, py = cy + Math.sin(a) * ry * k; if (i) g.lineTo(px, py); else g.moveTo(px, py); }
  g.stroke(); g.restore();
}
/** a pencil slider: a graphite rule with end ticks and an inked notch at t (0..1) */
export function pxSlider(g: CanvasRenderingContext2D, x: number, y: number, w: number, t: number): void {
  pxRect(g, x, y, w, 0.8, PAL.pencil);
  pxRect(g, x, y - 2, 0.8, 5, PAL.pencil); pxRect(g, x + w - 0.8, y - 2, 0.8, 5, PAL.pencil);
  for (let i = 1; i < 4; i++) pxRect(g, x + (w * i) / 4, y - 1, 0.8, 3, PAL.paper3);
  const p = x + (w - 1) * Math.min(1, Math.max(0, t));
  pxRect(g, p - 1, y - 4, 2.6, 9, PAL.ink);
}

// ------------------------------------------------------------------------------------------------ paper
/** aged paper: mottled, a fibre speckle, foxing toward the edges, faint rules and a red margin. r12-fonts: painted at
 *  layout resolution into a scratch canvas and drawn smooth through the context's scale */
export function pxPaper(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, seed: number, o: { rule?: number; y0?: number; margin?: number; tint?: Hex; edge?: number } = {}): void {
  w = Math.max(1, Math.round(w)); h = Math.max(1, Math.round(h));
  const R = new Rnd(seed);
  const [tr, tg, tb] = rgb(o.tint ?? PAL.paper);
  const sc = document.createElement('canvas'); sc.width = w; sc.height = h;
  const sg = sc.getContext('2d')!;
  const img = sg.createImageData(w, h), d = img.data;
  const blots: [number, number, number, number][] = [];
  for (let i = 0; i < 10; i++) blots.push([R.r() * w, R.r() * h, 8 + R.r() * 26, R.r() < 0.55 ? -1 : 1]);
  const edge = o.edge ?? 1;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    let v = 0;
    for (const [bx, by, br, s] of blots) { const q = ((i - bx) ** 2 + (j - by) ** 2) / (br * br); if (q < 1) v += s * (1 - q) * 0.07; }
    const ex = Math.min(i, w - 1 - i), ey = Math.min(j, h - 1 - j), e = Math.min(ex, ey);
    v -= edge * (e < 1 ? 0.22 : e < 3 ? 0.1 : e < 7 ? 0.04 : 0);
    if (((i * 73856093) ^ (j * 19349663) ^ seed) % 97 === 0) v -= 0.06;
    const k = 1 + v, o4 = (j * w + i) * 4;
    d[o4] = tr * k; d[o4 + 1] = tg * k; d[o4 + 2] = tb * k * (1 + Math.min(0, v) * 0.3); d[o4 + 3] = 255;
  }
  sg.putImageData(img, 0, 0);
  g.save(); g.imageSmoothingEnabled = true; g.drawImage(sc, x, y, w, h); g.restore();
  if (o.rule) for (let ry = y + (o.y0 ?? o.rule * 2); ry < y + h - 4; ry += o.rule) pxLine(g, x + 2, ry, x + w - 3, ry, PAL.rule, { dash: 0 });
  if (o.margin !== undefined) pxLine(g, x + o.margin, y + 1, x + o.margin, y + h - 2, PAL.red2);
}

// ------------------------------------------------------------------------------------------------ the crisp pass
/** the old palette snap is gone; the canvas stays as painted (r13-fonts: the type is already hard pixels) */
export function crisp(c: HTMLCanvasElement, o: { dither?: number; alpha?: number } = {}): HTMLCanvasElement { void o; return c; }

/** a texture for an ink canvas (mipmapped when small; r13-fonts: nearest when magnified, so pixel type stays crisp) */
export function pxTexture(c: HTMLCanvasElement): THREE.CanvasTexture {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.magFilter = THREE.NearestFilter; // r13-fonts
  t.userData.keepSmooth = true;
  return t;
}
/** make an existing canvas texture nearest-filtered */
export function nearest(t: THREE.Texture): void { t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.anisotropy = 1; t.needsUpdate = true; }
