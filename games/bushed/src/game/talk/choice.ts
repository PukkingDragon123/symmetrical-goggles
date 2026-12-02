// A reply to choose, where it matters: two or three lines stacked low in the frame over the letterbox, each with
// its number; the one you're on is bright with a brass rule drawn under it, the others wait in the dark. 1-3 pick
// at once; W / S, the arrows or the mouse wheel move; E, Space, Enter or a click says it. With a timeout a hairline
// closes in from both ends and the default is said for you. Ported from the dialogue choice of หลอนยันปลายทาง
// (effective-octo-train/src/ui/Choice.js), keyboard-first because the pointer stays locked in BUSHED.
import { input } from '../../core/input';
import { ensureUiType } from '../../ui/type';

export interface ChoiceOption { text: string; key?: string }
export interface ChoiceOpts { ask?: string; timeout?: number; defaultIndex?: number }

const css = `
#talk-choice { position: fixed; left: 50%; bottom: calc(max(56px, (100vh - 100vw / 2.39) / 2) + 18px); transform: translate(-50%, 8px); z-index: 27; pointer-events: none;
  display: flex; flex-direction: column; align-items: flex-start; gap: .5em; font-family: var(--ui-serif); font-optical-sizing: auto; font-variation-settings: var(--ui-soft);
  -webkit-font-smoothing: antialiased; color: var(--ui-ink); opacity: 0; transition: opacity .35s var(--ui-ease), transform .5s var(--ui-ease-out); text-shadow: var(--ui-shadow); }
#talk-choice::before { content: ''; position: absolute; inset: -1.6em -3em; z-index: -1; background: radial-gradient(closest-side, rgba(6,5,4,.55), rgba(6,5,4,0)); }
#talk-choice.on { opacity: 1; transform: translate(-50%, 0); }
#talk-choice .ask { align-self: center; font-size: calc(13px * var(--ui-scale)); letter-spacing: .22em; font-variant: small-caps; text-transform: lowercase; color: var(--ui-brass-2); margin-bottom: .2em; }
#talk-choice .opt { position: relative; display: flex; align-items: baseline; gap: .8em; font-size: calc(clamp(17px, .8vw + 11px, 23px) * var(--ui-scale)); font-style: italic;
  font-variation-settings: var(--ui-wonk); line-height: 1.3; opacity: .55; transform: translateX(0); transition: opacity .25s, transform .35s var(--ui-ease-out), color .25s; padding-bottom: .12em; }
#talk-choice .opt .n { flex: none; font-style: normal; font-weight: 600; font-size: .62em; width: 1.7em; height: 1.7em; border-radius: 50%; display: inline-grid; place-items: center;
  border: 1px solid rgba(245,237,219,.45); color: var(--ui-ink-2); transform: translateY(-.15em); transition: background .25s, color .25s, border-color .25s; }
#talk-choice .opt .t { background: linear-gradient(var(--ui-brass), var(--ui-brass)) no-repeat 0 100% / 0% 1.5px; transition: background-size .45s var(--ui-ease); padding-bottom: .08em; }
#talk-choice .opt.sel { opacity: 1; transform: translateX(6px); }
#talk-choice .opt.sel .n { background: var(--ui-brass); color: #1b130b; border-color: var(--ui-brass); }
#talk-choice .opt.sel .t { background-size: 100% 1.5px; }
#talk-choice .opt.chosen { opacity: 1; color: #fff8e8; }
#talk-choice.done .opt:not(.chosen) { opacity: 0; }
.ui-contrast #talk-choice .opt { opacity: .8; } .ui-contrast #talk-choice .opt.sel { opacity: 1; }
#talk-choice .timer { align-self: stretch; height: 1px; margin-top: .4em; background: rgba(245,237,219,.12); position: relative; overflow: hidden; }
#talk-choice .timer i { position: absolute; inset: 0; background: var(--ui-brass-2); transform-origin: center; }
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
