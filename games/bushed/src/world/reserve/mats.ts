// r11-world: the reserve's materials and its sign lettering.
//
// Materials are the town's (src/places/town/mats.ts: Poly Haven scans with world-metre UVs, large-scale variation,
// sky reflections) plus the scans the cabin and the store already ship (log walls, cedar shakes, corrugated rust,
// weathered planks, painted metal, canvas), registered into the same TOWN_MATS table under r_* names so the town's
// mesh writer (TMesh) builds them like its own.
//
// Signs are real boards (a bevelled plank box in a painted-wood material) with the lettering as a separate decal.
// r13-fonts: the lettering is pixel type (src/ui/typeset.ts, the FONT tokens of src/ui/type.ts: Jersey for park signs,
// Pixel Operator for notes), set on whole canvas pixels of a supersampled canvas (each font pixel k canvas pixels wide,
// so the mipmapped decal keeps square letters); a sign that carries a picture carries a real one (a public-domain print).
import * as THREE from 'three';
import { TOWN_MATS, townMat } from '../../places/town/mats';
import { typeText, typeWidth, onFaces, type TypeFace } from '../../ui/typeset';

let registered = false;
/** add the reserve's r_* materials to the town table (idempotent) */
export function registerReserveMats(): void {
  if (registered) return;
  registered = true;
  const M = TOWN_MATS as Record<string, (typeof TOWN_MATS)[string]>;
  const scan = (tex: string, normal: string, tile: number, extra: Partial<(typeof TOWN_MATS)[string]> = {}) => ({ tex: `../${tex}`, normal: `../${normal}`, tile, rough: 0.9, ...extra });
  M.r_logs = scan('places/log_ext.png', 'places/log_ext_n.png', 2, { rough: 0.95 });
  M.r_logwall = scan('building/log_wall_albedo.png', 'building/log_wall_normal.png', 2.2, { rough: 0.95 });
  M.r_shakes = scan('building/cedar_shakes_albedo.png', 'building/cedar_shakes_normal.png', 1.6, { rough: 0.95, normalScale: 1.3 });
  M.r_shakes_grey = scan('places/shakes.png', 'places/shakes_n.png', 2, { rough: 0.95 });
  M.r_corr = scan('building/corrugated_rust_albedo.png', 'building/corrugated_rust_normal.png', 2, { rough: 0.7, metal: 0.3 });
  M.r_corr_grey = scan('places/corrugated.png', 'places/corrugated_n.png', 2, { rough: 0.6, metal: 0.4 });
  M.r_planks = scan('store_pbr/weathered_brown_planks_diff.jpg', 'store_pbr/weathered_brown_planks_nor.jpg', 2, { rough: 0.92 });
  M.r_planks_grey = scan('store_pbr/wood_planks_grey_diff.jpg', 'store_pbr/wood_planks_grey_nor.jpg', 1.8, { rough: 0.92 });
  M.r_rough = scan('building/rough_planks_albedo.png', 'building/rough_planks_normal.png', 1.6, { rough: 0.95 });
  M.r_deck = scan('places/planks_grey.png', 'places/planks_grey_n.png', 1.5, { rough: 0.92 });
  M.r_siding = scan('building/painted_siding_albedo.png', 'building/painted_siding_normal.png', 1.4, { rough: 0.85 });
  M.r_siding_red = scan('places/siding_red.png', 'places/siding_red_n.png', 1.57, { rough: 0.85 });
  M.r_siding_green = scan('places/boards_green.png', 'places/boards_green_n.png', 2, { rough: 0.85 });
  M.r_siding_brown = scan('town/siding_old.jpg', 'town/siding_old_n.jpg', 1.57, { rough: 0.9, color: 0xa47e5c });
  M.r_siding_yellow = scan('building/painted_siding_albedo.png', 'building/painted_siding_normal.png', 1.4, { rough: 0.85, color: 0xe8c879 });
  M.r_siding_blue = scan('building/painted_siding_albedo.png', 'building/painted_siding_normal.png', 1.4, { rough: 0.85, color: 0x9fb4c4 });
  M.r_concrete = scan('building/concrete_albedo.png', 'building/concrete_normal.png', 2.5, { rough: 0.92 });
  M.r_fieldstone = scan('building/fieldstone_albedo.png', 'building/fieldstone_normal.png', 2, { rough: 0.92 });
  M.r_stone = scan('places/stone.png', 'places/stone_n.png', 2, { rough: 0.92 });
  M.r_rustmetal = scan('store_pbr/rusty_metal_02_diff.jpg', 'store_pbr/rusty_metal_02_nor.jpg', 1.2, { rough: 0.7, metal: 0.4 });
  M.r_paintmetal = scan('store_pbr/rusty_painted_metal_diff.jpg', 'store_pbr/rusty_painted_metal_nor.jpg', 1.2, { rough: 0.6, metal: 0.3 });
  M.r_bluemetal = scan('store_pbr/rusty_painted_metal_diff.jpg', 'store_pbr/rusty_painted_metal_nor.jpg', 1.2, { rough: 0.5, metal: 0.4, color: 0x7d9ab8 });
  M.r_corr_iron = scan('store_pbr/worn_corrugated_iron_diff.jpg', 'store_pbr/worn_corrugated_iron_nor.jpg', 2, { rough: 0.6, metal: 0.4 });
  M.r_whiteplanks = scan('store_pbr/white_planks_clean_diff.jpg', 'store_pbr/white_planks_clean_nor.jpg', 2, { rough: 0.8 });
  M.r_greenmetal = scan('store_pbr/rusty_painted_metal_diff.jpg', 'store_pbr/rusty_painted_metal_nor.jpg', 1.2, { rough: 0.6, metal: 0.3, color: 0x6e8a6a });
  M.r_plywood = scan('store_pbr/plywood_diff.jpg', 'store_pbr/plywood_nor.jpg', 1.2, { rough: 0.85 });
  M.r_galv = scan('places/galv.png', 'places/galv_n.png', 2, { rough: 0.45, metal: 0.7 });
  M.r_iron = scan('places/iron.png', 'places/iron_n.png', 1.5, { rough: 0.7, metal: 0.5 });
  M.r_canvas = scan('places/canvas.png', 'places/canvas_n.png', 1, { rough: 0.95, side: THREE.DoubleSide });
  M.r_canvas_orange = scan('places/canvas.png', 'places/canvas_n.png', 1, { rough: 0.9, side: THREE.DoubleSide, color: 0xd8703a });
  M.r_canvas_blue = scan('places/canvas.png', 'places/canvas_n.png', 1, { rough: 0.9, side: THREE.DoubleSide, color: 0x5d7fa8 });
  M.r_canvas_green = scan('places/canvas.png', 'places/canvas_n.png', 1, { rough: 0.9, side: THREE.DoubleSide, color: 0x7d8f58 });
  M.r_bark = scan('places/bark_light.png', 'places/bark_light_n.png', 1.5, { rough: 0.95 });
  M.r_endgrain = scan('places/endgrain.png', 'places/endgrain_n.png', 0.6, { rough: 0.9 });
  M.r_freshwood = scan('places/wood_fresh.png', 'places/wood_fresh_n.png', 2, { rough: 0.85 });
  M.r_signbrown = scan('store_pbr/white_planks_clean_diff.jpg', 'store_pbr/white_planks_clean_nor.jpg', 3, { rough: 0.75, color: 0x7a5234, mottle: 0.35 });
  // the painted boards need a light base: the old siding scan is dark brown, so tinting it gave black "green" and
  // brown "white" boards (dark ink on them read as nothing) and near-black "brown" ones
  M.r_signgreen = scan('store_pbr/white_planks_clean_diff.jpg', 'store_pbr/white_planks_clean_nor.jpg', 3, { rough: 0.7, color: 0x4a6e4c, mottle: 0.3 });
  M.r_signwhite = scan('store_pbr/white_planks_clean_diff.jpg', 'store_pbr/white_planks_clean_nor.jpg', 3, { rough: 0.7, color: 0xfffcf4, mottle: 0.2 });
  M.r_red = scan('places/rusty_red.png', 'places/rusty_red_n.png', 1, { rough: 0.6, metal: 0.2 });
  M.r_gravel = { tex: '../terrain_hd/gravel_albedo.jpg', normal: '../terrain_hd/gravel_normal.jpg', tile: 2.5, rough: 1, polygonOffset: -2, mottle: 0.6, roughMap: false };
  M.r_dirt = { tex: '../terrain_hd/dirt_albedo.jpg', normal: '../terrain_hd/dirt_normal.jpg', tile: 2.5, rough: 1, polygonOffset: -2, mottle: 0.6, roughMap: false };
  M.r_mud = { tex: '../terrain_hd/mud_albedo.jpg', normal: '../terrain_hd/mud_normal.jpg', tile: 2.5, rough: 0.8, polygonOffset: -2, mottle: 0.6, roughMap: false };
  M.r_glass = { rough: 0.05, color: 0x22303a, metal: 0.2, spec: 2.2, mottle: 0 };
  M.r_black = { rough: 0.8, color: 0x161412, mottle: 0 };
  M.r_brass = { tex: '../places/galv.png', normal: '../places/galv_n.png', tile: 1, rough: 0.35, metal: 0.9, color: 0xc9a25a, mottle: 0.2 };
  M.r_chrome = { tex: '../places/galv.png', normal: '../places/galv_n.png', tile: 1, rough: 0.25, metal: 0.95, color: 0xd8dde0, mottle: 0.1 };
  M.r_white = { tex: 'clapboard_cream', normal: 'clapboard', tile: 3, rough: 0.6, color: 0xfffaf0, mottle: 0.3 };
  M.r_yellow = { tex: '../places/galv.png', normal: '../places/galv_n.png', tile: 2, rough: 0.6, metal: 0.1, color: 0xd9a92a, mottle: 0.3 };
  M.r_orange = { tex: '../places/galv.png', normal: '../places/galv_n.png', tile: 2, rough: 0.6, metal: 0.1, color: 0xd0581e, mottle: 0.3 };
  M.r_rope = { tex: '../places/rope.png', tile: 0.15, rough: 0.95, mottle: 0 };
}

