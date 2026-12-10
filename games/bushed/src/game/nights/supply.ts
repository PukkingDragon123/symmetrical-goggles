// r13-arc: the end of the road. There is no town (owner, round 13): the world is Pépère's cabin alone in the bush,
// and people are voices on the CB and paper in a steel box. Pruneau's is sixty kilometres down the Rang. Gérard takes
// orders on the CB by day, and Réjean drives the supply truck up before light and turns round at the landing, where
// the road ends. Nobody has ever seen him do it.
//
//   the supply box   Ray's bear-proof steel box at the landing (SPOTS.supplyBox). E takes what's in it: the order,
//                    the packing slip with any cheque, then the mail, a letter a time. Alt leaves hides, antlers,
//                    fish and forage in it for the driver; they're paid on the next run.
//   the landing      two log bunks at the road's end (SPOTS.landing). Logs left on them go on the truck and are
//                    paid by the scale (src/game/economy.ts), the cheque in the box.
//   the CB           the handset on Pépère's desk, beside his set (it needs power). Call Pruneau's from 6:00 to 21:00
//                    to order groceries or gas (paid off your account), or to ask Gérard for work: one job at a time,
//                    logs of a kind on the landing or forage in the box, paid on top of the scale.
//   the run          at 4:30 any night with something to do (an order, goods or logs to take, mail, his Thursday
//                    parcel) the truck comes up the road, idles at the landing, and goes. You hear it if you're up.
//   Thursdays        Ray's standing order (two jerky, "R.T.") is still called in on his set every Wednesday at nine,
//                    in his voice, from your cabin. Réjean leaves it in the box. Leave it there and by morning it's
//                    gone and the slip comes back signed. Take it, and something comes for it that night.
//
// State (game.flags through the story kit, so it saves): st:ord:<item>=n, st:box:<item>=n, st:out:<item>=n,
// st:boxmail:<letter>, st:due=<dollars>, st:run=<day>, st:boxnew, st:job=<index>, st:jobdone:<id>, st:parcel=<day>,
// st:tookparcel=<day>, st:sold, st:tabdue, st:tab_seen, st:cb:met, st:cb:tab, st:wedcall:<day>, st:gascarry=<cans>.
import * as THREE from 'three';
import { RAPIER } from '../../physics/physics';
import type { Game } from '../game';
import { ITEMS } from '../items';
import { SPOTS, ROADS, heightAt } from '../../world/layout';
import { registerInteractable, findInteractable } from '../interact';
import { Zones } from '../zones';
import { scaleTimber } from '../economy';
import { WoodPiece } from '../../chop/wood';
import type { Species } from '../../chop/woodtex';
import type { Block } from '../../ui/paper';
import { floatText } from '../../ui/float';
import { fillType } from '../../ui/typeset';
import { UI_SERIF } from '../../ui/type';
import { audio, type Voice } from '../../audio/audio';
import { SOUNDS } from '../../audio/bank';
import { homeInstalled } from '../../world/power/api';
import { has, set, clear, num, setNum, think, noted, foundPage, solidBox, dirty } from '../stories/kit';
import { LETTERS, PAGES, TAB } from '../stories/text';
import { waitingMail, deliver } from '../stories/social';
import { talk } from '../talk';
import { cb } from '../cinematic/cb';
import { still } from '../cinematic/camera';
import { arcHooks } from '../stories/arc';
import { cutscene } from './scene';
import { spotOf, bigWorld, storyLive, addFear } from './state';
import type { Stage } from './stage';
import type { NightDirector } from './director';

// ---------------------------------------------------------------------------------------------- what's on offer
interface Order { id: string; ask: string; price: number; goods: [string, number][]; reply: string }
const ORDERS: Order[] = [
  {
    id: 'groceries', ask: 'Groceries for the week. ($30)', price: 30,
    goods: [['bacon', 1], ['eggs', 1], ['beans', 2], ['potatoes', 1], ['onions', 1], ['flour', 1], ['coffee', 1], ['jerky', 3]],
    reply: 'Groceries. Bacon, eggs, beans, spuds, flour, coffee, and jerky for the plates. Thirty, off your account. In the box by morning.',
  },
  {
    id: 'gas', ask: 'Gas for the generator, and matches. ($20)', price: 20,
    goods: [['gas', 2], ['matches', 1]],
    reply: 'Two jerrycans and a box of matches. Twenty. That generator drinks like a jack on payday.',
  },
];
// r13-arc: shells for his rifle, on the CB once you have it and the pockets are getting light (the menu stays four lines
// the rest of the time)
const SHELLS: Order = {
  id: 'shells', ask: 'A box of shells for his rifle. ($28)', price: 28, goods: [['ammo_box_762', 1]],
  reply: 'Twenty soft points for the Mosin. Twenty-eight. Shoot straight, kid. Nobody up there is going to drive you to the hospital.',
};
interface Job { id: string; offer: string; text: string; bonus: number; kind: 'logs' | 'box'; species?: string; minLen?: number; item?: string; n: number }
const JOBS: Job[] = [
  { id: 'spruce', kind: 'logs', species: 'spruce', minLen: 2.5, n: 4, bonus: 40, text: 'Four spruce sawlogs, 2.5 m or better, on the landing', offer: 'Mill in Hearst is short of spruce. Four sawlogs, two and a half metres or better, on your landing. Scale price and forty on top.' },
  { id: 'chanterelle', kind: 'box', item: 'chanterelle', n: 3, bonus: 30, text: 'Three bunches of chanterelles in the box', offer: 'Restaurant in Timmins wants chanterelles. Three bunches in the box. Thirty on top of the weight. Not the false ones.' },
  { id: 'birch', kind: 'logs', species: 'birch', minLen: 2, n: 3, bonus: 50, text: 'Three paper birch logs, 2 m or better, on the landing', offer: 'Fella in Kapuskasing makes chairs. Wants paper birch, three logs, two metres, straight. Fifty on top.' },
  { id: 'hide', kind: 'box', item: 'deer_hide', n: 1, bonus: 35, text: 'A salted deer hide in the box', offer: 'Tannery in Sudbury is asking for a deer hide. Salted. Thirty-five on top.' },
  { id: 'pine', kind: 'logs', species: 'pine', minLen: 2, n: 4, bonus: 45, text: 'Four pine logs, 2 m or better, on the landing', offer: 'Pine. Four logs, two metres or better. Forty-five on top. Then I\'m out of work for you till the snow.' },
];
/** what the driver will take to sell (and pay for on the next run) */
const SELLS = ['deer_hide', 'moose_hide', 'antlers_deer', 'antlers_moose', 'chanterelle', 'berries', 'fish'];
const name = (id: string) => (id === 'gas' ? 'jerrycan of gas' : ITEMS[id]?.name ?? id).replace(/\s*\(.*\)$/, '');
const money = (v: number) => `$${v.toFixed(2)}`;
const THURSDAY = 3; // day % 7: the first Thursday is day 3
const RUN_AT = 4.5;

