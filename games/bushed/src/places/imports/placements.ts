// r12-props: where the imported props go. Each cluster sits in a frame: a reserve site's own frame (the same origin
// and heading the site was built in, so "x 4, z -4.6" means "4 m right of the ranger station's centre, 4.6 m behind
// it": local +Z is the way the place faces) or a plain world spot. Coordinates are where the prop is meant to be;
// index.ts puts it down on whatever is really there and steps it clear of walls, doors, roads, trunks and the other
// props when it has to (window.__imports.audit() lists every move).
//
// Item: id (public/assets/models/imports/<id>.glb, registry.ts), x, z (m, cluster frame), ry (yaw: 0 = the prop's
// front looks along the frame's +Z), and:
//   rx / rz  tilt (a lean against a wall, a canoe turned over, a paddle laid down)
//   on       rests on that item of the same cluster (a canoe on the sawhorses, a lantern on the tool cart)
//   wall     slides back (its -Z) up to this far until it touches a wall, so a lean really leans on the wall
//   y        lifted this much above its support (wall-mounted things)
//   top      the support rays start this high above the frame (the dock over the lake)
//   wet      may stand in the shallows (a beached boat)    stay: put it exactly here (no stepping clear)
//   tilt     lies along a slope this steep (rad, default 0.21): a boat pulled up a bank
//   look     keeps facing this point (frame x, z) when it has to step aside (chairs round a fire)
import { SPOTS, heightAt, BIGWORLD } from '../../world/layout'; // r13-world: BIGWORLD
import type * as THREE from 'three';

export interface Item {
  id: string; x: number; z: number; ry?: number; rx?: number; rz?: number; y?: number; s?: number;
  on?: number; under?: number; wall?: number; top?: number; wet?: boolean; stay?: boolean; flat?: boolean; road?: boolean; fixed?: boolean; tilt?: number; look?: [number, number];
}
export interface Frame { x: number; y: number; z: number; rot: number }
export interface Cluster {
  name: string;
  /** the frame (null when its place is missing) */
  at: (g: any) => Frame | null; // eslint-disable-line @typescript-eslint/no-explicit-any
  /** rough radius (m): the cluster loads LOAD m from its edge */
  r?: number;
  /** support rays start this high above the frame's origin (decks over water) */
  top?: number;
  /** the site group whose meshes the props must not sink into (decks, stumps and fire rings drawn into its mesh) */
  ctx?: (g: any) => THREE.Object3D | null; // eslint-disable-line @typescript-eslint/no-explicit-any
  items: Item[];
}

const PI = Math.PI, P2 = Math.PI / 2;
const I = (id: string, x: number, z: number, ry = 0, o: Partial<Item> = {}): Item => ({ id, x, z, ry, ...o });
/** yaw that turns a prop at (x, z) to look at (tx, tz) */
const face = (x: number, z: number, tx: number, tz: number) => Math.atan2(tx - x, tz - z);

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Site = { name: string; o: { x: number; y: number; z: number }; rot: number; group: THREE.Object3D };
function reserveSite(name: string): Site | null {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const R = (window as any).__reserve;
  if (!R) return null;
  const all: Site[] = [...(R.sites ?? []), R.launch?.site, R.lookout?.site].filter(Boolean);
  return all.find((s) => s.name === name) ?? null;
}
const site = (name: string) => () => { const s = reserveSite(name); return s ? { x: s.o.x, y: s.o.y, z: s.o.z, rot: s.rot } : null; };
const siteGroup = (name: string) => () => reserveSite(name)?.group ?? null;
const spot = (x: number, z: number, rot = 0) => () => ({ x, y: heightAt(x, z), z, rot });

