// Inside Pruneau's, dressed around the shelf rows (those belong to the cooking worker): the post wicket on the
// counter and the pigeonholes behind it (round Ray's cubbyhole, the drawer cabinet the story uses), merchandise
// hanging from the joists, a lure end-cap on the gondola, the minnow tank (live minnows, bubbles), the humming
// drink cooler, the penny-candy case, scratch tickets and the lotto light box, the coffee corner by the stove,
// cardboard displays, cartons, mitts drying by the stovepipe, cobwebs, dust in the lamplight, the worn path to the
// counter, light pools under the lamps, and Odile's cat asleep on the counter.
import * as THREE from 'three';
import { Mesher, Rand, V, box, boxAt, board, lathe, defineMat, hasMat, anchor, extrude, placeTex } from '../kit'; // r9-props: extrude, placeTex
import { canvasTex } from '../../gfx/tex'; // r9-props
import { writeSplit } from '../products'; // r9-props
import { glassMat } from '../fixtures';
import { SIGNS, LABELS } from '../signs';
import { G } from '../../gfx/globals';
import { loadTex } from '../../gfx/tex';
import { PUV, PSUB, card, cardAt, floorDecal } from './print';
import { colorMat, blob, tb } from './inst';
import { printBox, type DressStore } from './dress_ext';
import { PRINT_RECTS } from './print_rects';
import { sleepingCat } from './cat';
import { coolerHum } from './hum';
import { cornerWeb, webMaterial } from '../../world/fauna/webs';
import * as LP from './lowprops';
import { model } from './models'; // r10-shop: modelled CC0 props at full resolution
import { ensureFabricMats } from '../packaging/storepbr'; // r10-shop (round 2): pbr_leather for the snowshoe lacing
import { posterAt, posterCard } from '../posters'; // r10-posters
import { ShelfStock } from '../packaging/shelf'; // r7-pack: real products in the cooler
import { productSize } from '../products'; // r7-pack
import { ensureCandyMats, jawbreaker, gumdrop, licorice, chocolateBar, CANDY_KEYS } from '../packaging/candy'; // r7-pack
import { fillType } from '../../ui/typeset'; // r13-fonts: pixel type (src/ui/typeset.ts)
import { FONT } from '../../ui/type'; // r13-fonts: the pixel font tokens

const sz = (k: string, ppm = 300): [number, number] => [PRINT_RECTS[k][2] / ppm, PRINT_RECTS[k][3] / ppm];
const lUV = (k: string) => LABELS.uv(k);

function ensureIntMats(): void {
  if (hasMat('water')) return;
  defineMat('water', new THREE.MeshStandardMaterial({ name: 'place_water', color: 0x4a6a5a, roughness: 0.5, metalness: 0, transparent: true, opacity: 0.38, depthWrite: false }));
  defineMat('cool_lit', new THREE.MeshStandardMaterial({ name: 'place_cool_lit', color: 0xdfe8ee, emissive: new THREE.Color(0.75, 0.85, 1.0), emissiveIntensity: 0.9, roughness: 0.6 }));
  defineMat('glowcool', new THREE.MeshBasicMaterial({
    name: 'place_glowcool', map: loadTex('places/store_grime.png', { repeat: false }), transparent: true, depthWrite: false,
    blending: THREE.AdditiveBlending, color: new THREE.Color(0.3, 0.42, 0.55), polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3, toneMapped: false, fog: false,
  }));
}

