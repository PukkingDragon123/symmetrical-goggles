// The world's drop targets for drag and drop (./hands.ts), wired once each place exists (called every frame from
// hands.update; it only works when a place appears or is rebuilt). Targets are found by the places' anchor names
// (stove_fire, woodbox, woodshed_stack, chopping_block, register), which stay the same when buildings are rebuilt,
// and the game logic stays where it was (CabinPlay / StorePlay through game.placeAction):
//   stove           splits, halves and rounds fly in through the door and burn (placeAction 'stove_feed')
//   wood box        splits and halves drop in and stay (physics)
//   woodshed        each piece lands in the next slot of the stack (placeAction 'woodshed')
//   chopping block  a round or a half stands on end on the block, ready to split (placeAction 'block')
//   store register  goods set on the counter by the till are rung up (placeAction 'register')
//   truck bed       wood goes up onto the bed (the truck's own loadLog animation)
// The stash crate, the forge's retort and charcoal bin register their own (hotbar.ts, forge/index.ts).
import * as THREE from 'three';
import { registerDropTarget, findInteractable, type InteractKind } from '../game/interact';
import { restPose } from './drag';
import type { WoodPiece } from '../chop/wood';
import { hud } from '../ui/hud';

const done = new WeakSet<object>();
const _v = new THREE.Vector3(), _q = new THREE.Quaternion();

/** interactables of a kind within r of a point (world), optionally filtered by their label */
function near(root: THREE.Object3D, kind: InteractKind, at: THREE.Vector3, r: number, g: unknown, label?: (l: string) => boolean): THREE.Object3D[] {
  const out: THREE.Object3D[] = [];
  root.traverse((o) => {
    const f = o.userData.__interact as { kind: string; label: (c: unknown) => string } | undefined;
    if (!f || f.kind !== kind) return;
    const p = o.getWorldPosition(_v);
    if (p.distanceTo(at) > r) return;
    if (label) { let l = ''; try { l = f.label({ held: 'wood', point: at, game: g }); } catch { /* */ } if (!label(l)) return; }
    out.push(o);
  });
  return out;
}

const anchorW = (place: { anchors?: Record<string, THREE.Object3D> } | null, name: string): THREE.Vector3 | null => {
  const a = place?.anchors?.[name];
  return a ? a.getWorldPosition(new THREE.Vector3()) : null;
};
const isWood = (id: string) => id.startsWith('wood:');
const pieceOf = (obj: THREE.Object3D) => obj.userData.woodPiece as WoodPiece | undefined;
const ctxAt = (g: any, p: THREE.Vector3) => ({ held: 'wood', point: p, game: g });

export function installDropTargets(g: any): void {
  if (!g) return;
  if (g.cabin && !done.has(g.cabin)) { done.add(g.cabin); try { cabin(g); } catch (e) { console.error('drop targets (cabin)', e); } }
  if (g.store && !done.has(g.store)) { done.add(g.store); try { store(g); } catch (e) { console.error('drop targets (store)', e); } }
  if (g.jeep?.root && !done.has(g.jeep)) { done.add(g.jeep); try { truck(g); } catch (e) { console.error('drop targets (truck)', e); } }
}

function cabin(g: any): void {
  const C = g.cabin, root = C.group as THREE.Object3D;
  // ---- the stove: in through the door
  const fire = anchorW(C, 'stove_fire');
  if (fire) {
    for (const o of near(root, 'stove', fire, 1.1, g, (l) => !/^cook/i.test(l))) {
      registerDropTarget(o, {
        accepts: (id) => isWood(id) && id !== 'wood:log',
        label: () => (g.stove?.lit ? 'Feed the stove' : 'Lay it in the stove'),
        into: true, reach: 2.2,
        snap: (_id, _hit, obj) => {
          const p = anchorW(C, 'stove_fire') ?? fire;
          const door = anchorW(C, 'stove');
          // just inside the door, lying along the firebox
          const pos = p.clone();
          if (door) pos.lerp(door, 0.25);
          pos.y += 0.04;
          const yaw = door ? Math.atan2(door.x - p.x, door.z - p.z) : g.player.yaw;
          const pc = pieceOf(obj);
          return { pos, quat: _q.setFromEuler(new THREE.Euler(Math.PI / 2, yaw, 0, 'YXZ')).clone().multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), pc && pc.kind === 'split' ? 0.4 : 0)) };
        },
        onDrop: (_id, _obj, ctx) => { g.placeAction('stove_feed', ctxAt(g, ctx?.point ?? fire)); },
      });
    }
  }
  // ---- the wood box: splits drop in and stay
  const wb = anchorW(C, 'woodbox');
  if (wb) {
    for (const o of near(root, 'container', wb, 0.9, g, (l) => /wood box/i.test(l))) {
      registerDropTarget(o, {
        accepts: (id) => isWood(id) && id !== 'wood:log',
        label: () => 'Into the wood box',
        snap: (_id, hit, obj) => {
          const top = anchorW(C, 'woodbox') ?? wb;
          const p = new THREE.Vector3(), q = new THREE.Quaternion();
          // lying along the box, a little above the pile; it settles into the box
          const at = top.clone().lerp(hit, 0.35); at.y = top.y + 0.02;
          const yaw = new THREE.Euler().setFromQuaternion((C.anchors.woodbox as THREE.Object3D).getWorldQuaternion(_q), 'YXZ').y;
          q.setFromEuler(new THREE.Euler(0, yaw, Math.PI / 2));
          restPose(at, q, boxOf(obj), p, q, false);
          return { pos: p, quat: q };
        },
        onDrop: () => false,
        sound: 'wood_stack',
      });
    }
  }
  // ---- the woodshed: the next slot of the stack (the same rows CabinPlay lays)
  const shed = anchorW(C, 'woodshed_stack');
  if (shed) {
    const slot = () => {
      const base = anchorW(C, 'woodshed_stack') ?? shed;
      const a = C.anchors.woodshed_stack as THREE.Object3D;
      const q = a.getWorldQuaternion(new THREE.Quaternion());
      let i = 0;
      for (const p of (g.chop?.pieces ?? []) as Set<WoodPiece>) if (p.stacked && p.mesh.position.distanceTo(base) < 3) i++;
      const perRow = 8, row = i % perRow, course = Math.floor(i / perRow);
      const local = new THREE.Vector3((row - perRow / 2) * 0.17 + (course % 2) * 0.06, 0.1 + course * 0.13, 0);
      return { pos: base.clone().add(local.applyQuaternion(q)), quat: q.clone().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0))) };
    };
    for (const o of near(root, 'container', shed, 2.5, g, (l) => /stack/i.test(l))) {
      registerDropTarget(o, {
        accepts: (id) => isWood(id) && id !== 'wood:log',
        label: () => 'Stack it',
        snap: () => slot(),
        onDrop: (_id, _obj, ctx) => { g.placeAction('woodshed', ctxAt(g, ctx?.point ?? shed)); },
        reach: 2.6,
      });
    }
  }
  // ---- the chopping block: stood on end, ready to split
  const blk = anchorW(C, 'chopping_block');
  if (blk) {
    for (const o of near(root, 'block', blk, 0.9, g)) {
      registerDropTarget(o, {
        accepts: (id) => id === 'wood:round' || id === 'wood:half',
        label: () => 'Stand it on the block',
        snap: (_id, _hit, obj) => {
          const top = anchorW(C, 'chopping_block') ?? blk;
          const pc = pieceOf(obj);
          return { pos: top.clone().add(new THREE.Vector3(0, 0.01 + (pc ? pc.len / 2 + 0.01 : 0.15), 0)), quat: new THREE.Quaternion().setFromEuler(new THREE.Euler(0, g.player.yaw, 0)) };
        },
        onDrop: (_id, _obj, ctx) => { g.placeAction('block', ctxAt(g, ctx?.point ?? blk)); },
        sound: 'log_thud',
      });
    }
  }
}

