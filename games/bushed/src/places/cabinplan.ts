// Cabin plan (round 7): the dimensions of the Blender-built cabin (tools/blender/cabin/plan.py is the source of
// truth; keep the two in sync). Cabin-local frame: metres, +Z = the front (door) wall, origin = centre of the
// footprint at grade. The stash crate (src/ui/inventory/hotbar.ts) stands against the back wall from W/D/R/FLOOR.
export const CABIN = {
  W: 5.4,          // side-wall log centrelines at x = +-W/2
  D: 6.6,          // front/back-wall log centrelines at z = +-D/2
  R: 0.17,         // mean log radius
  S: 0.29,         // course spacing (per wall)
  OH: 0.45,        // log ends overhang the corner centrelines
  FLOOR: 0.56,     // top of the floorboards above grade
  Y0: 0.36,        // first side-wall course centre (the sills)
  NC: 10,          // side-wall courses (the top one is the plate)
  PORCH: 2.2,      // porch depth in front of the front wall centreline
  K: 0.75,         // roof slope (rise / run)
  XE: 3.32,        // eave edge (horizontal distance from the ridge line)
};
const { W, D, R, S, FLOOR, Y0, NC, K, PORCH } = CABIN;
export const EAVE = Y0 + (NC - 1) * S + R;            // top of the side plates
export const deckY = (x: number) => EAVE + K * (W / 2 - Math.abs(x)); // underside of the roof boards
export const RIDGE = deckY(0);
export const ROOF_T = 0.026;                           // roof boards
export const ZB = -D / 2 - 0.62, ZF = D / 2 + PORCH + 0.4; // roof extent along z
export const ySide = (k: number) => Y0 + k * S;        // side walls (x = +-W/2)
export const yEnd = (k: number) => Y0 + S / 2 + k * S;  // front/back walls (z = +-D/2)
export const IN = { x0: -W / 2 + R, x1: W / 2 - R, z0: -D / 2 + R, z1: D / 2 - R };

/** openings: wall, centre along the wall (x on the front/back walls, z on the side walls), width, cut courses */
export interface Opening { wall: 'front' | 'back' | 'left' | 'right'; c: number; w: number; k0: number; k1: number; kind: 'door' | 'window' }
export const OPENINGS: Opening[] = [
  { wall: 'front', c: -1.05, w: 0.94, k0: 0, k1: 7, kind: 'door' },
  { wall: 'front', c: 1.3, w: 1.0, k0: 4, k1: 6, kind: 'window' },
  { wall: 'left', c: -0.3, w: 1.0, k0: 4, k1: 6, kind: 'window' },
  { wall: 'right', c: 1.55, w: 0.86, k0: 4, k1: 6, kind: 'window' },
];
export function openingY(o: Opening): [number, number] {
  const yc = o.wall === 'front' || o.wall === 'back' ? yEnd : ySide;
  const y0 = o.kind === 'door' ? FLOOR : yc(o.k0) - S / 2;
  return [y0, yc(o.k1) + S / 2];
}

export const CABIN_GEOM = { EAVE, RIDGE, deckY, IN, ySide, yEnd, OPENINGS, openingY, ZB, ZF };
