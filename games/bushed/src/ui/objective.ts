// The current objective, top-left: one short line in the display serif beside a hairline of dried-blood red, a
// spaced-capitals kicker above it (the chapter), and a hint under it (how far, which way, with a compass needle). It
// bleeds in when the task changes and is struck through when done. A small hairline pin marks the target in the world (an arrow on the screen
// edge when it's off to the side or behind you); the pin can be turned off (src/ui/type.ts uiPrefs.marker).
// Ported from the author's own game หลอนยันปลายทาง (effective-octo-train/src/ui/Objective.js), restyled for BUSHED.
//
//   objectiveUI.set({ id, text, kicker?, steps? }) · .tick(stepId) · .done() · .clear() · .hint(text) · .marker(m | null)
import { ensureUiType, uiPrefs } from './type';

const STYLE = `
.bobj { position: fixed; top: max(calc(20 * var(--ui-u)), calc(env(safe-area-inset-top) + 16px)); left: max(calc(24 * var(--ui-u)), calc(env(safe-area-inset-left) + 18px));
  max-width: min(40vw, calc(330 * var(--ui-u))); z-index: 24; pointer-events: none; display: flex; align-items: stretch; gap: calc(11 * var(--ui-u));
  font-family: var(--ui-serif); font-kerning: none; -webkit-font-smoothing: none; /* r13-fonts */
  color: var(--ui-ink); opacity: 0; transform: translateX(-4px); /* r13-fonts: no blur */
  transition: opacity 1s var(--ui-ease), transform 1.2s var(--ui-ease-out), filter 1.1s var(--ui-ease); text-shadow: var(--ui-shadow); }
.bobj::before { content: ''; position: absolute; left: -60px; top: -30px; right: -120px; bottom: -34px; z-index: -1;
  background: linear-gradient(90deg, rgba(7,6,5,.66) 0%, rgba(7,6,5,.56) 55%, rgba(7,6,5,.22) 82%, rgba(7,6,5,0) 100%);
  -webkit-mask: linear-gradient(180deg, transparent 0, #000 17%, #000 78%, transparent 100%); mask: linear-gradient(180deg, transparent 0, #000 17%, #000 78%, transparent 100%); }
.ui-contrast .bobj::before { left: -12px; top: -10px; right: -16px; bottom: -10px; border-radius: 2px; background: var(--ui-plate); }
.bobj.is-on { opacity: 1; transform: none; filter: none; }
.bobj.is-hidden { opacity: 0 !important; transition-duration: .25s; }
.bobj__mark { flex: none; position: relative; width: 1px; margin: .2em 0 .15em; background: linear-gradient(var(--ui-accent), rgba(154,51,38,.12)); transform-origin: top; }
.bobj.is-new .bobj__mark { animation: bobj-rib 1.6s var(--ui-ease-out); }
@keyframes bobj-rib { from { transform: scaleY(0); } to { transform: scaleY(1); } }
.bobj.is-done .bobj__mark { background: var(--ui-accent); }
.bobj__text { display: flex; flex-direction: column; min-width: 0; }
.bobj__k { display: flex; align-items: center; gap: .9em; font-size: max(8.5px, calc(9.5 * var(--ui-u))); font-weight: 500; letter-spacing: var(--ui-track); text-transform: uppercase;
  color: rgba(232,225,209,.78); margin-bottom: .75em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.bobj__k::after { content: ''; flex: 1 1 auto; min-width: 14px; max-width: 54px; height: 1px; background: linear-gradient(90deg, var(--ui-hair), rgba(232,225,209,0)); }
.bobj__k:empty { display: none; }
.bobj__t { font-family: var(--ui-display); font-size: calc(18.5 * var(--ui-u)); line-height: 1.18; font-weight: 600; letter-spacing: .005em;
  background: linear-gradient(var(--ui-accent), var(--ui-accent)) no-repeat 0 58% / 0% 1px; transition: background-size .9s var(--ui-ease), color .8s; }
.bobj.is-new .bobj__t { animation: ui-bleed 1.3s var(--ui-ease) both; }
.bobj.is-done .bobj__t { background-size: 100% 1px; color: var(--ui-ink-2); }
.bobj__h { margin-top: .55em; font-size: calc(11.5 * var(--ui-u)); font-weight: 500; color: rgba(232,225,209,.8); display: flex; align-items: center; gap: .6em; min-height: 1.3em; transition: opacity .5s; }
.bobj__h.is-empty { opacity: 0; }
.bobj__ht { font-style: italic; }
.bobj__ht b { font-style: normal; font-weight: 500; color: var(--ui-ink); font-variant-numeric: tabular-nums lining-nums; letter-spacing: .04em; margin-right: .3em; }
.bobj__arrow { position: relative; flex: none; width: 1.3em; height: 1.3em; border-radius: 50%; border: 1px solid var(--ui-hair); }
.bobj__arrow::after { content: ''; position: absolute; left: 50%; top: 50%; width: 0; height: 0; margin: -.4em 0 0 -.2em; border-left: .2em solid transparent; border-right: .2em solid transparent;
  border-bottom: .58em solid var(--ui-accent-ink); transform-origin: 50% 68%; transform: rotate(var(--a, 0rad)); transition: transform .3s var(--ui-ease); }
.bobj__list { list-style: none; margin: .7em 0 0; padding: 0; display: flex; flex-direction: column; gap: .28em; }
.bobj__list:empty { display: none; }
.bobj__s { display: flex; align-items: baseline; gap: .65em; font-size: calc(12.5 * var(--ui-u)); font-weight: 500; color: rgba(232,225,209,.8); transition: opacity .6s, color .6s; }
.bobj__box { flex: none; position: relative; top: -.08em; width: .5em; height: .5em; border-radius: 50%; border: 1px solid var(--ui-ink-3); transition: background .5s, border-color .5s; }
.bobj__s.is-next { color: var(--ui-ink); } .bobj__s.is-next .bobj__box { border-color: var(--ui-ink); }
.bobj__s.is-done { opacity: .62; } .bobj__s.is-done .bobj__st { text-decoration: line-through; text-decoration-color: var(--ui-ink-2); text-decoration-thickness: 1px; }
.bobj__s.is-done .bobj__box { border-color: var(--ui-ink-2); background: var(--ui-ink-2); transform: scale(.7); }
.bobjm { position: fixed; z-index: 23; pointer-events: none; left: 0; top: 0; opacity: 0; transition: opacity .6s var(--ui-ease);
  font-family: var(--ui-serif); color: var(--ui-ink); text-shadow: var(--ui-shadow); font-size: max(9px, calc(10.5 * var(--ui-u))); font-weight: 500;
  letter-spacing: .14em; font-variant-numeric: tabular-nums lining-nums; display: flex; flex-direction: column; align-items: center; gap: calc(5 * var(--ui-u)); }
.bobjm.is-on { opacity: .8; }
.bobjm__pin { position: relative; width: calc(10 * var(--ui-u)); height: calc(10 * var(--ui-u)); border-radius: 50%; border: 1px solid var(--ui-ink-2); box-shadow: 0 0 0 1px rgba(0,0,0,.2), 0 0 8px rgba(0,0,0,.4); }
.bobjm__pin::after { content: ''; position: absolute; left: 50%; top: 50%; width: 3px; height: 3px; margin: -1.5px; border-radius: 50%; background: var(--ui-accent-ink); }
.bobjm__pin::before { content: ''; position: absolute; left: 50%; top: 100%; width: 1px; height: calc(9 * var(--ui-u)); margin-left: -.5px; background: linear-gradient(var(--ui-ink-3), rgba(232,225,209,0)); }
.bobjm.is-off .bobjm__pin { width: 0; height: 0; border: none; box-shadow: none; border-radius: 0; border-left: 5px solid transparent; border-right: 5px solid transparent; border-bottom: 9px solid var(--ui-ink-2);
  transform: rotate(var(--a, 0rad)); filter: drop-shadow(0 1px 2px rgba(0,0,0,.6)); }
.bobjm.is-off .bobjm__pin::after, .bobjm.is-off .bobjm__pin::before { display: none; }
.bobjm.is-off .bobjm__d { display: none; }
@media (max-width: 640px) { .bobj { max-width: calc(100vw - 110px); } }
`;

