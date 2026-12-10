// r13-fonts: THE PIXEL TYPE (owner, round 13: "always and only use high res pixel art fonts"; replaces round 12's smooth
// faces). Every word the game paints on a canvas (labels, papers, the phone, gauges, decals, cards, signs) is set here
// in a high-resolution pixel-art face, at its native pixel grid, from a hard (thresholded) mask, blown up by whole
// numbers with nearest sampling and snapped to whole device pixels: no antialiasing, no blur, no smooth fonts. The DOM
// UI uses the same faces through the tokens in src/ui/type.ts (FONT). Files in public/assets/fonts, credited in
// CREDITS.md (licences shipped beside them):
//
//   pixel face            em px  caps  by / licence                                  ladder of roles that use it
//   Pixel Operator          16     9   Jayvee Enaguas, CC0                            ui body serif label small
//   Pixel Operator Bold     16     9   Jayvee Enaguas, CC0                            (bold of the above)
//   Pixel Operator Mono     16     9   Jayvee Enaguas, CC0                            type (typewriter, radio log, receipts)
//   Pixel Operator 8         8     7   Jayvee Enaguas, CC0                            the smallest step of ui / type
//   Jacquard 24             43    25   Sarah Cadigan-Fried (Soft Type), OFL           title, display (blackletter)
//   Jacquard 12             21    12   Sarah Cadigan-Fried (Soft Type), OFL           head, display
//   Jacquarda Bastarda 9    13     9   Sarah Cadigan-Fried (Soft Type), OFL           hand (notes, diaries, chalk, tape)
//   Jersey 25 / 20 / 15 / 10   41/34/27/18.67  25/20/15/10   Soft Type, OFL      sign big slab toy (signs, numbers)
//   BUSHED Glyphs           16     9   ours, CC0 (tools/fonts/bushed_glyphs.py)     arrows, notes, stars, fractions...
//
// A role asks for a cap height; the ladder picks the finest face whose whole-number multiple matches it best (a
// 30 px title is Jacquard 24 at 1x, not Jacquard 12 at 2x), so text is always as high-res as the space allows.
//
// API (canvas 2D; x, y in the target's units; s = size: the capitals are about FACES[face].cap x s target px tall):
//   await loadFaces()                                   once at boot; idempotent (paper.ts / type.ts call it)
//   typeText(g, text, x, y, { face, s | size, color, align, baseline, maxW, outline, shadow, bold, track }) -> { w, h, s }
//   typeWidth(text, face, s, track?)                    advance width in target px
//   typeScale(face, size)                               the s whose capitals match a CSS font-size `size` (caps ~0.7 em)
//   typeFit(text, face, maxW, sMax)                     the largest s <= sMax at which text fits maxW
//   typeLines(text, face, s, maxW) / typeWrap(g, text, x, y, maxW, o) -> y after the last line
//   typeFont(face, s)                                   a CSS font string at the chosen face's native grid
//   fillType(g, text, x, y, maxW?) / measureType(g, text)   drop-ins for fillText / measureText: g.font's size picks the
//                                                       step, its family the role (faceFor), weight 600+ is bold
//   titleText(g, text, x, y, o) / titleCanvas(text, o)  a display title (keylines, block extrusion, shadow) in pixels
//   pixFor(face, s) -> { pf, k }                        the pixel face and whole multiple a size resolves to
// Baselines: 'alphabetic' (y = baseline), 'top' (y = top of the capitals), 'middle' (middle of the capitals),
// 'bottom' (bottom of the descenders).

export type Face = 'ui' | 'display' | 'serif' | 'type' | 'hand' | 'sign' | 'big' | 'slab' | 'toy' | 'label' | 'small' | 'body' | 'title' | 'head';

/** a pixel face at its native grid (all metrics in font pixels) */
export type PixKey = 'po' | 'poBold' | 'poMono' | 'po8' | 'jq24' | 'jq12' | 'hand' | 'j25' | 'j20' | 'j15' | 'j10' | 'glyphs';
export interface PixFace { family: string; file: string; em: number; cap: number; x: number; desc: number; top: number; weight?: string; bold?: PixKey }
export const PIX: Record<PixKey, PixFace> = {
  po: { family: 'Pixel Operator', file: 'PixelOperator.woff2', em: 16, cap: 9, x: 7, desc: 2, top: 13, bold: 'poBold' },
  poBold: { family: 'Pixel Operator', file: 'PixelOperator-Bold.woff2', em: 16, cap: 9, x: 7, desc: 2, top: 12, weight: '700' },
  poMono: { family: 'Pixel Operator Mono', file: 'PixelOperatorMono.woff2', em: 16, cap: 9, x: 7, desc: 2, top: 13 },
  po8: { family: 'Pixel Operator 8', file: 'PixelOperator8.woff2', em: 8, cap: 7, x: 5, desc: 1, top: 8 },
  jq24: { family: 'Jacquard 24', file: 'Jacquard24.woff2', em: 43, cap: 25, x: 17, desc: 6, top: 32 },
  jq12: { family: 'Jacquard 12', file: 'Jacquard12.woff2', em: 21, cap: 12, x: 8, desc: 3, top: 16 },
  hand: { family: 'Jacquarda Bastarda 9', file: 'JacquardaBastarda9.woff2', em: 13, cap: 9, x: 6, desc: 3, top: 12 },
  j25: { family: 'Jersey 25', file: 'Jersey25.woff2', em: 41, cap: 25, x: 19, desc: 6, top: 32 },
  j20: { family: 'Jersey 20', file: 'Jersey20.woff2', em: 34, cap: 20, x: 15, desc: 5, top: 25 },
  j15: { family: 'Jersey 15', file: 'Jersey15.woff2', em: 27, cap: 15, x: 11, desc: 4, top: 20 },
  j10: { family: 'Jersey 10', file: 'Jersey10.woff2', em: 1400 / 75, cap: 10, x: 8, desc: 2, top: 14 },
  glyphs: { family: 'BUSHED Glyphs', file: 'BushedGlyphs.woff2', em: 16, cap: 9, x: 7, desc: 2, top: 13 },
};
/** the last resort in every stack: our own pixel symbols (arrows, notes, hearts, stars, fractions) */
const GLYPHS = `'BUSHED Glyphs'`;

