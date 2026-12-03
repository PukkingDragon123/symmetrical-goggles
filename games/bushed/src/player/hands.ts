// Hands: what the player holds and how they touch the world. Round 7: everything is drag and drop with a visible,
// animated hand.
//   - focus: the interactable under the crosshair (pencilled label, E / LMB to use)
//   - take: LMB (or E) on something you can pick up: the free hand reaches out to the real point you aimed at,
//     closes on it, and it glides into the hand. Keep LMB held and you are dragging it; a quick click keeps it in
//     the hands (kit and food go onto the belt on a click or E, as before)
//   - carry: light things ride in the hands (viewmodel, drawn over the world), one or two hands; while carried, a
//     ghost shows where it would land: a drop target that takes it (green) or a surface within reach (pale).
//     Release LMB (dragging) or click (carrying) there and the hand sets it down: it arcs from the hand, settles with
//     a little give, a sound, and the target does its work (the stove burns it, the counter rings it up...).
//     R + mouse or the wheel turns it in the hands (it lands the way you see it), Q drops it, RMB throws it,
//     B pockets small things
//   - drag:  heavy logs stay physical; a spherical joint ties the near end to a kinematic hand anchor
//   - tools: what the hotbar's selected slot holds (src/ui/inventory/hotbar.ts: 1-5, the wheel; Q drops it);
//     LMB hold = wind-up, release = swing
// Drop targets: registerDropTarget() in src/game/interact.ts; the cabin's (stove, wood box, woodshed, chopping
// block), the store counter, the stash and the truck bed are wired by ./droptargets.ts.
import * as THREE from 'three';
import { physics, RAPIER, GROUP, groups } from '../physics/physics';
import { input } from '../core/input';
import { findInteractable, findDropTarget, dropIdOf, type InteractCtx, type Interactable, type DropTarget } from '../game/interact';
import { WoodPiece } from '../chop/wood';
import { marks } from '../world/marks';
import { heightAt } from '../world/layout';
import { ITEMS, type ToolStats } from '../game/items';
import { isTwoHand } from '../ui/inventory/slots';
import { Ghost, viewToWorld, worldToView, localBounds, restPose, clearOf, startFlight, stepFlight, type Flight } from './drag';
import { installDropTargets } from './droptargets';
import { setHandsWet } from './fp/skin';
import { G } from '../gfx/globals';

export interface ArmsLike {
  object: THREE.Object3D;
  setHeld(kind: string, obj?: THREE.Object3D, opts?: unknown): void;
  play(action: string, opts?: unknown): void;
  update(dt: number, s: Record<string, number | boolean>): void;
  socket(hand: 'L' | 'R'): THREE.Object3D;
  onEvent(cb: (e: string) => void): void;
  turnHeld?(dyaw: number, dpitch: number): void;
  retarget?(world: THREE.Vector3): void;
  readonly busy?: boolean;
}

export interface HandsGame {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  view: THREE.Scene;
  viewCam: THREE.PerspectiveCamera;
  player: { pos: THREE.Vector3; burden: number; speed: number; sprinting: boolean; crouch: boolean; pitch: number; yaw: number; addShake(a: number): void; lookLocked?: boolean; reachLean?: number };
  arms: ArmsLike | null;
  stamina: () => number;
  spendStamina: (a: number) => void;
  sound: (id: string, pos?: THREE.Vector3, vol?: number, rate?: number) => void;
  swing: (tool: ToolStats, charge: number, origin: THREE.Vector3, dir: THREE.Vector3, swingDir: THREE.Vector3) => void;
  toolModel: (itemId: string) => THREE.Object3D | null;
  useItem: (itemId: string, target: { obj: THREE.Object3D | null; point: THREE.Vector3 | null }) => boolean;
  hint: (text: string) => void;
  owns: (itemId: string) => boolean;
  game: any;
}

interface CarryState {
  kind: 'carry'; obj: THREE.Object3D; piece?: WoodPiece; mass: number; two: boolean; restore: () => void; offset: THREE.Matrix4;
  /** LMB has been held since the grab: letting go sets it down */
  dragging: boolean;
  /** drag-and-drop id (ITEMS id, wood:<kind>, prop) */
  id: string;
  /** its bounds in its own frame */
  box: THREE.Box3;
  /** seconds carried */
  t: number;
}
type Held =
  | { kind: 'none' }
  | { kind: 'tool'; item: string; obj: THREE.Object3D | null }
  | { kind: 'item'; item: string; obj: THREE.Object3D | null }
  | CarryState
  | { kind: 'drag'; obj: THREE.Object3D; piece: WoodPiece; anchor: RAPIER.RigidBody; joint: RAPIER.ImpulseJoint };

/** the hand going out to take something */
interface Reach { obj: THREE.Object3D; it: Interactable; point: THREE.Vector3; t: number; contact: number; down: boolean; key: boolean; from: THREE.Vector3 }
/** where letting go would put the carried thing */
interface Aim { kind: 'target' | 'surface'; p: THREE.Vector3; q: THREE.Quaternion; target: { obj: THREE.Object3D; t: DropTarget } | null; point: THREE.Vector3; label: string; into: boolean }
/** a thing on its way from the hand to where it lands */
interface Placing { f: Flight; aim: Aim | null; mode: 'target' | 'surface' | 'drop' | 'throw'; v: THREE.Vector3 }

const _o = new THREE.Vector3(), _d = new THREE.Vector3(), _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _m4 = new THREE.Matrix4();
const NO_HIT = 0xffff & ~GROUP.PLAYER & ~GROUP.HELD & ~GROUP.DEBRIS & ~GROUP.CREATURE;
const USE_WHILE_CARRYING = ['door', 'drawer', 'npc', 'board', 'paper', 'register', 'switch', 'vehicle', 'bed', 'seat', 'stove', 'container', 'block', 'custom'];

export class Hands {
  held: Held = { kind: 'none' };
  focus: { obj: THREE.Object3D; label: string; point: THREE.Vector3 } | null = null;
  charge = 0;
  charging = false;
  /** the hand is reaching for something (drag and drop) */
  reach: Reach | null = null;
  /** something is on its way from the hand to where it lands */
  placing: Placing | null = null;
  /** what letting go would do right now (null: nothing valid under the crosshair) */
  aim: Aim | null = null;
  /** the next grab should carry the thing in the hands rather than pocket it (set while LMB is held) */
  wantCarry = false;
  private swingT = -1;
  private swingStats: { tool: ToolStats; charge: number } | null = null;
  private ray = new THREE.Raycaster();
  private g: HandsGame;
  private lastDrag: THREE.Vector3 | null = null;
  private ghost = new Ghost();
  private hits: THREE.Intersection[] = [];
  private lastMode = '';
  private hintT = 0;
  /** objects the interaction ray should test (scene by default) */
  targets: THREE.Object3D[] = [];