// ---------------------------------------------------------------------------------------------- the campground
// Every site (sites.ts): picnic table at (-1.2, 0.4), fire ring at (1.6, -1.2), stumps at (2.8, -0.2) and (0.6, -2.3),
// the number post at (0.8, 4.6) by the loop road; sites 1 and 7 have a tent at (-0.5, -2.2), site 4 a trailer.
const F = [1.6, -1.2] as const;
const chairs = (id = 'camp_chair'): Item[] => [
  I(id, 2.75, -2.35, face(2.75, -2.35, F[0], F[1]), { look: [F[0], F[1]] }),
  I(id, 0.45, -0.05, face(0.45, -0.05, F[0], F[1]), { look: [F[0], F[1]] }),
];
// the pedestal grill at the back left of the pad (the front right falls away to the loop road on most sites)
const grill = (x = -3.6, z = -2.0): Item => I('park_grill', x, z, P2);
const camp = (n: number, items: Item[]): Cluster => ({ name: `site${n}`, at: site(`site${n}`), ctx: siteGroup(`site${n}`), r: 6, items });

const campsites: Cluster[] = [
  // site 1's right half (its fire ring) is on the bank down to the lake: the chairs look out over it from the level
  // left half, the grill and the wood stand back there too
  camp(1, [I('camp_chair', -2.6, -0.9, P2 - 0.3), I('camp_chair', -2.5, -3.4, P2 + 0.25), grill(-4.5, -1.9), I('camp_oil_lantern', -1.5, 0.55), I('modified_thermos', -0.85, 0.25, 0.6), I('firewood_scan', -4.4, -4.3, 0.4)]),
  camp(2, [...chairs(), grill(), I('dome_tent', -0.9, -3.0, 0.25), I('old_lantern_green', -1.4, 0.5), I('foam_cooler', -2.8, -0.9, 0.4), I('plastic_jerrycan', -2.6, 1.7, 1.1)]),
  camp(3, [...chairs(), grill(3.3, -3.6), I('tent_green', -0.9, -3.0, -0.2), I('military_stove', -1.4, 0.45), I('skillet', -0.75, 0.3, 2.2), I('cooler_box', -2.9, -0.5, 0.3), I('sleeping_bag', -3.0, -1.7, P2 + 0.1)]),
  camp(4, [...chairs('plastic_monobloc_chair_01'), grill(), I('pastic_torch_6v', -1.3, 0.5, 0.8), I('plastic_crate_02', 0.3, 1.9, 0.2), I('hockey_stick', 2.9, 1.4, 0.7)]),
  camp(5, [...chairs(), grill(), I('hammock', -1.2, -3.3, P2), I('camp_oil_lantern', -1.5, 0.5), I('vintage_binocular', -0.85, 0.3, 0.4)]),
  camp(6, [...chairs(), grill(), I('dome_tent', -0.9, -3.0, -0.15), I('gas_camp_stove', -1.4, 0.45), I('plastic_thermos', -0.8, 0.3), I('cooler_blue', -2.8, -0.7, 0.5)]),
  camp(7, [...chairs(), grill(), I('plastic_container', -2.9, -0.6, 0.3), I('plastic_jerrycan', -2.7, 1.8, -0.4), I('foam_cooler', 3.3, -2.9, -0.6)]),
  camp(8, [...chairs('plastic_monobloc_chair_01'), grill(), I('tent_green', -0.9, -3.0, 0.3), I('cooler_box', -2.9, -0.6, -0.2), I('camp_oil_lantern', -1.4, 0.5), I('bicycle_red', 3.7, -4.1, 0.3, { rz: 0.13 })]),
];

// the comfort station (6 x 4 at the origin, two doors on its front), the honour-box woodpile behind it, the swings
const campground: Cluster = {
  name: 'campground', at: site('campground'), ctx: siteGroup('campground'), r: 10, items: [
    I('garbage_can', 3.6, 1.5, -P2), I('garbage_can', 3.6, 0.7, -P2 + 0.2),
    I('firewood_stack', 2.5, -3.9, PI), I('plastic_broom', 2.3, -2.4, PI, { wall: 1.5, rx: -0.2 }),
    I('picnic_table', 5.8, 5.0, 0.1), I('bench_scan', 2.3, -5.7, face(2.3, -5.7, -0.6, -7.0)),
  ],
};

