// r13-arc: the night scare director. Each night it sets a budget (by chapter, how well the evening was prepared,
// fear, the weather, the power) and spends it one event at a time, spaced out, picked by weight from what fits the
// moment (inside, outside, at a window, a storm, the power off). It never repeats an event in a night, keeps to each
// event's cooldown in nights, weighs down what has played before, and never fires during a conversation, a page held
// up, a cutscene, sleep or the menu. A chapter's set-piece night (setpieces.ts) takes the night over when it's due.
//
//   ?nights            the debug overlay (debug.ts): the plan, the cooldowns, buttons to force any event
//   ?scare=<id>[,id]   force events as soon as the story is live (ids: EVENT_IDS, or sp:<set-piece id>)
import type { Game } from '../game';
import { has, set } from '../stories/kit';
import { chapter } from '../stories/arc';
import { homeInstalled } from '../../world/power/api';
import { EVENTS, eventById, gutter, type NightEvent } from './events';
import { SETPIECES, type SetPiece } from './setpieces';
import type { Stage } from './stage';
import { phaseOf, nightNo, storyLive, fear, addFear, timesPlayed, lastNight, markPlayed } from './state';

export interface Tonight {
  n: number;
  budget: number;
  spent: number;
  fired: string[];
  /** real seconds to the next event (counts only while you're awake and free) */
  nextIn: number;
  setpiece: SetPiece | null;
  spStarted: boolean;
  spDone: boolean;
  prep: number;
}

export class NightDirector {
  tonight: Tonight | null = null;
  running: string | null = null;
  queue: string[] = [];
  /** off: no scares at all (the debug overlay's switch, the finale) */
  enabled = true;
  /** prep (0..1) for tonight, from the evening chores (loop.ts sets it) */
  prep: () => number = () => 0.5;
  /** a story moment owns the night (the finale): hold everything */
  hold: () => boolean = () => false;
  readonly history: { n: number; id: string; hour: number; forced: boolean }[] = [];

  constructor(readonly g: Game, readonly s: Stage) {}

  /** the night's plan: how much happens and whether a set-piece is due */
  plan(n = nightNo(this.g)): Tonight {
    const g = this.g, ch = Math.min(5, chapter(g));
    const prep = this.prep();
    const base = [2, 2, 3, 4, 5, 3, 1][Math.min(6, ch)];
    const stormy = Math.max(g.weather.storm, g.weather.rain * 0.7) > 0.5 ? 1 : 0;
    const dark = homeInstalled() && !g.home.power.on ? 1 : 0;
    const after = has(g, 'end:cook') ? -2 : has(g, 'end:gone') ? 2 : 0;
    const budget = Math.max(0, Math.round(base * (1.3 - 0.8 * prep) + fear(g) * 1.5 + stormy + dark + after));
    const sp = SETPIECES.find((p) => !has(g, `sp:${p.id}`) && p.armed(g)) ?? null;
    this.tonight = { n, budget: sp ? Math.max(1, Math.round(budget * 0.5)) : budget, spent: 0, fired: [], nextIn: this.gap(true), setpiece: sp, spStarted: false, spDone: false, prep };
    return this.tonight;
  }

  /** real seconds between events: shorter as fear and the chapter climb */
  gap(first = false): number {
    const g = this.g;
    const k = Math.max(45, 150 - fear(g) * 60 - chapter(g) * 14);
    return (first ? 0.6 : 1) * k * (0.7 + Math.random() * 0.6);
  }

  /** nothing may start now */
  blocked(): boolean {
    const g = this.g;
    if (!this.enabled || this.hold() || this.s.busy) return true;
    if (g.mode !== 'walk') return true;
    return this.s.inDialogue();
  }

  /** weights of every event right now (0 where it can't) */
  weights(): { id: string; w: number; why?: string }[] {
    const g = this.g, n = nightNo(g), ch = chapter(g);
    return EVENTS.map((e) => {
      if (ch < e.minCh) return { id: e.id, w: 0, why: `chapter ${e.minCh}` };
      if (this.tonight?.fired.includes(e.id) && e.id !== 'hidebehind') return { id: e.id, w: 0, why: 'tonight' };
      if (n - lastNight(g, e.id) <= e.cooldown && lastNight(g, e.id) > 0 && e.cooldown > 0) return { id: e.id, w: 0, why: `cooldown ${e.cooldown}` };
      let w = 0;
      try { w = e.weight(this.s); } catch { w = 0; }
      return { id: e.id, w: w * Math.pow(0.45, timesPlayed(g, e.id)) };
    });
  }

