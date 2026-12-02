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

function layer(g: CanvasRenderingContext2D, img: HTMLImageElement, rgb: number[], alpha: number, op: GlobalCompositeOperation = 'source-over'): void {
  if (alpha <= 0.003) return;
  const s = scratch || (scratch = document.createElement('canvas'));
  if (s.width !== SIZE) { s.width = SIZE; s.height = SIZE; }
  const t = s.getContext('2d')!;
  t.globalCompositeOperation = 'source-over';
  t.clearRect(0, 0, SIZE, SIZE);
  t.drawImage(img, 0, 0, SIZE, SIZE);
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
export function skinTexture(d: HeadData, R: HeadRecipe): SkinTex {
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
    layer(g, ruddy, [196, 74, 62], 0.12 + R.ruddy * 0.42, 'multiply');
    layer(g, ruddy, [214, 120, 100], R.ruddy * 0.18);
    // hair on the scalp (under the hair cards it reads as density; on its own it is a crop)
    // a bare scalp is not face skin: warmer, mottled, a little darker (and it doesn't glow under a lamp)
    if (zone && bare) {
      layer(g, zone, [176, 126, 104], 0.62, 'multiply');
      layer(g, ruddy, [170, 96, 80], 0.08, 'multiply');
    }
    if (scalp && R.scalp) {
      const root = R.hairCol.map((v) => v * 0.78);
      layer(g, scalp, root, Math.min(1, R.scalpAmt * 0.95));
      if (R.scalpAmt > 1) layer(g, scalp, R.hairCol, R.scalpAmt - 1);
    }
    // stubble / the shadow of a shaved beard
    const bc = R.beardCol.map((v) => v * 0.7);
    layer(g, beard, bc, R.stubble * (R.beardLen > 0 ? 0.85 : 0.55));
    layer(g, must, bc, R.mustStubble * (R.must !== 'none' ? 0.8 : 0.55));
    const out = new THREE.CanvasTexture(cv);
    out.colorSpace = THREE.SRGBColorSpace;
    // realistic low-poly: crisp texels close up, mipmapped at range (subtle -> 512 px, strong -> 256, off -> 1024)
    return crunchTexture(out, 512) as THREE.Texture;
  }).catch((e) => { console.warn('[heads] skin', e); return null; });
  return { tex, ready };
}