export function dressInterior(c: DressStore): void {
  ensureIntMats();
  const { cols, group, q } = c;
  const ms = c.dms; // small things: no shadow casting (the counter lamp's cube map would draw them six times)
  const { FLOOR: F, CEIL, IX, IZ } = c.dims;
  const r = new Rand(7070);
  const ch = F + 0.96;           // counter top
  const JY = CEIL - 0.01;        // the beadboard ceiling (r12-shop: the house has a finished ceiling, no exposed joists)
  const joists = [-4.74, -3.54, -2.34, -1.14, 0.06, 1.26, 2.46, 3.66, 4.86];
  void joists;
  const candy = [colorMat('cy_r', 0xd02830, 0.35), colorMat('cy_y', 0xf0c830, 0.35), colorMat('cy_g', 0x40b050, 0.35), colorMat('cy_p', 0xe060a0, 0.35),
    colorMat('cy_o', 0xf08020, 0.35), colorMat('cy_w', 0xf0ece0, 0.35), colorMat('cy_b', 0x3050c0, 0.35), colorMat('cy_k', 0x3a2418, 0.35)];
  const black = colorMat('black', 0x1c1c1e, 0.5);
  const white = colorMat('white', 0xe4e2da, 0.5);
  const styro = colorMat('styro', 0xf0eee6, 0.9);
  const brass = colorMat('brass', 0xa88a40, 0.35, 0.7);
  const orange = colorMat('blaze', 0xf26a10, 0.8);
  const amber = colorMat('flypaper', 0xc89a30, 0.5);

  // ================================================================== the post office
  // ---- the wicket on the counter's back end: posts, an arched head, brass bars, the sign, the hours
  {
    const x = 1.96, z0 = -2.34, z1 = -1.14, top = ch + 0.74;
    ms.pushT(0, 0, 0);
    for (const z of [z0, z1]) board(ms, 'board_dark', r, x, (ch + top) / 2, z, 0.07, top - ch, 0.07, 0, { grain: 'y' });
    board(ms, 'board_dark', r, x, top + 0.04, (z0 + z1) / 2, 0.09, 0.08, z1 - z0 + 0.12, 0, { grain: 'z' });
    board(ms, 'board_dark', r, x, ch + 0.12, (z0 + z1) / 2, 0.05, 0.03, z1 - z0, 0, { grain: 'z' });
    // the arched window and its bars
    const zm = (z0 + z1) / 2, hw = (z1 - z0) / 2 - 0.06, yb = ch + 0.18, yt = top - 0.12;
    for (let i = 0; i <= 14; i++) {
      const z = zm - hw + (i / 14) * 2 * hw;
      const arch = yt - 0.08 * (1 - Math.cos(Math.asin(Math.min(1, Math.abs(z - zm) / hw))));
      tb(ms, brass, [V(x, yb, z), V(x, arch, z)], 0.0045, 4, { smooth: false });
    }
    const arc: THREE.Vector3[] = [];
    for (let i = 0; i <= 12; i++) { const a = Math.PI * (i / 12); arc.push(V(x, yt - 0.08 + Math.sin(a) * 0.08, zm - Math.cos(a) * hw)); }
    tb(ms, brass, arc, 0.007, 5);
    tb(ms, brass, [V(x, yb, zm - hw), V(x, yb, zm + hw)], 0.007, 5);
    // header panel with the sign facing the customers (-X)
    boxAt(ms, 'boards_green', x, top + 0.22, zm, 0.04, 0.26, z1 - z0 + 0.06);
    posterAt(ms, 'sg_post', x - 0.0215, top + 0.22, zm, -Math.PI / 2, { w: 0.72, wave: 0, pins: 'none' }); // r10-posters: porcelain enamel
    // stamps under the bars, a stamp pad, a stamp on its rack, a letter scale
    floorDecal(ms, 'stamps', x - 0.12, ch + 0.002, zm + 0.12, 0.16, 0.12, 0.3, 'sp');
    boxAt(ms, black, x + 0.15, ch + 0.012, zm - 0.25, 0.1, 0.02, 0.07);
    ms.pushT(x + 0.16, ch, zm + 0.3);
    boxAt(ms, 'board_dark', 0, 0.01, 0, 0.16, 0.02, 0.12);
    for (let i = 0; i < 4; i++) { boxAt(ms, 'board_warm', -0.06 + i * 0.04, 0.06, 0, 0.012, 0.09, 0.012); boxAt(ms, black, -0.06 + i * 0.04, 0.02, 0, 0.025, 0.012, 0.02); }
    ms.pop();
    ms.pushT(x + 0.15, ch, zm - 0.02);
    lathe(ms, 'galv', [[0.0001, 0], [0.06, 0], [0.05, 0.02], [0.015, 0.03], [0.012, 0.12], [0.045, 0.13], [0.0001, 0.135]], 8);
    ms.pop();
    ms.pop();
    cols.box(x, (ch + top) / 2 + 0.1, zm, 0.05, (top - ch) / 2 + 0.15, (z1 - z0) / 2);
    c.anchors.post_wicket = anchor(group, 'post_wicket', x - 0.2, ch, zm, -Math.PI / 2);
  }
  // ---- the pigeonholes on the wall behind: a tall bank beside the drawer cabinet, a row above it
  {
    const xb = IX - 0.005, dep = 0.28, xf = xb - dep;
    const bank = (za: number, zb: number, ya: number, yb: number, nc: number, nr: number, seed: number) => {
      const rr = new Rand(seed);
      const cw = (zb - za) / nc, rh = (yb - ya) / nr;
      boxAt(ms, 'board_dark', xb - 0.005, (ya + yb) / 2, (za + zb) / 2, 0.01, yb - ya, zb - za);
      for (let i = 0; i <= nc; i++) boxAt(ms, 'board_warm', xb - dep / 2, (ya + yb) / 2, za + i * cw, dep, yb - ya, 0.012, 0, { grain: 'y', uv: [rr.range(0, 2), 0] });
      for (let j = 0; j <= nr; j++) boxAt(ms, 'board_warm', xb - dep / 2, ya + j * rh, (za + zb) / 2, dep, 0.012, zb - za, 0, { grain: 'z', uv: [rr.range(0, 2), 0] });
      board(ms, 'board_dark', rr, xf - 0.01, yb + 0.03, (za + zb) / 2, 0.04, 0.06, zb - za + 0.04, 0, { grain: 'z' });
      for (let i = 0; i < nc; i++) for (let j = 0; j < nr; j++) {
        const zc = za + (i + 0.5) * cw, yc = ya + j * rh + 0.006;
        const k = rr.next();
        if (k < 0.45) {
          // a bundle of letters leaning in the cell
          const n = 1 + rr.int(0, 2);
          for (let e = 0; e < n; e++) {
            const ek = rr.int(0, 5);
            ms.pushT(xf + 0.06 + e * 0.02, yc + Math.min(rh - 0.02, 0.07) / 2 + 0.002, zc + rr.range(-0.01, 0.01), -Math.PI / 2 + rr.range(-0.1, 0.1), 0, rr.range(-0.25, 0.25));
            card(ms, 'letters', Math.min(cw - 0.02, 0.105), Math.min(rh - 0.02, 0.065), 'sp_ds', PSUB('letters', ek / 6, (ek + 1) / 6));
            ms.pop();
          }
        } else if (k < 0.55) {
          ms.pushT(xf + 0.12, yc, zc, rr.range(-0.2, 0.2));
          printBox(ms, 'parcel', cw - 0.025, Math.min(rh - 0.03, 0.08), 0.16, 'board_grey');
          ms.pop();
        }
        if (rr.next() < 0.35) {
          const nk = rr.int(0, 7);
          void nk;
        }
      }
    };
    bank(-2.5, -1.48, F + 0.98, F + 2.38, 7, 9, 41);
    bank(-1.44, -0.3, F + 1.95, F + 2.42, 8, 3, 42);
    // the sorting ledge under the tall bank, mail sacks and parcels on the floor behind the counter
    board(ms, 'board_warm', r, IX - 0.22, F + 0.96, -1.99, 0.42, 0.035, 1.0, 0, { grain: 'z' });
    for (const [z, h] of [[-2.3, 0.0], [-1.75, 0.0]] as [number, number][]) {
      ms.pushT(IX - 0.22, F + 0.98 + h, z, r.range(-0.3, 0.3));
      printBox(ms, 'parcel', 0.3, 0.16, 0.22);
      ms.pop();
    }
    const sack = colorMat('sack', 0x9a8a68, 0.95);
    for (const [x, z, s] of [[3.25, -2.15, 1], [3.05, -1.75, 0.8]] as [number, number, number][]) {
      ms.pushT(x, F, z, r.range(0, 3));
      lathe(ms, sack, [[0.0001, 0], [0.2 * s, 0.01], [0.24 * s, 0.15], [0.22 * s, 0.38 * s], [0.12 * s, 0.5 * s], [0.06 * s, 0.56 * s], [0.0001, 0.56 * s]], 9);
      tb(ms, 'rope', [V(-0.06 * s, 0.53 * s, 0), V(0, 0.5 * s, 0.07 * s), V(0.06 * s, 0.53 * s, 0)], 0.008, 4);
      ms.pop();
      blob(ms, x, F, z, 0.6 * s, 0.6 * s);
    }
    // r10-posters: the store calendar, a real 1903 Detroit Publishing photochrom (Moraine Lake) over the month
    posterAt(ms, 'st_calendar', 3.25, F + 1.64, -IZ + 0.002, 0, { w: 0.32, curl: 0.3, corner: 'br', wave: 0.2, pins: 'none' }, 0.02);
    boxAt(ms, 'galv', 3.25 - 0.32 * 0.02, F + 1.64 + 0.235, -IZ + 0.008, 0.006, 0.006, 0.014);
    c.anchors.cubbyholes = anchor(group, 'cubbyholes', IX - 0.3, F + 1.6, -1.99, -Math.PI / 2);
  }

  // ================================================================== hanging from the joists
  {
    const hook = (x: number, z: number, y: number) => tb(ms, 'galv', [V(x, JY, z), V(x, y, z)], 0.0025, 3, { smooth: false });
    // galvanised pails nested on a hook (left aisle)
    for (const [x, z] of [[-2.35, -1.14], [0.95, -2.34]] as [number, number][]) {
      hook(x, z, 3.02);
      for (let k = 0; k < 3; k++) {
        ms.pushT(x, 2.62 + k * 0.035, z, k * 0.7);
        lathe(ms, 'galv', [[0.0001, 0], [0.12, 0], [0.155, 0.3], [0.15, 0.3], [0.115, 0.008], [0.0001, 0.008]], 8);
        ms.pop();
      }
      tb(ms, 'galv', [V(x - 0.15, 2.95, z), V(x, 3.03, z), V(x + 0.15, 2.95, z)], 0.003, 3);
    }
    // snowshoes, a pair hung flat by their tails
    for (const [x, z, a] of [[-2.55, 1.26, 0.1], [-2.15, 1.26, -0.08]] as [number, number, number][]) {
      hook(x, z, 3.25);
      ms.pushT(x, 2.75, z, a);
      const frame: THREE.Vector3[] = [];
      for (let i = 0; i <= 16; i++) { const t = (i / 16) * Math.PI * 2; frame.push(V(Math.sin(t) * 0.14 * (1 - 0.35 * Math.max(0, -Math.cos(t))), Math.cos(t) * 0.42 - (Math.cos(t) < 0 ? 0.08 : 0), 0)); }
      tb(ms, 'board_warm', frame, 0.012, 5, { closed: true });
      lacing(ms, frame, 0.002); // r10-shop (round 2): woven babiche, not a flat card
      for (const y of [-0.1, 0.15]) boxAt(ms, 'board_warm', 0, y, 0, 0.26, 0.02, 0.02);
      ms.pop();
    }
    // a toboggan hung flat under the joists over the gondola, its curl at the front
    {
      const x = -0.7, za = -0.6, zb = 1.05, y = 3.12;
      for (let k = 0; k < 4; k++) board(ms, 'board_warm', r, x - 0.18 + k * 0.12, y, (za + zb) / 2, 0.11, 0.015, zb - za, 0, { grain: 'z' });
      const curl: THREE.Vector3[] = [];
      for (let i = 0; i <= 8; i++) { const a = (i / 8) * Math.PI * 1.1; curl.push(V(0, y + 0.12 - Math.cos(a) * 0.12, zb + Math.sin(a) * 0.12)); }
      for (let k = 0; k < 4; k++) tb(ms, 'board_warm', curl.map((p) => p.clone().add(V(x - 0.18 + k * 0.12, 0, 0))), 0.008, 3, { smooth: false });
      for (const z of [za + 0.2, zb - 0.2]) { tb(ms, 'rope', [V(x - 0.25, y, z), V(x - 0.25, JY, z)], 0.006, 4); tb(ms, 'rope', [V(x + 0.25, y, z), V(x + 0.25, JY, z)], 0.006, 4); }
      tb(ms, 'rope', [V(x - 0.24, y + 0.02, za + 0.1), V(x, y + 0.04, za), V(x + 0.24, y + 0.02, za + 0.1)], 0.006, 4);
    }
    // canoe paddles across the right aisle, a coil of rope, a blaze-orange vest on a hanger
    for (const [z, y] of [[2.46, 3.28], [2.5, 3.2]] as [number, number][]) {
      ms.pushT(0.6, y, z, 0, 0, Math.PI / 2 + r.range(-0.03, 0.03));
      lathe(ms, 'board_warm', [[0.0001, -0.75], [0.016, -0.74], [0.016, 0.2], [0.07, 0.35], [0.075, 0.6], [0.04, 0.74], [0.0001, 0.75]], 6);
      ms.pop();
    }
    for (const x of [0.0, 1.25]) tb(ms, 'galv', [V(x, JY, 2.46), V(x, 3.18, 2.46), V(x, 3.18, 2.56)], 0.003, 3, { smooth: false });
    for (const [x, z] of [[-2.0, -2.34], [-2.5, -2.34]] as [number, number][]) {
      hook(x, z, 3.0);
      const coil: THREE.Vector3[] = [];
      for (let i = 0; i <= 60; i++) { const a = (i / 60) * Math.PI * 10; coil.push(V(x + Math.cos(a) * 0.13, 2.85 + Math.sin(a) * 0.13 - i * 0.0004, z + (i / 60) * 0.06)); }
      tb(ms, 'rope', coil, 0.011, 4);
    }
    {
      const x = 1.0, z = -1.14;
      hook(x, z, 3.05);
      tb(ms, 'galv', [V(x - 0.2, 2.95, z), V(x, 3.05, z), V(x + 0.2, 2.95, z), V(x - 0.2, 2.95, z)], 0.004, 3, { smooth: false });
      ms.pushT(x, 2.68, z, Math.PI / 2 + 0.2);
      for (const s of [1, -1]) {
        ms.pushT(0, 0, s * 0.004, s > 0 ? 0 : Math.PI);
        for (const side of [-1, 1]) {
          // one front panel: hem, side seam under the arm hole, shoulder strap, the V neck
          const P = (x: number, y: number) => V(side * x, y, 0);
          const pts = [P(0.015, -0.3), P(0.2, -0.3), P(0.2, 0.02), P(0.15, 0.1), P(0.13, 0.25), P(0.07, 0.25), P(0.015, -0.02)];
          for (let i = 1; i < pts.length - 1; i++) {
            const [a, b, cc] = side > 0 ? [pts[0], pts[i], pts[i + 1]] : [pts[0], pts[i + 1], pts[i]];
            const n = V(0, 0, 1);
            ms.tri(orange, a, b, cc, n, n, n, [0, 0], [1, 0], [1, 1]);
          }
          boxAt(ms, colorMat('reflect', 0xd8d8c8, 0.3, 0.4), side * 0.11, -0.12, 0.002, 0.17, 0.025, 0.002);
        }
        ms.pop();
      }
      ms.pop();
    }
    // mitts and work gloves pinned on a line strung over the front aisle
    {
      const z = 3.66, xa = -2.9, xb = -0.6;
      const line: THREE.Vector3[] = [];
      for (let i = 0; i <= 8; i++) { const t = i / 8; line.push(V(xa + (xb - xa) * t, 3.25 - Math.sin(Math.PI * t) * 0.12, z)); }
      tb(ms, 'rope', line, 0.003, 3);
      const wool = ['blanket', 'wool_grey', colorMat('mitt_g', 0x3e6a44, 0.95), colorMat('mitt_b', 0x2a3a6a, 0.95)];
      for (let i = 0; i < 7; i++) {
        const t = (i + 0.5) / 7, x = xa + (xb - xa) * t, y = 3.25 - Math.sin(Math.PI * t) * 0.12;
        ms.pushT(x, y - 0.12, z, r.range(-0.2, 0.2), 0, r.range(-0.12, 0.12));
        const m = wool[i % 4];
        boxAt(ms, m, 0, 0, 0, 0.1, 0.2, 0.035);
        boxAt(ms, m, 0.06, 0.02, 0, 0.035, 0.08, 0.03, 0, {}, 0, -0.4);
        boxAt(ms, 'galv', 0, 0.11, 0, 0.02, 0.025, 0.04);
        ms.pop();
      }
    }
    // lanterns on hooks over the counter end, rubber boots by their pull loops (props, instanced)
    // r10-shop: modelled lanterns (Poly Haven wooden_lantern_01: frame, glass, tin hood, bail) and willow baskets
    // hung by their handles, in place of the six-sided lathe lanterns and the box boots
    for (const [x, z] of [[1.0, 3.66], [1.35, 3.66], [-1.3, 4.86]]) { hook(x, z, 3.25); c.pending.push(model(group, 'wooden_lantern_01', x, 3.25 - 0.36, z, r.range(0, 6), { s: 0.68, cast: false })); }
    [[-2.45, 0.06], [-2.15, 0.06], [-1.85, 0.06]].forEach(([x, z], i) => { hook(x, z, 3.05); c.pending.push(model(group, 'wooden_bucket_01', x, 3.05 - 0.55 * 0.78 + 0.02, z, i * 1.9 + 0.3, { s: 0.78, cast: false })); });
    // willow baskets stacked on the caps of the grocery units
    for (const [id, z, ry] of [['wicker_basket_02', -3.15, 0.2], ['wicker_basket_01', -2.1, 1.4], ['wicker_basket_01', 0.55, -0.3]] as [string, number, number][]) {
      c.pending.push(model(group, id, -IX + 0.22, F + 2.12 + 0.32 + 0.13, z, ry, { cast: false }));
    }
    // fly paper spirals: one over the counter, one by the stove, a few flies stuck
    for (const [x, z] of [[2.2, 0.9], [-1.6, -3.0]] as [number, number][]) {
      tb(ms, 'galv', [V(x, CEIL, z), V(x, 3.05, z)], 0.002, 3);
      ms.pushT(x, 2.8, z, 0, 0, 0);
      for (let k = 0; k < 10; k++) {
        ms.pushT(0, 0.22 - k * 0.05, 0, k * 0.45);
        boxAt(ms, amber, 0, 0, 0, 0.045, 0.05, 0.002);
        if (k % 3 === 1) boxAt(ms, black, 0.01, 0.01, 0.002, 0.006, 0.004, 0.003);
        ms.pop();
      }
      ms.pop();
    }
  }

  // ================================================================== the lure end-cap on the gondola
  {
    const x0 = -1.13, x1 = -0.27, z = 1.935, ya = F + 0.25, yb = F + 1.62;
    boxAt(ms, 'board_dark', (x0 + x1) / 2, (ya + yb) / 2, z, x1 - x0, yb - ya, 0.03);
    ms.quad('pegholes', V(x0 + 0.02, ya + 0.02, z + 0.016), V(x1 - 0.02, ya + 0.02, z + 0.016), V(x1 - 0.02, yb - 0.02, z + 0.016), V(x0 + 0.02, yb - 0.02, z + 0.016),
      [0, 0], [(x1 - x0) / 0.05, 0], [(x1 - x0) / 0.05, (yb - ya) / 0.05], [0, (yb - ya) / 0.05]);
    const nc = 6, nr = q === 0 ? 4 : 7;
    for (let i = 0; i < nc; i++) for (let j = 0; j < nr; j++) {
      const lx = x0 + 0.08 + i * ((x1 - x0 - 0.16) / (nc - 1)), ly = yb - 0.1 - j * ((yb - ya - 0.22) / (nr - 1));
      tb(ms, 'galv', [V(lx, ly + 0.035, z + 0.017), V(lx, ly + 0.035, z + 0.08)], 0.0018, 3, { smooth: false });
      const k = r.int(0, 7);
      const m = r.next() < 0.15 ? 0 : 1 + (r.next() < 0.5 ? 1 : 0); // some hooks sold out, some two deep
      for (let e = 0; e < m; e++) {
        ms.pushT(lx, ly, z + 0.03 + e * 0.012, 0, -0.05, r.range(-0.06, 0.06));
        card(ms, 'lure_cards', 0.046, 0.072, 'sp', PSUB('lure_cards', (k * 24) / 192, (k * 24 + 22) / 192));
        ms.pop();
      }
    }
    ms.pushT((x0 + x1) / 2, yb + 0.12, z + 0.02);
    posterCard(ms, 'sg_bait_wide', { w: 0.72, wave: 0, pins: 'none' }); // r10-posters: painted board, OFL type on real planks
    ms.pop();
    boxAt(ms, 'board_dark', (x0 + x1) / 2, yb + 0.12, z + 0.005, 0.76, 0.22, 0.02);
  }

  // ================================================================== the minnow tank under the left window
  const tank = { x: -3.56, z0: 1.42, z1: 2.74, y0: F + 0.56, y1: F + 0.98, d: 0.42 };
  {
    const T = tank, zc = (T.z0 + T.z1) / 2, L = T.z1 - T.z0;
    // stand
    for (const sx of [-1, 1]) for (const z of [T.z0 + 0.04, T.z1 - 0.04]) board(ms, 'board_dark', r, T.x + sx * (T.d / 2 - 0.03), (F + T.y0) / 2, z, 0.05, T.y0 - F, 0.05, 0, { grain: 'y' });
    board(ms, 'board_warm', r, T.x, T.y0 - 0.02, zc, T.d + 0.04, 0.04, L + 0.06, 0, { grain: 'z' });
    board(ms, 'board_warm', r, T.x, F + 0.16, zc, T.d - 0.04, 0.025, L - 0.06, 0, { grain: 'z' });
    // glass, angle-iron edges, the water and gravel
    const gm = glassMat('tank');
    const P = (x: number, y: number, z: number) => V(x, y, z);
    const xa = T.x - T.d / 2, xb = T.x + T.d / 2;
    ms.quad(gm, P(xb, T.y0, T.z1), P(xb, T.y0, T.z0), P(xb, T.y1, T.z0), P(xb, T.y1, T.z1), [0, 0], [L, 0], [L, 0.42], [0, 0.42]);
    ms.quad(gm, P(xa, T.y0, T.z0), P(xb, T.y0, T.z0), P(xb, T.y1, T.z0), P(xa, T.y1, T.z0), [0, 0], [0.42, 0], [0.42, 0.42], [0, 0.42]);
    ms.quad(gm, P(xb, T.y0, T.z1), P(xa, T.y0, T.z1), P(xa, T.y1, T.z1), P(xb, T.y1, T.z1), [0, 0], [0.42, 0], [0.42, 0.42], [0, 0.42]);
    for (const [x, z] of [[xa, T.z0], [xb, T.z0], [xa, T.z1], [xb, T.z1]] as [number, number][]) boxAt(ms, 'galv', x, (T.y0 + T.y1) / 2, z, 0.02, T.y1 - T.y0, 0.02);
    for (const y of [T.y0 + 0.01, T.y1]) { boxAt(ms, 'galv', xb, y, zc, 0.02, 0.02, L); boxAt(ms, 'galv', xa, y, zc, 0.02, 0.02, L); }
    boxAt(ms, colorMat('gravel', 0x6a6458, 1), T.x, T.y0 + 0.025, zc, T.d - 0.02, 0.05, L - 0.02);
    ms.pushT(T.x, T.y0 + 0.05, zc);
    box(ms, 'water', T.d - 0.025, T.y1 - T.y0 - 0.1, L - 0.025, { faces: { ny: null } });
    ms.pop();
    // the aerator line and stone, a plywood lid half on, the dip net on the side, cups and a worm cooler
    tb(ms, black, [V(T.x + 0.1, T.y1 + 0.15, T.z1 - 0.12), V(T.x + 0.12, T.y1 + 0.02, T.z1 - 0.15), V(T.x + 0.12, T.y0 + 0.07, T.z1 - 0.18)], 0.004, 4);
    boxAt(ms, colorMat('airstone', 0xc8c0b0, 1), T.x + 0.12, T.y0 + 0.065, T.z1 - 0.18, 0.04, 0.025, 0.04);
    boxAt(ms, black, T.x + 0.12, T.y1 + 0.2, T.z1 - 0.08, 0.12, 0.08, 0.09);
    board(ms, 'board_grey', r, T.x - 0.02, T.y1 + 0.012, T.z0 + L * 0.3, T.d + 0.02, 0.012, L * 0.6, 0.03, { grain: 'z' });
    tb(ms, 'galv', [V(xb + 0.02, T.y1 - 0.02, T.z0 + 0.2), V(xb + 0.06, T.y1 + 0.5, T.z0 + 0.18)], 0.008, 4);
    const hoop: THREE.Vector3[] = [];
    for (let i = 0; i <= 10; i++) { const a = (i / 10) * Math.PI * 2; hoop.push(V(xb + 0.04 + Math.cos(a) * 0.07, T.y1 - 0.12 + Math.sin(a) * 0.09, T.z0 + 0.2)); }
    tb(ms, 'galv', hoop, 0.004, 3, { closed: true });
    for (let k = 0; k < 4; k++) {
      ms.pushT(T.x + 0.05, F + 0.18 + k * 0.012, T.z0 + 0.25);
      lathe(ms, styro, [[0.0001, 0], [0.04, 0], [0.05, 0.09], [0.0001, 0.09]], 8);
      ms.pop();
    }
    ms.pushT(T.x + 0.02, F, T.z1 + 0.32, 0.2);
    boxAt(ms, styro, 0, 0.16, 0, 0.42, 0.32, 0.3);
    boxAt(ms, styro, 0.02, 0.335, 0.01, 0.44, 0.04, 0.32, 0.12);
    ms.pop();
    blob(ms, T.x + 0.02, F, T.z1 + 0.32, 0.7, 0.55);
    floorDecal(ms, 'g_puddle', T.x + 0.35, F + 0.004, zc - 0.2, 0.7, 0.5, 0.4, 'puddle');
    floorDecal(ms, 'g_stain', T.x + 0.4, F + 0.004, zc + 0.3, 0.6, 0.6, 1.4);
    blob(ms, T.x, F, zc, T.d + 0.4, L + 0.3);
    cols.box(T.x, (F + T.y1) / 2, zc, T.d / 2 + 0.02, (T.y1 - F) / 2, L / 2 + 0.02);
    c.anchors.minnow_tank = anchor(group, 'minnow_tank', T.x + T.d / 2 + 0.3, T.y1, zc, Math.PI / 2);
  }
  // live minnows and bubbles (instanced, animated only when you're near)
  {
    const T = tank;
    const fishGeo = new THREE.OctahedronGeometry(1, 0);
    fishGeo.scale(0.008, 0.007, 0.024);
    const nF = q === 0 ? 10 : 26;
    const fish = new THREE.InstancedMesh(fishGeo, new THREE.MeshStandardMaterial({ color: 0x9aa4a0, roughness: 0.7, metalness: 0.05 }), nF);
    fish.castShadow = false;
    const bubGeo = new THREE.IcosahedronGeometry(0.004, 0);
    const nB = 14;
    const bubs = new THREE.InstancedMesh(bubGeo, new THREE.MeshBasicMaterial({ color: 0xdfeff0, transparent: true, opacity: 0.7 }), nB);
    bubs.castShadow = false;
    group.add(fish, bubs);
    fish.userData.nearOnly = bubs.userData.nearOnly = true;
    const ph = Array.from({ length: nF }, (_, i) => [((i * 7919) % 1000) / 1000 * 6.28, 0.6 + ((i * 104729) % 100) / 200, ((i * 31) % 10) / 10]);
    const d = new THREE.Object3D();
    const zc = (T.z0 + T.z1) / 2, hz = (T.z1 - T.z0) / 2 - 0.08, hx = T.d / 2 - 0.06, ym = (T.y0 + T.y1) / 2 - 0.02;
    const center = new THREE.Vector3();
    let t = 0;
    const place = () => {
      for (let i = 0; i < nF; i++) {
        const [p0, sp, lane] = ph[i];
        const a = t * sp * 0.7 + p0;
        // a school milling about: an ellipse per fish, a shared drift
        const x = T.x + Math.cos(a) * hx * (0.4 + 0.6 * lane), z = zc + Math.sin(a) * hz * (0.5 + 0.5 * lane) + Math.sin(t * 0.3) * 0.08;
        const y = ym + Math.sin(a * 2 + p0) * 0.06 - lane * 0.04;
        d.position.set(x, y, z);
        d.rotation.set(0, Math.atan2(-Math.sin(a) * hx, Math.cos(a) * hz) + Math.PI / 2 + Math.sin(t * 9 + p0) * 0.15, 0);
        d.updateMatrix();
        fish.setMatrixAt(i, d.matrix);
      }
      fish.instanceMatrix.needsUpdate = true;
      for (let i = 0; i < nB; i++) {
        const f = ((t * 0.35 + i / nB) % 1);
        d.position.set(T.x + 0.12 + Math.sin(i * 3.1 + t * 4) * 0.01, T.y0 + 0.08 + f * (T.y1 - T.y0 - 0.12), T.z1 - 0.18 + Math.cos(i * 1.7) * 0.012);
        d.rotation.set(0, 0, 0);
        d.scale.setScalar(0.6 + f);
        d.updateMatrix();
        bubs.setMatrixAt(i, d.matrix);
      }
      d.scale.setScalar(1);
      bubs.instanceMatrix.needsUpdate = true;
    };
    place();
    c.updaters.push((dt) => {
      group.localToWorld(center.set(T.x, T.y0, zc));
      if (G.uCamPos.value.distanceToSquared(center) > 14 * 14) return;
      t += dt;
      place();
    });
  }

  // ================================================================== the drink cooler on the back wall
  {
    const x0 = 0.52, x1 = 1.66, zb = -IZ + 0.02, d = 0.68, h = 2.02, zf = zb + d;
    const xc = (x0 + x1) / 2, w = x1 - x0;
    // r10-shop (round 2): the cabinet is modelled (tools/blender/store/hero.py: white enamel sides and top, a plain red
    // enamel header with aluminium strips, aluminium door frames with gaskets and bar handles, the louvred compressor
    // grille, levelling feet); the lit back, the shelves, the stock, the glass and the frost are built here
    c.pending.push(model(c.group, 'drinks_cooler', xc, F, zb + d / 2, 0));
    ms.quad('cool_lit', V(x1 - 0.06, F + 0.16, zb + 0.03), V(x0 + 0.06, F + 0.16, zb + 0.03), V(x0 + 0.06, F + h - 0.1, zb + 0.03), V(x1 - 0.06, F + h - 0.1, zb + 0.03), [0, 0], [1, 0], [1, 1], [0, 1]);
    boxAt(ms, 'cool_lit', xc, F + h - 0.14, zb + d / 2 - 0.05, w - 0.14, 0.02, 0.05);
    const shelves = [F + 0.2, F + 0.62, F + 1.04, F + 1.46];
    for (const y of shelves) boxAt(ms, 'galv', xc, y, zb + d / 2 - 0.02, w - 0.12, 0.012, d - 0.12);
    // stock (r7-pack: the real products, instanced): milk, butter and cheddar, Old Stump stubbies, spruce beer; a gap
    // or two where it sold
    const coolStock = new ShelfStock(), coolFrame = new THREE.Object3D();
    const rowsOf = [['milk'], ['butter', 'eggs', 'cheese'], ['beer'], ['pop_can']]; // r9-props: eggs in the cooler
    shelves.forEach((y, si) => {
      const ids = rowsOf[si];
      let x = x0 + 0.1, n = 0;
      while (x < x1 - 0.1) {
        const id = ids[n % ids.length];
        const [pw, , pd] = productSize(id);
        if (x + pw > x1 - 0.08) break;
        if (r.next() > 0.1) for (let row = 0; row < 3; row++) {
          const z = zf - 0.06 - pd / 2 - row * (pd + 0.02);
          if (z - pd / 2 < zb + 0.06) break;
          coolStock.extra(coolFrame, id, x + pw / 2, y + 0.006, z, r.range(-0.08, 0.08));
        }
        x += pw + 0.012; n++;
      }
    });
    group.add(coolStock.build(group));
    // two glass doors with steel frames and long handles, frost along the bottoms
    const gmat = glassMat('cooler');
    for (let k = 0; k < 2; k++) {
      const a = x0 + 0.06 + k * (w - 0.12) / 2, b = a + (w - 0.12) / 2;
      ms.quad(gmat, V(a + 0.04, F + 0.2, zf), V(b - 0.04, F + 0.2, zf), V(b - 0.04, F + h - 0.14, zf), V(a + 0.04, F + h - 0.14, zf), [0, 0], [b - a, 0], [b - a, h], [0, h]);
      ms.pushT((a + b) / 2, F + 0.32, zf + 0.025);
      card(ms, 'g_frost', b - a - 0.06, 0.25, 'grime');
      ms.pop();
    }
    // (the header is the model's: plain enamel, no lettering, no price card on the glass)
    void x0;
    cols.box(xc, F + h / 2, zb + d / 2, w / 2, h / 2, d / 2);
    floorDecal(ms, 'g_pool', xc, F + 0.005, zf + 0.6, 1.6, 1.3, 0, 'glowcool');
    floorDecal(ms, 'g_puddle', xc - 0.2, F + 0.004, zf + 0.12, 0.5, 0.25, 0.2, 'puddle');
    blob(ms, xc, F, zb + d / 2, w + 0.3, d + 0.3);
    c.anchors.cooler = anchor(group, 'cooler', xc, F + 1.0, zf + 0.5, 0);
    // and its hum, played while you're near
    const humAt = new THREE.Vector3();
    const hum = coolerHum(humAt);
    c.updaters.push((dt) => { group.localToWorld(humAt.set(xc, F + 0.3, zf)); hum(dt); });
  }

  // ================================================================== the penny-candy case, front right
  {
    const x = IX - 0.27, z0 = 3.2, z1 = 4.5, zc = (z0 + z1) / 2, L = z1 - z0, dep = 0.5, h = 0.72;
    board(ms, 'boards_green', r, x, F + h / 2, zc, dep, h, L, 0, { grain: 'y' });
    for (let z = z0 + 0.15; z < z1; z += 0.3) boxAt(ms, 'board_dark', x - dep / 2 - 0.01, F + h / 2, z, 0.02, h - 0.12, 0.05);
    board(ms, 'board_dark', r, x, F + h + 0.015, zc, dep + 0.04, 0.03, L + 0.04, 0, { grain: 'z' });
    // three stepped trays behind a sloped glass front (facing -X)
    const trays = 3;
    for (let k = 0; k < trays; k++) {
      const tx = x - dep / 2 + 0.09 + k * 0.14, ty = F + h + 0.05 + k * 0.075;
      boxAt(ms, 'board_warm', tx, ty - 0.02, zc, 0.13, 0.02, L - 0.06);
      for (let s = 0; s < 6; s++) {
        const za = z0 + 0.04 + s * ((L - 0.08) / 6), zb2 = za + (L - 0.08) / 6 - 0.01;
        boxAt(ms, 'galv', tx, ty, zb2 + 0.005, 0.13, 0.03, 0.006);
        // r7-pack: real penny candy (glazed jawbreakers, sugared gumdrops, twisted licorice) instead of flat blocks
        ensureCandyMats();
        const ck = CANDY_KEYS[(s + k * 2) % CANDY_KEYS.length];
        const kind = (s + k) % 3;
        for (let i = 0; i < (q === 0 ? 6 : 16); i++) {
          const px = tx + r.range(-0.05, 0.05), pz = r.range(za + 0.012, zb2 - 0.012), py = ty - 0.01 + r.range(0, 0.012);
          if (kind === 0) jawbreaker(ms, ck, px, py, pz, r.range(0.007, 0.009));
          else if (kind === 1) gumdrop(ms, i % 3 ? ck : CANDY_KEYS[(i + s) % 7], px, py, pz, r.range(0.9, 1.2), r.range(0, 6));
          else licorice(ms, i % 2 ? 'k' : 'r', px, py, pz, r.range(0.07, 0.09), r.range(-0.4, 0.4) + Math.PI / 2);
        }
      }
    }
    const gm = glassMat('case');
    const ga = V(x - dep / 2 + 0.02, F + h + 0.03, z0), gb = V(x - dep / 2 + 0.02, F + h + 0.03, z1), gc = V(x + 0.1, F + h + 0.34, z1), gd = V(x + 0.1, F + h + 0.34, z0);
    ms.quad(gm, ga, gb, gc, gd, [0, 0], [L, 0], [L, 0.4], [0, 0.4]);
    ms.quad(gm, gb, ga, gd, gc, [0, 0], [L, 0], [L, 0.4], [0, 0.4]);
    for (const z of [z0, z1]) ms.quad('board_dark', V(x - dep / 2 + 0.02, F + h + 0.03, z), V(x + dep / 2, F + h + 0.03, z), V(x + dep / 2, F + h + 0.34, z), V(x + 0.1, F + h + 0.34, z), [0, 0], [0.5, 0], [0.5, 0.3], [0, 0.3]);
    boxAt(ms, 'board_dark', x + 0.17, F + h + 0.35, zc, 0.18, 0.02, L);
    // jars of jawbreakers and licorice on top, the scoop, the card
    for (let j = 0; j < 3; j++) {
      const jz = z0 + 0.25 + j * 0.4, jx = x + 0.16;
      ms.pushT(jx, F + h + 0.36, jz);
      lathe(ms, gm, [[0.0001, 0], [0.07, 0], [0.075, 0.02], [0.075, 0.17], [0.05, 0.2], [0.05, 0.215], [0.0001, 0.215]], 8);
      lathe(ms, 'lab_metal', [[0.055, 0.21], [0.055, 0.235], [0.0001, 0.24]], 8, { uNorm: true, vNorm: true, uv: lUV('tin_gold') });
      for (let i = 0; i < (q === 0 ? 6 : 30); i++) {
        // r7-pack: gumballs in the jar
        const a = i * 2.4, rr = 0.05 * Math.sqrt((i % 7) / 7 + 0.05);
        jawbreaker(ms, CANDY_KEYS[(i + j * 3) % 7], Math.cos(a) * rr, 0.008 + Math.floor(i / 7) * 0.019, Math.sin(a) * rr, 0.0095);
      }
      ms.pop();
    }
    boxAt(ms, 'galv', x - 0.05, F + h + 0.37, z0 + 0.6, 0.06, 0.04, 0.12, 0.6);
    // the candy bar rack hung on the wall above: three stepped rows of wrappers
    for (let k = 0; k < 3; k++) {
      const yy = F + 1.45 + k * 0.1, xx = IX - 0.06 - k * 0.0;
      boxAt(ms, 'board_dark', xx, yy - 0.012, zc, 0.12, 0.012, L - 0.1);
      for (let i = 0; i < 12; i++) {
        const wk = (i + k * 5) % 6;
        // r7-pack: wrapped chocolate bars from the packaging atlas, propped up in the rack
        ms.pushT(xx - 0.045, yy + 0.022, z0 + 0.12 + i * ((L - 0.24) / 11), -Math.PI / 2, 1.25);
        chocolateBar(ms, wk % 4);
        ms.pop();
      }
    }
    // r10-posters: Champlain's 1612 map of New France (LoC, public domain), folded, taped at the corners
    posterAt(ms, 'st_map', IX - 0.002, F + 2.12, zc, -Math.PI / 2, { w: 0.64, wave: 0.45, pins: 'none' }, 0.01);
    floorDecal(ms, 'g_wear', x - dep / 2 - 0.35, F + 0.003, zc, 0.6, L + 0.4, 0);
    blob(ms, x, F, zc, dep + 0.3, L + 0.3);
    cols.box(x, F + 0.55, zc, dep / 2, 0.55, L / 2);
    c.anchors.candy_case = anchor(group, 'candy_case', x - dep / 2 - 0.4, F + h, zc, -Math.PI / 2);
  }

  // ================================================================== scratch tickets, the lotto box, the counter's clutter
  {
    const x = 1.86, z = 0.86;
    ms.pushT(x, ch, z);
    boxAt(ms, 'wrap', 0, 0.13, 0, 0.12, 0.26, 0.3);
    boxAt(ms, black, 0, 0.005, 0, 0.13, 0.01, 0.31);
    for (let k = 0; k < 3; k++) {
      const zz = -0.1 + k * 0.1;
      ms.pushT(-0.03, 0.2, zz, -Math.PI / 2);
      card(ms, 'scratch', 0.075, 0.11, 'sp', PSUB('scratch', (k * 22) / 66, (k * 22 + 20) / 66));
      ms.pop();
      // the strip folding out over the front lip, two tickets hanging
      ms.pushT(-0.065, 0.06, zz, -Math.PI / 2, 0.15);
      card(ms, 'scratch', 0.075, 0.11, 'sp_ds', PSUB('scratch', (k * 22) / 66, (k * 22 + 20) / 66));
      ms.pop();
    }
    ms.pop();
    // a spike of receipts, a jar of pens, a donation jar for the fire hall, a call bell
    ms.pushT(1.9, ch, -0.62);
    boxAt(ms, black, 0, 0.005, 0, 0.06, 0.01, 0.06);
    tb(ms, 'galv', [V(0, 0, 0), V(0, 0.16, 0)], 0.002, 3);
    for (let k = 0; k < 6; k++) { ms.pushT(0, 0.02 + k * 0.012, 0, k * 1.1, -Math.PI / 2 + 0.06); ms.quad('lab', V(-0.04, -0.06, 0), V(0.04, -0.06, 0), V(0.04, 0.06, 0), V(-0.04, 0.06, 0), [0, 0], [0.02, 0], [0.02, 0.02], [0, 0.02]); ms.pop(); }
    ms.pop();
    ms.pushT(1.84, ch, -0.18);
    lathe(ms, glassMat('case'), [[0.0001, 0], [0.04, 0], [0.04, 0.11], [0.0001, 0.11]], 8);
    for (let k = 0; k < 5; k++) tb(ms, candy[k], [V(0.0, 0.01, 0), V(Math.cos(k * 1.3) * 0.02, 0.17 + k * 0.006, Math.sin(k * 1.3) * 0.02)], 0.004, 3, { smooth: false });
    ms.pop();
    ms.pushT(2.25, ch, -0.95 + 0.5);
    lathe(ms, glassMat('case'), [[0.0001, 0], [0.06, 0], [0.065, 0.15], [0.045, 0.18], [0.0001, 0.18]], 8);
    for (let k = 0; k < 8; k++) boxAt(ms, k % 2 ? colorMat('coin', 0xb0a890, 0.4, 0.6) : colorMat('bill', 0x6a8a5a, 0.9), Math.cos(k) * 0.03, 0.01 + k * 0.006, Math.sin(k) * 0.03, 0.03, 0.004, k % 2 ? 0.03 : 0.05, k);
    ms.pop();
    ms.pushT(1.84, ch, 0.04);
    lathe(ms, 'galv', [[0.0001, 0], [0.04, 0], [0.04, 0.008], [0.035, 0.03], [0.02, 0.045], [0.0001, 0.05]], 8);
    tb(ms, 'galv', [V(0, 0.05, 0), V(0, 0.062, 0)], 0.004, 3);
    ms.pop();
    // the jerky display box at the counter's front edge
    ms.pushT(1.86, ch, -0.4, -Math.PI / 2 + 0.1);
    printBox(ms, 'ship_box', 0.2, 0.08, 0.14, '');
    cardAt(ms, 'jerky_box', 0, 0.15, -0.065, 0, 0.2, 0.125, 0);
    for (let k = 0; k < 6; k++) boxAt(ms, colorMat('jerky_s', 0x5a2a18, 0.8), -0.06 + k * 0.025, 0.09, 0, 0.012, 0.1, 0.02, 0, {}, 0.15, r.range(-0.2, 0.2));
    ms.pop();
  }
  // ---- the cat, asleep at the counter's front end
  {
    const cat = sleepingCat(3);
    cat.group.position.set(2.06, ch + 0.002, 1.52);
    cat.group.rotation.y = 2.3;
    group.add(cat.group);
    cat.group.userData.nearOnly = true;
    c.updaters.push((dt) => cat.tick(dt));
    blob(ms, 2.06, ch, 1.52, 0.42, 0.38);
    floorDecal(ms, 'g_dust', 2.06, ch + 0.002, 1.52, 0.5, 0.45, 0.3);
    c.anchors.cat = anchor(group, 'cat', 2.06, ch, 1.52, 0);
  }

  // ================================================================== the coffee corner by the stove
  {
    const x = -0.9, z = -IZ + 0.24, ty = F + 0.78;
    for (const sx of [-1, 1]) for (const sz2 of [-1, 1]) board(ms, 'board_warm', r, x + sx * 0.36, (F + ty) / 2, z + sz2 * 0.17, 0.04, ty - F, 0.04, 0, { grain: 'y' });
    board(ms, 'board_warm', r, x, ty, z, 0.82, 0.03, 0.44, 0, { grain: 'x' });
    board(ms, 'board_dark', r, x, F + 0.2, z, 0.74, 0.02, 0.38, 0, { grain: 'x' });
    // drip machine with its carafe, a stack of cups, sugar, the honour can, a mug tree
    ms.pushT(x - 0.2, ty + 0.015, z - 0.04);
    boxAt(ms, black, 0, 0.16, -0.05, 0.18, 0.32, 0.12);
    boxAt(ms, black, 0, 0.3, 0.04, 0.18, 0.06, 0.16);
    boxAt(ms, black, 0, 0.015, 0.05, 0.18, 0.03, 0.16);
    boxAt(ms, colorMat('led', 0xff3020, 0.5, 0, 2), 0.06, 0.06, 0.011, 0.012, 0.008, 0.004);
    ms.pushT(0, 0.03, 0.05);
    lathe(ms, glassMat('case'), [[0.0001, 0], [0.065, 0], [0.07, 0.06], [0.05, 0.13], [0.045, 0.15], [0.0001, 0.15]], 8);
    lathe(ms, colorMat('coffee', 0x2a160c, 0.15), [[0.0001, 0.005], [0.062, 0.005], [0.066, 0.05], [0.0001, 0.05]], 8);
    ms.pop();
    ms.pop();
    for (let k = 0; k < 2; k++) {
      ms.pushT(x + 0.02 + k * 0.1, ty + 0.015, z + 0.08);
      for (let i = 0; i < 6; i++) { ms.pushT(0, i * 0.02, 0); lathe(ms, styro, [[0.0001, 0], [0.03, 0], [0.042, 0.1], [0.0001, 0.1]], 8); ms.pop(); }
      ms.pop();
    }
    ms.pushT(x + 0.22, ty + 0.015, z - 0.08);
    lathe(ms, glassMat('case'), [[0.0001, 0], [0.04, 0], [0.04, 0.12], [0.0001, 0.12]], 8);
    lathe(ms, white, [[0.0001, 0], [0.037, 0], [0.037, 0.08], [0.0001, 0.08]], 8);
    lathe(ms, 'galv', [[0.042, 0.12], [0.03, 0.15], [0.008, 0.17], [0.0001, 0.17]], 8);
    ms.pop();
    ms.pushT(x + 0.3, ty + 0.015, z + 0.1);
    lathe(ms, 'lab_metal', [[0.0001, 0], [0.065, 0], [0.065, 0.16], [0.0001, 0.16]], 8, { uNorm: true, vNorm: true, uv: lUV('coffee') });
    boxAt(ms, black, 0, 0.162, 0, 0.06, 0.004, 0.012);
    ms.pop();
    ms.pushT(x + 0.08, ty + 0.015, z - 0.1);
    tb(ms, 'board_dark', [V(0, 0, 0), V(0, 0.3, 0)], 0.008, 4);
    for (let k = 0; k < 4; k++) {
      const a = k * Math.PI / 2;
      ms.pushT(Math.cos(a) * 0.07, 0.12 + (k % 2) * 0.08, Math.sin(a) * 0.07, -a);
      lathe(ms, candy[[0, 6, 2, 5][k]], [[0.0001, 0], [0.035, 0], [0.038, 0.09], [0.0001, 0.09]], 8);
      ms.pop();
    }
    ms.pop();
    floorDecal(ms, 'g_stain', x + 0.05, ty + 0.017, z + 0.02, 0.5, 0.35, 0.4);
    blob(ms, x, F, z, 1.0, 0.6);
    cols.box(x, (F + ty) / 2, z, 0.42, (ty - F) / 2, 0.22);
    c.anchors.coffee = anchor(group, 'coffee', x, ty, z + 0.6, Math.PI);
  }
  // ---- mitts and socks drying on a wire from the stovepipe to a joist
  {
    const a = V(-0.83, 2.55, -3.63), b = V(-2.9, 2.72, -3.54);
    const pts: THREE.Vector3[] = [];
    for (let i = 0; i <= 8; i++) { const t = i / 8; pts.push(a.clone().lerp(b, t).add(V(0, -Math.sin(Math.PI * t) * 0.1, 0))); }
    tb(ms, 'galv', pts, 0.0018, 3);
    tb(ms, 'galv', [b, V(b.x, JY, b.z)], 0.002, 3);
    const things = ['wool_grey', 'blanket', 'wool_grey', colorMat('sock_r', 0x8a2a24, 1)];
    for (let i = 0; i < 4; i++) {
      const t = 0.2 + i * 0.18, p = a.clone().lerp(b, t).add(V(0, -Math.sin(Math.PI * t) * 0.1, 0));
      ms.pushT(p.x, p.y, p.z, r.range(-0.3, 0.3));
      if (i % 2) { boxAt(ms, things[i], 0, -0.1, 0, 0.1, 0.2, 0.03); boxAt(ms, things[i], 0.06, -0.08, 0, 0.035, 0.08, 0.03, 0, {}, 0, -0.4); }
      else { tb(ms, things[i], [V(0, 0, 0), V(0, -0.2, 0), V(0.04, -0.27, 0), V(0.1, -0.28, 0)], 0.025, 5); }
      boxAt(ms, 'board_warm', 0, 0.005, 0, 0.012, 0.05, 0.02);
      ms.pop();
    }
  }

  // ================================================================== cardboard: the bug-spray dump bin, cartons
  {
    const x = -1.45, z = 3.42;
    ms.pushT(x, F, z, 0.2);
    printBox(ms, 'ship_box', 0.46, 0.55, 0.46, '');
    boxAt(ms, 'board_grey', 0, 0.42, 0, 0.42, 0.01, 0.42);
    for (let i = 0; i < (q === 0 ? 5 : 14); i++) {
      const px = r.range(-0.17, 0.17), pz = r.range(-0.17, 0.17);
      ms.pushT(px, 0.43, pz, 0, r.range(-0.25, 0.25), r.range(-0.25, 0.25));
      lathe(ms, colorMat('spray', 0x2a6a3a, 0.4, 0.4), [[0.0001, 0], [0.03, 0], [0.03, 0.16], [0.02, 0.18], [0.0001, 0.19]], 7);
      boxAt(ms, colorMat('cy_y', 0xf0c830, 0.35), 0, 0.2, 0, 0.03, 0.02, 0.03);
      ms.pop();
    }
    // header on a cardboard stalk
    boxAt(ms, 'board_grey', 0, 0.75, -0.2, 0.04, 0.4, 0.01);
    cardAt(ms, 'bug_spray', 0, 0.92, -0.19, 0, 0.36, 0.24, 0);
    ms.pop();
    blob(ms, x, F, z, 0.7, 0.7);
    cols.box(x, F + 0.3, z, 0.24, 0.3, 0.24, 0.2);
    // cartons by the propane tank, one open with packing paper
    const cz = -4.42;
    for (const [bx, by, ry, open] of [[-0.37, 0, 0.1, false], [-0.35, 0.34, -0.15, false], [0.15, 0, 0.5, true]] as [number, number, number, boolean][]) {
      ms.pushT(bx, F + by, cz, ry);
      printBox(ms, 'ship_box', 0.48, 0.34, 0.34, open ? '' : 'board_grey');
      if (open) {
        boxAt(ms, 'board_grey', 0, 0.2, 0, 0.44, 0.01, 0.3);
        for (let k = 0; k < 4; k++) { ms.pushT(r.range(-0.15, 0.15), 0.26, r.range(-0.1, 0.1), r.range(0, 3), r.range(-0.6, 0.6)); boxAt(ms, white, 0, 0, 0, 0.12, 0.06, 0.1); ms.pop(); }
        for (const s of [-1, 1]) { ms.pushT(s * 0.24, 0.34, 0, 0, 0, -s * 0.9); boxAt(ms, 'board_grey', s * 0.08, 0, 0, 0.16, 0.006, 0.33); ms.pop(); }
      }
      ms.pop();
    }
    blob(ms, -0.1, F, cz, 1.1, 0.6);
    cols.box(-0.1, F + 0.35, cz, 0.55, 0.35, 0.2);
  }

  // ================================================================== a boot tray and a broom by the door, the mat
  {
    boxAt(ms, colorMat('mat', 0x2a2622, 1), 0, F + 0.007, IZ - 0.42, 0.95, 0.014, 0.6);
    for (let i = 0; i < 4; i++) floorDecal(ms, 'g_mud', r.range(-0.3, 0.3), F + 0.016, IZ - 0.42 + r.range(-0.2, 0.2), 0.32, 0.32, r.range(0, 6));
    boxAt(ms, black, -1.0, F + 0.02, IZ - 0.25, 0.7, 0.03, 0.38);
    // r10-shop: two pairs of real rubber boots on the tray (Poly Haven rubber_boots), a push broom and a dustpan you
    // can knock over
    c.pending.push(model(group, 'rubber_boots', -1.0, F + 0.035, IZ - 0.25, 0.08, { s: 0.78, cast: false }));
    floorDecal(ms, 'g_mud', -1.0, F + 0.037, IZ - 0.25, 0.65, 0.34, 0);
    // broom leaning in the corner by the door
    c.pending.push(model(group, 'wooden_broom', 0.84, F, IZ - 0.17, 0.1, { rx: 0.075, loose: 0.9, label: 'push broom', cast: false }));
    c.pending.push(model(group, 'dustpan', 0.55, F, IZ - 0.28, 0.4, { loose: 0.3, label: 'dustpan', cast: false }));
  }

  // ================================================================== wear, dust, cobwebs, light pools
  {
    // the path from the door to the counter, round the stove, along the shelves
    const path: [number, number][] = [[0, 4.8], [0.25, 3.8], [0.6, 2.8], [0.9, 1.9], [1.2, 1.0], [1.25, 0.1], [1.15, -0.8]];
    for (let i = 0; i < path.length - 1; i++) {
      const [ax, az] = path[i], [bx, bz] = path[i + 1];
      floorDecal(ms, 'g_wear', (ax + bx) / 2, F + 0.002, (az + bz) / 2, 0.95, Math.hypot(bx - ax, bz - az) + 0.35, Math.atan2(bx - ax, bz - az));
    }
    for (const [x, z, w, d, ry] of [[-2.25, 0.1, 0.9, 4.2, 0], [-0.1, -2.2, 1.6, 1.2, 0.3], [-0.9, -2.3, 1.3, 0.6, 0]] as [number, number, number, number, number][]) floorDecal(ms, 'g_wear', x, F + 0.002, z, w, d, ry);
    for (let i = 0; i < 9; i++) floorDecal(ms, 'g_mud', r.range(-0.4, 0.9), F + 0.0035, r.range(2.6, 4.6), 0.28, 0.28, r.range(0, 6));
    // grime along the foot of the shelving and the counter
    for (const [x, z, w, d] of [[-3.42, -2.6, 0.25, 2.2], [-3.42, 0.1, 0.25, 2.2], [-0.7, 0.6, 1.0, 2.8], [1.68, -0.25, 0.22, 4.4]] as [number, number, number, number][]) floorDecal(ms, 'g_blob', x, F + 0.0025, z, w * 1.6, d * 1.05, 0);
    // dust on shelf tops and up high
    for (const [x, y, z, w, d] of [[-3.64, F + 2.12 + 0.37, -2.6, 0.5, 2.0], [-3.64, F + 2.12 + 0.37, 0.1, 0.5, 2.0], [-0.7, F + 1.2 + 0.32 + 0.11, 0.6, 0.9, 2.5]] as [number, number, number, number, number][]) floorDecal(ms, 'g_dust', x, y, z, w, d, 0);
    // cobwebs in the corners under the ceiling and against a joist: dusty sheet webs strung thread by thread
    // (line geometry, src/world/fauna/webs.ts), catching the pendants' light
    {
      const wm = webMaterial({ dust: 0.75, lamp: V(-0.8, CEIL - 0.6, 0.2) });
      const Y = CEIL - 0.01;
      const corners: [THREE.Vector3, THREE.Vector3, THREE.Vector3, THREE.Vector3, number][] = [
        [V(-IX + 0.01, Y, -IZ + 0.01), V(1, 0, 0), V(0, 0, 1), V(0, -1, 0), 0.55],
        [V(IX - 0.01, Y, -IZ + 0.01), V(-1, 0, 0), V(0, 0, 1), V(0, -1, 0), 0.5],
        [V(-IX + 0.01, Y, IZ - 0.01), V(1, 0, 0), V(0, 0, -1), V(0, -1, 0), 0.5],
        [V(IX - 0.01, Y, IZ - 0.01), V(-1, 0, 0), V(0, 0, -1), V(0, -1, 0), 0.42],
        [V(-1.14 + 0.06, Y, -3.6), V(1, 0, 0), V(0, -1, 0), V(0, 0, 1), 0.36],
      ];
      corners.forEach(([apex, e1, e2, e3, size], i) => group.add(cornerWeb({ apex, e1, e2, e3, size, seed: 5200 + i * 41, mats: wm }).object));
    }
    // warm light pools under the pendants (additive), and on the counter
    for (const [x, z, s] of [[2.05 - 0.4, -0.2, 2.2], [-0.8, 0.5, 2.6], [-0.8, -2.6, 2.4], [-1.4, 3.6, 2.4]] as [number, number, number][]) floorDecal(ms, 'g_pool', x, F + 0.006, z, s, s, 0, 'glowadd');
    floorDecal(ms, 'g_pool', 2.05, ch + 0.004, -0.2, 0.62, 1.6, 0, 'glowadd');
  }
  // floating dust in the lamplight (one Points draw; skipped on low)
  if (q > 0) {
    const n = q >= 2 ? 220 : 100;
    const pos = new Float32Array(n * 3), seed = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      pos[i * 3] = r.range(-IX + 0.2, IX - 0.2); pos[i * 3 + 1] = F + r.range(0.3, 2.9); pos[i * 3 + 2] = r.range(-IZ + 0.3, IZ - 0.3);
      seed[i] = r.range(0, 100);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('seed', new THREE.BufferAttribute(seed, 1));
    const uTime = { value: 0 };
    const m = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uTime },
      vertexShader: `attribute float seed; uniform float uTime; varying float vA;
        void main(){ vec3 p = position;
          p.x += sin(uTime*0.13 + seed)*0.22; p.y += sin(uTime*0.09 + seed*1.7)*0.16; p.z += cos(uTime*0.11 + seed*0.7)*0.22;
          vec4 mv = modelViewMatrix*vec4(p,1.);
          vA = 0.5 + 0.5*sin(uTime*0.8 + seed*3.0);
          gl_PointSize = clamp(3.0 / -mv.z, 1.0, 2.0); gl_Position = projectionMatrix*mv; }`,
      fragmentShader: 'varying float vA; void main(){ gl_FragColor = vec4(vec3(1.0,0.82,0.55)*vA*vA*0.14,1.0); }',
    });
    const pts = new THREE.Points(g, m);
    pts.name = 'store_dust';
    pts.frustumCulled = false;
    group.add(pts);
    pts.userData.nearOnly = true;
    const center = new THREE.Vector3();
    c.updaters.push((dt) => {
      group.localToWorld(center.set(0, F + 1.5, 0));
      pts.visible = G.uCamPos.value.distanceToSquared(center) < 30 * 30;
      if (pts.visible) uTime.value += dt;
    });
  }
  livedIn(c); // r9-props: walls, ceiling and floor of a lived-in store
}

