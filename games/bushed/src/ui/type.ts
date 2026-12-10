// The words on screen, one voice: an old-money hotel crossed with folk horror. Titles, objectives, captions and
// dialogue are set in a high-contrast display serif (Cormorant Garamond); body text, prompts and toasts in a quiet
// book serif (EB Garamond); kickers in spaced capitals. Muted bone ink on deep near-black, thin hairline rules, and
// one accent, dried-blood red, for marks and names. Words arrive with a slow ink-bleed (blur to sharp), cards carry a
// faint grain, and on a dread beat a letter somewhere on screen may flicker once (uiFlicker). Nothing bounces.
//
//   ensureUiType()                 once (idempotent): @font-face, the :root tokens, the accessibility classes
//   uiPrefs.scale / contrast / marker / captions     persisted per viewer (localStorage), applied live
//   uiPrefs.set({ scale: 1.25 })   1 = default; 0.85 .. 1.6
//   uiSettingsPanel()              a small DOM block with those settings (for the pause menu)
//   uiFlicker()                    a dread beat: one letter of the words on screen gutters like a candle, once
//
// Sizes: every text size is a multiple of --ui-u, one CSS pixel at 1080p that scales with the window height
// (0.9 px at 768p and below, 1.4 px at most) and with the text-size setting (--ui-scale). The sizes themselves are
// small (a 1080p objective line is 18u): the UI should sit in the corner of the eye, not on the picture.
// Accessibility: high contrast puts a solid plate behind words and pushes the ink to white; the marker can be
// turned off; captions name who is talking even off screen.

// r12-fonts: real typefaces (owner, round 12: "normal, professional fonts only, nothing pixel"). Inter for the
// interface (HUD, subtitles, menus, prompts), Source Serif 4 for titles and chapter cards, both SIL OFL from Google
// Fonts (public/assets/fonts/*.woff2, credited in CREDITS.md; loaded by src/ui/typeset.ts). Antialiased, kerned.
import { loadFaces, familyStack, type TypeFace } from './typeset'; // r12-fonts

export const UI_SERIF = familyStack('Inter'); // r12-fonts: the text face (the name is historical)
export const UI_DISPLAY = familyStack('Source Serif 4');

// r8b-story: THE FACE. One font sets the words on screen (--ui-serif / --ui-sans, and uiFace() for canvas ink): the
// player's pick in the notebook's Font line wins over it.
export const UI_FACE = 'Inter'; // r12-fonts
/** r12-fonts: the faces on offer (all real, OFL). k: optical size next to Inter; pix: the face's role in typeset.ts */
export const UI_FACES: { id: string; name: string; k: number; em: number; pix: TypeFace }[] = [
  { id: 'Inter', name: 'Inter', k: 1, em: 16, pix: 'ui' },
  { id: 'Source Serif 4', name: 'Source Serif', k: 1.06, em: 16, pix: 'serif' },
  { id: 'Overpass', name: 'Overpass', k: 1.02, em: 16, pix: 'sign' },
];
/** the face in use (the player's pick, else UI_FACE), as a CSS / canvas font-family list */
export function uiFace(): string { return familyStack(uiPrefs.face); }
/** the face's optical size next to Inter (multiply canvas font sizes by it) */
export function uiFaceK(): number { const f = UI_FACES.find((x) => x.id === uiPrefs.face); return f ? f.k : 1; }
/** the typeset.ts role of the face in use */
export function uiPix(): { face: TypeFace; k: number; em: number } { const f = UI_FACES.find((x) => x.id === uiPrefs.face) ?? UI_FACES[0]; return { face: f.pix, k: f.k, em: f.em }; }

/** faint film grain as a tile (feTurbulence), for the backs of cards */
const GRAIN = `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 .92 0 0 0 0 .89 0 0 0 0 .82 0 0 0 .55 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>")`;

