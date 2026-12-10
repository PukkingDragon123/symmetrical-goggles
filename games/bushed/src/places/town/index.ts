// Grosnez, Ont. (pop. 412): the little town at the west end of the highway where the game begins. One paved Main
// Street running north off the highway, false-front shops on both sides (Chez Ginette's diner, the hardware, the
// post office, the Hôtel Grosnez and its tavern, the bait shop and laundromat, an empty store for rent), the Gaz Bar
// on the corner with its canopy and pumps, power lines, parked cars, the church closing the end of the street, and
// on the corner lot the town's roadside giant: Boog, who points the way east to Kettle Lake.
//
//   const town = await buildTown();  game.addPlace(town);      (installTown(game) does both)
//   town.anchors.truck_park   where the player's truck waits, nose south, outside the diner (+Z of the anchor = ahead)
//   town.anchors.statue / statue_head / stop_sign / junction / town_exit / diner_door
//
// Layout: Main Street is x = SPOTS.town.x (-664), from the highway (z -594) north to the church (z -712). The town pad
// is level (src/world/layout.ts); everything stands on heightAt().
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import type { Place, Collider } from '../kit';
import { SPOTS, heightAt, ROADS } from '../../world/layout';
import { TMesh } from './geo';
import { canvasMat, uTownGround } from './mats';
import { paintSign, paintInterior, paintAwning, loadTownFonts, type InteriorKind, type SignLine } from './signs'; // r12-fonts: no welcome / STOP boards
import { buildBoogStatue } from './statue';
import { loadProp } from '../props';
import { G } from '../../gfx/globals';
import { crunchMaterial } from '../../gfx/crunch';
import { TOWN_BUILDINGS, buildingCols, buildingObject, hasBuilding, mergeByMaterial, preloadBuildings } from '../../world/reserve/buildings'; // r12-buildings
import { FONT } from '../../ui/type'; // r13-fonts: the pixel font tokens

export const MX = SPOTS.town.x;
/** half width of the street (curb line) and the sidewalk's outer edge (facade line) */
const CURB = 5.8, WALK = 8.2;
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

/** where the truck waits at the start: west parking lane outside the diner, facing south toward the highway */
export const TRUCK_PARK = { x: MX - 4.25, z: -622.5, heading: 0 };

// ---------------------------------------------------------------------------------------------- buildings
/** r12-fonts: the shop fascias that stay (signs cut back to the few a place needs): Chez Ginette's diner (the opening
 *  cinematic parks outside it) and the Gaz Bar's dépanneur at the pumps; the other storefronts carry no sign */
const KEEP_TOWN_SIGNS = new Set([1, 10]);
interface ShopOpts {
  /** centre of the facade along the street (world z) and which side (-1 west, facing east; +1 east, facing west) */
  zc: number; side: -1 | 1;
  /** set back from the facade line (m) */
  back?: number;
  w: number; d: number; h: number; eave: number; storeys: 1 | 2;
  wall: string; trim: string;
  sign?: { lines: SignLine[]; bg: string; bg2?: string; border?: string; w?: number; h?: number };
  awning?: [string, string];
  interior: InteriorKind;
  door?: number;
  roof?: 'flat' | 'gable';
  upper?: number;
  seed: number;
  /** a ghost sign painted on the side wall */
  boarded?: boolean;
  /** r12-buildings: the realistic model of this building (tools/blender/buildings/town.py); the sign and awning stay */
  model?: string;
  /** r12-buildings: draw only the sign and awning (the model is placed by the caller) */
  bare?: boolean;
}

// r12-buildings: realistic models in place of the faceted buildings (same footprints). A model's frame is its footprint
// centre; a facade frame's origin is the foot of the front wall, so it goes at (0, 0, -D/2) of that frame. They are
// collected here and merged by material once the street is built (~20 draws for the whole of Main Street).
const townModels: THREE.Object3D[] = [];
function townModel(ms: TMesh, cols: Collider[], name: string | undefined, frame: THREE.Matrix4, D: number, glass: string): boolean {
  if (!name || !hasBuilding(name)) return false;
  const o = buildingObject(name, ms.extra.get(glass) ?? null);
  if (!o) return false;
  const m = frame.clone().multiply(new THREE.Matrix4().makeTranslation(0, 0, -D / 2));
  o.applyMatrix4(m);
  townModels.push(o);
  const ry = new THREE.Euler().setFromRotationMatrix(m, 'YXZ').y;
  for (const c of buildingCols(name)) {
    const p = new THREE.Vector3(c.c[0], c.c[1], c.c[2]).applyMatrix4(m);
    cols.push({ kind: 'box', pos: [p.x, p.y, p.z], half: [c.h[0], c.h[1], c.h[2]], rotY: ry + c.ry });
  }
  return true;
}

/** the local frame of a facade: origin at the bottom centre of the facade, +Z out to the street, +X to the right */
function facadeFrame(o: { zc: number; side: -1 | 1; back?: number }, y: number): THREE.Matrix4 {
  const x = MX + o.side * (WALK + (o.back ?? 0));
  const rot = o.side < 0 ? Math.PI / 2 : -Math.PI / 2;
  return new THREE.Matrix4().makeRotationY(rot).setPosition(x, y, o.zc);
}

const interiors = new Map<string, THREE.Material>();
function interiorMat(ms: TMesh, kind: InteriorKind, seed: number): string {
  const key = `int_${kind}_${seed % 3}`;
  if (!ms.extra.has(key)) {
    let m = interiors.get(key);
    if (!m) { m = canvasMat(paintInterior(kind, 256, 192, seed % 3), { glass: true, glow: kind === 'empty' ? 0.1 : 1.2, day: 0.06 }); interiors.set(key, m); }
    ms.extra.set(key, m);
  }
  return key;
}

/** a window or door opening in the facade: reveals, a sill, frame and mullions, the painted room behind the glass */
function opening(ms: TMesh, x0: number, x1: number, y0: number, y1: number, trim: string, glass: string, o: { sill?: boolean; mull?: number; door?: boolean; transom?: boolean } = {}): void {
  const dep = 0.14;
  // reveals
  ms.quad(trim, V(x0, y0, 0), V(x0, y0, -dep), V(x0, y1, -dep), V(x0, y1, 0));
  ms.quad(trim, V(x1, y0, -dep), V(x1, y0, 0), V(x1, y1, 0), V(x1, y1, -dep));
  ms.quad(trim, V(x0, y1, 0), V(x0, y1, -dep), V(x1, y1, -dep), V(x1, y1, 0));
  ms.quad(trim, V(x0, y0, -dep), V(x0, y0, 0), V(x1, y0, 0), V(x1, y0, -dep));
  // casing around the opening, proud of the wall
  const cw = 0.09;
  ms.box(trim, (x0 + x1) / 2, y1 + cw / 2, 0.025, x1 - x0 + cw * 2, cw, 0.05, { skip: 'k' });
  ms.box(trim, x0 - cw / 2, (y0 + y1) / 2, 0.025, cw, y1 - y0, 0.05, { skip: 'kbt' });
  ms.box(trim, x1 + cw / 2, (y0 + y1) / 2, 0.025, cw, y1 - y0, 0.05, { skip: 'kbt' });
  if (o.sill !== false && !o.door) ms.box(trim, (x0 + x1) / 2, y0 - 0.04, 0.06, x1 - x0 + 0.3, 0.07, 0.16, { skip: 'k' });
  if (o.door) {
    // a panelled door with a glazed upper half
    const ym = y0 + (y1 - y0) * 0.45;
    ms.quad('door_wood', V(x0, y0, -dep + 0.02), V(x1, y0, -dep + 0.02), V(x1, ym, -dep + 0.02), V(x0, ym, -dep + 0.02));
    ms.box('door_wood', (x0 + x1) / 2, ym + 0.03, -dep + 0.04, x1 - x0, 0.06, 0.04);
    ms.quad(glass, V(x0 + 0.08, ym + 0.06, -dep + 0.02), V(x1 - 0.08, ym + 0.06, -dep + 0.02), V(x1 - 0.08, y1 - 0.06, -dep + 0.02), V(x0 + 0.08, y1 - 0.06, -dep + 0.02), [0, 0], true);
    ms.box('steel', x1 - 0.12, y0 + 1.0, -dep + 0.06, 0.03, 0.03, 0.08);
    return;
  }
  ms.quad(glass, V(x0, y0, -dep + 0.02), V(x1, y0, -dep + 0.02), V(x1, y1, -dep + 0.02), V(x0, y1, -dep + 0.02), [0, 0], true);
  // mullions
  const n = o.mull ?? 0;
  for (let k = 1; k <= n; k++) {
    const x = x0 + ((x1 - x0) * k) / (n + 1);
    ms.box(trim, x, (y0 + y1) / 2, -dep + 0.05, 0.06, y1 - y0, 0.05, { skip: 'k' });
  }
  if (o.transom) ms.box(trim, (x0 + x1) / 2, y1 - (y1 - y0) * 0.22, -dep + 0.05, x1 - x0, 0.06, 0.05, { skip: 'k' });
  else if (y1 - y0 > 1.1 && y1 - y0 < 1.9) ms.box(trim, (x0 + x1) / 2, (y0 + y1) / 2, -dep + 0.05, x1 - x0, 0.05, 0.05, { skip: 'k' });
}

