// r13-arc: the day / evening / night loop around the story. By day you work (logs on the landing, Pruneau's jobs on
// the CB, the line, the camp; src/game/nights/supply.ts has the end of the road); from 16:30 the bush tells you to get home, and the evening has its chores: wood in for the night, fuel in
// the generator, a hot supper, a plate on the porch for the bush (Délima's rule), the bar across the door. How well
// you did them sets the night (the director's budget). The night does what it does. In the morning you pay for it or
// you don't: the plate's licked clean (or something left on it), or it took the difference from the crate; the window
// it broke lets the cold in till you board it; a broken night caps tomorrow's strength; Ray's trail camera by the
// woodshed has pictures of what walked round the cabin.
//
//   prep()   0..1 for the director: plate .3 (a cold plate .15), bar .2, wood .2, fuel .15, supper .15
import * as THREE from 'three';
import type { Game } from '../game';
import { ITEMS } from '../items';
import { SPOTS, heightAt } from '../../world/layout';
import { CABIN } from '../../places/cabin';
import { buildProduct } from '../../places/products';
import { registerInteractable } from '../interact';
import { objectiveSources, type Objective } from '../../ui/objectives';
import { hud } from '../../ui/hud';
import { cineUI } from '../cinematic/overlay';
import { homeInstalled } from '../../world/power/api';
import { has, set, clear, num, setNum, noted, mealsHeld, pay } from '../stories/kit';
import { chapter } from '../stories/arc';
import type { Block } from '../../ui/paper';
import type { Stage, LogEntry, DoorCtl } from './stage';
import type { NightDirector } from './director';
import type { Supply } from './supply';
import { fillType } from '../../ui/typeset';
import { UI_SERIF } from '../../ui/type';
import { Heart } from './sfx';
import { phaseOf, nightNo, storyLive, prologueOwns, fear, addFear, setFear, debt, setDebt, barred, windowBroken } from './state';

const D2 = CABIN.D / 2;
const COLD_FOOD = ['jerky', 'bread', 'cookies', 'berries', 'nuts', 'fish', 'bacon', 'beans', 'eggs', 'chanterelle'];
/** what's left on the porch plate after a hot supper was set out (in order, one a night) */
const GIFTS: { text: string; note?: string; give?: [string, number]; money?: number }[] = [
  { text: 'Licked clean. Three old coins on the plate, green with age. Company scrip. Three dollars and twelve cents.', note: 'Three dollars twelve. What the Company paid the dead men\'s families.', money: 3.12 },
  { text: 'Licked clean. A pocket watch on the plate, wet. Stopped at 2:47. "H.B." scratched inside the lid.', note: 'A watch stopped at 2:47. H.B. Hollis Beattie was the cookee. He was seventeen.' },
  { text: 'Licked clean. A trout on the step. Not caught. Taken apart, and laid out the way you\'d lay out a fish you meant to put back together.', give: ['fish', 1] },
  { text: 'Licked clean. A tooth on the plate. A man\'s. There\'s a filling in it.', note: 'A man\'s tooth, filled. Somebody\'s dentist in 1950 did good work.' },
  { text: 'Licked clean. His reading glasses, folded on the plate. Ray was buried in his reading glasses.', note: 'His glasses. They buried him in them. I saw them do it.' },
];
const COLD = [
  'Licked clean. Something carried the plate down to the bottom step, like a dog brings its bowl.',
  'Licked clean. Scratches round the rim of the plate. Four. Then four again.',
  'Licked clean. It was cold food. The plate\'s been turned upside down.',
];

/** the evening's to-do, each with how much it counts */
interface Chore { id: string; text: string; done: boolean; w: number }

export class Loop {
  /** night the porch plate was set (null: not tonight) and whether it was hot */
  private plate: THREE.Object3D | null = null;
  private plateFood: THREE.Object3D | null = null;
  private bar: THREE.Mesh | null = null;
  private board: THREE.Mesh | null = null;
  private cam: THREE.Group | null = null;
  private heart = new Heart();
  /** kcal eaten since 16:00 today, cooked today */
  private eaten = 0;
  private lastKcal = 0;
  private cookedDay = -1;
  private woodIn = 0;
  private woodDay = -1;
  private wokeNight = -1;
  private nudged = -1;
  private morningLines: string[] = [];
  private morningT = -1;
  private lastHour = 0;
  private outAfterDark = 0;
  /** r13-arc: the end of the road (the supply box, the CB): set by installNights */
  supply: Supply | null = null;

