// @ts-nocheck
// r10-humans: ported verbatim from the author's current Gacha Garage (gg-latest src/people/face.js, Dec 3): features at
// their real size on the sculpted head, painted at full resolution (BUSHED's beards and moustaches are modelled: acc.ts).
// Face painter. The head's front is one image (the 'face block', a planar projection of the faceted head's front
// planes, src/people/head.js), painted by hand in pixel art. The remake's rules (the owner: "make the face less
// uncanny"): calm, natural features at their real size and place; eyes not too big or wide-set, with a lid line, a
// crease and a hint of iris under a shading upper lid (never a white-ringed stare); a modest nose (the geometry does the
// form, the paint only a highlight, the wings' creases and its shadow); a mouth with real lips (a cupid's bow, a lit lower
// lip, a shadow under it); a hairline that grows out of the skin and meets the hair shell; soft skin shading (warm
// cheeks, a cool under-eye, a man's beard shadow). The faceted planes carry the big light and shade, so the painted relief
// is only the small forms. Expressions move the features and the relief; only the region that changed is repainted
// (blinks touch the eye band, talking the mouth band).
import { clamp01, sstep, lerp, mixc, G, h2, vnoise, shadeInto, over, hairPx, q8 } from './paintlib';
import { headShape, noseDims } from './head';
import { hairlineAt, shellHem } from './hair';
import { photoK } from './photo'; // r10-humans

/** Expression parameters (all optional, 0 = neutral). Units: face pixels. */
export const EXPRESSIONS = {
  neutral: {},
  smile: { corner: 1.3, cheek: 0.6, lower: 0.3, mouthW: 1.04, brow: 0.2 },
  happy: { corner: 2.0, open: 2.2, teeth: 1, cheek: 1, lower: 0.7, brow: 0.6, mouthW: 1.1, upper: 0.82 },
  surprised: { brow: 2.4, upper: 1.3, open: 4.0, round: 0.9, mouthW: 0.72, lines: 1 },
  sad: { inner: 2.0, brow: -0.3, corner: -1.2, upper: 0.8, lookY: 1 },
  angry: { inner: -1.9, furrow: 1, brow: -0.6, upper: 0.85, corner: -0.8, mouthW: 0.92, sneer: 1 },
  sleepy: { upper: 0.4, brow: -0.2, open: 0.8, round: 0.4, mouthW: 0.85, lookY: 0.6 },
};
const KEYS = ['corner', 'cheek', 'lower', 'mouthW', 'brow', 'open', 'teeth', 'upper', 'round', 'lines', 'inner', 'furrow', 'sneer', 'lookY'];
const DEF = { mouthW: 1, upper: 1 };
export function exprParams(name, out = {}) {
  const e = EXPRESSIONS[name] || EXPRESSIONS.neutral;
  for (const k of KEYS) out[k] = e[k] ?? DEF[k] ?? 0;
  return out;
}

const LIGHT = (() => { const l = [0.38, 0.66, 0.66]; const n = Math.hypot(...l); return l.map((v) => v / n); })();
const DIF0 = LIGHT[2]; // a flat texel's light: the relief only shades around it
const LASH = [40, 27, 25], LINE = [118, 72, 62], DEEP = [92, 52, 46];

export class FacePainter {
  /** block: { x, y, w, h, x0, y1, dens } (atlas px), pix: the atlas Pix */
  constructor(spec, P, block, pix) {
    this.spec = spec; this.P = P; this.B = block; this.pix = pix;
    const d = block.dens, X = (x) => (x - block.x0) * d, Y = (y) => (block.y1 - y) * d;
    this.X = X; this.Y = Y;
    const F = spec.face, kid = P.kid, f = P.f;
    // the features keep a real face's size and spacing whatever the head's width (a 0.335 head-height half face; a
    // child's eyes a touch bigger)
    const fw = 0.335 * P.hu * d * (kid ? 1.04 : f ? 0.985 : 1);
    const s = fw / 30; // feature scale (tuned for a 30 px half face)
    this.s = s;
    const L = this.L = {
      cx: X(0), hw: P.hw * d, eyeY: Y(P.eyeY), browY: Y(P.browY), noseY: Y(P.noseY), mouthY: Y(P.mouthY), chinY: Y(P.chin), hairY: Y(P.hairY),
      earTopY: Y(P.earTop), earBotY: Y(P.earBot),
    };
    // eyes at their real size: ~3 cm wide, ~6 cm apart, an opening a third of their width
    L.eyeX = fw * (kid ? 0.4 : 0.385);
    L.ew = fw * (kid ? 0.228 : 0.19) * (F.eyeW || 1); // r10-humans: a child's eyes bigger
    L.eh = s * (kid ? 3.15 : f ? 2.6 : 2.35) * (F.eyeH || 1) * (F.lid === 'mono' && !kid ? 0.94 : 1);
    L.tilt = s * (F.tilt ?? 0.7) * 0.8;
    L.ir = L.ew * (kid ? 0.47 : 0.43);
    L.pk = -0.12; L.pl = 0.18; // where the upper lid peaks (towards the nose) and the lower lid dips (towards the temple)
    L.browIn = fw * 0.13; L.browOut = fw * 0.64;
    L.browTh = s * (F.browW || 1) * (kid ? 1.4 : f ? 1.42 : 2.25); // r10-humans: women's brows finer, more arched
    L.browArch = s * (F.browArch ?? (f && !kid ? 1.75 : kid ? 1.4 : 0.8));
    L.mouthW = s * (kid ? 6.2 : f ? 7.4 : 8.2);
    L.lipU = s * (kid ? 1.4 : f ? 1.9 : 1.55) * (F.lipFull || 1);
    L.lipL = s * (kid ? 2.0 : f ? 2.6 : 2.25) * (F.lipFull || 1);
    const nd = noseDims(spec, P);
    L.noseW = nd.wW * d; L.bridgeW = nd.wB * d; L.tipY = Y(nd.tipY); L.noseB = Y(nd.nb); L.noseT = Y(nd.nt);
    this.skin = spec.skin;
    // r10-humans: women's lips rosier (no lipstick), a child's pink
    this.lip = F.lipstick || mixc(mixc(spec.skin, f && !kid ? (spec.age === 'elder' ? [172, 66, 88] : [178, 78, 92]) : [172, 86, 84], f && !kid ? 0.6 : kid ? 0.44 : 0.32), [116, 58, 56], 0.1);
    this.fLash = f && !kid ? (spec.age === 'elder' ? 0.25 : 0.5) : 0;
    const hc = spec.hair.col;
    this.brow = F.browCol || mixc(mixc(hc, [34, 24, 22], spec.hair.grey ? 0 : 0.3), spec.skin, spec.hair.grey ? 0.22 : kid ? 0.25 : 0.12);
    this.lash = mixc(LASH, hc, 0.15);
    this.iris = F.iris || [72, 44, 30];
    this.sclera = mixc(spec.skin, [240, 234, 226], 0.7);
    this.age = spec.age === 'elder' ? 1 : spec.age === 'adult' ? 0.25 : 0;
    this.hair = spec.hair;
    this.male = spec.sex === 'm' && !kid && spec.age !== 'teen' ? 1 : spec.sex === 'm' && spec.age === 'teen' ? 0.4 : 0;
    // ---- the face type (src/people/faceTypes.js): eye shape, brows, mouth, wrinkles; inked with a slightly uneven hand
    const ink = this.ink = F.ink ?? 1;
    this.wr = F.wrinkles ?? (this.age > 0.5 ? 0.8 : 0);
    this.bags = F.bags ?? this.age * 0.6;
    this.hud = P.hu * d;
    this.lidK = 1; this.hood = 0; this.deep = 0; this.browInner = 0; this.browTilt = 0; this.bushy = 0; this.mCorner = 0; this.smirk = 0; this.bow = 0;
    switch (F.eyeShape) {
      case 'round': L.eh *= 1.2; L.ew *= 0.96; L.tilt *= 0.35; L.pk = -0.04; break;
      case 'narrow': L.eh *= 0.76; L.ew *= 1.05; break;
      case 'droopy': L.tilt = -Math.abs(L.tilt) * 0.5 - 0.5 * s; L.pl = 0.3; break;
      case 'upturned': L.tilt = L.tilt * 1.4 + 0.6 * s; L.pk = -0.2; break;
      case 'hooded': L.eh *= 0.92; this.hood = 1; break;
      case 'sleepy': this.lidK = 0.78; break;
      case 'deepset': this.deep = 1; L.eh *= 0.94; break;
    }
    L.ir = L.ew * (kid ? 0.47 : 0.43) * (F.eyeShape === 'round' ? 1.04 : 1);
    L.browTh *= ink;
    switch (F.browShape) {
      case 'straight': L.browArch *= 0.35; break;
      case 'arched': L.browArch *= 1.5; break;
      case 'soft': L.browTh *= 0.84; break;
      case 'thick': L.browTh *= 1.35; break;
      case 'thin': L.browTh *= 0.62; L.browArch *= 1.2; break;
      case 'angled': this.browTilt = 1.4 * s; L.browArch *= 0.8; break;
      case 'worried': this.browInner = 1.4 * s; break;
      case 'bushy': L.browTh *= 1.45; this.bushy = 1; break;
      case 'flat': L.browArch = 0.15 * s; L.browTh *= 1.1; break;
    }
    L.browIn *= F.browGap ?? 1;
    switch (F.mouthShape) {
      case 'wide': L.mouthW *= 1.14; break;
      case 'small': L.mouthW *= 0.84; break;
      case 'thin': L.lipU *= 0.6; L.lipL *= 0.66; break;
      case 'full': L.lipU *= 1.25; L.lipL *= 1.3; break;
      case 'down': this.mCorner = -0.6; break;
      case 'smirk': this.smirk = 1.0; break;
      case 'pout': L.lipL *= 1.3; L.lipU *= 1.1; L.mouthW *= 0.88; break;
      case 'bow': L.lipU *= 1.12; L.mouthW *= 0.9; this.bow = 1; break;
    }
    this.hb = new Float32Array((block.w + 4) * (block.h + 4));
    this.o = new Float32Array(4);
    this.head = headShape(spec, P);
    this.hem = shellHem(spec, P);
  }

