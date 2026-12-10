// r13-look (ART DIRECTION v8): the hand-painted, shaded pixel-art pass over the whole world. Shapes stay realistic
// (round 12's imported Poly Haven / Sketchfab models, the modelled buildings); what changes is how every surface is
// PAINTED and LIT:
//
// 1. Texture paint (once per texture image, on the GPU, before its first upload). Every colour map a lit world
//    material samples is redrawn the way a pixel artist would paint it:
//      a. resampled to a fixed texel density (props and buildings ~32 texels/m, small props up to 96 so they keep ~40
//         texels across, the ground 40, plants 72, faces ~110, the held tools 160) with an alpha-weighted box
//         filter that keeps dark seams (a texel whose footprint holds a much darker line leans to it: plank gaps,
//         chinking, cracks stay one-texel lines instead of averaging away),
//      b. painterly clustering: a 4-quadrant Kuwahara filter at the new texel size (photo noise becomes clusters;
//         skipped when the scan was cut 6x or more: it is flat already and the filter would erode the seams),
//      c. a limited palette per texture: k-means in OKLab (6-14 colours), each colour's hue shifted along a ramp
//         (darker than the texture's mean -> cool dusk violet-blue, lighter -> warm amber; a little more chroma),
//      d. painted light: crevices step one ramp colour down (cooler), convex edges one up (warmer: the crisp edge
//         highlight), from the material's normal map (its divergence) or, without one, the colour's own relief;
//         the material's AO map is painted into the colour first,
//      e. crisp texels: the patched material samples through paintSnap (each texel flat, its edges anti-aliased over
//         one screen pixel; linear magnification, trilinear + anisotropic mipmaps far away). Plain nearest
//         magnification is not used: Direct3D's anisotropic filter (ANGLE on Windows) and SwiftShader override it
//         and smear the texels.
//    The material's other maps (normal, roughness / metal / AO, emissive, alpha) are resampled to the same texel
//    grid (normals renormalised), so lighting steps texel by texel with the colour. A texture whose image is shared
//    (glTF clones, Source objects) is painted once. GPU memory drops a lot (1-2k scans become 64-512 px).
//    Opt-outs: text and print (posters, signs, labels, packaging, papers, the Book, the notebook, screens, dials,
//    decals: by name, see TEXT below; and any canvas a 2D context drew text into: every font is a pixel font, its
//    glyphs stay crisp), unlit / transparent materials (glass, flames, FX, UI), canvas textures marked
//    userData.keepSmooth (lettering), anything marked userData.noPaint (or noPaint(tex)). A canvas texture redrawn
//    more than twice after painting is treated as live (a screen, a page being written) and put back unpainted.
// 2. Painted light (patchLight, on every MeshStandard / Physical / Lambert material the matte pass sees, the
//    terrain and the trees included; skinned, instanced and batched meshes alike: fragment-side, plus one world-
//    position varying): the total diffuse light is stepped in 0.6-stop bands (3-5 across a lit form), the step
//    edges an ordered dither locked to the texture's texels (or a 32/m world grid without a map), so a terminator
//    or a lamp's falloff reads as painted pixel shading; shade takes a cool violet tint and light a warm one by the
//    share of direct light; at night every real light (lamps, fire, the moon, the flashlight's spill) puts a thin
//    rim on the silhouettes it sits behind. All live uniforms (no recompile to switch off).
// 3. Post (renderer.ts composite, uPaint): a painterly split tone (cool shade, warm light, a little mid saturation)
//    and an ordered 4x4 dither with coarse levels only in DARK SMOOTH gradients (night sky, shadow falloff, fog: a
//    gentle change over +-2 px, so a painted texel's flat inside and its palette-step edges stay undithered), in
//    2x2-pixel cells at 1080p (one art pixel per ~540 rows).
//
// 4. r13-look v2 (pushed so it reads at normal viewing distance, outdoors too): coarser texels (props 24/m, ground
//    20-24/m, plants and tree foliage 24-32/m with their thin parts kept by coverage; the ground layer's small grass and
//    flower cards keep their own resolution), fewer colours (6-8 per texture), a painted sky (the gradient and the
//    clouds in 16 flat bands per channel, dithered across each edge), banded fog (7 steps), and the ART PIXEL: on Low
//    and Medium the picture is drawn at about 540 rows (2x at 1080p, never under 2x) and blown up nearest in whole
//    screen pixels (no FXAA, no sharpen); High and Ultra stay full resolution unless asked ('?ppx=N', the pause card's
//    "Art pixel"). A document raised in the hands switches it off (native, 1:1) while it is up.
//
// Switches: '?look=0' turns the whole pass off (round 12's look exactly: for before/after); '?look=1' forces it on;
// '?paint=tex,light,post' keeps only the named parts. The pause card's "Painted look" (setPaintLook) is stored under
// 'bushed.paint1'; textures change at the next start, light and post at once. window.__paint exposes the knobs and
// stats() (painted textures, ms spent, texels before / after).
//
// Usage: the Renderer calls setPaintRenderer(gl) once and paintFlush() every frame; the matte pass calls
// paintMaterial(material, mesh, viewmodel) and patchLight(material); the terrain calls paintImage() per layer.
import * as THREE from 'three';
import { G } from './globals';

// ------------------------------------------------------------------------------------------------ settings
export interface PaintSettings {
  /** the whole look (false = round 12) */
  on: boolean;
  /** texture paint (applies at the next start) */
  tex: boolean;
  /** stepped light, hue-shifted shade, night rim */
  light: boolean;
  /** painterly grade + dark-gradient dither */
  post: boolean;
  /** r13-look v2: the art pixel (whole screen pixels per picture pixel, nearest upscale); 0 = auto by preset */
  px: number;
}
const KEY = 'bushed.paint1';
export const paint: PaintSettings = { on: true, tex: true, light: true, post: true, px: 0 };
try {
  const s = JSON.parse(localStorage.getItem(KEY) ?? 'null') as Partial<PaintSettings> | null;
  if (s && typeof s.on === 'boolean') paint.on = s.on;
  if (s && typeof s.px === 'number') paint.px = Math.max(0, Math.min(4, Math.round(s.px)));
} catch { /* defaults */ }
try {
  const u = new URLSearchParams(location.search);
  if (u.get('look') === '0') paint.on = false;
  else if (u.get('look') === '1') paint.on = true;
  // the old opt-in looks keep their own texture treatment
  if (u.has('pixelart') || Number(u.get('pixel') ?? 0) >= 2) paint.on = false;
  if (u.has('ppx')) paint.px = Math.max(0, Math.min(4, Math.round(Number(u.get('ppx')) || 0)));
  const parts = u.get('paint');
  if (parts !== null) { const p = parts.split(','); paint.tex = p.includes('tex'); paint.light = p.includes('light'); paint.post = p.includes('post'); }
} catch { /* no location */ }
if (!paint.on) { paint.tex = false; paint.light = false; paint.post = false; }
/** the texture stage is on (fixed for the session) */
const TEX_ON = paint.tex;

/** turn the painted look on or off (the pause card): light and post at once, textures at the next start */
export function setPaintLook(on: boolean): PaintSettings {
  paint.on = on; paint.light = on; paint.post = on;
  PAINT_U.uPaintLight.value = on ? 1 : 0;
  try { localStorage.setItem(KEY, JSON.stringify({ on, px: paint.px })); } catch { /* ignore */ }
  try { window.dispatchEvent(new Event('resize')); } catch { /* no window */ } // (v2: the art pixel follows the look)
  return paint;
}

/** r13-look v2: set the art pixel (0 auto, 1 off, 2-4 forced); stored, applied at once (the renderer resizes) */
export function setPaintPixel(px: number): void {
  paint.px = Math.max(0, Math.min(4, Math.round(px) || 0));
  try { localStorage.setItem(KEY, JSON.stringify({ on: paint.on, px: paint.px })); } catch { /* ignore */ }
  try { window.dispatchEvent(new Event('resize')); } catch { /* no window */ }
}

/**
 * r13-look v2: the art pixel, in whole screen pixels: the picture is drawn that much smaller and blown up nearest, so
 * the whole frame (silhouettes, foliage, the sky's bands) reads as pixel art at any distance. Auto: Low and Medium
 * draw about 540 rows (2x at 1080p, 3x at 1440p, never less than 2x), High and Ultra full resolution; '?ppx=N' or
 * the stored setting forces N (1 = off). Off with the look, and with the post part.
 */
export function paintPixelSize(preset: string, screenH: number): number {
  if (!paint.on || !paint.post) return 1;
  if (paint.px > 0) return paint.px;
  return preset === 'low' || preset === 'medium' ? Math.max(2, Math.round(screenH / 540)) : 1;
}

