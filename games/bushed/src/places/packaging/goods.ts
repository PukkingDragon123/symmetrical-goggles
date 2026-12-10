// The packaged goods: every product Pruneau's sells in a can, jar, tin, bottle, carton, bag, pouch or paper, built
// to real dimensions (mm in, metres out) on the packaging atlas (tools/designs.py draws the labels to the same
// dimensions). products.ts merges these builders into buildProduct().
import * as THREE from 'three';
import { Mesher, Rand, V, lathe, tube, boxAt } from '../kit';
import { ensurePackMats } from './mats';
import { scan } from './scans';
import { ensureFabricMats } from './storepbr';
import { wrap, lathePiece, disc, flat, boxDie, bandBox, boxSw, sleeve, bag, pouch, pillow, gableCarton, pieceUV } from './forms';
import { SNACK_BUILDERS } from './snacks'; // r12-snacks: the snack aisle's own atlas, builders and items

type Builder = (ms: Mesher, r: Rand) => void;
const MM = 0.001;

/** plain turned glass / plastic (no texture) */
function turn(ms: Mesher, mat: string, profile: [number, number][], seg = 28): void {
  lathe(ms, mat, profile.map(([r, y]) => [r * MM, y * MM] as [number, number]), seg, { uNorm: true, vNorm: true, uv: [0, 0, 0.001, 0.001] });
}

/** a food can: rolled bottom and top seams, a paper label between them, a ribbed end on top */
function can(ms: Mesher, key: string, r: number, h: number, y0: number, y1: number): void {
  lathePiece(ms, 'pk', [[0.01, 1.8], [r - 4.5, 1.8], [r - 2, 0], [r + 0.4, 1.6], [r + 0.5, 4], [r, y0]], 'tin_plain');
  wrap(ms, key, r + 0.15, y0, y1);
  lathePiece(ms, 'pk', [[r, y1], [r + 0.5, h - 3.5], [r + 0.5, h - 0.6], [r - 1.2, h], [r - 3.4, h - 1.4]], 'tin_plain');
  disc(ms, 'can_end', h - 1.4, r - 3.4);
}

/** a crown-capped stubby */
function stubby(ms: Mesher): void {
  turn(ms, 'pk_glass_amber', [[0.01, 0], [26, 0], [30.5, 2.5], [32.2, 9], [32.2, 74], [31.2, 80], [27, 87], [19, 94], [15.6, 100], [14.8, 106], [14.6, 110], [15.7, 111.5], [15.7, 113.5]], 32);
  const A = 2.62 / 2, B = 1.7 / 2;
  wrap(ms, 'beer_front', 32.45, 15, 71, { a0: -A, a1: A });
  wrap(ms, 'beer_back', 32.45, 20, 66, { a0: Math.PI - B, a1: Math.PI + B });
  wrap(ms, 'beer_neck', 16.9, 93.5, 107.5, { r1: 14.95 });
  lathePiece(ms, 'pk', [[15.9, 112.5], [16.5, 114.2], [16.3, 116.8], [15.0, 117.8]], 'tin_gold', 21);
  disc(ms, 'beer_cap', 117.8, 15.0, { dome: 0.4 });
}

