// Pruneau's General Store / Magasin général at SPOTS.store: a false-front frame building with faded red lap
// siding, a covered porch with a bench, an old gas pump, dusty display windows, warm hanging lamps and a bell
// over the door. Inside: wall shelves and a central gondola stocked with pickable products, a glass display case
// (knives, files, flashlights), a pegboard with axes, saws and rope, the counter with the cash register, the
// mushroom scale and the jerky jar, a barrel stove with the coffee pot, invented bilingual posters and the
// contracts noticeboard (pins). Beside it, the log deck where timber is dropped for sale.
//
// Local frame: the shop front faces +Z (SPOTS.store.rot turns it toward the highway), origin at the centre of the
// building footprint on the ground.
import * as THREE from 'three';
import { SPOTS, heightAt } from '../world/layout';
import {
  Place, Mesher, Rand, Cols, V, tf, box, boxAt, board, logAB, log, lathe, tube, rectsMinus, anchor, interiorBoxes,
  flicker, shadowy, defineMat, placeTex, hasMat, lightCuller, placeMat, extrude, // r9-props: + extrude
} from './kit';
import { windowUnit, doorFrame, glassMat, glassMaterial } from './fixtures';
import { buildStove, STOVE } from './stove';
import { hingedDoor, registerInteractable } from '../game/interact';
import { ITEMS } from '../game/items';
import { buildProduct, productSize, writeSplit } from './products';
import { ShelfStock } from './packaging/shelf'; // r7-pack
import { mergeFlatColours, bakeShadowCasters, hasInteractable } from './packaging/batch'; // r7-pack: draw-call savers
import { photorealStore, hardboardMat } from './packaging/storepbr'; // r7-pack
import { SIGNS, ensurePrintMats } from './signs';
import { ensureStoreMats, setGlow, PSUB } from './store/print'; // r10-posters: (PUV no longer used here)
import { G } from '../gfx/globals';
import { qualityLevel, flagstones, rock } from './store/inst';
import { prop } from './packaging/realprops'; // r7-pack: the store loads realistic (PBR) re-exports of its props
import { dressExterior, type DressStore } from './store/dress_ext';
import { dressInterior } from './store/dress_int';
import * as LP from './store/lowprops';
import { loadTex, canvasTex } from '../gfx/tex'; // r9-props
import { crunchTexture } from '../gfx/crunch'; // r9-props
import { envLit } from './packaging/mats'; // r9-props (used, not edited)
import { model, mergeModels, makeLoose, storeModel } from './store/models'; // r10-shop: modelled CC0 props at full resolution
import { posterCard, posterAt, signBoard, type PosterOpts } from './posters'; // r10-posters: real public-domain prints, real signs
import { dressTourist } from './tourist'; // r10-tourist

// ---------------------------------------------------------------------------------------------- plan
export const STORE = {
  W: 8.0,         // outside width (x)
  D: 11.0,        // outside depth (z)
  T: 0.16,        // wall thickness
  FLOOR: 0.42,    // floor above grade
  H: 3.1,         // floor to ceiling
  FRONT_H: 6.1,   // false front height above grade
  PORCH: 2.5,
};
const { W, D, T, FLOOR, H, FRONT_H, PORCH } = STORE;
const CEIL = FLOOR + H;
const WALL_TOP = CEIL + 0.25;
const RIDGE = WALL_TOP + 1.9;
const IX = W / 2 - T, IZ = D / 2 - T; // interior half extents

interface Hole { wall: 'front' | 'back' | 'left' | 'right'; c: number; w: number; y0: number; y1: number; kind: 'door' | 'window' | 'display' | 'pass' }
const HOLES: Hole[] = [
  { wall: 'front', c: 0, w: 1.0, y0: FLOOR, y1: FLOOR + 2.15, kind: 'door' },
  { wall: 'front', c: -2.45, w: 1.9, y0: FLOOR + 0.75, y1: FLOOR + 2.35, kind: 'display' },
  { wall: 'front', c: 2.45, w: 1.9, y0: FLOOR + 0.75, y1: FLOOR + 2.35, kind: 'display' },
  { wall: 'left', c: 2.15, w: 0.9, y0: FLOOR + 1.1, y1: FLOOR + 2.15, kind: 'window' },
  { wall: 'left', c: -4.5, w: 0.9, y0: FLOOR + 1.1, y1: FLOOR + 2.15, kind: 'window' },
  { wall: 'right', c: -1.6, w: 0.9, y0: FLOOR + 1.3, y1: FLOOR + 2.15, kind: 'window' },
  { wall: 'right', c: 3.0, w: 0.9, y0: FLOOR + 1.3, y1: FLOOR + 2.15, kind: 'window' },
  { wall: 'back', c: -2.2, w: 0.95, y0: FLOOR, y1: FLOOR + 2.1, kind: 'pass' },
];

/** wall frame: X along the wall (left->right seen from outside), +Z out of the wall, origin at wall centre at grade */
// r9-props: the counter top's own wood. In photorealStore the kit's board_warm becomes stained_pine (256 px over 0.9 m),
// which the pixel crunch's power-of-two steps land at 35 px/m: 30-40 screen-pixel blocks at the counter. The same scan
// laid over exactly 1 m steps down to the prop target (64 px/m), toned down from red.
function counterMat(): THREE.MeshStandardMaterial {
  // r10-shop: the full 1024 px scan over 1 m (store_hd), no crunch
  const T = (suf: string, srgb: boolean): THREE.Texture => crunchTexture(loadTex(`store_hd/stained_pine_${suf}.jpg`, { repeat: true, srgb, aniso: 16 }).clone(), 1024, 'prop');
  const arm = T('arm', false);
  const m = new THREE.MeshStandardMaterial({ name: 'place_r9_counter', map: T('diff', true), normalMap: T('nor', false), aoMap: arm, roughnessMap: arm, metalnessMap: arm, roughness: 1, metalness: 1, color: 0xd2b89c });
  m.aoMapIntensity = 0.8;
  return envLit(m, 0.35, 0.35);
}

// r9-props: the upper walls. trim_cream became a fine white beadboard scan crunched to 35 px/m: flat beige. This is the
// grey plank scan (seams, nail heads, grain) at exactly 64 px/m, repainted an aged cream: painted shiplap.
function wallMat(): THREE.MeshStandardMaterial {
  // r10-shop: the full 1024 px grey plank scan over 1.5 m (was a 96 px canvas: 64 px/m), repainted the same cream
  const N = 1024;
  const cv = document.createElement('canvas');
  cv.width = cv.height = N;
  const g = cv.getContext('2d', { willReadFrequently: true })!;
  g.fillStyle = '#c9b48e'; g.fillRect(0, 0, N, N);
  const map = canvasTex(cv, { repeat: true, srgb: true });
  map.repeat.set(1 / 1.5, 1 / 1.5);
  map.anisotropy = 16;
  const img = new Image();
  img.onload = () => {
    g.drawImage(img, 0, 0, N, N);
    const d = g.getImageData(0, 0, N, N), p = d.data;
    for (let i = 0; i < p.length; i += 4) {
      const f = Math.min(1.08, 0.42 + 1.35 * ((0.3 * p[i] + 0.59 * p[i + 1] + 0.11 * p[i + 2]) / 255));
      p[i] = 236 * f; p[i + 1] = 218 * f; p[i + 2] = 180 * f;
    }
    g.putImageData(d, 0, 0);
    map.needsUpdate = true;
  };
  img.src = 'assets/textures/store_hd/wood_planks_grey_diff.jpg';
  const nor = crunchTexture(loadTex('store_hd/wood_planks_grey_nor.jpg', { repeat: true, srgb: false, aniso: 16 }).clone(), 683, 'prop');
  nor.repeat.set(1 / 1.5, 1 / 1.5);
  const m = new THREE.MeshStandardMaterial({ name: 'place_r9_walls', map, normalMap: nor, roughness: 0.9, metalness: 0 });
  m.normalScale.set(0.8, 0.8);
  return envLit(m, 0.35, 0.25);
}

function wallFrame(wall: Hole['wall']): THREE.Matrix4 {
  switch (wall) {
    case 'front': return tf(0, 0, D / 2 - T / 2, 0);
    case 'back': return tf(0, 0, -D / 2 + T / 2, Math.PI);
    case 'left': return tf(-W / 2 + T / 2, 0, 0, -Math.PI / 2);
    default: return tf(W / 2 - T / 2, 0, 0, Math.PI / 2);
  }
}
const wallLen = (wall: Hole['wall']) => (wall === 'front' || wall === 'back' ? W : D);

