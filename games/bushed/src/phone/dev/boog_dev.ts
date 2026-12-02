// dev page: every chibi frame of Boog, plus the icon and word mark (for the contact sheet)
import { paintBoog, paintBoogleIcon, paintBoogleWordmark, type BoogPose } from '../boog';
const c = document.getElementById('c') as HTMLCanvasElement;
const poses: [BoogPose, number, number, number][] = [['idle', 0, 0, 0], ['idle', 0, 1, 0], ['talk', 0.5, 0, 0], ['talk', 1, 0, 1], ['point', 0.3, 0, 0], ['cheer', 1, 0, 0], ['cheer', 1, 0, 1], ['wipe', 0, 0, 0], ['wipe', 0, 0, 1]];
const S = 256;
c.width = S * 5; c.height = S * 2 + 10;
const g = c.getContext('2d')!;
document.fonts.load('700 40px "Patrick Hand"').finally(() => {
  g.fillStyle = '#e9dcbc'; g.fillRect(0, 0, c.width, c.height);
  poses.forEach(([p, m, b, ph], i) => { g.save(); g.translate((i % 5) * S, Math.floor(i / 5) * S); paintBoog(g, { pose: p, mouth: m, blink: b, phase: ph }, S); g.restore(); });
  paintBoogleIcon(g, 4 * S + 30, S + 20, 120);
  paintBoogleWordmark(g, 4 * S + 20, S + 200, 52);
  (window as any).__done = true;
});
