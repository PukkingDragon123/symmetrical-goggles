// @ts-nocheck
// r10-humans: ported verbatim from the author's current Gacha Garage (gg-latest src/people/faceTypes.js, Dec 3); BUSHED changes are tagged r10-humans.
// Seeded face types: every person gets their own face from their seed (crowds vary), drawn from real faces rather
// than one template. makeSpec() fills whatever a preset left open in spec.face; a preset or a named character sets
// any of these to fix them. Read by src/people/blocky.js (the head's jaw / chin / nose / ears) and face.js (paint).
//   eyeShape  almond | round | narrow | droopy | upturned | hooded | sleepy | deepset
//   browShape straight | arched | soft | thick | thin | angled | worried | bushy | flat
//   nose      straight | button | broad | long | hooked | snub | small | roman      (+ noseK: size)
//   mouthShape even | wide | small | thin | full | down | smirk | pout | bow
//   jaw       square | round | narrow | wide | heart | long   (+ chinW, chinZ: chin width, jut)
//   earK (ear size), wrinkles 0..1, bags 0..1 (under the eyes), moles [[x, y]...] (x -1..1 of the half face, y 0 chin
//   .. 1 crown), blush, stubble, freckles, cheekLine (a dimple / smile line), lidCrease, browGap, ink (line weight)

const hashStr = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
function rng(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** The named characters' fixed face types (sharper, inked heavier: they're the cast). */
export const CAST_FACES = {
  rohan: { eyeShape: 'upturned', browShape: 'angled', nose: 'long', mouthShape: 'smirk', jaw: 'narrow', chinZ: 0.012, ink: 1.35, bags: 0.2, earK: 0.95 },
  josuke: { eyeShape: 'almond', browShape: 'thick', nose: 'straight', mouthShape: 'even', jaw: 'square', chinW: 1.12, chinZ: 0.01, ink: 1.3, cheekLine: 0.6 },
  okuyasu: { eyeShape: 'narrow', browShape: 'bushy', nose: 'broad', mouthShape: 'wide', jaw: 'wide', chinW: 1.2, ink: 1.35, bags: 0.25, earK: 1.15 },
  hatoda: { eyeShape: 'droopy', browShape: 'bushy', nose: 'button', mouthShape: 'thin', jaw: 'round', wrinkles: 0.9, bags: 0.8, moles: [[0.42, 0.36]] },
  gonta: { eyeShape: 'upturned', browShape: 'arched', nose: 'snub', mouthShape: 'smirk', jaw: 'round', freckles: 0.75, ink: 1.15 },
  kuromaru: { eyeShape: 'hooded', browShape: 'arched', nose: 'roman', mouthShape: 'thin', jaw: 'long', ink: 1.3, bags: 0.55, moles: [[-0.36, 0.3]] },
  gomuzo: { eyeShape: 'round', browShape: 'thick', nose: 'button', mouthShape: 'wide', jaw: 'wide', ink: 1.3, cheekLine: 1 },
  yabuki: { eyeShape: 'deepset', browShape: 'bushy', nose: 'broad', mouthShape: 'down', jaw: 'square', wrinkles: 0.4, bags: 0.5 },
  kusaka: { eyeShape: 'almond', browShape: 'soft', nose: 'small', mouthShape: 'bow', jaw: 'heart', freckles: 0.5, moles: [] },
  kappa: { eyeShape: 'round', browShape: 'thin', nose: 'button', mouthShape: 'wide', jaw: 'round', moles: [], wrinkles: 0, freckles: 0 },
  tanuki: { eyeShape: 'round', browShape: 'soft', nose: 'broad', mouthShape: 'smirk', jaw: 'round', cheekLine: 0.8, moles: [] },
  yurei: { eyeShape: 'droopy', browShape: 'thin', nose: 'small', mouthShape: 'small', jaw: 'narrow', bags: 0.7, moles: [], freckles: 0, blush: 0 },
  ninja: { eyeShape: 'narrow', browShape: 'angled', nose: 'straight', mouthShape: 'thin', jaw: 'square', ink: 1.25, moles: [] },
  gramps: { eyeShape: 'droopy', browShape: 'bushy', nose: 'broad', mouthShape: 'down', jaw: 'wide', wrinkles: 1, bags: 0.9, moles: [[0.55, 0.52]] },
  tetsu: { eyeShape: 'narrow', browShape: 'thin', nose: 'straight', mouthShape: 'smirk', jaw: 'long', chinZ: 0.014, ink: 1.35, cheekLine: 0.3, moles: [[0.6, 0.62]] },
  kannushi: { eyeShape: 'droopy', browShape: 'bushy', nose: 'long', mouthShape: 'thin', jaw: 'narrow', wrinkles: 1, bags: 0.6, moles: [] },
  tsuribito: { eyeShape: 'deepset', browShape: 'bushy', nose: 'broad', mouthShape: 'wide', jaw: 'square', wrinkles: 1, bags: 0.7, moles: [[-0.4, 0.3]] },
  jogger: { eyeShape: 'almond', browShape: 'soft', nose: 'small', mouthShape: 'even', jaw: 'heart', freckles: 0.2, moles: [] },
};

