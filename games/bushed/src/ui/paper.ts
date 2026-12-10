// Paper: every piece of written information in the game is a sheet painted on a canvas (handwritten notes,
// contracts on the noticeboard, the field journal's pages, receipts, store signs), shown as a real object.
// r13-fonts: pages are painted at 2x in high-res pixel faces (Jacquarda Bastarda for the hands, Pixel Operator Mono for
// typed and printed slips, Pixel Operator with Jacquard headings for print), on whole pixels, shown with nearest
// magnification so the letters stay crisp pixel art up close.
import * as THREE from 'three';
import { Rng } from '../core/rng';
import { canvasTex } from '../gfx/tex';
import { loadFaces, typeText, typeWidth, typeScale, typeLeading, type TypeFace } from './typeset'; // r13-fonts

let fontsReady: Promise<void> | null = null;
export function loadFonts(): Promise<void> {
  if (fontsReady) return fontsReady;
  // r13-fonts: the pixel faces (src/ui/typeset.ts)
  fontsReady = Promise.all([loadFaces(), paperScan(true)?.decode().catch(() => undefined)]).then(() => undefined);
  return fontsReady;
}

// r10-posters: real paper. A sheet painted with `real: true` lies on a scan of real paper (ambientCG Paper001 with
// SurfaceImperfections007's specks, CC0, baked by src/places/tools/print/bake_posters.py paper_scan()), is painted at
// twice the resolution in OFL faces and is shown smooth (no palette crunch). The job board's contract notes use it.
let scanImg: HTMLImageElement | null = null;
function paperScan(start = false): HTMLImageElement | null {
  if (!scanImg && (start || typeof Image !== 'undefined')) { scanImg = new Image(); scanImg.src = 'assets/textures/places/paper_scan.webp'; }
  return start ? scanImg : scanImg && scanImg.complete && scanImg.naturalWidth ? scanImg : null;
}

export type PaperStyle = 'notebook' | 'notice' | 'receipt' | 'journal' | 'card' | 'kraft';

export interface Block {
  /** 'h' heading, 'p' paragraph, 'sig' signature, 'line' rule, 'sketch' callback drawing, 'gap' */
  t: 'h' | 'p' | 'sig' | 'line' | 'gap' | 'sketch' | 'small' | 'price';
  text?: string;
  draw?: (g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number) => void;
  h?: number;
  /** handwriting or type */
  hand?: 'caveat' | 'apple' | 'patrick' | 'type' | 'fell';
  color?: string;
  struck?: boolean;
}

const INK = ['#1d2433', '#22283a', '#2a2b33'];

