// @ts-nocheck
// r10-humans: ported from the author's current Gacha Garage (gg-latest src/people/acc.js, Dec 3) + BUSHED's own pieces
// (coat tails, the parka's hood, the axe on the tool bone, modelled moustaches and beards): see bushAcc / facialHair.
// Garment and accessory geometry: skirts, aprons, wide trousers, loose socks, bags, backpacks, props.
// Painted by paint.js (mat 'acc' + part name). Props that only appear in gestures sit on their own bones
// (prop / box) and are hidden by scaling those bones to zero.
import { seg } from './body';
import { ptube, vtube } from './anatomy';
import { headShape } from './blocky';
import { torsoFront, torsoAt } from './bodyTypes'; // r10-humans: torsoAt

export function accSegments(spec, P, J) {
  const S = [], H = P.H, hu = P.hu;
  const add = (part, bone, y0, y1, b, t, o) => { const x = seg(part, bone, 'acc', y0, y1, b, t, o); S.push(x); return x; };
  const lx = P.hipX, tw = P.thighX;
  // --- skirts (on the skirt bone, which follows the thighs)
  const sk = spec.bottom.kind === 'skirt' ? spec.bottom.cut : null;
  if (sk && false) { // (skirts are smooth tubes now: anatomy.js)
    const hem = { pleated: P.kneeY + 0.075 * H, pencil: P.kneeY - 0.02 * H, long: P.kneeY - 0.13 * H, mini: P.hipY - 0.085 * H }[sk];
    const flare = { pleated: 1.3, pencil: 0.98, long: 1.3, mini: 1.22 }[sk];
    const yh = P.hipY - 0.01 * H, top = [0, -0.001 * H, P.waistX * 1.08, P.waistZ * 1.1], hip = [0, -0.003 * H, P.hipsX * 1.07, P.hipsZ * 1.12];
    add('skirtUp', 'skirt', yh, P.pelvisY + 0.016 * H, hip, top, { ch: 0.4, caps: 'top' });
    add('skirt', 'skirt', hem, yh, [0, -0.005 * H, P.hipsX * flare, P.hipsZ * (flare + 0.12)], hip, { ch: 0.4, caps: 'bot', dens: 0.9 });
  }
  if (spec.legs === 'loosesocks' && false) add('loosesock', 'shinL', P.ankleY - 0.004 * H, P.ankleY + 0.11 * H, [lx, 0.002 * H, tw * 0.62, tw * 0.68], [lx, -0.002 * H, tw * 0.58, tw * 0.62], { ch: 0.4, mirror: true, caps: 'top' });
  if (spec.bottom.kind === 'tobi' && false) { // (tobi and wide trousers are part of the leg tubes now: anatomy.js)
    add('tobiThigh', 'thighL', P.kneeY - 0.02 * H, P.hipY + 0.02 * H, [lx + 0.006 * H, 0.004 * H, tw * 1.32, tw * 1.36], [lx + 0.004 * H, -0.002 * H, tw * 1.08, tw * 1.1], { ch: 0.4, mirror: true, caps: 'none' });
    add('tobiShin', 'shinL', P.ankleY + 0.075 * H, P.kneeY + 0.03 * H, [lx, 0.002 * H, tw * 0.62, tw * 0.66], [lx + 0.005 * H, 0.003 * H, tw * 1.3, tw * 1.34], { ch: 0.4, mirror: true, caps: 'none' });
  }
  if (spec.bottom.wide && false) add('wideShin', 'shinL', P.ankleY + 0.01 * H, P.kneeY + 0.02 * H, [lx, 0.002 * H, tw * 0.86, tw * 0.9], [lx, 0, tw * 0.74, tw * 0.78], { ch: 0.38, mirror: true, caps: 'bot' });
  for (const a of spec.acc) {
    const k = a.kind;
    if (k === 'apron') {
      // (tied under a belly: its top stands off the body as far as it does on the average body)
      const yt = P.pelvisY + 0.004 * H, out = P.avg ? Math.max(0, torsoFront(P, yt) - torsoFront(P.avg, yt) - (P.waistZ - P.avg.waistZ)) : 0;
      S.push(...apronShell(P, P.kneeY + 0.02 * H, yt, out)); // r10-humans: a cloth shell (was a flat board), its waist tie
    }
    else if (k === 'briefcase' || k === 'handbag' || k === 'ecobag') {
      const [w, h, d] = k === 'briefcase' ? [0.21, 0.29, 0.045] : k === 'handbag' ? [0.13, 0.2, 0.05] : [0.17, 0.34, 0.06];
      const x = P.shX + 0.01 * H, top = P.tipY + 0.02;
      add(k, 'handL', top - h - 0.04, top - 0.04, [x, 0.01, d, w], [x, 0.01, d * 0.92, w * (k === 'ecobag' ? 1.05 : 0.98)], { ch: k === 'briefcase' ? 0.2 : 0.3 });
      add(k + 'Handle', 'handL', top - 0.045, top + 0.005, [x, 0.01, 0.006, w * 0.35], null, { dens: 2 });
      if (a.leek) {
        // a leek poking out of the bag: white shaft, the green leaves fanning at the top
        const b = [x, top - 0.1, -w * 0.4], d = [0, Math.cos(0.3), -Math.sin(0.3)];
        const at = (t) => [b[0], b[1] + d[1] * t, b[2] + d[2] * t];
        S.push(ptube({ part: 'leek', mat: 'acc', N: 8, lodMinN: 9, dens: 1.3, meta: { kind: 'leek' } }, [
          { c: at(0), s: { hx: 0.012, hzF: 0.012, hzB: 0.012 }, w: [['handL', 1]] }, { c: at(0.14), s: { hx: 0.014, hzF: 0.014, hzB: 0.014 }, w: [['handL', 1]] },
          { c: at(0.22), s: { hx: 0.02, hzF: 0.012, hzB: 0.012 }, w: [['handL', 1]] }, { c: at(0.34), s: { hx: 0.032, hzF: 0.008, hzB: 0.008 }, w: [['handL', 1]] },
          { c: at(0.37), s: { hx: 0, hzF: 0, hzB: 0 }, w: [['handL', 1]] }], [0, 0, 1]));
      }
    } else if (k === 'shoulderbag' || k === 'tote') {
      const sd = a.side || 1, big = k === 'tote' || a.school;
      const [w, h, d] = big ? [0.17, 0.3, 0.06] : [0.12, 0.17, 0.045];
      const x = sd * (P.hipsX + d + 0.008), y1 = P.hipY + (big ? 0.12 : 0.08) * H;
      J.bag = [sd * P.chestTopX * 0.75, P.neckBase, 0];
      add(k, 'bag', y1 - h, y1, [x, -0.01, d, w], [x, -0.01, d * 0.9, w * 0.96], { ch: 0.25, dens: 1.2 });
    } else if (k === 'camera') {
      J.bag = [0, P.neckBase + 0.01 * H, 0.02];
      const z = P.chestZ + P.bust + Math.max(0, (P.pec || 0) - 0.003 * H) + 0.045, y = P.bustY - 0.01 * H;
      add('camera', 'bag', y - 0.04, y + 0.045, [0, z, 0.065, 0.035], null, { ch: 0.2, dens: 1.6 });
      add('lens', 'bag', y - 0.032, y + 0.028, [0, z + 0.05, 0.028, 0.03], null, { ch: 0.45, dens: 1.6, rot: { p: [0, y, z + 0.05], e: [Math.PI / 2, 0, 0] } });
    } else if (k === 'backpack' || k === 'randoseru') {
      const rs = k === 'randoseru';
      const y0 = rs ? P.waistY - 0.03 * H : P.waistY - 0.05 * H, y1 = rs ? P.shoulderY + 0.015 * H : P.shoulderY - 0.01 * H;
      const zb = -P.chestZ - (P.hump || 0) * 0.85, d = rs ? 0.1 : 0.085, w = rs ? 0.12 : 0.15;
      add(k, 'chest', y0, y1, [0, zb - d, w, d], [0, zb - d + 0.01, w * 0.95, d * 0.9], { ch: rs ? 0.25 : 0.35 });
      if (!rs) add('packPocket', 'chest', y0 + 0.01, y0 + (y1 - y0) * 0.5, [0, zb - 2 * d - 0.02, w * 0.7, 0.03], [0, zb - 2 * d - 0.01, w * 0.68, 0.025], { ch: 0.4 });
      if (a.poster) add('poster', 'chest', y1 - 0.05, y1 + 0.22, [w * 0.55, zb - d * 0.8, 0.022, 0.022], null, { ch: 0.5, rot: { p: [w * 0.55, y1, zb - d], e: [-0.2, 0, -0.25] } });
    } else if (k === 'cane') {
      // a walking stick: a round shaft from the ground up into the fist, the crook over the top of the hand
      const x = P.shX + 0.004 * H, z = 0.03, top = P.tipY + 0.04, r = 0.0105, R = 0.045;
      const path = [{ c: [x, 0.004, z], s: { hx: 0, hzF: 0, hzB: 0 } }, { c: [x, 0.012, z], s: { hx: r * 1.25, hzF: r * 1.25, hzB: r * 1.25 } }, { c: [x, 0.04, z], s: { hx: r * 1.2, hzF: r * 1.2, hzB: r * 1.2 } },
        { c: [x, 0.05, z], s: { hx: r, hzF: r, hzB: r } }, { c: [x, top * 0.5, z], s: { hx: r, hzF: r, hzB: r } }, { c: [x, top, z], s: { hx: r, hzF: r, hzB: r } }];
      for (let i = 1; i <= 6; i++) { const t = (i / 6) * Math.PI; path.push({ c: [x, top + Math.sin(t) * R * 0.8, z + R - Math.cos(t) * R], s: { hx: r, hzF: r, hzB: r } }); }
      path.push({ c: [x, top - 0.02, z + 2 * R], s: { hx: r * 0.9, hzF: r * 0.9, hzB: r * 0.9 } }, { c: [x, top - 0.026, z + 2 * R], s: { hx: 0, hzF: 0, hzB: 0 } });
      for (const p of path) { p.w = [['handL', 1]]; p.s.p = 2; }
      S.push(ptube({ part: 'cane', mat: 'acc', N: 8, lodMinN: 9, dens: 1.4, meta: { kind: 'cane', col: a.col, top } }, path, [0, 0, 1]));
    } else if (k === 'towel') {
      // a towel round the neck: a soft roll that sits on the shoulders, both ends hanging down the chest
      const nx = hu * 0.225, nz = hu * 0.22, y0 = P.neckBase - 0.022 * H, y1 = P.neckBase + 0.018 * H;
      S.push(vtube({ part: 'towel', mat: 'acc', N: 10, lodMinN: 8, dens: 1.0, meta: { kind: 'towel' } }, [y0, y0 + 0.008 * H, (y0 + y1) / 2, y1 - 0.006 * H, y1], (y) => {
        const t = (y - y0) / (y1 - y0), b = Math.sin(Math.PI * Math.min(1, Math.max(0, t))) ** 0.5;
        return { hx: nx * (1.3 + 0.55 * b), hzF: nz * (1.25 + 0.5 * b), hzB: nz * (1.3 + 0.55 * b), cz: -0.012 * H, p: 2.2, mod: (x, z, a) => { const r = Math.hypot(x, z) || 1, d = 0.002 * H * Math.sin(a * 7 + t * 4); return [x / r * d, z / r * d]; } };
      }, () => [['chest', 1]]));
      for (const sx of [-1, 1]) {
        const x = sx * 0.05, zt = P.chestZ * 0.62 + 0.014 * H, zb = P.chestZ + P.bust + Math.max(0, (P.pec || 0) * (1 + (P.shape?.pecUp || 0)) - 0.003 * H) + 0.012 * H;
        S.push(ptube({ part: 'towelEnd', mat: 'acc', N: 4, lodMinN: 9, dens: 1.0, meta: { kind: 'towel' } }, [
          { c: [x, P.neckBase - 0.004 * H, zt - 0.01 * H], s: { hx: 0.032, hzF: 0.006, hzB: 0.006, p: 6 }, w: [['chest', 1]] },
          { c: [x * 1.05, (P.neckBase + P.bustY) / 2, (zt + zb) / 2], s: { hx: 0.033, hzF: 0.006, hzB: 0.006, p: 6 }, w: [['chest', 1]] },
          { c: [x * 1.12, P.bustY + 0.02 * H, zb], s: { hx: 0.034, hzF: 0.006, hzB: 0.006, p: 6 }, w: [['chest', 1]] }], [0, 0, 1]));
      }
    } else if (k === 'mask' || k === 'cigar' || k === 'beard') S.push(...faceGear(spec, P, a));
    else if (k === 'pouch') add('pouch', 'hips', P.hipY - 0.01 * H, P.pelvisY - 0.005 * H, [P.hipsX * 0.62, P.hipsZ + 0.022, 0.05, 0.025], null, { ch: 0.35, dens: 1.3 });
  }
  // gesture props: phone / camera in the right hand, a parcel for 'carry'
  const cam = spec.acc.some((a) => a.kind === 'camera');
  const p = J.prop;
  if (cam) add('propCam', 'prop', p[1] - 0.04, p[1] + 0.04, [p[0], p[2], 0.06, 0.033], null, { ch: 0.2, dens: 1.6 });
  // (r10-humans: no phone in the bush: BUSHED's gestures never show one, and its atlas space goes to the person)
  const b = J.box;
  add('parcel', 'box', b[1] - 0.11, b[1] + 0.11, [0, b[2], 0.18, 0.14], null, { ch: 0.06, dens: 0.25 });
  S.push(...bushAcc(spec, P, J, add)); // r10-humans
  S.push(...facialHair(spec, P)); // r10-humans
  return S;
}