// ---------------------------------------------------------------------------------------------- shell
function shell(ms: Mesher, cols: Cols, glass: string): void {
  const rnd = new Rand(808);
  if (!hasMat('r9_walls')) defineMat('r9_walls', wallMat()); // r9-props
  for (const wall of ['front', 'back', 'left', 'right'] as const) {
    const len = wallLen(wall);
    const holes = HOLES.filter((h) => h.wall === wall).map((h) => [h.c - h.w / 2, h.c + h.w / 2, h.y0, h.y1] as [number, number, number, number]);
    const top = wall === 'front' ? FRONT_H : WALL_TOP;
    ms.push(wallFrame(wall));
    // ---- exterior lap siding (clapboards with real butt shadows), cut around the openings
    const exp = 0.14, z0 = T / 2;
    const yStart = 0.32;
    for (let y = yStart; y < top - 0.02; y += exp) {
      const ya = y, yb = Math.min(top, y + exp);
      // horizontal segments not blocked by holes at this board's mid-height
      const segs = rectsMinus(-len / 2, len / 2, ya, yb, holes.map((h) => [h[0] - 0.1, h[1] + 0.1, h[2] - 0.1, h[3] + 0.12]));
      for (const [xa, xb, sa, sb] of segs) {
        const butt = 0.022, thin = 0.004;
        const A = V(xa, sa, z0 + butt), B = V(xb, sa, z0 + butt), C = V(xb, sb, z0 + thin), Dd = V(xa, sb, z0 + thin);
        const uo = rnd.range(0, 1.5);
        ms.quad('siding_red', A, B, C, Dd, [xa + uo, sa], [xb + uo, sa], [xb + uo, sb], [xa + uo, sb]);
        // butt face
        ms.quad('siding_red', V(xa, sa, z0), V(xb, sa, z0), B, A, [xa, sa], [xb, sa], [xb, sa + 0.02], [xa, sa + 0.02]);
      }
    }
    // corner boards and the frieze under the eaves
    for (const x of [-len / 2 + 0.06, len / 2 - 0.06]) board(ms, 'trim_cream', rnd, x, (top + 0.3) / 2, z0 + 0.03, 0.13, top - 0.3, 0.03, 0, { grain: 'y' });
    board(ms, 'trim_cream', rnd, 0, Math.min(top, WALL_TOP) - 0.12, z0 + 0.03, len, 0.22, 0.03, 0, { grain: 'x' });
    // stone/concrete skirt
    ms.pushT(0, 0.17, z0 - 0.02);
    box(ms, 'stone', len + 0.06, 0.4, 0.12, { uv: [rnd.range(0, 2), 0] });
    ms.pop();
    // ---- interior: green-painted wainscot up to 1.05 m, warm boards above (vertical boards)
    const zi = -T / 2;
    const ilen = len - 2 * T;
    const ih: [number, number, number, number][] = holes.map((h) => [h[0], h[1], h[2], h[3]]);
    for (const [xa, xb, ya, yb] of rectsMinus(-ilen / 2, ilen / 2, FLOOR, CEIL, ih)) {
      const split = FLOOR + 1.05;
      const parts: [number, number, string][] = [];
      if (ya < split) parts.push([ya, Math.min(yb, split), 'boards_green']);
      if (yb > split) parts.push([Math.max(ya, split), yb, 'r9_walls']); // r9-props: painted plank walls (was flat trim_cream)
      for (const [pa, pb, m] of parts) {
        // vertical boards: u along y (grain), v along x
        ms.quad(m, V(xb, pa, zi), V(xa, pa, zi), V(xa, pb, zi), V(xb, pb, zi), [pa, xb], [pa, xa], [pb, xa], [pb, xb]);
      }
    }
    // chair rail at the top of the wainscot, baseboard
    board(ms, 'board_dark', rnd, 0, FLOOR + 1.06, zi - 0.012, ilen, 0.05, 0.024, 0, { grain: 'x' });
    board(ms, 'board_dark', rnd, 0, FLOOR + 0.07, zi - 0.012, ilen, 0.14, 0.024, 0, { grain: 'x' });
    // ---- openings
    for (const h of HOLES.filter((q) => q.wall === wall)) {
      ms.pushT(h.c, (h.y0 + h.y1) / 2, 0);
      if (h.kind === 'door') doorFrame(ms, { w: h.w, h: h.y1 - h.y0, depth: T + 0.02, seed: 21, buck: 'trim_cream', casingOut: 'trim_cream', casingIn: 'board_dark', casingW: 0.13 });
      else if (h.kind === 'pass') doorFrame(ms, { w: h.w, h: h.y1 - h.y0, depth: T + 0.02, seed: 23, buck: 'board_dark', casingOut: 'trim_cream', casingIn: 'board_dark', threshold: 'board_dark' });
      else windowUnit(ms, {
        w: h.w, h: h.y1 - h.y0, depth: T + 0.02, glass, seed: Math.round(h.c * 10) + 50, cols: h.kind === 'display' ? 3 : 2, rows: h.kind === 'display' ? 3 : 3,
        buck: 'trim_cream', casingOut: 'trim_cream', casingIn: 'board_dark', sash: 'trim_cream', sill: 'trim_cream', casingW: 0.13,
      });
      ms.pop();
    }
    ms.pop();
  }
  // ---- false front: the parapet cap, cornice with brackets, the sign board
  {
    const z = D / 2 + 0.01;
    board(ms, 'trim_cream', rnd, 0, FRONT_H + 0.06, z + 0.05, W + 0.4, 0.12, 0.22, 0, { grain: 'x' });
    board(ms, 'trim_cream', rnd, 0, FRONT_H - 0.12, z + 0.04, W + 0.3, 0.2, 0.08, 0, { grain: 'x' });
    for (let i = 0; i < 9; i++) {
      const x = -W / 2 + 0.1 + i * (W - 0.2) / 8;
      boxAt(ms, 'trim_cream', x, FRONT_H - 0.3, z + 0.08, 0.07, 0.18, 0.12);
    }
    // the sign board itself (painted), framed
    const sw = 5.6, sh = 1.15, sy = 4.75;
    ms.pushT(0, sy, z + 0.045);
    // r10-posters: one-shot sign paint on real planks (OFL type; bake_posters.py signs), now the tourist centre's too
    posterCard(ms, 'sg_store', { w: sw, wave: 0, pins: 'none' });
    ms.pop();
    board(ms, 'trim_cream', rnd, 0, sy + sh / 2 + 0.04, z + 0.05, sw + 0.16, 0.08, 0.05, 0, { grain: 'x' });
    board(ms, 'trim_cream', rnd, 0, sy - sh / 2 - 0.04, z + 0.05, sw + 0.16, 0.08, 0.05, 0, { grain: 'x' });
    // back of the false front (seen from the sides/back above the roof): plain boards
    ms.quad('board_grey', V(W / 2, WALL_TOP, D / 2 - T), V(-W / 2, WALL_TOP, D / 2 - T), V(-W / 2, FRONT_H, D / 2 - T), V(W / 2, FRONT_H, D / 2 - T), [0, WALL_TOP], [W, WALL_TOP], [W, FRONT_H], [0, FRONT_H]);
    // a pair of gooseneck lamps over the sign
    for (const x of [-1.8, 1.8]) {
      tube(ms, 'iron', [V(x, sy + 0.9, z + 0.02), V(x, sy + 1.0, z + 0.25), V(x, sy + 0.92, z + 0.45)], 0.012, 6);
      ms.pushT(x, sy + 0.86, z + 0.47);
      lathe(ms, 'enamel', [[0.03, 0.06], [0.06, 0.03], [0.11, -0.03], [0.1, -0.035], [0.055, 0.025], [0.025, 0.05]], 12);
      ms.pop();
    }
  }
  // ---- roof (gable along z behind the false front), corrugated iron, overhanging the sides and back
  {
    const K = (RIDGE - WALL_TOP) / (W / 2);
    const xe = W / 2 + 0.45, z0 = -D / 2 - 0.4, z1 = D / 2 - T;
    const yAt = (x: number) => WALL_TOP + K * (W / 2 - Math.abs(x));
    const n = 70;
    for (const s of [-1, 1]) {
      for (let i = 0; i < n; i++) {
        const za = z0 + (z1 - z0) * (i / n), zb = z0 + (z1 - z0) * ((i + 1) / n);
        const wa = 0.018 * Math.sin(i * Math.PI / 2), wb = 0.018 * Math.sin((i + 1) * Math.PI / 2);
        const A = V(0, RIDGE + 0.03 + wa, za), B = V(0, RIDGE + 0.03 + wb, zb), C = V(s * xe, yAt(xe) + 0.03 + wb, zb), Dd = V(s * xe, yAt(xe) + 0.03 + wa, za);
        const L = Math.hypot(xe, RIDGE - yAt(xe));
        if (s > 0) ms.quad('corrugated', A, B, C, Dd, [0, za], [0, zb], [L, zb], [L, za]);
        else ms.quad('corrugated', A, Dd, C, B, [0, za], [L, za], [L, zb], [0, zb]);
      }
      // soffit (underside of the overhang) and fascia
      const a = V(s * W / 2, WALL_TOP, z0), b = V(s * xe, yAt(xe), z0), c = V(s * xe, yAt(xe), z1), d = V(s * W / 2, WALL_TOP, z1);
      if (s > 0) ms.quad('board_grey', a, b, c, d, [0, 0], [0.5, 0], [0.5, z1 - z0], [0, z1 - z0]);
      else ms.quad('board_grey', a, d, c, b, [0, 0], [z1 - z0, 0], [z1 - z0, 0.5], [0, 0.5]);
      ms.pushT(s * (xe + 0.01), yAt(xe) - 0.04, (z0 + z1) / 2);
      box(ms, 'trim_cream', 0.025, 0.14, z1 - z0, { grain: 'z' });
      ms.pop();
    }
    // back gable: siding triangle + rake trim
    const zb = -D / 2 + T / 2;
    for (let y = WALL_TOP; y < RIDGE; y += 0.14) {
      const hw0 = (RIDGE - y) / K, hw1 = (RIDGE - Math.min(RIDGE, y + 0.14)) / K;
      const A = V(hw0, y, zb - T / 2 - 0.02), B = V(-hw0, y, zb - T / 2 - 0.02), C = V(-hw1, y + 0.14, zb - T / 2 - 0.005), Dd = V(hw1, y + 0.14, zb - T / 2 - 0.005);
      ms.quad('siding_red', A, B, C, Dd, [hw0, y], [-hw0, y], [-hw1, y + 0.14], [hw1, y + 0.14]);
    }
    for (const s of [-1, 1]) {
      const a0 = V(0, RIDGE + 0.05, z0 - 0.02), a1 = V(s * xe, yAt(xe) + 0.0, z0 - 0.02);
      ms.pushT((a0.x + a1.x) / 2, (a0.y + a1.y) / 2 - 0.05, z0 - 0.02, 0, 0, Math.atan2(a1.y - a0.y, a1.x - a0.x));
      box(ms, 'trim_cream', a0.distanceTo(a1), 0.16, 0.03, { grain: 'x' });
      ms.pop();
    }
    // roof colliders: a convex hull per slope
    for (const s of [-1, 1]) {
      const pts: number[] = [];
      for (const [x, y] of [[0, RIDGE + 0.05], [s * xe, yAt(xe) + 0.05]] as [number, number][]) for (const z of [z0, z1]) pts.push(x, y, z, x, y - 0.12, z);
      cols.hull(pts);
    }
  }
  // ---- floor and ceiling
  {
    const bw = 0.13;
    for (let x = -IX; x < IX - 0.01; x += bw) {
      const w = Math.min(bw, IX - x);
      ms.pushT(x + w / 2, FLOOR - 0.02 + rnd.range(-0.002, 0.002), 0, Math.PI / 2);
      box(ms, 'floor', 2 * IZ, 0.04, w - 0.004, { grain: 'x', uv: [rnd.range(0, 2), rnd.range(0, 2)], faces: { ny: null } });
      ms.pop();
    }
    ms.quad('board_dark', V(-IX, CEIL, -IZ), V(IX, CEIL, -IZ), V(IX, CEIL, IZ), V(-IX, CEIL, IZ), [0, 0], [2 * IX, 0], [2 * IX, 2 * IZ], [0, 2 * IZ]);
    // ceiling joists (exposed, every 1.2 m)
    for (let z = -IZ + 0.6; z < IZ; z += 1.2) boxAt(ms, 'board_dark', 0, CEIL - 0.06, z, 2 * IX, 0.12, 0.06, 0, { grain: 'x', uv: [rnd.range(0, 2), 0] });
    cols.box(0, FLOOR / 2, 0, W / 2, FLOOR / 2, D / 2);
  }
  // ---- wall colliders (door gaps left open)
  const door = HOLES[0], pass = HOLES[HOLES.length - 1];
  const hy = (WALL_TOP) / 2;
  cols.box((-W / 2 + (door.c - door.w / 2)) / 2, hy, D / 2 - T / 2, ((door.c - door.w / 2) + W / 2) / 2, hy, T / 2);
  cols.box((W / 2 + (door.c + door.w / 2)) / 2, hy, D / 2 - T / 2, (W / 2 - (door.c + door.w / 2)) / 2, hy, T / 2);
  cols.box(0, (door.y1 + WALL_TOP) / 2, D / 2 - T / 2, door.w / 2, (WALL_TOP - door.y1) / 2, T / 2);
  cols.box(-W / 2 + T / 2, hy, 0, T / 2, hy, D / 2);
  cols.box(W / 2 - T / 2, hy, 0, T / 2, hy, D / 2);
  // back wall around the pass door (local x of the back wall is mirrored)
  const pc = -pass.c;
  cols.box((pc + pass.w / 2 + W / 2) / 2, hy, -D / 2 + T / 2, (W / 2 - (pc + pass.w / 2)) / 2, hy, T / 2);
  cols.box((pc - pass.w / 2 - W / 2) / 2, hy, -D / 2 + T / 2, ((pc - pass.w / 2) + W / 2) / 2, hy, T / 2);
}

// ---------------------------------------------------------------------------------------------- porch
function porch(ms: Mesher, cols: Cols): void {
  const rnd = new Rand(919);
  const z0 = D / 2, z1 = D / 2 + PORCH, x0 = -W / 2 - 0.2, x1 = W / 2 + 0.2;
  const deck = FLOOR - 0.02;
  // deck boards along x (store porches run boards along the front)
  for (let z = z0 + 0.02; z < z1; z += 0.14) {
    ms.pushT(0, deck - 0.018 + rnd.range(-0.003, 0.003), z + 0.065, rnd.range(-0.003, 0.003));
    box(ms, 'planks_grey', x1 - x0, 0.036, 0.128, { grain: 'x', uv: [rnd.range(0, 2), rnd.range(0, 2)] });
    ms.pop();
  }
  // rim joist and skirt boards
  board(ms, 'board_grey', rnd, 0, deck - 0.15, z1 + 0.02, x1 - x0, 0.25, 0.04, 0, { grain: 'x' });
  for (const x of [x0, x1]) board(ms, 'board_grey', rnd, x, deck - 0.15, (z0 + z1) / 2, 0.04, 0.25, PORCH, 0, { grain: 'z' });
  // steps: three treads in front of the door
  for (let i = 0; i < 2; i++) {
    const y = deck - 0.14 * (i + 1), z = z1 + 0.15 + i * 0.28;
    // r9-props: each tread is two planks with a gap, nosing proud of the riser, on three cut stringers
    for (const dz of [-0.074, 0.074]) board(ms, 'planks_grey', rnd, 0, y, z + dz + 0.01, 2.2, 0.04, 0.142, 0, { grain: 'x' });
    for (const sx of [-1.02, 0, 1.02]) boxAt(ms, 'board_grey', sx, y - 0.075, z - 0.01, 0.045, 0.11, 0.26, 0, { grain: 'z' });
    board(ms, 'board_grey', rnd, 0, y - 0.07, z + 0.14, 2.2, 0.12, 0.03, 0, { grain: 'x' });
    cols.box(0, y / 2, z, 1.1, y / 2 + 0.02, 0.15);
  }
  // posts (square, chamfered look via two boxes), beam, shed roof of corrugated iron
  const postZ = z1 - 0.12, beamY = FLOOR + 2.62;
  for (const x of [x0 + 0.12, -1.3, 1.3, x1 - 0.12]) {
    board(ms, 'trim_cream', rnd, x, (deck + beamY) / 2, postZ, 0.13, beamY - deck, 0.13, 0, { grain: 'y' });
    // brackets
    for (const s of [-1, 1]) {
      ms.pushT(x + s * 0.2, beamY - 0.16, postZ, 0, 0, s * 0.78);
      box(ms, 'trim_cream', 0.42, 0.06, 0.06, { grain: 'x' });
      ms.pop();
    }
    cols.box(x, (deck + beamY) / 2, postZ, 0.07, (beamY - deck) / 2, 0.07);
  }
  board(ms, 'trim_cream', rnd, 0, beamY + 0.1, postZ, x1 - x0 + 0.2, 0.2, 0.14, 0, { grain: 'x' });
  {
    const ya = FLOOR + 3.15, yb = beamY + 0.22, za = D / 2 + 0.02, zb = z1 + 0.35;
    const n = 70;
    for (let i = 0; i < n; i++) {
      const xa = x0 - 0.2 + (x1 - x0 + 0.4) * (i / n), xb = x0 - 0.2 + (x1 - x0 + 0.4) * ((i + 1) / n);
      const wa = 0.018 * Math.sin(i * Math.PI / 2), wb = 0.018 * Math.sin((i + 1) * Math.PI / 2);
      const L = Math.hypot(zb - za, ya - yb);
      ms.quad('corrugated', V(xa, ya + wa, za), V(xa, yb + wa, zb), V(xb, yb + wb, zb), V(xb, ya + wb, za), [0, xa], [L, xa], [L, xb], [0, xb]);
      ms.quad('corrugated', V(xb, ya + wb - 0.01, za), V(xb, yb + wb - 0.01, zb), V(xa, yb + wa - 0.01, zb), V(xa, ya + wa - 0.01, za), [0, xb], [L, xb], [L, xa], [0, xa]);
    }
    // rafters under the porch roof
    for (let x = x0; x <= x1 + 0.01; x += 1.0) boxAt(ms, 'board_grey', x, (ya + yb) / 2 - 0.08, (za + zb) / 2, 0.05, 0.12, Math.hypot(zb - za, ya - yb), 0, { grain: 'z' }, Math.atan2(ya - yb, zb - za));
    cols.box(0, (ya + yb) / 2 + 0.03, (za + zb) / 2, (x1 - x0) / 2 + 0.2, 0.06, (zb - za) / 2);
  }
  cols.box(0, deck / 2, (z0 + z1) / 2, (x1 - x0) / 2, deck / 2, PORCH / 2);
}