void box;

// ================================================================== r9-props: a lived-in northern store
// Round 9 ("the shop looks kinda empty and weird"): what a store up north has round its merchandise. A moose rack over
// the door, a two-man crosscut saw and a pair of crossed felling axes over the display windows, crossed snowshoes and
// a faded lake map either side of the door, a trap board with chained leghold traps and rope coils hung on pegs on the
// left wall, a rail of rubber boots over the display case and pails and buckets on the joists behind the counter,
// feed sacks in the front corner, an open sack of potatoes, a barrel of axe handles, nested minnow buckets, a crate
// of firewood by the stove, a braided rug and a rag runner, and the paper on the counter. Modelled pieces on the
// store's photo materials, merged into the clutter mesh (no shadow casting: the counter lamp's cube map) with
// contact blobs under the floor pieces; three small new materials (bone, newsprint and map, potato skin).
function paperTex(): THREE.Texture { // r9-props: the newspaper (left half) and a faded lake map (right half)
  const cv = document.createElement('canvas');
  cv.width = 512; cv.height = 320;
  const g = cv.getContext('2d')!;
  const rnd = new Rand(919);
  g.fillStyle = '#b9b2a0'; g.fillRect(0, 0, 256, 320);
  g.fillStyle = '#2b2825'; g.textAlign = 'center';
  g.font = `bold 21px ${FONT.ui}`; fillType(g, 'The Northland Courier', 128, 30); // r13-fonts
  g.fillRect(10, 36, 236, 2); g.fillRect(10, 52, 236, 1);
  g.font = `9px ${FONT.ui}`; fillType(g, 'THURSDAY  ·  $1.25  ·  VOL. LXII  No. 31', 128, 47); // r13-fonts
  g.font = `bold 17px ${FONT.ui}`; fillType(g, 'ICE OUT ON THE BIG LAKE', 128, 74); // r13-fonts
  g.font = `bold 12px ${FONT.ui}`; fillType(g, 'Fire ban lifted for the long weekend', 128, 92); // r13-fonts
  const ph = g.createLinearGradient(0, 100, 0, 180); ph.addColorStop(0, '#a19d93'); ph.addColorStop(1, '#67635b');
  g.fillStyle = ph; g.fillRect(12, 100, 130, 80);
  g.fillStyle = '#3f3c37';
  g.beginPath(); g.moveTo(12, 152); for (let x = 12; x <= 142; x += 5) g.lineTo(x, 142 - rnd.range(0, 16)); g.lineTo(142, 152); g.fill();
  g.fillStyle = '#86837a'; g.fillRect(12, 152, 130, 28);
  g.fillStyle = '#4a4741';
  const col = (x0: number, y0: number, w: number, y1: number): void => { for (let y = y0; y < y1; y += 5) g.fillRect(x0, y, w - (rnd.next() < 0.12 ? rnd.range(10, w * 0.6) : 0), 3); };
  col(150, 100, 94, 248); col(12, 188, 64, 312); col(82, 188, 62, 312); col(150, 262, 94, 312);
  g.fillStyle = '#2b2825'; g.font = `bold 9px ${FONT.ui}`; g.textAlign = 'left'; fillType(g, 'Moose draw results', 150, 257); // r13-fonts
  const X = 256;
  g.fillStyle = '#b9a67c'; g.fillRect(X, 0, 256, 320);
  for (let i = 0; i < 40; i++) { g.fillStyle = `rgba(120,90,40,${rnd.range(0.03, 0.08)})`; g.beginPath(); g.arc(X + rnd.range(0, 256), rnd.range(0, 320), rnd.range(8, 40), 0, 7); g.fill(); }
  g.strokeStyle = 'rgba(140,100,60,0.42)'; g.lineWidth = 1;
  for (let k = 0; k < 7; k++) {
    const cx = X + rnd.range(30, 226), cy = rnd.range(30, 290);
    for (let j = 1; j < 5; j++) {
      g.beginPath();
      for (let a = 0; a <= 6.3; a += 0.3) { const rr = j * 9 * (1 + 0.25 * Math.sin(a * 3 + k)); const px = cx + Math.cos(a) * rr, py = cy + Math.sin(a) * rr * 0.8; if (a === 0) g.moveTo(px, py); else g.lineTo(px, py); }
      g.closePath(); g.stroke();
    }
  }
  g.fillStyle = 'rgba(96,132,146,0.6)'; g.strokeStyle = 'rgba(50,76,96,0.7)'; g.lineWidth = 1.5;
  g.beginPath();
  for (let i = 0; i <= 48; i++) {
    const a = (i / 48) * Math.PI * 2, rr = 1 + 0.2 * Math.sin(a * 3 + 1) + 0.12 * Math.sin(a * 7 + 2) + 0.07 * Math.sin(a * 13);
    const px = X + 128 + Math.cos(a) * 46 * rr + Math.sin(a * 2) * 14, py = 165 + Math.sin(a) * 118 * rr;
    if (i) g.lineTo(px, py); else g.moveTo(px, py);
  }
  g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = 'rgba(90,70,50,0.28)'; g.lineWidth = 1;
  for (let x = X + 32; x < 512; x += 48) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 320); g.stroke(); }
  for (let y = 24; y < 320; y += 48) { g.beginPath(); g.moveTo(X, y); g.lineTo(512, y); g.stroke(); }
  g.textAlign = 'center'; g.fillStyle = 'rgba(50,40,30,0.75)';
  g.font = `bold 13px ${FONT.ui}`; fillType(g, 'BIG PRUNEAU LAKE', X + 128, 18); // r13-fonts
  g.font = `italic 9px ${FONT.ui}`; fillType(g, 'depth soundings  ·  1971', X + 128, 312); // r13-fonts
  g.font = `7px ${FONT.ui}`; g.fillStyle = 'rgba(40,60,80,0.6)'; // r13-fonts
  for (let i = 0; i < 18; i++) fillType(g, String(rnd.int(4, 60)), X + 128 + rnd.range(-40, 40), 165 + rnd.range(-75, 75));
  g.fillStyle = 'rgba(80,60,30,0.12)'; g.fillRect(X + 127, 0, 2, 320); g.fillRect(X, 159, 256, 2);
  const eg = g.createRadialGradient(X + 128, 160, 90, X + 128, 160, 190);
  eg.addColorStop(0, 'rgba(0,0,0,0)'); eg.addColorStop(1, 'rgba(110,70,20,0.35)');
  g.fillStyle = eg; g.fillRect(X, 0, 256, 320);
  return canvasTex(cv, { repeat: false, srgb: true });
}