  /** Head angle (0 = front, + = left) of face pixel (x, y): of the surface point the planar block maps there, measured
   *  like the scalp painter's (paint.js), so the hairline drawn here meets the one on the sides of the head. */
  angleAt(x, y) {
    const P = this.P, B = this.B, xm = x / B.dens + B.x0, ym = B.y1 - y / B.dens, sec = this.head.sec(Math.max(P.noseY, ym));
    return Math.atan2(xm, this.head.faceZ(ym, Math.min(Math.abs(xm), sec.hx)) - P.hcz);
  }

  /** Expression-independent relief (px) at face pixel (x, y): the small forms only (the planes do the big ones). */
  heightStatic(x, y) {
    const L = this.L, s = this.s, dx = x - L.cx, ax = Math.abs(dx), hw = L.hw, kid = this.P.kid;
    let h = 0;
    h += 0.4 * s * G(dx, y - L.browY - 1.5 * s, 2.5 * s, 3 * s); // glabella
    h -= 1.5 * s * G(ax - L.eyeX + 0.8 * s, y - (L.eyeY - 0.8 * s), 5.4 * s, 3.4 * s); // eye sockets
    h += 0.9 * s * G(ax - L.eyeX, y - L.eyeY, L.ew * 0.9, L.eh * 1.6); // eyeballs under the lids
    // the nose's front: a soft bridge ridge, the tip's ball, the wings
    const tn = clamp01((y - L.noseT) / (L.tipY - L.noseT));
    if (y > L.noseT - 1 * s && y < L.noseB + 1 * s) h += (0.25 + 0.5 * tn) * s * G(dx, 0, lerp(1.2, 2.0, tn) * s, 1);
    h += 0.8 * s * G(dx, y - L.tipY, 2.2 * s, 2.0 * s);
    h += 0.5 * s * G(ax - L.noseW * 0.75, y - (L.tipY + 0.6 * s), 1.4 * s, 1.5 * s);
    if (!kid) h -= (0.5 + this.age * 0.4) * s * G(ax - hw * 0.64, y - (L.noseY + 2.5 * s), 2.6 * s, 4.5 * s); // under the cheekbones
    // philtrum, chin, temples
    h -= 0.45 * s * G(dx, y - (L.noseY + L.mouthY) / 2, 0.9 * s, 2.2 * s);
    h += 0.25 * s * G(ax - 1.4 * s, y - (L.noseY + L.mouthY) / 2, 0.6 * s, 2.2 * s);
    h += 1.2 * s * G(dx, y - (L.chinY - 4.5 * s), 4.6 * s, 3.2 * s);
    h -= 0.5 * s * G(ax - hw * 0.86, y - (L.browY - 2 * s), 3 * s, 5 * s);
    if (this.age > 0.5 && y > L.mouthY) h -= 0.5 * s * G(ax - L.mouthW - 1.4 * s, 0, 0.8 * s, 1) * sstep(L.mouthY, L.mouthY + 3 * s, y) * sstep(L.chinY - 2 * s, L.mouthY + 5 * s, y); // marionette lines
    return h;
  }