// ---------------------------------------------------------------------------------------------- shelving
interface ShelfRow { id: number; pos: THREE.Vector3; ry: number; len: number; depth: number }

/** a wooden wall shelf unit: uprights, boards, a top cornice; returns the board rows (local to the unit frame) */
function shelfUnit(ms: Mesher, rnd: Rand, x: number, z: number, ry: number, len: number, depth: number, levels: number[], back = true): { y: number; len: number; depth: number }[] {
  ms.pushT(x, 0, z, ry);
  const top = levels[levels.length - 1] + 0.32;
  for (const sx of [-len / 2, len / 2]) board(ms, 'board_warm', rnd, sx, (FLOOR + top) / 2, 0, 0.035, top - FLOOR, depth, 0, { grain: 'y' });
  if (len > 1.5) board(ms, 'board_warm', rnd, 0, (FLOOR + top) / 2, -depth / 2 + 0.02, 0.05, top - FLOOR, 0.035, 0, { grain: 'y' });
  for (const y of levels) {
    board(ms, 'board_warm', rnd, 0, y - 0.012, 0, len, 0.024, depth, 0, { grain: 'x' });
    // r9-props: the board rests on cleats screwed to the uprights
    for (const sx of [-1, 1]) boxAt(ms, 'board_dark', sx * (len / 2 - 0.0315), y - 0.04, 0, 0.028, 0.032, depth - 0.04, 0, { grain: 'z' });
    board(ms, 'board_dark', rnd, 0, y - 0.04, depth / 2 - 0.01, len, 0.05, 0.02, 0, { grain: 'x' });
    // price tags along the lip, not quite straight, a few missing
    for (let tx = -len / 2 + 0.12; tx < len / 2 - 0.08; tx += rnd.range(0.2, 0.42)) {
      if (rnd.next() < 0.15) continue;
      const k = rnd.int(0, 7);
      ms.pushT(tx, y - 0.04 + rnd.range(-0.004, 0.004), depth / 2 + 0.0015, 0, 0, rnd.range(-0.05, 0.05));
      ms.quad('sp', V(-0.022, -0.014, 0), V(0.022, -0.014, 0), V(0.022, 0.014, 0), V(-0.022, 0.014, 0), ...tagUV(k));
      ms.pop();
    }
  }
  board(ms, 'board_dark', rnd, 0, top + 0.05, 0.02, len + 0.08, 0.1, depth + 0.06, 0, { grain: 'x' });
  board(ms, 'board_dark', rnd, 0, top + 0.115, 0.03, len + 0.12, 0.03, depth + 0.09, 0, { grain: 'x' }); // r9-props: cap moulding
  board(ms, 'board_warm', rnd, 0, FLOOR + 0.06, depth / 2 - 0.02, len, 0.12, 0.02, 0, { grain: 'x' });
  // r9-props: the back panel was a quad wound to face the wall (culled from the front, so the wall showed through):
  // now a thin board panel, seen from both sides
  if (back) boxAt(ms, 'board_dark', 0, (FLOOR + top) / 2, -depth / 2 + 0.008, len, top - FLOOR, 0.012, 0, { grain: 'y', bevel: 0 });
  ms.pop();
  return levels.map((y) => ({ y, len, depth }));
}

function tagUV(k: number): [[number, number], [number, number], [number, number], [number, number]] {
  const [u0, v0, u1, v1] = PSUB('price_tags', (k * 17) / 136, (k * 17 + 16) / 136);
  return [[u0, v0], [u1, v0], [u1, v1], [u0, v1]];
}

