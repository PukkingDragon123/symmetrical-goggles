// r7-faces: one person's head texture, stacked on a canvas from the shared photo layers: a MakeHuman skin photo
// (sex x age x tone, scalp already clean), toned to the person's skin, ruddy cheeks and nose, the hair on the scalp
// in their hair colour (full / receding / thinning), beard and moustache stubble. Runs once per person (a few
// canvas draws, no per-pixel loops); the texture shows a flat skin colour until the photos have decoded.
import * as THREE from 'three';
import { headImage, type HeadData } from './data';
import type { HeadRecipe } from './params';
import { crunchTexture } from '../../gfx/crunch';

const SIZE = 1024;
let scratch: HTMLCanvasElement | null = null;
/** mean sRGB colour of each skin photo's cheeks (for toning), measured once */
const means = new Map<string, [number, number, number]>();

function layer(g: CanvasRenderingContext2D, img: HTMLImageElement, rgb: number[], alpha: number, op: GlobalCompositeOperation = 'source-over',
  soft = 0, mask: HTMLCanvasElement | null = null): void {
  if (alpha <= 0.003) return;
  const s = scratch || (scratch = document.createElement('canvas'));
  if (s.width !== SIZE) { s.width = SIZE; s.height = SIZE; }
  const t = s.getContext('2d')!;
  t.globalCompositeOperation = 'source-over';
  t.clearRect(0, 0, SIZE, SIZE);
  // r8-humans: soft (px of blur) melts a grainy mask into a shadow; mask keeps the layer inside a zone
  if (soft > 0) t.filter = `blur(${soft}px)`;
  t.drawImage(img, 0, 0, SIZE, SIZE);
  t.filter = 'none';
  if (mask) { t.globalCompositeOperation = 'destination-in'; t.filter = 'blur(10px)'; t.drawImage(mask, 0, 0); t.filter = 'none'; }
  t.globalCompositeOperation = 'source-in';
  t.fillStyle = `rgb(${rgb[0] | 0},${rgb[1] | 0},${rgb[2] | 0})`;
  t.fillRect(0, 0, SIZE, SIZE);
  g.globalAlpha = Math.min(1, alpha);
  g.globalCompositeOperation = op;
  g.drawImage(s, 0, 0);
  g.globalAlpha = 1;
  g.globalCompositeOperation = 'source-over';
}

function meanOf(key: string, img: HTMLImageElement, d: HeadData): [number, number, number] {
  let m = means.get(key);
  if (m) return m;
  const c = document.createElement('canvas'); c.width = 64; c.height = 64;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.drawImage(img, 0, 0, 64, 64);
  const px = g.getImageData(0, 0, 64, 64).data;
  // the cheeks: the middle of the main island's face (left half of the texture, around its centre)
  const main = d.man.islands.dst.main;
  const cx = Math.round((main[0] + main[2]) / 2 * 64 + 4), cy = 32;
  let r = 0, gg = 0, b = 0, n = 0;
  for (const [dx, dy] of [[-2, -9], [-2, 9], [2, -8], [2, 8], [0, -10], [0, 10]]) {
    const i = ((cy + dy) * 64 + (cx + dx)) * 4;
    r += px[i]; gg += px[i + 1]; b += px[i + 2]; n++;
  }
  m = [r / n, gg / n, b / n];
  means.set(key, m);
  return m;
}

/** the multiply the head's skin photo got (so the body's bare skin, the same photo, matches); null until measured */
export function skinTone(R: HeadRecipe): THREE.Color | null {
  const m = means.get(R.skin);
  if (!m) return null;
  const s = R.skinRGB;
  const lum = (c: number[]) => 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2];
  const kl = Math.max(0.6, Math.min(1.25, lum(s) / Math.max(1, lum(m))));
  const k = [0, 1, 2].map((i) => Math.max(0.94, Math.min(1.06, (s[i] / Math.max(1, m[i])) / kl)));
  const f = kl < 1 ? 1 - (1 - kl) * 0.7 : 1 + (kl - 1) * 0.35;
  return new THREE.Color(k[0] * f, k[1] * f, k[2] * f);
}