  /** Expression-dependent relief; every term is skipped outside its region. */
  heightDyn(x, y, E) {
    const L = this.L, s = this.s, dx = x - L.cx, ax = Math.abs(dx), hw = L.hw, kid = this.P.kid;
    let h = 0;
    if (Math.abs(y - L.browY) < 9 * s) h += 0.8 * s * G(ax - L.eyeX * 0.95, y - (L.browY + 1.2 * s - (E.brow || 0) * 0.5), 7 * s, 2.2 * s); // brow ridge
    const ly = L.eyeY + L.eh * 0.6 + 1.6 * s - (E.lower || 0) * 0.8 * s;
    if (Math.abs(y - ly) < 4 * s) h += (0.3 + this.age * 0.4) * s * G(ax - L.eyeX + 0.5 * s, y - ly, L.ew * 0.8, 1.0 * s); // lower lid / bags
    if (E.sneer && Math.abs(y - L.eyeY - 2 * s) < 5 * s) h -= E.sneer * 0.6 * s * G(dx, y - (L.eyeY + 2 * s), 3 * s, 1.5 * s);
    const ch = E.cheek || 0, cy = L.eyeY + 7 * s - ch * 2 * s;
    if (Math.abs(y - cy) < 20 * s) h += (1.2 + ch * 0.8 + (kid ? 0.8 : 0)) * s * G(ax - hw * 0.52, y - cy, (kid ? 7 : 6) * s, (kid ? 6 : 5) * s);
    const mw = L.mouthW * (E.mouthW || 1);
    if (y > L.noseY - 8 * s) {
      h += 0.7 * s * G(dx, y - (L.mouthY - 1.2 * s), mw * 1.4, 6 * s); // muzzle
      const lipB = L.mouthY + (E.open || 0) * 0.65 + L.lipL;
      if (Math.abs(y - lipB - 1.4 * s) < 4 * s) h -= 0.9 * s * G(dx, y - (lipB + 1.4 * s), mw * 0.7, 1.1 * s); // mentolabial sulcus
      const nl = (0.1 + this.wr * 0.9 + ch * 0.8) * s;
      if (y > L.noseY - 3 * s && y < L.mouthY + 5 * s) {
        const ty = clamp01((y - (L.noseY - 2 * s)) / (L.mouthY + 4 * s - L.noseY));
        h -= nl * G(ax - lerp(L.noseW + 1.6 * s, mw + 2.0 * s + ch * s, ty ** 0.8), 0, 1.5 * s, 1) * sstep(0, 0.25, ty); // nasolabial folds
      }
    }
    const lines = (E.lines || 0) + this.wr * 0.8;
    if (lines > 0 && y < L.browY - 3.5 * s && y > L.browY - 13 * s) {
      const wob = (y - L.browY) * 1.9 / s + Math.sin(dx * 0.35 / s) * 0.8 + (dx * dx) / (hw * hw) * 2.2;
      h -= lines * 0.4 * s * Math.max(0, Math.sin(wob)) ** 2 * G(dx, 0, 10 * s, 1) * (0.6 + 0.4 * Math.sin(dx * 0.7 / s + 1));
    }
    if (E.furrow && Math.abs(y - L.browY) < 6 * s) h -= E.furrow * 0.7 * s * G(ax - 1.4 * s, y - (L.browY + 0.5 * s), 0.6 * s, 2 * s);
    return h;
  }

