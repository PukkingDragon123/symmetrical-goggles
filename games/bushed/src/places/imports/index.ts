// r12-props: the imported realistic props. ~100 real-world models (Poly Haven CC0, Sketchfab CC-BY; credits in
// CREDITS.md) prepared offline by tools/blender/imports (real size, decimated to <= 2.4k triangles with a coarser
// `<id>_lod1` mesh on the heavy ones, origin at the bottom centre, textures capped by size) in
// public/assets/models/imports. placements.ts lays them out in clusters around the places they belong to; this file
// loads a cluster only when the camera comes within LOAD m, puts each prop on whatever it really stands on (the
// porch deck, the dock, a table top, the terrain, tilted to its slope), steps it clear of walls, trunks, rocks, roads,
// doors and the other props, and then:
//   * heavy or big things (canoes, picnic tables, tents, log piles) get a fixed convex-hull collider;
//   * everything a person could move becomes a Rapier body with its real mass (makePhysical: pick up, carry, throw,
//     knock over), settled and asleep, once the camera is within PHYS m and the terrain's physics patch is there.
// window.__imports.audit() lists every prop that sits in a collider, floats, blocks a door or was moved / dropped.
//
//   later.add('imports', () => installImports(game));
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { physics, RAPIER, GROUP, groups } from '../../physics/physics';
import { WORLD, heightAt, normalAt, roadInfo } from '../../world/layout';
import { crunchMaterial } from '../../gfx/crunch';
import { PROPS, type PropDef } from './registry';
import { CLUSTERS, type Cluster, type Item, type Frame } from './placements';

type G = any; // eslint-disable-line @typescript-eslint/no-explicit-any

const LOAD = 150; // a cluster loads (and its fixed colliders appear) inside this
const FAR = 170; // and is drawn inside this
const PHYS = 48; // its loose props become physical inside this
const PHYS_OFF = 56; // ... and stop being bodies past this (before the ground's physics patch under them goes)
const THIN = 0.06; // thinner than this (m), a loose prop collides as its bounding box, not its hull
const SMALL_FAR = 70; // hand-sized loose props are hidden past this (the screen-size cull does the rest)

// ---------------------------------------------------------------------------------------------- models
interface Model { root: THREE.Object3D; hull: number[]; size: THREE.Vector3; lod: boolean }
const loader = new GLTFLoader();
const cache = new Map<string, Promise<Model | null>>();

function fixMat(mat: THREE.Material): THREE.Material {
  const s = mat as THREE.MeshStandardMaterial;
  if (!s.isMeshStandardMaterial || s.userData.r12props) return mat;
  s.userData.r12props = true;
  // outdoors under the sky probe: nothing here is polished (scans read plastic-shiny without a floor)
  if (!s.roughnessMap) s.roughness = Math.max(0.5, s.roughness);
  if (s.aoMap) s.aoMapIntensity = 0.9;
  if (s.transparent && s.opacity > 0.98 && s.map) { s.transparent = false; s.alphaTest = 0.5; } // cut-outs (nets, straps)
  crunchMaterial(s);
  return s;
}

function prep(root: THREE.Object3D, id: string): Model {
  const l0 = root.getObjectByName(id) ?? root;
  const l1 = root.getObjectByName(id + '_lod1');
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    m.material = Array.isArray(m.material) ? m.material.map(fixMat) : fixMat(m.material);
    m.receiveShadow = true;
  });
  root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(l0);
  const size = box.getSize(new THREE.Vector3());
  // the hull: the coarse mesh's vertices (thinned), in the model frame
  const pts: number[] = [];
  const v = new THREE.Vector3();
  (l1 ?? l0).traverse((c) => {
    const m = c as THREE.Mesh;
    if (!m.isMesh) return;
    const p = m.geometry.attributes.position as THREE.BufferAttribute;
    const step = Math.max(1, Math.floor(p.count / 180));
    for (let i = 0; i < p.count; i += step) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); pts.push(v.x, v.y, v.z); }
  });
  let out: THREE.Object3D;
  if (l1 && l0 !== root) {
    const lod = new THREE.LOD();
    const longest = Math.max(size.x, size.y, size.z);
    l0.removeFromParent(); l1.removeFromParent();
    lod.addLevel(l0, 0);
    lod.addLevel(l1, THREE.MathUtils.clamp(longest * 9, 14, 40));
    out = lod;
  } else out = root;
  const cast = Math.max(size.x, size.y, size.z) > 0.35;
  out.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.castShadow = cast; });
  out.name = id;
  return { root: out, hull: pts, size, lod: !!l1 };
}