export interface FaceDef {
  /** cap height in target px at s = 1 (layout units, kept from the old faces so layouts keep their proportions) */
  cap: number;
  /** the pixel faces this role may use, finest first */
  ladder: PixKey[];
  upper?: boolean;
  /** extra font pixels between letters */
  track?: number;
  /** always bold */
  bold?: boolean;
}
const UI: PixKey[] = ['po', 'po8'];
const SIGN: PixKey[] = ['j25', 'j20', 'j15', 'j10', 'po8'];
export const FACES: Record<Face, FaceDef> = {
  ui: { cap: 10, ladder: UI },
  body: { cap: 10, ladder: UI },
  serif: { cap: 10, ladder: UI },
  small: { cap: 5, ladder: UI },
  label: { cap: 5, ladder: UI, upper: true, track: 1 },
  display: { cap: 11, ladder: ['jq24', 'jq12', 'po'] },
  title: { cap: 25, ladder: ['jq24', 'jq12', 'po'] },
  head: { cap: 12, ladder: ['jq12', 'po'] },
  type: { cap: 10, ladder: ['poMono', 'po8'] },
  hand: { cap: 10, ladder: ['hand', 'po8'] },
  sign: { cap: 10, ladder: SIGN },
  big: { cap: 15, ladder: SIGN },
  slab: { cap: 10, ladder: SIGN },
  toy: { cap: 10, ladder: SIGN },
};
export const FACE_KEYS = Object.keys(FACES) as Face[];
/** every font file the game ships (family, file, CSS weight) */
export const FONT_FILES: { family: string; file: string; weight: string }[] = Object.values(PIX).map((p) => ({ family: p.family, file: p.file, weight: p.weight ?? '400' }));
/** a CSS font-family stack for a pixel family (every stack ends in our pixel symbols, never in a smooth font) */
export function familyStack(family: string): string {
  const known = Object.values(PIX).some((p) => p.family === family);
  return known ? `'${family}', ${GLYPHS}` : `'${PIX[FACES[faceFor(family)].ladder[0]].family}', ${GLYPHS}`;
}
const stackOf = (k: PixKey): string => `'${PIX[k].family}', ${GLYPHS}`;

// ------------------------------------------------------------------------------------------------ picking a step
/** the pixel face and whole multiple k (device px per font px) that best set capitals `capDev` device px tall */
/** the design a face belongs to: a role keeps its own design (Jacquard heads stay Jacquard) while one of its sizes fits */
const DESIGN: Record<PixKey, string> = { po: 'po', poBold: 'po', po8: 'po', poMono: 'mono', jq24: 'jq', jq12: 'jq', hand: 'hand', j25: 'jersey', j20: 'jersey', j15: 'jersey', j10: 'jersey', glyphs: 'glyphs' };
function pickDev(face: Face, capDev: number): { pf: PixKey; k: number } {
  const L = FACES[face].ladder;
  let best: { pf: PixKey; k: number } | null = null, bestCost = 1e9;
  for (let i = 0; i < L.length; i++) {
    const c = PIX[L[i]].cap;
    // r13-fonts: a fallback in another design (Pixel Operator under a Jacquard head or the Bastarda hand) only when
    // the role's own design has no size that fits; within one design, the finer grid
    const other = DESIGN[L[i]] !== DESIGN[L[0]] ? 0.3 : 0;
    for (let k = 1; k <= 24; k++) {
      const h = c * k;
      if (h > capDev * 1.16) break;
      // as close to the asked size as possible, a little in favour of the finer grid (fewer, smaller font pixels)
      const cost = Math.abs(h - capDev) / capDev + 0.035 * (k - 1) + 0.02 * i + other;
      if (cost < bestCost) { bestCost = cost; best = { pf: L[i], k }; }
    }
  }
  if (best) return best;
  // smaller than the smallest face at 1x: that face at 1x (up to 1.5x the size asked), else shrunk (fine print)
  const last = L[L.length - 1], c = PIX[last].cap;
  return { pf: last, k: capDev * 1.5 >= c ? 1 : capDev / c };
}
/** the pixel face and whole multiple a role at size s resolves to (target px per font px) */
export function pixFor(face: Face, s = 1, dev = 1): { pf: PixKey; k: number; scale: number } {
  const r = pickDev(face, Math.max(0.5, FACES[face].cap * s * dev));
  return { ...r, scale: r.k / dev };
}

