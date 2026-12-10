// World layout: the single source of truth for the map. Terrain height, roads, clearings, water and biomes.
// Units: metres. Y up. +X east, +Z south. The cabin sits near the origin.
//
//   heightAt(x, z)          ground height (smooth, road-flattened, clearing-flattened, lake basin)
//   normalAt(x, z)          ground normal
//   roadInfo(x, z)          { d: distance to the nearest road centreline, t: param, road: id, w: half width, h: road height }
//   clearance(x, z)         0 = must stay clear (road, buildings, clearings), 1 = free forest floor
//   biome(x, z)             species / ground weights for placement (see Biome)
//   SPOTS                   named places (cabin, store, lake, hollow, burn, ...)
//   ROADS                   centreline polylines (for driving AI, wheel tracks, signage)
import { Noise, smoothstep, clamp, lerp } from '../core/noise';

export const WORLD = {
  /** terrain extends over [-half, half]^2 */
  half: 1024,
  /** the player can walk/drive inside [-playHalf, playHalf]^2; beyond is scenery */
  playHalf: 760,
  waterY: 2.0,
  seed: 1871,
};

export interface Spot { x: number; z: number; r: number; rot?: number; y?: number }

export const SPOTS = {
  /** the cabin clearing; the cabin's front door faces rot (radians about Y, 0 = facing +Z) */
  cabin: { x: 0, z: 0, r: 26, rot: -0.6 } as Spot,
  /** woodshed / chopping block area beside the cabin */
  woodyard: { x: 11, z: 9, r: 6 } as Spot,
  /** r13-night: Pépère's generator lean-to, past the woodshed (26 m from the door); rot = its open front, facing the woodyard */
  shed: { x: 22.65, z: 7.63, r: 4.5, rot: -1.454 } as Spot,
  /** the General Store at the junction of the highway and the forest road */
  store: { x: -262, z: -548, r: 38, rot: Math.PI } as Spot,
  /** the lake east of the cabin */
  lake: { x: 205, z: -40, r: 95 } as Spot,
  /** the old-growth cedar hollow: Bigfoot and Granny country */
  hollow: { x: 80, z: 430, r: 150 } as Spot,
  /** an old burn to the north-east: gumberoo habitat */
  burn: { x: 430, z: -400, r: 170 } as Spot,
  /** the campers' site by the lake */
  campsite: { x: 300, z: 90, r: 16 } as Spot,
  /** where the intro drive starts (on the highway west of the store) */
  introStart: { x: -470, z: -585, r: 4 } as Spot,
  // r7-opening: Grosnez, the little town at the west end of the highway where the game starts (src/places/town).
  // Main Street runs north from the highway along x = town.x; the town pad is flat at the highway's height.
  town: { x: -664, z: -650, r: 58, rot: 0 } as Spot,
  // r11-world: the reserve's own places (src/world/reserve). Lac des Brumes, Nessie's lake west of the cabin road: its
  // boat launch, campground and lookout; the park gate and ranger station where the cabin road enters the reserve; the
  // fire tower on the ridge west of the gate; homes along the highway; the Motel du Huard and the dump.
  brumes: { x: -500, z: -220, r: 140 } as Spot,
  gate: { x: -248, z: -472, r: 14 } as Spot,
  ranger: { x: -226, z: -482, r: 11 } as Spot,
  tower: { x: -293, z: -444, r: 12 } as Spot, // a fire tower stands in its own clearing
  motel: { x: -150, z: -571, r: 26, rot: Math.PI } as Spot, // its lot runs out to the highway
  dump: { x: 186, z: -708, r: 24 } as Spot,
  homeMarcel: { x: -576, z: -563, r: 14, rot: Math.PI } as Spot,
  homeLucien: { x: -521, z: -622, r: 14, rot: 0 } as Spot,
  homeHollis: { x: -456, z: -557, r: 14, rot: Math.PI } as Spot,
  homeGagnon: { x: -392, z: -611, r: 14, rot: 0 } as Spot,
};

