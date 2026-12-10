// r13-arc: the night's sounds. Recorded ones are CC0 recordings by Joseph Sardin (bigsoundbank.com), cut and
// peak-normalised into public/assets/sfx/nights/ (CREDITS.md, "Night scares"); they join the sound bank at install
// so audio.play / game.sound find them by id. The rest is synthesised here with WebAudio (no samples): the radio's
// hiss under a voice, the low swell before something happens, the stinger when it does, nails dragged down logs,
// a generator's last coughs (only while the real generator isn't installed), and the silence when the bush stops.
import * as THREE from 'three';
import { SOUNDS, type SoundDef } from '../../audio/bank';
import { audio } from '../../audio/audio';

const v = (path: string, n = 1): string[] =>
  n === 1 ? [`assets/sfx/nights/${path}.ogg`] : Array.from({ length: n }, (_, i) => `assets/sfx/nights/${path}_${i + 1}.ogg`);
const S = (files: string[], vol: number, refDist = 3, maxDist = 60, rateJitter = 0.05, extra: Partial<SoundDef> = {}): SoundDef =>
  ({ files, vol, cat: 'sfx', spatial: true, refDist, maxDist, rateJitter, ...extra });

export const NIGHT_SOUNDS: Record<string, SoundDef> = {
  nt_knock: S(v('knock_door', 5), 1.0, 3, 70, 0.04),
  nt_knock3: S(v('knock_triple'), 1.0, 3, 70, 0.02),
  nt_step: S(v('step_wood', 6), 0.85, 2, 40, 0.06),
  nt_glass: S(v('glass_break', 2), 1.0, 4, 90, 0.04),
  nt_tap: S(v('window_tap', 3), 0.8, 2, 30, 0.05),
  nt_heart: { files: v('heartbeat'), vol: 0.75, cat: 'sfx', rateJitter: 0.02 },
  nt_crackle: S(v('radio_crackle', 2), 0.6, 2, 25, 0.03),
  nt_hiss: S(v('radio_noise'), 0.45, 2, 25, 0, { loop: true }),
  nt_rattle: S(v('door_rattle'), 0.9, 2, 40, 0.06),
  nt_grunt: S(v('creature_grunt', 3), 0.9, 5, 90, 0.08),
  nt_breath: S(v('breath_near', 3), 0.7, 1.5, 18, 0.05),
  nt_creak: S(v('door_creak_long'), 0.9, 3, 40, 0.04),
  nt_twig: S(v('twig_snap', 4), 0.9, 3, 70, 0.08),
};

export function registerNightSounds(): void {
  for (const [k, d] of Object.entries(NIGHT_SOUNDS)) if (!SOUNDS[k]) SOUNDS[k] = d;
  void audio.preload?.(Object.keys(NIGHT_SOUNDS));
}

// ---------------------------------------------------------------------------------------------- synthesis
const ctxOk = (): AudioContext | null => (audio.ctx && audio.master ? audio.ctx : null);
let noiseBuf: AudioBuffer | null = null;
function noise(ctx: AudioContext): AudioBuffer {
  if (noiseBuf && noiseBuf.sampleRate === ctx.sampleRate) return noiseBuf;
  const n = ctx.sampleRate * 2;
  noiseBuf = ctx.createBuffer(1, n, ctx.sampleRate);
  const d = noiseBuf.getChannelData(0);
  let s = 12345;
  for (let i = 0; i < n; i++) { s = (s * 16807) % 2147483647; d[i] = (s / 2147483647) * 2 - 1; }
  return noiseBuf;
}
/** a node chain ending in a panner at `at` (or straight to the sfx bus, in your head) */
function out(ctx: AudioContext, at: THREE.Vector3 | null, vol: number, ref = 3): GainNode {
  const g = ctx.createGain();
  g.gain.value = vol;
  const bus = audio.buses.sfx ?? audio.master!;
  if (at) {
    const p = ctx.createPanner();
    p.panningModel = 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = ref; p.rolloffFactor = 0.9;
    p.positionX.value = at.x; p.positionY.value = at.y; p.positionZ.value = at.z;
    g.connect(p).connect(bus);
  } else g.connect(bus);
  if (audio.reverbIn) g.connect(audio.reverbIn);
  return g;
}