/** the em (target px) of a face at size s */
export function typeEm(face: Face, s = 1): number { const r = pixFor(face, s); return PIX[r.pf].em * r.scale; }
/** a CSS / canvas font string for a face at size s (the chosen pixel face at a whole multiple of its grid) */
export function typeFont(face: Face, s = 1, bold = false): string {
  const r = pixFor(face, s);
  let pk: PixKey = r.pf;
  if ((bold || FACES[face].bold) && PIX[pk].bold) pk = PIX[pk].bold!;
  return `${PIX[pk].weight ?? '400'} ${+(PIX[pk].em * r.scale).toFixed(4)}px ${stackOf(pk)}`;
}

// ------------------------------------------------------------------------------------------------ loading
let loading: Promise<void> | null = null;
let readyAll = false;
const loaded = new Set<string>();
const waiters: (() => void)[] = [];
function addFaces(): void {
  if (loading || typeof document === 'undefined' || typeof FontFace === 'undefined') return;
  const fs = (document as unknown as { fonts: FontFaceSet }).fonts;
  loading = Promise.all(FONT_FILES.map(async (f) => {
    try {
      const ff = new FontFace(f.family, `url(assets/fonts/${f.file}) format('woff2')`, { weight: f.weight, style: 'normal', display: 'block' });
      fs.add(ff); await ff.load();
    } catch { /* missing: the masks threshold whatever draws instead */ }
    loaded.add(f.file);
  })).then(() => { readyAll = true; masks.clear(); tinted.clear(); for (const w of waiters.splice(0)) { try { w(); } catch { /* fine */ } } });
}
/** load the families (once); resolves when all have loaded or failed */
export function loadFaces(): Promise<void> { addFaces(); return loading ?? Promise.resolve(); }
/** true once every family has loaded */
export function facesReady(): boolean { return readyAll; }
/** call back once the families are in (now, if they already are): for painters that ran too early */
export function onFaces(cb: () => void): void { if (readyAll) cb(); else { waiters.push(cb); addFaces(); } }

/** glyphs the pixel faces lack, spelled out (BUSHED Glyphs covers arrows, notes, stars and fractions in CSS, but a
 *  mask set before it loads should still read) */
const SPACES: Record<string, string> = { ' ': ' ', ' ': ' ', ' ': ' ', ' ': ' ', ' ': ' ' };
export function typePlain(text: string, face: Face = 'ui'): string {
  let o = '';
  for (const ch of text) o += SPACES[ch] ?? ch;
  return FACES[face].upper ? o.toUpperCase() : o;
}