/** a false-front shop: the tall square front hiding a lower building behind it */
function shop(ms: TMesh, cols: Collider[], o: ShopOpts, gy: number): void {
  ms.m.copy(facadeFrame(o, gy));
  const W = o.w, D = o.d, H = o.h, E = o.eave;
  const holes: [number, number, number, number][] = [];
  const glass = interiorMat(ms, o.interior, o.seed);
  const model = o.bare || townModel(ms, cols, o.model, facadeFrame(o, gy), D, glass); // r12-buildings
  // the storefront: big windows either side of a recessed door
  const doorX = o.door ?? 0;
  const dw = 1.05;
  holes.push([doorX - dw / 2, doorX + dw / 2, 0.08, 2.25]);
  const spans: [number, number][] = [[-W / 2 + 0.55, doorX - dw / 2 - 0.45], [doorX + dw / 2 + 0.45, W / 2 - 0.55]];
  const shopWin: [number, number, number, number][] = [];
  for (const [a, b] of spans) {
    if (b - a < 1.2) continue;
    const n = Math.max(1, Math.round((b - a) / 3.2));
    const seg = (b - a) / n;
    for (let k = 0; k < n; k++) shopWin.push([a + seg * k + 0.12, a + seg * (k + 1) - 0.12, 0.72, 2.75]);
  }
  holes.push(...shopWin);
  // the upper storey's windows
  const upper: [number, number, number, number][] = [];
  if (o.storeys === 2) {
    const n = o.upper ?? Math.max(2, Math.floor(W / 3));
    for (let k = 0; k < n; k++) {
      const x = -W / 2 + (W * (k + 0.5)) / n;
      upper.push([x - 0.45, x + 0.45, 4.35, 5.85]);
    }
    holes.push(...upper);
  }
  if (!model) { // r12-buildings: the faceted front only without a model
  if (o.boarded) {
    // boards nailed over the windows instead of glass
    ms.wall(o.wall, -W / 2, W / 2, 0, H, 0, holes);
    for (const h of [...shopWin, ...upper]) {
      opening(ms, h[0], h[1], h[2], h[3], o.trim, glass, {});
      for (let k = 0; k < 3; k++) {
        const y = h[2] + ((h[3] - h[2]) * (k + 0.5)) / 3;
        ms.box('siding_old', (h[0] + h[1]) / 2, y, 0.04, h[1] - h[0] + 0.3, 0.22, 0.03);
      }
    }
  } else {
    ms.wall(o.wall, -W / 2, W / 2, 0, H, 0, holes);
    for (const h of shopWin) opening(ms, h[0], h[1], h[2], h[3], o.trim, glass, { mull: h[1] - h[0] > 2.2 ? 1 : 0, transom: true });
    for (const h of upper) opening(ms, h[0], h[1], h[2], h[3], o.trim, glass, {});
  }
  opening(ms, doorX - dw / 2, doorX + dw / 2, 0.08, 2.25, o.trim, glass, { door: true });
  // a kickplate under the shop windows, pilasters at the corners, the cornice and its brackets
  for (const h of shopWin) ms.box(o.trim, (h[0] + h[1]) / 2, 0.36, 0.04, h[1] - h[0] + 0.2, 0.72, 0.08, { skip: 'k' });
  for (const sx of [-1, 1]) ms.box(o.trim, sx * (W / 2 - 0.13), H / 2, 0.06, 0.26, H, 0.12, { skip: 'k' });
  ms.box(o.trim, 0, H - 0.18, 0.16, W + 0.3, 0.36, 0.34, {});
  ms.box(o.trim, 0, H - 0.42, 0.08, W, 0.12, 0.16, { skip: 'k' });
  for (let k = 0; k <= Math.round(W / 2.2); k++) {
    const x = -W / 2 + 0.3 + ((W - 0.6) * k) / Math.round(W / 2.2);
    ms.box(o.trim, x, H - 0.58, 0.12, 0.14, 0.3, 0.2, { skip: 'k' });
  }
  } // r12-buildings
  // the band over the storefront: sign board
  if (o.sign && KEEP_TOWN_SIGNS.has(o.seed)) { // r12-fonts
    const sw = o.sign.w ?? Math.min(W - 1.2, 9), sh = o.sign.h ?? 0.95;
    const sy = o.storeys === 2 ? 3.45 : Math.min(H - 1.05, 3.55);
    const key = `sign_${o.seed}`;
    const ppm = 120;
    ms.extra.set(key, canvasMat(paintSign({ res: 1.6, w: Math.round(sw * ppm), h: Math.round(sh * ppm), bg: o.sign.bg, bg2: o.sign.bg2, border: o.sign.border, lines: o.sign.lines, seed: o.seed }), { rough: 0.7 }));
    ms.box(o.trim, 0, sy, 0.05, sw + 0.16, sh + 0.16, 0.08, { skip: 'k' });
    ms.quad(key, V(-sw / 2, sy - sh / 2, 0.092), V(sw / 2, sy - sh / 2, 0.092), V(sw / 2, sy + sh / 2, 0.092), V(-sw / 2, sy + sh / 2, 0.092), [0, 0], true);
  }
  // an awning over the shop windows: a sloped striped canvas with a valance
  if (o.awning) {
    const key = `awn_${o.awning.join('')}`;
    if (!ms.extra.has(key)) {
      const m = canvasMat(paintAwning(o.awning[0], o.awning[1], 256, 128, o.seed), { rough: 0.95 });
      m.side = THREE.DoubleSide;
      ms.extra.set(key, m);
    }
    const ay = 2.95, out = 1.5, drop = 0.6;
    ms.quad(key, V(-W / 2 + 0.4, ay - drop, out), V(W / 2 - 0.4, ay - drop, out), V(W / 2 - 0.4, ay, 0.02), V(-W / 2 + 0.4, ay, 0.02), [0, 0], true);
    ms.quad(key, V(-W / 2 + 0.4, ay - drop - 0.25, out), V(W / 2 - 0.4, ay - drop - 0.25, out), V(W / 2 - 0.4, ay - drop, out), V(-W / 2 + 0.4, ay - drop, out), [0, 0], true);
    for (const sx of [-1, 1]) ms.quad(key, V(sx * (W / 2 - 0.4), ay - drop, out), V(sx * (W / 2 - 0.4), ay, 0.02), V(sx * (W / 2 - 0.4), ay - 0.02, 0.02), V(sx * (W / 2 - 0.4), ay - drop - 0.02, out), [0, 0], true);
  }
  if (!model) { // r12-buildings: the faceted body only without a model
  // the body behind the front: side walls, back wall, roof
  const sideWin = (sx: number) => {
    const hs: [number, number, number, number][] = [];
    for (let z = -2.5; z > -D + 1.5; z -= 4) hs.push([z - 0.5, z + 0.5, 1.0, 2.2]);
    return hs;
  };
  for (const sx of [-1, 1]) {
    ms.m.copy(facadeFrame(o, gy)).multiply(new THREE.Matrix4().makeRotationY(sx * Math.PI / 2).setPosition(sx * W / 2, 0, 0));
    // in this frame +z points out of the side wall, x runs back (-D..0) for sx = 1 (mirrored for sx = -1)
    const hs = sideWin(sx).map(([a, b, c, d]) => (sx > 0 ? [-b, -a, c, d] : [a, b, c, d]) as [number, number, number, number]);
    const x0 = sx > 0 ? 0 : -D, x1 = sx > 0 ? D : 0;
    ms.wall(o.wall, x0, x1, 0, E, 0, hs);
    for (const h of hs) opening(ms, h[0], h[1], h[2], h[3], o.trim, glass, {});
    ms.box(o.trim, sx > 0 ? D - 0.1 : -D + 0.1, E / 2, 0.05, 0.2, E, 0.1, { skip: 'k' });
  }
  ms.m.copy(facadeFrame(o, gy));
  ms.wall(o.wall, -W / 2, W / 2, 0, E, -D, [], true);
  // the back face of the false front above the roof
  ms.wall(o.wall, -W / 2, W / 2, E, H, -0.2, [], true);
  ms.box(o.trim, 0, H + 0.03, -0.1, W + 0.1, 0.06, 0.4, {});
  ms.box(o.trim, -W / 2, (H + E) / 2, -0.1, 0.06, H - E, 0.2, { skip: 'tb' });
  ms.box(o.trim, W / 2, (H + E) / 2, -0.1, 0.06, H - E, 0.2, { skip: 'tb' });
  if ((o.roof ?? 'flat') === 'flat') {
    // a tin roof sloping gently to the back
    ms.quad('tin', V(-W / 2 - 0.15, E + 0.3, -0.15), V(W / 2 + 0.15, E + 0.3, -0.15), V(W / 2 + 0.15, E - 0.05, -D - 0.3), V(-W / 2 - 0.15, E - 0.05, -D - 0.3), [0, 0]);
  } else {
    const ridge = E + W * 0.3;
    for (const sx of [-1, 1]) ms.quadN('shingles', V(sx * (W / 2 + 0.3), E - 0.1, -D - 0.3), V(sx * (W / 2 + 0.3), E - 0.1, 0), V(0, ridge, 0), V(0, ridge, -D - 0.3), V(sx, 1, 0));
  }
  // a stone foundation skirt (hides where the ground meets the walls)
  ms.box('stone', 0, -0.25, -D / 2, W + 0.08, 0.6, D + 0.08, { skip: 'bt' });
  } // r12-buildings
  // collider
  const c = new THREE.Vector3(0, E / 2, -D / 2).applyMatrix4(facadeFrame(o, gy));
  cols.push({ kind: 'box', pos: [c.x, c.y, c.z], half: [D / 2, E / 2, W / 2], rotY: 0 });
}

