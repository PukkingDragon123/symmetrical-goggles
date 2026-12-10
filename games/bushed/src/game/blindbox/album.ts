// r12-toys2: the collector's album, shared by both BUSHED BOBBLERS series (the owner: "have a collection for the
// cryptids too"). Reading a series' checklist card holds up one page: the progress (owned of total, a bar), every
// figure in its slot (owned: its portrait from the series' album sheet, with ×n for doubles; missing: its dark
// silhouette, the secret only a "?"), the spare count and the complete-set prize.
// Album sheets: public/assets/textures/toys/album_<series>.png, one row of cells (CELL px each) in series order, rendered
// from the figures (tools/blender/toys/critters/album_sheet.py).
import type { Block } from '../../ui/paper';
import { fillType, measureType } from '../../ui/typeset'; // r13-fonts: pixel type
import { FONT } from '../../ui/type'; // r13-fonts
import type { Rarity } from './series';

export interface AlbumEntry { id: string; name: string; rarity: Rarity; weight: number }
export interface AlbumSpec {
  title: string;
  /** under the title: series, place, price */
  sub: string;
  entries: AlbumEntry[];
  have: Record<string, number>;
  /** the album sheet (one row of portraits) */
  sheet: string;
  /** the complete-set prize: what it is, and whether it has been paid */
  prize: { text: string; paid: boolean };
  foot?: string;
}

export const CELL: [number, number] = [160, 200];
const RAR: Record<Rarity, [string, string]> = { // [dot, word] muted print inks
  common: ['#6f7d4e', 'Common'], uncommon: ['#4f6a80', 'Uncommon'], rare: ['#a8743a', 'Rare'], secret: ['#2f3a2c', 'Secret'],
};
const INK = '#23262f';

const sheets = new Map<string, HTMLImageElement>();
/** start loading a series' album sheet (call when the series' stand is built, so the page has it when read) */
export function preloadAlbum(src: string): void {
  if (sheets.has(src) || typeof Image === 'undefined') return;
  const im = new Image();
  im.src = src;
  sheets.set(src, im);
}
function sheet(src: string): HTMLImageElement | null {
  preloadAlbum(src);
  const im = sheets.get(src);
  return im && im.complete && im.naturalWidth ? im : null;
}

const sils = new Map<string, HTMLCanvasElement>();
/** a figure's portrait or its silhouette (cached) */
function portrait(src: string, i: number, dark: boolean): HTMLCanvasElement | null {
  const key = `${src}#${i}#${dark ? 1 : 0}`;
  const hit = sils.get(key);
  if (hit) return hit;
  const im = sheet(src);
  if (!im) return null;
  const c = document.createElement('canvas');
  c.width = CELL[0]; c.height = CELL[1];
  const g = c.getContext('2d')!;
  g.drawImage(im, i * CELL[0], 0, CELL[0], CELL[1], 0, 0, CELL[0], CELL[1]);
  if (dark) { g.globalCompositeOperation = 'source-in'; g.fillStyle = 'rgba(46,44,52,0.82)'; g.fillRect(0, 0, c.width, c.height); }
  sils.set(key, c);
  return c;
}

export function albumCounts(entries: AlbumEntry[], have: Record<string, number>): { owned: number; spares: number; total: number } {
  let owned = 0, spares = 0;
  for (const e of entries) { const n = have[e.id] ?? 0; if (n > 0) { owned++; spares += n - 1; } }
  return { owned, spares, total: entries.length };
}