// ------------------------------------------------------------------------------------------------ masks
// One mask per (pixel face, text, bold, italic, track): the line set at the native em on whole pixels, alpha
// thresholded to 0 / 255, white ink. base: the baseline row; w: the advance in font pixels.
interface Mask { c: HTMLCanvasElement | null; w: number; base: number; key: string }
const PAD = 2;
const masks = new Map<string, Mask>();
let mctx: CanvasRenderingContext2D | null = null;
type Ctx2 = CanvasRenderingContext2D & { letterSpacing?: string; fontKerning?: string; textRendering?: string; fontSmooth?: string };
function measureCtx(): CanvasRenderingContext2D {
  if (!mctx) { const c = document.createElement('canvas'); c.width = c.height = 8; mctx = c.getContext('2d')!; }
  return mctx;
}
/** blackletter capitals do not read: a line in capitals set in Jacquard takes the Jersey of about its size */
function capsFace(pk: PixKey, text: string): PixKey {
  if ((pk === 'jq24' || pk === 'jq12') && /[A-Z]{2}/.test(text) && !/[a-z]/.test(text)) return pk === 'jq24' ? 'j25' : 'j10';
  return pk;
}
function nativeFont(pk: PixKey): string { const p: PixFace = PIX[pk]; return `${p.weight ?? '400'} ${p.em}px ${stackOf(pk)}`; }
function isReady(pk: PixKey): boolean { return loaded.has(PIX[pk].file); }
function mask(pk: PixKey, text: string, bold = false, italic = false, track = 0): Mask {
  const key = `${pk}\u0001${bold ? 1 : 0}${italic ? 1 : 0}${track}\u0001${text}`;
  const hit = masks.get(key);
  if (hit) { masks.delete(key); masks.set(key, hit); return hit; }
  addFaces();
  const p: PixFace = PIX[pk];
  const g = measureCtx() as Ctx2;
  g.font = nativeFont(pk);
  if ('letterSpacing' in g) g.letterSpacing = `${track}px`;
  if ('fontKerning' in g) g.fontKerning = 'normal';
  const w = Math.max(0, Math.round(g.measureText(text).width));
  if ('letterSpacing' in g) g.letterSpacing = '0px';
  const up = Math.ceil(Math.max(p.top, p.em * 0.95)) + 1, down = Math.ceil(Math.max(p.desc, p.em * 0.3)) + 1;
  const base = PAD + up, H = base + down + PAD;
  const slant = italic ? Math.ceil((up + down) / 4) : 0;
  const W = w + PAD * 2 + 4 + slant;
  let c: HTMLCanvasElement | null = null;
  if (w > 0 && text.trim()) {
    c = document.createElement('canvas'); c.width = W; c.height = H;
    const x = c.getContext('2d', { willReadFrequently: true })! as Ctx2;
    x.font = nativeFont(pk); x.textBaseline = 'alphabetic'; x.textAlign = 'left'; x.fillStyle = '#fff';
    if ('letterSpacing' in x) x.letterSpacing = `${track}px`;
    if ('fontKerning' in x) x.fontKerning = 'normal';
    x.fillText(text, PAD, base);
    const im = x.getImageData(0, 0, W, H), d = im.data;
    // hard pixels: alpha to 0 / 255 (a face at its native em is already on the grid; this catches fallbacks)
    for (let i = 0; i < d.length; i += 4) { const on = d[i + 3] >= 110; d[i] = d[i + 1] = d[i + 2] = 255; d[i + 3] = on ? 255 : 0; }
    if (bold || italic) {
      const o = new Uint8ClampedArray(d.length);
      for (let yy = 0; yy < H; yy++) {
        const sh = italic ? Math.floor((base - yy) / 4) + Math.ceil(down / 4) : 0; // a pixel italic: steps of 4 rows
        for (let xx = 0; xx < W; xx++) {
          const sx = xx - sh;
          const a = (sx >= 0 && sx < W && d[(yy * W + sx) * 4 + 3]) || (bold && sx - 1 >= 0 && sx - 1 < W && d[(yy * W + sx - 1) * 4 + 3]);
          const j = (yy * W + xx) * 4; o[j] = o[j + 1] = o[j + 2] = 255; o[j + 3] = a ? 255 : 0;
        }
      }
      im.data.set(o);
    }
    x.putImageData(im, 0, 0);
  }
  const m: Mask = { c, w: w + (bold ? 1 : 0), base, key };
  // only keep what was set in the real face (a line set before the face loaded is set again later)
  if (isReady(pk)) { masks.set(key, m); if (masks.size > 900) masks.delete(masks.keys().next().value as string); }
  return m;
}
/** a mask grown by n font pixels in every direction (outlines, keylines, halos) */
function dilate(m: Mask, n: number): HTMLCanvasElement | null {
  if (!m.c || n <= 0) return m.c;
  const k = m.key + '\u0003' + n;
  const hit = tinted.get(k);
  if (hit) return hit;
  const W = m.c.width + 2 * n, H = m.c.height + 2 * n;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const x = c.getContext('2d')!;
  for (let dy = -n; dy <= n; dy++) for (let dx = -n; dx <= n; dx++) {
    if (n > 1 && Math.abs(dx) === n && Math.abs(dy) === n) continue; // rounder corners for thick keylines
    x.drawImage(m.c, n + dx, n + dy);
  }
  tinted.set(k, c);
  return c;
}
// the mask in a colour (cached per colour)
const tinted = new Map<string, HTMLCanvasElement>();
function tint(src: HTMLCanvasElement, color: string, key: string): HTMLCanvasElement {
  const k = key + '\u0002' + color;
  const hit = tinted.get(k);
  if (hit && hit.width === src.width && hit.height === src.height) { tinted.delete(k); tinted.set(k, hit); return hit; }
  const c = document.createElement('canvas'); c.width = src.width; c.height = src.height;
  const x = c.getContext('2d')!;
  x.drawImage(src, 0, 0); x.globalCompositeOperation = 'source-in'; x.fillStyle = color; x.fillRect(0, 0, c.width, c.height);
  tinted.set(k, c);
  if (tinted.size > 700) tinted.delete(tinted.keys().next().value as string);
  return c;
}
/** the context's scale (device px per target px) when it is axis-aligned, else null */
function devScale(g: CanvasRenderingContext2D): { sx: number; sy: number; aligned: boolean } {
  try {
    const t = g.getTransform();
    const aligned = Math.abs(t.b) < 1e-6 && Math.abs(t.c) < 1e-6;
    return { sx: Math.hypot(t.a, t.b) || 1, sy: Math.hypot(t.c, t.d) || 1, aligned };
  } catch { return { sx: 1, sy: 1, aligned: true }; }
}
/** draw a (tinted) mask layer with its top-left font pixel at user (x, y), one font pixel = `sc` user px, snapped */
function blit(g: CanvasRenderingContext2D, c: HTMLCanvasElement, x: number, y: number, sc: number, snap: boolean, wOverride = 0): void {
  const was = g.imageSmoothingEnabled;
  g.imageSmoothingEnabled = false;
  const dw = wOverride || c.width * sc, dh = c.height * sc;
  if (snap) {
    const t = g.getTransform();
    const X = Math.round(t.a * x + t.e), Y = Math.round(t.d * y + t.f);
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0);
    g.drawImage(c, X, Y, Math.round(dw * t.a), Math.round(dh * t.d));
    g.restore();
  } else g.drawImage(c, x, y, dw, dh);
  g.imageSmoothingEnabled = was;
}

