// r10-posters: the reserve's real printed matter. Every picture on a poster, flyer, calendar, framed print or clipping
// is a real public-domain image (Library of Congress: WPA posters, Currier & Ives, photochroms, Chronicling America,
// Champlain's 1612 map), aged on real CC0 paper scans by src/places/tools/print/bake_posters.py (Gacha Garage's
// paperkit). Sources and licences: src/places/tools/print/posters_sources.json and CREDITS.md.
//
// API (for any place: the store, the museum, the statue's plaques, the forge, Camp Kettle):
//   POSTER_KEYS                      every print in the atlas; posterSize(key) -> [w, h] metres (its true size)
//   posterCard(ms, key, o)           a hung sheet in a Mesher, centred at the origin in the XY plane, facing +Z:
//                                    o.w (metres, keeps the aspect), o.curl (0..1 lifted corner), o.corner, o.wave,
//                                    o.pins ('tacks' | 'none'), o.mat ('poster' | 'poster_ds')
//   posterAt(ms, key, x, y, z, ry, o, rz)   the same at a place (rz: tilt in its own plane)
//   framedPrint(ms, key, o)          a print behind a mat in a moulded wooden frame (o.w = the print's width)
//   posterMesh(key, o)               a standalone THREE.Group (for code that does not use a Mesher)
//   signBoard(ms, key, o)            a rigid lettered sign (atlas 1, signs.webp: painted planks, routed boards, enamel,
//                                    cardboard, notes) on a board of o.depth with its edge in o.edge, facing +Z
//                                    (r10-posters follow-up: every lettered sign is OFL type on a real CC0 scan)
import * as THREE from 'three';
import { loadTex } from '../gfx/tex';
import { defineMat, hasMat, Mesher, V, boxAt } from './kit';
import { POSTER_RECTS, POSTER_SIZES, POSTER_ATLASES, POSTER_ATLAS_OF } from './poster_rects';

/**
 * r12-fonts: signs cut back to the few a real place has and the player needs (owner, round 12: "remove almost all
 * signs"). These lettered signs stay out of the world wherever a place still asks for them: posterCard / posterAt /
 * signBoard draw nothing and return [0, 0]. Kept: the store's name board (sg_store), the trail map (tc_map), and
 * every poster, flyer, calendar, clipping and note (posters are not signs).
 */
export const CUT_SIGNS = new Set(['tc_sign', 'sg_jobboard', 'sg_bait', 'sg_bait_wide', 'sg_logs', 'sg_ice', 'sg_phone', 'sg_mail', 'sg_post',
  'sg_pump', 'sg_wormcard', 'sg_camp_rules', 'sg_forge', 'st_kettle']);
/** r12-fonts: where a cut sign's board stays (on its posts), flyers are pinned to it instead: [key, x, y, w, tilt] */
const CUT_SUBST: Record<string, [string, number, number, number, number][]> = {
  sg_camp_rules: [['fl_bingo', -0.15, 0.13, 0.22, 0.03], ['fl_derby', 0.14, 0.06, 0.23, -0.04], ['fl_card1', -0.17, -0.25, 0.12, 0.06]],
  sg_logs: [['fl_moose', 0.18, 0, 0.2, -0.03], ['fl_card2', -0.18, 0.03, 0.15, 0.05], ['fl_puppies', -0.0, -0.01, 0.17, 0.02]],
};
export const POSTER_KEYS = Object.keys(POSTER_RECTS).filter((k) => !CUT_SIGNS.has(k));
export const posterSize = (k: string): [number, number] => {
  const s = POSTER_SIZES[k];
  if (!s) throw new Error(`no poster ${k}`);
  return s;
};

