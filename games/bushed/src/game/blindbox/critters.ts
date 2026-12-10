// r12-toys2: FEARSOME CRITTERS, BUSHED BOBBLERS series 2: blind boxes of the cryptids of Kettle Lake, on their own
// display stand in the tourist centre (against the partition, straight ahead as you come in, beside the series-1
// counter). Ten faceted vinyl figures (nine and a glow-in-the-dark secret), each on its plinth with its own toy gimmick
// on a node of its own (tools/blender/toys/critters/critter.py -> public/assets/models/tourist/critters.glb:
// toy2_<id>_body / toy2_<id>_mov, the box, lid, foil and the stand, assemble2.py):
//   nod (the Hodag's head, Nessie's neck), rock (the whole Squonk), swing (the Agropelter's throwing arm), swivel (the
//   Teakettler looks back over its shoulder), wag (the Axehandle Hound's tail), pop (the Snow Wasset out of its hole),
//   spin (the Hoop Snake's hoop on its pin), orbit (the Sidehill Gouger round its knoll), peek (the Hidebehind slides
//   behind its spruce whenever you look straight at it, and its vinyl glows in the dark).
// Buy one at the stand (E opens it there, RMB buys it sealed), the figures are Rapier props (RMB flicks the gimmick),
// the checklist reads off the header card. The collection is kept in game.flags (critter:<id>=<n>) and mirrored in
// localStorage, separately from series 1 (./series.ts), which this file does not touch.
import * as THREE from 'three';
import type { Game } from '../game';
import { registerInteractable, type Interactable } from '../interact';
import { makePhysical, removeProp, type PhysProp } from '../physprops';
import { floatText } from '../../ui/float';
import type { Block } from '../../ui/paper';
import { part } from '../../places/tourist/assets';
import { set } from '../stories/kit';
import { RARITY_LABEL, type Rarity } from './series';
import { albumBlocks, albumCounts, preloadAlbum } from './album'; // r12-toys2: the collector's album

// ---------------------------------------------------------------------------------------------- the series
export type Gimmick = 'nod' | 'rock' | 'swing' | 'swivel' | 'wag' | 'pop' | 'spin' | 'orbit' | 'peek';
export interface Critter { id: string; name: string; title: string; rarity: Rarity; weight: number; gimmick: Gimmick; verb: string; blurb: string }

// r12-toys2: the weights add up to 100, so the album's odds read as the box prints them (the secret 1 in 50)
export const CRITTERS: Critter[] = [
  { id: 'hodag', name: 'Hodag', title: 'The Hodag, in its wallow', rarity: 'common', weight: 15, gimmick: 'nod', verb: 'nod its big head',
    blurb: 'Bull horns, bone plates and a spear for a tail, four square legs in its mud. Smells of bacon, even in vinyl.' }, // r12-toys2
  { id: 'squonk', name: 'Squonk', title: 'The Squonk, weeping', rarity: 'common', weight: 15, gimmick: 'rock', verb: 'rock it',
    blurb: 'Its hands to its wet cheeks, a puddle of its own tears on the fir-wood moss. Rocks and sobs. Do not chase it.' }, // r12-toys2
  { id: 'agropelter', name: 'Agropelter', title: 'The Agropelter, in its snag', rarity: 'common', weight: 15, gimmick: 'swing', verb: 'make it throw',
    blurb: 'Stands on top of its broken-topped snag, a dead branch cocked over its shoulder. Flick it and it lets fly.' }, // r12-toys2
  { id: 'teakettler', name: 'Teakettler', title: 'The Teakettler, backing up', rarity: 'common', weight: 15, gimmick: 'swivel', verb: 'turn its head',
    blurb: 'Walks backwards, steam off its head like a kettle on the boil. Its head turns to keep you in sight.' },
  { id: 'wasset', name: 'Snow Wasset', title: 'The Snow Wasset, out of its drift', rarity: 'uncommon', weight: 10, gimmick: 'pop', verb: 'pop it up',
    blurb: 'Pops up out of its snow hole, paws up, its black tail-tip still sticking out of the drift behind it.' }, // r12-toys2
  { id: 'hoopsnake', name: 'Hoop Snake', title: 'The Hoop Snake, rolling', rarity: 'uncommon', weight: 10, gimmick: 'spin', verb: 'spin the hoop',
    blurb: 'Bites its own tail and rolls. The hoop spins on a brass pin. Jump through it, the old-timers say.' },
  { id: 'hound', name: 'Axehandle Hound', title: 'The Axehandle Hound, at the woodpile', rarity: 'uncommon', weight: 10, gimmick: 'wag', verb: 'wag its tail',
    blurb: 'Black and tan, the handle in its jaws and the axe head left by the block. Wags. Unrepentant.' },
  { id: 'gouger', name: 'Sidehill Gouger', title: 'The Sidehill Gouger, on its knoll', rarity: 'rare', weight: 4, gimmick: 'orbit', verb: 'walk it round its hill',
    blurb: 'Legs short on the uphill side, so it can only go round. Turn it: round and round its little hill.' },
  { id: 'nessie', name: 'Nessie', title: 'Nessie of Lac des Brumes', rarity: 'rare', weight: 4, gimmick: 'nod', verb: 'bob her neck',
    blurb: 'Humps, flippers and that neck, up out of a ripple of the misty lake. The neck bobs.' },
  { id: 'hidebehind', name: 'Hidebehind', title: 'THE HIDEBEHIND (secret chase figure)', rarity: 'secret', weight: 2, gimmick: 'peek', verb: 'make it hide',
    blurb: 'Glow-in-the-dark vinyl. One in fifty. Leans out round its spruce; look straight at it and it is gone.' }, // r12-toys2
];

