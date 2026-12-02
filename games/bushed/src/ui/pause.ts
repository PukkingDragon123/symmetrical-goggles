// Pause: when the mouse is released the world holds its breath and a paper card slides in with the few settings
// a person might need. Click the card's "Back to the bush" (or the world) to continue. Settings persist locally.
import { paintPaper } from './paper';
import { uiSettingsPanel } from './type';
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

const css = `
#pause { position: fixed; left: 50%; top: 50%; width: 384px; height: 512px; transform: translate(-50%, -46%) rotate(-1.2deg);
  background-size: cover; image-rendering: pixelated; box-shadow: 0 18px 40px rgba(0,0,0,.6); opacity: 0; pointer-events: none;
  transition: opacity .25s, transform .25s; font: 16px Alagard, monospace; color: #1f2433; }
#pause.on { opacity: 1; pointer-events: auto; transform: translate(-50%, -50%) rotate(-1.2deg); }
#pause .in { position: absolute; left: 40px; right: 30px; top: 132px; }
#pause label { display: flex; justify-content: space-between; align-items: center; margin: 10px 0; }
#pause input[type=range] { width: 150px; accent-color: #6b3a22; }
#pause select { font: 16px Alagard, monospace; background: #e8dcc0; border: 2px solid #6b3a22; color: #2a1d14; }
#pause button { font: 16px Alagard, monospace; background: none; border: none; border-bottom: 2px solid #6b3a22; color: #6b3a22; cursor: pointer; padding: 0 2px; }
#pause .keys { font-size: 16px; color: #3a3a46; margin-top: 18px; line-height: 1.25; }
`;

export class Pause {
  private el!: HTMLDivElement;
  open = false;
  readonly s = loadSettings();
  onChange: (s: Settings) => void = () => {};

  mount(root: HTMLElement, canvas: HTMLCanvasElement): void {
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    this.el = document.createElement('div'); this.el.id = 'pause';
    const paper = paintPaper([{ t: 'h', text: 'Holding still.' }, { t: 'p', text: 'The bush waits. It is good at waiting.' }], { style: 'notebook', seed: 77 });
    this.el.style.backgroundImage = `url(${paper.toDataURL()})`;
    this.el.innerHTML = `<div class="in">
      <label>Mouse <input id="p-sens" type="range" min="0.3" max="2.5" step="0.05"></label>
      <label>Volume <input id="p-vol" type="range" min="0" max="1" step="0.02"></label>
      <label>Quality <select id="p-q"><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="ultra">Ultra</option></select></label>
      <label>Texture crunch <span><input id="p-crunch" type="range" min="0" max="2" step="1"> <i id="p-crunch-v"></i></span></label>
      <label>Shadows <input id="p-sh" type="checkbox"></label>
      <label>Motion blur <input id="p-mb" type="checkbox"></label>
      <label>Blur strength <input id="p-mbs" type="range" min="0" max="2" step="0.1"></label>
      <div style="margin-top:14px"><button id="p-back">Back to the bush</button></div>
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
