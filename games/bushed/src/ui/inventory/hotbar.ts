// The hotbar: five slots on a leather strip at the bottom of the screen, the selected one in your hands.
//   1-5 / the wheel   select a slot; the arms dip the old thing out and raise the new one (arms.ts grips)
//                     (press the selected slot's key again to lower or raise what it holds; 0 lowers)
//   Q                 drop the held thing as a real physics object in front of you (Shift+Q: the whole stack)
//   E                 pick up what you look at into the selected slot (or the first free one)
//   logs, rounds, goods for the counter: carried in both hands, they take a slot until put down
//   stash             a plank footlocker at the back wall of the cabin: E takes the highlighted stack (the wheel
//                     moves the highlight while you look at it), RMB puts the held stack in. While you are at the
//                     cabin its contents count as yours (the kitchen and the stove use them).
//   overflow          what does not fit goes in a canvas sack at your feet (or the stash when you are at the cabin)
// The model is ./slots.ts (game.inv); this module draws the strip, wires the hands and owns the world objects.
//
//   game.inv = new SlotInventory(...); game.hotbar = new Hotbar(); after the hands exist: game.hotbar.install(game)
//   each frame in walk mode, before hands.update: hotbar.control();   every frame: hotbar.update(dt)
//   game.setDown(id, at) -> hotbar.drop(id, at);  saves: hotbar.save() / hotbar.load(slots, oldItems)
import * as THREE from 'three';
import { input } from '../../core/input';
import { audio } from '../../audio/audio';
import { floatText } from '../float';
import { ITEMS } from '../../game/items';
import { registerInteractable, registerDropTarget } from '../../game/interact';
import { makePhysical, removeProp, type PhysProp } from '../../game/physprops';
import { physics, RAPIER, GROUP, groups } from '../../physics/physics';
import { CABIN } from '../../places/cabinplan';
import type { WoodPiece } from '../../chop/wood';
import type { Game } from '../../game/game';
import { SlotInventory, SLOTS, stackMax, isTwoHand, soundMat, type InvSave, type SoundMat } from './slots';
import { itemIcon, iconDone, iconReady, objectIcon, setIconModelSource, ICON_PX } from './icons';
import { crateMesh, sackMesh, CRATE } from './drops';
import { clearOf } from '../../player/drag';
import { uiPx } from '../type'; // r9-story: the pixel UI scale
import { fillType } from '../typeset'; // r12-fonts: real type (src/ui/typeset.ts)

// ------------------------------------------------------------------------------------------------ layout (px)
const SLOT = 52, GAP = 4, PAD = 6;
const BAR_W = SLOTS * SLOT + (SLOTS - 1) * GAP + PAD * 2;
const ROW_H = SLOT + PAD * 2;
const CV_H = ROW_H * 2 + 4;        // the stash row sits above the bar while you look at the crate
const DIGITS = ['Digit1', 'Digit2', 'Digit3', 'Digit4', 'Digit5'];

// 3 x 5 pixel digits (rows top to bottom, 3 bits each)
// r9-story: pixel art. The strip is drawn at half its bar units (one texel = 2 units: 144 x 66 texels), nearest,
// shown at the UI's whole-number scale (uiPx): a leather strip, dark wells, a bone frame round the selected slot (amber
// when it is in your hands), Inter digits. The item name sits on a small ink plate above it (r12-fonts: real type).
const PIXEL_HB = false; // r12-fonts: the smooth strip (r8) again; no pixel art
const PU = 2; // bar units per texel
const GLYPH: Record<string, number[]> = {
  0: [7, 5, 5, 5, 7], 1: [2, 6, 2, 2, 7], 2: [7, 1, 7, 4, 7], 3: [7, 1, 3, 1, 7], 4: [5, 5, 7, 1, 1],
  5: [7, 4, 7, 1, 7], 6: [7, 4, 7, 5, 7], 7: [7, 1, 2, 2, 2], 8: [7, 5, 7, 5, 7], 9: [7, 5, 7, 1, 7],
};

const SND: Record<SoundMat, [string, number, number, string, number, number]> = {
  tool: ['wood_stack', 0.22, 1.35, 'log_thud', 0.2, 1.9],
  metal: ['pot_lid', 0.12, 1.5, 'pot_lid', 0.16, 1.25],
  glass: ['bottle_clink', 0.2, 1.1, 'bottle_set', 0.3, 1.05],
  tin: ['pot_lid', 0.1, 1.8, 'bottle_set', 0.22, 0.8],
  paper: ['paper_rustle', 0.24, 1.2, 'paper_rustle', 0.22, 0.85],
  food: ['paper_rustle', 0.18, 1.0, 'bag_rustle', 0.2, 1.2],
  cloth: ['bag_rustle', 0.24, 1.1, 'bag_rustle', 0.22, 0.8],
  wood: ['wood_stack', 0.18, 1.5, 'wood_stack', 0.24, 1.2],
};

const _v = new THREE.Vector3(), _v2 = new THREE.Vector3();
const nameOf = (id: string) => ITEMS[id]?.name ?? id;
const lower = (s: string) => s.charAt(0).toLowerCase() + s.slice(1);

interface Carry { slot: number; key: string; icon: HTMLCanvasElement | null; name: string }
interface Crate { root: THREE.Group; lid: THREE.Group; pos: THREE.Vector3; open: number; body: RAPIER.RigidBody | null }