function ensureLivedMats(): void { // r9-props
  if (hasMat('r9_bone')) return;
  defineMat('r9_bone', new THREE.MeshStandardMaterial({ name: 'place_r9_bone', map: placeTex('wood_fresh'), color: 0xe8d6bc, roughness: 0.85 })); // antler: a grained pale tan
  defineMat('r9_paper', new THREE.MeshStandardMaterial({ name: 'place_r9_paper', map: paperTex(), roughness: 1 }));
  defineMat('r9_potato', new THREE.MeshStandardMaterial({ name: 'place_r9_potato', map: placeTex('canvas'), color: 0xa27a4c, roughness: 1 }));
}

/** r9-props: a filled sack lying flat, origin on the floor: flat underneath, pillowed thin to the seams, lumpy on top */
function sack(ms: Mesher, mat: string, rnd: Rand, w: number, h: number, d: number): void {
  const g = new THREE.BoxGeometry(w, h, d, 6, 2, 8);
  const p = g.attributes.position as THREE.BufferAttribute;
  const ph = rnd.range(0, 6);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const nx = (2 * x) / w, nz = (2 * z) / d, ny = (2 * y) / h;
    const fill = Math.sqrt(Math.max(0, (1 - nx ** 4) * (1 - nz ** 6)));
    const yy = ny <= 0 ? y : y * (0.18 + 0.82 * fill) * (1 + 0.07 * Math.sin(nx * 4 + ph) * Math.sin(nz * 3 + ph));
    p.setXYZ(i, x * (1 + 0.05 * (1 - ny * ny)), yy + h / 2, z * (1 + 0.03 * (1 - ny * ny)));
  }
  g.computeVertexNormals();
  ms.geom(mat, g);
  g.dispose();
}