/** advance width of text in a face at size s (target px); `track` extra px per letter at s = 1 */
export function typeWidth(text: string, face: Face = 'ui', s = 1, track = 0, px?: PixAt): number {
  const t = typePlain(text, face);
  if (typeof document === 'undefined') return t.length * typeEm(face, s) * 0.5;
  const r = px ? { pf: px.pf, k: px.k, scale: px.k } : pixFor(face, s);
  const tr = trackPx(face, s, track, r.scale);
  return mask(capsFace(r.pf, t), t, false, false, tr).w * r.scale;
}
function trackPx(face: Face, s: number, track: number, scale: number): number {
  return Math.max(0, Math.round((FACES[face].track ?? 0) + (track ? (track * s) / Math.max(0.25, scale) : 0)));
}
/** the size at which a face's capitals match a CSS font-size (caps about 0.7 em) */
export function typeScale(face: Face, size: number): number { return Math.max(0.1, (size * 0.7) / FACES[face].cap); }
/** the largest s <= sMax at which text fits in maxW (whole steps of the ladder) */
export function typeFit(text: string, face: Face, maxW: number, sMax: number, track = 0): number {
  let s = sMax;
  for (let i = 0; i < 40; i++) {
    const r = pixFor(face, s);
    if (typeWidth(text, face, s, track) <= maxW) return s;
    // the next step down: just under this one's capitals
    const capNow = PIX[r.pf].cap * r.scale;
    const next = (capNow * 0.95) / FACES[face].cap;
    if (next >= s) break;
    s = next;
    if (s < 0.1) break;
  }
  return Math.max(0.1, s);
}

export interface TypeOpts {
  face?: Face;
  /** size: the capitals are about FACES[face].cap x s target px tall (wins over size) */
  s?: number;
  /** a CSS font-size to match (picks s with typeScale) */
  size?: number;
  color?: string;
  align?: 'left' | 'center' | 'right';
  baseline?: 'alphabetic' | 'top' | 'middle' | 'bottom';
  /** fit: step down the ladder, then condense to this width */
  maxW?: number;
  /** an outline n font pixels wide */
  outline?: { n?: number; color: string };
  /** an offset shadow in font pixels (blur: a one-pixel halo, never a blur) */
  shadow?: { dx: number; dy: number; color: string; blur?: number };
  /** a stepped block side (n steps of dx / dy font pixels) */
  extrude?: { dx: number; dy: number; n: number; color: string };
  bold?: boolean;
  /** extra px between letters (at s = 1) */
  track?: number;
  alpha?: number;
  italic?: boolean;
  /** a fixed pixel face and multiple (target px per font px), for layouts drawn on the font's own grid (wins over s) */
  px?: PixAt;
}
/** a pixel face at a fixed whole multiple: k target px per font pixel */
export interface PixAt { pf: PixKey; k: number }

