// r11-world: the reserve's building kit. Every structure is written through the town's mesh writer (TMesh: world-metre
// UVs, one merged mesh per material) in the r_* scan materials, low-poly and faceted (flat normals, plain boxes and
// gables, no bevels): a gabled house is ~200 triangles, a picnic table 60. Each place is a Site: its own group (distance
// culled), its colliders, its moving parts and their updates.
//
//   const s = new Site('gate', x, z);  s.frame(x, y, z, rot);   // local +Z = the way the place faces
//   gable(s, { x: 0, z: 0, w: 6, d: 8, ... });  sign(s, {...});  s.col(...);  game.addPlace(s.place(game));
import * as THREE from 'three';
import { TMesh } from '../../places/town/geo';
import { canvasMat } from '../../places/town/mats';
import { paintInterior, type InteriorKind } from '../../places/town/signs';
import type { Collider, Place } from '../../places/kit';
import { heightAt } from '../layout';
import { registerReserveMats, signDecal, type SignSpec } from './mats';
import { posterMesh } from '../../places/posters'; // r12-fonts: prints on the notice boards
import { buildingCols, doorLeaf, hasBuilding, placeBuilding } from './buildings'; // r12-buildings

export const V = (x: number, y: number, z: number): THREE.Vector3 => new THREE.Vector3(x, y, z);
const _m = new THREE.Matrix4();

// ------------------------------------------------------------------------------------------------ windows
const wins = new Map<string, THREE.Material>();
/** a window's glass: a painted room behind reflective glass, lit at night (houses), dark (sheds) */
export function windowMat(ms: TMesh, kind: InteriorKind = 'house', seed = 0): string {
  const key = `rwin_${kind}_${seed % 3}`;
  if (!ms.extra.has(key)) {
    let m = wins.get(key);
    if (!m) { m = canvasMat(paintInterior(kind, 128, 96, seed % 3), { glass: true, glow: kind === 'empty' ? 0.05 : 1.1, day: 0.05 }); wins.set(key, m); }
    ms.extra.set(key, m);
  }
  return key;
}

