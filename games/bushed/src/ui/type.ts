// The words on screen, one voice: folk horror in high-res pixel art (r13-fonts). Objectives, captions, dialogue and
// menus in Pixel Operator; chapter cards in Jacquard blackletter; kickers and names in small pixel capitals; notes in a
// pixel bastarda hand. Muted bone ink on deep near-black, thin rules, and one accent, dried-blood red, for marks and
// names. Words arrive in a few stepped fades (never a blur), and on a dread beat a letter somewhere on screen may
// flicker once (uiFlicker). Nothing bounces.
//
//   ensureUiType()                 once (idempotent): @font-face, the :root tokens, the accessibility classes
//   uiPrefs.scale / contrast / marker / captions     persisted per viewer (localStorage), applied live
//   uiPrefs.set({ scale: 1.25 })   1 = default; 0.85 .. 1.6
//   uiSettingsPanel()              a small DOM block with those settings (for the pause menu)
//   uiFlicker()                    a dread beat: one letter of the words on screen gutters like a candle, once
//
// Sizes: layout spacing is in --ui-u (one CSS pixel at 1080p, scaled with the window and the Text size setting); TEXT
// sizes are whole multiples of each face's native em (--px, see PIXEL_CSS), so every font pixel lands on whole screen
// pixels.
// Accessibility: high contrast puts a solid plate behind words and pushes the ink to white; the marker can be
// turned off; captions name who is talking even off screen.

// r13-fonts: HIGH-RES PIXEL-ART TYPE, everywhere (owner, round 13: "always and only use high res pixel art fonts";
// replaces round 12's smooth Inter / Source Serif). The tokens below are the only font families the game names:
// every DOM rule and every canvas painter uses FONT.* (or the CSS variables --f-*), never a family of its own.
// The faces sit at whole multiples of their native pixel grid (--px device pixels per font pixel, from the window
// height and the Text size setting), unsmoothed, with hard one-pixel shadows; canvas text goes through
// src/ui/typeset.ts (thresholded masks, nearest sampling, snapped to whole pixels). Files and licences:
// public/assets/fonts (credited in CREDITS.md).
//
//   FONT.ui     Pixel Operator (CC0)          16 px em, caps 9   HUD, objectives, subtitles, menus, phone, inventory
//   FONT.bold   Pixel Operator Bold (CC0)     16 px em           (weight 700 of FONT.ui)
//   FONT.small  Pixel Operator 8 (CC0)         8 px em, caps 7   kickers, speaker names, key hints, fine print
//   FONT.title  Jacquard 24 (OFL)             43 px em, caps 25  chapter cards, title cards, big headings (blackletter)
//   FONT.head   Jacquard 12 (OFL)             21 px em, caps 12  section headings (pause, notebook, the Book)
//   FONT.hand   Jacquarda Bastarda 9 (OFL)    13 px em, caps 9   handwriting: notes, diaries, chalk, tape labels
//   FONT.type   Pixel Operator Mono (CC0)     16 px em, caps 9   typewriter: the radio log, typed papers, receipts
//   FONT.sign   Jersey 15 (OFL)               27 px em, caps 15  signs, labels, big numbers (Jersey 10/20/25 on canvas)
//   FONT.big    Jersey 25 (OFL)               41 px em, caps 25  the BUSHED wordmark, huge numbers
//   (every stack ends in BUSHED Glyphs, our CC0 pixel symbols: arrows, notes, hearts, stars, fractions)
//
//   cssFont('hand', 24, 600)       a CSS / canvas font string in a token's family (fillType maps the size to a step)
//   fontPx('ui', k)                a font string at the token's native em x k (whole pixels; for raw DOM text)
import { loadFaces, type TypeFace } from './typeset';
import { installSnap } from './pxsnap'; // r13-fonts

