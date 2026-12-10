// Grosnez's signs, painted the way a sign painter would: a primed board with its grain showing through, one-stroke
// lettering with a drop shade, the paint gone chalky in the sun, chips at the edges and rust weeping from the screws.
// Also the painted interiors behind the shop windows (booths, shelves, a counter, warm light at dusk).
// r10-posters: the weather on every sign comes from real CC0 scans (ambientCG, baked by
// src/places/tools/print/bake_posters.py into public/assets/textures/town/): paint worn through to grey wood where the
// real worn paint of PaintedWood009B wore (sign_wear), porcelain enamel chipped to the steel along its edges as the real
// chips of PaintedMetal010 are (enamel_chips), grime from SurfaceImperfections003 (sign_grime). The lettering is OFL.
import { BOOG } from '../../phone/boog';
import { loadFaces, typeScale, typeText, faceFor } from '../../ui/typeset'; // r12-fonts: real type (src/ui/typeset.ts)

let fontsP: Promise<void> | null = null;
/** the photo-scanned painted planks the wooden signs are painted on (public/assets/textures/town/boards.jpg) */
let woodImg: HTMLImageElement | null = null;
/** r10-posters: the real weathering layers (see the header) */
let wearImg: HTMLImageElement | null = null, chipsImg: HTMLImageElement | null = null, grimeImg: HTMLImageElement | null = null;
const loadImg = (src: string): Promise<HTMLImageElement | null> => new Promise((res) => {
  const im = new Image();
  im.onload = () => res(im);
  im.onerror = () => res(null);
  im.src = src;
});
/** r11-fonts: the sign painter's pixel faces (src/ui/pixfont.ts; the font keys in the sign specs, AlfaSlab / Pacifico / Fredoka / IMFell..., only pick one) and the sign board scan */
export function loadTownFonts(): Promise<void> {
  fontsP ??= (async () => {
    await new Promise<void>((res) => {
      const im = new Image();
      im.onload = () => { woodImg = im; res(); };
      im.onerror = () => res();
      im.src = 'assets/textures/town/boards.jpg';
    });
    [wearImg, chipsImg, grimeImg] = await Promise.all(['sign_wear', 'enamel_chips', 'sign_grime'].map((n) => loadImg(`assets/textures/town/${n}.webp`))); // r10-posters
    await loadFaces(); // r11-fonts: the sign painter letters in pixel faces now (src/ui/pixfont.ts)
  })();
  return fontsP;
}

function rng(seed: number): () => number {
  let s = (seed * 2654435761) >>> 0 || 1;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}

export interface SignLine { text: string; font?: string; size: number; color?: string; y: number; shade?: string; outline?: string; x?: number; align?: CanvasTextAlign; spacing?: number }
export interface SignOpts { w: number; h: number; bg: string; bg2?: string; border?: string; borderW?: number; lines: SignLine[]; seed?: number; wear?: number; grain?: boolean; draw?: (g: CanvasRenderingContext2D) => void; /** r10-posters: canvas pixels per layout pixel (sharper lettering, same layout) */ res?: number }

