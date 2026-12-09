// Boog, the Boogle Maps mascot, as a chibi for the app: a big round yellow head, tiny black dot eyes set close over a
// big bulbous nose (a green booger always on its way out), a gap-toothed grin, small round ears, a three-hair tuft,
// teal work overalls with one brass button. An original character: no trumpet ears, no tunic or vest, no pin.
//
// Painted procedurally into a canvas, the way a hand-painted sprite is made: flat shapes first, then form shading
// (gradients lit from the upper left, warm rim, cool bounce), then brush strokes following the form, a dark warm ink
// line of varying weight, and a paper grain. Frames are cached per (pose, mouth, blink, phase).
//
//   paintBoog(ctx, { pose: 'point', mouth: 0.6 }, 256)      // into any 2D context (256 px box)
//   boogSprite({ pose: 'talk', mouth: 2 })                  // a cached 256 px canvas
//
// Poses: idle (arms down, a little bob), talk (one hand up), point (arm out to the right, index finger), cheer (both
// arms up), wipe (the back of the hand under the nose, the booger smeared along it).
import { pixelText, pixelWidth } from '../ui/pixfont'; // r11-fonts

export type BoogPose = 'idle' | 'talk' | 'point' | 'cheer' | 'wipe';
export interface BoogFrame {
  pose: BoogPose;
  /** 0 closed grin .. 1 wide open (talking) */
  mouth?: number;
  /** 0 open .. 1 shut */
  blink?: number;
  /** 0 | 1: the second drawing of a pose (cheer: arms higher; wipe: hand across) */
  phase?: number;
  /** -1..1: the dot eyes slide left / right */
  look?: number;
  /** the faint wrongness: eyes a little too far apart, the grin a little too wide */
  wrong?: number;
}

// the palette (Boogle's own: mustard, ochre, booger green, cream, teal, warm brown; never Google's four)
export const BOOG = {
  skin: '#e7b443', skinLit: '#f8d77a', skinShade: '#b9802c', skinDeep: '#8f5a20',
  nose: '#ec9a52', noseLit: '#ffc489', noseShade: '#b86a2f',
  booger: '#a3bd36', boogerLit: '#dcef7a', boogerDeep: '#5f7a14',
  ink: '#3a2414', mouth: '#4a1a16', tongue: '#d8686a', teeth: '#fff3d6', teethShade: '#d9c49a',
  cloth: '#3f6f69', clothLit: '#6a9890', clothShade: '#264843', stitch: '#d8b46a', brass: '#c99a3a',
  shirt: '#efe4c8', boot: '#5a3a24', cheek: '#f08a5a', hair: '#6a3f1e',
  cream: '#f6ecd2', paper: '#efe3c4',
};

/** a small seeded RNG for the brushwork (frames look the same every time) */
function rng(seed: number): () => number {
  let s = seed >>> 0 || 1;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}

type G = CanvasRenderingContext2D;
type Path = (g: G) => void;

const TAU = Math.PI * 2;