  constructor(readonly g: Game, readonly s: Stage, readonly d: NightDirector) {
    d.prep = () => this.prep();
    this.lastKcal = g.survival.kcal;
    this.lastHour = g.hour;
    g.events.on('cooked', () => { if (g.hour >= 14) this.cookedDay = g.day; });
    g.events.on('piece', (e: { where: string }) => {
      if (e.where !== 'woodbox' && e.where !== 'stove') return;
      if (this.woodDay !== this.dayKey()) { this.woodDay = this.dayKey(); this.woodIn = 0; }
      this.woodIn++;
    });
    g.events.on('slept', () => this.morning(true));
    objectiveSources.unshift((gg) => this.objective(gg));
    this.wrapSleep();
    this.wrapDoor();
  }

  /** the evening and the night after it share a key (the day the evening was on) */
  private dayKey(): number { return this.g.hour >= 12 ? this.g.day : this.g.day - 1; }

  // ---------------------------------------------------------------------------------------------- the props
  /** build the porch plate, the door bar, the board and the trail camera once the cabin is there */
  build(): void {
    const g = this.g, s = this.s, grp = g.cabin?.group;
    if (!grp || this.plate) return;
    // the plate for the bush, on the porch boards beside the door
    const plate = buildProduct('enamel_plate');
    plate.position.set(-0.15, CABIN.FLOOR + 0.01, D2 + 0.5);
    plate.scale.multiplyScalar(1.25);
    plate.name = 'bush_plate';
    grp.add(plate);
    const hit = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.2, 0.42), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.set(-0.15, CABIN.FLOOR + 0.08, D2 + 0.5);
    grp.add(hit);
    registerInteractable(hit, {
      kind: 'custom', reach: 2.2,
      label: () => this.plateLabel(),
      use: () => this.usePlate(),
    });
    this.plate = plate;
    // the bar: a plank across the door inside, in two iron brackets; leaning by the door when it's up
    const wood = new THREE.MeshStandardMaterial({ color: 0x6b5338, roughness: 0.9 });
    const bar = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.13, 0.05), wood);
    bar.castShadow = true;
    grp.add(bar);
    this.bar = bar;
    for (const sx of [-0.55, 0.55]) {
      const br = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.18, 0.1), new THREE.MeshStandardMaterial({ color: 0x2a2724, roughness: 0.6, metalness: 0.6 }));
      br.position.set(-1.05 + sx, CABIN.FLOOR + 1.02, D2 - 0.22);
      grp.add(br);
    }
    registerInteractable(bar, { kind: 'custom', reach: 2.4, label: () => (barred(g) ? 'Lift the bar' : 'Bar the door'), use: () => this.toggleBar() });
    this.placeBar();
    // the board over the broken window (shown once it's boarded)
    const board = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.9, 1.05), wood);
    board.position.set(-CABIN.W / 2 - 0.05, 1.81, -0.3);
    board.visible = false;
    grp.add(board);
    this.board = board;
    const winHit = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.95, 1.1), new THREE.MeshBasicMaterial({ visible: false }));
    winHit.position.set(-CABIN.W / 2 + 0.12, 1.81, -0.3);
    grp.add(winHit);
    registerInteractable(winHit, {
      kind: 'custom', reach: 2.4,
      label: () => (windowBroken(g) ? (this.carried() ? 'Board up the window' : 'The window\'s broken (carry a split piece to board it)') : ''),
      use: () => this.boardWindow(),
      enabled: () => windowBroken(g),
    });
    this.board.visible = has(g, 'win_boarded') && !windowBroken(g);
    // Ray's trail camera on a stake by the woodshed, looking at the porch
    const cam = new THREE.Group();
    const post = new THREE.Mesh(new THREE.BoxGeometry(0.08, 1.5, 0.08), wood);
    post.position.y = 0.75;
    cam.add(post);
    const box = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.19, 0.08), new THREE.MeshStandardMaterial({ color: 0x3c4630, roughness: 0.85 }));
    box.position.set(0, 1.42, 0.07);
    cam.add(box);
    const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.02, 12), new THREE.MeshStandardMaterial({ color: 0x0b0b0c, roughness: 0.2 }));
    lens.rotation.x = Math.PI / 2; lens.position.set(0, 1.46, 0.115);
    cam.add(lens);
    const led = new THREE.Mesh(new THREE.SphereGeometry(0.006, 6, 4), new THREE.MeshBasicMaterial({ color: 0xff2a1a }));
    led.position.set(0.035, 1.39, 0.112);
    cam.add(led);
    cam.position.copy(s.local(7.6, 0, D2 + 5.2));
    cam.position.y = heightAt(cam.position.x, cam.position.z);
    const look = s.doorOut;
    cam.rotation.y = Math.atan2(look.x - cam.position.x, look.z - cam.position.z);
    cam.name = 'ray_trailcam';
    g.scene.add(cam);
    registerInteractable(box, { kind: 'custom', reach: 2.4, label: () => 'Check Ray\'s trail camera', use: () => this.readCamera() });
    registerInteractable(post, { kind: 'custom', reach: 2.4, label: () => 'Check Ray\'s trail camera', use: () => this.readCamera() });
    this.cam = cam;
    this.syncPlate();
  }

  // ---------------------------------------------------------------------------------------------- the porch plate
  private plateNight(): number | null { return num(this.g, 'pplate'); }
  private plateSet(): boolean { return this.plateNight() === this.tonightKey(); }
  /** the night key for chores: the coming night (after noon) or this one (before dawn) */
  private tonightKey(): number { return nightNo(this.g); }
  private food(): { id: string; hot: boolean } | null {
    const g = this.g;
    const held = g.hands?.heldItem;
    const meals = mealsHeld(g, ITEMS);
    if (held && ITEMS[held]?.tags?.includes('meal')) return { id: held, hot: true };
    if (meals.length) return { id: meals[0], hot: true };
    if (held && ITEMS[held]?.food && !ITEMS[held]?.food?.drink) return { id: held, hot: false };
    const c = COLD_FOOD.find((id) => g.owns(id));
    return c ? { id: c, hot: false } : null;
  }
  private plateLabel(): string {
    if (this.plateSet()) return has(this.g, 'pplate_hot') ? 'The plate for the bush (supper on it)' : 'The plate for the bush (scraps on it)';
    const f = this.food();
    if (!f) return 'The plate for the bush (I have nothing to put on it)';
    return `Set ${ITEMS[f.id]?.name.toLowerCase() ?? f.id} on the plate for the bush`;
  }
  private usePlate(): void {
    const g = this.g;
    if (this.plateSet()) { this.s.think('It\'s out. Leave it. Don\'t watch it.', 2.5); return; }
    if (g.hour >= 5 && g.hour < 15) { this.s.think('At supper. One plate for the bush, every night. Hot, Délima wrote, not scraps.', 4); return; }
    const f = this.food();
    if (!f) { this.s.think('Nothing to put on it. Jerky, bread, berries. Something.', 3); return; }
    g.take(f.id);
    if (g.hands?.heldItem === f.id && !g.owns(f.id)) g.hands.equip(null);
    setNum(g, 'pplate', this.tonightKey());
    if (f.hot) set(g, 'pplate_hot'); else clear(g, 'pplate_hot');
    this.syncPlate(f.id);
    g.sound('bottle_set', this.plate?.getWorldPosition(new THREE.Vector3()), 0.5);
    this.s.think(f.hot ? 'Hot. One plate for the bush. ...Don\'t stand here watching the trees.' : 'Cold, but it\'s something. Délima said hot. ...It\'ll have to do.', 4);
  }
  private syncPlate(id?: string): void {
    this.plateFood?.removeFromParent();
    this.plateFood = null;
    if (!this.plateSet() || !this.plate) return;
    const m = (id ? this.g.toolModel(id) : null) ?? buildProduct(has(this.g, 'pplate_hot') ? 'enamel_bowl' : 'jar_preserves');
    m.scale.multiplyScalar(0.8);
    m.position.copy(this.plate.position).add(new THREE.Vector3(0, 0.02, 0));
    this.plate.parent?.add(m);
    this.plateFood = m;
  }

  // ---------------------------------------------------------------------------------------------- the bar
  private placeBar(): void {
    const b = this.bar;
    if (!b) return;
    if (barred(this.g)) { b.position.set(-1.05, CABIN.FLOOR + 1.02, D2 - 0.25); b.rotation.set(0, 0, 0); }
    else { b.position.set(-1.05 - 0.92, CABIN.FLOOR + 0.62, D2 - 0.3); b.rotation.set(0, 0, Math.PI / 2 - 0.12); }
  }
  private toggleBar(): void {
    const g = this.g;
    if (barred(g)) { clear(g, 'barred'); g.sound('place_wood', this.s.doorIn, 0.7, 0.9); }
    else {
      if (this.s.door?.open) { this.s.think('Shut the door first.', 2); return; }
      set(g, 'barred'); g.sound('place_wood', this.s.doorIn, 0.9, 0.75);
      if (set(g, 'barred_once')) this.s.think('Barred. Ray put the brackets in. ...Why would a man alone in the bush bar his door?', 4.5);
    }
    this.placeBar();
  }
  /** a barred door doesn't open (from either side), until the bar comes up */
  private wrapDoor(): void {
    const tryWrap = () => {
      const ctl = this.s.door as (DoorCtl & { __r13?: boolean }) | null;
      if (!ctl || ctl.__r13) return !!ctl;
      const use = ctl.use, label = ctl.label;
      ctl.use = (c?: unknown) => {
        if (barred(this.g) && !ctl.open) { this.s.think(this.s.inCabin() ? 'It\'s barred. Lift the bar first.' : 'Barred from inside. ...I barred it. I\'m out here.', 2.5); this.g.sound('door_close', this.s.doorIn, 0.4, 1.3); return; }
        use.call(ctl, c);
      };
      ctl.label = (c?: unknown) => (barred(this.g) && !ctl.open ? 'Barred' : label.call(ctl, c));
      ctl.__r13 = true;
      return true;
    };
    if (!tryWrap()) { const f = () => { if (tryWrap()) { const i = this.g.updaters.indexOf(f); if (i >= 0) this.g.updaters.splice(i, 1); } }; this.g.updaters.push(f); }
  }

  // ---------------------------------------------------------------------------------------------- the window
  private carried(): { piece: unknown } | null {
    const h = this.g.hands?.held as { kind: string; piece?: unknown } | undefined;
    return h && h.kind === 'carry' && h.piece ? { piece: h.piece } : null;
  }
  private boardWindow(): void {
    const g = this.g;
    if (!windowBroken(g)) return;
    const c = this.carried();
    if (!c) { this.s.think('Glass all over the floor and the rain coming in. A split piece would board it, for now.', 4); return; }
    const p = g.hands.consumeCarried();
    if (p) g.chop.removePiece(p);
    clear(g, 'win_broken');
    set(g, 'win_boarded');
    if (this.board) this.board.visible = true;
    g.sound('place_wood', this.s.windows()[1].at, 1, 0.8);
    this.s.think('Boarded. It\'ll keep the rain out. Not much else.', 3.5);
  }

  // ---------------------------------------------------------------------------------------------- the chores
  chores(): Chore[] {
    const g = this.g, h = g.home;
    const out: Chore[] = [];
    const woodOk = (g.stove.lit && g.stove.fuel >= 4) || (this.woodDay === this.dayKey() && this.woodIn >= 4);
    out.push({ id: 'wood', text: g.stove.lit ? `Wood in for the night (${Math.min(4, Math.floor(g.stove.fuel))}/4 kg in the stove)` : 'Wood in, and the stove lit for the night', done: woodOk, w: 0.2 });
    if (homeInstalled()) {
      // r13-arc: no store: gas comes up with Réjean (order it on the CB, carry the cans up to the shed)
      const can = (h.generator as unknown as { can?: number }).can ?? 1, carry = (num(g, 'gascarry') ?? 0) > 0;
      const why = h.generator.fuel >= 0.5 ? '' : carry ? '. Carry the cans up from the landing' : can <= 0.05 ? '. The can\'s dry: order gas on the CB' : '';
      out.push({ id: 'fuel', text: `Fuel in the generator (${Math.round(h.generator.fuel * 100)}%, half a tank at least)${why}`, done: h.generator.fuel >= 0.5, w: 0.15 });
    }
    const ate = this.eaten >= 300 || this.cookedDay === g.day;
    out.push({ id: 'supper', text: 'Eat a hot supper', done: ate, w: 0.15 });
    out.push({ id: 'plate', text: 'Set a plate on the porch for the bush', done: this.plateSet(), w: 0.3 });
    out.push({ id: 'bar', text: 'Bar the door', done: barred(g), w: 0.2 });
    return out;
  }
  prep(): number {
    const cs = this.chores();
    let tot = 0, got = 0;
    for (const c of cs) {
      tot += c.w;
      if (!c.done) continue;
      got += c.id === 'plate' && !has(this.g, 'pplate_hot') ? c.w * 0.5 : c.w;
    }
    return tot > 0 ? got / tot : 0.5;
  }

  // ---------------------------------------------------------------------------------------------- the objective line
  private objective(g: Game): Objective | null {
    const s = this.s;
    if (s.goal) return { id: `night:${s.goal.text}`, text: s.goal.text, kicker: s.goal.kicker ?? 'Tonight', target: s.goal.target ?? null, reach: 2.5 };
    if (!storyLive(g) || prologueOwns() || !this.plate) return null;
    // the finale's evening belongs to the story (supper's at the camp, the hammer at sundown)
    if (chapter(g) === 5 && has(g, 'supper')) return null;
    const ph = phaseOf(g.hour);
    const home = SPOTS.cabin;
    const far = Math.hypot(g.player.pos.x - home.x, g.player.pos.z - home.z) > 60;
    if ((g.hour >= 16.5 && g.hour < 24) || g.hour < 4) {
      if (far && (g.hour >= 16.5 || g.hour < 4)) return { id: 'loop:home', kicker: g.hour >= 19 || g.hour < 4 ? 'It\'s dark' : 'The light\'s going', text: 'Get home to the cabin', target: () => s.doorOut, reach: 6 };
      const cs = this.chores();
      if (cs.some((c) => !c.done) && (ph === 'evening' || g.hour >= 16.5 || g.hour < 1)) {
        return { id: 'loop:chores', kicker: `Before dark · night ${nightNo(g)}`, text: 'Get the cabin ready for the night', steps: cs.map((c) => ({ id: c.id, text: c.text, done: c.done })), target: this.choreTarget(cs), reach: 3 };
      }
      if (g.hour >= 20.5 || g.hour < 4) return { id: 'loop:sleep', kicker: `Night ${nightNo(g)}`, text: 'Sleep in his bunk. Whatever comes, comes', target: () => s.bed, reach: 2.5 };
    }
    // the morning: the plate, the camera
    if (g.hour >= 5.5 && g.hour < 11 && this.cam && has(g, `camnew:${this.g.day}`)) return { id: 'loop:cam', kicker: 'Morning', text: 'Check Ray\'s trail camera by the woodshed', target: this.cam, reach: 2.5 };
    // r13-arc: the truck's been; and when the food's nearly gone, the CB
    const sp = this.supply;
    if (sp && g.hour >= 5.5 && g.hour < 11 && has(g, 'boxnew') && has(g, 'cache1')) return { id: 'loop:box', kicker: 'Morning', text: 'Réjean\'s been. Check the supply box at the landing', target: sp.boxPos, reach: 2.6 };
    if (sp && has(g, 'letter') && g.hour >= 7 && g.hour < 20.5 && this.foodLow() && !this.ordered()) return { id: 'loop:order', kicker: 'Low on food', text: 'Call Pruneau\'s on the CB at his desk. Order groceries', target: () => s.radioPos(), reach: 2.2 };
    void ph;
    return null;
  }
  /** r13-arc: under a day's worth of food, carried and in the crate */
  private foodLow(): boolean {
    const inv = this.g.inv as unknown as { items: Map<string, number>; stash?: Map<string, number> };
    let kcal = 0;
    for (const m of [inv.items, inv.stash]) if (m) for (const [id, n] of m) kcal += (ITEMS[id]?.food?.kcal ?? 0) * n;
    return kcal < 1800;
  }
  private ordered(): boolean { for (const f of this.g.flags) if (f.startsWith('st:ord:') || f.startsWith('st:box:')) return true; return false; }
  private choreTarget(cs: Chore[]): THREE.Vector3 | (() => THREE.Vector3) | null {
    const s = this.s, first = cs.find((c) => !c.done);
    if (!first) return null;
    if (first.id === 'wood') return s.inCabin() ? s.stove : this.g.cabin?.anchors?.woodshed_stack?.getWorldPosition(new THREE.Vector3()) ?? s.stove;
    if (first.id === 'fuel') return this.g.home.generator.pos.clone();
    if (first.id === 'plate') return this.plate?.getWorldPosition(new THREE.Vector3()) ?? s.doorOut;
    if (first.id === 'bar') return s.doorIn;
    return null;
  }

  // ---------------------------------------------------------------------------------------------- sleep
  /** sleeping through a night that still has something in it: you're woken for it at 2:47 */
  private wrapSleep(): void {
    const g = this.g, prev = g.placeAction;
    g.placeAction = (name, ctx) => {
      if (name === 'sleep' && (this.d.running || this.s.busy) && storyLive(g)) { this.s.think('Sleep? Now? ...Not with that out there.', 3); return; }
      if (name === 'sleep' && this.wake()) return;
      prev(name, ctx);
    };
  }
  private wake(): boolean {
    const g = this.g, d = this.d;
    if (!storyLive(g) || prologueOwns() || !d.enabled || d.hold()) return false;
    if (g.hour > 6 && g.hour < 20.5) return false;
    if (g.hour >= 3.4 && g.hour < 12) return false;
    if (this.wokeNight === nightNo(g)) return false;
    if (!d.tonight || d.tonight.n !== nightNo(g)) d.plan();
    if (!d.due()) return false;
    this.wokeNight = nightNo(g);
    const T = d.tonight!;
    const at = T.setpiece && !T.spStarted ? 2 + 47 / 60 : 1.4 + Math.random() * 1.6;
    g.mode = 'sleep';
    hud.fadeTo(true, 2);
    setTimeout(() => {
      const hours = (at - g.hour + 24) % 24;
      for (let i = 0; i < Math.round(hours * 6); i++) g.stove.update(600, -1);
      if (g.hour > 12) { g.day++; g.survival.day = g.day; g.newDay(); }
      g.hour = at;
      g.survival.stamina = Math.max(g.survival.stamina, 0.6);
      g.mode = 'walk';
      g.player.enabled = true;
      hud.fadeTo(false, 1.6);
      setDebt(g, debt(g) + 1);
      T.nextIn = Math.min(T.nextIn, 10);
      this.s.think(T.setpiece && !T.spStarted ? 'Awake. Wide awake, and I don\'t know why. ...2:47.' : 'Something woke me. ...What was that?', 4);
    }, 2500);
    return true;
  }

  // ---------------------------------------------------------------------------------------------- the morning
  /** the night is over: what it cost (slept: woke in the bunk at 7; else the clock crossed 7 awake) */
  private morning(slept: boolean): void {
    const g = this.g;
    if (!storyLive(g)) return;
    const n = g.day; // the night that just ended
    if (!set(g, `morn:${n}`)) return;
    const log = this.s.tonight(n);
    const lines: string[] = [];
    // the plate
    if (this.plateNight() === n) {
      if (has(g, 'pplate_hot')) {
        const k = num(g, 'gifts') ?? 0;
        if (k < GIFTS.length && (k === 0 || Math.random() < 0.75)) {
          const gift = GIFTS[k];
          setNum(g, 'gifts', k + 1);
          if (gift.money) pay(g, gift.money);
          if (gift.give) g.give(gift.give[0], gift.give[1]);
          if (gift.note) noted(g, gift.note);
          lines.push(gift.text);
        } else lines.push('The plate\'s licked clean. Washed, almost. Hot was right.');
        addFear(g, -0.06);
      } else {
        lines.push(COLD[n % COLD.length]);
      }
      clear(g, 'pplate_hot');
      g.flags.delete(`st:pplate=${n}`);
      this.syncPlate();
    } else if (nightNo(g) >= 3) {
      const took = COLD_FOOD.filter((id) => g.inv.stashTake(id, 1) > 0).slice(0, 2);
      lines.push(took.length ? `No plate out last night. ...The crate's open. It took the difference: ${took.map((id) => ITEMS[id]?.name.toLowerCase() ?? id).join(', ')}.` : 'No plate out last night. The crate\'s been gone through. There was nothing in it to take. ...It\'ll remember that.');
      addFear(g, 0.06);
    }
    // the line's back by morning (the Hydro truck, or the storm passing); the tank is what the night left in it
    if (homeInstalled() && g.home.power.source !== 'grid') g.home.power.restore();
    // the cold: a broken window, a door left open, the fire out
    if (windowBroken(g)) { lines.push('The cabin\'s like a fridge. The broken window. Board it before tonight.'); g.survival.warmth = Math.min(g.survival.warmth, 0.4); }
    // sleep: a broken night caps the day
    // (being woken already cost an hour; a hard night costs more, a quiet one gives some back)
    const hard = log.length >= 3 || log.some((e) => e.id.startsWith('sp_'));
    setDebt(g, !slept ? debt(g) + 4 : hard ? debt(g) + 1 : log.length <= 1 ? Math.max(0, debt(g) - 3) : debt(g));
    if (slept) g.survival.stamina = Math.min(g.survival.stamina, this.staminaCap());
    // fear falls with a quiet night and daylight
    addFear(g, log.length === 0 ? -0.12 : -0.04);
    if (log.some((e) => e.cam)) set(g, `camnew:${g.day}`);
    if (debt(g) >= 3) lines.push(debt(g) >= 6 ? 'I didn\'t sleep. My hands won\'t stop shaking. I\'ll be useless with the axe today.' : 'Slept badly. Heavy arms. It\'ll be a slow day.');
    if (lines.length) { this.morningLines = lines; this.morningT = slept ? 4.5 : 1.5; }
  }
  /** the most stamina a short night leaves you */
  staminaCap(): number { return Math.max(0.45, 1 - debt(this.g) * 0.06); }

  // ---------------------------------------------------------------------------------------------- the trail camera
  private readCamera(): void {
    const g = this.g;
    clear(g, `camnew:${g.day}`);
    // the last three nights it saw something, newest first
    const shots: { n: number; e: LogEntry }[] = [];
    for (let n = nightNo(g); n > nightNo(g) - 6 && shots.length < 4; n--) for (const e of this.s.tonight(n)) if (e.cam && shots.length < 4) shots.push({ n, e });
    if (!shots.length) { this.s.think(g.hour > 17 || g.hour < 6 ? 'Rain, rain, a moth, rain. Nothing yet.' : 'Seventy pictures of rain and one of a moth. Nothing.', 3.5); return; }
    const blocks: Block[] = [{ t: 'h', text: 'CAM1 · PORCH', hand: 'type' }];
    for (const { n, e } of shots) {
      const hh = Math.floor(e.hour), mm = Math.floor((e.hour - hh) * 60);
      blocks.push({ t: 'sketch', h: 96, draw: (c, x, y, w, h) => drawFrame(c, x, y, w, h, e.cam!, n, chapter(g)) });
      blocks.push({ t: 'small', text: `NIGHT ${n}  ${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}  IR  ${-1 - (n % 5)}°C`, hand: 'type' });
    }
    g.readPaper(blocks, 900 + nightNo(g));
    g.sound('flashlight_click', this.cam?.position, 0.5);
    if (set(g, 'cam_read')) setTimeout(() => this.s.think('Ray put a camera on his own porch. ...He knew. He wanted to see what came.', 5), 600);
  }

  // ---------------------------------------------------------------------------------------------- per frame
  update(dt: number): void {
    const g = this.g;
    if (!this.plate) this.build();
    if (!storyLive(g)) { this.lastHour = g.hour; this.lastKcal = g.survival.kcal; return; }
    // eating after four counts toward supper
    if (g.hour >= 16 || g.hour < 2) { const dk = g.survival.kcal - this.lastKcal; if (dk > 40 && dk < 3000) this.eaten += dk; }
    if (g.hour >= 7 && g.hour < 16) this.eaten = 0;
    this.lastKcal = g.survival.kcal;
    // the clock crossed 7 with you awake: the night's over all the same
    if (this.lastHour < 7 && g.hour >= 7 && g.mode !== 'sleep' && (g.hour - this.lastHour) < 1) this.morning(false);
    this.lastHour = g.hour;
    // the morning's thoughts, one after another
    if (this.morningT >= 0 && g.mode === 'walk') {
      this.morningT -= dt;
      if (this.morningT < 0) {
        const l = this.morningLines.shift();
        if (l) { this.s.think(l, Math.min(8, 3 + l.length / 22)); this.morningT = this.morningLines.length ? Math.min(8, 3 + l.length / 22) + 0.4 : -1; }
      }
    }
    // a short night: the arms are heavy all day
    if (g.hour > 7 && g.hour < 20 && debt(g) >= 2) g.survival.stamina = Math.min(g.survival.stamina, this.staminaCap());
    // the light's going: home
    const far = Math.hypot(g.player.pos.x - SPOTS.cabin.x, g.player.pos.z - SPOTS.cabin.z);
    if (g.hour >= 16.5 && g.hour < 17 && far > 150 && this.nudged !== g.day && g.mode === 'walk') {
      this.nudged = g.day;
      this.s.think('The light\'s going. Dark by seven up here. Home: wood, supper, the plate. Don\'t be out here after dark.', 5.5);
    }
    // out after dark: it notices
    if ((g.hour >= 20 || g.hour < 5) && far > 80 && !g.indoors && g.mode === 'walk') {
      this.outAfterDark += dt;
      if (this.outAfterDark > 30) { this.outAfterDark = 0; addFear(g, 0.02); if (this.d.tonight) this.d.tonight.nextIn = Math.min(this.d.tonight.nextIn, 20); }
    } else this.outAfterDark = Math.max(0, this.outAfterDark - dt);
    // the cold through the broken window
    if (windowBroken(g) && this.s.inCabin()) g.stove.roomTemp = Math.max(-4, g.stove.roomTemp - dt * 0.004 * g.timeScale);
    // fear: falls by day, the heart and the edges by night
    if (phaseOf(g.hour) === 'day') setFear(g, fear(g) - dt * g.timeScale / 3600 * 0.015);
    const night = phaseOf(g.hour) === 'night';
    this.heart.update(dt, fear(g), night && g.mode === 'walk');
    const vig = (cineUI as unknown as { vignette?: (k: number, secs?: number) => void }).vignette;
    if (vig) { const k = night && g.mode === 'walk' ? Math.max(0, fear(g) - 0.35) * 1.2 : 0; if (Math.abs(k - this.vigK) > 0.05) { this.vigK = k; vig.call(cineUI, k, 2); } }
    if (this.bar && this.bar.userData.b !== barred(g)) { this.bar.userData.b = barred(g); this.placeBar(); }
    if (this.board) this.board.visible = has(g, 'win_boarded') && !windowBroken(g);
    // the plate's food goes in the night (when you're not looking)
    if (this.plateFood && this.plateNight() !== null && this.plateNight()! < nightNo(g)) this.syncPlate();
    if (this.plateFood && this.plateSet() && (g.hour >= 1 && g.hour < 5) && !this.s.looking(this.plateFood.getWorldPosition(new THREE.Vector3()), 1.0)) { this.plateFood.removeFromParent(); this.plateFood = null; }
  }
  private vigK = 0;
}

