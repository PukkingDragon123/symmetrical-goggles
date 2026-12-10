// Floating words. Everything said, thought or prompted in BUSHED is set in the UI serif (src/ui/type.ts) with soft
// shadows, clean and still like film subtitles (fades and slow drifts, nothing that bounces), and lives either in the
// world or in one quiet lane of the screen:
//   speech  - a caption above whoever said it (NPCs, creatures, the Book), following them, fading with distance;
//             off screen but in earshot it slides to the screen edge on the speaker's side with a small chevron
//   thought - one at a time, low in the middle of the view, italic; a queue with priorities (a story beat cuts in
//             front of a woodpile grumble), identical lines are dropped, and it waits while a dialogue subtitle is up
//   toast   - "noted" things (a page pasted in the book, a recipe card, money): small cards top right, three at most
//   pop     - small rising notes at a point ("+2 Kindling")
//   label   - the interaction prompt beside what you look at: a key cap and a verb ("E  Take the matches")
//   title   - the big centred words
// DOM projected from 3D every frame, drawn over the picture (never graded or grained). Speech captions push each
// other apart so nothing overlaps; the label steers clear of the thought lane. No per-frame allocation.
import * as THREE from 'three';
import { ensureUiType, uiPrefs, uiPx } from './type'; // r13-fonts: uiPx
import { titleCanvas, TITLE_BUSHED } from './typeset'; // r13-fonts
/** r13-fonts: a CSS length on whole device pixels */
const snapPx = (v: number): number => { const d = typeof devicePixelRatio === 'number' && devicePixelRatio > 0 ? devicePixelRatio : 1; return Math.round(v * d) / d; };

export type FloatKind = 'speech' | 'thought' | 'label' | 'pop' | 'title' | 'toast';

export interface FloatOpts {
  at?: THREE.Object3D | THREE.Vector3;
  /** speaker name (speech: shown above the line) */
  who?: string;
  dur?: number;
  kind?: FloatKind;
  color?: string;
  /** metres above the anchor (speech) */
  lift?: number;
  /** 0 ambient chatter, 1 normal (default), 2 story, 3 must be seen now */
  priority?: number;
  /** toast glyph: 'book' | 'card' | 'coin' | 'pin' | any single character */
  icon?: string;
}

interface Item {
  el: HTMLDivElement; kind: FloatKind; at: THREE.Object3D | THREE.Vector3 | null; t: number; dur: number; lift: number;
  w: number; h: number; x: number; y: number; vis: number; prio: number; text: string; who: string; out: boolean;
  lastT: string; lastO: string; edge: number; s: number;
}
interface Pending { kind: 'thought' | 'toast'; text: string; html: string; dur: number; prio: number; at: number; icon?: string; color?: string }

