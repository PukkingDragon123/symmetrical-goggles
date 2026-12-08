// r10-tourist: BUSHED BOBBLERS, series 1: bobblehead blind boxes of the folks around Kettle Lake, sold at the
// tourist centre beside Pruneau's. Nine figures, one of them a secret chase figure (the Sasquatch, gold base).
// The models are Blender-built (tools/blender/tourist/props.py: bb_<id>_body / bb_<id>_head in bobble.glb), painted
// from each person's look (src/humans/looks.ts, src/game/stories/people.ts).
// The collection is kept in game.flags (bobble:<id>=<count>, saved with the game) and mirrored in localStorage so a
// figure opened before the first save is not lost.

export type Rarity = 'common' | 'uncommon' | 'rare' | 'secret';
export interface Bobbler { id: string; name: string; title: string; rarity: Rarity; weight: number; blurb: string }

export const SERIES: Bobbler[] = [
  { id: 'gerard', name: 'Gérard', title: 'Gérard Pruneau, storekeeper', rarity: 'common', weight: 17, blurb: 'Walrus moustache, cardigan, the tartan he has worn since 1974.' },
  { id: 'odile', name: 'Odile', title: 'Odile, behind the till', rarity: 'common', weight: 17, blurb: 'Knows what you owe, what you need and who you were with.' },
  { id: 'doug', name: 'Doug', title: 'Doug, camping dad', rarity: 'common', weight: 17, blurb: 'Quilted vest, a cap, an axe he is still learning.' },
  { id: 'jojo', name: 'Jojo', title: 'Jojo, nine and three-quarters', rarity: 'common', weight: 17, blurb: 'Pom-pom toque. Will tell you about the thing in the lake.' },
  { id: 'lucien', name: 'Lucien', title: 'Lucien, camp cook', rarity: 'uncommon', weight: 10, blurb: 'Bannock, flapjacks, opinions.' },
  { id: 'hollis', name: 'Hollis', title: 'Hollis, old-timer', rarity: 'uncommon', weight: 10, blurb: 'Remembers the camp. Will not say what happened to it.' },
  { id: 'esko', name: 'Esko', title: 'Esko, trapper', rarity: 'rare', weight: 5, blurb: 'Buffalo-check mackinaw. Smells of bait, even in vinyl.' },
  { id: 'megan', name: 'Megan', title: 'Megan, park ranger', rarity: 'rare', weight: 5, blurb: 'Reserve parka. Writes everything down.' },
  { id: 'bigfoot', name: 'Sasquatch', title: 'THE SASQUATCH (secret chase figure)', rarity: 'secret', weight: 2, blurb: 'Gold base. One in fifty boxes. He was here first.' },
];

export const PRICE = 6;
export const RARITY_LABEL: Record<Rarity, string> = { common: 'Common', uncommon: 'Uncommon', rare: 'Rare', secret: 'SECRET' };

const LS = 'bushed.bobblers.v1';

interface FlagHost { flags: Set<string> }

function readLS(): Record<string, number> {
  try { return JSON.parse(localStorage.getItem(LS) ?? '{}') as Record<string, number>; } catch { return {}; }
}

/** how many of each figure the player has opened */
export function collection(g: FlagHost): Record<string, number> {
  const out: Record<string, number> = { ...readLS() };
  for (const f of g.flags) {
    if (!f.startsWith('bobble:')) continue;
    const [id, n] = f.slice(7).split('=');
    out[id] = Math.max(out[id] ?? 0, Number(n) || 0);
  }
  return out;
}

export function record(g: FlagHost, id: string): number {
  const c = collection(g);
  const n = (c[id] ?? 0) + 1;
  for (const f of [...g.flags]) if (f.startsWith(`bobble:${id}=`)) g.flags.delete(f);
  g.flags.add(`bobble:${id}=${n}`);
  c[id] = n;
  try { localStorage.setItem(LS, JSON.stringify(c)); } catch { /* private mode */ }
  return n;
}

/** a weighted draw; a box never repeats the last figure twice running (the shopkeeper shakes them) */
export function draw(rand: () => number, last?: string): Bobbler {
  for (let k = 0; k < 4; k++) {
    const total = SERIES.reduce((s, b) => s + b.weight, 0);
    let r = rand() * total;
    for (const b of SERIES) { r -= b.weight; if (r <= 0) { if (b.id !== last || k === 3) return b; break; } }
  }
  return SERIES[0];
}