  pick(): NightEvent | null {
    const ws = this.weights().filter((x) => x.w > 0);
    const tot = ws.reduce((a, b) => a + b.w, 0);
    if (tot <= 0) return null;
    let r = Math.random() * tot;
    for (const x of ws) { r -= x.w; if (r <= 0) return eventById(x.id) ?? null; }
    return eventById(ws[ws.length - 1].id) ?? null;
  }

  /** play one event (forced: from the debug overlay or a set-piece) */
  async run(e: NightEvent, forced = false): Promise<void> {
    const g = this.g;
    this.running = e.id;
    if (this.tonight) { this.tonight.fired.push(e.id); this.tonight.spent++; }
    markPlayed(g, e.id);
    this.history.push({ n: nightNo(g), id: e.id, hour: g.hour, forced });
    addFear(g, e.fear * (this.s.inCabin() ? 1 : 1.2));
    console.info(`[nights] ${e.id} (night ${nightNo(g)}, ${g.hour.toFixed(2)}h${forced ? ', forced' : ''})`);
    try { await e.run(this.s, forced); } catch (err) { console.warn('[nights] event', e.id, err); }
    gutter();
    this.running = null;
  }

  /** force an event (or `sp:<id>` for a set-piece): runs as soon as nothing blocks it */
  force(id: string): void { this.queue.push(id); }

  update(dt: number): void {
    const g = this.g;
    if (!storyLive(g)) return;
    const ph = phaseOf(g.hour);
    if (ph === 'night' && (!this.tonight || this.tonight.n !== nightNo(g))) this.plan();
    if (this.running) return;
    if (this.queue.length && !this.blocked()) {
      const id = this.queue.shift()!;
      if (id.startsWith('sp:')) { const sp = SETPIECES.find((p) => p.id === id.slice(3)); if (sp) void this.runSetPiece(sp, true); }
      else { const e = eventById(id); if (e) void this.run(e, true); }
      return;
    }
    const T = this.tonight;
    if (ph !== 'night' || !T || T.n !== nightNo(g) || this.blocked()) return;
    // the chapter's set-piece takes the night when its moment comes
    if (T.setpiece && !T.spStarted && T.setpiece.ready(g, this.s)) { void this.runSetPiece(T.setpiece, false); return; }
    if (T.setpiece && T.spStarted && !T.spDone) return;
    if (T.spent >= T.budget) return;
    T.nextIn -= dt;
    if (T.nextIn > 0) return;
    const e = this.pick();
    T.nextIn = this.gap();
    if (e) void this.run(e);
  }

  async runSetPiece(sp: SetPiece, forced: boolean): Promise<void> {
    const g = this.g;
    if (!this.tonight || this.tonight.n !== nightNo(g)) this.plan();
    const T = this.tonight!;
    T.setpiece = sp; T.spStarted = true;
    this.running = `sp:${sp.id}`;
    set(g, `sp:${sp.id}`);
    this.history.push({ n: nightNo(g), id: `sp:${sp.id}`, hour: g.hour, forced });
    console.info(`[nights] set-piece ${sp.id} (night ${nightNo(g)}, ${g.hour.toFixed(2)}h${forced ? ', forced' : ''})`);
    try { await sp.run(g, this.s, this); } catch (err) { console.warn('[nights] set-piece', sp.id, err); }
    T.spDone = true;
    this.running = null;
    this.s.busy = false;
  }

  /** an event inside a set-piece (counted, cooled down, logged like any other) */
  async play(id: string): Promise<void> { const e = eventById(id); if (e) await this.runInner(e); }
  private async runInner(e: NightEvent): Promise<void> {
    const g = this.g;
    if (this.tonight && !this.tonight.fired.includes(e.id)) this.tonight.fired.push(e.id);
    markPlayed(g, e.id);
    this.history.push({ n: nightNo(g), id: e.id, hour: g.hour, forced: false });
    addFear(g, e.fear);
    try { await e.run(this.s, true); } catch (err) { console.warn('[nights] event', e.id, err); }
  }

  /** what the sleep wrapper asks: is something still due tonight (so it wakes you for it)? */
  due(): boolean {
    const T = this.tonight;
    if (!T || T.n !== nightNo(this.g)) return true;
    return (!!T.setpiece && !T.spStarted) || T.spent < T.budget;
  }
}