export interface SkinTex { tex: THREE.CanvasTexture; ready: Promise<THREE.Texture | null> }

/**
 * The person's head texture: a flat skin-coloured placeholder now; `ready` resolves with the composite (a new texture:
 * a texture's GPU storage keeps its first size, so the placeholder is swapped out rather than resized).
 */
/**
 * r8-humans: where stubble grows, from the fitted head (rows): the jaw and chin up to just over the mouth line, and the
 * upper lip under the nose. Painted into UV space per triangle (alpha = the zone), blurred where it is used. The
 * beard masks alone also reached the nose and the cheekbones.
 */
function stubbleZone(d: HeadData, rows: Float32Array): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = SIZE; c.height = SIZE;
  const g = c.getContext('2d')!;
  const ND = d.man.counts.head;
  const L = (n: string) => { const r = d.lm[n] * 3; return [rows[r], rows[r + 1], rows[r + 2]]; };
  const mo = L('mouth'), no = L('noseTip');
  const ss = (a: number, b: number, x: number) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const lipTop = mo[1] + (no[1] - mo[1]) * 0.62;
  const w = new Float32Array(ND);
  for (let i = 0; i < ND; i++) {
    const x = rows[i * 3], y = rows[i * 3 + 1], z = rows[i * 3 + 2];
    const jaw = 1 - ss(mo[1] - 0.006, mo[1] + 0.014, y);
    const lip = (1 - ss(lipTop - 0.006, lipTop, y)) * (1 - ss(0.02, 0.03, Math.abs(x))) * ss(mo[2] - 0.026, mo[2] - 0.014, z);
    w[i] = Math.max(jaw, lip);
  }
  const vmap = d.arr('head:vmap') as Uint16Array, huv = d.arr('head:uv') as Float32Array, hidx = d.arr('head:index') as Uint16Array;
  const wv = (i: number) => (vmap[i] < ND ? w[vmap[i]] : 0);
  for (let t = 0; t < hidx.length; t += 3) {
    const a = hidx[t], b = hidx[t + 1], cc = hidx[t + 2];
    const k = (wv(a) + wv(b) + wv(cc)) / 3;
    if (k < 0.02) continue;
    g.fillStyle = `rgba(255,255,255,${k.toFixed(3)})`;
    g.beginPath();
    g.moveTo(huv[a * 2] * SIZE, huv[a * 2 + 1] * SIZE); g.lineTo(huv[b * 2] * SIZE, huv[b * 2 + 1] * SIZE); g.lineTo(huv[cc * 2] * SIZE, huv[cc * 2 + 1] * SIZE);
    g.closePath(); g.fill();
  }
  return c;
}

