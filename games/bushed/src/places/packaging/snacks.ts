// r12-snacks: five snacks of the Kettle Lake country and the counter and floor displays that sell them, on their own
// atlas (public/assets/textures/packaging/snack_*.jpg, drawn by tools/snacks.py through tools/make_snacks.py on the
// same dielines this file folds). Every brand is the game's own; every mascot a public-domain picture of the cryptid
// it is named for (see CREDITS.md, Packaging).
//
//   snk_gumberoo   Gumberoo "Tout garni / All Dressed" ripple chips, 200 g pillow bag: puffed film, crimped seals
//   snk_sasquatch  Sasquatch maple-caramel peanut bar, 85 g: a paper band over gold foil, the foil's folded ends
//   snk_hodag      Hodag smoked pepperoni stick, 50 g: flow-wrapped, its ends pinched flat, the fin down the back
//   snk_squonk     Larmes de Squonk / Squonk Tears sour blueberry drops, 45 g: a tuck-end carton
//   snk_brumes     Brumes maple cream soda, 355 mL: a necked aluminium can, printed body, the lid and its tab
//   snkd_*         the displays: Gumberoo wire floor rack, three counter trays, a cut-down case of Brumes
//
// Sizes in millimetres in, metres out; products stand on y = 0 and face +Z. The items register themselves here (this
// module is imported by goods.ts, which products.ts imports, before GEN_PRODUCTS is read).
import * as THREE from 'three';
import { Mesher, V, defineMat, boxAt } from '../kit';
import { applyPixelTex, type TexOpts } from '../../gfx/tex';
import { crunchTexture } from '../../gfx/crunch';
import { storedQuality } from '../../game/quality';
import { addItems, ITEMS, type ItemDef } from '../../game/items';
import { envLit } from './mats';
import { SNACK_RECTS, SNACK_MM, SNACK_SIZE } from './snack_atlas';

const MM = 0.001;
type UV = [number, number];
type Builder = (ms: Mesher) => void;

// ------------------------------------------------------------------------------------------------ the catalogue
export const SNACK_ITEMS: Record<string, ItemDef> = {
  snk_gumberoo: {
    id: 'snk_gumberoo', name: 'Gumberoo chips, all dressed', price: 4, mass: 0.22, model: 'gen:snk_gumberoo', pocket: true,
    desc: 'Croustilles du Brûlé, 200 g, kettle cooked: ketchup, vinegar, barbecue and onion all at once. The Gumberoo on the bag eats anything. So will you.',
    food: { kcal: 1140, houndTreat: 0.5 },
  },
  snk_sasquatch: {
    id: 'snk_sasquatch', name: 'Sasquatch bar', price: 2, mass: 0.09, model: 'gen:snk_sasquatch', pocket: true,
    desc: 'The big bar of the north: milk chocolate, maple caramel, roasted peanuts. 85 g, in gold foil under a purple band.',
    food: { kcal: 420 },
  },
  snk_hodag: {
    id: 'snk_hodag', name: 'Hodag pepperoni stick', price: 2, mass: 0.055, model: 'gen:snk_hodag', pocket: true,
    desc: 'Fumoir Gagnon, Lac-Kettle: a 50 g stick of maple-smoked pepperoni, extra hot. The thing on the wrapper would eat it, wrapper and all.',
    food: { kcal: 230, houndTreat: 1 },
  },
  snk_squonk: {
    id: 'snk_squonk', name: 'Squonk Tears', price: 2, mass: 0.05, model: 'gen:snk_squonk', pocket: true,
    desc: 'Larmes de Squonk: sour wild-blueberry hard candies, 45 g. The box has a maze on the back.',
    food: { kcal: 180 },
  },
  snk_brumes: {
    id: 'snk_brumes', name: 'Brumes maple cream soda', price: 2, mass: 0.38, model: 'gen:snk_brumes', pocket: true,
    desc: 'Breuvages du Lac-des-Brumes: cream soda made with real maple syrup, 355 mL. Look at the can: something long lies in the dunes.',
    food: { kcal: 180, drink: true },
  },
};
{
  const add: Record<string, ItemDef> = {};
  for (const [k, v] of Object.entries(SNACK_ITEMS)) if (!ITEMS[k]) add[k] = { ...v };
  addItems(add);
}
export const SNACK_IDS = Object.keys(SNACK_ITEMS);

