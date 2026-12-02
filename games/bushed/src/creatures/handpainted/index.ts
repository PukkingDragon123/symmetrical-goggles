// Hand-painted creature maps (main-thread side of ./core.ts). Every creature material asks for its colour and sd
// pages through here (rig.ts creatureMaterial({ paint })): the call returns new textures at once, still holding the
// source pixels, and a worker repaints them in the background (a second or so after load); the textures update in
// place, so materials, fur shells and depth materials that share them follow without a rebuild. One paint per source
// texture (memoised), so every clone of an animal shares the painted pages.
//   const { map, sd } = paintedMaps(srcMap, srcSd, { mesh: skinnedMesh, opts: { style: 'fur' } });
//   await paintsSettled();   // test pages: every paint queued so far is done
import * as THREE from 'three';
import { handPaint, type PaintIn, type PaintOpts, type PaintOut } from './core';

export type { PaintOpts, PaintStyle, CoatZone } from './core';
export interface PaintReq {
  /** the skinned mesh the texture is worn by (its rest pose gives the model-space positions) */
  mesh?: THREE.SkinnedMesh | THREE.Mesh;
  /** or the geometry, already in model space (+y up, +z forward, metres) */
  geo?: THREE.BufferGeometry;
  opts?: PaintOpts;
  /** a name for logs */
  name?: string;
  /** memo key when one source texture is painted several ways (animal variants: a fox from the dog) */
  key?: string;
}
export interface PaintedMaps { map: THREE.DataTexture; sd: THREE.DataTexture | null; done: Promise<void> }

const memo = new WeakMap<THREE.Texture, PaintedMaps>();
const memoKey = new Map<string, PaintedMaps>();
/** test pages: off shows the creatures as they were before round 7 (source pages, nearest filtering) */
export const paintSwitch = { enabled: true };
let pending = 0;
const waiters: (() => void)[] = [];
const log: string[] = [];
/** stats of the paints so far (test pages) */
export function paintLog(): string[] { return log; }
/** resolves when every paint queued so far has finished */
export function paintsSettled(): Promise<void> { return pending ? new Promise((r) => waiters.push(r)) : Promise.resolve(); }
function settle() { if (--pending <= 0) { pending = 0; for (const w of waiters.splice(0)) w(); } }

// ---- a small worker pool
interface Job { id: number; job: PaintIn; res: (o: PaintOut) => void; rej: (e: unknown) => void }
let workers: Worker[] | null = null, noWorker = false;
const busy = new Map<Worker, Job | null>(); const queue: Job[] = [];
let nextId = 1;
function pool(): Worker[] | null {
  if (workers || noWorker) return workers;
  try {
    // one worker: the pages are painted one after another in the background (a 2048 page needs ~250 MB while it
    // is being painted; two at once on a busy machine is too much)
    const n = 1;
    workers = [];
    for (let i = 0; i < n; i++) {
      const w = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
      w.onmessage = (e: MessageEvent<{ id: number; out?: PaintOut; error?: string }>) => {
        const j = busy.get(w); busy.set(w, null);
        if (j) { if (e.data.out) j.res(e.data.out); else j.rej(new Error(e.data.error)); }
        pump();
      };
      w.onerror = (e) => { const j = busy.get(w); busy.set(w, null); if (j) j.rej(e); pump(); };
      workers.push(w); busy.set(w, null);
    }
  } catch { noWorker = true; workers = null; }
  return workers;
}
function pump() {
  if (!workers) return;
  for (const w of workers) {
    if (busy.get(w) || !queue.length) continue;
    const j = queue.shift()!; busy.set(w, j);
    const tr: Transferable[] = [j.job.col.buffer as ArrayBuffer];
    if (j.job.sd) tr.push(j.job.sd.buffer as ArrayBuffer);
    if (j.job.pos) tr.push(j.job.pos.buffer as ArrayBuffer);
    if (j.job.uv) tr.push(j.job.uv.buffer as ArrayBuffer);
    if (j.job.index) tr.push(j.job.index.buffer as ArrayBuffer);
    if (j.job.detail) tr.push(j.job.detail.data.buffer as ArrayBuffer);
    w.postMessage({ id: j.id, job: j.job }, tr);
  }
}
function run(job: PaintIn): Promise<PaintOut> {
  const ws = pool();
  if (!ws) return new Promise((res, rej) => setTimeout(() => { try { res(handPaint(job)); } catch (e) { rej(e); } }, 0));
  return new Promise((res, rej) => { queue.push({ id: nextId++, job, res, rej }); pump(); });
}

