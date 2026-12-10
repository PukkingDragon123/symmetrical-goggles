// r13-opening: the cutscenes' and the first night's sound design, synthesized in Web Audio (no recordings, no licences:
// every cue below is made here from oscillators and noise), on the game's own buses (sfx, amb) and its reverb send, so
// the volume settings, the indoor muffling and the room reverb apply. Recorded sounds still come from the bank
// (src/audio/bank.ts: thunder, knocks on wood, steps, breath) through audio.play.
//
//   cue.stinger('hit')                  the scare: a sub boom, a dissonant cluster slamming open, a noise burst (~3 s)
//   cue.stinger('swell')                a cluster swelling for `secs` that stops dead (the cut lands on the silence)
//   cue.stinger('sting')                a high bowed screech (a reveal far off)
//   const hb = cue.heartbeat(64)        a heartbeat: hb.rate(110), hb.vol(0.8), hb.stop()
//   const dr = cue.drone(0.5)           a low dread bed (two beating sines, filtered brown noise): dr.set(0.9, 3), dr.stop(2)
//   const hum = cue.hum(pos)            an electrical hum (fridge, ballast) at a point: hum.set(0.6), hum.pitch(0.7), hum.stop()
//   cue.powerDown(pos) / cue.powerUp(pos) / cue.clunk(pos)   the brown-out dive, the lights coming up, a breaker throw
//   cue.knock(pos, 3, 0.9)              knuckles on a wooden door (synth: a thump and the door's body)
//   cue.tap(pos)                        a fingernail on window glass
//   cue.ring(4)                         the ringing in your ears after the scare
//   cue.duck(0.15, 1.2) / cue.unduck(2) the world goes quiet (ambience bus) and comes back
//   cue.whoosh()                        air past the ear (a whip pan)
// Every cue returns a promise for its end where that makes sense, so a cut can wait for the sound (timing tied to audio).
import * as THREE from 'three';
import { audio } from '../../audio/audio';

type Ctx = AudioContext;
const ctx = (): Ctx | null => { const c = audio.ctx; return c && c.state !== 'closed' ? c : null; };
const bus = (k: 'sfx' | 'amb' | 'ui' = 'sfx'): AudioNode | null => audio.buses[k] ?? audio.master;

let noiseBuf: AudioBuffer | null = null;
let brownBuf: AudioBuffer | null = null;
function noise(c: Ctx, brown = false): AudioBuffer {
  if (!brown && noiseBuf) return noiseBuf;
  if (brown && brownBuf) return brownBuf;
  const len = c.sampleRate * 3;
  const b = c.createBuffer(1, len, c.sampleRate);
  const d = b.getChannelData(0);
  let last = 0;
  for (let i = 0; i < len; i++) {
    const w = Math.random() * 2 - 1;
    if (brown) { last = (last + 0.02 * w) / 1.02; d[i] = last * 3.5; } else d[i] = w;
  }
  if (brown) brownBuf = b; else noiseBuf = b;
  return b;
}

/** a spatial (HRTF) output at a world point, or the plain bus */
function out(c: Ctx, pos?: THREE.Vector3 | null, ref = 2, roll = 1, reverb = 0.25): GainNode {
  const g = c.createGain();
  const dst = bus('sfx');
  if (!dst) return g;
  if (pos) {
    const p = c.createPanner();
    p.panningModel = 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = ref; p.rolloffFactor = roll;
    p.positionX.value = pos.x; p.positionY.value = pos.y; p.positionZ.value = pos.z;
    g.connect(p).connect(dst);
  } else g.connect(dst);
  if (reverb > 0 && audio.reverbIn) { const s = c.createGain(); s.gain.value = reverb; g.connect(s).connect(audio.reverbIn); }
  return g;
}

const wait = (secs: number): Promise<void> => new Promise((r) => setTimeout(r, Math.max(0, secs) * 1000));