/** the album page as paper blocks (game.readPaper) */
export function albumBlocks(s: AlbumSpec): Block[] {
  const { owned, spares, total } = albumCounts(s.entries, s.have);
  const done = owned === total;
  const cols = 5, rows = Math.ceil(total / cols);
  const tot = s.entries.reduce((a, e) => a + e.weight, 0);
  const ui = (w: number, px: number) => `${w} ${px}px ${FONT.ui}`; // r13-fonts
  const type = (w: number, px: number) => `${w} ${px}px ${FONT.type}`; // r13-fonts
  const bar = (g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number) => {
    g.save();
    g.strokeStyle = 'rgba(35,38,47,0.55)'; g.lineWidth = 1;
    g.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
    g.fillStyle = done ? '#a8743a' : '#6f7d4e';
    g.fillRect(x + 2, y + 2, Math.max(0, (w - 4) * owned / total), h - 4);
    for (let k = 1; k < total; k++) { g.fillStyle = 'rgba(35,38,47,0.25)'; g.fillRect(x + 2 + (w - 4) * k / total, y + 2, 1, h - 4); }
    g.restore();
  };
  const grid = (g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number) => {
    const cw = w / cols, ch = h / rows;
    g.save();
    s.entries.forEach((e, i) => {
      const n = s.have[e.id] ?? 0;
      const cx = x + (i % cols) * cw, cy = y + Math.floor(i / cols) * ch;
      // the slot: a pencilled frame, a little paper shadow when it is filled
      g.fillStyle = n ? 'rgba(255,250,236,0.55)' : 'rgba(35,38,47,0.05)';
      g.fillRect(cx + 2, cy + 2, cw - 4, ch - 4);
      g.strokeStyle = n ? 'rgba(35,38,47,0.45)' : 'rgba(35,38,47,0.25)';
      g.setLineDash(n ? [] : [3, 3]);
      g.strokeRect(cx + 2.5, cy + 2.5, cw - 5, ch - 5);
      g.setLineDash([]);
      const iw = cw - 8, ih = ch - 30;
      const secretHidden = e.rarity === 'secret' && !n;
      const pic = portrait(s.sheet, i, !n);
      if (pic && !secretHidden) {
        const k = Math.min(iw / CELL[0], ih / CELL[1]);
        g.drawImage(pic, cx + (cw - CELL[0] * k) / 2, cy + 5 + (ih - CELL[1] * k) / 2, CELL[0] * k, CELL[1] * k);
      }
      if (secretHidden || (!n && !pic)) {
        g.fillStyle = 'rgba(46,44,52,0.55)';
        g.font = ui(700, 26); g.textAlign = 'center'; g.textBaseline = 'middle';
        fillType(g, '?', cx + cw / 2, cy + 5 + ih / 2); // r13-fonts
      }
      // the number, the rarity dot, the name, doubles
      g.textBaseline = 'alphabetic';
      g.textAlign = 'left'; g.fillStyle = INK; g.font = type(700, 8.5);
      fillType(g, String(i + 1).padStart(2, '0'), cx + 5, cy + 12); // r13-fonts
      g.fillStyle = RAR[e.rarity][0];
      g.beginPath(); g.arc(cx + cw - 8, cy + 9, 3, 0, Math.PI * 2); g.fill();
      g.textAlign = 'center'; g.fillStyle = n ? INK : 'rgba(35,38,47,0.5)';
      let label = n ? e.name : secretHidden ? '? ? ?' : e.name;
      g.font = ui(600, 8.6);
      while (measureType(g, label) > cw - 6 && label.length > 3) label = label.slice(0, -2) + '…'; // r13-fonts
      fillType(g, label, cx + cw / 2, cy + ch - 15); // r13-fonts
      g.fillStyle = 'rgba(35,38,47,0.6)';
      // r12-toys2: fit the card ('Uncommon · 1 in 10' ran into its neighbour): smaller, then the odds alone (the dot keeps the rarity)
      const odds = `1 in ${Math.round(tot / e.weight)}`;
      let cap = `${RAR[e.rarity][1]} · ${odds}`;
      g.font = ui(500, 7.2);
      if (measureType(g, cap) > cw - 4) g.font = ui(500, 6.3); // r13-fonts
      if (measureType(g, cap) > cw - 4) { cap = odds; g.font = ui(500, 7.2); } // r13-fonts
      fillType(g, cap, cx + cw / 2, cy + ch - 6); // r13-fonts
      if (n > 1) {
        g.fillStyle = '#7a3e2a'; g.font = ui(700, 9); g.textAlign = 'right';
        fillType(g, `×${n}`, cx + cw - 5, cy + ih + 2); // r13-fonts
      }
    });
    if (done) { // a rubber stamp across the page
      g.translate(x + w * 0.5, y + h * 0.5); g.rotate(-0.18);
      g.strokeStyle = 'rgba(150,62,44,0.72)'; g.lineWidth = 3; g.fillStyle = 'rgba(150,62,44,0.72)';
      g.font = ui(800, 22); g.textAlign = 'center'; g.textBaseline = 'middle';
      const tw = measureType(g, 'COMPLETE SET') + 24; // r13-fonts
      g.strokeRect(-tw / 2, -18, tw, 36); fillType(g, 'COMPLETE SET', 0, 1); // r13-fonts
    }
    g.restore();
  };
  const blocks: Block[] = [
    { t: 'h', text: s.title, hand: 'type' },
    { t: 'small', text: s.sub, hand: 'type' },
    { t: 'small', text: `You have ${owned} of ${total}${spares ? ` · ${spares} spare${spares === 1 ? '' : 's'} (doubles)` : ''}`, hand: 'type' },
    { t: 'sketch', h: 9, draw: bar },
    { t: 'sketch', h: rows * 118, draw: grid },
    { t: 'small', text: done ? `Set complete: ${s.prize.text}${s.prize.paid ? ' Paid.' : ''}` : `Complete the set: ${s.prize.text}` /* r12-lead: full sentence when done */, hand: 'type' },
  ];
  if (s.foot) blocks.push({ t: 'small', text: s.foot, hand: 'type' });
  return blocks;
}