  /** One-off caches: static relief, per-pixel tint (o = o * A + B), hairline hair and glasses layers. */
  bake() { const it = this.bakeJob(); while (!it.next().done); }
  *bakeJob() {
    if (this.hs) return;
    const B = this.B, L = this.L, s = this.s, F = this.spec.face, W2 = B.w + 2, n = W2 * (B.h + 2);
    const hs = new Float32Array(n);
    for (let j = -1; j <= B.h; j++) {
      for (let i = -1; i <= B.w; i++) hs[(j + 1) * W2 + i + 1] = this.heightStatic(i + 0.5, j + 0.5);
      if ((j & 7) === 7) yield;
    }
    const N = B.w * B.h;
    this.kk = new Float32Array(N); this.tA = new Float32Array(N); this.tB = new Float32Array(N * 3); this.ee = new Float32Array(N); // r10-humans: ee
    this.lay = new Float32Array(N * 4); // hair + glasses over everything: rgb + alpha
    const o = new Float32Array(4), c = new Float32Array(4);
    // per pixel: the hairline and the fringe's hem (face px) at that point's head angle
    const P = this.P, st = this.hair.style, HL = new Float32Array(B.w * B.h), HM = new Float32Array(B.w * B.h);
    for (let j = 0; j < B.h; j++) {
      for (let i = 0; i < B.w; i++) {
        const A = this.angleAt(i + 0.5, j + 0.5), q = j * B.w + i;
        HL[q] = st === 'none' ? -1e9 : st === 'bald' ? (Math.abs(A) > 1.2 ? this.Y(hairlineAt(this.spec, P, A)) : -1e9) : this.Y(hairlineAt(this.spec, P, A));
        HM[q] = this.hem ? this.Y(this.hem(A)) : -1e9;
      }
      if ((j & 15) === 15) yield;
    }
    const sk = this.skin, buzz = st === 'buzz' || st === 'spiky';
    // r10-humans: the face's depth once per pixel (+ a 1 px margin), slopes from its neighbours (was five faceZ calls a
    // pixel); the tint accumulator and its colours made once (was a closure and arrays per pixel: half the bake was GC)
    const hd = this.head, zg = new Float32Array(W2 * (B.h + 2));
    for (let j = -1; j <= B.h; j++) {
      for (let i = -1; i <= B.w; i++) zg[(j + 1) * W2 + i + 1] = hd.faceZ(B.y1 - (j + 0.5) / B.dens, (i + 0.5) / B.dens + B.x0);
      if ((j & 15) === 15) yield;
    }
    const gs = B.dens / 2;
    let A = 1; const Bc = [0, 0, 0];
    const tint = (col, t) => { if (t <= 0.001) return; t = Math.min(1, t); A *= 1 - t; for (let m = 0; m < 3; m++) Bc[m] = Bc[m] * (1 - t) + col[m] * t; };
    const T_WARM = [210, 120, 110], T_BLUSH = [214, 108, 100], T_UNDER = [108, 82, 98], T_INNER = [118, 74, 70], T_BEARD = [92, 96, 112], T_STUB = [70, 72, 84], T_SHINE = [255, 240, 225];
    for (let j = 0; j < B.h; j++) for (let i = 0; i < B.w; i++) {
      if (i === 0 && (j & 7) === 7) yield;
      const x = i + 0.5, y = j + 0.5, dx = x - L.cx, ax = Math.abs(dx), q = j * B.w + i;
      // base: the same skin as the head's sides (paint.js headPx), mottled in clusters, a little lighter on the forehead
      let k = 0.9 * (1 + (vnoise(i * 0.3, j * 0.3, 21) - 0.5) * 0.05);
      k *= 1 + (vnoise(i * 0.12, j * 0.12, 31) - 0.5) * (F.makeup ? 0.025 : 0.05) + (h2(i, j, 31) - 0.5) * 0.012;
      k *= 1 + 0.035 * G(dx, y - (L.browY - 7 * s), L.hw * 0.5, 4 * s);
      k *= 1 - 0.08 * sstep(L.chinY - 3 * s, L.chinY + 0.5, y) * (0.6 + 0.4 * ax / L.hw);
      // shadow of the hair: under a fringe the forehead sits in its shade, a softer one just below any hairline
      const hy = HL[q], hem = HM[q];
      if (hem > hy + 0.5 && y > hy && y < hem + 2.5 * s) k *= 1 - 0.16 * sstep(hem + 2.5 * s, hem - 1 * s, y);
      if (y > hy + 1.5 * s && y < hy + 5 * s) k *= 1 - 0.07 * (1 - (y - hy - 1.5 * s) / (3.5 * s));
      // r10-humans: the same photo skin as the head's sides (paint.ts headPx), and towards the block's edge (where the head
      // turns away: the head's quads with nz < 0.64 are painted by headPx) everything face-specific fades into headPx's
      // plain skin, so the edge doesn't show as a seam
      const xm = x / B.dens + B.x0, ym = B.y1 - y / B.dens, zq = (j + 1) * W2 + i + 1, zm = zg[zq];
      const gx = (zg[zq + 1] - zg[zq - 1]) * gs, gy = (zg[zq - W2] - zg[zq + W2]) * gs;
      const nzf = 1 / Math.sqrt(1 + gx * gx + gy * gy), nyf = -gy * nzf, ee = sstep(0.92, 0.7, nzf);
      const pk = photoK('skin', xm, ym, zm, 0, 1, 0.5);
      k *= pk;
      if (ee > 0) k += (0.9 * (1 + (vnoise(i * 0.3, j * 0.3, 21) - 0.5) * 0.05) * pk * (nyf < -0.2 ? 0.82 + 0.18 * (1 + nyf) : 1) - k) * ee;
      this.ee[q] = ee;
      this.kk[q] = k;
      // tints as one affine map: start from 'identity' (A = 1, B = 0) and fold each over() into it
      A = 1; Bc[0] = Bc[1] = Bc[2] = 0;
      tint(T_WARM, 0.055); // warm, like the head's sides
      tint(T_BLUSH, (F.blush ?? 0.25) * 0.24 * G(ax - L.hw * 0.52, y - (L.eyeY + 6.5 * s), 5 * s, 3.6 * s) + 0.08 * G(dx, y - L.tipY, 2.6 * s, 2.2 * s));
      tint(T_UNDER, (0.07 + 0.05 * this.age) * G(ax - L.eyeX + 0.4 * s, y - (L.eyeY + L.eh * 0.6 + 2.2 * s), L.ew * 0.9, 1.7 * s)); // cool under the eyes
      tint(T_INNER, 0.08 * G(ax - L.eyeX + L.ew * 0.85, y - (L.eyeY - 0.6 * s), 1.8 * s, 2.4 * s)); // the inner corners by the bridge
      if (this.male || F.stubble) {
        // beard shadow over the jaw and the upper lip (stubble adds grain)
        const z = G(dx, y - (L.mouthY + 2 * s), L.mouthW * 1.5, 7 * s) * sstep(L.noseY + 0.5 * s, L.noseY + 2.2 * s, y) + 0.8 * sstep(L.hw * 0.62, L.hw * 0.86, ax) * sstep(L.noseY, L.mouthY, y);
        if (z > 0.05) tint(T_BEARD, clamp01(z) * (0.05 * this.male + (F.stubble || 0) * (0.12 + (h2(i, j, 77) > 0.55 ? 0.3 : 0.06))));
      }
      if (F.spots && this.age > 0.5 && h2(i, j, 91) > 0.988 && (y < L.browY - 2 * s || ax > L.hw * 0.5)) tint([150, 100, 72], 0.28);
      if (F.freckles && y > L.eyeY + 2 * s && y < L.noseY + 2 * s && ax < L.hw * 0.7 && h2(i, j, 92) > 0.93) tint([168, 102, 70], 0.36 * F.freckles);
      this.handLines(tint, x, y, dx, ax, i, j);
      const mk = F.makeup;
      if (mk?.blush) tint(mk.blush, 0.2 * G(ax - L.hw * 0.52, y - (L.eyeY + 6 * s), 5 * s, 3.5 * s));
      if (ee > 0) {
        A += (0.945 - A) * ee; Bc[0] += (0.055 * 210 - Bc[0]) * ee; Bc[1] += (0.055 * 120 - Bc[1]) * ee; Bc[2] += (0.055 * 110 - Bc[2]) * ee;
        if (F.stubble && ym < P.mouthY + 0.06 * P.hu) tint(T_STUB, ee * F.stubble * (0.14 + 0.24 * h2(i, j, 77)) * (nyf < -0.2 ? 1.2 : 1)); // (headPx's stubble)
      }
      if (st === 'bald' && ym > P.browY) {
        // r10-humans: the skull's shine, continuous with headPx's (it used to stop at the face block: the bald seam)
        const ny = -gy / Math.sqrt(gy * gy + 1);
        if (ny > 0.2) tint(T_SHINE, 0.16 * G(xm, zm - P.hcz - 0.02, 0.035, 0.04) * ny);
      }
      if (mk?.highlight) tint([255, 246, 236], mk.highlight * (0.5 * G(dx, y - (L.eyeY + 1 * s), 1.2 * s, 5 * s) + 0.6 * G(ax - L.eyeX, y - (L.eyeY + L.eh + 2.2 * s), L.ew * 0.7, 1 * s)));
      this.tA[q] = A; this.tB[q * 3] = Bc[0]; this.tB[q * 3 + 1] = Bc[1]; this.tB[q * 3 + 2] = Bc[2];
      // hair + glasses layer (painted over transparent black, alpha tracked separately)
      o[0] = o[1] = o[2] = 0; let a = 0;
      if (hy > -1e8 && y < hy + 2 * s) {
        // the hairline: fine hairs growing out of the skin, a ragged edge (single hairs and little tufts), then hair
        const tuft = h2(i >> 1, 3, 14) > 0.62 ? 0.5 : 0;
        const edge = (hy - y) / (1.3 * s) + 0.55 + tuft + (h2(i, j >> 1, 13) - 0.5) * 0.9;
        if (edge >= 0.25) {
          a = clamp01((edge - 0.25) * 1.8);
          if (buzz) {
            // cropped: the scalp shows through short dark hair
            const hc = this.hair.col, t = h2(i, j, 71) < 0.6 ? 0.8 : 0.55;
            c[0] = sk[0] + (hc[0] * 0.8 - sk[0]) * t; c[1] = sk[1] + (hc[1] * 0.8 - sk[1]) * t; c[2] = sk[2] + (hc[2] * 0.8 - sk[2]) * t;
          } else {
            hairPx(c, this.hair, i + Math.round(dx * 0.12 * (y - hy) / s), j, 0.9, 0.12 * G(dx, y - L.hairY + 10 * s, 14 * s, 6 * s));
            if (edge < 1.4) { const t = (1.4 - edge) * 0.35; c[0] += (sk[0] - c[0]) * t; c[1] += (sk[1] - c[1]) * t; c[2] += (sk[2] - c[2]) * t; } // the finest hairs at the edge
          }
          o[0] = c[0]; o[1] = c[1]; o[2] = c[2];
        }
      }
      if (F.mustache) {
        const mw = L.mouthW + 1.5 * s, u = dx / mw;
        if (Math.abs(u) < 1.05 && y > L.noseB + 1.0 * s + u * u * 2.2 * s && y < L.mouthY - 0.6 * s + Math.abs(u) * 2.4 * s - (Math.abs(u) < 0.12 ? 0.8 * s : 0)) {
          hairPx(c, this.hair, i, j, 0.85, 0.1);
          const t = 0.85 * sstep(1.05, 0.8, Math.abs(u)) * (h2(i, j, 61) > 0.15 ? 1 : 0.4);
          o[0] = o[0] * (1 - t) + c[0] * t; o[1] = o[1] * (1 - t) + c[1] * t; o[2] = o[2] * (1 - t) + c[2] * t; a = a + (1 - a) * t;
        }
      }
      if (this.spec.glasses) {
        c[0] = o[0]; c[1] = o[1]; c[2] = o[2]; c[3] = a;
        const ga = this.glassesPx(c, x, y);
        if (ga > 0) { o[0] = c[0]; o[1] = c[1]; o[2] = c[2]; a = ga; }
      }
      this.lay[q * 4] = o[0]; this.lay[q * 4 + 1] = o[1]; this.lay[q * 4 + 2] = o[2]; this.lay[q * 4 + 3] = a;
    }
    this.hs = hs;
  }

