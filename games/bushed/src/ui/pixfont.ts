// r11-fonts: THE PIXEL TYPE. Every word the game paints on a canvas (signs, labels, papers, the phone, gauges, decals,
// cards) is set in one of six pixel-art faces at its native pixel grid, scaled by whole numbers with nearest
// sampling, from a hard (thresholded) mask: no antialiasing, no blur, no vector faces. The DOM UI uses the same faces
// (src/ui/type.ts PIXEL_CSS). All files in public/assets/fonts, credited in CREDITS.md:
//
//   display  Alagard UI   (Hewett Tsoi; Alagard + composite accents)  16 px em, caps 11   titles, the UI's voice
//   body     Jersey 10    (Sarah Cadigan-Fried, OFL)                  18.67 px em, caps 10  readable print: notes, labels, phone
//   big      Jersey 15    (Sarah Cadigan-Fried, OFL)                  27 px em, caps 15   sign lettering, big numbers
//   label    Silkscreen   (Jason Kottke, OFL)                         8 px em, caps 5     small caps: tags, badges, stamps
//   small    Micro 5      (Sarah Cadigan-Fried, OFL)                  11 px em, caps 5    the fine print
//   hand     Tiny5 Italic (Stefan Schmidt, OFL)                       16 px em, caps 10   handwriting: notes, chalk, markers (its slant needs 16 px)
//
// API (canvas 2D; x, y in the target's units; scale s = how many target pixels one font pixel covers):
//   await loadPixelFonts()                       once at boot (src/ui/paper.ts loadFonts calls it); idempotent
//   pixelText(g, text, x, y, { face, s | size, color, align, baseline, maxW, outline, shadow, bold, track }) -> { w, h, s }
//   pixelWidth(text, face, s)                    advance width in target px
//   pixelScale(face, size)                       the whole scale that matches a vector font-size `size` (caps ~0.7 em)
//   pixelFit(text, face, maxW, sMax)             the largest whole scale <= sMax at which text fits maxW
//   pixelLines(text, face, s, maxW)              word-wrapped lines;   pixelWrap(g, text, x, y, maxW, o) -> y after
//   pixelFont(face, s)                           a CSS font string at the native grid (for DOM or a raw fillText)
//   PIX[face]                                    { family, file, em, cap, asc, desc }
//   pxFill(g, text, x, y, maxW?) / pxMeasure(g, text)   drop-ins for fillText / measureText (g.font picks face + scale)
//   pixelTitle(g, text, x, y, { s, color, band, outlines, extrude, shadow, align, baseline }) -> { w, h, s }
//                                                GG Display (Gacha Garage's hand-pixelled title face) as chunky
//                                                3D pixel-block letters; TITLE_BUSHED = the house look;
//                                                pixelTitleCanvas(text, o) the composed block at 1x; pixelTitleWidth(text)
// Baselines: 'alphabetic' (y = baseline), 'top' (y = top of the capitals), 'middle' (y = middle of the capitals),
// 'bottom' (y = bottom of the descenders). Accented capitals rise above 'top' (as in print).

import { GGD, GGD_CAP, GGD_SPACE, GGD_TRACK } from './ggdisplay_glyphs'; // r11-fonts: GG Display, the titles' face

export type PixFace = 'display' | 'body' | 'big' | 'label' | 'small' | 'hand';
export interface PixDef { family: string; file: string; em: number; cap: number; asc: number; desc: number }
export const PIX: Record<PixFace, PixDef> = {
  display: { family: 'Alagard UI', file: 'AlagardUI.ttf', em: 16, cap: 11, asc: 16, desc: 3 },
  body: { family: 'Jersey 10', file: 'Jersey10.ttf', em: 1400 / 75, cap: 10, asc: 15, desc: 3 },
  big: { family: 'Jersey 15', file: 'Jersey15.ttf', em: 27, cap: 15, asc: 21, desc: 5 },
  label: { family: 'Silkscreen', file: 'Silkscreen.ttf', em: 8, cap: 5, asc: 9, desc: 2 },
  small: { family: 'Micro 5', file: 'Micro5.ttf', em: 11, cap: 5, asc: 8, desc: 2 },
  // r11-fonts: Tiny5 Italic's slant steps on a half-pixel grid: at 8 px it rasterises garbled ("Fvar tvi"), at 16 px every
  // edge lands on a whole pixel, so 16 px is its native grid (caps 10)
  hand: { family: 'Tiny5 Hand', file: 'Tiny5-Italic.ttf', em: 16, cap: 10, asc: 18, desc: 4 },
};
export const PIX_FACES = Object.keys(PIX) as PixFace[];