  constructor(g: HandsGame) {
    this.g = g;
    g.arms?.onEvent((e) => { if (e === 'impact') this.impact(); });
    // the hands look after themselves when the game leaves walking (the truck, a cutscene, sleep)
    const game = g.game as { updaters?: ((dt: number) => void)[] } | undefined;
    game?.updaters?.push((dt) => this.always(dt));
  }

  get heldItem(): string {
    const h = this.held;
    return h.kind === 'tool' || h.kind === 'item' ? h.item : h.kind === 'carry' && h.piece ? 'wood' : h.kind === 'drag' ? 'log' : '';
  }

  get busy(): boolean { return this.held.kind === 'carry' || this.held.kind === 'drag' || !!this.placing; }

  private ctx(point: THREE.Vector3): InteractCtx { return { held: this.heldItem, point, game: this.g.game }; }

  equip(item: string | null): void {
    // the phone is in the hand: what to hold comes back when it is put away
    if (this.phone) { this.phone.prev = item; return; }
    if (this.busy) return;
    this.cancelReach();
    this.clearHeldVisual();
    if (!item) { this.held = { kind: 'none' }; this.g.arms?.setHeld('none'); return; }
    const def = ITEMS[item];
    const obj = this.g.toolModel(item);
    if (def?.tool) {
      this.held = { kind: 'tool', item, obj };
      const k = def.tool.kind === 'splitter' ? 'axe' : def.tool.kind;
      this.g.arms?.setHeld(k, obj ?? undefined);
    } else {
      this.held = { kind: 'item', item, obj };
      // big things (a firewood bundle, a coal sack, the toolbox) ride across both forearms
      this.g.arms?.setHeld(isTwoHand(item) ? 'two_hand' : item === 'flashlight' ? 'flashlight' : item === 'beer' ? 'bottle' : item === 'jerky' ? 'jerky' : 'item', obj ?? undefined);
    }
    this.charging = false; this.charge = 0;
    this.g.sound('equip', undefined, 0.5);
  }

  private clearHeldVisual(): void {
    const h = this.held;
    if ((h.kind === 'tool' || h.kind === 'item') && h.obj) h.obj.removeFromParent();
  }