/** shared uniforms of the light patch (live) */
export const PAINT_U = {
  uPaintLight: { value: paint.light ? 1 : 0 },
  /** band width in stops of light */
  uPaintStep: { value: 0.6 },
  /** half-width of the dithered zone at a band edge (fraction of a band) */
  uPaintSoft: { value: 0.08 },
  /** cool shade / warm light tint strength */
  uPaintHue: { value: 1 },
  /** night rim strength */
  uPaintRim: { value: 1 },
  /** texels per metre of the dither grid where a material has no map */
  uPaintGrid: { value: 32 },
};

/** post knobs (the renderer reads them every frame) */
export const PAINT_POST = {
  /** split-tone / saturation strength */
  grade: 1,
  /** dither levels across 0..1 in the darks (0 = no dither) */
  levels: 64,
  /** rows per art pixel of the dither cell (540: 2x2 px cells at 1080p) */
  rows: 540,
};

// ------------------------------------------------------------------------------------------------ densities
export type PaintKind = 'prop' | 'terrain' | 'plant' | 'face' | 'view';
/** texels per metre each kind is painted at, and the fewest texels a texture keeps across */
export const DENSITY: Record<PaintKind, number> = { prop: 24, terrain: 20, plant: 24, face: 96, view: 160 }; // r13-look v2: 16-24/m outdoors (view: the held tools, an arm's length away)
const MIN_PX: Record<PaintKind, number> = { prop: 32, terrain: 32, plant: 32, face: 64, view: 64 };
const MAX_PX = 1024;
/** palette size per kind, Kuwahara radius (texels) */
const PAL_K: Record<PaintKind, number> = { prop: 8, terrain: 6, plant: 6, face: 12, view: 10 }; // r13-look v2: fewer colours
const KUWA: Record<PaintKind, number> = { prop: 1, terrain: 1, plant: 1, face: 0, view: 1 };

/** text, print and screens: never painted (names of the material, the texture or the object and its parents) */
const TEXT = /poster|print|sign|label|plaque|\bnotes?\b|_notes|paper|\bpack\b|^pack|snack|book|journal|diegetic|licen[cs]e|postcard|photo|_map\b|^m2_map|\btv\b|_tv\b|tv_|screen|banner|card(?!board)|chalkboard|decal|dial|prnd|radio_face|neon|tees|apron|menu|\bpage|letter|ticket|receipt|stamp|sticker|slip|speech|phone|donation|calendar|clock|-tag|_tag\b|mural|lettering|logo|font|caption|tourist_tv|wallmap|map_lab|ui_/i;
/** heads, skin, hands and people: kept finer, no clustering */
const FACE = /human|\bhead\b|\bface\b|skin|npc|fp-body|portrait|hair|beard|\beyes?\b|teeth|tongue|\bhands?\b|\barms?\b/i;
const PLANT = /foliage|leaf|leaves|grass|fern|gc_(grass|moss|fern|shrub)|needle|flower|weed|reed|moss_card|plant_card|^forest$|groundcover|crown|\bshrubs?\b|\bbush\b|branch|twig/i;

/**
 * canvases that hold text (r13: every font is a pixel font; its glyphs must stay crisp): any canvas a 2D context drew
 * text into, or drew such a canvas into, is never painted. Installed at module load (before the game draws).
 */
const textCanvases = new WeakSet<object>();
try {
  type Ctx2 = { canvas: object; fillText: (...a: unknown[]) => void; strokeText: (...a: unknown[]) => void; drawImage: (...a: unknown[]) => void };
  const protos: Ctx2[] = [];
  if (typeof CanvasRenderingContext2D !== 'undefined') protos.push(CanvasRenderingContext2D.prototype as unknown as Ctx2);
  if (typeof OffscreenCanvasRenderingContext2D !== 'undefined') protos.push(OffscreenCanvasRenderingContext2D.prototype as unknown as Ctx2);
  for (const P of protos) {
    for (const k of ['fillText', 'strokeText'] as const) {
      const f = P[k];
      P[k] = function (this: Ctx2, ...a: unknown[]) { textCanvases.add(this.canvas); return f.apply(this, a); };
    }
    const di = P.drawImage;
    P.drawImage = function (this: Ctx2, ...a: unknown[]) { if (a[0] && textCanvases.has(a[0] as object)) textCanvases.add(this.canvas); return di.apply(this, a); };
  }
} catch { /* no 2D canvas (workers, tests) */ }
/** does this texture show text (drawn into a canvas) */
const hasText = (t: THREE.Texture): boolean => !!t.image && typeof t.image === 'object' && textCanvases.has(t.image as object);

/**
 * r13 (FONTS): a texture showing text is magnified NEAREST in every look (the pixel glyphs stay whole pixels), with
 * mipmaps picked nearest (LINEAR_MIPMAP_NEAREST: sharper near 1:1 than trilinear) and no anisotropy (Direct3D's and
 * SwiftShader's anisotropic filter overrides nearest and smears; the renderer's installAniso reads this pair as "text"
 * and leaves it out). Enforced on every upload (Texture.needsUpdate is hooked), so whatever set the filters before (the
 * matte pass, the crunch, canvasTex) and a canvas that gains text later (a page being written, the phone) both end up
 * crisp. texture.userData.smoothText opts out.
 */
function crispText(t: THREE.Texture): void {
  if (t.userData.smoothText) return;
  t.userData.crispText = true;
  t.magFilter = THREE.NearestFilter;
  if (t.minFilter !== THREE.NearestFilter && t.minFilter !== THREE.LinearFilter) { t.minFilter = THREE.LinearMipmapNearestFilter; t.generateMipmaps = true; }
  t.anisotropy = 1;
}
try {
  const P = THREE.Texture.prototype as object;
  const d = Object.getOwnPropertyDescriptor(P, 'needsUpdate');
  if (d && d.set && d.configurable) {
    const set = d.set;
    Object.defineProperty(P, 'needsUpdate', { ...d, set(this: THREE.Texture, v: boolean) { if (v === true && hasText(this)) crispText(this); set.call(this, v); } });
  }
} catch { /* leave three alone */ }
/** does this texture show text (and is it set crisp: the first time it is seen with text it is re-uploaded so) */
export function textTexture(t: THREE.Texture | null | undefined): boolean {
  if (!t || !t.isTexture) return false;
  if (!t.userData.crispText && !t.userData.smoothText && hasText(t)) t.needsUpdate = true; // the hook sets it crisp
  return !!t.userData.crispText;
}

// ------------------------------------------------------------------------------------------------ state
interface Plan { w: number; h: number; kind: PaintKind }
interface Job {
  tex: THREE.Texture;
  role: 'color' | 'normal' | 'data';
  kind: PaintKind;
  /** output size */
  w: number; h: number;
  /** alpha matters (cut-outs, blended): keep it; otherwise the colour's alpha carries the cavity */
  alpha: boolean;
  /** a colour job's helpers (cavity, painted AO) */
  normal?: THREE.Texture | null;
  ao?: THREE.Texture | null;
  /** a canvas job: the original canvas (put back if the canvas turns out to be live) */
}
const planned = new WeakMap<object, Plan>();
const skipped = new WeakSet<object>();
/** every texture object seen sharing an image source (glTF and code clones): all move to the painted source */
const users = new WeakMap<object, Set<THREE.Texture>>();
/** a painted (or reverted) image source -> the source that replaced it */
const swapped = new WeakMap<object, THREE.TextureSource<unknown>>();
function use(t: THREE.Texture): void {
  let s = users.get(t.source);
  if (!s) users.set(t.source, (s = new Set()));
  s.add(t);
}
/**
 * put a new image on a texture and every texture sharing its source. A new Source, not a new image on the old one:
 * three keeps one GL texture per (source, sampler key), allocated once at the first upload's size, so a texture drawn
 * before its paint would take the smaller painted image into its old full-size storage. The old GL textures are freed.
 */
function swapSource(t: THREE.Texture, image: unknown, painted: boolean): void {
  const old = t.source;
  const list = users.get(old) ?? new Set<THREE.Texture>();
  list.add(t);
  const ns = new THREE.TextureSource(image);
  for (const u of list) {
    u.dispose();
    u.source = ns;
    u.userData.painted = painted;
    if (painted) { u.magFilter = THREE.LinearFilter; u.minFilter = THREE.LinearMipmapLinearFilter; u.generateMipmaps = true; }
    u.needsUpdate = true;
  }
  users.delete(old);
  users.set(ns, list);
  swapped.set(old, ns);
  const pl = planned.get(old);
  if (pl) planned.set(ns, pl);
  if (skipped.has(old)) skipped.add(ns);
}
/** a texture seen after its source was painted: onto the painted source */
function adopt(t: THREE.Texture): void {
  let ns = swapped.get(t.source);
  if (!ns) return;
  for (let n = 0; n < 8; n++) { const nx = swapped.get(ns); if (!nx) break; ns = nx; }
  const list = users.get(ns);
  const ref = list && list.values().next().value;
  t.dispose();
  t.source = ns;
  if (ref) { t.userData.painted = !!ref.userData.painted; t.magFilter = ref.magFilter; t.minFilter = ref.minFilter; t.generateMipmaps = ref.generateMipmaps; }
  t.needsUpdate = true;
  if (list) list.add(t);
}
const queue: Job[] = [];
let renderer: THREE.WebGLRenderer | null = null;
const stats = { painted: 0, data: 0, ms: 0, inPx: 0, outPx: 0, reverted: 0, skippedText: 0 };