/** what Gérard says on the slip, one a run */
const SLIP_NOTES = [
  'Réjean says the road\'s holding. — G.',
  'Bar the door. — G.',
  'Odile says eat something. — G.',
  'Réjean says something sat on the box till he got out. He didn\'t get out. — G.',
  'Your grandfather\'s order came in again. — G.',
];

// ---------------------------------------------------------------------------------------------- the account sheet
/** Gérard's copy of Ray's account (the tab, as it reaches you here: a carbon in the box). A sheet holds little in
 *  the pixel hands, so it says only what the table can't: the Wednesday calls are his to tell on the CB */
function tabSheet(): Block[] {
  const sketch = TAB.find((b) => b.t === 'sketch');
  return [
    { t: 'h', text: 'PRUNEAU — accounts', hand: 'patrick' },
    { t: 'small', text: 'No. 14, R. Tremblay. Thursdays: jerky ×2, to the box.', hand: 'patrick' },
    ...(sketch ? [sketch] : []),
    { t: 'p', text: 'Kid. Look at the hand. — G.', hand: 'patrick' },
  ];
}
/** his last letter, the way it reaches you up here: two sheets (one held half of it in the pixel hands), the second
 *  under the first, handed over when you put the first down */
function rayLetter(): [Block[], Block[]] {
  const B = LETTERS.ray.blocks, p = B.find((b) => b.t === 'p'), hand = p?.hand ?? 'caveat';
  const P = (text: string): Block => ({ ...(p ?? { t: 'p' }), t: 'p', text, hand });
  const sig = B.find((b) => b.t === 'sig');
  return [
    [B[0], P('If this came up in my steel box, you\'ve got the will and I\'m behind the church in Hearst. Don\'t stand there long. It\'s cold and I\'m not in it.'),
      P('The cabin\'s the easy part. The camp comes with a job, and I couldn\'t put the job in the will.'), { t: 'small', text: '(over)', hand }],
    [P('I\'ve gone up the line. I know exactly where I am, which is more than most can say.'),
      P('I left you a trail. Start where you\'d start: the woodpile. Under the bottom row, by the block.'), ...(sig ? [sig] : []),
      { t: 'small', text: 'P.S. Gérard puts coffee in every order. He says it\'s free. It isn\'t.', hand }],
  ];
}

// ---------------------------------------------------------------------------------------------- places
interface Frame { p: THREE.Vector3; /** along the road, toward the cabin */ fwd: THREE.Vector3; /** across it */ side: THREE.Vector3; rot: number }
/** the landing: SPOTS.landing; failing that, 110 m out along the road nearest the cabin */
function landingFrame(): Frame {
  const c = SPOTS.cabin, l = spotOf('landing');
  let x: number, z: number;
  if (l) { x = l.x; z = l.z; } else {
    let best: { x: number; z: number }[] | null = null, bd = 1e9, bi = 0;
    for (const r of ROADS) r.pts.forEach((q, i) => { const d = Math.hypot(q.x - c.x, q.z - c.z); if (d < bd) { bd = d; best = r.pts; bi = i; } });
    const pts = (best ?? [{ x: c.x - 80, z: c.z - 74 }]) as { x: number; z: number }[];
    const dirn = bi > pts.length / 2 ? -1 : 1;
    let acc = 0, i = bi;
    x = pts[i].x; z = pts[i].z;
    while (acc < 110 && pts[i + dirn]) { acc += Math.hypot(pts[i + dirn].x - pts[i].x, pts[i + dirn].z - pts[i].z); i += dirn; x = pts[i].x; z = pts[i].z; }
  }
  const rot = l?.rot ?? Math.atan2(c.x - x, c.z - z);
  const fwd = new THREE.Vector3(Math.sin(rot), 0, Math.cos(rot));
  const side = new THREE.Vector3(fwd.z, 0, -fwd.x);
  return { p: new THREE.Vector3(x, heightAt(x, z), z), fwd, side, rot };
}

/** a word painted on a board (the sign face; typeset faces only, through the type tokens) */
function signTexture(lines: [string, number][], w = 256, h = 128, bg = '#6d5a3f', ink = '#efe6d2'): THREE.CanvasTexture {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  const c = cv.getContext('2d')!;
  c.fillStyle = bg; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 40; i++) { c.fillStyle = `rgba(0,0,0,${0.03 + Math.random() * 0.05})`; c.fillRect(0, Math.random() * h, w, 1 + Math.random() * 2); }
  c.textAlign = 'center'; c.textBaseline = 'middle';
  let y = h / (lines.length + 1);
  for (const [t, px] of lines) { c.font = `bold ${px}px ${UI_SERIF}`; fillType(c, t, w / 2, y, w - 16, { face: 'sign', color: ink }); y += h / (lines.length + 1); }
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

// ---------------------------------------------------------------------------------------------- the supply run
export class Supply {
  readonly landing: Frame;
  readonly boxPos = new THREE.Vector3();
  readonly deckPos = new THREE.Vector3();
  private deckRot = 0;
  private box: THREE.Group | null = null;
  private lid: THREE.Object3D | null = null;
  private lidT = 0;
  private parcelMesh: THREE.Object3D | null = null;
  private zones = new Zones();
  private t = 0;
  private sale: string[] = [];
  private note = '';
  private calling = false;
  private idle: Voice | null = null;
  private idleT = 0;
  /** a second sheet to hand over once the first is put down */
  private after: { blocks: Block[]; seed: number } | null = null;
  private afterT = 0;
  /** the cabin's gun rack has its small-world line */
  private rack = false;
  private rackTries = 0;
  /** logs on the landing pinned where they lie while you're away */
  private pinned = new Set<WoodPiece>();
  private nearT = 0;
  private radioAt = new THREE.Vector3();
  private dummy = new THREE.Object3D();
  /** the director, to send something for a parcel that was taken */
  d: NightDirector | null = null;

