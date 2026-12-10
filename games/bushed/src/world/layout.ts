// World layout: the single source of truth for the map. Terrain height, roads, clearings, water and biomes.
// Units: metres. Y up. +X east, +Z south. The cabin sits near the origin.
//
//   heightAt(x, z)          ground height (smooth, road-flattened, clearing-flattened, lake basin)
//   normalAt(x, z)          ground normal
//   roadInfo(x, z)          { d: distance to the nearest road centreline, t: param, road: id, w: half width, h: road height }
//   clearance(x, z)         0 = must stay clear (road, buildings, clearings), 1 = free forest floor
//   biome(x, z)             species / ground weights for placement (see Biome)
//   SPOTS                   named places (cabin, landing, kettle, pond, splitrock, ...)
//   ROADS                   centreline polylines (for driving AI, wheel tracks, signage)
//
// r13-world: the map is SMALL now ("just like in the middle of the forest, not big at all, no town"): Pepere's
// cabin in a clearing, a ~200 m play area round it bounded by a river (north), a ravine (east) and a granite
// escarpment (south and west) that the one logging road cuts through, and scenery forest on rising ridges beyond.
// The old 2 km map (highway, Grosnez, the store, the reserve) is still here behind the dev flag ?bigworld=1
// (BIGWORLD); with it every SPOT keeps its old place. Without it the legacy keys (store, town, lake, hollow, burn,
// campsite, brumes, ...) are aliases of the small world's places so old callers land somewhere sensible.
//   edgeDist(x, z)          > 0 past the play area's edge (the turn-back in src/world/bush reads it)
//   creekInfo(x, z)         the creek: distance to its centreline, its water surface height there
//   RIVER / RAVINE / CREEK  the boundary features' centrelines (water meshes, maps)
import { Noise, smoothstep, clamp, lerp } from '../core/noise';

/** r13-world: ?bigworld=1 brings back the old 2 km map (town, store, tourist centre, reserve, highway, townsfolk) */
export const BIGWORLD = typeof location !== 'undefined' && /[?&]bigworld=1(&|$)/.test(location.search);

export const WORLD = BIGWORLD ? {
  /** terrain extends over [-half, half]^2 */
  half: 1024,
  /** the player can walk/drive inside [-playHalf, playHalf]^2; beyond is scenery */
  playHalf: 760,
  /** r13-world: the play area's radius (the small map's soft edge; edgeDist is exact) */
  playR: 1e9,
  waterY: 2.0,
  seed: 1871,
} : {
  // r13-world: the small map: 768 m of terrain, a ~205 m play area round the cabin, scenery ridges beyond
  half: 384,
  playHalf: 215,
  playR: 205,
  waterY: 2.0,
  seed: 1871,
};

export interface Spot { x: number; z: number; r: number; rot?: number; y?: number }