// ------------------------------------------------------------------------------------------------ site
export class Site {
  readonly group = new THREE.Group();
  readonly ms = new TMesh();
  readonly cols: Collider[] = [];
  readonly ups: ((dt: number) => void)[] = [];
  readonly interior: THREE.Box3[] = [];
  private base = new THREE.Matrix4();
  rot = 0;
  readonly o = new THREE.Vector3();
  constructor(readonly name: string, readonly cx: number, readonly cz: number, readonly far = 330) {
    registerReserveMats();
    this.group.name = `reserve_${name}`;
  }
  /** set the base frame: origin (world) and heading (local +Z points along (sin rot, cos rot)) */
  frame(x: number, y: number, z: number, rot = 0): this {
    this.o.set(x, y, z); this.rot = rot;
    this.base.makeRotationY(rot).setPosition(x, y, z);
    this.ms.m.copy(this.base);
    return this;
  }
  /** point the writer at a sub-frame of the base frame */
  at(lx: number, ly: number, lz: number, ry = 0): this {
    this.ms.m.copy(this.base).multiply(_m.makeRotationY(ry).setPosition(lx, ly, lz));
    return this;
  }
  /** the world point of a base-frame point */
  w(lx: number, ly: number, lz: number): THREE.Vector3 { return V(lx, ly, lz).applyMatrix4(this.base); }
  /** ground height under a base-frame point, relative to the frame's origin */
  gy(lx: number, lz: number): number { const p = this.w(lx, 0, lz); return heightAt(p.x, p.z) - this.o.y; }
  /** a box collider (base-frame centre, half sizes, extra heading) */
  col(lx: number, ly: number, lz: number, hx: number, hy: number, hz: number, ry = 0): void {
    const c = this.w(lx, ly, lz);
    this.cols.push({ kind: 'box', pos: [c.x, c.y, c.z], half: [hx, hy, hz], rotY: this.rot + ry });
  }
  /** a sub-frame point (lx,lz rotated by ry around (ox,oz)) in the base frame */
  sub(ox: number, oz: number, ry: number, lx: number, lz: number): [number, number] {
    const c = Math.cos(ry), s = Math.sin(ry);
    return [ox + lx * c + lz * s, oz - lx * s + lz * c];
  }
  /** add a (moving) object at a base-frame pose */
  put<T extends THREE.Object3D>(obj: T, lx: number, ly: number, lz: number, ry = 0): T {
    obj.position.copy(this.w(lx, ly, lz));
    obj.rotation.set(0, this.rot + ry, 0);
    this.group.add(obj);
    return obj;
  }
  /** an indoor volume (base frame, axis-aligned in the frame: approximated by its world bounds) */
  room(lx: number, lz: number, ry: number, hw: number, hd: number, h: number): void {
    const b = new THREE.Box3();
    for (const [sx, sz] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
      const [x, z] = this.sub(lx, lz, ry, sx * hw, sz * hd);
      b.expandByPoint(this.w(x, 0, z)); b.expandByPoint(this.w(x, h, z));
    }
    this.interior.push(b);
  }
  /** take a nearby site's static writes into this site's merged mesh (TMesh writes world positions), so a cluster of
   *  small sites (the campground's eight pads) draws once per material instead of once per material per site */
  absorb(o: Site): void {
    type Buf = { p: number[]; n: number[]; uv: number[] };
    const mine = (this.ms as unknown as { bufs: Map<string, Buf> }).bufs, theirs = (o.ms as unknown as { bufs: Map<string, Buf> }).bufs;
    for (const [mat, b] of theirs) {
      let m = mine.get(mat);
      if (!m) mine.set(mat, (m = { p: [], n: [], uv: [] }));
      for (let i = 0; i < b.p.length; i++) m.p.push(b.p[i]), m.n.push(b.n[i]);
      for (let i = 0; i < b.uv.length; i++) m.uv.push(b.uv[i]);
    }
    theirs.clear();
    for (const [k, v] of o.ms.extra) this.ms.extra.set(k, v);
  }
  /** build the static mesh and hand the game a Place (distance culled, its updates run only while in view range) */
  /** past this the small things (props you use, lettering, notes, pins) are hidden: the buildings stay to `far` */
  detail = 65;
  place(cam: THREE.Camera): Place {
    const g = this.ms.build({ name: `reserve_${this.name}_static` });
    this.group.add(g);
    // two levels: the merged static mesh (one draw per material) out to `far`; every separate small part (and its
    // shadow) only within `detail`, unless it is a landmark (userData.keepFar: the big signs)
    const small = this.group.children.filter((o) => o !== g && !o.userData.keepFar);
    for (const o of small) o.traverse((m) => { if ((m as THREE.Mesh).isMesh && m.name === 'sign_decal') m.castShadow = false; });
    const c = V(this.cx, 0, this.cz), detail = Math.min(this.far, this.detail);
    let shown = true;
    return {
      group: this.group, colliders: this.cols, anchors: {}, lights: [], interior: this.interior,
      update: (dt) => {
        c.y = cam.position.y;
        const d = cam.position.distanceTo(c), far = d < this.far, near = d < detail;
        if (this.group.visible !== far) this.group.visible = far;
        if (shown !== near) { shown = near; for (const o of small) o.visible = near; }
        if (near) for (const u of this.ups) u(dt);
      },
    };
  }
}