  /**
   * Pick up a world object into the hands (called by WoodPiece / prop interactables at the moment the fingers close;
   * the reach itself is startReach). Second argument: the wood piece, or options { piece?, mass?, drag? } where
   * drag = true means LMB is being held (letting go sets it down).
   */
  grab(obj: THREE.Object3D, pieceOrOpts?: WoodPiece | { piece?: WoodPiece; mass?: number; drag?: boolean }, massArg?: number): void {
    if (this.busy) return;
    const opts = pieceOrOpts && !(pieceOrOpts instanceof WoodPiece) ? pieceOrOpts : null;
    const piece = opts ? opts.piece : (pieceOrOpts as WoodPiece | undefined);
    const mass = massArg ?? opts?.mass ?? piece?.mass ?? 5;
    if (piece && piece.body && mass > 32) return this.startDrag(obj, piece);
    this.clearHeldVisual();
    const g = this.g;
    const parent = obj.parent;
    // where it is on screen right now: it glides from there into the hands
    const from = obj.parent ? worldToView(obj, g.camera, g.viewCam, new THREE.Matrix4()) : null;
    const box = localBounds(obj);
    obj.userData.__dragBox = box;
    if (piece) physics.unsync(piece.body!), piece.despawn();
    const two = mass > 6 || (typeof obj.userData.itemId === 'string' && isTwoHand(obj.userData.itemId)) || Math.max(box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z) > 0.55;
    const off = new THREE.Matrix4();
    if (two) off.compose(new THREE.Vector3(0, -0.42, -0.62 - Math.min(0.2, (piece?.r ?? 0.1))), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, Math.PI / 2)), new THREE.Vector3(1, 1, 1));
    else off.compose(new THREE.Vector3(0.24, -0.3, -0.5), new THREE.Quaternion().setFromEuler(new THREE.Euler(0.3, 0.4, 0.1)), new THREE.Vector3(1, 1, 1));
    obj.removeFromParent();
    g.view.add(obj);
    obj.matrixAutoUpdate = true;
    off.decompose(obj.position, obj.quaternion, obj.scale.set(obj.scale.x, obj.scale.y, obj.scale.z));
    this.held = {
      kind: 'carry', obj, piece, mass, two, offset: off, dragging: false, id: dropIdOf(obj), box, t: 0,
      restore: () => { if (!piece && parent) parent.add(obj); },
    };
    g.arms?.setHeld(two ? 'two_hand' : 'item', obj, { from: from ?? undefined, mass });
    if (!this.reach) g.arms?.play('grab');
    g.player.burden = Math.min(0.75, mass / 60);
    this.ghost.set(obj);
    if (opts?.drag) (this.held as CarryState).dragging = true;
    g.sound(piece ? 'wood_pickup' : 'pickup', undefined, 0.6);
  }

  /** the phone in hand (src/phone calls holdPhone): what was held before it */
  private phone: { obj: THREE.Object3D; prev: string | null } | null = null;
  get phoneUp(): boolean { return !!this.phone; }

  /**
   * The phone in one hand, portrait, the thumb by the screen and the other hand free (src/phone positions it; the
   * hand cradles it where it is). null puts it away and gives the hand back what it held. Whatever was being carried
   * is set down first (you can't read a phone with a round of birch in your arms); a tool or an item from the belt is
   * lowered and comes back after.
   */
  holdPhone(obj: THREE.Object3D | null): void {
    const arms = this.g.arms;
    if (obj) {
      if (this.phone) { this.phone.obj = obj; return; }
      this.cancelReach();
      this.charging = false; this.charge = 0; this.swingT = -1; this.swingStats = null;
      if (this.placing) { while (this.placing && !stepFlight(this.placing.f, 1)) { /* land it now */ } this.stepPlacing(0); }
      const h = this.held;
      let prev: string | null = null;
      if (h.kind === 'carry' || h.kind === 'drag') this.release('drop');
      else if (h.kind === 'tool' || h.kind === 'item') { prev = h.item; this.clearHeldVisual(); this.held = { kind: 'none' }; }
      this.phone = { obj, prev };
      arms?.setHeld('phone', obj, { own: false, hand: 'R' });
      return;
    }
    if (!this.phone) return;
    const prev = this.phone.prev;
    this.phone = null;
    arms?.setHeld('none');
    if (prev && this.g.owns(prev)) this.equip(prev);
  }

  /** let go of what is carried: it leaves the hand and falls (never inside a wall) */
  drop(): void {
    const h = this.held;
    if (h.kind === 'carry' && !this.placing) this.placeAt(h, null, 'drop');
    else if (h.kind === 'drag') this.release('drop');
  }

  /**
   * Set what is carried down on a drop target (an Object3D with registerDropTarget, or anything under one) or at a
   * world point (resting on the surface there), with the hand animation, the arc and the snap. Returns false when the
   * target does not take it.
   */
  place(target: THREE.Object3D | THREE.Vector3): boolean {
    const h = this.held;
    if (h.kind !== 'carry' || this.placing) return false;
    const cur = this.carriedWorld(h.obj);
    const p = new THREE.Vector3(), q = new THREE.Quaternion();
    if ((target as THREE.Object3D).isObject3D) {
      const tg = findDropTarget(target as THREE.Object3D, h.id, h.obj);
      if (!tg) return false;
      const at = (target as THREE.Object3D).getWorldPosition(new THREE.Vector3());
      const s = tg.t.snap?.(h.id, at, h.obj) ?? null;
      if (s) { p.copy(s.pos); if (s.quat) q.copy(s.quat); else restPose(s.pos, cur.q, h.box, p, q); } else restPose(at, cur.q, h.box, p, q);
      this.placeAt(h, { kind: 'target', p, q, target: tg, point: at, label: tg.t.label?.(h.id) ?? '', into: !!tg.t.into }, 'target');
      return true;
    }
    restPose(target as THREE.Vector3, cur.q, h.box, p, q);
    this.placeAt(h, { kind: 'surface', p, q, target: null, point: (target as THREE.Vector3).clone(), label: '', into: false }, 'surface');
    return true;
  }

  private startDrag(obj: THREE.Object3D, piece: WoodPiece): void {
    const body = piece.body!;
    // grab the end nearest the player
    const t = body.translation(), r = body.rotation();
    const q = new THREE.Quaternion(r.x, r.y, r.z, r.w);
    const ax = new THREE.Vector3(0, 1, 0).applyQuaternion(q);
    const c = new THREE.Vector3(t.x, t.y, t.z);
    const e1 = c.clone().addScaledVector(ax, piece.len / 2), e2 = c.clone().addScaledVector(ax, -piece.len / 2);
    const near = e1.distanceTo(this.g.player.pos) < e2.distanceTo(this.g.player.pos) ? 1 : -1;
    const localEnd = new THREE.Vector3(0, (near * piece.len) / 2 * 0.92, 0);
    const handW = this.handAnchorWorld();
    const anchor = physics.world.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(handW.x, handW.y, handW.z));
    const jd = RAPIER.JointData.spherical({ x: 0, y: 0, z: 0 }, { x: localEnd.x, y: localEnd.y, z: localEnd.z });
    const joint = physics.world.createImpulseJoint(jd, anchor, body, true);
    body.setAngularDamping(2.5);
    this.held = { kind: 'drag', obj, piece, anchor, joint };
    this.g.arms?.setHeld('log');
    this.g.player.burden = THREE.MathUtils.clamp(piece.mass / 300, 0.25, 0.85);
    this.g.sound('log_lift', handW, 0.7);
  }

  private handAnchorWorld(): THREE.Vector3 {
    const cam = this.g.camera;
    const f = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion); f.y = 0; f.normalize();
    return this.g.player.pos.clone().addScaledVector(f, 0.9).add(new THREE.Vector3(0, 0.75, 0));
  }

  /** world transform of a carried (viewmodel) object, as it appears on screen */
  private carriedWorld(obj: THREE.Object3D): { p: THREE.Vector3; q: THREE.Quaternion } {
    const p = new THREE.Vector3(), q = new THREE.Quaternion();
    if (obj.parent === this.g.view || this.isInView(obj)) viewToWorld(obj, this.g.camera, this.g.viewCam, p, q);
    else { obj.updateWorldMatrix(true, false); obj.matrixWorld.decompose(p, q, new THREE.Vector3()); }
    return { p, q };
  }

  private isInView(obj: THREE.Object3D): boolean {
    for (let o: THREE.Object3D | null = obj; o; o = o.parent) if (o === this.g.view) return true;
    return false;
  }

  /**
   * Let go of what we carry: drop where it is, place at a surface point (or an exact pose), or throw. Works whether
   * the thing is still in the hands (viewmodel) or already set down in the world by the drag and drop flight.
   */
  release(mode: 'drop' | 'place' | 'throw', at?: THREE.Vector3, pose?: { p: THREE.Vector3; q: THREE.Quaternion }): void {
    const h = this.held;
    if (h.kind === 'drag') {
      this.lastDrag = null;
      physics.world.removeImpulseJoint(h.joint, true);
      physics.world.removeRigidBody(h.anchor);
      h.piece.body?.setAngularDamping(0.25);
      this.g.sound('log_thud', h.piece.mesh.position, 0.6);
    } else if (h.kind === 'carry') {
      const { p, q } = this.carriedWorld(h.obj);
      h.obj.removeFromParent();
      if (pose) { p.copy(pose.p); q.copy(pose.q); }
      else if (mode === 'place' && at) {
        // stand rounds on end, lay logs flat, keep the yaw
        const yaw = this.g.player.yaw;
        if (h.piece && (h.piece.kind === 'round' || h.piece.kind === 'half')) {
          q.setFromEuler(new THREE.Euler(0, yaw, 0));
          p.copy(at); p.y += h.piece.len / 2 + 0.01;
        } else if (h.piece) {
          q.setFromEuler(new THREE.Euler(0, yaw, Math.PI / 2));
          p.copy(at); p.y += (h.piece.r ?? 0.1) + 0.01;
        } else restPose(at, q, h.box, p, q);
      } else {
        // dropped or thrown from the hands: never from inside a wall
        const eye = this.g.camera.getWorldPosition(_o);
        clearOf(eye, p, Math.min(0.3, h.box.getSize(_p).length() * 0.35), p);
      }
      const v = new THREE.Vector3();
      if (mode === 'throw') v.set(0, 0, -1).applyQuaternion(this.g.camera.quaternion).multiplyScalar(Math.max(2, 9 - h.mass * 0.4)).add(new THREE.Vector3(0, 1.5, 0));
      if (h.piece) {
        this.g.game.chop?.group.add(h.obj);
        h.piece.spawn(p, q, v);
      } else {
        h.restore();
        h.obj.position.copy(p); h.obj.quaternion.copy(q);
        (h.obj.userData.onRelease as ((p: THREE.Vector3, q: THREE.Quaternion, v: THREE.Vector3) => void) | undefined)?.(p, q, v);
      }
      this.g.sound(mode === 'place' ? (h.piece ? 'place_wood' : soundOf(h.id)) : 'drop', p, mode === 'place' ? 0.55 : 0.5);
    } else return;
    this.endCarry();
    this.g.arms?.setHeld('none');
    if (!this.placing && mode !== 'place') this.g.arms?.play('drop');
  }

  private endCarry(): void {
    this.held = { kind: 'none' };
    this.g.player.burden = 0;
    this.aim = null;
    this.ghost.set(null);
    this.placing = null;
    if (this.g.player.lookLocked) this.g.player.lookLocked = false;
  }

  /** take a carried wood piece away (stacking, burning, selling) */
  consumeCarried(): WoodPiece | null {
    const h = this.held;
    if (h.kind !== 'carry') return null;
    h.obj.removeFromParent();
    if (this.placing) h.obj.scale.copy(this.placing.f.s0);
    this.endCarry();
    this.g.arms?.setHeld('none');
    return h.piece ?? null;
  }

  private impact(): void {
    if (!this.swingStats) return;
    const cam = this.g.camera;
    const dir = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion);
    const swingDir = dir.clone().add(new THREE.Vector3(0, -0.6 * (this.g.player.pitch < -0.3 ? 1.6 : 0.6), 0)).normalize();
    this.g.swing(this.swingStats.tool, this.swingStats.charge, cam.position.clone(), dir, swingDir);
    this.swingStats = null;
  }

  // ---------------------------------------------------------------------------------------------- taking
  /** the hand goes out to the thing; it is taken when the fingers close on it */
  private startReach(obj: THREE.Object3D, it: Interactable, point: THREE.Vector3, key: boolean): void {
    const g = this.g;
    if (this.reach || this.busy) return;
    // the axe and the rifle are two-handed: put them away first (the hotbar keeps the slot)
    const h = this.held;
    if (h.kind === 'tool' || (h.kind === 'item' && isTwoHand(h.item))) this.equip(null);
    const dist = point.distanceTo(g.camera.getWorldPosition(_o));
    this.reach = { obj, it, point: point.clone(), t: 0, contact: 0.3 + Math.min(0.12, dist * 0.05), down: !key, key, from: g.player.pos.clone() };
    g.arms?.play('grab', { target: point, space: 'world' });
    // lean toward things at the edge of reach
    if (dist > 1.2) g.player.reachLean = Math.min(1, (dist - 1.2) / 0.9);
  }

  private cancelReach(): void { if (this.reach) { this.reach = null; this.wantCarry = false; this.g.player.reachLean = 0; } }

  private stepReach(dt: number): void {
    const R = this.reach!;
    R.t += dt;
    if (R.down && !input.held('Mouse0')) R.down = false;
    // walked away, or it is gone (someone else took it, it was a one-off)
    let root: THREE.Object3D = R.obj; while (root.parent) root = root.parent;
    if (!(root as THREE.Scene).isScene || R.from.distanceTo(this.g.player.pos) > 1.2) { this.cancelReach(); return; }
    // the hand keeps going for the thing as you walk or turn
    this.g.arms?.retarget?.(R.point);
    if (R.t < R.contact) return;
    this.reach = null;
    this.g.player.reachLean = 0;
    // fingers close on it: kit and food go on the belt (a click, or E), anything held on to is carried
    this.wantCarry = R.down;
    const f = findInteractable(R.obj);
    if (f) f.it.use(this.ctx(R.point));
    this.wantCarry = false;
    const h = this.held;
    if (h.kind === 'carry') h.dragging = R.down && input.held('Mouse0');
  }

  // ---------------------------------------------------------------------------------------------- aiming a drop
  /** what letting go would do: a drop target that takes it, or a surface within reach (ghost + label) */
  private computeAim(h: CarryState, origin: THREE.Vector3, dir: THREE.Vector3): Aim | null {
    const g = this.g;
    // 1. a drop target under the crosshair (or its pick volume just behind the first thing hit: a till's hit box sits
    //    a few centimetres inside the counter clutter)
    let first = -1;
    for (const hit of this.hits) {
      if (!shown(hit.object) || !solid(hit)) continue;
      if (first < 0) first = hit.distance;
      if (hit.distance > first + 0.4) break;
      const tg = findDropTarget(hit.object, h.id, h.obj);
      if (tg) {
        if (hit.distance > (tg.t.reach ?? 2.4)) break;
        const cur = this.carriedWorld(h.obj);
        const s = tg.t.snap?.(h.id, hit.point, h.obj) ?? null;
        const p = new THREE.Vector3(), q = new THREE.Quaternion();
        if (s) { p.copy(s.pos); q.copy(s.quat ?? cur.q); if (!s.quat) restPose(s.pos, cur.q, h.box, p, q); }
        else restPose(hit.point, cur.q, h.box, p, q);
        return { kind: 'target', p, q, target: tg, point: hit.point.clone(), label: tg.t.label?.(h.id) ?? 'Set it here', into: !!tg.t.into };
      }
    }
    // 2. a surface you could set it on (the physics world: floors, tables, shelves, the ground)
    let hit: { point: THREE.Vector3; normal: THREE.Vector3 } | null = physics.ready ? physics.ray(origin, dir, 3.2, NO_HIT) : null;
    // nothing solid in the physics world there (a surface with no collider): the visible surface will do
    if (!hit) {
      for (const h3 of this.hits) {
        if (h3.distance > 2.7) break;
        const o3 = h3.object as THREE.Mesh;
        if (!shown(o3) || !solid(h3) || (o3 as unknown as THREE.InstancedMesh).isInstancedMesh || !h3.face) continue;
        const n3 = _d.copy(h3.face.normal).transformDirection(o3.matrixWorld);
        if (n3.y > 0.68) { hit = { point: h3.point.clone(), normal: n3.clone() }; break; }
      }
    }
    // outdoors, the ground itself: march the eye ray against the terrain height (a streamed heightfield patch can be
    // missing for a frame or two under a fresh spot), then drop a short ray from there onto whatever lies on it
    if (!hit && !g.game?.indoors) {
      // the ground under your own feet counts too (yards and paths are built up over the raw terrain)
      const gp = groundAlong(origin, dir, 3.2, g.player.pos.y - 0.02);
      if (gp) {
        const top = physics.ready ? physics.ray(_p.copy(gp.point).add(_d.set(0, 0.6, 0)), _d.set(0, -1, 0), 1.3, NO_HIT) : null;
        hit = top && top.normal.y > 0.68 ? { point: top.point, normal: top.normal } : gp;
      }
    }
    if (!hit || hit.normal.y < 0.68) return null;
    // within a step and a lean of where you stand
    if (Math.hypot(hit.point.x - g.player.pos.x, hit.point.z - g.player.pos.z) > 1.8) return null;
    const cur = this.carriedWorld(h.obj);
    const p = new THREE.Vector3(), q = new THREE.Quaternion();
    if (h.piece && (h.piece.kind === 'round' || h.piece.kind === 'half') && this.uprightRound(cur.q)) {
      q.setFromEuler(new THREE.Euler(0, g.player.yaw, 0));
      restPose(hit.point, q, h.box, p, q, false);
    } else restPose(hit.point, cur.q, h.box, p, q);
    return { kind: 'surface', p, q, target: null, point: hit.point, label: 'Set it down', into: false };
  }

  /** a round carried roughly upright stands on end */
  private uprightRound(q: THREE.Quaternion): boolean { return Math.abs(_p.set(0, 1, 0).applyQuaternion(q).y) > 0.5; }

  /** let go at the aim: the thing arcs from the hand to where it lands */
  private placeAt(h: CarryState, aim: Aim | null, mode: 'target' | 'surface' | 'drop' | 'throw'): void {
    const g = this.g;
    const cur = this.carriedWorld(h.obj);
    // into the world at its on-screen pose
    h.obj.removeFromParent();
    g.scene.add(h.obj);
    h.obj.matrixAutoUpdate = true;
    h.obj.position.copy(cur.p); h.obj.quaternion.copy(cur.q);
    this.ghost.hide();
    let p1: THREE.Vector3, q1: THREE.Quaternion;
    const v = new THREE.Vector3();
    if (aim) { p1 = aim.p; q1 = aim.q; }
    else {
      // a drop or a throw: a short move out of the hands, then physics; never from inside a wall
      const eye = g.camera.getWorldPosition(new THREE.Vector3());
      p1 = cur.p.clone().add(_d.set(0, -0.05, -0.12).applyQuaternion(g.camera.quaternion));
      clearOf(eye, p1, Math.min(0.3, h.box.getSize(_p).length() * 0.35), p1);
      q1 = cur.q.clone();
      if (mode === 'throw') v.set(0, 0, -1).applyQuaternion(g.camera.quaternion).multiplyScalar(Math.max(2, 9 - h.mass * 0.4)).add(_d.set(0, 1.5, 0));
    }
    const f = startFlight(h.obj, cur.p, cur.q, p1, q1, !!aim?.into);
    if (!aim) f.dur = 0.08;
    this.placing = { f, aim, mode, v };
    g.arms?.setHeld('none', undefined, { instant: true });
    if (aim) g.arms?.play('place', { target: aim.p, space: 'world' });
    else g.arms?.play('drop');
  }

  private stepPlacing(dt: number): void {
    const P = this.placing!, h = this.held;
    if (h.kind !== 'carry') { this.placing = null; return; }
    if (!stepFlight(P.f, dt)) return;
    const g = this.g;
    const obj = h.obj;
    const aim = P.aim;
    if (aim?.target) {
      // the target does its work while the hands still count it as carried (consumeCarried / release work)
      const tg = aim.target;
      if (tg.t.sound) g.sound(tg.t.sound, aim.p, 0.6);
      let took: void | boolean = undefined;
      try { took = tg.t.onDrop(h.id, obj, { point: aim.point, obj, game: g.game }); } catch (e) { console.error(e); }
      if (P.f.into) obj.scale.copy(P.f.s0);
      // the target left it to us (or said no): it stays where it landed
      if (this.held.kind === 'carry' && this.held.obj === obj) this.release('place', undefined, { p: obj.position.clone(), q: obj.quaternion.clone() });
      else { this.placing = null; this.aim = null; this.ghost.set(null); }
      void took;
      return;
    }
    if (P.mode === 'surface' && aim) { this.release('place', undefined, { p: obj.position.clone(), q: obj.quaternion.clone() }); return; }
    // dropped / thrown
    const mass = h.mass, piece = h.piece;
    this.release(P.mode === 'throw' ? 'throw' : 'drop', undefined, { p: obj.position.clone(), q: obj.quaternion.clone() });
    void mass; void piece;
  }

  // ---------------------------------------------------------------------------------------------- per frame
  /** every frame, whatever the mode: the hands let go cleanly when you get in the truck, sleep, or a cutscene starts */
  private always(dt: number): void {
    const g = this.g, mode = g.game?.mode as string | undefined;
    this.ghost.update(dt, g.scene);
    // rain on the hands and sleeves (outdoors only)
    setHandsWet(g.game?.indoors ? 0 : (G.uWet?.value ?? 0));
    this.skinFill();
    if (mode && mode !== this.lastMode) {
      const was = this.lastMode;
      this.lastMode = mode;
      // the truck and sleep take the hands; a cutscene or a conversation only hides them (the carried thing rides
      // with the arms, so it is hidden too and still in the hands afterwards)
      if ((mode === 'drive' || mode === 'sleep') && was === 'walk') this.leaveWalk(mode);
      else if (mode !== 'walk') { this.cancelReach(); this.charging = false; this.charge = 0; }
    }
    if (this.placing && mode !== 'walk') this.stepPlacing(dt);
  }

  /**
   * The viewmodel is lit by its own two lights (game.ts: a hemisphere and a key that follows the sun, dimmed indoors);
   * indoors and at night that leaves the hands much darker than the world around them. A neutral fill tops the
   * viewmodel's light up to a steady level so the skin reads the same in the cabin, the store, daylight and dusk.
   */
  private fill: THREE.DirectionalLight | null = null;
  private skinFill(): void {
    const v = this.g.view;
    if (!this.fill) { this.fill = new THREE.DirectionalLight(0xfff1e2, 0); this.fill.name = 'skin_fill'; this.fill.position.set(-0.3, 0.7, 0.6); v.add(this.fill); }
    let lvl = 0;
    for (const c of v.children) {
      const l = c as THREE.Light;
      if (!l.isLight || l === this.fill || (l as THREE.PointLight).isPointLight) continue;
      const lum = l.color.r * 0.3 + l.color.g * 0.59 + l.color.b * 0.11;
      lvl += l.intensity * lum * ((l as THREE.HemisphereLight).isHemisphereLight ? 0.55 : 1);
    }
    this.fill.intensity += (THREE.MathUtils.clamp(1.25 - lvl, 0, 1.0) - this.fill.intensity) * 0.1;
  }

  /** leaving walk mode with something in the hands: wood goes on the truck bed (or at your feet), goods are set down */
  private leaveWalk(mode: string): void {
    this.cancelReach();
    this.charging = false; this.charge = 0;
    const h = this.held, g = this.g;
    if (this.placing) { while (this.placing && !stepFlight(this.placing.f, 1)) { /* finish now */ } this.stepPlacing(0); }
    if (h.kind === 'drag') { this.release('drop'); return; }
    if (h.kind !== 'carry') return;
    const truck = g.game?.jeep as { loadLog?(p: WoodPiece): boolean } | null;
    if (mode === 'drive' && h.piece && truck?.loadLog) {
      const piece = this.consumeCarried();
      if (piece && truck.loadLog(piece)) { g.sound('place_wood', undefined, 0.6); return; }
      if (piece) { g.game.chop?.group.add(piece.mesh); const at = g.player.pos.clone(); at.y += 0.4; piece.spawn(at, new THREE.Quaternion()); }
      return;
    }
    // set it down at your feet (on the ground, clear of the truck)
    const foot = g.player.pos.clone().add(_d.set(0, 0, -0.5).applyAxisAngle(_p.set(0, 1, 0), g.player.yaw));
    const down = physics.ready ? physics.ray(foot.clone().add(_p.set(0, 1.2, 0)), _d.set(0, -1, 0), 3, NO_HIT) : null;
    if (down) this.release('place', down.point); else this.release('drop');
  }

  update(dt: number): void {
    const g = this.g, cam = g.camera;
    // slot keys and the wheel: the hotbar (game.hotbar.control) equips through equip()

    // focus ray
    const origin = cam.getWorldPosition(_o).clone(), dir = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion);
    this.ray.set(origin, dir);
    this.ray.far = 3;
    this.focus = null;
    this.hits.length = 0;
    this.ray.intersectObjects(this.targets.length ? this.targets : [g.scene], true, this.hits);
    let surface: THREE.Vector3 | null = null;
    let first = -1;
    let offerTo: THREE.Object3D | null = null; // r8-qa: the creature food is held out to (set on LMB below)
    for (const h of this.hits) {
      if (!shown(h.object) || !solid(h)) continue;
      if (!surface) surface = h.point.clone();
      // look a hand's depth past the first thing hit: invisible ray stand-ins (a building's collider boxes), grass
      // and decals sit flush with what is on them and must not hide it
      if (first < 0) first = h.distance;
      if (h.distance > first + 0.3 && h.distance > 0.2) break;
      const f = findInteractable(h.object);
      if (f) {
        const reach = f.it.reach ?? 2.2;
        if (h.distance <= reach) {
          const label = f.it.label(this.ctx(h.point));
          this.focus = { obj: f.obj, label, point: h.point.clone() };
        }
        break;
      }
    }
    installDropTargets(g.game);
    // the phone is up: its own controls have the mouse
    if (this.phone) { this.aim = null; this.ghost.hide(); return; }

    // something on its way out of the hands
    if (this.placing) { this.stepPlacing(dt); return; }
    // the hand going out to take something
    if (this.reach) { this.stepReach(dt); return; }

    const h = this.held;
    // carrying
    if (h.kind === 'carry') {
      h.t += dt;
      // turning it in the hands: R + mouse, or the wheel
      const turning = input.held('KeyR');
      g.player.lookLocked = turning;
      if (turning) { g.arms?.turnHeld?.(input.mouseDX * 0.008, input.mouseDY * 0.006); input.mouseDX = 0; input.mouseDY = 0; }
      if (input.wheel) g.arms?.turnHeld?.(Math.sign(input.wheel) * 0.35, 0);
      g.spendStamina(dt * h.mass * 0.0006);
      const aim = this.aim = this.computeAim(h, origin, dir);
      this.ghost.show(aim?.p ?? null, aim?.q ?? null, aim ? (aim.into ? 'into' : aim.kind) : 'surface');
      const pid = h.obj.userData.itemId as string | undefined;
      const focusIt = this.focus ? findInteractable(this.focus.obj) : null;
      const useFocus = focusIt && focusIt.it.kind !== 'pickup' && USE_WHILE_CARRYING.includes(focusIt.it.kind) && (!aim || aim.kind === 'surface') && !aim?.target;
      // RMB throws (held on to with LMB too); a heavy round or a crate is too much to throw: say so, keep it
      if (input.pressed('Mouse2')) {
        if (h.mass < 15) { h.dragging = false; this.placeAt(h, null, 'throw'); return; }
        const now = performance.now();
        if (now - this.hintT > 2500) { this.hintT = now; g.hint('Too heavy to throw. Q drops it'); }
      }
      if (h.dragging) {
        // dragging: letting go sets it down where the ghost is; over nothing it stays in the hands
        if (!input.held('Mouse0')) {
          h.dragging = false;
          if (aim) { this.placeAt(h, aim, aim.kind); return; }
          if (useFocus) { focusIt!.it.use(this.ctx(this.focus!.point)); return; }
          const now = performance.now();
          if (now - this.hintT > 4000) { this.hintT = now; g.hint('Nowhere to set it there. Click on a surface to set it down, Q to drop it'); }
        }
        if (input.pressed('KeyQ')) { this.placeAt(h, null, 'drop'); return; }
        return;
      }
      if (input.pressed('KeyQ')) { this.placeAt(h, null, 'drop'); return; }
      if (input.pressed('KeyB') && !h.piece && pid && ITEMS[pid]?.pocket) {
        h.obj.removeFromParent();
        this.endCarry();
        this.g.arms?.setHeld('none');
        this.g.game.pocket?.(pid, h.obj);
        return;
      }
      if (input.pressed('KeyE') && useFocus) { focusIt!.it.use(this.ctx(this.focus!.point)); return; }
      // r8-qa: E at the till with the goods still in your hands pays for them (the counter's drop target used to win the
      // aim, so E did nothing there and only a click on the counter then E on the till worked)
      if (input.pressed('KeyE') && focusIt?.it.kind === 'register' && h.obj.userData.unpaid) { focusIt.it.use(this.ctx(this.focus!.point)); return; }
      if (input.pressed('Mouse0')) {
        if (aim) { this.placeAt(h, aim, aim.kind); return; }
        if (useFocus) { focusIt!.it.use(this.ctx(this.focus!.point)); return; }
      }
      return;
    }
    this.aim = null;
    if (h.kind === 'drag') {
      const a = this.handAnchorWorld();
      h.anchor.setNextKinematicTranslation({ x: a.x, y: a.y, z: a.z });
      // the far end gouges a drag mark through the litter
      const b = h.piece.body;
      if (b) {
        const t = b.translation(), r = b.rotation();
        const ax = new THREE.Vector3(0, 1, 0).applyQuaternion(new THREE.Quaternion(r.x, r.y, r.z, r.w));
        const c = new THREE.Vector3(t.x, t.y, t.z);
        const e1 = c.clone().addScaledVector(ax, h.piece.len / 2), e2 = c.clone().addScaledVector(ax, -h.piece.len / 2);
        const tail = e1.distanceTo(a) > e2.distanceTo(a) ? e1 : e2;
        if (!this.lastDrag || this.lastDrag.distanceTo(tail) > 0.25) {
          if (this.lastDrag) marks.line(2, this.lastDrag.x, this.lastDrag.z, tail.x, tail.z, h.piece.r * 1.2, 0.18);
          this.lastDrag = tail.clone();
        }
        // stuck on something (a door frame, a stump): it pulls free of the hands rather than jittering through it
        if (c.distanceTo(a) > h.piece.len * 0.5 + 1.6) { g.hint('It snagged. Let go and come at it again'); this.release('drop'); return; }
      }
      g.spendStamina(dt * 0.025 * (h.piece.mass / 100));
      if (g.stamina() <= 0.01) { g.hint('Too winded to keep hauling'); this.release('drop'); return; }
      if (input.pressed('KeyQ') || input.pressed('KeyE') || input.pressed('Mouse2') || (!input.held('Mouse0') && this.dragHeldByMouse)) { this.dragHeldByMouse = false; this.release('drop'); }
      return;
    }

    const focusIt = this.focus ? findInteractable(this.focus.obj) : null;
    // E: take what you look at (the hand reaches), or use it
    if (input.pressed('KeyE') && this.focus && focusIt) {
      if (focusIt.it.kind === 'pickup') this.startReach(focusIt.obj, focusIt.it, this.focus.point, true);
      else focusIt.it.use(this.ctx(this.focus.point));
      return;
    }
    if (input.pressed('Mouse2') && this.focus && focusIt?.it.alt) { focusIt.it.alt(this.ctx(this.focus.point)); return; }

    // Q: the held thing leaves the hands as a physics object (game.setDown -> the hotbar's drop)
    if ((h.kind === 'item' || (h.kind === 'tool' && this.swingT < 0 && !this.charging)) && input.pressed('KeyQ')) {
      const at = surface && surface.distanceTo(origin) < 2.6 ? surface : null;
      this.g.game.setDown?.(h.item, at);
      return;
    }

    // tools: charge and swing
    if (h.kind === 'tool') {
      const tool = ITEMS[h.item].tool!;
      if (this.swingT >= 0) {
        this.swingT += dt;
        if (this.swingStats && !g.arms && this.swingT >= tool.swingTime * 0.45) this.impact();
        if (this.swingT > tool.swingTime + 0.25) this.swingT = -1;
      } else if (input.held('Mouse0') && g.stamina() > 0.02 && !(input.pressed('Mouse0') && focusIt && TOOL_USES.includes(focusIt.it.kind))) {
        this.charging = true;
        this.charge = Math.min(1, this.charge + dt / (tool.swingTime * 1.1));
      } else if (this.charging) {
        this.charging = false;
        const c = Math.max(0.2, this.charge);
        this.charge = 0;
        this.swingT = 0;
        this.swingStats = { tool, charge: c * (0.6 + 0.4 * Math.min(1, g.stamina() * 2)) };
        g.spendStamina(tool.stamina * (0.4 + 0.6 * c));
        g.arms?.play('swing', { charge: c });
        g.sound('axe_whoosh', undefined, 0.3 + c * 0.4, 0.9 + c * 0.2);
      }
      if (input.pressed('Mouse0') && focusIt && TOOL_USES.includes(focusIt.it.kind)) {
        // tools don't swing at doors and NPCs: use them instead
        this.charging = false; this.charge = 0;
        focusIt.it.use(this.ctx(this.focus!.point));
      }
      return;
    }

    // items: LMB uses them (eat, drink, offer, toggle); LMB on something to take reaches for it with the free hand
    if (h.kind === 'item') {
      if (input.pressed('Mouse0')) {
        if (focusIt && focusIt.it.kind === 'pickup') { this.startReach(focusIt.obj, focusIt.it, this.focus!.point, false); return; }
        if (this.focus && focusIt) {
          if (!g.useItem(h.item, { obj: focusIt.obj, point: this.focus.point })) focusIt.it.use(this.ctx(this.focus.point));
        } else if (ITEMS[h.item]?.food && (offerTo = heldOutTo(g.game, this.hits, origin, dir))) {
          // r8-qa: food held out to a creature (the hound, bigfoot...: they aren't interactables, so LMB always ate it
          // and the prologue's "hold the jerky out" could never finish). Refused, it stays in the hand.
          const offer = { item: h.item, obj: offerTo, taken: false };
          g.game.events?.emit('offer', offer);
          if (offer.taken) { g.game.take(h.item); g.arms?.play('offer', { target: offerTo.getWorldPosition(new THREE.Vector3()) } as never); if (!g.owns(h.item)) this.equip(null); }
        } else g.useItem(h.item, { obj: null, point: null });
      }
      return;
    }

    // empty hands: LMB takes things (hold to drag), uses everything else
    if (input.pressed('Mouse0') && this.focus && focusIt) {
      if (focusIt.it.kind === 'pickup') {
        // a log too heavy to lift: hold LMB to haul it by the near end
        const wp = focusIt.obj.userData.woodPiece as WoodPiece | undefined;
        if (wp && wp.mass > 32) { focusIt.it.use(this.ctx(this.focus.point)); this.dragHeldByMouse = this.held.kind === 'drag'; return; }
        this.startReach(focusIt.obj, focusIt.it, this.focus.point, false);
      } else focusIt.it.use(this.ctx(this.focus.point));
    }
  }
  private dragHeldByMouse = false;

  /** label for the crosshair hint */
  get label(): string {
    const h = this.held;
    if (this.phone) return '';
    if (this.placing) return '';
    if (this.reach) return '';
    if (h.kind === 'drag') return this.dragHeldByMouse ? 'Let go of LMB to drop it' : 'Q  let go';
    if (h.kind === 'carry') {
      const a = this.aim;
      const verb = h.dragging ? 'Release' : 'Click';
      if (a) return `${verb}  ${a.label.charAt(0).toLowerCase()}${a.label.slice(1)}     R  turn     Q  drop`;
      if (this.focus) { const f = findInteractable(this.focus.obj); if (f && f.it.kind !== 'pickup' && USE_WHILE_CARRYING.includes(f.it.kind)) return f.it.label(this.ctx(this.focus.point)); }
      const pid = h.obj.userData.itemId as string | undefined;
      const pocket = !h.piece && pid && ITEMS[pid]?.pocket ? '     B  pocket' : '';
      return h.mass < 15 ? `R  turn     Q  drop     RMB  throw${pocket}` : 'Q  drop';
    }
    const f = this.focus ? findInteractable(this.focus.obj) : null;
    if (f?.it.kind === 'pickup' && this.focus?.label && h.kind !== 'tool') return `${this.focus.label}     (hold to drag)`;
    return this.focus?.label ?? '';
  }

  /** pocket / unpocket the held item; returns the item id that was stowed */
  stow(): string | null {
    const h = this.held;
    if (h.kind === 'item' || h.kind === 'tool') { const it = h.item; this.equip(null); return it; }
    return null;
  }
}