export const PRICE2 = 7;
/** r12-toys2: the complete-set prize (the mail-in card) and the album sheet (tools/blender/toys/critters/album_sheet.py) */
export const PRIZE2 = 25;
const ALBUM2 = 'assets/textures/toys/album_s2.png';
const LS = 'bushed.critters.v1';
const FLAG = 'critter:';

interface FlagHost { flags: Set<string> }

function readLS(): Record<string, number> {
  try { return JSON.parse(localStorage.getItem(LS) ?? '{}') as Record<string, number>; } catch { return {}; }
}

/** how many of each critter the player has opened */
export function critterCollection(g: FlagHost): Record<string, number> {
  const out: Record<string, number> = { ...readLS() };
  for (const f of g.flags) {
    if (!f.startsWith(FLAG)) continue;
    const [id, n] = f.slice(FLAG.length).split('=');
    out[id] = Math.max(out[id] ?? 0, Number(n) || 0);
  }
  return out;
}

function recordCritter(g: FlagHost, id: string): number {
  const c = critterCollection(g);
  const n = (c[id] ?? 0) + 1;
  for (const f of [...g.flags]) if (f.startsWith(`${FLAG}${id}=`)) g.flags.delete(f);
  g.flags.add(`${FLAG}${id}=${n}`);
  c[id] = n;
  try { localStorage.setItem(LS, JSON.stringify(c)); } catch { /* private mode */ }
  return n;
}

/** a weighted draw that never repeats the last figure twice running */
export function drawCritter(rand: () => number, last?: string): Critter {
  const total = CRITTERS.reduce((s, b) => s + b.weight, 0);
  for (let k = 0; k < 4; k++) {
    let r = rand() * total;
    for (const b of CRITTERS) { r -= b.weight; if (r <= 0) { if (b.id !== last || k === 3) return b; break; } }
  }
  return CRITTERS[0];
}

// ---------------------------------------------------------------------------------------------- the gimmicks
// Every gimmick is a damped spring (or a free wheel) on the mov node's pivot, fed by how the figure itself is moved
// (carried, knocked, thrown: the acceleration of the pivot in the figure's frame, and its turning), plus flicks.
interface Gim {
  kind: Gimmick; n: THREE.Object3D; root: THREE.Object3D;
  a: number; b: number; va: number; vb: number; target: number;
  p: THREE.Vector3; v: THREE.Vector3; q: THREE.Quaternion; fresh: boolean; y0: THREE.Vector3;
  glow?: THREE.MeshStandardMaterial[];
}
const gims = new Set<Gim>();
const _p = new THREE.Vector3(), _v = new THREE.Vector3(), _a = new THREE.Vector3(), _q = new THREE.Quaternion(), _qi = new THREE.Quaternion();
const _c = new THREE.Vector3(), _f = new THREE.Vector3(), _d = new THREE.Vector3(), _q2 = new THREE.Quaternion(), _q3 = new THREE.Quaternion();
// the Hidebehind's slide, in the figure's frame: sideways behind its fat trunk (toy +X, a little +Y; glTF +X -Z), 21 mm
const PEEK = new THREE.Vector3(1, 0, -0.13).normalize().multiplyScalar(0.021); // r12-toys2: the brick-bodied one (its skull is wider)
let gameRef: Game | null = null;