// ------------------------------------------------------------------------------------------------ buildings
export interface Opening { side: 'f' | 'b' | 'l' | 'r'; x: number; w?: number; y0?: number; h?: number; door?: boolean }
export interface GableOpts {
  x: number; z: number; ry?: number;
  w: number; d: number; e: number;
  /** roof rise per metre of half width (0.6 = steep, 0.3 = low) */
  pitch?: number;
  wall: string; trim: string; roof: string;
  /** visible foundation height (the floor level) */
  found?: number; foundMat?: string;
  open?: Opening[];
  interior?: InteriorKind; seed?: number;
  /** roof overhang */
  ov?: number;
  chimney?: [number, number];
  /** a covered porch along the front, this deep */
  porch?: number;
  /** skip the collider (the caller makes its own, e.g. with a walk-in door) */
  noCol?: boolean;
  /** shed roof sloping to the back instead of a gable */
  shed?: boolean;
  /** r12-buildings: the realistic model of this building (buildings.ts); when it is loaded it replaces the faceted
   *  shell, the doors get its leaves and its porch, steps and posts become colliders (same w/d/e/openings) */
  model?: string;
  /** r12-buildings: the model's ground level in the base frame (default 0; e.g. a trailer parked on a slope) */
  modelY?: number;
}
/** a door of a gable(): hinge pose in the base frame; leaf = the model's own leaf (r12-buildings) */
export interface GableDoor { x: number; y: number; z: number; ry: number; w: number; h: number; leaf?: THREE.Object3D | null }

/** an opening's casing, reveals and glass (or a door slab) in a wall's local frame (wall at z = 0 facing +z) */
export function opening(ms: TMesh, x0: number, x1: number, y0: number, y1: number, trim: string, glass: string, door: boolean, doorMat = 'door_wood'): void {
  const dep = 0.12;
  ms.quad(trim, V(x0, y0, 0), V(x0, y0, -dep), V(x0, y1, -dep), V(x0, y1, 0));
  ms.quad(trim, V(x1, y0, -dep), V(x1, y0, 0), V(x1, y1, 0), V(x1, y1, -dep));
  ms.quad(trim, V(x0, y1, 0), V(x0, y1, -dep), V(x1, y1, -dep), V(x1, y1, 0));
  const cw = 0.08;
  ms.box(trim, (x0 + x1) / 2, y1 + cw / 2, 0.02, x1 - x0 + cw * 2, cw, 0.04, { skip: 'k' });
  ms.box(trim, x0 - cw / 2, (y0 + y1) / 2, 0.02, cw, y1 - y0, 0.04, { skip: 'kbt' });
  ms.box(trim, x1 + cw / 2, (y0 + y1) / 2, 0.02, cw, y1 - y0, 0.04, { skip: 'kbt' });
  if (door) {
    ms.quad(doorMat, V(x0, y0, -dep + 0.02), V(x1, y0, -dep + 0.02), V(x1, y1, -dep + 0.02), V(x0, y1, -dep + 0.02));
    ms.box('r_brass', x1 - 0.1, y0 + 1.0, -dep + 0.05, 0.04, 0.04, 0.06, { skip: 'k' });
    return;
  }
  ms.quad(trim, V(x0, y0, -dep), V(x1, y0, -dep), V(x1, y0, 0), V(x0, y0, 0));
  ms.box(trim, (x0 + x1) / 2, y0 - 0.035, 0.05, x1 - x0 + 0.22, 0.06, 0.12, { skip: 'k' });
  ms.quad(glass, V(x0, y0, -dep + 0.02), V(x1, y0, -dep + 0.02), V(x1, y1, -dep + 0.02), V(x0, y1, -dep + 0.02), [0, 0], true);
  ms.box(trim, (x0 + x1) / 2, (y0 + y1) / 2, -dep + 0.04, 0.05, y1 - y0, 0.04, { skip: 'k' });
  ms.box(trim, (x0 + x1) / 2, (y0 + y1) / 2, -dep + 0.04, x1 - x0, 0.05, 0.04, { skip: 'k' });
}

/**
 * A small gabled (or shed-roofed) building centred at (x, z) of the base frame, front (gable end) facing local +Z.
 * Returns where its door(s) are, in the base frame, for hinged leaves and knock targets.
 */