/** a radio's hiss and crackle for `secs` (under a voice that comes out of it) */
export function radioHiss(at: THREE.Vector3, secs: number, vol = 0.5): void {
  const ctx = ctxOk();
  if (!ctx) return;
  const t0 = ctx.currentTime + 0.01;
  const o = out(ctx, at, vol, 2);
  const src = ctx.createBufferSource(); src.buffer = noise(ctx); src.loop = true;
  const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 2400; bp.Q.value = 0.7;
  const am = ctx.createGain(); am.gain.value = 0;
  // the hiss breathes: a slow wobble, cut by crackles
  am.gain.setValueAtTime(0, t0);
  am.gain.linearRampToValueAtTime(0.5, t0 + 0.25);
  for (let t = 0.3; t < secs - 0.4; t += 0.18 + Math.random() * 0.3) am.gain.setValueAtTime(0.25 + Math.random() * 0.45, t0 + t);
  am.gain.linearRampToValueAtTime(0, t0 + secs);
  src.connect(bp).connect(am).connect(o);
  src.start(t0); src.stop(t0 + secs + 0.05);
}

/** the low swell before something happens: two detuned sines and filtered noise rising for `secs` */
export function swell(secs = 6, vol = 0.35): void {
  const ctx = ctxOk();
  if (!ctx) return;
  const t0 = ctx.currentTime + 0.02;
  const o = out(ctx, null, vol);
  o.gain.setValueAtTime(0.0001, t0);
  o.gain.exponentialRampToValueAtTime(vol, t0 + secs * 0.85);
  o.gain.exponentialRampToValueAtTime(0.0001, t0 + secs + 0.6);
  for (const [f, d] of [[46, 0], [46.7, 0], [69.4, 0.3]] as [number, number][]) {
    const os = ctx.createOscillator(); os.type = 'sine'; os.frequency.setValueAtTime(f, t0); os.frequency.linearRampToValueAtTime(f * 1.06, t0 + secs);
    const gg = ctx.createGain(); gg.gain.value = d ? 0.35 : 0.6;
    os.connect(gg).connect(o); os.start(t0); os.stop(t0 + secs + 0.7);
  }
  const n = ctx.createBufferSource(); n.buffer = noise(ctx); n.loop = true;
  const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.setValueAtTime(180, t0); lp.frequency.exponentialRampToValueAtTime(900, t0 + secs);
  const ng = ctx.createGain(); ng.gain.value = 0.25;
  n.connect(lp).connect(ng).connect(o); n.start(t0); n.stop(t0 + secs + 0.7);
}

/** the hit: a low boom with a bowed, inharmonic scrape on top (kept for the rare moment that must land) */
export function stinger(vol = 0.6): void {
  const ctx = ctxOk();
  if (!ctx) return;
  const t0 = ctx.currentTime + 0.01;
  const o = out(ctx, null, vol);
  const os = ctx.createOscillator(); os.type = 'sine';
  os.frequency.setValueAtTime(92, t0); os.frequency.exponentialRampToValueAtTime(34, t0 + 1.4);
  const g = ctx.createGain(); g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(1, t0 + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t0 + 2.2);
  os.connect(g).connect(o); os.start(t0); os.stop(t0 + 2.3);
  for (const f of [523, 741, 1109, 1567]) {
    const s = ctx.createOscillator(); s.type = 'sawtooth'; s.frequency.setValueAtTime(f, t0); s.frequency.linearRampToValueAtTime(f * 0.94, t0 + 1.8);
    const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = f * 1.5; bp.Q.value = 6;
    const sg = ctx.createGain(); sg.gain.setValueAtTime(0, t0); sg.gain.linearRampToValueAtTime(0.09, t0 + 0.04); sg.gain.exponentialRampToValueAtTime(0.0001, t0 + 1.9);
    s.connect(bp).connect(sg).connect(o); s.start(t0); s.stop(t0 + 2);
  }
}