/** a CSS / canvas font string for a face at whole scale s (one font pixel = s px) */
export function pixelFont(face: PixFace, s = 1): string { const d = PIX[face]; return `${+(d.em * s).toFixed(4)}px '${d.family}'`; }

// ------------------------------------------------------------------------------------------------ loading
let loading: Promise<void> | null = null;
let added = false;
const ready = new Set<PixFace>();
const waiters: (() => void)[] = [];
function addFaces(): void {
  if (added || typeof document === 'undefined' || typeof FontFace === 'undefined') return;
  added = true;
  const fs = (document as unknown as { fonts: FontFaceSet }).fonts;
  loading = Promise.all(PIX_FACES.map(async (k) => {
    const d = PIX[k];
    try {
      const f = new FontFace(d.family, `url(assets/fonts/${d.file})`, { display: 'block' });
      fs.add(f); await f.load();
    } catch { /* the face stays missing: pixelText still draws hard pixels in the fallback */ }
    ready.add(k);
  })).then(() => { masks.clear(); tinted.clear(); for (const w of waiters.splice(0)) { try { w(); } catch { /* fine */ } } });
}
/** load the six faces (once); resolves when all have loaded or failed */
export function loadPixelFonts(): Promise<void> { addFaces(); return loading ?? Promise.resolve(); }
/** true once every face has loaded */
export function pixelFontsReady(): boolean { return ready.size === PIX_FACES.length; }
/** call back once the faces are in (now, if they already are): for painters that ran too early */
export function onPixelFonts(cb: () => void): void { if (pixelFontsReady()) cb(); else { waiters.push(cb); addFaces(); } }

