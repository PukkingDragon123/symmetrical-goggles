// The words on screen, one voice, set like a film's titles and subtitles: a sharp old-style serif (Fraunces with its
// softness and wonk axes at zero, optical sizes on) in warm white with soft shadows, a muted brass accent for names
// and kickers in small caps, and a plain italic for thoughts. Clean, minimal, nothing bouncy. Every text UI
// (floating words, prompts, objectives, toasts, subtitles, dialogue choices) takes its tokens from here.
//
//   ensureUiType()                 once (idempotent): @font-face, the :root tokens, the accessibility classes
//   uiPrefs.scale / contrast / marker / captions     persisted per viewer (localStorage), applied live
//   uiPrefs.set({ scale: 1.25 })   1 = default; 0.85 .. 1.6
//   uiSettingsPanel()              a small DOM block with those settings (for the pause menu)
//
// Accessibility: --ui-scale scales every size; high contrast puts a solid plate behind words and pushes the ink to
// white; the marker can be turned off; captions name who is talking even off screen.

export const UI_SERIF = `'Fraunces', 'IM Fell English', Georgia, 'Times New Roman', serif`;

const CSS = `
@font-face { font-family: 'Fraunces'; src: url(assets/fonts/Fraunces.woff2) format('woff2'); font-weight: 100 900; font-style: normal; font-display: swap; }
@font-face { font-family: 'Fraunces'; src: url(assets/fonts/Fraunces-Italic.woff2) format('woff2'); font-weight: 100 900; font-style: italic; font-display: swap; }
:root {
  --ui-serif: ${UI_SERIF};
  --ui-scale: 1;
  --ui-ink: #f2efe8;
  --ui-ink-2: rgba(242, 239, 232, .74);
  --ui-ink-3: rgba(242, 239, 232, .5);
  --ui-brass: #cfae7e;
  --ui-brass-2: rgba(207, 174, 126, .72);
  --ui-ember: #f0a35e;
  --ui-night: rgba(12, 10, 8, .62);
  --ui-plate: transparent;
  --ui-shadow: 0 1px 1px rgba(0,0,0,.55), 0 1px 3px rgba(0,0,0,.6), 0 2px 16px rgba(0,0,0,.55);
  --ui-shadow-soft: 0 1px 2px rgba(0,0,0,.45), 0 2px 12px rgba(0,0,0,.4);
  --ui-ease: cubic-bezier(.22,.61,.36,1);
  --ui-ease-out: cubic-bezier(.16,1,.3,1);
  --ui-soft: "SOFT" 0, "WONK" 0;
  --ui-wonk: "SOFT" 0, "WONK" 0;
}
:root.ui-contrast {
  --ui-ink: #ffffff; --ui-ink-2: rgba(255,255,255,.92); --ui-ink-3: rgba(255,255,255,.8);
  --ui-brass: #ffd27a; --ui-brass-2: #ffd27a; --ui-plate: rgba(0,0,0,.78);
  --ui-shadow: 0 1px 0 #000, 0 0 3px #000, 0 2px 8px rgba(0,0,0,.9);
}
.ui-serif { font-family: var(--ui-serif); font-optical-sizing: auto; font-variation-settings: var(--ui-soft); font-kerning: normal;
  -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility; }
.ui-key { display: inline-flex; align-items: center; justify-content: center; min-width: 1.55em; height: 1.55em; padding: 0 .38em; box-sizing: border-box;
  border-radius: .36em; border: 1px solid rgba(245,237,219,.55); background: rgba(14,11,9,.42); color: var(--ui-ink);
  font: 600 .7em/1 var(--ui-serif); letter-spacing: .04em; box-shadow: 0 1px 0 rgba(0,0,0,.5), inset 0 -1px 0 rgba(255,255,255,.08); vertical-align: .08em; }
.ui-contrast .ui-key { background: #000; border-color: #fff; }
/* the cinematics' words (src/game/cinematic/overlay.ts) set in the same serif */
body .cine, body .chcard { font-family: var(--ui-serif); font-optical-sizing: auto; font-variation-settings: var(--ui-soft); -webkit-font-smoothing: antialiased; }
body .cine__sub { text-shadow: var(--ui-shadow); letter-spacing: .01em; font-size: calc(clamp(17px, 1.05vw + 9px, 26px) * var(--ui-scale)); }
body .cine__who { font-variant: small-caps; text-transform: lowercase; letter-spacing: .16em; font-size: .7em; color: var(--ui-brass); }
`;