/** a critter figure: the body, and the gimmick's part on its pivot (the mov node's origin) */
export function makeCritter(cc: THREE.Object3D, id: string): THREE.Group {
  const g = new THREE.Group();
  g.name = `critter_${id}`;
  const c = CRITTERS.find((x) => x.id === id) ?? CRITTERS[0];
  const body = part(cc, `toy2_${id}_body`);
  const mov = part(cc, `toy2_${id}_mov`, true);
  if (body) g.add(body);
  if (mov) {
    const pivot = new THREE.Group();
    pivot.name = 'critter_pivot';
    pivot.position.copy(mov.position);
    mov.position.set(0, 0, 0);
    mov.quaternion.identity();
    pivot.add(mov);
    g.add(pivot);
    const s: Gim = { kind: c.gimmick, n: pivot, root: g, a: 0, b: 0, va: 0, vb: 0, target: 0, p: new THREE.Vector3(), v: new THREE.Vector3(),
      q: new THREE.Quaternion(), fresh: true, y0: pivot.position.clone() };
    if (c.gimmick === 'peek') {
      // glow-in-the-dark vinyl: the figure's own paint, lit from inside, stronger in the dark
      s.glow = [];
      mov.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        const mat = (m.material as THREE.MeshStandardMaterial).clone();
        mat.emissive = new THREE.Color(0x7dff6a);
        mat.emissiveMap = mat.map;
        mat.emissiveIntensity = 0.3;
        m.material = mat;
        s.glow!.push(mat);
      });
    }
    gims.add(s);
    g.userData.gim = s;
  }
  g.userData.critter = id;
  return g;
}

/** set a figure's gimmick going (k: how hard) */
export function flickCritter(o: THREE.Object3D, k = 1): void {
  const s = o.userData.gim as Gim | undefined;
  if (!s) return;
  const r = () => (Math.random() < 0.5 ? -1 : 1);
  switch (s.kind) {
    case 'nod': s.va += (Math.random() - 0.5) * 18 * k; s.vb += r() * (9 + Math.random() * 8) * k; break;
    case 'rock': s.va += (Math.random() - 0.5) * 6 * k; s.vb += r() * (4 + Math.random() * 3) * k; break;
    case 'swing': s.va += (10 + Math.random() * 4) * k; break;
    case 'swivel': s.va += r() * (7 + Math.random() * 4) * k; break;
    case 'wag': s.va += r() * (16 + Math.random() * 6) * k; break;
    case 'pop': s.va += (0.22 + Math.random() * 0.03) * k; break;
    case 'spin': s.va += r() * (14 + Math.random() * 10) * k; break;
    case 'orbit': s.va += r() * (5 + Math.random() * 3) * k; break;
    case 'peek': s.a = Math.max(s.a, 0.6); s.va += 6 * k; s.target = 1; s.b = 1.4; break;
  }
}