function store(g: any): void {
  const S = g.store, root = S.group as THREE.Object3D;
  const reg = anchorW(S, 'register');
  if (!reg) return;
  for (const o of near(root, 'register', reg, 1.0, g)) {
    registerDropTarget(o, {
      accepts: (_id, obj) => !!obj?.userData.unpaid,
      label: (id) => `Set it on the counter to pay${id ? '' : ''}`,
      snap: (_id, _hit, obj) => {
        // on the counter beside the till, toward the middle of the counter, a little apart from what is there already
        const r = anchorW(S, 'register') ?? reg, c = anchorW(S, 'counter');
        const at = r.clone();
        const toward = c ? c.clone().sub(r).setY(0) : new THREE.Vector3(0, 0, -1);
        if (toward.lengthSq() < 1e-4) toward.set(0, 0, -1);
        toward.normalize();
        const n = countUnpaidNear(g, r, 1.2);
        at.addScaledVector(toward, 0.3 + 0.16 * (n % 4));
        at.addScaledVector(new THREE.Vector3(-toward.z, 0, toward.x), (Math.floor(n / 4) % 2 ? 0.12 : -0.05));
        const p = new THREE.Vector3(), q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, g.player.yaw + Math.PI, 0));
        restPose(at, q, boxOf(obj), p, q, false);
        return { pos: p, quat: q };
      },
      onDrop: (_id, obj) => {
        // it stays on the counter (a real prop), then Gérard rings up everything there
        const p = obj.position.clone(), q = obj.quaternion.clone();
        g.hands.release('place', undefined, { p, q });
        g.placeAction('register', { held: '', point: p, game: g });
      },
    });
  }
}

function countUnpaidNear(g: any, at: THREE.Vector3, r: number): number {
  let n = 0;
  (g.scene as THREE.Scene).traverse((o) => { if (o.userData.unpaid && o.userData.physProp && o.position.distanceTo(at) < r) n++; });
  return n;
}

function truck(g: any): void {
  const T = g.jeep, root = T.root as THREE.Object3D;
  if (!T.loadLog) return;
  registerDropTarget(root, {
    accepts: (id) => isWood(id),
    label: () => 'Load it on the truck bed',
    reach: 2.6,
    onDrop: (_id, obj) => {
      const p = obj.position.clone(), q = obj.quaternion.clone();
      const piece = g.hands.consumeCarried() as WoodPiece | null;
      if (!piece) return;
      g.chop?.group.add(piece.mesh);
      piece.mesh.position.copy(p); piece.mesh.quaternion.copy(q);
      if (!T.loadLog(piece)) {
        piece.spawn(p, q);
        hud.say('<i>No room left on the bed.</i>', 2);
      } else g.sound('place_wood', p, 0.6);
    },
  });
  void findInteractable;
}

const _box = new THREE.Box3();
function boxOf(obj: THREE.Object3D): THREE.Box3 {
  const b = obj.userData.__dragBox as THREE.Box3 | undefined;
  if (b) return b;
  // a rough box for things nobody measured (the hands measure what they carry: see hands.ts)
  _box.setFromCenterAndSize(new THREE.Vector3(), new THREE.Vector3(0.12, 0.12, 0.12));
  return _box;
}