/** a town/reserve material by name (registers the reserve's first) */
export function rmat(name: string): THREE.MeshStandardMaterial { registerReserveMats(); return townMat(name); }

// ------------------------------------------------------------------------------------------------ lettering
export interface SignLine {
  text: string;
  face?: TypeFace;
  /** whole scale (font pixels per canvas pixel) */
  s?: number;
  color?: string;
  /** canvas y of the line's middle (default: lines spread evenly) */
  y?: number;
  align?: 'left' | 'center' | 'right';
  x?: number;
}
export interface SignSpec {
  /** the board's size in canvas units (its size in metres times its pixels per metre) */
  w: number; h: number;
  lines: SignLine[];
  /** a routed border inset (units), drawn in the ink colour; 0 for none */
  border?: number;
  ink?: string;
  /** a solid background (default transparent: a decal over the board) */
  bg?: string;
  /** r12-fonts: a real picture on the board (a public-domain print under public/assets/), in canvas units, cover-fitted */
  image?: { src: string; x: number; y: number; w: number; h: number; frame?: string };
  /** r12-fonts: painting under the lettering, in canvas units (a dial's colour bands) */
  draw?: (g: CanvasRenderingContext2D, w: number, h: number) => void;
  /** canvas pixels per unit (supersampling; r13-fonts: the pixel type lands on whole canvas pixels at this resolution) */
  k?: number;
}