/** a small gabled house, gable end to the street, with a porch */
function house(ms: TMesh, cols: Collider[], o: { zc: number; side: -1 | 1; back: number; w: number; d: number; wall: string; trim: string; seed: number; model?: string }, gy: number): void {
  ms.m.copy(facadeFrame(o, gy));
  const W = o.w, D = o.d, E = 3.0, R = E + W * 0.42;
  const glass = interiorMat(ms, 'house', o.seed);
  if (townModel(ms, cols, o.model, facadeFrame(o, gy), D, glass)) { // r12-buildings: the model (its porch and steps collide)
    const c = new THREE.Vector3(0, E / 2, -D / 2).applyMatrix4(facadeFrame(o, gy));
    cols.push({ kind: 'box', pos: [c.x, c.y, c.z], half: [D / 2, E / 2 + 0.6, W / 2], rotY: 0 });
    return;
  }
  const holes: [number, number, number, number][] = [[-W / 4 - 0.5, -W / 4 + 0.5, 1.0, 2.3], [W / 4 - 0.5, W / 4 + 0.5, 1.0, 2.3], [-0.5, 0.5, 0.6, 2.7]];
  ms.wall(o.wall, -W / 2, W / 2, 0.6, E, 0, holes);
  // the gable over the front wall
  ms.tri(o.wall, V(-W / 2, E, 0), V(W / 2, E, 0), V(0, R, 0), [-W / 2, E], [W / 2, E], [0, R]);
  ms.tri(o.wall, V(W / 2, E, -D), V(-W / 2, E, -D), V(0, R, -D), [W / 2, E], [-W / 2, E], [0, R]);
  opening(ms, holes[0][0], holes[0][1], holes[0][2], holes[0][3], o.trim, glass, {});
  opening(ms, holes[1][0], holes[1][1], holes[1][2], holes[1][3], o.trim, glass, {});
  opening(ms, -0.45, 0.45, 0.6, 2.7, o.trim, glass, { door: true });
  ms.wall(o.wall, -W / 2, W / 2, 0.6, E, -D, [], true);
  for (const sx of [-1, 1]) {
    ms.m.copy(facadeFrame(o, gy)).multiply(new THREE.Matrix4().makeRotationY(sx * Math.PI / 2).setPosition(sx * W / 2, 0, 0));
    const x0 = sx > 0 ? 0 : -D, x1 = sx > 0 ? D : 0;
    const hs: [number, number, number, number][] = [[(x0 + x1) / 2 - 0.5, (x0 + x1) / 2 + 0.5, 1.1, 2.2]];
    ms.wall(o.wall, x0, x1, 0.6, E, 0, hs);
    opening(ms, hs[0][0], hs[0][1], hs[0][2], hs[0][3], o.trim, glass, {});
  }
  ms.m.copy(facadeFrame(o, gy));
  for (const sx of [-1, 1]) ms.quadN('shingles', V(sx * (W / 2 + 0.35), E - 0.12, -D - 0.35), V(sx * (W / 2 + 0.35), E - 0.12, 0.35), V(0, R + 0.08, 0.35), V(0, R + 0.08, -D - 0.35), V(sx, 1, 0));
  for (const sx of [-1, 1]) ms.quadN(o.trim, V(0, R + 0.08, 0.36), V(sx * (W / 2 + 0.35), E - 0.12, 0.36), V(sx * (W / 2 + 0.35), E - 0.32, 0.36), V(0, R - 0.12, 0.36), V(0, 0, 1));
  // porch: a deck, two posts, a shed roof
  ms.box('door_wood', 0, 0.45, 1.1, W - 0.4, 0.12, 2.2);
  ms.box('stone', 0, 0.15, 1.1, W - 0.5, 0.5, 2.1, { skip: 'b' });
  for (const sx of [-1, 1]) ms.box(o.trim, sx * (W / 2 - 0.4), 1.6, 2.05, 0.14, 2.3, 0.14);
  ms.quad('tin', V(-W / 2, 2.75, 2.3), V(W / 2, 2.75, 2.3), V(W / 2, 3.05, 0.02), V(-W / 2, 3.05, 0.02), [0, 0]);
  for (let k = 0; k < 3; k++) ms.box('door_wood', 0, 0.3 - k * 0.15, 2.35 + k * 0.28, 1.4, 0.08, 0.3);
  ms.box('stone', 0, 0.0, -D / 2, W + 0.06, 1.2, D + 0.06, { skip: 'bt' });
  const c = new THREE.Vector3(0, E / 2, -D / 2).applyMatrix4(facadeFrame(o, gy));
  cols.push({ kind: 'box', pos: [c.x, c.y, c.z], half: [D / 2, E / 2 + 0.6, W / 2], rotY: 0 });
}

