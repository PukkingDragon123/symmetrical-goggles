// The current objective, top-left: one short line in the UI serif beside a brass ribbon, a small-caps kicker above
// it (the chapter), and a hint under it (how far, which way, with a compass arrow). It slides in when the task
// changes and is struck through when done. A small brass pin marks the target in the world (an arrow on the screen
// edge when it's off to the side or behind you); the pin can be turned off (src/ui/type.ts uiPrefs.marker).
// Ported from the author's own game หลอนยันปลายทาง (effective-octo-train/src/ui/Objective.js), restyled for BUSHED.
//
//   objectiveUI.set({ id, text, kicker?, steps? }) · .tick(stepId) · .done() · .clear() · .hint(text) · .marker(m | null)
import { ensureUiType, uiPrefs } from './type';

const STYLE = `
.bobj { position: fixed; top: max(22px, calc(env(safe-area-inset-top) + 18px)); left: max(26px, calc(env(safe-area-inset-left) + 22px));
  max-width: min(44vw, calc(440px * var(--ui-scale))); z-index: 24; pointer-events: none; display: flex; align-items: stretch; gap: 14px;
  font-family: var(--ui-serif); font-optical-sizing: auto; font-variation-settings: var(--ui-soft); -webkit-font-smoothing: antialiased;
  color: var(--ui-ink); opacity: 0; transform: translateX(-10px); filter: blur(2px);
  transition: opacity .6s var(--ui-ease), transform .7s var(--ui-ease-out), filter .6s var(--ui-ease); text-shadow: var(--ui-shadow); }
.bobj::before { content: ''; position: absolute; left: -30px; top: -26px; right: -70px; bottom: -26px; z-index: -1;
  background: radial-gradient(farthest-side at 18% 40%, rgba(8,6,5,.5), rgba(8,6,5,.22) 55%, rgba(8,6,5,0)); }
.ui-contrast .bobj::before { left: -12px; top: -10px; right: -16px; bottom: -10px; border-radius: 10px; background: var(--ui-plate); }
.bobj.is-on { opacity: 1; transform: none; filter: none; }
.bobj.is-hidden { opacity: 0 !important; transition-duration: .25s; }
.bobj__mark { flex: none; position: relative; width: 2px; border-radius: 2px; margin: 4px 0 3px; background: linear-gradient(var(--ui-brass), rgba(226,184,120,.15)); transform-origin: top; }
.bobj.is-new .bobj__mark { animation: bobj-rib 1.1s var(--ui-ease-out); }
.bobj.is-new .bobj__mark::after { content: ''; position: absolute; left: -4px; top: -3px; width: 10px; height: 10px; border-radius: 50%; background: var(--ui-brass); filter: blur(4px); animation: bobj-glow 2.6s ease-out; opacity: 0; }
@keyframes bobj-rib { from { transform: scaleY(0); } to { transform: scaleY(1); } }
@keyframes bobj-glow { 0%, 30% { opacity: .9; } 100% { opacity: 0; } }
.bobj.is-done .bobj__mark { background: var(--ui-brass); }
.bobj__text { display: flex; flex-direction: column; min-width: 0; }
.bobj__k { display: flex; align-items: center; gap: .7em; font-size: calc(12px * var(--ui-scale)); font-weight: 600; letter-spacing: .2em; font-variant: small-caps; text-transform: lowercase;
  color: var(--ui-brass); margin-bottom: .45em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.bobj__k::after { content: ''; flex: 1 1 auto; min-width: 18px; max-width: 70px; height: 1px; background: linear-gradient(90deg, rgba(226,184,120,.6), rgba(226,184,120,0)); }
.bobj__k:empty { display: none; }
.bobj__t { font-size: calc(clamp(17px, .5vw + 12px, 22px) * var(--ui-scale)); line-height: 1.28; font-weight: 450; letter-spacing: .005em;
  background: linear-gradient(var(--ui-brass), var(--ui-brass)) no-repeat 0 60% / 0% 2px; transition: background-size .7s var(--ui-ease), color .6s; }
.bobj.is-done .bobj__t { background-size: 100% 2px; color: var(--ui-ink-2); }
.bobj__h { margin-top: .5em; font-size: calc(13.5px * var(--ui-scale)); color: var(--ui-ink-2); display: flex; align-items: center; gap: .55em; min-height: 1.3em; transition: opacity .4s; }
.bobj__h.is-empty { opacity: 0; }
.bobj__ht { font-style: italic; font-variation-settings: var(--ui-wonk); }
.bobj__ht b { font-style: normal; font-weight: 600; color: var(--ui-ink); font-variant-numeric: tabular-nums lining-nums; margin-right: .3em; }
.bobj__arrow { position: relative; flex: none; width: 1.35em; height: 1.35em; border-radius: 50%; border: 1px solid rgba(245,237,219,.45); box-shadow: 0 1px 4px rgba(0,0,0,.4); }
.bobj__arrow::after { content: ''; position: absolute; left: 50%; top: 50%; width: 0; height: 0; margin: -.42em 0 0 -.26em; border-left: .26em solid transparent; border-right: .26em solid transparent;
  border-bottom: .62em solid var(--ui-brass); transform-origin: 50% 68%; transform: rotate(var(--a, 0rad)); transition: transform .3s var(--ui-ease); }
.bobj__list { list-style: none; margin: .6em 0 0; padding: 0; display: flex; flex-direction: column; gap: .3em; }
.bobj__list:empty { display: none; }
.bobj__s { display: flex; align-items: baseline; gap: .6em; font-size: calc(15px * var(--ui-scale)); color: var(--ui-ink-2); transition: opacity .5s, color .5s; }
.bobj__box { flex: none; position: relative; top: -.05em; width: .62em; height: .62em; border-radius: 50%; border: 1.5px solid rgba(245,237,219,.6); transition: background .4s, border-color .4s; }
.bobj__s.is-next { color: var(--ui-ink); } .bobj__s.is-next .bobj__box { border-color: var(--ui-brass); }
.bobj__s.is-done { opacity: .55; } .bobj__s.is-done .bobj__st { text-decoration: line-through; text-decoration-color: var(--ui-brass); text-decoration-thickness: 1.5px; }
.bobj__s.is-done .bobj__box { border-color: var(--ui-brass); background: var(--ui-brass); }
.bobjm { position: fixed; z-index: 23; pointer-events: none; left: 0; top: 0; opacity: 0; transition: opacity .45s var(--ui-ease);
  font-family: var(--ui-serif); color: var(--ui-ink); text-shadow: var(--ui-shadow); font-size: calc(12.5px * var(--ui-scale)); font-weight: 600;
  letter-spacing: .08em; font-variant-numeric: tabular-nums lining-nums; display: flex; flex-direction: column; align-items: center; gap: 5px; }
.bobjm.is-on { opacity: .85; }
.bobjm__pin { position: relative; width: 14px; height: 14px; border-radius: 50%; border: 1.5px solid var(--ui-brass); box-shadow: 0 0 0 1px rgba(0,0,0,.25), 0 0 10px rgba(226,184,120,.35); }
.bobjm__pin::after { content: ''; position: absolute; left: 50%; top: 50%; width: 4px; height: 4px; margin: -2px; border-radius: 50%; background: var(--ui-brass); }
.bobjm__pin::before { content: ''; position: absolute; left: 50%; top: 100%; width: 1px; height: 10px; margin-left: -.5px; background: linear-gradient(var(--ui-brass), rgba(226,184,120,0)); }
.bobjm.is-off .bobjm__pin { width: 0; height: 0; border: none; box-shadow: none; border-radius: 0; border-left: 7px solid transparent; border-right: 7px solid transparent; border-bottom: 12px solid var(--ui-brass);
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
    this.current = null;
    this.key = '';
    this.marker(null);
    this.el.classList.add('is-done');
    clearTimeout(this.timer);
    this.timer = window.setTimeout(() => this.el?.classList.remove('is-on'), 1400);
  }

  clear(): void {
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