// r13-world: the small world's places (some are finished below once the roads and the terrain exist)
const POND: Spot = { x: 108, z: -118, r: 30 };
const LANDING: Spot = { x: -112, z: -56, r: 12, rot: 0 };
const ROAD_FAR: Spot = { x: -362, z: -149, r: 6, rot: 0 };
const KETTLE: Spot = { x: 55, z: -121, r: 22, rot: Math.PI / 2 };
const CEDAR: Spot = { x: -31, z: 108, r: 6 };
const CAIRN: Spot = { x: -96, z: 44, r: 5 };
const MEADOW: Spot = { x: 82, z: 40, r: 17 };
const SMALL = {
  /** the beaver pond NE of the cabin (Camp Kettle's water). SPOTS.lake is the same object */
  pond: POND,
  /** the log landing on the logging road: road's end for the log truck and the supply drop (flat, the road runs
   *  through it); rot = the heading back up the road toward the cabin */
  landing: LANDING,
  /** the bear-proof supply box at the landing, beside the road (rot: its lid side faces the road) */
  supplyBox: { x: 0, z: 0, r: 1.5, rot: 0 } as Spot,
  /** the log decks at the landing where cut timber is stacked for the log truck (rot: along the decks) */
  logDeck: { x: 0, z: 0, r: 5, rot: 0 } as Spot,
  /** the logging road's cabin end (where the truck parks) */
  roadEnd: { x: -11.5, z: -6.5, r: 4, rot: 0 } as Spot,
  /** where the logging road leaves the map (the arrival drive starts here); rot = heading in toward the cabin */
  introStart: ROAD_FAR,
  /** Camp Kettle: the abandoned 1923-51 logging camp on the pond's west shore (dry, flat); rot = facing the water */
  kettle: KETTLE,
  /** the split boulder where Ray's trapline starts, on the skid trail from the cabin to Kettle */
  splitrock: { x: 28, z: -48, r: 4 } as Spot,
  /** the outhouse behind the cabin (part of the cabin model) */
  outhouse: { x: 9.8, z: -4.4, r: 2.5 } as Spot,
  /** the creek bank nearest the cabin (where you fetch water); set from the creek below */
  creek: { x: 40, z: 44, r: 3 } as Spot,
  /** the hollow cedar: a huge old cedar, hollow at the foot, by the creek in the old-growth bottom */
  cedar: CEDAR,
  /** the hunting blind at the edge of the sedge meadow; rot = facing the meadow */
  blind: { x: 66, z: 63, r: 4, rot: 0 } as Spot,
  /** the wet sedge meadow by the creek (deer, moose at dusk) */
  meadow: MEADOW,
  /** the rock cairn on the knoll in the old burn */
  cairn: CAIRN,
  /** the river along the north edge (the point nearest the cabin) */
  river: { x: 0, z: -214, r: 10 } as Spot,
  /** the ravine along the east edge (the rim nearest the cabin) */
  ravine: { x: 205, z: 0, r: 10 } as Spot,
  /** the granite escarpment along the south edge (its foot nearest the cabin) */
  scarp: { x: 0, z: 198, r: 10 } as Spot,
  // ---- legacy keys, aliased into the small world (the old places are not built here)
  store: LANDING,
  lake: POND,
  hollow: { x: CEDAR.x + 6, z: CEDAR.z + 4, r: 42 } as Spot,
  burn: { x: CAIRN.x - 4, z: CAIRN.z - 2, r: 46 } as Spot,
  campsite: { x: KETTLE.x + 4, z: KETTLE.z + 6, r: 10 } as Spot,
  town: ROAD_FAR,
  brumes: POND,
  gate: ROAD_FAR, ranger: ROAD_FAR, tower: ROAD_FAR, motel: ROAD_FAR, dump: ROAD_FAR,
  homeMarcel: ROAD_FAR, homeLucien: ROAD_FAR, homeHollis: ROAD_FAR, homeGagnon: ROAD_FAR,
};

const BIG = {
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
  // r13-world: the small world's names, near their old equivalents (so code written for the small map runs here too)
  pond: { x: 205, z: -40, r: 95 } as Spot,
  landing: { x: -128, z: -132, r: 12, rot: 0.75 } as Spot,
  supplyBox: { x: -122, z: -138, r: 1.5, rot: 0.75 } as Spot,
  logDeck: { x: -136, z: -126, r: 5, rot: 0.75 } as Spot,
  roadEnd: { x: -11.5, z: -6.5, r: 4, rot: 0 } as Spot,
  kettle: { x: 118, z: -126, r: 22, rot: 1.2 } as Spot,
  splitrock: { x: 56, z: -34, r: 4 } as Spot,
  outhouse: { x: 9.8, z: -4.4, r: 2.5 } as Spot,
  creek: { x: 112, z: -40, r: 3 } as Spot,
  cedar: { x: 80, z: 430, r: 6 } as Spot,
  blind: { x: 60, z: 230, r: 4, rot: 0 } as Spot,
  meadow: { x: 118, z: -150, r: 17 } as Spot,
  cairn: { x: 430, z: -400, r: 5 } as Spot,
  river: { x: 0, z: -760, r: 10 } as Spot,
  ravine: { x: 760, z: 0, r: 10 } as Spot,
  scarp: { x: 0, z: 760, r: 10 } as Spot,
};

export const SPOTS = {
  /** the cabin clearing; the cabin's front door faces rot (radians about Y, 0 = facing +Z) */
  cabin: { x: 0, z: 0, r: 26, rot: -0.6 } as Spot,
  /** woodshed / chopping block area beside the cabin */
  woodyard: { x: 11, z: 9, r: 6 } as Spot,
  /** r13-night: Pépère's generator lean-to, past the woodshed (26 m from the door); rot = its open front, facing the woodyard */
  shed: { x: 22.65, z: 7.63, r: 4.5, rot: -1.454 } as Spot,
  ...(BIGWORLD ? BIG : SMALL),
};
/** r13-world: Ray's five trapline sets along the trapline path from the split rock round to Kettle (dry ground) */
export const TRAP_SETS: Spot[] = [];