/** Église Saint-Ignace: white boards, a tin steeple, closing the north end of Main Street */
function church(ms: TMesh, cols: Collider[], gy: number): void {
  const cz = -718, W = 11, D = 19, E = 6.2, R = E + W * 0.5;
  ms.m.makeTranslation(MX, gy, cz);    // front (gable) faces +Z, down Main Street
  const glass = interiorMat(ms, 'church', 4);
  if (townModel(ms, cols, 'town_church', new THREE.Matrix4().makeTranslation(MX, gy, cz), D, glass)) { // r12-buildings
    cols.push({ kind: 'box', pos: [MX, gy + E / 2, cz - D / 2], half: [W / 2, E / 2, D / 2], rotY: 0 });
    return;
  }
  const holes: [number, number, number, number][] = [[-0.9, 0.9, 0.3, 3.4], [-3.6, -2.6, 2.0, 4.6], [2.6, 3.6, 2.0, 4.6]];
  ms.wall('boards', -W / 2, W / 2, 0, E, 0, holes);
  ms.tri('boards', V(-W / 2, E, 0), V(W / 2, E, 0), V(0, R, 0), [-W / 2, E], [W / 2, E], [0, R]);
  opening(ms, -0.9, 0.9, 0.3, 3.4, 'trim_red', glass, { door: true });
  opening(ms, -3.6, -2.6, 2.0, 4.6, 'trim_white', glass, { mull: 1 });
  opening(ms, 2.6, 3.6, 2.0, 4.6, 'trim_white', glass, { mull: 1 });
  ms.wall('boards', -W / 2, W / 2, 0, E, -D, [], true);
  ms.tri('boards', V(W / 2, E, -D), V(-W / 2, E, -D), V(0, R, -D), [W / 2, E], [-W / 2, E], [0, R]);
  for (const sx of [-1, 1]) {
    ms.m.makeTranslation(MX, gy, cz).multiply(new THREE.Matrix4().makeRotationY(sx * Math.PI / 2).setPosition(sx * W / 2, 0, 0));
    const x0 = sx > 0 ? 0 : -D, x1 = sx > 0 ? D : 0;
    const hs: [number, number, number, number][] = [];
    for (let k = 0; k < 4; k++) { const x = x0 + 2.8 + k * 4.4; hs.push([x - 0.55, x + 0.55, 1.6, 4.8]); }
    ms.wall('boards', x0, x1, 0, E, 0, hs);
    for (const h of hs) opening(ms, h[0], h[1], h[2], h[3], 'trim_white', glass, { mull: 1, transom: true });
  }
  ms.m.makeTranslation(MX, gy, cz);
  for (const sx of [-1, 1]) ms.quadN('tin', V(sx * (W / 2 + 0.4), E - 0.15, -D - 0.4), V(sx * (W / 2 + 0.4), E - 0.15, 0.4), V(0, R + 0.1, 0.4), V(0, R + 0.1, -D - 0.4), V(sx, 1, 0));
  for (const sx of [-1, 1]) ms.quadN('trim_white', V(0, R + 0.1, 0.42), V(sx * (W / 2 + 0.4), E - 0.15, 0.42), V(sx * (W / 2 + 0.4), E - 0.4, 0.42), V(0, R - 0.15, 0.42), V(0, 0, 1));
  // the steeple: a square tower over the door, a belfry with louvres, a tall tin spire and its cross
  const tw = 3.2, tb = R - 1.2;
  ms.box('boards', 0, (tb + tb + 4.6) / 2, -1.6, tw, 4.6, tw, { skip: 'b' });
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) ms.box('trim_white', sx * (tw / 2 + 0.02), tb + 2.3, -1.6 + sz * (tw / 2 + 0.02), 0.16, 4.6, 0.16);
  // louvres
  ms.m.makeTranslation(MX, gy, cz);
  for (let k = 0; k < 5; k++) ms.box('trim_white', 0, tb + 2.3 + k * 0.28, -1.6 + tw / 2 + 0.02, 1.4, 0.06, 0.12, { skip: 'k' });
  ms.box('trim_white', 0, tb + 4.65, -1.6, tw + 0.5, 0.2, tw + 0.5);
  const sp = tb + 4.75, top = sp + 7.5;
  const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  for (let i = 0; i < 4; i++) {
    const [ax, az] = corners[i], [bx, bz] = corners[(i + 1) % 4];
    ms.tri('tin', V(ax * tw * 0.55, sp, -1.6 + az * tw * 0.55), V(bx * tw * 0.55, sp, -1.6 + bz * tw * 0.55), V(0, top, -1.6), [ax * 2, 0], [bx * 2, 0], [0, 7.5]);
  }
  // keep the faces outward: the spire's triangles go counter-clockwise from outside only if wound this way, so add
  // the reverse too (cheap; it's 8 triangles)
  for (let i = 0; i < 4; i++) {
    const [ax, az] = corners[i], [bx, bz] = corners[(i + 1) % 4];
    ms.tri('tin', V(bx * tw * 0.55, sp, -1.6 + bz * tw * 0.55), V(ax * tw * 0.55, sp, -1.6 + az * tw * 0.55), V(0, top, -1.6), [bx * 2, 0], [ax * 2, 0], [0, 7.5]);
  }
  ms.box('steel_dark', 0, top + 0.7, -1.6, 0.1, 1.4, 0.1);
  ms.box('steel_dark', 0, top + 0.95, -1.6, 0.7, 0.1, 0.1);
  // steps and foundation
  for (let k = 0; k < 3; k++) ms.box('concrete', 0, 0.12 - k * 0.15 + 0.15, 0.4 + k * 0.35, 3.2 + k * 0.4, 0.3, 0.4);
  ms.box('stone', 0, -0.1, -D / 2, W + 0.1, 0.9, D + 0.1, { skip: 'bt' });
  cols.push({ kind: 'box', pos: [MX, gy + E / 2, cz - D / 2], half: [W / 2, E / 2, D / 2], rotY: 0 });
}

/** the Gaz Bar: forecourt, canopy on steel posts, two pump islands, the kiosk, ice chest, propane cage, price sign */
function gasStation(ms: TMesh, cols: Collider[], gy: number, signs: THREE.Group): void {
  ms.m.identity();
  const cx = -644.5, cz = -606.2;
  // the canopy: a deck on four posts, fascia painted with the station's colours, lights under it
  const CW = 12, CD = 7.4, CH = 4.7;
  ms.m.makeTranslation(cx, gy, cz);
  // r12-buildings: the canopy model (deck, fascia, soffit, columns on bollards); the painted fascia sign and lamps stay
  const canopyModel = townModel(ms, cols, 'town_canopy', new THREE.Matrix4().makeTranslation(cx, gy, cz), 0, '');
  if (!canopyModel) ms.box('canopy', 0, CH + 0.35, 0, CW, 0.7, CD);
  const fascia = canvasMat(paintSign({
    w: 1200, h: 70, bg: '#f2ece0', seed: 31, wear: 0.3, grain: false,
    lines: [{ text: 'GAZ BAR LAPOINTE  ·  ESSENCE  ·  GAS  ·  DIESEL', size: 44, color: '#a82a22', y: 37, spacing: 4 }],
    draw: (g) => { g.fillStyle = '#a82a22'; g.fillRect(0, 0, 1200, 8); g.fillRect(0, 62, 1200, 8); },
  }), { rough: 0.5, glow: 0.4, day: 0 });
  ms.extra.set('gas_fascia', fascia);
  ms.quad('gas_fascia', V(-CW / 2, CH + 0.02, CD / 2 + 0.01), V(CW / 2, CH + 0.02, CD / 2 + 0.01), V(CW / 2, CH + 0.68, CD / 2 + 0.01), V(-CW / 2, CH + 0.68, CD / 2 + 0.01), [0, 0], true);
  ms.quad('gas_fascia', V(CW / 2, CH + 0.02, -CD / 2 - 0.01), V(-CW / 2, CH + 0.02, -CD / 2 - 0.01), V(-CW / 2, CH + 0.68, -CD / 2 - 0.01), V(CW / 2, CH + 0.68, -CD / 2 - 0.01), [0, 0], true);
  // lights under the canopy (emissive panels)
  const lamp = canvasMat(paintSign({ w: 64, h: 32, bg: '#fff6e0', seed: 2, wear: 0, grain: false, lines: [] }), { rough: 0.3, glow: 2.2, day: 0.4 });
  ms.extra.set('gas_lamp', lamp);
  for (const lx of [-3.5, 0, 3.5]) for (const lz of [-1.8, 1.8]) ms.quad('gas_lamp', V(lx - 0.6, CH - 0.01, lz + 0.3), V(lx + 0.6, CH - 0.01, lz + 0.3), V(lx + 0.6, CH - 0.01, lz - 0.3), V(lx - 0.6, CH - 0.01, lz - 0.3), [0, 0], true);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    if (!canopyModel) ms.box('steel', sx * (CW / 2 - 1.2), CH / 2, sz * (CD / 2 - 1.0), 0.28, CH, 0.28); // r12-buildings
    cols.push({ kind: 'box', pos: [cx + sx * (CW / 2 - 1.2), gy + CH / 2, cz + sz * (CD / 2 - 1.0)], half: [0.16, CH / 2, 0.16], rotY: 0 });
  }
  // two pump islands (along x), each with an old pump: a body, a lit face, a hose on a hook
  const pumpFace = canvasMat(paintSign({
    w: 160, h: 256, bg: '#e8e2d4', seed: 33, wear: 0.4, grain: false,
    lines: [{ text: 'ESSENCE', size: 26, color: '#a82a22', y: 36 }, { text: '000.00', font: FONT.type, size: 30, color: '#1a1a18', y: 108 }, { text: '1.67 /L', font: FONT.type, size: 22, color: '#1a1a18', y: 158 }, { text: 'SANS PLOMB', size: 18, color: '#3a3a38', y: 212 }], // r13-fonts
    draw: (g) => { g.fillStyle = '#2a2a28'; g.fillRect(16, 84, 128, 44); g.fillStyle = '#8acaa0'; g.fillRect(20, 88, 120, 36); },
  }), { rough: 0.4, glow: 0.6, day: 0.05 });
  ms.extra.set('pump_face', pumpFace);
  for (const px of [-3.0, 3.0]) {
    ms.box('concrete', px, 0.1, 0, 4.2, 0.2, 1.2);
    cols.push({ kind: 'box', pos: [cx + px, gy + 0.9, cz], half: [2.1, 0.9, 0.6], rotY: 0 });
    for (const sx of [-1, 1]) {
      const x = px + sx * 0.9;
      ms.box('trim_red', x, 1.0, 0, 0.72, 1.6, 0.48);
      ms.box('steel', x, 1.86, 0, 0.66, 0.14, 0.42);
      for (const fz of [1, -1]) ms.quad('pump_face', V(x - fz * 0.28, 0.9, fz * 0.245), V(x + fz * 0.28, 0.9, fz * 0.245), V(x + fz * 0.28, 1.7, fz * 0.245), V(x - fz * 0.28, 1.7, fz * 0.245), [0, 0], true);
      ms.tube('rubber', [V(x + 0.36, 1.4, 0.1), V(x + 0.5, 1.0, 0.18), V(x + 0.48, 0.5, 0.2), V(x + 0.38, 0.9, 0.24)], 0.025, 5);
    }
  }
  // the kiosk faces the pumps (south)
  ms.m.makeTranslation(-642.5, gy, -616.5);
  ms.m.multiply(new THREE.Matrix4().makeRotationY(0));
  // (built in its own call with the shop generator below)
  ms.m.identity();
  // the price sign on a pole at the corner, both faces
  const price = paintSign({
    w: 512, h: 640, res: 1.5, bg: '#f2ece0', seed: 35, wear: 0.5, grain: false, border: '#a82a22',
    lines: [
      { text: 'GAZ BAR', size: 74, color: '#a82a22', y: 70 }, { text: 'LAPOINTE', size: 52, color: '#2a2a28', y: 135 },
      { text: 'ESSENCE  1.67', font: FONT.type, size: 46, color: '#1a1a18', y: 240 }, // r13-fonts
      { text: 'DIESEL  1.79', font: FONT.type, size: 46, color: '#1a1a18', y: 310 }, // r13-fonts
      { text: 'GLACE · ICE', size: 42, color: '#2a5a8a', y: 410 }, { text: 'VERS · WORMS', size: 42, color: '#5a6a2a', y: 480 },
      { text: 'café 24 h', font: FONT.hand, size: 44, color: '#a82a22', y: 565 }, // r13-fonts
    ],
  });
  const pm = canvasMat(price, { rough: 0.5, glow: 0.7, day: 0 });
  const board = new THREE.Mesh(new THREE.PlaneGeometry(2.0, 2.5), pm);
  const back = board.clone(); back.rotation.y = Math.PI;
  const ps = new THREE.Group();
  ps.add(board, back);
  board.position.z = 0.06; back.position.z = -0.06;
  ps.position.set(-651.2, gy + 4.6, -599.6);
  ps.rotation.y = -0.5;
  signs.add(ps);
  ms.m.makeTranslation(-651.2, gy, -599.6).multiply(new THREE.Matrix4().makeRotationY(-0.5));
  ms.box('steel_dark', 0, 4.6, 0, 2.15, 2.65, 0.1);
  ms.box('steel', -0.6, 1.7, 0, 0.16, 3.4, 0.16);
  ms.box('steel', 0.6, 1.7, 0, 0.16, 3.4, 0.16);
  cols.push({ kind: 'box', pos: [-651.2, gy + 1.7, -599.6], half: [1.0, 1.7, 0.2], rotY: -0.5 });
}

