// Dialogue subtitles: the speaker's name in brass small caps over the line, the line in the UI serif typed out in
// step with the voice (each syllable reveals its letters as it is spoken, the newest letters still coming up out of
// the dark), set low in the letterbox. A thought is italic with no name; your own lines are a cooler cream; a
// cryptid's words are italic and a little green. When a line is fully out and there's more, a key cap says so.
// Presentation after the Dialogue / Subtitles UI of the author's own game หลอนยันปลายทาง
// (effective-octo-train/src/game/Dialogue.js, src/ui/Subtitles.js), reset in the BUSHED UI serif.
import type { VoiceLine } from '../../audio/voice';
import { ensureUiType } from '../../ui/type';

const css = `
#talk-sub { position: fixed; left: 50%; bottom: calc(max(56px, (100vh - 100vw / 2.39) / 2) * .28 + 6px); transform: translate(-50%, 6px); width: min(84vw, calc(980px * var(--ui-scale)));
  text-align: center; z-index: 26; pointer-events: none; font-family: var(--ui-serif); font-optical-sizing: auto; font-variation-settings: var(--ui-soft);
  -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility; opacity: 0; transition: opacity .3s var(--ui-ease), transform .45s var(--ui-ease-out); }
#talk-sub.on { opacity: 1; transform: translate(-50%, 0); }
#talk-sub .who { display: inline-block; font-size: calc(14px * var(--ui-scale)); font-weight: 600; letter-spacing: .24em; margin-right: -.24em; font-variant: small-caps; text-transform: lowercase;
  color: var(--ui-brass); margin-bottom: .45em; text-shadow: var(--ui-shadow-soft); }
#talk-sub .line { display: block; font-size: calc(clamp(19px, 1vw + 11px, 27px) * var(--ui-scale)); line-height: 1.34; color: var(--ui-ink); text-shadow: var(--ui-shadow); white-space: pre-wrap; text-wrap: balance; }
.ui-contrast #talk-sub .line { background: var(--ui-plate); box-decoration-break: clone; -webkit-box-decoration-break: clone; padding: 0 .3em; border-radius: .2em; display: inline; }
#talk-sub .line .edge { opacity: .45; }
#talk-sub .line .rest { color: transparent; text-shadow: none; }
#talk-sub.thought .line { font-style: italic; font-variation-settings: var(--ui-wonk); color: #eadfc6; }
#talk-sub.you .who { color: #b9c9cf; }
#talk-sub.you .line { color: #eef0ea; }
#talk-sub.creature .line { font-style: italic; font-variation-settings: var(--ui-wonk); color: #d4dfc0; letter-spacing: .02em; }
#talk-sub .hint { display: inline-block; margin-left: .55em; vertical-align: .1em; font-size: .62em; color: var(--ui-ink-3); opacity: 0; transition: opacity .35s; }
#talk-sub .hint.on { opacity: .9; animation: talk-nudge 1.6s ease-in-out infinite; }
@keyframes talk-nudge { 0%, 100% { transform: translateX(0); } 50% { transform: translateX(3px); } }
`;

export class Subtitles {
  private root: HTMLDivElement | null = null;
  private whoEl!: HTMLSpanElement;
  private shownEl!: HTMLSpanElement;
  private edgeEl!: HTMLSpanElement;
  private restEl!: HTMLSpanElement;
  private hintEl!: HTMLSpanElement;
  private text = '';
  private line: VoiceLine | null = null;
  private shown = -1;
  private hideT = 0;
  private t = 0;
  private cps = 30;
  private hint = '';
  private on = false;

  private mount(): void {
    if (this.root || typeof document === 'undefined') return;
    ensureUiType();
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    const r = (this.root = document.createElement('div'));
    r.id = 'talk-sub';
    r.setAttribute('role', 'status'); r.setAttribute('aria-live', 'polite');
    this.whoEl = document.createElement('span'); this.whoEl.className = 'who';
    const ln = document.createElement('div'); ln.className = 'line';
    this.shownEl = document.createElement('span');
    this.edgeEl = document.createElement('span'); this.edgeEl.className = 'edge';
    this.restEl = document.createElement('span'); this.restEl.className = 'rest';
    this.hintEl = document.createElement('span'); this.hintEl.className = 'hint';
    ln.append(this.shownEl, this.edgeEl, this.restEl, this.hintEl);
    r.append(this.whoEl, ln);
    document.body.appendChild(r);
  }

  /** show a line; `line` is the voice it types along with (null: types at reading speed) */
  show(who: string, text: string, line: VoiceLine | null, o: { kind?: 'speech' | 'thought' | 'creature' | 'you'; hold?: number; hint?: string } = {}): void {
    this.mount();
    if (!this.root) return;
    this.text = text; this.line = line; this.shown = -1; this.t = 0;
    this.root.className = (o.kind && o.kind !== 'speech' ? o.kind : '') + (this.on ? ' on' : '');
    this.whoEl.textContent = who;
    this.whoEl.style.display = who ? '' : 'none';
    this.hint = o.hint ?? '';
    this.hintEl.innerHTML = this.hint ? `<span class="ui-key">${this.hint.replace(/\s.*$/, '')}</span>` : '';
    this.hintEl.classList.remove('on');
    this.hideT = o.hold ?? 0;
    if (!this.on) { this.on = true; requestAnimationFrame(() => this.root?.classList.add('on')); }
    this.render(0);
  }

  hide(): void { if (this.root) this.root.classList.remove('on'); this.on = false; this.line = null; this.hideT = 0; }

  setHint(h: string): void {
    if (!this.root || this.hint === h) return;
    this.hint = h;
    this.hintEl.innerHTML = h ? `<span class="ui-key">${h.replace(/\s.*$/, '')}</span>` : '';
  }

  get visible(): boolean { return this.on; }
  /** the whole line is out */
  get done(): boolean { return this.shown >= this.text.length; }

  update(dt: number): void {
    if (!this.root || !this.on) return;
    this.t += dt;
    const n = this.line ? this.line.revealed() : Math.min(this.text.length, Math.floor(this.t * this.cps));
    this.render(n);
    if (this.hint) this.hintEl.classList.toggle('on', n >= this.text.length);
    if (this.hideT > 0) { this.hideT -= dt; if (this.hideT <= 0) this.hide(); }
  }

  private render(n: number): void {
    if (n === this.shown) return;
    this.shown = n;
    // the newest few letters still coming up
    const e = Math.max(0, n - 3);
    this.shownEl.textContent = this.text.slice(0, e);
    this.edgeEl.textContent = this.text.slice(e, n);
    this.restEl.textContent = this.text.slice(n);
  }
}