  /** Paint the face (or a sub-rect in face px) for expression params E (+ blink, lookX, lookY). */
  paint(E, r = null) {
    if (!this.hs) this.bake();
    const B = this.B, d = this.pix.d, W = this.pix.w, W2 = B.w + 2;
    const x0 = r ? Math.max(0, r[0] | 0) : 0, y0 = r ? Math.max(0, r[1] | 0) : 0;
    const x1 = r ? Math.min(B.w, Math.ceil(r[2])) : B.w, y1 = r ? Math.min(B.h, Math.ceil(r[3])) : B.h;
    const hb = this.hb, hw = x1 - x0 + 2, hs = this.hs;
    for (let j = y0 - 1; j <= y1; j++) for (let i = x0 - 1; i <= x1; i++) hb[(j - y0 + 1) * hw + (i - x0 + 1)] = hs[(j + 1) * W2 + i + 1] + this.heightDyn(i + 0.5, j + 0.5, E);
    const o = this.o, skin = this.skin, kk = this.kk, tA = this.tA, tB = this.tB, lay = this.lay;
    for (let j = y0; j < y1; j++) for (let i = x0; i < x1; i++) {
      const x = i + 0.5, y = j + 0.5, q = j * B.w + i;
      const k0 = (j - y0 + 1) * hw + (i - x0 + 1);
      const gx = (hb[k0 + 1] - hb[k0 - 1]) * 0.5, gy = (hb[k0 + hw] - hb[k0 - hw]) * 0.5;
      const nl = 1 / Math.sqrt(gx * gx + gy * gy + 1);
      const dif = (-gx * LIGHT[0] + gy * LIGHT[1] + LIGHT[2]) * nl;
      const cav = (hb[k0 - 1] + hb[k0 + 1] + hb[k0 - hw] + hb[k0 + hw]) * 0.25 - hb[k0];
      const fe = 1 - this.ee[q]; // r10-humans: no relief at the block's edge
      shadeInto(o, skin, kk[q] * (1 + (dif - DIF0) * 0.85 * fe) * (1 - Math.max(0, cav) * 0.05 * fe), 0.25 + 0.03 * fe);
      o[3] = 255;
      const A = tA[q];
      if (A < 0.999) { o[0] = o[0] * A + tB[q * 3]; o[1] = o[1] * A + tB[q * 3 + 1]; o[2] = o[2] * A + tB[q * 3 + 2]; }
      this.mouth(o, x, y, E);
      this.brows(o, x, y, i, j, E);
      this.eye(o, x, y, 1, E); this.eye(o, x, y, -1, E);
      const a = lay[q * 4 + 3];
      if (a > 0) { o[0] += (lay[q * 4] - o[0]) * a; o[1] += (lay[q * 4 + 1] - o[1]) * a; o[2] += (lay[q * 4 + 2] - o[2]) * a; }
      const p = ((B.y + j) * W + B.x + i) * 4;
      d[p] = q8(o[0]); d[p + 1] = q8(o[1]); d[p + 2] = q8(o[2]); d[p + 3] = 255;
    }
    // the 1px gutter around the block repeats the edge
    if (!r || x0 === 0 || y0 === 0 || x1 === B.w || y1 === B.h) this.gutter();
    this.pix.dirty = true;
    return [B.x + x0 - 1, B.y + y0 - 1, x1 - x0 + 2, y1 - y0 + 2];
  }

  gutter() {
    const B = this.B, d = this.pix.d, W = this.pix.w;
    const cp = (sx, sy, dx, dy) => { const a = ((B.y + sy) * W + B.x + sx) * 4, b = ((B.y + dy) * W + B.x + dx) * 4; d[b] = d[a]; d[b + 1] = d[a + 1]; d[b + 2] = d[a + 2]; d[b + 3] = d[a + 3]; };
    for (let i = -1; i <= B.w; i++) { const c = Math.max(0, Math.min(B.w - 1, i)); cp(c, 0, i, -1); cp(c, B.h - 1, i, B.h); }
    for (let j = 0; j < B.h; j++) { cp(0, j, -1, j); cp(B.w - 1, j, B.w, j); }
  }

  /** Brows: tapered brush strokes (full at the head, thinning to the tail), hairs slanting up and out. */
  brows(o, x, y, i, j, E) {
    const L = this.L, s = this.s;
    if (y < L.browY - 7 * s || y > L.browY + 5 * s) return;
    const side = x >= L.cx ? 1 : -1, u = (x - L.cx) * side;
    const u0 = L.browIn - (E.furrow || 0) * 1.0 * s, u1 = L.browOut;
    const t = (u - u0) / (u1 - u0);
    if (t < -0.08 || t > 1.08) return;
    const br = (E.brow || 0) * s, inn = (E.inner || 0) * s;
    const yIn = L.browY + 0.9 * s - br * 0.85 - inn + (E.furrow || 0) * 0.7 * s - this.browInner + this.browTilt * 0.4;
    const yPk = L.browY - L.browArch - br - this.browTilt * 0.4, yOut = L.browY + 1.3 * s - br * 0.7 - inn * 0.25 - this.browTilt + this.browInner * 0.5;
    const tc = Math.max(0, Math.min(1, t));
    const yc = tc < 0.64 ? lerp(yIn, yPk, Math.sin(tc / 0.64 * Math.PI / 2)) : lerp(yPk, yOut, ((tc - 0.64) / 0.36) ** 1.3);
    const th = L.browTh * (tc < 0.14 ? lerp(0.78, 1.0, tc / 0.14) : lerp(1.0, 0.36, (tc - 0.14) / 0.86));
    const dist = Math.abs(y - yc);
    let a = sstep(th / 2 + 0.6, th / 2 - 0.4, dist) * sstep(-0.06, 0.12, t) * sstep(1.06, 0.86, t);
    if (a <= 0) return;
    // the hairs: strokes leaning up at the head of the brow, out along the tail; a ragged top edge on bushy brows
    const lean = lerp(0.2, 1.4, tc), stroke = Math.floor((u * 1.0 + (y - yc) * lean * side * 0 + (yc - y) * lean) / Math.max(1, s * 0.55));
    const hair = h2(stroke, side, 41), hj = this.bushy ? h2(i, j >> 1, 43) * 1.3 * s : 0;
    if (this.bushy && dist > th / 2 - 0.2 && dist < th / 2 + hj) a = Math.max(a, 0.62 * (hair > 0.45 ? 1 : 0));
    a *= (0.66 + hair * 0.4) * (0.55 + 0.45 * sstep(0, 0.22, t));
    const k = 0.78 + h2(i, j + 3, 42) * 0.34;
    const c = this.brow, bc = this.bc || (this.bc = [0, 0, 0]);
    bc[0] = c[0] * k; bc[1] = c[1] * k; bc[2] = c[2] * k;
    over(o, bc, Math.min(0.94, a));
  }