function hexToRgb(h: string): [number, number, number] {
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function mix(a: string, b: string, t: number): string {
  const A = hexToRgb(a), B = hexToRgb(b);
  return `rgb(${Math.round(A[0] + (B[0] - A[0]) * t)},${Math.round(A[1] + (B[1] - A[1]) * t)},${Math.round(A[2] + (B[2] - A[2]) * t)})`;
}
function rgba(h: string, a: number): string {
  const [r, g, b] = hexToRgb(h);
  return `rgba(${r},${g},${b},${a})`;
}

/**
 * fill a shape with form shading and brushwork:
 *   base gradient from a light point (upper left) to the shadow side, a cool bounce along the bottom, strokes that
 *   follow the form (around the centre), then the ink line
 */
function paintShape(g: G, path: Path, o: {
  cx: number; cy: number; r: number; base: string; lit: string; shade: string; deep?: string;
  ink?: number; strokes?: number; seed: number; rim?: string; bounce?: string; gloss?: number;
}): void {
  const R = rng(o.seed);
  g.save();
  path(g);
  g.clip();
  // the body colour, lit from the upper left
  const gr = g.createRadialGradient(o.cx - o.r * 0.38, o.cy - o.r * 0.42, o.r * 0.08, o.cx, o.cy, o.r * 1.25);
  gr.addColorStop(0, o.lit);
  gr.addColorStop(0.45, o.base);
  gr.addColorStop(0.85, o.shade);
  gr.addColorStop(1, o.deep ?? o.shade);
  g.fillStyle = gr;
  g.fillRect(o.cx - o.r * 2, o.cy - o.r * 2, o.r * 4, o.r * 4);
  // brushwork: short curved strokes around the form, a touch lighter or darker than what's under them
  const n = o.strokes ?? Math.round(o.r * 1.6);
  g.lineCap = 'round';
  for (let i = 0; i < n; i++) {
    const a = R() * TAU, rr = Math.sqrt(R()) * o.r * 1.05;
    const x = o.cx + Math.cos(a) * rr, y = o.cy + Math.sin(a) * rr * 0.95;
    // lit side gets lighter strokes, shadow side darker
    const side = ((x - o.cx) * -0.7 + (y - o.cy) * -0.7) / o.r;
    const col = side > 0.1 ? o.lit : side < -0.35 ? (o.deep ?? o.shade) : R() < 0.5 ? o.base : o.shade;
    g.strokeStyle = rgba(col, 0.1 + R() * 0.14);
    g.lineWidth = 1.5 + R() * o.r * 0.05;
    const t = a + Math.PI / 2 + (R() - 0.5) * 0.6, len = 4 + R() * o.r * 0.22;
    g.beginPath();
    g.moveTo(x - Math.cos(t) * len * 0.5, y - Math.sin(t) * len * 0.5);
    g.quadraticCurveTo(x + Math.cos(a) * len * 0.15, y + Math.sin(a) * len * 0.15, x + Math.cos(t) * len * 0.5, y + Math.sin(t) * len * 0.5);
    g.stroke();
  }
  // cool bounce light low on the form, warm rim on the lit edge
  if (o.bounce) {
    const b = g.createLinearGradient(0, o.cy + o.r * 0.45, 0, o.cy + o.r * 1.05);
    b.addColorStop(0, rgba(o.bounce, 0));
    b.addColorStop(1, rgba(o.bounce, 0.32));
    g.fillStyle = b;
    g.fillRect(o.cx - o.r * 2, o.cy - o.r * 2, o.r * 4, o.r * 4);
  }
  if (o.gloss) {
    const s = g.createRadialGradient(o.cx - o.r * 0.42, o.cy - o.r * 0.5, 0, o.cx - o.r * 0.42, o.cy - o.r * 0.5, o.r * 0.42);
    s.addColorStop(0, `rgba(255,255,240,${0.7 * o.gloss})`);
    s.addColorStop(1, 'rgba(255,255,240,0)');
    g.fillStyle = s;
    g.fillRect(o.cx - o.r * 2, o.cy - o.r * 2, o.r * 4, o.r * 4);
  }
  g.restore();
  if (o.rim) {
    g.save(); path(g); g.clip();
    g.strokeStyle = rgba(o.rim, 0.5);
    g.lineWidth = o.r * 0.12;
    g.beginPath();
    g.arc(o.cx + o.r * 0.06, o.cy + o.r * 0.06, o.r * 0.98, Math.PI * 1.05, Math.PI * 1.55);
    g.stroke();
    g.restore();
  }
  if (o.ink) inkLine(g, path, o.ink);
}

/** the ink line: a dark warm stroke, then a thinner darker one offset down-right so the weight sits in the shadow */
function inkLine(g: G, path: Path, w: number): void {
  g.save();
  g.lineJoin = 'round'; g.lineCap = 'round';
  g.strokeStyle = BOOG.ink;
  g.lineWidth = w;
  path(g); g.stroke();
  g.translate(w * 0.28, w * 0.34);
  g.globalAlpha = 0.55;
  g.lineWidth = w * 0.7;
  path(g); g.stroke();
  g.restore();
}

const ellipse = (cx: number, cy: number, rx: number, ry: number, rot = 0): Path => (g) => { g.beginPath(); g.ellipse(cx, cy, rx, ry, rot, 0, TAU); };

/** a chunky limb from a to b (a sausage), radius r at a, r2 at b */
function limbPath(ax: number, ay: number, bx: number, by: number, r: number, r2 = r): Path {
  return (g) => {
    const dx = bx - ax, dy = by - ay, l = Math.hypot(dx, dy) || 1, nx = -dy / l, ny = dx / l;
    const a = Math.atan2(dy, dx);
    g.beginPath();
    g.moveTo(ax + nx * r, ay + ny * r);
    g.quadraticCurveTo((ax + bx) / 2 + nx * (r + r2) * 0.56, (ay + by) / 2 + ny * (r + r2) * 0.56, bx + nx * r2, by + ny * r2);
    g.arc(bx, by, r2, a + Math.PI / 2, a - Math.PI / 2, true);
    g.quadraticCurveTo((ax + bx) / 2 - nx * (r + r2) * 0.56, (ay + by) / 2 - ny * (r + r2) * 0.56, ax - nx * r, ay - ny * r);
    g.arc(ax, ay, r, a - Math.PI / 2, a + Math.PI / 2, true);
    g.closePath();
  };
}

/** a mitten hand at (x, y), facing angle a; finger: index out along a; spread: fingers splayed (cheer) */
function hand(g: G, x: number, y: number, a: number, o: { finger?: boolean; spread?: boolean; seed: number; s?: number }): void {
  const s = o.s ?? 1;
  const ca = Math.cos(a), sa = Math.sin(a);
  const P = (u: number, v: number): [number, number] => [x + (ca * u - sa * v) * s, y + (sa * u + ca * v) * s];
  // the palm
  const palm: Path = (g2) => {
    g2.beginPath();
    const [px, py] = P(0, 0);
    g2.ellipse(px, py, 13 * s, 11.5 * s, a, 0, TAU);
  };
  const skin = { base: BOOG.skin, lit: BOOG.skinLit, shade: BOOG.skinShade, deep: BOOG.skinDeep, bounce: '#9ac0a0' };
  // fingers first (behind the palm edge)
  const fingers: [number, number, number][] = o.finger
    ? [[16, -3, 5.2]]
    : o.spread ? [[12, -11, 4.6], [15, -3, 4.8], [13, 5, 4.6]] : [[11, -7, 5], [13, 0, 5.2], [11, 7, 5]];
  for (const [u, v, r] of fingers) {
    const [fx, fy] = P(u, v), [bx, by] = P(u * 0.3, v * 0.6);
    const f = limbPath(bx, by, fx, fy, r * s * 0.95, r * s);
    paintShape(g, f, { cx: fx, cy: fy, r: r * s * 2, ...skin, ink: 2.6, strokes: 6, seed: o.seed + u * 7 + v });
  }
  if (o.finger) {
    // curled fingers under the pointing one
    const [kx, ky] = P(9, 6);
    paintShape(g, ellipse(kx, ky, 7 * s, 5.5 * s, a), { cx: kx, cy: ky, r: 7 * s, ...skin, ink: 2.6, strokes: 6, seed: o.seed + 3 });
  }
  const [cx, cy] = P(0, 0);
  paintShape(g, palm, { cx, cy, r: 13 * s, ...skin, ink: 3, strokes: 14, seed: o.seed });
  // the thumb, on top
  const [tx, ty] = P(4, -10), [tb, tby] = P(-2, -5);
  paintShape(g, limbPath(tb, tby, tx, ty, 4.6 * s, 4.4 * s), { cx: tx, cy: ty, r: 9 * s, ...skin, ink: 2.6, strokes: 6, seed: o.seed + 9 });
}

/** the arm (a sleeve of cream shirt at the shoulder, then yellow) from the shoulder to the hand */
function arm(g: G, sx: number, sy: number, hx: number, hy: number, seed: number, cuff = true): void {
  const skin = { base: BOOG.skin, lit: BOOG.skinLit, shade: BOOG.skinShade, deep: BOOG.skinDeep, bounce: '#9ac0a0' };
  paintShape(g, limbPath(sx, sy, hx, hy, 13.5, 10.5), { cx: (sx + hx) / 2, cy: (sy + hy) / 2, r: Math.hypot(hx - sx, hy - sy) * 0.55 + 8, ...skin, ink: 3.2, strokes: 22, seed });
  if (!cuff) return;
  // the rolled-up shirt sleeve: a short cuff at the shoulder
  const l = Math.hypot(hx - sx, hy - sy) || 1, k = Math.min(0.32, 15 / l);
  const mx = sx + (hx - sx) * k, my = sy + (hy - sy) * k;
  paintShape(g, limbPath(sx, sy, mx, my, 14.5, 14), { cx: (sx + mx) / 2, cy: (sy + my) / 2, r: 15, base: BOOG.shirt, lit: '#fffaf0', shade: '#c9b993', ink: 3, strokes: 8, seed: seed + 5 });
}

/** paint one frame of Boog into g, in a size x size box */
export function paintBoog(g: G, f: BoogFrame, size = 256): void {
  const pose = f.pose, mouth = Math.max(0, Math.min(1, f.mouth ?? 0)), blink = f.blink ?? 0, ph = f.phase ?? 0;
  const look = f.look ?? 0, wrong = f.wrong ?? 0;
  g.save();
  g.scale(size / 256, size / 256);
  // pose offsets: the head tilts toward a pointing arm, bounces up for a cheer
  const tilt = pose === 'point' ? 0.07 : pose === 'wipe' ? -0.06 : pose === 'cheer' ? (ph ? -0.04 : 0.04) : 0;
  const lift = pose === 'cheer' ? (ph ? -7 : -3) : 0;
  const HX = 128, HY = 104 + lift, HR = 76;

  // ---- ground shadow
  const sh = g.createRadialGradient(128, 246, 2, 128, 246, 62);
  sh.addColorStop(0, 'rgba(40,26,14,0.35)'); sh.addColorStop(1, 'rgba(40,26,14,0)');
  g.fillStyle = sh; g.beginPath(); g.ellipse(128, 246, 62, 9, 0, 0, TAU); g.fill();

  // ---- arm positions per pose (shoulders at the overall straps)
  const SL: [number, number] = [96, 178 + lift], SR: [number, number] = [160, 178 + lift];
  let HLp: [number, number], HRp: [number, number];
  let aL = 0, aR = 0;
  let backL = true, backR = true;
  switch (pose) {
    case 'point': HLp = [80, 218]; HRp = [226, 150]; aL = 1.9; aR = -0.4; backR = false; break;
    case 'cheer': HLp = ph ? [46, 104] : [52, 120]; HRp = ph ? [210, 104] : [204, 120]; aL = -2.2; aR = -0.9; break;
    case 'wipe': HLp = [80, 218]; HRp = ph ? [112, 138] : [146, 140]; aL = 1.9; aR = ph ? -2.6 : -2.9; backR = false; break;
    case 'talk': HLp = [80, 218]; HRp = [198, 168 + Math.sin(ph * Math.PI) * 6]; aL = 1.9; aR = -0.8; break;
    default: HLp = [80, 220]; HRp = [176, 220]; aL = 1.9; aR = 1.25;
  }

  // ---- arms behind the body
  if (backL) { arm(g, SL[0], SL[1], HLp[0], HLp[1], 11); hand(g, HLp[0], HLp[1], aL, { seed: 21, spread: pose === 'cheer' }); }
  if (backR) { arm(g, SR[0], SR[1], HRp[0], HRp[1], 13); hand(g, HRp[0], HRp[1], aR, { seed: 23, spread: pose === 'cheer' }); }

  // ---- legs and boots
  for (const [x, s] of [[110, 31], [146, 37]] as const) {
    paintShape(g, limbPath(x, 214 + lift * 0.3, x + (x < 128 ? -2 : 2), 232, 12, 11), { cx: x, cy: 222, r: 16, base: BOOG.cloth, lit: BOOG.clothLit, shade: BOOG.clothShade, ink: 3, strokes: 10, seed: s });
    const boot: Path = (g2) => { g2.beginPath(); g2.ellipse(x + (x < 128 ? -5 : 5), 238, 17, 9, 0, 0, TAU); };
    paintShape(g, boot, { cx: x, cy: 236, r: 17, base: BOOG.boot, lit: '#8a6040', shade: '#3a2414', ink: 3.2, strokes: 10, seed: s + 3, gloss: 0.25 });
  }

  // ---- the body: a pear in overalls over a cream shirt
  const body: Path = (g2) => {
    g2.beginPath();
    g2.moveTo(90, 170 + lift);
    g2.bezierCurveTo(70, 186 + lift, 72, 222, 100, 226);
    g2.quadraticCurveTo(128, 230, 156, 226);
    g2.bezierCurveTo(184, 222, 186, 186 + lift, 166, 170 + lift);
    g2.quadraticCurveTo(128, 160 + lift, 90, 170 + lift);
    g2.closePath();
  };
  paintShape(g, body, { cx: 128, cy: 200, r: 50, base: BOOG.shirt, lit: '#fffaf0', shade: '#c9b993', ink: 3.6, strokes: 30, seed: 41 });
  // the bib and trousers of the overalls
  const bib: Path = (g2) => {
    g2.beginPath();
    g2.moveTo(104, 188 + lift);
    g2.lineTo(152, 188 + lift);
    g2.quadraticCurveTo(156, 196, 166, 202);
    g2.bezierCurveTo(180, 210, 176, 224, 156, 226);
    g2.quadraticCurveTo(128, 230, 100, 226);
    g2.bezierCurveTo(80, 224, 76, 210, 90, 202);
    g2.quadraticCurveTo(100, 196, 104, 188 + lift);
    g2.closePath();
  };
  paintShape(g, bib, { cx: 128, cy: 208, r: 44, base: BOOG.cloth, lit: BOOG.clothLit, shade: BOOG.clothShade, ink: 3.2, strokes: 40, seed: 43, bounce: '#b8a070' });
  // straps, stitching, the big brass button and a pocket with a pencil stub
  g.save();
  g.lineCap = 'round';
  for (const [x0, x1] of [[106, 98], [150, 158]]) {
    g.strokeStyle = BOOG.clothShade; g.lineWidth = 9;
    g.beginPath(); g.moveTo(x0, 190 + lift); g.lineTo(x1, 170 + lift); g.stroke();
    g.strokeStyle = BOOG.cloth; g.lineWidth = 6;
    g.beginPath(); g.moveTo(x0, 190 + lift); g.lineTo(x1, 170 + lift); g.stroke();
  }
  g.setLineDash([3, 3]); g.strokeStyle = rgba(BOOG.stitch, 0.85); g.lineWidth = 1.4;
  g.beginPath(); g.moveTo(108, 193 + lift); g.lineTo(148, 193 + lift); g.stroke();
  g.beginPath(); g.roundRect(116, 200, 24, 15, 3); g.stroke();
  g.setLineDash([]);
  g.restore();
  for (const bx of [106, 150]) {
    const btn = ellipse(bx, 191 + lift, 5, 5);
    paintShape(g, btn, { cx: bx, cy: 191 + lift, r: 5, base: BOOG.brass, lit: '#f6dc8c', shade: '#8a6420', ink: 2, strokes: 3, seed: bx, gloss: 0.8 });
  }
  g.save(); g.strokeStyle = '#d9a83a'; g.lineWidth = 3; g.lineCap = 'round';
  g.beginPath(); g.moveTo(134, 202); g.lineTo(137, 192); g.stroke();
  g.strokeStyle = BOOG.ink; g.lineWidth = 1.2; g.beginPath(); g.moveTo(137, 192); g.lineTo(138, 189); g.stroke();
  g.restore();

  // ---- the head (rotated by the tilt about the neck)
  g.save();
  g.translate(HX, HY + 60); g.rotate(tilt); g.translate(-HX, -(HY + 60));
  // ears: small, round, set low (never trumpets)
  for (const sx of [-1, 1]) {
    const ex = HX + sx * (HR - 4), ey = HY + 14;
    paintShape(g, ellipse(ex, ey, 13, 16, sx * 0.2), { cx: ex, cy: ey, r: 15, base: BOOG.skin, lit: BOOG.skinLit, shade: BOOG.skinShade, ink: 3, strokes: 8, seed: 60 + sx });
    g.save(); g.strokeStyle = rgba(BOOG.skinDeep, 0.8); g.lineWidth = 2.4; g.lineCap = 'round';
    g.beginPath(); g.arc(ex + sx * 1, ey + 1, 6.5, sx > 0 ? -1.2 : Math.PI - 1.9, sx > 0 ? 1.9 : Math.PI + 1.2); g.stroke(); g.restore();
  }
  // the head itself: very round, a touch wider at the jowls
  const head: Path = (g2) => {
    g2.beginPath();
    g2.moveTo(HX, HY - HR);
    g2.bezierCurveTo(HX + HR * 0.6, HY - HR, HX + HR * 1.02, HY - HR * 0.55, HX + HR * 1.0, HY + HR * 0.05);
    g2.bezierCurveTo(HX + HR * 0.98, HY + HR * 0.62, HX + HR * 0.6, HY + HR * 0.96, HX, HY + HR * 0.94);
    g2.bezierCurveTo(HX - HR * 0.6, HY + HR * 0.96, HX - HR * 0.98, HY + HR * 0.62, HX - HR * 1.0, HY + HR * 0.05);
    g2.bezierCurveTo(HX - HR * 1.02, HY - HR * 0.55, HX - HR * 0.6, HY - HR, HX, HY - HR);
    g2.closePath();
  };
  paintShape(g, head, { cx: HX, cy: HY, r: HR, base: BOOG.skin, lit: BOOG.skinLit, shade: BOOG.skinShade, deep: BOOG.skinDeep, ink: 4.2, strokes: 140, seed: 71, rim: '#fff0b0', bounce: '#8fbf9a', gloss: 0.35 });
  // the tuft: three hairs
  g.save(); g.strokeStyle = BOOG.hair; g.lineCap = 'round';
  for (const [dx, h, c, w] of [[-6, 20, -12, 3.2], [0, 26, 4, 3.6], [7, 18, 14, 3]] as const) {
    g.lineWidth = w;
    g.beginPath(); g.moveTo(HX + dx, HY - HR + 3); g.quadraticCurveTo(HX + dx + c * 0.2, HY - HR - h * 0.7, HX + dx + c, HY - HR - h); g.stroke();
  }
  g.restore();
  // cheeks
  for (const sx of [-1, 1]) {
    const cg = g.createRadialGradient(HX + sx * 44, HY + 22, 1, HX + sx * 44, HY + 22, 17);
    cg.addColorStop(0, rgba(BOOG.cheek, 0.5)); cg.addColorStop(1, rgba(BOOG.cheek, 0));
    g.fillStyle = cg; g.beginPath(); g.arc(HX + sx * 44, HY + 22, 17, 0, TAU); g.fill();
  }
  // brows: small, kind, a little worried
  g.save(); g.strokeStyle = BOOG.hair; g.lineCap = 'round'; g.lineWidth = 3.4;
  const browUp = pose === 'cheer' ? -5 : pose === 'wipe' ? 2 : 0;
  for (const sx of [-1, 1]) {
    const ex = HX + sx * (17 + wrong * 4), by = HY - 28 + browUp;
    // gentle arcs, the inner ends a little raised (kind, a bit worried)
    g.beginPath(); g.moveTo(ex - 7, by + (sx < 0 ? 2 : -1)); g.quadraticCurveTo(ex, by - 5, ex + 7, by + (sx < 0 ? -1 : 2)); g.stroke();
  }
  g.restore();
  // the dot eyes: tiny, black, close together (a single highlight each); blinking = a short line
  const eyeY = HY - 14, eyeDX = 17 + wrong * 4;
  for (const sx of [-1, 1]) {
    const ex = HX + sx * eyeDX + look * 3;
    if (blink > 0.5 || (pose === 'wipe' && ph === 1)) {
      g.save(); g.strokeStyle = BOOG.ink; g.lineWidth = 3; g.lineCap = 'round';
      g.beginPath(); g.moveTo(ex - 5, eyeY); g.quadraticCurveTo(ex, eyeY + (pose === 'wipe' ? -3 : 2), ex + 5, eyeY); g.stroke(); g.restore();
    } else {
      g.fillStyle = '#120a06'; g.beginPath(); g.ellipse(ex, eyeY, 5.2, 5.8, 0, 0, TAU); g.fill();
      g.fillStyle = 'rgba(255,255,255,0.9)'; g.beginPath(); g.arc(ex - 1.6, eyeY - 2, 1.5, 0, TAU); g.fill();
    }
  }
  // the mouth: a wide gap-toothed grin under the nose, opening for words
  const mW = 40 + wrong * 6, mY = HY + 32, open = 6 + mouth * 20 + (pose === 'cheer' ? 10 : 0);
  const mouthPath: Path = (g2) => {
    g2.beginPath();
    g2.moveTo(HX - mW, mY - 4);
    g2.quadraticCurveTo(HX, mY + 8, HX + mW, mY - 4);
    g2.quadraticCurveTo(HX + mW * 0.7, mY + open + 6, HX, mY + open + 8);
    g2.quadraticCurveTo(HX - mW * 0.7, mY + open + 6, HX - mW, mY - 4);
    g2.closePath();
  };
  g.save(); mouthPath(g); g.clip();
  g.fillStyle = BOOG.mouth; g.fillRect(HX - mW - 4, mY - 10, mW * 2 + 8, open + 24);
  // tongue
  g.fillStyle = BOOG.tongue; g.beginPath(); g.ellipse(HX + 6, mY + open + 8, mW * 0.55, 9 + mouth * 6, 0, 0, TAU); g.fill();
  g.fillStyle = rgba('#ffffff', 0.25); g.beginPath(); g.ellipse(HX + 2, mY + open + 2, mW * 0.25, 2.5, 0, 0, TAU); g.fill();
  // the teeth along the top lip: two big front teeth with a gap you could post a letter through
  const tooth = (x: number, w: number, h: number) => {
    g.fillStyle = BOOG.teeth;
    g.beginPath(); g.moveTo(x, mY - 2); g.lineTo(x + w, mY - 1); g.lineTo(x + w - 0.5, mY + h); g.quadraticCurveTo(x + w / 2, mY + h + 2.5, x + 0.5, mY + h); g.closePath(); g.fill();
    g.fillStyle = rgba(BOOG.teethShade, 0.8); g.fillRect(x + w * 0.62, mY, w * 0.32, h);
  };
  tooth(HX - 15, 11, 11); tooth(HX + 5, 11, 11);   // the gap between them
  tooth(HX - 27, 9, 7); tooth(HX + 17, 9, 7);
  g.restore();
  inkLine(g, mouthPath, 3.2);
  // the corners: little dimples
  g.save(); g.strokeStyle = BOOG.ink; g.lineWidth = 2.6; g.lineCap = 'round';
  for (const sx of [-1, 1]) { g.beginPath(); g.arc(HX + sx * (mW + 2), mY - 6, 4, sx > 0 ? 0.6 : Math.PI - 1.6, sx > 0 ? 1.6 : Math.PI - 0.6); g.stroke(); }
  g.restore();
  // the nose: big and bulbous, two nostrils under it
  const NX = HX, NY = HY + 6;
  const nose: Path = (g2) => {
    g2.beginPath();
    g2.moveTo(NX - 8, NY - 18);
    g2.bezierCurveTo(NX - 30, NY - 16, NX - 32, NY + 16, NX - 12, NY + 17);
    g2.quadraticCurveTo(NX, NY + 21, NX + 12, NY + 17);
    g2.bezierCurveTo(NX + 32, NY + 16, NX + 30, NY - 16, NX + 8, NY - 18);
    g2.quadraticCurveTo(NX, NY - 21, NX - 8, NY - 18);
    g2.closePath();
  };
  paintShape(g, nose, { cx: NX, cy: NY, r: 24, base: BOOG.nose, lit: BOOG.noseLit, shade: BOOG.noseShade, ink: 3.6, strokes: 30, seed: 81, gloss: 0.9, bounce: '#e0a070' });
  for (const sx of [-1, 1]) { g.fillStyle = '#5a2414'; g.beginPath(); g.ellipse(NX + sx * 8, NY + 12, 4.2, 2.6, sx * 0.3, 0, TAU); g.fill(); }
  // the booger: from the left nostril, a glossy green drop (smeared along the hand in the wipe)
  if (!(pose === 'wipe' && ph === 1)) {
    const bl = pose === 'cheer' ? 15 : pose === 'wipe' ? 9 : 11;
    const bx = NX - 8, by = NY + 13;
    const boog: Path = (g2) => {
      g2.beginPath();
      g2.moveTo(bx - 3, by);
      g2.bezierCurveTo(bx - 4, by + bl * 0.5, bx - 7, by + bl * 0.75, bx - 6, by + bl);
      g2.arc(bx - 1.5, by + bl, 4.6, Math.PI, 0, true);
      g2.bezierCurveTo(bx + 3, by + bl * 0.7, bx + 2, by + bl * 0.4, bx + 3, by);
      g2.closePath();
    };
    paintShape(g, boog, { cx: bx - 1, cy: by + bl * 0.7, r: 7, base: BOOG.booger, lit: BOOG.boogerLit, shade: BOOG.boogerDeep, ink: 2.2, strokes: 6, seed: 91, gloss: 1 });
    // a second, smaller one peeking out of the right nostril
    paintShape(g, ellipse(NX + 8, NY + 14, 3.2, 2.6), { cx: NX + 8, cy: NY + 14, r: 3.4, base: BOOG.booger, lit: BOOG.boogerLit, shade: BOOG.boogerDeep, ink: 1.6, strokes: 2, seed: 93, gloss: 1 });
  }
  g.restore();

  // ---- arms in front of the body
  if (!backR) {
    arm(g, SR[0] + 4, SR[1] + 2, HRp[0], HRp[1], 13, false);
    hand(g, HRp[0], HRp[1], aR, { seed: 23, finger: pose === 'point' });
    if (pose === 'wipe' && ph === 1) {
      // the smear along the back of the hand
      const sm: Path = (g2) => { g2.beginPath(); g2.ellipse(HRp[0] + 6, HRp[1] - 2, 12, 3.4, -0.25, 0, TAU); };
      paintShape(g, sm, { cx: HRp[0] + 6, cy: HRp[1] - 2, r: 10, base: BOOG.booger, lit: BOOG.boogerLit, shade: BOOG.boogerDeep, ink: 1.8, strokes: 4, seed: 95, gloss: 1 });
    }
  }
  if (pose === 'wipe') {
    // a bead of sweat: embarrassed
    paintShape(g, (g2) => { g2.beginPath(); g2.moveTo(200, 52); g2.quadraticCurveTo(208, 66, 200, 70); g2.quadraticCurveTo(192, 66, 200, 52); }, { cx: 200, cy: 64, r: 7, base: '#bfe0e8', lit: '#ffffff', shade: '#7aa8b8', ink: 2, strokes: 2, seed: 97, gloss: 1 });
  }
  if (pose === 'cheer') {
    // joy marks
    g.save(); g.strokeStyle = BOOG.ink; g.lineWidth = 3; g.lineCap = 'round';
    for (const [x, y, a] of [[30, 70, -2.4], [24, 92, -2.9], [226, 70, -0.7], [232, 92, -0.25]] as const) {
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 10, y + Math.sin(a) * 10); g.stroke();
    }
    g.restore();
  }

  // ---- paper grain over the figure only
  g.save();
  g.globalCompositeOperation = 'source-atop';
  const R = rng(7 + ph * 13);
  for (let i = 0; i < 900; i++) {
    g.fillStyle = R() < 0.5 ? 'rgba(255,248,230,0.07)' : 'rgba(60,36,18,0.06)';
    g.fillRect(R() * 256, R() * 256, 1 + R() * 2, 1 + R() * 2);
  }
  g.restore();
  g.restore();
}

