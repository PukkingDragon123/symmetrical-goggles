// Talk and paper: the mail at Pruneau's post wicket (Odile hands over Pépère's last letter, and later the letters
// he left in his cubbyhole for after; or you check the cubbyhole yourself), the
// campfire tales at the campground after dark (one a night; each teaches the Book a rule), and the story's pages
// in Ray's book (the chapter's to-do, the folks who've asked you for something, every page you've found, and
// the tales you've heard).
import * as THREE from 'three';
import type { Game } from '../game';
import type { Block } from '../../ui/paper';
import { SPOTS } from '../../world/layout';
import { NPCS, chatter, type Npc, type Line } from '../npcs';
import { talk } from '../talk';
import { registerInteractable } from '../interact';
import { has, set, num, setNum, think, noted, setBookPages, storyDirty, cleanStory } from './kit';
import { LETTERS, PAGES, WILL } from './text';
import { TALES, type Tale } from './tales';
import { folks, isDone } from './quests';
import { todoBlocks } from './arc';

// ---------------------------------------------------------------------------------------------- mail
const after = (g: Game, days: number) => has(g, 'ending') && g.day >= (num(g, 'ending_day') ?? 999) + days;
const MAIL: { id: string; when: (g: Game) => boolean }[] = [
  { id: 'ray', when: () => true },
  { id: 'township', when: (g) => g.day >= 1 },
  { id: 'lise', when: (g) => g.day >= 2 },
  { id: 'ministry', when: (g) => g.day >= 2 && !has(g, 'q:megan:wellness:on') },
  { id: 'company', when: (g) => has(g, 'camp') },
  { id: 'listener', when: (g) => isDone(g, 'odile', 'caller') },
  { id: 'lachance', when: (g) => g.contracts.some((c) => c.id === 'lost_axe' && c.state === 'paid') },
  { id: 'jojo', when: (g) => isDone(g, 'doug', 'jojo') },
  { id: 'post1', when: (g) => after(g, 1) },
  { id: 'post2', when: (g) => after(g, 3) },
  { id: 'post3', when: (g) => after(g, 5) },
  { id: 'post4', when: (g) => after(g, 7) },
];
export function waitingMail(g: Game): string[] { return MAIL.filter((m) => !has(g, `mail:${m.id}`) && m.when(g)).map((m) => m.id); }

export function deliver(g: Game, id: string): void {
  const L = LETTERS[id];
  if (!L || !set(g, `mail:${id}`)) return;
  g.readPaper(L.blocks, L.seed);
  if (id === 'ray') { set(g, 'letter'); noted(g, 'Pépère\'s last letter. Into the book, with the will.'); }
  else if (id.startsWith('post')) noted(g, 'Another of his letters from the cubbyhole. Into the book.');
}