  /** One eye (side +1: the character's left). Almond opening, an upper lid that shades the eye and covers the top of the
   *  iris, a lash line heavier towards the outer corner, a lid crease, a soft lower lid. */
  eye(o, x, y, side, E) {
    const L = this.L, s = this.s, F = this.spec.face;
    const ecx = L.cx + side * L.eyeX, ecy = L.eyeY;
    const u = (x - ecx) * side, t = u / L.ew;
    if (t < -1.3 || t > 1.5 || Math.abs(y - ecy) > L.eh * 2.6 + 3 * s) return;
    const open = Math.max(0, (E.upper ?? 1) * this.lidK * (1 - (E.blink || 0)));
    const tc = Math.max(-1, Math.min(1, t));
    const yC = ecy - L.tilt * 0.5 * tc; // the corner line: outer corner higher
    const bump = (p) => { const w = tc < p ? 1 + p : 1 - p; const v = (tc - p) / w; return Math.max(0, 1 - v * v); };
    const up = bump(L.pk), lo = bump(L.pl);
    const yClosed = yC + L.eh * 0.3 * Math.sqrt(Math.max(0, 1 - tc * tc));
    const yTopOpen = yC - L.eh * Math.pow(up, 0.62);
    const top = yClosed + (yTopOpen - yClosed) * Math.min(open, 1.45);
    const bot = Math.max(top, yC + L.eh * 0.5 * Math.pow(lo, 0.8) * (1 - (E.lower || 0) * 0.5));
    const mk = F.makeup || {};
    const liner = (mk.liner || 0) * s * 0.7, lash = mk.lash || this.fLash || 0; // r10-humans: women's natural lashes
    const inside = t > -1 && t < 1 && y > top && y < bot + 0.2;
    if (inside && open > 0.08) {
      const ix = ecx + (E.lookX || 0), iy = ecy - 0.12 * L.eh + (E.lookY || 0) * 0.6 * s;
      const dxi = x - ix, dyi = y - iy, di = Math.sqrt(dxi * dxi + dyi * dyi), ir = L.ir;
      // the upper lid's shadow over the eye (deepest right under the lashes)
      const shade = 1 - 0.42 * clamp01(1 - (y - top) / Math.max(1.4, (bot - top) * 0.6));
      if (di < ir + 0.35) {
        const ic = this.iris, rim = sstep(ir * 0.62, ir + 0.15, di);
        const ang = Math.atan2(dyi, dxi), fib = 0.9 + 0.2 * h2(Math.floor((ang + 4) * 4), 7, 3);
        const lit = 0.88 + 0.42 * clamp01((dyi + ir * 0.2) / ir); // light pools in the lower iris
        const k = (1 - 0.5 * rim) * lit * fib * shade;
        o[0] = ic[0] * k; o[1] = ic[1] * k; o[2] = ic[2] * k;
        if (di < ir * 0.4) { o[0] = o[0] * 0.3 + 6; o[1] = o[1] * 0.3 + 5; o[2] = o[2] * 0.3 + 5; } // pupil
        if (di > ir - 0.3) { o[0] += (this.sclera[0] * shade - o[0]) * 0.25; o[1] += (this.sclera[1] * shade - o[1]) * 0.25; o[2] += (this.sclera[2] * shade - o[2]) * 0.25; }
        // a small soft catchlight (the same for both eyes) keeps the eye alive
        // r10-humans: a round specular catch-light (soft edged, upper left of the pupil) and a faint second one below
        if (open > 0.45) {
          const cr = Math.max(0.75, ir * 0.22), dc = Math.hypot(x - (ix - ir * 0.34), y - (iy - ir * 0.34));
          if (dc < cr + 0.6) over(o, [252, 250, 246], 0.92 * clamp01((cr + 0.6 - dc) / 1.1));
          const dc2 = Math.hypot(x - (ix + ir * 0.3), y - (iy + ir * 0.42));
          if (dc2 < 0.9) over(o, [236, 238, 240], 0.28 * (1 - dc2 / 0.9));
        }
      } else {
        const sc = this.sclera, corner = Math.pow(Math.abs(tc), 3), k = (0.95 - corner * 0.24) * shade;
        o[0] = sc[0] * k; o[1] = sc[1] * k; o[2] = sc[2] * k;
        if (t < -0.8) over(o, [206, 140, 132], 0.75); // caruncle
      }
      // a hooded lid: a fold of skin over the top of the eye
      if (this.hood && open > 0.2 && y < top + L.eh * 0.26 * sstep(-0.9, 0.2, t)) { const sk = this.skin; o[0] = sk[0] * 0.78; o[1] = sk[1] * 0.7; o[2] = sk[2] * 0.68; }
    }
    if (this.deep && t > -1.2 && t < 1.3 && y < top && y > top - 4 * s) over(o, [80, 52, 50], 0.14 * (1 - (top - y) / (4 * s)));
    if (this.hood && t > -0.6 && t < 1.15 && Math.abs(y - (top - 0.6 * s - L.eh * 0.15)) < 0.55 * s) over(o, LINE, 0.5);
    // the upper lash line: thin at the inner corner, full from the middle out, a small flick past the outer corner
    const lw = (open < 0.08 ? 1.0 : 0.9 + 0.75 * sstep(-0.5, 0.75, t)) * Math.max(1, s * 0.6) * this.ink * (side > 0 ? 1 : 0.94) + liner;
    if (t > -1.0 && t < 1.04 && y <= top + 0.5 && y > top - lw) over(o, this.lash, t < -0.78 ? 0.45 : open < 0.08 ? 0.75 : 0.92);
    if (open >= 0.08 && t >= 0.92 && t < 1.18 + lash * 0.3) { const yw = top - (t - 0.92) * (0.8 + lash) * s; if (Math.abs(y - yw) < 0.5 + liner * 0.3) over(o, this.lash, 0.7); }
    if (lash > 0 && t > 0.1 && t < 0.95 && y < top - lw + 0.2 && y > top - lw - 0.9 * s && h2(Math.floor(x), Math.floor(y), 55) < lash * 0.55) over(o, this.lash, 0.75);
    // lower lid: a light rim under the eye, a faint line on its outer half
    if (t > -0.85 && t < 1 && open > 0.08) {
      if (y > bot && y < bot + 0.9) over(o, mk.lower ? this.lash : [238, 214, 204], mk.lower ? 0.8 : 0.16);
      else if (y >= bot + 0.9 && y < bot + 1.8 && t > -0.1) over(o, [104, 64, 58], 0.2 * sstep(-0.1, 0.8, t));
    }
    // the lid above: its crease (double lids) or a soft shadow (mono lids), eye shadow
    if (t > -0.9 && t < 1.1 && y < top - lw && y > top - lw - 3.6 * s) {
      const gap = top - lw - y;
      // r10-humans: the lid's rounded edge over the eyeball catches the light, the socket above it shades
      if (open > 0.2) { over(o, [252, 226, 212], 0.13 * clamp01(1 - gap / (1.3 * s)) * sstep(-0.95, -0.4, t) * sstep(1.1, 0.7, t)); over(o, [96, 60, 56], 0.1 * G(gap - 2.6 * s, 0, 1.0 * s, 1)); }
      if (mk.shadow) over(o, mk.shadow, 0.38 * (1 - gap / (3.6 * s)));
      if (F.lid !== 'mono' && open > 0.3 && Math.abs(gap - (1.5 * s * Math.min(1, open) + 0.4)) < 0.5 && t > -0.5) over(o, LINE, 0.34 + 0.1 * this.ink);
      else if (F.lid === 'mono' && gap < 1.6 * s) over(o, [120, 80, 72], 0.07);
    }
    // (crow's feet: handLines)
  }