// ------------------------------------------------------------------------------------------------ material, uv
let matsDone = false;
function qualityHigh(): boolean {
  let q: string | null = null;
  try { q = new URLSearchParams(location.search).get('quality'); } catch { /* no location */ }
  q = q ?? storedQuality() ?? 'high';
  return q === 'high' || q === 'ultra';
}

let texs: THREE.Texture[] = [];
/** a snack atlas texture whose fetch is tried again if it fails (a store's worth of models loading at once can run a
 *  browser out of sockets, and a packet that never got its label renders black) */
function snackTex(path: string, o: TexOpts, crunch = true): THREE.Texture {
  const t = applyPixelTex(new THREE.Texture(), o);
  const get = (n: number): void => {
    new THREE.ImageLoader().load(`assets/textures/${path}`, (img) => { t.image = img; t.needsUpdate = true; }, undefined,
      () => { if (n < 8) setTimeout(() => get(n + 1), 1200 * (n + 1)); });
  };
  get(0);
  return crunch ? crunchTexture(t) : t;
}

/** resolves once the snack atlas images have arrived (or after 40 s), so a place can wait for them before it shows */
export function snackTexReady(): Promise<void> {
  ensureSnackMats();
  const t0 = performance.now();
  return new Promise((res) => {
    const tick = (): void => {
      const ok = texs.every((t) => ((t.image as { width?: number } | null)?.width ?? 0) > 0);
      if (ok || performance.now() - t0 > 40000) res(); else setTimeout(tick, 100);
    };
    tick();
  });
}

/** 'snk': the snack atlas (2048 colour on high / ultra, 1024 below) + normal + roughness / metalness, store-lit;
 *  'snk_wire': the chromed wire of the chip rack */
export function ensureSnackMats(): void {
  if (matsDone) return;
  matsDone = true;
  const hi = qualityHigh();
  // r12-snacks (UPDATE 1): the labels are set in pixel-art type on the atlas's texel grid, so the colour map always
  // magnifies Nearest (crisp type at arm's length) and is never resampled by the crunch; normal / ORM stay crunched
  const map = snackTex(hi ? 'packaging/snack_2k.jpg' : 'packaging/snack_1k.jpg', { aniso: 8, nearest: true }, false);
  const normal = snackTex('packaging/snack_n.jpg', { srgb: false, aniso: 4 });
  const orm = snackTex('packaging/snack_orm.jpg', { srgb: false, aniso: 4 });
  texs = [map, normal, orm];
  defineMat('snk', envLit(new THREE.MeshStandardMaterial({
    name: 'snack', map, normalMap: normal, normalScale: new THREE.Vector2(1.15, 1.15), roughnessMap: orm, metalnessMap: orm, roughness: 1, metalness: 1,
  }), 0.45, 0.9));
  defineMat('snk_wire', envLit(new THREE.MeshStandardMaterial({ name: 'snack_wire', color: 0x9aa0a6, roughness: 0.32, metalness: 0.9 }), 0.4, 1.0));
}

/** millimetres in a snack piece (x from its left, y from its top) -> atlas uv */
function sp(key: string): { w: number; h: number; uv: (x: number, y: number) => UV } {
  const r = SNACK_RECTS[key], m = SNACK_MM[key];
  if (!r || !m) throw new Error(`no snack piece ${key}`);
  const S = SNACK_SIZE;
  return { w: m[0], h: m[1], uv: (x, y) => [(r[0] + (x / m[0]) * r[2]) / S, 1 - (r[1] + (y / m[1]) * r[3]) / S] };
}