// ---------------------------------------------------------------------------------------------- build
export async function buildStore(): Promise<Place> {
  ensurePrintMats();
  ensureStoreMats();
  if (!hasMat('siding_cream')) defineMat('siding_cream', new THREE.MeshStandardMaterial({ name: 'place_siding_cream', map: placeTex('trim_cream'), normalMap: placeTex('trim_cream', true), roughness: 0.85 }));
  ensureDsBlanket();
  const sp = SPOTS.store;
  const rot = sp.rot ?? 0;
  const gy = heightAt(sp.x, sp.z);
  const group = new THREE.Group();
  group.name = 'store';
  group.position.set(sp.x, gy, sp.z);
  group.rotation.y = rot;
  const ms = new Mesher();
  const cols = new Cols();
  const anchors: Record<string, THREE.Object3D> = {};
  const lights: THREE.Light[] = [];
  const updaters: ((dt: number) => void)[] = [];
  const pending: Promise<unknown>[] = [];
  const rnd = new Rand(31337);
  const glass = glassMat('store');

  shell(ms, cols, glass);
  porch(ms, cols);

  // ---- the door: glazed upper half, panel below, push bar; the bell on a spring bracket inside
  const dh = HOLES[0];
  {
    const dms = new Mesher();
    const w = dh.w - 0.08, h = dh.y1 - dh.y0 - 0.05, t = 0.045;
    const r = new Rand(5);
    // stiles and rails (green-painted), panel, glass
    board(dms, 'boards_green', r, 0.06, h / 2, 0, 0.12, h, t, 0, { grain: 'y' });
    board(dms, 'boards_green', r, w - 0.06, h / 2, 0, 0.12, h, t, 0, { grain: 'y' });
    board(dms, 'boards_green', r, w / 2, 0.1, 0, w - 0.24, 0.2, t, 0, { grain: 'x' });
    board(dms, 'boards_green', r, w / 2, 0.98, 0, w - 0.24, 0.14, t, 0, { grain: 'x' });
    board(dms, 'boards_green', r, w / 2, h - 0.07, 0, w - 0.24, 0.14, t, 0, { grain: 'x' });
    board(dms, 'boards_green', r, w / 2, 0.6, 0, w - 0.24, 0.6, t * 0.6, 0, { grain: 'y' });
    dms.quad(glass, V(0.12, 1.05, 0), V(w - 0.12, 1.05, 0), V(w - 0.12, h - 0.14, 0), V(0.12, h - 0.14, 0), [0, 0], [w, 0], [w, 1], [0, 1]);
    // (round 6: no OPEN / OUVERT card in the door glass: the neon in the window says it)
    // push plate and pull handle
    boxAt(dms, 'galv', w - 0.08, 1.0, t / 2 + 0.003, 0.06, 0.25, 0.004);
    tube(dms, 'galv', [V(w - 0.09, 0.9, -t / 2), V(w - 0.09, 0.9, -t / 2 - 0.05), V(w - 0.09, 1.12, -t / 2 - 0.05), V(w - 0.09, 1.12, -t / 2)], 0.01, 6);
    const leaf = dms.build({ name: 'store_door_leaf' });
    leaf.position.set(0, 0, 0);
    const pivot = new THREE.Group();
    pivot.name = 'door';
    pivot.add(leaf);
    pivot.position.set(dh.c - dh.w / 2 + 0.04, dh.y0 + 0.01, D / 2 - T + 0.03);
    group.add(pivot);
    // the bell rings when the door swings
    const bell = new THREE.Group();
    bell.position.set(dh.c + 0.25, dh.y1 + 0.02, D / 2 - T - 0.05);
    group.add(bell);
    const bms = new Mesher();
    tube(bms, 'iron', [V(0, 0.08, 0.04), V(0, 0.1, 0), V(0, 0.06, -0.06), V(0, 0.0, -0.08)], 0.004, 4);
    bms.pushT(0, -0.06, -0.08);
    lathe(bms, 'lab_metal', [[0.0, 0.06], [0.012, 0.058], [0.02, 0.04], [0.026, 0.01], [0.034, 0.0], [0.032, -0.004], [0.0, 0.0]].reverse() as [number, number][], 12);
    bms.pop();
    bell.add(bms.build({ name: 'bell' }));
    anchors.bell = bell;
    let ring = 0;
    const doorCtl = hingedDoor(pivot, { openAngle: 1.6, onSound: () => { ring = 1.6; pivot.userData.game?.sound?.('shop_bell'); } });
    updaters.push((dt) => {
      doorCtl.update(dt);
      ring = Math.max(0, ring - dt);
      bell.rotation.x = Math.sin(ring * 30) * 0.35 * ring;
    });
    anchors.door = anchor(group, 'door', dh.c, FLOOR, D / 2 + 0.8, 0);
    anchors.door.userData.interactable = doorCtl;
  }

  // ================================================================================ interior
  const F = FLOOR;
  const stockList: { obj: THREE.Object3D; itemId: string }[] = [];
  // r7-pack: shelves stocked like a real general store: facings shoulder to shoulder (each a pickup, as before) and
  // the rows behind them, all drawn by a few batches (src/places/packaging/shelf.ts); each stocked product stays its
  // own pickup (an invisible stand-in until it is taken)
  const shelfStock = new ShelfStock();
  const stock = (id: string, x: number, y: number, z: number, ry: number, parent: THREE.Object3D = group): THREE.Object3D => {
    const o = buildProduct(id);
    o.position.set(x, y, z);
    o.rotation.y = ry;
    parent.add(o);
    if (parent !== group || (Math.abs(x) < IX && Math.abs(z) < IZ)) shelfStock.pickable(parent, o, id); // r7-pack: indoors only
    const itemId = o.userData.itemId as string;
    if (ITEMS[itemId]) stockList.push({ obj: o, itemId });
    // shelf goods do not cast shadows (hundreds of small meshes into a point-light shadow map is not worth it)
    o.traverse((m) => { if ((m as THREE.Mesh).isMesh) m.castShadow = false; });
    return o;
  };
  /** fill a shelf row (unit frame: x along, +z toward the aisle) with products in facings */
  const fillRow = (unit: THREE.Object3D, y: number, len: number, depth: number, ids: string[], rowSeed: number, clearance = 0.4) => {
    const r = new Rand(rowSeed);
    let x = -len / 2 + 0.035;
    let k = 0;
    while (x < len / 2 - 0.05 && k < 400) {
      const id = ids[k % ids.length];
      const [w, , d] = productSize(id);
      const span = Math.max(0.03, w) + 0.006;
      const n = Math.max(1, Math.min(5, Math.floor((len / 2 - 0.035 - x) / span)));
      const facing = Math.min(n, 2 + r.int(0, 2));
      const zf = depth / 2 - 0.03 - d / 2;
      for (let i = 0; i < facing && x + span < len / 2; i++) {
        stock(id, x + span / 2, y, zf, r.range(-0.05, 0.05), unit);
        shelfStock.facing(unit, id, x + span / 2, y, zf, depth, clearance, r);
        x += span;
      }
      x += 0.014;
      k++;
    }
  };
  const unitFrame = (x: number, z: number, ry: number) => { const o = new THREE.Object3D(); o.position.set(x, 0, z); o.rotation.y = ry; group.add(o); return o; };

  // ---- left wall shelving (groceries), two units
  let shelfN = 0;
  {
    const levels = [F + 0.35, F + 0.8, F + 1.25, F + 1.7, F + 2.12];
    const units: [number, number, string[][]][] = [
      // groceries: sacks low, cans and bottles at eye level, the small tins up top
      // (r7-pack: plus shelf-only stock: soups, evaporated milk, sardines, jam, fly dope, bait, seed packets)
      // r9-pack: + stew, tomato soup, corned beef, soda crackers, spaghetti, a dark-roast coffee
      [-2.6, 2.1, [['flour', 'crackers', 'sugar', 'potatoes', 'bannock_mix'], ['oats', 'rice', 'spaghetti', 'macaroni', 'peas', 'nuts'], ['beans', 'stew', 'soup_pea', 'tomatoes', 'soup_tomato', 'corned_beef', 'soup_veg', 'evap', 'oil', 'syrup', 'jam'], ['coffee', 'tea', 'sardines', 'coffee_dark', 'labrador_tea', 'bouillon'], ['salt', 'pepper', 'baking_powder', 'cookies']]],
      // fresh: produce bins low, the cool shelf (eggs, milk, butter, cheese) and the butcher's case above
      [0.1, 2.1, [['onions', 'carrots', 'garlic'], ['eggs', 'milk', 'butter', 'cheese'], ['bacon', 'ground_beef', 'sausage', 'lard'], ['lamp_oil', 'firestarter', 'dope', 'coils', 'bar_oil', 'rope', 'worms'], ['kindling', 'matches', 'candles', 'seeds_radish', 'batteries', 'soap_box', 'seeds_pea', 'bandages', 'seeds_tomato']]], // r9-pack: camp and bush supplies
    ];
    for (const [z, len, rows] of units) {
      const x = -IX + 0.2, ry = Math.PI / 2;
      shelfUnit(ms, rnd, x, z, ry, len, 0.4, levels);
      const fr = unitFrame(x, z, ry);
      levels.forEach((y, i) => {
        fillRow(fr, y, len, 0.4, rows[i], shelfN * 31 + 7);
        anchors[`shelf_${shelfN}`] = anchor(fr, `shelf_${shelfN}`, 0, y, 0, 0);
        shelfN++;
      });
      cols.box(x, (F + 2.5) / 2, z, 0.2, (2.5 - F) / 2 + 0.2, len / 2, 0);
    }
  }
  // ---- central gondola (double-sided, low)
  {
    const gx = -0.7, gz = 0.6, len = 2.6, levels = [F + 0.3, F + 0.75, F + 1.2];
    for (const s of [1, -1]) {
      const ry = s > 0 ? Math.PI / 2 : -Math.PI / 2;
      const x = gx + s * 0.22;
      shelfUnit(ms, rnd, x, gz, ry, len, 0.42, levels, s > 0);
      const fr = unitFrame(x, gz, ry);
      const rows = s > 0 ? [['sleeping_bag', 'coal', 'charcoal'], ['backpack_big', 'axe_handle', 'iron_stock', 'tool_steel'], ['batteries', 'matches', 'file', 'shells']] : [['bundle'], ['bread', 'crackers', 'cookies', 'bannock_mix'], ['jerky', 'nuts', 'beer', 'syrup', 'jerky']]; // r7-pack: + shells, nuts (r9-pack: + crackers, syrup)
      levels.forEach((y, i) => {
        fillRow(fr, y, len, 0.42, rows[i], shelfN * 31 + 11);
        anchors[`shelf_${shelfN}`] = anchor(fr, `shelf_${shelfN}`, 0, y, 0, 0);
        shelfN++;
      });
    }
    cols.box(gx, F + 0.75, gz, 0.45, 0.75, len / 2);
  }
  // ---- a low table of camp goods by the window: lantern, pot, pan, gloves, first aid kit (props)
  {
    const tx = -2.35, tz = 4.72;
    board(ms, 'board_warm', rnd, tx, F + 0.72, tz, 1.2, 0.04, 0.6, 0, { grain: 'x' });
    for (const [lx, lz] of [[-0.55, -0.25], [0.55, -0.25], [-0.55, 0.25], [0.55, 0.25]] as [number, number][]) boxAt(ms, 'board_warm', tx + lx, F + 0.35, tz + lz, 0.05, 0.7, 0.05, 0, { grain: 'y' });
    board(ms, 'board_dark', rnd, tx, F + 0.2, tz, 1.1, 0.025, 0.5, 0, { grain: 'x' });
    // r9-props: aprons under the top so it reads as a joined table, not a slab on sticks
    for (const s of [-1, 1]) board(ms, 'board_warm', rnd, tx, F + 0.65, tz + s * 0.25, 1.05, 0.09, 0.022, 0, { grain: 'x' });
    for (const s of [-1, 1]) board(ms, 'board_warm', rnd, tx + s * 0.55, F + 0.65, tz, 0.022, 0.09, 0.45, 0, { grain: 'z' });
    cols.box(tx, F + 0.37, tz, 0.6, 0.37, 0.3);
    const goods: [string, number, number, number][] = [['lantern', -0.4, 0.0, 0.3], ['pot', 0.0, 0.05, 0.4], ['first_aid', 0.42, -0.05, -0.2], ['gloves', 0.3, 0.15, 0.9], ['pan', -0.1, 0.0, 0.2]];
    for (const [id, ox, oz, ry] of goods) {
      const it = ITEMS[id];
      const y = id === 'pan' ? F + 0.2 : F + 0.74;
      pending.push(prop(group, it.model, tx + ox, y + 0.012, tz + oz, ry).then((o) => {
        if (!o) return;
        o.userData.itemId = id;
        stockList.push({ obj: o, itemId: id });
      }));
    }
    anchors.camp_table = anchor(group, 'camp_table', tx, F + 0.74, tz, 0);
  }
  // ---- the counter (right side) with the register, scale, jerky jar; display case at its front end
  const cx = 2.05, cz0 = -2.4, cz1 = 1.9, ch = F + 0.96, cd = 0.62;
  {
    const len = cz1 - cz0, czc = (cz0 + cz1) / 2;
    // front face: vertical beadboard panel with a kick rail, top: thick worn planks with a bullnose
    ms.pushT(cx - cd / 2, (F + ch) / 2, czc, -Math.PI / 2);
    // r9-props: real tongue-and-groove boards (each its own chamfered board, the grooves read in the light) on a dark
    // backing, not one painted slab
    box(ms, 'board_dark', len, ch - F - 0.06, 0.012, { bevel: 0 });
    {
      const nb = Math.round(len / 0.095), bw = len / nb;
      for (let i = 0; i < nb; i++) {
        ms.pushT(-len / 2 + (i + 0.5) * bw, rnd.range(-0.002, 0.002), 0.011, 0, 0, rnd.range(-0.002, 0.002));
        box(ms, 'boards_green', bw - 0.003, ch - F - 0.06, 0.02, { grain: 'y', uv: [rnd.range(0, 2), rnd.range(0, 2)], bevel: 0.004, faces: { nz: null } });
        ms.pop();
      }
    }
    ms.pop();
    for (let z = cz0 + 0.3; z < cz1; z += 0.6) boxAt(ms, 'board_dark', cx - cd / 2 - 0.02, (F + ch) / 2, z, 0.025, ch - F - 0.1, 0.07, 0, { grain: 'y' });
    board(ms, 'board_dark', rnd, cx - cd / 2 - 0.02, F + 0.07, czc, 0.04, 0.14, len, 0, { grain: 'z' });
    // r9-props: the top on its own wood at prop crunch (counterMat): five worn planks, a bullnose overhanging the
    // front, a cove moulding under it and an apron board over the beadboard (was three slabs of board_warm)
    if (!hasMat('r9_counter')) defineMat('r9_counter', counterMat());
    {
      const xf = cx - cd / 2 - 0.07, xb = cx + cd / 2 + 0.06, np = 5, pw = (xb - xf - 0.055) / np, zl = len + 0.06;
      for (let i = 0; i < np; i++) board(ms, 'r9_counter', rnd, xf + 0.055 + (i + 0.5) * pw, ch - 0.024, czc, pw - 0.004, 0.048, zl, 0, { grain: 'z', bevel: 0.005 });
      boxAt(ms, 'r9_counter', xf + 0.03, ch - 0.029, czc, 0.06, 0.058, zl, 0, { grain: 'z', bevel: 0.02 });
      boxAt(ms, 'board_dark', cx - cd / 2 - 0.046, ch - 0.066, czc, 0.026, 0.03, zl - 0.05, 0, { grain: 'z', bevel: 0.01 });
      board(ms, 'board_dark', rnd, cx - cd / 2 - 0.041, ch - 0.115, czc, 0.018, 0.075, zl - 0.07, 0, { grain: 'z' });
    }
    // behind the counter: open shelves under the top (seen by the shopkeeper)
    board(ms, 'board_dark', rnd, cx + 0.1, F + 0.45, czc, cd - 0.1, 0.025, len - 0.1, 0, { grain: 'z' });
    for (const z of [cz0, cz1]) board(ms, 'board_dark', rnd, cx, (F + ch) / 2, z, cd, ch - F - 0.05, 0.03, 0, { grain: 'y' });
    cols.box(cx, (F + ch) / 2, czc, cd / 2, (ch - F) / 2, len / 2);
    anchors.counter = anchor(group, 'counter', cx - 0.05, ch, (cz0 + cz1) / 2 + 0.6, -Math.PI / 2);
    anchors.shopkeeper_spot = anchor(group, 'shopkeeper_spot', cx + 0.85, F, (cz0 + cz1) / 2 + 0.4, -Math.PI / 2);
    // the register
    const regZ = czc + 0.55;
    // r7-faces: the register is its own mesh (not merged into store_static), so the dialogue camera can lift it out of
    // a close-up on the storekeeper the way a crew would
    // r10-shop: a real modelled register (Poly Haven CashRegister_01: enamelled case, key bank, cash drawer, receipt
    // window) at full resolution, keys toward Gérard, scaled to the 0.47 m footprint the counter had for it
    const regG = new THREE.Group();
    regG.name = 'store_register';
    group.add(regG);
    pending.push(model(regG, 'CashRegister_01', cx + 0.05, ch, regZ, Math.PI / 2, { s: 0.78, keep: true }));
    anchors.register = anchor(group, 'register', cx + 0.05, ch, regZ, -Math.PI / 2);
    const regHit = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.4, 0.45), new THREE.MeshBasicMaterial({ visible: false }));
    regHit.position.set(cx + 0.05, ch + 0.2, regZ);
    group.add(regHit);
    registerInteractable(regHit, { kind: 'register', label: () => 'Pay / sell', use: (ctx) => ctx.game?.placeAction?.('register', ctx) });
    // mushroom scale: a hanging spring scale with a dial and a pan, a card that says so
    {
      const sx = cx - 0.05, sz = czc - 0.6;
      const g = new THREE.Group();
      g.position.set(sx, ch, sz);
      group.add(g);
      const sm = new Mesher();
      // gallows stand
      boxAt(sm, 'board_dark', 0.12, 0.01, 0, 0.3, 0.02, 0.22);
      tube(sm, 'iron', [V(0.22, 0.02, 0), V(0.22, 0.62, 0), V(0.0, 0.66, 0)], 0.008, 5, { smooth: false });
      // dial body
      sm.pushT(0, 0.5, 0, -Math.PI / 2);
      lathe(sm, 'galv', [[0, -0.02], [0.075, -0.02], [0.08, 0.0], [0.075, 0.02], [0, 0.02]], 16);
      sm.pop();
      {
        const [u0, v0, u1, v1] = SIGNS.uv('scale_dial');
        sm.pushT(-0.021, 0.5, 0, -Math.PI / 2);
        sm.quad('signs', V(-0.07, -0.07, 0), V(0.07, -0.07, 0), V(0.07, 0.07, 0), V(-0.07, 0.07, 0), [u0, v0], [u1, v0], [u1, v1], [u0, v1]);
        sm.pop();
      }
      tube(sm, 'iron', [V(0, 0.64, 0), V(0, 0.58, 0)], 0.005, 4);
      for (let k = 0; k < 3; k++) {
        const a = (k / 3) * Math.PI * 2;
        tube(sm, 'iron', [V(0, 0.42, 0), V(Math.cos(a) * 0.12, 0.2, Math.sin(a) * 0.12)], 0.0015, 3);
      }
      sm.pushT(0, 0.18, 0);
      lathe(sm, 'galv', [[0, 0], [0.11, 0.0], [0.13, 0.03], [0.125, 0.032], [0.105, 0.006], [0, 0.006]], 16);
      sm.pop();
      g.add(sm.build({ name: 'mushroom_scale' }));
      const card = new Mesher();
      {
        const [u0, v0, u1, v1] = SIGNS.uv('sign_mushroom');
        card.pushT(-0.02, 0.06, 0.2, -Math.PI / 2 + 0.3, -0.35);
        card.quad('signs', V(-0.08, -0.05, 0), V(0.08, -0.05, 0), V(0.08, 0.05, 0), V(-0.08, 0.05, 0), [u0, v0], [u1, v0], [u1, v1], [u0, v1]);
        card.pop();
      }
      g.add(card.build({ name: 'scale_card' }));
      anchors.scale = anchor(g, 'scale', 0, 0.19, 0, 0);
      const hit = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.6, 0.3), new THREE.MeshBasicMaterial({ visible: false }));
      hit.position.set(0, 0.35, 0);
      g.add(hit);
      registerInteractable(hit, { kind: 'custom', label: () => 'Weigh mushrooms', use: (ctx) => ctx.game?.placeAction?.('scale', ctx) });
    }
    // jar of jerky: glass jar with a tin lid and jerky strips inside
    {
      const jx = cx - 0.12, jz = czc + 1.25;
      const jm = new Mesher();
      jm.pushT(jx, ch, jz);
      lathe(jm, 'lab_gloss', [[0, 0], [0.09, 0], [0.095, 0.01], [0.095, 0.2], [0.07, 0.24], [0.07, 0.26]], 14);
      lathe(jm, 'lab_metal', [[0.076, 0.25], [0.076, 0.28], [0.05, 0.29], [0.02, 0.31], [0, 0.31]], 12);
      {
        const [u0, v0, u1, v1] = SIGNS.uv('jar_jerky');
        jm.pushT(0, 0.12, 0.097, -Math.PI / 2 - 0.0, 0, 0);
        jm.pop();
        jm.quad('signs', V(-0.07, 0.08, 0.097), V(0.07, 0.08, 0.097), V(0.07, 0.145, 0.097), V(-0.07, 0.145, 0.097), [u0, v0], [u1, v0], [u1, v1], [u0, v1]);
      }
      jm.pop();
      const jar = jm.build({ name: 'jerky_jar' });
      // make the jar glass see-through
      const jg = new THREE.MeshStandardMaterial({ color: 0xc8d8d0, roughness: 0.5, transparent: true, opacity: 0.32, depthWrite: false, side: THREE.DoubleSide });
      jar.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && (m.material as THREE.Material).name === 'place_lab_gloss') { m.material = jg; m.renderOrder = 3; m.castShadow = false; } });
      group.add(jar);
      for (let i = 0; i < 6; i++) stock('jerky', jx + (i % 2 ? 0.02 : -0.02), ch + 0.02 + i * 0.025, jz, i * 0.9).scale.set(0.6, 0.6, 0.6);
      anchors.jerky_jar = anchor(group, 'jerky_jar', jx, ch, jz, 0);
    }
    // a spike of receipts, a pencil, the radio behind the counter
    product(group, 'pencil', cx - 0.15, ch, czc - 0.05, 0.6);
    // the radio behind the counter: a cabinet set, two knobs, a cloth grille
    boxAt(ms, 'board_dark', cx + 0.15, F + 0.6, czc - 1.2, 0.3, 0.28, 0.42, 0, { bevel: 0.035 }); // r9-props: a rounded cabinet
    boxAt(ms, 'blanket', cx + 0.15 - 0.151, F + 0.62, czc - 1.25, 0.004, 0.18, 0.22);
    for (const dz of [-0.12, 0.12]) boxAt(ms, 'iron', cx + 0.15 - 0.16, F + 0.5, czc - 1.2 + dz, 0.03, 0.04, 0.04);
    // Ray's cubbyhole: the drawer cabinet (its own little mesh: the story finds it by propId)
    {
      const cm = new Mesher();
      LP.drawerCabinet(cm, 0, 0, 0, 0);
      const cab = cm.build({ name: 'drawer_cabinet' });
      cab.position.set(IX - 0.3, F, czc - 0.6);
      cab.rotation.y = -Math.PI / 2;
      cab.userData.propId = 'drawer_cabinet';
      group.add(cab);
    }
  }
  // ---- the glass display case at the front end of the counter: knives, files, flashlights
  {
    const dx0 = 1.05, dx1 = 2.55, dz = 2.55, dd = 0.55, dh2 = F + 0.95;
    const dcx = (dx0 + dx1) / 2;
    // wooden base cabinet
    // r9-props: a carcass clad in vertical tongue-and-groove boards on a proud plinth (was one solid green block)
    boxAt(ms, 'board_dark', dcx, F + 0.26, dz, dx1 - dx0 - 0.03, 0.48, dd - 0.03, 0, { bevel: 0 });
    boxAt(ms, 'board_dark', dcx, F + 0.04, dz, dx1 - dx0 + 0.012, 0.08, dd + 0.012, 0, { grain: 'x' });
    vBoards(ms, rnd, dcx, F + 0.08, dz + dd / 2 - 0.01, dx1 - dx0, 0.415, 0);
    vBoards(ms, rnd, dcx, F + 0.08, dz - dd / 2 + 0.01, dx1 - dx0, 0.415, Math.PI);
    vBoards(ms, rnd, dx0 + 0.01, F + 0.08, dz, dd - 0.04, 0.415, -Math.PI / 2);
    vBoards(ms, rnd, dx1 - 0.01, F + 0.08, dz, dd - 0.04, 0.415, Math.PI / 2);
    board(ms, 'board_dark', rnd, dcx, F + 0.51, dz, dx1 - dx0 + 0.04, 0.03, dd + 0.04, 0, { grain: 'x' });
    // glass box: wooden posts + glass panes + a top glass
    const gy0 = F + 0.53, gy1 = dh2;
    for (const [x, z] of [[dx0, dz - dd / 2], [dx1, dz - dd / 2], [dx0, dz + dd / 2], [dx1, dz + dd / 2]] as [number, number][]) boxAt(ms, 'board_dark', x, (gy0 + gy1) / 2, z, 0.03, gy1 - gy0, 0.03);
    board(ms, 'board_dark', rnd, dcx, gy1, dz - dd / 2, dx1 - dx0, 0.03, 0.03, 0, { grain: 'x' });
    board(ms, 'board_dark', rnd, dcx, gy1, dz + dd / 2, dx1 - dx0, 0.03, 0.03, 0, { grain: 'x' });
    const gm = glassMat('case');
    const pane = (a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, d: THREE.Vector3) => ms.quad(gm, a, b, c, d, [0, 0], [1, 0], [1, 1], [0, 1]);
    pane(V(dx0, gy0, dz + dd / 2), V(dx1, gy0, dz + dd / 2), V(dx1, gy1, dz + dd / 2), V(dx0, gy1, dz + dd / 2));
    pane(V(dx1, gy0, dz - dd / 2), V(dx0, gy0, dz - dd / 2), V(dx0, gy1, dz - dd / 2), V(dx1, gy1, dz - dd / 2));
    pane(V(dx0, gy0, dz - dd / 2), V(dx0, gy0, dz + dd / 2), V(dx0, gy1, dz + dd / 2), V(dx0, gy1, dz - dd / 2));
    pane(V(dx0, gy1, dz + dd / 2), V(dx1, gy1, dz + dd / 2), V(dx1, gy1, dz - dd / 2), V(dx0, gy1, dz - dd / 2));
    // felt bed
    boxAt(ms, 'wool_grey', dcx, gy0 + 0.006, dz, dx1 - dx0 - 0.04, 0.012, dd - 0.04);
    cols.box(dcx, (F + gy1) / 2, dz, (dx1 - dx0) / 2, (gy1 - F) / 2, dd / 2);
    // contents: knives, files, flashlights, batteries, a compass (pickable)
    const caseItems: [string, number, number, number][] = [['knife', -0.55, 0.0, 1.5], ['knife', -0.45, 0.08, 1.4], ['file', -0.2, -0.05, 0.1], ['file', -0.1, 0.06, -0.1], ['flashlight', 0.25, 0, 0.3], ['flashlight', 0.45, 0.05, 0.1], ['batteries', 0.6, -0.12, 0.2]];
    for (const [id, ox, oz, ry] of caseItems) {
      const it = ITEMS[id];
      const y = gy0 + 0.012;
      if (it.model.startsWith('gen:')) {
        const o = stock(id, dcx + ox, y, dz + oz, ry);
        if (id === 'file') o.rotation.z = 0;
      } else {
        pending.push(prop(group, it.model, dcx + ox, y, dz + oz, ry).then((o) => {
          if (!o) return;
          o.userData.itemId = id;
          stockList.push({ obj: o, itemId: id });
          // lay long things flat
          const bb = new THREE.Box3().setFromObject(o);
          const s = bb.getSize(new THREE.Vector3());
          if (s.y > 0.12) { o.rotation.set(Math.PI / 2, 0, ry); o.position.y = y + Math.min(s.x, s.z) / 2; }
        }));
      }
    }
    anchors.display_case = anchor(group, 'display_case', dcx, gy0, dz, 0);
    // the chainsaw sits on top of the case where everybody can covet it. r10-shop (round 2): the modelled one
    // (tools/blender/store/hero.py: orange housing, black handles, starter, brake guard, muffler, the bar and its
    // chain), bought like the case's other modelled goods; the generated one if the model does not load
    pending.push(storeModel('chainsaw_r10').then((o) => {
      o.position.set(dcx + 0.1, gy1 + 0.012, dz);
      o.rotation.y = -1.9;
      o.userData.itemId = 'chainsaw';
      o.traverse((m) => { if ((m as THREE.Mesh).isMesh) m.castShadow = false; });
      group.add(o);
      stockList.push({ obj: o, itemId: 'chainsaw' });
    }).catch(() => { stock('chainsaw', dcx + 0.1, gy1 + 0.012, dz, -1.9); }));
  }
  // ---- pegboard (back wall, right): axes, saws, rope, maul
  {
    const px0 = -IX + 0.15, px1 = -1.45, py0 = F + 0.95, py1 = F + 2.55, pz = -IZ + 0.015;
    if (!hasMat('pbr_hardboard')) defineMat('pbr_hardboard', hardboardMat()); // r7-pack: brown hardboard, not painted wood
    ms.quad('pbr_hardboard', V(px1, py0, pz), V(px0, py0, pz), V(px0, py1, pz), V(px1, py1, pz), [0, 0], [px1 - px0, 0], [px1 - px0, py1 - py0], [0, py1 - py0]);
    boxAt(ms, 'board_warm', (px0 + px1) / 2, py1 + 0.03, pz + 0.02, px1 - px0 + 0.06, 0.06, 0.04);
    boxAt(ms, 'board_warm', (px0 + px1) / 2, py0 - 0.03, pz + 0.02, px1 - px0 + 0.06, 0.06, 0.04);
    // peg holes: a grid of dark dots
    ensurePegMat();
    ms.quad('pegholes', V(px0 + 0.02, py0 + 0.02, pz + 0.002), V(px1 - 0.02, py0 + 0.02, pz + 0.002), V(px1 - 0.02, py1 - 0.02, pz + 0.002), V(px0 + 0.02, py1 - 0.02, pz + 0.002), [0, 0], [(px1 - px0) / 0.05, 0], [(px1 - px0) / 0.05, (py1 - py0) / 0.05], [0, (py1 - py0) / 0.05]);
    const hang: [string, number, number, number][] = [['axe_felling', -3.45, F + 1.75, 0], ['axe_felling', -3.2, F + 1.75, 0], ['axe_splitting', -2.9, F + 1.75, 0], ['hatchet', -2.55, F + 2.05, 0], ['hatchet', -2.35, F + 2.05, 0], ['bucksaw', -1.95, F + 1.6, 0]];
    for (const [id, x, y] of hang) {
      const it = ITEMS[id];
      // pegs
      tube(ms, 'galv', [V(x, y + 0.36, pz + 0.004), V(x, y + 0.36, pz + 0.06), V(x, y + 0.38, pz + 0.07)], 0.004, 4);
      pending.push(prop(group, it.model, x, y, pz + 0.07, 0).then((o) => {
        if (!o) return;
        o.userData.itemId = id;
        // r7-pack: measure in the store's own frame (the props now load after the store is placed in the world)
        const localBox = () => { const par = o.parent; par?.remove(o); o.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(o); par?.add(o); return b; };
        const bb = localBox();
        const s = bb.getSize(new THREE.Vector3());
        // hang flat against the board: thinnest axis toward the wall
        if (s.x < s.z) o.rotation.y = Math.PI / 2;
        const bb2 = localBox();
        o.position.y += (y + 0.42) - bb2.max.y;
        o.position.z += (pz + 0.02) - bb2.min.z;
        stockList.push({ obj: o, itemId: id });
      }));
    }
    // rope coils on pegs
    for (const [x, y] of [[-2.0, F + 2.25], [-1.7, F + 2.25]] as [number, number][]) {
      const o = stock('rope', x, y, pz + 0.07, 0);
      o.rotation.set(Math.PI / 2, 0, 0);
    }
    // log tongs on a hook, the maul leaning below
    const lt = stock('log_tongs', -2.4, F + 1.0, pz + 0.07, 0);
    lt.scale.setScalar(1);
    pending.push(prop(group, ITEMS.maul.model, -1.75, F, pz + 0.2, 0).then((o) => {
      if (!o) return;
      o.userData.itemId = 'maul';
      o.rotation.set(-0.22, 0, 0);
      stockList.push({ obj: o, itemId: 'maul' });
    }));
    anchors.pegboard = anchor(group, 'pegboard', (px0 + px1) / 2, (py0 + py1) / 2, pz + 0.1, 0);
  }
  // ---- the barrel stove with the coffee pot, chairs around it, checkerboard on a barrel
  let stove: ReturnType<typeof buildStove>;
  {
    const sx = -0.9, sz = -3.4;
    // stone pad
    flagstones(ms, new Rand(77), sx - 0.75, sx + 0.75, sz - 0.65, sz + 0.75, F + 0.05, 0.36);
    ms.pushT(sx, F + 0.02, sz + 0.05);
    box(ms, 'chink', 1.5, 0.04, 1.4);
    ms.pop();
    // r10-shop (round 2): the Blender stove (tools/blender/store/hero.py: lathed drum in stove black burned to rust,
    // cast legs, door kit and collar, crimped stovepipe lengths and the damper) on the fire, light and controls of
    // stove.ts; the procedural one if the model does not load
    const sm = await storeModel('barrel_stove_r10').catch(() => null);
    const node = (n: string): THREE.Object3D | undefined => sm?.getObjectByName(n) ?? undefined;
    const sb = node('stove_body'), sd = node('stove_door'), sp = node('stove_pipe'), sdm = node('stove_damper');
    stove = buildStove({ pipeTop: CEIL + 0.1 - F - 0.06, seed: 19, model: sb && sd ? { body: sb, door: sd, pipe: sp && sdm ? { length: sp, damper: sdm } : undefined } : undefined });
    stove.group.position.set(sx, F + 0.06, sz);
    stove.group.rotation.y = 0.0;
    group.add(stove.group);
    lights.push(stove.light);
    stove.setFire(0.6);
    updaters.push((dt) => stove.update(dt));
    anchors.stove = stove.door;
    anchors.stove_fire = stove.fire;
    product(group, 'coffeepot', sx + 0.08, F + 0.06 + STOVE.AXIS_Y + STOVE.R - 0.01, sz + 0.12, -0.6);
    cols.box(sx, F + 0.5, sz, 0.38, 0.5, STOVE.L / 2 + 0.05);
    // r7-pack: real (Poly Haven PBR) rocking chair, stool and drum instead of the low-poly stand-ins
    pending.push(prop(group, 'Rockingchair_01', sx + 1.15, F, sz + 0.95, -2.3));
    pending.push(prop(group, 'wooden_stool_01', sx - 1.0, F, sz + 1.0, 0.6));
    pending.push(model(group, 'wine_barrel_01', sx + 0.95, F, sz + 2.0, 0.3, { s: 0.92 })); // r10-shop: a cracker barrel for the checkers (was a fuel drum with an explosives label)
    {
      // a checkerboard on the barrel head
      const top = F + 0.87 * 0.92 - 0.012; // r10-shop: the barrel head, just inside the chime
      const g = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.015, 0.36), new THREE.MeshStandardMaterial({ map: checkerTex(), roughness: 0.6 }));
      g.position.set(sx + 0.95, top + 0.008, sz + 2.0);
      g.rotation.y = 0.4;
      g.castShadow = g.receiveShadow = true;
      group.add(g);
    }
    cols.box(sx + 0.95, F + 0.45, sz + 2.0, 0.3, 0.45, 0.3);
    // kindling and a split pile beside the stove
    const wr = new Rand(55);
    for (let i = 0; i < 9; i++) {
      ms.pushT(sx - 0.6 + (i % 3) * 0.13, F + 0.08 + Math.floor(i / 3) * 0.11, sz - 0.2, Math.PI / 2 + wr.range(-0.1, 0.1), 0, wr.range(0, 6));
      writeSplit(ms, wr, 0.38, 0.12, wr.int(0, 9999));
      ms.pop();
    }
    // r10-shop: a painted kitchen chair, a folding stool and a pail by the stove (Poly Haven CC0 models, loose: in the
    // game they are Rapier bodies you can pick up, knock over and throw)
    pending.push(model(group, 'painted_wooden_chair_01', sx - 1.32, F, sz + 0.12, Math.PI / 2 - 0.3, { loose: 4.5, label: 'kitchen chair' }));
    pending.push(model(group, 'folding_wooden_stool', sx - 1.05, F, sz - 0.95, 0.5, { loose: 2.2, label: 'folding stool', cast: false }));
    pending.push(model(group, 'wooden_bucket_01', sx - 0.78, F, sz + 0.55, 0.3, { loose: 1.6, label: 'wooden pail', cast: false }));
  }
  // ---- posters and signs on the walls
  {
    // wall-frame "along" is mirrored for interior viewing (the frame looks from outside)
    // 'along' is the wall frame's x: front = local x, back = -local x, right = -local z, left = +local z
    // round 6: three left of nine (no price board, credit card, hours, beer sign, dog poster or fire card)
    // r10-posters: two real WPA National Park Service posters (Library of Congress, public domain), aged where they hang
    const poster = (key: string, w: number, wall: 'left' | 'right' | 'back' | 'front', along: number, y: number, tilt = 0, o: PosterOpts = {}) => {
      ms.push(wallFrame(wall));
      ms.pushT(along, y, -T / 2 - 0.002, Math.PI, 0, tilt);
      posterCard(ms, key, { w, ...o });
      ms.pop(); ms.pop();
    };
    poster('st_poster_a', 0.5, 'back', 0.6, F + 1.86, 0.012, { curl: 0.35, corner: 'br', wave: 0.3 });
    poster('st_poster_b', 0.46, 'back', -0.06, F + 1.82, -0.015, { curl: 0.2, corner: 'bl', wave: 0.35 });
    // r10-posters: the bait sign is a painted board now (OFL type on a real plank scan)
    ms.push(wallFrame('back'));
    ms.pushT(-2.2, F + 2.32, -T / 2 - 0.002, Math.PI, 0, 0.01);
    signBoard(ms, 'sg_bait', { w: 0.4, depth: 0.018 });
    for (const sx of [-1, 1]) boxAt(ms, 'galv', sx * 0.17, 0.07, 0.02, 0.008, 0.008, 0.006);
    ms.pop(); ms.pop();
    pending.push(prop(group, 'wall_clock', IX - 0.03, F + 2.45, 0.05, -Math.PI / 2));
  }
  // ---- the noticeboard (left wall near the front): cork-ish board with contract pins
  const pins: THREE.Object3D[] = [];
  {
    const nb = new THREE.Group();
    nb.position.set(-IX + 0.03, F + 1.55, 3.75);
    nb.rotation.y = Math.PI / 2;
    group.add(nb);
    const nm = new Mesher();
    const bw = 1.3, bh = 0.9;
    boxAt(nm, 'board_dark', 0, 0, 0, bw + 0.1, bh + 0.1, 0.03);
    ensureCorkMat();
    nm.quad('cork', V(-bw / 2, -bh / 2, 0.016), V(bw / 2, -bh / 2, 0.016), V(bw / 2, bh / 2, 0.016), V(-bw / 2, bh / 2, 0.016), [0, 0], [bw, 0], [bw, bh], [0, bh]);
    for (const [x, y, w, h] of [[0, bh / 2 + 0.04, bw + 0.16, 0.06], [0, -bh / 2 - 0.04, bw + 0.16, 0.06], [-bw / 2 - 0.04, 0, 0.06, bh + 0.14], [bw / 2 + 0.04, 0, 0.06, bh + 0.14]] as [number, number, number, number][]) boxAt(nm, 'board_warm', x, y, 0.02, w, h, 0.03);
    // header sign
    {
      // r10-posters: a painted header board (OFL type on a real plank scan)
      nm.pushT(0, bh / 2 + 0.17, 0.02);
      signBoard(nm, 'sg_jobboard', { w: 1.2, depth: 0.02, edge: 'sign_edge_dark' });
      nm.pop();
    }
    // old notices already pinned, leaving 6 slots for contracts
    // r10-posters: two of the old notes are now real newspaper clippings (Chronicling America, public domain): the
    // 1907 "Hairy Wild Man" story and the 1885 "Hairy Man", pinned up by whoever runs the cryptid side of the counter
    // r10-posters: and the two old notes are a hand-written index card and a typed notice (OFL type on real paper)
    const old: [string, number, number, number][] = [['nt_dogs', 0.52, -0.25, -0.06], ['nt_bears', -0.52, -0.22, 0.03]];
    posterAt(nm, 'clip_wildman_1907', -0.5, 0.2, 0.017, 0, { w: 0.09, curl: 0.25, corner: 'bl', wave: 0.4, pins: 'none' }, 0.04);
    boxAt(nm, 'blanket', -0.5, 0.31, 0.025, 0.01, 0.01, 0.008);
    posterAt(nm, 'clip_hairyman_1885', 0.5, 0.22, 0.017, 0, { w: 0.085, curl: 0.2, corner: 'br', wave: 0.4, pins: 'none' }, -0.035);
    boxAt(nm, 'blanket', 0.5, 0.325, 0.025, 0.01, 0.01, 0.008);
    for (const [k, x, y, a] of old) {
      nm.pushT(x, y, 0.017, 0, 0, a);
      const [, h] = posterCard(nm, k, { w: 0.15, curl: 0.3, corner: a < 0 ? 'br' : 'bl', wave: 0.45, pins: 'none' });
      boxAt(nm, 'blanket', 0, h / 2 - 0.009, 0.008, 0.01, 0.01, 0.008); // r10-posters: pinned above the heading
      nm.pop();
    }
    nb.add(nm.build({ name: 'noticeboard' }));
    const slots: [number, number][] = [[-0.2, 0.22], [0.15, 0.24], [-0.2, -0.2], [0.15, -0.22], [-0.02, 0.01], [0.33, 0.0]];
    slots.forEach(([x, y], i) => {
      const p = anchor(nb, `pin_${i}`, x, y, 0.025, 0);
      pins.push(p);
      anchors[`pin_${i}`] = p;
    });
    anchors.noticeboard = nb;
    const hit = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, 0.06), new THREE.MeshBasicMaterial({ visible: false }));
    nb.add(hit);
    registerInteractable(hit, { kind: 'board', label: () => 'Read the job board', use: (ctx) => ctx.game?.placeAction?.('noticeboard', ctx) });
  }
  // ---- back room doorway curtain, crates and barrels for character
  {
    const pc = -HOLES[HOLES.length - 1].c; // back wall frame mirrors x
    const cz = -IZ + 0.02;
    const pts: THREE.Vector3[][] = [];
    for (let i = 0; i <= 2; i++) {
      const row: THREE.Vector3[] = [];
      for (let k = 0; k <= 8; k++) row.push(V(pc - 0.48 + 0.96 * (k / 8), F + 2.1 - i * 1.0, cz + 0.03 + 0.03 * Math.sin(k * 1.9 + i)));
      pts.push(row);
    }
    for (let i = 0; i < 2; i++) for (let k = 0; k < 8; k++) {
      const a = pts[i][k], b = pts[i][k + 1], c = pts[i + 1][k + 1], d = pts[i + 1][k];
      ms.quad('blanket_ds', a, b, c, d, [a.x, a.y], [b.x, b.y], [c.x, c.y], [d.x, d.y]);
    }
    ensureDsBlanket();
    tube(ms, 'iron', [V(pc - 0.55, F + 2.12, cz + 0.03), V(pc + 0.55, F + 2.12, cz + 0.03)], 0.008, 4);
    // r7-pack: real crates and drum (Poly Haven PBR)
    pending.push(prop(group, 'wooden_crate_01', pc + 1.05, F, -IZ + 0.4, 0.1));
    pending.push(prop(group, 'wooden_crate_01', pc + 1.0, F + 0.35, -IZ + 0.4, -0.12));
    pending.push(prop(group, 'CheeseBox_01', pc + 1.05, F + 0.7, -IZ + 0.38, 0.4));
    pending.push(model(group, 'wine_barrel_01', -IX + 0.42, F, -IZ + 0.5, 1.2, { s: 0.92 })); // r10-shop: a wooden barrel (was the fuel drum)
    pending.push(prop(group, 'metal_jerrycan', 0.3, F, -IZ + 0.25, 0.2));
    pending.push(model(group, 'propane_tank', -0.15, F, -IZ + 0.28, 0.4)); // r10-shop (was LP.propane)
    cols.box(pc + 1.05, F + 0.5, -IZ + 0.35, 0.42, 0.5, 0.25);
    cols.box(-IX + 0.4, F + 0.45, -IZ + 0.5, 0.3, 0.45, 0.3);
  }
  // ---- hanging lamps: enamel pendant shades with warm bulbs (one shadowed over the counter)
  const lamps: { light: THREE.PointLight; base: number }[] = [];
  {
    const spots: [number, number, boolean][] = [[cx - 0.4, -0.2, true], [-0.8, 0.5, false], [-0.8, -2.6, false], [-1.4, 3.6, false]];
    for (const [x, z, sh] of spots) {
      tube(ms, 'iron', [V(x, CEIL, z), V(x, CEIL - 0.7, z)], 0.004, 4);
      ms.pushT(x, CEIL - 0.7, z);
      lathe(ms, 'enamel', [[0.0, 0.05], [0.03, 0.05], [0.05, 0.03], [0.2, -0.08], [0.21, -0.09], [0.205, -0.095], [0.19, -0.085], [0.045, 0.02], [0.0, 0.03]], 18);
      ms.pop();
      // the bulb: emissive
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.035, 10, 8), new THREE.MeshStandardMaterial({ color: 0x302010, emissive: new THREE.Color(1.0, 0.75, 0.42), emissiveIntensity: 1.6 }));
      bulb.position.set(x, CEIL - 0.79, z);
      group.add(bulb);
      const l = new THREE.PointLight(0xffc98a, 0, sh ? 10 : 7, 1.5);
      l.position.set(x, CEIL - 0.85, z);
      if (sh) { shadowy(l, 512, -0.003); l.shadow.camera.far = 9; }
      group.add(l);
      lights.push(l);
      lamps.push({ light: l, base: sh ? 11 : 6 });
      bulb.userData.lamp = true;
    }
  }
  // the gooseneck lamps over the sign
  {
    const l = new THREE.PointLight(0xffd6a0, 0, 6, 1.5);
    l.position.set(0, 4.75 + 0.8, D / 2 + 0.75);
    group.add(l);
    lights.push(l);
    lamps.push({ light: l, base: 4.5 });
  }
  for (const x of [-1.8, 1.8]) {
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.03, 8, 6), new THREE.MeshStandardMaterial({ color: 0x302010, emissive: new THREE.Color(1.0, 0.8, 0.5), emissiveIntensity: 3 }));
    bulb.position.set(x, 4.75 + 0.84, D / 2 + 0.47);
    bulb.userData.lamp = true;
    group.add(bulb);
  }
  // window spill toward the porch at night (warm dusty light)
  const spill: THREE.SpotLight[] = [];
  {
    const s = new THREE.SpotLight(0xffb366, 0, 10, 1.05, 0.85, 1.5);
    s.position.set(0, FLOOR + 1.6, D / 2 - 0.4);
    s.target.position.set(0, 0, D / 2 + 4.5);
    group.add(s, s.target);
    spill.push(s);
    lights.push(s);
  }

  // ================================================================================ exterior dressing
  {
    // porch bench, a crate of empties, a barrel, a dog bowl
    const pz = D / 2 + 0.55;
    // r10-shop: the modelled CC0 pieces (painted settle with a shelf, milk can, tub, the A-frame chalkboard) in place
    // of the box-built bench and can
    pending.push(model(group, 'painted_wooden_bench', -2.3, FLOOR - 0.02, pz - 0.02, 0));
    pending.push(model(group, 'metal_jug', -1.45, FLOOR - 0.02, pz - 0.1, 0.7, { s: 1.25, loose: 6, label: 'milk can' }));
    pending.push(model(group, 'wooden_bucket_02', 3.75, FLOOR - 0.02, pz + 0.95, 0.3, { loose: 3.5, label: 'wooden tub' }));
    anchors.porch_bench = anchor(group, 'porch_bench', -2.3, FLOOR + 0.45, pz + 0.1, 0);
    cols.box(-2.3, FLOOR + 0.45, pz, 0.6, 0.45, 0.25);
    LP.crate(ms, 3.1, FLOOR - 0.02, pz, 0.2, 13);
    for (let i = 0; i < 6; i++) stock('beer', 3.1 - 0.15 + (i % 3) * 0.1, FLOOR + 0.02, pz - 0.05 + Math.floor(i / 3) * 0.1, i);
    {
      const bx = 1.95, bz = D / 2 + PORCH + 0.95;
      pending.push(model(group, 'standing_chalkboard_01', bx, heightAt(...toWorld(sp, bx, bz)) - gy, bz, -0.35, { loose: 7, label: 'sandwich board' }));
    }
    // (round 6: no bait card on the post, no fire-danger board by the road: fewer signs, a calmer front)
    // the old gas pump on a concrete island in front of the porch, right side
    {
      const px = 3.4, pzz = D / 2 + PORCH + 2.6;
      const g = heightAt(...toWorld(sp, px, pzz)) - gy;
      ms.pushT(px, g + 0.08, pzz);
      box(ms, 'stone', 1.4, 0.16, 0.8, { uv: [0, 0] });
      ms.pop();
      gasPump(ms, px, g + 0.16, pzz, -0.1);
      cols.box(px, g + 1.1, pzz, 0.35, 1.1, 0.3, -0.1);
      anchors.gas_pump = anchor(group, 'gas_pump', px, g + 0.16, pzz + 0.6, 0);
    }
    // the jeep parks by the pump, nose toward the store
    {
      const jx = 0.5, jz = D / 2 + PORCH + 5.5;
      anchors.jeep_park = anchor(group, 'jeep_park', jx, heightAt(...toWorld(sp, jx, jz)) - gy, jz, Math.PI);
    }
  }
  // ---- clutter along the right side wall
  {
    const x = W / 2 + 0.45;
    const gh = (lz: number) => heightAt(...toWorld(sp, x, lz)) - gy;
    // r10-shop: modelled CC0 props (a blue steel drum, a bald tyre leaning on the siding, an army crate with a plank
    // crate on it, the galvanised cans with their lids, a step ladder) in place of the box-built stand-ins
    pending.push(model(group, 'barrel_03', x, gh(-4.6), -4.6, 0.4));
    pending.push(model(group, 'old_tyre', x + 0.02, gh(-3.6), -3.6, Math.PI / 2, { rx: -0.16 }));
    pending.push(model(group, 'wooden_military_crate', x, gh(1.0), 1.0, Math.PI / 2 + 0.04));
    pending.push(prop(group, 'wooden_crate_01', x + 0.02, gh(1.0) + 0.464, 0.85, Math.PI / 2 - 0.15));
    pending.push(model(group, 'metal_trash_can', x + 0.05, gh(2.6), 2.6, Math.PI / 2 + 0.05));
    pending.push(model(group, 'wooden_ladder', x - 0.05, gh(-1.0), -1.0, -Math.PI / 2 + 0.1));
    cols.box(x, 0.45, -4.6, 0.32, 0.45, 0.32);
    cols.box(x, 0.4, 1.0, 0.27, 0.45, 0.63);
    cols.box(x, 0.45, 2.6, 0.3, 0.45, 0.9);
  }
  // ---- log deck (right side): skids on the ground, a few logs already sold, a sign
  {
    const lx = W / 2 + 4.6, lz = -0.5;
    const g = heightAt(...toWorld(sp, lx, lz)) - gy;
    const deck = new THREE.Group();
    deck.position.set(lx, g, lz);
    group.add(deck);
    const dm = new Mesher();
    for (const z of [-2.2, 0, 2.2]) logAB(dm, V(-2.4, 0.13, z), V(2.4, 0.13, z), 0.15, { seed: 1200 + z * 10, seg: 9, capA: 1, capB: 1, matFor: () => 'bark' });
    const lr = new Rand(1300);
    for (let i = 0; i < 4; i++) {
      const r = lr.range(0.13, 0.2);
      dm.pushT(-1.8 + i * 0.45, 0.28 + r, -2.9, Math.PI / 2 + lr.range(-0.04, 0.04));
      log(dm, 5.8, r, { seed: 1310 + i, seg: 12, capA: 1, capB: 1, matFor: () => 'bark' });
      dm.pop();
    }
    dm.pushT(-1.6, 0.28 + 0.18 + 0.33, -2.9, Math.PI / 2);
    log(dm, 5.8, 0.17, { seed: 1320, seg: 12, capA: 1, capB: 1, matFor: () => (lr.next() > 2 ? 'bark' : 'bark') });
    dm.pop();
    // sign on a post
    logAB(dm, V(2.6, -0.2, 3.3), V(2.6, 1.9, 3.3), 0.06, { seed: 1330, seg: 7, capA: -1, capB: 3 });
    {
      dm.pushT(2.6, 1.55, 3.37, -0.5);
      dm.pushT(0, 0, 0.06); // r10-posters: on the post's face, not through it
      boxAt(dm, 'board_grey', 0, 0, -0.025, 0.86, 0.36, 0.03);
      posterCard(dm, 'sg_logs', { w: 0.8, wave: 0, pins: 'none' }); // r10-posters: painted board, OFL type on real planks
      dm.pop();
      dm.pop();
    }
    // a few stones and a stump to sit on
    for (let i = 0; i < 4; i++) rock(dm, lr, lr.range(-3, 3), 0, lr.range(2.6, 3.4), 0.3, 0.2, 0.3);
    deck.add(dm.build({ name: 'log_deck' }));
    anchors.log_deck = anchor(group, 'log_deck', lx, g + 0.3, lz + 0.6, Math.PI / 2);
    anchors.log_deck.userData = { w: 4.8, d: 3.6 };
    for (const z of [-2.2, 0, 2.2]) cols.box(lx, g + 0.14, lz + z, 2.4, 0.15, 0.16);
    cols.box(lx, g + 0.6, lz - 2.9, 0.9, 0.5, 2.9);
  }

  // ---- round 5: the lived-in layer (src/places/store/): porch, lot, community corner, post office, merchandise
  const q = qualityLevel();
  const glow: DressStore['glow'] = { flick: [], halos: [] };
  const dms = new Mesher();
  const dctx: DressStore = {
    ms, dms, cols, group, anchors, pending, updaters, q, glow,
    ground: (x, z) => heightAt(...toWorld(sp, x, z)) - gy,
    dims: { W, D, T, FLOOR, CEIL, IX, IZ, PORCH },
  };
  dressExterior(dctx);
  dressInterior(dctx);
  dressTourist(dctx); // r10-tourist
  group.add(shelfStock.build(group)); // r7-pack: every stocked product and the depth of every shelf, batched

  // ---- static mesh
  const mesh = ms.build({ name: 'store_static', noCast: ['sp', 'sp_ds', 'grime', 'glowadd', 'glowcool', 'puddle', 'sp_glow'] });
  const clutter = dms.build({ name: 'store_clutter', cast: false });
  group.add(clutter);
  // the small stuff inside only exists when you're close enough to see it through a window
  {
    const centre = new THREE.Vector3(sp.x, gy + 1.5, sp.z);
    clutter.userData.nearOnly = true;
    let shown = true;
    updaters.push(() => {
      const v = G.uCamPos.value.distanceToSquared(centre) < 24 * 24;
      if (v !== shown) { shown = v; for (const o of group.children) if (o.userData.nearOnly) o.visible = v; }
    });
  }
  group.add(mesh);
  await Promise.all(pending);
  // r10-shop: copies of a model share materials: one draw per material, the room's and the yard's apart (the room's
  // go dark from afar with the rest of the interior)
  const merged = mergeModels(group, (o) => (Math.abs(o.position.x) < IX && Math.abs(o.position.z) < IZ && o.position.y < CEIL ? 'in' : 'out'));
  photorealStore(group); // r7-pack: scanned PBR wood, paint and tin on the store's own meshes
  shelfStock.seal(); // r7-pack: the front facings draw as instances, their own meshes stay as pickup proxies

  // ---- pickups: every stocked product (and hung tool) is a 'pickup' with userData.itemId
  for (const { obj, itemId } of stockList) {
    const it = ITEMS[itemId];
    obj.userData.itemId = itemId;
    registerInteractable(obj, {
      kind: 'pickup',
      label: () => (it.price > 0 ? `${it.name}  $${it.price}` : it.name),
      use: (ctx) => ctx.game?.placeAction?.('pickup', { ...ctx, itemId, object: obj }),
      reach: 2.4,
    });
  }

  // r7-pack: draw-call savers (src/places/packaging/batch.ts). Plain paints and candy glazes share one vertex-coloured
  // mesh per shading class; the static casters (the building, the heavy furniture) cast through one depth-only
  // stand-in, so the lamp's six shadow faces and the sun draw them once; the interior is skipped from beyond 25 m of
  // the door (what is already near-only keeps its own rule; lamps, neon and the register always stay).
  mergeFlatColours(mesh);
  mergeFlatColours(clutter);
  {
    const STILL = new Set(['Rockingchair_01', 'wooden_stool_01', 'Barrel_01', 'wall_clock', 'wooden_crate_01', 'CheeseBox_01', 'metal_jerrycan']);
    group.add(bakeShadowCasters(group, [mesh, ...merged.filter((m) => m.castShadow), ...group.children.filter((o) => STILL.has(o.userData.propId) && !hasInteractable(o))])); // r10-shop: + the merged models
  }
  {
    group.updateMatrixWorld(true);
    const inv = new THREE.Matrix4().copy(group.matrixWorld).invert();
    const room = new THREE.Box3(new THREE.Vector3(-IX - 0.05, FLOOR - 0.15, -IZ - 0.05), new THREE.Vector3(IX + 0.05, CEIL + 0.15, IZ + 0.05));
    const bb = new THREE.Box3(), part = new THREE.Box3();
    const inside: THREE.Object3D[] = [];
    const consider = (o: THREE.Object3D, top: boolean): void => {
      if (top && (o === mesh || o.name === 'store_register' || o.name === 'shadow_casters' || o.name.startsWith('neon') || o.userData.nearOnly)) return;
      if (o.userData.lamp || (o as THREE.Light).isLight || o.userData.loose) return; // r10-shop: loose props get carried off
      let lit = false, draws = 0;
      bb.makeEmpty();
      o.traverse((c) => {
        if ((c as THREE.Light).isLight || c.userData.lamp) lit = true;
        const m = c as THREE.Mesh;
        if (!m.isMesh) return;
        if ((Array.isArray(m.material) ? m.material : [m.material]).some((x) => x.visible)) draws++;
        const im = m as unknown as THREE.InstancedMesh & THREE.BatchedMesh;
        if ((im.isInstancedMesh || im.isBatchedMesh) && !im.boundingBox) im.computeBoundingBox();
        const g = m.geometry as THREE.BufferGeometry;
        if (!g.boundingBox) g.computeBoundingBox();
        part.copy(im.isInstancedMesh || im.isBatchedMesh ? im.boundingBox! : g.boundingBox!).applyMatrix4(m.matrixWorld).applyMatrix4(inv);
        bb.union(part);
      });
      // the display windows' dressing stays (it reads from the road)
      if (draws === 0 || bb.isEmpty() || !room.containsBox(bb) || bb.max.z > IZ - 0.9) return;
      // something with a light in it (the stove's fire): its unlit parts go, the light stays
      if (lit) { if (top) for (const c of [...o.children]) consider(c, false); return; }
      inside.push(o);
      o.userData.interiorCull = true;
    };
    for (const o of group.children) consider(o, true);
    const [dxw, dzw] = toWorld(sp, dh.c, D / 2);
    const door = new THREE.Vector3(dxw, gy + FLOOR + 1.1, dzw);
    let shown = true;
    updaters.push(() => {
      const d2 = G.uCamPos.value.distanceToSquared(door);
      const v = shown ? d2 < 26 * 26 : d2 < 24 * 24;
      if (v !== shown) { shown = v; for (const o of inside) o.visible = v; }
    });
  }

  // ---- lamps on/off
  let lampLevel = 1;
  const glassM = glassMaterial('store');
  let t = 0;
  const haloBase = glow.halos.map((m) => (m as THREE.MeshBasicMaterial).color.clone());
  const poolMats = ['glowadd', 'glowcool'].map((k) => placeMat(k) as THREE.MeshBasicMaterial);
  const poolBase = poolMats.map((m) => m.color.clone());
  const flickBase = glow.flick.map((m) => m.color.clone());
  let stutter = 0, nextStutter = 3;
  updaters.push((dt) => {
    t += dt;
    // the tired N: dead for a beat, buzzes back
    nextStutter -= dt;
    if (nextStutter < 0) { stutter = 0.25 + (t * 7.3 % 1) * 0.9; nextStutter = 4 + (t * 13.7 % 1) * 9; }
    stutter = Math.max(0, stutter - dt);
    const on = stutter > 0 ? (Math.sin(t * 90) > 0.3 ? 0.15 : 0.9) : 1;
    for (let i = 0; i < glow.flick.length; i++) glow.flick[i].color.copy(flickBase[i]).multiplyScalar(on * lampLevel);
    const h = (group.userData.game as { hour?: number } | undefined)?.hour ?? 20;
    const night = h > 19.5 || h < 6 ? 1 : h > 18 ? (h - 18) / 1.5 : h < 7.5 ? (7.5 - h) / 1.5 : 0;
    const k = (0.3 + 0.7 * night) * lampLevel;
    for (let i = 0; i < glow.halos.length; i++) (glow.halos[i] as THREE.MeshBasicMaterial).color.copy(haloBase[i]).multiplyScalar(k);
    for (let i = 0; i < poolMats.length; i++) poolMats[i].color.copy(poolBase[i]).multiplyScalar(0.45 + 0.55 * night);
    setGlow((0.75 + 0.5 * night) * lampLevel);
    for (const l of lamps) l.light.intensity = l.base * lampLevel * (0.97 + 0.03 * flicker(t * 0.3, l.base));
    for (const s of spill) s.intensity = 7 * lampLevel;
    glassM.emissiveIntensity = 0.45 * lampLevel;
  });
  group.traverse((o) => { if (o.userData.lamp) ((o as THREE.Mesh).material as THREE.MeshStandardMaterial).emissiveIntensity = 1.6; });

  // r10-shop: in the game (physics up), the loose props become Rapier bodies you can pick up, knock over and throw
  {
    let asked = false;
    updaters.push(() => {
      if (asked) return;
      const gm = group.userData.game as { hands?: unknown; scene?: THREE.Scene } | undefined;
      if (!gm?.hands || !gm.scene || !group.parent) return;
      asked = true;
      makeLoose(group).catch((e) => console.warn('store loose props', e));
    });
  }
  const cull = lightCuller(new THREE.Vector3(sp.x, gy + 1.5, sp.z), lights, 90);
  updaters.push(() => {
    const k = cull();
    if (k < 1) for (const l of lights) l.intensity *= k;
  });
  const interior = interiorBoxes(sp.x, gy, sp.z, rot, -IX, IX, -IZ, IZ, FLOOR - 0.1, CEIL + 0.1);
  return {
    group,
    colliders: cols.toWorld(sp.x, gy, sp.z, rot),
    anchors,
    lights,
    stove: { setFire: (l: number) => stove.setFire(l) },
    update: (dt: number) => { for (const u of updaters) u(dt); },
    interior,
    pins,
    setLamps: (l: number) => {
      lampLevel = Math.max(0, Math.min(1, l));
      group.traverse((o) => { if (o.userData.lamp) ((o as THREE.Mesh).material as THREE.MeshStandardMaterial).emissiveIntensity = 1.6 * lampLevel; });
    },
  };

  function product(parent: THREE.Object3D, id: string, x: number, y: number, z: number, ry: number): THREE.Object3D {
    const o = buildProduct(id);
    o.position.set(x, y, z);
    o.rotation.y = ry;
    parent.add(o);
    return o;
  }
}

