// r12-fonts: THE TYPE. Every word the game paints on a canvas (labels, papers, the phone, gauges, decals, cards, the
// few signs left) is set here in one of a small family of real, professionally drawn typefaces (Google Fonts, SIL Open
// Font Licence; public/assets/fonts/*.woff2, subset to Latin; credited in CREDITS.md), antialiased, kerned, at any size.
// The DOM UI uses the same families (src/ui/type.ts). Pixel faces are gone (owner, round 12: "normal fonts only").
//
//   role      family          weight  used for
//   ui        Inter           450     the interface: HUD, menus, phone, inventory, price labels, small print
//   display   Source Serif 4  600     titles in print, the notebook's and the Book's headings
//   serif     Source Serif 4  400     book text, letters, newspapers
//   type      Courier Prime   400     typewritten and receipt-printed papers
//   hand      Caveat          600     handwriting: notes, markers, chalk
//   sign      Overpass        700     road / park sign lettering (Highway Gothic's open-source descendant)
//   big       Oswald          600     condensed display: posters, big numbers, price cards
//   slab      Alfa Slab One   400     wood-type slab for bills and flyers
//   toy       Lilita One      400     the chunky toy-box face (the blind-box banner, the BUSHED title)
//   label     Inter           650     small capitals, tracked: tags, badges, stamps
//   small     Inter           500     the fine print
//   body      Inter           450     (alias of ui: readable print)
//
// API (canvas 2D; x, y in the target's units; s = size: the capitals are FACES[face].cap x s target px tall):
//   await loadFaces()                                   once at boot; idempotent (paper.ts / type.ts call it)
//   typeText(g, text, x, y, { face, s | size, color, align, baseline, maxW, outline, shadow, bold, track }) -> { w, h, s }
//   typeWidth(text, face, s, track?)                    advance width in target px
//   typeScale(face, size)                               the s whose capitals match a CSS font-size `size` (caps ~0.7 em)
//   typeFit(text, face, maxW, sMax)                     the largest s <= sMax at which text fits maxW
//   typeLines(text, face, s, maxW) / typeWrap(g, text, x, y, maxW, o) -> y after the last line
//   typeFont(face, s)                                   a CSS font string (for DOM or a raw fillText)
//   fillType(g, text, x, y, maxW?) / measureType(g, text)   drop-ins for fillText / measureText: g.font's size and
//                                                       weight are kept, its family is mapped onto ours (faceFor)
//   titleText(g, text, x, y, o) / titleCanvas(text, o)  a display title (keylines, block extrusion, shadow)
// Baselines: 'alphabetic' (y = baseline), 'top' (y = top of the capitals), 'middle' (middle of the capitals),
// 'bottom' (bottom of the descenders).