/** road centrelines (control points, Catmull-Rom smoothed). w = half width of the driving surface */
const ROAD_CTRL: { id: string; w: number; pts: [number, number][] }[] = [
  {
    id: 'highway', w: 3.6, pts: [
      [-1000, -610], [-760, -598], [-560, -590], [-400, -580], [-262, -585], [-120, -600], [60, -630], [260, -650], [520, -640], [1000, -660],
    ],
  },
  {
    id: 'cabin_road', w: 2.4, pts: [
      [-262, -585], [-255, -520], [-238, -440], [-200, -360], [-206, -280], [-178, -200], [-128, -132], [-80, -74], [-42, -30], [-16, -6],
    ],
  },
  // r7-opening: Grosnez Main Street (asphalt is laid by src/places/town; parking lanes inside w)
  { id: 'main_street', w: 5.8, pts: [[-664, -594], [-664, -622], [-664, -650], [-664, -678], [-664, -706]] },
  {
    // an old skid trail from the cabin to the lake (walkable, Jeep can crawl it)
    id: 'lake_trail', w: 1.4, pts: [[14, -10], [50, -24], [90, -28], [120, -36], [140, -44]],
  },
  {
    // a footpath south toward the hollow
    id: 'hollow_path', w: 0.9, pts: [[8, 20], [20, 70], [12, 130], [30, 200], [52, 270], [70, 330]],
  },
];

interface RoadSample { x: number; z: number; t: number; road: number; h: number; dx: number; dz: number }
/** r11-world: Lac des Brumes' boat launch: the waterline at the end of the Brumes road (rot: facing out over the lake) */
export const BRUMES_LAUNCH: Spot = { x: 0, z: 0, r: 8, rot: 0 };
export interface RoadPoly { id: string; w: number; pts: { x: number; z: number; h: number }[] }

const noise = new Noise(WORLD.seed);
const noiseB = new Noise(WORLD.seed + 7);

// ---------------------------------------------------------------- base terrain (no roads)
function lakeDepth(x: number, z: number): number {
  const L = SPOTS.lake;
  const dx = x - L.x, dz = z - L.z;
  // irregular shoreline
  const a = Math.atan2(dz, dx);
  const rr = L.r * (1 + 0.18 * Math.sin(a * 3 + 1.3) + 0.1 * Math.sin(a * 7 + 0.4) + 0.12 * noise.n2(Math.cos(a) * 1.5, Math.sin(a) * 1.5));
  const d = Math.sqrt(dx * dx + dz * dz) / rr;
  return d >= 1.25 ? 0 : (1 - smoothstep(0.55, 1.25, d));
}
/** r11-world: Lac des Brumes: long north-west to south-east, a rocky point on its east shore (the lookout) */
export function brumesRadius(a: number): number {
  const L = SPOTS.brumes;
  return L.r * (1 + 0.24 * Math.sin(a * 2 + 0.9) + 0.09 * Math.sin(a * 5 + 2.2) + 0.1 * noiseB.n2(Math.cos(a) * 1.7 + 4, Math.sin(a) * 1.7));
}
function brumesDepth(x: number, z: number): number {
  const L = SPOTS.brumes;
  const dx = x - L.x, dz = z - L.z, R2 = dx * dx + dz * dz;
  if (R2 > (L.r * 1.9) ** 2) return 0;
  const d = Math.sqrt(R2) / brumesRadius(Math.atan2(dz, dx));
  return d >= 1.25 ? 0 : (1 - smoothstep(0.5, 1.25, d));
}

function baseHeight(x: number, z: number): number {
  // broad rolling shield country with ridges
  let h = 14 + 18 * noise.fbm2(x / 620, z / 620, 4) + 9 * noiseB.ridge2(x / 340 + 9, z / 340 - 3, 3);
  h += 2.2 * noise.fbm2(x / 70, z / 70, 3);
  h += 0.35 * noiseB.fbm2(x / 9, z / 9, 2);
  // mountains ring outside the play area (scenery)
  const edge = Math.max(Math.abs(x), Math.abs(z));
  h += 70 * smoothstep(WORLD.playHalf - 40, WORLD.half, edge) * (0.6 + 0.4 * noise.ridge2(x / 200, z / 200, 3));
  // lake basin
  const ld = lakeDepth(x, z);
  if (ld > 0) h = lerp(h, WORLD.waterY - 6, smoothstep(0, 1, ld));
  // r11-world: Lac des Brumes, deeper (8 m), the far bank steep
  const bd = brumesDepth(x, z);
  if (bd > 0) h = lerp(h, WORLD.waterY - 8, smoothstep(0, 1, bd));
  // the hollow is a damp low valley
  const hd = Math.hypot(x - SPOTS.hollow.x, z - SPOTS.hollow.z) / SPOTS.hollow.r;
  h -= 7 * (1 - smoothstep(0.2, 1.1, hd));
  return h;
}