export function gable(s: Site, o: GableOpts): { doors: GableDoor[]; top: number } {
  const ms = s.ms, ry = o.ry ?? 0, W = o.w, D = o.d, E = o.e, F = o.found ?? 0.45;
  const R = o.shed ? E : E + (W / 2) * (o.pitch ?? 0.55);
  const ov = o.ov ?? 0.35;
  const glass = windowMat(ms, o.interior ?? 'house', o.seed ?? 0);
  const doors: GableDoor[] = [];
  // r12-buildings: the realistic model replaces the faceted shell (same door maths, so hinges and knocks line up)
  const model = o.model && hasBuilding(o.model) ? o.model : null;
  const glassMat = model ? ms.extra.get(glass) ?? null : null;
  if (model) {
    const my = o.modelY ?? 0;
    placeBuilding(s, model, o.x, o.z, ry, glassMat, my);
    for (const c of buildingCols(model)) { const [cx, cz] = s.sub(o.x, o.z, ry, c.c[0], c.c[2]); s.col(cx, c.c[1] + my, cz, c.h[0], c.h[1], c.h[2], ry + c.ry); }
  }
  const sideFrame = (side: Opening['side']) => {
    // each wall in its own frame: wall plane at local z = 0, facing +z, x along the wall (left to right seen from outside)
    const t = side === 'f' ? { x: 0, z: D / 2, r: 0, L: W } : side === 'b' ? { x: 0, z: -D / 2, r: Math.PI, L: W } : side === 'r' ? { x: W / 2, z: 0, r: Math.PI / 2, L: D } : { x: -W / 2, z: 0, r: -Math.PI / 2, L: D };
    const [bx, bz] = s.sub(o.x, o.z, ry, t.x, t.z);
    s.at(bx, 0, bz, ry + t.r);
    return { ...t, bx, bz };
  };
  for (const side of ['f', 'b', 'l', 'r'] as const) {
    const t = sideFrame(side);
    const ops = (o.open ?? []).filter((p) => p.side === side);
    const holes: [number, number, number, number][] = ops.map((p) => {
      const w = p.w ?? (p.door ? 0.95 : 1.0), y0 = F + (p.y0 ?? (p.door ? 0 : 0.95)), h = p.h ?? (p.door ? 2.05 : 1.15);
      return [p.x - w / 2, p.x + w / 2, y0, y0 + h];
    });
    // the wall and (front/back) the gable triangle over it; under the floor line, the foundation
    if (!model) {
      ms.wall(o.wall, -t.L / 2, t.L / 2, F, E, 0, holes);
      if (!o.shed && (side === 'f' || side === 'b')) ms.tri(o.wall, V(-t.L / 2, E, 0), V(t.L / 2, E, 0), V(0, R, 0), [-t.L / 2, E], [t.L / 2, E], [0, R]);
      ms.box(o.foundMat ?? 'r_fieldstone', 0, F / 2 - 0.25, -0.12, t.L + 0.1, F + 0.5, 0.26, { skip: 'kb' });
      // corner boards
      ms.box(o.trim, t.L / 2 - 0.05, (F + E) / 2, 0.03, 0.12, E - F, 0.06, { skip: 'k' });
    }
    ops.forEach((p, i) => {
      const [x0, x1, y0, y1] = holes[i];
      if (!model) opening(ms, x0, x1, y0, y1, o.trim, glass, !!p.door);
      if (p.door) {
        const [dx, dz] = s.sub(t.bx, t.bz, ry + t.r, x0, -0.1);
        doors.push({ x: dx, y: y0, z: dz, ry: ry + t.r, w: x1 - x0, h: y1 - y0, leaf: model ? doorLeaf(model, doors.length, glassMat) : undefined });
        // a step up to the door (the model has its own steps)
        if (F > 0.2 && !model) ms.box('r_concrete', p.x, F / 2 - 0.1, 0.35, (x1 - x0) + 0.5, F + 0.2, 0.7, { skip: 'b' });
      }
    });
  }
  if (model) {
    if (!o.noCol) { const [cx, cz] = s.sub(o.x, o.z, ry, 0, 0); s.col(cx, R / 2, cz, W / 2 + 0.05, R / 2, D / 2 + 0.05, ry); }
    return { doors, top: R };
  }
  // roof: two planes (ridge along z) or one shed plane, with fascia boards
  s.at(o.x, 0, o.z, ry);
  const hw = W / 2 + ov, hd = D / 2 + ov, drop = ov * (o.pitch ?? 0.55);
  if (o.shed) {
    ms.quadN(o.roof, V(-hw, E + 0.35, hd), V(hw, E + 0.35, hd), V(hw, E - 0.3, -hd), V(-hw, E - 0.3, -hd), V(0, 1, 0));
    ms.quadN(o.wall, V(-W / 2, E, D / 2), V(-W / 2, E + 0.3, D / 2), V(-W / 2, E - 0.25, -D / 2), V(-W / 2, E, -D / 2), V(-1, 0, 0));
    ms.quadN(o.wall, V(W / 2, E, D / 2), V(W / 2, E + 0.3, D / 2), V(W / 2, E - 0.25, -D / 2), V(W / 2, E, -D / 2), V(1, 0, 0));
    ms.box(o.trim, 0, E + 0.27, hd, hw * 2, 0.18, 0.05);
  } else {
    for (const sx of [-1, 1]) {
      ms.quadN(o.roof, V(sx * hw, E - drop, -hd), V(sx * hw, E - drop, hd), V(0, R + 0.06, hd), V(0, R + 0.06, -hd), V(sx, 1, 0));
      // underside, so the overhang is not see-through from below
      ms.quadN(o.trim, V(sx * hw, E - drop - 0.02, -hd), V(sx * hw, E - drop - 0.02, hd), V(sx * W / 2, E - 0.02, hd), V(sx * W / 2, E - 0.02, -hd), V(0, -1, 0));
      for (const sz of [-1, 1]) ms.quadN(o.trim, V(0, R + 0.06, sz * hd), V(sx * hw, E - drop, sz * hd), V(sx * hw, E - drop - 0.2, sz * hd), V(0, R - 0.14, sz * hd), V(0, 0, sz));
    }
  }
  if (o.chimney) {
    const [cx, cz] = o.chimney;
    ms.box('r_fieldstone', cx, (R + 0.9) / 2 + 0.3, cz, 0.62, R + 0.3, 0.62, { skip: 'b' });
    ms.box('r_concrete', cx, R + 0.85, cz, 0.72, 0.1, 0.72);
  }
  if (o.porch) {
    const P = o.porch;
    ms.box('r_deck', 0, F - 0.06, D / 2 + P / 2, W + 0.2, 0.12, P);
    ms.box('r_planks', 0, F / 2 - 0.2, D / 2 + P / 2, W, F + 0.2, P - 0.15, { skip: 'tb' });
    const np = Math.max(1, Math.round(W / 3.4));
    for (let k = 0; k <= np; k++) ms.box(o.trim, -(W / 2 - 0.1) + (k * (W - 0.2)) / np, F + (E - F) / 2 - 0.1, D / 2 + P - 0.12, 0.12, E - F - 0.2, 0.12);
    ms.quadN(o.roof, V(-W / 2 - 0.2, E - 0.45, D / 2 + P + 0.25), V(W / 2 + 0.2, E - 0.45, D / 2 + P + 0.25), V(W / 2 + 0.2, E - 0.05, D / 2 + 0.05), V(-W / 2 - 0.2, E - 0.05, D / 2 + 0.05), V(0, 1, 0));
    ms.box(o.trim, 0, E - 0.5, D / 2 + P - 0.12, W, 0.14, 0.1);
    // a rail on the open ends
    for (const sx of [-1, 1]) ms.box(o.trim, sx * (W / 2 - 0.1), F + 0.85, D / 2 + P / 2, 0.07, 0.07, P - 0.2);
  }
  if (!o.noCol) {
    const [cx, cz] = s.sub(o.x, o.z, ry, 0, 0);
    s.col(cx, R / 2, cz, W / 2 + 0.05, R / 2, D / 2 + 0.05, ry);
  }
  return { doors, top: R };
}