/** the Renderer hands over its WebGLRenderer (the paint runs on the same context) */
export function setPaintRenderer(gl: THREE.WebGLRenderer): void { renderer = gl; }

/** never paint this texture */
export function noPaint<T extends THREE.Texture>(t: T): T { if (t) t.userData.noPaint = true; return t; }

/** is the texture still waiting for its paint (the forest waits before it bakes impostors from it) */
export function paintPending(t: THREE.Texture | null | undefined): boolean {
  if (!TEX_ON || !t) return false;
  return queue.some((j) => j.tex === t || j.tex.source === t.source);
}

// ------------------------------------------------------------------------------------------------ helpers
type Img = { width: number; height: number };
function imageOf(t: THREE.Texture): Img | null {
  const img = t.image as (Img & { complete?: boolean; naturalWidth?: number; data?: unknown }) | null | undefined;
  if (!img) return null;
  if (typeof HTMLImageElement !== 'undefined' && img instanceof HTMLImageElement) return img.complete && img.naturalWidth > 0 ? img : null;
  if (!img.width || !img.height) return null;
  if ((t as THREE.DataTexture).isDataTexture) {
    // byte RGBA data only
    if (t.type !== THREE.UnsignedByteType || t.format !== THREE.RGBAFormat || !img.data) return null;
  }
  return img;
}
const isCanvas = (i: unknown): i is HTMLCanvasElement => (typeof HTMLCanvasElement !== 'undefined' && i instanceof HTMLCanvasElement) || (typeof OffscreenCanvas !== 'undefined' && i instanceof OffscreenCanvas);

function textOf(m: THREE.Material, owner: THREE.Object3D | null, t: THREE.Texture | null): boolean {
  if (TEXT.test(m.name) || (t && TEXT.test(t.name))) return true;
  for (let o: THREE.Object3D | null = owner, n = 0; o && n < 6; o = o.parent, n++) if (o.name && TEXT.test(o.name)) return true;
  return false;
}
function pathTest(re: RegExp, m: THREE.Material, owner: THREE.Object3D | null): boolean {
  if (re.test(m.name)) return true;
  for (let o: THREE.Object3D | null = owner, n = 0; o && n < 6; o = o.parent, n++) if (o.name && re.test(o.name)) return true;
  return false;
}

const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _m = new THREE.Matrix4();
/** texels per metre of tex on mesh (from its triangles' world and UV areas); 0 when unknown */
function texelDensity(mesh: THREE.Object3D, tex: THREE.Texture, img: Img): number {
  const g = (mesh as THREE.Mesh).geometry as THREE.BufferGeometry | undefined;
  if (!g || !g.attributes) return 0;
  const pos = g.attributes.position as THREE.BufferAttribute | undefined;
  const ch = tex.channel ?? 0;
  const uv = g.attributes[ch === 0 ? 'uv' : `uv${ch}`] as THREE.BufferAttribute | undefined;
  if (!pos || !uv || pos.itemSize < 3) return 0;
  mesh.updateWorldMatrix(true, false);
  _m.copy(mesh.matrixWorld);
  const im = mesh as THREE.InstancedMesh;
  if (im.isInstancedMesh && im.count > 0) { const t = new THREE.Matrix4(); im.getMatrixAt(0, t); _m.multiply(t); }
  const idx = g.index;
  const tris = Math.floor((idx ? idx.count : pos.count) / 3);
  if (!tris) return 0;
  const step = Math.max(1, Math.floor(tris / 1500));
  let aw = 0, au = 0;
  for (let i = 0; i < tris; i += step) {
    const i0 = idx ? idx.getX(i * 3) : i * 3, i1 = idx ? idx.getX(i * 3 + 1) : i * 3 + 1, i2 = idx ? idx.getX(i * 3 + 2) : i * 3 + 2;
    _a.fromBufferAttribute(pos, i0).applyMatrix4(_m); _b.fromBufferAttribute(pos, i1).applyMatrix4(_m); _c.fromBufferAttribute(pos, i2).applyMatrix4(_m);
    aw += _b.sub(_a).cross(_c.sub(_a)).length() * 0.5;
    const u0 = uv.getX(i0), v0 = uv.getY(i0), u1 = uv.getX(i1), v1 = uv.getY(i1), u2 = uv.getX(i2), v2 = uv.getY(i2);
    au += Math.abs((u1 - u0) * (v2 - v0) - (u2 - u0) * (v1 - v0)) * 0.5;
  }
  if (aw < 1e-8 || au < 1e-10) return 0;
  const rep = Math.abs(tex.repeat.x * tex.repeat.y) || 1;
  return Math.sqrt((img.width * img.height * au * rep) / aw);
}

/**
 * small things get more texels per metre (a cash register at the building's 32 texels/m is a dozen texels wide): at
 * least SPAN texels across the mesh, up to 3x the kind's density
 */
const SPAN = 40;
/** r13-look v2: grass, leaf and needle cards (cut-outs) */
const CUT_PLANT = 32;
const FINE_CARD = /grass|flower|weed|reed|gc_|moss_card|plant_card|groundcover|seed|bloom|wildfl/i;
const _sph = new THREE.Vector3();
function densityFor(owner: THREE.Object3D, kind: PaintKind): number {
  const base = DENSITY[kind];
  if (kind !== 'prop') return base;
  const g = (owner as THREE.Mesh).geometry as THREE.BufferGeometry | undefined;
  if (!g || !g.attributes?.position) return base;
  if (!g.boundingSphere) g.computeBoundingSphere();
  owner.updateWorldMatrix(true, false);
  const d = 2 * (g.boundingSphere?.radius ?? 0) * _sph.setFromMatrixScale(owner.matrixWorld).x;
  return d > 0.01 ? Math.min(base * 3, Math.max(base, SPAN / d)) : base;
}

function sizeFor(img: Img, ppm: number, kind: PaintKind, target = DENSITY[kind]): [number, number] {
  let s = target === Infinity ? 1 : ppm > 0 ? target / ppm : 0.25; // unknown density: a quarter of the scan
  const big = Math.max(img.width, img.height);
  const minPx = Math.min(big, MIN_PX[kind]);
  s = Math.min(1, Math.max(s, minPx / big), MAX_PX / big);
  return [Math.max(2, Math.round(img.width * s)), Math.max(2, Math.round(img.height * s))];
}

const LIT = (m: THREE.Material) => !!((m as THREE.MeshStandardMaterial).isMeshStandardMaterial || (m as THREE.MeshLambertMaterial).isMeshLambertMaterial || (m as THREE.MeshPhongMaterial).isMeshPhongMaterial);
const OTHER_MAPS = ['normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap', 'bumpMap', 'specularMap'] as const;

function paintable(t: THREE.Texture | null | undefined): t is THREE.Texture {
  if (!t || !t.isTexture) return false;
  const tt = t as THREE.Texture & { isRenderTargetTexture?: boolean; isCompressedTexture?: boolean; isDepthTexture?: boolean; isData3DTexture?: boolean; isDataArrayTexture?: boolean; isVideoTexture?: boolean; isCubeTexture?: boolean };
  if (tt.isRenderTargetTexture || tt.isCompressedTexture || tt.isDepthTexture || tt.isData3DTexture || tt.isDataArrayTexture || tt.isVideoTexture || tt.isCubeTexture) return false;
  if (t.userData.noPaint || t.userData.keepNearest || t.userData.painted) return false;
  // a DataTexture's bytes belong to the code that made it (the creatures' hand-painted pages are written in place by
  // their worker after creation): never swapped out from under it
  if ((t as THREE.DataTexture).isDataTexture) return false;
  if (typeof HTMLVideoElement !== 'undefined' && t.image instanceof HTMLVideoElement) return false;
  if (t.userData.keepSmooth && (isCanvas(t.image) || (t as THREE.CanvasTexture).isCanvasTexture)) return false; // lettering
  if (hasText(t)) return false; // r13: pixel-font text stays crisp
  return !skipped.has(t.source);
}

function enqueue(tex: THREE.Texture, job: Omit<Job, 'tex'>): void {
  if (planned.has(tex.source)) return;
  planned.set(tex.source, { w: job.w, h: job.h, kind: job.kind });
  queue.push({ tex, ...job });
}

/**
 * register a lit material's textures for painting (the matte pass, once per material). owner: the mesh it was found
 * on (its triangles give the texel density); view: a first-person viewmodel material.
 */