// ---------------------------------------------------------------------------------------------- the street
function street(ms: TMesh, gy: number, h: (x: number, z: number) => number): void {
  ms.m.identity();
  const flat = () => gy;
  const zS = -598.3, zN = -706;
  // Main Street asphalt, the highway's paved stretch through town
  ms.groundPoly('asphalt', [[MX - CURB, zS], [MX + CURB, zS], [MX + CURB, zN], [MX - CURB, zN]], flat, 0.035);
  const hw = ROADS.find((r) => r.id === 'highway')!;
  const line: [number, number][] = hw.pts.filter((p) => p.x > -732 && p.x < -598).map((p) => [p.x, p.z]);
  ms.ribbon('hwy_asphalt', line, 4.3, -4.3, h, 0.04);
  // corner fillets where Main Street meets the highway
  for (const sx of [-1, 1]) {
    const pts: [number, number][] = [[MX + sx * CURB, zS + 0.3]];
    const ccx = MX + sx * (CURB + 3), ccz = zS - 3;
    for (let k = 0; k <= 6; k++) { const a = (k / 6) * Math.PI / 2; pts.push([ccx - sx * 3 * Math.cos(a), ccz + 3 * Math.sin(a) + 0.3 * (k / 6)]); }
    ms.groundPoly('asphalt', pts.map(([x, z]) => [x, z] as [number, number]), flat, 0.034);
  }
  // sidewalks (raised 15 cm) with curbs, west the whole length, east from the gas station north
  const walk = (x0: number, x1: number, z0: number, z1: number, curbX: number) => {
    ms.groundPoly('sidewalk', [[x0, z0], [x1, z0], [x1, z1], [x0, z1]], flat, 0.15);
    // the curb's face toward the street
    ms.quadN('curb', V(curbX, gy + 0.0, z1), V(curbX, gy + 0.0, z0), V(curbX, gy + 0.15, z0), V(curbX, gy + 0.15, z1), V(curbX < MX ? 1 : -1, 0, 0));
  };
  walk(MX - WALK, MX - CURB, zS - 3, zN, MX - CURB);
  walk(MX + CURB, MX + WALK, -628, zN, MX + CURB);
  // the gas station forecourt, the statue's lawn and path, gravel lots behind and between
  ms.groundPoly('apron', [[MX + CURB, zS + 0.3], [-628, zS + 0.3], [-628, -628], [MX + CURB, -628]], flat, 0.04);
  ms.groundPoly('grass', [[MX - WALK, zS - 0.6], [-693, zS - 0.6], [-693, -613], [MX - WALK, -613]], flat, 0.04);
  ms.groundPoly('sidewalk', [[-683.4, -600.0], [-676.6, -600.0], [-676.6, -609.8], [-683.4, -609.8]], flat, 0.07);
  ms.groundPoly('sidewalk', [[MX - WALK, -603.2], [-676.6, -603.2], [-676.6, -606.6], [MX - WALK, -606.6]], flat, 0.07);
  ms.groundPoly('lot', [[MX + WALK, -646], [-640, -646], [-640, -664], [MX + WALK, -664]], flat, 0.03);
  ms.groundPoly('lot', [[MX - WALK, -613], [-700, -613], [-700, -690], [MX - WALK, -690]], flat, 0.025);
  ms.groundPoly('lot', [[MX + WALK, -628], [-626, -628], [-626, -700], [MX + WALK, -700]], flat, 0.025);
  ms.groundPoly('grass', [[MX - 12, -700], [MX + 12, -700], [MX + 12, -722], [MX - 12, -722]], (x, z) => h(x, z), 0.05);
  // paint: the highway's centre line and edge lines, Main Street's centre dashes and parking lines, the stop bar
  const dash = (mat: string, x0: number, z0: number, x1: number, z1: number, w: number, on: number, off: number, hh: (x: number, z: number) => number) => {
    const L = Math.hypot(x1 - x0, z1 - z0), ux = (x1 - x0) / L, uz = (z1 - z0) / L, nx = -uz * w / 2, nz = ux * w / 2;
    for (let s = 0; s < L; s += on + off) {
      const e = Math.min(L, s + on);
      const ax = x0 + ux * s, az = z0 + uz * s, bx = x0 + ux * e, bz = z0 + uz * e;
      ms.groundPoly(mat, [[ax - nx, az - nz], [ax + nx, az + nz], [bx + nx, bz + nz], [bx - nx, bz - nz]], hh, 0.05);
    }
  };
  for (let i = 0; i < line.length - 1; i++) {
    const [ax, az] = line[i], [bx, bz] = line[i + 1];
    dash('paint_yellow', ax, az, bx, bz, 0.12, 3, 3, h);
  }
  ms.ribbon('paint_white', line, 3.95, 3.8, h, 0.05);
  ms.ribbon('paint_white', line, -3.8, -3.95, h, 0.05);
  dash('paint_yellow', MX, zS - 1, MX, zN + 2, 0.12, 3, 4, flat);
  for (const sx of [-1, 1]) dash('paint_white', MX + sx * 3.3, -608, MX + sx * 3.3, zN + 4, 0.1, 5.5, 0.6, flat);
  ms.groundPoly('paint_white', [[MX - CURB + 0.2, -600.6], [MX - 0.15, -600.6], [MX - 0.15, -601.1], [MX - CURB + 0.2, -601.1]], flat, 0.05);
}