/** a parametric sheet: pos(u, v) in mm, uv(u, v); normals by central differences; `flip` turns the winding */
function sheet(ms: Mesher, mat: string, nu: number, nv: number, pos: (u: number, v: number) => THREE.Vector3, uv: (u: number, v: number) => UV, flip = false): void {
  const P: THREE.Vector3[][] = [], N: THREE.Vector3[][] = [], T: UV[][] = [];
  for (let j = 0; j <= nv; j++) {
    P.push([]); T.push([]);
    for (let i = 0; i <= nu; i++) { P[j].push(pos(i / nu, j / nv).multiplyScalar(MM)); T[j].push(uv(i / nu, j / nv)); }
  }
  for (let j = 0; j <= nv; j++) {
    N.push([]);
    for (let i = 0; i <= nu; i++) {
      const du = P[j][Math.min(nu, i + 1)].clone().sub(P[j][Math.max(0, i - 1)]);
      const dv = P[Math.min(nv, j + 1)][i].clone().sub(P[Math.max(0, j - 1)][i]);
      const n = du.cross(dv);
      if (n.lengthSq() < 1e-18) n.set(0, 0, 1);
      N[j].push(n.normalize().multiplyScalar(flip ? -1 : 1));
    }
  }
  for (let j = 0; j < nv; j++) {
    for (let i = 0; i < nu; i++) {
      const a: [number, number] = [j, i], b: [number, number] = [j, i + 1], c: [number, number] = [j + 1, i + 1], d: [number, number] = [j + 1, i];
      const t = (p: [number, number], q: [number, number], r: [number, number]) =>
        ms.tri(mat, P[p[0]][p[1]], P[q[0]][q[1]], P[r[0]][r[1]], N[p[0]][p[1]], N[q[0]][q[1]], N[r[0]][r[1]], T[p[0]][p[1]], T[q[0]][q[1]], T[r[0]][r[1]]);
      if (flip) { t(a, c, b); t(a, d, c); } else { t(a, b, c); t(a, c, d); }
    }
  }
}

/** a flat quad of a piece's sub-rect (mm), corners a (left-bottom), b (right-bottom), c (right-top), d (left-top) */
function quadPiece(ms: Mesher, key: string, a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, d: THREE.Vector3, x0: number, y0: number, x1: number, y1: number, mat = 'snk'): void {
  const p = sp(key);
  ms.quad(mat, a.clone().multiplyScalar(MM), b.clone().multiplyScalar(MM), c.clone().multiplyScalar(MM), d.clone().multiplyScalar(MM), p.uv(x0, y1), p.uv(x1, y1), p.uv(x1, y0), p.uv(x0, y0));
}

// ================================================================================================ the products
/** the pillow bag: front and back sheets puffed apart by the chips (fuller low down, where they settle), flat crimped
 *  seals top and bottom, the film pulled in at the sides by the puff, a few crumples */
function chipBag(ms: Mesher, seed = 0): void {
  const W = 230, H = 330, SEAL = 14, TMAX = 36;
  const p = sp('gum_bag');
  const wob = (u: number, v: number) => Math.sin(u * 19 + v * 7 + seed) * 0.5 + Math.sin(u * 7 - v * 23 + seed * 2) * 0.5;
  const thick = (y: number) => {
    if (y < SEAL || y > H - SEAL) return 0;
    const s = (y - SEAL) / (H - 2 * SEAL);
    return TMAX * Math.pow(Math.sin(Math.PI * s), 0.6) * (1.05 - 0.25 * s);
  };
  const side = (sgn: number) => (u: number, v: number) => {
    const y = v * H;
    const t = thick(y);
    const pull = 0.42 * t;
    const x = (u - 0.5) * (W - 2 * pull * Math.pow(Math.abs(2 * u - 1), 6));
    const lens = Math.pow(Math.max(0, 1 - Math.pow(2 * u - 1, 2)), 0.62);
    let z = t * lens * (1 + 0.05 * wob(u, v));
    // the seals: flat, a slight wave along them
    const sealW = (y < SEAL || y > H - SEAL) ? 1 : 0;
    z = Math.max(z, 0.4) + sealW * 1.2 * Math.sin(u * Math.PI * 6 + seed);
    return V(x, y, sgn * z + (sgn < 0 ? sealW * 2.4 * Math.sin(u * Math.PI * 6 + seed) : 0));
  };
  // rows: denser at the seals' edges
  const vs = [0, 0.012, 0.03, 0.0424, 0.06, 0.1, 0.15, 0.22, 0.3, 0.38, 0.46, 0.54, 0.62, 0.7, 0.78, 0.85, 0.9, 0.94, 0.9576, 0.97, 0.988, 1];
  const nu = 16;
  const pos = (sg: number) => (u: number, j: number) => side(sg)(u, vs[Math.round(j * (vs.length - 1))]);
  const nv = vs.length - 1;
  // front: piece x 0..230 left to right; back: seen from behind, its left (piece x 230) is at world +X
  sheet(ms, 'snk', nu, nv, (u, t) => pos(1)(u, t), (u, t) => p.uv(u * W, H - vs[Math.round(t * nv)] * H));
  sheet(ms, 'snk', nu, nv, (u, t) => pos(-1)(u, t), (u, t) => p.uv(W + (1 - u) * W, H - vs[Math.round(t * nv)] * H), true);
}