/**
 * A hit the hands should take notice of: not the air around the eye (dust motes, breath and rain particles, sprites,
 * anything closer than a few centimetres), only real surfaces.
 */
const AIRY = /dust|mote|puff|debris|rain|snow|spark|particle|breath|fly|insect|smoke|fog|mist|beam/i;
function solid(h: THREE.Intersection): boolean {
  if (h.distance < 0.12) return false;
  const o = h.object as THREE.Object3D & { isPoints?: boolean; isSprite?: boolean; isLine?: boolean };
  if (o.isPoints || o.isSprite || o.isLine) return false;
  for (let p: THREE.Object3D | null = o; p; p = p.parent) if (AIRY.test(p.name)) return false;
  return true;
}

/** where a ray first meets the terrain surface (heightAt), with the terrain's normal there */
export function groundAlong(o: THREE.Vector3, d: THREE.Vector3, max: number, floorY = -Infinity): { point: THREE.Vector3; normal: THREE.Vector3 } | null {
  const gh = (x: number, z: number) => Math.max(heightAt(x, z), floorY);
  let prev = 0;
  for (let t = 0.2; t <= max; t += 0.05) {
    const x = o.x + d.x * t, y = o.y + d.y * t, z = o.z + d.z * t;
    if (y <= gh(x, z)) {
      // refine between the last step above and this one
      let a = prev, b = t;
      for (let i = 0; i < 8; i++) { const m = (a + b) / 2; if (o.y + d.y * m <= gh(o.x + d.x * m, o.z + d.z * m)) b = m; else a = m; }
      const px = o.x + d.x * b, pz = o.z + d.z * b, e = 0.15;
      const n = new THREE.Vector3(gh(px - e, pz) - gh(px + e, pz), 2 * e, gh(px, pz - e) - gh(px, pz + e)).normalize();
      return { point: new THREE.Vector3(px, gh(px, pz), pz), normal: n };
    }
    prev = t;
  }
  return null;
}

