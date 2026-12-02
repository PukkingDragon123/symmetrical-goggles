// Built creature models cached in IndexedDB (after ODDWORLD's titans/async.ts): the skinned geometry's attributes and
// the two texture pages, keyed by the model's version string. A cached model loads in a few milliseconds instead of
// being rebuilt (seconds). Bump a model's *_MODEL_VERSION whenever its builder changes.
import * as THREE from 'three';
import { pixelTexture, surfaceTextureFrom, furTextureFrom } from './anatomy';
import { BAKED, BAKED_IDS, loadBaked } from './baked';
export { BAKED } from './baked';

export interface Packed {
  attrs: { name: string; a: Float32Array | Uint16Array | Uint32Array; n: number }[];
  index: Uint16Array | Uint32Array; tex: Uint8Array; sd: Uint8Array; W: number; H: number; meta: Record<string, unknown>;
  /** the colour page's drawn mip chain (level 0 is tex) */
  mips?: { data: Uint8Array; width: number; height: number }[];
  /** the fur page (src/creatures/fur), when the model has one */
  fd?: Uint8Array;
}
export interface Built { geo: THREE.BufferGeometry; tex: THREE.DataTexture; sd: THREE.DataTexture; fur?: THREE.DataTexture }

export function pack(m: Built, meta: Record<string, unknown> = {}): Packed {
  const attrs: Packed['attrs'] = [];
  for (const [name, at] of Object.entries(m.geo.attributes)) {
    const a = (at as THREE.BufferAttribute).array as Float32Array | Uint16Array | Uint32Array;
    attrs.push({ name, a: a.slice(), n: (at as THREE.BufferAttribute).itemSize });
  }
  const img = (t: THREE.DataTexture) => (t.image as { data: Uint8Array; width: number; height: number });
  const mips = (m.tex.mipmaps as unknown as { data: Uint8Array; width: number; height: number }[] | undefined)?.map((l) => ({ data: l.data.slice(), width: l.width, height: l.height }));
  return { attrs, index: (m.geo.index!.array as Uint16Array | Uint32Array).slice(), tex: img(m.tex).data.slice(), sd: img(m.sd).data.slice(), W: img(m.tex).width, H: img(m.tex).height, meta, mips, fd: m.fur ? img(m.fur).data.slice() : undefined };
}
export function unpack(p: Packed): Built {
  const geo = new THREE.BufferGeometry();
  for (const a of p.attrs) geo.setAttribute(a.name, new THREE.BufferAttribute(a.a, a.n));
  geo.setIndex(new THREE.BufferAttribute(p.index, 1));
  geo.computeBoundingSphere();
  const mips = p.mips && p.mips.length ? [{ data: p.tex, width: p.W, height: p.H }, ...p.mips.slice(1)] : undefined;
  return { geo, tex: pixelTexture(p.tex, p.W, p.H, mips), sd: surfaceTextureFrom(p.sd, p.W, p.H), fur: p.fd ? furTextureFrom(p.fd, p.W, p.H) : undefined };
}

const DB = 'bushed-creatures', STORE = 'models';
let dbp: Promise<IDBDatabase | null> | null = null;
function db(): Promise<IDBDatabase | null> {
  if (dbp) return dbp;
  dbp = new Promise((res) => {
    try {
      if (typeof indexedDB === 'undefined') return res(null);
      const r = indexedDB.open(DB, 1);
      r.onupgradeneeded = () => { if (!r.result.objectStoreNames.contains(STORE)) r.result.createObjectStore(STORE); };
      r.onsuccess = () => res(r.result);
      r.onerror = () => res(null);
      r.onblocked = () => res(null);
    } catch { res(null); }
  });
  return dbp;
}
// open the database as soon as this module loads: the first lookup (after the first frame) then finds it ready
void db();
export async function cacheGet(key: string): Promise<Packed | null> {
  const d = await db(); if (!d) return null;
  return new Promise((res) => {
    try { const r = d.transaction(STORE, 'readonly').objectStore(STORE).get(key); r.onsuccess = () => res((r.result as Packed) ?? null); r.onerror = () => res(null); } catch { res(null); }
  });
}
export async function cachePut(key: string, p: Packed): Promise<void> {
  const d = await db(); if (!d) return;
  await new Promise<void>((res) => {
    try {
      const tx = d.transaction(STORE, 'readwrite');
      // drop older versions of the same model
      const st = tx.objectStore(STORE), base = key.split('@')[0];
      const keys = st.getAllKeys();
      keys.onsuccess = () => { for (const k of keys.result) if (String(k).split('@')[0] === base && k !== key) st.delete(k); st.put(p, key); };
      tx.oncomplete = () => res(); tx.onerror = () => res(); tx.onabort = () => res();
    } catch { res(); }
  });
}
/** a shared model: from memory, else from the cache, else built in slices (and cached for next time) */
/** a model loader: memory, then (round 7) a baked low-poly glb when the creature has one (baked.ts), then the
 *  IndexedDB cache, then the runtime build. baked: the glb's id, the rig's bone order, whether it grows fur */
export function loader<M extends Built>(key: string, build: () => Promise<M>, revive: (b: Built, meta: Record<string, unknown>) => M, meta: (m: M) => Record<string, unknown>,
  baked?: { id: string; order: () => string[]; fur?: boolean }) {
  let mem: M | null = null, pending: Promise<M> | null = null;
  return {
    get: () => mem,
    set: (m: M) => { mem = m; },
    load(o: { cache?: boolean } = {}): Promise<M> {
      if (mem) return Promise.resolve(mem);
      if (pending) return pending;
      pending = (async () => {
        if (baked && !BAKED.off && BAKED_IDS.has(baked.id)) {
          const b = await loadBaked(baked.id, baked.order(), !!baked.fur).catch((e) => { console.warn('[creatures] baked ' + baked.id + ' missing, building', e); return null; });
          if (b) { mem = b as unknown as M; return mem; }
        }
        if (o.cache !== false) { const c = await cacheGet(key); if (c) { mem = revive(unpack(c), c.meta); return mem; } }
        const m = await build();
        mem = mem ?? m;
        if (o.cache !== false) cachePut(key, pack(m, meta(m))).catch(() => undefined);
        return mem;
      })();
      return pending;
    },
  };
}