const CSS = `
:root {
  --ui-serif: ${UI_SERIF};
  --ui-display: ${UI_DISPLAY};
  --ui-scale: 1;
  --ui-u: calc(var(--ui-scale) * clamp(0.9px, 0.5px + 100vh / 2160, 1.4px));
  --ui-ink: #e8e1d1;
  --ui-ink-2: rgba(232, 225, 209, .7);
  --ui-ink-3: rgba(232, 225, 209, .46);
  --ui-hair: rgba(232, 225, 209, .24);
  --ui-accent: #9a3326;
  --ui-accent-ink: #bf5a48;
  --ui-brass: var(--ui-accent-ink);
  --ui-brass-2: rgba(191, 90, 72, .8);
  --ui-ember: #c9703f;
  --ui-night: rgba(9, 8, 7, .74);
  --ui-plate: transparent;
  --ui-grain: ${GRAIN};
  --ui-shadow: 0 0 1px rgba(0,0,0,.55), 0 1px 2px rgba(0,0,0,.65), 0 0 10px rgba(0,0,0,.5), 0 2px 22px rgba(0,0,0,.35);
  --ui-shadow-soft: 0 0 1px rgba(0,0,0,.5), 0 1px 2px rgba(0,0,0,.55), 0 0 10px rgba(0,0,0,.35);
  --ui-ease: cubic-bezier(.22,.61,.36,1);
  --ui-ease-out: cubic-bezier(.16,1,.3,1);
  --ui-soft: normal;
  --ui-wonk: normal;
  --ui-track: .32em;
}
:root.ui-contrast {
  --ui-ink: #ffffff; --ui-ink-2: rgba(255,255,255,.92); --ui-ink-3: rgba(255,255,255,.8); --ui-hair: rgba(255,255,255,.6);
  --ui-accent: #ff8a70; --ui-accent-ink: #ffa38c; --ui-brass: #ffa38c; --ui-brass-2: #ffa38c; --ui-plate: rgba(0,0,0,.8);
  --ui-shadow: 0 1px 0 #000, 0 0 3px #000, 0 2px 8px rgba(0,0,0,.9);
}
.ui-serif { font-family: var(--ui-serif); font-kerning: normal; font-feature-settings: "kern", "liga", "onum";
  -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility; }
.ui-display { font-family: var(--ui-display); font-kerning: normal; -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility; }
.ui-kick { font-family: var(--ui-serif); text-transform: uppercase; letter-spacing: var(--ui-track); font-weight: 500; }
.ui-key { display: inline-flex; align-items: center; justify-content: center; min-width: 1.6em; height: 1.6em; padding: 0 .4em; box-sizing: border-box;
  border-radius: 1px; border: 1px solid var(--ui-hair); background: rgba(9,8,7,.5); color: var(--ui-ink);
  font: 500 .66em/1 var(--ui-serif); letter-spacing: .08em; text-transform: uppercase; box-shadow: 0 1px 6px rgba(0,0,0,.3); vertical-align: .08em; }
.ui-contrast .ui-key { background: #000; border-color: #fff; }
/* ink-bleed: words arrive soft and spread, then settle sharp (like ink taking to paper) */
@keyframes ui-bleed { 0% { opacity: 0; filter: blur(4px); } 45% { opacity: .7; filter: blur(1.2px); } 100% { opacity: 1; filter: blur(0); } }
.ui-bleed { animation: ui-bleed 1.1s var(--ui-ease) both; }
/* a dread beat: one letter gutters like a candle, once (uiFlicker) */
@keyframes ui-flk { 0%, 100% { opacity: 1; } 3% { opacity: .18; } 5% { opacity: .85; } 8% { opacity: .1; } 11% { opacity: 1; }
  52% { opacity: 1; } 53% { opacity: .35; } 55% { opacity: 1; } 81% { opacity: .55; } 82% { opacity: 1; } }
.ui-flk { animation: ui-flk 2.8s steps(1, end) 1; color: inherit; }
@media (prefers-reduced-motion: reduce) { .ui-bleed { animation-duration: .01s; } .ui-flk { animation: none; } }
/* the cinematics' words (src/game/cinematic/overlay.ts): subtitles, the title card, chapter cards, the skip ring */
body .cine, body .chcard { font-family: var(--ui-display); -webkit-font-smoothing: antialiased; color: var(--ui-ink); }
body .cine__sub { text-shadow: var(--ui-shadow); letter-spacing: .01em; font-weight: 600; line-height: 1.3;
  font-size: max(12px, min(calc(21 * var(--ui-u)), calc(var(--bar, 12.5vh) * .32))); } /* r8-story: two lines fit the bar in a small window */
body .cine__sub .w { transform: none; animation-name: ui-bleed; animation-duration: 1s; }
body .cine__who { font-family: var(--ui-serif); font-variant: normal; text-transform: uppercase; letter-spacing: var(--ui-track); font-size: max(9px, calc(9.5 * var(--ui-u))); font-weight: 500;
  color: var(--ui-accent-ink); opacity: .95; margin-bottom: .55em; }
body .cine__name { font-weight: 300; font-size: clamp(40px, 5.2vw, 104px); color: #ebe4d4; text-shadow: 0 0 30px rgba(0,0,0,.6); }
body .cine__name .l { animation-name: ui-bleed; animation-duration: 1.8s; }
body .cine__hair { height: 1px; width: min(18vw, 200px); background: linear-gradient(90deg, transparent, var(--ui-accent) 30%, var(--ui-accent) 70%, transparent); }
body .cine__tsub { font-family: var(--ui-serif); font-size: max(9px, calc(10.5 * var(--ui-u))); letter-spacing: .42em; color: var(--ui-ink-2); }
body .cine__skip { font-family: var(--ui-serif); font-size: max(9px, calc(9.5 * var(--ui-u))); letter-spacing: var(--ui-track); color: var(--ui-ink-2); }
body .cine__skip svg { width: calc(22 * var(--ui-u)); height: calc(22 * var(--ui-u)); }
body .cine__skip circle { stroke-width: 1.2; } body .cine__skip .bg { stroke: var(--ui-hair); } body .cine__skip .fg { stroke: var(--ui-ink); }
body .chcard::before { background: radial-gradient(50% 36% at 50% 46%, rgba(6,5,4,.72) 0%, rgba(6,5,4,.4) 55%, rgba(6,5,4,0) 100%); }
body .chcard::after { content: ''; position: absolute; inset: 0; background: var(--ui-grain); opacity: .07; mix-blend-mode: screen;
  -webkit-mask: radial-gradient(50% 36% at 50% 46%, #000, transparent); mask: radial-gradient(50% 36% at 50% 46%, #000, transparent); }
body .chcard__in { text-shadow: 0 0 18px rgba(0,0,0,.55), 0 1px 1px rgba(0,0,0,.6); z-index: 1; }
body .chcard__k { font-family: var(--ui-serif); font-size: max(9px, calc(10 * var(--ui-u))); letter-spacing: .46em; margin-right: -.46em; font-weight: 500; color: var(--ui-ink-2); }
body .chcard__hair { width: calc(64 * var(--ui-u)); margin: calc(14 * var(--ui-u)) auto calc(12 * var(--ui-u)); background: var(--ui-accent); opacity: .9; }
body .chcard__t { font-weight: 400; font-size: calc(46 * var(--ui-u)); letter-spacing: .04em; line-height: 1.05; color: #ece5d5; }
body .chcard.is-in .chcard__t .l { animation-name: ui-bleed; animation-duration: 1.6s; animation-timing-function: var(--ui-ease); animation-delay: calc(.6s + min(var(--i), 40) * 55ms); }
body .chcard__s { font-family: var(--ui-display); font-style: italic; font-weight: 600; font-size: calc(16 * var(--ui-u)); color: var(--ui-ink-2); max-width: min(64vw, calc(460 * var(--ui-u))); margin-top: .8em; letter-spacing: .01em; }
/* the cryptids' on-screen words (src/creatures/cryptids/marks.ts scout marks, companions.ts radial) in the same voice */
body #scout-marks .m { font-family: var(--ui-serif); font-weight: 500; font-size: max(11px, calc(12 * var(--ui-u))); letter-spacing: .02em; color: var(--ui-ink); text-shadow: var(--ui-shadow); }
body #scout-marks .m b { font-size: .78em; font-weight: 500; letter-spacing: .24em; text-transform: uppercase; opacity: .75; margin-top: .2em; }
body #scout-marks .m i { width: 6px; height: 6px; border-width: 1px; margin-top: 4px; }
body #scout-marks .m.cache { color: #e2d3ad; } body #scout-marks .m.cryptid { color: #cbd6b8; }
body > div[style*="PatrickHand"] { font: 500 max(11.5px, calc(12.5 * var(--ui-u)))/1.3 var(--ui-serif) !important; color: var(--ui-ink) !important; text-shadow: var(--ui-shadow-soft) !important; }
body > div[style*="PatrickHand"] > div { border-radius: 1px !important; border: 1px solid var(--ui-hair) !important; padding: .35em .9em .4em !important; letter-spacing: .02em; }
body > div[style*="PatrickHand"] > div[style*="rgba(20, 16, 12"] { background: rgba(9,8,7,.72) !important; }
body > div[style*="PatrickHand"] > div[style*="rgba(120, 90, 40"] { background: rgba(9,8,7,.86) !important; border-color: rgba(232,225,209,.7) !important; box-shadow: 0 0 10px rgba(232,225,209,.18); }
`;
// r12-fonts: the type layer (replaces r9's pixel layer). Inter for every word on screen, set by size steps of --ui-u
// (one CSS px at 1080p, scaled with the window and the Text size setting), tight tracking on capitals, a soft shadow
// (not a plate) where words sit on the picture; Source Serif 4 for the big titles and chapter cards.
const TYPE_CSS = `
:root {
  --ui-sans: ${UI_SERIF};
  --ui-px: 2;
}
body .cine, body .chcard, body #talk-sub, body .ft, body .bobj, body .ui-serif, body .ui-kick, body .ui-key, body #scout-marks .m,
body .cine__sub, body .cine__who, body .cine__tsub, body .cine__skip, body .chcard__k, body .chcard__s {
  font-family: var(--ui-serif); font-kerning: normal; font-optical-sizing: auto; -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility; }
body .cine__name, body .chcard__t, body .ui-title, body .ui-display { font-family: var(--ui-display); font-optical-sizing: auto; letter-spacing: -.005em; }
body .cine__name { font-weight: 600; letter-spacing: .01em; }
body .chcard__t { font-weight: 600; }
body .cine__sub { font-weight: 500; letter-spacing: 0; line-height: 1.35; }
body .chcard__s { font-family: var(--ui-display); font-style: italic; font-weight: 400; }
body .cine__who, body .chcard__k, body .ui-kick { font-weight: 650; letter-spacing: .14em; }
body .ui-key { font-weight: 600; letter-spacing: .02em; border-radius: 3px; }
`;
export interface UiPrefs { scale: number; contrast: boolean; marker: boolean; captions: boolean; face?: string }
const KEY = 'bushed.ui';
const DEF: UiPrefs = { scale: 1, contrast: false, marker: false, captions: true }; // r9-story: near-zero HUD: the objective marker is off until you ask for it (notebook, Settings)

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
  private loadedFace = '';
  get scale(): number { return this.v.scale; }
  get contrast(): boolean { return this.v.contrast; }
  get marker(): boolean { return this.v.marker; }
  get captions(): boolean { return this.v.captions; }
  /** r8b-story: the face (UI_FACE unless the player picked one) */
  get face(): string { const f = this.v.face; return f && UI_FACES.some((x) => x.id === f) ? f : UI_FACE; }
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
    // r8b-story: the face drives the display stack (and loads; canvas ink repaints on onChange once it is in)
    r.style.setProperty('--ui-serif', uiFace()); r.style.setProperty('--ui-display', UI_DISPLAY); // r12-fonts
    try { void document.fonts?.load(`20px '${this.face}'`).then(() => { if (this.loadedFace !== this.face) { this.loadedFace = this.face; for (const s of this.subs) s(this.all); } }); } catch { /* fine */ }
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
  // r12-fonts: the type layer after the rest (it wins); --px stays as a UI size step for the few layouts that use it
  const tl = document.createElement('style'); tl.id = 'ui-typeset'; tl.textContent = TYPE_CSS; document.head.appendChild(tl);
  const scale = () => document.documentElement.style.setProperty('--px', String(uiPx()));
  addEventListener('resize', scale); uiPrefs.onChange(scale); scale();
  uiPrefs.apply();
  // start the download now (the first words should not flash in a fallback face)
  try {
    const fs = (document as unknown as { fonts?: { load(spec: string): Promise<unknown> } }).fonts;
    void loadFaces(); // r12-fonts: Inter, Source Serif 4 ... (canvas and DOM)
    void fs?.load(`16px Inter`);
  } catch { /* fine */ }
  // URL switches for testing and players who know: ?uiscale=1.3, ?contrast
  try {
    const q = new URLSearchParams(location.search);
    if (q.has('uiscale')) uiPrefs.set({ scale: Number(q.get('uiscale')) || 1 });
    if (q.has('contrast')) uiPrefs.set({ contrast: q.get('contrast') !== '0' });
    if (q.has('font')) uiPrefs.set({ face: q.get('font') ?? undefined }); // r8b-story: ?font=Kings
  } catch { /* fine */ }
}