// ------------------------------------------------------------------------------------------------ small structures
/** a split-rail (or post-and-board) fence along world points, following the ground */
export function fence(s: Site, pts: [number, number][], o: { mat?: string; h?: number; rails?: number; gap?: number; post?: string } = {}): void {
  const ms = s.ms, mat = o.mat ?? 'r_bark', h = o.h ?? 1.05, rails = o.rails ?? 2, gap = o.gap ?? 2.6;
  ms.m.identity();
  let prev: THREE.Vector3 | null = null;
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1];
    const L = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.round(L / gap));
    for (let k = i > 0 ? 1 : 0; k <= n; k++) {
      const x = ax + ((bx - ax) * k) / n, z = az + ((bz - az) * k) / n, y = heightAt(x, z);
      const post = V(x, y, z);
      ms.m.makeRotationY(Math.atan2(bx - ax, bz - az)).setPosition(x, y, z);
      ms.box(o.post ?? mat, 0, h / 2 + 0.05, 0, 0.13, h + 0.1, 0.13, { skip: 'b' });
      ms.m.identity();
      if (prev) {
        for (let r = 0; r < rails; r++) {
          const yy = h * (0.42 + (0.5 * r) / Math.max(1, rails - 1)) - (rails === 1 ? -0.2 : 0);
          ms.tube(mat, [prev.clone().setY(prev.y + yy), post.clone().setY(post.y + yy)], 0.055, 4);
        }
      }
      prev = post;
    }
  }
  ms.m.copy(_m.identity());
}

