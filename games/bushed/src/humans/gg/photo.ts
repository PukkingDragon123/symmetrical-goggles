// r9-humans: photo-sourced detail for the Gacha Garage painters (ART DIRECTION v4: photo textures, pixelated). The
// Poly Haven fabric scans (CC0, public/assets/humans/cloth_*.jpg) and a MakeHuman skin photo (CC0, body_*.jpg) are
// boiled down to small luminance tiles, one photo pixel per atlas texel at the body density, so the weave, slubs,
// wear and mottling of a real photo come through as clean pixel-art clusters instead of hashed noise. Painters ask
// photoK(kind, ...) for a brightness factor at a rest-pose surface point; before the photos are in it returns 1.
import { DENS } from './mesh';

const TILE = 48; // photo pixels per tile side (one per texel at the body density)
const SRC: Record<string, [string, number, number, number, number, number]> = {
  // kind: [file, crop x0, y0, x1, y1 (0..1 of the photo), contrast]
  knit: ['cloth_knit.jpg', 0, 0, 1, 1, 0.9],
  wool: ['cloth_wool.jpg', 0, 0, 1, 1, 0.9],
  denim: ['cloth_denim.jpg', 0, 0, 1, 1, 1.0],
  nylon: ['cloth_poplin.jpg', 0, 0, 1, 1, 0.5],
  leather: ['cloth_leather.jpg', 0, 0, 1, 1, 0.9],
  canvas: ['cloth_canvas.jpg', 0, 0, 1, 1, 1.0],
  cotton: ['cloth_poplin.jpg', 0, 0, 1, 1, 0.75],
  linen: ['cloth_linen.jpg', 0, 0, 1, 1, 0.8],
  hide: ['cloth_hide.jpg', 0, 0, 1, 1, 0.9],
  skin: ['body_middle_m_light.jpg', 0.12, 0.31, 0.3, 0.47, 2.2],
};
const tiles = new Map<string, Float32Array>();
let ready = false;

async function tileOf(file: string, x0: number, y0: number, x1: number, y1: number, contrast: number): Promise<Float32Array> {
  const r = await fetch('assets/humans/' + file);
  if (!r.ok) throw new Error(file + ' ' + r.status);
  const bmp = await createImageBitmap(await r.blob());
  const cv = document.createElement('canvas');
  cv.width = cv.height = TILE;
  const g = cv.getContext('2d', { willReadFrequently: true })!;
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
  g.drawImage(bmp, x0 * bmp.width, y0 * bmp.height, (x1 - x0) * bmp.width, (y1 - y0) * bmp.height, 0, 0, TILE, TILE);
  bmp.close?.();
  const d = g.getImageData(0, 0, TILE, TILE).data, out = new Float32Array(TILE * TILE);
  let m = 0;
  for (let i = 0; i < out.length; i++) { out[i] = 0.2126 * d[i * 4] + 0.7152 * d[i * 4 + 1] + 0.0722 * d[i * 4 + 2]; m += out[i]; }
  m /= out.length;
  // a brightness factor round 1: the photo's local contrast (its broad gradient removed), clamped so it never blotches
  const blur = new Float32Array(out.length), R = 6;
  for (let y = 0; y < TILE; y++) for (let x = 0; x < TILE; x++) {
    let s = 0, n = 0;
    for (let dy = -R; dy <= R; dy += 2) for (let dx = -R; dx <= R; dx += 2) { s += out[((y + dy + TILE) % TILE) * TILE + ((x + dx + TILE) % TILE)]; n++; }
    blur[y * TILE + x] = s / n;
  }
  for (let i = 0; i < out.length; i++) {
    const k = 1 + ((out[i] - blur[i]) / (m || 1)) * contrast + ((blur[i] - m) / (m || 1)) * contrast * 0.35;
    out[i] = k < 0.8 ? 0.8 : k > 1.18 ? 1.18 : k;
  }
  return out;
}

/** resolves once the photo tiles are in (never rejects: a failed photo leaves that kind plain) */
export const photosReady: Promise<void> = typeof document === 'undefined' ? Promise.resolve() : Promise.all(
  Object.entries(SRC).map(async ([k, [f, x0, y0, x1, y1, c]]) => { try { tiles.set(k, await tileOf(f, x0, y0, x1, y1, c)); } catch (e) { console.warn('[humans] photo detail', k, e); } }),
).then(() => { ready = true; });
export function photosLoaded(): boolean { return ready; }

/**
 * Brightness factor from the photo of `kind` at rest-pose point (x, y, z) on a surface facing (nx, nz): planar on the
 * axis the surface faces, one photo pixel per body texel. amt scales the effect (0 = none).
 */
export function photoK(kind: string, x: number, y: number, z: number, nx: number, nz: number, amt = 1): number {
  const t = tiles.get(kind);
  if (!t) return 1;
  const sc = DENS.body; // texels per metre
  const u = Math.abs(nz) >= Math.abs(nx) ? x : z;
  let i = Math.floor(u * sc + (kind.length * 7)) % TILE, j = Math.floor(-y * sc) % TILE;
  if (i < 0) i += TILE;
  if (j < 0) j += TILE;
  const k = t[j * TILE + i];
  return 1 + (k - 1) * amt;
}