export interface ObjectiveStep { id: string; text: string; done?: boolean }
export interface ObjectiveView { id: string; text: string; kicker?: string; steps?: ObjectiveStep[] }
export interface MarkerView { x: number; y: number; dist: number; off: boolean; angle: number }

const esc = (s: string): string => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]!));

class ObjectiveUI {
  private el: HTMLDivElement | null = null;
  private mk!: HTMLDivElement;
  private kEl!: HTMLElement;
  private tEl!: HTMLElement;
  private hEl!: HTMLElement;
  private hTxt!: HTMLElement;
  private arrow!: HTMLElement;
  private list!: HTMLElement;
  private mkD!: HTMLElement;
  private key = '';
  private timer = 0;
  private newT = 0;
  private hintKey = '';
  private mkOn = false;
  private hidden = false;
  /** the id of what's showing (null when nothing) */
  current: string | null = null;
  // r8b-story: what the notebook and the slips read (the objective in full, the hint, what is done)
  /** the objective as last set (steps with their done state) */
  view: ObjectiveView | null = null;
  /** the hint line as last set */
  hintText: string | null = null;
  /** finished objectives, oldest first */
  readonly history: string[] = [];
  /** a new objective (isNew) or a step ticked: the 3D slip shows it */
  readonly onShow: ((o: ObjectiveView, what: 'new' | 'tick' | 'done', step?: string) => void)[] = [];
  /** the notebook's Notes page */
  notes(): { kicker?: string; text: string; steps: { text: string; done?: boolean }[]; hint?: string } | null {
    const o = this.view;
    return o ? { kicker: o.kicker, text: o.text, steps: (o.steps ?? []).map((s) => ({ text: s.text, done: !!s.done })), hint: this.hintText ?? undefined } : null;
  }
  private emit(o: ObjectiveView, what: 'new' | 'tick' | 'done', step?: string): void { for (const f of this.onShow) { try { f(o, what, step); } catch { /* a listener */ } } }

