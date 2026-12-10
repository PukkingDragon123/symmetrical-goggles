// Pause: when the mouse is released the world holds its breath and you take your field notebook out of your coat
// (r8b-story: src/ui/diegetic/notebook.ts, a 3D book in the hands; the world behind it goes soft). The settings are
// written in it; its tabs turn to your notes (the objectives), the keys, and leaving. Click off the page (or Esc
// back, or "Back to the bush") to continue. Without a game view (the menu, a test page) the small dark card of
// round 8 stands in. Settings persist locally.
import { uiSettingsPanel, ensureUiType, uiPrefs } from './type'; // r8-story
import { input } from '../core/input';
import { audio } from '../audio/audio';
import { motionBlur, setMotionBlur, look, pixelSizeFor, setPixelSize } from '../game/quality'; // r9-look: pixel size
import { paint, setPaintLook, setPaintPixel } from '../gfx/paint'; // r13-look: the painted look toggle, the art pixel
import { crunch, setCrunch, CRUNCH_LEVELS, type CrunchLevel } from '../gfx/crunch'; // r7-look
import { FieldNotebook, type NoteHost, type NoteTab } from './diegetic/notebook'; // r8b-story
import { objectiveUI } from './objective';
import { writeSave } from '../game/save';
import { installDiegetic, diegetic } from './diegetic'; // r8b-story
import { precompile } from '../boot/precompile'; // r8b-story
import { mattePass } from '../gfx/matte'; // r8b-story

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
  opacity: 0; pointer-events: none; transition: opacity .6s var(--ui-ease), transform .8s var(--ui-ease-out); /* r13-fonts: no blur */
  font-family: var(--ui-serif); font-size: calc(12.5 * var(--ui-u)); color: var(--ui-ink); -webkit-font-smoothing: none; scrollbar-width: none; } /* r13-fonts */
#pause::before { content: ''; position: absolute; inset: calc(7 * var(--ui-u)); border: 1px solid rgba(232,225,209,.08); pointer-events: none; }
#pause::after { content: ''; position: absolute; inset: 0; background: var(--ui-grain); opacity: .06; mix-blend-mode: screen; pointer-events: none; }
#pause.on { opacity: 1; pointer-events: auto; transform: translate(-50%, -50%); }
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
#pause.nb3d { display: none; }
/* r8b-story: while the notebook is up the world goes soft behind it (the renderer's defocus: the hands and the book
   stay sharp) and a little darker at the edges; the veil is clear and only takes the mouse for the pages */