/** a picnic table (base-frame position), ~60 triangles; its collider */
export function picnicTable(s: Site, x: number, z: number, ry = 0, mat = 'r_planks'): void {
  const ms = s.ms, y = s.gy(x, z);
  s.at(x, y, z, ry);
  ms.box(mat, 0, 0.76, 0, 0.8, 0.05, 1.9);
  for (const sx of [-1, 1]) {
    ms.box(mat, sx * 0.72, 0.44, 0, 0.3, 0.045, 1.9);
    // A legs: two splayed boards each end
    for (const sz of [-0.7, 0.7]) {
      ms.tube(mat, [V(sx * 0.62, 0, sz), V(sx * 0.08, 0.74, sz)], 0.045, 4);
    }
    ms.box(mat, 0, 0.42, sx * 0.7, 1.75, 0.07, 0.08);
  }
  const [cx, cz] = s.sub(x, z, ry, 0, 0);
  s.col(cx, y + 0.4, cz, 0.85, 0.4, 0.95, ry);
}

/** a fire ring of fieldstones (with a steel grate), base-frame position */
export function fireRing(s: Site, x: number, z: number, r = 0.6): void {
  const ms = s.ms, y = s.gy(x, z);
  s.at(x, y, z, 0);
  const n = 9;
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    s.at(x + Math.cos(a) * r, y, z + Math.sin(a) * r, -a + (i % 3) * 0.3);
    ms.box('r_fieldstone', 0, 0.1, 0, 0.22 + (i % 2) * 0.06, 0.24 + (i % 3) * 0.04, 0.3);
  }
  s.at(x, y, z, 0);
  ms.box('r_dirt', 0, 0.02, 0, r * 1.5, 0.04, r * 1.5, { skip: 'b' });
  ms.box('r_black', 0, 0.035, 0, r * 1.1, 0.02, r * 1.1, { skip: 'b' });
  ms.box('r_iron', 0, 0.36, -r * 0.2, r * 0.9, 0.025, r * 0.55);
  for (const sx of [-1, 1]) ms.box('r_iron', sx * r * 0.42, 0.18, -r * 0.2, 0.03, 0.36, 0.03);
}

