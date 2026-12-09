// r10-tourist: BUSHED BOBBLERS, the blind-box counter at the Kettle Lake tourist centre.
//   * a display of sealed boxes on the counter (a dozen, restocked every morning): E buys one and tears it open
//     right there, RMB buys it sealed (a physics prop; RMB on it later tears it open);
//   * the opening plays in first person in front of the camera: the box comes up, the lid flips, the foil packet
//     comes out and tears, the figure turns into the light, the rarity card; then the figure is in your hand;
//   * every figure is a body + a head on a spring pivot: walking, carrying, knocking or flicking it (RMB) sets the
//     head nodding; it is a Rapier prop you can set on any shelf, and the empty box is a prop too (throw it);
//   * the checklist card on the counter lists what you have (saved in game.flags, see ./series.ts).
import * as THREE from 'three';
import type { Game } from '../game';
import { registerInteractable, type Interactable } from '../interact';
import { makePhysical, removeProp, type PhysProp } from '../physprops';
import { floatText } from '../../ui/float';
import type { Block } from '../../ui/paper';
import { part } from '../../places/tourist/assets';
import { SERIES, PRICE, RARITY_LABEL, collection, record, draw, type Bobbler } from './series';
import { has, set } from '../stories/kit';

// ---------------------------------------------------------------------------------------------- the spring heads
interface Bob { head: THREE.Object3D; ax: number; az: number; vx: number; vz: number; y: number; vy: number; p: THREE.Vector3; v: THREE.Vector3; q: THREE.Quaternion; fresh: boolean }
const bobs = new Set<Bob>();
const _p = new THREE.Vector3(), _v = new THREE.Vector3(), _a = new THREE.Vector3(), _q = new THREE.Quaternion(), _qi = new THREE.Quaternion();

/** a bobblehead: the body, and the head on a pivot at the neck (the head node's origin) */
export function makeBobble(bb: THREE.Object3D, id: string): THREE.Group {
  const g = new THREE.Group();
  g.name = `bobble_${id}`;
  const body = part(bb, `bb_${id}_body`);
  const head = part(bb, `bb_${id}_head`, true);
  if (body) g.add(body);
  if (head) {
    const pivot = new THREE.Group();
    pivot.name = 'bobble_neck';
    pivot.position.copy(head.position);
    head.position.set(0, 0, 0);
    pivot.add(head);
    g.add(pivot);
    const b: Bob = { head: pivot, ax: 0, az: 0, vx: 0, vz: 0, y: 0, vy: 0, p: new THREE.Vector3(), v: new THREE.Vector3(), q: new THREE.Quaternion(), fresh: true };
    bobs.add(b);
    g.userData.bob = b;
  }
  g.userData.bobble = id;
  return g;
}

/** give a head a flick (radians per second) */
export function flick(o: THREE.Object3D, k = 1): void {
  const b = o.userData.bob as Bob | undefined;
  if (!b) return;
  b.vx += (Math.random() - 0.5) * 18 * k;
  b.vz += (Math.random() < 0.5 ? -1 : 1) * (9 + Math.random() * 8) * k;
  b.vy += 0.25 * k;
}

/** every frame (the tourist centre's updater calls it): the heads feel their necks move */
export function bobbleUpdate(dt: number): void {
  if (dt <= 0) return;
  dt = Math.min(dt, 1 / 30);
  for (const b of bobs) {
    const n = b.head;
    if (!n.parent) continue;
    let top: THREE.Object3D = n; while (top.parent) top = top.parent;
    if (!(top as THREE.Scene).isScene) continue;
    n.parent.updateWorldMatrix(true, false);
    n.parent.getWorldQuaternion(_q);
    _p.copy(n.position).applyMatrix4(n.parent.matrixWorld);
    if (b.fresh) { b.p.copy(_p); b.v.set(0, 0, 0); b.q.copy(_q); b.fresh = false; continue; }
    _v.copy(_p).sub(b.p).divideScalar(dt);
    _a.copy(_v).sub(b.v).divideScalar(dt);
    if (_a.lengthSq() > 900 * 900) _a.set(0, 0, 0); // a teleport, not a shove
    _a.clampLength(0, 120);
    b.p.copy(_p); b.v.copy(_v);
    // the neck's frame: acceleration pushes the head the other way
    _qi.copy(_q).invert();
    _a.applyQuaternion(_qi);
    // turning (yaw) swings it sideways too
    const dq = _q.clone().multiply(b.q.clone().invert());
    const yaw = 2 * Math.atan2(dq.y, dq.w) / dt;
    b.q.copy(_q);
    const k = 160, c = 2.2, gain = 0.55;
    b.vx += (-k * b.ax - c * b.vx + _a.z * gain) * dt;
    b.vz += (-k * b.az - c * b.vz - _a.x * gain + THREE.MathUtils.clamp(yaw, -20, 20) * 0.6) * dt;
    b.ax = THREE.MathUtils.clamp(b.ax + b.vx * dt, -0.55, 0.55);
    b.az = THREE.MathUtils.clamp(b.az + b.vz * dt, -0.55, 0.55);
    b.vy += (-260 * b.y - 3 * b.vy - _a.y * 0.004) * dt;
    b.y = THREE.MathUtils.clamp(b.y + b.vy * dt, -0.006, 0.01);
    n.rotation.set(b.ax, 0, b.az);
    n.position.y = (n.userData.y0 ??= n.position.y) + b.y;
  }
}