export class Mail {
  private t = 0;
  constructor(private g: Game) {
    // Ray's cubbyhole: the drawer cabinet behind the counter
    const found: THREE.Object3D[] = [];
    g.store?.group.traverse((o) => { if (o.userData.propId === 'drawer_cabinet') found.push(o); });
    // r8-qa: his last letter is Odile's to hand over (her scene at the wicket); the cubbyhole sat over the counter in the
    // line of sight to Gérard, and E on it skipped her scene and ticked "Odile, at the post wicket" in the prologue
    const odileHasIt = () => { const o = NPCS.get('odile'); return !!o && !o.hidden; };
    const inBox = () => waitingMail(g).filter((id) => !(id === 'ray' && odileHasIt()));
    if (found[0]) registerInteractable(found[0], {
      kind: 'container', reach: 3.2,
      label: () => { const n = inBox().length; return n ? `Ray's cubbyhole (${n} letter${n > 1 ? 's' : ''})` : 'Ray\'s cubbyhole'; },
      use: () => {
        const w = inBox();
        if (w.length) deliver(g, w[0]);
        else if (waitingMail(g).includes('ray')) think('Empty. Odile has his letter, the notary said. The post wicket.', 3);
        else think('Empty. A dead moth and the smell of stamps.', 2.5);
      },
    });
  }
  /** a letter Odile has handed over, opened when the scene is over */
  private handed: string | null = null;
  /** Odile hands it over (the first one is a scene: the letter, and line one on her show) */
  odile(n: Npc): Line[] | null {
    if (n.def.id !== 'odile') return null;
    const w = waitingMail(this.g);
    if (!w.length) return null;
    const id = w[0];
    this.handed = id;
    if (id === 'ray') return [
      '{two} Ah. The kid. Gérard said you had the eyebrows. He wasn\'t lying, for once.',
      '{close} He left this with me in April, with a copy of the will. "For the kid, after." ...I didn\'t read it.',
      '{beat} I read it.',
      '{sad} Thirty-one years he called my show. After Dark, Thursdays, nine o\'clock. "The Cookee," he called himself. As if I wouldn\'t know his voice.',
      '{close} Since April, Thursdays at nine, line one lights up. Nobody there. Just a stove ticking. And somebody breathing like they\'ve walked a long way.',
      {
        id: 'odile_line',
        options: [
          { text: 'It\'s a fault on the line.', reply: ['{smile} That\'s what Gérard says. Gérard also says the coffee is free.'] },
          { text: 'Do you answer it?', reply: ['{close} Every week. I say, "You\'re on the air." And I wait. ...Then I play a waltz.'] },
          { text: 'You loved him.', reply: ['{sad} ...Read your letter, mon chou.'] },
        ],
      },
    ];
    return [id.startsWith('post')
      ? '{close} Another of his. He gave me a bundle in March, each one marked "not before". I wasn\'t to look. I looked.'
      : 'Mail. For you, or for Ray, which up here is the same thing now.'];
  }
  update(dt: number): void {
    // the letter she handed over opens once the scene is over
    if (this.handed && !talk.closeup?.active && this.g.mode === 'walk' && !(this.g as unknown as { reading?: unknown }).reading) { const id = this.handed; this.handed = null; deliver(this.g, id); }
    this.t -= dt;
    if (this.t > 0) return;
    this.t = 1;
    const g = this.g, st = SPOTS.store;
    if (g.mode !== 'walk' || Math.hypot(g.player.pos.x - st.x, g.player.pos.z - st.z) > 26) return;
    // (his letter waits until Gérard has had his say: he sends you to the wicket himself)
    for (const id of waitingMail(g)) if (!(id === 'ray' && !g.flags.has('met_gerard')) && set(g, `mailseen:${id}`)) { think(id === 'ray' ? 'Odile has something of his. The post wicket.' : 'There\'s mail in Ray\'s cubbyhole.', 3); break; }
  }
}

// ---------------------------------------------------------------------------------------------- campfire tales
const TELLERS = ['hollis', 'marcel', 'esko', 'megan', 'doug', 'hunter'];
export class Campfire {
  private t = 0;
  telling: { tale: Tale; npc: Npc; wait: number; said: boolean } | null = null;
  constructor(private g: Game) {}

  private atFire(n: Npc | undefined): boolean {
    if (!n || n.hidden) return false;
    const cs = SPOTS.campsite, p = n.model.root.position;
    return Math.hypot(p.x - cs.x, p.z - cs.z) < 3.4;
  }

  /** the next tale and its teller (null if nobody's there to tell one) */
  pick(): { tale: Tale; npc: Npc } | null {
    const g = this.g;
    const present = TELLERS.map((id) => NPCS.get(id)).filter((n): n is Npc => this.atFire(n));
    if (!present.length) return null;
    const untold = TALES.filter((t) => !has(g, `tale:${t.id}`) && (!t.after || has(g, t.after)));
    if (!untold.length) return null;
    const teaches = (t: Tale) => !t.critter || !g.journal.knows(t.critter, t.rule!);
    const byTeller = (t: Tale) => t.tellers.map((id) => present.find((n) => n.def.id === id)).find(Boolean);
    // the camp's own story first, once it's earned; then rules you don't know, told by the right voice
    const order = [...untold.filter((t) => !t.critter), ...untold.filter((t) => t.critter && teaches(t)), ...untold.filter((t) => t.critter && !teaches(t))];
    for (const t of order) { const n = byTeller(t); if (n) return { tale: t, npc: n }; }
    const t = order.find((x) => x.critter);
    return t ? { tale: t, npc: present[0] } : null;
  }

  start(tale: Tale, npc: Npc): void {
    this.telling = { tale, npc, wait: 2.5, said: false };
    npc.hush();
    const cs = SPOTS.campsite;
    chatter.quietAt = new THREE.Vector3(cs.x, npc.model.root.position.y, cs.z);
    think(`${npc.name} leans in to the fire. "${tale.title}."`, 3.5);
  }