/** every frame (the tourist centre's updater calls it) */
export function critterUpdate(dt: number): void {
  if (dt <= 0) return;
  dt = Math.min(dt, 1 / 30);
  const g = gameRef;
  const h = g?.hour ?? 14;
  const dark = h > 20 || h < 5.5 ? 1 : h > 18.5 ? (h - 18.5) / 1.5 : h < 7 ? (7 - h) / 1.5 : 0;
  for (const s of gims) {
    const n = s.n;
    if (!n.parent) continue;
    let top: THREE.Object3D = n; while (top.parent) top = top.parent;
    if (!(top as THREE.Scene).isScene) continue;
    n.parent.updateWorldMatrix(true, false);
    n.parent.getWorldQuaternion(_q);
    _p.copy(s.y0).applyMatrix4(n.parent.matrixWorld);
    if (s.fresh) { s.p.copy(_p); s.v.set(0, 0, 0); s.q.copy(_q); s.fresh = false; continue; }
    _v.copy(_p).sub(s.p).divideScalar(dt);
    _a.copy(_v).sub(s.v).divideScalar(dt);
    if (_a.lengthSq() > 900 * 900) _a.set(0, 0, 0); // a teleport, not a shove
    _a.clampLength(0, 120);
    s.p.copy(_p); s.v.copy(_v);
    _qi.copy(_q).invert();
    _a.applyQuaternion(_qi); // in the figure's frame
    const dq = _q2.copy(_q).multiply(_q3.copy(s.q).invert()); // (no per-frame allocations)
    const yaw = THREE.MathUtils.clamp(2 * Math.atan2(dq.y, dq.w) / dt, -20, 20);
    s.q.copy(_q);
    const C = THREE.MathUtils.clamp;
    switch (s.kind) {
      case 'nod': case 'rock': {
        const [k, c, gain, lim] = s.kind === 'nod' ? [160, 2.2, 0.55, 0.5] : [60, 2.6, 0.3, 0.28];
        s.va += (-k * s.a - c * s.va + _a.z * gain) * dt;
        s.vb += (-k * s.b - c * s.vb - _a.x * gain + yaw * 0.5) * dt;
        s.a = C(s.a + s.va * dt, -lim, lim);
        s.b = C(s.b + s.vb * dt, -lim, lim);
        n.rotation.set(s.a, 0, s.b);
        break;
      }
      case 'swing': { // the arm: a throw forward, back up to the cocked pose
        s.va += (-55 * s.a - 2.6 * s.va - _a.z * 0.4) * dt;
        s.a = C(s.a + s.va * dt, -0.35, 1.5);
        if (s.a >= 1.5 && s.va > 0) s.va *= -0.3;
        n.rotation.set(s.a, 0, 0);
        break;
      }
      case 'swivel': case 'wag': {
        const [k, c, gain, lim] = s.kind === 'swivel' ? [26, 2.4, 0.9, 1.25] : [210, 1.1, 0.5, 0.6];
        s.va += (-k * s.a - c * s.va - (s.kind === 'swivel' ? yaw * gain : _a.x * gain)) * dt;
        s.a = C(s.a + s.va * dt, -lim, lim);
        if (Math.abs(s.a) >= lim) s.va *= -0.4;
        n.rotation.set(0, s.a, 0);
        break;
      }
      case 'pop': { // up out of the hole and back down under its own weight, a little bounce
        s.va += (-2.6 - 4 * s.va - _a.y * 0.002) * dt;
        s.a += s.va * dt;
        if (s.a < 0) { s.a = 0; s.va = Math.abs(s.va) > 0.05 ? -s.va * 0.3 : 0; }
        if (s.a > 0.011) { s.a = 0.011; s.va = Math.min(s.va, 0); } // (its body runs 8 toy-mm down the hole: it never shows its end)
        n.position.copy(s.y0).setY(s.y0.y + s.a);
        break;
      }
      case 'spin': { // a free wheel on its pin: friction, and the figure's own rolling
        s.va += (-0.55 * s.va - _a.x * 0.6) * dt;
        s.va = C(s.va, -40, 40);
        s.a = (s.a + s.va * dt) % (Math.PI * 2);
        n.rotation.set(0, 0, s.a);
        break;
      }
      case 'orbit': { // round and round its hill, settling facing front again (a weak detent)
        s.va += (-2.4 * Math.sin(s.a) - 1.1 * s.va + yaw * 0.4) * dt;
        s.a = (s.a + s.va * dt) % (Math.PI * 2);
        n.rotation.set(0, s.a, 0);
        break;
      }
      case 'peek': { // hides when you look straight at it (or flick it); peeks out again when you look away
        let look = false;
        if (g?.camera) {
          g.camera.getWorldPosition(_c);
          g.camera.getWorldDirection(_f);
          s.root.getWorldPosition(_d).sub(_c);
          const dist = _d.length();
          look = dist < 3.5 && _d.normalize().dot(_f) > 0.985;
        }
        s.b = Math.max(0, s.b - dt);
        const tgt = look || s.b > 0 ? 1 : 0;
        s.va += (60 * (tgt - s.a) - 9 * s.va) * dt;
        s.a = C(s.a + s.va * dt, 0, 1);
        n.position.copy(s.y0).addScaledVector(PEEK, s.a);
        if (s.glow) for (const m of s.glow) m.emissiveIntensity = 0.22 + 1.1 * dark;
        break;
      }
    }
  }
}