export const PACKAGED: Record<string, Builder> = {
  // ------------------------------------------------------------------ store goods
  beer(ms) { ensurePackMats(); stubby(ms); },
  coffee(ms) {
    ensurePackMats();
    lathePiece(ms, 'pk', [[0.01, 1.6], [47, 1.6], [50, 0], [51.2, 1.8], [51.2, 4.4], [50.6, 6]], 'tin_plain');
    wrap(ms, 'coffee', 50.65, 6, 122);
    lathePiece(ms, 'pk', [[50.6, 122], [51.4, 123.4], [51.4, 124.6]], 'tin_plain');
    lathePiece(ms, 'pk', [[52.7, 123.6], [52.9, 130.2], [52, 131.4], [51.3, 131.6]], 'tin_gold');
    disc(ms, 'coffee_lid', 131.5, 51.4, { dome: 0.6 });
  },
  beans(ms) { ensurePackMats(); can(ms, 'beans', 37.8, 110, 8, 104); },
  syrup(ms) {
    ensurePackMats();
    bandBox(ms, 'syrup', 130, 165, 55, 'tin_plain', { y0: 2.5 });
    // rolled seams at the top and bottom edges, the screw neck and cap at the back right
    bandBox(ms, 'tin_plain', 131.6, 2.6, 56.6, 'tin_plain', { y0: 0 });
    bandBox(ms, 'tin_plain', 131.6, 2.6, 56.6, 'tin_plain', { y0: 167.4 });
    ms.pushT(0.035, 0.17, -0.004);
    lathePiece(ms, 'pk', [[0.01, 0], [15, 0], [15, 2], [11.5, 3], [11.5, 6]], 'tin_plain', 18);
    lathePiece(ms, 'pk', [[13.8, 5], [14, 13], [12.8, 14.2], [0.01, 14.4]], 'tin_gold', 22);
    ms.pop();
  },
  cookies(ms) {
    ensurePackMats();
    lathePiece(ms, 'pk', [[0.01, 1.4], [95, 1.4], [98, 0], [99.3, 1.6], [99.2, 3], [98.6, 3.4]], 'tin_gold', 48);
    wrap(ms, 'cookies', 98.7, 3.2, 55.2, { seg: 64 });
    wrap(ms, 'cookies_band', 101.6, 56, 80, { seg: 64 });
    lathePiece(ms, 'pk', [[101.6, 54.8], [101.9, 56], [101.6, 80], [100.6, 81.6]], 'tin_gold', 48);
    disc(ms, 'cookies_lid', 81.5, 100.6, { dome: 1.6, seg: 64 });
  },
  jerky(ms) {
    ensurePackMats();
    pouch(ms, 'jerky', 120, 180, 22, { seed: 3, puff: 8, pinch: 0.08, crumple: 0.7 });
  },
  matches(ms) {
    ensurePackMats();
    // the printed sleeve, the drawer pulled out a little at +X showing the red heads
    sleeve(ms, 'matches', 110, 30, 65, ['top', 'front', 'bottom', 'back']);
    const k = pieceUV('kraft');
    for (const s of [1, -1]) {
      ms.pushT(s * 0.055, 0.015, 0, s * Math.PI / 2);
      ms.quad('pk', V(-0.032, -0.0145, 0), V(0.032, -0.0145, 0), V(0.032, 0.0145, 0), V(-0.032, 0.0145, 0), k.uv(0, 30), k.uv(64, 30), k.uv(64, 0), k.uv(0, 0));
      ms.pop();
    }
    ms.pushT(0.064, 0.001, 0);
    bandBox(ms, 'kraft', 18, 27, 62, 'kraft', { caps: false });
    ms.pop();
    const r = new Rand(7);
    for (let i = 0; i < 6; i++) for (let j = 0; j < 9; j++) {
      ms.pushT(0.058 + i * 0.0025 + r.range(-0.0004, 0.0004), 0.0238 + r.range(0, 0.0012), -0.028 + j * 0.0068 + r.range(-0.0005, 0.0005), r.range(-0.2, 0.2));
      boxSw(ms, 'cap_red', 3.6, 3.4, 3.2);
      ms.pop();
    }
    void THREE;
  },
  batteries(ms) {
    ensurePackMats();
    for (const x of [-17.5, 17.5]) {
      ms.pushT(x * MM, 0, 0, x > 0 ? 0.4 : -0.3);
      lathePiece(ms, 'pk', [[0.01, 0], [15.5, 0], [17, 1.4], [17, 3]], 'tin_plain', 20);
      wrap(ms, 'battery', 17.05, 3, 59, { seg: 28 });
      lathePiece(ms, 'pk', [[17, 59], [16, 61], [6, 61], [6, 63.4], [0.01, 63.5]], 'tin_plain', 20);
      ms.pop();
    }
    bandBox(ms, 'battery_band', 74, 30, 36, 'kraft', { y0: 14, caps: false });
  },
  eggs(ms) {
    ensurePackMats();
    // moulded pulp: a base of six cups, a domed lid, the printed label glued on top
    boxSw(ms, 'pulp', 155, 38, 105);
    for (let i = 0; i < 3; i++) for (const s of [-1, 1]) {
      ms.pushT((-0.05 + i * 0.05), 0.02, s * 0.051);
      lathePiece(ms, 'pk', [[22, -20], [24.5, 0], [21, 18]], 'pulp', 12);
      ms.pop();
    }
    pillow(ms, 'pulp', 158, 22, 108, { y0: 38, puff: 1.5, topPuff: 3, crumple: 0.3, seed: 5 });
    ms.pushT(0, 0.0645, 0, 0, -Math.PI / 2);
    flat(ms, 'eggs_label', 120, 80);
    ms.pop();
  },
  bacon(ms) {
    ensurePackMats();
    pillow(ms, 'butcher', 170, 46, 110, { seed: 9, puff: 5, topPuff: 6, crumple: 1.2 });
    ms.pushT(0, 0.0005, 0);
    const ring = (axis: 'x' | 'z') => {
      const pts: THREE.Vector3[] = [];
      for (let k = 0; k < 16; k++) {
        const a = (k / 16) * Math.PI * 2;
        const u = Math.cos(a), v = Math.sin(a);
        pts.push(axis === 'x' ? V(u * 0.089, 0.025 + v * 0.03, 0) : V(0, 0.025 + v * 0.03, u * 0.06));
      }
      tube(ms, 'rope', pts, 0.0016, 4, { closed: true });
    };
    ring('x'); ring('z');
    ms.pop();
    ms.pushT(0.045, 0.0525, -0.022, 0.2, -Math.PI / 2);
    flat(ms, 'lbl_bacon', 62, 48);
    ms.pop();
  },
  bannock(ms) {
    ensurePackMats();
    ms.pushT(0, 0.0012, 0, 0.3, -Math.PI / 2);
    flat(ms, 'wax_paper', 240, 240);
    ms.pop();
    scan(ms, 'bread', 0, 0.0014, 0, 0.5);
    ms.pushT(0.085, 0.0024, 0.075, 0.6, -Math.PI / 2);
    flat(ms, 'lbl_bread', 50, 34);
    ms.pop();
  },
  nuts(ms) {
    ensurePackMats();
    pouch(ms, 'nuts', 80, 130, 40, { seed: 11, puff: 10, pinch: 0.2, crumple: 1.1 });
  },
  bannock_mix(ms) {
    ensurePackMats();
    bag(ms, 'bannock_mix', 130, 200, 85, { seed: 13, puff: 6, pinch: 0.12, crumple: 1.4 });
  },
  charcoal_sack(ms, r) {
    ensurePackMats();
    bag(ms, 'charcoal', 280, 320, 130, { seed: 15, puff: 14, pinch: 0.06, crumple: 3 });
    ms.pushT(0, 0.322, 0, 0, 0, Math.PI / 2);
    lathePiece(ms, 'pk', [[0.01, -142], [20, -142], [23, -130], [23, 130], [20, 142], [0.01, 142]], 'kraft', 12);
    ms.pop();
    for (let i = 0; i < 7; i++) boxAt(ms, 'soot', r.range(-0.1, 0.1), 0.335 + r.range(0, 0.02), r.range(-0.03, 0.03), r.range(0.03, 0.05), r.range(0.02, 0.035), r.range(0.03, 0.05), r.range(0, 3), {}, r.range(-0.4, 0.4));
  },
  coal_sack(ms, r) {
    ensurePackMats();
    const prof: [number, number][] = [[0.01, 0], [120, 0], [155, 30], [170, 120], [165, 240], [130, 300], [50, 335], [35, 345], [50, 370], [75, 385], [60, 390], [0.01, 385]];
    lathePiece(ms, 'pk', prof, 'hessian', 18);
    wrap(ms, 'coal_print', 171.5, 95, 225, { a0: -0.72, a1: 0.72, seg: 12 });
    tube(ms, 'rope', Array.from({ length: 10 }, (_, k) => V(Math.sin(k / 10 * 6.283) * 0.04, 0.343, Math.cos(k / 10 * 6.283) * 0.04)), 0.005, 4, { closed: true });
    tube(ms, 'rope', [V(0.03, 0.343, 0.03), V(0.06, 0.3, 0.07), V(0.07, 0.26, 0.09)], 0.005, 4);
    for (let i = 0; i < 5; i++) boxAt(ms, 'soot', r.range(-0.03, 0.03), 0.39 + r.range(0, 0.01), r.range(-0.03, 0.03), 0.025, 0.02, 0.025, r.range(0, 3));
  },
  cartridges(ms) {
    ensurePackMats();
    boxDie(ms, 'cartridges', 105, 32, 60, { bevel: 0.6 });
  },
  // ------------------------------------------------------------------ groceries
  oil(ms, r) { PACKAGED.oil_open(ms, r); PACKAGED.oil_cap(ms, r); },
  oil_open(ms) {
    ensurePackMats();
    turn(ms, 'pk_oil', [[0.01, 0.6], [30, 0], [36, 4], [37.3, 14], [37.3, 30], [37.3, 130], [37.2, 168], [31, 198], [16, 222], [13.5, 228], [13.5, 236], [11, 236.5]], 32);
    wrap(ms, 'oil', 37.55, 30, 130);
    lathePiece(ms, 'pk', [[14.8, 224], [15.4, 225.5], [14.8, 227]], 'cap_white', 18);
  },
  oil_cap(ms) {
    ensurePackMats();
    lathePiece(ms, 'pk', [[14.2, 229], [14.8, 232], [14.8, 252], [12.5, 256], [0.01, 257]], 'cap_red', 20);
  },
  butter(ms) { ensurePackMats(); boxDie(ms, 'butter', 125, 60, 65, { bevel: 1.5 }); },
  lard(ms) { ensurePackMats(); boxDie(ms, 'lard', 120, 65, 60, { bevel: 1.5 }); },
  flour(ms) { ensurePackMats(); bag(ms, 'flour', 160, 240, 85, { seed: 17, puff: 9, pinch: 0.09, crumple: 1.6 }); },
  sugar(ms) { ensurePackMats(); bag(ms, 'sugar', 120, 180, 70, { seed: 19, puff: 8, pinch: 0.1, crumple: 1.3 }); },
  salt(ms) {
    ensurePackMats();
    lathePiece(ms, 'pk', [[0.01, 0], [44, 0], [45.3, 1.5], [45.3, 4]], 'cap_blue', 32);
    wrap(ms, 'salt', 45.2, 4, 134);
    lathePiece(ms, 'pk', [[45.3, 133], [45.8, 134], [45.8, 137.5], [45, 138.6]], 'cap_blue', 32);
    disc(ms, 'salt_lid', 138.5, 45);
    ms.pushT(0.022, 0.1393, 0, 0.3);
    boxSw(ms, 'tin_plain', 30, 1.2, 14);
    ms.pop();
  },
  pepper(ms) {
    ensurePackMats();
    lathePiece(ms, 'pk', [[0.01, 0], [24, 0], [25.4, 1.4], [25.2, 3]], 'tin_plain', 22);
    wrap(ms, 'pepper', 25.15, 3, 75, { seg: 32 });
    lathePiece(ms, 'pk', [[25.2, 75], [26.2, 76], [26.2, 84], [25.6, 86]], 'tin_plain', 22);
    disc(ms, 'pepper_lid', 86, 25.6, { dome: 0.5 });
  },
  baking_powder(ms) {
    ensurePackMats();
    lathePiece(ms, 'pk', [[0.01, 1.4], [35, 1.4], [38, 0], [39.2, 2.4], [38.6, 7]], 'tin_plain', 28);
    wrap(ms, 'baking_powder', 38.65, 7, 90);
    lathePiece(ms, 'pk', [[38.6, 90], [39.8, 91.4], [39.8, 96], [38.8, 97]], 'tin_plain', 28);
    disc(ms, 'bp_lid', 97, 38.8, { dome: 0.5 });
  },
  oats(ms) {
    ensurePackMats();
    lathePiece(ms, 'pk', [[0.01, 0], [61, 0], [62.3, 1.4], [62.3, 4]], 'cap_red', 40);
    wrap(ms, 'oats', 62.2, 4, 170, { seg: 52 });
    lathePiece(ms, 'pk', [[63.4, 161], [63.8, 162], [63.8, 179.4], [63, 180.2]], 'cap_red', 40);
    disc(ms, 'oats_lid', 180.1, 63, { dome: 0.8 });
  },
  rice(ms) { ensurePackMats(); pouch(ms, 'rice', 110, 170, 50, { seed: 21, puff: 9, pinch: 0.07, crumple: 0.8 }); },
  peas(ms) { ensurePackMats(); pouch(ms, 'peas', 110, 170, 50, { seed: 23, puff: 9, pinch: 0.07, crumple: 0.8 }); },
  macaroni(ms) { ensurePackMats(); boxDie(ms, 'macaroni', 110, 165, 45); },
  milk(ms) { ensurePackMats(); gableCarton(ms, 'milk', 70, 190, 40, 32); },
  tomatoes(ms) { ensurePackMats(); can(ms, 'tomatoes', 50.5, 115, 8, 108); },
  tomatoes_open(ms) {
    ensurePackMats();
    const r = 50.5, h = 115;
    lathePiece(ms, 'pk', [[0.01, 1.8], [r - 4.5, 1.8], [r - 2, 0], [r + 0.4, 1.6], [r + 0.5, 4], [r, 8]], 'tin_plain');
    wrap(ms, 'tomatoes', r + 0.15, 8, 108);
    lathePiece(ms, 'pk', [[r, 108], [r + 0.5, h - 3.5], [r + 0.5, h - 0.6], [r - 1.2, h], [r - 2.4, h - 2]], 'tin_plain');
    disc(ms, 'tomato_flesh', h - 6, r - 2.4);
  },
  bouillon(ms) { ensurePackMats(); boxDie(ms, 'bouillon', 90, 60, 40); },
  ground_beef(ms) {
    // a pound of lean ground beef heaped on a foam tray under film, the butcher's scale label
    ensurePackMats();
    boxSw(ms, 'foam', 180, 20, 130);
    pillow(ms, 'mince', 150, 14, 100, { y0: 20, seed: 25, puff: 6, topPuff: 13, crumple: 2.4 });
    pillow(ms, 'film', 180, 30, 132, { y0: 18, mat: 'pk_film', seed: 26, puff: 1.5, topPuff: 3, crumple: 0.4 });
    ms.pushT(0.035, 0.0515, 0.02, 0.2, -Math.PI / 2);
    flat(ms, 'lbl_beef', 62, 48);
    ms.pop();
  },
  stew_beef(ms) {
    // a butcher's tray of beef (photogrammetry scan) under film
    ensurePackMats();
    boxSw(ms, 'foam', 180, 20, 130);
    scan(ms, 'meat', 0, 0.02, 0, 0.15, 0, 0, 0.75);
    pillow(ms, 'film', 180, 66, 132, { y0: 18, mat: 'pk_film', seed: 28, puff: 1.5, topPuff: 3, crumple: 0.4 });
  },
  sausage(ms) {
    // four pork sausages (photogrammetry scan) on a tray under film
    ensurePackMats();
    boxSw(ms, 'foam', 170, 16, 110);
    [-0.063, -0.021, 0.021, 0.063].forEach((x, i) => scan(ms, 'sausage', x, 0.016, (i % 2) * 0.004, Math.PI / 2 + (i - 1.5) * 0.04, 0, 0, 0.75));
    pillow(ms, 'film', 172, 30, 112, { y0: 14, mat: 'pk_film', seed: 27, puff: 1.5, topPuff: 2.5, crumple: 0.4 });
    ms.pushT(0.04, 0.0478, 0.02, -0.15, -Math.PI / 2);
    flat(ms, 'lbl_sausage', 62, 48);
    ms.pop();
  },
  cheese(ms) {
    ensurePackMats();
    boxSw(ms, 'cheese_body', 120, 45, 70, { ends: 'wax_red' });
    sleeve(ms, 'cheese_band', 60, 45.6, 70.6, ['front', 'top', 'back', 'bottom'], { y0: -0.3 });
  },
  tea(ms) { ensurePackMats(); boxDie(ms, 'tea', 120, 65, 60); },
  labrador_tea(ms) { ensurePackMats(); pouch(ms, 'labrador_tea', 100, 150, 60, { seed: 29, puff: 12, pinch: 0.26, crumple: 1.2 }); },
  potatoes(ms, r) {
    ensurePackMats();
    bag(ms, 'potatoes', 160, 220, 100, { seed: 31, puff: 14, pinch: 0.06, crumple: 3.2 });
    // two potatoes (photogrammetry scan) on top of the rolled-down bag
    scan(ms, 'potato', -0.035, 0.205, 0.005, 0.3 + r.range(0, 1), Math.PI / 2 - 0.2, 0, 0.95);
    scan(ms, 'potato', 0.03, 0.21, -0.01, -0.5 + r.range(0, 1), Math.PI / 2 + 0.15, 0.2, 0.9);
  },
  // ------------------------------------------------------------------ shelf stock (decor, not items)
  pop_can(ms) {
    // a 355 mL aluminium can of spruce beer: domed base, printed body, necked top, ring pull
    ensurePackMats();
    lathePiece(ms, 'pk', [[0.01, 4.5], [22, 1.2], [26, 0], [30, 1.2], [33.2, 8], [33.2, 10]], 'can_alu', 32);
    wrap(ms, 'pop_spruce', 33.2, 10, 102, { seg: 40 });
    lathePiece(ms, 'pk', [[33.2, 102], [32.6, 108], [28, 116], [27, 119], [27.6, 121], [26.4, 122], [25.2, 120.6], [0.01, 120.6]], 'can_alu', 32);
    ms.pushT(0.006, 0.1208, 0, 0, -Math.PI / 2);
    flat(ms, 'can_alu', 22, 12, { region: [10, 20, 40, 36] });
    ms.pop();
  },
  sleeping_bag(ms) {
    // a rolled sleeping bag: quilted baffles round the roll, slumped under its own weight, two leather straps, the
    // hood's drawstring and toggle hanging out of the spiral end
    ensureFabricMats();
    const L = 0.46, R = 0.118, nx = 46, na = 20;
    const pos: number[] = [], uv: number[] = [], idx: number[] = [];
    const ring = (t: number) => {
      // baffle ridges every 6.5 cm with sewn valleys; the ends round off
      const x = -L / 2 + t * L;
      const bp = Math.abs(Math.cos(Math.PI * ((x + 0.011) / 0.074)));
      const baffle = 0.075 * Math.pow(bp, 0.45) - 0.045 + 0.006 * Math.sin(x * 37);
      const end = Math.min(1, Math.min(t, 1 - t) * 14);
      return { x, k: (1 + baffle) * (0.8 + 0.2 * Math.sqrt(end)) };
    };
    for (let i = 0; i <= nx; i++) {
      const { x, k } = ring(i / nx);
      for (let j = 0; j <= na; j++) {
        const a = (j / na) * Math.PI * 2;
        let y = Math.sin(a) * R * k, z = Math.cos(a) * R * k;
        // sag: the bottom flattens on the shelf, the top slumps toward the viewer a little
        if (y < 0) y *= 0.7;
        else y *= 0.9;
        z += Math.max(0, y) * 0.16;
        y += R * 0.7 + Math.sin(x * 9 + a * 2) * 0.003;
        pos.push(x, y, z);
        uv.push(x * 1.5, (j / na) * 0.74 * 1.5);
      }
    }
    for (let i = 0; i < nx; i++) for (let j = 0; j < na; j++) {
      const a0 = i * (na + 1) + j, b0 = a0 + 1, c0 = a0 + na + 2, d0 = a0 + na + 1;
      idx.push(a0, d0, c0, a0, c0, b0);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(idx);
    g.computeVertexNormals();
    ms.geom('pbr_wool_red', g);
    g.dispose();
    // the two ends: the rolled layers (shell and lining) as a spiral of rings
    for (const s of [-1, 1]) {
      ms.pushT(s * L / 2 * 0.985, R * 0.72, 0, 0, 0, s > 0 ? -Math.PI / 2 : Math.PI / 2);
      ms.push(new THREE.Matrix4().makeScale(1, 1, 0.82));
      for (let k = 0; k < 6; k++) {
        const r0 = R * 0.8 * (1 - k / 6), r1 = R * 0.8 * (1 - (k + 1) / 6);
        lathe(ms, k % 2 ? 'pbr_wool' : 'pbr_wool_red', [[r0, -0.004 * (k % 2) - 0.002 * k], [r1, -0.004 * ((k + 1) % 2) - 0.002 * k]], 16);
      }
      ms.pop(); ms.pop();
    }
    // straps with buckles, cinched into a stitch valley
    for (const sx of [-0.122, 0.1]) {
      const pts: THREE.Vector3[] = [];
      const rr = R * 0.93;
      for (let k = 0; k < 20; k++) {
        const a = (k / 20) * Math.PI * 2;
        let y = Math.sin(a) * rr;
        if (y < 0) y *= 0.7; else y *= 0.9;
        pts.push(V(sx, R * 0.7 + y, Math.cos(a) * rr + Math.max(0, y) * 0.16));
      }
      tube(ms, 'pbr_leather', pts, 0.0095, 6, { closed: true });
      ms.pushT(sx, R * 0.7 + rr * 0.9 * 0.6, rr * 0.8 + rr * 0.9 * 0.6 * 0.16 + 0.004, 0, -0.7);
      boxAt(ms, 'galv', 0, 0, 0, 0.03, 0.005, 0.026);
      ms.pop();
    }
    // the hood drawstring: a cord loop out of the spiral end, a spring toggle, two aglets
    const ex = L / 2 + 0.004, cy = R * 0.72 + 0.02;
    tube(ms, 'rope', [V(ex - 0.01, cy, 0.01), V(ex + 0.02, cy - 0.01, 0.03), V(ex + 0.035, cy - 0.05, 0.05), V(ex + 0.03, cy - 0.08, 0.055)], 0.0022, 5);
    tube(ms, 'rope', [V(ex - 0.01, cy - 0.005, 0.0), V(ex + 0.025, cy - 0.02, 0.012), V(ex + 0.04, cy - 0.06, 0.03), V(ex + 0.045, cy - 0.095, 0.03)], 0.0022, 5);
    ms.pushT(ex + 0.032, cy - 0.065, 0.045, 0.4);
    lathe(ms, 'soot', [[0.0001, -0.009], [0.0065, -0.008], [0.007, 0.008], [0.0001, 0.009]], 8);
    ms.pop();
    for (const [x, y, z] of [[ex + 0.03, cy - 0.085, 0.055], [ex + 0.045, cy - 0.1, 0.03]] as [number, number, number][]) {
      ms.pushT(x, y, z);
      lathe(ms, 'galv', [[0.0001, -0.006], [0.0028, -0.005], [0.0028, 0.005], [0.0001, 0.006]], 6);
      ms.pop();
    }
  },
  soup_pea(ms) { ensurePackMats(); can(ms, 'soup_pea', 33, 100, 6, 94); },
  soup_veg(ms) { ensurePackMats(); can(ms, 'soup_veg', 33, 100, 6, 94); },
  evap(ms) { ensurePackMats(); can(ms, 'evap', 37, 78, 5, 73); },
  sardines(ms) { ensurePackMats(); boxDie(ms, 'sardines', 105, 25, 75, { bevel: 0.5 }); },
  shells(ms) { ensurePackMats(); boxDie(ms, 'shells', 100, 65, 55); },
  jam(ms) {
    ensurePackMats();
    // a 250 mL mason-style jar of blueberry jam: glass over the dark jam, a paper label, gingham over the lid
    turn(ms, 'pk_jam', [[0.01, 3], [33, 3], [34.4, 8], [34.4, 70], [31, 76], [29, 78]], 24);
    turn(ms, 'pk_glass_clear', [[0.01, 0], [34, 0], [36, 3], [36.2, 70], [33, 77], [30.4, 80], [30.4, 86]], 28);
    wrap(ms, 'jam_label', 36.35, 22, 62, { a0: -1.2, a1: 1.2 });
    lathePiece(ms, 'pk', [[31.6, 82], [31.8, 89], [30.5, 90], [0.01, 90.2]], 'tin_gold', 24);
    lathePiece(ms, 'pk', [[0.01, 92.5], [26, 92], [33, 89.5], [36, 84], [37, 78], [35.5, 76.5]], 'gingham', 24);
    tube(ms, 'rope', Array.from({ length: 14 }, (_, k) => V(Math.sin(k / 14 * 6.283) * 0.0323, 0.0835, Math.cos(k / 14 * 6.283) * 0.0323)), 0.0011, 3, { closed: true });
  },
  dope(ms) {
    ensurePackMats();
    // a flat plastic bottle of fly dope with a yellow flip cap
    ms.pushT(0, 0, 0);
    ms.push(new THREE.Matrix4().makeScale(1, 1, 0.56));
    lathePiece(ms, 'pk', [[0.01, 0], [22, 0], [25, 4], [25, 88], [20, 98], [11, 104], [10, 108]], 'cap_white', 24);
    ms.pop(); ms.pop();
    ms.pushT(0, 0.052, 0.0141, 0, -0.03);
    flat(ms, 'dope', 42, 67);
    ms.pop();
    lathePiece(ms, 'pk', [[11, 106], [11.4, 116], [9.5, 119], [0.01, 119.5]], 'cap_yellow', 18);
  },
  seeds_radish(ms) { ensurePackMats(); pouch(ms, 'seeds_radish', 76, 114, 4, { seed: 33, puff: 1.2, pinch: 0.05, crumple: 0.4 }); },
  seeds_pea(ms) { ensurePackMats(); pouch(ms, 'seeds_pea', 76, 114, 4, { seed: 35, puff: 1.2, pinch: 0.05, crumple: 0.4 }); },
  seeds_tomato(ms) { ensurePackMats(); pouch(ms, 'seeds_tomato', 76, 114, 4, { seed: 37, puff: 1.2, pinch: 0.05, crumple: 0.4 }); },
  worms(ms) {
    ensurePackMats();
    lathePiece(ms, 'pk', [[0.01, 0], [38, 0], [39, 2], [47, 52], [47.5, 54]], 'foam', 28);
    lathePiece(ms, 'pk', [[48.6, 51], [49, 56], [47.6, 57.4]], 'cap_green', 28);
    disc(ms, 'worms_lid', 57.3, 47.6);
  },
};

// ------------------------------------------------------------------ r9-pack: more of a northern general store
/** a glass pop bottle (355 mL, returnable): the pop showing through clear glass, a paper label, a crown cap */
function popBottle(ms: Mesher, label: string, pop: string): void {
  turn(ms, pop, [[0.01, 3], [27, 3], [28.4, 8], [28.4, 100], [24, 128], [14, 160], [12.4, 176]], 20);
  turn(ms, 'pk_glass_clear', [[0.01, 0], [27, 0], [30, 3], [30, 104], [25, 130], [15, 162], [13.2, 182], [14.2, 185], [14.2, 188]], 22);
  wrap(ms, label, 30.25, 30, 76, { a0: -1.57, a1: 1.57, seg: 14 });
  lathePiece(ms, 'pk', [[14.6, 186], [15.2, 188], [15, 191], [0.01, 191.3]], 'cap_red', 14);
}
Object.assign(PACKAGED, {
  stew(ms: Mesher) { ensurePackMats(); can(ms, 'stew', 37.8, 110, 8, 104); },
  soup_tomato(ms: Mesher) { ensurePackMats(); can(ms, 'soup_tomato', 33, 100, 6, 94); },
  coffee_dark(ms: Mesher) {
    ensurePackMats();
    lathePiece(ms, 'pk', [[0.01, 1.6], [47, 1.6], [50, 0], [51.2, 1.8], [51.2, 4.4], [50.6, 6]], 'tin_plain');
    wrap(ms, 'coffee_dark', 50.65, 6, 122);
    lathePiece(ms, 'pk', [[50.6, 122], [51.4, 123.4], [51.4, 124.6]], 'tin_plain');
    lathePiece(ms, 'pk', [[52.7, 123.6], [52.9, 130.2], [52, 131.4], [51.3, 131.6]], 'tin_gold');
    disc(ms, 'coffee_lid', 131.5, 51.4, { dome: 0.6 });
  },
  corned_beef(ms: Mesher) { ensurePackMats(); boxDie(ms, 'corned_beef', 95, 50, 60, { bevel: 1.2 }); },
  crackers(ms: Mesher) { ensurePackMats(); boxDie(ms, 'crackers', 150, 200, 60, { bevel: 0.8 }); },
  spaghetti(ms: Mesher) { ensurePackMats(); boxDie(ms, 'spaghetti', 75, 250, 32, { bevel: 0.6 }); },
  candles(ms: Mesher) { ensurePackMats(); boxDie(ms, 'candles', 70, 170, 42, { bevel: 0.6 }); },
  coils(ms: Mesher) { ensurePackMats(); boxDie(ms, 'coils', 130, 130, 28, { bevel: 0.6 }); },
  soap_box(ms: Mesher) { ensurePackMats(); boxDie(ms, 'soap_box', 62, 92, 30, { bevel: 0.6 }); },
  bandages(ms: Mesher) { ensurePackMats(); boxDie(ms, 'bandages', 80, 105, 32, { bevel: 0.6 }); },
  lamp_oil(ms: Mesher) {
    // a litre of kerosene in a printed tin: rolled seams, a screw spout with a red cap at the back corner
    ensurePackMats();
    bandBox(ms, 'lamp_oil', 95, 185, 58, 'tin_plain', { y0: 2 });
    bandBox(ms, 'tin_plain', 96.4, 2.2, 59.4, 'tin_plain', { y0: 0 });
    bandBox(ms, 'tin_plain', 96.4, 2.2, 59.4, 'tin_plain', { y0: 186.5 });
    ms.pushT(0.026, 0.1885, -0.012);
    lathePiece(ms, 'pk', [[0.01, 0], [12, 0], [12, 1.5], [9, 2.5], [9, 8]], 'tin_plain', 12);
    lathePiece(ms, 'pk', [[10.5, 6], [10.6, 16], [9.6, 17], [0.01, 17.2]], 'cap_red', 12);
    ms.pop();
  },
  bar_oil(ms: Mesher) {
    // a litre of bar and chain oil: a yellow plastic jug, the cap and the moulded grip at the back
    ensurePackMats();
    bandBox(ms, 'bar_oil', 105, 200, 62, 'cap_yellow');
    ms.pushT(0.028, 0.2, 0);
    lathePiece(ms, 'pk', [[0.01, 0], [16, 0], [16, 3], [13, 6], [13, 10]], 'cap_yellow', 12);
    lathePiece(ms, 'pk', [[14.4, 8], [14.6, 24], [13.4, 25.5], [0.01, 25.7]], 'cap_black', 12);
    ms.pop();
  },
  pop_ginger(ms: Mesher) { ensurePackMats(); popBottle(ms, 'pop_ginger', 'pk_oil'); },
  pop_grape(ms: Mesher) { ensurePackMats(); popBottle(ms, 'pop_grape', 'pk_jam'); },
  milk_choc(ms: Mesher) { ensurePackMats(); gableCarton(ms, 'milk_choc', 70, 190, 40, 32); },
} as Record<string, Builder>);

Object.assign(PACKAGED, SNACK_BUILDERS); // r12-snacks

/** r9-pack: the shelf-only products added in round 9 */
export const R9_DECOR = ['stew', 'soup_tomato', 'coffee_dark', 'corned_beef', 'crackers', 'spaghetti', 'candles', 'coils', 'soap_box', 'bandages', 'lamp_oil', 'bar_oil', 'pop_ginger', 'pop_grape', 'milk_choc'];

/** product ids that are shelf stock only (no inventory item) */
export const PACKAGED_DECOR = [...R9_DECOR, 'pop_can', 'stew_beef', 'soup_pea', 'soup_veg', 'evap', 'sardines', 'shells', 'jam', 'dope', 'seeds_radish', 'seeds_pea', 'seeds_tomato', 'worms'];