// ------------------------------------------------------------------------------------------------ masks
// One mask per (face, text): the line set at the native em on whole pixels, alpha thresholded to 0 / 255, white ink.
interface Mask { c: HTMLCanvasElement | null; w: number; x0: number; base: number }
const PAD = 2;
const masks = new Map<string, Mask>();
let mctx: CanvasRenderingContext2D | null = null;
function measureCtx(): CanvasRenderingContext2D {
  if (!mctx) { const c = document.createElement('canvas'); c.width = c.height = 8; mctx = c.getContext('2d')!; }
  return mctx;
}
/** what a face lacks, swapped for what it has (Alagard UI has no guillemets, oe, degree or narrow spaces) */
// glyphs a face lacks (checked against each font's cmap), swapped for what it has
const FRAC: Record<string, string> = { '½': '1/2', '¼': '1/4', '¾': '3/4', '⅓': '1/3', '²': '2', '³': '3' };
const SUBST: Partial<Record<PixFace, Record<string, string>>> = {
  // (« » ° î ï Î Ï Û Ù Ë Ä Ÿ ÿ were added to Alagard UI by src/places/tools/print/alagard_ui_patch.py)
  display: { ...FRAC, 'œ': 'oe', 'Œ': 'OE', '×': 'x', '©': '(c)', '®': '(r)', '™': 'TM' },
  body: FRAC, big: FRAC, small: FRAC, label: { '⅓': '1/3' },
};
const SPACES: Record<string, string> = { ' ': ' ', ' ': ' ', ' ': ' ', ' ': ' ', ' ': ' ' };
export function pixelPlain(text: string, face: PixFace = 'display'): string {
  const t = SUBST[face];
  let o = '';
  for (const ch of text) o += SPACES[ch] ?? (t && t[ch]) ?? ch;
  return o;
}
function mask(face: PixFace, text: string): Mask {
  const key = face + '\u0001' + text;
  const hit = masks.get(key);
  if (hit) { masks.delete(key); masks.set(key, hit); return hit; }
  addFaces();
  const d = PIX[face];
  const g = measureCtx();
  g.font = pixelFont(face, 1);
  const w = Math.max(0, Math.round(g.measureText(text).width));
  const base = PAD + d.asc + 2, H = base + d.desc + PAD + 2, W = w + PAD * 2 + 4;
  let c: HTMLCanvasElement | null = null;
  if (w > 0 && text.trim()) {
    c = document.createElement('canvas'); c.width = W; c.height = H;
    const x = c.getContext('2d', { willReadFrequently: true })!;
    x.font = pixelFont(face, 1); x.textBaseline = 'alphabetic'; x.textAlign = 'left'; x.fillStyle = '#fff';
    x.fillText(text, PAD, base);
    const im = x.getImageData(0, 0, W, H), p = im.data;
    for (let i = 0; i < p.length; i += 4) { const on = p[i + 3] >= 128; p[i] = p[i + 1] = p[i + 2] = 255; p[i + 3] = on ? 255 : 0; }
    x.putImageData(im, 0, 0);
  }
  const m: Mask = { c, w, x0: PAD, base };
  // only keep what was set in the real face (a fallback before the font loads is redrawn later)
  if (ready.has(face)) { masks.set(key, m); if (masks.size > 600) masks.delete(masks.keys().next().value as string); }
  return m;
}
// the mask in a colour (cached per colour; a scratch canvas per call otherwise)
const tinted = new Map<string, HTMLCanvasElement>();
function tint(m: Mask, color: string, key: string, keep: boolean): HTMLCanvasElement {
  const k = key + '\u0002' + color;
  const hit = keep ? tinted.get(k) : undefined;
  if (hit && hit.width === m.c!.width && hit.height === m.c!.height) return hit;
  const c = document.createElement('canvas'); c.width = m.c!.width; c.height = m.c!.height;
  const x = c.getContext('2d')!;
  x.drawImage(m.c!, 0, 0); x.globalCompositeOperation = 'source-in'; x.fillStyle = color; x.fillRect(0, 0, c.width, c.height);
  if (keep) tinted.set(k, c);
  if (tinted.size > 400) tinted.delete(tinted.keys().next().value as string);
  return c;
}
// a pixel bold: every stroke one font pixel wider to the right
function emboldened(m: Mask): Mask {
  if (!m.c) return m;
  const c = document.createElement('canvas'); c.width = m.c.width + 1; c.height = m.c.height;
  const x = c.getContext('2d')!; x.drawImage(m.c, 0, 0); x.drawImage(m.c, 1, 0);
  return { c, w: m.w + 1, x0: m.x0, base: m.base };
}

/** advance width of text in a face at whole scale s (target px), with `track` extra font pixels between letters */
export function pixelWidth(text: string, face: PixFace = 'body', s = 1, track = 0): number {
  const t = pixelPlain(text, face);
  if (!track) return mask(face, t).w * s;
  let w = 0; const ch = [...t];
  for (const c of ch) w += mask(face, c).w;
  return (w + track * Math.max(0, ch.length - 1)) * s;
}
/** the whole scale at which a face matches a vector font-size (its capitals about 0.7 em) */
export function pixelScale(face: PixFace, size: number): number { return Math.max(1, Math.round((size * 0.7) / PIX[face].cap)); }
/** the largest whole scale <= sMax at which text fits in maxW (1 at least) */
export function pixelFit(text: string, face: PixFace, maxW: number, sMax: number, track = 0): number {
  const w1 = pixelWidth(text, face, 1, track);
  return Math.max(1, Math.min(Math.floor(sMax), Math.floor(maxW / Math.max(1, w1))));
}