export class Hotbar {
  private g: Game | null = null;
  private cv: HTMLCanvasElement | null = null;
  private cx: CanvasRenderingContext2D | null = null;
  private nameEl: HTMLDivElement | null = null;
  private k = 1;
  private dirty = true;
  private shown = 0;
  /** r9-story: near-zero HUD: the strip shows for 2 s after a number key, the wheel or a pickup, then goes */
  private wakeT = 2;
  wake(): void { this.wakeT = 2; }
  private nameT = 0;
  private version = -1;
  private selKey = '';
  private prevMode = '';
  /** the selected slot's thing is put away (hands empty) */
  private lowered = false;
  private carry: Carry | null = null;
  private overflowQ: [string, number][] = [];
  private crate: Crate | null = null;
  private stashFocus = false;
  private stashCursor = 0;
  private waiting = new Set<string>();
  private pendingSync = false;

  // ---------------------------------------------------------------------------------------------- install
  install(g: Game): this {
    this.g = g;
    const inv = g.inv, hands = g.hands;
    inv.onOverflow = (id, n) => this.overflowQ.push([id, n]);
    setIconModelSource((id) => g.toolModel(id));
    // equipping from anywhere (stations, the book, the axe in the block) moves the selection to that thing's slot
    const equip = hands.equip.bind(hands);
    hands.equip = (id: string | null) => {
      if (id) { const k = inv.slotOf(id); if (k >= 0 && !hands.busy) inv.sel = k; this.lowered = false; }
      else if (!hands.busy) this.lowered = true;
      equip(id);
      this.dirty = true;
    };
    // picking things up: items go into a slot, logs and other big things into both hands (and take a slot)
    const grab = hands.grab.bind(hands);
    hands.grab = (obj: THREE.Object3D, pieceOrOpts?: WoodPiece | { piece?: WoodPiece; mass?: number; drag?: boolean }, mass?: number) => {
      // hands.grab(obj, piece, mass) or hands.grab(obj, { piece, mass, drag })
      const o = pieceOrOpts && !(pieceOrOpts as WoodPiece).spec ? pieceOrOpts as { piece?: WoodPiece; mass?: number; drag?: boolean } : null;
      if (o?.drag) hands.wantCarry = true;
      try { this.grab((ob, p, m) => grab(ob, o ? { ...o, piece: p, mass: m } : p, m), obj, o ? o.piece : pieceOrOpts as WoodPiece | undefined, mass ?? o?.mass); }
      finally { if (o?.drag) hands.wantCarry = false; }
    };
    this.mount();
    return this;
  }

  get inv(): SlotInventory { return this.g!.inv; }

  save(): InvSave { return this.inv.serialize(); }

  /** restore from a save: the slots if it has them, else an old count list (overflow lands in the stash) */
  load(slots: InvSave | undefined, items: [string, number][]): void {
    if (slots && slots.v === 2) this.inv.deserialize(slots); else this.inv.migrate(items);
    this.selKey = ''; this.dirty = true;
  }

  // ---------------------------------------------------------------------------------------------- input
  /** keys and the wheel (walk mode, before hands.update) */
  control(): void {
    const g = this.g;
    if (!g) return;
    for (let k = 0; k < SLOTS; k++) if (input.pressed(DIGITS[k])) { this.wake(); this.select(k, true); } // r9-story: wake
    if (input.pressed('Digit0') && !g.hands.busy && g.hands.heldItem) { this.wake(); g.hands.equip(null); }
    const w = input.wheel;
    if (w) this.wake(); // r9-story
    // while carrying, the wheel turns the thing in the hands (src/player/hands.ts)
    if (w && !g.hands.busy && !(g.arms as unknown as { inspecting?: boolean } | null)?.inspecting) {
      if (this.stashFocus) { this.stashCursor += Math.sign(w); this.dirty = true; audio.play('paper_rustle', { vol: 0.12, rate: 1.6 }); }
      else this.select((g.inv.sel + Math.sign(w) + SLOTS) % SLOTS, false);
    }
  }

  /** select a slot; again on the same key lowers / raises what it holds */
  select(k: number, key: boolean): void {
    const g = this.g!, inv = g.inv, hands = g.hands;
    if (hands.busy) { if (k !== inv.sel) floatText.say('Both hands full. Q puts it down.', { dur: 1.8 }); return; }
    const s = inv.slots[k];
    if (k === inv.sel) {
      if (!key || !s) return;
      hands.equip(hands.heldItem === s.id ? null : s.id);
      this.showName();
      return;
    }
    inv.sel = k;
    this.lowered = false;
    this.selKey = `${k}:${s?.id ?? ''}`;
    this.syncHands();
    this.showName();
    this.dirty = true;
  }

  /** the hands hold what the selected slot holds (unless lowered, busy, or not walking) */
  private syncHands(): void {
    const g = this.g!, hands = g.hands;
    if (!hands || hands.busy) return;
    // not walking (loading, the menu, a cutscene): do it the moment you are
    if (g.mode !== 'walk') { this.pendingSync = true; return; }
    this.pendingSync = false;
    const s = g.inv.slots[g.inv.sel];
    const want = !s || this.lowered ? '' : s.id;
    if (hands.heldItem !== want) hands.equip(want || null);
  }

