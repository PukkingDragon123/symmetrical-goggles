// r8b-story: ink on paper, for the diegetic UI (the pause notebook, the slips, the tags). Canvas 2D helpers: a worn
// paper ground with faint rules, words in the face (src/ui/type.ts uiFace) in iron-gall ink that pools at stroke
// ends, pencil lines, inked boxes and ticks, a hand-drawn circle round a choice. Every mark is a little wobbly and
// seeded, so a page repaints the same way twice.
import { typeText, typeWidth, typeScale, typeLines, typeFont, type TypeFace } from '../typeset'; // r13-fonts

export const INK = '#1a110b';
export const INK_2 = 'rgba(30,20,13,.8)';
export const RED = '#7e2618';
export const PENCIL = 'rgba(58,56,54,.78)';
export const PAPER = '#e2d5b8';

/** a seeded wobble: the same page draws the same */
export class Wob {
  private s: number;
  constructor(seed = 1) { this.s = (seed * 2654435761) >>> 0 || 1; }
  r(): number { this.s ^= this.s << 13; this.s ^= this.s >>> 17; this.s ^= this.s << 5; return ((this.s >>> 0) % 10000) / 10000; }
  n(a = 1): number { return (this.r() * 2 - 1) * a; }
}

/** r13-fonts: ink on paper is high-res pixel type (src/ui/typeset.ts): Pixel Operator for the words (bold at 600+),
 *  Jacquard 12 for the big page headings, Jacquarda Bastarda 9 for the italic asides (the hand) */
export function inkFace(px: number, weight = 500, italic = false): TypeFace {
  return italic ? 'hand' : px >= 56 && weight >= 600 ? 'head' : 'ui';
}
/** a font string for the face at a size (px), for code that still sets g.font (measure with inkWidth) */
export function face(px: number, weight = 500, italic = false): string {
  const f = inkFace(px, weight, italic);
  return typeFont(f, typeScale(f, px), weight >= 600);
}
/** the width of words in ink at a size */
export function inkWidth(text: string, px: number, o: { weight?: number; italic?: boolean } = {}): number {
  const f = inkFace(px, o.weight ?? 500, o.italic);
  return typeWidth(text, f, typeScale(f, px), 0);
}

