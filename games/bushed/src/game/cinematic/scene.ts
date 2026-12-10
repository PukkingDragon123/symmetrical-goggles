// r13-opening: the cutscene runner. A scene takes the camera from the player's own eyes (a blend, not a jump), plays
// authored shots on the CineCam (camera.ts) under the letterbox (overlay.ts), lets you hold Space / Esc to skip, and
// gives the camera back looking where the last shot looked, so play resumes without a swing. Short scenes punctuate
// play; most of the night is played.
//
//   const skipped = await cutscene(game, d, 'arrive', async (s) => {
//     await s.shot(still(a, b), 3, { lens: { mm: 35 }, handheld: 0.4 });     // false once skipped: just carry on
//     s.say('Kid.', 'Pépère', 3);                                           // subtitles in the pixel UI face (r13-fonts)
//     await s.audio(cue.stinger('swell', { secs: 2 }));                     // cut on the sound
//     s.cam.shake(1); s.flash(); s.dof({ x: 0.5, y: 0.45 });
//   }, { blendIn: 0.8, blendOut: 1, onSkip: () => putTheWorldInItsEndState() });
//
//   await lookToward(game, d, point, 0.7)        a head turn during play (the camera stays the player's)
//   holdSkip(game)                               the hold-to-skip state on its own (opening.ts has its own copy)
//   env.rain(game, 0.8, 10) / env.lightning(game) / env.night(game, true)   the weather through game.home (r13-night)
//                                                with a fallback on the game's own weather while that isn't installed
import * as THREE from 'three';
import type { Game } from '../game';
import type { Director } from '../director';
import { input } from '../../core/input';
import { hud } from '../../ui/hud';
import { CineCam, type ShotFn, type ShotOpts, easeInOut } from './camera';
import { cineUI } from './overlay';
import { homeInstalled } from '../../world/power/api';

export interface SceneOpts {
  /** the 2.39:1 bars (default true) */
  letterbox?: boolean;
  /** hold Space / Esc to skip (default true) */
  skippable?: boolean;
  /** seconds blending from the player's eyes into the first shot (0: a cut) */
  blendIn?: number;
  /** seconds blending back to the player's eyes at the end (0: a cut) */
  blendOut?: number;
  /** turn the player to look where the last shot looked before giving the camera back (default true) */
  matchLook?: boolean;
  /** the game mode to restore (default: whatever it was, 'walk' if that was 'cutscene') */
  restore?: Game['mode'];
  /** the world's end state when skipped (positions, flags), run before the hand-back */
  onSkip?: () => void | Promise<void>;
  /** a name for the log (window.__cineLog) */
  name?: string;
}

/** what scenes have played (tests, the storyboard): name, seconds, skipped */
export const cineLog: { name: string; secs: number; skipped: boolean }[] = [];
(globalThis as unknown as { __cineLog?: unknown }).__cineLog = cineLog;

/** hold Space / Esc to skip: the ring fills while held; skip() is true once it has filled */
export function holdSkip(holdSecs = 0.9): { tick(dt: number): boolean; readonly skipped: boolean; hide(): void } {
  let hold = 0, hint = 3, skipped = false;
  return {
    get skipped() { return skipped; },
    tick(dt: number) {
      const held = input.held('Space') || input.held('Escape');
      hold = held ? hold + dt : Math.max(0, hold - dt * 2);
      if (held || input.pressed('KeyE') || input.pressed('Mouse0')) hint = 3;
      hint -= dt;
      cineUI.skip(skipped ? null : hold > 0 || hint > 0 ? Math.min(1, hold / holdSecs) : null);
      if (!skipped && hold >= holdSecs) skipped = true;
      return skipped;
    },
    hide() { cineUI.skip(null); },
  };
}

export class Scene {
  readonly cam: CineCam;
  skipped = false;
  /** seconds since the scene started */
  t = 0;
  private first = true;
  private skipP: Promise<void>;
  private resolveSkip: () => void = () => {};

  constructor(readonly g: Game, readonly d: Director, readonly o: SceneOpts) {
    this.cam = new CineCam(g);
    this.skipP = new Promise((r) => { this.resolveSkip = r; });
  }

  /** @internal the runner marks the skip */
  markSkipped(): void { if (!this.skipped) { this.skipped = true; this.resolveSkip(); } }