// ---------------------------------------------------------------------------------------------- the frame cache
const cache = new Map<string, HTMLCanvasElement>();
const SPRITE = 256;

/** a cached frame (mouth quantised to 0 / 1 / 2, blink to 0 / 1) */
export function boogSprite(f: { pose: BoogPose; mouth?: number; blink?: number; phase?: number; wrong?: number }): HTMLCanvasElement {
  const m = Math.round(Math.max(0, Math.min(2, f.mouth ?? 0)));
  const b = (f.blink ?? 0) > 0.5 ? 1 : 0, p = f.phase ? 1 : 0, w = f.wrong ? 1 : 0;
  const k = `${f.pose}:${m}:${b}:${p}:${w}`;
  let c = cache.get(k);
  if (!c) {
    c = document.createElement('canvas');
    c.width = c.height = SPRITE;
    const g = c.getContext('2d')!;
    paintBoog(g, { pose: f.pose, mouth: m / 2, blink: b, phase: p, wrong: w }, SPRITE);
    cache.set(k, c);
  }
  return c;
}

/** the Boogle Maps app icon: Boog's head on a mustard tile (never a pin) */
export function paintBoogleIcon(g: G, x: number, y: number, s: number): void {
  g.save();
  g.translate(x, y);
  const r = s * 0.22;
  g.beginPath(); g.roundRect(0, 0, s, s, r);
  const bg = g.createLinearGradient(0, 0, 0, s);
  bg.addColorStop(0, '#f3c85a'); bg.addColorStop(1, '#c98f2e');
  g.fillStyle = bg; g.fill();
  g.clip();
  // a winding brown road across the tile
  g.strokeStyle = 'rgba(90,58,30,0.55)'; g.lineWidth = s * 0.12; g.lineCap = 'round';
  g.beginPath(); g.moveTo(-s * 0.1, s * 0.95); g.bezierCurveTo(s * 0.3, s * 0.6, s * 0.7, s * 1.05, s * 1.1, s * 0.62); g.stroke();
  g.strokeStyle = 'rgba(246,236,210,0.7)'; g.lineWidth = s * 0.02; g.setLineDash([s * 0.05, s * 0.05]);
  g.beginPath(); g.moveTo(-s * 0.1, s * 0.95); g.bezierCurveTo(s * 0.3, s * 0.6, s * 0.7, s * 1.05, s * 1.1, s * 0.62); g.stroke();
  g.setLineDash([]);
  const spr = boogSprite({ pose: 'idle' });
  // just the head: crop the sprite's top
  g.drawImage(spr, 40, 14, 176, 176, s * 0.08, s * 0.02, s * 0.84, s * 0.84);
  g.restore();
}