const GLYPHS = `'BUSHED Glyphs'`;
export const FONT = {
  ui: `'Pixel Operator', ${GLYPHS}`,
  bold: `'Pixel Operator', ${GLYPHS}`,
  small: `'Pixel Operator 8', 'Pixel Operator', ${GLYPHS}`,
  title: `'Jacquard 24', 'Jacquard 12', ${GLYPHS}`,
  head: `'Jacquard 12', ${GLYPHS}`,
  hand: `'Jacquarda Bastarda 9', ${GLYPHS}`,
  type: `'Pixel Operator Mono', ${GLYPHS}`,
  sign: `'Jersey 15', ${GLYPHS}`,
  big: `'Jersey 25', ${GLYPHS}`,
} as const;
export type FontToken = keyof typeof FONT;
/** each token's native em in px: a whole multiple of it puts every font pixel on whole screen pixels */
export const FONT_EM: Record<FontToken, number> = { ui: 16, bold: 16, small: 8, title: 43, head: 21, hand: 13, type: 16, sign: 27, big: 41 };
/** a CSS / canvas font string in a token's family at `px` (canvas: fillType / typeText pick the pixel step) */
export function cssFont(t: FontToken, px: number, weight: number | string = t === 'bold' ? 700 : 400): string { return `${weight} ${px}px ${FONT[t]}`; }
/** a font string at the token's native em x k (k whole: crisp) */
export function fontPx(t: FontToken, k = 1): string { return cssFont(t, FONT_EM[t] * k); }

// the old names (other modules read them): both are pixel stacks now
export const UI_SERIF = FONT.ui; // r13-fonts
export const UI_DISPLAY = FONT.ui; // r13-fonts

// r8b-story: THE FACE. The player's pick in the notebook's Font line sets the reading face (--ui-serif and uiFace() for
// canvas ink); r13-fonts: every choice is a high-res pixel face.
export const UI_FACE = 'Pixel Operator'; // r13-fonts
/** r13-fonts: the faces on offer (all pixel art). k: optical size next to Pixel Operator; em: native em; pix: the role in typeset.ts */
export const UI_FACES: { id: string; name: string; k: number; em: number; pix: TypeFace }[] = [
  { id: 'Pixel Operator', name: 'Pixel Operator', k: 1, em: 16, pix: 'ui' },
  { id: 'Pixel Operator Mono', name: 'Typewriter', k: 1, em: 16, pix: 'type' },
  { id: 'Jersey 10', name: 'Jersey', k: 1, em: 1400 / 75, pix: 'sign' },
  { id: 'Jacquarda Bastarda 9', name: 'Bastarda', k: 1, em: 13, pix: 'hand' },
];
/** the face in use (the player's pick, else UI_FACE), as a CSS / canvas font-family list */
export function uiFace(): string { return `'${uiPrefs.face}', ${GLYPHS}`; }
/** the face's optical size next to Pixel Operator (multiply canvas font sizes by it) */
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
.ui-serif { font-family: var(--ui-serif); }
.ui-display { font-family: var(--ui-display); }
.ui-kick { font-family: var(--ui-serif); text-transform: uppercase; letter-spacing: var(--ui-track); font-weight: 500; }
.ui-key { display: inline-flex; align-items: center; justify-content: center; min-width: 1.6em; height: 1.6em; padding: 0 .4em; box-sizing: border-box;
  border-radius: 1px; border: 1px solid var(--ui-hair); background: rgba(9,8,7,.5); color: var(--ui-ink);
  font: 500 .66em/1 var(--ui-serif); letter-spacing: .08em; text-transform: uppercase; box-shadow: 0 1px 6px rgba(0,0,0,.3); vertical-align: .08em; }