// ---------------------------------------------------------------------------------------------- the lake
// The launch frame: origin where the ramp meets the water, +Z out over the lake. The dock runs x 3.2..5.2 from
// z -3 to 15 with a T across x 1.2..5.2 at z 15..17.5, its deck 0.6 m over the water. The banks either side of the
// ramp are steep (1 in 3); the gravel lot (r 8.5 round (6.2, -21.6), level) is up the road on the right.
const dock: Cluster = {
  name: 'dock', at: site('launch'), ctx: siteGroup('launch'), r: 12, top: 1.6, items: [
    I('tackle_box', 4.7, 5.6, 0.3, { road: true }), I('bait_bucket', 3.75, 6.2, 0, { road: true }), I('fishing_rod', 4.3, 9.5, 0.06, { road: true }),
    I('plastic_crate_02', 2.2, 16.4, 0.2), I('lifebuoy', 4.4, 16.6, 0.4, { rx: -P2 }),
  ],
};
// the boats: a canoe turned over on sawhorses and the rest laid up along the far side of the lot (off the road);
// the old rowboat pulled up the bank right of the dock, bow up the slope, its stern at the water
const shore: Cluster = {
  name: 'shore', at: site('launch'), ctx: siteGroup('launch'), r: 30, items: [
    I('sawhorse', 11.4, -18.6, P2), I('sawhorse', 11.4, -21.4, P2),
    I('canoe_green', 11.4, -20.0, 0.02, { on: 0, rz: PI }),
    I('canoe_red', 9.4, -20.2, -0.04, { rz: PI }), I('wooden_kayak', 12.2, -25.0, P2 + 0.15),
    I('boat_oar', 8.6, -19.6, 0.06, { rx: -P2 }), I('boat_oar', 13.0, -20.4, -0.05, { rx: -P2 }),
    I('bucket_rusty', 12.7, -17.4),
    I('old_rowboat', 10.0, -2.4, -2.5, { wet: true, tilt: 0.38 }),
  ],
};

// ---------------------------------------------------------------------------------------------- the park
// Ranger station: the building spans x -4..4, z -4..2, its door at (-1.3, 2) on the front porch; the bench, the radio,
// the bear bins and the pay phone are out front, so the work things go round the sides and the back.
const ranger: Cluster = {
  name: 'ranger', at: site('ranger'), ctx: siteGroup('ranger'), r: 9, items: [
    I('tool_cart', 1.4, -4.7, PI, { wall: 1.5 }),
    I('portable_searchlight', 1.0, -4.6, PI + 0.3, { on: 0 }), I('adjustable_wrench', 1.75, -4.75, 1.2, { on: 0 }), I('cross_pein_hammer', 1.95, -4.5, 2.6, { on: 0 }),
    I('metal_tool_chest', -1.3, -4.6, PI, { wall: 1.5 }), I('vintage_binocular', -1.25, -4.6, PI - 0.4, { on: 4 }),
    I('ladder_sectioned_01', 4.4, -1.2, P2, { wall: 2, rx: -0.24 }),
    I('metal_jerrycan_green', 4.45, -3.0, P2, { wall: 1.5 }), I('industrial_pastic_container', 4.5, 0.4, P2, { wall: 1.5 }),
    I('elk_skull', -5.2, -2.7, -1.2), I('moose_skull', -5.5, -0.5, -1.9), I('deer_antler', -6.3, -1.8, 0.7),
  ],
};
const gate: Cluster = {
  name: 'gate', at: site('gate'), ctx: siteGroup('gate'), r: 8, items: [
    I('plastic_monobloc_chair_01', 5.5, -3.2, -P2 - 0.3), I('garbage_can', 9.7, -0.7),
  ],
};