/** r11-fonts: the word mark's width at height h */
export function boogleWordmarkWidth(h: number): number { return pixelWidth('Boogle', 'big', Math.max(1, Math.round((h * 0.72) / 15))); }

/** the word mark: "Boogle" in a round, friendly face, brown with a cream edge; the double o are two eyes whose dot
 *  pupils look down the road */
export function paintBoogleWordmark(g: G, x: number, y: number, h: number, color = BOOG.ink): void {
  g.save();
  // r11-fonts: the word mark in Jersey 15 at a whole scale, a hard cream outline one font pixel wide
  const s = Math.max(1, Math.round((h * 0.72) / 15));
  pixelText(g, 'Boogle', x, y, { face: 'big', s, color, outline: { n: 1, color: BOOG.cream } });
  const wB = pixelWidth('B', 'big', s), wo = pixelWidth('o', 'big', s);
  for (let i = 0; i < 2; i++) {
    const cx = x + wB + wo * (i + 0.5);
    g.fillStyle = BOOG.cream;
    g.beginPath(); g.ellipse(cx, y - h * 0.25, wo * 0.27, h * 0.15, 0, 0, TAU); g.fill();
    g.fillStyle = color;
    g.beginPath(); g.arc(cx + wo * 0.08, y - h * 0.22, h * 0.075, 0, TAU); g.fill();
  }
  g.restore();
}