/** set a line of type; returns the drawn width / cap height in target px and the size used */
export function typeText(g: CanvasRenderingContext2D, text: string, x: number, y: number, o: TypeOpts = {}): { w: number; h: number; s: number } {
  const face = o.face ?? 'ui', d = FACES[face];
  const t = typePlain(text, face);
  let s = o.s ?? (o.size ? typeScale(face, o.size) : 1);
  const track = o.track ?? 0;
  const ds = devScale(g), dev = ds.aligned ? ds.sy : 1;
  let r = o.px ? { pf: o.px.pf, k: o.px.k * dev, scale: o.px.k } : pixFor(face, s, dev);
  if (o.px) s = (PIX[r.pf].cap * r.scale) / d.cap;
  r = { ...r, pf: capsFace(r.pf, t) };
  let pk: PixKey = r.pf;
  const wantBold = !!(o.bold || d.bold);
  const realBold = wantBold && !!PIX[pk].bold;
  if (realBold) pk = PIX[pk].bold!;
  let tr = trackPx(face, s, track, r.scale);
  let m = mask(pk, t, wantBold && !realBold, !!o.italic, tr);
  let w = m.w * r.scale;
  let squeeze = 0;
  if (o.maxW && w > o.maxW && o.px) { squeeze = o.maxW; w = o.maxW; }
  else if (o.maxW && w > o.maxW) {
    // step down the ladder until it fits; condense only past the smallest whole step
    for (let i = 0; i < 12 && w > o.maxW; i++) {
      const capNow = PIX[r.pf].cap * r.k;
      const r2 = pickDev(face, capNow * 0.95);
      if (r2.k < 1 || (r2.pf === r.pf && r2.k >= r.k)) break;
      r = { ...r2, pf: capsFace(r2.pf, t), scale: r2.k / dev }; pk = r.pf;
      if (wantBold && PIX[pk].bold) pk = PIX[pk].bold!;
      tr = trackPx(face, s, track, r.scale);
      m = mask(pk, t, wantBold && !PIX[r.pf].bold, !!o.italic, tr);
      w = m.w * r.scale;
    }
    s = (PIX[r.pf].cap * r.scale) / d.cap;
    if (w > o.maxW) { squeeze = o.maxW; w = o.maxW; }
  }
  const P: PixFace = PIX[pk], sc = r.scale, cap = P.cap * sc;
  const sOut = cap / d.cap;
  if (!t.trim() || !m.c) return { w, h: cap, s: sOut };
  const ax = o.align === 'center' ? w / 2 : o.align === 'right' ? w : 0;
  const bl = o.baseline ?? 'alphabetic';
  const by = bl === 'top' ? cap : bl === 'middle' ? cap / 2 : bl === 'bottom' ? -P.desc * sc : 0;
  // the mask's top-left, then whole device pixels (and whole font pixels for centred lines)
  let X = x - ax - PAD * sc, Y = y + by - m.base * sc;
  const snap = ds.aligned;
  if (o.align === 'center' && sc >= 1) X = Math.round(X / sc) * sc;
  const sqW = squeeze ? (squeeze / (m.w * sc)) * m.c.width * sc : 0;
  g.save();
  if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
  const layer = (c: HTMLCanvasElement | null, col: string, dx: number, dy: number, grow = 0) => {
    if (!c) return;
    blit(g, tint(c, col, m.key + (grow ? '\u0004' + grow : '')), X + (dx - grow) * sc, Y + (dy - grow) * sc, sc, snap, sqW ? sqW + 2 * grow * sc : 0);
  };
  const on = o.outline ? Math.max(1, Math.round(o.outline.n ?? 1)) : 0;
  const ring = on ? dilate(m, on) : null;
  if (o.extrude) for (let i = Math.max(1, Math.round(o.extrude.n)); i >= 1; i--) {
    const dx = Math.round(o.extrude.dx * i), dy = Math.round(o.extrude.dy * i);
    if (ring) layer(ring, o.extrude.color, dx, dy, on); else layer(m.c, o.extrude.color, dx, dy);
  }
  if (o.shadow) {
    const dx = Math.round(o.shadow.dx), dy = Math.round(o.shadow.dy);
    const n = on + (o.shadow.blur ? 1 : 0);
    if (n) layer(dilate(m, n), o.shadow.color, dx, dy, n); else layer(m.c, o.shadow.color, dx, dy);
  }
  if (ring) layer(ring, o.outline!.color, 0, 0, on);
  const fill = o.color ?? (typeof g.fillStyle === 'string' ? g.fillStyle : '#1b120c');
  layer(m.c, fill, 0, 0);
  g.restore();
  return { w, h: cap, s: sOut };
}

/** words wrapped to maxW at size s (explicit '\n' breaks too) */
export function typeLines(text: string, face: Face, s: number, maxW: number, track = 0): string[] {
  const out: string[] = [];
  for (const para of text.split('\n')) {
    let line = '';
    for (const w of para.split(/\s+/).filter(Boolean)) {
      const t = line ? line + ' ' + w : w;
      if (line && typeWidth(t, face, s, track) > maxW) { out.push(line); line = w; } else line = t;
    }
    out.push(line);
  }
  return out;
}
/** the line pitch of a face at size s, in whole font pixels */
export function typeLeading(face: Face, s = 1): number { const r = pixFor(face, s); const P: PixFace = PIX[r.pf]; return Math.round(P.em * 1.15) * r.scale; }
/** wrapped type; lh = line pitch in target px (default: the face's own leading); returns the y under the last line */
export function typeWrap(g: CanvasRenderingContext2D, text: string, x: number, y: number, maxW: number, o: TypeOpts & { lh?: number; maxLines?: number } = {}): number {
  const face = o.face ?? 'ui';
  const s = o.s ?? (o.size ? typeScale(face, o.size) : 1);
  const lh = o.lh ?? typeLeading(face, s);
  const lines = typeLines(text, face, s, maxW, o.track);
  const n = Math.min(lines.length, o.maxLines ?? 999);
  for (let i = 0; i < n; i++) {
    let t = lines[i];
    if (i === n - 1 && n < lines.length) t = t.replace(/[\s.,;:]*$/, '') + '…';
    const ax = o.align === 'center' ? x + maxW / 2 : o.align === 'right' ? x + maxW : x;
    typeText(g, t, ax, y, { ...o, s, maxW: undefined });
    y += lh;
  }
  return y;
}