export interface PixTextOpts {
  face?: PixFace;
  /** whole scale: one font pixel = s target px (wins over size) */
  s?: number;
  /** a vector font-size to match (picks s with pixelScale) */
  size?: number;
  color?: string;
  align?: 'left' | 'center' | 'right';
  baseline?: 'alphabetic' | 'top' | 'middle' | 'bottom';
  /** fit: step the scale down, then squeeze whole columns (nearest) to this width */
  maxW?: number;
  /** a hard outline n font pixels wide (n x s target px) */
  outline?: { n?: number; color: string };
  /** a hard offset shadow in font pixels */
  shadow?: { dx: number; dy: number; color: string };
  /** GG's stepped block shadow (the "3D pixel-block" letter): the outlined silhouette repeated n times, dx / dy font px a step */
  extrude?: { dx: number; dy: number; n: number; color: string };
  bold?: boolean;
  /** extra font pixels between letters */
  track?: number;
  /** alpha for the ink (whole pixels still) */
  alpha?: number;
}

/** pixel type on a canvas: hard pixels at a whole scale; returns the drawn width / cap height in target px and the scale */
export function pixelText(g: CanvasRenderingContext2D, text: string, x: number, y: number, o: PixTextOpts = {}): { w: number; h: number; s: number } {
  const face = o.face ?? 'body', d = PIX[face];
  const t = pixelPlain(text, face);
  let s = Math.max(1, Math.round(o.s ?? (o.size ? pixelScale(face, o.size) : 1)));
  const track = o.track ?? 0;
  let w1 = pixelWidth(t, face, 1, track) + (o.bold ? 1 : 0);
  if (o.maxW) while (s > 1 && w1 * s > o.maxW) s--;
  let W = w1 * s;
  const squeeze = o.maxW && W > o.maxW ? o.maxW / W : 1;
  W = Math.round(W * squeeze);
  const ax = o.align === 'center' ? W / 2 : o.align === 'right' ? W : 0;
  const bl = o.baseline ?? 'alphabetic';
  const by = bl === 'top' ? d.cap * s : bl === 'middle' ? Math.round((d.cap * s) / 2) : bl === 'bottom' ? -d.desc * s : 0;
  const X = Math.round(x - ax), Y = Math.round(y + by);
  if (!t.trim()) return { w: W, h: d.cap * s, s };
  // the line as one mask (or letter by letter when tracked)
  const parts: { m: Mask; key: string; dx: number }[] = [];
  if (!track) { let m = mask(face, t); if (o.bold) m = emboldened(m); parts.push({ m, key: face + t + (o.bold ? 'b' : ''), dx: 0 }); }
  else { let dx = 0; for (const ch of t) { let m = mask(face, ch); if (o.bold) m = emboldened(m); parts.push({ m, key: face + ch + (o.bold ? 'b' : ''), dx }); dx += m.w + track; } }
  g.save();
  g.imageSmoothingEnabled = false;
  if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
  const draw = (col: string, ox: number, oy: number) => {
    for (const p of parts) {
      if (!p.m.c) continue;
      const c = tint(p.m, col, p.key, ready.has(face));
      const dw = Math.round(c.width * s * squeeze), dh = c.height * s;
      g.drawImage(c, X + Math.round((p.dx - p.m.x0 + ox) * s * squeeze), Y - p.m.base * s + oy * s, dw, dh);
    }
  };
  const on = o.outline ? Math.max(1, o.outline.n ?? 1) : 0;
  const sil = (col: string, dx: number, dy: number) => { for (let oy = -on; oy <= on; oy++) for (let ox = -on; ox <= on; ox++) draw(col, ox + dx, oy + dy); };
  if (o.extrude) for (let i = Math.max(1, o.extrude.n); i >= 1; i--) sil(o.extrude.color, o.extrude.dx * i, o.extrude.dy * i); // r11-fonts
  if (o.shadow) draw(o.shadow.color, o.shadow.dx, o.shadow.dy);
  if (o.outline) { for (let oy = -on; oy <= on; oy++) for (let ox = -on; ox <= on; ox++) if (ox || oy) draw(o.outline.color, ox, oy); }
  draw(o.color ?? (typeof g.fillStyle === 'string' ? g.fillStyle : '#1b120c'), 0, 0);
  g.restore();
  return { w: W, h: d.cap * s, s };
}