export type Face = 'ui' | 'display' | 'serif' | 'type' | 'hand' | 'sign' | 'big' | 'slab' | 'toy' | 'label' | 'small' | 'body';
export interface FaceDef {
  family: string; file: string; weight: number; italic?: boolean;
  /** cap height in target px at s = 1 (the old pixel faces' caps, so layouts keep their proportions) */
  cap: number;
  /** the font's own cap height / em and descender / em (OS/2, measured from the files) */
  capEm: number; descEm: number;
  upper?: boolean; trackEm?: number;
}
const INTER = { family: 'Inter', file: 'Inter.woff2', capEm: 0.728, descEm: 0.241 };
const SERIF = { family: 'Source Serif 4', file: 'SourceSerif4.woff2', capEm: 0.67, descEm: 0.335 };
export const FACES: Record<Face, FaceDef> = {
  ui: { ...INTER, weight: 450, cap: 10 },
  body: { ...INTER, weight: 450, cap: 10 },
  small: { ...INTER, weight: 500, cap: 5 },
  label: { ...INTER, weight: 650, cap: 5, upper: true, trackEm: 0.06 },
  display: { ...SERIF, weight: 600, cap: 11 },
  serif: { ...SERIF, weight: 400, cap: 10 },
  type: { family: 'Courier Prime', file: 'CourierPrime-Regular.woff2', weight: 400, cap: 10, capEm: 0.58, descEm: 0.342 },
  hand: { family: 'Caveat', file: 'Caveat.woff2', weight: 600, cap: 10, capEm: 0.61, descEm: 0.3 },
  sign: { family: 'Overpass', file: 'Overpass.woff2', weight: 700, cap: 10, capEm: 0.7, descEm: 0.383 },
  big: { family: 'Oswald', file: 'Oswald.woff2', weight: 600, cap: 15, capEm: 0.81, descEm: 0.289 },
  slab: { family: 'Alfa Slab One', file: 'AlfaSlabOne.woff2', weight: 400, cap: 10, capEm: 0.778, descEm: 0.333 },
  toy: { family: 'Lilita One', file: 'LilitaOne.woff2', weight: 400, cap: 10, capEm: 0.704, descEm: 0.22 },
};
export const FACE_KEYS = Object.keys(FACES) as Face[];
/** every font file the game ships (family, file, CSS weight range, style) */
export const FONT_FILES: { family: string; file: string; weight: string; style?: string }[] = [
  { family: 'Inter', file: 'Inter.woff2', weight: '100 900' },
  { family: 'Inter', file: 'Inter-Italic.woff2', weight: '100 900', style: 'italic' },
  { family: 'Source Serif 4', file: 'SourceSerif4.woff2', weight: '200 900' },
  { family: 'Source Serif 4', file: 'SourceSerif4-Italic.woff2', weight: '200 900', style: 'italic' },
  { family: 'Courier Prime', file: 'CourierPrime-Regular.woff2', weight: '400' },
  { family: 'Courier Prime', file: 'CourierPrime-Bold.woff2', weight: '700' },
  { family: 'Caveat', file: 'Caveat.woff2', weight: '400 700' },
  { family: 'Overpass', file: 'Overpass.woff2', weight: '100 900' },
  { family: 'Oswald', file: 'Oswald.woff2', weight: '200 700' },
  { family: 'Alfa Slab One', file: 'AlfaSlabOne.woff2', weight: '400' },
  { family: 'Lilita One', file: 'LilitaOne.woff2', weight: '400' },
];
const FALLBACK: Record<string, string> = {
  Inter: `system-ui, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif`, 'Source Serif 4': `Georgia, 'Times New Roman', serif`,
  'Courier Prime': `'Courier New', monospace`, Caveat: `'Segoe Print', cursive`, Overpass: `Helvetica, Arial, sans-serif`,
  Oswald: `'Arial Narrow', Arial, sans-serif`, 'Alfa Slab One': `Rockwell, Georgia, serif`, 'Lilita One': `'Arial Black', sans-serif`,
};
/** a CSS font-family stack for a family */
export function familyStack(family: string): string { return `'${family}', ${FALLBACK[family] ?? 'sans-serif'}`; }

/** the em (CSS px) of a face at size s */
export function typeEm(face: Face, s = 1): number { const d = FACES[face]; return (d.cap * s) / d.capEm; }
/** a CSS / canvas font string for a face at size s */
export function typeFont(face: Face, s = 1, bold = false): string {
  const d = FACES[face];
  const w = Math.min(900, d.weight + (bold ? 200 : 0));
  return `${d.italic ? 'italic ' : ''}${w} ${+typeEm(face, s).toFixed(3)}px ${familyStack(d.family)}`;
}

// ------------------------------------------------------------------------------------------------ loading
let loading: Promise<void> | null = null;
let readyAll = false;
const waiters: (() => void)[] = [];
function addFaces(): void {
  if (loading || typeof document === 'undefined' || typeof FontFace === 'undefined') return;
  const fs = (document as unknown as { fonts: FontFaceSet }).fonts;
  loading = Promise.all(FONT_FILES.map(async (f) => {
    try {
      const ff = new FontFace(f.family, `url(assets/fonts/${f.file}) format('woff2')`, { weight: f.weight, style: f.style ?? 'normal', display: 'swap' });
      fs.add(ff); await ff.load();
    } catch { /* the fallback stack draws instead */ }
  })).then(() => { readyAll = true; for (const w of waiters.splice(0)) { try { w(); } catch { /* fine */ } } });
}
/** load the families (once); resolves when all have loaded or failed */
export function loadFaces(): Promise<void> { addFaces(); return loading ?? Promise.resolve(); }
/** true once every family has loaded */
export function facesReady(): boolean { return readyAll; }
/** call back once the families are in (now, if they already are): for painters that ran too early */
export function onFaces(cb: () => void): void { if (readyAll) cb(); else { waiters.push(cb); addFaces(); } }