  /** race a promise against the skip; true when it finished, false when skipped */
  async beat(p: Promise<unknown>): Promise<boolean> {
    if (this.skipped) return false;
    await Promise.race([p, this.skipP]);
    return !this.skipped;
  }

  /** a shot: the first one of the scene blends from the player's eyes (blendIn) unless it asks for a cut */
  shot(fn: ShotFn, dur: number, o: ShotOpts = {}): Promise<boolean> {
    if (this.skipped) return Promise.resolve(false);
    const bi = this.o.blendIn ?? 0.8;
    const opts: ShotOpts = this.first && o.cut === undefined && bi > 0 ? { ...o, cut: false, blend: bi } : o;
    this.first = false;
    return this.beat(this.cam.play(fn, dur, opts));
  }
  /** hold for secs (the current shot keeps running if it's longer) */
  wait(secs: number): Promise<boolean> { return this.beat(this.d.sleep(secs)); }
  /** wait for a condition (or timeout seconds) */
  until(cond: () => boolean, timeout = 1e9): Promise<boolean> { return this.beat(this.d.either(cond, timeout)); }
  /** wait for a sound (a cue's promise, or a voiced line's) */
  audio(p: Promise<unknown>): Promise<boolean> { return this.beat(p); }

  /** a spoken line under the picture */
  say(text: string, who = '', secs = 0): void { if (!this.skipped) cineUI.subtitle(text, who, secs || Math.max(2.6, text.split(/\s+/).length * 0.36 + 1.4)); }
  /** a thought (italic, no name) */
  think(text: string, secs = 0): void { if (!this.skipped) cineUI.thought(text, secs || Math.max(2.4, text.split(/\s+/).length * 0.34 + 1.2)); }
  flash(secs = 0.45, peak = 0.85): void { if (!this.skipped) cineUI.flash(secs, peak); }
  fade(black: boolean, secs = 1): void { cineUI.fade(black, secs); }
  dof(o: Parameters<typeof cineUI.dof>[0]): void { cineUI.dof(o); }
  /** at `secs` into the scene, do something (unless skipped by then): cues, lines, sounds on a timeline */
  at(secs: number, fn: () => void): void {
    const at = secs;
    void this.d.until(() => this.skipped || this.t >= at).then(() => { if (!this.skipped) fn(); });
  }
}

let running: Scene | null = null;
/** the scene on screen now (other systems can stay quiet while one plays) */
export const currentScene = (): Scene | null => running;

/**
 * Play a cutscene. The player loses control (mode 'cutscene', the viewmodel hidden), the bars come in, the shots run,
 * and the camera is handed back (looking where it ended, blended over blendOut). Resolves true when it was skipped.
 */
export async function cutscene(g: Game, d: Director, name: string, body: (s: Scene) => Promise<void>, o: SceneOpts = {}): Promise<boolean> {
  const s = new Scene(g, d, { name, ...o });
  running = s;
  const prevMode = g.mode;
  const restore = o.restore ?? (prevMode === 'cutscene' || prevMode === 'sleep' ? 'walk' : prevMode);
  g.mode = 'cutscene';
  hud.setLabel(''); hud.showDot(false);
  cineUI.open();
  if (o.letterbox !== false) cineUI.letterbox(true, 0.9);
  const skip = holdSkip();
  const tick = (dt: number) => {
    s.t += dt;
    if (o.skippable !== false && skip.tick(dt)) s.markSkipped();
    // the viewmodel stays out of the picture (game.update shows the arms every frame it isn't driving)
    if (g.arms) g.arms.object.visible = false;
  };
  g.lateUpdaters.push(tick);
  const t0 = performance.now();
  try {
    await Promise.race([body(s), new Promise<void>((r) => { void d.until(() => s.skipped).then(r); })]);
  } catch (e) { console.warn(`[cine] scene ${name}`, e); }
  if (s.skipped) {
    cineUI.fade(true, 0.3);
    await new Promise((r) => setTimeout(r, 330));
    try { await o.onSkip?.(); } catch (e) { console.warn(`[cine] skip ${name}`, e); }
  }
  // the hand-back
  skip.hide();
  cineUI.close();
  cineUI.dof(null);
  const i = g.lateUpdaters.indexOf(tick);
  if (i >= 0) g.lateUpdaters.splice(i, 1);
  g.mode = restore;
  if (s.cam.active) {
    if (o.matchLook !== false && (restore === 'walk')) s.cam.handBack(g.player);
    if (o.letterbox !== false) cineUI.letterbox(false, s.skipped ? 0.01 : 0.9);
    if (s.skipped || (o.blendOut ?? 1) <= 0) s.cam.stop();
    else await s.cam.release(o.blendOut ?? 1);
  } else if (o.letterbox !== false) cineUI.letterbox(false, 0.6);
  if (s.skipped) cineUI.fade(false, 0.8);
  running = null;
  cineLog.push({ name, secs: +((performance.now() - t0) / 1000).toFixed(1), skipped: s.skipped });
  g.events.emit('cine_scene', { name, skipped: s.skipped });
  return s.skipped;
}