/** road centrelines (control points, Catmull-Rom smoothed). w = half width of the driving surface */
const ROAD_CTRL: { id: string; w: number; pts: [number, number][] }[] = BIGWORLD ? [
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
] : [
  // r13-world: the small map. The one dirt logging road in, from the map's west edge through the cut in the
  // escarpment, past the log landing, to the cabin (pts run from the far end to the cabin: the arrival drive)
  {
    id: 'cabin_road', w: 2.4, pts: [
      [ROAD_FAR.x, ROAD_FAR.z], [-318, -134], [-262, -114], [-205, -94], [-160, -74], [LANDING.x, LANDING.z], [-80, -46], [-54, -34], [-32, -20], [-16, -6],
    ],
  },
  // Ray's old skid trail from the yard past the split rock to Camp Kettle on the pond (muddy ruts, the truck can crawl it)
  { id: 'lake_trail', w: 1.4, pts: [[13, -9], [22, -30], [28, -48], [35, -72], [44, -96], [52, -114]] },
  // the trapline: from the split rock north through the spruce toward the river, curling round to Kettle's back
  { id: 'trapline', w: 0.8, pts: [[28, -48], [16, -70], [3, -96], [-4, -124], [4, -152], [26, -170], [52, -168], [62, -146]] },
  // footpaths: south past the firepit to the hollow cedar; east over the creek to the blind; west to the burn knoll
  { id: 'hollow_path', w: 0.9, pts: [[3, 19], [2, 42], [-6, 66], [-16, 88], [-26, 102]] },
  { id: 'blind_path', w: 0.8, pts: [[19, 13], [32, 26], [44, 40], [56, 54], [64, 61]] },
  { id: 'burn_path', w: 0.8, pts: [[-14, 9], [-38, 14], [-62, 24], [-82, 36], [-92, 42]] },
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

function baseHeight(x: number, z: number): number { return BIGWORLD ? bigBase(x, z) : smallBase(x, z); } // r13-world

function bigBase(x: number, z: number): number {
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

// ---------------------------------------------------------------- r13-world: the small map's land
// A shallow basin tilted down to the north-east (the pond, the river), a rocky knoll in the old burn, and the rim:
// a granite escarpment ~9 m high at the play area's edge to the south and west (the logging road comes through a
// cut in it), forested ridges rising 40-50 m behind it, the river along the north with a steep far bank, the
// ravine down the east side. Water features are carved after the pads (heightAt: carve).
/** the river's centreline z at x (a table, 2 m steps over the whole terrain) and the ravine's x at z */
const RIVER_CTRL: [number, number][] = [[-400, -238], [-300, -229], [-220, -212], [-150, -219], [-80, -228], [-10, -215], [60, -209], [130, -221], [205, -214], [270, -234], [400, -252]];
const RAVINE_CTRL: [number, number][] = [[205, -214], [212, -160], [206, -100], [214, -40], [208, 20], [200, 80], [192, 140], [180, 200], [160, 262], [140, 330]];
function table(ctrl: [number, number][], from: number, to: number): Float32Array {
  // ctrl as (u, v) pairs with u increasing: smoothed, then sampled every 2 m of u
  const pts = catmull(ctrl, 2), n = Math.round((to - from) / 2) + 1, out = new Float32Array(n);
  let j = 0;
  for (let i = 0; i < n; i++) {
    const u = from + i * 2;
    while (j < pts.length - 2 && pts[j + 1][0] < u) j++;
    const a = pts[j], b = pts[j + 1], f = clamp((u - a[0]) / ((b[0] - a[0]) || 1), 0, 1);
    out[i] = a[1] + (b[1] - a[1]) * f;
  }
  return out;
}
const RIVER_T = BIGWORLD ? new Float32Array(0) : table(RIVER_CTRL, -400, 400);
const RAVINE_T = BIGWORLD ? new Float32Array(0) : table(RAVINE_CTRL.map(([x, z]) => [z, x] as [number, number]), -214, 330);
const look1 = (t: Float32Array, from: number, u: number): number => {
  const f = clamp((u - from) / 2, 0, t.length - 1.001), i = Math.floor(f);
  return t[i] + (t[i + 1] - t[i]) * (f - i);
};
/** the river's centreline z at x */
export function riverZ(x: number): number { return look1(RIVER_T, -400, x); }
/** the ravine's centreline x at z (z from -214 to 330) */
export function ravineX(z: number): number { return look1(RAVINE_T, -214, z); }
function riverDist(x: number, z: number): number {
  const z0 = riverZ(x), s = (riverZ(x + 2) - riverZ(x - 2)) / 4;
  return Math.abs(z - z0) / Math.sqrt(1 + s * s);
}
function ravineDist(x: number, z: number): number {
  if (z < -230 || z > 340) return 1e9;
  const x0 = ravineX(z), s = (ravineX(z + 2) - ravineX(z - 2)) / 4;
  return Math.abs(x - x0) / Math.sqrt(1 + s * s);
}
/** the pond's irregular shoreline radius at angle a */
function pondRadius(a: number): number {
  const L = POND;
  return L.r * (1 + 0.16 * Math.sin(a * 3 + 0.7) + 0.08 * Math.sin(a * 5 + 2.1) + 0.1 * noiseB.n2(Math.cos(a) * 1.4 + 7, Math.sin(a) * 1.4));
}
function pondDepth(x: number, z: number): number {
  const dx = x - POND.x, dz = z - POND.z, R2 = dx * dx + dz * dz;
  if (R2 > (POND.r * 1.8) ** 2) return 0;
  const d = Math.sqrt(R2) / pondRadius(Math.atan2(dz, dx));
  return d >= 1.25 ? 0 : 1 - smoothstep(0.45, 1.25, d);
}
/** distance to the logging road's control polyline (cheap: the rim and the escarpment open round the road) */
function roadCtrlDist(x: number, z: number): number {
  if (BIGWORLD) return 1e9;
  const p = ROAD_CTRL[0].pts;
  let best = 1e9;
  for (let i = 1; i < p.length; i++) {
    const ax = p[i - 1][0], az = p[i - 1][1], sx = p[i][0] - ax, sz = p[i][1] - az;
    const t = clamp(((x - ax) * sx + (z - az) * sz) / (sx * sx + sz * sz), 0, 1);
    best = Math.min(best, Math.hypot(x - ax - sx * t, z - az - sz * t));
  }
  return best;
}
/** the escarpment's weight by bearing: the south-east round through the south and west to the west-north-west */
function scarpSector(a: number): number { return a >= 0 ? smoothstep(0.55, 1.0, a) : smoothstep(-1.85, -2.3, a); }
function smallBase(x: number, z: number): number {
  const r = Math.hypot(x, z), a = Math.atan2(z, x);
  // the basin floor: gentle swells, down to the north-east
  let h = 8.5 + 3.0 * noise.fbm2(x / 170, z / 170, 3) + 1.5 * noise.fbm2(x / 55 + 3, z / 55, 3) + 0.35 * noiseB.fbm2(x / 9, z / 9, 2);
  h += -0.012 * x + 0.016 * z;
  // the burn's rocky knoll
  h += 5 * Math.exp(-((x - CAIRN.x) ** 2 + (z - CAIRN.z) ** 2) / (2 * 17 * 17));
  // the rim: forested ridges outside the play area, opened round the road; the escarpment at the edge
  const re = r * (1 + 0.06 * noise.n2(Math.cos(a) * 1.3 + 2, Math.sin(a) * 1.3));
  const rf = riverZ(x);
  const north = smoothstep(rf + 55, rf + 20, z); // 1 by the river and beyond it (the north has the river, not the rim)
  if (north < 1) {
    const dr = r > 110 ? roadCtrlDist(x, z) : 1e9;
    const notch = (1 - smoothstep(12, 60, dr)) * smoothstep(110, 180, r);
    let rim = 46 * smoothstep(175, 310, re) * (0.6 + 0.4 * noiseB.ridge2(x / 150 + 5, z / 150, 3)) * (1 - 0.8 * notch);
    const cut = 1 - smoothstep(7, 16, dr); // the road's cut through the rock
    rim += 9 * scarpSector(a) * smoothstep(WORLD.playR - 3, WORLD.playR + 3, re) * (1 - cut) * (0.85 + 0.3 * noise.n2(x / 40, z / 40));
    h += rim * (1 - north);
  }
  // beyond the river: the far bank climbs steeply to a ridge
  if (north > 0) h += north * 44 * smoothstep(10, 95, rf - z) * (0.65 + 0.35 * noiseB.ridge2(x / 120 - 3, z / 120, 3));
  // dry land everywhere the water features are not carved (no stray puddle lakes)
  const lo = WORLD.waterY + 1.3;
  if (h < lo + 1) h = lo + Math.exp(h - lo - 1);
  return h;
}
/** the creek: from a spring at the foot of the escarpment north-east past the cabin to the pond */
const CREEK_CTRL: [number, number][] = [[-38, 178], [-30, 150], [-17, 120], [-2, 98], [12, 78], [30, 56], [52, 34], [76, 12], [94, -18], [103, -50], [106, -80]];
interface CreekSample { x: number; z: number; h: number; dx: number; dz: number; t: number }
/** r13-world: the creek's centreline, its water surface height (h) and flow direction, from the spring to the pond */
export const CREEK: CreekSample[] = [];
const creekGrid = new Map<number, CreekSample[]>();
(function buildCreek() {
  if (BIGWORLD) return;
  const pts = catmull(CREEK_CTRL, 1.5);
  // the surface runs downhill all the way: below the ground at every sample, smoothed, into the pond at water level
  let hs = pts.map(([x, z]) => smallBase(x, z) - 0.75);
  for (let i = 1; i < hs.length; i++) hs[i] = Math.min(hs[i], hs[i - 1] - 0.012);
  for (let pass = 0; pass < 3; pass++) hs = hs.map((h, i) => Math.min(h, (hs[Math.max(0, i - 1)] + h + hs[Math.min(hs.length - 1, i + 1)]) / 3));
  let acc = 0;
  pts.forEach(([x, z], i) => {
    if (i) acc += Math.hypot(x - pts[i - 1][0], z - pts[i - 1][1]);
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    // the last stretch eases down to the pond's level
    const toPond = Math.hypot(x - POND.x, z - POND.z) - POND.r;
    const h = Math.max(WORLD.waterY + 0.04, lerp(WORLD.waterY + 0.04, hs[i], smoothstep(2, 30, toPond)));
    const s: CreekSample = { x, z, h, dx: (b[0] - a[0]) / l, dz: (b[1] - a[1]) / l, t: acc };
    CREEK.push(s);
    const cx = Math.floor(x / 16), cz = Math.floor(z / 16);
    for (let ox = -1; ox <= 1; ox++) for (let oz = -1; oz <= 1; oz++) {
      const k = (cx + ox + 512) * 4096 + (cz + oz + 512);
      let arr = creekGrid.get(k);
      if (!arr) creekGrid.set(k, (arr = []));
      arr.push(s);
    }
  });
})();
export interface CreekInfo { d: number; h: number; dx: number; dz: number; t: number }
const NO_CREEK: CreekInfo = { d: 1e9, h: 0, dx: 0, dz: 1, t: 0 };
/** r13-world: the nearest creek sample within ~16 m: distance to the centreline, water surface height, flow dir */
export function creekInfo(x: number, z: number): CreekInfo {
  const arr = creekGrid.get((Math.floor(x / 16) + 512) * 4096 + (Math.floor(z / 16) + 512));
  if (!arr) return NO_CREEK;
  let best = 1e18, bs: CreekSample | null = null;
  for (const s of arr) { const d = (s.x - x) ** 2 + (s.z - z) ** 2; if (d < best) { best = d; bs = s; } }
  if (!bs) return NO_CREEK;
  const ox = x - bs.x, oz = z - bs.z, along = ox * bs.dx + oz * bs.dz;
  return { d: Math.sqrt(Math.max(0, best - along * along * 0.999)), h: bs.h, dx: bs.dx, dz: bs.dz, t: bs.t + along };
}
/** the water features cut into the land after the pads: the pond, the river, the ravine, the creek's bed */
function carve(x: number, z: number, h: number): number {
  const pd = pondDepth(x, z);
  if (pd > 0) h = lerp(h, WORLD.waterY - 3.6, smoothstep(0, 1, pd));
  const dr = riverDist(x, z);
  if (dr < 20) h = lerp(WORLD.waterY - 2.6, h, smoothstep(5, 19, dr));
  const dv = ravineDist(x, z);
  if (dv < 14) h = Math.max(Math.min(h, WORLD.waterY + 0.8), h - 16 * (1 - smoothstep(2.5, 13, dv)));
  const c = creekInfo(x, z);
  if (c.d < 7) h = Math.min(h, lerp(c.h - 0.5, h, smoothstep(1.0, 6.5, c.d)));
  return h;
}
/** r13-world: the river and the ravine centrelines (x, z) for the water meshes and the maps */
export const RIVER: [number, number][] = BIGWORLD ? [] : catmull(RIVER_CTRL, 4);
export const RAVINE: [number, number][] = BIGWORLD ? [] : catmull(RAVINE_CTRL, 4);
/**
 * r13-world: how far past the play area's edge (x, z) is (m; negative inside): the river to the north, the ravine to
 * the east, the escarpment / the ridges elsewhere (and out the logging road). 1e9 inside in the big world.
 */
export function edgeDist(x: number, z: number): number {
  if (BIGWORLD) return -1e9;
  const r = Math.hypot(x, z), a = Math.atan2(z, x);
  const re = r * (1 + 0.06 * noise.n2(Math.cos(a) * 1.3 + 2, Math.sin(a) * 1.3));
  const dRad = re - (WORLD.playR + 6);
  const dRiver = riverZ(x) + 10 - z;
  const dRav = z > -230 && z < 340 ? x - (ravineX(z) - 8) : -1e9;
  return Math.max(dRad, dRiver, dRav);
}
/** r13-world: a point pulled inside the play area (margin m inside the edge) toward the cabin */
export function insidePlay(x: number, z: number, margin = 20): { x: number; z: number } {
  let px = x, pz = z;
  for (let i = 0; i < 40 && edgeDist(px, pz) > -margin; i++) { px *= 0.95; pz *= 0.95; }
  return { x: px, z: pz };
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
  if (!BIGWORLD) return; // r13-world: no reserve on the small map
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
  ...(BIGWORLD ? [ // r13-world: the store's lot and Doug's campsite are big-world places
    { x: SPOTS.store.x, z: SPOTS.store.z, r: 32, fall: 34 },
    { x: SPOTS.campsite.x, z: SPOTS.campsite.z, r: 9, fall: 8 },
  ] : []),
];
for (const p of PADS) p.h = Math.max(baseHeight(p.x, p.z), WORLD.waterY + 1.5);
// the cabin pad must match the cabin road's end height so the drive lines up
{
  const r = roadInfo(SPOTS.cabin.x - 16, SPOTS.cabin.z - 6);
  PADS[0].h = r.road >= 0 ? r.h : PADS[0].h;
}
if (BIGWORLD) {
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
if (BIGWORLD) { // r13-world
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
if (BIGWORLD) { // r13-world: the reserve's ground is a big-world place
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
// r13-world: the small map's level ground and clear places, and the places that hang off the roads, the pond and the creek
if (!BIGWORLD) {
  const S = SPOTS;
  const cr = ROADS.find((r) => r.id === 'cabin_road')!;
  // the landing: on the road where it passes LANDING, level with it; rot = the way up the road to the cabin
  let bi = 0, bd = 1e9;
  cr.pts.forEach((q, i) => { const d = Math.hypot(q.x - LANDING.x, q.z - LANDING.z); if (d < bd) { bd = d; bi = i; } });
  const lp = cr.pts[bi], la = cr.pts[Math.max(0, bi - 3)], lb = cr.pts[Math.min(cr.pts.length - 1, bi + 3)];
  const dl = Math.hypot(lb.x - la.x, lb.z - la.z) || 1, ux = (lb.x - la.x) / dl, uz = (lb.z - la.z) / dl;
  LANDING.x = lp.x; LANDING.z = lp.z; LANDING.rot = Math.atan2(ux, uz);
  PADS.push({ x: lp.x, z: lp.z, r: LANDING.r + 3, fall: 12, h: lp.h });
  // the log decks along its north side, the supply box on the south side by the road (its lid toward the road)
  let nx = -uz, nz = ux;
  if (nz > 0) { nx = -nx; nz = -nz; }
  Object.assign(S.logDeck, { x: lp.x + nx * 9 - ux * 2, z: lp.z + nz * 9 - uz * 2, rot: Math.atan2(ux, uz) });
  Object.assign(S.supplyBox, { x: lp.x - nx * 5.4 + ux * 4, z: lp.z - nz * 5.4 + uz * 4, rot: Math.atan2(nx, nz) });
  // the road's two ends: rot = the way it runs in toward the cabin
  const f0 = cr.pts[0], f1 = cr.pts[4], e0 = cr.pts[cr.pts.length - 1], e1 = cr.pts[cr.pts.length - 5];
  Object.assign(ROAD_FAR, { x: f0.x, z: f0.z, rot: Math.atan2(f1.x - f0.x, f1.z - f0.z) });
  S.roadEnd.rot = Math.atan2(e0.x - e1.x, e0.z - e1.z);
  // Camp Kettle: a level yard 15 m back from the pond's west shore, facing the water; a clear strip down to the
  // shore for its dock
  const land = (x: number, z: number) => carve(x, z, smallBase(x, z)) > WORLD.waterY + 0.05;
  const aK = Math.atan2(KETTLE.z - POND.z, KETTLE.x - POND.x);
  let rK = POND.r * 0.5;
  while (rK < POND.r * 2.5 && !land(POND.x + Math.cos(aK) * rK, POND.z + Math.sin(aK) * rK)) rK += 0.5;
  const sx = POND.x + Math.cos(aK) * rK, sz = POND.z + Math.sin(aK) * rK;
  Object.assign(KETTLE, { x: sx + Math.cos(aK) * 15, z: sz + Math.sin(aK) * 15 });
  KETTLE.rot = Math.atan2(POND.x - KETTLE.x, POND.z - KETTLE.z);
  PADS.push({ x: KETTLE.x, z: KETTLE.z, r: 13, fall: 9, h: Math.max(smallBase(KETTLE.x, KETTLE.z), WORLD.waterY + 1.7) });
  CLEARINGS.push({ x: KETTLE.x, z: KETTLE.z, r: KETTLE.r - 2 });
  for (let d = 4; d <= 16; d += 4) CLEARINGS.push({ x: KETTLE.x + Math.sin(KETTLE.rot) * d, z: KETTLE.z + Math.cos(KETTLE.rot) * d, r: 5 });
  Object.assign(S.campsite, { x: KETTLE.x + Math.sin(KETTLE.rot) * 6, z: KETTLE.z + Math.cos(KETTLE.rot) * 6 });
  // the creek bank nearest the cabin (3 m up the bank from the water)
  let bc = CREEK[0], bcd = 1e9;
  for (const c of CREEK) { const d = Math.hypot(c.x - S.cabin.x, c.z - S.cabin.z); if (d < bcd) { bcd = d; bc = c; } }
  const tc = Math.hypot(S.cabin.x - bc.x, S.cabin.z - bc.z) || 1;
  Object.assign(S.creek, { x: bc.x + ((S.cabin.x - bc.x) / tc) * 3, z: bc.z + ((S.cabin.z - bc.z) / tc) * 3 });
  // the story places: clear of trees (not levelled)
  S.blind.rot = Math.atan2(MEADOW.x - S.blind.x, MEADOW.z - S.blind.z);
  CLEARINGS.push({ x: MEADOW.x, z: MEADOW.z, r: MEADOW.r }, { x: S.blind.x, z: S.blind.z, r: 3 }, { x: CEDAR.x, z: CEDAR.z, r: 4.5 },
    { x: CAIRN.x, z: CAIRN.z, r: 6 }, { x: S.splitrock.x, z: S.splitrock.z, r: 4 }, { x: S.supplyBox.x, z: S.supplyBox.z, r: 3 });
  // the trapline's five sets: beside the path at even steps along it
  const tl = ROADS.find((r) => r.id === 'trapline')!;
  const cum = [0];
  for (let i = 1; i < tl.pts.length; i++) cum.push(cum[i - 1] + Math.hypot(tl.pts[i].x - tl.pts[i - 1].x, tl.pts[i].z - tl.pts[i - 1].z));
  const L = cum[cum.length - 1];
  [0.14, 0.32, 0.5, 0.68, 0.86].forEach((f, k) => {
    let i = 1;
    while (i < cum.length - 1 && cum[i] < f * L) i++;
    const a = tl.pts[i - 1], b = tl.pts[i], t = (f * L - cum[i - 1]) / ((cum[i] - cum[i - 1]) || 1);
    const dx = (b.x - a.x) / ((cum[i] - cum[i - 1]) || 1), dz = (b.z - a.z) / ((cum[i] - cum[i - 1]) || 1), side = k % 2 ? 1 : -1;
    const x = a.x + (b.x - a.x) * t - dz * 2.6 * side, z = a.z + (b.z - a.z) * t + dx * 2.6 * side;
    TRAP_SETS.push({ x, z, r: 1.5, rot: Math.atan2(a.x + (b.x - a.x) * t - x, a.z + (b.z - a.z) * t - z) });
    CLEARINGS.push({ x, z, r: 2 });
  });
}
/** r13-world: the open, trodden places of the map (terrain grass/dirt, ground cover): centre, inner and outer radius */
export const OPEN_SPOTS: { x: number; z: number; r0: number; r1: number }[] = BIGWORLD
  ? [{ x: SPOTS.cabin.x, z: SPOTS.cabin.z, r0: 10, r1: 30 }, { x: SPOTS.store.x, z: SPOTS.store.z, r0: 18, r1: 46 }, { x: SPOTS.campsite.x, z: SPOTS.campsite.z, r0: 6, r1: 16 }]
  : [{ x: SPOTS.cabin.x, z: SPOTS.cabin.z, r0: 10, r1: 30 }, { x: SPOTS.landing.x, z: SPOTS.landing.z, r0: 9, r1: 20 }, { x: SPOTS.kettle.x, z: SPOTS.kettle.z, r0: 8, r1: 20 }];

/** 1 inside Grosnez (no highway ditches), 0 outside */
function townK(x: number, z: number): number {
  if (!BIGWORLD) return 0; // r13-world
  return 1 - smoothstep(TOWN_PAD.r - 6, TOWN_PAD.r + 14, Math.hypot(x - TOWN_PAD.x, (z - TOWN_PAD.z) * 0.8));
}

// ---------------------------------------------------------------- public queries
export function heightAt(x: number, z: number): number {
  let h = baseHeight(x, z);
  for (const p of PADS) {
    const d = Math.hypot(x - p.x, z - p.z);
    if (d < p.r + p.fall) h = lerp(p.h!, h, smoothstep(p.r, p.r + p.fall, d));
  }
  if (!BIGWORLD) h = carve(x, z, h); // r13-world: the pond, the river, the ravine, the creek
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
  if (BIGWORLD) { // r13-world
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
  /** r13-world: 0..1 at the play area's edge and beyond (deadfall, thickets: the bush closes in) */
  edge: number;
}

export function biome(x: number, z: number): Biome {
  const h = heightAt(x, z);
  const [, ny] = normalAt(x, z, 2);
  const slope = 1 - ny;
  const nearLake = 1 - smoothstep(SPOTS.lake.r * 0.9, SPOTS.lake.r * 1.8, Math.hypot(x - SPOTS.lake.x, z - SPOTS.lake.z));
  const old = 1 - smoothstep(SPOTS.hollow.r * 0.5, SPOTS.hollow.r * 1.15, Math.hypot(x - SPOTS.hollow.x, z - SPOTS.hollow.z));
  const burn = 1 - smoothstep(SPOTS.burn.r * 0.6, SPOTS.burn.r * 1.1, Math.hypot(x - SPOTS.burn.x, z - SPOTS.burn.z) * (1 + 0.25 * noise.n2(x / 60, z / 60)));
  // r13-world: the small map sits lower (the basin floor ~4-12 m): its own wet and ridge scales, the meadow and the
  // creek's bottom wet, the bush thick at the edge
  const lowWet = BIGWORLD ? clamp((22 - h) / 18, 0, 1) : clamp((11 - h) / 9, 0, 1);
  const bog = BIGWORLD ? 0 : (1 - smoothstep(SPOTS.meadow.r * 0.8, SPOTS.meadow.r * 2, Math.hypot(x - SPOTS.meadow.x, z - SPOTS.meadow.z))) * 0.7 + (1 - smoothstep(4, 22, creekInfo(x, z).d)) * 0.35;
  const edge = BIGWORLD ? 0 : smoothstep(-30, 6, edgeDist(x, z));
  const wet = clamp(0.25 + 0.5 * lowWet + 0.6 * nearLake + 0.5 * old + bog + 0.25 * noise.n2(x / 90, z / 90), 0, 1);
  const ridge = BIGWORLD ? clamp((h - 22) / 14, 0, 1) : clamp((h - 16) / 16, 0, 1);
  const patch = noiseB.n2(x / 140, z / 140);
  return {
    spruce: 1.0 + 0.4 * patch,
    fir: 0.7 + 0.5 * wet - 0.3 * ridge,
    pine: 0.15 + 1.6 * ridge + 0.8 * slope + (burn > 0.2 ? 1.5 : 0),
    birch: 0.25 + 0.6 * clamp(noise.n2(x / 70 + 3, z / 70), 0, 1) + 0.5 * nearLake,
    cedar: 0.05 + 1.8 * wet * wet + 3.5 * old,
    density: clamp(0.78 + 0.22 * noise.fbm2(x / 110, z / 110, 2) - 0.25 * slope + 0.2 * old + (BIGWORLD ? 0 : 0.08 + 0.25 * edge), 0.25, 1),
    wet, burn, old, edge,
  };
}

/** a deterministic road point at distance t along a road (for spawning vehicles, signs, wheel tracks) */
export function roadPointAt(id: string, t: number): { x: number; z: number; h: number; dir: number } {
  const road = ROADS.find((r) => r.id === id) ?? ROADS.find((r) => r.id === 'cabin_road')!; // r13-world: no highway on the small map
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
  const road = ROADS.find((r) => r.id === id) ?? ROADS.find((r) => r.id === 'cabin_road')!; // r13-world
  let acc = 0;
  for (let i = 1; i < road.pts.length; i++) acc += Math.hypot(road.pts[i].x - road.pts[i - 1].x, road.pts[i].z - road.pts[i - 1].z);
  return acc;
}
