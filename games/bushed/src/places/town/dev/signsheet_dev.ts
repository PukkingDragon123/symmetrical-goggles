// r10-posters: dev page: Grosnez's painted signs as the town paints them (src/places/town/signs.ts) on one sheet, at
// their canvas resolution, plus the hardware's ghost sign over a brick colour. Open /src/places/town/dev/signsheet.html
import * as S from '../signs';
import { paintPaper, loadFonts } from '../../../ui/paper';
import { initialContracts, contractPaper } from '../../../game/contracts';
import { FONT } from '../../../ui/type'; // r13-fonts: the pixel font tokens
const { paintSign, paintWelcome, paintPlaque, loadTownFonts } = S;
const root = document.getElementById('s')!;
const add = (c: HTMLCanvasElement, w: number) => { c.style.width = `${w}px`; root.appendChild(c); };
(async () => {
  await loadTownFonts();
  const shop = (o: Parameters<typeof paintSign>[0], w: number) => add(paintSign({ ...o, res: 1.6 }), w);
  shop({ bg: '#f4ecd8', bg2: '#e6dcc4', border: '#b8302a', w: Math.round(9.5 * 120), h: Math.round(1.1 * 120), seed: 3, lines: [{ text: 'Chez Ginette', font: FONT.hand, size: 74, color: '#b8302a', shade: '#5a1a14', y: 62, x: 380 }, { text: 'DINER', size: 66, color: '#2a3a3a', y: 66, x: 900, spacing: 6 }] }, 1140); // r13-fonts
  shop({ bg: '#2e4a3a', bg2: '#243a2e', border: '#e8d8a8', w: Math.round(10.5 * 120), h: 120, seed: 5, lines: [{ text: 'QUINCAILLERIE GROSNEZ', size: 58, color: '#f0e0b0', shade: '#101a14', y: 46, spacing: 3 }, { text: 'HARDWARE · FEED · FISHING · LICENCES', font: FONT.ui, size: 30, color: '#e8d8a8', y: 96 }] }, 1260); // r13-fonts
  shop({ bg: '#a82a22', w: Math.round(7.4 * 120), h: 96, seed: 9, grain: false, lines: [{ text: 'DÉPANNEUR · GAZ BAR', size: 46, color: '#f6efe0', y: 48, spacing: 3 }] }, 888);
  add(paintWelcome(), 760);
  add(paintPlaque(), 512);
  add(paintSign({ w: 300, h: 220, bg: '#f4f2ec', bg2: '#dedad0', seed: 51, wear: 0.4, grain: false, lines: [{ text: 'GLACE', size: 70, color: '#2a5a8a', shade: '#a8c8e0', y: 80 }, { text: 'ICE · 2.99', font: FONT.sign, size: 40, color: '#2a5a8a', y: 160 }] }), 300); // r13-fonts
  // the ghost sign: the old painter if this tree still has it, else the baked image
  const m = document.createElement('canvas'); m.width = 2080; m.height = 650;
  const g = m.getContext('2d')!;
  g.fillStyle = '#8a4430'; g.fillRect(0, 0, m.width, m.height);
  const old = (S as unknown as { paintMural?: () => HTMLCanvasElement }).paintMural;
  if (old) g.drawImage(old(), 0, 0, m.width, m.height);
  else await new Promise<void>((res) => { const im = new Image(); im.onload = () => { g.drawImage(im, 0, 0, m.width, m.height); res(); }; im.onerror = () => res(); im.src = 'assets/textures/town/mural_laurentides.webp'; });
  add(m, 1300);
  // the job board's contract notes (src/game/storeplay.ts), as pinned (real paper where the tree has it)
  await loadFonts();
  for (const c of initialContracts().filter((k) => k.state === 'posted').slice(0, 4)) {
    const cv = paintPaper(contractPaper(c), { style: c.hand === 'type' ? 'notice' : 'notebook', seed: c.paperSeed, w: 256, h: 340, real: true } as Parameters<typeof paintPaper>[1]);
    cv.style.imageRendering = cv.dataset.smooth === '1' ? 'auto' : 'pixelated';
    add(cv, 300);
  }
  (window as unknown as { __done: boolean }).__done = true;
})();