function model(id: string): Promise<Model | null> {
  let p = cache.get(id);
  if (!p) {
    p = loader.loadAsync(`assets/models/imports/${id}.glb`).then((g) => prep(g.scene, id))
      .catch((e) => { console.warn('[imports] no model', id, e); return null; });
    cache.set(id, p);
  }
  return p;
}

function instance(m: Model): THREE.Object3D {
  const c = m.root.clone(true);
  if ((c as THREE.LOD).isLOD) (c as THREE.LOD).autoUpdate = true;
  return c;
}

// ---------------------------------------------------------------------------------------------- placing
interface Placed {
  item: Item; def: PropDef; cluster: string; obj: THREE.Object3D; m: Model;
  /** footprint (world): centre, half sizes, yaw; vertical span */
  cx: number; cz: number; hx: number; hz: number; yaw: number; y0: number; y1: number;
  fixed: boolean; phys: boolean; body?: RAPIER.RigidBody; moved: number; note: string;
  /** its body is parked (you went too far off for the ground under it to stay in the physics world) */
  away?: boolean;
  /** where its body last lay asleep */
  restP?: THREE.Vector3; restQ?: THREE.Quaternion;
}
interface Live { c: Cluster; f: Frame; group: THREE.Group; items: Placed[]; state: 'idle' | 'loading' | 'ready'; phys: boolean }

const mine = new Set<number>(); // collider handles of our fixed props
const DOWN = new THREE.Vector3(0, -1, 0);
const _o = new THREE.Vector3();

/** colliders a prop may stand on: buildings' boxes and hulls, the terrain; not trunks, rocks or our own props */
const standable = (c: RAPIER.Collider) => {
  if (mine.has(c.handle)) return false;
  const t = c.shapeType();
  return t === RAPIER.ShapeType.Cuboid || t === RAPIER.ShapeType.ConvexPolyhedron || t === RAPIER.ShapeType.HeightField || t === RAPIER.ShapeType.TriMesh || t === RAPIER.ShapeType.RoundCuboid;
};

/** the surface under a point: the highest standable hit below `top`, else the terrain; NaN when the ray starts
 *  inside something (a wall) */
function surfaceAt(x: number, z: number, top: number): number {
  const t = heightAt(x, z);
  if (!physics.ready) return t;
  _o.set(x, top, z);
  const hit = physics.ray(_o, DOWN, top - t + 1.5, GROUP.STATIC | GROUP.GROUND, undefined, standable);
  if (!hit) return t;
  if (hit.toi < 0.02) return NaN;
  return Math.max(t, hit.point.y);
}

function obbOverlap(a: { cx: number; cz: number; hx: number; hz: number; yaw: number }, b: { cx: number; cz: number; hx: number; hz: number; yaw: number }): boolean {
  const axes = [a.yaw, a.yaw + Math.PI / 2, b.yaw, b.yaw + Math.PI / 2];
  const dx = b.cx - a.cx, dz = b.cz - a.cz;
  for (const ang of axes) {
    const ux = Math.sin(ang), uz = Math.cos(ang);
    // the axis at the box's own yaw is its local Z (half size hz); a quarter turn on is its local X (hx)
    const ra = a.hx * Math.abs(Math.sin(ang - a.yaw)) + a.hz * Math.abs(Math.cos(ang - a.yaw));
    const rb = b.hx * Math.abs(Math.sin(ang - b.yaw)) + b.hz * Math.abs(Math.cos(ang - b.yaw));
    if (Math.abs(dx * ux + dz * uz) > ra + rb) return false;
  }
  return true;
}