/** the chocolate bar standing on its long edge: 150 x 55 x 12, the paper band (136) round the middle, the gold foil's
 *  folded ends showing past it */
function chocBar(ms: Mesher): void {
  const L = 150, H = 55, TH = 12, B = 136;
  const b = B / 2, h2 = TH / 2 + 0.25;
  // front (band row 0..55), top edge (55..67), back (67..122), bottom edge (122..134)
  quadPiece(ms, 'sas_band', V(-b, 0, h2), V(b, 0, h2), V(b, H, h2), V(-b, H, h2), 0, 0, B, 55);
  quadPiece(ms, 'sas_band', V(-b, H + 0.25, h2), V(b, H + 0.25, h2), V(b, H + 0.25, -h2), V(-b, H + 0.25, -h2), 0, 55, B, 67);
  quadPiece(ms, 'sas_band', V(b, 0, -h2), V(-b, 0, -h2), V(-b, H, -h2), V(b, H, -h2), 0, 67, B, 122);
  quadPiece(ms, 'sas_band', V(-b, -0.25, -h2), V(b, -0.25, -h2), V(b, -0.25, h2), V(-b, -0.25, h2), 0, 122, B, 134);
  // the foil past the band: a short box each end, pinched in to a folded end
  const f = sp('sas_foil');
  const t = TH / 2;
  for (const sg of [-1, 1]) {
    const x0 = sg * (b - 2), x1 = sg * (L / 2 - 1.5), x2 = sg * (L / 2);
    const ring0 = [V(x0, 0, t), V(x0, H, t), V(x0, H, -t), V(x0, 0, -t)];
    const ring1 = [V(x1, 0.3, t), V(x1, H - 0.3, t), V(x1, H - 0.3, -t), V(x1, 0.3, -t)];
    const ring2 = [V(x2, 1.4, t - 1.2), V(x2, H - 1.4, t - 1.2), V(x2, H - 1.4, -t + 1.2), V(x2, 1.4, -t + 1.2)];
    const U = (k: number, s: number): UV => f.uv(5 + ((k + s * 0.5) % 4) * 10, 5 + s * 18);
    for (const [ra, rb, s] of [[ring0, ring1, 0], [ring1, ring2, 1]] as [THREE.Vector3[], THREE.Vector3[], number][]) {
      for (let k = 0; k < 4; k++) {
        const a = ra[k], c2 = ra[(k + 1) % 4], d = rb[(k + 1) % 4], e = rb[k];
        const q = sg > 0 ? [a, e, d, c2] : [a, c2, d, e];
        ms.quad('snk', q[0].clone().multiplyScalar(MM), q[1].clone().multiplyScalar(MM), q[2].clone().multiplyScalar(MM), q[3].clone().multiplyScalar(MM),
          U(k, s), U(k, s + 1), [U(k, s + 1)[0] + 0.004, U(k, s + 1)[1]], [U(k, s)[0] + 0.004, U(k, s)[1]]);
      }
    }
    const e = ring2.map((v) => v.clone().multiplyScalar(MM));
    const c0 = f.uv(25, 25), c1 = f.uv(45, 25), c3 = f.uv(45, 45), c4 = f.uv(25, 45);
    if (sg > 0) ms.quad('snk', e[3], e[2], e[1], e[0], c0, c1, c3, c4);
    else ms.quad('snk', e[0], e[1], e[2], e[3], c0, c1, c3, c4);
  }
}

/** the meat stick standing on end: a rounded 24 x 13 tube of printed film, 230 long, pinched flat for 9 mm at each end
 *  (the crimp) through a 7 mm taper; the fin seal lies flat down the back. The wrapper's text runs up the stick. */