// ---------------------------------------------------------------------------------------------- the stand
const nth = (n: number) => `${n}${n % 10 === 1 && n % 100 !== 11 ? 'st' : n % 10 === 2 && n % 100 !== 12 ? 'nd' : n % 10 === 3 && n % 100 !== 13 ? 'rd' : 'th'}`;
const STOCK = 12;
const GIM_SOUND: Record<Gimmick, [string, number, number]> = {
  nod: ['gumberoo_boing', 0.18, 2.2], rock: ['gumberoo_boing', 0.16, 1.5], swing: ['branch_snap', 0.25, 1.6], swivel: ['kettle_whistle', 0.08, 1.8],
  wag: ['gumberoo_boing', 0.12, 2.8], pop: ['syn_plop', 0.3, 1.4], spin: ['syn_chip', 0.2, 1.2], orbit: ['gumberoo_boing', 0.12, 1.2], peek: ['branch_snap', 0.2, 1.3],
};
let last: string | undefined;

function gimSound(g: Game, c: Critter, at: THREE.Vector3): void {
  const [id, v, r] = GIM_SOUND[c.gimmick];
  g.sound(id, at, v, r);
}

export class CritterShop {
  private display: THREE.Object3D[] = [];
  private soldDay = -1;
  private sold = 0;
  private opening = false;
  readonly stand: THREE.Object3D;