export function skinTexture(d: HeadData, R: HeadRecipe, rows: Float32Array | null = null): SkinTex {
  const c = document.createElement('canvas');
  c.width = 4; c.height = 4;
  const g0 = c.getContext('2d')!;
  g0.fillStyle = `rgb(${R.skinRGB.map((v) => v | 0).join(',')})`; g0.fillRect(0, 0, 4, 4);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const files = ['skin_' + R.skin + '.jpg', 'hl_ruddy.png', 'hl_beard.png', 'hl_must.png'];
  if (R.scalp) files.push('hl_' + R.scalp + '.png');
  const bare = R.scalp === 'reced' || R.scalp === 'thin';
  if (bare) files.push('hl_scalp.png');
  const ready = Promise.all(files.map(headImage)).then((ims) => {
    const [skin, ruddy, beard, must, scalp, zone] = ims;
    const cv = document.createElement('canvas');
    cv.width = SIZE; cv.height = SIZE;
    const g = cv.getContext('2d')!;
    g.drawImage(skin, 0, 0, SIZE, SIZE);
    // r8-humans: even skin: half of a softened copy over the photo evens out its pores and blotches, keeps the features
    g.globalAlpha = 0.5; g.filter = 'blur(2.5px)'; g.drawImage(skin, 0, 0, SIZE, SIZE); g.filter = 'none'; g.globalAlpha = 1;
    // tone a little toward the person's skin (the body is painted in it): the photo keeps most of its own colour
    const m = meanOf(R.skin, skin, d), s = R.skinRGB;
    const lum = (c: number[]) => 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2];
    const kl = Math.max(0.6, Math.min(1.25, lum(s) / Math.max(1, lum(m))));
    const k = [0, 1, 2].map((i) => Math.max(0.94, Math.min(1.06, (s[i] / Math.max(1, m[i])) / kl)));
    const f = (v: number) => Math.round(Math.max(0, Math.min(1, v)) * 255);
    if (kl < 1) { g.globalCompositeOperation = 'multiply'; g.fillStyle = `rgb(${k.map((v) => f(v * (1 - (1 - kl) * 0.7))).join(',')})`; g.fillRect(0, 0, SIZE, SIZE); }
    else {
      g.globalCompositeOperation = 'multiply'; g.fillStyle = `rgb(${k.map((v) => f(v)).join(',')})`; g.fillRect(0, 0, SIZE, SIZE);
      const up = (kl - 1) * 0.45;
      if (up > 0.01) { g.globalCompositeOperation = 'screen'; g.fillStyle = `rgb(${f(up)},${f(up * 0.92)},${f(up * 0.86)})`; g.fillRect(0, 0, SIZE, SIZE); }
    }
    g.globalCompositeOperation = 'source-over';
    // the teeth and tongue patches stay as photographed
    const D = d.man.islands.dst;
    for (const k2 of ['teeth', 'tongue']) {
      const r = D[k2]; const x = Math.floor(r[0] * SIZE) - 2, y = Math.floor(r[1] * SIZE) - 2, w = Math.ceil((r[2] - r[0]) * SIZE) + 4, h = Math.ceil((r[3] - r[1]) * SIZE) + 4;
      g.drawImage(skin, x * skin.width / SIZE, y * skin.height / SIZE, w * skin.width / SIZE, h * skin.height / SIZE, x, y, w, h);
    }
    // weathered red: cheeks, nose, ears
    // (r8-humans: a soft flush, not dark red blotches)
    layer(g, ruddy, [212, 122, 106], 0.1 + R.ruddy * 0.28, 'multiply', 4);
    layer(g, ruddy, [222, 130, 110], 0.06 + R.ruddy * 0.14, 'source-over', 4);
    // hair on the scalp (under the hair cards it reads as density; on its own it is a crop)
    // a bare scalp is not face skin: warmer, mottled, a little darker (and it doesn't glow under a lamp)
    if (zone && bare) {
      layer(g, zone, [176, 126, 104], 0.5, 'multiply', 3);
      layer(g, ruddy, [170, 96, 80], 0.06, 'multiply', 4);
    }
    if (scalp && R.scalp) {
      const root = R.hairCol.map((v) => v * 0.78);
      layer(g, scalp, root, Math.min(1, R.scalpAmt * 0.95));
      if (R.scalpAmt > 1) layer(g, scalp, R.hairCol, R.scalpAmt - 1);
    }
    // stubble / the shadow of a shaved beard
    const bc = R.beardCol.map((v) => v * 0.7);
    // (r8-humans: only on the jaw, chin and upper lip, soft edged, a shadow rather than grain)
    const sz = rows ? stubbleZone(d, rows) : null;
    layer(g, beard, bc, R.stubble * (R.beardLen > 0 ? 0.8 : 0.5), 'source-over', 1.2, sz);
    layer(g, must, bc, R.mustStubble * (R.must !== 'none' ? 0.75 : 0.5), 'source-over', 1.2, sz);
    const out = new THREE.CanvasTexture(cv);
    out.colorSpace = THREE.SRGBColorSpace;
    // realistic low-poly: crisp texels close up, mipmapped at range (subtle -> 512 px, strong -> 256, off -> 1024)
    return crunchTexture(out, 512) as THREE.Texture;
  }).catch((e) => { console.warn('[heads] skin', e); return null; });
  return { tex, ready };
}