/** words wrapped to maxW at scale s (explicit '\n' breaks too) */
export function pixelLines(text: string, face: PixFace, s: number, maxW: number, track = 0): string[] {
  const out: string[] = [];
  for (const para of text.split('\n')) {
    let line = '';
    for (const w of para.split(/\s+/).filter(Boolean)) {
      const t = line ? line + ' ' + w : w;
      if (line && pixelWidth(t, face, s, track) > maxW) { out.push(line); line = w; } else line = t;
    }
    out.push(line);
  }
  return out;
}
/** wrapped pixel text; lh = line pitch in target px (default (cap + desc + 4) x s); returns the y under the last line */
export function pixelWrap(g: CanvasRenderingContext2D, text: string, x: number, y: number, maxW: number, o: PixTextOpts & { lh?: number; maxLines?: number } = {}): number {
  const face = o.face ?? 'body', d = PIX[face];
  const s = Math.max(1, Math.round(o.s ?? (o.size ? pixelScale(face, o.size) : 1)));
  const lh = o.lh ?? (d.cap + d.desc + 4) * s;
  const lines = pixelLines(text, face, s, maxW, o.track);
  const n = Math.min(lines.length, o.maxLines ?? 999);
  for (let i = 0; i < n; i++) {
    let t = lines[i];
    if (i === n - 1 && n < lines.length) t = t.replace(/[\s.,;:]*$/, '') + '...';
    const ax = o.align === 'center' ? x + maxW / 2 : o.align === 'right' ? x + maxW : x;
    pixelText(g, t, ax, y, { ...o, s, maxW: undefined });
    y += lh;
  }
  return y;
}

/** the pixel face that stands in for a vector font stack (for code written with CSS font strings) */
export function pixFaceFor(css = ''): PixFace {
  const f = css.toLowerCase();
  if (/caveat|patrick|homemade|pacifico|cursive|brush|marker|hand/.test(f)) return 'hand';
  if (/micro|tiny|small/.test(f)) return 'small';
  if (/silkscreen|label/.test(f)) return 'label';
  if (/alfa|slab|narrow|anton|impact|bebas|oswald|black|jersey 15/.test(f)) return 'big';
  if (/alagard|fell|georgia|garamond|cormorant|serif(?!.*sans)|cinzel|times/.test(f) && !/sans-serif/.test(f)) return 'display';
  return 'body';
}
/** the px size in a CSS font string ('bold 22px Arial' -> 22) */
export function cssPx(css: string, def = 16): number { const m = /(\d+(?:\.\d+)?)px/.exec(css); return m ? +m[1] : def; }

/** the face and whole scale a canvas's current font maps to (size x 0.7 = the capitals, rounded a hair down) */
export function pixOfCss(css: string, face?: PixFace): { face: PixFace; s: number } {
  const px = cssPx(css);
  let f = face ?? pixFaceFor(css);
  // small print stays small: under ~12 px a vector size maps to Micro 5, a slab under ~20 px to Jersey 10
  if (!face && px <= 11.5 && f !== 'label' && f !== 'hand') f = 'small';
  else if (!face && f === 'big' && px < 20) f = 'body';
  return { face: f, s: Math.max(1, Math.round((px * 0.7) / PIX[f].cap - 0.1)) };
}
/**
 * a drop-in for g.fillText: the same words where fillText would put them (g.font picks the face and the scale,
 * g.textAlign / g.textBaseline / g.fillStyle are honoured), set in pixel type. Returns the drawn width.
 */
export function pxFill(g: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth?: number, o: PixTextOpts = {}): number {
  const p = pixOfCss(g.font, o.face);
  const a = g.textAlign, b = g.textBaseline;
  return pixelText(g, text, x, y, {
    s: p.s, ...o, face: p.face, maxW: maxWidth ?? o.maxW,
    align: o.align ?? (a === 'center' ? 'center' : a === 'right' || a === 'end' ? 'right' : 'left'),
    baseline: o.baseline ?? (b === 'middle' ? 'middle' : b === 'top' || b === 'hanging' ? 'top' : b === 'bottom' || b === 'ideographic' ? 'bottom' : 'alphabetic'),
    color: o.color ?? (typeof g.fillStyle === 'string' ? g.fillStyle : undefined),
  }).w;
}
/** a drop-in for g.measureText(text).width under pxFill */
export function pxMeasure(g: CanvasRenderingContext2D, text: string, face?: PixFace): number {
  const p = pixOfCss(g.font, face);
  return pixelWidth(text, p.face, p.s);
}

