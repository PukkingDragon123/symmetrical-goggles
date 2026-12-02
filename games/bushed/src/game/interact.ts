// Interaction contract. Anything the player can use is an Interactable registered on an Object3D:
//   registerInteractable(obj, { kind: 'door', label: () => 'Open', use: (ctx) => ... })
// The player's interaction ray (src/player/hands.ts) finds the nearest registered ancestor of whatever mesh it
// hits (by raycasting the scene, or the physics collider's owner object), shows the label as a tiny pencilled
// hint, and calls use() on E / left click (primary) or alt() on right click.
import * as THREE from 'three';

export type InteractKind =
  | 'door' | 'drawer' | 'pickup' | 'stove' | 'bed' | 'switch' | 'board' | 'paper' | 'register' | 'seat'
  | 'container' | 'vehicle' | 'npc' | 'creature' | 'block' | 'custom';

export interface InteractCtx {
  /** what the player holds right now (item id) or '' */
  held: string;
  /** world point that was hit */
  point: THREE.Vector3;
  /** game services (set by the game; loosely typed to keep this module dependency-free) */
  game: any;
}

export interface Interactable {
  kind: InteractKind;
  /** short verb phrase shown near the crosshair, e.g. 'Open', 'Take kindling', 'Light stove'. '' hides it */
  label: (ctx: InteractCtx) => string;
  use: (ctx: InteractCtx) => void;
  alt?: (ctx: InteractCtx) => void;
  altLabel?: (ctx: InteractCtx) => string;
  /** max reach in metres (default 2.2) */
  reach?: number;
  enabled?: () => boolean;
}

const KEY = '__interact';

export function registerInteractable(obj: THREE.Object3D, it: Interactable): Interactable {
  obj.userData[KEY] = it;
  return it;
}

export function unregisterInteractable(obj: THREE.Object3D): void { delete obj.userData[KEY]; }

/** walk up from a hit object to the first registered interactable */
export function findInteractable(obj: THREE.Object3D | null): { obj: THREE.Object3D; it: Interactable } | null {
  for (let o: THREE.Object3D | null = obj; o; o = o.parent) {
    const it = o.userData[KEY] as Interactable | undefined;
    if (it && (it.enabled?.() ?? true)) return { obj: o, it };
  }
  return null;
}

/**
 * Hinged door helper: swings `leaf` about its local Y axis (put the pivot on the hinge) with a little spring,
 * creak-sound hook, and an open/closed state. Returns the interactable.
 */
export function hingedDoor(leaf: THREE.Object3D, opts: { openAngle?: number; onSound?: (open: boolean) => void; locked?: () => boolean } = {}): Interactable & { open: boolean; update(dt: number): void } {
  const target = { a: 0 };
  let a = 0, v = 0;
  const base = leaf.rotation.y;
  const door = {
    kind: 'door' as const,
    open: false,
    label: () => (opts.locked?.() ? 'Locked' : door.open ? 'Close' : 'Open'),
    use: () => {
      if (opts.locked?.()) return;
      door.open = !door.open;
      target.a = door.open ? opts.openAngle ?? 1.7 : 0;
      opts.onSound?.(door.open);
    },
    update: (dt: number) => {
      const k = 18, c = 7;
      v += ((target.a - a) * k - v * c) * dt;
      a += v * dt;
      leaf.rotation.y = base + a;
    },
  };
  registerInteractable(leaf, door);
  return door;
}

/** sliding drawer helper along local +Z */
export function slidingDrawer(drawer: THREE.Object3D, travel: number, onSound?: (open: boolean) => void): Interactable & { open: boolean; update(dt: number): void } {
  const z0 = drawer.position.z;
  let z = 0;
  const d = {
    kind: 'drawer' as const,
    open: false,
    label: () => (d.open ? 'Close' : 'Open'),
    use: () => { d.open = !d.open; onSound?.(d.open); },
    update: (dt: number) => { z += ((d.open ? travel : 0) - z) * Math.min(1, dt * 10); drawer.position.z = z0 + z; },
  };
  registerInteractable(drawer, d);
  return d;
}