const ringXZ = (y: number, rad: number, n = 16): THREE.Vector3[] => Array.from({ length: n }, (_, i) => V(Math.cos((i / n) * Math.PI * 2) * rad, y, Math.sin((i / n) * Math.PI * 2) * rad));

function livedIn(c: DressStore): void { // r9-props
  ensureLivedMats();
  const ms = c.dms;
  const { FLOOR: F, CEIL, IX, IZ } = c.dims;
  const JY = CEIL - 0.01, ch = F + 0.96; // r12-shop: finished ceiling
  const r = new Rand(9090);
  const peg = (y: number, len = 0.05): void => tb(ms, 'iron', [V(0, y, 0), V(0, y + 0.004, len)], 0.003, 4);

  // ---- walls. Front wall: the room is local -z, so these push with ry = PI (local +z out of the wall into the room)
  // the moose rack over the door: a board plaque, the skull plate, beams, brow tines and two palms
  ms.pushT(0, F + 2.78, IZ - 0.012, Math.PI); // r12-shop: above the door's transom
  {
    const sh = new THREE.Shape();
    sh.moveTo(-0.19, -0.13); sh.quadraticCurveTo(0, -0.22, 0.19, -0.13); sh.lineTo(0.22, 0.08); sh.quadraticCurveTo(0, 0.2, -0.22, 0.08); sh.closePath();
    extrude(ms, 'board_dark', sh, 0.028, { bevel: 0.008 });
    ms.pushT(0, -0.01, 0.034, 0, Math.PI / 2);
    lathe(ms, 'r9_bone', [[0.0001, 0], [0.075, 0], [0.07, 0.035], [0.045, 0.065], [0.0001, 0.075]], 10);
    ms.pop();
    const P: [number, number][] = [[0, -0.03], [0.12, -0.05], [0.26, -0.02], [0.37, 0.03], [0.33, 0.07], [0.41, 0.13], [0.33, 0.14], [0.38, 0.22],
      [0.29, 0.19], [0.3, 0.29], [0.23, 0.21], [0.2, 0.31], [0.16, 0.21], [0.11, 0.28], [0.08, 0.17], [0.03, 0.2], [0.03, 0.08]];
    for (const s of [-1, 1]) {
      tb(ms, 'r9_bone', [V(s * 0.04, 0.01, 0.07), V(s * 0.13, 0.04, 0.1), V(s * 0.22, 0.09, 0.11)], 0.026, 6, { rEnd: 0.019 });
      tb(ms, 'r9_bone', [V(s * 0.11, 0.035, 0.1), V(s * 0.14, 0.01, 0.17), V(s * 0.13, 0.03, 0.24)], 0.013, 5, { rEnd: 0.004 });
      const pal = new THREE.Shape();
      P.forEach(([u, v], i) => { if (i) pal.lineTo(s * u, v); else pal.moveTo(s * u, v); });
      pal.closePath();
      ms.pushT(s * 0.2, 0.08, 0.1, -s * 0.3, -0.35);
      extrude(ms, 'r9_bone', pal, 0.018, { bevel: 0.006 });
      ms.pop();
    }
  }
  ms.pop();
  // a two-man crosscut saw over the right display window: a bellied toothed blade, upright handles at the ends
  ms.pushT(2.45, F + 2.72, IZ - 0.012, Math.PI);
  {
    const L = 0.66, sh = new THREE.Shape();
    const top = (u: number): number => 0.035 - 0.012 * (1 - (u / L) ** 2);
    const bot = (u: number): number => -0.03 - 0.1 * (1 - (u / L) ** 2);
    sh.moveTo(-L, top(-L));
    for (let i = 1; i <= 8; i++) { const u = -L + (2 * L * i) / 8; sh.lineTo(u, top(u)); }
    const N = 56;
    for (let i = 0; i <= N; i++) {
      const u = L - (2 * L * i) / N;
      sh.lineTo(u, bot(u));
      if (i < N) { const um = u - L / N; sh.lineTo(um, bot(um) - 0.014); }
    }
    sh.closePath();
    ms.pushT(0, 0, 0.01);
    extrude(ms, 'iron', sh, 0.0025);
    ms.pop();
    for (const s of [-1, 1]) {
      const u = s * (L + 0.035);
      tb(ms, 'board_warm', [V(u, -0.13, 0.025), V(u + s * 0.01, 0, 0.025), V(u, 0.12, 0.025)], 0.018, 6);
      boxAt(ms, 'iron', s * (L + 0.012), top(L) - 0.012, 0.018, 0.05, 0.034, 0.012);
    }
    for (const u of [-0.35, 0.35]) { ms.pushT(u, top(u) + 0.006, 0); peg(0, 0.03); ms.pop(); }
  }
  ms.pop();
  // a pair of felling axes crossed over the left display window, resting on two pegs
  ms.pushT(-2.45, F + 2.72, IZ - 0.012, Math.PI);
  {
    const hd = new THREE.Shape();
    hd.moveTo(-0.032, 0.035); hd.lineTo(0.032, 0.035); hd.lineTo(0.026, -0.05); hd.lineTo(0.06, -0.14);
    hd.quadraticCurveTo(0, -0.166, -0.06, -0.14); hd.lineTo(-0.026, -0.05); hd.closePath();
    for (const s of [-1, 1]) {
      ms.pushT(0, 0, s > 0 ? 0.03 : 0.065, 0, 0, s * 0.3);
      tb(ms, 'board_warm', [V(-0.4 * s, 0, 0), V(-0.1 * s, 0.012, 0), V(0.2 * s, -0.008, 0), V(0.4 * s, 0.006, 0)], 0.016, 6, { rEnd: 0.013 });
      ms.pushT(0.37 * s, 0, -0.012);
      extrude(ms, 'iron', hd, 0.024, { bevel: 0.003 });
      ms.pop();
      ms.pop();
    }
    for (const x of [-0.22, 0.22]) tb(ms, 'board_dark', [V(x, -0.09, 0), V(x, -0.085, 0.1)], 0.01, 5);
  }
  ms.pop();
  // crossed snowshoes on the wall strip left of the door, over the boot tray
  ms.pushT(-1.0, F + 1.8, IZ - 0.012, Math.PI);
  for (const s of [-1, 1]) {
    ms.pushT(0, 0, s > 0 ? 0.022 : 0.05, 0, 0, s * 0.32);
    const fr: THREE.Vector3[] = [];
    for (let i = 0; i < 20; i++) {
      const t = (i / 20) * Math.PI * 2, ct = Math.cos(t);
      fr.push(V(Math.sin(t) * 0.15 * (1 - 0.6 * Math.max(0, -ct) ** 1.5), ct * 0.42 - (ct < 0 ? 0.1 * -ct : 0), 0));
    }
    tb(ms, 'board_warm', fr, 0.012, 5, { closed: true });
    lacing(ms, fr, -0.002); // r10-shop (round 2): woven babiche, not a flat card
    for (const y of [-0.12, 0.16]) boxAt(ms, 'board_warm', 0, y, 0, 0.26, 0.02, 0.02);
    tb(ms, 'leather', [V(-0.08, 0.03, 0.01), V(0, 0.07, 0.03), V(0.08, 0.03, 0.01)], 0.008, 4);
    ms.pop();
  }
  peg(0, 0.08);
  ms.pop();
  // a faded lake map tacked up right of the door, over the broom
  cardAt(ms, 'x', 1.0, F + 1.92, IZ - 0.006, Math.PI, 0.42, 0.525, 0.015, 'r9_paper', [0.5, 0, 1, 1]);
  for (const [dx, dy] of [[-0.19, -0.24], [0.19, -0.24], [-0.19, 0.24], [0.19, 0.24]]) boxAt(ms, 'iron', 1.0 + dx, F + 1.92 + dy, IZ - 0.01, 0.012, 0.012, 0.008, 0, { bevel: 0.003 });

  // ---- left wall (local +z into the room with ry = PI/2): a trap board in the front corner, rope coils between the shelves
  ms.pushT(-IX + 0.004, F + 1.72, 4.78, Math.PI / 2);
  {
    for (const y of [-0.12, 0.12]) boxAt(ms, 'board_grey', 0, y, 0.012, 0.74, 0.23, 0.024);
    const link = new THREE.TorusGeometry(0.009, 0.0024, 4, 8);
    const ring = (rad: number): THREE.Vector3[] => Array.from({ length: 14 }, (_, i) => V(Math.cos((i / 14) * Math.PI * 2) * rad, Math.sin((i / 14) * Math.PI * 2) * rad * 0.9, 0));
    for (const tx of [-0.22, 0, 0.22]) {
      ms.pushT(tx, 0.2, 0.024); peg(0, 0.04); ms.pop();
      for (let i = 0; i < 8; i++) {
        const m4 = new THREE.Matrix4().makeTranslation(tx, 0.19 - i * 0.017, 0.05)
          .multiply(new THREE.Matrix4().makeRotationY(i % 2 ? Math.PI / 2 : 0)).multiply(new THREE.Matrix4().makeScale(1, 1.5, 1));
        ms.geom('iron', link, m4);
      }
      ms.pushT(tx, 0, 0.045, 0, 0, r.range(-0.1, 0.1));
      tb(ms, 'iron', ring(0.062), 0.0045, 4, { closed: true });
      ms.pushT(0, 0, 0.007); tb(ms, 'iron', ring(0.058), 0.004, 4, { closed: true }); ms.pop();
      boxAt(ms, 'iron', 0, 0, -0.006, 0.15, 0.022, 0.004);
      ms.pushT(0, 0, -0.004, 0, Math.PI / 2); lathe(ms, 'iron', [[0.0001, 0], [0.026, 0], [0.026, 0.004], [0.0001, 0.005]], 8); ms.pop();
      tb(ms, 'iron', [V(-0.07, 0, 0), V(-0.045, -0.12, 0.004), V(0, -0.2, 0.006), V(0.045, -0.12, 0.004), V(0.07, 0, 0)], 0.006, 4);
      ms.pop();
    }
    link.dispose();
  }
  ms.pop();
  for (const [z, y, rad, seed] of [[-1.39, F + 1.9, 0.12, 1], [-1.1, F + 1.86, 0.135, 2], [-1.25, F + 1.15, 0.15, 3]] as [number, number, number, number][]) {
    ms.pushT(-IX + 0.004, y, z, Math.PI / 2);
    tb(ms, 'board_warm', [V(0, 0, 0), V(0, 0.015, 0.1)], 0.013, 6);
    const rr = new Rand(seed * 71);
    for (let l = 0; l < 6; l++) {
      const wk = rad * rr.range(0.85, 1.05), hk = rad * 2.6 * rr.range(0.9, 1.05), zk = 0.05 + l * 0.009, tw = rr.range(-0.04, 0.04);
      const pts: THREE.Vector3[] = [];
      for (let i = 0; i < 16; i++) {
        const a = (i / 16) * Math.PI * 2, d = (1 - Math.cos(a)) / 2;
        pts.push(V(Math.sin(a) * wk * (0.75 + 0.25 * d) + tw * d * 2, 0.01 - d * hk, zk + 0.012 * Math.sin(a)));
      }
      tb(ms, 'rope', pts, 0.0095, 5, { closed: true });
    }
    for (let k = 0; k < 3; k++) {
      const w = [];
      for (let i = 0; i < 10; i++) { const a = (i / 10) * Math.PI * 2; w.push(V(Math.cos(a) * 0.045, -0.06 - k * 0.016, 0.072 + Math.sin(a) * 0.04)); }
      tb(ms, 'rope', w, 0.008, 4, { closed: true });
    }
    tb(ms, 'rope', [V(0.02, -0.1, 0.1), V(0.05, -0.25, 0.11), V(0.03, -0.42, 0.1)], 0.0095, 5);
    ms.pop();
  }

  // ---- ceiling: a rail of rubber boots over the display case, pails and buckets behind the counter
  {
    const z = 2.46, yr = 3.1;
    tb(ms, 'board_warm', [V(1.15, yr, z), V(2.45, yr, z)], 0.017, 6);
    for (const x of [1.25, 2.35]) tb(ms, 'rope', [V(x, yr, z), V(x, JY, z)], 0.006, 4);
    // r10-shop: the reserve's canoe-trip life jackets on the rail (Poly Haven life_jacket), modelled, in place of
    // the box boots
    // r10-shop (round 2): 0.7 scale, hung flat to the room (barely any twist) a hand under the rail
    [1.45, 2.15].forEach((x, k) => {
      const LJ = 0.7, ry = r.range(-0.05, 0.05) + (k ? Math.PI : 0), by = yr - 0.994 * LJ - 0.05;
      c.pending.push(model(c.group, 'life_jacket', x, by, z, ry, { s: LJ, cast: false }));
      tb(ms, 'rope', [V(x, by + 0.994 * LJ - 0.03, z), V(x, yr + 0.022, z)], 0.004, 3);
    });
  }
  const pail = (mat: string, x: number, z: number, rb: number, h: number, wood: boolean): void => {
    const y = JY - 0.06 - (h + 0.2);
    tb(ms, 'iron', [V(x, JY, z), V(x, y + h + 0.2, z)], 0.003, 3);
    ms.pushT(x, y, z, r.range(0, 6), r.range(-0.06, 0.06));
    const rt = rb * 1.18;
    if (wood) {
      lathe(ms, 'board_warm', [[0.0001, 0.012], [rb, 0.012], [rb, 0], [rb + 0.006, 0], [rt + 0.008, h], [rt - 0.008, h], [rb - 0.008, 0.03], [0.0001, 0.03]], 12);
      for (const t of [0.15, 0.82]) tb(ms, 'iron', ringXZ(t * h, rb + (rt - rb) * t + 0.01), 0.005, 3, { closed: true });
    } else {
      lathe(ms, mat, [[0.0001, 0], [rb, 0], [rt, h], [rt + 0.008, h + 0.006], [rt - 0.004, h], [rb - 0.006, 0.008], [0.0001, 0.008]], 12);
    }
    const R = rt + 0.01;
    tb(ms, 'iron', [V(-R, h * 0.85, 0), V(-R * 0.8, h + 0.12, 0), V(0, h + 0.2, 0), V(R * 0.8, h + 0.12, 0), V(R, h * 0.85, 0)], 0.003, 3);
    ms.pop();
  };
  pail('galv', 2.6, 0.06, 0.11, 0.26, false);
  pail('', 3.0, 0.06, 0.12, 0.26, true);
  pail('enamel_blue', 2.6, -1.14, 0.1, 0.22, false);
  pail('enamel', 3.0, -1.14, 0.1, 0.2, false);

  // ---- floor. Feed sacks in the front-left corner under the trap board
  {
    const fx = -3.52, fz = 4.86;
    const lay = (dx: number, y: number, dz: number, ry: number, w: number, h: number, d: number, lab: boolean): void => {
      ms.pushT(fx + dx, y, fz + dz, ry);
      sack(ms, 'canvas', r, w, h, d);
      if (lab) { ms.pushT(0, h + 0.008, 0.04, 0, -Math.PI / 2); card(ms, 'flour_label', 0.26, 0.2, 'lab', lUV('flour_label')); ms.pop(); }
      ms.pop();
    };
    lay(0, F, 0, 0.05, 0.46, 0.2, 0.72, false);
    lay(0.02, F + 0.17, -0.03, -0.12, 0.45, 0.19, 0.7, false);
    lay(-0.02, F + 0.33, 0.04, 0.2, 0.44, 0.18, 0.68, true);
    blob(ms, fx, F, fz, 0.62, 0.86);
  }
  // under the right display window: a barrel of new axe handles, nested minnow buckets, potatoes
  {
    const bx = 1.82, bz = 4.98, H = 0.62;
    ms.pushT(bx, F, bz, 0.4);
    const rad = (y: number): number => 0.2 + 0.03 * Math.sin((Math.PI * y) / H);
    const prof: [number, number][] = [[0.0001, 0]];
    for (let i = 0; i <= 6; i++) prof.push([rad((H * i) / 6), (H * i) / 6]);
    prof.push([rad(H) - 0.018, H], [rad(H) - 0.018, H - 0.12], [0.0001, H - 0.12]);
    lathe(ms, 'board_warm', prof, 14);
    for (const y of [0.06, 0.17, H - 0.17, H - 0.06]) tb(ms, 'iron', ringXZ(y, rad(y) + 0.004, 18), 0.006, 3, { closed: true });
    for (let k = 0; k < 13; k++) {
      const a = (k / 13) * Math.PI * 2 + r.range(-0.2, 0.2), rr0 = r.range(0.03, 0.12), lean = r.range(0.06, 0.15);
      const dx = Math.cos(a), dz = Math.sin(a), px = -dz, pz = dx, cv = r.range(-0.03, 0.03);
      tb(ms, 'wood_fresh', [V(dx * rr0, H - 0.3, dz * rr0), V(dx * (rr0 + lean * 0.35) + px * cv, H, dz * (rr0 + lean * 0.35) + pz * cv),
        V(dx * (rr0 + lean) - px * cv * 0.5, H + 0.4, dz * (rr0 + lean) - pz * cv * 0.5), V(dx * (rr0 + lean + 0.03) + px * 0.02, H + 0.48, dz * (rr0 + lean + 0.03) + pz * 0.02)],
      0.013, 5, { rEnd: 0.019 });
    }
    ms.pop();
    ms.pushT(bx, F + H - 0.1, bz, Math.PI); ms.pushT(Math.sin(0.4) * 0, 0, rad(H - 0.1) + 0.006); card(ms, 'bag_tag', 0.06, 0.09, 'lab', lUV('bag_tag')); ms.pop(); ms.pop();
    blob(ms, bx, F, bz, 0.58, 0.58);
  }
  {
    const mx = 2.33, mz = 5.04;
    for (let k = 0; k < 4; k++) {
      ms.pushT(mx + r.range(-0.01, 0.01), F + k * 0.045, mz, r.range(0, 6), r.range(-0.02, 0.02));
      lathe(ms, 'galv', [[0.0001, 0], [0.12, 0], [0.122, 0.012], [0.145, 0.27], [0.152, 0.272], [0.152, 0.285], [0.142, 0.285], [0.118, 0.02], [0.0001, 0.02]], 14);
      tb(ms, 'galv', ringXZ(0.14, 0.1355), 0.004, 3, { closed: true });
      ms.pop();
    }
    ms.pushT(mx, F + 3 * 0.045 + 0.285, mz, 0.7);
    lathe(ms, 'galv', [[0.0001, 0.03], [0.06, 0.028], [0.15, 0.004], [0.156, 0]], 14);
    tb(ms, 'iron', [V(0, 0.03, 0), V(0, 0.05, 0.02), V(0, 0.03, 0.04)], 0.004, 4);
    tb(ms, 'iron', [V(-0.155, -0.04, 0), V(-0.1, 0.02, 0.06), V(0, 0.035, 0.08), V(0.1, 0.02, 0.06), V(0.155, -0.04, 0)], 0.003, 3);
    ms.pop();
    blob(ms, mx, F, mz, 0.42, 0.42);
  }
  {
    const px = 2.8, pz = 4.98;
    const pg = new THREE.SphereGeometry(0.04, 7, 5);
    const potato = (x: number, y: number, z: number): void => {
      ms.geom('r9_potato', pg, new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(r.range(0, 3), r.range(0, 3), 0)), V(r.range(1.1, 1.4), r.range(0.8, 0.95), 1)), 0.2);
    };
    ms.pushT(px, F, pz, r.range(0, 6));
    lathe(ms, 'canvas', [[0.0001, 0], [0.17, 0], [0.215, 0.05], [0.235, 0.2], [0.225, 0.33], [0.212, 0.38], [0.2, 0.37], [0.0001, 0.36]], 12);
    tb(ms, 'canvas', ringXZ(0.385, 0.214, 18), 0.022, 6, { closed: true });
    for (let i = 0; i < 15; i++) { const a = i * 2.4, rr = 0.02 + 0.15 * Math.sqrt(i / 15); potato(Math.cos(a) * rr, 0.385 + 0.05 * (1 - rr / 0.18) + r.range(-0.01, 0.01), Math.sin(a) * rr); }
    ms.pop();
    for (const [dx, dz] of [[-0.3, -0.24], [-0.21, -0.33], [-0.36, -0.12]]) potato(px + dx, F + 0.03, pz + dz);
    pg.dispose();
    blob(ms, px, F, pz, 0.52, 0.52);
    // a closed sack of potatoes lying against the wall by the candy case, its neck tied
    ms.pushT(3.36, F, 4.96, 0.08);
    sack(ms, 'canvas', r, 0.4, 0.24, 0.56);
    tb(ms, 'rope', ringXZ(0, 0.05, 10).map((p) => V(p.x, 0.12 + p.z * 0.6, 0.3 + p.z * 0.2)), 0.008, 4, { closed: true });
    ms.pop();
    blob(ms, 3.36, F, 4.96, 0.5, 0.66);
  }
  // a crate of split firewood beside the stove
  {
    const cx = -2.0, cz = -3.72;
    ms.pushT(cx, F, cz, 0.12);
    LP.plankCrate(ms, 'board_grey', 0.56, 0.4, 0.5, r, { lid: 0 });
    for (let i = 0; i < 4; i++) { ms.pushT(r.range(-0.03, 0.03), 0.445, -0.16 + i * 0.105, r.range(-0.08, 0.08), 0, r.range(0, 6)); writeSplit(ms, r, 0.46, 0.1, r.int(0, 9999)); ms.pop(); }
    for (let i = 0; i < 2; i++) { ms.pushT(-0.08 + i * 0.16, 0.53, r.range(-0.05, 0.05), Math.PI / 2 + r.range(-0.25, 0.25), 0, r.range(0, 6)); writeSplit(ms, r, 0.44, 0.1, r.int(0, 9999)); ms.pop(); }
    ms.pushT(-0.33, 0.2, 0.05, 0, 0, 1.25); writeSplit(ms, r, 0.42, 0.1, r.int(0, 9999)); ms.pop();
    ms.pop();
    blob(ms, cx, F, cz, 0.75, 0.62);
  }
  // a braided rug by the stove (concentric braids in rug, wool and blanket) and a rag runner at the counter
  {
    const rx0 = -0.85, rz0 = -2.0, mats = ['rug', 'wool_grey', 'blanket', 'rug', 'canvas', 'wool_grey'];
    let A = 0.78, B = 0.52, k = 0;
    while (B > 0.03) {
      const pts: THREE.Vector3[] = [];
      for (let i = 0; i < 28; i++) { const a = (i / 28) * Math.PI * 2; pts.push(V(rx0 + Math.cos(a) * A, F + 0.004, rz0 + Math.sin(a) * B)); }
      tb(ms, mats[k % mats.length], pts, 0.017, 5, { closed: true });
      A -= 0.034; B -= 0.034; k++;
    }
    tb(ms, mats[k % mats.length], [V(rx0 - A, F + 0.004, rz0), V(rx0 + A, F + 0.004, rz0)], 0.017, 5);
    boxAt(ms, 'rug', 1.32, F + 0.005, 0.0, 0.62, 0.01, 1.7, 0, { bevel: 0.004 });
    floorDecal(ms, 'g_wear', 1.3, F + 0.012, 0.25, 0.42, 0.9, 0.05);
    floorDecal(ms, 'g_mud', 1.36, F + 0.012, -0.4, 0.3, 0.3, 1.1);
  }

  // ---- counter: today's paper, folded, on top of the inside pages
  ms.pushT(2.17, ch + 0.002, 1.1, 0.35);
  ms.quad('r9_paper', V(-0.15, 0.001, 0.19), V(0.15, 0.001, 0.19), V(0.15, 0.001, -0.19), V(-0.15, 0.001, -0.19), [0.31, 0], [0.5, 0], [0.5, 0.62], [0.31, 0.62]);
  ms.pushT(0.012, 0, -0.01, 0.05);
  ms.quad('r9_paper', V(-0.15, 0.004, 0.19), V(0.15, 0.004, 0.19), V(0.15, 0.004, -0.19), V(-0.15, 0.004, -0.19), [0, 0], [0.5, 0], [0.5, 1], [0, 1]);
  ms.pop();
  ms.pop();
  hungStock(c);
}