/** paint a sign board into a new canvas */
export function paintSign(o: SignOpts): HTMLCanvasElement {
  const c = document.createElement('canvas');
  const res = o.res ?? 1; // r10-posters
  c.width = Math.round(o.w * res); c.height = Math.round(o.h * res);
  const g = c.getContext('2d')!;
  g.scale(res, res);
  const R = rng(o.seed ?? 1), wear = o.wear ?? 0.5;
  // the board: ground colour, brushed in horizontal strokes, the grain showing through
  const bg = g.createLinearGradient(0, 0, 0, o.h);
  bg.addColorStop(0, o.bg); bg.addColorStop(1, o.bg2 ?? o.bg);
  g.fillStyle = bg; g.fillRect(0, 0, o.w, o.h);
  if (o.grain !== false && woodImg) {
    // the paint lies on real planks: the scan, turned so the boards run across, multiplied under the colour
    g.save();
    g.globalCompositeOperation = 'multiply';
    g.globalAlpha = 0.9;
    g.translate(o.w / 2, o.h / 2); g.rotate(Math.PI / 2);
    const sc = Math.max(o.w, o.h) / Math.min(woodImg.width, woodImg.height) * 0.5;
    const iw = woodImg.width * sc, ih = woodImg.height * sc;
    for (let y = -o.w / 2 - ih; y < o.w / 2 + ih; y += ih) for (let x = -o.h / 2 - iw; x < o.h / 2 + iw; x += iw) g.drawImage(woodImg, x, y, iw, ih);
    g.restore();
  } else {
    // metal: a faint brushed grain
    for (let i = 0; i < o.h; i++) { g.fillStyle = R() < 0.5 ? 'rgba(255,255,255,0.03)' : 'rgba(0,0,0,0.03)'; g.fillRect(0, R() * o.h, o.w, 1); }
  }
  if (o.border) {
    const bw = o.borderW ?? Math.max(4, o.h * 0.05);
    g.strokeStyle = o.border; g.lineWidth = bw;
    g.strokeRect(bw * 1.2, bw * 1.2, o.w - bw * 2.4, o.h - bw * 2.4);
  }
  o.draw?.(g);
  // lettering: drop shade first, then the letter (r11-fonts: pixel faces at a whole scale, set in canvas pixels so
  // every font pixel is a whole block of texels; the weather below wears the paint off them like any other paint)
  for (const L of o.lines) {
    const face = faceFor(L.font ?? 'AlfaSlab'), s = Math.max(1, Math.round(typeScale(face, L.size) * res));
    // r11-fonts: painted scripts (Chez Ginette, Home of BOOG) stay in Tiny5 Italic: on its 16 px grid it is clean at any whole scale
    const al = L.align === 'left' || L.align === 'start' ? 'left' : L.align === 'right' || L.align === 'end' ? 'right' : 'center';
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0);
    typeText(g, L.text, (L.x ?? o.w / 2) * res, L.y * res, {
      face, s, color: L.color ?? '#2a1a10', align: al, baseline: 'middle', track: L.spacing ? Math.max(0, Math.round((L.spacing * res) / s)) : 0,
      outline: L.outline ? { n: Math.max(1, Math.round((L.size * 0.07 * res) / s)), color: L.outline } : undefined,
      shadow: L.shade ? { dx: Math.max(1, Math.round((L.size * 0.05 * res) / s)), dy: Math.max(1, Math.round((L.size * 0.06 * res) / s)), color: L.shade } : undefined,
      maxW: (o.w - Math.max(12, o.h * 0.12)) * res,
    });
    g.restore();
  }
  // weather (r10-posters: from real scans, see the header): sun-chalk, the paint worn through to the wood (boards) or
  // the enamel chipped to the steel along the edges (metal), grime, the screws, a dirt gradient at the bottom
  g.fillStyle = `rgba(235,228,210,${0.06 * wear})`; g.fillRect(0, 0, o.w, o.h);
  const sc = Math.min(0.42, Math.max(0.22, o.h / 512)); // r10-posters: flakes stay flake-sized on the big boards
  const layer = (img: HTMLImageElement, alpha: number, op: GlobalCompositeOperation = 'source-over', into = g) => {
    const pat = into.createPattern(img, 'repeat');
    if (!pat) return;
    pat.setTransform(new DOMMatrix().translate(R() * 512, R() * 512).scale(sc));
    into.save(); into.globalAlpha = alpha; into.globalCompositeOperation = op; into.fillStyle = pat; into.fillRect(0, 0, o.w, o.h); into.restore();
  };
  // the scan's wear (boards) or chips (metal), weighted to the edges where hands, weather and knocks wear a sign:
  // `base` of it everywhere, all of it within `ew` of an edge
  const edgeWorn = (img: HTMLImageElement, alpha: number, base: number, ew: number) => {
    const k = document.createElement('canvas'); k.width = Math.round(o.w * res); k.height = Math.round(o.h * res);
    const kg = k.getContext('2d')!; kg.scale(res, res);
    layer(img, 1, 'source-over', kg);
    const m = document.createElement('canvas'); m.width = k.width; m.height = k.height;
    const mg = m.getContext('2d')!; mg.scale(res, res);
    mg.fillStyle = `rgba(0,0,0,${base})`; mg.fillRect(0, 0, o.w, o.h);
    mg.globalCompositeOperation = 'lighter';
    for (const [x0, y0, x1, y1, rx, ry, rw, rh] of [[0, 0, ew, 0, 0, 0, ew, o.h], [o.w, 0, o.w - ew, 0, o.w - ew, 0, ew, o.h], [0, 0, 0, ew, 0, 0, o.w, ew], [0, o.h, 0, o.h - ew, 0, o.h - ew, o.w, ew]]) {
      const gr = mg.createLinearGradient(x0, y0, x1, y1); gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
      mg.fillStyle = gr; mg.fillRect(rx, ry, rw, rh);
    }
    kg.setTransform(1, 0, 0, 1, 0, 0); kg.globalCompositeOperation = 'destination-in'; kg.drawImage(m, 0, 0);
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = alpha; g.drawImage(k, 0, 0); g.restore();
  };
  if (o.grain !== false && wearImg) edgeWorn(wearImg, Math.min(1, wear * 1.1), 0.28, Math.min(o.w, o.h) * 0.2);
  else if (chipsImg && wear > 0) edgeWorn(chipsImg, 1, 0, Math.max(6, Math.min(o.w, o.h) * 0.09) * (0.6 + wear));
  if (grimeImg) layer(grimeImg, 0.25 + 0.45 * wear);
  for (const [sx, sy] of [[0.04, 0.12], [0.96, 0.12], [0.04, 0.88], [0.96, 0.88]]) {
    const x = sx * o.w, y = sy * o.h, r = Math.max(2, o.h * 0.02);
    g.fillStyle = '#4a4038'; g.beginPath(); g.arc(x, y, r * 1.4, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#9a948a'; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill();
  }
  const dg = g.createLinearGradient(0, o.h * 0.6, 0, o.h);
  dg.addColorStop(0, 'rgba(60,44,30,0)'); dg.addColorStop(1, `rgba(60,44,30,${0.22 * wear})`);
  g.fillStyle = dg; g.fillRect(0, 0, o.w, o.h);
  return c;
}