// ---------------------------------------------------------------- roads
function catmull(p: [number, number][], seg: number): [number, number][] {
  const out: [number, number][] = [];
  for (let i = 0; i < p.length - 1; i++) {
    const p0 = p[Math.max(0, i - 1)], p1 = p[i], p2 = p[i + 1], p3 = p[Math.min(p.length - 1, i + 2)];
    const len = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
    const n = Math.max(2, Math.ceil(len / seg));
    for (let k = 0; k < n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t;
      const f = (a: number, b: number, c: number, d: number) =>
        0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3);
      out.push([f(p0[0], p1[0], p2[0], p3[0]), f(p0[1], p1[1], p2[1], p3[1])]);
    }
  }
  out.push(p[p.length - 1]);
  return out;
}

// r11-world: the reserve's roads, added before the roads are built (they need the terrain): the gravel road from the
// cabin road west to Lac des Brumes' boat launch, the campground lane, the fire tower trail, and the dump road
(function reserveRoads() {
  const L = SPOTS.brumes;
  // the boat launch: where the east shore is, along the ray from the lake toward the junction
  const a = Math.atan2(-292 - L.z, -232 - L.x);
  let r = L.r * 0.5;
  while (r < L.r * 2 && baseHeight(L.x + Math.cos(a) * r, L.z + Math.sin(a) * r) < WORLD.waterY + 1.4) r += 1;
  const lx = L.x + Math.cos(a) * (r + 4), lz = L.z + Math.sin(a) * (r + 4);
  BRUMES_LAUNCH.x = L.x + Math.cos(a) * r; BRUMES_LAUNCH.z = L.z + Math.sin(a) * r; BRUMES_LAUNCH.rot = Math.atan2(-Math.cos(a), -Math.sin(a));
  // (the road runs on past the bank, 7 m into the water: the launch ramp)
  const wx = L.x + Math.cos(a) * (r - 7), wz = L.z + Math.sin(a) * (r - 7);
  ROAD_CTRL.push({ id: 'brumes_road', w: 2.4, pts: [[-205, -322], [-226, -312], [-252, -302], [(-252 + lx) / 2, (-302 + lz) / 2 - 6], [lx, lz], [wx, wz]] });
  const mx = (-252 + lx) / 2, mz = (-302 + lz) / 2 - 6;
  ROAD_CTRL.push({ id: 'camp_lane', w: 1.6, pts: [[mx - 2, mz - 2], [mx + 4, mz - 22], [mx - 10, mz - 42], [mx - 34, mz - 48], [mx - 52, mz - 36]] });
  ROAD_CTRL.push({ id: 'tower_trail', w: 0.9, pts: [[-240, -446], [-256, -449], [-272, -446], [-285, -444]] });
  ROAD_CTRL.push({ id: 'dump_road', w: 2.2, pts: [[176, -645], [178, -664], [183, -684], [186, -700]] });
})();

export const ROADS: RoadPoly[] = [];
const ROAD_CELL = 32;
const roadGrid = new Map<number, RoadSample[]>();
const gkey = (cx: number, cz: number) => (cx + 512) * 4096 + (cz + 512);