// ------------------------------------------------------------------------------------------------ r11-fonts: titles
// GG Display (Gacha Garage's own hand-pixelled title face, src/ui/ggdisplay_glyphs.ts): 16 px caps, 4 px stems, set as
// GG sets its card titles: chunky pixel-block letters, a two-tone printed ink (band), hard keylines (outlines, innermost
// first) and a stepped block extrusion (the "3D" side of the letters), all composed on the native grid and drawn at a
// whole scale with nearest sampling. Capitals, digits and ! ? ' & - . , : / ·; lowercase is set in capitals and the
// French accents are cut as chunky marks over the capitals.
const ACC = 6, DESC = 4; // rows above the caps for accents, below the baseline for the cedilla, Q and comma tails
const MARKS: Record<string, string[]> = {
  acute: ['...###', '.####.', '###...'], grave: ['###...', '.####.', '...###'],
  circ: ['..####..', '.######.', '###..###'], uml: ['###..###', '###..###', '###..###'], ced: ['.###', '..##', '###.'],
};
const EXTRA: Record<string, string[]> = { // a few marks GG Display does not carry, cut to its weight
  ':': ['....', '....', '....', '....', '.##.', '####', '####', '.##.', '....', '....', '....', '....', '.##.', '####', '####', '.##.'],
  '·': ['....', '....', '....', '....', '....', '....', '.##.', '####', '####', '.##.', '....', '....', '....', '....', '....', '....'],
  '/': ['.......####', '......####.', '......####.', '.....####..', '.....####..', '....####...', '....####...', '...####....',
    '...####....', '..####.....', '..####.....', '.####......', '.####......', '####.......', '####.......', '###........'],
};
const ACCENTED: Record<string, [string, string]> = {
  'É': ['E', 'acute'], 'È': ['E', 'grave'], 'Ê': ['E', 'circ'], 'Ë': ['E', 'uml'], 'À': ['A', 'grave'], 'Â': ['A', 'circ'],
  'Ä': ['A', 'uml'], 'Î': ['I', 'circ'], 'Ï': ['I', 'uml'], 'Ô': ['O', 'circ'], 'Ö': ['O', 'uml'], 'Û': ['U', 'circ'],
  'Ù': ['U', 'grave'], 'Ü': ['U', 'uml'], 'Ç': ['C', 'ced'], 'Ÿ': ['Y', 'uml'],
};
interface TGlyph { w: number; rows: (x: number, y: number) => boolean; mark?: string[]; markBelow?: boolean }
function tglyph(ch0: string): TGlyph | null {
  const ch = ch0.toUpperCase();
  if (ch === ' ') return null;
  const acc = ACCENTED[ch];
  const base = acc ? acc[0] : ch;
  const ex = EXTRA[base];
  let g: TGlyph;
  if (ex) g = { w: ex[0].length, rows: (x, y) => ex[y]?.[x] === '#' };
  else {
    const d = GGD[base] ?? GGD['?'];
    g = { w: d[0], rows: (x, y) => y < d[1].length && ((d[1][y] >> (d[0] - 1 - x)) & 1) === 1 };
  }
  if (acc) { g.mark = MARKS[acc[1]]; g.markBelow = acc[1] === 'ced'; }
  return g;
}
/** the letters' mask on the native grid: rows ACC above the caps, DESC below the baseline */
function titleMask(text: string, track = 0): { m: Uint8Array; w: number; h: number; spans: [number, number][] } {
  const gl = [...text].map(tglyph);
  let w = 0;
  for (let i = 0; i < gl.length; i++) { const g = gl[i]; w += g ? g.w : GGD_SPACE; if (i < gl.length - 1) w += GGD_TRACK + track; }
  const h = ACC + GGD_CAP + DESC, m = new Uint8Array(Math.max(1, w) * h), spans: [number, number][] = [];
  let x0 = 0;
  for (let i = 0; i < gl.length; i++) {
    const g = gl[i];
    if (g) {
      for (let y = 0; y < GGD_CAP + DESC; y++) for (let x = 0; x < g.w; x++) if (g.rows(x, y)) m[(ACC + y) * w + x0 + x] = 1;
      if (g.mark) {
        const mw = g.mark[0].length, mx = x0 + Math.round((g.w - mw) / 2), my = g.markBelow ? ACC + GGD_CAP : ACC - g.mark.length - 1;
        g.mark.forEach((r, yy) => { for (let xx = 0; xx < mw; xx++) if (r[xx] === '#') m[(my + yy) * w + mx + xx] = 1; });
      }
      spans.push([x0, x0 + g.w]);
      x0 += g.w;
    } else x0 += GGD_SPACE;
    if (i < gl.length - 1) x0 += GGD_TRACK + track;
  }
  return { m, w: Math.max(1, w), h, spans };
}
export interface PixTitleOpts {
  /** whole scale: one font pixel = s target px */
  s?: number;
  /** letter colour; fills: per-letter colours (cycled) instead */
  color?: string; fills?: string[];
  /** a hard two-tone split across the letters: rows below `at` (0..1 of the cap height) in `color` */
  band?: { at: number; color: string };
  /** hard keylines, innermost first: n font pixels each (square) */
  outlines?: { n?: number; color: string }[];
  /** the stepped block side of the letters (GG's "3D pixel-block"): n steps of dx / dy font px, in `color`; `edge` keys its far rim */
  extrude?: { dx: number; dy: number; n: number; color: string; edge?: string };
  /** a hard drop shadow of the whole block in font px */
  shadow?: { dx: number; dy: number; color: string };
  track?: number;
  align?: 'left' | 'center' | 'right';
  /** 'top' = top of the capitals (accents rise above), 'alphabetic' = baseline, 'middle' = middle of the capitals */
  baseline?: 'alphabetic' | 'top' | 'middle';
}
const tcache = new Map<string, { c: HTMLCanvasElement; ox: number; oy: number }>();
function hexRgb(c: string): [number, number, number, number] {
  const x = document.createElement('canvas').getContext('2d')!; x.fillStyle = c; const v = x.fillStyle as string;
  if (v.startsWith('#')) return [parseInt(v.slice(1, 3), 16), parseInt(v.slice(3, 5), 16), parseInt(v.slice(5, 7), 16), 255];
  const p = v.match(/[\d.]+/g)!.map(Number); return [p[0], p[1], p[2], Math.round((p[3] ?? 1) * 255)];
}
/**
 * A title in GG Display on its native grid (one font pixel = one canvas pixel): the composed block (extrusion, shadow,
 * keylines, letters). ox / oy: where the letters' pen origin (left edge, top of the accent room) sits in it.
 */