  private ensure(): boolean {
    if (this.el) return true;
    if (typeof document === 'undefined') return false;
    ensureUiType();
    const st = document.createElement('style'); st.id = 'bobj-css'; st.textContent = STYLE; document.head.appendChild(st);
    const root = document.getElementById('ui') ?? document.body;
    const el = document.createElement('div');
    el.className = 'bobj';
    el.setAttribute('role', 'status'); el.setAttribute('aria-live', 'polite');
    el.innerHTML = '<span class="bobj__mark"></span><span class="bobj__text"><span class="bobj__k"></span><span class="bobj__t"></span>'
      + '<span class="bobj__h"><span class="bobj__arrow"></span><span class="bobj__ht"></span></span><ul class="bobj__list"></ul></span>';
    root.appendChild(el);
    this.el = el;
    this.kEl = el.querySelector('.bobj__k')!; this.tEl = el.querySelector('.bobj__t')!; this.hEl = el.querySelector('.bobj__h')!;
    this.hTxt = el.querySelector('.bobj__ht')!; this.arrow = el.querySelector('.bobj__arrow')!; this.list = el.querySelector('.bobj__list')!;
    const m = document.createElement('div');
    m.className = 'bobjm';
    m.innerHTML = '<span class="bobjm__pin"></span><span class="bobjm__d"></span>';
    root.appendChild(m);
    this.mk = m; this.mkD = m.querySelector('.bobjm__d')!;
    return true;
  }

  /** show an objective (cross-fades from the one before; the same one again only refreshes its checklist) */
  set(o: ObjectiveView | null): void {
    if (!o) { this.clear(); return; }
    if (!this.ensure()) return;
    const el = this.el!;
    const key = `${o.id}|${o.text}|${o.kicker ?? ''}|${(o.steps ?? []).map((s) => s.id + ':' + s.text).join(',')}`;
    if (key === this.key && !el.classList.contains('is-done')) {
      for (const s of o.steps ?? []) if (s.done) this.tick(s.id);
      return;
    }
    this.key = key;
    this.current = o.id;
    this.view = { ...o, steps: (o.steps ?? []).map((s) => ({ ...s })) }; // r8b-story
    this.emit(this.view, 'new');
    clearTimeout(this.timer);
    const show = () => {
      el.classList.remove('is-done');
      this.kEl.textContent = o.kicker ?? '';
      this.tEl.textContent = o.text;
      this.list.innerHTML = (o.steps ?? []).map((s) => `<li class="bobj__s${s.done ? ' is-done' : ''}" data-id="${esc(s.id)}"><span class="bobj__box"></span><span class="bobj__st">${esc(s.text)}</span></li>`).join('');
      this.next();
      this.hintKey = '-'; this.hint(null);
      void el.offsetWidth;
      el.classList.add('is-on', 'is-new');
      clearTimeout(this.newT);
      this.newT = window.setTimeout(() => el.classList.remove('is-new'), 3000);
    };
    if (el.classList.contains('is-on')) { el.classList.remove('is-on'); this.timer = window.setTimeout(show, 460); } else show();
  }