/** one decaying sine thump (a heartbeat half, a door's body, a sub boom) */
function thump(c: Ctx, dst: AudioNode, t: number, f0: number, f1: number, dur: number, amp: number): void {
  const o = c.createOscillator();
  o.type = 'sine';
  o.frequency.setValueAtTime(f0, t);
  o.frequency.exponentialRampToValueAtTime(Math.max(1, f1), t + dur);
  const g = c.createGain();
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(amp, t + 0.008);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(dst);
  o.start(t); o.stop(t + dur + 0.05);
}
/** a short filtered noise burst */
function burst(c: Ctx, dst: AudioNode, t: number, dur: number, amp: number, type: BiquadFilterType, f: number, q = 1, brown = false): void {
  const s = c.createBufferSource();
  s.buffer = noise(c, brown);
  const flt = c.createBiquadFilter(); flt.type = type; flt.frequency.value = f; flt.Q.value = q;
  const g = c.createGain();
  g.gain.setValueAtTime(amp, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  s.connect(flt).connect(g).connect(dst);
  s.start(t, Math.random() * 2); s.stop(t + dur + 0.05);
}

export interface Handle { set(v: number, fade?: number): void; stop(fade?: number): void }
export interface Heart { rate(bpm: number): void; vol(v: number, fade?: number): void; stop(fade?: number): void }
export interface Hum extends Handle { pitch(k: number, ramp?: number): void }

let duckGain: number | null = null;

export const cue = {
  /** the scare and the reveals; resolves when the tail has died away */
  stinger(kind: 'hit' | 'swell' | 'sting' = 'hit', o: { vol?: number; secs?: number } = {}): Promise<void> {
    const c = ctx();
    if (!c) return Promise.resolve();
    const t = c.currentTime + 0.01, vol = o.vol ?? 1;
    const dst = out(c, null, 2, 1, 0.45);
    dst.gain.value = vol;
    if (kind === 'hit') {
      // the sub boom, the cluster slamming open and closing over two seconds, a burst of air
      thump(c, dst, t, 70, 28, 1.8, 0.9);
      const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.Q.value = 3;
      lp.frequency.setValueAtTime(4200, t); lp.frequency.exponentialRampToValueAtTime(260, t + 2.4);
      const cg = c.createGain();
      cg.gain.setValueAtTime(0.0001, t); cg.gain.exponentialRampToValueAtTime(0.32, t + 0.012); cg.gain.exponentialRampToValueAtTime(0.0001, t + 3);
      lp.connect(cg).connect(dst);
      for (const f of [55, 58.3, 82.4, 87.3, 174.6, 246.9, 261.6, 370]) {
        const os = c.createOscillator(); os.type = 'sawtooth'; os.frequency.value = f * (1 + (Math.random() - 0.5) * 0.006);
        os.connect(lp); os.start(t); os.stop(t + 3.1);
      }
      burst(c, dst, t, 0.9, 0.5, 'bandpass', 900, 0.5);
      burst(c, dst, t, 0.12, 0.7, 'highpass', 2500, 0.7);
      return wait(3.1);
    }
    if (kind === 'swell') {
      const secs = o.secs ?? 3;
      const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.Q.value = 6;
      lp.frequency.setValueAtTime(180, t); lp.frequency.exponentialRampToValueAtTime(3200, t + secs);
      const cg = c.createGain();
      cg.gain.setValueAtTime(0.0001, t); cg.gain.exponentialRampToValueAtTime(0.28, t + secs); cg.gain.setValueAtTime(0.0001, t + secs + 0.01);
      lp.connect(cg).connect(dst);
      for (const f of [65.4, 69.3, 98, 103.8, 196, 207.7, 311]) {
        const os = c.createOscillator(); os.type = 'sawtooth'; os.frequency.value = f;
        os.frequency.linearRampToValueAtTime(f * 1.06, t + secs);
        os.connect(lp); os.start(t); os.stop(t + secs + 0.05);
      }
      const n = c.createBufferSource(); n.buffer = noise(c);
      const nf = c.createBiquadFilter(); nf.type = 'bandpass'; nf.frequency.setValueAtTime(400, t); nf.frequency.exponentialRampToValueAtTime(5000, t + secs); nf.Q.value = 2;
      const ng = c.createGain(); ng.gain.setValueAtTime(0.0001, t); ng.gain.exponentialRampToValueAtTime(0.12, t + secs); ng.gain.setValueAtTime(0.0001, t + secs + 0.01);
      n.connect(nf).connect(ng).connect(dst); n.start(t); n.stop(t + secs + 0.05);
      return wait(secs);
    }
    // sting: a bowed screech, high and thin, beating against itself, with a slow vibrato
    const bp = c.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 2100; bp.Q.value = 1.4;
    const sg = c.createGain();
    sg.gain.setValueAtTime(0.0001, t); sg.gain.exponentialRampToValueAtTime(0.16, t + 0.08); sg.gain.exponentialRampToValueAtTime(0.0001, t + 2.6);
    bp.connect(sg).connect(dst);
    const lfo = c.createOscillator(); lfo.frequency.value = 6.3;
    const lg = c.createGain(); lg.gain.value = 14;
    lfo.connect(lg); lfo.start(t); lfo.stop(t + 2.7);
    for (const f of [1760, 1864.7, 2217]) {
      const os = c.createOscillator(); os.type = 'sawtooth'; os.frequency.value = f;
      lg.connect(os.frequency);
      os.connect(bp); os.start(t); os.stop(t + 2.7);
    }
    return wait(2.7);
  },

  /** a heartbeat in the head (2D, low, felt more than heard) */
  heartbeat(bpm = 66, vol = 0.7): Heart {
    const c = ctx();
    let rate = bpm, v = vol, alive = !!c, timer = 0;
    const g = c ? out(c, null, 2, 1, 0) : null;
    const lp = c ? c.createBiquadFilter() : null;
    if (c && g && lp) { lp.type = 'lowpass'; lp.frequency.value = 160; g.gain.value = v; lp.connect(g); }
    const beat = () => {
      if (!alive || !c || !lp) return;
      const t = c.currentTime + 0.02;
      // lub: the louder, lower; dub: a third of a beat later
      thump(c, lp, t, 62, 38, 0.17, 0.95);
      burst(c, lp, t, 0.05, 0.25, 'lowpass', 300, 0.7, true);
      thump(c, lp, t + 0.26 * Math.min(1, 70 / rate), 74, 44, 0.13, 0.6);
      timer = window.setTimeout(beat, (60 / Math.max(30, rate)) * 1000);
    };
    if (c) beat();
    return {
      rate: (b) => { rate = b; },
      vol: (x, fade = 0.5) => { v = x; if (c && g) g.gain.setTargetAtTime(x, c.currentTime, Math.max(0.01, fade / 3)); },
      stop: (fade = 0.6) => {
        if (!c || !g) return;
        g.gain.setTargetAtTime(0, c.currentTime, Math.max(0.01, fade / 3));
        setTimeout(() => { alive = false; clearTimeout(timer); g.disconnect(); }, fade * 1000 + 300);
      },
    };
  },

  /** a low bed of dread under the scene: two sines beating against each other, brown noise breathing through a filter */
  drone(vol = 0.5, fadeIn = 3): Handle {
    const c = ctx();
    if (!c) return { set: () => {}, stop: () => {} };
    const t = c.currentTime;
    const g = c.createGain(); g.gain.value = 0;
    const dst = bus('amb');
    if (dst) g.connect(dst);
    g.gain.setTargetAtTime(vol * 0.5, t, fadeIn / 3);
    const nodes: AudioScheduledSourceNode[] = [];
    for (const [f, a] of [[41.2, 0.5], [41.9, 0.45], [82.4, 0.12], [123.7, 0.05]] as [number, number][]) {
      const o = c.createOscillator(); o.type = 'sine'; o.frequency.value = f;
      const og = c.createGain(); og.gain.value = a;
      o.connect(og).connect(g); o.start(); nodes.push(o);
    }
    const n = c.createBufferSource(); n.buffer = noise(c, true); n.loop = true;
    const nf = c.createBiquadFilter(); nf.type = 'lowpass'; nf.frequency.value = 220; nf.Q.value = 4;
    const ng = c.createGain(); ng.gain.value = 0.35;
    const lfo = c.createOscillator(); lfo.frequency.value = 0.07;
    const lg = c.createGain(); lg.gain.value = 130;
    lfo.connect(lg).connect(nf.frequency); lfo.start(); nodes.push(lfo);
    n.connect(nf).connect(ng).connect(g); n.start(); nodes.push(n);
    return {
      set: (v, fade = 2) => g.gain.setTargetAtTime(v * 0.5, c.currentTime, Math.max(0.01, fade / 3)),
      stop: (fade = 2) => {
        g.gain.setTargetAtTime(0, c.currentTime, Math.max(0.01, fade / 3));
        setTimeout(() => { for (const x of nodes) { try { x.stop(); } catch { /* stopped */ } } g.disconnect(); }, fade * 1000 + 400);
      },
    };
  },

  /** mains hum at a point (the fridge's compressor, a ballast): 60 Hz and its harmonics through a cabinet */
  hum(pos: THREE.Vector3, vol = 0.5): Hum {
    const c = ctx();
    if (!c) return { set: () => {}, stop: () => {}, pitch: () => {} };
    const g = out(c, pos, 1.2, 1.6, 0.1);
    g.gain.value = 0;
    g.gain.setTargetAtTime(vol * 0.09, c.currentTime, 0.4);
    const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 420; lp.Q.value = 2;
    lp.connect(g);
    const oscs: OscillatorNode[] = [];
    for (const [f, a, ty] of [[60, 0.6, 'sawtooth'], [120, 0.5, 'sine'], [180, 0.18, 'sine'], [59.4, 0.3, 'sawtooth']] as [number, number, OscillatorType][]) {
      const o = c.createOscillator(); o.type = ty; o.frequency.value = f;
      const og = c.createGain(); og.gain.value = a;
      o.connect(og).connect(lp); o.start(); oscs.push(o);
    }
    const base = oscs.map((o) => o.frequency.value);
    return {
      set: (v, fade = 0.4) => g.gain.setTargetAtTime(v * 0.09, c.currentTime, Math.max(0.01, fade / 3)),
      pitch: (k, ramp = 0.3) => oscs.forEach((o, i) => o.frequency.setTargetAtTime(base[i] * k, c.currentTime, Math.max(0.01, ramp / 3))),
      stop: (fade = 0.3) => {
        g.gain.setTargetAtTime(0, c.currentTime, Math.max(0.01, fade / 3));
        setTimeout(() => { for (const o of oscs) { try { o.stop(); } catch { /* stopped */ } } g.disconnect(); }, fade * 1000 + 300);
      },
    };
  },

  /** everything electric dying: a falling whine, crackle, a last thump in the walls */
  powerDown(pos?: THREE.Vector3 | null, secs = 1.6): Promise<void> {
    const c = ctx();
    if (!c) return Promise.resolve();
    const t = c.currentTime + 0.01;
    const dst = out(c, pos ?? null, 2, 1, 0.3);
    const o = c.createOscillator(); o.type = 'sawtooth';
    o.frequency.setValueAtTime(180, t); o.frequency.exponentialRampToValueAtTime(18, t + secs);
    const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.setValueAtTime(1600, t); lp.frequency.exponentialRampToValueAtTime(90, t + secs);
    const g = c.createGain(); g.gain.setValueAtTime(0.16, t); g.gain.exponentialRampToValueAtTime(0.0001, t + secs);
    o.connect(lp).connect(g).connect(dst); o.start(t); o.stop(t + secs + 0.05);
    for (let i = 0; i < 7; i++) burst(c, dst, t + Math.random() * secs * 0.7, 0.03 + Math.random() * 0.04, 0.12 + Math.random() * 0.2, 'highpass', 2000 + Math.random() * 3000, 0.8);
    thump(c, dst, t + secs * 0.92, 90, 30, 0.4, 0.4);
    return wait(secs + 0.3);
  },

  /** the lights coming up: a thunk in the panel and a rising whine settling into the hum */
  powerUp(pos?: THREE.Vector3 | null): Promise<void> {
    const c = ctx();
    if (!c) return Promise.resolve();
    const t = c.currentTime + 0.01;
    const dst = out(c, pos ?? null, 2, 1, 0.3);
    thump(c, dst, t, 120, 40, 0.3, 0.55);
    const o = c.createOscillator(); o.type = 'triangle';
    o.frequency.setValueAtTime(40, t); o.frequency.exponentialRampToValueAtTime(240, t + 0.9);
    const g = c.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.06, t + 0.5); g.gain.exponentialRampToValueAtTime(0.0001, t + 1.3);
    o.connect(g).connect(dst); o.start(t); o.stop(t + 1.4);
    return wait(1.3);
  },

  /** a breaker thrown: a hard plastic snap and the clunk of the bar */
  clunk(pos?: THREE.Vector3 | null, vol = 1): void {
    const c = ctx();
    if (!c) return;
    const t = c.currentTime + 0.01;
    const dst = out(c, pos ?? null, 1.5, 1, 0.3);
    dst.gain.value = vol;
    burst(c, dst, t, 0.025, 0.9, 'bandpass', 3200, 1.2);
    thump(c, dst, t + 0.01, 180, 70, 0.12, 0.6);
    burst(c, dst, t + 0.015, 0.08, 0.3, 'lowpass', 600, 0.8);
  },

  /** knuckles on a wooden door: n knocks `gap` apart; resolves after the last */
  knock(pos: THREE.Vector3, n = 3, gap = 0.75, vol = 1): Promise<void> {
    const c = ctx();
    if (!c) return wait(n * gap);
    const t0 = c.currentTime + 0.02;
    const dst = out(c, pos, 3, 0.9, 0.5);
    dst.gain.value = vol;
    for (let i = 0; i < n; i++) {
      const t = t0 + i * gap * (0.94 + Math.random() * 0.12);
      thump(c, dst, t, 150, 85, 0.22, 0.85);
      thump(c, dst, t, 310, 240, 0.08, 0.35);
      burst(c, dst, t, 0.03, 0.6, 'bandpass', 1100, 1.5);
      burst(c, dst, t, 0.18, 0.2, 'lowpass', 400, 2, true);
    }
    return wait(n * gap + 0.4);
  },

  /** a fingernail (or a claw) tapping window glass */
  tap(pos: THREE.Vector3, n = 1, gap = 0.5): Promise<void> {
    const c = ctx();
    if (!c) return wait(n * gap);
    const t0 = c.currentTime + 0.02;
    const dst = out(c, pos, 1.5, 1, 0.35);
    for (let i = 0; i < n; i++) {
      const t = t0 + i * gap;
      burst(c, dst, t, 0.012, 0.5, 'highpass', 4000, 1);
      for (const f of [2630, 3910, 5270]) thump(c, dst, t, f, f * 0.995, 0.12, 0.07);
    }
    return wait(n * gap + 0.2);
  },

  /** the ringing in your ears after something too loud and too close */
  ring(secs = 4, vol = 0.5): void {
    const c = ctx();
    if (!c) return;
    const t = c.currentTime + 0.01;
    const dst = out(c, null, 1, 1, 0);
    const o = c.createOscillator(); o.type = 'sine'; o.frequency.value = 6200;
    const g = c.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.025 * vol, t + 0.05); g.gain.exponentialRampToValueAtTime(0.0001, t + secs);
    o.connect(g).connect(dst); o.start(t); o.stop(t + secs + 0.05);
  },

  /** air past the ear: a whip pan */
  whoosh(vol = 0.6): void {
    const c = ctx();
    if (!c) return;
    const t = c.currentTime + 0.01;
    const dst = out(c, null, 1, 1, 0.1);
    const s = c.createBufferSource(); s.buffer = noise(c);
    const f = c.createBiquadFilter(); f.type = 'bandpass'; f.Q.value = 1.2;
    f.frequency.setValueAtTime(300, t); f.frequency.exponentialRampToValueAtTime(2600, t + 0.18); f.frequency.exponentialRampToValueAtTime(500, t + 0.45);
    const g = c.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.4 * vol, t + 0.15); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.5);
    s.connect(f).connect(g).connect(dst); s.start(t, Math.random()); s.stop(t + 0.55);
  },

  /** r13-opening: CB radio static: a squelch tail and a bed of band-limited hiss with crackle under a voice. Returns a
   *  handle (set the bed's level, stop it); `key` adds the squelch chirp of a mic keying up */
  static(pos?: THREE.Vector3 | null, vol = 0.5, key = true): Handle {
    const c = ctx();
    if (!c) return { set: () => {}, stop: () => {} };
    const t = c.currentTime + 0.01;
    const dst = out(c, pos, 1.2, 1, 0.05);
    if (key) { burst(c, dst, t, 0.22, 0.32 * vol, 'bandpass', 1900, 0.8); thump(c, dst, t, 1250, 1150, 0.06, 0.05 * vol); }
    const s = c.createBufferSource(); s.buffer = noise(c); s.loop = true;
    const hp = c.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 420;
    const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 3100;
    const g = c.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.05 * vol, t + 0.3);
    s.connect(hp).connect(lp).connect(g).connect(dst); s.start(t, Math.random() * 2);
    // crackle: little pops at random
    let alive = true;
    const pop = () => {
      if (!alive) return;
      const cc = ctx(); if (!cc) return;
      burst(cc, dst, cc.currentTime + 0.005, 0.01 + Math.random() * 0.03, (0.04 + Math.random() * 0.1) * vol, 'highpass', 2500, 0.7);
      setTimeout(pop, 60 + Math.random() * 420);
    };
    setTimeout(pop, 200);
    return {
      set: (v, fade = 0.3) => { const cc = ctx(); if (cc) g.gain.setTargetAtTime(Math.max(0.0001, 0.05 * v * vol), cc.currentTime, Math.max(0.01, fade / 3)); },
      stop: (fade = 0.25) => {
        alive = false;
        const cc = ctx(); if (!cc) return;
        const t1 = cc.currentTime;
        if (key) burst(cc, dst, t1, 0.16, 0.22 * vol, 'bandpass', 2300, 0.9);
        g.gain.setTargetAtTime(0.0001, t1, Math.max(0.01, fade / 3));
        s.stop(t1 + fade + 0.3);
      },
    };
  },

  /** the world goes quiet (the ambience bus ducks to `to` over secs): the silence before something */
  duck(to = 0.15, secs = 1.2): void {
    const c = ctx(), a = audio.buses.amb;
    if (!c || !a) return;
    if (duckGain === null) duckGain = a.gain.value;
    a.gain.setTargetAtTime((duckGain ?? 1) * to, c.currentTime, Math.max(0.01, secs / 3));
  },
  unduck(secs = 2): void {
    const c = ctx(), a = audio.buses.amb;
    if (!c || !a || duckGain === null) return;
    a.gain.setTargetAtTime(duckGain, c.currentTime, Math.max(0.01, secs / 3));
    duckGain = null;
  },
};

/** how long an Audio cue or a voiced line takes, as a promise (the cut waits for the sound) */
export function soundDone(v: { onEnded?: () => void } | null, fallback = 2): Promise<void> {
  if (!v) return wait(fallback);
  return new Promise((r) => { let done = false; const fin = () => { if (!done) { done = true; r(); } }; v.onEnded = fin; setTimeout(fin, fallback * 1000 + 4000); });
}
