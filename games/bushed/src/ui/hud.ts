// The only fixed overlay: a soft aim dot and the swing charge. Words float in the world (src/ui/float.ts): speech
// above speakers, thoughts in their lane low in the view, the interaction prompt beside what you look at, toasts.
import { floatText } from './float';
import { ensureUiType } from './type';

const css = `
#hud-dot { position: fixed; left: 50%; top: 50%; width: 4px; height: 4px; margin: -2px 0 0 -2px; border-radius: 50%;
  background: rgba(232,225,209,.72); box-shadow: 0 0 0 1px rgba(0,0,0,.22), 0 0 5px rgba(0,0,0,.3); transition: transform .2s var(--ui-ease), opacity .3s, background .25s; }
#hud-dot.charge { background: #efe6d2; transform: scale(1.3); }
#hud-label { display: none; }
#hud-fade { position: fixed; inset: 0; background: #000; opacity: 0; pointer-events: none; transition: opacity 1.2s; }
#hud-charge { position: fixed; left: 50%; top: calc(50% + 10px); width: 0; height: 1px; border-radius: 0; transform: translateX(-50%);
  background: linear-gradient(90deg, rgba(232,225,209,0), rgba(232,225,209,.85), rgba(232,225,209,0)); box-shadow: 0 0 6px rgba(0,0,0,.4); transition: width .05s linear; }
`;

class Hud {
  private dot!: HTMLDivElement;
  private label!: HTMLDivElement;
  private fade!: HTMLDivElement;
  private charge!: HTMLDivElement;
  private dotOn = '';
  private chargeW = '';
  visible = true;

  mount(root: HTMLElement): void {
    ensureUiType();
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    const mk = (id: string) => { const d = document.createElement('div'); d.id = id; root.appendChild(d); return d; };
    this.dot = mk('hud-dot'); this.label = mk('hud-label'); this.fade = mk('hud-fade');
    this.charge = mk('hud-charge');
  }

  /** the interaction word floats beside the focused point */
  labelAt: import('three').Vector3 | null = null;
  setLabel(t: string): void {
    floatText.label(this.visible ? t : '', t ? this.labelAt : null);
    if (this.label && this.label.textContent !== t) this.label.textContent = t;
  }

  setCharge(c: number): void {
    if (!this.charge) return;
    const w = `${Math.round(c * 38)}px`;
    if (w !== this.chargeW) { this.chargeW = w; this.charge.style.width = w; this.dot.classList.toggle('charge', c > 0); }
  }

  /** move the dot (normalised device coords, 0,0 = centre) for the backpack pointer */
  dotAt(x: number, y: number): void {
    if (!this.dot) return;
    this.dot.style.left = `${50 + x * 50}%`; this.dot.style.top = `${50 - y * 50}%`;
  }

  showDot(v: boolean): void {
    if (!this.dot) return;
    const o = v && this.visible ? '1' : '0';
    if (o !== this.dotOn) { this.dotOn = o; this.dot.style.opacity = o; }
  }

  /** a spoken line or a thought: "<b>Odile:</b> ...", "<i>...</i>" */
  say(text: string, dur = 3.5): void {
    floatText.say(text, { dur: Math.max(dur, 2.5) });
  }

  fadeTo(black: boolean, secs = 1.2): void {
    if (!this.fade) return;
    this.fade.style.transition = `opacity ${secs}s`;
    this.fade.style.opacity = black ? '1' : '0';
  }

  title(text: string, sub = '', secs = 4): void {
    if (!text) return;
    floatText.title(text, sub, Math.min(secs, 60));
  }

  update(_dt: number): void { /* the words keep their own time (floatText.update) */ }

  get speaking(): boolean { return floatText.speaking; }
}

export const hud = new Hud();