const CSS = `
.ft.dg { visibility: hidden !important; } /* r8b-story: said as a paper slip in the world instead */
.ft { position: fixed; left: 0; top: 0; pointer-events: none; text-align: center; color: var(--ui-ink); will-change: transform, opacity;
  font-family: var(--ui-display); font-kerning: none; -webkit-font-smoothing: none; text-rendering: optimizeSpeed; }
.ft::before { content: ''; position: absolute; inset: -.7em -1.3em; z-index: -1; border-radius: 50%;
  background: radial-gradient(closest-side, rgba(7,6,5,.6), rgba(7,6,5,.3) 60%, rgba(7,6,5,0)); }
.ui-contrast .ft::before { inset: -.3em -.6em; border-radius: 2px; background: var(--ui-plate); }
.ft.speech { font-size: max(15.5px, calc(17 * var(--ui-u))); font-weight: 600; line-height: 1.22; max-width: calc(340 * var(--ui-u)); text-shadow: var(--ui-shadow); transform-origin: 50% 100%; letter-spacing: .005em; }
.ft.speech .who { display: block; font-family: var(--ui-serif); font-size: max(8.5px, calc(9 * var(--ui-u))); font-weight: 500; letter-spacing: var(--ui-track); text-transform: uppercase;
  color: var(--ui-ink-2); margin-bottom: .5em; }
.ft.speech .chev { position: absolute; top: 50%; width: .42em; height: .42em; border-top: 1px solid var(--ui-ink-2); border-right: 1px solid var(--ui-ink-2); opacity: 0; transition: opacity .3s; }
.ft.speech.edge-l .chev { left: -1em; transform: translateY(-50%) rotate(-135deg); opacity: .9; }
.ft.speech.edge-r .chev { right: -1em; transform: translateY(-50%) rotate(45deg); opacity: .9; }
.ft.thought { left: 50%; top: auto; bottom: calc(14vh + 8px); font-style: italic; font-weight: 600; font-size: calc(19 * var(--ui-u));
  line-height: 1.28; max-width: min(70vw, calc(560 * var(--ui-u))); color: var(--ui-ink); text-shadow: var(--ui-shadow); letter-spacing: .01em;
  opacity: 0; transform: translate(-50%, 4px);
  transition: opacity 1.1s var(--ui-ease), transform 1.4s var(--ui-ease-out), filter 1.2s var(--ui-ease); }
.ft.thought.in { opacity: .95; transform: translate(-50%, 0); }
.ft.thought.out { opacity: 0; transform: translate(-50%, -4px); transition-duration: .7s, .8s, .7s; }
.ft.thought b, .ft.thought strong { font-style: normal; font-weight: 600; color: var(--ui-ink); }
.ft.thought.hi { color: #f6f0e4; }
.ft.toast { left: auto; right: max(calc(20 * var(--ui-u)), calc(env(safe-area-inset-right) + 16px)); top: max(calc(18 * var(--ui-u)), calc(env(safe-area-inset-top) + 14px)); text-align: left;
  display: flex; align-items: center; gap: .85em; font-family: var(--ui-serif); font-size: calc(12.5 * var(--ui-u)); line-height: 1.3; max-width: min(34vw, calc(300 * var(--ui-u)));
  padding: .55em 1.05em .6em .8em; border-radius: 0; background: linear-gradient(100deg, rgba(9,8,7,.84), rgba(9,8,7,.66) 70%, rgba(9,8,7,.52));
  border-top: 1px solid rgba(232,225,209,.08); border-bottom: 1px solid rgba(232,225,209,.08);
  text-shadow: var(--ui-shadow-soft); overflow: hidden;
  opacity: 0; transform: translate(6px, var(--ty, 0px)); transition: opacity 1s var(--ui-ease), transform 1.2s var(--ui-ease-out); }
.ft.toast::before { display: none; }
.ft.toast::after { content: ''; position: absolute; inset: 0; background: var(--ui-grain); opacity: .07; mix-blend-mode: screen; pointer-events: none; }
.ui-contrast .ft.toast { background: rgba(0,0,0,.88); }
.ft.toast.in { opacity: 1; transform: translate(0, var(--ty, 0px)); }
.ft.toast.out { opacity: 0; transform: translate(6px, var(--ty, 0px)); transition-duration: .7s, .8s, .7s; }
.ft.toast .ic { flex: none; align-self: stretch; width: 1px; background: var(--ui-accent); font-size: 0; color: transparent; }
.ft.toast .tx { font-style: italic; font-weight: 500; color: rgba(232,225,209,.82); }
.ft.toast .tx b, .ft.toast .tx strong { font-style: normal; font-weight: 600; color: var(--ui-ink); letter-spacing: .01em; }
.ft.pop { font-family: var(--ui-serif); font-size: calc(12 * var(--ui-u)); font-weight: 600; color: var(--ui-ink); text-shadow: var(--ui-shadow); letter-spacing: .08em; }
.ft.label { text-align: left; font-family: var(--ui-serif); font-weight: 500; font-size: max(12.5px, calc(13.5 * var(--ui-u))); line-height: 1.25; text-shadow: var(--ui-shadow); display: flex; flex-direction: column; gap: .35em; transition: opacity .25s; letter-spacing: .01em; }
.ft.label::before { inset: -.7em -1.2em -.7em -.9em; }
.ft.label .ln { display: flex; align-items: center; gap: .55em; white-space: nowrap; }
.ft.label .ln.alt { font-size: .82em; color: var(--ui-ink-2); }
.ft.title { left: 50%; top: 40%; transform: translate(-50%, -50%); font-size: calc(52 * var(--ui-u)); font-weight: 300; letter-spacing: .1em;
  color: #ece5d5; text-shadow: 0 0 30px rgba(0,0,0,.6), 0 1px 1px rgba(0,0,0,.5); white-space: nowrap; opacity: 0;
  transition: opacity 1.8s var(--ui-ease); }
.ft.title::before { inset: -40% -30%; }
.ft-mark { position: fixed; left: max(calc(44 * var(--ui-u)), 4vw); bottom: max(calc(48 * var(--ui-u)), 8vh); pointer-events: none; color: var(--ui-ink); text-shadow: var(--ui-shadow);
  opacity: 0; transition: opacity 3s steps(6, end); z-index: 22; font-family: var(--ui-serif); -webkit-font-smoothing: none; }
.ft-mark.in { opacity: 1; }
.ft-mark::before { content: ''; position: absolute; inset: -40% -30% -40% -20%; z-index: -1; background: radial-gradient(closest-side, rgba(6,5,4,.5), rgba(6,5,4,0)); }
.ft-mark .k { font-size: max(8.5px, calc(9.5 * var(--ui-u))); letter-spacing: .42em; text-transform: uppercase; color: var(--ui-ink-2); font-weight: 500; }
.ft-mark .n { font-family: var(--ui-display); font-weight: 300; font-size: calc(68 * var(--ui-u)); letter-spacing: .32em; line-height: 1; margin: .14em 0 0 -.04em; color: #ece5d5; }
.ft-mark .r { width: calc(46 * var(--ui-u)); height: 1px; background: var(--ui-accent); margin: calc(14 * var(--ui-u)) 0 calc(10 * var(--ui-u)); }
.ft-mark .s { font-family: var(--ui-display); font-style: italic; font-weight: 600; font-size: calc(15 * var(--ui-u)); color: var(--ui-ink-2); }
.ft-mark .h { margin-top: calc(22 * var(--ui-u)); font-size: max(8.5px, calc(9 * var(--ui-u))); letter-spacing: .34em; text-transform: uppercase; color: var(--ui-ink-3); }
.ui-contrast .ft-mark::before { background: var(--ui-plate); inset: -12px -16px; border-radius: 2px; }
.ft.title.in { opacity: 1; }
.ft.title .sub { display: block; margin-top: .7em; font-family: var(--ui-serif); font-size: max(9px, calc(10.5 * var(--ui-u))); font-style: normal; text-transform: uppercase; letter-spacing: .42em; color: var(--ui-ink-2); }
`;