// ---------------------------------------------------------------------------------------------- helpers
/** r9-props: vertical tongue-and-groove boards (~95 mm, chamfered so the joints read) over a len x h face whose
 *  centre-bottom is (x, y0, z), facing local +Z after the yaw; 20 mm thick, centred on that plane, no back faces */
function vBoards(ms: Mesher, rnd: Rand, x: number, y0: number, z: number, len: number, h: number, ry: number, mat = 'boards_green'): void {
  const nb = Math.max(1, Math.round(len / 0.095)), bw = len / nb;
  ms.pushT(x, y0 + h / 2, z, ry);
  for (let i = 0; i < nb; i++) {
    ms.pushT(-len / 2 + (i + 0.5) * bw, rnd.range(-0.002, 0.002), 0, 0, 0, rnd.range(-0.002, 0.002));
    box(ms, mat, bw - 0.003, h, 0.02, { grain: 'y', uv: [rnd.range(0, 2), rnd.range(0, 2)], bevel: 0.004, faces: { nz: null } });
    ms.pop();
  }
  ms.pop();
}

function toWorld(sp: { x: number; z: number; rot?: number }, lx: number, lz: number): [number, number] {
  const c = Math.cos(sp.rot ?? 0), s = Math.sin(sp.rot ?? 0);
  return [sp.x + c * lx + s * lz, sp.z - s * lx + c * lz];
}