function circleHitsObb(px: number, pz: number, r: number, o: { cx: number; cz: number; hx: number; hz: number; yaw: number }): boolean {
  const dx = px - o.cx, dz = pz - o.cz, c = Math.cos(o.yaw), s = Math.sin(o.yaw);
  const lx = dx * c - dz * s, lz = dx * s + dz * c; // into the box frame (local x = (cos, -sin), local z = (sin, cos))
  const qx = Math.max(Math.abs(lx) - o.hx, 0), qz = Math.max(Math.abs(lz) - o.hz, 0);
  return qx * qx + qz * qz < r * r;
}

const _q = new THREE.Quaternion();
/** does a box (world centre, half sizes, yaw) overlap a static collider that is not ours (walls, posts, trunks)? */
function hitsStatic(cx: number, cy: number, cz: number, hx: number, hy: number, hz: number, yaw: number, skipCuboidFloors = true): string {
  if (!physics.ready) return '';
  _q.setFromAxisAngle(THREE.Object3D.DEFAULT_UP, yaw);
  let what = '';
  physics.world.intersectionsWithShape({ x: cx, y: cy, z: cz }, { x: _q.x, y: _q.y, z: _q.z, w: _q.w }, new RAPIER.Cuboid(Math.max(0.02, hx), Math.max(0.02, hy), Math.max(0.02, hz)), (c) => {
    if (mine.has(c.handle)) return true;
    const t = c.shapeType();
    if (t === RAPIER.ShapeType.HeightField) return true;
    if (skipCuboidFloors && t === RAPIER.ShapeType.Cuboid) {
      // a deck or floor slab under the prop is its support, not an obstacle
      const tr = c.translation(), he = (c.shape as RAPIER.Cuboid).halfExtents;
      if (tr.y + he.y < cy - hy + 0.06) return true;
    }
    const o = physics.owner.get(c.handle);
    what = typeof o === 'string' ? o : RAPIER.ShapeType[t] ?? String(t);
    return false;
  }, undefined, groups(0xffff, GROUP.STATIC));
  return what;
}

interface Pose { x: number; z: number; yaw: number; y: number; tilt: THREE.Quaternion | null; spread: number; lift?: number }

/** where a footprint rests: on a deck/floor (flat), else on the terrain (tilted to the slope up to ~12 degrees) */
function rest(x: number, z: number, yaw: number, hx: number, hz: number, top: number | undefined, flat: boolean, wet = false, maxTilt = 0.21): Pose | null {
  const c = Math.cos(yaw), s = Math.sin(yaw);
  const pts: [number, number][] = [[0, 0], [-0.8, -0.8], [0.8, -0.8], [-0.8, 0.8], [0.8, 0.8]];
  let hi = -1e9, lo = 1e9, onStatic = false;
  const hs: number[] = [];
  for (const [u, w] of pts) {
    const px = x + u * hx * c + w * hz * s, pz = z - u * hx * s + w * hz * c;
    const t = heightAt(px, pz);
    const y = surfaceAt(px, pz, top ?? t + 1.4);
    if (Number.isNaN(y)) return null; // a sample starts inside a wall
    if (y > t + 0.04) onStatic = true;
    hs.push(y);
    hi = Math.max(hi, y); lo = Math.min(lo, y);
  }
  if (onStatic || flat) return { x, z, yaw, y: hi, tilt: null, spread: hi - lo };
  if (!wet && hs[0] < WORLD.waterY + 0.06) return null; // not in the lake
  // on the ground: lie along the local slope (the centre on the terrain, no corner buried by more than ~3 cm)
  const n = normalAt(x, z, Math.max(0.4, Math.min(hx, hz)));
  const up = new THREE.Vector3(n[0], n[1], n[2]);
  if (up.angleTo(THREE.Object3D.DEFAULT_UP) > maxTilt) up.lerp(THREE.Object3D.DEFAULT_UP, 1 - maxTilt / up.angleTo(THREE.Object3D.DEFAULT_UP)).normalize();
  const tilt = new THREE.Quaternion().setFromUnitVectors(THREE.Object3D.DEFAULT_UP, up);
  const hc = hs[0];
  let lift = 0;
  for (let i = 1; i < pts.length; i++) {
    const [u, w] = pts[i];
    const dx = u * hx * c + w * hz * s, dz = -u * hx * s + w * hz * c;
    const pred = hc - (up.x * dx + up.z * dz) / up.y;
    lift = Math.max(lift, hs[i] - pred - 0.03);
  }
  return { x, z, yaw, y: hc + lift, tilt, spread: hi - lo, lift };
}