// ------------------------------------------------------------------------------------------------ drop targets
// Drag and drop (src/player/hands.ts): hold LMB on a thing and the hand reaches, takes it and carries it; let go
// over a drop target that accepts it and it is set there (a gentle snap, a hand animation, a sound). Stations and
// places register their targets:
//   registerDropTarget(stoveBody, { accepts: (id) => id.startsWith('wood:'), onDrop: (id, obj) => feed(obj) })
// Item ids are ITEMS ids for goods and kit, 'wood:<kind>' (log, round, half, split, quarter, ...) for wood pieces,
// 'prop' for anything else. While something is carried, the target under the crosshair (within reach) shows a ghost
// of the thing where it will land.

export interface DropCtx {
  /** world point the crosshair hit on the target */
  point: THREE.Vector3;
  /** the carried object (world space by the time onDrop runs) */
  obj: THREE.Object3D;
  game: any;
}

export interface DropTarget {
  /** does this target take the item? */
  accepts: (itemId: string, obj?: THREE.Object3D) => boolean;
  /** the thing has arrived: do the work (consume it, stack it, ring it up...). The hands still count it as carried
   *  while this runs (hands.consumeCarried() / hands.release('place', at) work as usual); return false to have the
   *  hands set it down where it landed */
  onDrop: (itemId: string, obj: THREE.Object3D, ctx?: DropCtx) => void | boolean;
  /** where it lands (world pose); default: resting on the target's surface under the crosshair */
  snap?: (itemId: string, hit: THREE.Vector3, obj: THREE.Object3D) => { pos: THREE.Vector3; quat?: THREE.Quaternion } | null;
  /** crosshair label while hovering with the thing, e.g. 'Feed the stove' */
  label?: (itemId: string) => string;
  /** it vanishes into the target (a firebox, a crate): the ghost shrinks in instead of resting there */
  into?: boolean;
  /** sound on arrival (bank id) */
  sound?: string;
  /** max reach in metres (default 2.4) */
  reach?: number;
  enabled?: () => boolean;
}

const DROP = '__drop';
const dropRoots = new Set<THREE.Object3D>();

export function registerDropTarget(obj: THREE.Object3D, t: DropTarget): DropTarget {
  obj.userData[DROP] = t;
  dropRoots.add(obj);
  return t;
}

export function unregisterDropTarget(obj: THREE.Object3D): void { delete obj.userData[DROP]; dropRoots.delete(obj); }

/** walk up from a hit object to the first drop target that takes the item */
export function findDropTarget(obj: THREE.Object3D | null, itemId: string, carried?: THREE.Object3D): { obj: THREE.Object3D; t: DropTarget } | null {
  for (let o: THREE.Object3D | null = obj; o; o = o.parent) {
    const t = o.userData[DROP] as DropTarget | undefined;
    if (t && (t.enabled?.() ?? true) && t.accepts(itemId, carried)) return { obj: o, t };
  }
  return null;
}

/** every registered target still in a scene (for highlighting the ones that take what you carry) */
export function allDropTargets(): { obj: THREE.Object3D; t: DropTarget }[] {
  const out: { obj: THREE.Object3D; t: DropTarget }[] = [];
  for (const o of dropRoots) {
    const t = o.userData[DROP] as DropTarget | undefined;
    if (!t) { dropRoots.delete(o); continue; }
    let root: THREE.Object3D = o; while (root.parent) root = root.parent;
    if ((root as THREE.Scene).isScene) out.push({ obj: o, t });
  }
  return out;
}

/** the drag-and-drop item id of a world object: its ITEMS id, 'wood:<kind>' for wood pieces, else 'prop' */
export function dropIdOf(obj: THREE.Object3D): string {
  const u = obj.userData;
  const wp = u.woodPiece as { kind?: string } | undefined;
  if (wp) return `wood:${wp.kind ?? 'piece'}`;
  return typeof u.itemId === 'string' && u.itemId ? u.itemId : 'prop';
}