#pause-veil { position: fixed; inset: 0; z-index: 40; pointer-events: none; }
#pause-veil.on { pointer-events: auto; }
body.nb-up #hotbar, body.nb-up #hud-dot, body.nb-up .bobj, body.nb-up .bobjm, body.nb-up .ft.label { opacity: 0 !important; transition: opacity .35s; }
/* r9-story: a conversation's words wait under the book (a choice, the line being said, the subtitles): hidden while it is up, back as it was when it is put away */
body.nb-up #talk-choice, body.nb-up #talk-sub, body.nb-up #dg-sub, body.nb-up .cine__sub, body.nb-up .ft.speech, body.nb-up .ft.thought, body.nb-up .ft.toast, body.nb-up .cine-place { visibility: hidden !important; }
#pause-vig { position: fixed; inset: 0; z-index: 39; pointer-events: none; opacity: 0; transition: opacity .8s ease; background: radial-gradient(ellipse 75% 70% at 50% 52%, rgba(6,5,4,0) 55%, rgba(6,5,4,.55)); }
#pause-vig.on { opacity: 1; }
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
      <label>Painted look <input id="p-paint" type="checkbox"></label>
      <label>Art pixel <select id="p-ppx"><option value="0">Auto</option><option value="1">Off</option><option value="2">2x</option><option value="3">3x</option></select></label>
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
    q('p-paint').checked = paint.on; q('p-paint').addEventListener('input', () => setPaintLook(q('p-paint').checked)); // r13-look
    { const ps = this.el.querySelector('#p-ppx') as HTMLSelectElement; ps.value = String(paint.px); ps.addEventListener('change', () => setPaintPixel(Number(ps.value))); } // r13-look v2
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
    { const g = this.game(); if (g?.view) installDiegetic(g); } // r8b-story: slips and tags from the start
    (globalThis as { __pause?: Pause }).__pause = this; // r8b-story: tests open the notebook without the pointer
    setTimeout(this.tryWarm, 3000); // r8b-story
    document.addEventListener('pointerlockchange', () => this.set(!document.pointerLockElement && this.armed));
    void canvas;
    this.onChange(this.s);
  }

  /** only pause once the game has started (the menu runs unlocked) */
  armed = false;

  set(v: boolean): void {
    if (v === this.open && (!v || this.nb?.visible)) return;
    this.open = v;
    // r8b-story: the notebook when there is a game view to hold it in; the card otherwise
    const g = this.game();
    if (g && this.notebook3d(g)) {
      this.el?.classList.remove('on');
      if (v) this.raise(g); else this.lower();
      clearTimeout(this.audioT);
      if (v) this.audioT = window.setTimeout(() => audio.setPaused(this.open), 650); else audio.setPaused(false);
      return;
    }
    this.el?.classList.toggle('on', v);
    audio.setPaused(v);
  }

  // ---------------------------------------------------------------------------------------------- r8b-story: 3D
  private nb: FieldNotebook | null = null;
  private veil: HTMLDivElement | null = null;
  private vig: HTMLDivElement | null = null;
  private loopOn = false;
  private lastT = 0;
  private audioT = 0;
  private prevHeld: string | null = null;
  private holding = false;
  private readonly still = { speed: 0, sprint: false, crouch: false, breath: 0, shiver: 0, aimPitch: 0, swingCharge: 0 };
  private focus = 0;
  /** the notebook (tests, the contact sheet) */
  get notebook(): FieldNotebook | null { return this.nb; }
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  private game(): any { return (globalThis as { __game?: unknown }).__game ?? null; }
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  private notebook3d(g: any): boolean {
    if (!g?.view || !g?.viewCam || new URLSearchParams(location.search).has('cardpause')) return false;
    if (this.nb) return true;
    installDiegetic(g);
    this.nb = new FieldNotebook(this.host(g));
    g.view.add(this.nb.object);
    this.nb.onPutAway = () => this.letGo();
    this.el?.classList.add('nb3d');
    const veil = document.createElement('div'); veil.id = 'pause-veil';
    const vig = document.createElement('div'); vig.id = 'pause-vig';
    document.body.append(vig, veil);
    this.veil = veil; this.vig = vig;
    const ev = (kind: 'down' | 'move' | 'up') => (e: PointerEvent) => {
      if (!this.nb || !this.open) return;
      const r = (g.R?.gl?.domElement as HTMLCanvasElement | undefined)?.getBoundingClientRect() ?? { left: 0, top: 0, width: innerWidth, height: innerHeight };
      const x = ((e.clientX - r.left) / r.width) * 2 - 1, y = -((e.clientY - r.top) / r.height) * 2 + 1;
      const res = this.nb.pointer(kind, x, y, g.viewCam);
      veil.style.cursor = res.cursor;
      if (kind === 'down') { e.preventDefault(); try { veil.setPointerCapture(e.pointerId); } catch { /* fine */ } }
    };
    veil.addEventListener('pointerdown', ev('down'));
    veil.addEventListener('pointermove', ev('move'));
    veil.addEventListener('pointerup', ev('up'));
    veil.addEventListener('contextmenu', (e) => e.preventDefault());
    return true;
  }

  /** once the game is up: the notebook, the slips and the tag compiled ahead (in the background where the GPU can), so
   *  the first Esc, the first slip and the first prompt never wait on a shader */
  private warmed = false;
  private tryWarm = (): void => {
    if (this.warmed) return;
    const g = this.game();
    if (!g?.view || !g?.viewCam || !g?.R || !this.armed) { setTimeout(this.tryWarm, 2000); return; }
    if (!this.notebook3d(g) || !this.nb) return;
    this.warmed = true;
    const nb = this.nb, roots = [nb.object, ...diegetic.parts];
    nb.warmParts(true); diegetic.warmParts(true);
    try {
      for (const r of roots) { mattePass(r, 8, true); void precompile(g, r, g.viewCam, g.view); }
    } catch { /* it compiles on first show instead */ } finally { nb.warmParts(false); diegetic.warmParts(false); }
  };

  /** open at a tab (the objectives' "hold J" opens it at the notes) */
  openAt(tab: NoteTab): void { if (this.nb) this.nb.show(tab); }
  /** hold J: the notebook comes up at the notes while you keep walking (no pause, no veil); let go and it goes back */
  peek(on: boolean): void {
    const g = this.game();
    if (!g || this.open || !this.notebook3d(g)) return;
    if (on) { this.raise(g, false); this.nb!.show('notes'); } else this.nb?.hide();
  }

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  private raise(g: any, veil = true): void {
    const nb = this.nb!;
    // the hands take it, unless they are full (a log, the phone, the Book): then it is just there, in front of you
    const arms = g.arms, hands = g.hands;
    if (!this.holding && arms && !hands?.busy && g.mode === 'walk' && !['read', 'phone', 'book', 'log', 'two_hand', 'drag'].includes(arms.held)) {
      this.prevHeld = hands?.heldItem || null;
      try { arms.setHeld('read', nb.grip, { own: false }); this.holding = true; } catch { this.holding = false; }
    }
    nb.show(nb.visible ? nb.tab : 'notes');
    document.body.classList.add('nb-up');
    if (veil) { this.veil?.classList.add('on'); this.vig?.classList.add('on'); }
    if (!this.loopOn) { this.loopOn = true; this.lastT = performance.now(); requestAnimationFrame(this.loop); }
  }
  private lower(): void {
    this.nb?.hide();
    this.veil?.classList.remove('on'); this.vig?.classList.remove('on');
  }
  private letGo(): void {
    document.body.classList.remove('nb-up');
    const g = this.game();
    if (this.holding && g) {
      this.holding = false;
      try { if (g.hands) g.hands.equip(this.prevHeld); else g.arms?.setHeld('none'); } catch { g.arms?.setHeld?.('none'); }
    }
  }
  /** while the book is out: it moves on its own clock; while paused the hands follow it here (the game is stopped) */
  private loop = (now: number): void => {
    const dt = Math.min(0.05, Math.max(0, (now - this.lastT) / 1000)); this.lastT = now;
    const g = this.game(), nb = this.nb;
    if (!nb || !g) { this.loopOn = false; return; }
    if (g.R?.h) nb.screenH = g.R.h; if (g.viewCam?.fov) nb.fov = g.viewCam.fov; // r9-story: whole-pixel texels
    nb.update(dt);
    diegetic.root.visible = !(nb.visible && nb.up > 0.02); // r9-story: no slips or notes over the pages
    if (this.open && this.holding && g.arms) {
      this.still.aimPitch = g.player?.pitch ?? 0;
      try { g.arms.update(dt, this.still); } catch { /* the hands are not ready */ }
    }
    // the world behind the book goes soft as it comes up (paused only: a peek while walking keeps the world sharp)
    const want = this.open && nb.visible ? nb.up : 0;
    this.focus += (want - this.focus) * Math.min(1, dt * 6);
    if (g.R) g.R.defocus = this.focus < 0.01 ? 0 : this.focus;
    if (nb.visible) requestAnimationFrame(this.loop);
    else { this.loopOn = false; this.focus = 0; if (g.R) g.R.defocus = 0; diegetic.root.visible = true; }
  };

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  private host(g: any): NoteHost {
    const s = this.s;
    const qName = () => { try { return s.quality ?? localStorage.getItem('bushed.quality') ?? g.quality?.name ?? 'high'; } catch { return 'high'; } };
    return {
      get: (k) => {
        switch (k) {
          case 'sensitivity': return s.sensitivity; case 'volume': return s.volume; case 'shadows': return s.shadows;
          case 'quality': return qName(); case 'crunch': return crunch.level;
          case 'pixel': return look.pixelSize || pixelSizeFor(window.innerHeight); // r9-look: the Pixel size slider (2..5)
          case 'motionBlur': return motionBlur.on; case 'blurStrength': return motionBlur.strength;
          case 'uiScale': return uiPrefs.scale; case 'contrast': return uiPrefs.contrast; case 'marker': return uiPrefs.marker; case 'captions': return uiPrefs.captions;
          case 'face': return uiPrefs.face;
          case 'paintLook': return paint.on; // r13-look
        }
        return 0;
      },
      set: (k, v) => {
        switch (k) {
          case 'sensitivity': s.sensitivity = Number(v); break; case 'volume': s.volume = Number(v); break; case 'shadows': s.shadows = !!v; break;
          case 'quality': s.quality = String(v); break;
          case 'pixel': s.pixel = setPixelSize(Number(v)); break; // r9-look: saved, then onChange -> game.onResize()
          case 'crunch': setCrunch(v as CrunchLevel); return;
          case 'motionBlur': setMotionBlur({ on: !!v }); return; case 'blurStrength': setMotionBlur({ strength: Number(v) }); return;
          case 'uiScale': uiPrefs.set({ scale: Number(v) }); return;
          case 'contrast': case 'marker': case 'captions': uiPrefs.set({ [k]: !!v }); return;
          case 'face': uiPrefs.set({ face: String(v) }); return;
          case 'paintLook': setPaintLook(!!v); return; // r13-look
          default: return;
        }
        saveSettings(s); this.onChange(s);
      },
      act: (k) => {
        if (k === 'resume') { input.lock(); audio.unlock(); return; }
        if (k === 'save') { try { writeSave(g.save()); diegetic.slip('Written down. The day is saved.', 'note'); } catch { diegetic.slip('The pencil broke. Not saved.', 'note'); } return; }
        if (k === 'quit') { location.href = location.pathname; }
      },
      objective: () => objectiveUI.notes(),
      history: () => objectiveUI.history,
      day: () => g.day ?? 0,
      sfx: (k) => { try { g.sound?.(k === 'page' ? 'page_turn' : k === 'pencil' ? 'pencil_scribble' : 'paper_rustle', undefined, k === 'tick' ? 0.35 : 0.6); } catch { /* fine */ } },
    };
  }
}