/** a bench of two posts and a plank seat */
export function bench(s: Site, x: number, z: number, ry = 0, L = 1.6, at?: number): void {
  const ms = s.ms, y = at ?? s.gy(x, z); // r12-buildings: `at` = a floor height (a porch deck)
  s.at(x, y, z, ry);
  ms.box('r_planks', 0, 0.45, 0, L, 0.06, 0.36);
  for (const sx of [-1, 1]) ms.box('r_logs', sx * (L / 2 - 0.2), 0.21, 0, 0.12, 0.42, 0.3);
}

/** a cut stump, a split log round or a lying log, base-frame (cheap faceted cylinders) */
export function stump(s: Site, x: number, z: number, r = 0.3, h = 0.45, mat = 'r_bark'): void {
  const ms = s.ms, y = s.gy(x, z);
  s.at(x, y, z, x * 1.7);
  const n = 7, P = (a: number, yy: number, rr: number) => V(Math.cos(a) * rr, yy, Math.sin(a) * rr);
  for (let i = 0; i < n; i++) {
    const a0 = (i / n) * Math.PI * 2, a1 = ((i + 1) / n) * Math.PI * 2;
    ms.quadN(mat, P(a0, -0.1, r * 1.12), P(a1, -0.1, r * 1.12), P(a1, h, r), P(a0, h, r), P((a0 + a1) / 2, 0, 1), [i * 0.3, 0]);
    ms.tri('r_endgrain', V(0, h, 0), P(a1, h, r), P(a0, h, r), [0.5, 0.5], [0.5 + Math.cos(a1) * 0.5, 0.5 + Math.sin(a1) * 0.5], [0.5 + Math.cos(a0) * 0.5, 0.5 + Math.sin(a0) * 0.5]);
  }
}

export function logAB(s: Site, a: THREE.Vector3, b: THREE.Vector3, r: number, mat = 'r_bark'): void {
  s.ms.m.identity();
  s.ms.tube(mat, [a, b], r, 7);
  s.ms.m.identity();
}

/** a vertical post (square), base-frame */
export function post(s: Site, x: number, z: number, h: number, w = 0.14, mat = 'r_logs'): void {
  const y = s.gy(x, z);
  s.at(x, y, z, 0);
  // logs are round (a faceted 7-sided pole with a cut top), sawn lumber is square
  if (mat === 'r_logs' || mat === 'r_bark') { s.ms.tube(mat, [V(0, -0.4, 0), V(0, h, 0)], w / 2, 7); s.ms.box('r_endgrain', 0, h, 0, w * 0.9, 0.02, w * 0.9); }
  else s.ms.box(mat, 0, h / 2 - 0.2, 0, w, h + 0.4, w, { skip: 'b' });
}