// r10-shop (round 2): rawhide snowshoe lacing, a diagonal lattice of babiche strands clipped to the frame's
// outline (in the frame's local XY plane at depth z), on the scanned leather (pbr_leather)
function lacing(ms: Mesher, frame: THREE.Vector3[], z: number, step = 0.028, inset = 0.01): void {
  ensureFabricMats();
  const cut = (o: THREE.Vector2, d: THREE.Vector2): [number, number] | null => {
    const ts: number[] = [];
    for (let i = 0; i < frame.length; i++) {
      const a = frame[i], b = frame[(i + 1) % frame.length];
      const ex = b.x - a.x, ey = b.y - a.y, den = d.x * ey - d.y * ex;
      if (Math.abs(den) < 1e-9) continue;
      const t = ((a.x - o.x) * ey - (a.y - o.y) * ex) / den, u = ((a.x - o.x) * d.y - (a.y - o.y) * d.x) / den;
      if (u >= 0 && u <= 1) ts.push(t);
    }
    if (ts.length < 2) return null;
    return [Math.min(...ts) + inset, Math.max(...ts) - inset];
  };
  for (const sg of [-1, 1]) {
    const d = new THREE.Vector2(0.6, sg * 0.8).normalize(), nrm = new THREE.Vector2(-d.y, d.x);
    for (let c = -0.5; c <= 0.5; c += step) {
      const o = nrm.clone().multiplyScalar(c);
      const tt = cut(o, d);
      if (!tt || tt[1] - tt[0] < 0.02) continue;
      const a = o.clone().addScaledVector(d, tt[0]), b = o.clone().addScaledVector(d, tt[1]);
      tb(ms, 'pbr_leather', [V(a.x, a.y, z + sg * 0.0015), V((a.x + b.x) / 2, (a.y + b.y) / 2, z), V(b.x, b.y, z - sg * 0.0015)], 0.0022, 3);
    }
  }
}