// ---------------------------------------------------------------------------------------------- the shop counter
const nth = (n: number) => `${n}${n % 10 === 1 && n % 100 !== 11 ? 'st' : n % 10 === 2 && n % 100 !== 12 ? 'nd' : n % 10 === 3 && n % 100 !== 13 ? 'rd' : 'th'}`;
const STOCK = 12;
let last: string | undefined;

export class BobbleShop {
  private display: THREE.Object3D[] = [];
  private soldDay = -1;
  private sold = 0;
  private opening = false;

  constructor(private g: Game, private annex: THREE.Object3D, sp: Record<string, THREE.Object3D>, private bb: THREE.Object3D) {
    // ---- a dozen sealed boxes in two rows of three, two high, on the counter
    const disp = sp.blindbox_display;
    const base = disp ? disp.position.clone() : new THREE.Vector3(2.74, 1.23, 1.35);
    const hit = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.24, 0.3), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.copy(base).add(new THREE.Vector3(0, 0.12, 0));
    annex.add(hit);
    for (let i = 0; i < STOCK; i++) {
      const col = i % 3, row = Math.floor(i / 3) % 2, lay = Math.floor(i / 6);
      const b = this.sealed();
      b.position.copy(base).add(new THREE.Vector3((row - 0.5) * 0.082, lay * 0.111, (col - 1) * 0.082));
      b.rotation.y = -Math.PI / 2 + (Math.sin(i * 7.1) * 0.06);
      annex.add(b);
      this.display.push(b);
    }
    const it: Interactable = {
      kind: 'register', reach: 2.4,
      label: () => {
        this.restock();
        if (this.sold >= STOCK) return 'Sold out today: "Back tomorrow!"';
        const price = this.free() ? 'free (Gérard\'s thanks)' : `$${PRICE}`;
        return `Buy a BUSHED BOBBLERS blind box  ${price}  ·  RMB buy it sealed`;
      },
      use: () => this.buy(true),
      alt: () => this.buy(false),
    };
    registerInteractable(hit, it);
    for (const b of this.display) registerInteractable(b, it);
    // ---- the sample figures on the risers (the whole series but the secret one), flick them
    const ids = SERIES.filter((s) => s.rarity !== 'secret').map((s) => s.id);
    for (let r = 0; r < 3; r++) {
      const s = sp[`riser_${r}`];
      if (!s) continue;
      for (let k = 0; k < 3; k++) {
        const id = ids[r * 3 + k];
        if (!id) continue;
        const f = makeBobble(bb, id);
        f.position.copy(s.position).add(new THREE.Vector3(0, 0.001, (k - 1) * 0.24));
        f.rotation.y = -Math.PI / 2 + (k - 1) * 0.15;
        annex.add(f);
        const who = SERIES.find((x) => x.id === id)!;
        registerInteractable(f, { kind: 'custom', reach: 2.2, label: () => `Flick ${who.name}'s head`, use: () => { flick(f); this.g.sound('gumberoo_boing', f.getWorldPosition(new THREE.Vector3()), 0.18, 2.2); } });
      }
    }
    // ---- the display card (r11-toys: GG's banner-card layout on a kraft easel) at the far end of the boxes, turned to the door
    const card = part(bb, 'bb_card');
    if (card) {
      card.position.copy(base).add(new THREE.Vector3(-0.1, 0, 0.31));
      card.rotation.y = -Math.PI / 2 - 0.3;
      annex.add(card);
      registerInteractable(card, { kind: 'custom', reach: 2.2, label: () => 'Read: BUSHED BOBBLERS checklist', use: () => this.g.readPaper(this.checklist(), 909) });
    }
    // ---- the checklist card
    for (const n of ['blindbox_card', 'label_bobble']) {
      const s = sp[n];
      if (!s) continue;
      const h = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.16, 0.2), new THREE.MeshBasicMaterial({ visible: false }));
      h.position.copy(s.position).add(new THREE.Vector3(0, 0.06, 0));
      annex.add(h);
      registerInteractable(h, { kind: 'custom', reach: 2.2, label: () => 'Read: BUSHED BOBBLERS checklist', use: () => this.g.readPaper(this.checklist(), 909) });
    }
  }

  private free(): boolean { return has(this.g, 'bobble_free') && !has(this.g, 'bobble_free_used'); }

  private restock(): void {
    if (this.soldDay === this.g.day) return;
    this.soldDay = this.g.day;
    this.sold = 0;
    for (const b of this.display) b.visible = true;
  }

  private sealed(): THREE.Group {
    const o = new THREE.Group();
    const box = part(this.bb, 'bb_box'), lid = part(this.bb, 'bb_lid', true);
    if (box) o.add(box);
    if (lid) { lid.name = 'lid'; o.add(lid); }
    return o;
  }

  private buy(open: boolean): void {
    const g = this.g;
    this.restock();
    if (this.opening) return;
    if (this.sold >= STOCK) { floatText.say('<i>Sold out. A card taped to the counter: "Back tomorrow! Merci!"</i>', { dur: 3.5 }); return; }
    if (g.hands.busy) { floatText.say('<i>Your hands are full.</i>', { dur: 2.5 }); return; }
    const free = this.free();
    if (!free && g.inv.money < PRICE) { floatText.say(`<i>$${PRICE} a box. You have $${g.inv.money.toFixed(2)}.</i>`, { dur: 3 }); return; }
    if (free) set(g, 'bobble_free_used'); else g.inv.money = Math.round((g.inv.money - PRICE) * 100) / 100;
    const shown = this.display[STOCK - 1 - this.sold];
    this.sold++;
    const at = shown ? shown.getWorldPosition(new THREE.Vector3()) : this.annex.getWorldPosition(new THREE.Vector3());
    if (shown) shown.visible = false;
    g.sound('cash_register', at, 0.45);
    g.sound('coins', at, 0.5);
    if (open) this.open(at);
    else {
      // sealed: a box in the hand, to open whenever
      const o = this.sealed();
      o.name = 'blindbox_sealed';
      o.position.copy(at);
      o.quaternion.copy(shown?.getWorldQuaternion(new THREE.Quaternion()) ?? new THREE.Quaternion());
      g.scene.add(o);
      const p = makePhysical(o, { mass: 0.12, label: 'sealed BUSHED BOBBLERS box', asleep: false });
      const it = o.userData.__interact as Interactable;
      const base = it.label;
      it.label = (c) => { const l = base(c); return l ? `${l}  ·  RMB tear it open` : l; };
      it.alt = () => {
        if (this.opening || g.hands.busy) return;
        const from = o.getWorldPosition(new THREE.Vector3());
        removeProp(p);
        this.open(from);
      };
      it.use({ game: g, held: '', point: at });
    }
  }

  /** tear one open right now (the opening in front of g.camera), no purchase: dev views, quest rewards */
  openAt(from: THREE.Vector3): void { if (!this.opening) this.open(from); }

  /** the first-person opening, then the figure goes in your hand */
  private open(from: THREE.Vector3): void {
    const g = this.g;
    const pick = draw(Math.random, last);
    last = pick.id;
    this.opening = true;
    const rig = new THREE.Group();
    rig.name = 'blindbox_opening';
    g.scene.add(rig);
    const hold = new THREE.Group(); // in front of the eye, a little low
    rig.add(hold);
    const box = part(this.bb, 'bb_box')!, lid = part(this.bb, 'bb_lid', true)!;
    const fa = part(this.bb, 'bb_foil_a')!, fb = part(this.bb, 'bb_foil_b')!;
    const pack = new THREE.Group();
    pack.add(fa, fb);
    // the foil reads as foil: a little metal, a little grey (the bake is the crinkle; the sheen is added here)
    for (const f of [fa, fb]) f.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const mat = (m.material as THREE.MeshStandardMaterial).clone();
      mat.color.multiplyScalar(0.78); mat.metalness = 0.55; mat.roughness = 0.42;
      m.material = mat;
    });
    const fig = makeBobble(this.bb, pick.id);
    fig.visible = false;
    const lidPivot = new THREE.Group();
    lidPivot.position.copy(lid.position);
    lid.position.set(0, 0, 0);
    lidPivot.add(lid);
    const boxG = new THREE.Group();
    boxG.add(box, lidPivot, pack);
    hold.add(boxG, fig);
    // a little light of its own so the reveal reads in a dark shop
    const key = new THREE.PointLight(0xfff0dc, 0.05, 1.2, 2);
    key.position.set(0.12, 0.18, 0.1);
    hold.add(key);
    const cam = g.camera;
    const camPos = new THREE.Vector3(), camQ = new THREE.Quaternion();
    const start = from.clone();
    let t = 0;
    const rare = pick.rarity === 'rare' || pick.rarity === 'secret';
    const ease = (x: number) => { x = THREE.MathUtils.clamp(x, 0, 1); return x * x * (3 - 2 * x); };
    const cues = new Set<string>();
    let done = false;
    const cue = (id: string, at: number, f: () => void) => { if (t >= at && !cues.has(id)) { cues.add(id); f(); } };
    const step = (dt: number) => {
      t += dt;
      cam.updateMatrixWorld();
      cam.getWorldPosition(camPos); cam.getWorldQuaternion(camQ);
      rig.position.copy(camPos); rig.quaternion.copy(camQ);
      // the box flies from the counter to the hands in the first 0.35 s
      const fly = ease(t / 0.35);
      const local = rig.worldToLocal(start.clone());
      hold.position.lerpVectors(local, new THREE.Vector3(0, -0.075, -0.3), fly);
      hold.rotation.set(0.5 * fly * (1 - 0.8 * ease((t - 1.45) / 0.6)), -0.35 + Math.sin(t * 1.3) * 0.05, 0);
      // lid
      lidPivot.rotation.x = -2.05 * ease((t - 0.35) / 0.45);
      cue('lid', 0.35, () => g.sound('paper_rustle', camPos, 0.55, 1.3));
      // the foil packet comes up
      pack.position.y = 0.12 * ease((t - 0.9) / 0.45);
      cue('foil', 1.0, () => g.sound('bag_rustle', camPos, 0.5, 1.2));
      // ...and tears
      const tear = ease((t - 1.4) / 0.4);
      fa.position.set(-0.05 * tear, -0.06 * tear, 0.02 * tear); fa.rotation.set(0, 0, 0.9 * tear);
      fb.position.set(0.06 * tear, 0.07 * tear, 0.01 * tear); fb.rotation.set(0, 0, -1.1 * tear);
      fa.visible = fb.visible = t < 1.85;
      cue('tear', 1.4, () => g.sound('bag_rustle', camPos, 0.8, 0.8));
      // the figure: out of the foil, up into the light, a turn
      if (t > 1.45) {
        fig.visible = true;
        const r = ease((t - 1.45) / 0.9);
        fig.position.set(0, 0.06 - 0.09 * r, 0);
        fig.scale.setScalar(0.9 + 0.2 * r);
        fig.rotation.set(0.12 * r, Math.PI * 2 * ease((t - 1.6) / 1.2), 0);
        boxG.position.y = -0.2 * ease((t - 1.8) / 0.6);
        boxG.visible = t < 2.4;
      }
      cue('flick', 2.2, () => flick(fig, 0.7));
      cue('card', 2.3, () => {
        const n = record(g, pick.id);
        const tag = pick.rarity === 'secret' ? '<b style="color:#c9a227">SECRET CHASE FIGURE</b>' : `<b>${RARITY_LABEL[pick.rarity]}</b>`;
        floatText.toast(`${tag}: <b>${pick.name}</b>, ${pick.title}${n > 1 ? ` (your ${nth(n)})` : ' (new!)'}`, 'card', 5);
        if (pick.rarity === 'secret') { g.sound('bigfoot_whoop', camPos, 0.35, 1.4); setTimeout(() => floatText.say('<i>The gold base. One in fifty. Your hands are shaking a little.</i>', { dur: 4, priority: 2 }), 1200); }
        else if (rare) g.sound('gumberoo_boing', camPos, 0.3, 1.5);
        else g.sound('bottle_set', camPos, 0.5);
        if (Object.keys(collection(g)).filter((id) => SERIES.some((s) => s.id === id)).length === SERIES.length && set(g, 'bobble_complete')) {
          setTimeout(() => floatText.toast('<b>The full set.</b> All nine BUSHED BOBBLERS. Gérard will want to see.', 'book', 5), 2600);
        }
      });
      if (t >= 3.3 && !done) { done = true; this.finish(rig, fig, pick, camPos, camQ, step); }
    };
    g.updaters.push(step);
  }

  private finish(rig: THREE.Group, fig: THREE.Group, pick: Bobbler, camPos: THREE.Vector3, camQ: THREE.Quaternion, step: (dt: number) => void): void {
    const g = this.g;
    queueMicrotask(() => { const i = g.updaters.indexOf(step); if (i >= 0) g.updaters.splice(i, 1); });
    // the figure becomes a prop, straight into the hand
    fig.updateWorldMatrix(true, true);
    const p = fig.getWorldPosition(new THREE.Vector3());
    fig.removeFromParent();
    fig.scale.setScalar(1);
    fig.position.copy(p);
    fig.quaternion.setFromEuler(new THREE.Euler(0, new THREE.Euler().setFromQuaternion(camQ, 'YXZ').y, 0));
    g.scene.add(fig);
    rig.removeFromParent();
    figureProp(g, fig, pick);
    (fig.userData.__interact as Interactable).use({ game: g, held: '', point: p });
    // the empty box, lid open, drops at your feet
    const empty = new THREE.Group();
    empty.name = 'blindbox_empty';
    const box = part(this.bb, 'bb_box'), lid = part(this.bb, 'bb_lid', true);
    if (box) empty.add(box);
    if (lid) { const lp = new THREE.Group(); lp.position.copy(lid.position); lid.position.set(0, 0, 0); lp.rotation.x = -1.9; lp.add(lid); empty.add(lp); }
    const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(camQ).setY(0).normalize();
    empty.position.copy(camPos).addScaledVector(fwd, 0.35).add(new THREE.Vector3(0, -0.45, 0));
    empty.rotation.set(0.3, Math.random() * 6, 0.2);
    g.scene.add(empty);
    makePhysical(empty, { mass: 0.03, label: 'empty BUSHED BOBBLERS box', asleep: false });
    this.opening = false;
  }

  private checklist(): Block[] {
    const have = collection(this.g);
    const odds = (b: Bobbler) => { const tot = SERIES.reduce((s, x) => s + x.weight, 0); return `1 in ${Math.round(tot / b.weight)}`; };
    const owned = SERIES.filter((b) => (have[b.id] ?? 0) > 0).length;
    return [
      { t: 'h', text: 'BUSHED BOBBLERS', hand: 'type' },
      { t: 'small', text: `Series 1 · Série 1 · Kettle Lake · $${PRICE} a box · you have ${owned} of ${SERIES.length}`, hand: 'type' },
      { t: 'line' },
      ...SERIES.map((b): Block => {
        const n = have[b.id] ?? 0;
        const name = b.rarity === 'secret' && !n ? '? ? ?  (secret chase figure)' : b.title;
        return { t: 'p', text: `${n ? '✓' : '☐'}  ${name}  ·  ${RARITY_LABEL[b.rarity]}, ${odds(b)}${n > 1 ? `  ·  ×${n}` : ''}`, hand: 'type' };
      }),
      { t: 'gap', h: 8 },
      { t: 'small', text: 'Vinyl, hand-painted. Spring-mounted head. Not a toy for children under 3: small parts, big feet.', hand: 'type' },
    ];
  }
}

/** a bobblehead as a Rapier prop: pick it up, set it on a shelf, RMB flicks its head */
export function figureProp(g: Game, fig: THREE.Group, b: Bobbler): PhysProp {
  const p = makePhysical(fig, { mass: 0.15, label: `${b.name} bobblehead`, asleep: false });
  const it = fig.userData.__interact as Interactable;
  const base = it.label;
  it.label = (c) => { const l = base(c); return l ? `${l}  ·  RMB flick its head` : l; };
  it.alt = () => { flick(fig); g.sound('gumberoo_boing', fig.getWorldPosition(new THREE.Vector3()), 0.18, 2.2); };
  fig.userData.bobbleProp = b.id;
  return p;
}