export function pixelTitleCanvas(text: string, o: PixTitleOpts = {}): { c: HTMLCanvasElement; ox: number; oy: number } {
  const key = JSON.stringify([text, o.color, o.fills, o.band, o.outlines, o.extrude, o.shadow, o.track]);
  const hit = tcache.get(key);
  if (hit) return hit;
  const T = titleMask(text, o.track ?? 0);
  const outl = o.outlines ?? [], pad = outl.reduce((a, b) => a + Math.max(1, b.n ?? 1), 0);
  const ex = o.extrude, sh = o.shadow;
  const exL = Math.max(0, ex ? -ex.dx * ex.n : 0, sh ? -sh.dx : 0), exR = Math.max(0, ex ? ex.dx * ex.n : 0, sh ? sh.dx : 0);
  const exT = Math.max(0, ex ? -ex.dy * ex.n : 0, sh ? -sh.dy : 0), exB = Math.max(0, ex ? ex.dy * ex.n : 0, sh ? sh.dy : 0);
  const W = T.w + 2 * pad + exL + exR, H = T.h + 2 * pad + exT + exB, ox = pad + exL, oy = pad + exT;
  // the silhouettes: the letters, then each keyline ring dilated out of the last
  const lay: Uint8Array[] = [];
  let cur = new Uint8Array(W * H);
  for (let y = 0; y < T.h; y++) for (let x = 0; x < T.w; x++) if (T.m[y * T.w + x]) cur[(y + oy) * W + x + ox] = 1;
  lay.push(cur);
  for (const ol of outl) {
    const n = Math.max(1, ol.n ?? 1), nx = new Uint8Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (cur[y * W + x])
      for (let dy = -n; dy <= n; dy++) for (let dx = -n; dx <= n; dx++) { const X = x + dx, Y = y + dy; if (X >= 0 && Y >= 0 && X < W && Y < H) nx[Y * W + X] = 1; }
    lay.push(nx); cur = nx;
  }
  const sil = lay[lay.length - 1];
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const x = c.getContext('2d')!, im = x.createImageData(W, H), p = im.data;
  const put = (mask: Uint8Array, col: [number, number, number, number] | ((x: number, y: number) => [number, number, number, number]), dx = 0, dy = 0) => {
    for (let y = 0; y < H; y++) for (let xx = 0; xx < W; xx++) {
      if (!mask[y * W + xx]) continue;
      const X = xx + dx, Y = y + dy;
      if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
      const v = typeof col === 'function' ? col(xx, y) : col, q = (Y * W + X) * 4;
      p[q] = v[0]; p[q + 1] = v[1]; p[q + 2] = v[2]; p[q + 3] = v[3];
    }
  };
  if (ex) {
    const ce = hexRgb(ex.color), cr = ex.edge ? hexRgb(ex.edge) : ce;
    for (let i = Math.max(1, ex.n); i >= 1; i--) put(sil, i === ex.n ? cr : ce, ex.dx * i, ex.dy * i);
  }
  if (sh) put(sil, hexRgb(sh.color), sh.dx, sh.dy);
  for (let k = lay.length - 1; k >= 1; k--) put(lay[k], hexRgb(outl[k - 1].color));
  const fill = hexRgb(o.color ?? '#ecdfbf'), fills = o.fills?.map(hexRgb), band = o.band ? hexRgb(o.band.color) : null;
  const bandY = o.band ? oy + ACC + Math.round(GGD_CAP * o.band.at) : 1e9;
  put(lay[0], (xx, y) => {
    if (band && y >= bandY) return band;
    if (fills) { const lx = xx - ox; const i = T.spans.findIndex(([a, b]) => lx >= a && lx < b + GGD_TRACK); return fills[Math.max(0, i) % fills.length]; }
    return fill;
  });
  x.putImageData(im, 0, 0);
  const r = { c, ox, oy };
  tcache.set(key, r); if (tcache.size > 64) tcache.delete(tcache.keys().next().value as string);
  return r;
}
/** a title's advance width in font pixels (the letters only, no keylines) */
export function pixelTitleWidth(text: string, track = 0): number { return titleMask(text, track).w; }
/** draw a GG Display title at whole scale s; x / y place the letters (align, baseline); returns the drawn size in target px */
export function pixelTitle(g: CanvasRenderingContext2D, text: string, x: number, y: number, o: PixTitleOpts = {}): { w: number; h: number; s: number } {
  const s = Math.max(1, Math.round(o.s ?? 1));
  const { c, ox, oy } = pixelTitleCanvas(text, o);
  const lw = pixelTitleWidth(text, o.track ?? 0) * s;
  const ax = o.align === 'center' ? lw / 2 : o.align === 'right' ? lw : 0;
  const bl = o.baseline ?? 'top';
  const by = bl === 'alphabetic' ? (ACC + GGD_CAP) * s : bl === 'middle' ? (ACC + GGD_CAP / 2) * s : ACC * s;
  g.save(); g.imageSmoothingEnabled = false;
  g.drawImage(c, Math.round(x - ax - ox * s), Math.round(y - by - oy * s), c.width * s, c.height * s);
  g.restore();
  return { w: c.width * s, h: c.height * s, s };
}
/** GG's title look in BUSHED's ink: bone letters with a darker printed band, an ink keyline, a leather block side */
export const TITLE_BUSHED: PixTitleOpts = {
  color: '#ecdfbf', band: { at: 0.56, color: '#cdbb93' }, outlines: [{ n: 1, color: '#0d0907' }],
  extrude: { dx: 1, dy: 1, n: 4, color: '#6c3820', edge: '#0d0907' },
};