function fitHeight(o: THREE.Object3D | null, h: number): void {
  if (!o) return;
  const bb = new THREE.Box3().setFromObject(o);
  const s = bb.getSize(new THREE.Vector3());
  if (s.y > h * 1.6) o.scale.multiplyScalar(h / s.y);
}

/** the old gas pump: a tall cabinet with a face plate, a glass globe on top, a hose and nozzle */
function gasPump(ms: Mesher, x: number, y: number, z: number, ry: number): void {
  const r = new Rand(4);
  ms.pushT(x, y, z, ry);
  // base plinth and the tapered body (red painted, rusty)
  boxAt(ms, 'iron', 0, 0.06, 0, 0.5, 0.12, 0.42, 0, { bevel: 0.02 });
  // r9-props: the body in rounded-corner sections (plinth, cabinet, collar, head, cap), not a four-sided lathe
  const rr = (hx: number, hz: number, rad: number) => {
    const sh = new THREE.Shape();
    sh.moveTo(-hx + rad, -hz); sh.lineTo(hx - rad, -hz); sh.quadraticCurveTo(hx, -hz, hx, -hz + rad);
    sh.lineTo(hx, hz - rad); sh.quadraticCurveTo(hx, hz, hx - rad, hz); sh.lineTo(-hx + rad, hz);
    sh.quadraticCurveTo(-hx, hz, -hx, hz - rad); sh.lineTo(-hx, -hz + rad); sh.quadraticCurveTo(-hx, -hz, -hx + rad, -hz);
    return sh;
  };
  for (const [y0, y1, hx, rad, bv] of [[0.12, 0.17, 0.175, 0.03, 0.008], [0.17, 1.27, 0.152, 0.04, 0.006], [1.27, 1.32, 0.168, 0.04, 0.006], [1.32, 1.57, 0.172, 0.045, 0.01], [1.57, 1.63, 0.13, 0.04, 0.012]] as [number, number, number, number, number][]) {
    ms.pushT(0, y0 + bv, 0, 0, -Math.PI / 2);
    extrude(ms, 'rusty_red', rr(hx - bv, hx - bv, rad), y1 - y0 - 2 * bv, { bevel: bv, curveSegments: 3 });
    ms.pop();
  }
  // face plates front and back
  // r10-posters: porcelain enamel face plates (OFL type, chips from a real chipped-enamel scan)
  for (const s of [1, -1]) {
    ms.pushT(0, 0.12 + 0.86, s * 0.17 - s * 0.0015, s > 0 ? 0 : Math.PI, -0.02 * s); // r10-posters: top clear of the collar
    posterCard(ms, 'sg_pump', { w: 0.3, wave: 0, pins: 'none' });
    ms.pop();
  }
  // globe: glass ball with a painted band
  ms.pushT(0, 1.66, 0);
  const [g0, gv0, g1, gv1] = SIGNS.uv('pump_globe');
  lathe(ms, 'signs', [[0.0, 0], [0.06, 0.0], [0.15, 0.06], [0.17, 0.16], [0.15, 0.26], [0.06, 0.32], [0, 0.32]], 16, { uNorm: true, vNorm: true, uv: [g0, gv0, g1, gv1] });
  ms.pop();
  // hose hanging from the side, nozzle in its holster
  tube(ms, 'soot', [V(0.2, 1.2, 0), V(0.32, 1.0, 0.05), V(0.36, 0.5, 0.12), V(0.3, 0.25, 0.2), V(0.25, 0.7, 0.22), V(0.24, 0.9, 0.18)], 0.016, 6);
  boxAt(ms, 'galv', 0.24, 0.95, 0.15, 0.05, 0.12, 0.05, 0, {}, 0.4);
  tube(ms, 'galv', [V(0.24, 0.92, 0.18), V(0.24, 0.85, 0.3)], 0.01, 5);
  void r;
  ms.pop();
}