/** nails dragged slowly down a log wall from a to b (filtered noise, grainy, moving) */
export function scratch(a: THREE.Vector3, b: THREE.Vector3, secs = 2.6, vol = 0.55): void {
  const ctx = ctxOk();
  if (!ctx) return;
  const t0 = ctx.currentTime + 0.02;
  const g = ctx.createGain(); g.gain.value = vol;
  const p = ctx.createPanner(); p.panningModel = 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = 2; p.rolloffFactor = 1;
  p.positionX.setValueAtTime(a.x, t0); p.positionY.setValueAtTime(a.y, t0); p.positionZ.setValueAtTime(a.z, t0);
  p.positionX.linearRampToValueAtTime(b.x, t0 + secs); p.positionY.linearRampToValueAtTime(b.y, t0 + secs); p.positionZ.linearRampToValueAtTime(b.z, t0 + secs);
  g.connect(p).connect(audio.buses.sfx ?? audio.master!);
  if (audio.reverbIn) g.connect(audio.reverbIn);
  for (let k = 0; k < 3; k++) {
    const src = ctx.createBufferSource(); src.buffer = noise(ctx); src.loop = true; src.playbackRate.value = 0.7 + k * 0.2;
    const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 1800 + k * 1300; bp.Q.value = 3;
    const am = ctx.createGain(); am.gain.setValueAtTime(0, t0);
    // stick-slip: the claw catches on the grain and lets go
    for (let t = 0; t < secs; t += 0.035 + Math.random() * 0.05) am.gain.setValueAtTime(Math.random() < 0.55 ? 0.6 + Math.random() * 0.4 : 0.05, t0 + t + k * 0.011);
    am.gain.setValueAtTime(0, t0 + secs);
    src.connect(bp).connect(am).connect(g); src.start(t0); src.stop(t0 + secs + 0.05);
  }
}

/** a small engine coughing and dying (used only while the real generator isn't installed) */
export function sputter(at: THREE.Vector3, vol = 0.8): void {
  const ctx = ctxOk();
  if (!ctx) return;
  const t0 = ctx.currentTime + 0.02;
  const o = out(ctx, at, vol, 4);
  let t = 0;
  for (let i = 0; i < 26; i++) {
    const gap = 0.06 + (i / 26) * (i > 18 ? 0.35 : 0.12) + Math.random() * 0.04;
    const os = ctx.createOscillator(); os.type = 'square'; os.frequency.value = 55 + Math.random() * 10 - i;
    const gg = ctx.createGain(); gg.gain.setValueAtTime(0, t0 + t); gg.gain.linearRampToValueAtTime(i % 5 === 3 ? 0.05 : 0.3 * (1 - i / 30), t0 + t + 0.01); gg.gain.exponentialRampToValueAtTime(0.0001, t0 + t + gap * 0.9);
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 500;
    os.connect(lp).connect(gg).connect(o); os.start(t0 + t); os.stop(t0 + t + gap);
    t += gap;
  }
}

// ---------------------------------------------------------------------------------------------- the silence
let silenceUntil = 0;
let silenceRestore: number | null = null;
/** the bush goes quiet: the ambience bus sinks and the wildlife stops, for `secs` (real seconds) */
export function silence(secs = 40, depth = 0.08): void {
  const ctx = ctxOk();
  const bus = audio.buses.amb;
  if (!ctx || !bus) return;
  const t = ctx.currentTime;
  bus.gain.cancelScheduledValues(t);
  bus.gain.setTargetAtTime(audio.getVolume('amb') * depth, t, 1.2);
  audio.wildlifeEnabled = false;
  silenceUntil = performance.now() + secs * 1000;
  if (silenceRestore !== null) clearTimeout(silenceRestore);
  silenceRestore = window.setTimeout(() => endSilence(), secs * 1000);
}
export function endSilence(fade = 4): void {
  silenceRestore = null;
  silenceUntil = 0;
  const ctx = ctxOk();
  const bus = audio.buses.amb;
  audio.wildlifeEnabled = true;
  if (!ctx || !bus) return;
  bus.gain.setTargetAtTime(audio.getVolume('amb'), ctx.currentTime, fade / 3);
}
export const silent = (): boolean => performance.now() < silenceUntil;

// ---------------------------------------------------------------------------------------------- the heart
/** your own heart, under everything, while you're frightened (rate and level follow fear) */
export class Heart {
  private t = 0;
  update(dt: number, fear: number, active: boolean): void {
    if (!active || fear < 0.45) { this.t = 0; return; }
    const bpm = 64 + fear * 70;
    this.t -= dt;
    if (this.t <= 0) {
      this.t = 60 / bpm;
      audio.play('nt_heart', { vol: 0.12 + (fear - 0.45) * 0.9, rate: 0.9 + fear * 0.15 });
    }
  }
}