// r9-props: fur for the pelts, 256x128: beaver on the left half (dark brown, paler guard-hair streaks), red fox on the
// right (v along the pelt: white tail tip at the bottom, orange body, darker head and a black-edged nose at the top)
function furTex(): THREE.Texture {
  const cv = document.createElement('canvas');
  cv.width = 256; cv.height = 128;
  const g = cv.getContext('2d')!;
  const rnd = new Rand(4242);
  g.fillStyle = '#5a3a22'; g.fillRect(0, 0, 128, 128);
  const fox = g.createLinearGradient(0, 128, 0, 0);
  fox.addColorStop(0, '#efe8dc'); fox.addColorStop(0.08, '#efe8dc'); fox.addColorStop(0.12, '#3a2a20'); fox.addColorStop(0.2, '#b8642a');
  fox.addColorStop(0.75, '#c8763a'); fox.addColorStop(0.9, '#9a5426'); fox.addColorStop(0.97, '#2a1c14'); fox.addColorStop(1, '#2a1c14');
  g.fillStyle = fox; g.fillRect(128, 0, 128, 128);
  for (let i = 0; i < 2600; i++) {
    const right = i % 2 === 1, x = (right ? 128 : 0) + rnd.range(0, 128), y = rnd.range(0, 128), l = rnd.next() < 0.5;
    g.fillStyle = right ? (l ? 'rgba(250,210,160,0.16)' : 'rgba(80,36,12,0.16)') : (l ? 'rgba(170,130,90,0.18)' : 'rgba(30,18,10,0.2)');
    g.fillRect(x, y, 1, 2 + rnd.range(0, 4));
  }
  return canvasTex(cv, { repeat: false, srgb: true });
}

