// r7-faces: a HumanLook -> the head's recipe: MakeHuman shape weights (sex, age, build and the look's face numbers,
// plus a little seeded variety so two variants of one look are two different people), the skin photo, hair cards,
// beard, brows, lashes, eye colour and the colours everything is tinted with.
import type { HumanLook } from '../looks';
import { Rng } from '../../core/rng';

export type HairCards = 'short' | 'crew' | 'shaggy' | 'ponytail' | 'bob' | 'receding' | 'thin' | null;
export type ScalpLayer = 'scalp' | 'reced' | 'thin' | null;
export interface HeadRecipe {
  w: Record<string, number>;
  kid: boolean; fem: number; age: number;
  skin: string; skinRGB: [number, number, number]; ruddy: number;
  hair: HairCards; hairTex: string | null; scalp: ScalpLayer; scalpAmt: number; hairCol: [number, number, number];
  brow: 'bushy' | 'male' | 'female' | 'thin'; browCol: [number, number, number]; lash: 'male' | 'female';
  /** stubble darkness on the jaw / upper lip (skin layer), beard shells: length in metres (0 none) */
  stubble: number; mustStubble: number; beardLen: number; beardDrop: number; must: 'none' | 'short' | 'walrus';
  beardCol: [number, number, number];
  eye: string;
}