// ---------------------------------------------------------------------------------------------- the village
// Each home: the house spans x -3.6..3.6, z -4.75..1.75 with a porch to z 3.55, the door at (0.7, 1.9); the
// woodpile at (-4.8, -1.5), the picnic table at (4.2, -3.5); Hollis's boat on stands at (4.5, 1.5); Gagnon's tyre swing
// at (-5, 3.5). Front (+Z) looks at the highway.
const home = (key: string, items: Item[]): Cluster => ({ name: key, at: site(key), ctx: siteGroup(key), r: 9, items });
const homes: Cluster[] = [
  home('homeMarcel', [
    I('painted_wooden_chair_02', -2.3, 2.7, 0.15), I('painted_wooden_stool', -1.4, 3.0), I('milk_can', 2.95, 2.5),
    I('planter_pot_clay', -0.45, 4.2), I('planter_pot_clay', 1.9, 4.2, 1), I('planter_box_01', -2.4, 4.6),
    I('garden_gnome', 3.1, 5.6, -0.4), I('wheelbarrow_rusty', -5.7, 1.4, 0.5),
    I('shovel_old', -4.0, 0.4, -P2, { wall: 1.5, rx: -0.22 }), I('rake', -6.4, -0.5, 0.3),
    I('washtub', -1.8, -5.3, PI, { wall: 1.5 }), I('bucket_old', -0.5, -5.25, PI),
  ]),
  home('homeLucien', [
    I('lawn_mower', -5.3, 2.6, 0.6), I('garden_hose_wall_mounted_01', 3.9, -0.6, P2, { wall: 1.2, y: 0.45 }),
    I('compost_bags', 5.8, -1.6, -P2), I('dog_house', -5.9, -4.4, 0.9),
    I('adirondack_old', 2.0, 5.3, -0.2), I('adirondack_old', 3.5, 5.0, -0.55), I('kettle_grill', 5.1, 0.9),
    I('planter_pot_clay', -0.45, 4.1, 0.4),
  ]),
  home('homeHollis', [
    I('propane_pig', -6.4, -2.0), I('rain_barrel', -4.15, 1.2), I('oil_drum', -5.0, -5.6),
    I('plastic_crate_01', 2.4, -5.6, PI), I('plastic_crate_01', 2.4, -5.6, PI + 0.15, { on: 3 }),
    I('boat_oar', -1.6, -5.2, PI, { wall: 1.5, rx: -0.18 }), I('garbage_can', -4.4, 3.4), I('trashbag', -5.0, 4.1, 0.6),
  ]),
  home('homeGagnon', [
    I('plastic_monobloc_chair_01', 2.6, 2.8, 0.3), I('deer_antler', -2.6, 2.9, 1.1),
    I('hand_truck', 4.0, 0.3, P2, { wall: 1.5, rx: -0.12 }), I('metal_toolbox', 5.0, -1.3, 0.3), I('plastic_jerrycan', 4.6, -2.3, 2.0),
    I('rusted_wheel_rim_01', -5.6, -2.6, 0, { rx: P2 }), I('rusted_wheel_rim_01', -5.6, -2.6, 0.5, { rx: P2, on: 5 }),
    I('oil_drum_blue', -5.0, -4.9),
  ]),
];

// Esko's cabin on the north shore: the cabin spans x -2.3..2.3, z -2..2 (door at (-1.3, 2) on its front), his canoe
// on horses at (-3.5, 3), the fire at (0.5, 3.6), the drying rack and woodpile at (2, -3.3)
const esko: Cluster = {
  name: 'esko', at: site('esko'), ctx: siteGroup('esko'), r: 8, items: [
    I('sawhorse_log', 4.1, 0.6, 0.3), I('stump_axe', 3.7, 2.9, 0.8), I('firewood_pile', -1.0, -2.4, P2),
    I('wooden_ladder_02', -3.1, -0.8, -P2), I('bucket_rusty', -2.9, 1.0), I('skillet', 1.4, 4.5, 0.9),
    I('shovel_dirty', 2.7, -0.8, P2, { wall: 1.5, rx: -0.22 }),
  ],
};

// The Starlite motel: the block spans x -13.2..12.8, z -5.5..1.6, the room doors along its front (+Z), the office at
// the +X end with the vending machines beyond it, the pay phone at the -X end.
const motel: Cluster = {
  name: 'motel', at: site('motel'), ctx: siteGroup('motel'), r: 18, items: [
    I('exterior_aircon_unit', -5.0, -6.0, PI, { wall: 1.5 }), I('exterior_aircon_unit', 6.0, -6.0, PI, { wall: 1.5 }),
    I('garbage_can', -13.9, -2.2, -P2, { wall: 1.2 }), I('garbage_can', -13.9, -3.1, -P2, { wall: 1.2 }),
    I('trashbag', -14.7, -4.3, 0.4), I('trashbag', -15.4, -3.4, 1.9),
    I('outdoor_table_chair_set_01', 16.6, 3.0, -0.4),
    I('plastic_monobloc_chair_01', -9.7, 2.7, 0.1), I('plastic_monobloc_chair_01', 3.9, 2.7, -0.15),
    I('plastic_broom', 11.0, 1.9, 0, { wall: 1, rx: -0.2 }),
  ],
};