function hungStock(c: DressStore): void { // r9-props: meaningful stock round the lamps, not empty hooks
  // r10-shop (round 2): the fur is a scan now (store_hd/pelt_fur, tools/blender/store/derive_tex.py: Poly Haven's
  // curly_teddy pile in the same beaver / fox layout as furTex(), 1024 x 512, with the pile's own normal map)
  if (!hasMat('r9_fur')) {
    const fm = new THREE.MeshStandardMaterial({ name: 'place_r9_fur', map: loadTex('store_hd/pelt_fur_diff.jpg', { srgb: true, aniso: 8, nearest: false }),
      normalMap: loadTex('store_hd/pelt_fur_nor.jpg', { srgb: false, aniso: 8, nearest: false }), roughness: 1 });
    fm.normalScale.setScalar(1.3);
    fm.map!.userData.keepSmooth = true;
    defineMat('r9_fur', fm);
  }
  void furTex;
  const ms = c.dms;
  const { FLOOR: F, CEIL, IX } = c.dims;
  const JY = CEIL - 0.01; // r12-shop: finished ceiling
  const r = new Rand(3131);
  const link = new THREE.TorusGeometry(0.009, 0.0024, 4, 8);
  const chain = (x: number, y0: number, y1: number, z: number): void => {
    for (let i = 0, y = y0; y > y1; i++, y -= 0.017) {
      ms.geom('iron', link, new THREE.Matrix4().makeTranslation(x, y, z).multiply(new THREE.Matrix4().makeRotationY(i % 2 ? Math.PI / 2 : 0)).multiply(new THREE.Matrix4().makeScale(1, 1.5, 1)));
    }
  };
  const jaws = (rad: number): THREE.Vector3[] => Array.from({ length: 14 }, (_, i) => V(Math.cos((i / 14) * Math.PI * 2) * rad, Math.sin((i / 14) * Math.PI * 2) * rad * 0.9, 0));
  /** a leghold trap hanging by its chain from the joist at (x, z): jaws closed, the long spring below */
  const trap = (x: number, z: number, y: number, ry: number): void => {
    chain(x, JY - 0.01, y + 0.06, z);
    ms.pushT(x, y, z, ry, 0, r.range(-0.15, 0.15));
    tb(ms, 'iron', jaws(0.062), 0.0045, 4, { closed: true });
    ms.pushT(0, 0, 0.007); tb(ms, 'iron', jaws(0.058), 0.004, 4, { closed: true }); ms.pop();
    boxAt(ms, 'iron', 0, 0, -0.006, 0.15, 0.022, 0.004);
    ms.pushT(0, 0, -0.004, 0, Math.PI / 2); lathe(ms, 'iron', [[0.0001, 0], [0.026, 0], [0.026, 0.004], [0.0001, 0.005]], 8); ms.pop();
    tb(ms, 'iron', [V(-0.07, 0, 0), V(-0.045, -0.12, 0.004), V(0, -0.2, 0.006), V(0.045, -0.12, 0.004), V(0.07, 0, 0)], 0.006, 4);
    ms.pop();
  };
  /** a coil of rope hung on an S-hook from the joist, loops in the local XY plane */
  const coil = (x: number, z: number, top: number, ry: number, rad: number, seed: number): void => {
    tb(ms, 'iron', [V(x, JY, z), V(x, top + 0.02, z)], 0.003, 3);
    ms.pushT(x, top, z, ry);
    const rr = new Rand(seed);
    for (let l = 0; l < 6; l++) {
      const wk = rad * rr.range(0.85, 1.05), hk = rad * 2.4 * rr.range(0.9, 1.05), zk = -0.025 + l * 0.009, tw = rr.range(-0.04, 0.04);
      const pts: THREE.Vector3[] = [];
      for (let i = 0; i < 16; i++) {
        const a = (i / 16) * Math.PI * 2, d = (1 - Math.cos(a)) / 2;
        pts.push(V(Math.sin(a) * wk * (0.75 + 0.25 * d) + tw * d * 2, -d * hk, zk + 0.012 * Math.sin(a)));
      }
      tb(ms, 'rope', pts, 0.0095, 5, { closed: true });
    }
    for (let k = 0; k < 3; k++) tb(ms, 'rope', ringXZ(-0.05 - k * 0.016, 0.042, 10), 0.008, 4, { closed: true });
    ms.pop();
  };

  // over the middle aisle, joist by joist from the back: traps, cased fox pelts on a pole, lanterns, rope
  for (const [x, ry] of [[-0.1, 0.3], [0.22, -0.2], [0.52, 0.5]] as [number, number][]) trap(x, -1.14, JY - 0.34 - r.range(0, 0.08), ry);
  {
    const z = 0.06, yp = 3.24;
    tb(ms, 'board_warm', [V(-0.35, yp, z), V(0.75, yp, z)], 0.016, 6);
    for (const x of [-0.28, 0.68]) tb(ms, 'rope', [V(x, yp, z), V(x, JY, z)], 0.006, 4);
    for (const x of [-0.18, 0.08, 0.34, 0.6]) {
      // a cased pelt on its stretcher: flat, the nose at the top, the forelegs and hind legs hanging as flaps, the
      // brush below with its white tip
      const L = r.range(0.62, 0.7), w = r.range(0.95, 1.1), yb = yp - 0.03 - L;
      const prof: [number, number][] = [[0.0001, 0], [0.016, 0.025], [0.03, 0.09], [0.032, 0.2], [0.024, 0.26], [0.058, 0.29], [0.07, 0.34], [0.068, 0.46], [0.056, 0.54], [0.04, 0.6], [0.018, 0.645], [0.0001, 0.66]];
      const ry = r.range(-0.5, 0.5);
      ms.push(new THREE.Matrix4().compose(V(x, yb, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, ry, r.range(-0.04, 0.04))), V(w, L / 0.66, 0.2)));
      lathe(ms, 'r9_fur', prof, 10, { uNorm: true, vNorm: true, uv: [0.5, 0, 1, 1] });
      for (const s of [-1, 1]) {
        tb(ms, 'r9_fur', [V(s * 0.05, 0.53, 0), V(s * 0.075, 0.47, 0), V(s * 0.082, 0.4, 0)], 0.012, 4, { rEnd: 0.006 });
        tb(ms, 'r9_fur', [V(s * 0.06, 0.32, 0), V(s * 0.085, 0.26, 0), V(s * 0.09, 0.18, 0)], 0.013, 4, { rEnd: 0.006 });
      }
      ms.pop();
      tb(ms, 'rope', [V(x, yp - 0.03, z), V(x, yp + 0.018, z)], 0.004, 3);
    }
  }
  for (const x of [-0.05, 0.3, 0.62]) {
    const y = JY - 0.12 - 0.27 - r.range(0, 0.06);
    tb(ms, 'iron', [V(x, y + 0.27, 1.26), V(x, JY, 1.26)], 0.003, 3);
    c.pending.push(model(c.group, 'wooden_lantern_01', x, y + 0.27 - 0.36, 1.26, r.range(0, 6), { s: 0.68, cast: false })); // r10-shop
  }
  coil(0.2, -2.34, JY - 0.1, 0, 0.13, 11);
  coil(0.55, -2.34, JY - 0.14, 0.4, 0.15, 12);

  // beaver pelts sewn into willow hoops on the left wall over the shelf units
  for (const z of [-2.6, 0.1]) {
    const y = F + 2.74;
    ms.pushT(-IX + 0.02, y, z, Math.PI / 2);
    ms.push(new THREE.Matrix4().compose(V(0, 0, 0.012), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), V(0.86, 1, 1)));
    lathe(ms, 'r9_fur', [[0.0001, 0.035], [0.1, 0.03], [0.19, 0.012], [0.215, 0]], 14, { uNorm: true, vNorm: true, uv: [0, 0, 0.5, 1] });
    ms.pop();
    const hoop: THREE.Vector3[] = [];
    for (let i = 0; i < 18; i++) { const a = (i / 18) * Math.PI * 2; hoop.push(V(Math.cos(a) * 0.25, Math.sin(a) * 0.26, 0.016)); }
    tb(ms, 'bark', hoop, 0.009, 5, { closed: true });
    for (let i = 0; i < 12; i++) { const a = (i / 12) * Math.PI * 2; tb(ms, 'rope', [V(Math.cos(a) * 0.18, Math.sin(a) * 0.2, 0.02), V(Math.cos(a) * 0.25, Math.sin(a) * 0.26, 0.018)], 0.0025, 3); }
    tb(ms, 'iron', [V(0, 0.26, 0), V(0, 0.264, 0.04)], 0.003, 4);
    ms.pop();
  }
  link.dispose();
}