export type InteriorKind = 'diner' | 'hardware' | 'post' | 'tavern' | 'bait' | 'kiosk' | 'house' | 'empty' | 'church';

/**
 * what you see through a window: a painted room, darker at the back, lit warm from inside (the emissive map is the
 * same canvas, so at dusk the windows glow with it), with a faint sky reflection across the glass
 */
export function paintInterior(kind: InteriorKind, w = 256, h = 192, seed = 1): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d')!;
  const R = rng(seed * 17 + kind.length);
  const warm = kind === 'empty' ? '#1c1a18' : kind === 'church' ? '#4a3a30' : '#5a4430';
  // the room: back wall, floor, a ceiling light pool
  const bg = g.createLinearGradient(0, 0, 0, h);
  bg.addColorStop(0, kind === 'empty' ? '#141210' : '#3a2c20'); bg.addColorStop(0.62, warm); bg.addColorStop(0.64, '#2a1e16'); bg.addColorStop(1, '#1a120c');
  g.fillStyle = bg; g.fillRect(0, 0, w, h);
  if (kind !== 'empty') {
    const lp = g.createRadialGradient(w * 0.5, h * 0.1, 4, w * 0.5, h * 0.35, w * 0.7);
    lp.addColorStop(0, 'rgba(255,214,150,0.85)'); lp.addColorStop(0.5, 'rgba(255,190,120,0.25)'); lp.addColorStop(1, 'rgba(255,190,120,0)');
    g.fillStyle = lp; g.fillRect(0, 0, w, h);
  }
  const sil = (x: number, y: number, ww: number, hh: number, col: string) => { g.fillStyle = col; g.fillRect(x, y, ww, hh); };
  const words: (() => void)[] = []; // r11-fonts: pixel words, set after the glass blur so they stay hard
  switch (kind) {
    case 'diner': {
      // a counter with stools, pie case, booths along the window, a menu board
      sil(0, h * 0.56, w, h * 0.08, '#8a2a22'); sil(0, h * 0.5, w, h * 0.07, '#d8d0c0');
      for (let x = 14; x < w; x += 34) { sil(x, h * 0.64, 6, h * 0.16, '#3a3634'); g.fillStyle = '#b8282a'; g.beginPath(); g.ellipse(x + 3, h * 0.64, 12, 5, 0, 0, Math.PI * 2); g.fill(); }
      sil(w * 0.12, h * 0.18, w * 0.3, h * 0.2, '#2a2420');
      words.push(() => { typeText(g, 'SOUPE DU JOUR', w * 0.14, h * 0.25, { face: 'label', color: '#f0e8d0', maxW: w * 0.27 }); typeText(g, 'POUTINE  9.50', w * 0.14, h * 0.32, { face: 'hand', color: '#f0e8d0', maxW: w * 0.27 }); });
      sil(w * 0.62, h * 0.3, w * 0.22, h * 0.2, 'rgba(255,240,210,0.6)');
      for (let i = 0; i < 3; i++) { g.fillStyle = ['#c98a4a', '#e8c070', '#9a3a3a'][i]; g.beginPath(); g.arc(w * 0.66 + i * 18, h * 0.42, 7, Math.PI, 0); g.fill(); }
      break;
    }
    case 'hardware': case 'bait': {
      for (let y = h * 0.2; y < h * 0.62; y += h * 0.12) {
        sil(0, y + h * 0.08, w, 3, '#2a1e14');
        for (let x = 2; x < w; x += 8 + R() * 10) sil(x, y + h * 0.08 - (6 + R() * 12), 5 + R() * 6, 6 + R() * 12, ['#b84a2a', '#3a5a7a', '#c8a040', '#6a7a3a', '#8a8a8a', '#d8d0c0'][Math.floor(R() * 6)]);
      }
      if (kind === 'bait') { g.fillStyle = 'rgba(120,200,220,0.5)'; g.fillRect(w * 0.6, h * 0.5, w * 0.3, h * 0.14); }
      break;
    }
    case 'post': {
      sil(w * 0.1, h * 0.2, w * 0.8, h * 0.3, '#5a4a38');
      for (let x = 0; x < 8; x++) for (let y = 0; y < 3; y++) sil(w * 0.12 + x * w * 0.095, h * 0.22 + y * h * 0.09, w * 0.08, h * 0.075, R() < 0.3 ? '#d8c8a8' : '#3a2e24');
      sil(0, h * 0.55, w, h * 0.09, '#6a5038');
      break;
    }
    case 'tavern': {
      sil(0, h * 0.52, w, h * 0.1, '#3a2418');
      for (let x = 8; x < w; x += 12) sil(x, h * 0.22, 6, h * 0.14, ['#4a6a3a', '#7a4a2a', '#c8a050', '#5a2a2a'][Math.floor(R() * 4)]);
      words.push(() => typeText(g, 'BIÈRE', w * 0.6, h * 0.16, { face: 'body', s: Math.max(1, Math.round(h / 190)), color: 'rgba(255,90,60,0.85)' }));
      break;
    }
    case 'kiosk': {
      for (let y = h * 0.25; y < h * 0.6; y += h * 0.11) for (let x = 6; x < w * 0.6; x += 9) sil(x, y, 7, h * 0.08, ['#d84a2a', '#e8c040', '#3a7aa0', '#7ab84a', '#f0f0e8'][Math.floor(R() * 5)]);
      sil(w * 0.65, h * 0.2, w * 0.28, h * 0.42, 'rgba(200,230,240,0.55)');
      break;
    }
    case 'house': {
      sil(w * 0.2, h * 0.15, w * 0.6, h * 0.5, '#6a5a44');
      g.fillStyle = 'rgba(255,220,160,0.6)'; g.beginPath(); g.ellipse(w * 0.5, h * 0.18, w * 0.12, h * 0.05, 0, 0, Math.PI * 2); g.fill();
      // curtains
      sil(0, 0, w * 0.18, h, '#8a6a4a'); sil(w * 0.82, 0, w * 0.18, h, '#8a6a4a');
      break;
    }
    case 'church': {
      for (let x = 10; x < w; x += 40) sil(x, h * 0.55, 30, h * 0.08, '#4a3020');
      g.fillStyle = 'rgba(255,200,120,0.7)'; g.beginPath(); g.arc(w * 0.5, h * 0.3, 10, 0, Math.PI * 2); g.fill();
      break;
    }
    case 'empty': {
      sil(w * 0.3, h * 0.45, w * 0.2, h * 0.2, '#2a2420');
      g.fillStyle = 'rgba(220,210,190,0.5)'; g.fillRect(w * 0.08, h * 0.08, w * 0.3, h * 0.25);
      words.push(() => { typeText(g, 'À LOUER', w * 0.1, h * 0.18, { face: 'body', color: '#7a1a14', bold: true }); typeText(g, 'FOR RENT', w * 0.1, h * 0.28, { face: 'body', color: '#7a1a14', bold: true }); });
      break;
    }
  }
  // seen through dusty glass from the street: out of focus, dim, grime gathered in the corners (the reflection
  // itself is the material's, from the sky)
  const soft = document.createElement('canvas'); soft.width = w; soft.height = h;
  const sg = soft.getContext('2d')!;
  sg.filter = 'blur(2.5px)';
  sg.drawImage(c, 0, 0);
  g.clearRect(0, 0, w, h);
  g.drawImage(soft, 0, 0);
  for (const f of words) f(); // r11-fonts
  g.fillStyle = 'rgba(8,6,4,0.35)'; g.fillRect(0, 0, w, h);
  const gr = g.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.3, w / 2, h / 2, Math.max(w, h) * 0.7);
  gr.addColorStop(0, 'rgba(70,64,56,0)'); gr.addColorStop(1, 'rgba(70,64,56,0.5)');
  g.fillStyle = gr; g.fillRect(0, 0, w, h);
  return c;
}