(function buildRoads() {
  ROAD_CTRL.forEach((rc, ri) => {
    const pts = catmull(rc.pts, 2);
    // road height: base height smoothed heavily along the road, then a gentle grade filter
    let hs = pts.map(([x, z]) => baseHeight(x, z));
    for (let pass = 0; pass < 6; pass++) {
      const k = 10;
      hs = hs.map((_, i) => {
        let s = 0, n = 0;
        for (let j = -k; j <= k; j++) { const q = hs[clamp(i + j, 0, hs.length - 1)]; s += q; n++; }
        return s / n;
      });
    }
    // keep roads above the water line
    hs = hs.map((h) => Math.max(h, WORLD.waterY + 1.2));
    // r11-world: the Brumes road runs down its last 40 m into the lake: the boat launch ramp
    if (rc.id === 'brumes_road') {
      let acc = 0;
      for (let i = hs.length - 1; i > 0 && acc < 40; i--) {
        const k = 1 - acc / 40;
        hs[i] = lerp(hs[i], WORLD.waterY - 0.8 + acc * 0.06, smoothstep(0, 1, k));
        acc += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      }
    }
    const poly: RoadPoly = { id: rc.id, w: rc.w, pts: pts.map(([x, z], i) => ({ x, z, h: hs[i] })) };
    ROADS.push(poly);
    let acc = 0;
    for (let i = 0; i < pts.length; i++) {
      if (i > 0) acc += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
      const dl = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      const s: RoadSample = { x: pts[i][0], z: pts[i][1], t: acc, road: ri, h: hs[i], dx: (b[0] - a[0]) / dl, dz: (b[1] - a[1]) / dl };
      const cx = Math.floor(s.x / ROAD_CELL), cz = Math.floor(s.z / ROAD_CELL);
      for (let dx = -1; dx <= 1; dx++) for (let dz = -1; dz <= 1; dz++) {
        const k = gkey(cx + dx, cz + dz);
        let arr = roadGrid.get(k);
        if (!arr) roadGrid.set(k, (arr = []));
        arr.push(s);
      }
    }
  });
})();

/** d = distance to the centreline, side = signed lateral offset (+ = right of travel direction), dir = travel heading */
export interface RoadInfo { d: number; side: number; t: number; road: number; w: number; h: number; id: string; dirX: number; dirZ: number }
const NO_ROAD: RoadInfo = { d: 1e9, side: 1e9, t: 0, road: -1, w: 0, h: 0, id: '', dirX: 0, dirZ: 1 };

/** nearest road centreline within ~32 m (d = 1e9 when none). Interpolates between samples. */
export function roadInfo(x: number, z: number): RoadInfo {
  const arr = roadGrid.get(gkey(Math.floor(x / ROAD_CELL), Math.floor(z / ROAD_CELL)));
  if (!arr) return NO_ROAD;
  let best = 1e18, bs: RoadSample | null = null;
  for (const s of arr) {
    const d = (s.x - x) * (s.x - x) + (s.z - z) * (s.z - z);
    if (d < best) { best = d; bs = s; }
  }
  if (!bs) return NO_ROAD;
  // lateral offset from the local tangent line (exact across the road, unlike the nearest-sample distance)
  const ox = x - bs.x, oz = z - bs.z;
  const side = ox * -bs.dz + oz * bs.dx;
  const along = ox * bs.dx + oz * bs.dz;
  const d = Math.sqrt(Math.max(0, best - along * along * 0.999));
  return { d, side, t: bs.t + along, road: bs.road, w: ROAD_CTRL[bs.road].w, h: bs.h, id: ROAD_CTRL[bs.road].id, dirX: bs.dx, dirZ: bs.dz };
}