  /** cc: critters.glb; at / ry: where the stand goes in parent (store-local) */
  constructor(private g: Game, parent: THREE.Object3D, private cc: THREE.Object3D, at: THREE.Vector3, ry: number) {
    gameRef = g;
    preloadAlbum(ALBUM2);
    const stand = new THREE.Group();
    stand.name = 'critters_stand';
    stand.position.copy(at);
    stand.rotation.y = ry;
    parent.add(stand);
    this.stand = stand;
    const sp = (n: string) => cc.getObjectByName(`toy2_spot_${n}`)?.position.clone();
    for (const n of ['toy2_stand', 'toy2_card']) { const o = part(cc, n, true); if (o) stand.add(o); }
    // ---- a dozen sealed boxes on the front ledge, two rows of three, two high
    const base = sp('boxes') ?? new THREE.Vector3(0, 0.6, 0.1);
    const hit = new THREE.Mesh(new THREE.BoxGeometry(0.27, 0.24, 0.19), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.copy(base).add(new THREE.Vector3(0, 0.12, 0));
    stand.add(hit);
    for (let i = 0; i < STOCK; i++) {
      const col = i % 3, row = Math.floor(i / 3) % 2, lay = Math.floor(i / 6);
      const b = this.sealed();
      b.position.copy(base).add(new THREE.Vector3((col - 1) * 0.082, lay * 0.111, (row - 0.5) * 0.082));
      b.rotation.y = Math.sin(i * 7.1) * 0.06;
      stand.add(b);
      this.display.push(b);
    }
    const it: Interactable = {
      kind: 'register', reach: 2.4,
      label: () => {
        this.restock();
        if (this.sold >= STOCK) return 'FEARSOME CRITTERS: sold out today. "Back tomorrow!"';
        return `Buy a FEARSOME CRITTERS blind box (Bobblers series 2)  $${PRICE2}  ·  RMB buy it sealed`;
      },
      use: () => this.buy(true),
      alt: () => this.buy(false),
    };
    registerInteractable(hit, it);
    for (const b of this.display) registerInteractable(b, it);
    // ---- the samples on the three steps of the riser, three a step (all but the secret one), flick them
    const ids = CRITTERS.filter((s) => s.rarity !== 'secret').map((s) => s.id);
    for (let r = 0; r < 3; r++) {
      const s = sp(`step_${r}`) ?? new THREE.Vector3(0, 0.84 + r * 0.07, -0.0325 - r * 0.065);
      for (let k = 0; k < 3; k++) {
        const id = ids[r * 3 + k];
        if (!id) continue;
        const f = makeCritter(cc, id);
        f.position.copy(s).add(new THREE.Vector3((k - 1) * 0.15, 0.001, 0));
        f.rotation.y = (k - 1) * -0.2;
        stand.add(f);
        const who = CRITTERS.find((x) => x.id === id)!;
        registerInteractable(f, { kind: 'custom', reach: 2.2, label: () => `${who.name}: ${who.verb}`, use: () => { flickCritter(f); gimSound(this.g, who, f.getWorldPosition(new THREE.Vector3())); } });
      }
    }
    // ---- the header card reads the checklist
    const card = stand.getObjectByName('toy2_card');
    if (card) registerInteractable(card, { kind: 'custom', reach: 2.6, label: () => { const c = albumCounts(CRITTERS, critterCollection(this.g)); return `Read: FEARSOME CRITTERS album (${c.owned} of ${c.total})`; }, use: () => this.g.readPaper(this.checklist(), 910) });
  }

  private restock(): void {
    if (this.soldDay === this.g.day) return;
    this.soldDay = this.g.day;
    this.sold = 0;
    for (const b of this.display) b.visible = true;
  }

  private sealed(): THREE.Group {
    const o = new THREE.Group();
    const box = part(this.cc, 'toy2_box'), lid = part(this.cc, 'toy2_lid', true);
    if (box) o.add(box);
    if (lid) { lid.name = 'lid'; o.add(lid); }
    return o;
  }

  private buy(open: boolean): void {
    const g = this.g;
    this.restock();
    if (this.opening) return;
    if (this.sold >= STOCK) { floatText.say('<i>Sold out. A card on the stand: "The critters are out. Back tomorrow!"</i>', { dur: 3.5 }); return; }
    if (!g.hands || !g.scene) return;
    if (g.hands.busy) { floatText.say('<i>Your hands are full.</i>', { dur: 2.5 }); return; }
    if (g.inv.money < PRICE2) { floatText.say(`<i>$${PRICE2} a box. You have $${g.inv.money.toFixed(2)}.</i>`, { dur: 3 }); return; }
    g.inv.money = Math.round((g.inv.money - PRICE2) * 100) / 100;
    const shown = this.display[STOCK - 1 - this.sold];
    this.sold++;
    const at = shown ? shown.getWorldPosition(new THREE.Vector3()) : this.stand.getWorldPosition(new THREE.Vector3());
    if (shown) shown.visible = false;
    g.sound('cash_register', at, 0.45);
    g.sound('coins', at, 0.5);
    if (open) this.open(at);
    else {
      const o = this.sealed();
      o.name = 'critterbox_sealed';
      o.position.copy(at);
      o.quaternion.copy(shown?.getWorldQuaternion(new THREE.Quaternion()) ?? new THREE.Quaternion());
      g.scene.add(o);
      const p = makePhysical(o, { mass: 0.12, label: 'sealed FEARSOME CRITTERS box', asleep: false });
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

  /** tear one open right now (no purchase): dev views, rewards */
  openAt(from: THREE.Vector3): void { if (!this.opening) this.open(from); }

  /** the first-person opening (the series-1 sequence: box up, lid, foil, tear, the figure turns into the light) */
  private open(from: THREE.Vector3): void {
    const g = this.g;
    const pick = drawCritter(Math.random, last);
    last = pick.id;
    this.opening = true;
    const rig = new THREE.Group();
    rig.name = 'critterbox_opening';
    g.scene.add(rig);
    const hold = new THREE.Group();
    rig.add(hold);
    const box = part(this.cc, 'toy2_box')!, lid = part(this.cc, 'toy2_lid', true)!;
    const fa = part(this.cc, 'toy2_foil_a')!, fb = part(this.cc, 'toy2_foil_b')!;
    const pack = new THREE.Group();
    pack.add(fa, fb);
    for (const f of [fa, fb]) f.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const mat = (m.material as THREE.MeshStandardMaterial).clone();
      mat.color.multiplyScalar(0.8); mat.metalness = 0.6; mat.roughness = 0.4;
      m.material = mat;
    });
    const fig = makeCritter(this.cc, pick.id);
    fig.visible = false;
    const lidPivot = new THREE.Group();
    lidPivot.position.copy(lid.position);
    lid.position.set(0, 0, 0);
    lidPivot.add(lid);
    const boxG = new THREE.Group();
    boxG.add(box, lidPivot, pack);
    hold.add(boxG, fig);
    // r12-toys2: no key light in the hands (series 1 adds a 0.05 PointLight here: a new light changes the scene's light
    // count, and three.js then recompiles every lit material in the world, twice per box; a long hitch, a memory spike)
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
      const fly = ease(t / 0.35);
      const local = rig.worldToLocal(start.clone());
      hold.position.lerpVectors(local, new THREE.Vector3(0, -0.075, -0.3), fly);
      hold.rotation.set(0.5 * fly * (1 - 0.8 * ease((t - 1.45) / 0.6)), -0.35 + Math.sin(t * 1.3) * 0.05, 0);
      lidPivot.rotation.x = -2.05 * ease((t - 0.35) / 0.45);
      cue('lid', 0.35, () => g.sound('paper_rustle', camPos, 0.55, 1.3));
      pack.position.y = 0.12 * ease((t - 0.9) / 0.45);
      cue('foil', 1.0, () => g.sound('bag_rustle', camPos, 0.5, 1.2));
      const tear = ease((t - 1.4) / 0.4);
      fa.position.set(-0.05 * tear, -0.06 * tear, 0.02 * tear); fa.rotation.set(0, 0, 0.9 * tear);
      fb.position.set(0.06 * tear, 0.07 * tear, 0.01 * tear); fb.rotation.set(0, 0, -1.1 * tear);
      fa.visible = fb.visible = t < 1.85;
      cue('tear', 1.4, () => g.sound('bag_rustle', camPos, 0.8, 0.8));
      if (t > 1.45) {
        fig.visible = true;
        const r = ease((t - 1.45) / 0.9);
        fig.position.set(0, 0.06 - 0.09 * r, 0);
        fig.scale.setScalar(0.9 + 0.2 * r);
        fig.rotation.set(0.12 * r, Math.PI * 2 * ease((t - 1.6) / 1.2), 0);
        boxG.position.y = -0.2 * ease((t - 1.8) / 0.6);
        boxG.visible = t < 2.4;
      }
      cue('flick', 2.2, () => { flickCritter(fig, 0.8); gimSound(g, pick, camPos); });
      cue('card', 2.3, () => {
        const n = recordCritter(g, pick.id);
        const tag = pick.rarity === 'secret' ? '<b style="color:#8cf07a">SECRET CHASE FIGURE</b>' : `<b>${RARITY_LABEL[pick.rarity]}</b>`;
        floatText.toast(`${tag}: <b>${pick.name}</b>, ${pick.title}${n > 1 ? ` (your ${nth(n)})` : ' (new!)'}`, 'card', 5);
        if (pick.rarity === 'secret') { g.sound('branch_snap', camPos, 0.5, 0.9); setTimeout(() => floatText.say('<i>It glows. One in fifty. You did not see it go into the box, either.</i>', { dur: 4, priority: 2 }), 1200); }
        else if (rare) g.sound('gumberoo_boing', camPos, 0.3, 1.5);
        else g.sound('bottle_set', camPos, 0.5);
        const have = critterCollection(g);
        const cnt = albumCounts(CRITTERS, have);
        if (cnt.owned === cnt.total && set(g, 'critters_complete')) {
          // r12-toys2: the complete-set prize: the mail-in card pays out (once)
          g.inv.money += PRIZE2;
          setTimeout(() => floatText.toast(`<b>The full set.</b> All ten FEARSOME CRITTERS, the Hidebehind too. The mail-in card pays <b>$${PRIZE2}</b>.`, 'book', 6), 2600);
        } else if (n === 1) {
          setTimeout(() => floatText.toast(`Album: <b>${cnt.owned} of ${cnt.total}</b>${cnt.spares ? ` · ${cnt.spares} spare${cnt.spares === 1 ? '' : 's'}` : ''}`, 'card', 3), 2200);
        }
      });
      if (t >= 3.3 && !done) { done = true; this.finish(rig, fig, pick, camPos, camQ, step); }
    };
    g.updaters.push(step);
  }