  // ---------------------------------------------------------------------------------------------- pick up
  private grab(orig: (o: THREE.Object3D, p?: WoodPiece, m?: number) => void, obj: THREE.Object3D, piece?: WoodPiece, mass?: number): void {
    const g = this.g!, hands = g.hands, inv = g.inv;
    if (hands.busy) return;
    const id = obj.userData.itemId as string | undefined;
    const unpaid = !!obj.userData.unpaid;
    // a click (or E) puts kit and food on the belt; held on to (drag and drop), it is carried in the hands
    if (!piece && id && ITEMS[id] && !unpaid && !hands.wantCarry) { this.pickUp(obj, id); return; }
    // both hands: the selected slot if it is empty, else the first free one (goods for the counter, and things
    // dragged somewhere, go regardless)
    // (things carried in the hands never need a free belt slot: with the belt full it simply takes none)
    const slot = !inv.slots[inv.sel] ? inv.sel : inv.firstFree();
    orig(obj, piece, mass);
    if (hands.busy) this.startCarry(slot, obj, piece);
  }

  private startCarry(slot: number, obj: THREE.Object3D, piece?: WoodPiece): void {
    const inv = this.inv, id = obj.userData.itemId as string | undefined;
    inv.reserved = slot;
    if (slot >= 0) inv.sel = slot;
    let key: string, icon: HTMLCanvasElement | null = null, name: string;
    if (piece) {
      key = `piece:${piece.spec.species}:${piece.kind}`;
      icon = objectIcon(key, piece.mesh);
      name = `${piece.spec.species.charAt(0).toUpperCase()}${piece.spec.species.slice(1)} ${piece.kind}`;
    } else if (id && ITEMS[id]) { key = id; icon = itemIcon(id); name = nameOf(id); } else { key = `prop:${obj.name || obj.uuid}`; icon = objectIcon(key, obj); name = obj.name || 'Something heavy'; }
    this.carry = { slot, key, icon, name };
    this.watch(key);
    this.selKey = `${inv.sel}:`;
    this.showName();
    this.dirty = true;
  }

  /** no room: say so and give a physical prop its body back (physprops took it away before asking) */
  private full(obj: THREE.Object3D): void {
    floatText.say('Hands full. Q drops what you hold.', { dur: 2 });
    audio.play('bag_rustle', { vol: 0.15, rate: 0.7 });
    const pp = obj.userData.physProp as PhysProp | undefined;
    if (pp && !pp.body) (obj.userData.onRelease as ((p: THREE.Vector3, q: THREE.Quaternion, v: THREE.Vector3) => void) | undefined)?.(obj.getWorldPosition(new THREE.Vector3()), obj.getWorldQuaternion(new THREE.Quaternion()), new THREE.Vector3());
  }

  /** a world thing with an item id goes into a slot (the selected one first) */
  pickUp(obj: THREE.Object3D, id: string): void {
    const g = this.g!, inv = g.inv;
    const n = Math.max(1, (obj.userData.stackN as number | undefined) ?? 1);
    const room = inv.room(id);
    if (room <= 0) { this.full(obj); return; }
    const k = Math.min(n, room);
    const at = obj.getWorldPosition(new THREE.Vector3());
    inv.put(id, k, inv.sel);
    const pp = obj.userData.physProp as PhysProp | undefined;
    if (k < n) {
      obj.userData.stackN = n - k;
      if (pp && !pp.body) (obj.userData.onRelease as ((p: THREE.Vector3, q: THREE.Quaternion, v: THREE.Vector3) => void) | undefined)?.(at, obj.getWorldQuaternion(new THREE.Quaternion()), new THREE.Vector3());
      floatText.say('No room for the rest.', { dur: 1.8 });
    } else if (pp) removeProp(pp); else obj.removeFromParent();
    this.snd(id, 'lift');
    floatText.pop(`+${k > 1 ? `${k} ` : ''}${nameOf(id)}`, at);
    // the hand already reached for it (drag and drop): only a pick-up from elsewhere plays its own grab
    const arms = g.arms as unknown as { play(a: string): void; action?: string | null } | null;
    if (arms && !arms.action) arms.play('grab');
    this.dirty = true;
  }

  // ---------------------------------------------------------------------------------------------- drop
  /**
   * Q: one of the held thing (Shift: the whole stack) leaves the hands as a physics object, set down on the surface
   * you look at when it is within arm's reach, else dropped from the hands in front of you.
   */
  drop(id: string, at?: THREE.Vector3 | null): void {
    const g = this.g!, inv = g.inv;
    const all = input.held('ShiftLeft') || input.held('ShiftRight');
    const slot = inv.slotOf(id);
    let n = 1;
    if (slot >= 0) n = inv.takeFrom(slot, all ? inv.slots[slot]!.n : 1)?.n ?? 0;
    else if (!inv.take(id)) n = 0;
    if (!n) return;
    this.spawnDrop(id, n, at ?? null);
    this.snd(id, 'put');
    this.dirty = true;
  }