  update(dt: number): void {
    this.t -= dt;
    if (this.t > 0) return;
    this.t = 0.5;
    const g = this.g, cs = SPOTS.campsite, p = g.player.pos;
    const d = Math.hypot(p.x - cs.x, p.z - cs.z);
    const nightId = g.hour < 12 ? g.day - 1 : g.day;
    if (this.telling) {
      const { tale, npc } = this.telling;
      if (d > 18) { npc.hush(); this.telling = null; chatter.quietAt = null; return; }
      // a beat for the thought, then the tale; it's told when the last line has been said
      if (!this.telling.said) { this.telling.wait -= 0.5; if (this.telling.wait <= 0) { npc.say(tale.lines, 1.0); this.telling.said = true; } return; }
      if (!npc.busy) {
        // a beat after the last line
        if (!has(g, `tale:${tale.id}`)) {
          set(g, `tale:${tale.id}`);
          setNum(g, 'tale_night', nightId);
          if (tale.critter && tale.rule) g.journal.learn(tale.critter, tale.rule);
          noted(g, `Told at the fire: "${tale.title}".`);
        }
        this.telling = null;
        chatter.quietAt = null;
      }
      return;
    }
    const night = g.hour >= 19.3 || g.hour < 0.8;
    if (!night || d > 7 || num(g, 'tale_night') === nightId) return;
    const pk = this.pick();
    if (pk) this.start(pk.tale, pk.npc);
  }
}

// ---------------------------------------------------------------------------------------------- the book
const ORDER = ['ray1', 'ray2', 'tab', 'ray3', 'ray4', 'ledger', 'notice', 'ray5', 'ray6', 'esko', 'crew', 'trailcam', 'jojo'];
let storyPage: Block[] = [];
export function composeBook(g: Game): void {
  const pages: Block[][] = [];
  const td = todoBlocks(g);
  storyPage = [
    { t: 'h', text: 'Pépère\'s trail' },
    { t: 'small', text: td.title },
    { t: 'gap', h: 4 },
    ...td.lines.map((l): Block => ({ t: 'p', text: `${l.done ? '' : '— '}${l.text}`, struck: l.done, hand: 'patrick' })),
  ];
  const f = folks(g).slice(0, 7);
  storyPage.push({ t: 'line' }, { t: 'small', text: 'Folks' });
  if (f.length) for (const x of f) storyPage.push({ t: 'p', text: x.text, struck: x.done, hand: 'patrick' });
  else storyPage.push({ t: 'p', text: 'Nobody has asked me for anything yet. Give it a day.', hand: 'patrick' });
  pages.push(storyPage);
  if (has(g, 'mail:ray')) pages.push(LETTERS.ray.blocks, WILL);
  for (const id of ORDER) if (has(g, `page:${id}`)) pages.push(PAGES[id].blocks);
  for (const id of ['post1', 'post2', 'post3', 'post4']) if (has(g, `mail:${id}`)) pages.push(LETTERS[id].blocks);
  const told = TALES.filter((t) => has(g, `tale:${t.id}`));
  for (let i = 0; i < told.length; i += 4) {
    pages.push([
      { t: 'h', text: i ? 'Told at the fire (cont.)' : 'Told at the fire' },
      ...told.slice(i, i + 4).flatMap((t): Block[] => [{ t: 'p', text: t.title, hand: 'patrick' }, { t: 'small', text: t.gist }]),
    ]);
  }
  setBookPages(g, pages);
}

/** open the book at "Ray's trail" when something new went in (unless the Book has its own writing to do) */
export function bookOpensAtStory(g: Game): void {
  const j = g.journal as unknown as { toggle(): void; open: boolean; goto(i: number): void; pages?: { k: string; blocks?: Block[] }[]; pendingWrites?: unknown[] };
  const orig = j.toggle.bind(j);
  j.toggle = () => {
    orig();
    if (!j.open || !storyDirty || j.pendingWrites?.length) return;
    const i = j.pages?.findIndex((p) => p.k === 'blocks' && p.blocks === storyPage) ?? -1;
    if (i >= 0) j.goto(i);
    cleanStory();
  };
}