/** the role that stands in for a CSS font stack (for code written with CSS font strings) */
export function faceFor(css = ''): Face {
  const f = css.toLowerCase();
  if (/bastarda|caveat|patrick|homemade|pacifico|cursive|brush|marker|hand|tiny5/.test(f)) return 'hand';
  if (/operator mono|courier|special ?elite|typewriter|monospace|mono\b|prime/.test(f)) return 'type';
  if (/jacquard 24|title/.test(f)) return 'title';
  if (/jacquard/.test(f)) return 'head';
  if (/lilita|fredoka|toy/.test(f)) return 'toy';
  if (/alfa|slab|rockwell/.test(f)) return 'slab';
  if (/overpass|highway|road|sign/.test(f)) return 'sign';
  if (/jersey|narrow|anton|impact|bebas|oswald|condensed/.test(f)) return 'big';
  if (/operator 8|silkscreen|label/.test(f)) return 'small';
  if (/alagard|fell|georgia|garamond|cormorant|cinzel|times|source serif|serif/.test(f) && !/sans-serif/.test(f)) return 'serif';
  return 'ui';
}
/** the px size in a CSS font string ('bold 22px Arial' -> 22) */
export function cssPx(css: string, def = 16): number { const m = /(\d+(?:\.\d+)?)px/.exec(css); return m ? +m[1] : def; }
function cssWeight(css: string): number | null {
  const m = /(?:^|\s)(\d{3})(?=\s)/.exec(css);
  if (m) return +m[1];
  if (/\bbold\b/i.test(css)) return 700;
  return null;
}
/** a CSS font string with its family swapped for the pixel face its size resolves to */
export function cssToType(css: string, face?: Face): string {
  const f = face ?? faceFor(css);
  return typeFont(f, typeScale(f, cssPx(css)), (cssWeight(css) ?? 400) >= 600);
}
/** fillText's options read off a context: the role, the size and the alignment it was set up with */
function ctxOpts(g: CanvasRenderingContext2D, f: Face): TypeOpts {
  const css = g.font;
  const bl = g.textBaseline;
  return {
    face: f, s: typeScale(f, cssPx(css)), bold: (cssWeight(css) ?? 400) >= 600, italic: /\bitalic\b/i.test(css),
    align: g.textAlign === 'center' ? 'center' : g.textAlign === 'right' || g.textAlign === 'end' ? 'right' : 'left',
    baseline: bl === 'top' || bl === 'hanging' ? 'top' : bl === 'middle' ? 'middle' : bl === 'bottom' || bl === 'ideographic' ? 'bottom' : 'alphabetic',
  };
}
/**
 * a drop-in for g.fillText: the same words where fillText would put them (g.font's size picks the step, weight 600+
 * is bold, italic is a pixel italic; its family picks the role; g.textAlign / g.textBaseline / g.fillStyle honoured).
 * Returns the drawn width.
 */
export function fillType(g: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth?: number, o: { face?: Face; color?: string } = {}): number {
  const f = o.face ?? faceFor(g.font);
  const op = ctxOpts(g, f);
  // canvas 'top' is the top of the em box: the capitals start a little lower
  if (op.baseline === 'top') { const r = pixFor(f, op.s ?? 1); y += Math.max(1, Math.round((0.08 * cssPx(g.font)) / r.scale)) * r.scale; }
  return typeText(g, text, x, y, { ...op, maxW: maxWidth, color: o.color }).w;
}
/** a drop-in for g.measureText(text).width under fillType */
export function measureType(g: CanvasRenderingContext2D, text: string, face?: Face): number {
  const f = face ?? faceFor(g.font);
  const op = ctxOpts(g, f);
  const ds = devScale(g), dev = ds.aligned ? ds.sy : 1;
  const r = pixFor(f, op.s ?? 1, dev);
  const tp = typePlain(text, f);
  let pk: PixKey = capsFace(r.pf, tp); const real = op.bold && !!PIX[pk].bold; if (real) pk = PIX[pk].bold!;
  return mask(pk, tp, !!op.bold && !real, false, trackPx(f, op.s ?? 1, 0, r.scale)).w * r.scale;
}

// ------------------------------------------------------------------------------------------------ titles
export interface TitleOpts {
  face?: Face;
  /** cap height in px (rounded to the face's whole steps) */
  cap?: number;
  color?: string;
  /** a two-tone split across the letters: below `at` (0..1 of the cap height) in `color` */
  band?: { at: number; color: string };
  /** keylines, innermost first: n font pixels each */
  outlines?: { n?: number; color: string }[];
  /** the block side of the letters: n steps of dx / dy font pixels in `color`; `edge` keys its far rim */
  extrude?: { dx: number; dy: number; n: number; color: string; edge?: string };
  shadow?: { dx: number; dy: number; color: string; blur?: number };
  /** extra font pixels between letters */
  track?: number;
  align?: 'left' | 'center' | 'right';
  baseline?: 'alphabetic' | 'top' | 'middle';
}
const tcache = new Map<string, { c: HTMLCanvasElement; ox: number; oy: number; w: number }>();
/**
 * A display title composed at the face's native grid (extrusion, shadow, keylines, letters, a printed band) and blown
 * up by a whole number to about cap height o.cap. ox / oy: where the letters' pen origin (left edge, top of the
 * capitals) sits in it; w: the letters' width. Draw it with imageSmoothingEnabled = false (titleText does).
 */