// ------------------------------------------------------------------ face gear (modelled round the head, painted: paint.js)
/** The point of the head surface `off` metres out at angle a (0 = front, +PI/2 = own left) and height y, pushed out over
 *  the deepest of the face between y0 and y1 (so a mask clears the nose and the chin). */
function faceArc(head, a, y0, y1, off) {
  let best = null;
  for (let i = 0; i <= 4; i++) { const p = head.at(a, y0 + (y1 - y0) * (i / 4)); if (!best || p[2] > best[2]) best = p; }
  const s = head.sec((y0 + y1) / 2), dx = best[0], dz = best[2] - s.cz, l = Math.hypot(dx, dz) || 1;
  return [best[0] + (dx / l) * off, (y0 + y1) / 2, best[2] + (dz / l) * off];
}
/**
 * A cloth face mask over the nose and mouth (pleated, ear loops, a hole for a cigar), a cigar, a white beard (chin beard
 * and sideburns): smooth tubes on the head bone, painted like the rest of the person ('acc' + part).
 */
function faceGear(spec, P, a) {
  const hu = P.hu, head = headShape(spec, P), out = [], W = [['head', 1]];
  const nose = 0.085 * hu; // how far the nose stands off the face
  if (a.kind === 'mask') {
    // stacked crescents (outer face / inner face) from under the chin up over the nose: snug on the cheeks, draped in a
    // straight slope from the nose tip down to the chin, a little narrower towards the ear loops
    const y0 = P.chin - 0.05 * hu, y1 = P.noseY + 0.1 * hu, A = 1.22, n = 14, th = 0.008 * hu, rings = [];
    const tipY = P.noseY + 0.01 * hu;
    const depth = (ang, y) => {
      const f = Math.cos(ang) ** 4;
      const surf = 0.007 * hu + nose * f * 0.75 * Math.max(0, 1 - Math.abs(y - tipY) / (0.16 * hu));
      if (y >= tipY) return surf;
      const k = (tipY - y) / (tipY - P.chin); // the drape: from the nose tip's stand-off down to the chin's
      return Math.max(surf, (0.007 * hu + nose * f * 0.75) * (1 - k) + 0.012 * hu * k);
    };
    const NY = 9;
    for (let j = 0; j < NY; j++) {
      const v = j / (NY - 1), y = y0 + (y1 - y0) * v, outer = [], inner = [], s0 = head.sec(Math.max(P.chin + 0.01 * hu, y));
      for (let i = 0; i <= n; i++) {
        const t = i / n, ang = (-A + 2 * A * t) * (1 - 0.12 * (Math.abs(v - 0.5) * 2) ** 2);
        const yy = Math.max(P.chin + 0.015 * hu, y), base = head.at(ang, yy);
        const dx = base[0], dz = base[2] - s0.cz, l = Math.hypot(dx, dz) || 1;
        let d = depth(ang, y);
        if (y < P.chin + 0.015 * hu) d += (P.chin + 0.015 * hu - y) * 0.6; // tucked under the chin
        const tuck = v < 0.12 ? (0.12 - v) * 0.25 * hu : 0;
        outer.push([base[0] + (dx / l) * (d - tuck), y, base[2] + (dz / l) * (d - tuck)]);
        inner.push([base[0] + (dx / l) * Math.max(0.002 * hu, d - th - tuck), y, base[2] + (dz / l) * Math.max(0.002 * hu, d - th - tuck)]);
      }
      const pts = [...outer, ...inner.reverse()];
      rings.push({ pts, c: [0, y, s0.cz], w: W });
    }
    out.push({ tube: true, closed: true, part: 'mask', mat: 'acc', N: rings[0].pts.length, lodMinN: 8, rings, dens: 1.4, meta: { kind: 'mask', y0, y1, col: a.col } });
    // ear loops: from the mask's top and bottom corners back to the ear
    for (const sy of [1, -1]) {
      const yy = (y0 + y1) / 2 + sy * (y1 - y0) * 0.34, e0 = head.at(A * 0.98, yy, depth(A, yy) - th * 0.5);
      const ear = head.at(Math.PI / 2 + 0.18, (P.earTop + P.earBot) / 2 + sy * 0.035 * hu, 0.01 * hu);
      const pts = [e0, [(e0[0] + ear[0]) / 2 + 0.004 * hu, (yy + ear[1]) / 2, (e0[2] + ear[2]) / 2], ear];
      out.push(ptube({ part: 'maskLoop', mat: 'acc', N: 4, lodMinN: 9, dens: 1.2, mirror: true, meta: { kind: 'mask' } }, pts.map((c) => ({ c, s: { hx: 0.003 * hu, hzF: 0.003 * hu, hzB: 0.003 * hu, p: 2 }, w: W })), [0, 1, 0]));
    }
  } else if (a.kind === 'cigar') {
    // from the mouth (through the mask's hole) out to the right and a little down; 12 cm, a gold band near the lips
    const m = head.at(0, P.mouthY + 0.01 * hu), r = 0.0075, L = 0.13, d = [-0.36, -0.12, 0.92], dl = Math.hypot(...d);
    const u = d.map((x) => x / dl), b = [m[0] - 0.012 * hu, m[1], m[2] - 0.01];
    const at = (t) => [b[0] + u[0] * L * t, b[1] + u[1] * L * t, b[2] + u[2] * L * t];
    const rr = [[0, 0.82], [0.03, 1], [0.5, 1.04], [0.94, 1], [0.985, 0.92], [1, 0]];
    out.push(ptube({ part: 'cigar', mat: 'acc', N: 8, lodMinN: 9, dens: 2.2, meta: { kind: 'cigar', L } }, rr.map(([t, k]) => ({ c: at(t), s: { hx: r * k, hzF: r * k, hzB: r * k, p: 2 }, w: W })), [0, 1, 0]));
    a.tip = at(1.02);
  } else if (a.kind === 'beard') {
    // the chin beard showing under a mask: a full, rounded tuft hanging from the jaw
    const zc = head.at(0, P.chin + 0.04 * hu)[2], top = P.chin + 0.12 * hu, bot = P.chin - 0.3 * hu;
    out.push(vtube({ part: 'beard', mat: 'acc', N: 12, lodMinN: 8, dens: 1.2, meta: { kind: 'beard', col: a.col, top, bot } }, [bot, bot + 0.05 * hu, bot + 0.14 * hu, P.chin - 0.06 * hu, P.chin + 0.04 * hu, top], (y) => {
      const t = (y - bot) / (top - bot), w = Math.sin(Math.min(1, t * 1.15) * Math.PI * 0.5) ** 0.7;
      return { hx: (0.07 + 0.25 * w) * hu * (t > 0.85 ? 1 - (t - 0.85) * 2.5 : 1), hzF: 0.13 * hu * w + 0.004, hzB: 0.2 * hu * w + 0.004, cz: zc - 0.16 * hu + 0.03 * hu * t, p: 2.2 };
    }, () => W));
  }
  return out;
}

