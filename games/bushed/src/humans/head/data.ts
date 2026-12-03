// r7-faces: the head library (public/assets/humans: heads.json + heads.bin and the textures), built offline from the
// MakeHuman CC0 base mesh and system assets by tools/blender/heads/build_heads.py and make_head_textures.py.
// Loading starts when this module is imported (boot), so heads are ready by the time the first person is built;
// headData() is null until then (buildHuman waits for headsReady and attaches the head when it lands).
import * as THREE from 'three';

export interface HeadManifest {
  arrays: Record<string, { offset: number; type: 'f32' | 'u16' | 'i16' | 'u32'; length: number }>;
  shapes: string[]; expr: string[]; deltaScale: number;
  counts: { head: number; helper: number; landmarks: number; gpu: number; skinTris: number };
  landmarks: string[]; eyeRadius: number; attachments: string[]; masks: string[];
  islands: { dst: Record<string, number[]> };
  skins?: string[]; eyes?: string[];
}
type Arr = Float32Array | Uint16Array | Int16Array | Uint32Array;

export class HeadData {
  readonly rows: number;
  /** sparse deltas: row ids and (x, y, z) in metres */
  readonly deltas = new Map<string, { i: Uint16Array; v: Float32Array }>();
  readonly lm: Record<string, number> = {};
  constructor(readonly man: HeadManifest, private bin: ArrayBuffer) {
    const c = man.counts;
    this.rows = c.head + c.helper + c.landmarks;
    for (const k of [...man.shapes, ...man.expr]) {
      const i = this.arr('d:' + k + ':i') as Uint16Array, q = this.arr('d:' + k + ':v') as Int16Array;
      const v = new Float32Array(q.length);
      for (let j = 0; j < q.length; j++) v[j] = q[j] * man.deltaScale;
      this.deltas.set(k, { i, v });
    }
    man.landmarks.forEach((n, k) => { this.lm[n] = c.head + c.helper + k; });
  }
  arr(name: string): Arr {
    const a = this.man.arrays[name];
    if (!a) throw new Error('[heads] no array ' + name);
    switch (a.type) {
      case 'f32': return new Float32Array(this.bin, a.offset, a.length);
      case 'u16': return new Uint16Array(this.bin, a.offset, a.length);
      case 'i16': return new Int16Array(this.bin, a.offset, a.length);
      default: return new Uint32Array(this.bin, a.offset, a.length);
    }
  }
  has(name: string): boolean { return !!this.man.arrays[name]; }
}

export const HEAD_BASE = 'assets/humans/';
let data: HeadData | null = null;
let failed = false;

async function load(): Promise<HeadData | null> {
  if (typeof fetch === 'undefined') return null;
  try {
    const [m, b] = await Promise.all([
      fetch(HEAD_BASE + 'heads.json').then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json() as Promise<HeadManifest>; }),
      fetch(HEAD_BASE + 'heads.bin').then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.arrayBuffer(); }),
    ]);
    data = new HeadData(m, b);
    return data;
  } catch (e) {
    failed = true;
    console.warn('[heads] the head library did not load; people keep their old heads', e);
    return null;
  }
}

/** resolves with the head library (null if it failed to load) */
// r9-humans: only fetched for the MakeHuman heads (?mhheads); the Gacha Garage people don't need it
const WANT = typeof location !== 'undefined' && new URLSearchParams(location.search).has('mhheads');
export const headsReady: Promise<HeadData | null> = WANT ? load() : Promise.resolve(null);
/** the head library, or null while loading / after a failure */
export function headData(): HeadData | null { return data; }
export function headsFailed(): boolean { return failed; }

// ------------------------------------------------------------------------------------------------ images and textures
const imgs = new Map<string, Promise<HTMLImageElement>>();
/** an image from public/assets/humans (decoded, cached) */
export function headImage(file: string): Promise<HTMLImageElement> {
  let p = imgs.get(file);
  if (!p) {
    p = new Promise((res, rej) => {
      const im = new Image();
      im.decoding = 'async';
      im.onload = () => res(im);
      im.onerror = () => rej(new Error('[heads] ' + file));
      im.src = HEAD_BASE + file;
    });
    imgs.set(file, p);
  }
  return p;
}

const texs = new Map<string, THREE.Texture>();
const loader = new THREE.TextureLoader();
/** a shared texture from public/assets/humans (sRGB unless told otherwise) */
export function headTex(file: string, srgb = true): THREE.Texture {
  let t = texs.get(file);
  if (!t) {
    t = loader.load(HEAD_BASE + file);
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true;
    texs.set(file, t);
  }
  return t;
}