function meatStick(ms: Mesher, bend = 2.0): void {
  const Lg = 230, Wd = 24, Th = 13, R = 3.5, CR = 16, SEAL = 9;
  const p = sp('hodag_stick');
  // the cross-section, walked from the front-left corner's middle: front, +X side, back, -X side (piece rows 0..74)
  const hw = Wd / 2, ht = Th / 2;
  const pts: [number, number][] = [];
  const arc = (cx: number, cz: number, a0: number, a1: number, n: number) => { for (let k = 0; k <= n; k++) { const a = a0 + (a1 - a0) * k / n; pts.push([cx + Math.cos(a) * R, cz + Math.sin(a) * R]); } };
  arc(-hw + R, ht - R, Math.PI * 0.75, Math.PI / 2, 1);
  pts.push([hw - R, ht]);
  arc(hw - R, ht - R, Math.PI / 2, 0, 2);
  pts.push([hw, -ht + R]);
  arc(hw - R, -ht + R, 0, -Math.PI / 2, 2);
  pts.push([-hw + R, -ht]);
  arc(-hw + R, -ht + R, -Math.PI / 2, -Math.PI, 2);
  pts.push([-hw, ht - R]);
  arc(-hw + R, ht - R, Math.PI, Math.PI * 0.75, 1);
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const per = cum[cum.length - 1];
  const ROWS = 2 * Wd + 2 * Th;
  // along the stick: the crimps and tapers, then the body
  const ys = [0, SEAL, SEAL + 2.5, SEAL + 5, CR, 60, 115, 170, Lg - CR, Lg - SEAL - 5, Lg - SEAL - 2.5, Lg - SEAL, Lg];
  const flat = (y: number) => {
    const d = Math.min(y, Lg - y);
    if (d <= SEAL) return 0;
    if (d >= CR) return 1;
    const t = (d - SEAL) / (CR - SEAL);
    return t * t * (3 - 2 * t);
  };
  const pos = (i: number, j: number) => {
    const y = ys[j], k = flat(y);
    const [x, z] = pts[i];
    const sx = 1 + (y < Lg / 2 ? 0.15 : 0.09) * (1 - k); // the bottom crimp a touch wider (the icon poser puts the wider end low, front up)
    const zz = z * k + Math.sign(z || 1) * 0.35 * (1 - k);
    const b = bend * Math.sin(Math.PI * y / Lg);
    return V(x * sx, y, zz + b);
  };
  const nu = pts.length - 1, nv = ys.length - 1;
  sheet(ms, 'snk', nu, nv, (u, v) => pos(Math.round(u * nu), Math.round(v * nv)), (u, v) => p.uv(ys[Math.round(v * nv)], (cum[Math.round(u * nu)] / per) * ROWS));
  // the fin, folded flat on the back
  const fy = 2 * Wd + 2 * Th;
  const fin = (y: number, x: number) => V(x, y, -ht * flat(y) - 0.35 - 0.5 + bend * Math.sin(Math.PI * y / Lg));
  for (let j = 4; j < 8; j++) {
    const y0 = ys[j], y1 = ys[j + 1];
    ms.quad('snk', fin(y0, 4).multiplyScalar(MM), fin(y0, -4).multiplyScalar(MM), fin(y1, -4).multiplyScalar(MM), fin(y1, 4).multiplyScalar(MM),
      p.uv(y0, fy), p.uv(y0, fy + 8), p.uv(y1, fy + 8), p.uv(y1, fy));
  }
}

/** a tuck-end carton on its dieline [front][right][back][left] x [top flap][body][bottom flap] */
function carton(ms: Mesher, key: string, w: number, h: number, d: number): void {
  const x = w / 2, z = d / 2;
  const F = d, Bt = d + h; // the body's rows
  quadPiece(ms, key, V(-x, 0, z), V(x, 0, z), V(x, h, z), V(-x, h, z), 0, F, w, Bt);                     // front
  quadPiece(ms, key, V(x, 0, z), V(x, 0, -z), V(x, h, -z), V(x, h, z), w, F, w + d, Bt);                 // right
  quadPiece(ms, key, V(x, 0, -z), V(-x, 0, -z), V(-x, h, -z), V(x, h, -z), w + d, F, 2 * w + d, Bt);     // back
  quadPiece(ms, key, V(-x, 0, -z), V(-x, 0, z), V(-x, h, z), V(-x, h, -z), 2 * w + d, F, 2 * w + 2 * d, Bt); // left
  quadPiece(ms, key, V(-x, h, z), V(x, h, z), V(x, h, -z), V(-x, h, -z), 0, 0, w, d);                   // top (its piece row ends at the front)
  quadPiece(ms, key, V(-x, 0, -z), V(x, 0, -z), V(x, 0, z), V(-x, 0, z), 0, Bt, w, Bt + d);              // bottom
}

