// HumanLook (BUSHED's bush-country vocabulary: setts, suspenders, toques, logger boots...) -> the Gacha Garage
// people Spec that the body plan, the atlas painter and the face painter read (./gg).
import type { HumanLook } from './looks';
import type { Spec, RGB, Check, Top, Outer, Bottom, Shoes, Hat, FaceSpec, Acc, Gloves } from './gg/types';
import { applyFaceType } from './gg/faceTypes'; // r10-humans

const rgb = (h: string): RGB => { const n = parseInt(h.replace('#', ''), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
const mix = (a: RGB, b: RGB, t: number): RGB => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const cl = (v: number, a = 0, b = 1) => (v < a ? a : v > b ? b : v);

// Gacha Garage's skin palette, pale to deep
const SKIN: RGB[] = [[246, 220, 204], [243, 214, 192], [236, 200, 170], [224, 180, 142], [214, 163, 122], [192, 138, 96], [160, 106, 70], [140, 90, 60], [94, 58, 40]];
function skinOf(tone: number, ruddy: number): RGB {
  const t = cl(tone) * (SKIN.length - 1), i = Math.min(SKIN.length - 2, Math.floor(t));
  const c = mix(SKIN[i], SKIN[i + 1], t - i);
  const r = mix(c, [226, 128, 108], ruddy * 0.16 * (1 - tone * 0.6));
  // r9-humans: photo skin albedo, a shade under GG's gacha palette (pale faces blew out under the store lamps)
  return [r[0] * 0.92, r[1] * 0.875, r[2] * 0.86];
}
const check = (s: { stripes: [string, number][]; twill?: boolean; brushed?: number }): Check =>
  ({ stripes: s.stripes.map(([c, w]) => [rgb(c), w / 1000 * 1.35]), twill: s.twill, brushed: s.brushed });

const HAIR: Record<string, string> = { bald: 'bald', short: 'short', crew: 'buzz', receding: 'bald', thin: 'buzz', shaggy: 'messy', ponytail: 'ponytail', long: 'long', bob: 'bob', perm: 'perm', bun: 'bun', twintails: 'twintails' }; // r10-humans: + long, bob, perm, bun, twintails

export function lookToSpec(L: HumanLook): Spec {
  const b = L.build, kid = b.s < 0.82;
  const sex = b.fem > 0.5 ? 'f' : 'm';
  const age = kid ? 'kid' : L.age >= 0.7 ? 'elder' : 'adult';
  const H = 1.78 * b.s * (kid ? 0.9 : 1);
  const hairCol = rgb(L.hair.color);
  const hair = { style: HAIR[L.hair.style] || 'short', col: hairCol, grey: L.hair.grey > 0.5 ? 1 : 0, part: L.seed % 2 ? 1 : -1, volume: 1,
    hi: L.hair.grey > 0.5 ? [250, 250, 248] as RGB : hairCol[0] < 80 ? mix(hairCol, [176, 180, 214], 0.75) : mix(hairCol, [255, 244, 222], 0.55) };
  const fh = L.facial;
  const face: FaceSpec = {
    ...faceTypeOf(L), // r10-humans
    iris: rgb(L.face.eye), lid: 'double', tilt: 0.25 + L.face.eyeTilt * 0.4, blush: 0.15 + L.skin.ruddy * 0.35,
    browW: 0.8 + L.face.brow * 0.35, lipFull: L.face.lips, wrinkles: L.age > 0.5 ? +(0.35 + 0.65 * (L.age - 0.5) / 0.5).toFixed(2) : 0, spots: L.age > 0.8 ? 1 : 0, // r10-humans: graded
    stubble: fh === 'stubble' ? 0.75 : fh === 'whiteStubble' ? 0.6 : fh === 'beard' || fh === 'fullBeard' ? 0.5 : fh === 'moustache' ? 0.3 : sex === 'm' && !kid ? 0.12 : 0,
    mustache: fh === 'walrus' ? 'walrus' : fh === 'moustache' || fh === 'beard' || fh === 'fullBeard',
    beard: fh === 'fullBeard' ? 1 : fh === 'beard' ? 0.55 : 0,
  };
  if (fh === 'whiteStubble') face.browCol = mix(hairCol, [200, 196, 190], 0.5);
  // tops
  const S = L.shirt;
  const top: Top = {
    kind: S.kind === 'tee' ? 'tee' : S.kind, col: S.color ? rgb(S.color) : S.sett ? rgb(S.sett.stripes[0][0]) : [120, 40, 30],
    sleeve: S.sleeve, tuck: S.tucked, under: S.undershirt ? rgb(S.undershirt) : undefined,
  };
  if (S.sett) top.check = check(S.sett);
  if (L.extras?.patch) top.patch = L.extras.patch;
  // the outer layer
  let outer: Outer | null = null;
  const OL = L.outer;
  if (OL.kind !== 'none') outer = { kind: OL.kind, col: rgb(OL.color || '#6a5034'), col2: OL.color2 ? rgb(OL.color2) : undefined, open: OL.open, check: OL.sett ? check(OL.sett) : undefined };
  // bottoms
  const bottom: Bottom = { kind: L.legs.kind === 'khaki' ? 'slacks' : L.legs.kind, col: rgb(L.legs.color), belt: L.belt ? rgb(L.belt) : undefined, stagged: L.legs.stagged, noCrease: true };
  if (L.legs.kind === 'coveralls') { bottom.col = top.col; top.tuck = true; }
  const fk = L.feet.kind, boot = fk === 'logger' || fk === 'hiker' || fk === 'work'; // r10-humans: the remake's boots + a style
  const shoes: Shoes = { kind: fk === 'shoe' ? 'oxford' : boot ? 'boots' : fk, style: boot ? fk : undefined, col: rgb(L.feet.color), col2: fk === 'hiker' ? mix(rgb(L.feet.color), [190, 60, 40], 0.5) : undefined };
  // hats
  const hk = L.hat.kind;
  const hat: Hat | null = hk === 'none' ? null : {
    kind: hk === 'toque' || hk === 'toquePom' ? 'toque' : hk === 'capFlaps' ? 'trapper' : 'cap',
    col: rgb(L.hat.color || '#2e3134'), col2: L.hat.color2 ? rgb(L.hat.color2) : undefined, pom: hk === 'toquePom',
  };
  const gloves: Gloves | null = L.hands.kind === 'bare' ? null : { kind: L.hands.kind === 'knit' ? 'knit' : 'work', col: rgb(L.hands.color || '#b8894f'), cuff: L.hands.kind === 'leather' ? mix(rgb(L.hands.color || '#b8894f'), [60, 40, 30], 0.35) : undefined };
  const acc: Acc[] = [];
  if (L.apron) acc.push({ kind: 'apron', col: rgb(L.apron) });
  const style = kid ? 'kid' : L.age > 0.75 ? 'elder' : b.mass > 1.15 ? 'heavy' : b.fem > 0.5 ? 'normal' : L.age < 0.15 ? 'young' : 'normal';
  const spec: Spec = {
    id: L.name, name: L.name, seed: L.seed, body: bodyOf(L, kid),
    sex, age, H, build: cl(0.55 + 0.25 * b.bw + 0.2 * b.mass, 0.85, 1.25), belly: b.belly * 1.1, bust: b.fem > 0.5 ? 0.9 : 0,
    skin: skinOf(L.skin.tone, L.skin.ruddy), hair, face,
    glasses: L.glasses === 'none' ? null : { kind: 'round', col: [112, 84, 46], thick: 1.7, chain: L.glasses === 'readingChain' }, // r10-humans: a heavier, darker wire (was 1 px of pale gold: lost in-game)
    hat, top, outer, bottom, shoes, socks: { col: [120, 110, 100] }, legs: 'socks',
    acc, suspenders: L.suspenders ? rgb(L.suspenders) : null, gloves,
    wear: L.wear, grease: L.grease || 0,
    walk: { style, hunch: b.hunch },
    bulk: outer?.kind === 'parka' ? 1 : outer?.kind === 'mackinaw' ? 0.45 : outer?.kind === 'chore' ? 0.3 : outer?.kind === 'quiltVest' ? 0.35 : 0,
  };
  applyFaceType(spec); // r10-humans: whatever the look leaves open, seeded from the person
  return spec;
}

/** r10-humans: the remake's body type for a look (its build numbers stay on top: bulk, belly, hunch) */
function bodyOf(L: HumanLook, kid: boolean): string {
  const b = L.build;
  if (kid) return b.mass > 1.1 ? 'chubby' : 'average';
  if (L.age > 0.75 && b.hunch > 0.3) return 'stooped';
  if (b.mass > 1.18 && b.belly > 0.5) return 'heavy';
  if (b.mass > 1.15 && b.bw > 1.1) return 'stocky';
  if (b.belly > 0.45 && b.mass > 1.0) return 'chubby';
  if (b.s > 1.03 && b.mass < 0.95) return 'lanky';
  if (b.mass < 0.9) return b.fem > 0.5 ? 'petite' : 'slim';
  return 'average';
}

/** r10-humans: the look's own face numbers as the remake's face types (the rest is seeded: gg/faceTypes.ts) */
function faceTypeOf(L: HumanLook): Partial<FaceSpec> {
  const f = L.face, n = f.nose, F: Partial<FaceSpec> = {};
  F.jaw = f.jaw >= 1.06 ? 'square' : f.wide >= 1.04 ? 'wide' : f.long >= 1.05 ? 'long' : f.jaw <= 0.95 ? 'narrow' : f.cheek >= 1.05 ? 'round' : undefined;
  F.chinW = 0.9 + (f.chin - 0.9) * 1.2;
  F.nose = n.bulb >= 0.7 ? 'broad' : n.len >= 1.15 ? 'long' : n.bump >= 0.0025 ? 'roman' : n.crook >= 0.002 ? 'hooked' : n.w <= 0.92 ? 'small' : undefined;
  F.noseK = 0.92 + (n.len - 1) * 0.4 + (n.w - 1) * 0.3;
  F.earK = f.ears;
  F.browShape = f.brow >= 1.4 ? 'bushy' : f.brow >= 1.2 ? 'thick' : f.brow <= 0.8 ? 'thin' : undefined;
  F.eyeShape = f.eyeTilt <= -0.2 ? 'droopy' : L.age > 0.8 ? 'hooded' : f.eyeTilt >= 0.3 ? 'upturned' : undefined;
  F.mouthShape = f.lips <= 0.8 ? 'thin' : f.lips >= 1.15 ? 'full' : undefined;
  for (const k of Object.keys(F) as (keyof FaceSpec)[]) if (F[k] === undefined) delete F[k];
  return F;
}