// ---------------------------------------------------------------- clearings (flattened pads)
interface Pad { x: number; z: number; r: number; fall: number; h?: number }
/** r7-opening: Grosnez's town pad (its height is set below, once the roads exist) */
const TOWN_PAD: Pad = { x: SPOTS.town.x, z: SPOTS.town.z, r: SPOTS.town.r, fall: 26 };
const PADS: Pad[] = [
  { x: SPOTS.cabin.x, z: SPOTS.cabin.z, r: 16, fall: 48 },
  { x: SPOTS.store.x, z: SPOTS.store.z, r: 32, fall: 34 },
  { x: SPOTS.campsite.x, z: SPOTS.campsite.z, r: 9, fall: 8 },
];
for (const p of PADS) p.h = Math.max(baseHeight(p.x, p.z), WORLD.waterY + 1.5);
// the cabin pad must match the cabin road's end height so the drive lines up
{
  const r = roadInfo(SPOTS.cabin.x - 16, SPOTS.cabin.z - 6);
  PADS[0].h = r.road >= 0 ? r.h : PADS[0].h;
}
{
  const r = roadInfo(SPOTS.store.x, SPOTS.store.z - 37);
  if (r.road >= 0) PADS[1].h = r.h;
}
// the forge lean-to beside the woodshed (src/places/forge.ts forgePlacement): a small level clearing, kept at
// the height the ground already has there so nothing around it moves
{
  const rot = (SPOTS.cabin.rot ?? 0) - Math.PI / 2, c = Math.cos(rot), s = Math.sin(rot), lx = 4.75, lz = -1.45;
  const fp: Pad = { x: SPOTS.woodyard.x + c * lx + s * lz, z: SPOTS.woodyard.z - s * lx + c * lz, r: 4.5, fall: 6 };
  fp.h = heightAt(fp.x, fp.z);
  PADS.push(fp);
}
// r7-opening: Grosnez. The highway runs level through town (eased back to its own grade 70-110 m out), the town pad sits at its
// height, and Main Street is flat on the pad. The highway's ditches stop at the town limits (townK in heightAt).
{
  const hi = ROAD_CTRL.findIndex((r) => r.id === 'highway'), mi = ROAD_CTRL.findIndex((r) => r.id === 'main_street');
  let padH = baseHeight(SPOTS.town.x, -594.5), bd = 1e9;
  for (const p of ROADS[hi].pts) { const d = Math.abs(p.x - SPOTS.town.x); if (d < bd) { bd = d; padH = p.h; } }
  const level = (x: number, h: number) => lerp(padH, h, smoothstep(70, 110, Math.abs(x - SPOTS.town.x)));
  const seen = new Set<RoadSample>();
  for (const arr of roadGrid.values()) for (const s of arr) {
    if (seen.has(s)) continue;
    seen.add(s);
    if (s.road === hi) s.h = level(s.x, s.h);
    else if (s.road === mi) s.h = padH;
  }
  for (const p of ROADS[hi].pts) p.h = level(p.x, p.h);
  for (const p of ROADS[mi].pts) p.h = padH;
  TOWN_PAD.h = padH;
  PADS.push(TOWN_PAD);
}
// r11-world: the reserve's level ground. Pads beside a road take the road's height (no step where the lot meets the
// road); the rest keep the ground's own height at their centre. Campsites go along the campground lane, alternating
// sides; Esko's cabin is on dry ground above the north-west shore of Lac des Brumes.
/** the campground's numbered sites (x, z, facing the lane), the comfort station, Esko's cabin */
export const CAMP_SITES: { n: number; x: number; z: number; rot: number }[] = [];
export const RESERVE_SPOTS = { comfort: { x: 0, z: 0, r: 6, rot: 0 } as Spot, esko: { x: 0, z: 0, r: 9, rot: 0 } as Spot, parking: { x: 0, z: 0, r: 9, rot: 0 } as Spot, lookout: { x: 0, z: 0, r: 6, rot: 0 } as Spot };
/** r11-world: ground kept free of trees and shrubs without levelling it (the lookout and its view over the lake) */
export const CLEARINGS: { x: number; z: number; r: number }[] = [];
{
  const roadPad = (x: number, z: number, r: number, fall: number, fx?: number, fz?: number): Pad => {
    const ri = roadInfo(fx ?? x, fz ?? z);
    const p: Pad = { x, z, r, fall, h: ri.road >= 0 ? ri.h : Math.max(baseHeight(x, z), WORLD.waterY + 1.5) };
    PADS.push(p); return p;
  };
  const groundPad = (x: number, z: number, r: number, fall: number): Pad => {
    const p: Pad = { x, z, r, fall, h: Math.max(baseHeight(x, z), WORLD.waterY + 1.5) };
    PADS.push(p); return p;
  };
  const S = SPOTS;
  roadPad(S.ranger.x, S.ranger.z, S.ranger.r, 10, S.ranger.x - 14, S.ranger.z + 4);
  groundPad(S.tower.x, S.tower.z, S.tower.r, 12);
  CLEARINGS.push({ x: S.gate.x, z: S.gate.z, r: 11 }); // r11-world: the gate's kiosk and welcome board stand clear of the trees
  roadPad(S.motel.x, S.motel.z, S.motel.r, 14, S.motel.x, S.motel.z - 24);
  const dr = ROADS.find((r) => r.id === 'dump_road')!;
  roadPad(S.dump.x, S.dump.z, S.dump.r, 14, dr.pts[dr.pts.length - 1].x, dr.pts[dr.pts.length - 1].z);
  for (const k of ['homeMarcel', 'homeLucien', 'homeHollis', 'homeGagnon'] as const) groundPad(S[k].x, S[k].z, S[k].r, 10);
  // the launch's parking lot at the end of the Brumes road
  // (beside the road 30 m up from the water, off to the side, level with the road there)
  const br = ROADS.find((r) => r.id === 'brumes_road')!;
  let bi = br.pts.length - 1;
  for (let acc = 0; bi > 1 && acc < 30; bi--) acc += Math.hypot(br.pts[bi].x - br.pts[bi - 1].x, br.pts[bi].z - br.pts[bi - 1].z);
  const e = br.pts[br.pts.length - 1], e2 = br.pts[bi], dl = Math.hypot(e.x - e2.x, e.z - e2.z) || 1;
  const pk = roadPad(e2.x + ((e.z - e2.z) / dl) * 11, e2.z - ((e.x - e2.x) / dl) * 11, 8, 6, e2.x, e2.z);
  Object.assign(RESERVE_SPOTS.parking, { x: pk.x, z: pk.z, rot: Math.atan2(e.x - e2.x, e.z - e2.z) });
  // campsites: every ~17 m along the lane, 8 m off it, alternating sides
  const lane = ROADS.find((r) => r.id === 'camp_lane')!;
  let acc = 0, next = 14, n = 1, side = 1;
  for (let i = 1; i < lane.pts.length && n <= 8; i++) {
    const a = lane.pts[i - 1], b = lane.pts[i], l = Math.hypot(b.x - a.x, b.z - a.z);
    acc += l;
    if (acc < next) continue;
    next += 9;
    const dx = (b.x - a.x) / l, dz = (b.z - a.z) / l;
    const x = b.x - dz * 8 * side, z = b.z + dx * 8 * side;
    if (baseHeight(x, z) < WORLD.waterY + 1.2) { side = -side; continue; }
    CAMP_SITES.push({ n, x, z, rot: Math.atan2(b.x - x, b.z - z) });
    groundPad(x, z, 3.8, 5);
    n++; side = -side;
  }
  // the comfort station: beside the lane's mouth, away from the road
  {
    const a = lane.pts[2], b = lane.pts[8], l = Math.hypot(b.x - a.x, b.z - a.z) || 1;
    const x = a.x + ((b.z - a.z) / l) * 9, z = a.z - ((b.x - a.x) / l) * 9;
    Object.assign(RESERVE_SPOTS.comfort, { x, z, rot: Math.atan2(a.x - x, a.z - z) });
    groundPad(x, z, 5, 6);
  }
  // Esko's trapper cabin: north-west shore, a few metres above the water
  {
    const L = S.brumes, a = Math.atan2(-0.8, -0.6);
    let r = L.r * 0.6;
    while (r < L.r * 2.2 && baseHeight(L.x + Math.cos(a) * r, L.z + Math.sin(a) * r) < WORLD.waterY + 3.5) r += 1;
    r += 10;
    const x = L.x + Math.cos(a) * r, z = L.z + Math.sin(a) * r;
    Object.assign(RESERVE_SPOTS.esko, { x, z, rot: Math.atan2(L.x - x, L.z - z) });
    groundPad(x, z, 9, 8); // a trodden yard round the cabin
  }
  // the lookout: the highest bank near the launch (not right beside it), 5 m back from the water, facing the lake;
  // the trees cleared round it and in a fan out to the shore so the view is the lake, not a trunk
  {
    const B = S.brumes, aL = Math.atan2(BRUMES_LAUNCH.z - B.z, BRUMES_LAUNCH.x - B.x);
    let best = { s: -1e9, x: 0, z: 0 };
    for (let a = aL - 0.7; a <= aL + 0.7; a += 0.02) {
      if (Math.abs(a - aL) < 0.18) continue;
      let r = brumesRadius(a) * 0.6;
      while (r < B.r * 2.2 && baseHeight(B.x + Math.cos(a) * r, B.z + Math.sin(a) * r) < WORLD.waterY + 0.3) r += 0.5;
      const x = B.x + Math.cos(a) * (r + 5), z = B.z + Math.sin(a) * (r + 5);
      const sc = baseHeight(x, z) - Math.abs(a - aL) * 3;
      if (sc > best.s) best = { s: sc, x, z };
    }
    const rot = Math.atan2(B.x - best.x, B.z - best.z);
    Object.assign(RESERVE_SPOTS.lookout, { x: best.x, z: best.z, rot });
    CLEARINGS.push({ x: best.x, z: best.z, r: 7 });
    for (const [d, w] of [[-4, 3.5], [6, 5], [12, 7], [19, 9]]) for (const sd of d > 0 ? [-1, 0, 1] : [0]) CLEARINGS.push({ x: best.x + Math.sin(rot) * d + Math.cos(rot) * sd * w * 0.8, z: best.z + Math.cos(rot) * d - Math.sin(rot) * sd * w * 0.8, r: w });
  }
}
/** 1 inside Grosnez (no highway ditches), 0 outside */
function townK(x: number, z: number): number {
  return 1 - smoothstep(TOWN_PAD.r - 6, TOWN_PAD.r + 14, Math.hypot(x - TOWN_PAD.x, (z - TOWN_PAD.z) * 0.8));
}