/** a turned part ([r, y] mm, centre outward or rim inward, as kit.lathe) mapped flat in plan onto a square of a piece:
 *  the axis at piece (cx, cy), radius `rad` mm of metal to `rr` mm of piece; `down` mirrors it for a base seen from below */
function turnPlan(ms: Mesher, key: string, profile: [number, number][], cx: number, cy: number, rr: number, rad: number, seg = 32, down = false): void {
  const p = sp(key);
  const pn = profile.map((_, i) => {
    const a = profile[Math.max(0, i - 1)], b = profile[Math.min(profile.length - 1, i + 1)];
    const tx = b[0] - a[0], ty = b[1] - a[1];
    const l = Math.hypot(tx, ty) || 1;
    return [ty / l, -tx / l] as [number, number];
  });
  for (let i = 0; i < profile.length - 1; i++) {
    // a hard edge where the profile turns sharply (the rims, the chime)
    const sx = profile[i + 1][1] - profile[i][1], sy = -(profile[i + 1][0] - profile[i][0]);
    const sl = Math.hypot(sx, sy) || 1;
    const segN: [number, number] = [sx / sl, sy / sl];
    const nA = pn[i][0] * segN[0] + pn[i][1] * segN[1] > 0.85 ? pn[i] : segN;
    const nB = pn[i + 1][0] * segN[0] + pn[i + 1][1] * segN[1] > 0.85 ? pn[i + 1] : segN;
    for (let k = 0; k < seg; k++) {
      const a0 = (k / seg) * Math.PI * 2, a1 = ((k + 1) / seg) * Math.PI * 2;
      const P = (a: number, j: number) => V(Math.sin(a) * profile[j][0] * MM, profile[j][1] * MM, Math.cos(a) * profile[j][0] * MM);
      const N = (n: [number, number], a: number) => V(Math.sin(a) * n[0], n[1], Math.cos(a) * n[0]);
      const U = (a: number, j: number): UV => p.uv(cx + Math.sin(a) * profile[j][0] * rr / rad, cy + (down ? -1 : 1) * Math.cos(a) * profile[j][0] * rr / rad);
      const A = P(a0, i), B = P(a1, i), C = P(a1, i + 1), D = P(a0, i + 1);
      ms.tri('snk', A, B, C, N(nA, a0), N(nA, a1), N(nB, a1), U(a0, i), U(a1, i), U(a1, i + 1));
      ms.tri('snk', A, C, D, N(nA, a0), N(nB, a1), N(nB, a0), U(a0, i), U(a1, i + 1), U(a0, i + 1));
    }
  }
}

/** the 355 mL can: domed base and its stand ring, the printed body, the neck, the lid, a raised ring-pull */
function sodaCan(ms: Mesher): void {
  const p = sp('brumes_body');
  const R = 33.2, y0 = 10, y1 = 102, seg = 40;
  for (let k = 0; k < seg; k++) {
    const t0 = k / seg, t1 = (k + 1) / seg;
    const A0 = -Math.PI + t0 * Math.PI * 2, A1 = -Math.PI + t1 * Math.PI * 2;
    const P = (a: number, y: number) => V(Math.sin(a) * R * MM, y * MM, Math.cos(a) * R * MM);
    const N = (a: number) => V(Math.sin(a), 0, Math.cos(a));
    const ua = p.uv(t0 * p.w, p.h), ub = p.uv(t1 * p.w, p.h), uc = p.uv(t1 * p.w, 0), ud = p.uv(t0 * p.w, 0);
    ms.tri('snk', P(A0, y0), P(A1, y0), P(A1, y1), N(A0), N(A1), N(A1), ua, ub, uc);
    ms.tri('snk', P(A0, y0), P(A1, y1), P(A0, y1), N(A0), N(A1), N(A0), ua, uc, ud);
  }
  // the base (seen from below: the lower square of brumes_lid) and the top (the upper square), mapped in plan
  turnPlan(ms, 'brumes_lid', [[0.01, 4.5], [22, 1.2], [26, 0], [30, 1.2], [33.2, 8], [33.2, 10]], 33, 99, 33, 33.2, 32, true);
  turnPlan(ms, 'brumes_lid', [[33.2, 102], [32.6, 108], [28, 116], [27, 119], [27.6, 121], [26.4, 122], [25.2, 120.6], [0.01, 120.6]], 33, 33, 33, 33.2, 32);
  // the ring-pull, raised off the lid (its own picture, from the lid square)
  const q = (x: number, z: number) => V(x * 33 / 33.2, 121.0, z * 33 / 33.2);
  quadPiece(ms, 'brumes_lid', q(-5.2, 9.0), q(5.2, 9.0), q(5.2, -13.0), q(-5.2, -13.0), 27.8, 20.0, 38.2, 42.0);
}