let pegDone = false;
function ensurePegMat(): void {
  if (pegDone) return;
  pegDone = true;
  // r10-shop: real pegboard holes (1/4" punched holes on a 1" grid: 2 x 2 per 5 cm tile) at 64 px per tile, round with a
  // soft punched edge, linear filtered (was 2 x 2 nearest texels: square dots)
  const N = 64, c = document.createElement('canvas');
  c.width = c.height = N;
  const g = c.getContext('2d')!;
  g.clearRect(0, 0, N, N);
  for (const cx of [N / 4, (3 * N) / 4]) for (const cy of [N / 4, (3 * N) / 4]) {
    const gr = g.createRadialGradient(cx - 0.6, cy - 0.6, 0, cx, cy, 4.6);
    gr.addColorStop(0, 'rgba(6,5,4,1)'); gr.addColorStop(0.62, 'rgba(14,10,7,1)'); gr.addColorStop(0.82, 'rgba(60,44,30,0.9)'); gr.addColorStop(1, 'rgba(60,44,30,0)');
    g.fillStyle = gr; g.beginPath(); g.arc(cx, cy, 4.6, 0, Math.PI * 2); g.fill();
  }
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  t.colorSpace = THREE.SRGBColorSpace;
  // blended (not alpha-tested): from across the room the mipmapped holes read as the board's fine dark texture
  defineMat('pegholes', new THREE.MeshStandardMaterial({ map: t, transparent: true, roughness: 1, color: 0xffffff, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
}

let corkDone = false;
function ensureCorkMat(): void {
  if (corkDone) return;
  corkDone = true;
  // r10-shop: agglomerated cork at 512 px over 0.5 m: thousands of granules in four browns, a few dark flecks and old
  // pin holes, linear filtered (was a 64 px nearest noise tile)
  const N = 512, c = document.createElement('canvas');
  c.width = c.height = N;
  const g = c.getContext('2d')!;
  const r = new Rand(99);
  g.fillStyle = '#8a6040'; g.fillRect(0, 0, N, N);
  const tones = ['#a47852', '#94683f', '#b98d62', '#7a5232', '#c49a6c', '#6c4428'];
  for (let i = 0; i < 26000; i++) {
    const x = r.next() * N, y = r.next() * N, rad = 0.6 + r.next() * r.next() * 3.4;
    g.fillStyle = tones[r.int(0, tones.length - 1)];
    g.globalAlpha = 0.55 + r.next() * 0.45;
    g.beginPath(); g.ellipse(x, y, rad, rad * (0.6 + r.next() * 0.5), r.next() * 3, 0, Math.PI * 2); g.fill();
  }
  g.globalAlpha = 1;
  for (let i = 0; i < 260; i++) { g.fillStyle = 'rgba(40,24,12,0.85)'; g.beginPath(); g.arc(r.next() * N, r.next() * N, 0.8 + r.next() * 1.2, 0, Math.PI * 2); g.fill(); }
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 8;
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  t.repeat.set(2, 2);
  defineMat('cork', new THREE.MeshStandardMaterial({ map: t, roughness: 1 }));
}

let dsDone = false;
function ensureDsBlanket(): void {
  if (dsDone) return;
  dsDone = true;
  // the wool texture as a double-sided curtain
  defineMat('blanket_ds', new THREE.MeshStandardMaterial({ map: placeTex('blanket'), roughness: 1, side: THREE.DoubleSide }));
}

let checker: THREE.Texture | null = null;
function checkerTex(): THREE.Texture {
  if (checker) return checker;
  // r10-shop: a hand-painted board at 512 px (worn squares with grain streaks, a border, turned checkers with rims and
  // a soft shadow mid-game), linear filtered (was 32 px of nearest squares)
  const N = 512, c = document.createElement('canvas');
  c.width = c.height = N;
  const g = c.getContext('2d')!;
  const r = new Rand(4242);
  g.fillStyle = '#5a3a22'; g.fillRect(0, 0, N, N);
  const m = 24, sq = (N - 2 * m) / 8;
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    g.fillStyle = (x + y) % 2 ? '#2c1c12' : '#c9b386';
    g.fillRect(m + x * sq, m + y * sq, sq, sq);
    for (let k = 0; k < 9; k++) {
      g.fillStyle = (x + y) % 2 ? 'rgba(70,46,28,0.35)' : 'rgba(150,120,80,0.35)';
      g.fillRect(m + x * sq, m + y * sq + r.next() * sq, sq, 0.6 + r.next() * 1.6);
    }
  }
  g.strokeStyle = 'rgba(20,12,8,0.8)'; g.lineWidth = 3; g.strokeRect(m - 2, m - 2, N - 2 * m + 4, N - 2 * m + 4);
  const piece = (ix: number, iy: number, col: string, rim: string): void => {
    const cx = m + (ix + 0.5) * sq + r.range(-3, 3), cy = m + (iy + 0.5) * sq + r.range(-3, 3), rad = sq * 0.38;
    g.fillStyle = 'rgba(0,0,0,0.35)'; g.beginPath(); g.arc(cx + 3, cy + 4, rad, 0, Math.PI * 2); g.fill();
    const gr = g.createRadialGradient(cx - rad * 0.3, cy - rad * 0.3, rad * 0.1, cx, cy, rad);
    gr.addColorStop(0, rim); gr.addColorStop(1, col);
    g.fillStyle = gr; g.beginPath(); g.arc(cx, cy, rad, 0, Math.PI * 2); g.fill();
    g.strokeStyle = rim; g.lineWidth = 2; g.beginPath(); g.arc(cx, cy, rad * 0.68, 0, Math.PI * 2); g.stroke();
  };
  for (const [x, y] of [[1, 0], [3, 0], [5, 0], [0, 1], [2, 1], [6, 1], [1, 2], [5, 2], [4, 3]]) piece(x, y, '#7a1410', '#c03a2a');
  for (const [x, y] of [[0, 7], [2, 7], [6, 7], [1, 6], [3, 6], [7, 6], [2, 5], [6, 5], [3, 4]]) piece(x, y, '#141210', '#4a4440');
  checker = new THREE.CanvasTexture(c);
  checker.magFilter = THREE.LinearFilter; checker.minFilter = THREE.LinearMipmapLinearFilter; checker.anisotropy = 8; checker.colorSpace = THREE.SRGBColorSpace;
  return checker;
}