/** a few glyphs the families draw better spelled out (fractions are fine in all of them) */
export function typePlain(text: string, face: Face = 'ui'): string {
  // r12-fonts: Overpass classes its middle dot (U+00B7) as a mark, so shaping gives it no advance; the bullet operator
  // (U+2219) is the same dot with its own width
  if (FACES[face].family === 'Overpass') text = text.replace(/\u00b7/g, '\u2219');
  return FACES[face].upper ? text.toUpperCase() : text;
}

let mctx: CanvasRenderingContext2D | null = null;
function measureCtx(): CanvasRenderingContext2D {
  if (!mctx) { const c = document.createElement('canvas'); c.width = c.height = 8; mctx = c.getContext('2d')!; }
  return mctx;
}
type Ctx2 = CanvasRenderingContext2D & { letterSpacing?: string; fontKerning?: string; textRendering?: string };
function setFont(g: CanvasRenderingContext2D, face: Face, s: number, bold = false, track = 0): void {
  const x = g as Ctx2;
  g.font = typeFont(face, s, bold);
  const t = (FACES[face].trackEm ?? 0) * typeEm(face, s) + track * s;
  if ('letterSpacing' in x) x.letterSpacing = `${+t.toFixed(3)}px`;
  if ('fontKerning' in x) x.fontKerning = 'normal';
  if ('textRendering' in x) x.textRendering = 'optimizeLegibility';
}

/** advance width of text in a face at size s (target px); `track` extra px per letter at s = 1 */
export function typeWidth(text: string, face: Face = 'ui', s = 1, track = 0): number {
  if (typeof document === 'undefined') return text.length * typeEm(face, s) * 0.55;
  const g = measureCtx();
  g.save(); setFont(g, face, s, false, track);
  const w = g.measureText(typePlain(text, face)).width;
  g.restore();
  return w;
}
/** the size at which a face's capitals match a CSS font-size (caps about 0.7 em) */
export function typeScale(face: Face, size: number): number { return Math.max(0.1, (size * 0.7) / FACES[face].cap); }
/** the largest s <= sMax at which text fits in maxW */
export function typeFit(text: string, face: Face, maxW: number, sMax: number, track = 0): number {
  const w1 = typeWidth(text, face, 1, track);
  return Math.max(0.1, Math.min(sMax, maxW / Math.max(1e-3, w1)));
}

export interface TypeOpts {
  face?: Face;
  /** size: the capitals are FACES[face].cap x s target px tall (wins over size) */
  s?: number;
  /** a CSS font-size to match (picks s with typeScale) */
  size?: number;
  color?: string;
  align?: 'left' | 'center' | 'right';
  baseline?: 'alphabetic' | 'top' | 'middle' | 'bottom';
  /** fit: shrink to 80 %, then condense to this width */
  maxW?: number;
  /** an outline n units wide (one unit = s target px) */
  outline?: { n?: number; color: string };
  /** an offset shadow in units */
  shadow?: { dx: number; dy: number; color: string; blur?: number };
  /** a stepped block side (n steps of dx / dy units) */
  extrude?: { dx: number; dy: number; n: number; color: string };
  bold?: boolean;
  /** extra px between letters (at s = 1) */
  track?: number;
  alpha?: number;
  italic?: boolean;
}

