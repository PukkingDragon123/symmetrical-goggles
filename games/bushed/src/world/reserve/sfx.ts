// r11-world: the reserve's sounds (synthesised by tools/reserve/make_sfx.py into public/assets/sfx/reserve), added to
// the sound bank at install so audio.play / game.sound find them by id like any other.
import { SOUNDS, type SoundDef } from '../../audio/bank';

const v = (path: string, n = 1): string[] =>
  n === 1 ? [`assets/sfx/reserve/${path}.ogg`] : Array.from({ length: n }, (_, i) => `assets/sfx/reserve/${path}_${i + 1}.ogg`);
const S = (files: string[], vol: number, refDist = 3, maxDist = 60, rateJitter = 0.05, extra: Partial<SoundDef> = {}): SoundDef =>
  ({ files, vol, cat: 'sfx', spatial: true, refDist, maxDist, rateJitter, ...extra });

export const RESERVE_SOUNDS: Record<string, SoundDef> = {
  water_splash: S(v('water_splash', 3), 0.9, 4, 90, 0.08),
  water_plop: S(v('water_plop', 3), 0.7, 2, 50, 0.12),
  oar_stroke: S(v('oar_stroke', 2), 0.7, 2, 40, 0.06),
  bell_dock: S(v('bell_dock'), 1.0, 8, 300, 0.02),
  bell_big: S(v('bell_big'), 1.0, 10, 400, 0.02),
  bell_service: S(v('bell_service'), 0.7, 2, 30, 0.03),
  chime: S(v('chime', 3), 0.5, 2, 30, 0.04),
  pump_stroke: S(v('pump_stroke', 2), 0.8, 2, 40, 0.06),
  radio_static: S(v('radio_static'), 0.5, 2, 25, 0, { loop: true }),
  radio_tune: S(v('radio_tune'), 0.5, 2, 25, 0),
  creak: S(v('creak', 2), 0.6, 2, 30, 0.1),
  rope_pulley: S(v('rope_pulley'), 0.6, 2, 30, 0.05),
  vend: S(v('vend'), 0.7, 2, 30, 0.03),
  metal_clank: S(v('metal_clank'), 0.8, 3, 50, 0.06),
  coin_slot: S(v('coin_slot'), 0.7, 1.5, 20, 0.04),
  nessie_moan: S(v('nessie_moan', 2), 1.0, 30, 700, 0.05),
  nessie_blow: S(v('nessie_blow'), 0.9, 15, 300, 0.05),
  nessie_surface: S(v('nessie_surface'), 1.0, 20, 400, 0.04),
  nessie_dive: S(v('nessie_dive'), 1.0, 20, 400, 0.04),
};

export function registerReserveSounds(): void {
  for (const [k, d] of Object.entries(RESERVE_SOUNDS)) if (!SOUNDS[k]) SOUNDS[k] = d;
}