/** sagging wires between points (a parabola under each span) */
function wire(ms: TMesh, a: THREE.Vector3, b: THREE.Vector3, sag: number): void {
  const pts: THREE.Vector3[] = [];
  for (let k = 0; k <= 10; k++) { const t = k / 10; pts.push(a.clone().lerp(b, t).add(V(0, -sag * 4 * t * (1 - t), 0))); }
  ms.tube('wire', pts, 0.013, 4);
}

// ---------------------------------------------------------------------------------------------- the whole town
export interface Town extends Place {
  /** the static mesh group (one mesh per material) */
  statics: THREE.Group;
  truckPark: { x: number; z: number; heading: number };
}

let loader: GLTFLoader | null = null;
const glbCache = new Map<string, Promise<THREE.Object3D | null>>();
/** a glb, loaded once; every caller gets its own clone (materials and geometry shared) */
function glb(url: string): Promise<THREE.Object3D | null> {
  loader ??= new GLTFLoader();
  let p = glbCache.get(url);
  if (!p) {
    p = loader.loadAsync(url).then((g) => {
      g.scene.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        m.castShadow = true; m.receiveShadow = true;
        // the shared texture crunch: the scans were brought down to 256 px offline (fetch_models.py)
        crunchMaterial(m.material);
      });
      return g.scene as THREE.Object3D;
    }).catch((e) => { console.warn('[town] model', url, e); return null; });
    glbCache.set(url, p);
  }
  return p.then((o) => (o ? o.clone(true) : null));
}
/** street furniture straight from the Poly Haven scans (public/assets/models/town, tools/blender/town/fetch_models.py) */
const SCANNED = new Set(['street_lamp_01', 'painted_wooden_bench', 'metal_trash_can', 'propane_tank', 'wooden_crate_01', 'Barrel_01', 'old_tyre', 'wooden_picnic_table']);