/**
 * r8-qa: the creature food is held out to (critters.ts's offer listener decides whether it takes it): one the focus
 * ray hit, else one standing right in front of you (skinned bodies are not reliably hit by the ray)
 */
function heldOutTo(game: any, hits: THREE.Intersection[], origin: THREE.Vector3, dir: THREE.Vector3): THREE.Object3D | null {
  const c = game?.critters;
  if (!c) return null;
  const bodies: THREE.Object3D[] = [c.hound, c.bigfoot, c.granny, c.gumberoo, ...(c.extra ?? [])].map((x) => x?.object).filter(Boolean);
  const roots = [...bodies, c.wildlife?.object, c.dingbats?.object].filter(Boolean);
  for (const h of hits) {
    if (!shown(h.object)) continue;
    for (let p: THREE.Object3D | null = h.object; p; p = p.parent) if (p.userData.creature || roots.includes(p)) return h.object;
  }
  let best: THREE.Object3D | null = null, bestK = 0.92;
  for (const b of bodies) {
    if (!b.visible) continue;
    const v = b.getWorldPosition(_p).add(_d.set(0, 0.35, 0)).sub(origin);
    const dist = v.length();
    if (dist < 0.2 || dist > 2.8) continue;
    const k = v.dot(dir) / dist;
    if (k > bestK) { bestK = k; best = b; }
  }
  return best;
}

/** really on screen: it and its parents visible, and not part of the player's own body */
function shown(o: THREE.Object3D): boolean {
  for (let p: THREE.Object3D | null = o; p; p = p.parent) if (!p.visible || p.name === 'fp-body' || p.name === 'drop_ghost') return false;
  return true;
}

/** interactables a tool is used on (a click opens the door instead of swinging at it) */
const TOOL_USES = ['door', 'drawer', 'npc', 'board', 'paper', 'register', 'switch', 'vehicle', 'bed', 'seat'];

/** the set-down sound for an item (by what it is made of) */
function soundOf(id: string): string {
  if (id.startsWith('wood')) return 'place_wood';
  const it = ITEMS[id];
  if (!it) return 'drop';
  if (/bottle|beer|jar|whisky|milk/.test(id)) return 'bottle_set';
  if (/tin|can|beans|coffee|pot|kettle|pan|lantern/.test(id)) return 'pot_lid';
  return 'bag_rustle';
}

export { GROUP, groups };
void _q; void _m4;