// ------------------------------------------------------------------ r10-humans: BUSHED's own pieces
const W1 = (b) => [[b, 1]];
const WB = (a, b, t) => (t <= 0.001 ? W1(a) : t >= 0.999 ? W1(b) : [[a, 1 - t], [b, t]]); // r10-humans

/**
 * r10-humans: a shop apron's skirt as a thin curved shell: wrapped round the front of the hips at the waist tie, falling
 * to a gentler curve at the hem (it hangs in front of the thighs, not round them), the edges rolled closed.
 * Same footprint and part name ('apron', painted by paint.ts) as GG's slab.
 */
function apronShell(P, yb, yt, out) {
  // r10-humans: cloth, not a board: soft vertical folds that open up towards the hem (flat where it is gathered under
  // the tie), a hem that dips with them, a little flare; 30 points across so the folds read in silhouette
  const H = P.H, th = 0.0028 * H, M = 30, rings = [], ph = (P.seed || 0) * 0.37;
  const T = [0, 0.02, 0.1, 0.2, 0.32, 0.45, 0.58, 0.7, 0.8, 0.88, 0.95, 1];
  const rip = (s, t) => {
    const g = Math.pow(1 - t, 1.25) * (1 - 0.35 * s * s);
    return 0.0105 * H * g * (Math.sin(s * Math.PI * 2.3 + 0.6 + ph) * 0.75 + Math.sin(s * Math.PI * 4.1 + 1.9 + ph) * 0.35);
  };
  const at = (t, s, side) => {
    const w = (P.hipsX * 1.0 + ((P.waistX * 1.06 + (P.bellyW || 0)) - P.hipsX) * t ** 2) * (1 + 0.06 * (1 - t) ** 2);
    // (clear of the thighs when the knees bend; under a belly the cloth falls from the belly's front, so the hem stands out too)
    const z0 = P.hipsZ + 0.02 * H + out * 0.6 + (P.belly || 0) * 0.35;
    const zf = z0 + (P.waistZ + 0.014 * H + out - z0) * t ** 2;
    const wrap = 0.3 + 0.62 * t; // how far round the sides it curls: gentle at the hem, round the hips at the tie
    const u = Math.max(0.0, 1 - (wrap * s) ** 2), z = zf * (1 - wrap + wrap * Math.sqrt(u));
    // the curve's normal (in x, z) for the thickness
    const dz = zf * wrap * (-(wrap ** 2) * s) / Math.max(0.05, Math.sqrt(u)) / w, nl = Math.hypot(dz, 1);
    const nx = -dz / nl, nz = 1 / nl, r = rip(s, t);
    return [s * w + side * nx * th * 0.5 + nx * r * 0.4, z + side * nz * th * 0.5 + nz * r];
  };
  const yOf = (t, s) => yb + (yt - yb) * t - (t < 0.05 ? 0.35 * Math.max(0, rip(s, 0)) * (1 - t / 0.05) : 0);
  const ring = (t, k) => {
    const pts = [];
    for (let i = 0; i <= M; i++) { const s = -1 + (2 * i) / M, [x, z] = at(t, s, k); pts.push([x, yOf(t, s), z]); }
    for (let i = M; i >= 0; i--) { const s = -1 + (2 * i) / M, [x, z] = at(t, s, -k); pts.push([x, yOf(t, s), z]); }
    return pts;
  };
  const wt = (t) => (t > 0.9 ? [['skirt', 0.5], ['hips', 0.5]] : t > 0.7 ? [['skirt', 0.8], ['hips', 0.2]] : W1('skirt'));
  rings.push({ pts: ring(0, 0), c: [0, yb, 0], w: wt(0), keep: true });
  for (const t of T) rings.push({ pts: ring(t, 1), c: [0, yb + (yt - yb) * t, 0], w: wt(t), keep: t === 0 || t === 0.45 || t === 1 });
  rings.push({ pts: ring(1, 0), c: [0, yt, 0], w: wt(1), keep: true });
  // (the painter shades the folds: ridges lit, the hollows between them in shadow)
  const ripAt = (x, y) => { const t = Math.max(0, Math.min(1, (y - yb) / (yt - yb))), w = P.hipsX + ((P.waistX * 1.06 + (P.bellyW || 0)) - P.hipsX) * t ** 2; return rip(Math.max(-1, Math.min(1, x / w)), t) / (0.0105 * H); };
  const S = [{ tube: true, closed: true, part: 'apron', mat: 'acc', N: rings[0].pts.length, lodMinN: 99, rings, dens: 0.9, meta: { kind: 'apron', ripAt } }];
  // the waist tie: a cloth band round the waist over the apron's gathered top, a knot at the back, two tails hanging
  const ta = torsoAt(P), y0 = yt - 0.011 * H, y1 = yt - 0.001 * H, ym = (y0 + y1) / 2;
  const [thx, thz, tcz] = ta(ym), aw = P.waistX * 1.06 + (P.bellyW || 0);
  // (clear of the clothes over the torso: shirts and knits add their ease to the torso's own section)
  const front = Math.max(P.waistZ + 0.014 * H + out + th + 0.003 * H, tcz + thz + 0.012 * H + (P.belly || 0) * 0.5);
  const hx = Math.max(thx + 0.012 * H, aw + th + 0.003 * H), backZ = tcz - thz - 0.011 * H, cz = (front + backZ) / 2;
  const band = (y) => { const e = Math.abs(y - ym) / ((y1 - y0) / 2), k = 1 - 0.0025 * H / hx * e * e; return { hx: hx * k, hzF: (front - cz) * k, hzB: (cz - backZ) * k, cz, p: 3.2 }; };
  // r10-humans: the band, knot and tails' tops move with the torso under them (the torso's own weights at that height:
  // hips into spine into chest), not with the hips alone: bending over a counter left the band floating off the back
  const tw = (y: number) => (y < P.pelvisY + 0.02 * H ? WB('hips', 'spine', (y - P.pelvisY + 0.03 * H) / (0.05 * H)) : y < P.waistY - 0.025 * H ? W1('spine')
    : y < P.waistY + 0.03 * H ? WB('spine', 'chest', (y - P.waistY + 0.025 * H) / (0.055 * H)) : W1('chest'));
  S.push(vtube({ part: 'apronTie', mat: 'acc', N: 32, lodMinN: 99, dens: 1.1, meta: { kind: 'apronTie' } }, [y0, y0 + 0.0025 * H, ym, y1 - 0.0025 * H, y1], band, () => tw(ym)));
  const kz = backZ - 0.004 * H, kr = 0.009 * H;
  S.push(vtube({ part: 'apronTie', mat: 'acc', N: 12, lodMinN: 99, dens: 1.1, meta: { kind: 'apronKnot' } }, [ym - kr, ym - kr * 0.6, ym, ym + kr * 0.6, ym + kr], (y) => {
    const e = Math.min(1, Math.abs(y - ym) / kr), k = Math.sqrt(Math.max(0.02, 1 - e * e));
    return { hx: 0.013 * H * k, hzF: 0.006 * H * k, hzB: 0.005 * H * k, cz: kz, p: 2.2 };
  }, () => tw(ym)));
  for (const sx of [-1, 1]) {
    const path = [];
    for (let i = 0; i <= 5; i++) {
      const t = i / 5, len = (sx > 0 ? 0.15 : 0.12) * H;
      path.push({ c: [sx * (0.006 * H + 0.022 * H * Math.sin(t * 1.4)), ym - 0.004 * H - len * t, kz - 0.0015 * H - 0.008 * H * t * t], s: { hx: 0.0085 * H * (1 - 0.15 * t), hzF: 0.0011 * H, hzB: 0.0011 * H }, w: t < 0.3 ? tw(ym) : W1('skirt') });
    }
    S.push(ptube({ part: 'apronTie', mat: 'acc', N: 8, box: 0.5, lodMinN: 99, dens: 1.1, meta: { kind: 'apronTail' } }, path, [0, 0, -1]));
  }
  return S;
}
/**
 * Long coats (parka, mackinaw, chore coat) get a tail below the hips that rides on the skirt bone (it swings with the
 * thighs), the parka a hood down on the shoulders; the axe sits in the right fist on the tool bone (shown by 'chop').
 */