/** paper: a warm ground, mottling, fibres, foxing near the edges, faint blue rules from y0 every `rule` px */
export function paper(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, seed: number, o: { rule?: number; y0?: number; margin?: number; tint?: string } = {}): void {
  const W = new Wob(seed);
  g.save();
  g.beginPath(); g.rect(x, y, w, h); g.clip();
  g.fillStyle = o.tint ?? PAPER; g.fillRect(x, y, w, h);
  // mottling
  for (let i = 0; i < 70; i++) {
    const cx = x + W.r() * w, cy = y + W.r() * h, r = 20 + W.r() * 90;
    const gr = g.createRadialGradient(cx, cy, 0, cx, cy, r);
    const d = W.r() < 0.5;
    gr.addColorStop(0, d ? 'rgba(120,92,52,.05)' : 'rgba(255,250,235,.06)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(cx - r, cy - r, r * 2, r * 2);
  }
  // fibres and specks
  g.lineWidth = 1;
  for (let i = 0; i < (w * h) / 600; i++) {
    const px = x + W.r() * w, py = y + W.r() * h;
    g.strokeStyle = `rgba(90,70,44,${0.05 + W.r() * 0.08})`;
    g.beginPath(); g.moveTo(px, py); g.lineTo(px + W.n(5), py + W.n(5)); g.stroke();
  }
  // rules
  if (o.rule) {
    g.strokeStyle = 'rgba(92,120,150,.2)'; g.lineWidth = 1.5;
    for (let ry = (o.y0 ?? y + o.rule * 2); ry < y + h - o.rule * 0.5; ry += o.rule) { g.beginPath(); g.moveTo(x, ry + 0.5); g.lineTo(x + w, ry + 0.5 + W.n(0.6)); g.stroke(); }
  }
  if (o.margin !== undefined) { g.strokeStyle = 'rgba(150,60,50,.28)'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(o.margin, y); g.lineTo(o.margin + W.n(1), y + h); g.stroke(); }
  // foxing and handling: darker edges
  const e = g.createLinearGradient(x, 0, x + w, 0);
  e.addColorStop(0, 'rgba(100,70,34,.3)'); e.addColorStop(0.09, 'rgba(110,80,40,0)'); e.addColorStop(0.91, 'rgba(110,80,40,0)'); e.addColorStop(1, 'rgba(100,70,34,.32)');
  g.fillStyle = e; g.fillRect(x, y, w, h);
  const ev = g.createLinearGradient(0, y, 0, y + h);
  ev.addColorStop(0, 'rgba(100,70,34,.26)'); ev.addColorStop(0.07, 'rgba(110,80,40,0)'); ev.addColorStop(0.93, 'rgba(110,80,40,0)'); ev.addColorStop(1, 'rgba(100,70,34,.3)');
  g.fillStyle = ev; g.fillRect(x, y, w, h);
  for (let i = 0; i < 6; i++) {
    const cx = x + W.r() * w, cy = y + W.r() * h, r = 3 + W.r() * 9;
    g.fillStyle = `rgba(140,96,50,${0.06 + W.r() * 0.08})`; g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.fill();
  }
  g.restore();
}

/** words in ink (r13-fonts: pixel type, hard pixels, whole device pixels; returns the width) */
export function ink(g: CanvasRenderingContext2D, text: string, x: number, y: number, px: number, o: { color?: string; weight?: number; italic?: boolean; align?: CanvasTextAlign; max?: number; seed?: number } = {}): number {
  const weight = o.weight ?? 500, f = inkFace(px, weight, o.italic);
  const al = o.align === 'center' ? 'center' : o.align === 'right' || o.align === 'end' ? 'right' : 'left';
  return typeText(g, text, x, Math.round(y), { face: f, s: typeScale(f, px), bold: weight >= 600 && f !== 'head', color: o.color ?? INK, align: al, maxW: o.max }).w;
}

/** word-wrap in ink; returns the y after the last line */
export function inkWrap(g: CanvasRenderingContext2D, text: string, x: number, y: number, px: number, maxW: number, lh: number, o: { color?: string; weight?: number; italic?: boolean; maxLines?: number } = {}): number {
  const f = inkFace(px, o.weight ?? 500, o.italic);
  const lines = typeLines(text, f, typeScale(f, px), maxW);
  for (let i = 0; i < lines.length && (!o.maxLines || i < o.maxLines); i++) { ink(g, lines[i], x, y, px, o); y += lh; }
  return y;
}

/** a wobbly hand line (pencil or ink) */
export function hand(g: CanvasRenderingContext2D, x0: number, y0: number, x1: number, y1: number, o: { color?: string; width?: number; seed?: number; wob?: number } = {}): void {
  const W = new Wob(o.seed ?? Math.round(x0 * 7 + y0 * 13 + x1));
  g.save();
  g.strokeStyle = o.color ?? INK; g.lineWidth = o.width ?? 2.4; g.lineCap = 'round'; g.lineJoin = 'round';
  const n = Math.max(2, Math.round(Math.hypot(x1 - x0, y1 - y0) / 40));
  g.beginPath(); g.moveTo(x0, y0);
  for (let i = 1; i <= n; i++) { const t = i / n; g.lineTo(x0 + (x1 - x0) * t + W.n(o.wob ?? 0.8), y0 + (y1 - y0) * t + W.n(o.wob ?? 0.8)); }
  g.stroke();
  g.restore();
}

/** an inked box, ticked or not */
export function box(g: CanvasRenderingContext2D, x: number, y: number, s: number, on: boolean, seed = 1): void {
  hand(g, x, y, x + s, y + 1, { seed: seed + 1, width: 2.2 }); hand(g, x + s, y, x + s - 1, y + s, { seed: seed + 2, width: 2.2 });
  hand(g, x + s, y + s, x, y + s - 1, { seed: seed + 3, width: 2.2 }); hand(g, x, y + s, x + 1, y, { seed: seed + 4, width: 2.2 });
  if (on) {
    g.save(); g.strokeStyle = RED; g.lineWidth = 4; g.lineCap = 'round'; g.lineJoin = 'round';
    g.beginPath(); g.moveTo(x + s * 0.12, y + s * 0.55); g.quadraticCurveTo(x + s * 0.3, y + s * 0.7, x + s * 0.42, y + s * 0.92); g.quadraticCurveTo(x + s * 0.7, y + s * 0.3, x + s * 1.25, y - s * 0.25); g.stroke();
    g.restore();
  }
}

/** a hand-drawn loop round a word (the choice) */
export function ring(g: CanvasRenderingContext2D, cx: number, cy: number, rx: number, ry: number, seed = 1, color = RED): void {
  const W = new Wob(seed);
  g.save(); g.strokeStyle = color; g.lineWidth = 2.6; g.lineCap = 'round';
  g.beginPath();
  const a0 = -2.2 + W.n(0.3), turns = 1.12;
  for (let i = 0; i <= 40; i++) {
    const a = a0 + (i / 40) * Math.PI * 2 * turns, k = 1 + 0.06 * Math.sin(i * 0.7 + seed) + (i / 40) * 0.08;
    const px = cx + Math.cos(a) * rx * k, py = cy + Math.sin(a) * ry * k;
    if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
  }
  g.stroke(); g.restore();
}

/** a pencil slider: a ruled graphite line with small end ticks, and an inked notch at the value (0..1) */
export function pencilSlider(g: CanvasRenderingContext2D, x: number, y: number, w: number, t: number, seed = 1): void {
  hand(g, x, y, x + w, y, { color: PENCIL, width: 2, seed, wob: 0.6 });
  hand(g, x, y - 7, x, y + 7, { color: PENCIL, width: 2, seed: seed + 1, wob: 0.4 });
  hand(g, x + w, y - 7, x + w, y + 7, { color: PENCIL, width: 2, seed: seed + 2, wob: 0.4 });
  for (let i = 1; i < 4; i++) hand(g, x + (w * i) / 4, y - 3, x + (w * i) / 4, y + 3, { color: 'rgba(58,56,54,.4)', width: 1.4, seed: seed + 3 + i, wob: 0.3 });
  const px = x + w * Math.min(1, Math.max(0, t));
  g.save(); g.strokeStyle = INK; g.lineWidth = 4.5; g.lineCap = 'round';
  g.beginPath(); g.moveTo(px - 2, y - 16); g.lineTo(px + 1, y + 14); g.stroke();
  g.fillStyle = INK; g.beginPath(); g.ellipse(px + 1, y + 15, 3.6, 2.6, 0.3, 0, Math.PI * 2); g.fill();
  g.restore();
}

/** strike a written line through (done) */
export function strike(g: CanvasRenderingContext2D, x: number, y: number, w: number, seed = 1): void {
  hand(g, x - 4, y, x + w + 6, y - 3, { color: 'rgba(36,25,19,.8)', width: 2.6, seed, wob: 1.6 });
}
