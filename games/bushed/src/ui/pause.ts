// Pause: when the mouse is released the world holds its breath and a small dark card comes up with the few settings
// a person might need. Click the card's "Back to the bush" (or the world) to continue. Settings persist locally.
import { uiSettingsPanel, ensureUiType } from './type'; // r8-story
import { input } from '../core/input';
import { audio } from '../audio/audio';
import { motionBlur, setMotionBlur } from '../game/quality';
import { crunch, setCrunch, CRUNCH_LEVELS } from '../gfx/crunch'; // r7-look

export interface Settings { sensitivity: number; volume: number; pixel: number; shadows: boolean; quality?: string }

const KEY = 'bushed.settings';
export function loadSettings(): Settings {
  const d: Settings = { sensitivity: 1, volume: 0.9, pixel: 2, shadows: true };
  try { Object.assign(d, JSON.parse(localStorage.getItem(KEY) ?? '{}')); } catch { /* defaults */ }
  return d;
}
function saveSettings(s: Settings): void { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* ignore */ } }

// r8-story: a small card of near-black with a faint grain and a hairline frame, set in the UI serifs (src/ui/type.ts),
// sized in --ui-u like the rest of the words (about 330 px wide at 1080p); thin hairline sliders, quiet selects
const css = `
#pause { position: fixed; left: 50%; top: 50%; width: calc(330 * var(--ui-u)); max-height: calc(100vh - 40px); overflow: auto; box-sizing: border-box;
  padding: calc(30 * var(--ui-u)) calc(30 * var(--ui-u)) calc(24 * var(--ui-u)); transform: translate(-50%, -48%);
  background: linear-gradient(180deg, rgba(14,12,10,.93), rgba(8,7,6,.95)); box-shadow: 0 0 0 200vmax rgba(5,4,3,.38), 0 30px 80px rgba(0,0,0,.7), inset 0 0 0 1px rgba(232,225,209,.1);
  opacity: 0; filter: blur(4px); pointer-events: none; transition: opacity .6s var(--ui-ease), transform .8s var(--ui-ease-out), filter .6s var(--ui-ease);
  font-family: var(--ui-serif); font-size: calc(12.5 * var(--ui-u)); color: var(--ui-ink); -webkit-font-smoothing: antialiased; scrollbar-width: none; }
#pause::before { content: ''; position: absolute; inset: calc(7 * var(--ui-u)); border: 1px solid rgba(232,225,209,.08); pointer-events: none; }
#pause::after { content: ''; position: absolute; inset: 0; background: var(--ui-grain); opacity: .06; mix-blend-mode: screen; pointer-events: none; }
#pause.on { opacity: 1; filter: blur(0); pointer-events: auto; transform: translate(-50%, -50%); }
#pause .hd { text-align: center; margin-bottom: calc(18 * var(--ui-u)); }
#pause .kick { font-size: max(8.5px, calc(9 * var(--ui-u))); letter-spacing: .42em; margin-right: -.42em; text-transform: uppercase; color: var(--ui-ink-3); font-weight: 500; }
#pause .ttl { font-family: var(--ui-display); font-weight: 300; font-size: calc(30 * var(--ui-u)); letter-spacing: .03em; line-height: 1.1; margin-top: .35em; color: #ece5d5; }
#pause .rule { width: calc(40 * var(--ui-u)); height: 1px; margin: calc(12 * var(--ui-u)) auto calc(10 * var(--ui-u)); background: var(--ui-accent); }
#pause .sub { font-style: italic; color: var(--ui-ink-2); font-size: calc(12 * var(--ui-u)); }
#pause .in { position: relative; z-index: 1; }
#pause label { display: flex; justify-content: space-between; align-items: center; gap: 1.2em; margin: calc(8 * var(--ui-u)) 0; color: var(--ui-ink-2); }
#pause label > span { display: inline-flex; align-items: center; gap: .6em; }
#pause i { font-size: .9em; color: var(--ui-ink-3); min-width: 3.6em; text-align: right; }
#pause input[type=range] { -webkit-appearance: none; appearance: none; width: calc(120 * var(--ui-u)); height: 12px; background: transparent; margin: 0; cursor: pointer; }
#pause input[type=range]::-webkit-slider-runnable-track { height: 1px; background: rgba(232,225,209,.28); }
#pause input[type=range]::-moz-range-track { height: 1px; background: rgba(232,225,209,.28); }
#pause input[type=range]::-webkit-slider-thumb { -webkit-appearance: none; width: 7px; height: 7px; margin-top: -3px; border-radius: 50%; background: #e8e1d1; box-shadow: 0 0 0 3px rgba(9,8,7,.9); }
#pause input[type=range]::-moz-range-thumb { width: 7px; height: 7px; border: none; border-radius: 50%; background: #e8e1d1; }
#pause input[type=checkbox] { -webkit-appearance: none; appearance: none; width: 9px; height: 9px; margin: 0 2px 0 0; border: 1px solid rgba(232,225,209,.45); background: transparent; cursor: pointer; position: relative; }
#pause input[type=checkbox]:checked { background: var(--ui-accent); border-color: var(--ui-accent); box-shadow: inset 0 0 0 1.5px rgba(9,8,7,.9); }
#pause select { font: inherit; font-size: .95em; background: transparent; border: none; border-bottom: 1px solid rgba(232,225,209,.28); color: var(--ui-ink); padding: 0 .2em .1em; cursor: pointer; text-align: right; }
#pause select option { background: #0e0c0a; color: #e8e1d1; }
#pause .ui-prefs { margin-top: calc(8 * var(--ui-u)); padding-top: calc(10 * var(--ui-u)); border-top: 1px solid rgba(232,225,209,.1); font-size: 1em !important; color: var(--ui-ink-2) !important; row-gap: calc(8 * var(--ui-u)) !important; }
#pause .ui-prefs > :nth-child(even) { justify-self: end; }
#pause .back { margin-top: calc(18 * var(--ui-u)); text-align: center; }
#pause button { font: inherit; font-family: var(--ui-display); font-style: italic; font-size: calc(16 * var(--ui-u)); background: none; border: none; color: var(--ui-ink); cursor: pointer; padding: 0 .2em .1em;
  background-image: linear-gradient(var(--ui-accent), var(--ui-accent)); background-repeat: no-repeat; background-position: 50% 100%; background-size: 30% 1px; transition: background-size .5s var(--ui-ease); }
#pause button:hover { background-size: 100% 1px; }
#pause .keys { font-size: max(8.5px, calc(10 * var(--ui-u))); color: var(--ui-ink-3); margin-top: calc(16 * var(--ui-u)); line-height: 1.6; text-align: center; letter-spacing: .02em; text-wrap: balance; }
`;