/** what the eye sees under a footprint (the site's own meshes: decks without colliders, stumps and fire rings drawn
 *  into the merged mesh): the visual surface, or Infinity when something stands up inside the prop's volume */
const _rc = new THREE.Raycaster();
function visualRest(ctx: THREE.Object3D | null, x: number, z: number, yaw: number, hx: number, hz: number, y0: number, y1: number): number {
  if (!ctx) return y0;
  const c = Math.cos(yaw), s = Math.sin(yaw);
  let top = y0;
  for (const [u, w] of [[0, 0], [-0.6, -0.6], [0.6, -0.6], [-0.6, 0.6], [0.6, 0.6]]) {
    const px = x + u * hx * c + w * hz * s, pz = z - u * hx * s + w * hz * c;
    _rc.set(_o.set(px, y1 + 0.02, pz), DOWN);
    _rc.far = y1 - y0 + 0.5;
    const hit = _rc.intersectObject(ctx, true).find((h) => (h.object as THREE.Mesh).isMesh && h.object.visible !== false && !/decal|glass|lamp/i.test(h.object.name));
    if (!hit) continue;
    if (hit.point.y > y0 + 0.14) return Infinity;
    top = Math.max(top, hit.point.y);
  }
  return top;
}

/** slide a prop back along its -Z until its back touches the wall behind it (within `reach` m); the lean (rx) puts
 *  its top against the wall. Returns the new spot or null when there is no wall. */
function toWall(x: number, z: number, yaw: number, y: number, h: number, back: number, reach: number): [number, number] | null {
  if (!physics.ready) return null;
  const dx = -Math.sin(yaw), dz = -Math.cos(yaw);
  for (const k of [0.85, 0.55, 0.3]) {
    _o.set(x, y + h * k, z);
    const hit = physics.ray(_o, new THREE.Vector3(dx, 0, dz), reach + back, GROUP.STATIC, undefined, (c) => !mine.has(c.handle) && (c.shapeType() === RAPIER.ShapeType.Cuboid || c.shapeType() === RAPIER.ShapeType.ConvexPolyhedron));
    if (hit && hit.toi > 0.01) { const m = hit.toi - back - 0.03; return [x + dx * m, z + dz * m]; }
  }
  return null;
}

/** the doors in the scene (reserve doors, the cabin's, the store's, the town's): keep their swing and step clear */
let doors: { x: number; z: number }[] | null = null;
function doorSpots(g: G): { x: number; z: number }[] {
  if (doors) return doors;
  doors = [];
  const v = new THREE.Vector3();
  g.scene.traverse((o: THREE.Object3D) => {
    if (!/door/i.test(o.name) || /indoor|outdoor/i.test(o.name)) return;
    o.getWorldPosition(v);
    if (!doors!.some((d) => Math.hypot(d.x - v.x, d.z - v.z) < 0.6)) doors!.push({ x: v.x, z: v.z });
  });
  return doors;
}

const ROAD_PAD = 0.5;

