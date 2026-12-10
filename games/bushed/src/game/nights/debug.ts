// r13-arc: the night director's debug overlay and test hooks.
//
//   ?nights            a small panel (top right): the phase, the night, fear, sleep debt, the evening's prep, tonight's
//                      budget and set-piece, the next event's countdown, the cooldowns; a button per event and per
//                      set-piece (forced as soon as nothing blocks them), skip-to-hour buttons, the director on/off
//   ?scare=a,b         force events once the story is live (ids: knocks porch radio lightning generator moved
//                      hidebehind silence tap voice scratch glass, or sp:knock sp:generator sp:storm sp:siege)
//   window.__nights    { force(id), list(), state(), skipTo(hour), plan(), director, stage, loop, supply, history }
import type { Game } from '../game';
import { EVENT_IDS } from './events';
import { SETPIECES } from './setpieces';
import type { NightDirector } from './director';
import type { Stage } from './stage';
import type { Loop } from './loop';
import type { Supply } from './supply';
import { nightCuts } from './scene';
import { phaseOf, nightNo, storyLive, fear, setFear, debt, timesPlayed, lastNight } from './state';
import { chapter } from '../stories/arc';
import { has } from '../stories/kit';

/** move the clock on to `hour` (tomorrow if it's earlier than now), burning the stove down on the way */
export function skipTo(g: Game, hour: number): void {
  const dh = (hour - g.hour + 24) % 24;
  for (let i = 0; i < Math.round(dh * 6); i++) g.stove.update(600, -1);
  if (g.hour + dh >= 24) { g.day++; g.survival.day = g.day; g.newDay(); }
  g.hour = hour;
}

export function installDebug(g: Game, s: Stage, d: NightDirector, loop: Loop, supply: Supply | null = null): void {
  const q = new URLSearchParams(location.search);
  const state = () => {
    const T = d.tonight;
    return {
      hour: +g.hour.toFixed(2), day: g.day, night: nightNo(g), phase: phaseOf(g.hour), chapter: chapter(g), live: storyLive(g),
      fear: +fear(g).toFixed(2), debt: debt(g), prep: +loop.prep().toFixed(2), chores: loop.chores().map((c) => `${c.done ? 'x' : ' '} ${c.id}`),
      tonight: T ? { n: T.n, budget: T.budget, spent: T.spent, fired: T.fired, nextIn: Math.round(T.nextIn), setpiece: T.setpiece?.id ?? null, spStarted: T.spStarted, spDone: T.spDone } : null,
      running: d.running, queue: [...d.queue], busy: s.busy, goal: s.goal?.text ?? null,
      sp: SETPIECES.map((p) => `${p.id}:${has(g, `sp:${p.id}`) ? 'done' : p.armed(g) ? 'armed' : '-'}`),
      cuts: nightCuts.slice(-6),
      // r13-arc: the end of the road
      road: [...g.flags].filter((f) => /^st:(ord|box|out|boxmail|due|run|job|parcel|tookparcel|gascarry|sold|tabdue|tab_seen)\b/.test(f)).map((f) => f.slice(3)),
    };
  };
  const api = {
    force: (id: string) => d.force(id),
    list: () => [...EVENT_IDS, ...SETPIECES.map((p) => `sp:${p.id}`)],
    state,
    skipTo: (h: number) => skipTo(g, h),
    plan: () => d.plan(),
    fear: (v: number) => setFear(g, v),
    director: d, stage: s, loop, supply,
    history: d.history,
    log: () => [...s.logs.entries()],
  };
  (window as unknown as { __nights: unknown }).__nights = api;

  // ?scare=a,b: queued once the story is live
  const scare = q.get('scare');
  if (scare) {
    const ids = scare.split(',').map((x) => x.trim()).filter(Boolean);
    const f = () => { if (!storyLive(g)) return; for (const id of ids) d.force(id); const i = g.updaters.indexOf(f); if (i >= 0) g.updaters.splice(i, 1); };
    g.updaters.push(f);
  }
  if (!q.has('nights')) return;

  // ---- the panel
  const el = document.createElement('div');
  el.id = 'nights-debug';
  el.style.cssText = 'position:fixed;top:8px;right:8px;z-index:99999;width:300px;max-height:92vh;overflow:auto;background:rgba(10,12,14,.86);color:#d8d4c8;font:11px/1.35 var(--ui-serif);padding:8px 10px;border:1px solid #3a3c3a;border-radius:6px;pointer-events:auto';
  const info = document.createElement('pre');
  info.style.cssText = 'margin:0 0 6px;white-space:pre-wrap';
  el.appendChild(info);
  const row = (label: string, ids: string[], fn: (id: string) => void) => {
    const r = document.createElement('div');
    r.style.cssText = 'margin:4px 0;display:flex;flex-wrap:wrap;gap:3px';
    const t = document.createElement('span'); t.textContent = label; t.style.cssText = 'width:100%;color:#9a968a'; r.appendChild(t);
    for (const id of ids) {
      const b = document.createElement('button');
      b.textContent = id;
      b.style.cssText = 'font:10px var(--ui-serif);background:#26292a;color:#e8e4d8;border:1px solid #444;border-radius:3px;padding:2px 5px;cursor:pointer';
      b.onclick = (e) => { e.stopPropagation(); fn(id); };
      r.appendChild(b);
    }
    el.appendChild(r);
  };
  row('force an event', EVENT_IDS, (id) => d.force(id));
  row('force a set-piece', SETPIECES.map((p) => `sp:${p.id}`), (id) => d.force(id));
  row('skip to', ['17:30', '21:00', '23:30', '2:47', '5:20', '7:00'], (h) => { const [a, b] = h.split(':').map(Number); skipTo(g, a + b / 60); });
  if (supply) row('the road', ['truck run', 'call Pruneau\'s'], (id) => { if (id === 'truck run') supply.run(); else void supply.call(); });
  row('director', ['on/off', 'plan', 'fear 0', 'fear .8'], (id) => { if (id === 'on/off') d.enabled = !d.enabled; if (id === 'plan') d.plan(); if (id === 'fear 0') setFear(g, 0); if (id === 'fear .8') setFear(g, 0.8); });
  document.body.appendChild(el);
  let t = 0;
  g.updaters.push((dt) => {
    t -= dt;
    if (t > 0) return;
    t = 0.5;
    const st = state();
    const cd = EVENT_IDS.map((id) => `${id.padEnd(10)} x${timesPlayed(g, id)} last ${lastNight(g, id) < 0 ? '-' : lastNight(g, id)}`).join('\n');
    const T = st.tonight;
    info.textContent = `${d.enabled ? '' : '[DIRECTOR OFF]\n'}night ${st.night}  ${st.phase}  ${Math.floor(g.hour)}:${String(Math.floor((g.hour % 1) * 60)).padStart(2, '0')}  ch ${st.chapter}${st.live ? '' : '  (story not live)'}\n`
      + `fear ${st.fear}  debt ${st.debt}h  prep ${st.prep}\n${st.chores.join('  ')}\n`
      + (T ? `budget ${T.spent}/${T.budget}  next ${T.nextIn}s  sp ${T.setpiece ?? '-'}${T.spStarted ? (T.spDone ? ' (done)' : ' (on)') : ''}\nfired ${T.fired.join(' ') || '-'}\n` : 'no plan yet\n')
      + `running ${st.running ?? '-'}  queue ${st.queue.join(' ') || '-'}\n${st.sp.join(' ')}\n${st.goal ? `goal: ${st.goal}\n` : ''}road ${st.road.join(' ') || '-'}\n\n${cd}`;
  });
}