// ---- pixels of a texture (DataTexture data, or an image drawn to a canvas)
function pixels(t: THREE.Texture): { data: Uint8Array; W: number; H: number } | null {
  const img = t.image as { data?: ArrayLike<number>; width: number; height: number } | undefined;
  if (!img || !img.width || !img.height) return null;
  if (img.data) {
    if (!(img.data instanceof Uint8Array) && !(img.data instanceof Uint8ClampedArray)) return null;
    const d = img.data as Uint8Array;
    if (d.length < img.width * img.height * 4) return null;
    return { data: new Uint8Array(d.buffer.slice(d.byteOffset, d.byteOffset + img.width * img.height * 4)), W: img.width, H: img.height };
  }
  try {
    const cv = typeof OffscreenCanvas !== 'undefined' ? new OffscreenCanvas(img.width, img.height) : Object.assign(document.createElement('canvas'), { width: img.width, height: img.height });
    const cx = (cv as HTMLCanvasElement).getContext('2d', { willReadFrequently: true }) as CanvasRenderingContext2D;
    cx.drawImage(img as unknown as CanvasImageSource, 0, 0);
    // images uploaded with flipY (a three.js default for non-glTF textures) sample row 0 at v = 1: hand the painter
    // rows in sampling order
    const id = cx.getImageData(0, 0, img.width, img.height);
    const data = new Uint8Array(id.data.buffer);
    if (t.flipY) flipRows(data, img.width, img.height);
    return { data, W: img.width, H: img.height };
  } catch { return null; }
}
function flipRows(d: Uint8Array, W: number, H: number) {
  const row = new Uint8Array(W * 4);
  for (let y = 0; y < H >> 1; y++) { const a = y * W * 4, b = (H - 1 - y) * W * 4; row.set(d.subarray(a, a + W * 4)); d.copyWithin(a, b, b + W * 4); d.set(row, b); }
}
/** model-space rest positions, UVs and index of the mesh the texture is painted for */
function geometry(req: PaintReq): { pos: Float32Array; uv: Float32Array; index: Uint32Array | null } | null {
  const g = req.mesh ? req.mesh.geometry : req.geo;
  if (!g) return null;
  const P = g.attributes.position as THREE.BufferAttribute | undefined, U = g.attributes.uv as THREE.BufferAttribute | undefined;
  if (!P || !U) return null;
  const n = P.count, pos = new Float32Array(n * 3), uv = new Float32Array(n * 2);
  const v = new THREE.Vector3();
  const m = req.mesh;
  if (m) {
    let root: THREE.Object3D = m; while (root.parent) root = root.parent;
    root.updateMatrixWorld(true);
    const sk = (m as THREE.SkinnedMesh).isSkinnedMesh ? (m as THREE.SkinnedMesh) : null;
    sk?.skeleton.update();
    for (let i = 0; i < n; i++) {
      v.fromBufferAttribute(P, i);
      if (sk) sk.applyBoneTransform(i, v);
      v.applyMatrix4(m.matrixWorld);
      pos[i * 3] = v.x; pos[i * 3 + 1] = v.y; pos[i * 3 + 2] = v.z;
    }
  } else for (let i = 0; i < n; i++) { pos[i * 3] = P.getX(i); pos[i * 3 + 1] = P.getY(i); pos[i * 3 + 2] = P.getZ(i); }
  for (let i = 0; i < n; i++) { uv[i * 2] = U.getX(i); uv[i * 2 + 1] = U.getY(i); }
  const ix = g.index ? new Uint32Array(g.index.array as ArrayLike<number>) : null;
  return { pos, uv, index: ix };
}

// ---- the photographed detail (assets/textures/creatures/detail_*.png: high-passed luminance, 128 = none)
const details = new Map<string, Promise<{ data: Uint8Array; W: number; H: number } | null>>();
function detailFor(name: string | null): Promise<{ data: Uint8Array; W: number; H: number } | null> {
  if (!name) return Promise.resolve(null);
  let p = details.get(name);
  if (!p) {
    p = fetch(new URL('assets/textures/creatures/detail_' + name + '.png', document.baseURI).href)
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
      .then((b) => createImageBitmap(b))
      .then((im) => {
        const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height;
        const cx = cv.getContext('2d', { willReadFrequently: true })!; cx.drawImage(im, 0, 0);
        const d = cx.getImageData(0, 0, im.width, im.height).data, out = new Uint8Array(im.width * im.height);
        for (let i = 0; i < out.length; i++) out[i] = d[i * 4];
        return { data: out, W: im.width, H: im.height };
      })
      .catch((e) => { console.warn('[handpaint] detail', name, e); return null; });
    details.set(name, p);
  }
  // each job gets its own copy (the worker takes ownership of what it is sent)
  return p.then((d) => (d ? { data: d.data.slice(), W: d.W, H: d.H } : null));
}