const GLYPH: Record<string, string> = { book: '✎', card: '❦', coin: '$', pin: '◆', map: '➹', note: '✎' };
const ALLOWED = /&lt;(\/?)(b|i|em|strong)&gt;/g;
function escapeHtml(s: string): string { return s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]!); }
/** escape, then let a few inline tags back in (bold names in cooking lines, italics) */
const markup = (s: string): string => escapeHtml(s).replace(ALLOWED, '<$1$2>');
const plain = (s: string): string => s.replace(/<[^>]+>/g, '');
const readTime = (text: string): number => Math.min(9, Math.max(2.2, 1.5 + plain(text).split(/\s+/).length * 0.3));

const _v = new THREE.Vector3(), _p = new THREE.Vector3();
const nowS = () => performance.now() / 1000;

class FloatText {
  private root: HTMLElement | null = null;
  private cam: THREE.Camera | null = null;
  private items: Item[] = [];
  private labelEl: HTMLDivElement | null = null;
  private labelAt: THREE.Vector3 | null = null;
  private labelText = '';
  private labelShown = '';
  private labelH = 24;
  /** the porch menu is up (game.mode 'menu'): the title wordmark shows, prompts say Click */
  private menuOn = false;
  private markEl: HTMLDivElement | null = null;
  private labelX = 0; private labelY = 0; private labelA = 0; private labelLastT = '';
  // lanes
  private thought: Item | null = null;
  private queue: Pending[] = [];
  private toasts: Item[] = [];
  private recent = new Map<string, number>();
  private held: [string, FloatOpts | undefined][] = [];
  private allow: ((text: string, who?: string) => boolean) | null = null;
  private speechSorted: Item[] = [];
  private zones: [number, number, number, number][] = [];
  private zoneT = 0;
  /** named speakers: NPCs and creatures register themselves so their lines float above them */
  readonly speakers = new Map<string, THREE.Object3D>();
  /** called for every line said (after the markup is read): the talk module voices them from here */
  readonly onSay: ((text: string, o: FloatOpts & { who?: string; kind: FloatKind }) => void)[] = [];
  /** while any of these is true, thoughts wait their turn (a dialogue subtitle, a cinematic line) */
  readonly blockers: (() => boolean)[] = [];
  /** r8b-story: the diegetic UI (src/ui/diegetic): when a hook takes a thought, a toast or the prompt (returns true),
   *  it is shown in the world (a paper slip, a tag on the thing) and the DOM word stays, unseen (.dg), for timing and tests */
  diegetic: { thought?(text: string, dur: number, prio: number): boolean; toast?(text: string, icon: string, dur: number): boolean; label?(text: string, at: THREE.Vector3 | null): boolean; speech?(text: string, who: string, at: THREE.Object3D | THREE.Vector3 | null, dur: number, lift: number): boolean } | null = null;
  private labelDg = false;
  enabled = true;