// ------------------------------------------------------------------------------------------------ signs
export interface SignOpts {
  /** base-frame position of the board's centre at ground (x, z) and its height above the ground (centre) */
  x: number; z: number; y?: number; ry?: number;
  /** board size (m) */
  w: number; h: number;
  /** units per metre of lettering (default 72; the canvas is supersampled from it) */
  ppm?: number;
  /** the lettering; none for a plain notice board (r12-fonts: papers and prints go on it instead) */
  spec?: Omit<SignSpec, 'w' | 'h'>;
  /** r12-fonts: prints from the places' poster atlas (flyers, posters, the park map) pinned on the board's face,
   *  [x, y] from the board's centre (m), width w (m), tilt rz */
  prints?: { key: string; x: number; y: number; w: number; rz?: number; curl?: number; corner?: 'tl' | 'tr' | 'bl' | 'br' }[];
  board?: string;
  /** posts: 0 (wall sign), 1 (centre post), 2 (two posts) */
  posts?: 0 | 1 | 2;
  postMat?: string;
  /** lettered both sides */
  both?: boolean;
  /** a little roof over the board (trailhead kiosks) */
  roof?: boolean;
  glow?: number;
  /** the board's thickness */
  t?: number;
}
/** a lettered board (r12-fonts: real type as a decal on a real plank board), or a plain notice board with prints */
export function sign(s: Site, o: SignOpts): THREE.Mesh | null {
  const ms = s.ms, ry = o.ry ?? 0, ppm = o.ppm ?? 72, t = o.t ?? 0.07;
  const gy = o.posts === 0 ? 0 : s.gy(o.x, o.z);
  const yc = gy + (o.y ?? 1.5);
  s.at(o.x, 0, o.z, ry);
  ms.box(o.board ?? 'r_signbrown', 0, yc, 0, o.w, o.h, t);
  const pm = o.postMat ?? 'r_planks_grey';
  if (o.posts === 1) ms.box(pm, 0, (yc - o.h / 2) / 2 + gy / 2 - 0.15, -t / 2 - 0.07, 0.14, yc - o.h / 2 - gy + 0.3, 0.12, { skip: 'b' });
  if (o.posts === 2 || o.posts === undefined) for (const sx of [-1, 1]) ms.box(pm, sx * (o.w / 2 - 0.12), (yc + o.h / 2 + 0.08 + gy - 0.3) / 2, -t / 2 - 0.07, 0.14, yc + o.h / 2 + 0.08 - gy + 0.3, 0.14, { skip: 'b' });
  if (o.roof) {
    ms.quadN('r_shakes', V(-o.w / 2 - 0.25, yc + o.h / 2 + 0.25, 0.4), V(o.w / 2 + 0.25, yc + o.h / 2 + 0.25, 0.4), V(o.w / 2 + 0.25, yc + o.h / 2 + 0.5, -0.2), V(-o.w / 2 - 0.25, yc + o.h / 2 + 0.5, -0.2), V(0, 1, 0));
  }
  (o.prints ?? []).forEach((p, i) => { // r12-fonts: tacked-up prints (the poster atlas), each a little lifted at a corner
    const pm = posterMesh(p.key, { w: p.w, curl: p.curl ?? 0.18, corner: p.corner ?? (i % 2 ? 'bl' : 'br'), wave: 0.35, seed: i + 1 });
    const [px, pz] = s.sub(o.x, o.z, ry, p.x, t / 2 + 0.002);
    s.put(pm, px, yc + p.y, pz, ry).rotation.z = p.rz ?? 0;
  });
  if (o.posts !== 0) {
    const [cx, cz] = s.sub(o.x, o.z, ry, 0, 0);
    s.col(cx, gy + 0.9, cz, o.w / 2, 0.9, 0.1, ry);
  }
  if (!o.spec) return null;
  const spec: SignSpec = { ...o.spec, w: Math.round(o.w * ppm * 0.96), h: Math.round(o.h * ppm * 0.92) };
  const mat = signDecal(spec, { glow: o.glow, ppm });
  const geo = new THREE.PlaneGeometry(o.w * 0.96, o.h * 0.92);
  const m = new THREE.Mesh(geo, mat);
  m.name = 'sign_decal';
  m.raycast = () => {}; // lettering is paint: the interaction ray goes through it to the board (or the pin on it)
  // the big boards read from afar (the gate, the motel, the launch): they stay with the buildings past `detail`
  if (o.w * o.h >= 1.9) m.userData.keepFar = true;
  const [fx, fz] = s.sub(o.x, o.z, ry, 0, t / 2 + 0.004);
  s.put(m, fx, yc, fz, ry);
  if (o.both) {
    const back = new THREE.Mesh(geo, mat);
    back.name = 'sign_decal'; back.userData.keepFar = m.userData.keepFar; back.raycast = m.raycast;
    const [x, z] = s.sub(o.x, o.z, ry, 0, -t / 2 - 0.004);
    s.put(back, x, yc, z, ry + Math.PI);
  }
  return m;
}

/** a mesh from a fresh TMesh (for moving parts: doors, lids, handles); local frame = the object's own */
export function part(build: (ms: TMesh) => void, name = 'part'): THREE.Group {
  registerReserveMats();
  const ms = new TMesh();
  build(ms);
  const g = ms.build({ name });
  return g;
}