function bushAcc(spec, P, J, add) {
  const S = [], H = P.H, hu = P.hu, O = spec.outer;
  if (O && (O.kind === 'parka' || O.kind === 'mackinaw' || O.kind === 'chore')) {
    const hem = O.kind === 'parka' ? P.kneeY + 0.1 * H : O.kind === 'mackinaw' ? P.kneeY + 0.15 * H : P.kneeY + 0.17 * H;
    const fl = O.kind === 'parka' ? 1.24 : 1.17, yh = P.hipY - 0.01 * H, yt = P.hipY + 0.035 * H;
    const k0 = 1 + (O.kind === 'parka' ? 0.07 : 0.04);
    S.push(vtube({ part: 'coatTail', mat: 'acc', N: 16, box: 0.35, lodMinN: 99, dens: 0.95, meta: { kind: 'coat', hem, yt } }, [hem, (hem + yh) / 2, yh, yt], (y) => {
      const t = Math.max(0, Math.min(1, (yh - y) / (yh - hem)));
      const kx = y > yh ? k0 : k0 + (fl - k0) * t;
      return { hx: P.hipsX * kx + 0.004 * H, hzF: P.hipsZ * (kx + 0.06) + (P.belly || 0) * 0.6 + 0.004 * H, hzB: P.hipsZ * (kx + 0.1) + 0.004 * H, cz: -0.004 * H, p: 2.3 };
    }, (y) => (y > yh ? [['skirt', 0.5], ['hips', 0.5]] : W1('skirt'))));
  }
  if (O && O.kind === 'parka') {
    // the hood, down: a soft roll lying round the back of the neck and on the shoulders
    const path = [], n = 8, y = P.neckBase - 0.004 * H, R = hu * 0.36;
    for (let i = 0; i <= n; i++) {
      const a = -1.75 + (i / n) * 3.5, sag = 0.03 * H * Math.cos(a / 2) ** 2;
      path.push({ c: [Math.sin(a) * R * 1.05, y - sag * 0.3 + 0.01 * H * (1 - Math.abs(a) / 1.75), -Math.cos(a) * R * 0.95 - 0.012 * H], s: { hx: 0.045 * hu + 0.06 * hu * Math.cos(a / 2) ** 2, hzF: 0.05 * hu + 0.05 * hu * Math.cos(a / 2) ** 2, hzB: 0.05 * hu + 0.05 * hu * Math.cos(a / 2) ** 2, p: 2 }, w: W1('chest') });
    }
    S.push(ptube({ part: 'hood', mat: 'acc', N: 10, lodMinN: 8, dens: 1.0, meta: { kind: 'hood' } }, path, [0, 1, 0]));
  }
  const tl = J.tool;
  if (tl) {
    // the handle runs through the fist along +z (thumb side), the head at the far end, edge down (-y)
    const hl = 0.7 * H / 1.72, z0 = tl[2] - 0.18 * H / 1.72, r = 0.0125;
    const path = [0, 0.04, 0.5, 0.9, 0.97, 1].map((t, i) => ({ c: [tl[0], tl[1], z0 + hl * t], s: { hx: i === 0 || i === 5 ? r * 0.7 : r * (t > 0.9 ? 1.15 : 1), hzF: r * 1.3, hzB: r * 1.3, p: 2.2 }, w: W1('tool') }));
    S.push(ptube({ part: 'axeHandle', mat: 'acc', N: 8, lodMinN: 9, dens: 0.5, meta: { kind: 'axe' } }, path, [0, 1, 0]));
    add('axeHead', 'tool', tl[1] - 0.11, tl[1] + 0.03, [tl[0], z0 + hl - 0.03, 0.008, 0.035], [tl[0], z0 + hl - 0.025, 0.014, 0.03], { ch: 0.3, dens: 0.6 });
  }
  return S;
}