/** r9-story: the UI's size step, a whole number (r12-fonts: no longer a pixel grid). 2 at 720p, 3 at 1080p, 4 at 1440p; the
 *  Text size setting moves it a step (S -1, L +1, XL +2) */
export function uiPx(): number {
  const h = typeof innerHeight === 'number' ? innerHeight : 720;
  const k = Math.max(1, Math.floor((h + 60) / 360)), s = uiPrefs.scale;
  return Math.max(1, Math.min(8, k + (s < 0.95 ? -1 : s >= 1.35 ? 2 : s >= 1.1 ? 1 : 0)));
}

/** a small settings block (text size, high contrast, objective marker, captions) for a menu to append */
export function uiSettingsPanel(): HTMLElement {
  ensureUiType();
  const el = document.createElement('div');
  el.className = 'ui-serif ui-prefs';
  el.style.cssText = 'display:grid;grid-template-columns:1fr auto;gap:calc(7 * var(--ui-u)) calc(16 * var(--ui-u));align-items:center;color:var(--ui-ink);font-size:calc(13 * var(--ui-u))';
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

/**
 * a dread beat: somewhere in the words on screen (the objective, a thought, a toast, a subtitle) one letter gutters
 * like a candle, once, and steadies. Rare by design: call it on the beat, not on a timer. No-op with reduced motion.
 */
export function uiFlicker(): void {
  if (typeof document === 'undefined') return;
  try { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return; } catch { /* fine */ }
  const els = [...document.querySelectorAll<HTMLElement>('.bobj.is-on .bobj__t, .ft.thought.in, .ft.toast.in .tx, #talk-sub .line, .cine__sub.is-on, .ft.speech')]
    .filter((e) => e.offsetParent !== null || getComputedStyle(e).position === 'fixed');
  if (!els.length) return;
  const el = els[(Math.random() * els.length) | 0];
  // a text node with a letter in it
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const nodes: Text[] = [];
  for (let n = walker.nextNode(); n; n = walker.nextNode()) if (/\p{L}/u.test(n.nodeValue ?? '') && !n.parentElement?.closest('.ui-flk')) nodes.push(n as Text);
  if (!nodes.length) return;
  const tn = nodes[(Math.random() * nodes.length) | 0];
  const txt = tn.nodeValue!;
  const idx: number[] = [];
  for (let i = 0; i < txt.length; i++) if (/\p{L}/u.test(txt[i])) idx.push(i);
  const i = idx[(Math.random() * idx.length) | 0];
  const after = tn.splitText(i);
  after.splitText(1);
  const sp = document.createElement('span');
  sp.className = 'ui-flk';
  after.replaceWith(sp);
  sp.append(after);
  setTimeout(() => {
    if (!sp.isConnected) return;
    const p = sp.parentNode!;
    sp.replaceWith(...sp.childNodes);
    p.normalize();
  }, 3000);
}
