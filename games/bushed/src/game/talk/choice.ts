// A reply to choose, where it matters: two or three lines stacked low in the frame over the letterbox, each with
// its number; the one you're on is bright with a dried-blood hairline drawn under it, the others wait in the dark. 1-3 pick
// at once; W / S, the arrows or the mouse wheel move; E, Space, Enter or a click says it. With a timeout a hairline
// closes in from both ends and the default is said for you. Ported from the dialogue choice of หลอนยันปลายทาง
// (effective-octo-train/src/ui/Choice.js), keyboard-first because the pointer stays locked in BUSHED.
import { input } from '../../core/input';
import { ensureUiType } from '../../ui/type';

export interface ChoiceOption { text: string; key?: string }
export interface ChoiceOpts { ask?: string; timeout?: number; defaultIndex?: number }

const css = `
#talk-choice { position: fixed; left: 50%; bottom: calc(max(56px, (100vh - 100vw / 2.39) / 2) + 14px); transform: translate(-50%, 4px); z-index: 27; pointer-events: none;
  display: flex; flex-direction: column; align-items: flex-start; gap: .42em; font-family: var(--ui-display); font-kerning: none;
  -webkit-font-smoothing: none; color: var(--ui-ink); opacity: 0; text-shadow: var(--ui-shadow); /* r13-fonts: pixel type, no blur */
  transition: opacity .7s var(--ui-ease), transform .9s var(--ui-ease-out), filter .8s var(--ui-ease); }
#talk-choice::before { content: ''; position: absolute; inset: -2.6em -7em; z-index: -1; background: radial-gradient(closest-side, rgba(6,5,4,.86), rgba(6,5,4,.7) 50%, rgba(6,5,4,.26) 80%, rgba(6,5,4,0)); }
#talk-choice::after { content: ''; position: absolute; inset: -1.2em -2.4em; z-index: -1; background: var(--ui-grain); opacity: .06; mix-blend-mode: screen;
  -webkit-mask: radial-gradient(closest-side, #000, transparent); mask: radial-gradient(closest-side, #000, transparent); }
#talk-choice.on { opacity: 1; transform: translate(-50%, 0); } /* r13-fonts */
#talk-choice .ask { align-self: center; font-family: var(--ui-serif); font-size: max(8.5px, calc(9.5 * var(--ui-u))); letter-spacing: var(--ui-track); margin-right: calc(-1 * var(--ui-track)); text-transform: uppercase;
  font-weight: 500; color: var(--ui-ink-3); margin-bottom: .5em; display: flex; align-items: center; gap: 1em; }
#talk-choice .ask::before, #talk-choice .ask::after { content: ''; width: calc(26 * var(--ui-u)); height: 1px; background: var(--ui-hair); }
#talk-choice .opt { position: relative; display: flex; align-items: baseline; gap: .75em; font-size: calc(18.5 * var(--ui-u)); font-style: italic; font-weight: 600;
  line-height: 1.25; opacity: .7; transform: translateX(0); transition: opacity .4s, transform .5s var(--ui-ease-out), color .4s; padding-bottom: .1em; }
#talk-choice .opt .n { flex: none; font-family: var(--ui-serif); font-style: normal; font-weight: 500; font-size: .66em; width: 1.4em; text-align: right; display: inline-block;
  color: var(--ui-ink-2); font-feature-settings: "onum"; transition: color .4s; }
#talk-choice .opt .t { background: linear-gradient(var(--ui-accent), var(--ui-accent)) no-repeat 0 100% / 0% 1px; transition: background-size .6s var(--ui-ease); padding-bottom: .06em; }
#talk-choice .opt.sel { opacity: 1; transform: translateX(4px); }
#talk-choice .opt.sel .n { color: var(--ui-accent-ink); }
#talk-choice .opt.sel .t { background-size: 100% 1px; }
#talk-choice .opt.chosen { opacity: 1; color: #f4eee2; }
#talk-choice.done .opt:not(.chosen) { opacity: 0; } /* r13-fonts */
.ui-contrast #talk-choice .opt { opacity: .8; } .ui-contrast #talk-choice .opt.sel { opacity: 1; }
#talk-choice .timer { align-self: stretch; height: 1px; margin-top: .5em; background: rgba(232,225,209,.1); position: relative; overflow: hidden; }
#talk-choice .timer i { position: absolute; inset: 0; background: var(--ui-accent); transform-origin: center; }
`;