export class Pause {
  private el!: HTMLDivElement;
  open = false;
  readonly s = loadSettings();
  onChange: (s: Settings) => void = () => {};

  mount(root: HTMLElement, canvas: HTMLCanvasElement): void {
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    this.el = document.createElement('div'); this.el.id = 'pause';
    ensureUiType(); // r8-story: the card is drawn in CSS now (no paper texture)
    this.el.className = 'ui-serif';
    this.el.innerHTML = `<div class="in"><div class="hd"><div class="kick">Paused</div><div class="ttl">Holding still.</div><div class="rule"></div><div class="sub">The bush waits. It is good at waiting.</div></div>
      <label>Mouse <input id="p-sens" type="range" min="0.3" max="2.5" step="0.05"></label>
      <label>Volume <input id="p-vol" type="range" min="0" max="1" step="0.02"></label>
      <label>Quality <select id="p-q"><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="ultra">Ultra</option></select></label>
      <label>Texture crunch <span><input id="p-crunch" type="range" min="0" max="2" step="1"> <i id="p-crunch-v"></i></span></label>
      <label>Shadows <input id="p-sh" type="checkbox"></label>
      <label>Motion blur <input id="p-mb" type="checkbox"></label>
      <label>Blur strength <input id="p-mbs" type="range" min="0" max="2" step="0.1"></label>
      <div class="back"><button id="p-back">Back to the bush</button></div>
      <div class="keys">WASD walk · Shift run · E use · LMB swing/place · Q drop · R rotate · B pocket<br>1 axe · 2 hatchet · 3 maul/saw · 4 light · 5 jerky · F flashlight · Tab phone · J journal · I pack</div>
    </div>`;
    root.appendChild(this.el);
    root.style.pointerEvents = 'none';
    { const back = this.el.querySelector('#p-back')?.parentElement; if (back) back.before(uiSettingsPanel()); } // r7: text size, contrast, marker, captions
    const q = (id: string) => this.el.querySelector(`#${id}`) as HTMLInputElement;
    q('p-sens').value = String(this.s.sensitivity); q('p-vol').value = String(this.s.volume); q('p-sh').checked = this.s.shadows;
    // r7-look: texture crunch (off / subtle / strong), live; replaces the old pixel-size slider (no screen pixel filter)
    {
      const cv = this.el.querySelector('#p-crunch-v') as HTMLElement;
      const show = () => { cv.textContent = crunch.level; };
      q('p-crunch').value = String(CRUNCH_LEVELS.indexOf(crunch.level));
      show();
      q('p-crunch').addEventListener('input', () => { setCrunch(CRUNCH_LEVELS[Number(q('p-crunch').value)] ?? 'subtle'); show(); });
    }
    q('p-mb').checked = motionBlur.on; q('p-mbs').value = String(motionBlur.strength);
    q('p-mb').addEventListener('input', () => setMotionBlur({ on: q('p-mb').checked }));
    q('p-mbs').addEventListener('input', () => setMotionBlur({ strength: Number(q('p-mbs').value) }));
    const qs = this.el.querySelector('#p-q') as HTMLSelectElement;
    try { qs.value = localStorage.getItem('bushed.quality') ?? 'high'; } catch { qs.value = 'high'; }
    qs.addEventListener('change', () => { this.s.quality = qs.value; this.onChange(this.s); saveSettings(this.s); });
    const apply = () => {
      this.s.sensitivity = Number(q('p-sens').value); this.s.volume = Number(q('p-vol').value);
      this.s.shadows = q('p-sh').checked;
      saveSettings(this.s); this.onChange(this.s);
    };
    for (const id of ['p-sens', 'p-vol', 'p-sh']) q(id).addEventListener('input', apply);
    q('p-back').addEventListener('click', () => { input.lock(); audio.unlock(); });
    document.addEventListener('pointerlockchange', () => this.set(!document.pointerLockElement && this.armed));
    void canvas;
    this.onChange(this.s);
  }

  /** only pause once the game has started (the menu runs unlocked) */
  armed = false;

  set(v: boolean): void {
    this.open = v;
    this.el?.classList.toggle('on', v);
    audio.setPaused(v);
  }
}