const hex = (h: string): [number, number, number] => { const n = parseInt(h.replace('#', ''), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
const mix = (a: number[], b: number[], t: number): [number, number, number] => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const cl = (v: number, a = 0, b = 1) => (v < a ? a : v > b ? b : v);

// eye colours the MakeHuman textures cover (sRGB of the iris, roughly)
const EYES: [string, number[]][] = [['brown', [92, 52, 30]], ['brownlight', [130, 90, 50]], ['blue', [90, 130, 170]], ['deepblue', [50, 80, 130]],
  ['green', [80, 110, 70]], ['grey', [110, 118, 125]], ['bluegreen', [70, 110, 120]], ['ice', [150, 170, 185]]];

export function recipe(L: HumanLook, skinRGB: [number, number, number], skins: string[], eyes: string[]): HeadRecipe {
  const r = new Rng((L.seed * 7919) ^ 0x5eed);
  const j = (a: number) => (r.next() - 0.5) * 2 * a;
  const b = L.build, F = L.face;
  const kid = b.s < 0.82;
  const fem = cl(b.fem);
  const age = kid ? 0 : cl(L.age);
  const w: Record<string, number> = {};
  const add = (k: string, v: number) => { if (Math.abs(v) > 1e-3) w[k] = (w[k] || 0) + v; };
  // sex x age (MakeHuman: child ~11, young ~25, old ~90): BUSHED's age 0 = twenty-something, 1 = eighty-odd
  const old = kid ? 0 : cl((age - 0.08) / 0.95) ** 1.15;
  const young = kid ? 0 : 1 - old;
  for (const [s, k] of [['m', 1 - fem], ['f', fem]] as [string, number][]) {
    if (kid) add(s + '_child', k * 0.85), add(s + '_young', k * 0.15);
    else { add(s + '_young', k * young); add(s + '_old', k * old * 0.9); add(s + '_young', k * old * 0.1); }
  }
  // build: heavy people carry it in the cheeks and under the jaw, lean ones in the temples
  const heavy = cl((b.mass - 1.05) * 3 + b.belly * 0.6, 0, 1.4);
  add('cheekFull', heavy * 0.7); add('neckDouble', heavy * 0.6); add('neckThick', heavy * 0.5 + (b.chest || 0) * 0.3);
  add('hollow', cl((0.95 - b.mass) * 3, 0, 1) * 0.6 + F.hollow * 0.7);
  add('muscle', cl(b.chest || 0) * 0.6);
  // the look's face numbers
  const sg = (k: string, v: number) => add(v >= 0 ? k + '+' : k + '-', Math.abs(v));
  sg('jaw', (F.jaw - 1) * 9 + j(0.25)); sg('chin', (F.chin - 1) * 10 + j(0.25)); sg('cheek', (F.cheek - 1) * 8 + j(0.25));
  sg('wide', (F.wide - 1) * 5 + j(0.15)); sg('long', (F.long - 1) * 5 + j(0.15));
  add('brow+', cl((F.brow - 1) * 0.9 + (1 - fem) * 0.2 + j(0.1), 0, 1)); add('browLow', cl((F.brow - 1) * 0.5, 0, 0.6));
  sg('noseW', (F.nose.w - 1) * 3.5 + j(0.3)); sg('noseL', (F.nose.len - 1) * 3 + age * 0.35 + j(0.25));
  add('hump', cl(F.nose.bump * 220 + j(0.2), 0, 1)); add('crook', cl(F.nose.crook * 120, 0, 0.6));
  add('bulb', cl(F.nose.bulb * 0.8 + age * 0.2, 0, 1)); add('noseOut', cl(j(0.3) + 0.1, 0, 0.5));
  add('ears+', cl((F.ears - 1) * 3 + age * 0.4, 0, 1.2)); add('lobes', age * 0.8); add('earsOut', cl(j(0.4) + 0.15, 0, 0.6));
  sg('lips', (F.lips - 1) * 1.6 - age * 0.25 + fem * 0.2);
  sg('mouthW', j(0.3));
  add('cleft', cl(j(0.6), 0, 0.5) * (1 - fem));
  // age: a longer nose, drooping corners, bags, hooded lids, thin temples, an older skull
  add('headAge', age * 0.7); add('eyeBags', age * 0.8); add('mouthDown', age * 0.5); add('lidFold', age * 0.5);
  add('temple-', age * 0.5);
  // a little more of everyone's own (seeded) so crowds are people
  add('round', cl(j(0.4), 0, 0.4)); add('chinH+', cl(j(0.5), 0, 0.5)); add('flare', cl(j(0.5), 0, 0.5));
  add('browAngle', cl(j(0.3), 0, 0.2) * (1 - fem));

  // ---- skin photo: sex x age band x tone
  const band = kid ? 'young' : age < 0.33 ? 'young' : age < 0.68 ? 'middle' : 'old';
  const sx = fem > 0.5 ? 'f' : 'm';
  const tone = luminanceTone(skinRGB);
  const toneKey = tone > 0.62 ? 'dark' : tone > 0.4 ? 'medium' : 'light';
  const want = [`${band}_${sx}_${toneKey}`, `${band === 'old' ? 'middle' : band}_${sx}_${toneKey}`, `young_${sx}_${toneKey}`, `middle_${sx}_${toneKey}`, `${band}_${sx}_light`, `middle_${sx}_light`];
  const skin = want.find((k) => skins.includes(k)) || skins[0] || 'middle_m_light';

  // ---- hair
  const st = L.hair.style;
  // a horseshoe of short white hair reads best as the scalp layer alone (cards would stand off the skull like wings)
  // (thin white hair too: sparse cards read as patches on an old man's crown)
  // receding and thinning hair: a fringe of short cards round the sides and back, lying close to the scalp
  const hairCards: HairCards = st === 'bald' ? null : st === 'receding' || st === 'thin' ? 'receding' : st === 'short' ? 'short' : st === 'crew' ? 'crew' : st === 'shaggy' ? 'shaggy'
    : st === 'ponytail' || st === 'twintails' || st === 'bun' ? 'ponytail' : st === 'long' || st === 'bob' || st === 'perm' ? 'bob' : 'short'; // r10-humans: + the new cuts
  const hairTex = hairCards === 'receding' ? 'crew' : hairCards;
  const scalp: ScalpLayer = st === 'bald' ? 'reced' : st === 'receding' ? 'reced' : st === 'thin' ? 'thin' : 'scalp';
  const scalpAmt = st === 'bald' ? 0.35 : st === 'thin' ? 1.1 : st === 'receding' ? 1.15 : 1;
  const hc = hex(L.hair.color);
  const hairCol = mix(hc, [hc[0] * 0.92, hc[1] * 0.92, hc[2] * 0.92], 1);
  // ---- facial hair
  const fh = L.facial;
  const male = fem < 0.5 && !kid;
  let stubble = male ? 0.12 + age * 0.05 : 0, mustStubble = stubble, beardLen = 0, beardDrop = 0;
  let must: HeadRecipe['must'] = 'none';
  let beardCol = hairCol;
  if (fh === 'stubble') { stubble = 0.8; mustStubble = 0.8; }
  if (fh === 'whiteStubble') { stubble = 0.75; mustStubble = 0.75; beardCol = [176, 170, 160]; }
  if (fh === 'moustache') { must = 'short'; stubble = Math.max(stubble, 0.3); mustStubble = 1; }
  if (fh === 'walrus') { must = 'walrus'; stubble = Math.max(stubble, 0.28); mustStubble = 1; }
  if (fh === 'beard') { beardLen = 0.011; beardDrop = 0.012; must = 'short'; stubble = 1; mustStubble = 1; }
  if (fh === 'fullBeard') { beardLen = 0.013; beardDrop = 0.03; must = 'short'; stubble = 1; mustStubble = 1; }
  if (L.hair.grey > 0.5 && fh !== 'whiteStubble') beardCol = mix(hairCol, [176, 168, 158], 0.4);   // white whiskers read warm grey, not blue-white
  // ---- brows, lashes, eyes
  const brow: HeadRecipe['brow'] = kid ? 'thin' : fem > 0.5 ? 'female' : F.brow > 1.35 || age > 0.75 ? 'bushy' : 'male';  // female: eyebrow001
  const browCol = L.hair.grey > 0.5 ? mix(hairCol, [96, 88, 80], 0.28) : mix(hairCol, [20, 14, 10], 0.25);
  const ec = hex(L.face.eye);
  let eye = eyes[0] || 'brown', best = 1e9;
  for (const [k, c] of EYES) { if (!eyes.includes(k)) continue; const d = (c[0] - ec[0]) ** 2 + (c[1] - ec[1]) ** 2 + (c[2] - ec[2]) ** 2; if (d < best) { best = d; eye = k; } }
  return {
    w, kid, fem, age, skin, skinRGB, ruddy: cl(L.skin.ruddy), hair: hairCards, hairTex, scalp, scalpAmt, hairCol,
    brow, browCol, lash: fem > 0.5 ? 'female' : 'male', stubble, mustStubble, beardLen, beardDrop, must, beardCol, eye,
  };
}

/** 0 pale .. 1 deep, from an sRGB skin colour */
function luminanceTone(c: [number, number, number]): number {
  const l = (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255;
  return cl((0.86 - l) / 0.62);
}