async function build(g: G, L: Live): Promise<void> {
  L.state = 'loading';
  const { c, f } = L;
  const ids = [...new Set(c.items.map((i) => i.id))];
  const models = new Map<string, Model | null>();
  await Promise.all(ids.map(async (id) => { models.set(id, await model(id)); }));
  const cos = Math.cos(f.rot), sin = Math.sin(f.rot);
  const ray = new THREE.Raycaster();
  const ctx: THREE.Object3D | null = c.ctx?.(g) ?? null;
  ctx?.updateMatrixWorld(true);
  for (const it of c.items) {
    const m = models.get(it.id);
    const def = PROPS[it.id];
    if (!m || !def) { console.warn('[imports] missing', it.id); continue; }
    const obj = instance(m);
    const yaw0 = f.rot + (it.ry ?? 0);
    const x0 = f.x + it.x * cos + it.z * sin, z0 = f.z - it.x * sin + it.z * cos;
    const sx = m.size.x * (it.s ?? 1), sy = m.size.y * (it.s ?? 1), sz = m.size.z * (it.s ?? 1);
    // a lean (against a wall) or a lie (on its side) changes the footprint: take it from the rotated box
    const rq = new THREE.Quaternion().setFromEuler(new THREE.Euler(it.rx ?? 0, 0, it.rz ?? 0, 'YXZ'));
    const ob = new THREE.Box3(new THREE.Vector3(-sx / 2, 0, -sz / 2), new THREE.Vector3(sx / 2, sy, sz / 2)).applyMatrix4(new THREE.Matrix4().makeRotationFromQuaternion(rq));
    let hx = (ob.max.x - ob.min.x) / 2, hz = (ob.max.z - ob.min.z) / 2;
    const hy = (ob.max.y - ob.min.y) / 2, ybase = -ob.min.y;
    const offx = (ob.max.x + ob.min.x) / 2, offz = (ob.max.z + ob.min.z) / 2; // box centre vs origin (a lean shifts it)
    hx = Math.max(0.03, hx); hz = Math.max(0.03, hz);
    const fixed = it.fixed ?? def.fixed ?? false;
    let note = '', moved = 0;
    let pose: Pose | null = null;
    let parent: Placed | undefined;
    if (it.on !== undefined) {
      // on another prop: its top under our centre (a table top, a sawhorse pair, a crate)
      parent = L.items.find((p) => p.item === c.items[it.on!]);
      if (parent) {
        parent.obj.updateMatrixWorld(true);
        ray.set(new THREE.Vector3(x0, parent.y1 + 2, z0), DOWN);
        const hit = ray.intersectObject(parent.obj, true)[0];
        pose = { x: x0, z: z0, yaw: yaw0, y: hit ? hit.point.y : parent.y1, tilt: null, spread: 0 };
      } else note = 'no support prop';
    }
    if (!pose) {
      // step clear of walls, trunks, rocks, roads, doors and the props already down: rings of trial spots
      const tries: [number, number][] = [[0, 0]];
      if (!it.stay) for (const r of [0.25, 0.5, 0.8, 1.2, 1.7]) for (let k = 0; k < 8; k++) tries.push([Math.sin(k * Math.PI / 4) * r, Math.cos(k * Math.PI / 4) * r]);
      const dr = doorSpots(g);
      const trunks: { x: number; z: number; r: number }[] = g.forest?.trunkColliders ? g.forest.trunkColliders(x0, z0, 6) : [];
      const solids: { x: number; z: number; r: number }[] = g.ground?.solids ? g.ground.solids(x0, z0, 6) : [];
      // a prop on ground too steep for it floats on its downhill side: try the next spot, keep the least bad one
      let best: { pose: Pose; moved: number; lift: number } | null = null;
      const lk = it.look ? [f.x + it.look[0] * cos + it.look[1] * sin, f.z - it.look[0] * sin + it.look[1] * cos] : null;
      for (const [dx, dz] of tries) {
        let x = x0 + dx, z = z0 + dz;
        const yaw = lk ? Math.atan2(lk[0] - x, lk[1] - z) : yaw0; // look: still faces the fire after a step aside
        if (it.wall) {
          const w = toWall(x, z, yaw, heightAt(x, z), hy * 2, -(ob.min.z), it.wall);
          if (!w) { note = note || 'no wall'; continue; }
          [x, z] = w;
        }
        const fp = { cx: x + offx * Math.cos(yaw) + offz * Math.sin(yaw), cz: z - offx * Math.sin(yaw) + offz * Math.cos(yaw), hx, hz, yaw };
        let why = '';
        const rd = roadInfo(fp.cx, fp.cz);
        if (!it.road && rd.road >= 0 && rd.d < rd.w + ROAD_PAD + Math.min(hx, hz)) why = 'road';
        if (!why && dr.some((d) => Math.hypot(d.x - fp.cx, d.z - fp.cz) < 1.25 + Math.min(hx, hz) * 0.5)) why = 'door';
        if (!why && trunks.some((t) => circleHitsObb(t.x, t.z, t.r + 0.05, fp))) why = 'trunk';
        if (!why && solids.some((t) => circleHitsObb(t.x, t.z, t.r * 0.8, fp))) why = 'rock';
        if (!why) for (const p of L.items) if (!(it.on !== undefined) && obbOverlap(fp, p) && !(c.items.indexOf(p.item) === it.under)) { why = 'prop ' + p.item.id; break; }
        if (why) { if (!note) note = why; continue; }
        const ps = rest(fp.cx, fp.cz, yaw, hx, hz, it.top ?? (c.top !== undefined ? f.y + c.top : undefined), !!it.flat, !!it.wet, it.tilt);
        if (!ps) { note = note || 'wall/water'; continue; }
        const vis = visualRest(ctx, fp.cx, fp.cz, yaw, hx, hz, ps.y, ps.y + hy * 2);
        if (vis === Infinity) { note = note || 'in site mesh'; continue; }
        if (vis > ps.y && !ps.tilt) ps.y = vis; // a deck's boards sit a little above its collider
        if (ps.spread > (ps.tilt ? Math.max(0.35, Math.max(hx, hz) * 0.5, it.tilt ? Math.tan(it.tilt) * 1.6 * Math.max(hx, hz) + 0.1 : 0) : 0.1) && !it.stay) { note = note || 'uneven'; continue; }
        const wall = it.stay ? '' : hitsStatic(fp.cx, ps.y + 0.08 + hy, fp.cz, hx * 0.92, Math.max(0.02, hy - 0.04), hz * 0.92, yaw);
        if (wall) { note = note || 'in ' + wall; continue; }
        if ((ps.lift ?? 0) > 0.06 && !it.stay) {
          if (!best || ps.lift! < best.lift) best = { pose: { ...ps, x, z }, moved: Math.hypot(dx, dz), lift: ps.lift! };
          note = note || 'steep'; continue;
        }
        pose = { ...ps, x, z };
        moved = Math.hypot(dx, dz);
        break;
      }
      if (!pose && best && best.lift < 0.2) { pose = best.pose; moved = best.moved; }
      if (!pose) { console.info('[imports] no room for', it.id, 'in', c.name, `(${note})`); continue; }
    }
    // pose -> object: origin at the bottom centre; yaw, then the slope tilt, then the item's own lean
    const q = new THREE.Quaternion().setFromAxisAngle(THREE.Object3D.DEFAULT_UP, pose.yaw);
    if (pose.tilt) q.premultiply(pose.tilt);
    q.multiply(rq);
    obj.quaternion.copy(q);
    obj.position.set(pose.x, pose.y + ybase + (it.y ?? 0), pose.z);
    if (it.s) obj.scale.setScalar(it.s);
    L.group.add(obj);
    obj.updateMatrixWorld(true);
    const cx = pose.x + offx * Math.cos(pose.yaw) + offz * Math.sin(pose.yaw), cz = pose.z - offx * Math.sin(pose.yaw) + offz * Math.cos(pose.yaw);
    const P: Placed = { item: it, def, cluster: c.name, obj, m, cx, cz, hx, hz, yaw: pose.yaw, y0: pose.y + (it.y ?? 0), y1: pose.y + (it.y ?? 0) + hy * 2, fixed, phys: false, moved, note: moved > 0 ? note : '' };
    if (fixed) {
      const pts: number[] = [];
      const v = new THREE.Vector3();
      for (let i = 0; i < m.hull.length; i += 3) { v.set(m.hull[i], m.hull[i + 1], m.hull[i + 2]).applyMatrix4(obj.matrixWorld); pts.push(v.x, v.y, v.z); }
      const cd = RAPIER.ColliderDesc.convexHull(new Float32Array(pts));
      if (cd) {
        P.body = physics.world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
        const col = physics.world.createCollider(cd.setCollisionGroups(groups(GROUP.STATIC, 0xffff)).setFriction(0.8), P.body);
        mine.add(col.handle);
        physics.owner.set(col.handle, 'import:' + it.id);
      }
    }
    L.items.push(P);
  }
  L.state = 'ready';
}