  mount(root: HTMLElement, cam: THREE.Camera | null): void {
    ensureUiType();
    this.root = root; this.cam = cam;
    const st = document.createElement('style'); st.id = 'ft-css'; st.textContent = CSS; document.head.appendChild(st);
    this.labelEl = this.mk('label');
    this.labelEl.style.opacity = '0';
  }

  setCamera(cam: THREE.Camera): void { this.cam = cam; }

  /** the title on the porch menu: lower left, inked in slowly over the night, gone when the menu is */
  menuMark(on: boolean): void {
    if (!this.root) return;
    if (!this.markEl && on) {
      const el = document.createElement('div');
      el.className = 'ft-mark';
      el.innerHTML = '<div class="k">Kettle Lake · Northern Ontario</div><div class="n" role="img" aria-label="BUSHED"></div><div class="r"></div>'
        + '<div class="s">a game about wood, cold, and the things in the bush</div><div class="h">Look to the stump · click a paper</div>';
      // r13-fonts: the wordmark in Jersey 25 (OFL) with a keyline and a stepped block side, composed at its native pixel
      // grid and shown at a whole number of screen pixels per font pixel (one step over the UI's uiPx: a wordmark),
      // pixelated
      const T = titleCanvas('BUSHED', { ...TITLE_BUSHED, cap: 25 });
      const logo = T.c;
      logo.className = 'ui-pixelated';
      logo.style.cssText = 'display:block;margin:6px 0 2px;image-rendering:pixelated';
      const fit = () => { const dpr = devicePixelRatio || 1, k = uiPx() + 1; logo.style.width = `${(logo.width * k) / dpr}px`; logo.style.height = `${(logo.height * k) / dpr}px`; };
      fit(); addEventListener('resize', fit); uiPrefs.onChange(fit);
      el.querySelector('.n')?.appendChild(logo);
      this.root.appendChild(el);
      this.markEl = el;
    }
    const el = this.markEl;
    if (!el) return;
    if (on) { void el.offsetWidth; setTimeout(() => el.classList.add('in'), 900); } else el.classList.remove('in');
  }

  private mk(kind: FloatKind): HTMLDivElement {
    const el = document.createElement('div');
    el.className = `ft ${kind}`;
    this.root?.appendChild(el);
    return el;
  }

  /**
   * Float a line. Text may carry `<b>Name:</b> ...` (speech) or `<i>...</i>` (a thought) from older callers.
   * Speech goes above the speaker, thoughts wait their turn in the lane (by priority), toasts stack top right.
   */
  say(text: string, o: FloatOpts = {}): void {
    if (!this.root || !text) return;
    if (this.allow && !this.allow(text, o.who)) {
      if (!this.held.some(([t]) => t === text)) this.held.push([text, o]);
      if (this.held.length > 3) this.held.shift();
      return;
    }
    let kind: FloatKind = o.kind ?? 'thought';
    let who = o.who;
    const m = /^<b>([^<]+):<\/b>\s*(.*)$/s.exec(text);
    if (m) { who = who ?? m[1]; text = m[2]; kind = o.kind ?? 'speech'; }
    text = text.replace(/^<i>([\s\S]*)<\/i>$/, '$1').trim();
    if (!text) return;
    for (const f of this.onSay) { try { f(text, { ...o, who, kind }); } catch (e) { console.warn('[float] onSay', e); } }
    if (kind === 'title') { this.title(text, '', o.dur ?? 4); return; }
    if (kind === 'pop') { if (o.at) this.pop(text, o.at instanceof THREE.Vector3 ? o.at : o.at.getWorldPosition(new THREE.Vector3()), o.color); return; }
    const at = o.at ?? (who ? this.speakers.get(who) ?? null : null);
    if (kind === 'speech' && !at) {
      // nobody to float it over: said off screen, in the lane with the name
      kind = 'thought';
      text = who ? `<b>${who}:</b> ${text}` : text;
    }
    const prio = o.priority ?? (kind === 'speech' ? 1 : 1);
    if (kind === 'thought' || kind === 'toast') {
      const key = plain(text);
      const last = this.recent.get(key) ?? -1e9;
      if (nowS() - last < (kind === 'toast' ? 4 : 10)) return;
      if (this.thought?.text === key || this.queue.some((q) => q.text === key)) return;
      this.recent.set(key, nowS());
      if (this.recent.size > 80) { const cut = nowS() - 30; for (const [k, t] of this.recent) if (t < cut) this.recent.delete(k); }
      const dur = Math.max(o.dur ?? 0, readTime(text));
      this.queue.push({ kind, text: key, html: markup(text), dur, prio, at: nowS(), icon: o.icon, color: o.color });
      // a story beat cuts in: the thought on screen (if it has had a moment) bows out
      if (kind === 'thought' && this.thought && !this.thought.out && prio > this.thought.prio && this.thought.t > 1.1) this.retire(this.thought);
      // too much at once: the least important, oldest goes
      if (this.queue.length > 5) {
        let worst = 0;
        for (let i = 1; i < this.queue.length; i++) if (this.queue[i].prio < this.queue[worst].prio) worst = i;
        this.queue.splice(worst, 1);
      }
      return;
    }
    // speech: one line per speaker at a time, a new line replaces the old
    for (const it of this.items) if (it.kind === 'speech' && it.at === at && !it.out) it.t = Math.max(it.t, it.dur - 0.3);
    const el = this.mk('speech');
    const showWho = who && (uiPrefs.captions || !at);
    el.innerHTML = `<span class="chev"></span>${showWho ? `<span class="who">${escapeHtml(who!)}</span>` : ''}${markup(text)}`;
    if (o.color) el.style.color = o.color;
    el.style.opacity = '0';
    // r8b-story: said on a torn note of paper by the speaker in the world (the DOM line stays, hidden, for its timing)
    if (this.diegetic?.speech?.(plain(text), showWho ? who! : '', at, o.dur ?? readTime(text), o.lift ?? 0.42)) el.classList.add('dg');
    this.items.push(this.item(el, 'speech', at, o.dur ?? readTime(text), o.lift ?? 0.42, prio, plain(text), who ?? ''));
  }