// ---------------------------------------------------------------- public queries
export function heightAt(x: number, z: number): number {
  let h = baseHeight(x, z);
  for (const p of PADS) {
    const d = Math.hypot(x - p.x, z - p.z);
    if (d < p.r + p.fall) h = lerp(p.h!, h, smoothstep(p.r, p.r + p.fall, d));
  }
  const r = roadInfo(x, z);
  // only real roads are graded; trails follow the ground
  if (r.road >= 0 && (r.id === 'highway' || r.id === 'cabin_road' || r.id === 'brumes_road' || r.id === 'camp_lane' || r.id === 'dump_road')) { // r11-world: the reserve's gravel roads are graded too
    const shoulder = r.w + 7;
    if (r.d < shoulder) {
      // slight crown on the road surface, ditches just past the shoulder
      const crown = -0.05 * (r.d / r.w) * (r.d / r.w);
      const ditch = -0.35 * smoothstep(r.w + 0.6, r.w + 1.8, r.d) * (1 - smoothstep(r.w + 2.2, r.w + 4, r.d)) * (1 - townK(x, z)); // r7-opening: townK
      const roadH = r.h + (r.d < r.w ? crown : -0.05) + ditch;
      h = lerp(roadH, h, smoothstep(r.w + 1.0, shoulder, r.d));
    }
  }
  return h;
}