  private spawnDrop(id: string, n: number, at: THREE.Vector3 | null): THREE.Object3D {
    const g = this.g!, cam = g.camera;
    const eye = cam.getWorldPosition(new THREE.Vector3());
    const fwd = cam.getWorldDirection(new THREE.Vector3());
    const right = _v2.set(1, 0, 0).applyQuaternion(cam.quaternion);
    let m = g.toolModel(id);
    if (!m) { const grp = new THREE.Group(); grp.add(sackMesh().clone()); m = grp; }
    const pos = new THREE.Vector3(), vel = new THREE.Vector3();
    if (at && at.distanceTo(eye) < 1.6) {
      pos.copy(at).addScaledVector(fwd, -0.06); pos.y += 0.07;
    } else {
      pos.copy(eye).addScaledVector(fwd, 0.5).addScaledVector(right, 0.1); pos.y -= 0.32;
      vel.copy(fwd).setY(0).normalize().multiplyScalar(1.4); vel.y = 0.8;
    }
    // never inside (or through) a wall you are standing against
    const before = pos.clone();
    clearOf(eye, pos, 0.08, pos);
    if (pos.distanceToSquared(before) > 1e-6) vel.multiplyScalar(0.2);
    m.position.copy(pos);
    m.quaternion.setFromEuler(new THREE.Euler(0, g.player.yaw + Math.random() * 0.8 - 0.4, 0));
    g.scene.add(m);
    m.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.castShadow = true; });
    const pp = makePhysical(m, { mass: Math.min(30, Math.max(0.05, (ITEMS[id]?.mass ?? 0.3) * n)), itemId: id, asleep: false });
    if (pp.body) { pp.body.setLinvel({ x: vel.x, y: vel.y, z: vel.z }, true); pp.body.setAngvel({ x: Math.random() - 0.5, y: Math.random() - 0.5, z: Math.random() - 0.5 }, true); }
    m.userData.stackN = n;
    registerInteractable(m, {
      kind: 'pickup', reach: 2.3,
      label: (ctx) => (ctx.game?.hands?.busy ? '' : `Pick up ${lower(nameOf(id))}${(m!.userData.stackN ?? 1) > 1 ? ` ×${m!.userData.stackN}` : ''}`),
      use: () => this.pickUp(m!, id),
    });
    return m;
  }

  // ---------------------------------------------------------------------------------------------- overflow
  private spawnSack(contents: Map<string, number>): void {
    const g = this.g!, cam = g.camera;
    const fwd = cam.getWorldDirection(new THREE.Vector3()).setY(0).normalize();
    const root = new THREE.Group();
    root.add(sackMesh().clone());
    root.position.copy(g.player.pos).addScaledVector(fwd, 0.65);
    root.position.y += 0.35;
    root.rotation.y = Math.random() * 6.28;
    g.scene.add(root);
    let kg = 0;
    for (const [id, n] of contents) kg += (ITEMS[id]?.mass ?? 0.3) * n;
    const pp = makePhysical(root, { mass: Math.min(30, Math.max(0.5, kg)), asleep: false });
    root.userData.contents = contents;
    const label = () => {
      const l = [...contents].filter(([, n]) => n > 0).map(([id, n]) => `${lower(nameOf(id))}${n > 1 ? ` ×${n}` : ''}`);
      return `Pick up the sack: ${l.slice(0, 2).join(', ')}${l.length > 2 ? ` +${l.length - 2}` : ''}`;
    };
    registerInteractable(root, {
      kind: 'pickup', reach: 2.3, label: (ctx) => (ctx.game?.hands?.busy ? '' : label()),
      use: () => {
        let got = 0;
        for (const [id, n] of contents) {
          const k = Math.min(n, this.inv.room(id));
          if (k <= 0) continue;
          this.inv.put(id, k, this.inv.sel);
          contents.set(id, n - k); got += k;
          if (n - k <= 0) contents.delete(id);
        }
        audio.play('bag_rustle', { vol: 0.5 });
        if (!contents.size) removeProp(pp);
        else floatText.say(got ? 'Hands full. The rest stays in the sack.' : 'Hands full. Q drops what you hold.', { dur: 2 });
        this.dirty = true;
      },
    });
  }

  // ---------------------------------------------------------------------------------------------- the stash
  private buildCrate(): void {
    const g = this.g!, cabin = g.cabin!;
    const { root, lid } = crateMesh();
    // the back wall, between the mouse hole and the stove, where a strip of floor stays dusty
    const z = -CABIN.D / 2 + CABIN.R + CRATE.d / 2 + 0.05;
    root.position.set(0.02, CABIN.FLOOR, z);
    root.rotation.y = 0.04;
    root.name = 'stash';
    cabin.group.add(root);
    root.updateWorldMatrix(true, true);
    const pos = root.getWorldPosition(new THREE.Vector3());
    const q = root.getWorldQuaternion(new THREE.Quaternion());
    let body: RAPIER.RigidBody | null = null;
    try {
      body = physics.world.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(pos.x, pos.y + CRATE.h / 2, pos.z).setRotation({ x: q.x, y: q.y, z: q.z, w: q.w }));
      physics.world.createCollider(RAPIER.ColliderDesc.cuboid(CRATE.w / 2, CRATE.h / 2, CRATE.d / 2).setCollisionGroups(groups(GROUP.STATIC, 0xffff)).setFriction(0.8), body);
    } catch { body = null; }
    this.crate = { root, lid, pos, open: 0, body };
    const cr = this.crate;
    registerInteractable(root, {
      kind: 'container', reach: 2.4,
      label: () => this.stashLabel(),
      use: () => this.stashTake(),
      alt: () => this.stashPutHeld(),
    });
    // drag and drop: kit and food carried in the hands drop into the crate (the lid lifts as it comes)
    registerDropTarget(root, {
      accepts: (id, obj) => !!ITEMS[id] && !obj?.userData.unpaid,
      label: () => 'Into the stash',
      into: true, reach: 2.4,
      snap: () => {
        cr.open = Math.max(cr.open, 0.9);
        return { pos: root.localToWorld(new THREE.Vector3(0, CRATE.h + 0.04, 0)) };
      },
      onDrop: (id, obj) => {
        const n = Math.max(1, (obj.userData.stackN as number | undefined) ?? 1);
        g.hands.consumeCarried();
        const pp = obj.userData.physProp as PhysProp | undefined;
        if (pp) removeProp(pp); else obj.removeFromParent();
        this.inv.stashPut(id, n);
        this.snd(id, 'put');
        audio.play('wood_stack', { pos: pos, vol: 0.25, rate: 1.4 });
        floatText.pop(`${nameOf(id)}${n > 1 ? ` ×${n}` : ''} → stash`, pos.clone().add(new THREE.Vector3(0, CRATE.h + 0.2, 0)));
        this.dirty = true;
      },
    });
  }

  private stashList(): [string, number][] {
    const l = [...this.inv.stash].filter(([, n]) => n > 0);
    l.sort((a, b) => nameOf(a[0]).localeCompare(nameOf(b[0])));
    return l;
  }
  private stashCur(): [string, number] | null {
    const l = this.stashList();
    if (!l.length) return null;
    this.stashCursor = ((this.stashCursor % l.length) + l.length) % l.length;
    return l[this.stashCursor];
  }
  private heldStashable(): string {
    const g = this.g!, h = g.hands.heldItem;
    return !g.hands.busy && h && g.inv.slotOf(h) >= 0 ? h : '';
  }
  private stashLabel(): string {
    if (this.g!.hands.busy) return '';
    const cur = this.stashCur(), held = this.heldStashable();
    const a = cur ? `E  take ${lower(nameOf(cur[0]))}${Math.min(cur[1], stackMax(cur[0])) > 1 ? ` ×${Math.min(cur[1], stackMax(cur[0]))}` : ''}` : 'The stash is empty';
    return held ? `${a}     RMB  put in ${lower(nameOf(held))}` : a;
  }
  private stashTake(): void {
    const inv = this.inv, cur = this.stashCur();
    if (!cur) return;
    const [id, n] = cur;
    const k = Math.min(n, stackMax(id), inv.room(id));
    if (k <= 0) { floatText.say('Hands full. RMB puts the held thing in.', { dur: 2 }); return; }
    inv.stashTake(id, k);
    inv.put(id, k, inv.sel);
    this.snd(id, 'lift');
    if (this.crate) this.crate.open = Math.max(this.crate.open, 0.6);
    this.dirty = true;
  }
  private stashPutHeld(): void {
    const inv = this.inv, id = this.heldStashable();
    if (!id) return;
    const slot = inv.slotOf(id);
    const s = inv.takeFrom(slot, inv.slots[slot]!.n);
    if (!s) return;
    inv.stashPut(s.id, s.n);
    this.snd(s.id, 'put');
    if (this.crate) this.crate.open = Math.max(this.crate.open, 0.6);
    this.dirty = true;
  }

  // ---------------------------------------------------------------------------------------------- per frame
  update(dt: number): void {
    const g = this.g;
    if (!g || !this.cv) return;
    const inv = g.inv, hands = g.hands;
    if (!this.crate && g.cabin) this.buildCrate();
    // the stash: in reach at the cabin, looked at, the lid lifting
    const cr = this.crate;
    if (cr) {
      const d = _v.copy(g.player.pos).sub(cr.pos).setY(0).length();
      inv.reach = g.mode !== 'drive' && ((g.indoors && d < 7) || d < 2.2);
      const look = !!hands.focus && hands.focus.obj === cr.root;
      if (look !== this.stashFocus) { this.stashFocus = look; this.dirty = true; }
      cr.open = Math.max(look ? 0.35 : 0, cr.open - dt * 0.5);
      const a = THREE.MathUtils.lerp(cr.lid.rotation.x, -cr.open * 1.6, Math.min(1, dt * 6));
      cr.lid.rotation.x = a;
    }
    // what the hands carry in both arms takes a slot
    if (this.carry && !hands.busy) { inv.reserved = -1; this.carry = null; this.dirty = true; this.syncHands(); }
    else if (!this.carry && hands.busy) {
      const h = hands.held as { obj?: THREE.Object3D; piece?: WoodPiece };
      if (h.obj) this.startCarry(!inv.slots[inv.sel] ? inv.sel : inv.firstFree(), h.obj, h.piece);
    }
    // overflow: into the stash at the cabin, else a sack at your feet
    if (this.overflowQ.length) {
      const q = this.overflowQ.splice(0);
      const m = new Map<string, number>();
      for (const [id, n] of q) m.set(id, (m.get(id) ?? 0) + n);
      if (inv.reach || g.mode !== 'walk') { for (const [id, n] of m) inv.stashPut(id, n); floatText.say('No room on the belt. It went in the stash.', { dur: 2.6 }); }
      else { this.spawnSack(m); floatText.say('Hands full. The rest is in a sack at your feet.', { dur: 2.6 }); }
    }
    // the hands follow the selected slot when its contents change
    const s = inv.slots[inv.sel];
    const key = `${inv.sel}:${s?.id ?? ''}`;
    if (key !== this.selKey) { this.selKey = key; this.lowered = false; this.syncHands(); this.dirty = true; }
    if (g.mode !== this.prevMode) {
      if (this.prevMode === 'drive' && g.mode === 'walk') { this.lowered = false; this.syncHands(); }
      this.prevMode = g.mode;
    }
    if (this.pendingSync && g.mode === 'walk') this.syncHands();
    if (inv.version !== this.version) { if (this.version >= 0) this.wake(); this.version = inv.version; this.dirty = true; if (this.nameT > 0) this.showName(); } // r9-story: a pickup wakes it
    // show / hide
    this.wakeT -= dt; // r9-story: then it goes (two quick steps, no slow fade)
    const want = g.mode === 'walk' && !g.journal.open && this.wakeT > 0 ? 1 : 0;
    this.shown = want ? Math.min(1, this.shown + dt * 8) : Math.max(0, this.shown - dt * 5);
    const op = this.shown < 0.02 ? '0' : PIXEL_HB ? (Math.ceil(this.shown * 3) / 3).toFixed(2) : this.shown.toFixed(2); // r9-story: stepped
    if (this.cv.style.opacity !== op) this.cv.style.opacity = op;
    this.nameT -= dt;
    if (this.nameEl) {
      const o = this.nameT > 0 && want ? Math.min(1, this.nameT * 2).toFixed(2) : '0';
      if (this.nameEl.style.opacity !== o) this.nameEl.style.opacity = o;
    }
    if (this.dirty && this.shown > 0.01) { this.dirty = false; this.draw(); }
  }

  private showName(): void {
    const g = this.g!, inv = g.inv, s = inv.slots[inv.sel];
    if (!this.nameEl) return;
    const txt = this.carry && this.carry.slot === inv.sel ? `${this.carry.name} (both hands)` : s ? `${nameOf(s.id)}${s.n > 1 ? `  ×${s.n}` : ''}` : '';
    this.nameEl.textContent = txt;
    this.nameT = txt ? 1.6 : 0;
  }

  private snd(id: string, kind: 'lift' | 'put'): void {
    const e = SND[soundMat(id)];
    if (kind === 'lift') audio.play(e[0], { vol: e[1], rate: e[2] }); else audio.play(e[3], { vol: e[4], rate: e[5] });
  }

  /** redraw when an icon finishes rendering */
  private watch(key: string): void {
    if (this.waiting.has(key) || iconDone(key)) return;
    this.waiting.add(key);
    const p = key.startsWith('piece:') || key.startsWith('prop:') ? null : iconReady(key);
    if (p) p.then(() => { this.waiting.delete(key); this.dirty = true; });
    else { const t = setInterval(() => { if (iconDone(key)) { clearInterval(t); this.waiting.delete(key); this.dirty = true; } }, 250); }
  }

  // ---------------------------------------------------------------------------------------------- drawing
  private mount(): void {
    if (typeof document === 'undefined' || this.cv) return;
    const cv = document.createElement('canvas');
    cv.width = BAR_W; cv.height = CV_H;
    cv.id = 'hotbar';
    // r7-pack: the canvas is backed at device resolution (k x devicePixelRatio) and drawn in bar units, so the
    // high-resolution icons stay crisp; the frame and digits are rectangles and stay sharp at any scale
    cv.style.cssText = 'position:fixed;left:50%;bottom:10px;transform:translateX(-50%);pointer-events:none;z-index:6;opacity:0'; // r8-story: 10px off the edge
    document.body.appendChild(cv);
    this.cv = cv;
    this.cx = cv.getContext('2d')!;
    const nm = document.createElement('div');
    // r7-story: the item name in the UI serif (src/ui/type.ts), small caps, soft shadow (no pixel outline)
    nm.style.cssText = 'position:fixed;left:50%;transform:translateX(-50%);pointer-events:none;z-index:6;opacity:0;white-space:nowrap;'
      + 'font-family:var(--ui-serif, Georgia, serif);font-optical-sizing:auto;font-variation-settings:var(--ui-soft);-webkit-font-smoothing:antialiased;'
      + 'font-weight:500;letter-spacing:.32em;margin-right:-.32em;text-transform:uppercase;color:var(--ui-ink-2, #e8e1d1);' // r8-story: spaced capitals
      + 'text-shadow:var(--ui-shadow, 0 1px 3px rgba(0,0,0,.7))';
    document.body.appendChild(nm);
    this.nameEl = nm;
    const layout = () => {
      // r8-story: a slim strip, about 40% of the old 1080p size, scaling smoothly with the window height (0.9x at 768p)
      this.k = 0.8 * Math.min(1.4, Math.max(0.9, 0.5 + innerHeight / 2160));
      if (PIXEL_HB) {
        // r9-story: texels at the UI's whole-number scale
        const k = uiPx();
        this.k = k / PU;
        cv.style.width = `${(BAR_W / PU) * k}px`; cv.style.height = `${(CV_H / PU) * k}px`; cv.style.imageRendering = 'pixelated';
        cv.width = BAR_W / PU; cv.height = CV_H / PU;
        this.cx!.setTransform(1 / PU, 0, 0, 1 / PU, 0, 0);
        this.cx!.imageSmoothingEnabled = false;
        this.dirty = true;
        nm.style.bottom = `${10 + (ROW_H / PU + 3) * k}px`;
        nm.style.background = '#1b120c'; nm.style.border = `${k}px solid #6c3820`; nm.style.padding = `0 ${4 * k}px`; nm.style.color = '#ecdfbf';
        cv.style.bottom = `${2 * k}px`;
        return;
      }
      cv.style.width = `${BAR_W * this.k}px`; cv.style.height = `${CV_H * this.k}px`;
      const S = Math.max(1, this.k * Math.max(1, Math.min(3, devicePixelRatio || 1))); // r7-pack; r8-story: never below 1 (crisp when k < 1)
      cv.width = Math.round(BAR_W * S); cv.height = Math.round(CV_H * S);
      this.cx!.setTransform(S, 0, 0, S, 0, 0);
      this.cx!.imageSmoothingEnabled = true;
      this.cx!.imageSmoothingQuality = 'high';
      this.dirty = true;
      nm.style.fontSize = 'max(8.5px, calc(9.5 * var(--ui-u, 1px)))'; // r8-story
      nm.style.bottom = `${10 + (ROW_H + 4) * this.k}px`;
    };
    addEventListener('resize', layout);
    layout();
    try { void document.fonts?.ready.then(() => { this.dirty = true; }); } catch { /* r8-story: redraw the digits once the UI serif is in */ }
  }

  private draw(): void {
    const c = this.cx!, g = this.g!, inv = g.inv, hands = g.hands;
    c.clearRect(0, 0, BAR_W, CV_H);
    const y0 = CV_H - ROW_H;
    // r7-story: the strip, a thin pane of smoked glass with a hairline edge (no pixel stitching)
    this.panel(c, 0.5, y0 + 0.5, BAR_W - 1, ROW_H - 1);
    for (let i = 0; i < SLOTS; i++) {
      const x = PAD + i * (SLOT + GAP), y = y0 + PAD;
      const s = inv.slots[i];
      const sel = i === inv.sel;
      const carry = this.carry && this.carry.slot === i ? this.carry : null;
      const held = sel && (carry || (s && hands.heldItem === s.id));
      this.slotFrame(c, x, y, sel, !!held);
      if (carry) {
        if (carry.icon) c.drawImage(carry.icon, x + 2, y + 2, ICON_PX, ICON_PX); // r7-pack: logical size
        this.twoHand(c, x, y);
      } else if (s) {
        const icon = itemIcon(s.id);
        this.watch(s.id);
        c.globalAlpha = sel && !held ? 0.6 : 1;
        c.drawImage(icon, x + 2, y + 2, ICON_PX, ICON_PX); // r7-pack: logical size
        c.globalAlpha = 1;
        if (s.n > 1) this.number(c, s.n, x + SLOT - 3, y + SLOT - 3, 2, '#ece5d5');
        if (isTwoHand(s.id)) this.twoHand(c, x, y);
      }
      this.number(c, i + 1, x + 6, y + 9, 1, sel ? '#f4eee2' : 'rgba(232,225,209,0.62)', true); // r8-story: bone
    }
    // the stash row while you look at the crate
    if (this.stashFocus) {
      const l = this.stashList();
      const cur = this.stashCur();
      const n = Math.min(SLOTS, l.length);
      this.panel(c, 0.5, 0.5, BAR_W - 1, ROW_H - 1); // r7-story
      if (!n) { c.fillStyle = 'rgba(242,239,232,0.22)'; c.fillRect(24, ROW_H / 2, BAR_W - 48, 0.75); }
      // a window of up to five entries round the cursor
      const start = l.length <= SLOTS ? 0 : Math.max(0, Math.min(l.length - SLOTS, this.stashCursor - 2));
      for (let j = 0; j < n; j++) {
        const [id, k] = l[start + j];
        const x = PAD + j * (SLOT + GAP), y = PAD;
        const on = !!cur && cur[0] === id;
        this.slotFrame(c, x, y, on, on);
        this.watch(id);
        c.drawImage(itemIcon(id), x + 2, y + 2, ICON_PX, ICON_PX); // r7-pack: logical size
        if (k > 1) this.number(c, k, x + SLOT - 3, y + SLOT - 3, 2, '#ece5d5'); // r8-story
      }
      if (start > 0) this.arrow(c, 2, ROW_H / 2, -1);
      if (start + SLOTS < l.length) this.arrow(c, BAR_W - 3, ROW_H / 2, 1);
    }
  }

  /** r8-story: a slim band of near-black that fades out at both ends, hairlines above and below (the strip, the stash row) */
  private panel(c: CanvasRenderingContext2D, x: number, y: number, w: number, h: number): void {
    if (PIXEL_HB) { // r9-story: a leather strip, ink outline, a worn top edge
      x = Math.floor(x); y = Math.floor(y);
      c.fillStyle = '#0d0907'; c.fillRect(x, y, w + 1, h + 1);
      c.fillStyle = '#4a2418'; c.fillRect(x + PU, y + PU, w + 1 - 2 * PU, h + 1 - 2 * PU);
      c.fillStyle = '#6c3820'; c.fillRect(x + PU, y + PU, w + 1 - 2 * PU, PU);
      c.fillStyle = '#2a130b'; c.fillRect(x + PU, y + h + 1 - 2 * PU, w + 1 - 2 * PU, PU);
      return;
    }
    const gr = c.createLinearGradient(x, 0, x + w, 0);
    gr.addColorStop(0, 'rgba(9,8,7,0)'); gr.addColorStop(0.1, 'rgba(9,8,7,0.5)'); gr.addColorStop(0.9, 'rgba(9,8,7,0.5)'); gr.addColorStop(1, 'rgba(9,8,7,0)');
    c.fillStyle = gr; c.fillRect(x, y, w, h);
    const hl = c.createLinearGradient(x, 0, x + w, 0);
    hl.addColorStop(0, 'rgba(232,225,209,0)'); hl.addColorStop(0.5, 'rgba(232,225,209,0.22)'); hl.addColorStop(1, 'rgba(232,225,209,0)');
    c.fillStyle = hl; c.fillRect(x, y, w, 0.6); c.fillRect(x, y + h - 0.6, w, 0.6);
  }

  /** r8-story: no wells; a hairline between slots; the selected one has a pale ground, a thin bone frame with a soft glow and an underline (brighter when it's in your hands) */
  private slotFrame(c: CanvasRenderingContext2D, x: number, y: number, sel: boolean, held: boolean): void {
    if (PIXEL_HB) { // r9-story: a dark well; the selected one framed in bone (amber in your hands)
      c.fillStyle = '#2a130b'; c.fillRect(x, y, SLOT, SLOT);
      c.fillStyle = '#1b120c'; c.fillRect(x, y, SLOT, PU); c.fillRect(x, y, PU, SLOT);
      if (sel) {
        c.fillStyle = held ? '#d29331' : '#ecdfbf';
        c.fillRect(x - PU, y - PU, SLOT + 2 * PU, PU); c.fillRect(x - PU, y + SLOT, SLOT + 2 * PU, PU);
        c.fillRect(x - PU, y - PU, PU, SLOT + 2 * PU); c.fillRect(x + SLOT, y - PU, PU, SLOT + 2 * PU);
      }
      return;
    }
    c.save();
    if (x > PAD + 1) { c.fillStyle = 'rgba(232,225,209,0.14)'; c.fillRect(x - GAP / 2 - 0.3, y + SLOT * 0.28, 0.6, SLOT * 0.44); }
    if (sel) {
      const g = c.createRadialGradient(x + SLOT / 2, y + SLOT * 0.55, 1, x + SLOT / 2, y + SLOT * 0.55, SLOT * 0.7);
      g.addColorStop(0, held ? 'rgba(232,225,209,0.2)' : 'rgba(232,225,209,0.13)'); g.addColorStop(1, 'rgba(232,225,209,0.02)');
      c.fillStyle = g;
      c.beginPath(); c.roundRect(x + 0.5, y + 0.5, SLOT - 1, SLOT - 1, 2); c.fill();
      c.shadowColor = 'rgba(236,228,210,0.75)'; c.shadowBlur = held ? 8 : 5;
      c.strokeStyle = held ? 'rgba(239,232,216,0.85)' : 'rgba(232,225,209,0.6)'; c.lineWidth = 0.8;
      c.stroke();
      c.fillStyle = held ? 'rgba(246,240,228,1)' : 'rgba(232,225,209,0.8)';
      c.fillRect(x + SLOT * 0.24, y + SLOT - 3, SLOT * 0.52, 1.1);
    }
    c.restore();
  }

  /** r8-story: two short hairlines in the corner: held in both hands */
  private twoHand(c: CanvasRenderingContext2D, x: number, y: number): void {
    if (PIXEL_HB) { c.fillStyle = '#ecdfbf'; c.fillRect(x + SLOT - 8, y + 4, PU, 6); c.fillRect(x + SLOT - 4, y + 4, PU, 6); return; } // r9-story
    c.fillStyle = 'rgba(232,225,209,0.7)'; c.fillRect(x + SLOT - 9, y + 4, 0.8, 6); c.fillRect(x + SLOT - 6, y + 4, 0.8, 6);
  }

  /** r7-story: a thin chevron (more in the stash this way) */
  private arrow(c: CanvasRenderingContext2D, x: number, y: number, dir: number): void {
    if (PIXEL_HB) { c.fillStyle = '#ecdfbf'; for (let i = 0; i < 3; i++) c.fillRect(x - dir * 4 + dir * i * PU, y - (3 - i) * PU, PU, (3 - i) * 2 * PU); return; } // r9-story
    c.strokeStyle = 'rgba(232,225,209,0.7)'; c.lineWidth = 0.9; c.lineCap = 'round'; // r8-story: bone
    const ox = x - dir * 2.5;
    c.beginPath(); c.moveTo(ox, y - 4); c.lineTo(ox + dir * 3, y); c.lineTo(ox, y + 4); c.stroke();
  }

  /**
   * r7-story: figures in the UI serif (lining, tabular), right-aligned at x unless left, baseline at y, with a soft
   * shadow instead of a pixel outline. s: 1 the small slot number, 2 the stack count.
   */
  private number(c: CanvasRenderingContext2D, n: number, x: number, y: number, s: number, col: string, left = false): void {
    if (PIXEL_HB) { // r9-story: 3x5 pixel digits on an ink backing (right-aligned at x unless left, bottom at y)
      const t = String(n), w = t.length * 4 * PU - PU;
      let x0 = Math.round((left ? x - 2 : x - w) / PU) * PU;
      const y0 = Math.round((left ? y - 6 : y - 5 * PU) / PU) * PU;
      c.fillStyle = '#0d0907'; c.fillRect(x0 - PU, y0 - PU, w + 2 * PU, 7 * PU);
      c.fillStyle = col.startsWith('rgba') ? '#cdbb93' : col;
      for (const ch of t) { const gl = GLYPH[ch]; if (gl) for (let r = 0; r < 5; r++) for (let b = 0; b < 3; b++) if (gl[r] & (4 >> b)) c.fillRect(x0 + b * PU, y0 + r * PU, PU, PU); x0 += 4 * PU; }
      void s;
      return;
    }
    c.save();
    c.font = `600 ${s > 1 ? 11.5 : 9.5}px Inter, system-ui, sans-serif`; // r12-fonts: Inter, tabular figures
    c.textAlign = left ? 'left' : 'right';
    c.textBaseline = 'alphabetic';
    c.shadowColor = 'rgba(0,0,0,0.85)'; c.shadowBlur = 3; c.shadowOffsetY = 0.5;
    c.fillStyle = col;
    fillType(c, String(n), left ? x - 2 : x, left ? y + 1 : y);
    c.restore();
  }
}