/** awning canvas: painted canvas stripes with a scalloped valance */
export function paintAwning(a: string, b: string, w = 256, h = 128, seed = 3): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d')!;
  const R = rng(seed);
  const n = 10;
  for (let i = 0; i < n; i++) { g.fillStyle = i % 2 ? b : a; g.fillRect((i * w) / n, 0, w / n + 1, h); }
  // the weave of the duck canvas, then rain-dirt run down from the top and sun-fade on the slope
  for (let y = 0; y < h; y += 2) { g.fillStyle = 'rgba(0,0,0,0.06)'; g.fillRect(0, y, w, 1); }
  for (let x = 0; x < w; x += 2) { g.fillStyle = 'rgba(255,255,255,0.04)'; g.fillRect(x, 0, 1, h); }
  for (let i = 0; i < 60; i++) { const x = R() * w; const dg = g.createLinearGradient(0, 0, 0, h); dg.addColorStop(0, 'rgba(60,50,40,0.12)'); dg.addColorStop(1, 'rgba(60,50,40,0)'); g.fillStyle = dg; g.fillRect(x, 0, 1 + R() * 3, h * (0.3 + R() * 0.6)); }
  const sh = g.createLinearGradient(0, 0, 0, h);
  sh.addColorStop(0, 'rgba(0,0,0,0.18)'); sh.addColorStop(0.5, 'rgba(0,0,0,0)'); sh.addColorStop(1, 'rgba(40,20,10,0.25)');
  g.fillStyle = sh; g.fillRect(0, 0, w, h);
  return c;
}