let fontsIn = false;
onFaces(() => { fontsIn = true; });
/** r12-fonts: paint the lettering (and a picture) on a transparent canvas, antialiased at k pixels per unit */
export function paintSign(spec: SignSpec, c?: HTMLCanvasElement, pic?: HTMLImageElement): HTMLCanvasElement {
  const k = spec.k ?? 4;
  const cv = c ?? document.createElement('canvas');
  cv.width = Math.max(1, Math.round(spec.w * k)); cv.height = Math.max(1, Math.round(spec.h * k));
  const g = cv.getContext('2d')!;
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.clearRect(0, 0, cv.width, cv.height);
  g.setTransform(cv.width / spec.w, 0, 0, cv.height / spec.h, 0, 0);
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
  if (spec.bg) { g.fillStyle = spec.bg; g.fillRect(0, 0, spec.w, spec.h); }
  const ink = spec.ink ?? '#efe3c2';
  if (spec.border) { // a routed groove: a rounded rectangle, the router's corner radius
    const b = spec.border;
    g.strokeStyle = ink; g.lineWidth = Math.max(0.6, b * 0.32);
    g.beginPath(); g.roundRect(b, b, spec.w - 2 * b, spec.h - 2 * b, b * 1.4); g.stroke();
  }
  const im = spec.image;
  if (im && pic && pic.naturalWidth) {
    const a = im.w / im.h, pa = pic.naturalWidth / pic.naturalHeight;
    const sw = pa > a ? pic.naturalHeight * a : pic.naturalWidth, sh = pa > a ? pic.naturalHeight : pic.naturalWidth / a;
    g.drawImage(pic, (pic.naturalWidth - sw) / 2, (pic.naturalHeight - sh) / 2, sw, sh, im.x, im.y, im.w, im.h);
    if (im.frame) { g.strokeStyle = im.frame; g.lineWidth = 1; g.strokeRect(im.x - 0.5, im.y - 0.5, im.w + 1, im.h + 1); }
  }
  spec.draw?.(g, spec.w, spec.h);
  const n = spec.lines.length;
  spec.lines.forEach((L, i) => {
    const face = L.face ?? 'sign';
    const y = L.y ?? ((i + 0.5) / n) * spec.h;
    const x = L.x ?? (L.align === 'left' ? (spec.border ?? 0) + 4 : L.align === 'right' ? spec.w - (spec.border ?? 0) - 4 : spec.w / 2);
    const s = L.s ?? 1, maxW = spec.w - 2 * ((spec.border ?? 0) + 3);
    if (fontsIn && import.meta.env.DEV && typeWidth(L.text, face, s) > maxW) console.warn(`[reserve sign] "${L.text}" is ${typeWidth(L.text, face, s)} units on a ${maxW} unit board`);
    typeText(g, L.text, x, y, { face, s, color: L.color ?? ink, align: L.align ?? 'center', baseline: 'middle', maxW });
  });
  return cv;
}