  /** a note for the record (top right): a page in the book, a recipe card, money */
  toast(text: string, icon = 'book', dur = 4): void { this.say(text, { kind: 'toast', icon, dur, priority: 2 }); }

  private item(el: HTMLDivElement, kind: FloatKind, at: Item['at'], dur: number, lift: number, prio: number, text: string, who: string): Item {
    // one layout read, at birth
    const w = el.offsetWidth, h = el.offsetHeight;
    return { el, kind, at, t: 0, dur, lift, w, h, x: -9999, y: -9999, vis: 0, prio, text, who, out: false, lastT: '', lastO: '', edge: 0, s: 1 };
  }

  clearTitles(): void { for (const it of this.items) if (it.kind === 'title') it.t = Math.max(it.t, it.dur - 0.8); }

  pop(text: string, at: THREE.Vector3, color?: string): void {
    if (!this.root) return;
    const el = this.mk('pop');
    el.textContent = text;
    if (color) el.style.color = color;
    el.style.opacity = '0';
    this.items.push(this.item(el, 'pop', at.clone(), 1.7, 0.1, 0, text, ''));
  }

  title(text: string, sub = '', dur = 4): void {
    if (!this.root) return;
    const el = this.mk('title');
    el.innerHTML = escapeHtml(text) + (sub ? `<span class="sub">${escapeHtml(sub)}</span>` : '');
    const it = this.item(el, 'title', null, dur, 0, 3, text, '');
    this.items.push(it);
    requestAnimationFrame(() => el.classList.add('in'));
  }

  /** the interaction label, every frame: text next to a world point (null hides it) */
  label(text: string, at: THREE.Vector3 | null): void {
    this.labelText = text; this.labelAt = at ? (this.labelAt ?? new THREE.Vector3()).copy(at) : null;
    this.labelDg = !this.menuOn && !!this.diegetic?.label?.(this.enabled ? text : '', this.labelAt); // r8b-story: a tag on the thing
  }

  /** anything said or thought on screen, or waiting to be */
  get speaking(): boolean { return !!this.thought || this.queue.some((q) => q.kind === 'thought') || this.items.some((i) => i.kind === 'speech' && !i.out); }

  /** everything but what `allow` lets through waits (a finale owns the screen); the last few are let out later */
  hold(allow: (text: string, who?: string) => boolean): void { this.allow = allow; }
  release(): void {
    if (!this.allow) return;
    this.allow = null;
    const held = this.held;
    this.held = [];
    held.forEach(([t, o], i) => setTimeout(() => this.say(t, o), 1200 + i * 3800));
  }
  get holding(): boolean { return !!this.allow; }

