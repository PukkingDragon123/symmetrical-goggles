// r13-arc: a cutscene inside the night, built on the cinematic toolkit (src/game/cinematic/camera.ts: CineCam and its
// moves; overlay.ts: cineUI's letterbox, subtitles and skip ring; those are not edited here). The game keeps running
// under it (the rain, the stove, the clock); the player is held (mode 'cutscene', the arms out of the picture), the
// bars come in, the first shot blends from the player's own eyes, and at the end the player is turned to look where
// the last shot looked and the camera blends back. Hold Space (or Esc) to skip: the remaining beats are dropped and
// `onSkip` puts the world in its end state.
//
//   await cutscene(g, stage, async (sc) => { await sc.shot(dolly(a, b, look), 6, { lens: { mm: 28 } }); sc.sub('...'); await sc.wait(2); });
import * as THREE from 'three';
import type { Game } from '../game';
import { CineCam, type ShotFn, type ShotOpts } from '../cinematic/camera';
import { cineUI } from '../cinematic/overlay';
import { input } from '../../core/input';
import { hud } from '../../ui/hud';
import type { Stage } from './stage';

/** the extras OPENING added this round (a jolt, a screen flash, the look hand-back): used when they're there */
type CamX = CineCam & { shake?: (a: number) => void; fromEye?: () => unknown; handBack?: (p: { yaw: number; pitch: number }) => void };
type UIX = typeof cineUI & { flash?: (secs?: number, peak?: number, color?: string) => void; vignette?: (k: number, secs?: number) => void };

export class Scene {
  skipped = false;
  readonly cam: CamX;
  private skipRes: (() => void) | null = null;
  readonly skipP: Promise<void>;
  private first = true;
  constructor(readonly g: Game, readonly s: Stage, private blendIn = 0.9) {
    this.cam = new CineCam(g) as CamX;
    this.skipP = new Promise((r) => { this.skipRes = r; });
  }
  skip(): void { if (this.skipped) return; this.skipped = true; this.skipRes?.(); }
  /** a shot; false if skipped. The scene's first shot blends from the player's eyes unless it asks for a cut. */
  async shot(fn: ShotFn, dur: number, o: ShotOpts = {}): Promise<boolean> {
    if (this.skipped) return false;
    const opts = this.first && o.cut === undefined && this.blendIn > 0 ? { ...o, cut: false, blend: this.blendIn } : o;
    this.first = false;
    await Promise.race([this.cam.play(fn, dur, opts), this.skipP]);
    return !this.skipped;
  }
  async wait(sec: number): Promise<boolean> {
    if (this.skipped) return false;
    await Promise.race([this.s.clock.wait(sec), this.skipP]);
    return !this.skipped;
  }
  /** a subtitle in the bottom bar; who '' is your own thought */
  sub(text: string, who = '', dur = 0): void {
    if (this.skipped) return;
    cineUI.subtitle(text, who, dur || Math.max(2.6, text.split(/\s+/).length * 0.36 + 1.4));
  }
  /** a jolt of the camera (a door, the scare) */
  jolt(a: number): void { this.cam.shake?.(a); }
  /** a white flash over the picture (lightning, the scare) */
  flash(secs = 0.4, peak = 0.9): void { const ui = cineUI as UIX; if (ui.flash) ui.flash(secs, peak); else this.g.R.fx.flash = 1; }
}

let running = false;
export const inCutscene = (): boolean => running;

export interface CutOpts { skippable?: boolean; bars?: boolean; blendIn?: number; blendOut?: number; onSkip?: () => void; name?: string }
/** what cutscenes have played (tests, the storyboard) */
export const nightCuts: { name: string; skipped: boolean; at: number }[] = [];

/** run a cutscene; resolves (true if skipped) once the camera is back with the player */
export async function cutscene(g: Game, s: Stage, body: (sc: Scene) => Promise<void>, o: CutOpts = {}): Promise<boolean> {
  const sc = new Scene(g, s, o.blendIn ?? 0.9);
  running = true;
  s.busy = true;
  const was = g.mode;
  g.mode = 'cutscene';
  cineUI.open();
  hud.setLabel(''); hud.showDot(false);
  // a page held up (a slip, a letter) doesn't stay in front of the lens through the scene
  const gr = g as unknown as { reading: THREE.Object3D | null; hands?: { heldItem?: string | null; equip(id: string | null): void } };
  if (gr.reading) {
    gr.reading.removeFromParent(); gr.reading = null;
    const cur = gr.hands?.heldItem; if (gr.hands && cur) { gr.hands.equip(null); gr.hands.equip(cur); }
  }
  if (o.bars !== false) cineUI.letterbox(true, 0.8);
  // hold Space / Esc to skip; the arms stay out of the picture
  let hold = 0;
  const tick = (dt: number) => {
    if (g.arms) g.arms.object.visible = false;
    if (o.skippable === false || sc.skipped) return;
    if (input.held('Space') || input.held('Escape')) hold += dt; else hold = Math.max(0, hold - dt * 2);
    cineUI.skip(hold > 0 ? Math.min(1, hold / 0.9) : null);
    if (hold >= 0.9) sc.skip();
  };
  g.lateUpdaters.push(tick);
  try {
    await Promise.race([body(sc), sc.skipP]);
  } catch (e) { console.warn('[nights] cutscene', o.name ?? '', e); }
  if (sc.skipped) { try { o.onSkip?.(); } catch (e) { console.warn('[nights] skip', e); } }
  const i = g.lateUpdaters.indexOf(tick); if (i >= 0) g.lateUpdaters.splice(i, 1);
  cineUI.skip(null);
  cineUI.clearSub();
  if (o.bars !== false) cineUI.letterbox(false, sc.skipped ? 0.2 : 0.9);
  g.mode = was === 'cutscene' || was === 'sleep' ? 'walk' : was;
  hud.showDot(true);
  if (sc.cam.active) {
    sc.cam.handBack?.(g.player);
    await Promise.race([sc.cam.release(sc.skipped ? 0.3 : (o.blendOut ?? 1.1)), s.clock.wait(2)]);
    sc.cam.stop();
  }
  nightCuts.push({ name: o.name ?? 'scene', skipped: sc.skipped, at: g.hour });
  running = false;
  s.busy = false;
  return sc.skipped;
}

/** a point lifted off the ground (camera heights) */
export const up = (p: THREE.Vector3, h: number): THREE.Vector3 => p.clone().setY(p.y + h);