/** the ground's physics patch is streamed in under this spot (a body made before it would fall through) */
function groundUnder(x: number, y: number, z: number): boolean {
  _o.set(x, y + 0.5, z);
  return !!physics.ray(_o, DOWN, 3, GROUP.GROUND | GROUP.STATIC, undefined, (c) => !mine.has(c.handle));
}

let physMod: typeof import('../../game/physprops') | null = null;
/** the loose props near the camera (each within PHYS m, its ground already there) become bodies: they settle, then
 *  sleep until touched */
async function makeBodies(L: Live, cam: THREE.Vector3): Promise<void> {
  const makePhysical = (physMod ??= await import('../../game/physprops')).makePhysical;
  let left = 0;
  for (const P of L.items) {
    if (P.fixed || P.phys) continue;
    if (Math.hypot(P.cx - cam.x, P.cz - cam.z) > PHYS || !groundUnder(P.cx, P.y0, P.cz)) { left++; continue; }
    P.phys = true;
    const s = P.item.s ?? 1;
    let hull: number[] | undefined = P.m.hull.map((v) => v * s);
    // a paddle or a pan lying flat is a few cm thick: the convex hull of a slab that thin comes out broken (no
    // contacts, it drops through the ground), so those get the box of their bounds instead
    const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
    for (let i = 0; i < hull.length; i++) { mn[i % 3] = Math.min(mn[i % 3], hull[i]); mx[i % 3] = Math.max(mx[i % 3], hull[i]); }
    if (Math.min(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]) < THIN) hull = undefined;
    // born awake, 5 mm up: a body made asleep gets no ground contact until something wakes it, then drops a few
    // cm before the contact catches it (a thin one goes right through); awake, it settles and sleeps in a second
    P.obj.position.y += 0.005;
    P.obj.updateWorldMatrix(true, true);
    makePhysical(P.obj, { mass: P.def.kg, hull, asleep: false, label: P.def.label });
  }
  L.phys = left === 0;
}