type Rect = [number, number, number, number];
/** [u0, v0, u1, v1] of a print (half a texel in, so mips don't reach the gutter) */
export function posterUV(k: string): Rect {
  const r = POSTER_RECTS[k];
  if (!r) throw new Error(`no poster ${k}`);
  const [W, H] = POSTER_ATLASES[POSTER_ATLAS_OF[k] ?? 0], e = 0.5;
  return [(r[0] + e) / W, 1 - (r[1] + r[3] - e) / H, (r[0] + r[2] - e) / W, 1 - (r[1] + e) / H];
}

let done = false;
export function ensurePosterMats(): void {
  if (done && hasMat('poster')) return;
  done = true;
  const t = loadTex('places/posters.webp', { repeat: false, aniso: 16 }); // r12-fonts: real type, smooth (linear, mipmapped)
  t.userData.keepSmooth = true; // full-resolution print: never crunched
  // matte paper: no gloss, no glare; alpha-tested torn corners, lost tabs and scissor cuts
  defineMat('poster', new THREE.MeshStandardMaterial({ name: 'place_poster', map: t, roughness: 0.93, metalness: 0, alphaTest: 0.5 }));
  defineMat('poster_ds', new THREE.MeshStandardMaterial({ name: 'place_poster_ds', map: t, roughness: 0.93, metalness: 0, alphaTest: 0.5, side: THREE.DoubleSide }));
  // the signs atlas: painted and routed boards, cardboard and notes (matte), porcelain enamel (fired glaze: glossy)
  const s = loadTex('places/signs.webp', { repeat: false, aniso: 16 }); // r12-fonts: real type, smooth
  s.userData.keepSmooth = true;
  defineMat('sign_print', new THREE.MeshStandardMaterial({ name: 'place_sign_print', map: s, roughness: 0.82, metalness: 0, alphaTest: 0.5 }));
  defineMat('sign_print_ds', new THREE.MeshStandardMaterial({ name: 'place_sign_print_ds', map: s, roughness: 0.82, metalness: 0, alphaTest: 0.5, side: THREE.DoubleSide }));
  defineMat('sign_enamel', new THREE.MeshStandardMaterial({ name: 'place_sign_enamel', map: s, roughness: 0.3, metalness: 0, alphaTest: 0.5 }));
  defineMat('sign_edge', new THREE.MeshStandardMaterial({ name: 'place_sign_edge', color: 0x5a4a3a, roughness: 0.85 }));
  defineMat('sign_edge_dark', new THREE.MeshStandardMaterial({ name: 'place_sign_edge_dark', color: 0x3a2618, roughness: 0.8 }));
  defineMat('sign_steel', new THREE.MeshStandardMaterial({ name: 'place_sign_steel', color: 0x2a2826, roughness: 0.5, metalness: 0.6 }));
  // the frame moulding and the mat board
  defineMat('frame_wood', new THREE.MeshStandardMaterial({ name: 'place_frame_wood', color: 0x4a3222, roughness: 0.62 }));
  defineMat('frame_mat', new THREE.MeshStandardMaterial({ name: 'place_frame_mat', color: 0xe9e2d0, roughness: 0.95 }));
}

/** the enamel signs (glossy fired glaze); every other sign in atlas 1 is matte */
const ENAMEL = new Set(['sg_ice', 'sg_phone', 'sg_mail', 'sg_post', 'sg_pump']);
/** the material a print is drawn with: its atlas's, double-sided if asked ('poster_ds') */
function matFor(key: string, want?: string): string {
  if ((POSTER_ATLAS_OF[key] ?? 0) === 0) return want ?? 'poster';
  if (want === 'poster_ds') return 'sign_print_ds';
  if (want && want !== 'poster') return want;
  return ENAMEL.has(key) ? 'sign_enamel' : 'sign_print';
}

export interface PosterOpts {
  /** width in metres (height follows the print's aspect); default the print's true size */
  w?: number;
  /** 0..1: how far a corner has lifted off the wall */
  curl?: number;
  corner?: 'tl' | 'tr' | 'bl' | 'br';
  /** 0..1: the sheet's waviness (damp paper, a poster that has hung for years) */
  wave?: number;
  pins?: 'tacks' | 'none';
  mat?: string;
  seed?: number;
}