// ================================================================================================ the displays
/** an open counter tray on its piece: the printed front lip and sides, a header card rising at the back, plain board
 *  inside. Rows of the piece: header (hh) on top, then the front (h), then the side (d wide); `inner` a plain sub-rect */
function tray(ms: Mesher, key: string, w: number, d: number, h: number, hh: number, inner: [number, number, number, number], tilt = 0.12): void {
  const x = w / 2, z = d / 2;
  const [ix0, iy0, ix1, iy1] = inner;
  const pin = (a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, e: THREE.Vector3) => quadPiece(ms, key, a, b, c, e, ix0, iy0, ix1, iy1);
  // outside: front lip, sides (the side art, the right one mirrored so both read from the front)
  quadPiece(ms, key, V(-x, 0, z), V(x, 0, z), V(x, h, z), V(-x, h, z), 0, hh, w, hh + h);
  quadPiece(ms, key, V(x, 0, z), V(x, 0, -z), V(x, h, -z), V(x, h, z), 0, hh + h, d, hh + 2 * h);
  quadPiece(ms, key, V(-x, 0, -z), V(-x, 0, z), V(-x, h, z), V(-x, h, -z), 0, hh + h, d, hh + 2 * h);
  // inside walls and floor (board), the lip's top edges
  pin(V(x, 0, z - 1), V(-x, 0, z - 1), V(-x, h, z - 1), V(x, h, z - 1));
  pin(V(x - 1, 0, -z), V(x - 1, 0, z), V(x - 1, h, z), V(x - 1, h, -z));
  pin(V(-x + 1, 0, z), V(-x + 1, 0, -z), V(-x + 1, h, -z), V(-x + 1, h, z));
  pin(V(-x, 1.5, z), V(x, 1.5, z), V(x, 1.5, -z), V(-x, 1.5, -z));
  pin(V(-x, h, z), V(x, h, z), V(x, h, z - 1), V(-x, h, z - 1));
  // the header: the card leans back a touch, printed face toward the customer, board behind
  const lean = Math.sin(tilt) * hh, top = Math.cos(tilt) * hh;
  const hb = V(0, 0, -z), ht = V(0, top, -z - lean);
  quadPiece(ms, key, V(-x, hb.y, hb.z), V(x, hb.y, hb.z), V(x, ht.y, ht.z), V(-x, ht.y, ht.z), 0, 0, w, hh);
  pin(V(x, hb.y, hb.z - 1.2), V(-x, hb.y, hb.z - 1.2), V(-x, ht.y, ht.z - 1.2), V(x, ht.y, ht.z - 1.2));
}

/** the Gumberoo wire floor rack: four sloped wire shelves on two uprights, a header sign on top */
function chipRack(ms: Mesher): void {
  const W = 0.52, D = 0.34, Hh = 1.42;
  const wire = 'snk_wire';
  for (const sx of [-1, 1]) {
    boxAt(ms, wire, sx * W / 2, Hh / 2, -D / 2 + 0.02, 0.012, Hh, 0.012);
    boxAt(ms, wire, sx * W / 2, 0.012, 0, 0.03, 0.024, D + 0.06);
  }
  boxAt(ms, wire, 0, 0.012, -D / 2 + 0.02, W, 0.018, 0.018);
  for (let k = 0; k < 4; k++) {
    const y = 0.14 + k * 0.29;
    // a sloped wire basket: front rail, side rails, a back rail and a lip
    boxAt(ms, wire, 0, y + 0.05, D / 2 - 0.02, W, 0.006, 0.006);
    boxAt(ms, wire, 0, y + 0.1, D / 2 - 0.02, W, 0.006, 0.006);
    boxAt(ms, wire, 0, y - 0.04, -D / 2 + 0.04, W, 0.006, 0.006);
    for (const sx of [-1, 0, 1]) {
      ms.pushT(sx * (W / 2 - (sx ? 0 : 0)), y, 0, 0, -0.22);
      boxAt(ms, wire, 0, 0, 0, 0.006, 0.006, D);
      ms.pop();
      boxAt(ms, wire, sx * W / 2, y + 0.075, D / 2 - 0.02, 0.006, 0.05, 0.006);
    }
  }
  // the header sign on its two posts
  const sw = 0.5, sh = sw * 110 / 300, sy = Hh + 0.02;
  for (const sx of [-1, 1]) boxAt(ms, wire, sx * (W / 2), sy + sh / 2, -D / 2 + 0.02, 0.012, sh + 0.04, 0.012);
  ms.pushT(0, 0, -D / 2 + 0.035);
  const k = 1000;
  quadPiece(ms, 'gum_rack', V(-sw / 2 * k, sy * k, 0), V(sw / 2 * k, sy * k, 0), V(sw / 2 * k, (sy + sh) * k, 0), V(-sw / 2 * k, (sy + sh) * k, 0), 0, 0, 300, 110);
  quadPiece(ms, 'gum_rack', V(sw / 2 * k, sy * k, -2), V(-sw / 2 * k, sy * k, -2), V(-sw / 2 * k, (sy + sh) * k, -2), V(sw / 2 * k, (sy + sh) * k, -2), 0, 0, 300, 12);
  ms.pop();
}