export interface UiPrefs { scale: number; contrast: boolean; marker: boolean; captions: boolean }
const KEY = 'bushed.ui';
const DEF: UiPrefs = { scale: 1, contrast: false, marker: true, captions: true };

function load(): UiPrefs {
  try {
    const s = localStorage.getItem(KEY);
    if (s) return { ...DEF, ...(JSON.parse(s) as Partial<UiPrefs>) };
  } catch { /* private window, blocked storage */ }
  return { ...DEF };
}

class Prefs {
  private v: UiPrefs = load();
  private subs: ((p: UiPrefs) => void)[] = [];
  get scale(): number { return this.v.scale; }
  get contrast(): boolean { return this.v.contrast; }
  get marker(): boolean { return this.v.marker; }
  get captions(): boolean { return this.v.captions; }
  get all(): UiPrefs { return { ...this.v }; }
  set(p: Partial<UiPrefs>): void {
    this.v = { ...this.v, ...p };
    this.v.scale = Math.min(1.6, Math.max(0.85, this.v.scale || 1));
    try { localStorage.setItem(KEY, JSON.stringify(this.v)); } catch { /* fine */ }
    this.apply();
    for (const s of this.subs) s(this.all);
  }
  onChange(cb: (p: UiPrefs) => void): void { this.subs.push(cb); }
  apply(): void {
    if (typeof document === 'undefined') return;
    const r = document.documentElement;
    r.style.setProperty('--ui-scale', String(this.v.scale));
    r.classList.toggle('ui-contrast', this.v.contrast);
  }
}
export const uiPrefs = new Prefs();

let mounted = false;
/** the fonts, tokens and accessibility classes (once) */
export function ensureUiType(): void {
  if (mounted || typeof document === 'undefined') return;
  mounted = true;
  const st = document.createElement('style');
  st.id = 'ui-type';
  st.textContent = CSS;
  document.head.prepend(st);
  uiPrefs.apply();
  // start the download now (the first words should not flash in a fallback face)
  try {
    const fs = (document as unknown as { fonts?: { load(spec: string): Promise<unknown> } }).fonts;
    void fs?.load(`20px Fraunces`); void fs?.load(`italic 20px Fraunces`);
  } catch { /* fine */ }
  // URL switches for testing and players who know: ?uiscale=1.3, ?contrast
  try {
    const q = new URLSearchParams(location.search);
    if (q.has('uiscale')) uiPrefs.set({ scale: Number(q.get('uiscale')) || 1 });
    if (q.has('contrast')) uiPrefs.set({ contrast: q.get('contrast') !== '0' });
  } catch { /* fine */ }
}

/** a small settings block (text size, high contrast, objective marker, captions) for a menu to append */
export function uiSettingsPanel(): HTMLElement {
  ensureUiType();
  const el = document.createElement('div');
  el.className = 'ui-serif';
  el.style.cssText = 'display:grid;grid-template-columns:auto auto;gap:8px 16px;align-items:center;color:var(--ui-ink);font-size:15px';
  const row = (label: string, input: HTMLElement) => { const l = document.createElement('span'); l.textContent = label; el.append(l, input); };
  const size = document.createElement('select');
  for (const [v, t] of [[0.9, 'Small'], [1, 'Normal'], [1.2, 'Large'], [1.4, 'Larger']] as [number, string][]) {
    const o = document.createElement('option'); o.value = String(v); o.textContent = t; if (Math.abs(uiPrefs.scale - v) < 0.05) o.selected = true; size.append(o);
  }
  size.onchange = () => uiPrefs.set({ scale: Number(size.value) });
  const box = (k: 'contrast' | 'marker' | 'captions') => {
    const c = document.createElement('input'); c.type = 'checkbox'; c.checked = uiPrefs[k];
    c.onchange = () => uiPrefs.set({ [k]: c.checked } as Partial<UiPrefs>);
    return c;
  };
  row('Text size', size);
  row('High contrast text', box('contrast'));
  row('Objective marker', box('marker'));
  row('Name speakers in captions', box('captions'));
  return el;
}
