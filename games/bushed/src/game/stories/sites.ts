// Where the story happens. Ray's trapline runs north from the lake trail, five sets curling round to the
// abandoned Kettle camp on the north shore; his dock is below the camp. Everything is placed on dry ground
// against the layout (src/world/layout.ts), never in the lake.
import * as THREE from 'three';
import * as LAYOUT from '../../world/layout';
import { SPOTS, WORLD, heightAt, normalAt, type Spot } from '../../world/layout';

// r13-arc: the small world (owner, round 13: no town). The camp, its pond, the split rock and the five sets come from
// WORLD's SPOTS (kettle, pond, splitrock, TRAP_SETS) when they're there, read here and never copied; the old places
// are only the fallback for a layout without them.
const SP = SPOTS as unknown as Record<string, Spot | undefined>;
/** the water below the camp (the pond in the small world, the lake in the big one) */
export const LAKE: Spot = SP.pond ?? SPOTS.lake;
type XZ = { x: number; z: number } | [number, number] | THREE.Vector3;
const xz = (p: XZ): [number, number] => (Array.isArray(p) ? [p[0], p[1]] : [p.x, p.z]);
const TRAP_SETS = (LAYOUT as unknown as { TRAP_SETS?: XZ[] }).TRAP_SETS;

const dry = (x: number, z: number) => heightAt(x, z) > WORLD.waterY + 0.6;

/** the nearest dry, gentle ground to (x, z) (spiral search) */
export function dryNear(x: number, z: number, maxR = 24): THREE.Vector3 {
  for (let r = 0; r <= maxR; r += 1.5) {
    const n = Math.max(1, Math.round(r * 2));
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      const px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r;
      if (dry(px, pz) && normalAt(px, pz, 1.5)[1] > 0.93) return new THREE.Vector3(px, heightAt(px, pz), pz);
    }
  }
  return new THREE.Vector3(x, heightAt(x, z), z);
}

/** the old camp: centre, and the yaw that turns the camp's +Z to face the lake */
export const CAMP = (() => {
  const k = SP.kettle; // r13-arc
  const c = k ? dryNear(k.x, k.z, 12) : dryNear(118, -126, 20);
  const yaw = Math.atan2(LAKE.x - c.x, LAKE.z - c.z);
  return { pos: c, yaw };
})();

/** camp-local (x right, z toward the lake) to world (x, z) */
export function campXZ(lx: number, lz: number): [number, number] {
  const c = Math.cos(CAMP.yaw), s = Math.sin(CAMP.yaw);
  return [CAMP.pos.x + lx * c + lz * s, CAMP.pos.z - lx * s + lz * c];
}

/** where the trapline starts (the split rock just north of the lake trail) and its five sets */
export const TRAP_HEAD = SP.splitrock ? dryNear(SP.splitrock.x, SP.splitrock.z, 6) : dryNear(56, -34, 10); // r13-arc
export const SETS = TRAP_SETS && TRAP_SETS.length >= 5
  ? TRAP_SETS.slice(0, 5).map((p) => { const [x, z] = xz(p); return dryNear(x, z, 4); }) // r13-arc: WORLD's trapline
  : [[48, -60], [46, -90], [62, -116], [82, -138], [100, -142]].map(([x, z]) => dryNear(x, z, 10));

/** the water's edge below the camp: walk from the camp toward the lake until the ground goes under */
export const SHORE = (() => {
  const [sx, sz] = campXZ(0, 0);
  const dx = LAKE.x - sx, dz = LAKE.z - sz, L = Math.hypot(dx, dz); // r13-arc: the pond
  let last = new THREE.Vector3(sx, heightAt(sx, sz), sz);
  for (let d = 0; d < L; d += 0.5) {
    const x = sx + (dx / L) * d, z = sz + (dz / L) * d;
    if (heightAt(x, z) < WORLD.waterY + 0.15) return { edge: last, dir: Math.atan2(dx, dz) };
    last = new THREE.Vector3(x, heightAt(x, z), z);
  }
  return { edge: last, dir: Math.atan2(dx, dz) };
})();

/** a lookout on the west shore where the ranger watches the lake by day */
export const LOOKOUT = dryNear(112, -58, 14);
/** a stump seat on the shore by the campground, where old Hollis watches the lake by day */
export const HOLLIS_SEAT = (() => {
  const cs = SPOTS.campsite, dx = SPOTS.lake.x - cs.x, dz = SPOTS.lake.z - cs.z, L = Math.hypot(dx, dz);
  return dryNear(cs.x + (dx / L) * 13, cs.z + (dz / L) * 13, 8);
})();
/** the woodshed's cache, by the chopping block */
export const WOODYARD = new THREE.Vector3(SPOTS.woodyard.x, 0, SPOTS.woodyard.z);