/** a hung sheet: a subdivided card with a lifted corner and a little waviness, facing +Z, back at z = 0 */
export function posterCard(ms: Mesher, key: string, o: PosterOpts = {}): [number, number] {
  if (CUT_SIGNS.has(key) || !POSTER_RECTS[key]) { // r12-fonts: a cut sign (or one no longer baked): nothing, or flyers on its board
    for (const [k, x, y, w, rz] of CUT_SUBST[key] ?? []) if (POSTER_RECTS[k]) { ms.pushT(x, y, 0.001, 0, 0, rz); posterCard(ms, k, { w, curl: 0.25, corner: rz < 0 ? 'bl' : 'br', wave: 0.4 }); ms.pop(); }
    return [0, 0];
  }
  ensurePosterMats();
  const [w0, h0] = posterSize(key);
  const w = o.w ?? w0, h = w * (h0 / w0);
  const [u0, v0, u1, v1] = posterUV(key);
  const mat = matFor(key, o.mat);
  const curl = o.curl ?? 0, wave = o.wave ?? 0.25, seed = o.seed ?? key.length * 7.3;
  const cx = (o.corner ?? 'br').endsWith('r') ? 1 : -1, cy = (o.corner ?? 'br').startsWith('b') ? -1 : 1;
  const nx = Math.max(4, Math.min(14, Math.round(w / 0.04))), ny = Math.max(4, Math.min(18, Math.round(h / 0.04)));
  const sz = Math.min(w, h);
  const P = (i: number, j: number): THREE.Vector3 => {
    const fx = i / nx, fy = j / ny, x = (fx - 0.5) * w, y = (fy - 0.5) * h;
    // a gentle bulge between the pins and a ripple across the sheet
    let z = 0.0015 + wave * 0.004 * Math.sin(fx * Math.PI) * Math.sin(fy * Math.PI) + wave * 0.0012 * Math.sin(fx * 9 + seed) * Math.sin(fy * 7 + seed * 0.7);
    // the lifted corner: distance from the corner along the diagonal, curling outward
    if (curl > 0) {
      const dx = (cx > 0 ? 1 - fx : fx) * w, dy = (cy > 0 ? 1 - fy : fy) * h;
      const d = (dx + dy) / (sz * 0.45);
      if (d < 1) z += curl * 0.045 * sz * (1 - d) * (1 - d) * 2.2;
    }
    return V(x, y, z);
  };
  const pts: THREE.Vector3[][] = [];
  for (let i = 0; i <= nx; i++) { pts.push([]); for (let j = 0; j <= ny; j++) pts[i].push(P(i, j)); }
  const nrm = (i: number, j: number): THREE.Vector3 => {
    const a = pts[Math.min(nx, i + 1)][j], b = pts[Math.max(0, i - 1)][j], c = pts[i][Math.min(ny, j + 1)], d = pts[i][Math.max(0, j - 1)];
    return new THREE.Vector3().subVectors(a, b).cross(new THREE.Vector3().subVectors(c, d)).normalize();
  };
  const uv = (i: number, j: number): [number, number] => [u0 + (u1 - u0) * (i / nx), v0 + (v1 - v0) * (j / ny)];
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    const a = pts[i][j], b = pts[i + 1][j], c = pts[i + 1][j + 1], d = pts[i][j + 1];
    ms.tri(mat, a, b, c, nrm(i, j), nrm(i + 1, j), nrm(i + 1, j + 1), uv(i, j), uv(i + 1, j), uv(i + 1, j + 1));
    ms.tri(mat, a, c, d, nrm(i, j), nrm(i + 1, j + 1), nrm(i, j + 1), uv(i, j), uv(i + 1, j + 1), uv(i, j + 1));
  }
  if ((o.pins ?? 'tacks') === 'tacks' && hasMat('galv')) {
    for (const [tx, ty] of [[-w / 2 + 0.015, h / 2 - 0.015], [w / 2 - 0.015, h / 2 - 0.015]]) boxAt(ms, 'galv', tx, ty, 0.004, 0.009, 0.009, 0.005);
  }
  return [w, h];
}