export function normalAt(x: number, z: number, e = 0.5): [number, number, number] {
  const hx = heightAt(x + e, z) - heightAt(x - e, z);
  const hz = heightAt(x, z + e) - heightAt(x, z - e);
  const nx = -hx, ny = 2 * e, nz = -hz;
  const l = Math.hypot(nx, ny, nz);
  return [nx / l, ny / l, nz / l];
}

/** 0 = keep clear (road surface, building pads, water), 1 = free forest floor. Smooth. */
export function clearance(x: number, z: number): number {
  let c = 1;
  const r = roadInfo(x, z);
  if (r.road >= 0) c = Math.min(c, smoothstep(r.w + 0.8, r.w + 3.5, r.d));
  for (const p of PADS) c = Math.min(c, smoothstep(p.r * 0.75, p.r + 4, Math.hypot(x - p.x, z - p.z)));
  for (const q of CLEARINGS) c = Math.min(c, smoothstep(q.r * 0.6, q.r + 3, Math.hypot(x - q.x, z - q.z))); // r11-world
  // r7-opening: Grosnez's streets, lots and buildings stay clear right out to the highway (a rounded rectangle)
  {
    const dx = Math.max(0, Math.abs(x - SPOTS.town.x) - 26), dz = Math.max(0, Math.abs(z + 652) - 56);
    c = Math.min(c, smoothstep(2, 9, Math.hypot(dx, dz)));
  }
  if (heightAt(x, z) < WORLD.waterY + 0.25) c = 0;
  return c;
}

