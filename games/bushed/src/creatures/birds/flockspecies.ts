// The flock birds' species: shape (metres), field marks (a paint function over the bird's paint coordinates) and
// how each one lives (birds/flock.ts reads `life`). Sizes and markings follow the real birds of the Canadian bush.
//   paint(part, a, b, info): body a = 0 tail .. 1 bill base along the body, b = 0 back .. 0.5 belly .. 1 back round
//   it (0.25 the bird's left side); wings a = 0 root .. 1 tip, b = 0 leading .. 1 trailing edge; tail a = 0 base ..
//   1 tip, b = 0..1 across; bill and legs a = 0 base .. 1 tip; info.tHead / tNeck: where the head and neck begin.
export type Part = 'body' | 'wingTop' | 'wingBot' | 'tailTop' | 'tailBot' | 'bill' | 'legs' | 'eye' | 'crest';
export type RGB = [number, number, number];
export type FlightStyle = 'undulate' | 'flap' | 'flapglide' | 'soar' | 'hover' | 'whirr';
export type Life = 'flock' | 'ground' | 'corvid' | 'raptor' | 'owl' | 'heron' | 'duck' | 'duckling' | 'hummer';

export interface BirdShape {
  len: number; width: number; depth: number;
  neck: number; neckR: number; neckUp: number;
  head: number; eye: number; eyeFwd?: number;
  bill: number; billR: number; billW: number; billDroop: number; billHook: number; billFlat?: boolean;
  crest: number;
  tail: number; tailW: number; tailFork: number; tailUp: number;
  span: number; chord: number; wingTip: 'pointed' | 'rounded' | 'fingered'; foldLen?: number;
  leg: number; legR: number; toe: number; trailLegs?: boolean;
  /** perched, the body tips nose-up by this (rad): an owl ~1, a songbird ~0.35, a duck ~0.05 */
  perchPitch?: number;
}
export interface BirdSpecies {
  id: string; name: string; life: Life; flight: FlightStyle;
  shape: BirdShape;
  /** wingbeats per second, cruise speed (m/s) */
  hz: number; speed: number;
  /** flock size [min, max] */
  group: [number, number];
  /** pale feather edging strength on the wings and back (0..1) */
  scallop: number;
  rough?: number; tex?: number;
  /** a scanned / realistic body for the perched, swimming and wading poses (birds/scan_<id>.glb, built by
   *  tools/blender/fauna/scanbirds.py): the neck base (fractions of the height and of the length from the tail) and
   *  where along the length the head turn reaches full weight */
  scan?: { file: string; neckY: number; neckZ: number; headZ: number };
  /** how deep a swimming bird sits (m below its feet's line; default from its shape) */
  sink?: number;
  /** sound ids and playback rates (src/audio/bank.ts, or synthesised ones from world/fauna/sounds.ts) */
  call?: { id: string; rate: [number, number]; vol: number };
  paint(part: Part, a: number, b: number, info: { tHead: number; tNeck: number }): RGB;
}