  constructor(readonly g: Game, readonly s: Stage, readonly raySet: THREE.Object3D | null) {
    this.landing = landingFrame();
    const L = this.landing;
    // WORLD's places at the landing (SPOTS.supplyBox, SPOTS.logDeck), when they're set and near it
    const near = (sp: { x: number; z: number } | undefined) => !!sp && (sp.x !== 0 || sp.z !== 0) && Math.hypot(sp.x - L.p.x, sp.z - L.p.z) < 30;
    const sb = spotOf('supplyBox'), dk = spotOf('logDeck');
    if (sb && near(sb)) this.boxPos.set(sb.x, 0, sb.z);
    else this.boxPos.copy(L.p).addScaledVector(L.side, 4.2).addScaledVector(L.fwd, 1.5);
    this.boxPos.y = heightAt(this.boxPos.x, this.boxPos.z);
    // the bunks on the other side of the road from the box
    const away = this.boxPos.clone().sub(L.p).dot(L.side) >= 0 ? -1 : 1;
    if (dk && near(dk)) { this.deckPos.set(dk.x, 0, dk.z); this.deckRot = dk.rot ?? L.rot; }
    else { this.deckPos.copy(L.p).addScaledVector(L.side, away * 5.5); this.deckRot = L.rot; }
    this.deckPos.y = heightAt(this.deckPos.x, this.deckPos.z);
    this.zones.add('landing', this.deckPos.clone().add(new THREE.Vector3(0, 0.9, 0)), new THREE.Vector3(2.9, 1.7, 2.9));
    arcHooks.box = this.boxPos;
    arcHooks.landing = this.deckPos;
    arcHooks.logsOnLanding = () => this.logs().length;
    arcHooks.todo.push((gg) => this.todo(gg));
    // his last letter waits in the box (the notary had Odile send it up); the first run is already in
    if (!bigWorld(g) && !has(g, 'mail:ray')) { set(g, 'boxmail:ray'); set(g, 'boxnew'); }
    this.build();
    this.buildCB();
  }