.ui-contrast .ui-key { background: #000; border-color: #fff; }
/* ink-bleed: words arrive soft and spread, then settle sharp (like ink taking to paper) */
@keyframes ui-bleed { 0% { opacity: 0; } 100% { opacity: 1; } } /* r13-fonts: no blur on letters */
.ui-bleed { animation: ui-bleed 1.1s var(--ui-ease) both; }
/* a dread beat: one letter gutters like a candle, once (uiFlicker) */
@keyframes ui-flk { 0%, 100% { opacity: 1; } 3% { opacity: .18; } 5% { opacity: .85; } 8% { opacity: .1; } 11% { opacity: 1; }
  52% { opacity: 1; } 53% { opacity: .35; } 55% { opacity: 1; } 81% { opacity: .55; } 82% { opacity: 1; } }
.ui-flk { animation: ui-flk 2.8s steps(1, end) 1; color: inherit; }
@media (prefers-reduced-motion: reduce) { .ui-bleed { animation-duration: .01s; } .ui-flk { animation: none; } }
/* the cinematics' words (src/game/cinematic/overlay.ts): subtitles, the title card, chapter cards, the skip ring */
body .cine, body .chcard { font-family: var(--ui-display); color: var(--ui-ink); }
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
body > div.ui-ring { color: var(--ui-ink) !important; text-shadow: var(--ui-shadow-soft) !important; } /* r13-fonts: the companions' ring (src/creatures/cryptids/companions.ts) */
body > div.ui-ring > div { border-radius: 0 !important; border: 1px solid var(--ui-hair) !important; padding: .35em .9em .4em !important; }
body > div.ui-ring > div[style*="rgba(20, 16, 12"] { background: rgba(9,8,7,.72) !important; }
body > div.ui-ring > div[style*="rgba(120, 90, 40"] { background: rgba(9,8,7,.86) !important; border-color: rgba(232,225,209,.7) !important; }
`;
// r13-fonts: THE PIXEL LAYER (after every other sheet, so it wins). Every word in the DOM is one of the FONT faces at a
// whole multiple of its native em: --px device pixels per font pixel (uiPx(): 1 at 720p, 2 at 1080p, 3 at 1440p, the
// Text size setting moves it a step), divided by the device pixel ratio so a font pixel is whole SCREEN pixels. No
// smoothing, no kerning, no faux bold or italic, no letter-spacing but whole font pixels, no blur; shadows are one
// hard font pixel. Roles: the body face everywhere by default, then titles, headings, hands and small print by class.
const PIXEL_CSS = `
:root.ui-px {
  --px: 2; --pxs: 1; --dpr: 1;
  --b: calc(1px * var(--px) / var(--dpr));
  --f-ui: ${FONT.ui}; --f-small: ${FONT.small}; --f-title: ${FONT.title}; --f-head: ${FONT.head}; --f-hand: ${FONT.hand};
  --f-type: ${FONT.type}; --f-sign: ${FONT.sign}; --f-big: ${FONT.big};
  --fs-ui: calc(16px * var(--px) / var(--dpr)); --lh-ui: calc(18px * var(--px) / var(--dpr));
  --fs-small: calc(8px * var(--px) / var(--dpr)); --lh-small: calc(10px * var(--px) / var(--dpr));
  --fs-head: calc(21px * var(--px) / var(--dpr)); --lh-head: calc(22px * var(--px) / var(--dpr));
  --fs-title: calc(43px * var(--px) / var(--dpr)); --lh-title: calc(44px * var(--px) / var(--dpr));
  --fs-hand: calc(13px * var(--px) / var(--dpr)); --lh-hand: calc(16px * var(--px) / var(--dpr));
  --fs-type: calc(16px * var(--px) / var(--dpr));
  --fs-sign: calc(27px * var(--px) / var(--dpr)); --lh-sign: calc(28px * var(--px) / var(--dpr));
  --fs-big: calc(41px * var(--px) / var(--dpr)); --lh-big: calc(42px * var(--px) / var(--dpr));
  --ui-serif: ${FONT.ui}; --ui-display: ${FONT.ui};
  --ui-track: 0em; --ui-grain: none; --ui-soft: normal; --ui-wonk: normal;
  --ui-shadow: 0 var(--b) 0 rgba(6,5,4,.92), var(--b) 0 0 rgba(6,5,4,.55), calc(-1 * var(--b)) 0 0 rgba(6,5,4,.55), 0 calc(-1 * var(--b)) 0 rgba(6,5,4,.4);
  --ui-shadow-soft: 0 var(--b) 0 rgba(6,5,4,.85);
}
:root.ui-px.ui-contrast { --ui-shadow: 0 var(--b) 0 #000, var(--b) 0 0 #000, calc(-1 * var(--b)) 0 0 #000, 0 calc(-1 * var(--b)) 0 #000; --ui-shadow-soft: var(--ui-shadow); }
/* the body face, at its grid, on every element (the roles below set the rest) */
/* (the loading screen, index.html, sets its own pixel type on its own scale: it stays out of these rules) */
:root.ui-px body *:not(canvas):not(svg):not(svg *):not(img):not(#bushed-loading *) {
  font-family: var(--f-ui) !important; font-size: var(--fs-ui) !important; line-height: var(--lh-ui) !important;
  font-style: normal !important; font-synthesis: none !important; font-kerning: none !important; font-optical-sizing: none !important;
  font-variation-settings: normal !important; font-feature-settings: normal !important; font-variant-numeric: normal !important;
  letter-spacing: 0 !important; word-spacing: 0 !important; text-rendering: optimizeSpeed !important;
  -webkit-font-smoothing: none !important; -moz-osx-font-smoothing: unset !important; font-smooth: never !important;
}
:root.ui-px body :is(b, strong) { font-weight: 700 !important; }
:root.ui-px body *:not(b):not(strong):not(#bushed-loading *) { font-weight: 400 !important; }
/* small print: kickers, speaker names, key caps, hints (Pixel Operator 8, capitals, one font pixel apart) */
:root.ui-px body :is(.ui-kick, .ui-key, .ui-small, .cine__who, .cine__tsub, .cine__skip, .chcard__k, #talk-sub .who, #talk-sub .hint,
  #talk-choice .ask, #talk-choice .opt .n, .ft .who, .ft.title .sub, .ft-mark .k, .ft-mark .h, .bobj__k, .bobjm, .bobjm *, #pause .kick,
  #scout-marks .m b, .ft.label .ln.alt) {
  font-family: var(--f-small) !important; font-size: var(--fs-small) !important; line-height: var(--lh-small) !important;
  letter-spacing: var(--b) !important; }
/* titles: Jacquard 24, blackletter (chapter cards, the cinematic title card, big floating titles, the pause card) */
:root.ui-px body :is(.chcard__t, .ft.title, .ui-title, .chcard__t *, #pause .ttl) {
  font-family: var(--f-title) !important; font-size: var(--fs-title) !important; line-height: var(--lh-title) !important; }
/* the wordmark (the cinematic title card's BUSHED): Jersey 25, blackletter capitals do not read */
:root.ui-px body :is(.cine__name, .cine__name *, .ui-big) {
  font-family: var(--f-big) !important; font-size: var(--fs-big) !important; line-height: var(--lh-big) !important; }
/* headings: Jacquard 12 */
:root.ui-px body :is(.ui-head, .bobj.is-chapter .bobj__t) {
  font-family: var(--f-head) !important; font-size: var(--fs-head) !important; line-height: var(--lh-head) !important; }
/* the hand: Jacquarda Bastarda (written words: a chapter card's epigraph, the porch menu's line, notes in the DOM) */
:root.ui-px body :is(.ui-hand, .chcard__s, .cine__th, .ft-mark .s, .ui-hand *) {
  font-family: var(--f-hand) !important; font-size: var(--fs-hand) !important; line-height: var(--lh-hand) !important; }
:root.ui-px body :is(.ui-type, .ui-type *) { font-family: var(--f-type) !important; }
:root.ui-px body :is(.ui-sign, .ui-sign *) { font-family: var(--f-sign) !important; font-size: var(--fs-sign) !important; line-height: var(--lh-sign) !important; }
/* words over the picture: hard pixel shadows (no blur) */
:root.ui-px body :is(.ft, .bobj, .bobjm, #talk-sub, #talk-sub *, #talk-choice, .cine__sub, .cine__title, .chcard__in, .ft-mark, #scout-marks .m) {
  text-shadow: var(--ui-shadow) !important; }
:root.ui-px body #talk-sub .line .rest { text-shadow: none !important; }
/* no blur on letters: the ink-bleed arrives in four steps of opacity instead */
@keyframes ui-bleed { 0% { opacity: 0; } 100% { opacity: 1; } }
:root.ui-px body :is(.ui-bleed, .cine__sub .w, .cine__name .l, .chcard__t .l, .bobj__t) { animation-timing-function: steps(4, end) !important; }
:root.ui-px body :is(.ft, .ft *, .bobj, .bobj *, #talk-sub, #talk-sub *, .ft-mark, .ft-mark *, .cine__sub, .cine__sub *, .chcard__t .l, .cine__name .l, #pause, #pause *, #talk-choice, #talk-choice *) {
  filter: none !important; }
:root.ui-px body .ft.title { letter-spacing: 0 !important; }
:root.ui-px body .cine__name { letter-spacing: var(--b) !important; margin-right: 0 !important; }
:root.ui-px body .ui-key { min-width: calc(12px * var(--px) / var(--dpr)); height: calc(12px * var(--px) / var(--dpr)); padding: 0 calc(2px * var(--px) / var(--dpr));
  border-radius: 0 !important; border-width: var(--b); text-transform: uppercase; vertical-align: 0; box-shadow: none; }
:root.ui-px canvas.ui-pixelated, :root.ui-px .ui-pixelated canvas { image-rendering: pixelated; }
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
    r.style.setProperty('--ui-serif', uiFace()); r.style.setProperty('--ui-display', UI_DISPLAY); // r13-fonts: pixel stacks
    r.style.setProperty('--f-ui', uiFace()); // r13-fonts: the player's reading face drives the body face, at its own em
    const f = UI_FACES.find((x) => x.id === this.face) ?? UI_FACES[0];
    r.style.setProperty('--fs-ui', `calc(${+f.em.toFixed(4)}px * var(--px) / var(--dpr))`);
    r.style.setProperty('--lh-ui', `calc(${f.em < 14 ? Math.round(f.em) + 3 : Math.round(f.em) + 2}px * var(--px) / var(--dpr))`);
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
  // r13-fonts: the pixel layer after the rest (it wins), the class, and the whole-number scale from the window
  const tl = document.createElement('style'); tl.id = 'ui-pixel'; tl.textContent = PIXEL_CSS; document.head.appendChild(tl);
  document.documentElement.classList.add('ui-px');
  installSnap(); // r13-fonts: DOM text lines start on whole device pixels (src/ui/pxsnap.ts)
  const scale = () => {
    const r = document.documentElement.style, P = uiPx();
    r.setProperty('--px', String(P)); r.setProperty('--pxs', String(Math.max(1, P - 1)));
    r.setProperty('--dpr', String(typeof devicePixelRatio === 'number' && devicePixelRatio > 0 ? devicePixelRatio : 1));
  };
  addEventListener('resize', scale); uiPrefs.onChange(scale); scale();
  try { matchMedia(`(resolution: ${typeof devicePixelRatio === 'number' ? devicePixelRatio : 1}dppx)`).addEventListener('change', scale); } catch { /* fine */ }
  uiPrefs.apply();
  // start the download now (the first words should not flash in a fallback face)
  try {
    const fs = (document as unknown as { fonts?: { load(spec: string): Promise<unknown> } }).fonts;
    void loadFaces(); // r13-fonts: the pixel faces (canvas and DOM)
    void fs?.load(`16px 'Pixel Operator'`);
  } catch { /* fine */ }
  // URL switches for testing and players who know: ?uiscale=1.3, ?contrast
  try {
    const q = new URLSearchParams(location.search);
    if (q.has('uiscale')) uiPrefs.set({ scale: Number(q.get('uiscale')) || 1 });
    if (q.has('contrast')) uiPrefs.set({ contrast: q.get('contrast') !== '0' });
    if (q.has('font')) uiPrefs.set({ face: q.get('font') ?? undefined }); // r8b-story: ?font=Kings
  } catch { /* fine */ }
}

/** r13-fonts: the UI's pixel scale: how many SCREEN pixels one font pixel covers, a whole number from the window's
 *  height in device pixels (1 at 720p-800p, 2 at 900p-1200p, 3 at 1440p, 4 at 2160p); the Text size setting moves it a
 *  step (S -1, L +1, XL +2). CSS sizes divide it by devicePixelRatio (--dpr). */
export function uiPx(): number {
  const dpr = typeof devicePixelRatio === 'number' && devicePixelRatio > 0 ? devicePixelRatio : 1;
  const h = (typeof innerHeight === 'number' ? innerHeight : 720) * dpr;
  const k = Math.max(1, Math.round(h / 540)), s = uiPrefs.scale;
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