// ---------------------------------------------------------------------------------------------- the camera's pictures
/** one infrared frame from the trail camera, drawn: grain, the porch or the treeline, and what it caught */
function drawFrame(c: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, kind: string, n: number, ch: number): void {
  let seed = n * 977 + kind.length * 131;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  c.save();
  c.beginPath(); c.rect(x, y, w, h); c.clip();
  // the IR wash
  const gr = c.createLinearGradient(x, y, x, y + h);
  gr.addColorStop(0, '#2b2d2b'); gr.addColorStop(0.6, '#5b5d58'); gr.addColorStop(1, '#8a8b84');
  c.fillStyle = gr; c.fillRect(x, y, w, h);
  // trunks at the back
  for (let i = 0; i < 9; i++) { const tx = x + rnd() * w, tw = 2 + rnd() * 5; c.fillStyle = `rgba(20,22,20,${0.35 + rnd() * 0.4})`; c.fillRect(tx, y, tw, h * (0.55 + rnd() * 0.2)); }
  // the porch edge and the post
  if (kind === 'door' || kind === 'window' || kind === 'inside' || kind === 'ring') {
    c.fillStyle = '#9c9a90'; c.fillRect(x, y + h * 0.72, w, h * 0.06);
    c.fillStyle = '#3a3a36'; c.fillRect(x + w * 0.62, y + h * 0.18, w * 0.05, h * 0.56);
    c.fillStyle = '#1c1c1b'; c.fillRect(x + w * 0.7, y + h * 0.2, w * 0.18, h * 0.52);
  }
  // what it caught: taller and closer as the story goes on
  const k = Math.min(1, 0.3 + ch * 0.14);
  const fx = x + w * (kind === 'tree' ? 0.18 + rnd() * 0.2 : kind === 'shed' ? 0.08 : 0.42 + rnd() * 0.08), fh = h * (0.45 + k * 0.55);
  c.fillStyle = `rgba(8,8,8,${0.5 + k * 0.35})`;
  c.beginPath();
  c.ellipse(fx, y + h - fh * 0.62, w * 0.035 * (0.7 + k), fh * 0.5, 0, 0, Math.PI * 2);
  c.fill();
  c.fillRect(fx - w * 0.008, y + h - fh * 0.2, w * 0.006, fh * 0.2);
  c.fillRect(fx + w * 0.006, y + h - fh * 0.2, w * 0.006, fh * 0.2);
  // the long arms
  c.fillRect(fx - w * 0.05 * k, y + h - fh * 0.7, w * 0.006, fh * 0.55);
  // eyeshine (in the later chapters it looks at the camera)
  if (ch >= 2 || kind === 'tree') { c.fillStyle = '#f2f2e8'; c.fillRect(fx - 3, y + h - fh * 1.04, 2, 2); c.fillRect(fx + 2, y + h - fh * 1.04, 2, 2); }
  if (kind === 'ring') { c.fillStyle = 'rgba(30,30,30,.6)'; for (let i = 0; i < 14; i++) c.fillRect(x + w * (0.05 + i * 0.065), y + h * (0.86 + (i % 2) * 0.04), 4, 2); }
  // grain, the stamp
  for (let i = 0; i < 260; i++) { c.fillStyle = `rgba(${rnd() < 0.5 ? '255,255,255' : '0,0,0'},${rnd() * 0.18})`; c.fillRect(x + rnd() * w, y + rnd() * h, 1, 1); }
  c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(x, y + h - 9, w, 9);
  // r13-arc: the stamp in the type tokens' face (no hard-coded family); the REC dot drawn, not a glyph
  c.fillStyle = '#e8e6dc'; c.font = `7px ${UI_SERIF}`; fillType(c, 'CAM1', x + 3, y + h - 2.5, undefined, { face: 'ui', color: '#e8e6dc' });
  c.fillStyle = '#d23a2a'; c.beginPath(); c.arc(x + 31, y + h - 4.6, 1.6, 0, Math.PI * 2); c.fill();
  fillType(c, 'REC', x + 34, y + h - 2.5, undefined, { face: 'ui', color: '#e8e6dc' });
  c.restore();
}