  private finish(rig: THREE.Group, fig: THREE.Group, pick: Critter, camPos: THREE.Vector3, camQ: THREE.Quaternion, step: (dt: number) => void): void {
    const g = this.g;
    queueMicrotask(() => { const i = g.updaters.indexOf(step); if (i >= 0) g.updaters.splice(i, 1); });
    fig.updateWorldMatrix(true, true);
    const p = fig.getWorldPosition(new THREE.Vector3());
    fig.removeFromParent();
    fig.scale.setScalar(1);
    fig.position.copy(p);
    fig.quaternion.setFromEuler(new THREE.Euler(0, new THREE.Euler().setFromQuaternion(camQ, 'YXZ').y, 0));
    g.scene.add(fig);
    rig.removeFromParent();
    critterProp(g, fig, pick);
    (fig.userData.__interact as Interactable).use({ game: g, held: '', point: p });
    const empty = new THREE.Group();
    empty.name = 'critterbox_empty';
    const box = part(this.cc, 'toy2_box'), lid = part(this.cc, 'toy2_lid', true);
    if (box) empty.add(box);
    if (lid) { const lp = new THREE.Group(); lp.position.copy(lid.position); lid.position.set(0, 0, 0); lp.rotation.x = -1.9; lp.add(lid); empty.add(lp); }
    const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(camQ).setY(0).normalize();
    empty.position.copy(camPos).addScaledVector(fwd, 0.35).add(new THREE.Vector3(0, -0.45, 0));
    empty.rotation.set(0.3, Math.random() * 6, 0.2);
    g.scene.add(empty);
    makePhysical(empty, { mass: 0.03, label: 'empty FEARSOME CRITTERS box', asleep: false });
    this.opening = false;
  }