  /** The mouth: a cupid's-bow upper lip in shade, a fuller lower lip catching the light, the dark line between. */
  mouth(o, x, y, E) {
    const L = this.L, s = this.s;
    const mw = L.mouthW * (E.mouthW || 1);
    const u = (x - L.cx) / mw;
    if (u < -1.35 || u > 1.35 || y < L.mouthY - 6 * s || y > L.mouthY + 9 * s) return;
    const uc = Math.max(-1, Math.min(1, u)), sh = Math.max(0, 1 - uc * uc), au = Math.abs(u);
    const corner = ((E.corner || 0) + this.mCorner) * s;
    const yLine = L.mouthY - corner * uc * uc + 0.25 * s * (E.sneer || 0) * (1 - sh) - this.smirk * s * Math.max(0, uc) ** 2;
    const open = (E.open || 0) * s * Math.pow(sh, 0.5 + (E.round || 0) * 0.35);
    const yT = yLine - open * 0.34, yB = yLine + open * 0.66;
    // upper lip: two peaks of the cupid's bow either side of a dip, thinning to the corners
    const upTh = L.lipU * Math.pow(sh, 0.42) * (1 - (0.22 + 0.2 * this.bow) * G(u, 0, 0.11, 1) + (0.14 + 0.12 * this.bow) * G(au - 0.27, 0, 0.12, 1)) * (E.corner > 1 ? 0.85 : 1);
    const loTh = L.lipL * Math.pow(sh, 0.6);
    const lip = this.lip;
    if (y > yT - upTh - 0.6 && y < yT + 0.2 && au < 1.02) {
      const a = sstep(yT - upTh - 0.6, yT - upTh + 0.5, y) * (1 - 0.6 * sstep(0.78, 1.02, au));
      // r10-humans: volume: the upper lip turns down into shadow towards the line, its top edge (the vermilion border) lit
      const v = clamp01((y - (yT - upTh)) / Math.max(0.8, upTh)), lk = 0.9 - 0.2 * v;
      over(o, [lip[0] * lk, lip[1] * (lk - 0.08), lip[2] * (lk - 0.06)], a * 0.88);
    } else if (y > yT - upTh - 1.5 && y <= yT - upTh - 0.6 && au < 0.9) over(o, [255, 238, 226], 0.1 * sh); // the lit rim above it
    if (y > yB - 0.2 && y < yB + loTh + 0.6 && au < 0.98) {
      const a = sstep(yB + loTh + 0.6, yB + loTh - 0.6, y) * (1 - 0.65 * sstep(0.72, 0.98, au));
      // r10-humans: the lower lip's fullness: a soft highlight on its upper half, shading off towards its lower edge
      const hi = G(u * 1.2, (y - (yB + loTh * 0.38)) / Math.max(0.6, loTh * 0.45), 0.36, 1), v = clamp01((y - yB) / Math.max(0.8, loTh));
      const lk = 1.0 + hi * 0.24 - 0.14 * sstep(0.55, 1.0, v) - 0.08 * sstep(0.25, 0, v);
      over(o, [lip[0] * lk, lip[1] * (lk - 0.03), lip[2] * (lk - 0.02)], a * 0.84);
    }
    // the shadow under the lower lip
    const yl = yB + loTh + 0.6;
    if (y > yl && y < yl + 1.6 * s && au < 0.8) over(o, [120, 72, 66], 0.16 * (1 - (y - yl) / (1.6 * s)) * sh);
    if (open > 0.6 && y > yT - 0.2 && y < yB + 0.2 && au < 0.98) {
      // inside of the mouth: teeth, tongue, dark
      const depth = clamp01((y - yT) / Math.max(1, yB - yT));
      o[0] = 52; o[1] = 20; o[2] = 24;
      if (E.teeth && y < yT + 1.5 * s && au < 0.78) { const k = 0.92 - au * 0.26; o[0] = 232 * k; o[1] = 224 * k; o[2] = 210 * k; }
      else if (open > 3 * s && depth > 0.6) { o[0] = 152; o[1] = 64; o[2] = 68; }
      if (y < yT + 0.6) { o[0] *= 0.8; o[1] *= 0.8; o[2] *= 0.8; }
    } else if (Math.abs(y - yLine - 0.15) < 0.6 && au < 1.02) {
      // closed: the line between the lips, darkest in the middle and at the corners
      over(o, [66, 30, 30], Math.min(0.92, (0.6 + 0.22 * (1 - sh) + 0.1 * G(u, 0, 0.3, 1)) * this.ink));
    }
    if (au > 0.94 && au < 1.14 && Math.abs(y - yLine) < 0.9) over(o, [98, 54, 50], 0.36); // the corners
  }

  /**
   * Hand-painted marks that don't move with the expression (folded into the static tint): the nose's highlight, the
   * creases round its wings and its shadow on the cheek, under-eye bags, forehead lines, crow's feet, smile lines,
   * jowls, a dimple, moles. Brown, a little uneven (each stroke wobbles and fades along its length).
   */
  handLines(tint, x, y, dx, ax, i, j) {
    const L = this.L, s = this.s, wr = this.wr, ink = this.ink, kid = this.P.kid;
    // the nose: a highlight down the bridge on the lit side, the warm tip, the creases round the wings, its shadow
    if (y > L.noseT && y < L.tipY + 0.5 * s && dx > -0.3 * s && dx < Math.max(1.0 * s, L.bridgeW * 0.7)) tint([255, 238, 224], 0.07 * sstep(L.noseT, L.noseT + 4 * s, y));
    for (const sd of [-1, 1]) {
      const wx = L.cx + sd * (L.noseW + 0.2 * s), wd = Math.abs(Math.hypot((x - wx) * 0.9, y - (L.tipY + 0.2 * s)) - 1.5 * s);
      if (wd < 0.45 * s && y > L.tipY - 1.6 * s && y < L.tipY + 0.6 * s && (x - L.cx) * sd > L.noseW * 0.7) tint(LINE, 0.14 * ink); // r10-humans: the wings are modelled: only a soft upper crease
    }
    tint([112, 66, 58], 0.12 * G(dx + L.noseW + 1.4 * s, y - (L.tipY + 0.8 * s), 1.8 * s, 2.6 * s)); // the nose's shadow away from the light
    if (Math.abs(y - (L.mouthY + L.lipL + 2.2 * s)) < 0.45 * s && ax < L.mouthW * 0.45) tint(LINE, 0.12 * ink); // under the lower lip
    if (kid && !wr) return this.marks(tint, x, y, i, j);
    // under-eye bags: one or two soft curved strokes under each eye
    const bags = this.bags;
    if (bags > 0.05) for (const sd of [-1, 1]) {
      const ex = L.cx + sd * L.eyeX, u = (x - ex) / (L.ew * 1.05);
      if (Math.abs(u) < 0.95) {
        const yb = L.eyeY + L.eh * 0.6 + 1.8 * s + (1 - u * u) * 1.5 * s;
        if (Math.abs(y - yb) < 0.42 * s) tint(LINE, 0.26 * bags * (1 - u * u) * ink);
        if (bags > 0.5 && Math.abs(y - yb - 1.7 * s) < 0.38 * s && Math.abs(u) < 0.7) tint(LINE, 0.14 * bags * ink);
        if (y < yb && y > yb - 2.2 * s) tint([120, 84, 92], 0.06 * bags);
      }
    }
    if (wr <= 0.02) return this.marks(tint, x, y, i, j);
    // forehead lines: two or three long wobbly strokes, broken in places
    // r10-humans: soft creases at full resolution (a shaded groove under a lit fold, long gentle waves, fading out at
    // the ends and in places) instead of hard inked squiggles
    for (let k = 0; k < (wr > 0.6 ? 3 : 2); k++) {
      const yl = L.browY - (4.2 + k * 2.6) * s + (dx * dx) / (L.hw * L.hw) * 1.6 * s + (vnoise(x * 0.06 / s, 10 + k, 57) - 0.5) * 1.3 * s;
      const d = y - yl, w0 = L.hw * (0.62 - k * 0.08);
      if (Math.abs(d) < 1.6 * s && ax < w0) {
        const fade = sstep(0.22, 0.48, vnoise(x * 0.05 / s, k, 70)) * (1 - sstep(w0 * 0.7, w0, ax));
        tint([128, 82, 70], 0.24 * wr * ink * fade * G(d, 0, 0.3 * s, 1));
        tint([255, 238, 226], 0.1 * wr * fade * G(d + 0.8 * s, 0, 0.45 * s, 1));
      }
    }
    // crow's feet: three short strokes fanning from each outer eye corner
    if (wr > 0.25) for (const sd of [-1, 1]) {
      const cx = L.cx + sd * (L.eyeX + L.ew * 1.15), cy = L.eyeY - 0.2 * s, u = (x - cx) * sd;
      if (u > 0 && u < 3.4 * s) for (const sl of [-0.55, 0, 0.5]) if (Math.abs(y - cy - sl * u) < 0.36 * s) tint(LINE, 0.34 * wr * (1 - u / (3.4 * s)) * ink);
    }
    // smile lines (nose wing to past the mouth corner) and, older, jowl lines down from the corners
    for (const sd of [-1, 1]) {
      const t0 = (y - (L.tipY + 0.5 * s)) / (L.mouthY + 3 * s - L.tipY);
      if (t0 > 0 && t0 < 1) {
        const xl = L.cx + sd * (L.noseW + 1.4 * s + t0 * (L.mouthW * 0.7)) + (vnoise(y * 0.08 / s, 20 + sd, 57) - 0.5) * 0.8 * s;
        // r10-humans: a soft fold (shaded groove, lit cheek above it), not an inked line
        if (Math.abs(x - xl) < 1.4 * s) {
          const a = Math.sin(Math.PI * Math.min(1, t0 * 1.1));
          tint([128, 82, 70], (0.1 + 0.22 * wr) * a * ink * G(x - xl, 0, 0.36 * s, 1));
          tint([255, 236, 224], 0.06 * a * G(x - xl - sd * 0.9 * s, 0, 0.5 * s, 1));
        }
      }
      if (wr > 0.5) {
        const t1 = (y - (L.mouthY + 1.5 * s)) / (L.chinY - L.mouthY - 3 * s);
        const xj = L.cx + sd * (L.mouthW * 1.08 + t1 * 0.8 * s);
        if (t1 > 0 && t1 < 1 && Math.abs(x - xj) < 1.2 * s) tint([128, 82, 70], 0.16 * wr * (1 - t1) * ink * G(x - xj, 0, 0.34 * s, 1));
      }
    }
    return this.marks(tint, x, y, i, j);
  }