/** Fill the open face fields of spec.face from the person's seed (deterministic; explicit fields win). */
export function applyFaceType(spec) {
  const F = spec.face || (spec.face = {});
  for (const [k, v] of Object.entries(CAST_FACES[spec.id] || {})) if (F[k] === undefined) F[k] = v;
  if (CAST_FACES[spec.id] && F.moles === undefined) F.moles = [];
  const r = rng(hashStr(`${spec.id}|${spec.seed}|face`));
  const pick = (a) => a[Math.floor(r() * a.length)];
  const rr = (a, b) => a + (b - a) * r();
  const ch = (p) => r() < p;
  const f = spec.sex === 'f', age = spec.age, kid = age === 'kid', teen = age === 'teen', elder = age === 'elder', adult = !kid && !teen;
  const set = (k, v) => { if (F[k] === undefined) F[k] = v; };
  // draw every value (so a preset fixing one field doesn't reshuffle the rest), then keep the open ones
  const eye = kid ? pick(['round', 'round', 'almond', 'upturned', 'round']) : pick(f
    ? ['almond', 'almond', 'round', 'upturned', 'narrow', 'droopy', 'hooded', 'sleepy', 'deepset']
    : ['almond', 'narrow', 'narrow', 'droopy', 'hooded', 'deepset', 'round', 'sleepy', 'upturned']);
  const brow = kid ? pick(['soft', 'soft', 'arched', 'straight', 'worried']) : pick(f
    ? ['arched', 'arched', 'thin', 'soft', 'straight', 'angled', 'worried', 'flat']
    : elder ? ['bushy', 'bushy', 'thick', 'straight', 'angled', 'worried', 'flat'] : ['straight', 'thick', 'thick', 'angled', 'flat', 'arched', 'bushy', 'worried', 'soft']);
  const nose = kid ? pick(['button', 'button', 'snub', 'small']) : pick(f
    ? ['small', 'button', 'straight', 'snub', 'straight', 'long', 'broad', 'roman']
    : ['straight', 'straight', 'broad', 'long', 'hooked', 'roman', 'button', 'snub', 'broad']);
  const mouth = kid ? pick(['small', 'even', 'bow', 'wide', 'pout']) : pick(f
    ? ['even', 'full', 'bow', 'small', 'wide', 'thin', 'pout', 'smirk', 'down']
    : ['even', 'wide', 'thin', 'thin', 'down', 'smirk', 'full', 'small', 'even']);
  const jaw = kid ? pick(['round', 'round', 'wide', 'heart']) : pick(f
    ? ['round', 'heart', 'narrow', 'round', 'long', 'square', 'wide']
    : ['square', 'square', 'wide', 'long', 'round', 'narrow', 'heart']);
  set('eyeShape', eye); set('browShape', brow); set('nose', nose); set('mouthShape', mouth); set('jaw', jaw);
  set('chinW', rr(0.88, 1.12)); set('chinZ', rr(-0.014, 0.014) * (kid ? 0.4 : 1));
  set('earK', rr(0.86, 1.22)); set('noseK', rr(0.9, 1.12) * (f ? 0.95 : 1));
  set('wrinkles', elder ? rr(0.55, 1) : adult ? (ch(0.45) ? rr(0.12, 0.5) : 0) : 0);
  set('bags', elder ? rr(0.4, 1) : adult ? rr(0, 0.45) : 0);
  const nm = ch(kid ? 0.15 : 0.45) ? (ch(0.3) ? 2 : 1) : 0, moles = [];
  for (let i = 0; i < nm; i++) {
    const spot = pick([[0.55, 0.36], [0.35, 0.22], [0.62, 0.48], [0.18, 0.12], [0.5, 0.7], [0.75, 0.3], [0.28, 0.42]]);
    moles.push([spot[0] * (ch(0.5) ? 1 : -1) + rr(-0.06, 0.06), spot[1] + rr(-0.03, 0.03)]);
  }
  set('moles', moles);
  set('blush', kid ? rr(0.35, 0.6) : f ? rr(0.18, 0.45) : rr(0.06, 0.3));
  set('stubble', !f && adult && ch(0.32) ? rr(0.18, 0.62) : 0);
  set('freckles', ch(kid ? 0.2 : 0.07) ? rr(0.4, 0.85) : 0);
  set('cheekLine', ch(0.3) ? rr(0.4, 1) : 0);
  set('lidCrease', rr(0.6, 1.2));
  set('browGap', rr(0.85, 1.2));
  set('ink', rr(0.9, 1.2));
  set('cheekK', rr(0.95, 1.06)); // cheekbone width (src/people/head.js)
  return F;
}
