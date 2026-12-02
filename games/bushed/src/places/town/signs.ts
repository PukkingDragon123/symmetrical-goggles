// Grosnez's signs, painted the way a sign painter would: a primed board with its grain showing through, one-stroke
// lettering with a drop shade, the paint gone chalky in the sun, chips at the edges and rust weeping from the screws.
// Also the painted interiors behind the shop windows (booths, shelves, a counter, warm light at dusk).
import { BOOG, paintBoog } from '../../phone/boog';

let fontsP: Promise<void> | null = null;
/** the photo-scanned painted planks the wooden signs are painted on (public/assets/textures/town/boards.jpg) */
let woodImg: HTMLImageElement | null = null;
/** the sign painter's faces (OFL, public/assets/fonts): Alfa Slab One, Pacifico, Fredoka; and the sign board scan */
export function loadTownFonts(): Promise<void> {
  fontsP ??= (async () => {
    await new Promise<void>((res) => {
      const im = new Image();
      im.onload = () => { woodImg = im; res(); };
      im.onerror = () => res();
      im.src = 'assets/textures/town/boards.jpg';
    });
    for (const [n, u] of [['AlfaSlab', 'assets/fonts/AlfaSlabOne.ttf'], ['Pacifico', 'assets/fonts/Pacifico.ttf'], ['Fredoka', 'assets/fonts/Fredoka.ttf']]) {
      try { const f = new FontFace(n, `url(${u})`); await f.load(); (document as unknown as { fonts: FontFaceSet }).fonts.add(f); } catch { /* fall back */ }
    }
  })();
  return fontsP;
}

function rng(seed: number): () => number {
  let s = (seed * 2654435761) >>> 0 || 1;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}

export interface SignLine { text: string; font?: string; size: number; color?: string; y: number; shade?: string; outline?: string; x?: number; align?: CanvasTextAlign; spacing?: number }
export interface SignOpts { w: number; h: number; bg: string; bg2?: string; border?: string; borderW?: number; lines: SignLine[]; seed?: number; wear?: number; grain?: boolean; draw?: (g: CanvasRenderingContext2D) => void }

/** paint a sign board into a new canvas */
export function paintSign(o: SignOpts): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = o.w; c.height = o.h;
  const g = c.getContext('2d')!;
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
  // lettering: drop shade first, then the letter, then a highlight
  for (const L of o.lines) {
    g.save();
    g.font = `${L.size}px ${L.font ?? 'AlfaSlab, IMFell, serif'}`;
    g.textAlign = L.align ?? 'center';
    g.textBaseline = 'middle';
    const x = L.x ?? o.w / 2;
    if (L.spacing) (g as unknown as { letterSpacing: string }).letterSpacing = `${L.spacing}px`;
    if (L.outline) { g.lineJoin = 'round'; g.strokeStyle = L.outline; g.lineWidth = L.size * 0.14; g.strokeText(L.text, x, L.y); }
    if (L.shade) { g.fillStyle = L.shade; g.fillText(L.text, x + L.size * 0.05, L.y + L.size * 0.06); }
    g.fillStyle = L.color ?? '#2a1a10';
    g.fillText(L.text, x, L.y);
    g.restore();
  }
  // weather: chalky fade, chips, rust weeping from the screws, a dirt gradient at the bottom
  g.fillStyle = `rgba(235,228,210,${0.08 * wear})`; g.fillRect(0, 0, o.w, o.h);
  for (let i = 0; i < 90 * wear; i++) {
    const x = R() * o.w, y = R() < 0.6 ? (R() < 0.5 ? R() * 12 : o.h - R() * 12) : R() * o.h;
    g.fillStyle = R() < 0.5 ? 'rgba(120,96,70,0.55)' : 'rgba(225,215,195,0.5)';
    g.beginPath(); g.ellipse(x, y, 1 + R() * 5 * wear, 1 + R() * 3, R() * 3, 0, Math.PI * 2); g.fill();
  }
  for (const [sx, sy] of [[0.04, 0.12], [0.96, 0.12], [0.04, 0.88], [0.96, 0.88]]) {
    const x = sx * o.w, y = sy * o.h;
    g.fillStyle = '#5a4a3a'; g.beginPath(); g.arc(x, y, Math.max(2, o.h * 0.02), 0, Math.PI * 2); g.fill();
    const rg = g.createLinearGradient(0, y, 0, y + o.h * 0.3);
    rg.addColorStop(0, `rgba(120,60,20,${0.45 * wear})`); rg.addColorStop(1, 'rgba(120,60,20,0)');
    g.fillStyle = rg; g.fillRect(x - 2, y, 4 + R() * 3, o.h * 0.3);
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
  switch (kind) {
    case 'diner': {
      // a counter with stools, pie case, booths along the window, a menu board
      sil(0, h * 0.56, w, h * 0.08, '#8a2a22'); sil(0, h * 0.5, w, h * 0.07, '#d8d0c0');
      for (let x = 14; x < w; x += 34) { sil(x, h * 0.64, 6, h * 0.16, '#3a3634'); g.fillStyle = '#b8282a'; g.beginPath(); g.ellipse(x + 3, h * 0.64, 12, 5, 0, 0, Math.PI * 2); g.fill(); }
      sil(w * 0.12, h * 0.18, w * 0.3, h * 0.2, '#2a2420'); g.fillStyle = '#f0e8d0'; g.font = `${h * 0.06}px PatrickHand, sans-serif`;
      g.fillText('SOUPE DU JOUR', w * 0.14, h * 0.25); g.fillText('POUTINE  9.50', w * 0.14, h * 0.32);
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
      g.fillStyle = 'rgba(255,90,60,0.8)'; g.font = `bold ${h * 0.1}px sans-serif`; g.fillText('BIÈRE', w * 0.6, h * 0.16);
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
      g.fillStyle = '#7a1a14'; g.font = `bold ${h * 0.08}px sans-serif`; g.fillText('À LOUER', w * 0.1, h * 0.18); g.fillText('FOR RENT', w * 0.1, h * 0.28);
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
    w: 512, h: 256, bg: '#3a2a1c', bg2: '#2a1e14', border: '#c9a24a', borderW: 8, seed: 11, wear: 0.5,
    lines: [
      { text: 'BOOG', size: 86, color: '#e8c060', shade: '#120a04', y: 84 },
      { text: 'le géant gentil de Grosnez', font: 'IMFell, serif', size: 30, color: '#e8dcc0', y: 150 },
      { text: 'The Gentle Giant · Est. 1967 · Mind your nose', font: 'IMFell, serif', size: 24, color: '#c8b898', y: 196 },
    ],
  });
}