export function paintMaterial(m: THREE.Material, owner: THREE.Object3D, view = false): void {
  const r = m as unknown as Record<string, THREE.Texture | null | undefined>;
  const map = r.map;
  textTexture(map); // r13 (FONTS): text canvases magnified nearest, lit or not
  if (view) m.userData.paintView = true; // (r13-look v2: the hands' light takes hard bands, no dither)
  if (!LIT(m)) return;
  // text, print, screens (patchLight leaves their light smooth: no dithered band edges across the glyphs)
  const text = textOf(m, owner, map ?? null) || (!!map && map.isTexture && hasText(map));
  if (text) m.userData.paintText = true;
  if (!TEX_ON || m.userData.noPaint) return;
  for (const k of ['map', ...OTHER_MAPS]) { const t = r[k]; if (t && t.isTexture) { adopt(t); use(t); } }
  // blended see-through things (glass, decals with soft alpha)
  const blended = m.transparent && m.opacity < 0.98;
  if (blended || text) {
    for (const k of ['map', ...OTHER_MAPS]) { const t = r[k]; if (t && t.isTexture) skipped.add(t.source); }
    stats.skippedText++;
    return;
  }
  // the crisp-texel sampling (patchLight) follows the colour map; a material without one follows its other maps
  const willPaint = (t: THREE.Texture | null | undefined): boolean => !!t?.userData.painted || paintable(t);
  if (map ? willPaint(map) : OTHER_MAPS.some((k) => willPaint(r[k]))) m.userData.paintSnap = true;
  const kind: PaintKind = view && !pathTest(FACE, m, owner) ? 'view' : pathTest(FACE, m, owner) ? 'face' : pathTest(PLANT, m, owner) ? 'plant' : 'prop';
  const alpha = m.transparent || m.alphaTest > 0 || !!r.alphaMap || m.alphaToCoverage;
  // grass, leaf and flower cards (r13-look v2: painted like the rest, at CUT_PLANT texels/m; the resample keeps
  // their thin parts, stems, blade tips, needles, as whole texels by coverage, so seed heads do not float)
  const cutPlant = kind === 'plant' && alpha;
  // ... but the small cards of the ground layer (grass, flowers, weeds, reeds) keep their own texture: a flower head a
  // few texels wide at 32/m becomes a floating square
  const fineCard = cutPlant && (pathTest(FINE_CARD, m, owner) || FINE_CARD.test(map?.name ?? ''));
  // (left unpainted: a few colours turn their greens to olive straw; the stepped light and the art pixel paint them)
  if (fineCard) return;
  let scale = 0;
  if (paintable(map)) {
    const img = imageOf(map);
    const plan = planned.get(map.source);
    if (plan) { const im2 = img ?? (map.image as Img | null); if (im2 && im2.width) scale = plan.w / im2.width; }
    else {
      // the density: given by the code that made it (crunchPpm) or measured on the mesh; an image still loading is
      // measured with its declared size when it arrives (the plan is made now from the mesh, kept as a ratio)
      const iw = img ?? (map.image as Img | null);
      if (iw && iw.width) {
        const ppm = (map.userData.crunchPpm as number | undefined) || texelDensity(owner, map, iw);
        const [w, h] = sizeFor(iw, ppm, kind, fineCard ? Infinity : cutPlant ? CUT_PLANT : densityFor(owner, kind));
        scale = w / iw.width;
        const aoOk = r.aoMap && (r.aoMap.channel ?? 0) === (map.channel ?? 0) ? r.aoMap : null;
        enqueue(map, { role: 'color', kind, w, h, alpha, normal: r.normalMap ?? null, ao: aoOk });
      } else {
        // not loaded and no size yet: wait for it (paintFlush re-plans with the mesh's density then)
        pendingMats.push({ m, owner, view, t: performance.now() });
        return;
      }
    }
  }
  for (const k of OTHER_MAPS) {
    const t = r[k];
    if (!paintable(t) || planned.has(t.source)) continue;
    if (k === 'aoMap' && map && (t.channel ?? 0) !== (map.channel ?? 0)) continue; // a second UV set (baked AO): leave it
    const iw = (imageOf(t) ?? t.image) as Img | null;
    if (!iw || !iw.width) { pendingMats.push({ m, owner, view, t: performance.now() }); continue; }
    let w: number, h: number;
    if (scale > 0) { w = Math.max(2, Math.round(iw.width * scale)); h = Math.max(2, Math.round(iw.height * scale)); }
    else [w, h] = sizeFor(iw, (t.userData.crunchPpm as number | undefined) || texelDensity(owner, t, iw), kind, fineCard ? Infinity : cutPlant ? CUT_PLANT : densityFor(owner, kind));
    if (w >= iw.width && h >= iw.height) continue; // nothing to gain
    enqueue(t, { role: k === 'normalMap' ? 'normal' : k === 'emissiveMap' ? 'color' : 'data', kind, w, h, alpha: false });
  }
}
/** materials whose images had no size yet (re-tried by paintFlush) */
const pendingMats: { m: THREE.Material; owner: THREE.Object3D; view: boolean; t: number }[] = [];

/**
 * register one texture for painting at a given density (code that knows it: trees, generated canvases). Safe to call
 * before the image has loaded.
 */
export function paintTexture<T extends THREE.Texture>(tex: T, ppm: number, kind: PaintKind = 'prop', role: Job['role'] = 'color', alpha = false): T {
  if (!TEX_ON || !paintable(tex)) return tex;
  tex.userData.crunchPpm ??= ppm;
  const iw = tex.image as Img | null;
  if (iw && iw.width) { const [w, h] = sizeFor(iw, ppm, kind); enqueue(tex, { role, kind, w, h, alpha }); }
  else lateTex.push({ tex, ppm, kind, role, alpha });
  return tex;
}
const lateTex: { tex: THREE.Texture; ppm: number; kind: PaintKind; role: Job['role']; alpha: boolean }[] = [];