  /** forget everything on screen (a hard cut, a load) */
  clear(): void {
    for (const it of this.items) it.el.remove();
    this.items.length = 0;
    for (const t of this.toasts) t.el.remove();
    this.toasts.length = 0;
    this.thought?.el.remove(); this.thought = null;
    this.queue.length = 0;
  }

  private retire(it: Item): void {
    if (it.out) return;
    it.out = true;
    it.el.classList.remove('in');
    it.el.classList.add('out');
    const el = it.el;
    setTimeout(() => el.remove(), 700);
  }

  private project(p: THREE.Vector3): { x: number; y: number; ok: boolean; d: number; behind: boolean } {
    const cam = this.cam as THREE.PerspectiveCamera;
    const d = p.distanceTo(cam.position);
    _p.copy(p).project(cam);
    const behind = _p.z > 1;
    return { x: (_p.x * 0.5 + 0.5) * innerWidth, y: (-_p.y * 0.5 + 0.5) * innerHeight, ok: !behind && _p.z > -1, d, behind };
  }

  private lanes(dt: number): void {
    // the thought lane
    const th = this.thought;
    if (th) {
      th.t += dt;
      if (!th.out && th.t >= th.dur) this.retire(th);
      if (th.out && th.t >= th.dur + 0.7) this.thought = null;
      else if (th.out && th.t < th.dur) th.t = th.dur; // cut short: start the fade clock
    }
    if (!this.thought && this.queue.length) {
      const blocked = this.blockers.some((b) => { try { return b(); } catch { return false; } }) || !!document.querySelector('.cine__sub.is-on');
      let best = -1;
      for (let i = 0; i < this.queue.length; i++) {
        const q = this.queue[i];
        if (q.kind !== 'thought' || (blocked && q.prio < 3)) continue;
        if (best < 0 || q.prio > this.queue[best].prio) best = i;
      }
      if (best >= 0) {
        const q = this.queue.splice(best, 1)[0];
        // something waited too long to still be worth saying (an old woodpile grumble)
        if (q.prio < 2 && nowS() - q.at > 25) return;
        const el = this.mk('thought');
        el.innerHTML = q.html;
        if (this.diegetic?.thought?.(q.text, q.dur, q.prio)) el.classList.add('dg'); // r8b-story
        if (q.prio >= 2) el.classList.add('hi');
        if (q.color) el.style.color = q.color;
        const it = this.item(el, 'thought', null, q.dur, 0, q.prio, q.text, '');
        this.thought = it;
        requestAnimationFrame(() => el.classList.add('in'));
      }
    }
    // toasts: newest on top, three at most, the rest wait
    for (let i = this.toasts.length - 1; i >= 0; i--) {
      const it = this.toasts[i];
      it.t += dt;
      if (!it.out && it.t >= it.dur) this.retire(it);
      if (it.out && it.t >= it.dur + 0.7) this.toasts.splice(i, 1);
    }
    const live = this.toasts.filter((t) => !t.out).length;
    if (live < 3) {
      const i = this.queue.findIndex((q) => q.kind === 'toast');
      if (i >= 0) {
        const q = this.queue.splice(i, 1)[0];
        const el = this.mk('toast');
        el.innerHTML = `<span class="ic">${escapeHtml(GLYPH[q.icon ?? 'book'] ?? (q.icon ?? '✎').slice(0, 2))}</span><span class="tx">${q.html}</span>`;
        if (this.diegetic?.toast?.(q.text, q.icon ?? 'book', q.dur)) el.classList.add('dg'); // r8b-story
        const it = this.item(el, 'toast', null, q.dur, 0, q.prio, q.text, '');
        this.toasts.unshift(it);
        requestAnimationFrame(() => el.classList.add('in'));
      }
    }
    let y = 0;
    for (const it of this.toasts) {
      const ty = `${y}px`;
      if (it.lastT !== ty) { it.lastT = ty; it.el.style.setProperty('--ty', ty); }
      if (!it.out) y += it.h + 8;
    }
  }