/**
 * Facial hair as shaped geometry on the head bone (painted by paint.js accPx, parts 'stache' / 'fullBeard'):
 *  - a moustache: a tapered roll along the upper lip that follows the face (the walrus: thick, wide, its ends drooping
 *    past the mouth corners);
 *  - a beard: a shell over the jaw from the sideburns round under the chin, thick at the chin and thin up the cheeks,
 *    hanging a little below the jaw; the mouth and the cheeks above the beard line are cut away by the painter (alpha).
 */
function facialHair(spec, P) {
  const F = spec.face || {}, out = [], hu = P.hu, W = W1('head');
  const beard = F.beard || 0, st = F.mustache;
  if (!beard && !st) return out;
  const head = headShape(spec, P);
  const col = spec.hair.grey ? [236, 234, 228] : spec.hair.col;
  if (st) {
    // a moustache: two wings from the philtrum out over the mouth corners, full in the middle of each wing, tapering
    // to their tips; a walrus droops past the corners and hides the upper lip
    const walrus = st === 'walrus';
    const A = walrus ? 0.66 : 0.5, n = 14, path = [];
    const y0 = P.mouthY + (walrus ? 0.055 : 0.06) * hu;
    for (let i = 0; i <= n; i++) {
      const t = i / n, a = -A + 2 * A * t, e = Math.abs(t - 0.5) * 2;
      const droop = (walrus ? 0.11 : 0.03) * hu * e ** 2.4;
      const y = y0 - droop + (walrus ? 0.012 : 0.006) * hu * Math.sin(Math.PI * e) - 0.006 * hu * (1 - e) ** 4; // a soft dip at the philtrum
      const body = Math.sin(Math.PI * Math.min(1, 0.08 + e * 0.92)) ** 0.6 * (1 - 0.25 * (1 - e) ** 6);
      const tip = e > 0.96 ? 0.25 : 1;
      const thick = ((walrus ? 0.03 : 0.016) * body + 0.004) * hu * tip;
      const tall = ((walrus ? 0.06 : 0.03) * body + 0.006) * hu * tip;
      const p = head.at(a, y, thick * 0.85 + 0.006 * hu);
      path.push({ c: p, s: { hx: thick, hzF: tall * 0.55, hzB: tall, p: 2.4 }, w: W });
    }
    out.push(ptube({ part: 'stache', mat: 'acc', N: 10, lodMinN: 9, dens: 1.6, meta: { kind: 'stache', col, walrus } }, path, [0, 1, 0]));
  }
  if (beard > 0.25) {
    // stacked crescents from below the chin up to the cheek line, as GG's face mask is built
    const full = beard > 0.7, A = full ? 1.62 : 1.45, n = 16, NY = 9;
    const yLo = P.chin - (full ? 0.2 : 0.1) * hu, yHi = full ? P.noseY + 0.02 * hu : P.mouthY + 0.03 * hu;
    const rings = [];
    for (let j = 0; j < NY; j++) {
      const v = j / (NY - 1), y = yLo + (yHi - yLo) * v, outer = [], inner = [];
      const yy = Math.max(P.chin + 0.012 * hu, y), s0 = head.sec(yy);
      for (let i = 0; i <= n; i++) {
        const t = i / n, ang = -A + 2 * A * t, base = head.at(ang, yy);
        const dx = base[0], dz = base[2] - s0.cz, l = Math.hypot(dx, dz) || 1;
        const front = Math.cos(ang) ** 2;
        // thick at the chin, thin over the cheeks and up to the sideburns; below the jaw it hangs and rounds under
        let d = (0.012 + (full ? 0.05 : 0.03) * front * (1 - 0.6 * v)) * hu;
        if (y < P.chin + 0.012 * hu) { const k = (P.chin + 0.012 * hu - y) / (P.chin + 0.012 * hu - yLo); d += 0.04 * hu * k * front; }
        let bx = base[0], bz = base[2];
        if (y < P.chin + 0.012 * hu) { // under the jaw: pulled in towards the throat, the tip of the beard rounded
          const k = (P.chin + 0.012 * hu - y) / (P.chin + 0.012 * hu - yLo);
          bx *= 1 - 0.55 * k ** 1.5; bz = s0.cz + (bz - s0.cz) * (1 - 0.25 * k) - 0.02 * hu * k;
        }
        outer.push([bx + (dx / l) * d, y, bz + (dz / l) * d]);
        inner.push([bx + (dx / l) * 0.002 * hu, y, bz + (dz / l) * 0.002 * hu]);
      }
      rings.push({ pts: [...outer, ...inner.reverse()], c: [0, y, s0.cz], w: W });
    }
    out.push({ tube: true, closed: true, part: 'fullBeard', mat: 'acc', N: rings[0].pts.length, lodMinN: 8, rings, dens: 1.25, meta: { kind: 'fullBeard', col, yLo, yHi, A, full } });
  }
  return out;
}
