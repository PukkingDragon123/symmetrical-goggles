// Synthesised wildlife sounds the bank has no recordings of (round 7): rendered once into AudioBuffers and
// registered with the audio engine as ordinary sound ids, so game.sound(id, pos, vol, rate) plays them spatially.
//   syn_hawk   a red-tailed hawk's hoarse, falling "kee-eeer"
//   syn_quack  a mallard's run of descending quacks (mergansers use it slowed: a low croak)
//   syn_hum    a hummingbird's wing hum with a chip
//   syn_slap   a beaver's tail slap: a crack, a thump, the splash
//   syn_fox    a red fox's hoarse bark pair
//   syn_bear   a black bear's huff and jaw pop
//   syn_chip   a chipmunk's sharp chip (porcupines chatter with it slowed)
//   syn_gunk   a green frog's plucked-banjo "gunk"; syn_snore a leopard frog's rattling snore
//   syn_plop   a frog going into the water; syn_eep a green frog's alarm squeak
import { audio } from '../../audio/audio';
import { SOUNDS } from '../../audio/bank';

type Gen = (sr: number) => Float32Array;
let rs = 12345;
const rnd = () => { rs = (rs * 16807) % 2147483647; return rs / 2147483647; };
const noise = () => rnd() * 2 - 1;
/** a state-variable band-pass, run in place */
function bandpass(x: Float32Array, sr: number, f: number | ((i: number) => number), q: number): Float32Array {
  const out = new Float32Array(x.length);
  let lp = 0, bp = 0;
  for (let i = 0; i < x.length; i++) {
    const fc = typeof f === 'number' ? f : f(i);
    const F = 2 * Math.sin(Math.PI * Math.min(0.45, fc / sr)), Q = 1 / q;
    const hp = x[i] - lp - Q * bp; bp += F * hp; lp += F * bp;
    out[i] = bp;
  }
  return out;
}
function lowpass(x: Float32Array, sr: number, f: number): Float32Array { const a = Math.exp(-2 * Math.PI * f / sr); let y = 0; const o = new Float32Array(x.length); for (let i = 0; i < x.length; i++) { y = (1 - a) * x[i] + a * y; o[i] = y; } return o; }
function norm(x: Float32Array, peak = 0.9): Float32Array { let m = 1e-6; for (const v of x) m = Math.max(m, Math.abs(v)); for (let i = 0; i < x.length; i++) x[i] *= peak / m; return x; }
const env = (t: number, a: number, d: number) => (t < a ? t / a : Math.exp(-(t - a) / d));