export function posterAt(ms: Mesher, key: string, x: number, y: number, z: number, ry: number, o: PosterOpts = {}, rz = 0): [number, number] {
  ms.pushT(x, y, z, ry, 0, rz);
  const r = posterCard(ms, key, o);
  ms.pop();
  return r;
}

/** a framed print: moulding (four mitred-looking rails with a raised lip), a mat board, the print flat behind no glass */
export function framedPrint(ms: Mesher, key: string, o: { w?: number; matW?: number; rail?: number } = {}): [number, number] {
  ensurePosterMats();
  const [w0, h0] = posterSize(key);
  const w = o.w ?? w0, h = w * (h0 / w0), m = o.matW ?? Math.min(w, h) * 0.12, r = o.rail ?? 0.03;
  const W = w + 2 * m, H = h + 2 * m;
  // backing + mat
  boxAt(ms, 'frame_mat', 0, 0, 0.006, W, H, 0.012);
  // the rails: a flat face and a raised inner lip
  for (const [x, y, ww, hh] of [[0, H / 2 + r / 2, W + 2 * r, r], [0, -H / 2 - r / 2, W + 2 * r, r], [-W / 2 - r / 2, 0, r, H], [W / 2 + r / 2, 0, r, H]] as [number, number, number, number][]) {
    boxAt(ms, 'frame_wood', x, y, 0.014, ww, hh, 0.028);
  }
  for (const [x, y, ww, hh] of [[0, H / 2 + 0.004, W + 0.008, 0.008], [0, -H / 2 - 0.004, W + 0.008, 0.008], [-W / 2 - 0.004, 0, 0.008, H], [W / 2 + 0.004, 0, 0.008, H]] as [number, number, number, number][]) {
    boxAt(ms, 'frame_wood', x, y, 0.031, ww, hh, 0.006);
  }
  ms.pushT(0, 0, 0.0125);
  posterCard(ms, key, { w, wave: 0.02, pins: 'none' });
  ms.pop();
  return [W + 2 * r, H + 2 * r];
}

/**
 * a rigid sign: the lettered face (flat, no tacks) on a board `depth` thick with its edges in `edge`, back at z = 0,
 * face at z = depth (+0.5 mm), facing +Z. Returns [w, h].
 */
export function signBoard(ms: Mesher, key: string, o: { w?: number; depth?: number; edge?: string; mat?: string } = {}): [number, number] {
  if (CUT_SIGNS.has(key) || !POSTER_RECTS[key]) return [0, 0]; // r12-fonts: a cut sign draws nothing, board and all
  ensurePosterMats();
  const [w0, h0] = posterSize(key);
  const w = o.w ?? w0, h = w * (h0 / w0), d = o.depth ?? 0.025;
  if (d > 0) boxAt(ms, o.edge ?? 'sign_edge', 0, 0, d / 2, w, h, d);
  ms.pushT(0, 0, d - 0.001);
  posterCard(ms, key, { w, wave: 0, curl: 0, pins: 'none', mat: o.mat });
  ms.pop();
  return [w, h];
}

/** a standalone mesh of a print (or a framed print) for code outside a Mesher */
export function posterMesh(key: string, o: PosterOpts & { framed?: boolean } = {}): THREE.Group {
  ensurePosterMats();
  const ms = new Mesher();
  if (o.framed) framedPrint(ms, key, { w: o.w });
  else posterCard(ms, key, o);
  return ms.build({ name: `poster_${key}`, noCast: ['poster', 'poster_ds'] });
}