// ------------------------------------------------------------------------------------------------ GPU passes
const VS = /* glsl */`
varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
const LIB = /* glsl */`
vec3 pS2L(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }
vec3 pL2S(vec3 c) { c = max(c, 0.0); return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
ivec2 pWrap(ivec2 p, ivec2 s, float rep) { return rep > 0.5 ? ((p % s) + s) % s : clamp(p, ivec2(0), s - 1); }
vec3 pLab(vec3 c) {
  vec3 lms = mat3(0.4122214708, 0.2119034982, 0.0883024619, 0.5363325363, 0.6806995451, 0.2817188376, 0.0514459929, 0.1073969566, 0.6299787005) * max(c, 0.0);
  lms = pow(lms, vec3(1.0 / 3.0));
  return mat3(0.2104542553, 1.9779984951, 0.0259040371, 0.7936177850, -2.4285922050, 0.7827717662, -0.0040720468, 0.4505937099, -0.8086757660) * lms;
}
vec3 pRgb(vec3 L) {
  vec3 lms = mat3(1.0, 1.0, 1.0, 0.3963377774, -0.1055613458, -0.0894841775, 0.2158037573, -0.0638541728, -1.2914855480) * L;
  lms = lms * lms * lms;
  return mat3(4.0767416621, -1.2684380046, -0.0041960863, -3.3077115913, 2.6097574011, -0.7034186147, 0.2309699292, -0.3413193965, 1.7076147010) * lms;
}
`;

/** 1. alpha-weighted box downsample to the output grid (mode 0 colour, 1 normal, 2 data) */
const DOWN_FS = /* glsl */`
uniform sampler2D tSrc; uniform vec2 uOut; uniform float uLod; uniform int uMode; uniform float uEnc; uniform float uKeep; uniform float uCover;
varying vec2 vUv;
${LIB}
void main() {
  vec2 base = floor(gl_FragCoord.xy);
  vec4 acc = vec4(0.0);
  // (r13-look v2: 8 x 8 taps a mip finer: a one-pixel seam is caught in every cell it crosses, not every other one)
  for (int j = 0; j < 8; j++) for (int i = 0; i < 8; i++) {
    vec4 s = textureLod(tSrc, (base + (vec2(float(i), float(j)) + 0.5) / 8.0) / uOut, uLod);
    if (uMode == 0) { acc.rgb += s.rgb * s.a; acc.a += s.a; }
    else if (uMode == 1) { acc.rgb += s.rgb * 2.0 - 1.0; acc.a += s.a; }
    else acc += s;
  }
  acc /= 64.0;
  if (uMode == 0) {
    vec3 c = acc.a > 1e-4 ? acc.rgb / acc.a : vec3(0.0);
    // r13-look: a pixel artist keeps the seams: where a tap is far darker than the cell's mean (a gap between boards,
    // a crack, a log's shadow line) the texel leans to it instead of averaging the line away (grain is not dark enough)
    // (r13-look v2: by the taps far darker than the mean, and only where there are enough of them for a line: a seam
    // crossing the cell is 8 taps or so of the 64, a weathered scan's specks (rust, grit, a rug's weave) a few, and
    // leaning every texel to its single darkest speck blotched log walls and metal into camouflage and dulled a red
    // drum. The seam keeps half of the cell's own hue: the same paint in shadow)
    float mY = dot(c, vec3(0.2126, 0.7152, 0.0722));
    if (uKeep > 0.0 && mY > 1e-4) {
      vec3 ds = vec3(0.0); float dn = 0.0;
      for (int j = 0; j < 8; j++) for (int i = 0; i < 8; i++) {
        vec4 s = textureLod(tSrc, (base + (vec2(float(i), float(j)) + 0.5) / 8.0) / uOut, uLod);
        if (s.a > 0.5 && dot(s.rgb, vec3(0.2126, 0.7152, 0.0722)) < 0.6 * mY) { ds += s.rgb; dn += 1.0; }
      }
      if (dn > 0.5) {
        vec3 dm = ds / dn;
        float dY = dot(dm, vec3(0.2126, 0.7152, 0.0722));
        vec3 dk = mix(c * (dY / mY), dm, 0.5);
        c = mix(c, dk, 0.85 * uKeep * smoothstep(4.0, 9.0, dn) * smoothstep(0.35, 0.6, 1.0 - dY / mY));
      }
    }
    // r13-look v2: cut-outs keep their thin parts by coverage (a stem a quarter of the cell wide stays one texel)
    gl_FragColor = vec4(uEnc > 0.5 ? pL2S(c) : c, clamp(acc.a * uCover, 0.0, 1.0));
  }
  else if (uMode == 1) { vec3 n = normalize(acc.rgb + vec3(0.0, 0.0, 1e-4)); gl_FragColor = vec4(n * 0.5 + 0.5, acc.a); }
  else gl_FragColor = acc;
}`;

/** 2. painterly clustering (Kuwahara) + the cavity (normal divergence or colour relief) + painted AO */
const PAINT_FS = /* glsl */`
uniform sampler2D tCol; uniform sampler2D tNor; uniform sampler2D tAo;
uniform ivec2 uSize; uniform int uRad; uniform float uRep; uniform float uHasN; uniform float uHasAo; uniform float uNy;
uniform float uEnc; uniform float uAlpha;
varying vec2 vUv;
${LIB}
vec4 C(ivec2 p) { vec4 c = texelFetch(tCol, pWrap(p, uSize, uRep), 0); return vec4(uEnc > 0.5 ? pS2L(c.rgb) : c.rgb, c.a); }
vec2 N(ivec2 p) { return texelFetch(tNor, pWrap(p, uSize, uRep), 0).xy * 2.0 - 1.0; }
float Y(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy);
  vec4 c0 = C(p);
  vec3 col = c0.rgb;
  if (uRad > 0) {
    vec3 bestM = col; float bestV = 1e9;
    for (int q = 0; q < 4; q++) {
      ivec2 sg = ivec2(q == 0 || q == 2 ? -1 : 1, q < 2 ? -1 : 1);
      vec3 s = vec3(0.0); float s1 = 0.0, s2 = 0.0, w = 0.0;
      for (int j = 0; j <= 3; j++) for (int i = 0; i <= 3; i++) {
        if (i > uRad || j > uRad) continue;
        vec4 c = C(p + ivec2(i, j) * sg);
        float a = uAlpha > 0.5 ? step(0.25, c.a) : 1.0;
        float l = Y(c.rgb);
        s += c.rgb * a; s1 += l * a; s2 += l * l * a; w += a;
      }
      if (w < 0.5) continue;
      float m1 = s1 / w, v = s2 / w - m1 * m1;
      if (v < bestV) { bestV = v; bestM = s / w; }
    }
    col = bestM;
  }
  // relief: convex +, concave -
  float cav;
  if (uHasN > 0.5) {
    // over five texels: the forms (a log's round, a board's edge), not the grain
    float dx = (N(p + ivec2(1, 0)).x - N(p - ivec2(1, 0)).x) * 0.6 + (N(p + ivec2(2, 0)).x - N(p - ivec2(2, 0)).x) * 0.4;
    float dy = (N(p - ivec2(0, 1)).y - N(p + ivec2(0, 1)).y) * 0.6 + (N(p - ivec2(0, 2)).y - N(p + ivec2(0, 2)).y) * 0.4;
    cav = (dx + uNy * dy) * 1.5;
  } else {
    float m = 0.0;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) m += Y(C(p + ivec2(i, j)).rgb);
    m /= 9.0;
    cav = (Y(c0.rgb) - m) / max(m, 0.04) * 1.2;
  }
  if (uHasAo > 0.5) {
    float ao = texelFetch(tAo, pWrap(p, uSize, uRep), 0).r;
    col *= mix(1.0, ao, 0.7);
    cav -= (1.0 - ao) * 1.5;
  }
  // (colour in the output's encoding; alpha: the cut-out's alpha, or the cavity where alpha is unused)
  gl_FragColor = vec4(uEnc > 0.5 ? pL2S(col) : col, uAlpha > 0.5 ? c0.a : clamp(0.5 + cav * 0.25, 0.0, 1.0));
}`;

/** 3. the limited palette: nearest ramp colour (OKLab), stepped up (warm) on edges and down (cool) in crevices */
const MAP_FS = /* glsl */`
uniform sampler2D tSrc; uniform vec3 uPal[16]; uniform int uK; uniform float uEnc; uniform float uAlpha; uniform float uEdge;
varying vec2 vUv;
${LIB}
void main() {
  vec4 s = texelFetch(tSrc, ivec2(gl_FragCoord.xy), 0);
  vec3 lin = uEnc > 0.5 ? pS2L(s.rgb) : s.rgb;
  vec3 L = pLab(lin);
  float bd = 1e9; vec3 P = L;
  for (int i = 0; i < 16; i++) {
    if (i >= uK) break;
    vec3 d = (L - uPal[i]) * vec3(1.0, 1.5, 1.5);
    float dd = dot(d, d);
    if (dd < bd) { bd = dd; P = uPal[i]; }
  }
  // the ramp step: a crisp highlight on convex edges, a cool shadow step in crevices
  float st = 0.0;
  if (uAlpha < 0.5) {
    float cav = (s.a - 0.5) * 4.0 * uEdge;
    st = cav > 0.7 ? 1.0 : cav < -1.6 ? -2.0 : cav < -0.65 ? -1.0 : 0.0;
  }
  const vec2 WARM = vec2(0.259, 0.966), COOL = vec2(-0.087, -0.996);
  if (st > 0.0) { P.x += 0.075 * st; P.yz += WARM * 0.012 * st; }
  else if (st < 0.0) { P.x += 0.07 * st; P.yz = P.yz * (1.0 + 0.04 * st) - COOL * 0.009 * st; }
  vec3 o = clamp(pRgb(P), 0.0, 1.0);
  gl_FragColor = vec4(uEnc > 0.5 ? pL2S(o) : o, uAlpha > 0.5 ? s.a : 1.0);
}`;

class Painter {
  private scene = new THREE.Scene();
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private quad: THREE.Mesh;
  readonly mDown = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: DOWN_FS, uniforms: { tSrc: { value: null }, uOut: { value: new THREE.Vector2() }, uLod: { value: 0 }, uMode: { value: 0 }, uEnc: { value: 1 }, uKeep: { value: 0 }, uCover: { value: 1 } }, depthTest: false, depthWrite: false });
  readonly mPaint = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: PAINT_FS, uniforms: { tCol: { value: null }, tNor: { value: null }, tAo: { value: null }, uSize: { value: new THREE.Vector2() }, uRad: { value: 2 }, uRep: { value: 0 }, uHasN: { value: 0 }, uHasAo: { value: 0 }, uNy: { value: 1 }, uEnc: { value: 1 }, uAlpha: { value: 0 } }, depthTest: false, depthWrite: false });
  readonly mMap = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: MAP_FS, uniforms: { tSrc: { value: null }, uPal: { value: Array.from({ length: 16 }, () => new THREE.Vector3()) }, uK: { value: 1 }, uEnc: { value: 1 }, uAlpha: { value: 0 }, uEdge: { value: 1 } }, depthTest: false, depthWrite: false });
  constructor(private gl: THREE.WebGLRenderer) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
    this.quad = new THREE.Mesh(g, this.mDown);
    this.quad.frustumCulled = false;
    this.scene.add(this.quad);
  }
  rt(w: number, h: number): THREE.WebGLRenderTarget {
    const rt = new THREE.WebGLRenderTarget(w, h, { depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false });
    rt.texture.colorSpace = THREE.NoColorSpace;
    return rt;
  }
  draw(mat: THREE.ShaderMaterial, target: THREE.WebGLRenderTarget): void {
    this.quad.material = mat;
    this.gl.setRenderTarget(target);
    this.gl.render(this.scene, this.cam);
  }
  /** a temporary GPU copy of a texture's image, mipmapped, with the texture's wrapping */
  source(t: THREE.Texture, srgb: boolean): THREE.Texture {
    const img = t.image;
    let s: THREE.Texture;
    if ((t as THREE.DataTexture).isDataTexture) {
      const d = img as { data: Uint8Array; width: number; height: number };
      s = new THREE.DataTexture(d.data, d.width, d.height, THREE.RGBAFormat, THREE.UnsignedByteType);
    } else s = new THREE.Texture(img as TexImageSource);
    s.flipY = false;
    s.premultiplyAlpha = false;
    s.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    s.wrapS = t.wrapS === THREE.RepeatWrapping || t.wrapS === THREE.MirroredRepeatWrapping ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
    s.wrapT = t.wrapT === THREE.RepeatWrapping || t.wrapT === THREE.MirroredRepeatWrapping ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
    s.generateMipmaps = true;
    s.minFilter = THREE.LinearMipmapLinearFilter;
    s.magFilter = THREE.LinearFilter;
    s.anisotropy = 1;
    s.needsUpdate = true;
    return s;
  }
  /** keep: the seam keeper's strength (0..1) */
  down(src: THREE.Texture, iw: number, ih: number, w: number, h: number, mode: number, enc: boolean, keep = 0, cover = 1): THREE.WebGLRenderTarget {
    const rt = this.rt(w, h);
    const u = this.mDown.uniforms;
    u.tSrc.value = src; u.uOut.value.set(w, h); u.uMode.value = mode; u.uEnc.value = enc ? 1 : 0; u.uKeep.value = keep; u.uCover.value = cover;
    u.uLod.value = Math.max(0, Math.log2(Math.max(iw / w, ih / h)) - 3);
    this.draw(this.mDown, rt);
    return rt;
  }
  read(rt: THREE.WebGLRenderTarget): Uint8Array {
    const buf = new Uint8Array(rt.width * rt.height * 4);
    this.gl.readRenderTargetPixels(rt, 0, 0, rt.width, rt.height, buf);
    return buf;
  }
}
let painter: Painter | null = null;

// ------------------------------------------------------------------------------------------------ palette (CPU)
const s2l = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const S2L = new Float32Array(256).map((_, i) => s2l(i / 255));
function lab(r: number, g: number, b: number): [number, number, number] {
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s];
}
/**
 * k-means in OKLab over a sample of the painted texels, then the ramp: each colour's hue nudged along the
 * cool-shadow / warm-light ramp by its lightness against the texture's mean, a little more chroma (scans are grey).
 */
function palette(px: Uint8Array, enc: boolean, alpha: boolean, K: number, seed: number): THREE.Vector3[] {
  const n = px.length / 4;
  const stride = Math.max(1, Math.floor(n / 2400));
  const S: number[] = [];
  for (let i = (seed % stride); i < n; i += stride) {
    const o = i * 4;
    if (alpha && px[o + 3] < 128) continue;
    const r = enc ? S2L[px[o]] : px[o] / 255, g = enc ? S2L[px[o + 1]] : px[o + 1] / 255, b = enc ? S2L[px[o + 2]] : px[o + 2] / 255;
    S.push(...lab(r, g, b));
  }
  const m = S.length / 3;
  if (!m) return [new THREE.Vector3(0.5, 0, 0)];
  K = Math.max(1, Math.min(K, m));
  // k-means++ with a fixed seed
  let rs = (seed * 9301 + 49297) % 233280;
  const rnd = () => { rs = (rs * 9301 + 49297) % 233280; return rs / 233280; };
  const C = new Float32Array(K * 3);
  const d2 = new Float32Array(m).fill(1e9);
  let pick = Math.floor(rnd() * m);
  for (let k = 0; k < K; k++) {
    C[k * 3] = S[pick * 3]; C[k * 3 + 1] = S[pick * 3 + 1]; C[k * 3 + 2] = S[pick * 3 + 2];
    let tot = 0;
    for (let i = 0; i < m; i++) {
      const dl = S[i * 3] - C[k * 3], da = (S[i * 3 + 1] - C[k * 3 + 1]) * 1.5, db = (S[i * 3 + 2] - C[k * 3 + 2]) * 1.5;
      const dd = dl * dl + da * da + db * db;
      if (dd < d2[i]) d2[i] = dd;
      tot += d2[i];
    }
    let r = rnd() * tot;
    pick = 0;
    for (let i = 0; i < m; i++) { r -= d2[i]; if (r <= 0) { pick = i; break; } }
  }
  const asg = new Int32Array(m);
  for (let it = 0; it < 8; it++) {
    for (let i = 0; i < m; i++) {
      let best = 0, bd = 1e9;
      for (let k = 0; k < K; k++) {
        const dl = S[i * 3] - C[k * 3], da = (S[i * 3 + 1] - C[k * 3 + 1]) * 1.5, db = (S[i * 3 + 2] - C[k * 3 + 2]) * 1.5;
        const dd = dl * dl + da * da + db * db;
        if (dd < bd) { bd = dd; best = k; }
      }
      asg[i] = best;
    }
    const sum = new Float32Array(K * 4);
    for (let i = 0; i < m; i++) { const k = asg[i]; sum[k * 4] += S[i * 3]; sum[k * 4 + 1] += S[i * 3 + 1]; sum[k * 4 + 2] += S[i * 3 + 2]; sum[k * 4 + 3]++; }
    for (let k = 0; k < K; k++) if (sum[k * 4 + 3] > 0) { C[k * 3] = sum[k * 4] / sum[k * 4 + 3]; C[k * 3 + 1] = sum[k * 4 + 1] / sum[k * 4 + 3]; C[k * 3 + 2] = sum[k * 4 + 2] / sum[k * 4 + 3]; }
  }
  let Lm = 0;
  for (let i = 0; i < m; i++) Lm += S[i * 3];
  Lm /= m;
  const out: THREE.Vector3[] = [];
  const WARM = [0.259, 0.966], COOL = [-0.087, -0.996];
  for (let k = 0; k < K; k++) {
    let L = C[k * 3], a = C[k * 3 + 1], b = C[k * 3 + 2];
    // drop near-duplicates
    if (out.some((v) => Math.hypot(v.x - L, (v.y - a) * 1.5, (v.z - b) * 1.5) < 0.012)) continue;
    const d = L - Lm;
    const chroma = Math.hypot(a, b);
    const boost = 1.03 + 0.05 * Math.max(0, 1 - Math.abs(d) * 4); // mids a touch richer
    a *= boost; b *= boost;
    // the ramp's hue shift, gentler on near-greys (a grey board must not turn blue)
    const hk = 0.35 + 0.65 * Math.min(1, chroma / 0.06);
    if (d < 0) { a += COOL[0] * -d * 0.045 * hk; b += COOL[1] * -d * 0.045 * hk; }
    else { a += WARM[0] * d * 0.04 * hk; b += WARM[1] * d * 0.04 * hk; }
    // the darkest colours deepen a little (painted shadow), the lightest open (painted light)
    L += d * 0.06;
    out.push(new THREE.Vector3(L, a, b));
  }
  return out;
}

// ------------------------------------------------------------------------------------------------ the flush
function finish(t: THREE.Texture, out: Uint8Array, w: number, h: number, job: Job): void {
  const old = t.image;
  let img: unknown;
  if ((t as THREE.DataTexture).isDataTexture) {
    img = { data: out, width: w, height: h };
  } else {
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    const g = c.getContext('2d')!;
    const id = g.createImageData(w, h);
    id.data.set(out);
    g.putImageData(id, 0, 0);
    img = c;
  }
  // linear magnification: the shader's paintSnap makes the crisp texels
  swapSource(t, img, true);
  if (isCanvas(old) && !(t as THREE.DataTexture).isDataTexture) watchLive(t, old, job);
}

/** a canvas texture redrawn after its paint: repaint it twice (a deferred first draw), then treat it as live */
function watchLive(t: THREE.Texture, original: HTMLCanvasElement | OffscreenCanvas, job: Job): void {
  let redraws = 0;
  Object.defineProperty(t, 'needsUpdate', {
    configurable: true,
    get: () => false,
    set: (v: boolean) => {
      if (!v) return;
      delete (t as unknown as { needsUpdate?: boolean }).needsUpdate;
      swapSource(t, original, false); // (the canvas as the game just drew it)
      redraws++;
      if (redraws <= 2) { planned.delete(t.source); queue.push(job); }
      else { t.userData.noPaint = true; skipped.add(t.source); stats.reverted++; }
    },
  });
}

function ready(j: Job): boolean { return !!imageOf(j.tex); }

/**
 * a pixel artist's clean-up: an orphan texel (no texel of its colour among its 8 neighbours) takes the colour most of
 * them share (at least 3), so the palette's quantisation leaves clusters and lines, not salt-and-pepper
 */
function despeckle(px: Uint8Array, w: number, h: number, wrap: boolean): void {
  const src = new Uint32Array(px.buffer.slice(px.byteOffset, px.byteOffset + w * h * 4));
  const dst = new Uint32Array(px.buffer, px.byteOffset, w * h);
  const nb = new Uint32Array(8);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const c = src[y * w + x];
    let n = 0, same = false;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      if (!dx && !dy) continue;
      let xx = x + dx, yy = y + dy;
      if (wrap) { xx = (xx + w) % w; yy = (yy + h) % h; } else if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue;
      const v = src[yy * w + xx];
      if (v === c) { same = true; break; }
      nb[n++] = v;
    }
    if (same || n < 5) continue;
    let best = c, bc = 2;
    for (let i = 0; i < n; i++) { let k = 0; for (let j = 0; j < n; j++) if (nb[j] === nb[i]) k++; if (k > bc) { bc = k; best = nb[i]; } }
    dst[y * w + x] = best;
  }
}

/** paint one colour / data job (sync); returns the texels written */
function runJob(P: Painter, j: Job): number {
  const t = j.tex;
  const img = imageOf(t)!;
  const iw = img.width, ih = img.height;
  // the plan was made from a size: keep its ratio if the image came in at another size
  const pl = planned.get(t.source);
  let w = j.w, h = j.h;
  if (pl && (pl.w > iw || pl.h > ih)) { w = Math.min(iw, pl.w); h = Math.min(ih, pl.h); }
  if (w >= iw && h >= ih && j.role !== 'color') return 0;
  const srgb = t.colorSpace === THREE.SRGBColorSpace;
  const src = P.source(t, j.role === 'color' && srgb);
  const mode = j.role === 'normal' ? 1 : j.role === 'data' ? 2 : 0;
  // the seam keeper only where the cut is deep (a 3x cut or less keeps its seams by itself: there the darkest tap is
  // just grain, and the held tools and the faces, seen up close, would come out in dark dashes)
  const keep = j.kind === 'view' || j.kind === 'face' || j.alpha ? 0 : THREE.MathUtils.clamp((Math.max(iw / w, ih / h) - 3) / 3, 0, 1);
  const rt1 = P.down(src, iw, ih, w, h, mode, srgb, keep, j.alpha && j.kind === 'plant' ? 2.2 : 1);
  src.dispose();
  let out: Uint8Array;
  if (j.role !== 'color') {
    out = P.read(rt1);
  } else {
    // helpers on the same texel grid
    const helper = (ht: THREE.Texture | null | undefined, m: number): THREE.WebGLRenderTarget | null => {
      if (!ht || !ht.isTexture) return null;
      const hi = imageOf(ht);
      if (!hi) return null;
      const hs = P.source(ht, false);
      const r = P.down(hs, hi.width, hi.height, w, h, m, false);
      hs.dispose();
      return r;
    };
    const rtN = helper(j.normal, 1), rtA = helper(j.ao, 2);
    const rep = t.wrapS === THREE.RepeatWrapping || t.wrapT === THREE.RepeatWrapping;
    const rt2 = P.rt(w, h);
    const u = P.mPaint.uniforms;
    u.tCol.value = rt1.texture; u.tNor.value = rtN ? rtN.texture : rt1.texture; u.tAo.value = rtA ? rtA.texture : rt1.texture;
    // the clustering is for photo noise that survives the resample: a scan cut 6x or more is already averaged flat,
    // and the filter would only erode its one-texel lines (plank seams, mortar, rims)
    const ratio = Math.max(iw / w, ih / h);
    u.uSize.value.set(w, h); u.uRad.value = ratio >= 6 ? 0 : KUWA[j.kind]; u.uRep.value = rep ? 1 : 0;
    u.uHasN.value = rtN ? 1 : 0; u.uHasAo.value = rtA ? 1 : 0;
    // rows run down the image unless the image is a pre-flipped bitmap (bitmapize: TextureLoader images)
    const preFlipped = typeof ImageBitmap !== 'undefined' && t.image instanceof ImageBitmap && !t.userData.mimeType;
    u.uNy.value = preFlipped ? -1 : 1;
    u.uEnc.value = srgb ? 1 : 0; u.uAlpha.value = j.alpha ? 1 : 0;
    P.draw(P.mPaint, rt2);
    rtN?.dispose(); rtA?.dispose();
    const mid = P.read(rt2);
    const pal = palette(mid, srgb, j.alpha, PAL_K[j.kind], (w * 31 + h * 17) | 0);
    const mu = P.mMap.uniforms;
    for (let i = 0; i < 16; i++) (mu.uPal.value as THREE.Vector3[])[i].copy(pal[Math.min(i, pal.length - 1)]);
    mu.uK.value = pal.length; mu.tSrc.value = rt2.texture; mu.uEnc.value = srgb ? 1 : 0; mu.uAlpha.value = j.alpha ? 1 : 0;
    mu.uEdge.value = j.kind === 'face' ? 0.5 : 1;
    const rt3 = P.rt(w, h);
    P.draw(P.mMap, rt3);
    out = P.read(rt3);
    if (!j.alpha && j.kind !== 'face') despeckle(out, w, h, rep);
    rt2.dispose(); rt3.dispose();
    stats.painted++;
  }
  rt1.dispose();
  if (j.role !== 'color') stats.data++;
  stats.inPx += iw * ih; stats.outPx += w * h;
  finish(t, out, w, h, j);
  return w * h;
}

/**
 * paint what has arrived (the Renderer, every frame before it draws). budgetMs: the most time to spend this frame
 * (Infinity while booting); textures left over are painted on the next frames (drawn unpainted meanwhile).
 */
export function paintFlush(budgetMs = 8): void {
  if (!TEX_ON || !renderer) return;
  if (pendingMats.length) {
    const list = pendingMats.splice(0);
    for (const p of list) {
      const r = p.m as unknown as Record<string, THREE.Texture | null | undefined>;
      const waiting = ['map', ...OTHER_MAPS].some((k) => { const t = r[k]; return paintable(t) && !planned.has(t.source) && !imageOf(t); });
      if (waiting && performance.now() - p.t < 60000) { pendingMats.push(p); continue; }
      paintMaterial(p.m, p.owner, p.view);
    }
  }
  if (lateTex.length) {
    const list = lateTex.splice(0);
    for (const l of list) { const iw = l.tex.image as Img | null; if (iw && iw.width) { const [w, h] = sizeFor(iw, l.ppm, l.kind); enqueue(l.tex, { role: l.role, kind: l.kind, w, h, alpha: l.alpha }); } else lateTex.push(l); }
  }
  if (!queue.length) return;
  painter ??= new Painter(renderer);
  const gl = renderer;
  const prevRT = gl.getRenderTarget();
  const prevAuto = gl.autoClear;
  gl.autoClear = false;
  const t0 = performance.now();
  try {
    for (let i = 0; i < queue.length; ) {
      const j = queue[i];
      if (!ready(j)) { i++; continue; }
      queue.splice(i, 1);
      if (j.tex.userData.painted || j.tex.userData.noPaint) continue;
      if (hasText(j.tex)) { skipped.add(j.tex.source); stats.skippedText++; continue; } // text drawn after it was queued
      try { runJob(painter, j); } catch (e) { console.warn('[paint] failed', j.tex.name, e); skipped.add(j.tex.source); }
      if (performance.now() - t0 > budgetMs) break;
    }
  } finally {
    gl.setRenderTarget(prevRT);
    gl.autoClear = prevAuto;
    stats.ms += performance.now() - t0;
  }
}

/**
 * paint an image for code that builds its own texture data (the terrain's layer arrays): returns a w x h canvas of
 * the painted image (tiling), or null when the paint is off or not ready.
 */
export function paintImage(img: TexImageSource & Img, w: number, h: number, kind: PaintKind = 'terrain'): HTMLCanvasElement | null {
  if (!TEX_ON || !renderer || !img || !img.width) return null;
  painter ??= new Painter(renderer);
  const t = new THREE.Texture(img);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  const job: Job = { tex: t, role: 'color', kind, w, h, alpha: false };
  const gl = renderer, prevRT = gl.getRenderTarget(), t0 = performance.now();
  try { runJob(painter, job); } catch (e) { console.warn('[paint] layer failed', e); return null; } finally { gl.setRenderTarget(prevRT); stats.ms += performance.now() - t0; }
  return t.image instanceof HTMLCanvasElement ? t.image : null;
}

/** the texture stage's state (Settings, QA) */
export function paintStats(): typeof stats & { queued: number; on: boolean } { return { ...stats, ms: Math.round(stats.ms), queued: queue.length, on: TEX_ON }; }
/** is the texture stage on this session (textures painted, nearest texels) */
export function paintTexOn(): boolean { return TEX_ON; }

// ------------------------------------------------------------------------------------------------ painted light
const BAYER = /* glsl */`
float paintBayer(vec2 p) {
  vec2 q = mod(floor(p), 4.0);
  int i = int(q.x) + int(q.y) * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.);
  return (m[i] + 0.5) / 16.0;
}`;

/**
 * crisp texels with anti-aliased edges and mipmaps / anisotropic filtering intact (linear magnification): inside a
 * texel the sample sits on the texel's centre, within half a screen pixel of a texel edge it slides across it; once a
 * texel is smaller than a pixel the snap fades out. (Nearest magnification is not used: Direct3D's anisotropic filter,
 * ANGLE's default on Windows, overrides it and smears the texels.) gx / gy: the uv's screen derivatives.
 */
export const PAINT_SNAP_GLSL = /* glsl */`
#ifndef PAINT_SNAP_FN
#define PAINT_SNAP_FN
vec2 paintSnap(vec2 q, vec2 gx, vec2 gy, vec2 sz) {
  vec2 p = q * sz;
  vec2 d = max((abs(gx) + abs(gy)) * sz, vec2(1e-5));
  vec2 sn = floor(p + 0.5);
  vec2 c = sn + clamp((p - sn) / d, -0.5, 0.5);
  return mix(c, p, clamp(max(d.x, d.y) - 1.0, 0.0, 1.0)) / sz;
}
vec4 paintTex(sampler2D s, vec2 uv) {
  vec2 gx = dFdx(uv), gy = dFdy(uv);
  return textureGrad(s, paintSnap(uv, gx, gy, vec2(textureSize(s, 0))), gx, gy);
}
#endif
`;
/** the map chunks whose samples take the snap */
const SNAP_CHUNKS: [string, string, string][] = [
  ['map_fragment', 'texture2D( map, vMapUv )', 'paintTex( map, vMapUv )'],
  ['normal_fragment_maps', 'texture2D( normalMap, vNormalMapUv )', 'paintTex( normalMap, vNormalMapUv )'],
  ['roughnessmap_fragment', 'texture2D( roughnessMap, vRoughnessMapUv )', 'paintTex( roughnessMap, vRoughnessMapUv )'],
  ['metalnessmap_fragment', 'texture2D( metalnessMap, vMetalnessMapUv )', 'paintTex( metalnessMap, vMetalnessMapUv )'],
  ['emissivemap_fragment', 'texture2D( emissiveMap, vEmissiveMapUv )', 'paintTex( emissiveMap, vEmissiveMapUv )'],
  ['alphamap_fragment', 'texture2D( alphaMap, vAlphaMapUv )', 'paintTex( alphaMap, vAlphaMapUv )'],
];

const LIGHT_PARS = /* glsl */`
uniform float uPaintLight; uniform float uPaintStep; uniform float uPaintSoft; uniform float uPaintHue; uniform float uPaintRim; uniform float uPaintGrid;
uniform float uPaintDark;
varying vec3 vPaintW;
${BAYER}
${PAINT_SNAP_GLSL}
`;

/** the stepped diffuse (after the AO map, so painted occlusion is stepped with the light) */
const LIGHT_BAND = /* glsl */`
if (uPaintLight > 0.5) {
  const vec3 PW = vec3(0.2126, 0.7152, 0.0722);
  #ifdef PAINT_RIM
    float pa = dot(material.diffuseContribution, PW) * RECIPROCAL_PI;
  #else
    float pa = dot(material.diffuseColor, PW) * RECIPROCAL_PI;
  #endif
  vec3 pTot = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse;
  float pd = dot(pTot, PW);
  if (pa > 1e-4 && pd > 1e-7) {
    float pf = log2(pd / pa) / uPaintStep;
    float pb = floor(pf), pr = pf - pb;
    // r13-look v2: where the light falls off fast across the screen (a torch's rim, a lamp's pool edge) bands would
    // draw rings: there the light stays smooth; bands only where it changes slowly enough to paint as flat steps
    float pK = 1.0 - smoothstep(0.12, 0.35, fwidth(pf));
    #ifdef PAINT_VIEW
      float pq = pb + step(0.5, pr); // the first-person hands and tools: hard bands, never a dither
    #else
      float pt = clamp((pr - 0.5 + uPaintSoft) / (2.0 * uPaintSoft), 0.0, 1.0);
      #ifdef USE_MAP
        vec2 pCell = floor(vMapUv * vec2(textureSize(map, 0)));
      #else
        vec3 pAn = abs(cross(dFdx(vPaintW), dFdy(vPaintW)));
        vec2 pPc = pAn.x > pAn.y && pAn.x > pAn.z ? vPaintW.zy : pAn.y > pAn.z ? vPaintW.xz : vPaintW.xy;
        vec2 pCell = floor(pPc * uPaintGrid);
      #endif
      float pq = pb + (pt > paintBayer(pCell) ? 1.0 : 0.0);
    #endif
    float pk = exp2((pq - pf) * uPaintStep * pK);
    // shade cools toward dusk violet-blue, light warms (by the share of direct light)
    float lit = clamp(dot(reflectedLight.directDiffuse, PW) / max(pd, 1e-7), 0.0, 1.0);
    vec3 tint = mix(vec3(1.0), mix(vec3(0.975, 0.985, 1.03), vec3(1.03, 1.0, 0.96), lit), uPaintHue); // (v2: gentler cool: grey boards stayed violet)
    reflectedLight.directDiffuse *= pk * tint;
    reflectedLight.indirectDiffuse *= pk * tint;
  }
}
`;

/** the night rim: inserted into the direct-light function (every light: lamps, fire, moon, flashlight spill) */
const RIM = /* glsl */`
#ifdef PAINT_RIM
if (uPaintLight > 0.5 && uPaintDark > 0.01) {
  float rv = 1.0 - saturate(dot(geometryNormal, geometryViewDir));
  float back = saturate(0.35 - dot(directLight.direction, geometryViewDir) * 0.65);
  reflectedLight.directDiffuse += directLight.color * BRDF_Lambert(material.diffuseContribution) * (rv * rv * rv * rv * back * uPaintRim * uPaintDark * 2.2);
}
#endif
`;

const lightDone = new WeakSet<THREE.Material>();
/**
 * the painted light on one lit material (wraps its onBeforeCompile; its program key gains '|pl1'). Safe on the
 * terrain, the trees and anything already patched; leaves shader, unlit and see-through materials alone.
 */
export function patchLight(m: THREE.Material): void {
  if (!paint.on || lightDone.has(m) || !LIT(m) || (m as THREE.ShaderMaterial).isShaderMaterial || m.userData.paintText) return;
  lightDone.add(m);
  const physical = !!(m as THREE.MeshStandardMaterial).isMeshStandardMaterial;
  const prev = m.onBeforeCompile;
  const prevKey = m.customProgramCacheKey;
  const baseKey = prevKey === THREE.Material.prototype.customProgramCacheKey ? prev.toString() : null;
  m.onBeforeCompile = (sh, r) => {
    prev.call(m, sh, r);
    Object.assign(sh.uniforms, PAINT_U);
    sh.uniforms.uPaintDark = G.uDarkness;
    if (!sh.vertexShader.includes('#include <project_vertex>') || !sh.fragmentShader.includes('#include <aomap_fragment>')) return;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vPaintW;')
      .replace('#include <project_vertex>', `#include <project_vertex>
        {
          vec4 pw = vec4(transformed, 1.0);
          #ifdef USE_BATCHING
            pw = batchingMatrix * pw;
          #endif
          #ifdef USE_INSTANCING
            pw = instanceMatrix * pw;
          #endif
          vPaintW = (modelMatrix * pw).xyz;
        }`);
    let fs = sh.fragmentShader.replace('#include <common>', `#include <common>\n${LIGHT_PARS}`);
    const snap = !!m.userData.paintSnap;
    if (snap) for (const [chunk, from, to] of SNAP_CHUNKS) {
      const inc = `#include <${chunk}>`;
      if (fs.includes(inc)) fs = fs.replace(inc, (THREE.ShaderChunk as Record<string, string>)[chunk].split(from).join(to));
    }
    const ao = snap ? THREE.ShaderChunk.aomap_fragment.split('texture2D( aoMap, vAoMapUv )').join('paintTex( aoMap, vAoMapUv )') : '#include <aomap_fragment>';
    fs = fs.replace('#include <aomap_fragment>', `${ao}\n${LIGHT_BAND}`);
    if (physical) {
      const target = 'reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );';
      if (fs.includes('#include <lights_physical_pars_fragment>')) fs = fs.replace('#include <lights_physical_pars_fragment>', THREE.ShaderChunk.lights_physical_pars_fragment.replace(target, target + RIM));
      else if (fs.includes(target)) fs = fs.replace(target, target + RIM);
      sh.defines = { ...(sh.defines ?? {}), PAINT_RIM: '' };
    }
    if (m.userData.paintView) sh.defines = { ...(sh.defines ?? {}), PAINT_VIEW: '' }; // r13-look v2
    sh.fragmentShader = fs;
  };
  m.customProgramCacheKey = () => (baseKey ?? prevKey.call(m)) + (m.userData.paintSnap ? '|pl2s' : '|pl2') + (m.userData.paintView ? 'v' : '');
  m.needsUpdate = true;
}

(globalThis as unknown as { __paint: unknown }).__paint = { paint, PAINT_U, PAINT_POST, DENSITY, stats: paintStats, setPaintLook };
