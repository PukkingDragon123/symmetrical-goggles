// r13-arc: the night loop's small state and helpers. Everything that has to survive a save lives in game.flags
// through the story kit (st:* flags), so it saves and loads with the rest of the game:
//
//   st:fear=<0..100>        how frightened you are (climbs with what you witness, falls with sleep, food, daylight)
//   st:debt=<0..9>          hours of sleep you lost last night (caps tomorrow's stamina)
//   st:nx:<event>=<n>       how many times a night event has played
//   st:nl:<event>=<night>   the night it last played (cooldowns count nights)
//   st:sp:<id>              a chapter's set-piece night has been played
//   st:barred, st:win_broken, st:porch_plate=<night>, st:report:<night>, st:cam:<night>
import type { Game } from '../game';
import { has, num, setNum } from '../stories/kit';
import { prologue } from '../stories/prologue';
import * as LAYOUT from '../../world/layout';
import type { Spot } from '../../world/layout';

/** a named place from WORLD's layout (read, never copied: the small world's coordinates move) */
export function spotOf(name: string): Spot | undefined { return (LAYOUT.SPOTS as unknown as Record<string, Spot | undefined>)[name]; }
/**
 * the old big world with its town, store and townsfolk (WORLD's dev flag ?bigworld=1, BIGWORLD in layout.ts). Without
 * it the game is the cabin alone in the bush: people are voices on the CB and paper in the supply box.
 */
export function bigWorld(g: Game): boolean {
  const f = (LAYOUT as unknown as { BIGWORLD?: boolean }).BIGWORLD;
  return typeof f === 'boolean' ? f : !!g.store;
}

export type Phase = 'day' | 'evening' | 'night' | 'dawn';

/** where the day is: work by day, chores from 17:30, the night from 21:00, the last grey hour before 7 */
export function phaseOf(hour: number): Phase {
  if (hour >= 7 && hour < 17.5) return 'day';
  if (hour >= 17.5 && hour < 21) return 'evening';
  if (hour >= 21 || hour < 5.5) return 'night';
  return 'dawn';
}
/** the night that belongs to this hour: night 1 is the prologue's (day 0's evening into day 1) */
export function nightNo(g: Game): number { return g.hour >= 12 ? g.day + 1 : g.day; }

/** the prologue still has the first night: the night loop keeps its hands off */
export function prologueOwns(): boolean { return prologue.beat !== 'off' && prologue.beat !== 'done'; }
/** the story after the first night has begun (the prologue's hand-off contract, as arc.ts reads it) */
export function storyLive(g: Game): boolean {
  if (prologueOwns()) return false;
  return g.flags.has('intro_done') || g.flags.has('free') || g.day >= 1;
}

// ---------------------------------------------------------------------------------------------- fear
export function fear(g: Game): number { return (num(g, 'fear') ?? 0) / 100; }
export function setFear(g: Game, v: number): void {
  const k = Math.round(Math.max(0, Math.min(1, v)) * 100);
  if (k !== (num(g, 'fear') ?? 0)) setNum(g, 'fear', k);
}
export function addFear(g: Game, d: number): void { setFear(g, fear(g) + d); }

// ---------------------------------------------------------------------------------------------- sleep debt
export function debt(g: Game): number { return num(g, 'debt') ?? 0; }
export function setDebt(g: Game, h: number): void { setNum(g, 'debt', Math.max(0, Math.min(9, Math.round(h * 10) / 10))); }

// ---------------------------------------------------------------------------------------------- event history
export function timesPlayed(g: Game, id: string): number { return num(g, `nx:${id}`) ?? 0; }
export function lastNight(g: Game, id: string): number { return num(g, `nl:${id}`) ?? -99; }
export function markPlayed(g: Game, id: string): void {
  setNum(g, `nx:${id}`, timesPlayed(g, id) + 1);
  setNum(g, `nl:${id}`, nightNo(g));
}

export const barred = (g: Game): boolean => has(g, 'barred');
export const windowBroken = (g: Game): boolean => has(g, 'win_broken');

/** a dt-driven clock for scripted beats: waits follow the game's own updates (the harness steps them by hand) */
export class Clock {
  t = 0;
  private waits: { at: number; res: () => void }[] = [];
  private conds: { cond: () => boolean; end: number; res: (ok: boolean) => void }[] = [];
  tick(dt: number): void {
    this.t += dt;
    if (this.waits.length) {
      const due = this.waits.filter((w) => w.at <= this.t);
      if (due.length) { this.waits = this.waits.filter((w) => w.at > this.t); for (const w of due) w.res(); }
    }
    if (this.conds.length) {
      const keep: typeof this.conds = [];
      for (const c of this.conds) {
        let ok = false;
        try { ok = c.cond(); } catch { ok = false; }
        if (ok) c.res(true); else if (this.t >= c.end) c.res(false); else keep.push(c);
      }
      this.conds = keep;
    }
  }
  wait(sec: number): Promise<void> { return new Promise((res) => this.waits.push({ at: this.t + Math.max(0, sec), res })); }
  /** resolves true when cond holds, false after `timeout` seconds */
  until(cond: () => boolean, timeout = 1e9): Promise<boolean> {
    let ok = false;
    try { ok = cond(); } catch { ok = false; }
    if (ok) return Promise.resolve(true);
    return new Promise((res) => this.conds.push({ cond, end: this.t + timeout, res }));
  }
  /** drop every pending wait (resolving them) */
  flush(): void { for (const w of this.waits.splice(0)) w.res(); for (const c of this.conds.splice(0)) c.res(false); }
}