export function paintPaper(blocks: Block[], o: { style?: PaperStyle; w?: number; h?: number; seed?: number; title?: string; real?: boolean } = {}): HTMLCanvasElement {
  const W = o.w ?? 384, H = o.h ?? 512;
  const r = new Rng(o.seed ?? 7);
  const c = document.createElement('canvas');
  const k = 2; // every sheet is painted at 2x (r13-fonts: pixel type on a finer grid); layout stays in sheet units
  c.width = W * k; c.height = H * k;
  const g = c.getContext('2d')!;
  g.scale(k, k);
  const style = o.style ?? 'notebook';
  // paper base
  const base = style === 'kraft' ? [176, 140, 98] : style === 'receipt' ? [236, 232, 220] : style === 'journal' ? [222, 206, 170] : style === 'notice' ? [230, 220, 192] : [232, 226, 206];
  g.fillStyle = `rgb(${base[0]},${base[1]},${base[2]})`;
  g.fillRect(0, 0, W, H);
  if (o.real) {
    // r10-posters: the real scan multiplied over the paper colour, then the edges browned by handling
    const scan = paperScan();
    g.save(); g.globalCompositeOperation = 'multiply';
    if (scan) {
      const fx = r.next() < 0.5, fy = r.next() < 0.5;
      g.save(); g.translate(fx ? W : 0, fy ? H : 0); g.scale(fx ? -1 : 1, fy ? -1 : 1); g.drawImage(scan, 0, 0, W, H); g.restore();
    }
    const e = 16;
    for (const [x0, y0, x1, y1] of [[0, 0, e, 0], [W, 0, W - e, 0], [0, 0, 0, e], [0, H, 0, H - e]]) {
      const gr = g.createLinearGradient(x0, y0, x1, y1);
      gr.addColorStop(0, 'rgba(176,146,104,0.55)'); gr.addColorStop(1, 'rgba(176,146,104,0)');
      g.fillStyle = gr; g.fillRect(0, 0, W, H);
    }
    g.restore();
  } else {
  // fibres, mottling, foxing
  const PW2 = c.width, PH2 = c.height; // r12-fonts: the 2x sheet's pixels (image data ignores the scale)
  const img = g.getImageData(0, 0, PW2, PH2);
  for (let yk = 0; yk < PH2; yk++) for (let xk = 0; xk < PW2; xk++) {
    const o4 = (yk * PW2 + xk) * 4, x = xk / k, y = yk / k;
    const n = (Math.sin(x * 0.11 + y * 0.07) + Math.sin(x * 0.031 - y * 0.05) * 1.6) * 3 + (r.next() - 0.5) * 7;
    const edge = Math.min(x, y, W - 1 - x, H - 1 - y);
    const age = edge < 14 ? (14 - edge) * 1.6 : 0;
    img.data[o4] = Math.max(0, img.data[o4] + n - age); img.data[o4 + 1] = Math.max(0, img.data[o4 + 1] + n - age * 1.2); img.data[o4 + 2] = Math.max(0, img.data[o4 + 2] + n - age * 1.8);
  }
  g.putImageData(img, 0, 0);
  }
  // stains
  for (let k = 0; k < r.int(0, 2); k++) {
    const x = r.range(40, W - 40), y = r.range(60, H - 40), rr = r.range(18, 40);
    g.strokeStyle = 'rgba(120,80,40,0.18)'; g.lineWidth = r.range(2, 5);
    g.beginPath(); g.arc(x, y, rr, 0, Math.PI * 2); g.stroke();
    g.fillStyle = 'rgba(140,100,50,0.06)'; g.beginPath(); g.arc(x, y, rr, 0, Math.PI * 2); g.fill();
  }
  // folds
  g.strokeStyle = 'rgba(0,0,0,0.06)'; g.lineWidth = 2;
  g.beginPath(); g.moveTo(0, H / 2 + r.range(-6, 6)); g.lineTo(W, H / 2 + r.range(-6, 6)); g.stroke();
  // rules
  const left = style === 'notice' || style === 'card' ? 26 : 44;
  if (style === 'notebook' || style === 'journal') {
    g.strokeStyle = style === 'journal' ? 'rgba(120,100,70,0.25)' : 'rgba(80,110,160,0.35)';
    g.lineWidth = 1;
    for (let y = 70; y < H - 10; y += 22) { g.beginPath(); g.moveTo(8, y); g.lineTo(W - 8, y); g.stroke(); }
    if (style === 'notebook') { g.strokeStyle = 'rgba(190,60,60,0.45)'; g.beginPath(); g.moveTo(left - 8, 0); g.lineTo(left - 8, H); g.stroke(); }
  }
  if (style === 'notice') {
    // a thumbtack hole and torn top
    g.fillStyle = 'rgba(40,30,20,0.6)'; g.beginPath(); g.arc(W / 2, 14, 3, 0, 7); g.fill();
  }
  // text
  let y = style === 'notebook' || style === 'journal' ? 64 : 44;
  // r13-fonts: high-res pixel faces (src/ui/typeset.ts). The hands (Ray's, Délima's, Pépère's diary) in Jacquarda
  // Bastarda, typed notices, receipts and the radio log in Pixel Operator Mono, print in Pixel Operator with Jacquard
  // headings, the fine print in Pixel Operator; every line on whole sheet pixels (a hand's line wobbles by a pixel).
  const k0 = W / 384;
  type Spec = { face: TypeFace; hface: TypeFace; h: number; p: number; sm: number; hand?: boolean };
  const HAND: Spec = { face: 'hand', hface: 'hand', h: 34, p: 25, sm: 20, hand: true };
  const TYPE: Spec = { face: 'type', hface: 'type', h: 20, p: 15.5, sm: 12.5 };
  const PRINT: Spec = { face: 'serif', hface: 'head', h: 24, p: 16.5, sm: 12.5 };
  const HANDS: Record<string, Spec> = { caveat: HAND, apple: HAND, patrick: HAND, type: TYPE, fell: PRINT, print: PRINT };
  const spec = (b: Block): { face: TypeFace; s: number; px: number; hand: boolean; bold: boolean } => {
    const sp = HANDS[b.hand ?? (b.t === 'sig' ? 'caveat' : style === 'receipt' ? 'type' : 'print')] ?? PRINT; // a signature is a hand
    if (b.t === 'small' && !sp.hand) { const px = 11.5 * k0; return { face: 'small', s: typeScale('small', px), px, hand: false, bold: false }; }
    const px = (b.t === 'h' ? sp.h : b.t === 'small' ? sp.sm : sp.p) * k0;
    const face = b.t === 'h' ? sp.hface : sp.face;
    return { face, s: typeScale(face, px), px, hand: !!sp.hand, bold: b.t === 'h' && sp === TYPE };
  };
  const lh = (b: Block) => { const sp = spec(b); return Math.max(sp.px * (sp.hand ? 1.12 : b.t === 'h' ? 1.25 : 1.4), typeLeading(sp.face, sp.s)); };
  let prevPx = 0; // leading between blocks of different sizes (a big hand under small print clears it)
  for (const b of blocks) {
    if (b.t === 'gap') { y += b.h ?? 14; continue; }
    if (b.t === 'line') { g.fillStyle = 'rgba(30,30,40,0.5)'; g.fillRect(left, Math.round(y - 8), W - left * 2, Math.max(1, Math.round(k0))); y += 10; continue; }
    if (b.t === 'sketch' && b.draw) { const h = b.h ?? 120; b.draw(g, left, y, W - left * 2, h); y += h + 8; continue; }
    const sp = spec(b);
    if (y === (style === 'notebook' || style === 'journal' ? 64 : 44)) y += sp.px * 0.35; // the first line's capitals clear the top
    else if (prevPx && sp.px > prevPx) y += (sp.px - prevPx) * 0.75;
    prevPx = sp.px;
    const col = b.color ?? INK[r.int(0, INK.length - 1)];
    const words = (b.text ?? '').split(' ');
    let line = '';
    const maxW = W - left - 22;
    const o = { face: sp.face, s: sp.s, color: col, bold: sp.bold };
    const tw = (t: string) => typeWidth(t, sp.face, sp.s);
    const flush = (ln: string) => {
      let price = '';
      if (b.t === 'price' && ln.includes('|')) { [ln, price] = ln.split('|'); }
      const w = tw(ln);
      const x0 = left + (b.t === 'sig' ? Math.max(0, Math.min(maxW * 0.45, maxW - w)) : 0); // a long signature is pulled left so it stays on the sheet
      const yy = Math.round(y);
      if (sp.hand) typeText(g, ln, x0 + r.int(-1, 1), yy + r.int(-1, 1), o);
      else if (b.t === 'price' && !price) typeText(g, ln, W - left, yy, { ...o, align: 'right' });
      else {
        typeText(g, ln, x0, yy, o);
        // the price column ends where the rules end (W - left), so totals sit under the rule's end; dot leaders between
        if (price) {
          const pw = typeText(g, price, W - left, yy, { ...o, align: 'right' }).w;
          const dw = Math.max(2, tw('.')); let dx = x0 + w + dw * 1.5; const end = W - left - pw - dw;
          while (dx < end) { typeText(g, '.', dx, yy, o); dx += dw * 1.6; }
        }
      }
      if (b.struck) { g.fillStyle = col; g.fillRect(Math.round(x0 - 2), Math.round(yy - sp.px * 0.32), Math.round(w + 4), Math.max(1, Math.round(sp.px * 0.08))); }
      y += lh(b);
    };
    for (const w of words) {
      if (w === '\n') { flush(line); line = ''; continue; }
      const t = line ? line + ' ' + w : w;
      if (tw(t.split('|')[0]) > maxW && line) { flush(line); line = w; } else line = t;
    }
    if (line) flush(line);
    if (b.t === 'h') y += 4;
  }
  c.dataset.smooth = '1'; // the sheet keeps its colours (no palette snap); r13-fonts: its type is pixel art at 2x
  return c;
}

/** a sheet of paper as a mesh (slight curl), front = canvas */
export function paperMesh(canvas: HTMLCanvasElement, widthM = 0.216): THREE.Mesh {
  const hM = (widthM * canvas.height) / canvas.width;
  const geo = new THREE.PlaneGeometry(widthM, hM, 8, 10);
  const p = geo.getAttribute('position') as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i);
    p.setZ(i, -0.006 * Math.cos((x / widthM) * Math.PI) - 0.004 * (y / hM) * (y / hM));
  }
  geo.computeVertexNormals();
  const tex = canvasTex(canvas);
  // r7-crunch: ink on paper you read stays smooth up close (linear, mipmapped, anisotropic): it is text, like the UI,
  // so it is left out of the world's texture crunch on purpose
  tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.LinearMipmapLinearFilter; tex.anisotropy = 8; tex.needsUpdate = true; // r13-fonts: pixel type stays crisp up close (nearest when magnified)
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95, side: THREE.DoubleSide }));
  m.castShadow = true; m.receiveShadow = true;
  return m;
}