  update(dt: number): void {
    if (!this.cam || !this.root) return;
    this.cam.updateMatrixWorld();
    const W = innerWidth, H = innerHeight;
    this.lanes(dt);
    const menu = (globalThis as { __game?: { mode?: string } }).__game?.mode === 'menu';
    if (menu !== this.menuOn) { this.menuOn = menu; this.menuMark(menu); }
    const speech = this.speechSorted;
    speech.length = 0;
    for (let i = this.items.length - 1; i >= 0; i--) {
      const it = this.items[i];
      it.t += dt;
      if (it.t >= it.dur || !this.enabled) { it.el.remove(); this.items.splice(i, 1); continue; }
      if (it.kind === 'title') {
        if (!it.out && it.t > it.dur - 1.4) { it.out = true; it.el.classList.remove('in'); }
        continue;
      }
      const fadeIn = Math.min(1, it.t / 0.3), fadeOut = Math.min(1, (it.dur - it.t) / 0.6);
      let a = fadeIn * fadeOut;
      if (!it.at) continue;
      const p = it.at instanceof THREE.Object3D ? it.at.getWorldPosition(_v) : _v.copy(it.at);
      const box = it.at instanceof THREE.Object3D ? headHeight(it.at) : 0;
      p.y += box + it.lift + (it.kind === 'pop' ? it.t * 0.45 : it.t * 0.03);
      const pr = this.project(p);
      let x = pr.x, y = pr.y, edge = 0;
      if (it.kind === 'speech') {
        // further away, quieter; out of earshot, gone
        a *= 1 - THREE.MathUtils.smoothstep(pr.d, 14, 24);
        const off = !pr.ok || x < it.w * 0.5 + 12 || x > W - it.w * 0.5 - 12 || y < it.h + 12 || y > H - 40;
        if (off) {
          // in earshot behind you or to the side: the line slides to that edge
          if (pr.d > 16) a = 0;
          const right = pr.behind ? x < W / 2 : x > W / 2;
          edge = right ? 1 : -1;
          x = right ? W - it.w * 0.5 - 34 : it.w * 0.5 + 34;
          y = THREE.MathUtils.clamp(pr.behind ? H * 0.42 : y, it.h + 40, H * 0.62);
        }
        const s = THREE.MathUtils.clamp(7 / Math.max(pr.d, 1), 0.9, 1); // r8: never below ~14 px
        it.x = x; it.y = y; it.vis = a; it.edge = edge; it.s = s;
        if (a > 0.01) speech.push(it); else this.write(it, -9999, -9999, 0, 1);
        continue;
      }
      if (!pr.ok) a = 0;
      this.write(it, x, y, a, 1);
    }
    // speech captions: nothing overlaps (push the higher one up), and none sits on the objective or the toasts
    if (speech.length) {
      if (--this.zoneT <= 0) {
        this.zoneT = 20;
        this.zones.length = 0;
        for (const el of document.querySelectorAll<HTMLElement>('.bobj.is-on, .ft.toast.in, .ft.thought.in')) { const r = el.getBoundingClientRect(); if (r.width) this.zones.push([r.left - 16, r.top - 10, r.right + 16, r.bottom + 12]); }
        if (this.labelA > 0.3 && this.labelEl) { const r = this.labelEl.getBoundingClientRect(); if (r.width) this.zones.push([r.left - 12, r.top - 8, r.right + 12, r.bottom + 8]); }
      }
      // 1. from the bottom up: a caption that would sit on the one below goes above it
      speech.sort((a, b) => b.y - a.y);
      for (let i = 0; i < speech.length; i++) {
        const a = speech[i];
        for (let j = 0; j < i; j++) {
          const b = speech[j];
          if (Math.abs(a.x - b.x) < (a.w + b.w) * 0.5 + 10 && a.y > b.y - b.h - 8) a.y = b.y - b.h - 8;
        }
      }
      // 2. from the top down: off the objective and the toasts, and still clear of the ones already placed
      speech.sort((a, b) => a.y - b.y);
      for (let i = 0; i < speech.length; i++) {
        const a = speech[i];
        // over a zone: just above it or just below it, whichever is nearer and still on screen
        for (let k = 0; k < 3; k++) {
          const z = this.zones.find(([l, t, r, b]) => a.x + a.w * 0.5 > l && a.x - a.w * 0.5 < r && a.y > t && a.y - a.h < b);
          if (!z) break;
          const up = z[1] - 4, down = z[3] + a.h + 4;
          a.y = up - a.h > 8 ? up : down;
        }
        for (let j = 0; j < i; j++) {
          const b = speech[j];
          if (Math.abs(a.x - b.x) < (a.w + b.w) * 0.5 + 10 && a.y - a.h < b.y + 8 && a.y > b.y - b.h) a.y = b.y + 8 + a.h;
        }
        // nowhere clear (a crowd, the prompt, a thought): it steps back rather than sit on top of something
        const hit = this.zones.some(([l, t, r, b]) => a.x + a.w * 0.5 > l && a.x - a.w * 0.5 < r && a.y > t && a.y - a.h < b)
          || speech.some((b, j) => j < i && Math.abs(a.x - b.x) < (a.w + b.w) * 0.5 && a.y > b.y - b.h && a.y - a.h < b.y);
        if (hit) a.vis *= 0.22;
      }
      for (const it of speech) {
        const cls = it.edge > 0 ? 'edge-r' : it.edge < 0 ? 'edge-l' : '';
        if (!it.el.classList.contains(cls || '_')) { it.el.classList.remove('edge-l', 'edge-r'); if (cls) it.el.classList.add(cls); }
        this.write(it, it.x, it.y, it.vis, it.s);
      }
    }
    this.updateLabel(dt, W, H);
  }