/** the plaque on Boog's plinth, and the town's welcome sign with the chibi painted on it */
export function paintPlaque(): HTMLCanvasElement {
  return paintSign({
    w: 512, h: 256, res: 1.5, bg: '#3a2a1c', bg2: '#2a1e14', border: '#c9a24a', borderW: 8, seed: 11, wear: 0.5,
    lines: [
      { text: 'BOOG', size: 86, color: '#e8c060', shade: '#120a04', y: 84 },
      { text: 'le géant gentil de Grosnez', font: 'IMFell, serif', size: 30, color: '#e8dcc0', y: 150 },
      { text: 'The Gentle Giant · Est. 1967 · Mind your nose', font: 'IMFell, serif', size: 24, color: '#c8b898', y: 196 },
    ],
  });
}

export function paintWelcome(): HTMLCanvasElement {
  return paintSign({
    w: 1024, h: 512, res: 1.5, bg: '#2f5a52', bg2: '#244640', border: '#f0e4c4', borderW: 12, seed: 21, wear: 0.6,
    lines: [
      { text: 'Bienvenue à · Welcome to', font: 'IMFell, serif', size: 46, color: '#f0e4c4', y: 70 },
      { text: 'GROSNEZ', size: 150, color: '#f2c652', shade: '#14302a', y: 180, spacing: 6 },
      { text: 'Pop. 412', font: 'IMFell, serif', size: 50, color: '#f0e4c4', y: 290 },
      { text: 'Home of BOOG', font: 'Pacifico, cursive', size: 64, color: '#f2c652', shade: '#14302a', y: 380 },
      { text: 'the Gentle Giant · le géant gentil', font: 'IMFell, serif', size: 36, color: '#f0e4c4', y: 450 },
    ],
  });
}

/** the octagonal STOP sign (bilingual, as the francophone townships have them), transparent outside the octagon */
export function paintStop(): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d')!;
  const oct = (r: number) => { g.beginPath(); for (let i = 0; i < 8; i++) { const a = (i + 0.5) * Math.PI / 4; g.lineTo(128 + Math.cos(a) * r, 128 + Math.sin(a) * r); } g.closePath(); };
  oct(124); g.fillStyle = '#f2efe6'; g.fill();
  oct(114); g.fillStyle = '#b8241e'; g.fill();
  // r11-fonts: Jersey 15 at 3x, bold by a font pixel
  typeText(g, 'ARRÊT', 128, 100, { face: 'big', s: 3, color: '#f6f2ea', align: 'center', baseline: 'middle', bold: true });
  typeText(g, 'STOP', 128, 162, { face: 'big', s: 3, color: '#f6f2ea', align: 'center', baseline: 'middle', bold: true });
  const R = rng(5);
  for (let i = 0; i < 60; i++) { g.fillStyle = 'rgba(80,60,50,0.3)'; g.fillRect(R() * 256, R() * 256, 2, 2); }
  return c;
}

// r10-posters: the painted Boogle Maps ghost sign (paintMural) is gone: the wall carries a real 1939 public-domain ad
// now (public/assets/textures/town/mural_laurentides.webp, baked by src/places/tools/print/bake_posters.py)

export { BOOG };