  /** a checklist step done (any order) */
  tick(id: string): void {
    { const st = this.view?.steps?.find((s) => s.id === id); if (st && !st.done) { st.done = true; this.emit(this.view!, 'tick', st.text); } } // r8b-story
    const li = this.el?.querySelector(`.bobj__s[data-id="${CSS.escape(id)}"]`);
    if (!li || li.classList.contains('is-done')) return;
    li.classList.add('is-done');
    this.next();
  }
  private next(): void {
    const lis = [...(this.el?.querySelectorAll('.bobj__s') ?? [])];
    lis.forEach((l) => l.classList.remove('is-next'));
    lis.find((l) => !l.classList.contains('is-done'))?.classList.add('is-next');
  }

  /** the line under it: "120 m, ahead on the left" with a little arrow turned the way to go (angle: 0 = ahead) */
  hint(text: string | null, angle = 0): void {
    if (!this.el) return;
    this.hintText = text; // r8b-story
    const k = text === null ? '' : `${text}|${Math.round(angle * 8)}`;
    if (k === this.hintKey) return;
    this.hintKey = k;
    this.hEl.classList.toggle('is-empty', !text);
    // "120 m, ahead on the left": the distance set in figures, the way in italic
    const m = text ? /^([\d.]+ k?m),\s*(.*)$/.exec(text) : null;
    if (m) this.hTxt.innerHTML = `<b>${esc(m[1])}</b>${esc(m[2])}`; else this.hTxt.textContent = text ?? '';
    this.arrow.style.setProperty('--a', `${(Math.round(angle * 8) / 8).toFixed(3)}rad`);
  }

  /** struck through, then gone */
  done(): void {
    if (!this.el || !this.current) return;
    if (this.view) { this.history.push(this.view.text); if (this.history.length > 40) this.history.shift(); this.emit(this.view, 'done'); this.view = null; } // r8b-story
    this.current = null;
    this.key = '';
    this.marker(null);
    this.el.classList.add('is-done');
    clearTimeout(this.timer);
    this.timer = window.setTimeout(() => this.el?.classList.remove('is-on'), 1400);
  }

  clear(): void {
    this.view = null; // r8b-story
    this.current = null;
    this.key = '';
    this.marker(null);
    clearTimeout(this.timer);
    this.el?.classList.remove('is-on');
  }

  /** hidden for a while (cutscenes, the book open) without forgetting what it says */
  setHidden(h: boolean): void {
    if (h === this.hidden || !this.el) return;
    this.hidden = h;
    this.el.classList.toggle('is-hidden', h);
    if (h) this.marker(null);
  }

  /** the pin toward the target (screen px), or null to hide it; touches the DOM only when something visible changed */
  private mx = -1e9; private my = -1e9; private mOff = false; private mA = 0; private mD = -1;
  marker(m: MarkerView | null): void {
    if (!this.el) return;
    const on = !!m && !!this.current && !this.hidden && uiPrefs.marker;
    if (on !== this.mkOn) { this.mkOn = on; this.mk.classList.toggle('is-on', on); }
    if (!on || !m) return;
    const x = Math.round(m.x), y = Math.round(m.y), a = Math.round(m.angle * 20) / 20;
    if (x !== this.mx || y !== this.my || a !== this.mA) {
      this.mx = x; this.my = y; this.mA = a;
      this.mk.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%)`;
      this.mk.style.setProperty('--a', `${a}rad`);
    }
    if (m.off !== this.mOff) { this.mOff = m.off; this.mk.classList.toggle('is-off', m.off); }
    // the distance in steps (5 m near, 10 m past 100 m, 0.1 km past a kilometre)
    const d = m.dist < 1 ? 0 : m.dist >= 1000 ? Math.round(m.dist / 100) * 100 : m.dist >= 100 ? Math.round(m.dist / 10) * 10 : Math.max(1, Math.round(m.dist / 5) * 5);
    if (d !== this.mD) { this.mD = d; this.mkD.textContent = d === 0 ? '' : d >= 1000 ? `${(d / 1000).toFixed(1)} km` : `${d} m`; }
  }
}

export const objectiveUI = new ObjectiveUI();