/**
 * A head turn during play: the player's own camera eases round to look at `target` over secs (input ignored while it
 * turns). The camera stays the player's: nothing is taken over, so it can't leave control in a strange place.
 */
export function lookToward(g: Game, d: Director, target: THREE.Vector3, secs = 0.7, ease = easeInOut): Promise<void> {
  const p = g.player;
  const eye = g.camera.position;
  const dx = target.x - eye.x, dz = target.z - eye.z;
  const yaw1 = Math.atan2(-dx, -dz), pitch1 = THREE.MathUtils.clamp(Math.atan2(target.y - eye.y, Math.hypot(dx, dz)), -1.3, 1.3);
  const yaw0 = p.yaw, pitch0 = p.pitch;
  let dy = yaw1 - yaw0;
  dy = Math.atan2(Math.sin(dy), Math.cos(dy));
  let t = 0;
  const was = p.lookLocked;
  p.lookLocked = true;
  return new Promise((res) => {
    const tick = (dt: number) => {
      t += dt;
      const k = ease(Math.min(1, t / secs));
      p.yaw = yaw0 + dy * k;
      p.pitch = pitch0 + (pitch1 - pitch0) * k;
      if (t >= secs) {
        const i = g.updaters.indexOf(tick);
        if (i >= 0) g.updaters.splice(i, 1);
        p.lookLocked = was;
        res();
      }
    };
    g.updaters.unshift(tick);
    void d;
  });
}

// ---------------------------------------------------------------------------------------------- the weather, through home
type Wx = { cloud: number; rain: number; fog: number; storm: number };
const tw = (g: Game): Wx | null => (g as unknown as { targetWeather?: Wx }).targetWeather ?? null;
/** the weather the scenes ask for: game.home (r13-night) when it's installed, the game's own weather until then */
export const env = {
  rain(g: Game, i: number, fade = 6): void {
    g.home.weather.setRain(i, fade);
    if (!homeInstalled()) { const t = tw(g); if (t) { t.rain = i; t.cloud = Math.max(t.cloud, 0.6 + i * 0.4); } if (fade <= 0.1) g.weather.rain = i; }
  },
  wind(g: Game, i: number): void {
    g.home.weather.setWind(i);
    if (!homeInstalled()) { const t = tw(g); if (t) t.storm = Math.max(0, i - 0.3); }
  },
  mist(g: Game, i: number): void {
    g.home.weather.setMist(i);
    if (!homeInstalled()) { const t = tw(g); if (t) t.fog = i; }
  },
  /** a sky flash; near: the thunder right on top of it */
  lightning(g: Game, near = false, at?: THREE.Vector3): void {
    if (homeInstalled()) { g.home.weather.lightning({ near, at }); return; }
    g.R.fx.flash = near ? 1 : 0.7;
    setTimeout(() => g.sound('weather_thunder', undefined, near ? 1 : 0.7), near ? 250 : 1600 + Math.random() * 2400);
  },
  thunder(g: Game, delay = 1): void {
    if (homeInstalled()) { g.home.weather.thunder(delay); return; }
    setTimeout(() => g.sound('weather_thunder', undefined, 0.8), delay * 1000);
  },
  /** the full night look whatever the hour (null hands it back to the clock) */
  night(g: Game, on: boolean | null): void { g.home.weather.setNight?.(on); },
};