// The dump: fence ring R 18, the road in from +Z between the dumpsters at (+-2, 9), heaps at (-6, -4) and (-2, -11),
// the old car at (8, 4.5), the fridge at (-8, 5), tyres at (10..12, -3..-2).
const dump: Cluster = {
  name: 'dump', at: site('dump'), ctx: siteGroup('dump'), r: 18, items: [
    I('Television_01', -9.6, -1.2, 0.5), I('vintage_microwave', -4.2, 1.7, -0.6), I('electric_stove', -11.2, 2.2, 0.9),
    I('rusted_wheel_rim_01', 9.4, -0.4, 0, { rx: P2 }), I('rusted_wheel_rim_01', 8.3, -2.0, 1, { rx: P2 }),
    I('oil_drum', 12.2, 3.2), I('oil_drum_blue', 5.6, -9.6, 0.6, { rz: P2 }), I('washtub', -6.4, 7.6, 0.3),
    I('painted_wooden_sofa', -12.6, -5.2, 1.1),
    I('trashbag', -4.4, 10.4), I('trashbag', 8.0, 10.2, 1.2), I('trashbag', -5.0, 8.6, 2.5),
    I('concrete_road_barrier', -5.3, 14.5, P2), I('concrete_road_barrier', 7.6, 14.0, P2),
  ],
};

// ---------------------------------------------------------------------------------------------- Pruneau's, the cabin, Grosnez
// Pruneau's (store frame: front +Z toward the highway, the building x -4..4, z -8..8 with its porch; the drive passes
// at x -5): the stock yard behind it.
const S = SPOTS.store;
const store: Cluster = {
  name: 'storeyard', at: spot(S.x, S.z, S.rot ?? 0), r: 12, items: [
    I('pallet', 1.6, -10.6, 0.1), I('pallet', 1.6, -10.6, 0.16, { on: 0 }), I('cement_bag', 1.4, -10.7, 0.1, { on: 1 }), I('cement_bag', 1.8, -10.4, -0.2, { on: 2 }),
    I('pallet_mossy', 4.3, -10.9, -0.3), I('tarp_pallets', 6.8, -10.5, 0.2), I('plank_stack', 3.6, -13.8, P2 + 0.1),
    I('milk_can', 0.4, -9.6), I('apple_crate', 7.9, -12.9, 0.3), I('apple_crate', 7.9, -12.9, 0.4, { on: 8 }), I('fruit_crate', 8.6, -14.2, -0.2),
    I('hand_truck', -1.4, -8.4, PI, { wall: 1.6, rx: -0.12 }),
  ],
};
const cabin: Cluster = {
  name: 'cabinyard', at: spot(SPOTS.cabin.x, SPOTS.cabin.z, 0), r: 18, items: [
    I('log_pile', -1.0, 16.5, 0.5), I('log_pile_b', 15.5, 4.0, 1.0), I('plastic_jerrycan', -9.4, -5.3, 0.4),
  ],
};
// Grosnez: the back lots of the east-side row (its back walls at x ~ -643.8, z -643..-631) and the west row (x ~ -686.2)
const townE: Cluster = {
  name: 'townE', at: spot(-638, -640, 0), r: 10, items: [
    I('power_box_01', -5.2, 4.0, P2, { wall: 2, y: 0.9 }), I('garbage_can', -5.2, -0.5, P2, { wall: 2 }), I('garbage_can', -5.2, -1.4, P2, { wall: 2 }),
    I('trashbag', -4.4, 0.5, 0.7), I('pallet', 0.6, -3.5, 0.2), I('plastic_crate_01', 0.3, -3.7, 0.1, { on: 4 }), I('plastic_crate_01', 0.9, -3.3, 0.5, { on: 4 }),
    I('hand_truck', -5.2, 2.0, P2, { wall: 2, rx: -0.12 }),
  ],
};
const townW: Cluster = {
  name: 'townW', at: spot(-693, -640, 0), r: 8, items: [
    I('plastic_container', 5.8, -1.5, -P2, { wall: 2 }), I('garbage_can', 5.8, 3.5, -P2, { wall: 2 }), I('pallet_mossy', 4.4, 0.8, 1.3),
  ],
};