export function titleCanvas(text: string, o: TitleOpts = {}): { c: HTMLCanvasElement; ox: number; oy: number; w: number } {
  const key = JSON.stringify([text, o.face, o.cap, o.color, o.band, o.outlines, o.extrude, o.shadow, o.track, readyAll]);
  const hit = tcache.get(key);
  if (hit) return hit;
  const face = o.face ?? 'slab', d = FACES[face], cap = o.cap ?? 48;
  const r0 = pickDev(face, cap), k = Math.max(1, Math.round(r0.k));
  const r = { ...r0, pf: capsFace(r0.pf, text) };
  const P: PixFace = PIX[r.pf];
  const m = mask(r.pf, typePlain(text, face), false, false, Math.round(o.track ?? 0));
  const outl = o.outlines ?? [], ring = outl.reduce((a, b) => a + Math.round(b.n ?? 1), 0);
  const ex = o.extrude, sh = o.shadow;
  const exR = Math.max(0, ex ? ex.dx * ex.n : 0, sh ? sh.dx + (sh.blur ? 1 : 0) : 0), exB = Math.max(0, ex ? ex.dy * ex.n : 0, sh ? sh.dy + (sh.blur ? 1 : 0) : 0);
  const exL = Math.max(0, ex ? -ex.dx * ex.n : 0, sh ? -sh.dx : 0), exT = Math.max(0, ex ? -ex.dy * ex.n : 0, sh ? -sh.dy : 0);
  const mw = m.c ? m.c.width : 1, mh = m.c ? m.c.height : 1;
  const W1 = Math.ceil(mw + 2 * ring + exL + exR + 2), H1 = Math.ceil(mh + 2 * ring + exT + exB + 2);
  const c1 = document.createElement('canvas'); c1.width = W1; c1.height = H1;
  const g = c1.getContext('2d')!;
  g.imageSmoothingEnabled = false;
  const mx = ring + Math.ceil(exL) + 1, my = ring + Math.ceil(exT) + 1; // the mask's top-left in the 1x composition
  if (m.c) {
    const at = (c: HTMLCanvasElement | null, col: string, dx: number, dy: number, grow: number) => { if (c) g.drawImage(tint(c, col, m.key + '\u0004' + grow), mx + Math.round(dx) - grow, my + Math.round(dy) - grow); };
    const full = ring ? dilate(m, ring) : m.c;
    if (ex) for (let i = Math.max(1, Math.round(ex.n)); i >= 1; i--) at(full, i === Math.round(ex.n) && ex.edge ? ex.edge : ex.color, ex.dx * i, ex.dy * i, ring);
    if (sh) at(dilate(m, ring + (sh.blur ? 1 : 0)), sh.color, sh.dx, sh.dy, ring + (sh.blur ? 1 : 0));
    let acc = ring;
    for (let i = outl.length - 1; i >= 0; i--) { at(acc ? dilate(m, acc) : m.c, outl[i].color, 0, 0, acc); acc -= Math.round(outl[i].n ?? 1); }
    at(m.c, o.color ?? '#f3ead2', 0, 0, 0);
    if (o.band) {
      // the lower part of the letters in a second ink, on whole font pixels
      const l = document.createElement('canvas'); l.width = W1; l.height = H1;
      const lg = l.getContext('2d')!;
      lg.drawImage(m.c, mx, my);
      lg.globalCompositeOperation = 'source-in'; lg.fillStyle = o.band.color;
      const cut = my + m.base - Math.round(P.cap * (1 - o.band.at));
      lg.fillRect(0, cut, W1, H1);
      lg.globalCompositeOperation = 'destination-out'; lg.fillRect(0, 0, W1, cut);
      g.drawImage(l, 0, 0);
    }
  }
  // blown up by k with nearest sampling
  const c = document.createElement('canvas'); c.width = W1 * k; c.height = H1 * k;
  const cg = c.getContext('2d')!; cg.imageSmoothingEnabled = false; cg.drawImage(c1, 0, 0, c.width, c.height);
  const out = { c, ox: (mx + PAD) * k, oy: (my + m.base - P.cap) * k, w: m.w * k };
  if (readyAll) { tcache.set(key, out); if (tcache.size > 64) tcache.delete(tcache.keys().next().value as string); }
  void d;
  return out;
}
/** draw a title; x / y place the letters (align, baseline); returns the drawn size in target px */
export function titleText(g: CanvasRenderingContext2D, text: string, x: number, y: number, o: TitleOpts = {}): { w: number; h: number } {
  const { c, ox, oy, w } = titleCanvas(text, o);
  const r = pickDev(o.face ?? 'slab', o.cap ?? 48), cap = PIX[r.pf].cap * Math.max(1, Math.round(r.k));
  const ax = o.align === 'center' ? w / 2 : o.align === 'right' ? w : 0;
  const bl = o.baseline ?? 'top';
  const by = bl === 'alphabetic' ? cap : bl === 'middle' ? cap / 2 : 0;
  const was = g.imageSmoothingEnabled; g.imageSmoothingEnabled = false;
  g.drawImage(c, Math.round(x - ax - ox), Math.round(y - by - oy));
  g.imageSmoothingEnabled = was;
  return { w: c.width, h: c.height };
}
/** the BUSHED wordmark: bone Jersey letters with a warmer printed band, an ink keyline, a stepped leather block side */
export const TITLE_BUSHED: TitleOpts = {
  face: 'slab', color: '#f1e6c8', band: { at: 0.58, color: '#d9c497' }, outlines: [{ n: 1, color: '#120c08' }],
  extrude: { dx: 1, dy: 1, n: 3, color: '#6c3820', edge: '#120c08' }, track: 1,
};
export type TypeFace = Face;