  /** r12-toys2: the collector's album page (./album.ts): owned vs silhouettes, doubles, progress, the prize */
  private checklist(): Block[] {
    return albumBlocks({
      title: 'FEARSOME CRITTERS',
      sub: `BUSHED BOBBLERS series 2 · the cryptids of Kettle Lake · $${PRICE2} a box`,
      entries: CRITTERS, have: critterCollection(this.g), sheet: ALBUM2,
      prize: { text: `the mail-in card pays $${PRIZE2}.`, paid: this.g.flags.has('critters_complete') },
      foot: 'Each one does something: flick it. Small parts: not for children under 3.',
    });
  }
}

/** a critter figure as a Rapier prop: pick it up, set it down anywhere, RMB plays its gimmick */
export function critterProp(g: Game, fig: THREE.Group, c: Critter): PhysProp {
  const p = makePhysical(fig, { mass: 0.15, label: `${c.name} (Fearsome Critters)`, asleep: false });
  const it = fig.userData.__interact as Interactable;
  const base = it.label;
  it.label = (ctx) => { const l = base(ctx); return l ? `${l}  ·  RMB ${c.verb}` : l; };
  it.alt = () => { flickCritter(fig); gimSound(g, c, fig.getWorldPosition(new THREE.Vector3())); };
  fig.userData.critterProp = c.id;
  return p;
}

/** the tourist centre's hook: the stand goes up once the game is live (a viewer without the game gets the display only) */
export function installCritters(o: {
  root: THREE.Object3D; annex: THREE.Object3D; cc: THREE.Object3D; updaters: ((dt: number) => void)[];
  at: THREE.Vector3; ry: number; collider?: () => void;
}): void {
  o.collider?.();
  let started = false;
  o.updaters.push((dt) => {
    critterUpdate(dt);
    if (started) return;
    const g = o.root.userData.game as Game | undefined;
    let top: THREE.Object3D = o.root; while (top.parent) top = top.parent;
    if (!g || !(top as THREE.Scene).isScene) return;
    if (!g.hands && !g.scene) { started = true; o.annex.updateWorldMatrix(true, true); gameRef = g; new CritterShop(g, o.annex, o.cc, o.at, o.ry); return; }
    if (!g.hands || !g.scene) return;
    started = true;
    o.annex.updateWorldMatrix(true, true);
    new CritterShop(g, o.annex, o.cc, o.at, o.ry);
  });
}