// r13-world: the small map (?bigworld=1 for the old one): only the props that belong to a cabin in the bush. The
// town, store, campground, park, village, motel and dump clusters stay for the big map.
// The log landing (landing frame: +Z looks back up the road to the cabin, the road runs through x 0; the story's
// supply box is at about (-5, 4) and the log bunks at (9, -2), so this is the far, road-end side: an old skidder's
// leavings)
const landing: Cluster = {
  name: 'landing', at: () => { const L = SPOTS.landing; return { x: L.x, y: heightAt(L.x, L.z), z: L.z, rot: L.rot ?? 0 }; }, r: 10, items: [
    I('oil_drum', -6.2, -5.6, 0.3), I('oil_drum_blue', -7.6, -7.4, 1.1, { rz: P2 }), I('rusted_wheel_rim_01', -4.6, -8.6, 0.2, { rx: P2 }),
    I('metal_jerrycan_green', -5.4, -4.6, 2.2), I('pallet_mossy', 6.6, -8.8, 0.4),
  ],
};
// the creek where the water's fetched (the creek spot: 3 m up the bank nearest the cabin)
const creek: Cluster = {
  name: 'creekbank', at: () => { const C = SPOTS.creek; return { x: C.x, y: heightAt(C.x, C.z), z: C.z, rot: Math.atan2(-C.x, -C.z) }; }, r: 4, items: [
    I('bucket_rusty', 0.6, -0.4, 0.4), I('washtub', -1.1, 0.5, 0.2),
  ],
};
// the old pond-shore rowboat: pulled up the bank on the pond's south side (away from Camp Kettle's dock), bow up
const pondShore: Cluster = {
  name: 'pondshore', r: 6, at: () => {
    const P = SPOTS.pond, a = Math.atan2(-0.35, -1); // round the pond from Camp Kettle (west) toward the south
    const dx = Math.sin(a), dz = Math.cos(a);
    let r = P.r * 0.6;
    while (r < P.r * 1.6 && heightAt(P.x + dx * r, P.z + dz * r) < 2.15) r += 0.5;
    const x = P.x + dx * r, z = P.z + dz * r;
    return { x, y: heightAt(x, z), z, rot: a + Math.PI }; // +Z looks out over the water
  }, items: [
    I('old_rowboat', 0, -1.6, Math.PI, { wet: true, tilt: 0.38 }), I('boat_oar', 1.4, -3.2, 0.3, { rx: -P2 }),
  ],
};
// the cairn on the burn knoll: old bones left at it (whose, nobody says)
const cairnBones: Cluster = {
  name: 'cairn', at: () => { const C = SPOTS.cairn; return { x: C.x, y: heightAt(C.x, C.z), z: C.z, rot: 0 }; }, r: 4, items: [
    I('elk_skull', 1.3, 0.8, 2.4), I('moose_skull', -1.2, -1.1, -0.6), I('deer_antler', 0.4, -1.5, 1.0),
  ],
};
// the hunting stand over the meadow (its ladder at the frame's +Z 1.6): a bait bucket and an old antler shed
const blindGear: Cluster = {
  name: 'blind', at: () => { const B = SPOTS.blind; return { x: B.x, y: heightAt(B.x, B.z), z: B.z, rot: B.rot ?? 0 }; }, r: 5, items: [
    I('bucket_old', 1.6, 2.4, 0.5), I('deer_antler', -1.8, 3.6, 2.2),
  ],
};
const cabinSmall: Cluster = {
  ...cabin, items: [...cabin.items, I('wheelbarrow_rusty', 5.8, 14.2, 2.6), I('sawhorse_log', 17.2, 13.4, 0.9), I('rain_barrel', -6.6, 3.6)],
};

export const CLUSTERS: Cluster[] = BIGWORLD
  ? [...campsites, campground, dock, shore, ranger, gate, ...homes, esko, motel, dump, store, cabin, townE, townW]
  : [cabinSmall, landing, creek, pondShore, cairnBones, blindGear];