export function isWater(x: number, z: number): boolean { return heightAt(x, z) < WORLD.waterY; }

export interface Biome {
  /** relative tree species weights at this point (not normalised) */
  spruce: number; fir: number; pine: number; birch: number; cedar: number;
  /** overall tree density 0..1 */
  density: number;
  /** 0 dry .. 1 wet ground (moss, ferns, puddles) */
  wet: number;
  /** 0..1 burned (charred snags, fireweed) */
  burn: number;
  /** 0..1 old growth (huge trees, deadfall) */
  old: number;
}

export function biome(x: number, z: number): Biome {
  const h = heightAt(x, z);
  const [, ny] = normalAt(x, z, 2);
  const slope = 1 - ny;
  const nearLake = 1 - smoothstep(SPOTS.lake.r * 0.9, SPOTS.lake.r * 1.8, Math.hypot(x - SPOTS.lake.x, z - SPOTS.lake.z));
  const old = 1 - smoothstep(SPOTS.hollow.r * 0.5, SPOTS.hollow.r * 1.15, Math.hypot(x - SPOTS.hollow.x, z - SPOTS.hollow.z));
  const burn = 1 - smoothstep(SPOTS.burn.r * 0.6, SPOTS.burn.r * 1.1, Math.hypot(x - SPOTS.burn.x, z - SPOTS.burn.z) * (1 + 0.25 * noise.n2(x / 60, z / 60)));
  const lowWet = clamp((22 - h) / 18, 0, 1);
  const wet = clamp(0.25 + 0.5 * lowWet + 0.6 * nearLake + 0.5 * old + 0.25 * noise.n2(x / 90, z / 90), 0, 1);
  const ridge = clamp((h - 22) / 14, 0, 1);
  const patch = noiseB.n2(x / 140, z / 140);
  return {
    spruce: 1.0 + 0.4 * patch,
    fir: 0.7 + 0.5 * wet - 0.3 * ridge,
    pine: 0.15 + 1.6 * ridge + 0.8 * slope + (burn > 0.2 ? 1.5 : 0),
    birch: 0.25 + 0.6 * clamp(noise.n2(x / 70 + 3, z / 70), 0, 1) + 0.5 * nearLake,
    cedar: 0.05 + 1.8 * wet * wet + 3.5 * old,
    density: clamp(0.78 + 0.22 * noise.fbm2(x / 110, z / 110, 2) - 0.25 * slope + 0.2 * old, 0.25, 1),
    wet, burn, old,
  };
}

/** a deterministic road point at distance t along a road (for spawning vehicles, signs, wheel tracks) */
export function roadPointAt(id: string, t: number): { x: number; z: number; h: number; dir: number } {
  const road = ROADS.find((r) => r.id === id)!;
  let acc = 0;
  for (let i = 1; i < road.pts.length; i++) {
    const a = road.pts[i - 1], b = road.pts[i];
    const l = Math.hypot(b.x - a.x, b.z - a.z);
    if (acc + l >= t) {
      const f = (t - acc) / l;
      return { x: lerp(a.x, b.x, f), z: lerp(a.z, b.z, f), h: lerp(a.h, b.h, f), dir: Math.atan2(b.x - a.x, b.z - a.z) };
    }
    acc += l;
  }
  const e = road.pts[road.pts.length - 1], p = road.pts[road.pts.length - 2];
  return { x: e.x, z: e.z, h: e.h, dir: Math.atan2(e.x - p.x, e.z - p.z) };
}

export function roadLength(id: string): number {
  const road = ROADS.find((r) => r.id === id)!;
  let acc = 0;
  for (let i = 1; i < road.pts.length; i++) acc += Math.hypot(road.pts[i].x - road.pts[i - 1].x, road.pts[i].z - road.pts[i - 1].z);
  return acc;
}