  private write(it: Item, x: number, y: number, a: number, s: number): void {
    const o = a.toFixed(2);
    if (o !== it.lastO) { it.lastO = o; it.el.style.opacity = o; }
    if (a <= 0.005) return;
    // r13-fonts: on whole device pixels and never scaled (pixel type blurs off its grid)
    void s;
    const t = `translate(${snapPx(x - it.w / 2)}px, ${snapPx(y - it.h)}px)`;
    if (t !== it.lastT) { it.lastT = t; it.el.style.transform = t; }
  }

  private updateLabel(dt: number, W: number, H: number): void {
    const L = this.labelEl;
    if (!L) return;
    const want = this.labelText && this.labelAt && this.enabled && !this.labelDg ? 1 : 0; // r8b-story
    let tx = this.labelX, ty = this.labelY;
    if (want) {
      const pr = this.project(this.labelAt!);
      if (pr.ok) {
        // just right of the point, never on the crosshair, never down in the thought lane
        tx = Math.max(pr.x, W / 2 + 26);
        // and above the thought lane when a thought is up
        const th = this.thought && !this.thought.out ? this.thought : null;
        const floor = th ? Math.min(H / 2 + 54, H - (0.14 * H + 8) - th.h - this.labelH * 0.5 - 14) : H / 2 + 54;
        ty = THREE.MathUtils.clamp(pr.y, Math.min(H / 2 - 44, floor), floor);
      }
      if (this.labelShown !== this.labelText) {
        const snap = this.labelA < 0.05;
        this.labelShown = this.labelText;
        L.innerHTML = labelHtml(this.labelText, this.menuOn ? 'Click' : 'E');
        this.labelH = L.offsetHeight;
        if (snap) { this.labelX = tx; this.labelY = ty; }
      }
    }
    this.labelA += ((want ? 1 : 0) - this.labelA) * Math.min(1, dt * 14);
    const k = Math.min(1, dt * 16);
    this.labelX += (tx - this.labelX) * k; this.labelY += (ty - this.labelY) * k;
    const o = this.labelA < 0.02 ? '0' : this.labelA.toFixed(2);
    if (L.style.opacity !== o) L.style.opacity = o;
    if (this.labelA < 0.02) return;
    const t = `translate(${snapPx(this.labelX)}px, ${snapPx(this.labelY - this.labelH / 2)}px)`; // r13-fonts: whole pixels, no scale
    if (t !== this.labelLastT) { this.labelLastT = t; L.style.transform = t; }
  }
}

/** "Give Odile the fish · RMB talk" -> [E] Give Odile the fish / [RMB] Talk */
function labelHtml(text: string, def = 'E'): string {
  const [main, alt] = text.split(/\s+·\s+/);
  const keyed = (s: string, def: string): string => {
    const m = /^(LMB|RMB|E|F|Q|R|Tab|Space|Hold E|Click)\s+(.*)$/i.exec(s);
    const key = m ? m[1].toUpperCase().replace('HOLD E', 'Hold E') : def;
    const rest = m ? m[2] : s;
    return `<span class="ui-key">${escapeHtml(key)}</span><span>${escapeHtml(rest.charAt(0).toUpperCase() + rest.slice(1))}</span>`;
  };
  return `<div class="ln">${keyed(main, def)}</div>${alt ? `<div class="ln alt">${keyed(alt, 'RMB')}</div>` : ''}`;
}

/** height of a speaker's head above its origin (cached per object) */
function headHeight(o: THREE.Object3D): number {
  const c = o.userData.__headH as number | undefined;
  if (c !== undefined) return c;
  const b = new THREE.Box3().setFromObject(o);
  const h = isFinite(b.max.y) ? b.max.y - o.getWorldPosition(new THREE.Vector3()).y : 1.8;
  o.userData.__headH = Math.min(4, Math.max(0.3, h));
  return o.userData.__headH;
}

export const floatText = new FloatText();