/** set a line of type; returns the drawn width / cap height in target px and the size used */
export function typeText(g: CanvasRenderingContext2D, text: string, x: number, y: number, o: TypeOpts = {}): { w: number; h: number; s: number } {
  const face = o.face ?? 'ui', d = FACES[face];
  const t = typePlain(text, face);
  let s = o.s ?? (o.size ? typeScale(face, o.size) : 1);
  const track = o.track ?? 0;
  let w = typeWidth(t, face, s, track);
  let squeeze = 0;
  if (o.maxW && w > o.maxW) {
    const k = Math.max(0.8, o.maxW / w);
    s *= k; w = typeWidth(t, face, s, track);
    if (w > o.maxW) { squeeze = o.maxW; w = o.maxW; }
  }
  const cap = d.cap * s;
  if (!t.trim()) return { w, h: cap, s };
  const ax = o.align === 'center' ? w / 2 : o.align === 'right' ? w : 0;
  const bl = o.baseline ?? 'alphabetic';
  const by = bl === 'top' ? cap : bl === 'middle' ? cap / 2 : bl === 'bottom' ? -d.descEm * typeEm(face, s) : 0;
  const X = x - ax, Y = y + by;
  g.save();
  setFont(g, face, s, !!o.bold, track);
  if (o.italic) g.font = 'italic ' + g.font;
  g.textAlign = 'left'; g.textBaseline = 'alphabetic';
  if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
  const fill = (col: string, dx: number, dy: number) => { g.fillStyle = col; if (squeeze) g.fillText(t, X + dx, Y + dy, squeeze); else g.fillText(t, X + dx, Y + dy); };
  const stroke = (col: string, wpx: number, dx: number, dy: number) => {
    g.strokeStyle = col; g.lineWidth = wpx; g.lineJoin = 'round'; g.miterLimit = 2;
    if (squeeze) g.strokeText(t, X + dx, Y + dy, squeeze); else g.strokeText(t, X + dx, Y + dy);
  };
  const unit = Math.max(0.5, s);
  const on = o.outline ? Math.max(0.5, o.outline.n ?? 1) * unit : 0;
  if (o.extrude) for (let i = Math.max(1, o.extrude.n); i >= 1; i--) {
    const dx = o.extrude.dx * i * unit, dy = o.extrude.dy * i * unit;
    if (on) stroke(o.extrude.color, on * 2, dx, dy);
    fill(o.extrude.color, dx, dy);
  }
  if (o.shadow) {
    if (o.shadow.blur) { g.save(); g.shadowColor = o.shadow.color; g.shadowBlur = o.shadow.blur * unit; g.shadowOffsetX = o.shadow.dx * unit; g.shadowOffsetY = o.shadow.dy * unit; fill(o.shadow.color, 0, 0); g.restore(); }
    else { if (on) stroke(o.shadow.color, on * 2, o.shadow.dx * unit, o.shadow.dy * unit); fill(o.shadow.color, o.shadow.dx * unit, o.shadow.dy * unit); }
  }
  if (o.outline) stroke(o.outline.color, on * 2, 0, 0);
  fill(o.color ?? (typeof g.fillStyle === 'string' ? g.fillStyle : '#1b120c'), 0, 0);
  g.restore();
  return { w, h: cap, s };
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
/** wrapped type; lh = line pitch in target px (default 1.35 em); returns the y under the last line */
export function typeWrap(g: CanvasRenderingContext2D, text: string, x: number, y: number, maxW: number, o: TypeOpts & { lh?: number; maxLines?: number } = {}): number {
  const face = o.face ?? 'ui';
  const s = o.s ?? (o.size ? typeScale(face, o.size) : 1);
  const lh = o.lh ?? typeEm(face, s) * 1.35;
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

/** the face that stands in for a CSS font stack (for code written with CSS font strings) */
export function faceFor(css = ''): Face {
  const f = css.toLowerCase();
  if (/caveat|patrick|homemade|pacifico|cursive|brush|marker|hand|tiny5/.test(f)) return 'hand';
  if (/courier|special ?elite|typewriter|monospace|mono\b|prime/.test(f)) return 'type';
  if (/lilita|fredoka|toy/.test(f)) return 'toy';
  if (/alfa|slab|rockwell/.test(f)) return 'slab';
  if (/overpass|highway|road/.test(f)) return 'sign';
  if (/narrow|anton|impact|bebas|oswald|jersey 15|condensed/.test(f)) return 'big';
  if (/silkscreen|label/.test(f)) return 'label';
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
/** a CSS font string with its family swapped for ours (size, weight and italic kept) */
export function cssToType(css: string, face?: Face): string {
  const f = face ?? faceFor(css), d = FACES[f];
  const w = cssWeight(css) ?? d.weight;
  const it = /\bitalic\b/i.test(css) ? 'italic ' : '';
  // a family's own optical size: the px is the em the code asked for
  return `${it}${w} ${cssPx(css)}px ${familyStack(d.family)}`;
}
/**
 * a drop-in for g.fillText: the same words where fillText would put them (g.font's size, weight and style; its family
 * mapped onto ours; g.textAlign / g.textBaseline / g.fillStyle honoured). Returns the drawn width.
 */
export function fillType(g: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth?: number, o: { face?: Face; color?: string } = {}): number {
  const f = o.face ?? faceFor(g.font);
  const was = g.font;
  g.save();
  g.font = cssToType(was, f);
  const x2 = g as Ctx2;
  if ('fontKerning' in x2) x2.fontKerning = 'normal';
  if (FACES[f].trackEm && 'letterSpacing' in x2) x2.letterSpacing = `${(FACES[f].trackEm! * cssPx(was)).toFixed(2)}px`;
  if (o.color) g.fillStyle = o.color;
  const t = typePlain(text, f);
  let w = g.measureText(t).width;
  if (maxWidth !== undefined && w > maxWidth) { g.fillText(t, x, y, maxWidth); w = maxWidth; } else g.fillText(t, x, y);
  g.restore();
  return w;
}
/** a drop-in for g.measureText(text).width under fillType */
export function measureType(g: CanvasRenderingContext2D, text: string, face?: Face): number {
  const f = face ?? faceFor(g.font);
  g.save(); g.font = cssToType(g.font, f);
  const x2 = g as Ctx2;
  if (FACES[f].trackEm && 'letterSpacing' in x2) x2.letterSpacing = `${(FACES[f].trackEm! * cssPx(g.font)).toFixed(2)}px`;
  const w = g.measureText(typePlain(text, f)).width;
  g.restore();
  return w;
}

// ------------------------------------------------------------------------------------------------ titles
export interface TitleOpts {
  face?: Face;
  /** cap height in px */
  cap?: number;
  color?: string;
  /** a two-tone split across the letters: below `at` (0..1 of the cap height) in `color` */
  band?: { at: number; color: string };
  /** keylines, innermost first: n px each */
  outlines?: { n?: number; color: string }[];
  /** the block side of the letters: n steps of dx / dy px in `color`; `edge` keys its far rim */
  extrude?: { dx: number; dy: number; n: number; color: string; edge?: string };
  shadow?: { dx: number; dy: number; color: string; blur?: number };
  track?: number;
  align?: 'left' | 'center' | 'right';
  baseline?: 'alphabetic' | 'top' | 'middle';
}
const tcache = new Map<string, { c: HTMLCanvasElement; ox: number; oy: number; w: number }>();
/**
 * A display title composed on its own canvas (extrusion, shadow, keylines, letters, a printed band), at cap height
 * o.cap. ox / oy: where the letters' pen origin (left edge, top of the capitals) sits in it; w: the letters' width.
 */
export function titleCanvas(text: string, o: TitleOpts = {}): { c: HTMLCanvasElement; ox: number; oy: number; w: number } {
  const key = JSON.stringify([text, o.face, o.cap, o.color, o.band, o.outlines, o.extrude, o.shadow, o.track]);
  const hit = tcache.get(key);
  if (hit) return hit;
  const face = o.face ?? 'toy', d = FACES[face], cap = o.cap ?? 48, s = cap / d.cap;
  const em = typeEm(face, s), track = o.track ?? 0;
  const lw = typeWidth(text, face, s, track / Math.max(1e-3, s));
  const outl = o.outlines ?? [], pad = outl.reduce((a, b) => a + (b.n ?? 2), 0) + 2;
  const ex = o.extrude, sh = o.shadow;
  const exR = Math.max(0, ex ? ex.dx * ex.n : 0, sh ? sh.dx + (sh.blur ?? 0) : 0), exB = Math.max(0, ex ? ex.dy * ex.n : 0, sh ? sh.dy + (sh.blur ?? 0) : 0);
  const exL = Math.max(0, ex ? -ex.dx * ex.n : 0, sh ? -sh.dx : 0), exT = Math.max(0, ex ? -ex.dy * ex.n : 0, sh ? -sh.dy : 0);
  const above = em - cap > 0 ? (em * 0.98 - cap) : cap * 0.3; // accents above the capitals
  const W = Math.ceil(lw + 2 * pad + exL + exR + 4), H = Math.ceil(above + cap + d.descEm * em + 2 * pad + exT + exB + 4);
  const ox = pad + exL + 2, oy = pad + exT + above + 2;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d')!;
  const at = (dx: number, dy: number, col: string, strokeW = 0) => {
    g.save(); setFont(g, face, s, false, track / Math.max(1e-3, s)); g.textBaseline = 'alphabetic';
    if (strokeW) { g.strokeStyle = col; g.lineWidth = strokeW; g.lineJoin = 'round'; g.strokeText(text, ox + dx, oy + cap + dy); }
    g.fillStyle = col; g.fillText(text, ox + dx, oy + cap + dy);
    g.restore();
  };
  const ring = outl.reduce((a, b) => a + (b.n ?? 2), 0) * 2;
  if (ex) for (let i = Math.max(1, ex.n); i >= 1; i--) at(ex.dx * i, ex.dy * i, i === ex.n && ex.edge ? ex.edge : ex.color, ring);
  if (sh) { g.save(); if (sh.blur) { g.shadowColor = sh.color; g.shadowBlur = sh.blur; } at(sh.dx, sh.dy, sh.color, ring); g.restore(); }
  let acc = ring;
  for (let k = outl.length - 1; k >= 0; k--) { at(0, 0, outl[k].color, acc); acc -= (outl[k].n ?? 2) * 2; }
  at(0, 0, o.color ?? '#f3ead2');
  if (o.band) {
    // the lower part of the letters in a second ink (clipped to the letters by source-atop over a fresh layer)
    const l = document.createElement('canvas'); l.width = W; l.height = H;
    const lg = l.getContext('2d')!;
    lg.save(); setFont(lg, face, s, false, track / Math.max(1e-3, s)); lg.fillStyle = '#fff'; lg.fillText(text, ox, oy + cap); lg.restore();
    lg.globalCompositeOperation = 'source-in'; lg.fillStyle = o.band.color; lg.fillRect(0, oy + cap * o.band.at, W, H);
    lg.globalCompositeOperation = 'destination-out'; lg.fillRect(0, 0, W, oy + cap * o.band.at);
    g.drawImage(l, 0, 0);
  }
  const r = { c, ox, oy, w: lw };
  tcache.set(key, r); if (tcache.size > 64) tcache.delete(tcache.keys().next().value as string);
  return r;
}
/** draw a title; x / y place the letters (align, baseline); returns the drawn size in target px */
export function titleText(g: CanvasRenderingContext2D, text: string, x: number, y: number, o: TitleOpts = {}): { w: number; h: number } {
  const { c, ox, oy, w } = titleCanvas(text, o);
  const cap = o.cap ?? 48;
  const ax = o.align === 'center' ? w / 2 : o.align === 'right' ? w : 0;
  const bl = o.baseline ?? 'top';
  const by = bl === 'alphabetic' ? cap : bl === 'middle' ? cap / 2 : 0;
  g.drawImage(c, Math.round(x - ax - ox), Math.round(y - by - oy));
  return { w: c.width, h: c.height };
}
/** the BUSHED title look: bone letters with a warmer printed band, an ink keyline, a leather block side */
export const TITLE_BUSHED: TitleOpts = {
  face: 'slab', color: '#f1e6c8', band: { at: 0.58, color: '#d9c497' }, outlines: [{ n: 2, color: '#120c08' }],
  extrude: { dx: 1, dy: 1.4, n: 5, color: '#6c3820', edge: '#120c08' }, track: 2,
};
export type TypeFace = Face;