export function paintWelcome(): HTMLCanvasElement {
  return paintSign({
    w: 1024, h: 512, bg: '#2f5a52', bg2: '#244640', border: '#f0e4c4', borderW: 12, seed: 21, wear: 0.6,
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
  g.fillStyle = '#f6f2ea'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.font = 'bold 62px AlfaSlab, sans-serif'; g.fillText('ARRÊT', 128, 100);
  g.font = 'bold 66px AlfaSlab, sans-serif'; g.fillText('STOP', 128, 162);
  const R = rng(5);
  for (let i = 0; i < 60; i++) { g.fillStyle = 'rgba(80,60,50,0.3)'; g.fillRect(R() * 256, R() * 256, 2, 2); }
  return c;
}

/**
 * a ghost sign painted on brick decades ago and repainted once: the Boogle Maps ad on the hardware's side wall
 * (transparent where the paint has gone and the brick shows through)
 */
export function paintMural(): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = 1024; c.height = 320;
  const g = c.getContext('2d')!;
  const R = rng(77);
  g.fillStyle = 'rgba(236,226,196,0.92)'; g.fillRect(0, 0, 1024, 320);
  g.fillStyle = 'rgba(58,106,96,0.95)'; g.fillRect(14, 14, 996, 292);
  g.fillStyle = 'rgba(236,226,196,0.95)'; g.fillRect(24, 24, 976, 272);
  // a big pointing hand, the sign painter's way of saying 'this way'
  g.save(); g.translate(150, 160); g.fillStyle = '#c98f2e'; g.strokeStyle = '#3a2414'; g.lineWidth = 6;
  g.beginPath(); g.moveTo(-110, -38); g.lineTo(40, -38); g.quadraticCurveTo(120, -40, 120, -10); g.quadraticCurveTo(120, 14, 40, 10);
  g.lineTo(40, 50); g.quadraticCurveTo(0, 74, -110, 50); g.closePath(); g.fill(); g.stroke();
  g.restore();
  g.fillStyle = '#3a2414'; g.textAlign = 'left'; g.textBaseline = 'middle';
  g.font = '600 112px Fredoka, sans-serif'; g.fillText('Boogle', 330, 110);
  const wB = g.measureText('B').width, wo = g.measureText('o').width;
  for (let i = 0; i < 2; i++) { g.fillStyle = 'rgba(236,226,196,1)'; g.beginPath(); g.ellipse(330 + wB + wo * (i + 0.5), 112, wo * 0.27, 17, 0, 0, Math.PI * 2); g.fill(); g.fillStyle = '#3a2414'; g.beginPath(); g.arc(330 + wB + wo * (i + 0.58), 116, 8, 0, Math.PI * 2); g.fill(); }
  g.fillStyle = '#3a6a60'; g.font = '600 64px Fredoka, sans-serif'; g.fillText('MAPS', 720, 112);
  g.fillStyle = '#b8302a'; g.font = '44px Pacifico, cursive'; g.fillText('On ne se perd jamais dans le bois', 330, 200);
  g.fillStyle = '#3a2414'; g.font = '30px IMFell, serif'; g.fillText('Nobody gets lost in the bush. Not with Boog.', 334, 262);
  // the weather took the paint: flakes down to the brick, streaks, a soft overall fade
  g.globalCompositeOperation = 'destination-out';
  for (let i = 0; i < 900; i++) {
    g.fillStyle = `rgba(0,0,0,${0.2 + R() * 0.8})`;
    g.beginPath(); g.ellipse(R() * 1024, R() * 320, 1 + R() * 10, 1 + R() * 4, R() * 3, 0, Math.PI * 2); g.fill();
  }
  for (let i = 0; i < 40; i++) { g.fillStyle = 'rgba(0,0,0,0.25)'; const x = R() * 1024; g.fillRect(x, 0, 2 + R() * 6, 320); }
  g.fillStyle = 'rgba(0,0,0,0.18)'; g.fillRect(0, 0, 1024, 320);
  g.globalCompositeOperation = 'source-over';
  return c;
}

export { BOOG };