/** a corrugated case cut down to a tray (front and sides printed, flaps torn off) */
function caseTray(ms: Mesher): void {
  const w = 206, d = 274, h = 74;
  const x = w / 2, z = d / 2;
  quadPiece(ms, 'brumes_case', V(-x, 0, z), V(x, 0, z), V(x, h, z), V(-x, h, z), 0, 0, 206, 74);
  quadPiece(ms, 'brumes_case', V(x, 0, z), V(x, 0, -z), V(x, h, -z), V(x, h, z), 0, 74, 274, 148);
  quadPiece(ms, 'brumes_case', V(-x, 0, -z), V(-x, 0, z), V(-x, h, z), V(-x, h, -z), 0, 74, 274, 148);
  quadPiece(ms, 'brumes_case', V(x, 0, -z), V(-x, 0, -z), V(-x, h, -z), V(x, h, -z), 0, 0, 206, 74);
  const pin = (a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, e: THREE.Vector3) => quadPiece(ms, 'brumes_case', a, b, c, e, 210, 2, 272, 70);
  pin(V(x, 0, z - 1), V(-x, 0, z - 1), V(-x, h, z - 1), V(x, h, z - 1));
  pin(V(-x, 0, -z + 1), V(x, 0, -z + 1), V(x, h, -z + 1), V(-x, h, -z + 1));
  pin(V(x - 1, 0, -z), V(x - 1, 0, z), V(x - 1, h, z), V(x - 1, h, -z));
  pin(V(-x + 1, 0, z), V(-x + 1, 0, -z), V(-x + 1, h, -z), V(-x + 1, h, z));
  pin(V(-x, 3, z), V(x, 3, z), V(x, 3, -z), V(-x, 3, -z));
}

/** the builders, merged into buildProduct() by goods.ts / products.ts */
export const SNACK_BUILDERS: Record<string, Builder> = {
  snk_gumberoo(ms) { ensureSnackMats(); chipBag(ms); },
  snk_sasquatch(ms) { ensureSnackMats(); chocBar(ms); },
  snk_hodag(ms) { ensureSnackMats(); meatStick(ms); },
  snk_squonk(ms) { ensureSnackMats(); carton(ms, 'squonk_box', 62, 95, 24); },
  snk_brumes(ms) { ensureSnackMats(); sodaCan(ms); },
  snkd_gum_rack(ms) { ensureSnackMats(); chipRack(ms); },
  snkd_sas_tray(ms) { ensureSnackMats(); tray(ms, 'sas_tray', 196, 160, 50, 132, [162, 186, 194, 228]); },
  snkd_hodag_tray(ms) { ensureSnackMats(); tray(ms, 'hodag_tray', 136, 76, 92, 120, [80, 216, 132, 300]); },
  snkd_squonk_tray(ms) { ensureSnackMats(); tray(ms, 'squonk_tray', 142, 108, 40, 70, [110, 112, 140, 148]); },
  snkd_brumes_case(ms) { ensureSnackMats(); caseTray(ms); },
};
export const SNACK_DECOR = ['snkd_gum_rack', 'snkd_sas_tray', 'snkd_hodag_tray', 'snkd_squonk_tray', 'snkd_brumes_case'];