export async function buildTown(): Promise<Town> {
  townModels.length = 0; // r12-buildings
  await Promise.all([loadTownFonts(), preloadBuildings(TOWN_BUILDINGS)]); // r12-buildings: the building models
  const gy = heightAt(MX, -650);
  uTownGround.value = gy;
  const group = new THREE.Group();
  group.name = 'grosnez';
  const ms = new TMesh();
  const cols: Collider[] = [];
  const anchors: Record<string, THREE.Object3D> = {};
  const anchor = (name: string, x: number, y: number, z: number, ry = 0) => {
    const o = new THREE.Object3D(); o.name = `anchor_${name}`; o.position.set(x, y, z); o.rotation.y = ry; group.add(o); anchors[name] = o; return o;
  };
  const signs = new THREE.Group();
  group.add(signs);

  street(ms, gy, heightAt);
  // west side, south to north (facades face east)
  shop(ms, cols, { zc: -621.5, side: -1, model: 'town_diner', w: 15, d: 12, h: 5.2, eave: 4.0, storeys: 1, wall: 'clap_cream', trim: 'trim_red', interior: 'diner', door: -2.2, awning: ['#b8302a', '#efe6d2'], seed: 1,
    sign: { bg: '#f4ecd8', bg2: '#e6dcc4', border: '#b8302a', w: 9.5, h: 1.1, lines: [{ text: 'Chez Ginette', font: FONT.hand, size: 74, color: '#b8302a', shade: '#5a1a14', y: 62, x: 380 }, { text: 'DINER', size: 66, color: '#2a3a3a', y: 66, x: 900, spacing: 6 }] } }, gy); // r13-fonts
  shop(ms, cols, { zc: -637.5, side: -1, model: 'town_hardware', w: 13, d: 14, h: 8.3, eave: 7.0, storeys: 2, wall: 'brick', trim: 'trim_green', interior: 'hardware', door: 0, seed: 2, upper: 4,
    sign: { bg: '#2e4a3a', bg2: '#243a2e', border: '#e8d8a8', w: 10.5, h: 1.0, lines: [{ text: 'QUINCAILLERIE GROSNEZ', size: 58, color: '#f0e0b0', shade: '#101a14', y: 46, spacing: 3 }, { text: 'HARDWARE · FEED · FISHING · LICENCES', font: FONT.ui, size: 30, color: '#e8d8a8', y: 96 }] } }, gy); // r13-fonts
  shop(ms, cols, { zc: -652.0, side: -1, model: 'town_post', w: 10, d: 10, h: 5.4, eave: 4.2, storeys: 1, wall: 'clap_green', trim: 'trim_white', interior: 'post', door: 1.6, seed: 3,
    sign: { bg: '#f2ead6', border: '#2e4a3a', w: 7.6, h: 0.95, lines: [{ text: 'BUREAU DE POSTE', size: 52, color: '#2e4a3a', y: 42, spacing: 2 }, { text: 'POST OFFICE · GROSNEZ ON  P0L 1Z0', font: FONT.ui, size: 28, color: '#4a3a2a', y: 90 }] } }, gy); // r13-fonts
  shop(ms, cols, { zc: -669.0, side: -1, model: 'town_hotel', w: 18, d: 14, h: 8.8, eave: 7.4, storeys: 2, wall: 'clap_red', trim: 'trim_white', interior: 'tavern', door: 3.5, seed: 4, upper: 6,
    sign: { bg: '#f2ead6', bg2: '#e4d8be', border: '#7a1e18', w: 13, h: 1.1, lines: [{ text: 'HÔTEL GROSNEZ', size: 70, color: '#7a1e18', shade: '#3a0e0a', y: 52, spacing: 5 }, { text: 'TAVERNE · CHAMBRES · ROOMS', font: FONT.ui, size: 34, color: '#2a1a12', y: 108 }] } }, gy); // r13-fonts
  house(ms, cols, { zc: -690, side: -1, model: 'town_house_w', back: 4, w: 8, d: 8, wall: 'clap_mustard', trim: 'trim_white', seed: 5 }, gy);
  // east side (facades face west)
  shop(ms, cols, { zc: -637.0, side: 1, model: 'town_bait', w: 12, d: 12, h: 5.0, eave: 4.0, storeys: 1, wall: 'clap_blue', trim: 'trim_white', interior: 'bait', door: -1.5, awning: ['#3a6a5a', '#efe6d2'], seed: 6,
    sign: { bg: '#f2ead6', border: '#3a6a5a', w: 9, h: 1.0, lines: [{ text: 'LIVE BAIT · VERS', size: 52, color: '#2a4a40', y: 44, spacing: 2 }, { text: 'BUANDERIE · LAUNDROMAT · OPEN 7 DAYS', font: FONT.ui, size: 28, color: '#4a3a2a', y: 92 }] } }, gy); // r13-fonts
  shop(ms, cols, { zc: -651.5, side: 1, model: 'town_general', w: 10, d: 10, h: 5.4, eave: 4.2, storeys: 1, wall: 'siding_old', trim: 'trim_brown', interior: 'empty', door: 0, seed: 7, boarded: false,
    sign: { bg: '#8a7a64', bg2: '#6a5a48', w: 7.6, h: 0.9, lines: [{ text: 'MAGASIN GÉNÉRAL', size: 50, color: '#d8ccb0', y: 54, spacing: 2 }] } }, gy);
  house(ms, cols, { zc: -668, side: 1, model: 'town_house_e1', back: 5, w: 8.5, d: 9, wall: 'clap_cream', trim: 'trim_green', seed: 8 }, gy);
  house(ms, cols, { zc: -686, side: 1, model: 'town_house_e2', back: 3, w: 8, d: 8, wall: 'clap_red', trim: 'trim_white', seed: 9 }, gy);
  church(ms, cols, heightAt(MX, -712));
  gasStation(ms, cols, gy, signs);
  // the Gaz Bar's kiosk: a little flat-roofed shop facing the pumps (south)
  shopInFrame(ms, cols, { zc: 0, side: 1, w: 10, d: 7, model: 'town_kiosk', h: 4.4, eave: 3.6, storeys: 1, wall: 'boards', trim: 'trim_red', interior: 'kiosk', door: -2.4, seed: 10,
    sign: { bg: '#a82a22', w: 7.4, h: 0.8, lines: [{ text: 'DÉPANNEUR · GAZ BAR', size: 46, color: '#f6efe0', y: 48, spacing: 3 }] } },
  new THREE.Matrix4().setPosition(-642.5, gy, -613.6));
  // power lines: poles south of the highway, and up the east side of Main Street, with service drops
  const poleP = (async () => {
    const hwPoles: THREE.Vector3[] = [];
    for (const x of [-726, -694, -662, -630, -598]) {
      const hp = ROADS.find((r) => r.id === 'highway')!.pts.reduce((b, p) => (Math.abs(p.x - x) < Math.abs(b.x - x) ? p : b));
      hwPoles.push(V(x, heightAt(x, hp.z + 7.2), hp.z + 7.2));
    }
    const msPoles: THREE.Vector3[] = [];
    for (const z of [-601.5, -633, -661, -689]) msPoles.push(V(MX + 6.35, gy + (z > -628 ? 0.04 : 0.15), z));
    // the scanned poles (tools/blender/town/fetch_poles.py): preset 2 has the plain crossarm, preset 3 the
    // transformer; set a little taller than the kit's 6 m, as the township's are
    const POLE_S = 1.3, ARM_X = 0.48 * POLE_S, ARM_Y = 5.82 * POLE_S;
    const kit = await glb('assets/models/town/power_poles.glb');
    const placePole = (p: THREE.Vector3, ry: number, n: 2 | 3) => {
      const src = kit?.getObjectByName(`pole_${n}`);
      if (src) {
        const m = src.clone(true);
        m.position.copy(p); m.rotation.set(0, ry, 0); m.scale.setScalar(POLE_S);
        group.add(m);
      }
      cols.push({ kind: 'box', pos: [p.x, p.y + 3.5, p.z], half: [0.14, 3.5, 0.14], rotY: 0 });
    };
    const wm = new TMesh();
    const arm = (p: THREE.Vector3, ry: number, k: number) => V(p.x + Math.cos(ry) * ARM_X * k, p.y + ARM_Y, p.z - Math.sin(ry) * ARM_X * k);
    hwPoles.forEach((p, i) => placePole(p, Math.PI / 2, i === 2 ? 3 : 2));
    for (let i = 0; i < hwPoles.length - 1; i++) for (const k of [-1, 1]) wire(wm, arm(hwPoles[i], Math.PI / 2, k), arm(hwPoles[i + 1], Math.PI / 2, k), 0.55);
    msPoles.forEach((p, i) => placePole(p, 0, i === 2 ? 3 : 2));
    // the line comes across the highway from the pole by the junction, then up the street
    for (const k of [-1, 1]) wire(wm, arm(hwPoles[2], Math.PI / 2, k), arm(msPoles[0], 0, k), 0.5);
    for (let i = 0; i < msPoles.length - 1; i++) for (const k of [-1, 1]) wire(wm, arm(msPoles[i], 0, k), arm(msPoles[i + 1], 0, k), 0.5);
    // service drops to the roofs across the street and beside
    const drops: [number, number, number][] = [[MX - WALK, -637.5, 7.0], [MX - WALK, -669, 7.2], [MX + WALK, -637, 4.6], [MX + WALK + 0.2, -651.5, 5.0], [MX - WALK, -652, 5.0]];
    for (const [x, z, y] of drops) {
      const p = msPoles.reduce((b, q) => (Math.abs(q.z - z) < Math.abs(b.z - z) ? q : b));
      wire(wm, arm(p, 0, x < MX ? -1 : 1).add(V(0, -0.6, 0)), V(x + (x < MX ? -0.1 : 0.1), gy + y, z), 0.35);
    }
    group.add(wm.build({ name: 'grosnez_wires', cast: false }));
  })();
  // street lamps and street furniture
  const furnP = (async () => {
    const put = async (id: string, x: number, z: number, ry: number, y = gy + 0.15) => {
      try {
        const m = SCANNED.has(id) ? await glb(`assets/models/town/${id}.glb`) : await loadProp(id as never);
        if (!m) return null;
        m.position.set(x, y, z); m.rotation.y = ry; group.add(m); return m;
      } catch { return null; }
    };
    await Promise.all([
      put('street_lamp_01', MX - 6.5, -614, 0), put('street_lamp_01', MX - 6.5, -660, 0), put('street_lamp_01', MX + 6.5, -645, 0), put('street_lamp_01', MX + 6.5, -680, 0),
      put('painted_wooden_bench', MX - 7.4, -628.5, Math.PI / 2), put('painted_wooden_bench', -679.5, -611.0, Math.PI),
      put('metal_trash_can', -675.6, -630.0, Math.PI / 2, gy + 0.03), put('Barrel_01', MX + 7.4, -643.2, 0),
      put('propane_tank', -636.6, -613.0, 0, gy + 0.04), put('propane_tank', -636.0, -613.4, 0.6, gy + 0.04),
      put('wooden_crate_01', MX + 7.3, -634.3, 0.3), put('Barrel_01', -635.5, -617.5, 0, gy + 0.04), put('old_tyre', -634.8, -618.6, 0.4, gy + 0.04),
      put('wooden_picnic_table', -650.2, -621.4, 0.1, gy + 0.04),
    ]);
    for (const [x, z] of [[MX - 6.5, -614], [MX - 6.5, -660], [MX + 6.5, -645], [MX + 6.5, -680]]) cols.push({ kind: 'box', pos: [x, gy + 2, z], half: [0.12, 2, 0.12], rotY: 0 });
    const box = await glb('assets/models/town/utility_box_01.glb');
    if (box) { box.position.set(MX + 7.6, gy + 0.15, -657.8); box.rotation.y = -Math.PI / 2; group.add(box); }
  })();
  // the ghost sign on the hardware's south wall, above the diner's roof, seen from the junction. r10-posters: no longer
  // the painted Boogle Maps ad: a 1939 tourist ad for the Laurentides park whose pictures are the real covers of the
  // Quebec government's brochure (public domain), weathered back to the brick (bake_posters.py mural; CREDITS.md)
  {
    const c = document.createElement('canvas');
    c.width = 2080; c.height = 650;
    const m = canvasMat(c, { rough: 0.9, alpha: true }); // the town's sign shading, the baked image drawn in on load
    m.alphaTest = 0; m.transparent = true; m.depthWrite = false;
    const im = new Image();
    im.onload = () => { c.getContext('2d')!.drawImage(im, 0, 0, c.width, c.height); if (m.map) m.map.needsUpdate = true; };
    im.src = 'assets/textures/town/mural_laurentides.webp';
    m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -2;
    const mural = new THREE.Mesh(new THREE.PlaneGeometry(10.4, 3.25), m);
    mural.position.set(-679.2, gy + 6.0, -630.96);
    mural.receiveShadow = true;
    signs.add(mural);
  }
  // the ice freezer by the kiosk door, and the diner's chalk sandwich board on the sidewalk
  {
    const ice = canvasMat(paintSign({ w: 300, h: 220, bg: '#f4f2ec', bg2: '#dedad0', seed: 51, wear: 0.4, grain: false,
      lines: [{ text: 'GLACE', size: 70, color: '#2a5a8a', shade: '#a8c8e0', y: 80 }, { text: 'ICE · 2.99', font: FONT.sign, size: 40, color: '#2a5a8a', y: 160 }], // r13-fonts
      draw: (g2) => { g2.fillStyle = 'rgba(160,200,230,0.5)'; for (let i = 0; i < 9; i++) g2.fillRect(20 + i * 30, 196, 18, 8); } }), { rough: 0.5 });
    ms.extra.set('ice_face', ice);
    ms.m.makeTranslation(-646.4, gy + 0.04, -612.6);
    ms.box('canopy', 0, 0.62, 0, 1.5, 1.24, 0.78);
    ms.box('steel_dark', 0, 1.27, 0, 1.54, 0.06, 0.82);
    ms.quad('ice_face', V(-0.7, 0.12, 0.392), V(0.7, 0.12, 0.392), V(0.7, 1.15, 0.392), V(-0.7, 1.15, 0.392), [0, 0], true);
    cols.push({ kind: 'box', pos: [-646.4, gy + 0.65, -612.6], half: [0.78, 0.65, 0.42], rotY: 0 });
    const chalk = canvasMat(paintSign({ w: 240, h: 360, bg: '#22261f', bg2: '#1a1d18', border: '#8a6a4a', borderW: 14, seed: 53, wear: 0.3, grain: false,
      lines: [
        { text: 'Aujourd\'hui', font: FONT.hand, size: 44, color: '#f0ece0', y: 56 }, // r13-fonts
        { text: 'soupe aux pois', font: FONT.hand, size: 34, color: '#f4d890', y: 120 }, // r13-fonts
        { text: 'tourtière 8.50', font: FONT.hand, size: 34, color: '#f0ece0', y: 170 }, // r13-fonts
        { text: 'café 1.25', font: FONT.hand, size: 34, color: '#f0ece0', y: 220 }, // r13-fonts
        { text: 'Boog says hi!', font: FONT.hand, size: 32, color: '#f2c652', y: 290 }, // r13-fonts
      ] }), { rough: 0.85 });
    ms.extra.set('chalk', chalk);
    ms.m.makeTranslation(MX - 7.0, gy + 0.15, -617.6).multiply(new THREE.Matrix4().makeRotationY(Math.PI / 2));
    for (const sz of [1, -1]) {
      const lean = 0.2 * sz;
      ms.m.makeTranslation(MX - 7.0, gy + 0.15, -617.6).multiply(new THREE.Matrix4().makeRotationY(Math.PI / 2 + (sz < 0 ? Math.PI : 0))).multiply(new THREE.Matrix4().makeRotationX(-Math.abs(lean)).setPosition(0, 0, 0.18));
      ms.quad('chalk', V(-0.3, 0, 0), V(0.3, 0, 0), V(0.3, 0.9, 0), V(-0.3, 0.9, 0), [0, 0], true);
      ms.quad('door_wood', V(0.3, 0, -0.02), V(-0.3, 0, -0.02), V(-0.3, 0.9, -0.02), V(0.3, 0.9, -0.02));
    }
  }
  // r12-fonts: the diner's neon, the corner's STOP sign and street blade, and the welcome board are cut (signs back to
  // the few a place needs); the stop_sign anchor stays where the sign stood, for anything framed on it
  anchor('stop_sign', MX - 6.6, gy + 2.25, -601.0, Math.PI);
  // Boog, on the corner lot, facing the highway, pointing east toward Kettle Lake
  const statueP = (async () => {
    try {
      const s = await buildBoogStatue();
      s.group.position.set(-680, gy + 0.07, -605.0);
      s.group.rotation.y = 0.18;
      group.add(s.group);
      cols.push({ kind: 'box', pos: [-680, gy + 1.2, -605], half: [1.7, 1.3, 1.45], rotY: 0.18 });
      cols.push({ kind: 'box', pos: [-680, gy + 4.2, -605.2], half: [1.4, 1.7, 1.1], rotY: 0.18 });
      anchor('statue', -680, gy, -605, 0.18);
      const head = s.head.clone().applyAxisAngle(V(0, 1, 0), 0.18).add(s.group.position);
      anchor('statue_head', head.x, head.y, head.z, 0.18);
    } catch (e) { console.warn('[town] statue', e); }
  })();
  // parked cars: an old pickup outside the hardware, one at the pumps, a car under a tarp by the empty store
  const carsP = (async () => {
    const pick = await glb('assets/models/town/willys_pickup.glb');
    const cov = await glb('assets/models/town/covered_car.glb');
    const park = (m: THREE.Object3D | null, x: number, z: number, h: number, half: [number, number]) => {
      if (!m) return;
      const c = m.clone(true);
      c.position.set(x, gy + 0.04, z); c.rotation.y = h;
      group.add(c);
      cols.push({ kind: 'box', pos: [x, gy + 0.9, z], half: [half[0], 0.9, half[1]], rotY: h });
    };
    park(pick, MX - 4.3, -641.5, 0, [0.98, 2.36]);
    park(pick, -645.5, -608.3, Math.PI / 2 + 0.04, [0.98, 2.36]);
    park(cov, MX + 4.3, -653.0, Math.PI, [0.9, 2.2]);
    park(pick, MX + 4.3, -676.0, Math.PI + 0.02, [0.98, 2.36]);
  })();
  await Promise.all([poleP, furnP, statueP, carsP]);

  if (townModels.length) group.add(mergeByMaterial(townModels, 'grosnez_buildings')); // r12-buildings
  const statics = ms.build({ name: 'grosnez_static', noCast: ['asphalt', 'hwy_asphalt', 'sidewalk', 'apron', 'lot', 'grass', 'paint_white', 'paint_yellow', 'wire'] });
  group.add(statics);
  group.updateMatrixWorld(true);

  // anchors for the story and the cinematics
  anchor('truck_park', TRUCK_PARK.x, gy, TRUCK_PARK.z, TRUCK_PARK.heading);
  anchor('junction', MX, gy, -594.5);
  anchor('diner_door', MX - WALK, gy + 1.1, -621.5 + 2.2, Math.PI / 2);
  anchor('town_exit', -600, heightAt(-600, -592), -592);
  anchor('gas_pumps', -644.5, gy, -606.2);

  // far away (the cabin, the lake) the whole town is a few pixels behind the hills: skip it
  const centre = new THREE.Vector3(MX, gy, -650);
  let cullT = 0;
  return {
    group, colliders: cols, anchors, lights: [], statics, truckPark: TRUCK_PARK,
    interior: [],
    update: (dt: number) => {
      if ((cullT -= dt) > 0) return;
      cullT = 0.5;
      group.visible = G.uCamPos.value.distanceTo(centre) < 520;
    },
  };
}