/** the width of a line in canvas units (for sizing boards) */
export function signTextWidth(text: string, face: TypeFace = 'sign', s = 1): number { return typeWidth(text, face, s); }

const decals: THREE.MeshStandardMaterial[] = [];
/** a lettering decal material: pixel type (r13-fonts) on a supersampled canvas (linear, mipmapped, anisotropic), alpha-blended over the board;
 *  repainted when the fonts (and its picture) arrive. `ppm`: the board's units per metre (sets the supersampling) */
export function signDecal(spec: SignSpec, o: { glow?: number; ppm?: number } = {}): THREE.MeshStandardMaterial {
  const sp: SignSpec = { ...spec, k: spec.k ?? Math.max(3, Math.min(8, Math.round(256 / (o.ppm ?? 64)), Math.floor(4096 / Math.max(spec.w, spec.h)))) };
  let pic: HTMLImageElement | undefined;
  const c = paintSign(sp);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.anisotropy = 8;
  t.userData.keepSmooth = true;
  const m = new THREE.MeshStandardMaterial({ map: t, transparent: !sp.bg, depthWrite: !!sp.bg, alphaTest: sp.bg ? 0 : 0.01, roughness: 0.7, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  if (o.glow) { m.emissiveMap = t; m.emissive.setRGB(o.glow, o.glow, o.glow); }
  m.name = 'reserve_sign';
  decals.push(m);
  const repaint = () => { paintSign(sp, c, pic); t.needsUpdate = true; };
  onFaces(repaint);
  if (sp.image) { const im = new Image(); im.onload = () => { pic = im; repaint(); }; im.src = sp.image.src; }
  return m;
}
