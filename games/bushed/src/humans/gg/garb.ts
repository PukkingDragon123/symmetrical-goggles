// @ts-nocheck
// r10-humans: ported verbatim from the author's current Gacha Garage (gg-latest src/people/garb.js, Dec 3); BUSHED changes are tagged r10-humans.
// Outfit extras the box-segment body can't do on its own, requested by a spec and added with the hair shells:
//   spec.garb = { coat: { len } }   the long skirts of a delinquent's gakuran (a chōran): two panels split front and
//                                   back that ride on the thighs, from just above the jacket hem down to `len` of the
//                                   way to the knee (1 = knee). Painted like the trousers by default (same cloth for a
//                                   school uniform); src/npc/looks.js retouches seams and buttons.
import { seg } from './body';
import { keepClear } from './bodyTypes';

export function garbSegments(spec, P) {
  const S = [], H = P.H, coat = spec.garb?.coat;
  if (coat) {
    const y1 = P.hipY + 0.03 * H, y0 = P.hipY - (P.hipY - P.kneeY) * (coat.len ?? 0.8);
    const xi = 0.0025 * H; // the opening down the middle
    // (a body type's belly / hips: the skirts stand as clear of them as on the average body, bodyTypes.js keepClear)
    const A = P.avg || P, k = (Q, y, a, b, c) => [Q.hipsX * a + b * H, Q.hipsZ * c + b * H, Q.hipsZ * c + b * H];
    const [wT, zT] = keepClear(P, y1, k(P, y1, 1.07, 0.004, 1.1), -0.003 * H, k(A, y1, 1.07, 0.004, 1.1));
    const [wB, zB] = keepClear(P, P.hipY, k(P, y0, 1.2, 0.006, 1.32), -0.004 * H, k(A, y0, 1.2, 0.006, 1.32));
    const top = [(xi + wT) / 2, -0.003 * H, (wT - xi) / 2, zT];
    const bot = [(xi + wB) / 2, -0.004 * H, (wB - xi) / 2, zB];
    S.push(seg('coat', 'thighL', 'body', y0, y1, bot, top, { ch: 0.3, mirror: true, caps: 'bot', dens: 0.9 }));
  }
  return S;
}
