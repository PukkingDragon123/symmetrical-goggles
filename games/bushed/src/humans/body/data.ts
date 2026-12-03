// r7-faces pass 2: the body library (public/assets/humans/body.json + body.bin) built offline from the MakeHuman CC0
// base mesh by tools/blender/heads/build_body.py: a decimated body below the neck, sparse shape deltas, MakeHuman's
// skinning weights folded onto retarget bones, the joints, skin UVs. Loading starts when this module is imported.
export interface BodyManifest {
  arrays: Record<string, { offset: number; type: 'f32' | 'u16' | 'i16'; length: number }>;
  rb: string[]; landmarks: string[]; shapes: string[]; deltaScale: number;
  counts: { verts: number; tris: number; landmarks: number };
}

export class BodyData {
  readonly rows: number;
  readonly deltas = new Map<string, { i: Uint16Array; v: Float32Array }>();
  readonly lm: Record<string, number> = {};
  constructor(readonly man: BodyManifest, private bin: ArrayBuffer) {
    this.rows = man.counts.verts + man.counts.landmarks;
    for (const k of man.shapes) {
      const i = this.arr('d:' + k + ':i') as Uint16Array, q = this.arr('d:' + k + ':v') as Int16Array;
      const v = new Float32Array(q.length);
      for (let j = 0; j < q.length; j++) v[j] = q[j] * man.deltaScale;
      this.deltas.set(k, { i, v });
    }
    man.landmarks.forEach((n, k) => { this.lm[n] = man.counts.verts + k; });
  }
  arr(name: string): Float32Array | Uint16Array | Int16Array {
    const a = this.man.arrays[name];
    if (!a) throw new Error('[bodies] no array ' + name);
    return a.type === 'f32' ? new Float32Array(this.bin, a.offset, a.length) : a.type === 'u16' ? new Uint16Array(this.bin, a.offset, a.length) : new Int16Array(this.bin, a.offset, a.length);
  }
}

let data: BodyData | null = null;
let failed = false;
async function load(): Promise<BodyData | null> {
  if (typeof fetch === 'undefined') return null;
  try {
    const [m, b] = await Promise.all([
      fetch('assets/humans/body.json').then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json() as Promise<BodyManifest>; }),
      fetch('assets/humans/body.bin').then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.arrayBuffer(); }),
    ]);
    data = new BodyData(m, b);
    return data;
  } catch (e) {
    failed = true;
    console.warn('[bodies] the body library did not load; people keep their old bodies', e);
    return null;
  }
}
// r9-humans: only fetched for the MakeHuman bodies (?mhheads)
const WANT = typeof location !== 'undefined' && new URLSearchParams(location.search).has('mhheads');
export const bodyReady: Promise<BodyData | null> = WANT ? load() : Promise.resolve(null);
export function bodyData(): BodyData | null { return data; }
export function bodyFailed(): boolean { return failed; }
