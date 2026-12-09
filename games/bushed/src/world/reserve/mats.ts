// r11-world: the reserve's materials and its sign lettering.
//
// Materials are the town's (src/places/town/mats.ts: Poly Haven scans with world-metre UVs, large-scale variation,
// sky reflections) plus the scans the cabin and the store already ship (log walls, cedar shakes, corrugated rust,
// weathered planks, painted metal, canvas), registered into the same TOWN_MATS table under r_* names so the town's
// mesh writer (TMesh) builds them like its own.
//
// Signs are real boards (a bevelled plank box in a painted-wood material) with the lettering as a separate decal:
// pixel-art type (src/ui/pixfont.ts) set at its native grid on a transparent canvas, nearest-sampled up close, so the
// letters stay crisp pixel art on a realistic board, like routed and painted park signs.
import * as THREE from 'three';
import { TOWN_MATS, townMat } from '../../places/town/mats';
import { pixelText, pixelWidth, onPixelFonts, type PixFace } from '../../ui/pixfont';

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
  face?: PixFace;
  /** whole scale (font pixels per canvas pixel) */
  s?: number;
  color?: string;
  /** canvas y of the line's middle (default: lines spread evenly) */
  y?: number;
  align?: 'left' | 'center' | 'right';
  x?: number;
}
export interface SignSpec {
  /** canvas size in pixels (the board's size in metres times its pixels per metre) */
  w: number; h: number;
  lines: SignLine[];
  /** a routed border inset (px), drawn in the ink colour; 0 for none */
  border?: number;
  ink?: string;
  /** small pictograms: 'tent' | 'boat' | 'tower' | 'arrowL' | 'arrowR' | 'arrowU' | 'fish' | 'fire' | 'nessie' | 'bear' | 'wc' | 'water' */
  icons?: { kind: string; x: number; y: number; s?: number; color?: string }[];
  /** a solid background (default transparent: a decal over the board) */
  bg?: string;
}

const PICTO: Record<string, string[]> = {
  // 9 x 9 pixel pictograms (# = ink)
  tent: ['....#....', '...###...', '..##.##..', '..#...#..', '.##...##.', '.#..#..#.', '##.###.##', '#..###..#', '#########'],
  boat: ['.........', '....#....', '....##...', '....###..', '....####.', '....#....', '#########', '.#######.', '..#####..'],
  tower: ['...###...', '..#####..', '...#.#...', '...#.#...', '..#...#..', '..##.##..', '.#..#..#.', '.#.#.#.#.', '#.......#'],
  arrowR: ['.........', '.....#...', '.....##..', '########.', '#########', '########.', '.....##..', '.....#...', '.........'],
  arrowL: ['.........', '...#.....', '..##.....', '.########', '#########', '.########', '..##.....', '...#.....', '.........'],
  arrowU: ['....#....', '...###...', '..#####..', '.#######.', '...###...', '...###...', '...###...', '...###...', '...###...'],
  fish: ['.........', '.........', '..####..#', '.######.#', '#.#######', '.######.#', '..####..#', '.........', '.........'],
  fire: ['....#....', '...##....', '...###.#.', '..#####..', '.###.###.', '.##...##.', '..#####..', '#.......#', '.#######.'],
  nessie: ['.....##..', '....#.##.', '....#....', '....#....', '...#.....', '...#.....', '..#..##..', '##.##..##', '~~~~~~~~~'],
  bear: ['.........', '##.......', '########.', '#########', '.########', '.########', '.##...##.', '.##...##.', '.........'],
  wc: ['.#.....#.', '###...###', '.#.....#.', '###...###', '.#...#####', '.#.....#.', '.#.....#.', '.#....#.#', '.........'],
  water: ['....#....', '....#....', '...###...', '..#####..', '.#######.', '.#######.', '.#######.', '..#####..', '...###...'],
  phone: ['.#######.', '#.......#', '#.##.##.#', '..#####..', '.#.#.#.#.', '.#######.', '.#.#.#.#.', '.#######.', '.........'],
  binoc: ['.........', '.##...##.', '####.####', '#########', '#########', '####.####', '.##...##.', '.........', '.........'],
};

let fontsIn = false;
onPixelFonts(() => { fontsIn = true; });
/** paint lettering (and pictograms) on a transparent canvas at native pixel scale */
export function paintSign(spec: SignSpec, c?: HTMLCanvasElement): HTMLCanvasElement {
  const cv = c ?? document.createElement('canvas');
  cv.width = spec.w; cv.height = spec.h;
  const g = cv.getContext('2d')!;
  g.imageSmoothingEnabled = false;
  g.clearRect(0, 0, spec.w, spec.h);
  if (spec.bg) { g.fillStyle = spec.bg; g.fillRect(0, 0, spec.w, spec.h); }
  const ink = spec.ink ?? '#e8c25a';
  if (spec.border) {
    const b = spec.border;
    g.fillStyle = ink;
    g.fillRect(b, b, spec.w - 2 * b, 1); g.fillRect(b, spec.h - b - 1, spec.w - 2 * b, 1);
    g.fillRect(b, b, 1, spec.h - 2 * b); g.fillRect(spec.w - b - 1, b, 1, spec.h - 2 * b);
  }
  const n = spec.lines.length;
  spec.lines.forEach((L, i) => {
    const face = L.face ?? 'big';
    const y = L.y ?? Math.round(((i + 0.5) / n) * spec.h);
    const x = L.x ?? (L.align === 'left' ? (spec.border ?? 0) + 4 : L.align === 'right' ? spec.w - (spec.border ?? 0) - 4 : spec.w / 2);
    const s = L.s ?? 1, maxW = spec.w - 2 * ((spec.border ?? 0) + 3);
    if (fontsIn && import.meta.env.DEV && pixelWidth(L.text, face, s) > maxW) console.warn(`[reserve sign] "${L.text}" is ${pixelWidth(L.text, face, s)} px on a ${maxW} px board`);
    pixelText(g, L.text, x, y, { face, s, color: L.color ?? ink, align: L.align ?? 'center', baseline: 'middle', maxW });
  });
  for (const ic of spec.icons ?? []) {
    const P = PICTO[ic.kind]; if (!P) continue;
    const s = ic.s ?? 1;
    g.fillStyle = ic.color ?? ink;
    P.forEach((row, j) => { for (let i = 0; i < row.length; i++) if (row[i] === '#' || row[i] === '~') g.fillRect(ic.x + i * s, ic.y + j * s, s, s); });
  }
  return cv;
}

/** the width of a line in canvas pixels (for sizing boards) */
export function signTextWidth(text: string, face: PixFace = 'big', s = 1): number { return pixelWidth(text, face, s); }

const decals: THREE.MeshStandardMaterial[] = [];
/** a lettering decal material: nearest up close (crisp pixel type), mipmapped far; repainted when the fonts arrive */
export function signDecal(spec: SignSpec, o: { glow?: number } = {}): THREE.MeshStandardMaterial {
  const c = paintSign(spec);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.magFilter = THREE.NearestFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.anisotropy = 8;
  t.userData.keepSmooth = true;
  const m = new THREE.MeshStandardMaterial({ map: t, transparent: !spec.bg, alphaTest: spec.bg ? 0 : 0.5, roughness: 0.7, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  if (o.glow) { m.emissiveMap = t; m.emissive.setRGB(o.glow, o.glow, o.glow); }
  m.name = 'reserve_sign';
  decals.push(m);
  onPixelFonts(() => { paintSign(spec, c); t.needsUpdate = true; });
  return m;
}