// ---------------------------------------------------------------------------------------------- install
export function installImports(g: G): { clusters: Live[] } {
  const live: Live[] = [];
  for (const c of CLUSTERS) {
    const f = c.at(g);
    if (!f) { console.warn('[imports] no frame for', c.name); continue; }
    const group = new THREE.Group();
    group.name = `imports_${c.name}`;
    g.scene.add(group);
    live.push({ c, f, group, items: [], state: 'idle', phys: false });
  }
  let busy = false, t = 0;
  const cam = g.camera as THREE.Camera;
  const v = new THREE.Vector3();
  g.updaters.push((dt: number) => {
    if ((t -= dt) > 0) return;
    t = 0.25;
    cam.getWorldPosition(v);
    for (const L of live) {
      const d = Math.hypot(v.x - L.f.x, v.z - L.f.z) - (L.c.r ?? 10);
      if (L.state === 'idle' && d < LOAD && !busy && physics.ready) {
        busy = true;
        void build(g, L).catch((e) => console.warn('[imports]', L.c.name, e)).finally(() => { busy = false; });
      }
      if (L.state !== 'ready') continue;
      const show = d < FAR;
      if (L.group.visible !== show) L.group.visible = show;
      if (!L.phys && d < PHYS) void makeBodies(L, v);
      // the loose ones live in the scene root once physical: hide the small ones far off
      for (const P of L.items) {
        if (!P.phys) continue;
        const o = P.obj.position;
        const small = Math.max(P.hx, P.hz, P.y1 - P.y0) < 0.6;
        const vis = o.distanceTo(v) < (small ? SMALL_FAR : FAR);
        if (P.obj.visible !== vis && P.obj.parent === L.group.parent) P.obj.visible = vis;
        // the terrain's physics patches go when you are ~64 m off and a body on them would fall away: past PHYS_OFF
        // the prop keeps its pose with no body, and gets one back when you come near again
        const pp = P.obj.userData.physProp as { body: RAPIER.RigidBody | null } | undefined;
        if (!pp || !physMod) continue;
        const dh = Math.hypot(o.x - v.x, o.z - v.z);
        if (pp.body && pp.body.isSleeping()) { (P.restP ??= new THREE.Vector3()).copy(o); (P.restQ ??= new THREE.Quaternion()).copy(P.obj.quaternion); }
        if (pp.body && dh > PHYS_OFF) {
          physics.removeBody(pp.body); pp.body = null; P.away = true;
          // a jump (a teleport, a ride) can take the ground away before this sees it: put back where it last lay
          if (P.restP && o.y < heightAt(o.x, o.z) - 0.1) { o.copy(P.restP); P.obj.quaternion.copy(P.restQ!); }
        }
        else if (P.away && dh < PHYS && groundUnder(o.x, o.y, o.z)) {
          o.y += 0.003;
          physMod.spawnBody(pp as never, o.clone(), P.obj.quaternion.clone(), undefined, false);
          P.away = false;
        }
      }
    }
  });
  const api = {
    clusters: live,
    /** QA: the physics wrapper and Rapier (probes) */
    physics, RAPIER, GROUP,
    /** QA: every placed prop's problems (sits in a collider, floats, near a door, moved or dropped) */
    audit(): { cluster: string; id: string; at: number[]; problem: string }[] {
      const out: { cluster: string; id: string; at: number[]; problem: string }[] = [];
      const dr = doorSpots(g);
      for (const L of live) {
        if (L.state !== 'ready') continue;
        const placed = new Set(L.items.map((p) => p.item));
        for (const it of L.c.items) if (!placed.has(it)) out.push({ cluster: L.c.name, id: it.id, at: [], problem: 'not placed' });
        for (const P of L.items) {
          const at = [P.obj.position.x, P.obj.position.y, P.obj.position.z].map((x) => +x.toFixed(2));
          const hy = (P.y1 - P.y0) / 2;
          const wall = P.item.stay || P.item.on !== undefined ? '' : hitsStatic(P.cx, P.y0 + 0.08 + hy, P.cz, P.hx * 0.92, Math.max(0.02, hy - 0.04), P.hz * 0.92, P.yaw);
          if (wall) out.push({ cluster: L.c.name, id: P.item.id, at, problem: 'in ' + wall });
          const dd = Math.min(...dr.map((d) => Math.hypot(d.x - P.cx, d.z - P.cz)));
          if (dd < 1.2) out.push({ cluster: L.c.name, id: P.item.id, at, problem: `door ${dd.toFixed(2)} m` });
          if (P.item.on === undefined && !P.phys) {
            const s = surfaceAt(P.cx, P.cz, P.y1 + 0.2);
            if (!Number.isNaN(s) && P.y0 - s > 0.08 && !P.item.y) out.push({ cluster: L.c.name, id: P.item.id, at, problem: `floats ${(P.y0 - s).toFixed(2)} m` });
          }
          if (P.phys && P.obj.parent && P.obj.position.y < heightAt(P.obj.position.x, P.obj.position.z) - 0.3) out.push({ cluster: L.c.name, id: P.item.id, at, problem: 'under the ground' });
          if (P.moved > 0.01) out.push({ cluster: L.c.name, id: P.item.id, at, problem: `moved ${P.moved.toFixed(2)} m (${P.note})` });
        }
      }
      return out;
    },
    /** QA: where each cluster is and what it holds */
    list(): { cluster: string; x: number; z: number; state: string; n: number; fixed: number; loose: number }[] {
      return live.map((L) => ({ cluster: L.c.name, x: +L.f.x.toFixed(1), z: +L.f.z.toFixed(1), state: L.state, n: L.items.length, fixed: L.items.filter((p) => p.fixed).length, loose: L.items.filter((p) => !p.fixed).length }));
    },
    /** QA: every placed prop (cluster, id, fixed or loose, where it is now) */
    items(): { cluster: string; id: string; fixed: boolean; phys: boolean; at: number[] }[] {
      return live.flatMap((L) => L.items.map((P) => ({ cluster: L.c.name, id: P.item.id, fixed: P.fixed, phys: P.phys, at: [P.obj.position.x, P.obj.position.y, P.obj.position.z].map((x) => +x.toFixed(2)) })));
    },
    /** QA: load a cluster now (wherever the camera is) */
    async load(name: string): Promise<void> {
      const L = live.find((l) => l.c.name === name);
      if (L && L.state === 'idle') await build(g, L);
    },
  };
  (window as unknown as { __imports: unknown }).__imports = api;
  return api;
}
