import { fillType } from '../ui/typeset'; // r13-fonts: pixel type (src/ui/typeset.ts)
import { FONT } from '../ui/type'; // r13-fonts
// The camera roll: photos taken with the phone, kept in game.photos and saved to localStorage (its own key, so the
// game's save file stays as it was). A photo is a small JPEG data URL plus where and when it was taken and whether
// a cryptid was in frame (those come out wrong: torn, smeared, the colours split, a face where there wasn't one).
export interface Photo {
  id: number;
  /** real time taken (ms) */
  at: number;
  day: number;
  hour: number;
  /** a place name for the caption */
  where: string;
  /** cryptid ids that were in frame */
  cryptids: string[];
  data: string;
  w: number;
  h: number;
}

const KEY = 'bushed.photos.v1';
const MAX = 36;

export function loadPhotos(): Photo[] {
  try {
    const s = localStorage.getItem(KEY);
    const a = s ? (JSON.parse(s) as Photo[]) : [];
    return Array.isArray(a) ? a.filter((p) => p && typeof p.data === 'string') : [];
  } catch { return []; }
}

export function savePhotos(list: Photo[]): void {
  // keep the newest; drop old ones until it fits the storage quota
  let keep = list.slice(-MAX);
  for (let tries = 0; tries < 8; tries++) {
    try { localStorage.setItem(KEY, JSON.stringify(keep)); return; } catch { keep = keep.slice(Math.ceil(keep.length / 4)); }
  }
}

function rng(seed: number): () => number {
  let s = (seed * 2654435761) >>> 0 || 1;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}

/**
 * the creepy glitch for a photo with a cryptid in it: horizontal tears that slide rows sideways, the red and blue
 * channels pulled apart, a smear dragged down from the subject, blocks of corrupted JPEG, scanlines, and in the
 * dark of the frame two faint dot eyes looking back
 */
export function glitchPhoto(c: HTMLCanvasElement, seed: number, focus: { x: number; y: number } | null): void {
  const g = c.getContext('2d')!;
  const W = c.width, H = c.height;
  const R = rng(seed);
  const src = g.getImageData(0, 0, W, H);
  const d = src.data;
  const out = g.createImageData(W, H);
  const o = out.data;
  // channel split: red left, blue right, more near the subject
  const fx = focus ? focus.x * W : W / 2, fy = focus ? focus.y * H : H / 2;
  for (let y = 0; y < H; y++) {
    // tears: a band of rows shifted
    const band = Math.sin(y * 0.031 + seed) > 0.93 || (R() < 0.01) ? Math.round((R() - 0.5) * W * 0.12) : 0;
    for (let x = 0; x < W; x++) {
      const near = Math.max(0, 1 - Math.hypot(x - fx, y - fy) / (W * 0.45));
      const s = Math.round(3 + near * 9);
      const i = (y * W + x) * 4;
      const xr = Math.min(W - 1, Math.max(0, x + band - s)), xb = Math.min(W - 1, Math.max(0, x + band + s)), xg = Math.min(W - 1, Math.max(0, x + band));
      o[i] = d[(y * W + xr) * 4];
      o[i + 1] = d[(y * W + xg) * 4 + 1];
      o[i + 2] = d[(y * W + xb) * 4 + 2];
      o[i + 3] = 255;
      // scanlines and a sick green-grey cast
      const sl = y % 3 === 0 ? 0.82 : 1;
      o[i] *= sl * 0.92; o[i + 1] *= sl * 1.02; o[i + 2] *= sl * 0.9;
    }
  }
  g.putImageData(out, 0, 0);
  // a smear dragged down from the subject
  for (let k = 0; k < 24; k++) {
    const sx = fx + (R() - 0.5) * W * 0.25, sy = fy + (R() - 0.5) * H * 0.1, w = 4 + R() * 18;
    g.globalAlpha = 0.25;
    g.drawImage(c, sx, sy, w, 6, sx + (R() - 0.5) * 6, sy, w, H * (0.15 + R() * 0.35));
  }
  g.globalAlpha = 1;
  // corrupted blocks
  for (let k = 0; k < 10; k++) {
    const bw = 16 * (1 + Math.floor(R() * 4)), bh = 8 * (1 + Math.floor(R() * 3));
    const bx = Math.floor(R() * W / 8) * 8, by = Math.floor(R() * H / 8) * 8;
    g.drawImage(c, bx + (R() - 0.5) * 60, by, bw, bh, bx, by, bw, bh);
    if (R() < 0.4) { g.fillStyle = `rgba(${R() < 0.5 ? 255 : 0},${R() < 0.5 ? 255 : 80},${R() < 0.5 ? 255 : 120},0.25)`; g.fillRect(bx, by, bw, bh); }
  }
  // the eyes in the dark: find a dark patch and put two dots in it
  let best = -1, bx = W * 0.7, by = H * 0.3;
  const px = g.getImageData(0, 0, W, H).data;
  for (let k = 0; k < 60; k++) {
    const x = Math.floor(W * (0.1 + R() * 0.8)), y = Math.floor(H * (0.15 + R() * 0.6));
    const i = (y * W + x) * 4, dark = 765 - (px[i] + px[i + 1] + px[i + 2]);
    if (dark > best) { best = dark; bx = x; by = y; }
  }
  const er = Math.max(1.2, W / 260);
  g.fillStyle = 'rgba(235,230,200,0.55)';
  g.beginPath(); g.arc(bx - er * 3, by, er, 0, Math.PI * 2); g.arc(bx + er * 3, by, er, 0, Math.PI * 2); g.fill();
  // a timestamp that's wrong
  g.font = `700 ${Math.round(H * 0.03)}px ${FONT.type}`; // r13-fonts: the date stamp, typewriter pixels
  g.fillStyle = 'rgba(255,120,60,0.85)';
  fillType(g, '03:12  ??/??/????', W * 0.05, H * 0.95);
}