const GEN: Record<string, Gen> = {
  syn_hawk: (sr) => {
    const n = Math.floor(sr * 2.2), x = new Float32Array(n);
    let ph = 0;
    for (let i = 0; i < n; i++) {
      const t = i / sr, u = Math.min(1, t / 1.9);
      const f = 3100 - 1300 * u * u + 60 * Math.sin(t * 38);
      ph += f / sr;
      // a harsh, breathy tone: a few harmonics with jitter and noise
      const harsh = Math.sin(ph * 2 * Math.PI) + 0.5 * Math.sin(ph * 4 * Math.PI + 0.3) + 0.3 * Math.sin(ph * 6 * Math.PI) + noise() * 0.6;
      x[i] = harsh * (t < 0.08 ? t / 0.08 : t > 1.6 ? Math.max(0, 1 - (t - 1.6) / 0.6) : 1) * (0.8 + 0.2 * Math.sin(t * 23));
    }
    return norm(bandpass(x, sr, (i) => 2600 - 900 * (i / n), 1.6), 0.8);
  },
  syn_quack: (sr) => {
    const n = Math.floor(sr * 1.6), x = new Float32Array(n);
    // five quacks, each lower and shorter
    for (let q = 0; q < 5; q++) {
      const t0 = q * 0.27, len = 0.2 - q * 0.015, f0 = 300 - q * 18;
      let ph = 0;
      for (let i = Math.floor(t0 * sr); i < Math.min(n, (t0 + len) * sr); i++) {
        const t = i / sr - t0, f = f0 * (1 + 0.25 * Math.exp(-t * 30));
        ph += f / sr;
        const saw = 2 * (ph % 1) - 1;
        x[i] += (saw + noise() * 0.15) * env(t, 0.01, len * 0.5) * (1 - q * 0.12);
      }
    }
    const a = bandpass(x, sr, 1100, 3), b = bandpass(x, sr, 2600, 4);
    for (let i = 0; i < n; i++) a[i] = a[i] + b[i] * 0.6;
    return norm(a, 0.8);
  },
  syn_hum: (sr) => {
    const n = Math.floor(sr * 1.1), x = new Float32Array(n);
    let ph = 0;
    for (let i = 0; i < n; i++) {
      const t = i / sr, f = 52 + 4 * Math.sin(t * 9);
      ph += f / sr;
      const buzz = Math.sin(ph * 2 * Math.PI) + 0.6 * Math.sin(ph * 4 * Math.PI) + 0.4 * Math.sin(ph * 6 * Math.PI) + 0.25 * Math.sin(ph * 8 * Math.PI);
      x[i] = buzz * Math.sin(Math.PI * t / 1.1) * 0.6;
      // a tiny "tchip"
      if (t > 0.55 && t < 0.58) x[i] += Math.sin(t * 2 * Math.PI * 6200) * (1 - (t - 0.55) / 0.03) * 0.5;
    }
    return norm(x, 0.7);
  },
  syn_slap: (sr) => {
    const n = Math.floor(sr * 1.4), x = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const t = i / sr;
      const crack = noise() * Math.exp(-t * 90) * 1.4;
      const thump = Math.sin(2 * Math.PI * 75 * t) * Math.exp(-t * 14) * 0.9;
      // the splash: bubbling, filtered noise in grains
      const grain = (Math.sin(t * 2 * Math.PI * (9 + 4 * Math.sin(t * 3))) > 0.2 ? 1 : 0.35);
      const splash = noise() * Math.exp(-t * 3.2) * (t > 0.03 ? 0.55 : 0) * grain;
      x[i] = crack + thump + splash;
    }
    const lo = lowpass(x, sr, 3800);
    return norm(lo, 0.95);
  },
  syn_fox: (sr) => {
    const n = Math.floor(sr * 1.3), x = new Float32Array(n);
    for (const t0 of [0, 0.5]) {
      let ph = 0;
      for (let i = Math.floor(t0 * sr); i < Math.min(n, (t0 + 0.32) * sr); i++) {
        const t = i / sr - t0, f = 700 + 500 * Math.sin(Math.PI * t / 0.32);
        ph += f / sr;
        const sq = Math.sign(Math.sin(ph * 2 * Math.PI)) * 0.6 + Math.sin(ph * 2 * Math.PI) * 0.4;
        x[i] += (sq + noise() * 0.5) * env(t, 0.02, 0.12);
      }
    }
    const a = bandpass(x, sr, 1500, 2), b = bandpass(x, sr, 3200, 3);
    for (let i = 0; i < n; i++) a[i] += b[i] * 0.5;
    return norm(a, 0.8);
  },
  syn_bear: (sr) => {
    const n = Math.floor(sr * 1.2), x = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const t = i / sr;
      // two breathy huffs and the hollow pop of the jaw
      const huff = noise() * (env(t, 0.03, 0.12) + (t > 0.45 ? env(t - 0.45, 0.03, 0.14) : 0)) * 0.9;
      const pop = t > 0.85 && t < 0.95 ? Math.sin(2 * Math.PI * 180 * (t - 0.85)) * Math.exp(-(t - 0.85) * 60) * 1.5 : 0;
      x[i] = huff + pop;
    }
    return norm(lowpass(x, sr, 700), 0.95);
  },
  syn_chip: (sr) => {
    const n = Math.floor(sr * 0.12), x = new Float32Array(n);
    let ph = 0;
    for (let i = 0; i < n; i++) { const t = i / sr, f = 5200 - 9000 * t; ph += f / sr; x[i] = Math.sin(ph * 2 * Math.PI) * env(t, 0.004, 0.025); }
    return norm(x, 0.8);
  },
  // a green frog's "gunk": one plucked note like a loose banjo string, the pitch falling as it decays
  syn_gunk: (sr) => {
    const n = Math.floor(sr * 0.32), x = new Float32Array(n);
    let ph = 0;
    for (let i = 0; i < n; i++) {
      const t = i / sr, f = 205 * (1 + 0.22 * Math.exp(-t * 45));
      ph += f / sr;
      let v = 0;
      for (let k = 1; k <= 9; k++) v += Math.sin(ph * 2 * Math.PI * k) / (k * 0.8) * Math.exp(-t * (14 + k * 4));
      x[i] = v * env(t, 0.004, 0.08) + noise() * 0.06 * env(t, 0.002, 0.015);
    }
    const y = bandpass(x, sr, 620, 1.4);
    for (let i = 0; i < n; i++) y[i] = y[i] * 0.7 + x[i] * 0.3;
    return norm(y, 0.85);
  },
  // a leopard frog's snore: a long low rattle that ends in a few chuckles
  syn_snore: (sr) => {
    const n = Math.floor(sr * 1.6), x = new Float32Array(n);
    let ph = 0;
    for (let i = 0; i < n; i++) {
      const t = i / sr, rate = t < 1.15 ? 24 : 9, pulse = Math.pow(Math.max(0, Math.sin(t * rate * Math.PI)), 6);
      ph += (430 - 60 * t) / sr;
      x[i] = (Math.sin(ph * 2 * Math.PI) * 0.6 + noise() * 0.5) * pulse * (t < 0.08 ? t / 0.08 : 1) * (t > 1.45 ? Math.max(0, (1.6 - t) / 0.15) : 1);
    }
    return norm(bandpass(x, sr, 900, 1.1), 0.75);
  },
  // a frog going in: the bubble's rising "plip" and a small splash
  syn_plop: (sr) => {
    const n = Math.floor(sr * 0.35), x = new Float32Array(n);
    let ph = 0;
    for (let i = 0; i < n; i++) {
      const t = i / sr, f = 520 + 900 * Math.min(1, t / 0.05);
      ph += f / sr;
      x[i] = Math.sin(ph * 2 * Math.PI) * env(t, 0.002, 0.045) * 0.9 + noise() * env(t, 0.001, 0.06) * 0.35;
    }
    return norm(lowpass(x, sr, 3800), 0.8);
  },
  // a green frog's alarm squeak as it jumps: a short high "eep"
  syn_eep: (sr) => {
    const n = Math.floor(sr * 0.14), x = new Float32Array(n);
    let ph = 0;
    for (let i = 0; i < n; i++) {
      const t = i / sr, f = 1750 + 500 * Math.sin(Math.min(1, t / 0.1) * Math.PI);
      ph += f / sr;
      x[i] = (Math.sin(ph * 2 * Math.PI) + 0.35 * Math.sin(ph * 4 * Math.PI)) * env(t, 0.008, 0.04);
    }
    return norm(x, 0.7);
  },
};
const DEF: Record<string, { vol: number; refDist: number; maxDist: number }> = {
  syn_hawk: { vol: 0.8, refDist: 30, maxDist: 900 }, syn_quack: { vol: 0.7, refDist: 10, maxDist: 300 }, syn_hum: { vol: 0.5, refDist: 1.5, maxDist: 15 },
  syn_slap: { vol: 1, refDist: 20, maxDist: 800 }, syn_fox: { vol: 0.85, refDist: 15, maxDist: 600 }, syn_bear: { vol: 0.9, refDist: 6, maxDist: 120 },
  syn_chip: { vol: 0.6, refDist: 4, maxDist: 80 },
  syn_gunk: { vol: 0.75, refDist: 6, maxDist: 260 }, syn_snore: { vol: 0.55, refDist: 4, maxDist: 150 },
  syn_plop: { vol: 0.6, refDist: 2, maxDist: 45 }, syn_eep: { vol: 0.55, refDist: 2.5, maxDist: 50 },
};

let done = false;
/** render the synthesised sounds and register them (once; needs the audio context, which may still be suspended) */
export function registerWildSounds(): void {
  if (done) return;
  done = true;
  try {
    const ctx = audio.init();
    const buffers = (audio as unknown as { buffers: Map<string, AudioBuffer> }).buffers;
    for (const [id, gen] of Object.entries(GEN)) {
      const data = gen(ctx.sampleRate);
      const buf = ctx.createBuffer(1, data.length, ctx.sampleRate);
      buf.copyToChannel(data as Float32Array<ArrayBuffer>, 0);
      const file = 'synth/' + id;
      buffers.set(file, buf);
      const d = DEF[id];
      (SOUNDS as Record<string, unknown>)[id] = { files: [file], vol: d.vol, cat: 'sfx', spatial: true, refDist: d.refDist, maxDist: d.maxDist, rateJitter: 0.05 };
    }
  } catch (e) { console.warn('[fauna] synth sounds', e); done = false; }
}