/** shop() in an arbitrary frame (the kiosk, which faces the pumps rather than the street) */
function shopInFrame(ms: TMesh, cols: Collider[], o: ShopOpts, frame: THREE.Matrix4): void {
  // shop() works in facadeFrame(o, gy): find the zc/side that reproduce `frame` is not possible for a south-facing
  // front, so build at the origin and transform the vertices by writing through a pre-multiplied matrix
  const tmp = new TMesh();
  // r12-buildings: the model goes straight into our frame; shop() then draws only the sign (and awning)
  const placed = townModel(ms, cols, o.model, frame, o.d, interiorMat(ms, o.interior, o.seed));
  shop(tmp, [], { ...o, zc: 0, side: 1, model: undefined, bare: placed }, 0);
  // shop() wrote world = facadeFrame(o@origin) * local; undo that frame and apply ours
  const f0 = facadeFrame({ zc: 0, side: 1 }, 0).invert();
  const xf = frame.clone().multiply(f0);
  const g = tmp.build();
  g.traverse((ob) => { const m = ob as THREE.Mesh; if (m.isMesh) m.geometry.applyMatrix4(xf); });
  // copy the built meshes' triangles into ms by re-adding them as extra groups
  for (const ob of g.children as THREE.Mesh[]) {
    const pos = ob.geometry.getAttribute('position') as THREE.BufferAttribute, uv = ob.geometry.getAttribute('uv') as THREE.BufferAttribute;
    const mat = ob.name.replace(/^town_/, '');
    if (tmp.extra.has(mat)) ms.extra.set(mat, tmp.extra.get(mat)!);
    const save = ms.m.clone(); ms.m.identity();
    for (let i = 0; i < pos.count; i += 3) {
      const a = new THREE.Vector3().fromBufferAttribute(pos, i), b = new THREE.Vector3().fromBufferAttribute(pos, i + 1), c = new THREE.Vector3().fromBufferAttribute(pos, i + 2);
      ms.tri(mat, a, b, c, [uv.getX(i), uv.getY(i)], [uv.getX(i + 1), uv.getY(i + 1)], [uv.getX(i + 2), uv.getY(i + 2)]);
    }
    ms.m.copy(save);
    ob.geometry.dispose();
  }
  // its collider
  const c = new THREE.Vector3(0, o.eave / 2, -o.d / 2).applyMatrix4(frame);
  const q = new THREE.Quaternion().setFromRotationMatrix(frame);
  const ry = new THREE.Euler().setFromQuaternion(q, 'YXZ').y;
  cols.push({ kind: 'box', pos: [c.x, c.y, c.z], half: [o.w / 2, o.eave / 2, o.d / 2], rotY: ry });
}

/** build the town and add it to the game, once (call before the opening; it is where the game starts). Safe to
 *  call from main.ts's boot queue and from the opening at the same time: both get the same town */
export function installTown(game: { addPlace(p: Place): void; scene: THREE.Scene }): Promise<Town> {
  const g = game as unknown as { town?: Town; townP?: Promise<Town> };
  if (g.town) return Promise.resolve(g.town);
  g.townP ??= buildTown().then((t) => { game.addPlace(t); g.town = t; return t; });
  return g.townP;
}