/** set a creature page's filtering. Art direction v3 (realistic low-poly, mildly pixelated): crisp texels up close
 *  (nearest magnification), trilinear + anisotropic far off (no shimmer). r7-crunch: switch to the look worker's
 *  crunchTexture() (src/gfx/crunch.ts) once it lands */
export function creatureFilter(t: THREE.Texture, color: boolean): THREE.Texture {
  t.magFilter = THREE.NearestFilter; // r7-crunch
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  if (color) { t.anisotropy = 8; t.colorSpace = THREE.SRGBColorSpace; }
  return t;
}

/** halve a page (box filter) until its longest side is at most `max` */
function shrink(p: { data: Uint8Array; W: number; H: number }, max: number): { data: Uint8Array; W: number; H: number } {
  while (Math.max(p.W, p.H) > max) {
    const W = p.W >> 1, H = p.H >> 1, d = new Uint8Array(W * H * 4), s = p.data, SW = p.W;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let c = 0; c < 4; c++) {
      const i = ((y * 2) * SW + x * 2) * 4 + c;
      d[(y * W + x) * 4 + c] = (s[i] + s[i + 4] + s[i + SW * 4] + s[i + SW * 4 + 4] + 2) >> 2;
    }
    p = { data: d, W, H };
  }
  return p;
}
/** the most texels a creature page keeps (v3: mildly pixelated, ~128-256 px per metre on the body) */
export const PAGE_MAX = 1024;

/** the hand-painted colour and sd pages for a source pair (memoised per source colour texture) */
export function paintedMaps(src: THREE.Texture, sdSrc: THREE.Texture | null, req: PaintReq): PaintedMaps | null {
  const have = req.key ? memoKey.get(req.key) : memo.get(src);
  if (have) return have;
  const cp0 = pixels(src);
  if (!cp0) return null;
  const cp = shrink(cp0, PAGE_MAX);
  const sp0 = sdSrc ? pixels(sdSrc) : null, sp = sp0 ? shrink(sp0, PAGE_MAX) : null;
  const map = new THREE.DataTexture(cp.data.slice(), cp.W, cp.H, THREE.RGBAFormat);
  map.flipY = false; map.wrapS = src.wrapS; map.wrapT = src.wrapT;
  creatureFilter(map, true); map.needsUpdate = true;
  let sd: THREE.DataTexture | null = null;
  if (sp) { sd = new THREE.DataTexture(sp.data.slice(), sp.W, sp.H, THREE.RGBAFormat); sd.flipY = false; creatureFilter(sd, false); sd.needsUpdate = true; }
  const geo = geometry(req);
  pending++;
  const t0 = performance.now();
  const done = detailFor(req.opts?.detail ?? null)
    .then((detail) => run({ col: cp.data, W: cp.W, H: cp.H, detail, sd: sp ? sp.data : null, sW: sp?.W ?? 0, sH: sp?.H ?? 0, pos: geo?.pos ?? null, uv: geo?.uv ?? null, index: geo?.index ?? null, opts: req.opts ?? {} }))
    .then((o) => {
      (map.image.data as Uint8Array).set(o.col); map.needsUpdate = true;
      if (sd && o.sd) { (sd.image.data as Uint8Array).set(o.sd); sd.needsUpdate = true; }
      log.push(`${req.name ?? 'creature'} ${cp.W}x${cp.H}: ${o.ms} ms in worker, ${Math.round(performance.now() - t0)} ms total, ${o.eyes} eyes, ${o.covered} texels [${o.phases}]`);
    })
    .catch((e) => { console.warn('[handpaint]', req.name, e); })
    .finally(settle);
  const pm: PaintedMaps = { map, sd, done };
  if (req.key) memoKey.set(req.key, pm); else memo.set(src, pm);
  return pm;
}