// ---- paint helpers
export const hex = (h: number): RGB => [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255];
export const mix = (a: RGB, b: RGB, t: number): RGB => { t = t < 0 ? 0 : t > 1 ? 1 : t; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; };
export const ss = (e0: number, e1: number, x: number) => { const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
const hsh = (x: number, y: number) => { let h = (Math.floor(x) * 374761393 + Math.floor(y) * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
/** streaks: thin dark dashes along a (density 0..1) */
const streak = (a: number, b: number, nA: number, nB: number, dens: number) => { const i = Math.floor(b * nB), f = b * nB - i; const on = hsh(i, Math.floor(a * nA)) < dens; return on ? ss(0.5, 0.15, Math.abs(f - 0.5)) : 0; };
/** bars across a */
const bars = (a: number, n: number, w = 0.35) => { const f = (a * n) % 1; return ss(w, w * 0.4, Math.abs(f - 0.5)); };
/** speckles */
const speck = (a: number, b: number, n: number, dens: number) => { const ia = Math.floor(a * n), ib = Math.floor(b * n * 2); return hsh(ia + 31, ib + 7) < dens ? ss(0.45, 0.2, Math.hypot((a * n) % 1 - 0.5, (b * n * 2) % 1 - 0.5)) : 0; };
const upOf = (b: number) => Math.cos(b * Math.PI * 2);
const sideOf = (b: number) => Math.sin(b * Math.PI * 2);

const SMALL = { perchPitch: 0.38, neckR: 0, eyeFwd: 0.42, billDroop: 0.02, billHook: 0, crest: 0, tailFork: 0, tailUp: 0.06, wingTip: 'pointed' as const, legR: 0.0012, toe: 0.008 };

// ------------------------------------------------------------------------------------------------ the species
export const FLOCK_SPECIES: Record<string, BirdSpecies> = {
  // ---- pine siskin: streaky brown, yellow flashes in the wings and tail; noisy flocks in the conifer tops
  siskin: {
    id: 'siskin', name: 'Pine siskin', life: 'flock', flight: 'undulate', hz: 14, speed: 9, group: [10, 22], scallop: 0.35,
    shape: { ...SMALL, len: 0.07, width: 0.036, depth: 0.034, neck: 0.012, neckR: 0.011, neckUp: 0.65, head: 0.0125, eye: 0.0024, bill: 0.011, billR: 0.003, billW: 1, span: 0.105, chord: 0.04, tail: 0.045, tailW: 0.028, tailFork: 0.008, leg: 0.017 },
    call: { id: 'bird_songbird', rate: [1.25, 1.45], vol: 0.35 },
    paint(p, a, b, I) {
      const brown = hex(0x7a6448), pale = hex(0xe8dcc4), dark = hex(0x2e261d), yel = hex(0xe8c832);
      if (p === 'body') { const up = upOf(b); let c = mix(pale, brown, ss(-0.35, 0.45, up)); c = mix(c, dark, streak(a, b, 22, 28, 0.55) * (0.5 + 0.3 * ss(-0.5, 0.5, up))); if (a > I.tHead) c = mix(c, brown, 0.3); return c; }
      if (p === 'wingTop') { let c = mix(hex(0x4a3c2c), dark, ss(0.4, 0.9, a)); c = mix(c, pale, ss(0.12, 0.0, Math.abs(b - 0.3)) * 0.6 * (a < 0.5 ? 1 : 0)); c = mix(c, yel, ss(0.1, 0.0, Math.abs(b - 0.55)) * ss(0.35, 0.55, a) * ss(0.8, 0.6, a)); return c; }
      if (p === 'wingBot') return mix(hex(0xb8aa94), hex(0x6a5a46), a);
      if (p === 'tailTop' || p === 'tailBot') return mix(mix(dark, yel, ss(0.35, 0.1, a) * ss(0.3, 0.45, Math.abs(b - 0.5))), dark, 0.2);
      if (p === 'bill') return mix(hex(0x6c6660), hex(0x2a2826), a);
      if (p === 'legs') return hex(0x5a4a40);
      return dark;
    },
  },
  // ---- evening grosbeak (male): yellow and olive, black wings with a big white patch, a huge pale bill
  grosbeak: {
    id: 'grosbeak', name: 'Evening grosbeak', life: 'flock', flight: 'undulate', hz: 11, speed: 10, group: [6, 14], scallop: 0.15,
    shape: { ...SMALL, len: 0.1, width: 0.05, depth: 0.048, neck: 0.014, neckR: 0.016, neckUp: 0.6, head: 0.019, eye: 0.0032, bill: 0.017, billR: 0.0085, billW: 1, span: 0.155, chord: 0.058, tail: 0.058, tailW: 0.04, tailFork: 0.006, leg: 0.022, legR: 0.0016, toe: 0.011 },
    call: { id: 'bird_songbird', rate: [0.9, 1.05], vol: 0.45 },
    paint(p, a, b, I) {
      const olive = hex(0x6a5a24), yel = hex(0xe6c22a), black = hex(0x141210), white = hex(0xf2f0e8);
      if (p === 'body') {
        let c = mix(yel, olive, ss(0.75, 0.95, a) * ss(-0.2, 0.6, upOf(b)));
        if (a > I.tNeck) c = mix(olive, hex(0x3a3018), ss(I.tHead, 1, a));
        if (a > I.tHead + 0.04 && upOf(b) > 0.2) c = mix(c, yel, ss(0.2, 0.6, upOf(b)) * ss(I.tHead + 0.1, 0.98, a));
        return c;
      }
      if (p === 'wingTop') return mix(black, white, ss(0.45, 0.55, b) * ss(0.42, 0.3, a));
      if (p === 'wingBot') return mix(hex(0x2a2620), white, ss(0.45, 0.55, b) * ss(0.42, 0.3, a));
      if (p === 'tailTop' || p === 'tailBot') return black;
      if (p === 'bill') return mix(hex(0xd8e0b0), hex(0xb8c890), a);
      if (p === 'legs') return hex(0xc0a090);
      return black;
    },
  },
  // ---- dark-eyed junco: slate grey hood and back, white belly, pink bill, white outer tail feathers; on the ground
  junco: {
    id: 'junco', name: 'Dark-eyed junco', life: 'ground', flight: 'flap', hz: 13, speed: 7, group: [5, 12], scallop: 0.1,
    shape: { ...SMALL, len: 0.08, width: 0.04, depth: 0.04, neck: 0.012, neckR: 0.013, neckUp: 0.6, head: 0.0145, eye: 0.0026, bill: 0.0095, billR: 0.0038, billW: 1, span: 0.115, chord: 0.045, tail: 0.062, tailW: 0.034, tailFork: 0.004, leg: 0.022, toe: 0.009 },
    call: { id: 'bird_songbird', rate: [1.4, 1.6], vol: 0.3 },
    paint(p, a, b, I) {
      const slate = hex(0x4c5058), white = hex(0xeeeee8);
      if (p === 'body') { const up = upOf(b); return a < I.tNeck * 0.92 && up < -0.15 ? mix(slate, white, ss(-0.15, -0.4, up)) : slate; }
      if (p === 'wingTop') return mix(slate, hex(0x34363c), a);
      if (p === 'wingBot') return hex(0x9a9ca0);
      if (p === 'tailTop' || p === 'tailBot') return mix(hex(0x2c2e32), white, ss(0.32, 0.42, Math.abs(b - 0.5)));
      if (p === 'bill') return hex(0xe8b8a8);
      if (p === 'legs') return hex(0xb09080);
      return slate;
    },
  },
  // ---- cedar waxwing: silky tan, a black mask, a crest, yellow tail tips, red wax on the wings
  waxwing: {
    id: 'waxwing', name: 'Cedar waxwing', life: 'flock', flight: 'flap', hz: 12, speed: 10, group: [8, 18], scallop: 0.05,
    shape: { ...SMALL, len: 0.09, width: 0.042, depth: 0.042, neck: 0.013, neckR: 0.014, neckUp: 0.62, head: 0.0155, eye: 0.0027, bill: 0.0085, billR: 0.003, billW: 1.1, crest: 0.016, span: 0.135, chord: 0.05, tail: 0.055, tailW: 0.03, leg: 0.019 },
    call: { id: 'bird_songbird', rate: [1.6, 1.8], vol: 0.25 },
    paint(p, a, b, I) {
      const tan = hex(0xa88a62), grey = hex(0x7a7870), yelb = hex(0xd8cc80), black = hex(0x121010);
      if (p === 'body') {
        const up = upOf(b), sd = Math.abs(sideOf(b));
        let c = a < I.tNeck * 0.8 ? mix(yelb, grey, ss(-0.3, 0.5, up)) : tan;
        if (a > I.tHead + 0.08 && sd > 0.55 && up > -0.3 && up < 0.6) c = mix(c, black, ss(0.55, 0.75, sd));
        return c;
      }
      if (p === 'crest') return tan;
      if (p === 'wingTop') return mix(mix(grey, hex(0x3c3c40), ss(0.55, 0.9, a)), hex(0xd02a1a), ss(0.88, 0.95, b) * ss(0.25, 0.3, a) * ss(0.55, 0.5, a));
      if (p === 'wingBot') return hex(0x8a8880);
      if (p === 'tailTop' || p === 'tailBot') return mix(mix(grey, black, ss(0.6, 0.75, a)), hex(0xf0d020), ss(0.85, 0.92, a));
      if (p === 'bill' || p === 'legs') return black;
      return black;
    },
  },
  // ---- American robin: brick-orange breast, dark grey head, yellow bill; runs and stops on open ground
  robin: {
    id: 'robin', name: 'American robin', life: 'ground', flight: 'flap', hz: 10, speed: 10, group: [1, 3], scallop: 0.05,
    shape: { ...SMALL, len: 0.12, width: 0.055, depth: 0.054, neck: 0.018, neckR: 0.019, neckUp: 0.62, head: 0.02, eye: 0.0036, bill: 0.019, billR: 0.0035, billW: 1, span: 0.18, chord: 0.068, tail: 0.1, tailW: 0.045, tailUp: 0.03, leg: 0.04, legR: 0.0019, toe: 0.014 },
    call: { id: 'bird_thrush', rate: [0.95, 1.08], vol: 0.6 },
    paint(p, a, b, I) {
      const grey = hex(0x5e564c), orange = hex(0xb8541e), dark = hex(0x24221f), white = hex(0xece8e0);
      if (p === 'body') {
        const up = upOf(b);
        if (a > I.tHead) { let c = dark; const sd = Math.abs(sideOf(b)); if (sd > 0.6 && up > -0.1 && up < 0.5) c = mix(c, white, ss(0.08, 0.0, Math.abs(up - 0.25)) * 0.8); if (up < -0.3) c = mix(c, white, streak(a, b, 10, 30, 0.5)); return c; }
        if (a < 0.18 && up < -0.2) return white;
        return mix(orange, grey, ss(-0.2, 0.3, up));
      }
      if (p === 'wingTop') return mix(grey, hex(0x3a342c), ss(0.5, 0.95, a));
      if (p === 'wingBot') return mix(hex(0x8a6a54), grey, a);
      if (p === 'tailTop' || p === 'tailBot') return mix(dark, white, ss(0.9, 0.97, a) * ss(0.4, 0.48, Math.abs(b - 0.5)));
      if (p === 'bill') return mix(hex(0xe0b020), hex(0x6a5a20), ss(0.7, 1, a));
      if (p === 'legs') return hex(0x6a5a50);
      return dark;
    },
  },
  // ---- American crow: glossy black, a heavy bill; walks the ground in gangs, mobs owls and hawks
  crow: {
    id: 'crow', name: 'American crow', life: 'corvid', flight: 'flap', hz: 3.4, speed: 11, group: [3, 7], scallop: 0.12, rough: 0.5, tex: 256,
    shape: { len: 0.22, width: 0.1, depth: 0.095, neck: 0.03, neckR: 0.03, neckUp: 0.5, head: 0.036, eye: 0.0045, eyeFwd: 0.4, bill: 0.05, billR: 0.0115, billW: 1, billDroop: 0.08, billHook: 0.04, crest: 0, tail: 0.165, tailW: 0.075, tailFork: -0.01, tailUp: 0.0, span: 0.44, chord: 0.15, wingTip: 'fingered', leg: 0.065, legR: 0.004, toe: 0.028, perchPitch: 0.25 },
    call: { id: 'bird_raven', rate: [1.3, 1.45], vol: 0.7 },
    paint(p, a, b) {
      const blk = hex(0x0e0f14), sheen = hex(0x262c3e);
      if (p === 'body' || p === 'wingTop' || p === 'tailTop' || p === 'crest') return mix(blk, sheen, 0.35 + 0.3 * Math.sin(a * 9 + b * 5));
      if (p === 'bill' || p === 'legs') return hex(0x101010);
      return blk;
    },
  },
  // ---- red-tailed hawk: brown above, cream below with a streaked belly band, the brick-red tail; soars on thermals
  hawk: {
    id: 'hawk', name: 'Red-tailed hawk', life: 'raptor', flight: 'soar', hz: 2.6, speed: 12, group: [1, 1], scallop: 0.45, tex: 512,
    shape: { len: 0.28, width: 0.14, depth: 0.13, neck: 0.03, neckR: 0.045, neckUp: 0.45, head: 0.047, eye: 0.0062, eyeFwd: 0.7, bill: 0.03, billR: 0.011, billW: 1, billDroop: 0.12, billHook: 0.35, crest: 0, tail: 0.2, tailW: 0.11, tailFork: -0.015, tailUp: 0, span: 0.58, chord: 0.24, wingTip: 'fingered', leg: 0.05, legR: 0.007, toe: 0.03, perchPitch: 0.8 },
    call: { id: 'syn_hawk', rate: [0.95, 1.05], vol: 0.8 },
    paint(p, a, b, I) {
      const brown = hex(0x5a3e28), cream = hex(0xeee0c4), dark = hex(0x2a1e14), rufous = hex(0xb24a22);
      if (p === 'body') {
        const up = upOf(b);
        let c = mix(cream, brown, ss(-0.25, 0.35, up));
        if (up < 0 && a > 0.3 && a < 0.55) c = mix(c, dark, streak(a, b, 14, 26, 0.55) * 0.8);
        if (up > 0) c = mix(c, cream, speck(a, b, 12, 0.3) * 0.5);
        if (a > I.tHead) c = mix(c, hex(0x4a3422), 0.5);
        return c;
      }
      if (p === 'wingTop') return mix(mix(brown, dark, ss(0.6, 1, a)), cream, speck(a, b, 9, 0.25) * 0.45 * ss(0.6, 0.3, a));
      if (p === 'wingBot') {
        let c = mix(cream, hex(0xd8ccb4), a);
        c = mix(c, dark, ss(0.12, 0.05, b) * ss(0.55, 0.35, a));             // the dark patagial bar
        c = mix(c, dark, ss(0.06, 0.0, Math.abs(a - 0.5)) * ss(0.4, 0.2, b));  // the carpal comma
        c = mix(c, hex(0x3a3028), ss(0.85, 0.98, b) + ss(0.85, 0.97, a));     // dark trailing edge and tips
        return mix(c, hex(0x9a8a74), bars(b, 7) * 0.25 * ss(0.5, 0.8, a));
      }
      if (p === 'tailTop') return mix(rufous, dark, ss(0.88, 0.93, a) * 0.8);
      if (p === 'tailBot') return hex(0xe0c8b0);
      if (p === 'bill') return mix(hex(0xd8c040), hex(0x2a2a2c), ss(0.15, 0.3, a));
      if (p === 'legs') return hex(0xe0c040);
      return dark;
    },
  },
  // ---- barred owl: a big round head with a pale ringed face, barred breast, streaked belly, dark eyes; the night
  owl: {
    id: 'owl', name: 'Barred owl', life: 'owl', flight: 'flapglide', hz: 2.2, speed: 7, group: [1, 1], scallop: 0.3, tex: 512,
    shape: { len: 0.25, width: 0.17, depth: 0.17, neck: 0.012, neckR: 0.06, neckUp: 0.9, head: 0.074, eye: 0.0085, eyeFwd: 1.6, bill: 0.022, billR: 0.008, billW: 1, billDroop: 0.6, billHook: 0.5, crest: 0, tail: 0.18, tailW: 0.11, tailFork: -0.02, tailUp: -0.1, span: 0.5, chord: 0.24, wingTip: 'rounded', foldLen: 0.52, leg: 0.03, legR: 0.012, toe: 0.025, perchPitch: 1.0 },
    call: { id: 'bird_owl_barred', rate: [0.97, 1.03], vol: 1 },
    paint(p, a, b, I) {
      const brown = hex(0x6a5a48), pale = hex(0xe4dccc), dark = hex(0x3a2e24);
      if (p === 'body') {
        const up = upOf(b), sd = sideOf(b);
        if (a > I.tHead) {
          // the facial disc: pale with concentric darker rings, facing forward
          const fwd = a - I.tHead;
          const face = ss(-0.15, 0.25, -up * 0.3 + Math.abs(sd) * 0.2 + fwd * 3 - 0.2);
          let c = mix(mix(brown, pale, speck(a, b, 18, 0.4) * 0.5), pale, face);
          c = mix(c, hex(0x8a7a66), face * bars(Math.hypot(sd * 0.6, up * 0.5 + 0.1) + fwd, 6, 0.3) * 0.6);
          return c;
        }
        if (up < 0.2) { if (a > 0.6) return mix(pale, dark, bars(a, 30, 0.3) * 0.7); return mix(pale, hex(0x5a4430), streak(a, b, 9, 18, 0.7) * 0.85); }
        return mix(brown, pale, speck(a, b, 14, 0.35) * 0.6);
      }
      if (p === 'wingTop' || p === 'tailTop') return mix(brown, pale, bars(p === 'wingTop' ? a : a, p === 'wingTop' ? 9 : 6, 0.3) * 0.55);
      if (p === 'wingBot' || p === 'tailBot') return mix(pale, hex(0x8a7a66), bars(a, 8, 0.3) * 0.5);
      if (p === 'bill') return hex(0xe0d080);
      if (p === 'legs') return mix(pale, hex(0x5a5048), ss(0.7, 0.9, a));
      return dark;
    },
  },
  // ---- great blue heron: blue-grey, a white face with a black plume stripe, a long dagger bill and long legs
  heron: {
    id: 'heron', name: 'Great blue heron', life: 'heron', flight: 'flap', hz: 2.0, speed: 9, group: [1, 1], scallop: 0.15, tex: 512,
    scan: { file: 'scan_heron.glb', neckY: 0.6, neckZ: 0.55, headZ: 0.85 },
    shape: { len: 0.42, width: 0.15, depth: 0.15, neck: 0.5, neckR: 0.026, neckUp: 1.1, head: 0.045, eye: 0.0055, eyeFwd: 0.6, bill: 0.14, billR: 0.011, billW: 1, billDroop: 0.0, billHook: 0, crest: 0.05, tail: 0.14, tailW: 0.1, tailFork: 0, tailUp: -0.12, span: 0.88, chord: 0.3, wingTip: 'fingered', foldLen: 0.55, leg: 0.56, legR: 0.007, toe: 0.07, trailLegs: true, perchPitch: 0.35 },
    call: { id: 'bird_raven', rate: [0.55, 0.62], vol: 0.9 },
    paint(p, a, b, I) {
      const blue = hex(0x6a7a8a), lav = hex(0x9a96a0), white = hex(0xeceae4), black = hex(0x18181c), rufous = hex(0x8a5236);
      if (p === 'body') {
        const up = upOf(b), sd = sideOf(b);
        if (a > I.tHead) { let c = white; if (up > 0.1 && Math.abs(sd) > 0.3) c = mix(c, black, ss(0.15, 0.3, up) * ss(0.3, 0.5, Math.abs(sd))); if (up > 0.7) c = mix(c, white, 0.6); return c; }
        if (a > I.tNeck) { let c = lav; if (up < -0.5) c = mix(c, white, 0.7 * streak(a, b, 30, 24, 0.6) + 0.3); return c; }
        let c = mix(lav, blue, ss(-0.3, 0.3, up));
        if (up < -0.5 && a > 0.4) c = mix(c, rufous, 0.35);
        return mix(c, white, streak(a, b, 20, 40, 0.25) * ss(0.2, -0.6, up) * 0.5);
      }
      if (p === 'crest') return black;
      if (p === 'wingTop') return mix(blue, hex(0x2a3038), ss(0.55, 0.85, a) * 0.8 + ss(0.85, 1, b) * 0.4);
      if (p === 'wingBot') return mix(hex(0x5a6672), hex(0x26282c), ss(0.6, 0.9, a));
      if (p === 'tailTop' || p === 'tailBot') return hex(0x5a6672);
      if (p === 'bill') return mix(hex(0xd8a640), hex(0x6a5a30), ss(0.0, 0.4, a) * 0.3 + (b > 0.4 && b < 0.6 ? 0.2 : 0));
      if (p === 'legs') return hex(0x4a4a3a);
      return black;
    },
  },
  // ---- hooded merganser (female): a grey-brown duck with a cinnamon fan crest, a thin dark bill with a yellow base;
  // dives for fish and leads her brood along the shore (scanned body sitting and swimming)
  merganser: {
    id: 'merganser', name: 'Hooded merganser', life: 'duck', flight: 'flap', hz: 6.5, speed: 15, group: [1, 1], scallop: 0.1, tex: 256,
    scan: { file: 'scan_merganser.glb', neckY: 0.55, neckZ: 0.66, headZ: 0.84 }, sink: 0.15,
    shape: { len: 0.26, width: 0.14, depth: 0.11, neck: 0.09, neckR: 0.026, neckUp: 0.85, head: 0.036, eye: 0.0042, eyeFwd: 0.5, bill: 0.042, billR: 0.006, billW: 1, billDroop: 0.0, billHook: 0.12, crest: 0.045, tail: 0.08, tailW: 0.07, tailFork: 0, tailUp: 0.08, span: 0.36, chord: 0.12, wingTip: 'pointed', leg: 0.045, legR: 0.0045, toe: 0.03, perchPitch: 0.08 },
    call: { id: 'syn_quack', rate: [0.7, 0.8], vol: 0.5 },
    paint(p, a, b, I) {
      const brown = hex(0x6a5a4a), grey = hex(0x8a8276), cinn = hex(0x8a5a32), pale = hex(0xd8d0c0);
      if (p === 'body') { const up = upOf(b); if (a > I.tNeck + 0.05) return mix(hex(0x6a5444), cinn, ss(I.tHead, 0.98, a)); return mix(pale, mix(grey, brown, ss(0.2, 0.7, up)), ss(-0.6, -0.1, up)); }
      if (p === 'crest') return cinn;
      if (p === 'wingTop') return mix(mix(brown, hex(0x3a342c), ss(0.55, 0.85, a)), pale, ss(0.6, 0.7, b) * ss(0.4, 0.3, a));
      if (p === 'wingBot') return hex(0xc8c4bc);
      if (p === 'tailTop' || p === 'tailBot') return hex(0x4a443c);
      if (p === 'bill') return mix(hex(0xc0a040), hex(0x2a2622), ss(0.15, 0.35, a));
      if (p === 'legs') return hex(0x8a7a50);
      return brown;
    },
  },
  // ---- hooded merganser drake: the black head with its white fan crest, black back, chestnut flanks, white breast
  merganser_m: {
    id: 'merganser_m', name: 'Hooded merganser', life: 'duck', flight: 'flap', hz: 6.5, speed: 16, group: [2, 4], scallop: 0.0, tex: 256,
    shape: { len: 0.27, width: 0.145, depth: 0.115, neck: 0.09, neckR: 0.028, neckUp: 0.85, head: 0.04, eye: 0.0044, eyeFwd: 0.5, bill: 0.042, billR: 0.006, billW: 1, billDroop: 0.0, billHook: 0.12, crest: 0.06, tail: 0.08, tailW: 0.07, tailFork: 0, tailUp: 0.08, span: 0.37, chord: 0.12, wingTip: 'pointed', leg: 0.045, legR: 0.0045, toe: 0.03, perchPitch: 0.08 },
    call: { id: 'syn_quack', rate: [0.55, 0.6], vol: 0.45 },
    paint(p, a, b, I) {
      const black = hex(0x141416), white = hex(0xf0eee8), chest = hex(0x8a4e2a);
      if (p === 'body') { const up = upOf(b), sd = Math.abs(sideOf(b)); if (a > I.tNeck + 0.05) return a > I.tHead && sd > 0.3 && up > 0 ? mix(black, white, ss(0.2, 0.45, up) * ss(I.tHead + 0.05, I.tHead + 0.2, a)) : black; if (up > 0.5) return black; if (a > 0.62) return mix(white, black, bars(a, 9, 0.18) * 0.8); return up < -0.5 ? hex(0xe8e0d4) : chest; }
      if (p === 'crest') return mix(white, black, ss(0.75, 0.95, a));
      if (p === 'wingTop') return mix(hex(0x2a2a2a), white, ss(0.6, 0.7, b) * ss(0.4, 0.3, a));
      if (p === 'wingBot') return hex(0xd0d0d0);
      if (p === 'tailTop' || p === 'tailBot') return hex(0x3a3a3a);
      if (p === 'bill') return hex(0x1a1a1a);
      if (p === 'legs') return hex(0xa08a50);
      return black;
    },
  },
  // ---- downy ducklings: brown backs, cream fronts, a pale cheek stripe
  duckling: {
    id: 'duckling', name: 'Duckling', life: 'duckling', flight: 'flap', hz: 0, speed: 1.2, group: [1, 1], scallop: 0, tex: 128,
    shape: { len: 0.1, width: 0.07, depth: 0.065, neck: 0.03, neckR: 0.022, neckUp: 0.9, head: 0.03, eye: 0.0035, eyeFwd: 0.5, bill: 0.02, billR: 0.005, billW: 1.2, billDroop: 0, billHook: 0, billFlat: true, crest: 0, tail: 0.015, tailW: 0.03, tailFork: 0, tailUp: 0.2, span: 0.04, chord: 0.03, wingTip: 'rounded', foldLen: 0.8, leg: 0.022, legR: 0.003, toe: 0.012, perchPitch: 0.05 },
    call: { id: 'bird_songbird', rate: [1.8, 2.0], vol: 0.18 },
    paint(p, a, b, I) {
      const brown = hex(0x5a4a34), cream = hex(0xe0d4b0);
      if (p === 'body') { const up = upOf(b); let c = mix(cream, brown, ss(-0.1, 0.4, up)); if (a > I.tHead && Math.abs(sideOf(b)) > 0.5) c = mix(c, cream, ss(0.06, 0.0, Math.abs(up - 0.2)) * 0.8); if (a > I.tHead && up > 0.3) c = mix(c, hex(0x7a4a2a), 0.5); return c; }
      if (p === 'bill') return hex(0x5a4a3a);
      if (p === 'legs') return hex(0x9a7a50);
      return brown;
    },
  },
  // ---- mallard drake: the green head and white collar, chestnut breast, grey flanks, the blue speculum
  mallard: {
    id: 'mallard', name: 'Mallard', life: 'duck', flight: 'flap', hz: 5.5, speed: 15, group: [2, 4], scallop: 0.05, tex: 256,
    scan: { file: 'scan_mallard.glb', neckY: 0.55, neckZ: 0.68, headZ: 0.85 }, sink: 0.19,
    shape: { len: 0.3, width: 0.2, depth: 0.15, neck: 0.1, neckR: 0.032, neckUp: 0.9, head: 0.044, eye: 0.0048, eyeFwd: 0.45, bill: 0.055, billR: 0.012, billW: 1.5, billDroop: 0.05, billHook: 0, billFlat: true, crest: 0, tail: 0.08, tailW: 0.09, tailFork: 0, tailUp: 0.15, span: 0.45, chord: 0.17, wingTip: 'pointed', leg: 0.05, legR: 0.005, toe: 0.035, perchPitch: 0.08 },
    call: { id: 'syn_quack', rate: [0.95, 1.05], vol: 0.7 },
    paint(p, a, b, I) {
      const green = hex(0x1c4a2e), chest = hex(0x6a3a22), grey = hex(0xb0aea6), white = hex(0xf0ece4), black = hex(0x141414);
      if (p === 'body') {
        const up = upOf(b);
        if (a > I.tNeck + 0.08) return green;
        if (a > I.tNeck && a < I.tNeck + 0.08) return white;
        if (a > 0.6) return up < 0.6 ? chest : hex(0x6a645a);
        if (a < 0.14) return black;
        return mix(grey, hex(0x7a746a), ss(0.4, 0.8, up));
      }
      if (p === 'wingTop') { let c = mix(hex(0x8a847a), hex(0x5a554e), ss(0.5, 0.9, a)); return mix(c, hex(0x2a3aa0), ss(0.55, 0.62, b) * ss(0.85, 0.78, b) * ss(0.45, 0.35, a)); }
      if (p === 'wingBot') return hex(0xe0dcd8);
      if (p === 'tailTop' || p === 'tailBot') return white;
      if (p === 'bill') return hex(0xd8c030);
      if (p === 'legs') return hex(0xe87a20);
      return black;
    },
  },
  // ---- ruby-throated hummingbird: emerald back, white below, the male's ruby gorget, a needle bill
  hummer: {
    id: 'hummer', name: 'Ruby-throated hummingbird', life: 'hummer', flight: 'hover', hz: 53, speed: 11, group: [1, 2], scallop: 0.1, rough: 0.45, tex: 128,
    shape: { ...SMALL, len: 0.042, width: 0.02, depth: 0.02, neck: 0.006, neckR: 0.008, neckUp: 0.55, head: 0.0085, eye: 0.0017, eyeFwd: 0.45, bill: 0.019, billR: 0.0012, billW: 1, span: 0.05, chord: 0.016, tail: 0.028, tailW: 0.018, tailFork: 0.006, leg: 0.004, legR: 0.0006, toe: 0.002, foldLen: 0.9 },
    call: { id: 'syn_hum', rate: [0.95, 1.1], vol: 0.35 },
    paint(p, a, b, I) {
      const green = hex(0x3a7a3a), white = hex(0xe6e8e0), ruby = hex(0xb01830);
      if (p === 'body') { const up = upOf(b); if (a > I.tNeck - 0.05 && a < I.tHead + 0.08 && up < -0.2) return ruby; return mix(white, green, ss(-0.4, 0.2, up)); }
      if (p === 'wingTop' || p === 'wingBot') return hex(0x3a3a3e);
      if (p === 'tailTop' || p === 'tailBot') return mix(green, hex(0x1a1a1a), a);
      if (p === 'bill') return hex(0x141414);
      return hex(0x202020);
    },
  },
};