export class Choice {
  private root: HTMLDivElement | null = null;
  private opts: HTMLDivElement[] = [];
  private sel = 0;
  private t = 0;
  private timeout = 0;
  private resolve: ((i: number) => void) | null = null;
  private def = 0;
  private wheel = 0;
  private timerEl: HTMLElement | null = null;
  private moveAcc = 0;

  get open(): boolean { return !!this.resolve; }

  private mount(): void {
    if (this.root || typeof document === 'undefined') return;
    ensureUiType();
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    this.root = document.createElement('div');
    this.root.id = 'talk-choice';
    this.root.setAttribute('role', 'listbox');
    document.body.appendChild(this.root);
    addEventListener('wheel', (e) => { if (this.resolve) this.wheel += Math.sign(e.deltaY); }, { passive: true });
  }

  /** ask; resolves with the index picked */
  show(options: ChoiceOption[], o: ChoiceOpts = {}): Promise<number> {
    this.mount();
    if (!this.root || !options.length) return Promise.resolve(0);
    this.cancel();
    const r = this.root;
    r.className = '';
    r.innerHTML = (o.ask ? `<div class="ask">${esc(o.ask)}</div>` : '')
      + options.map((op, i) => `<div class="opt" role="option"><span class="n">${i + 1}</span><span class="t">${esc(op.text)}</span></div>`).join('')
      + (o.timeout ? '<div class="timer"><i></i></div>' : '');
    this.opts = [...r.querySelectorAll<HTMLDivElement>('.opt')];
    this.timerEl = r.querySelector('.timer i');
    this.def = Math.min(options.length - 1, o.defaultIndex ?? 0);
    this.sel = this.def; this.t = 0; this.timeout = o.timeout ?? 0; this.wheel = 0; this.moveAcc = 0;
    this.mark();
    void r.offsetWidth;
    requestAnimationFrame(() => r.classList.add('on'));
    return new Promise((res) => { this.resolve = res; });
  }

  cancel(): void { if (this.resolve) this.pick(this.def, false); }

  private mark(): void { this.opts.forEach((el, i) => el.classList.toggle('sel', i === this.sel)); }

  private pick(i: number, show = true): void {
    const res = this.resolve;
    if (!res || !this.root) return;
    this.resolve = null;
    const r = this.root;
    if (show) { this.opts[i]?.classList.add('chosen'); r.classList.add('done'); }
    setTimeout(() => { r.classList.remove('on'); }, show ? 380 : 0);
    res(i);
  }

  update(dt: number): void {
    if (!this.resolve) return;
    this.t += dt;
    const n = this.opts.length;
    for (let i = 0; i < Math.min(n, 4); i++) if (input.pressed(`Digit${i + 1}`) || input.pressed(`Numpad${i + 1}`)) { this.sel = i; this.mark(); this.pick(i); return; }
    let mv = 0;
    if (input.pressed('KeyW') || input.pressed('ArrowUp')) mv = -1;
    if (input.pressed('KeyS') || input.pressed('ArrowDown')) mv = 1;
    if (this.wheel) { mv = this.wheel > 0 ? 1 : -1; this.wheel = 0; }
    // the locked mouse: a deliberate push up or down moves the highlight
    this.moveAcc += input.mouseDY ?? 0;
    if (Math.abs(this.moveAcc) > 90) { mv = this.moveAcc > 0 ? 1 : -1; this.moveAcc = 0; }
    this.moveAcc *= Math.pow(0.02, dt);
    if (mv) { this.sel = (this.sel + mv + n) % n; this.mark(); }
    if (this.t > 0.35 && (input.pressed('KeyE') || input.pressed('Space') || input.pressed('Enter') || input.pressed('Mouse0'))) { this.pick(this.sel); return; }
    if (this.timeout > 0) {
      const k = Math.max(0, 1 - this.t / this.timeout);
      if (this.timerEl) this.timerEl.style.transform = `scaleX(${k.toFixed(3)})`;
      if (k <= 0) this.pick(this.def);
    }
  }
}

const esc = (s: string): string => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]!));