  // ---------------------------------------------------------------------------------------------- props
  private build(): void {
    const g = this.g, L = this.landing;
    const steel = new THREE.MeshStandardMaterial({ color: 0x3b4733, roughness: 0.62, metalness: 0.45 });
    const dark = new THREE.MeshStandardMaterial({ color: 0x23241f, roughness: 0.5, metalness: 0.7 });
    const timber = new THREE.MeshStandardMaterial({ color: 0x5c4a35, roughness: 0.95 });
    // the box: steel, on two skids, facing the road, padlock hasp, his number stencilled on
    const box = new THREE.Group();
    box.name = 'supply_box';
    box.position.copy(this.boxPos);
    const sbr = spotOf('supplyBox')?.rot;
    box.rotation.y = sbr !== undefined && Math.hypot(this.boxPos.x - (spotOf('supplyBox')?.x ?? 1e9), this.boxPos.z - (spotOf('supplyBox')?.z ?? 1e9)) < 0.5 ? sbr : Math.atan2(L.p.x - this.boxPos.x, L.p.z - this.boxPos.z);
    for (const sx of [-0.45, 0.45]) { const sk = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.12, 0.92), timber); sk.position.set(sx, 0.06, 0); sk.castShadow = true; box.add(sk); }
    const body = new THREE.Mesh(new THREE.BoxGeometry(1.25, 0.62, 0.72), steel);
    body.position.y = 0.12 + 0.31; body.castShadow = true; body.receiveShadow = true;
    box.add(body);
    for (const sx of [-0.5, 0, 0.5]) { const rib = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.6, 0.74), steel); rib.position.set(sx, 0.43, 0); box.add(rib); }
    const pivot = new THREE.Group(); pivot.position.set(0, 0.12 + 0.62, -0.36); box.add(pivot);
    const lid = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.06, 0.78), steel);
    lid.position.set(0, 0.03, 0.37); lid.castShadow = true; pivot.add(lid);
    this.lid = pivot;
    const hasp = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.16, 0.03), dark); hasp.position.set(0, 0.66, 0.372); box.add(hasp);
    const lock = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.07, 0.03), new THREE.MeshStandardMaterial({ color: 0x8a7440, roughness: 0.4, metalness: 0.8 })); lock.position.set(0, 0.56, 0.39); box.add(lock);
    const plate = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.26), new THREE.MeshStandardMaterial({ map: signTexture([['TREMBLAY · 14', 30], ['RANG 4 · BEAR PROOF', 18]], 256, 108, '#3b4733', '#d8d2bc'), roughness: 0.8 }));
    plate.position.set(-0.22, 0.4, 0.362); box.add(plate);
    // Ray's parcel, when there is one: butcher paper and string, on the lid
    const parcel = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.07, 0.18), new THREE.MeshStandardMaterial({ color: 0xb79a76, roughness: 0.95 }));
    parcel.position.set(0.32, 0.12 + 0.62 + 0.06 + 0.035, 0.05); parcel.rotation.y = 0.3; parcel.visible = false;
    box.add(parcel);
    this.parcelMesh = parcel;
    g.scene.add(box);
    this.box = box;
    box.updateMatrixWorld(true);
    solidBox(this.boxPos.clone().setY(this.boxPos.y + 0.43), [0.64, 0.43, 0.38], box.rotation.y);
    registerInteractable(box, {
      kind: 'container', reach: 2.6,
      label: () => this.boxLabel(),
      use: () => this.openBox(),
      altLabel: () => (this.sellable().length ? 'Leave hides and forage for the driver' : ''),
      alt: () => this.leaveGoods(),
      enabled: () => !bigWorld(g), // the big world (?bigworld=1) has its store instead
    });
    // the landing: two bunk logs across the road's end, and Gérard's sign on a post
    const deck = new THREE.Group();
    deck.position.copy(this.deckPos);
    deck.rotation.y = this.deckRot;
    for (const bx of [-1.3, 1.3]) {
      const bunk = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.21, 3.4, 9), timber);
      bunk.rotation.x = Math.PI / 2; bunk.position.set(bx, 0.17, 0); bunk.castShadow = true; bunk.receiveShadow = true;
      deck.add(bunk);
      const w = new THREE.Vector3(bx, 0, 0).applyAxisAngle(new THREE.Vector3(0, 1, 0), this.deckRot).add(this.deckPos);
      solidBox(w.setY(heightAt(w.x, w.z) + 0.17), [0.2, 0.19, 1.7], this.deckRot);
    }
    const post = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1.6, 0.1), timber); post.position.set(0, 0.8, -2.2); deck.add(post);
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.45), new THREE.MeshStandardMaterial({ map: signTexture([['LANDING', 40], ['Logs on the bunks go on the truck.', 15], ['— G. Pruneau', 14]]), roughness: 0.9, side: THREE.DoubleSide }));
    sign.position.set(0, 1.35, -2.14); deck.add(sign);
    g.scene.add(deck);
  }

  /** the handset on Pépère's desk, on a hook beside his set */
  private buildCB(): void {
    const g = this.g;
    const desk = (g.cabin?.anchors?.journal_desk as THREE.Object3D | undefined) ?? this.raySet?.parent ?? null;
    if (!desk) return;
    const mic = new THREE.Group();
    mic.name = 'cb_handset';
    const bake = new THREE.MeshStandardMaterial({ color: 0x1b1a19, roughness: 0.45, metalness: 0.1 });
    const head = new THREE.Mesh(new THREE.BoxGeometry(0.065, 0.095, 0.035), bake); head.position.y = 0.05; mic.add(head);
    const grille = new THREE.Mesh(new THREE.CircleGeometry(0.022, 10), new THREE.MeshStandardMaterial({ color: 0x55524c, roughness: 0.4, metalness: 0.7 }));
    grille.position.set(0, 0.06, 0.0181); mic.add(grille);
    const cord = new THREE.Mesh(new THREE.TorusGeometry(0.03, 0.006, 5, 14), bake); cord.rotation.x = Math.PI / 2; cord.position.set(0.05, 0.006, 0.02); mic.add(cord);
    mic.position.set(0.02, 0.0, 0.14); mic.rotation.set(-0.25, 0.3, 0);
    desk.add(mic);
    const hit = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.2, 0.2), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.set(0.02, 0.08, 0.14);
    desk.add(hit);
    registerInteractable(hit, { kind: 'custom', reach: 2.2, label: () => this.cbLabel(), use: () => { void this.call(); }, enabled: () => !bigWorld(g) });
  }

  // ---------------------------------------------------------------------------------------------- state
  private list(prefix: string): [string, number][] {
    const out: [string, number][] = [];
    for (const f of this.g.flags) if (f.startsWith(`st:${prefix}`)) { const [k, v] = f.slice(3 + prefix.length).split('='); if (v !== undefined && +v > 0) out.push([k, +v]); }
    return out;
  }
  private add(prefix: string, id: string, n: number): void { setNum(this.g, `${prefix}${id}`, (num(this.g, `${prefix}${id}`) ?? 0) + n); }
  private drop(prefix: string, id: string): void { const v = num(this.g, `${prefix}${id}`); if (v !== null) this.g.flags.delete(`st:${prefix}${id}=${v}`); }
  private mail(): string[] { return [...this.g.flags].filter((f) => f.startsWith('st:boxmail:')).map((f) => f.slice(11)); }
  private job(): Job | null { const i = num(this.g, 'job'); return i !== null && i >= 0 ? JOBS[i] ?? null : null; }
  private logs(): WoodPiece[] { return [...(this.zones.get('landing')?.inside ?? [])].filter((p) => p.kind === 'log' || p.kind === 'round'); }
  private sellable(): string[] { return SELLS.filter((id) => this.g.owns(id)); }
  private parcelHere(): boolean { const p = num(this.g, 'parcel'); return p !== null && p === this.g.day && this.g.hour < 22 && num(this.g, 'tookparcel') !== p; }
  /** what's in the box for you (not his parcel) */
  private full(): boolean { return this.list('box:').length > 0 || (num(this.g, 'due') ?? 0) > 0 || this.mail().length > 0 || (has(this.g, 'tabdue') && !has(this.g, 'tab_seen')) || has(this.g, 'boxnew'); }
  /** the depot answers by day, on the set's power */
  private powered(): boolean { return !homeInstalled() || this.g.home.power.on; }

  private boxLabel(): string {
    if (this.lidT > 0) return '';
    if (has(this.g, 'boxnew') || this.list('box:').length || (num(this.g, 'due') ?? 0) > 0) return 'Open the supply box (Réjean\'s been)';
    if (has(this.g, 'tabdue') && !has(this.g, 'tab_seen')) return 'A sheet of carbon paper in the box';
    const m = this.mail().length;
    if (m) return `The supply box (${m} letter${m > 1 ? 's' : ''})`;
    if (this.parcelHere()) return has(this.g, `parcelseen:${this.g.day}`) ? 'Take Ray\'s parcel' : 'A parcel in the box: "R.T."';
    return 'The supply box (empty)';
  }
  private cbLabel(): string {
    if (this.calling) return '';
    if (!this.powered()) return 'The CB (no power)';
    const h = this.g.hour;
    return h >= 6 && h < 21 ? 'Call Pruneau\'s on the CB' : 'The CB (Pruneau\'s is shut)';
  }

  // ---------------------------------------------------------------------------------------------- the box
  private openBox(): void {
    const g = this.g;
    this.lidT = 2.6;
    if (SOUNDS.stove_door_open) audio.play('stove_door_open', { pos: this.boxPos, vol: 0.8, rate: 0.7 });
    // 1. the run: the goods, the slip and the cheque
    const goods = this.list('box:');
    const due = num(g, 'due') ?? 0;
    clear(g, 'boxnew');
    if (goods.length || due > 0 || this.sale.length) {
      const lines: string[] = [];
      for (const [id, n] of goods) {
        this.drop('box:', id);
        if (id === 'gas') { setNum(g, 'gascarry', (num(g, 'gascarry') ?? 0) + n); lines.push(`${n} × jerrycan of gas`); continue; }
        if (!ITEMS[id]) continue;
        g.give(id, n);
        lines.push(`${n} × ${name(id)}`);
        if (id === 'rifle') setTimeout(() => think('A rifle in a canvas case. His. Back from the gunsmith, oiled. ...He meant to be home for deer season.', 5.5), 2600);
      }
      if (due > 0) {
        this.drop('', 'due');
        g.inv.money = Math.round((g.inv.money + due) * 100) / 100;
        g.sound('coins', undefined, 0.7);
        floatText.toast(`<b>${money(due)}</b>: Pruneau's cheque, in the box.`, 'coin', 3.5);
      }
      {
        const slip: Block[] = [
          { t: 'h', text: 'PRUNEAU — Rang 4 run', hand: 'type' },
          { t: 'small', text: `Acct. 14 · day ${g.day + 1} · R. Bouchard, driver`, hand: 'type' },
          { t: 'line' },
          // a line each, while it fits on the slip; a long run goes in one paragraph
          ...(lines.length + this.sale.length > 8 ? [{ t: 'p', text: lines.join(', '), hand: 'type' } as Block] : lines.map((l): Block => ({ t: 'p', text: l, hand: 'type' }))),
          ...this.sale.map((l): Block => ({ t: 'p', text: l, hand: 'type' })),
          { t: 'line' },
          { t: 'p', text: due > 0 ? `Cheque enclosed: ${money(due)}` : 'Charged to account', hand: 'type' },
        ];
        if (this.note) slip.push({ t: 'gap', h: 6 }, { t: 'p', text: this.note, hand: 'patrick' });
        g.readPaper(slip, 900 + g.day);
        if (has(g, 'signed_yours') && set(g, 'tab_yours')) setTimeout(() => think('Signed for, last night. Initials. ...Mine. My hand. I was asleep.', 6), 2600);
      }
      this.sale = []; this.note = '';
      if ((num(g, 'gascarry') ?? 0) > 0) setTimeout(() => think('Two jerrycans on the skid. Up to the shed with them.', 3), 2200);
      dirty();
      return;
    }
    // 2. the account sheet (the tab)
    if (has(g, 'tabdue') && !has(g, 'tab_seen')) {
      set(g, 'tab_seen');
      g.readPaper(tabSheet(), 61);
      foundPage(g, 'tab', PAGES.tab?.title ?? 'The tab');
      setTimeout(() => think('Twenty-two Thursdays. "R.T." every one. Starting the week he was buried.', 5), 2500);
      dirty();
      return;
    }
    // 3. the mail, a letter at a time
    const m = this.mail();
    if (m.length) {
      const id = m.includes('ray') ? 'ray' : m[0];
      clear(g, `boxmail:${id}`);
      if (id === 'ray') {
        if (set(g, 'mail:ray')) { set(g, 'letter'); noted(g, 'Pépère\'s last letter. Into the book, with the will.'); }
        const [a, b] = rayLetter();
        g.readPaper(a, LETTERS.ray.seed);
        this.after = { blocks: b, seed: LETTERS.ray.seed + 1 };
      } else deliver(g, id);
      if (this.mail().length) setTimeout(() => think('Another letter under it.', 2.4), 1800);
      dirty();
      return;
    }
    // 4. his parcel
    if (this.parcelHere()) {
      if (set(g, `parcelseen:${g.day}`)) { think('Two packs of jerky in butcher paper. "R.T." on it, in grease pencil. ...It isn\'t mine.', 4.5); return; }
      setNum(g, 'tookparcel', g.day);
      g.give('jerky', 2);
      if (this.parcelMesh) this.parcelMesh.visible = false;
      think('Mine now. Everything of his is mine now. ...Isn\'t it.', 3.5);
      addFear(g, 0.05);
      return;
    }
    think('Empty. It smells of diesel and cold.', 2.4);
  }

  /** hides, antlers, fish and forage go in the box for Réjean to take; paid on the next run */
  private leaveGoods(): void {
    const g = this.g, ids = this.sellable();
    if (!ids.length) { think('Nothing to send down. Hides, chanterelles, fish, berries: he takes those.', 3); return; }
    const said: string[] = [];
    for (const id of ids) { let n = 0; while (g.owns(id) && n < 99 && g.take(id)) n++; if (n) { this.add('out:', id, n); said.push(`${n} ${name(id).toLowerCase()}`); } }
    this.lidT = 2.6;
    if (SOUNDS.stove_door_close) audio.play('stove_door_close', { pos: this.boxPos, vol: 0.7, rate: 0.75 });
    think(`In the box for Réjean: ${said.join(', ')}. Paid on the next run.`, 3.5);
  }

  // ---------------------------------------------------------------------------------------------- the run
  /** something for the truck to do tonight */
  /** the .303 on the rack is his father's and has no bolt: the rifle you hunt with is his Mosin, which comes up the
   *  road from the gunsmith (the rack's own line said the shells were somewhere, and there's no store to find them in) */
  private rackLine(): void {
    const hit = this.g.cabin?.group.getObjectByName('hit_gun_rack');
    if (!hit) return;
    this.rack = true;
    const was = findInteractable(hit)?.it;
    if (!was) return;
    registerInteractable(hit, {
      ...was,
      use: (ctx) => {
        if (bigWorld(this.g)) { was.use(ctx); return; }
        think(this.g.owns('rifle') || has(this.g, 'gun:sent')
          ? 'His father\'s .303. No bolt in it: he took the bolt out the year he got the Mosin. A rifle with no bolt is a stick, he said.'
          : 'His father\'s .303, no bolt. His deer rifle isn\'t here. ...Gérard would know. Everything up here goes through Gérard.', 4.5);
      },
    });
  }
  /** his rifle is still at the gunsmith's (small world: there's no store to buy one) */
  private rifleDue(): boolean { const g = this.g; return !bigWorld(g) && !!ITEMS.rifle && has(g, 'letter') && !has(g, 'gun:sent') && !g.owns('rifle'); }
  /** the rifle's pockets are getting light, and nothing's on the way */
  private shellsLow(): boolean {
    const g = this.g;
    return !!ITEMS.ammo_box_762 && g.owns('rifle') && (g.inv.items.get('ammo_762') ?? 0) < 8 && !g.owns('ammo_box_762') && !this.list('ord:').some(([id]) => id === 'ammo_box_762') && !this.list('box:').some(([id]) => id === 'ammo_box_762');
  }
  private wanted(): boolean {
    const g = this.g;
    if (this.rifleDue()) return true;
    return this.list('ord:').length > 0 || this.list('out:').length > 0 || this.logs().length > 0 || waitingMail(g).some((id) => id !== 'ray' && !has(g, `boxmail:${id}`)) || g.day % 7 === THURSDAY || (has(g, 'sold') && !has(g, 'tabdue'));
  }

  /** Réjean's run, before light: orders in, goods and logs out, the cheque and the mail in */
  run(): void {
    const g = this.g;
    setNum(g, 'run', g.day);
    if (!this.wanted()) return;
    let pay = 0;
    const sale: string[] = [];
    for (const [id, n] of this.list('ord:')) { this.drop('ord:', id); this.add('box:', id, n); }
    // his rifle, back from the gunsmith in Hearst (he left it for a firing pin in September), with shells and his tag:
    // the first run after his letter. With the store gone, this is where the hunting starts
    const rifle = this.rifleDue();
    if (rifle) { set(g, 'gun:sent'); this.add('box:', 'rifle', 1); this.add('box:', 'ammo_box_762', 1); if (ITEMS.tag_deer) this.add('box:', 'tag_deer', 1); }
    const job = this.job();
    for (const [id, n] of this.list('out:')) {
      this.drop('out:', id);
      const v = (ITEMS[id]?.sell ?? 0) * n;
      pay += v;
      sale.push(`Took ${n} × ${name(id).toLowerCase()}: ${money(v)}`);
      if (job?.kind === 'box' && job.item === id && n >= job.n) { pay += job.bonus; sale.push(`Job done (${job.id}): ${money(job.bonus)} on top`); this.finishJob(job); }
    }
    const logs = this.logs();
    if (logs.length) {
      if (job?.kind === 'logs') {
        const ok = logs.filter((p) => p.spec.species === job.species && p.len >= (job.minLen ?? 0)).length;
        if (ok >= job.n) { pay += job.bonus; sale.push(`Job done (${job.id}): ${money(job.bonus)} on top`); this.finishJob(job); }
      }
      const sc = scaleTimber(logs);
      pay += sc.total;
      sale.push(...sc.lines.map((l) => `Logs: ${l}`));
      for (const p of logs) { this.pinned.delete(p); g.chop.removePiece(p); }
      if (!bigWorld(g)) set(g, 'sold');
    }
    // the first load he hauls, Gérard sends up the account sheet (Ch. 1's reveal)
    if (has(g, 'sold') && !has(g, 'tabdue')) set(g, 'tabdue');
    for (const id of waitingMail(g)) if (id !== 'ray') set(g, `boxmail:${id}`);
    if (pay > 0) setNum(g, 'due', Math.round(((num(g, 'due') ?? 0) + pay) * 100) / 100);
    this.sale = sale;
    // Thursday: his parcel; Friday: his signature (or yours)
    if (g.day % 7 === THURSDAY) setNum(g, 'parcel', g.day);
    const p = num(g, 'parcel');
    if (p !== null && p === g.day - 1) this.note = num(g, 'tookparcel') === p ? 'Standing order (R.T.): not collected. He called it in twice last night. — G.' : has(g, 'end:gone') ? 'Standing order (R.T.): collected. Signed for. Not his hand this time. — G.' : 'Standing order (R.T.): collected. Signed for. — G.';
    else this.note = rifle ? 'His rifle, back from Laflamme in Hearst. New firing pin, paid for in September. Shells and his deer tag in with it. — G.' : SLIP_NOTES[g.day % SLIP_NOTES.length];
    if (has(g, 'end:gone') && p === g.day - 1 && num(g, 'tookparcel') !== p) set(g, 'signed_yours');
    set(g, 'boxnew');
    // the truck: if you're up and near enough to hear it, it idles at the landing and goes
    if (g.mode !== 'sleep' && g.hour < 7 && g.player.pos.distanceTo(this.landing.p) < 220 && SOUNDS.veh_idle) {
      this.idle = audio.play('veh_idle', { pos: this.landing.p, vol: 0.55, fadeIn: 3 });
      this.idleT = 26;
      if (SOUNDS.veh_door_close) audio.play('veh_door_close', { pos: this.landing.p, vol: 0.6, delay: 14 });
      if (g.player.pos.distanceTo(this.landing.p) < 160 && this.s.inCabin()) setTimeout(() => think('An engine, down at the landing. Idling. ...A door. Then just the engine.', 4.5), 5000);
    }
    dirty();
  }
  private finishJob(job: Job): void { set(this.g, `jobdone:${job.id}`); this.drop('', 'job'); }

  // ---------------------------------------------------------------------------------------------- the CB
  private async say(who: string, label: string, text: string): Promise<void> { await cb.say(this.g, who, label, text); }
  private gerard(text: string): Promise<void> { return this.say('gerard', 'Gérard · CB', text); }
  private you(text: string): Promise<void> { return this.say('player', 'You · CB', text); }

  /** where the set is (the voice comes from it); cb.ts puts its sound at the dash of what it's given */
  private setSource(): THREE.Object3D {
    const o = this.raySet ?? this.g.cabin?.anchors?.journal_desk as THREE.Object3D | undefined;
    if (o) o.getWorldPosition(this.radioAt); else this.radioAt.copy(this.g.player.pos).setY(this.g.player.pos.y + 1);
    this.radioAt.y += 0.2;
    this.dummy.position.copy(this.radioAt).sub(new THREE.Vector3(-0.25, 1.35, 0.9));
    this.dummy.updateMatrixWorld(true);
    return this.dummy;
  }

  /** call Pruneau's: a scene at the desk (the set close, the handset in your hand), Gérard's voice under the hiss */
  async call(): Promise<void> {
    const g = this.g, s = this.s;
    if (this.calling || s.busy || g.mode !== 'walk') return;
    if (!this.powered()) { think('Dead. The set runs off the house current. No power, no radio.', 3.5); return; }
    const h = g.hour;
    if (h < 6 || h >= 21) {
      g.sound('flashlight_click', undefined, 0.5);
      think(h >= 21 || h < 3 ? 'Pruneau\'s is shut. Just the carrier, hissing. ...And somebody on the channel, breathing.' : 'Nobody at Pruneau\'s at this hour. The hiss, and the stove ticking.', 4);
      if (h >= 21 || h < 3) addFear(g, 0.03);
      return;
    }
    this.calling = true;
    const src = this.setSource();
    const rp = this.radioAt.clone();
    const toMe = g.player.pos.clone().setY(rp.y).sub(rp).setY(0).normalize();
    const camPos = rp.clone().addScaledVector(toMe, 0.85).add(new THREE.Vector3(0, 0.3, 0));
    await cutscene(g, s, async (sc) => {
      void sc.shot(still(camPos, rp.clone().add(new THREE.Vector3(0, -0.08, 0))), 900, { lens: { mm: 32 }, handheld: 0.35 });
      await cb.open(g, src);
      await this.you('Pruneau\'s, Pruneau\'s. This is Tremblay camp. Come back.');
      await this.greeting();
      for (let k = 0; k < 6; k++) {
        const job = this.job();
        const ords = [...ORDERS, ...(this.shellsLow() ? [SHELLS] : [])];
        const opts = [...ords.map((o) => o.ask), job ? 'About that job.' : 'Any work going?', 'That\'s all. Tremblay camp, out.'];
        const i = await talk.choose(opts, { ask: 'Pruneau\'s · CB' });
        if (i < ords.length) { await this.order(ords[i]); continue; }
        if (i === ords.length) { await this.work(); continue; }
        await this.you('That\'s all. Tremblay camp, out.');
        await this.gerard(g.hour >= 16 ? 'Pruneau\'s out. ...Bar the door, kid. Early.' : 'Pruneau\'s out.');
        break;
      }
      cb.close(g);
    }, { skippable: false, bars: true, blendIn: 0.7, blendOut: 0.8, name: 'cb' });
    this.calling = false;
  }

  private async greeting(): Promise<void> {
    const g = this.g;
    if (set(g, 'cb:met')) {
      await this.gerard('Tremblay camp? ...That\'s Ray\'s call sign. Who\'s this?');
      await this.you('His grandkid. I\'m up at the cabin.');
      await this.gerard('The kid. Pruneau. You found his set, good. He called in on it every morning at seven, forty years.');
      await this.gerard('No phone line past the Rang. So: call your order in by nine at night, and Réjean brings it up before light.');
      await this.gerard('He leaves it in Ray\'s steel box at the landing, end of the road. Bear-proof. Mostly.');
      await this.gerard('Logs you put on the landing bunks go on his truck. I pay the mill price, cheque in the box. Hides and chanterelles, same.');
      if (!has(g, 'gun:sent') && ITEMS.rifle) await this.gerard('His deer rifle\'s been at Laflamme\'s in Hearst since September, for a firing pin. Paid for. It comes up on the next run.');
      await this.gerard('And kid. Réjean turns round at the landing and he does not get out of that truck. Don\'t ask him to.');
      return;
    }
    if (has(g, 'tab_seen') && set(g, 'cb:tab')) {
      await this.gerard('Pruneau\'s. ...You saw the sheet.');
      await this.you('That\'s his writing. "R.T."');
      await this.gerard('I know his writing. I\'ve been reading it on IOUs for forty years.');
      await this.gerard('Wednesday nights, nine o\'clock, his set comes up on my channel. "Pruneau\'s, Tremblay camp. The usual, for Thursday." His voice.');
      await this.gerard('We buried him on the twenty-sixth. That Wednesday it called in anyway.');
      const i = await talk.choose(['Has anybody waited up at the landing?', 'Keep sending it.', 'Stop the order.'], { ask: 'Gérard' });
      if (i === 0) {
        await this.gerard('Réjean. Once, in May. Sat in the cab with the lights off till two.');
        await this.gerard('At two something knocked on his door. Three times. Polite. In the morning the parcel was gone and the slip was signed. He doesn\'t wait up any more.');
      } else if (i === 1) await this.gerard('I was going to. I wanted somebody to tell me to.');
      else await this.gerard('...Maybe. Not this week.');
      await this.gerard('Kid. Whatever calls on his set, it calls from your cabin. ...Go ahead.');
      return;
    }
    const L = has(g, 'end:gone') ? ['Pruneau\'s. ...Go ahead.', 'Pruneau\'s. Réjean wants extra for your road now. Go ahead.']
      : has(g, 'ending') ? ['Pruneau\'s. You sound better, kid. Go ahead.', 'Pruneau\'s. Odile says you cook now. Go ahead.']
        : has(g, 'sp:storm') ? ['Pruneau\'s. Réjean says there were prints round the box this morning. Big ones. Go ahead.', 'Pruneau\'s. ...You sound tired, kid. Go ahead.']
          : ['Pruneau\'s. Go ahead, kid.', 'Pruneau\'s. Still up there? Good. Go ahead.', 'Pruneau\'s. Odile says hello. Go ahead.'];
    await this.gerard(L[(g.day + (num(g, 'cbn') ?? 0)) % L.length]);
    setNum(g, 'cbn', (num(g, 'cbn') ?? 0) + 1);
  }

  private async order(o: Order): Promise<void> {
    const g = this.g;
    await this.you(o.ask.replace(/\s*\(\$\d+\)$/, '.'));
    if (g.inv.money < o.price) { await this.gerard(`That\'s ${money(o.price)}, kid, and your account\'s dry. Put some logs on the landing and we\'ll talk.`); return; }
    g.inv.money = Math.round((g.inv.money - o.price) * 100) / 100;
    for (const [id, n] of o.goods) if (id === 'gas' || ITEMS[id]) this.add('ord:', id, n);
    floatText.toast(`<b>−${money(o.price)}</b> on Pruneau's account.`, 'coin', 3);
    await this.gerard(o.reply);
  }

  private async work(): Promise<void> {
    const g = this.g, job = this.job();
    if (job) {
      await this.you('About that job.');
      const have = job.kind === 'logs' ? this.logs().filter((p) => p.spec.species === job.species && p.len >= (job.minLen ?? 0)).length : (num(g, `out:${job.item}`) ?? 0);
      await this.gerard(have >= job.n ? 'Réjean will take them tonight. Cheque in the box.' : `${job.text}. Réjean takes what\'s there before light.`);
      return;
    }
    await this.you('Any work going?');
    const next = JOBS.findIndex((j) => !has(g, `jobdone:${j.id}`));
    if (next < 0) { await this.gerard('Nothing. The mill\'s slow and so am I. Sell me logs at the scale.'); return; }
    await this.gerard(JOBS[next].offer);
    const i = await talk.choose(['I\'ll do it.', 'Not now.'], { ask: 'Gérard' });
    if (i === 0) { setNum(g, 'job', next); await this.you('I\'ll do it.'); await this.gerard('Good. On the landing, or in the box. Réjean knows.'); floatText.toast(`Pruneau's job: ${JOBS[next].text}.`, 'pin', 4); dirty(); }
    else await this.you('Not now.');
  }

  // ---------------------------------------------------------------------------------------------- Wednesdays at nine
  /** his set calls in his order by itself, in his voice, from your cabin */
  private wednesday(): void {
    const g = this.g, s = this.s;
    void (async () => {
      const src = this.setSource();
      await cb.open(g, src);
      await this.say('ray', 'Tremblay camp · CB', 'Pruneau\'s, Pruneau\'s. Tremblay camp. ...The usual. For Thursday. Two jerky.');
      await s.clock.wait(1.2);
      await this.gerard('...Copy, Tremblay camp. ...Copy.');
      cb.close(g);
      addFear(g, 0.12);
      s.log('radio', has(g, 'tab_seen') ? 'His set called in his order. His voice. From here.' : 'The radio called somebody\'s order in. "Tremblay camp."');
      setTimeout(() => think(has(g, 'tab_seen') ? 'Nobody touched it. Nobody. The handset\'s on its hook.' : 'The handset\'s on its hook. ...Who was that?', 4), 1500);
    })();
  }

  // ---------------------------------------------------------------------------------------------- the book
  private todo(g: Game): { text: string; done: boolean }[] {
    const out: { text: string; done: boolean }[] = [];
    const job = this.job();
    if (job) out.push({ text: `Pruneau's job: ${job.text}`, done: false });
    if ((num(g, 'gascarry') ?? 0) > 0) out.push({ text: 'Carry the gas up to the generator shed', done: false });
    return out;
  }

  /** tests and the debug panel: n logs of a kind dropped on the landing bunks */
  debugLogs(n = 4, species = 'spruce', len = 3): void {
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, this.deckRot + Math.PI / 2, 0, 'YXZ'));
    for (let i = 0; i < n; i++) {
      const p = new WoodPiece({ species: species as Species, stem: [{ y: 0, r: 0.17, x: 0, z: 0 }, { y: len, r: 0.14, x: 0, z: 0 }], y0: 0, y1: len, seed: 7100 + i, quality: 0.9 });
      // a piece's stem runs up its local Y from 0 to len: centre it across the bunks
      const axis = new THREE.Vector3(0, 1, 0).applyQuaternion(q);
      const off = new THREE.Vector3(0, 0, (i % 3 - 1) * 0.45).applyAxisAngle(new THREE.Vector3(0, 1, 0), this.deckRot);
      p.spawn(this.deckPos.clone().add(off).addScaledVector(axis, -len / 2).setY(this.deckPos.y + 0.6 + Math.floor(i / 3) * 0.4), q);
      this.g.chop.addPiece(p);
    }
  }

  // ---------------------------------------------------------------------------------------------- every frame
  update(dt: number): void {
    const g = this.g;
    this.zones.update(dt, g.chop.pieces);
    // the bush keeps ground colliders only round you (64 m): logs left resting on the landing would drop through the
    // world once you walk home, so from 40 m off they're pinned where they lie, and let go a second after you're back
    if (g.player.pos.distanceTo(this.deckPos) > 40) {
      this.nearT = 0;
      for (const p of this.zones.get('landing')?.inside ?? []) if (p.body && !this.pinned.has(p)) { p.body.setBodyType(RAPIER.RigidBodyType.Fixed, false); this.pinned.add(p); }
    } else if (this.pinned.size && (this.nearT += dt) > 1) {
      for (const p of this.pinned) if (p.body) p.body.setBodyType(RAPIER.RigidBodyType.Dynamic, true);
      this.pinned.clear();
    }
    // the letter's second sheet, once the first is put down
    if (this.after) {
      if ((g as unknown as { reading: unknown }).reading || g.mode !== 'walk') this.afterT = 0;
      else if ((this.afterT += dt) > 0.35) { g.readPaper(this.after.blocks, this.after.seed); this.after = null; }
    }
    // the reply picker runs off the talk system's late update; if that isn't installed, drive it here
    if (!talk.closeup && talk.choice.open) talk.choice.update(dt);
    // the lid
    if (this.lid) { this.lidT = Math.max(0, this.lidT - dt); const want = this.lidT > 0.6 ? -1.15 : 0; this.lid.rotation.x += (want - this.lid.rotation.x) * Math.min(1, dt * 6); }
    if (this.idle) { this.idleT -= dt; if (this.idleT <= 0) { this.idle.stop(4); this.idle = null; } }
    this.t -= dt;
    if (this.t > 0) return;
    this.t = 0.5;
    if (bigWorld(g) || !storyLive(g)) return;
    if (!this.rack && this.rackTries++ < 60) this.rackLine();
    // the run, once a night (a long sleep or a blackout still gets it: it's done by the time you look)
    if (g.hour >= RUN_AT && g.hour < 12 && num(g, 'run') !== g.day) this.run();
    if (this.parcelMesh) this.parcelMesh.visible = this.parcelHere() && !(num(g, 'tookparcel') === g.day);
    // gas up to the shed
    const cans = num(g, 'gascarry') ?? 0;
    if (cans > 0 && homeInstalled()) {
      const gen = g.home.generator as unknown as { pos: THREE.Vector3; can?: number };
      if (g.player.pos.distanceTo(gen.pos) < 4.5) {
        this.drop('', 'gascarry');
        if (typeof gen.can === 'number') gen.can += cans;
        g.sound('place_wood', gen.pos, 0.5, 0.7);
        think('The full cans by his empty one. Gas for a while.', 3);
        dirty();
      }
    } else if (cans > 0 && !homeInstalled()) this.drop('', 'gascarry');
    // Wednesday, nine o'clock: his set calls his order in
    const s = this.s;
    if (g.day % 7 === THURSDAY - 1 && g.hour >= 21 && g.hour < 21.6 && !has(g, `wedcall:${g.day}`) && has(g, 'cache1') && s.atHome(45) && !s.busy && g.mode === 'walk' && !this.d?.running && this.powered()) {
      set(g, `wedcall:${g.day}`);
      this.wednesday();
    }
    // a parcel taken is a parcel owed: something comes for it in the small hours
    const took = num(g, 'tookparcel');
    if (took !== null && took === g.day && g.hour >= 23.2 && !has(g, `owed:${took}`) && this.d && s.atHome(40)) {
      set(g, `owed:${took}`);
      this.d.force('knocks');
    }
  }
}