  /** Moles and a dimple / cheek line from the face type. */
  marks(tint, x, y) {
    const L = this.L, s = this.s, F = this.spec.face;
    for (const m of F.moles || []) {
      const mx = L.cx + m[0] * L.hw * 0.86, my = L.chinY - m[1] * this.hud, d = Math.hypot(x - mx, y - my);
      if (d < 0.85 * s) tint([80, 48, 40], 0.8);
      else if (d < 1.35 * s) tint([120, 78, 62], 0.16);
    }
    if (F.cheekLine) {
      const sd = (this.spec.seed || 1) % 2 ? 1 : -1, cx = L.cx + sd * (L.mouthW + 2.4 * s), cy = L.mouthY - 0.5 * s;
      if (Math.abs(Math.hypot((x - cx) * 1.4, y - cy) - 1.5 * s) < 0.38 * s && (x - cx) * sd < 0.6 * s) tint([120, 70, 62], 0.26 * F.cheekLine);
    }
  }

  /** Glasses into the layer colour c (alpha c[3]); returns the new alpha. */
  glassesPx(c, x, y) {
    const g = this.spec.glasses, L = this.L, s = this.s;
    const side = x >= L.cx ? 1 : -1;
    const gx = L.cx + side * L.eyeX, gy = L.eyeY + 0.5 * s;
    const hwG = L.ew + 3.0 * s, hhG = L.eh + (g.kind === 'round' ? 4.0 : 3.0) * s;
    const dx = (x - gx) / hwG, dy = (y - gy) / hhG;
    const r = g.kind === 'round' ? Math.sqrt(dx * dx + dy * dy) : Math.pow(Math.pow(Math.abs(dx), 4) + Math.pow(Math.abs(dy), 4), 0.25);
    const th = (g.thick || 1) / Math.min(hwG, hhG), fc = g.col;
    const put = (col, t) => { c[0] += (col[0] - c[0]) * t; c[1] += (col[1] - c[1]) * t; c[2] += (col[2] - c[2]) * t; c[3] = c[3] + (1 - c[3]) * t; };
    if (r < 1 - th) {
      if (g.kind === 'sun') { put([26, 24, 30], 0.86); put([120, 110, 140], 0.25 * clamp01(1 - (y - gy + hhG) / (hhG * 1.2))); }
      else { put([190, 215, 230], 0.06); if (Math.abs((x - gx) + (y - gy) * 0.9 + hwG * 0.3) < 0.7 && dy < 0.2) put([255, 255, 255], 0.18); }
    } else if (r < 1 + th * 0.4) put(fc, 0.95);
    else if (g.kind === 'horn' && dy < -0.15 && r < 1 + th * (0.4 + 2.2 * clamp01(-dy - 0.15))) put(fc, 0.95); // the heavy browline of a horn-rim
    if (Math.abs(y - (gy - hhG * 0.45)) < 0.6 && Math.abs(x - L.cx) < L.eyeX - hwG + 0.5) put(fc, 0.9);
    if (Math.abs(y - (gy - hhG * 0.55)) < 0.6 && Math.abs(x - L.cx) > L.eyeX + hwG - 0.3) put(fc, 0.9);
    return c[3];
  }

  /** Quick placeholder: plain skin with dark eye / brow / mouth hints (no relief), shown until the real paint runs. */
  paintFlat() {
    const B = this.B, L = this.L, d = this.pix.d, W = this.pix.w, sk = this.skin, hc = this.hair.col, P = this.P;
    // the hairline on a coarse 4 px grid (instant)
    const noHair = this.hair.style === 'none' || this.hair.style === 'bald', gw = (B.w >> 2) + 2, gh = (B.h >> 2) + 2, gl = new Float32Array(gw * gh);
    if (!noHair) for (let gj = 0; gj < gh; gj++) for (let gi = 0; gi < gw; gi++) gl[gj * gw + gi] = this.Y(hairlineAt(this.spec, P, this.angleAt(gi * 4 + 2, gj * 4 + 2)));
    for (let j = -1; j <= B.h; j++) for (let i = -1; i <= B.w; i++) {
      const x = i + 0.5, y = j + 0.5, ax = Math.abs(x - L.cx);
      let c = [sk[0] * 0.9, sk[1] * 0.9, sk[2] * 0.9];
      if (!noHair && y < gl[Math.max(0, j >> 2) * gw + Math.max(0, i >> 2)]) c = hc;
      else if (Math.abs(y - L.eyeY) < L.eh * 0.5 && Math.abs(ax - L.eyeX) < L.ew * 0.6) c = [52, 38, 34];
      else if (Math.abs(y - L.mouthY) < 0.8 && ax < L.mouthW * 0.8) c = this.lip;
      const p = ((B.y + j) * W + B.x + i) * 4;
      d[p] = c[0]; d[p + 1] = c[1]; d[p + 2] = c[2]; d[p + 3] = 255;
    }
    this.pix.dirty = true;
  }

  /** Face-pixel rects for partial repaints. */
  eyeRect() { const L = this.L, s = this.s; return [L.cx - L.eyeX - L.ew * 1.8, L.browY - 7 * s, L.cx + L.eyeX + L.ew * 1.8, L.eyeY + L.eh * 2.6 + 3 * s]; }
  mouthRect() { const L = this.L, s = this.s; return [L.cx - L.mouthW * 1.6, L.noseY - 1 * s, L.cx + L.mouthW * 1.6, L.mouthY + 10 * s]; }
}
