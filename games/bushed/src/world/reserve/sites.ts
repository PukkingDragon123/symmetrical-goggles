// r11-world: the reserve's facilities, laid out like a real Canadian provincial park and its village: the park gate and
// the ranger station where the cabin road enters the reserve, the fire tower on the ridge above them, the campground
// on Lac des Brumes (numbered sites, a comfort station, registration, firewood), homes along the highway for the people
// of Grosnez, Esko's trapper cabin on the far shore, the Motel du Huard and the dump. Positions come from
// src/world/layout.ts (SPOTS, CAMP_SITES, RESERVE_SPOTS, ROADS); everything is low-poly in real scan materials, every
// word is real type (r12-fonts: src/ui/typeset.ts via mats.ts signDecal). r12-fonts: signs cut back to the few a
// real park has and a player needs: the entrance sign, the fire-danger dial, the motel's sign, site and room numbers;
// the notice boards stay, plain, with papers and real printed flyers (the places' poster atlas) on them.
import * as THREE from 'three';
import { SPOTS, ROADS, CAMP_SITES, RESERVE_SPOTS, heightAt, roadInfo, WORLD } from '../layout';
import { typeFit, typeText, type TypeFace } from '../../ui/typeset'; // r12-fonts: typeText (the fire-danger dial)
import { hud } from '../../ui/hud';
import { registerInteractable } from '../../game/interact';
import { audio } from '../../audio/audio';
import { Site, gable, fence, picnicTable, fireRing, bench, stump, logAB, post, sign, V, part } from './kit';
import type { SignLine } from './mats';
import * as T from './things';
import { buildingCols, buildingPart, hasBuilding, placeBuilding } from './buildings'; // r12-buildings

type G = any;
const say = (t: string, d = 4) => hud.say(`<i>${t}</i>`, d);

/** a sign line at the largest whole pixel scale that fits */
export function fit(text: string, face: TypeFace, maxW: number, sMax: number, extra: Partial<SignLine> = {}): SignLine {
  return { text, face, s: typeFit(text, face, maxW, sMax), ...extra };
}
/** r12-fonts: the fire-danger board's dial (canvas units, 72 per metre): the four Canadian rating bands, blue, green,
 *  yellow, red, centred on the arrow's four stops (things.ts fireDanger: pivot 0.05 m above the board's centre) */
function fireDial(g: CanvasRenderingContext2D, w: number, h: number): void {
  const cx = w / 2, cy = h / 2 - 0.05 * 72, R = 38, r = 8;
  g.fillStyle = '#f2ecdc';
  g.beginPath(); g.arc(cx, cy, R + 1.6, Math.PI, 0); g.closePath(); g.fill();
  const bands: [string, string, string, string][] = [['#2f6db3', 'BAS', 'LOW', '#f6f1e4'], ['#3f8f3a', 'MODÉRÉ', 'MODERATE', '#f6f1e4'], ['#f2c230', 'ÉLEVÉ', 'HIGH', '#1a1410'], ['#c8322a', 'EXTRÊME', 'EXTREME', '#f6f1e4']];
  bands.forEach(([col, fr, en, txt], i) => {
    const th = -1.1 + i * 0.73, a0 = -Math.PI / 2 + th - 0.365, a1 = a0 + 0.73;
    g.fillStyle = col;
    g.beginPath(); g.arc(cx, cy, R, a0, a1); g.arc(cx, cy, r, a1, a0, true); g.closePath(); g.fill();
    for (const [t, rr, face, sc] of [[fr, 29, 'label', 0.62], [en, 19.5, 'small', 0.48]] as [string, number, TypeFace, number][]) {
      g.save(); g.translate(cx + Math.sin(th) * rr, cy - Math.cos(th) * rr); g.rotate(th);
      typeText(g, t, 0, 0, { face, s: sc, color: txt, align: 'center', baseline: 'middle', maxW: rr * 0.66 });
      g.restore();
    }
  });
  g.strokeStyle = '#f2ecdc'; g.lineWidth = 0.7;
  for (let i = 0; i <= 4; i++) { const a = -Math.PI / 2 - 1.465 + i * 0.73; g.beginPath(); g.moveTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); g.lineTo(cx + Math.cos(a) * R, cy + Math.sin(a) * R); g.stroke(); }
  g.fillStyle = '#1a1a1a'; g.beginPath(); g.arc(cx, cy, 2.6, 0, Math.PI * 2); g.fill();
}
/** the heading that faces from (x,z) toward (tx,tz) */
const face = (x: number, z: number, tx: number, tz: number) => Math.atan2(tx - x, tz - z);
/** the nearest point of a road (world) */
function nearestOn(id: string, x: number, z: number): { x: number; z: number; h: number; dx: number; dz: number } {
  const r = ROADS.find((q) => q.id === id)!;
  let best = 1e18, bi = 0;
  r.pts.forEach((p, i) => { const d = (p.x - x) ** 2 + (p.z - z) ** 2; if (d < best) { best = d; bi = i; } });
  const a = r.pts[Math.max(0, bi - 1)], b = r.pts[Math.min(r.pts.length - 1, bi + 1)], l = Math.hypot(b.x - a.x, b.z - a.z) || 1;
  return { x: r.pts[bi].x, z: r.pts[bi].z, h: r.pts[bi].h, dx: (b.x - a.x) / l, dz: (b.z - a.z) / l };
}
const H = (x: number, z: number) => heightAt(x, z);

// ================================================================================================ the park gate
function gate(g: G): Site {
  const n = nearestOn('cabin_road', SPOTS.gate.x, SPOTS.gate.z);
  const rot = Math.atan2(n.dx, n.dz); // local +Z along the road (into the reserve: north)
  const s = new Site('gate', n.x, n.z).frame(n.x, n.h, n.z, rot);
  const W = 2.4 + 2.2; // half span
  // two big log posts and a lettered crossbeam board over the road
  for (const sx of [-1, 1]) {
    post(s, sx * W, 0, 6.4, 0.44, 'r_logs');
    s.col(sx * W, 2, 0, 0.24, 2, 0.24);
  }
  s.at(0, 0, 0); s.ms.box('r_logs', 0, 5.75, 0, W * 2 + 1.0, 0.4, 0.4);
  // r12-fonts: the park's one entrance sign: routed letters on a stained board, read from 60 m (capitals ~0.45 m),
  // French first as Quebec signs are, in the pixel sign face (r13-fonts: Jersey, a park-sign grotesque)
  sign(s, {
    x: 0, z: 0.28, y: 4.7, w: W * 2 - 0.5, h: 1.45, posts: 0, both: true, board: 'r_signbrown', ppm: 44, spec: {
      border: 3, ink: '#efe3c2', lines: [fit('RÉSERVE FAUNIQUE DU LAC KETTLE', 'sign', 330, 2.2, { y: 24 }), fit('Kettle Lake Wildlife Reserve', 'sign', 290, 1.15, { y: 46 })],
    },
  });
  // the gatehouse booth on the right, the boom across the inbound lane
  const bx = W + 2.6, bz = -1.2;
  const gh = gable(s, { x: bx, z: bz, ry: -Math.PI / 2, w: 2.6, d: 2.4, e: 2.6, pitch: 0.5, wall: 'r_logwall', trim: 'r_signgreen', roof: 'r_shakes', found: 0.25, open: [{ side: 'f', x: 0, w: 1.5, y0: 0.9, h: 1.0 }, { side: 'l', x: -0.4, door: true }, { side: 'r', x: 0, w: 1.0 }], interior: 'kiosk', seed: 1, model: 'gate_booth' }); // r12-buildings: model
  T.door(s, gh.doors[0], { locked: () => !(g.hour > 8 && g.hour < 17), lockedSay: () => 'Shut. "Back at eight. Register at the station. — M.T."' });
  T.boomGate(s, W - 0.2, -1.6, Math.PI, 4.2);
  T.fireDanger(s, -W - 1.6, -3.0, 0);
  // r12-fonts: the fire-danger dial (a real Canadian rating board, 1.2 x 1.3 m): four bands round the arrow's pivot
  sign(s, { x: -W - 1.6, z: -3.0, y: 1.5, w: 1.2, h: 1.3, posts: 1, board: 'r_signgreen', ppm: 72, spec: {
    ink: '#f2ecdc', draw: fireDial, lines: [fit('DANGER D\'INCENDIE', 'sign', 72, 1, { y: 57 }), { text: 'AUJOURD\'HUI', face: 'label', s: 0.9, y: 67 }, { text: 'Fire danger today', face: 'small', s: 0.95, y: 76 }],
  } });
  // a welcome board under a little roof (r12-fonts: no lettering: the 1939 park map, the rules on paper, a flyer)
  sign(s, {
    x: -W - 3.4, z: 2.5, ry: Math.PI / 2, y: 1.45, w: 2.9, h: 1.5, posts: 2, roof: true, board: 'r_signbrown',
    prints: [{ key: 'tc_map', x: 0.6, y: 0.15, w: 1.1, curl: 0.05 }, { key: 'fl_carnival', x: -1.1, y: 0.25, w: 0.26, rz: 0.03 }],
  });
  T.note(s, g, -W - 3.33, 1.65, 3.0, Math.PI / 2, 'RULES', ['Gate closes 10 PM.', 'Camp in numbered sites.', 'Fires in rings only.', 'Do not feed the bears.', 'No swimming in the lake.'], { color: '#f0ebe0' });
  T.pin(s, g, -W - 3.32, 1.0, 2.0, Math.PI / 2, 'gate');
  T.note(s, g, -W - 3.33, 1.15, 3.3, Math.PI / 2, 'LOST DOG', ['Answers to Biscuit.', 'Brown, three legs.', 'Last seen by the dump.', 'Call Lucien.'], { color: '#f4e9a8' });
  return s;
}

// ================================================================================================ ranger station
function ranger(g: G): Site {
  const R = SPOTS.ranger, y = H(R.x, R.z);
  const rot = face(R.x, R.z, -240, -478);
  const s = new Site('ranger', R.x, R.z).frame(R.x, y, R.z, rot);
  const b = gable(s, {
    x: 0, z: -1, w: 8, d: 6, e: 3.0, pitch: 0.6, wall: 'r_logwall', trim: 'r_signgreen', roof: 'r_corr_iron', found: 0.5, porch: 2.2, chimney: [2.4, -2],
    open: [{ side: 'f', x: -0.8, door: true }, { side: 'f', x: -2.8 }, { side: 'f', x: 1.6, w: 1.6 }, { side: 'l', x: 0 }, { side: 'r', x: -1 }, { side: 'b', x: 1.5 }], interior: 'post', seed: 2,
    model: 'ranger', // r12-buildings
  });
  T.door(s, b.doors[0], { mat: 'r_signgreen', locked: () => true, lockedSay: () => pick(['A card in the window: "Out on the lake. Register at the campground post. — Megan Tremblay, Park Warden."', 'Nobody answers. A radio inside says something about fog.', 'Locked. Through the glass: maps, a moose skull, a coffee maker that\'s still on.']) });
  // the porch: a corkboard of notices, a postcard rack, the bench
  const pz = 2 + 1.1;
  sign(s, { x: 3.3, z: pz - 0.9, ry: -Math.PI / 2, y: 2.0, w: 1.6, h: 1.0, posts: 0, board: 'r_plywood', // r12-fonts: plain, papers and flyers
    prints: [{ key: 'fl_icefish', x: -0.67, y: 0.02, w: 0.2, rz: -0.03 }, { key: 'fl_card1', x: 0.0, y: -0.38, w: 0.1, rz: 0.05 }, { key: 'fl_card2', x: 0.45, y: -0.36, w: 0.1, rz: -0.06 }] });
  const nx = 3.3 - 0.045;
  T.note(s, g, nx, 1.53 + 0.5, pz - 1.35, -Math.PI / 2, 'BEAR SEEN', ['Sow and two cubs', 'by the dump road.', 'Bins LOCKED please.', '— M.T.'], { color: '#f0ebe0' });
  T.note(s, g, nx, 1.45 + 0.5, pz - 0.85, -Math.PI / 2, 'BOAT RULES', ['Life jackets.', 'Off the water by dusk.', 'Mind the fog.', 'Do not chase it.'], { color: '#e8f0e0' });
  T.note(s, g, nx, 1.55 + 0.5, pz - 0.38, -Math.PI / 2, 'FOR SALE', ['Evinrude 9.9, runs', 'most of the time.', '$300 OBO', 'Hollis, by the lake'], { color: '#f4e9a8', hand: true });
  T.postcardRack(s, g, -3.2, pz, 0, 0.5); // r12-buildings: on the porch deck (floor 0.5), not the ground under it
  bench(s, 1.2, pz + 0.3, Math.PI, 1.8, 0.5);
  T.radio(s, 2.6, 0.5 + 0.92, pz + 0.65, Math.PI);
  s.at(2.6, 0.5, pz + 0.65); s.ms.box('r_planks', 0, 0.45, 0, 0.6, 0.04, 0.4); s.ms.box('r_planks', 0, 0.22, 0, 0.5, 0.44, 0.3);
  // flagpole with a pixel Maple Leaf and the provincial colours
  const fx = -5.5, fz = 4.5;
  s.at(fx, s.gy(fx, fz), fz); s.ms.box('r_chrome', 0, 4, 0, 0.08, 8, 0.08); s.ms.box('r_concrete', 0, 0.1, 0, 0.6, 0.25, 0.6);
  s.col(fx, s.gy(fx, fz) + 2, fz, 0.1, 2, 0.1);
  const flag = flagMesh();
  s.put(flag, fx, s.gy(fx, fz) + 7.4, fz, Math.PI / 2);
  s.ups.push(() => { const t = performance.now() * 0.001; flag.rotation.y = s.rot + Math.PI / 2 + Math.sin(t * 0.7) * 0.25; (flag.material as THREE.Material).needsUpdate = false; flagWave(flag, t); });
  // bear-proof bins, a payphone at the lot edge
  for (const [k, bx] of [[0, 4.6], [1, 5.6]] as [number, number][]) {
    const by = s.gy(bx, 4.6);
    s.at(bx, by, 4.6); s.ms.box('r_greenmetal', 0, 0.55, 0, 0.85, 1.1, 0.75); s.col(bx, by + 0.55, 4.6, 0.43, 0.55, 0.38);
    T.lid(s, bx, by + 1.1, 4.6 - 0.37, 0, 0.85, 0.75, 'r_greenmetal', 'Open the bear-proof bin', k ? undefined : () => say('Coffee grounds and a crumpled map with LAC DES BRUMES circled three times.'));
  }
  T.payphone(s, g, -6.8, 1.5, Math.PI / 2);
  T.pin(s, g, 3.255, 1.25 + 0.5, pz - 1.7, -Math.PI / 2, 'camp');
  return s;
}
const pick = <X,>(a: X[]): X => a[Math.floor(Math.random() * a.length)];

/** a pixel-art Maple Leaf flag (1.2 x 0.6 m), its vertices wave */
function flagMesh(): THREE.Mesh {
  const c = document.createElement('canvas'); c.width = 48; c.height = 24;
  const x = c.getContext('2d')!;
  x.fillStyle = '#d52b1e'; x.fillRect(0, 0, 48, 24); x.fillStyle = '#f4f1ea'; x.fillRect(12, 0, 24, 24);
  const leaf = ['....#....', '...###...', '#.#####.#', '#########', '.#######.', '..#####..', '.#######.', '....#....', '....#....'];
  x.fillStyle = '#d52b1e';
  leaf.forEach((row, j) => { for (let i = 0; i < 9; i++) if (row[i] === '#') x.fillRect(19 + i + (i > 4 ? 0 : 0), 6 + j * 1.4, 1.2, 1.4); });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.NearestFilter;
  const geo = new THREE.PlaneGeometry(1.2, 0.6, 6, 1); geo.translate(0.6, 0, 0);
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: t, side: THREE.DoubleSide, roughness: 0.9 }));
  m.userData.base = Float32Array.from(geo.attributes.position.array as Float32Array);
  return m;
}
function flagWave(m: THREE.Mesh, t: number): void {
  const p = m.geometry.attributes.position as THREE.BufferAttribute, b = m.userData.base as Float32Array;
  for (let i = 0; i < p.count; i++) { const x = b[i * 3]; p.setZ(i, Math.sin(x * 4 - t * 5) * 0.08 * x); }
  p.needsUpdate = true;
}

// ================================================================================================ fire tower
function tower(g: G): Site {
  const P = SPOTS.tower, y = H(P.x, P.z);
  const rot = face(P.x, P.z, SPOTS.brumes.x, SPOTS.brumes.z);
  const s = new Site('tower', P.x, P.z, 900).frame(P.x, y, P.z, rot);
  const ms = s.ms, TH = 24, B = 3.0, Tp = 1.3; // the cab clears the canopy (the pines here top out near 22 m)
  // four galvanised legs tapering in, cross-braced each 3.5 m, stairs zig-zagging up the middle
  const leg = (sx: number, sz: number, h: number) => V(sx * (B + (Tp - B) * (h / TH)), h, sz * (B + (Tp - B) * (h / TH)));
  // r12-buildings: the realistic tower (tools/blender/buildings/tower.py: angle-iron legs, girts and rods, a stair
  // column, the cab with its windows, hip roof and fire finder pedestal) replaces the faceted one; same numbers
  const mdl = hasBuilding('tower');
  if (mdl) { placeBuilding(s, 'tower', 0, 0, 0, null); for (const c of buildingCols('tower')) s.col(c.c[0], c.c[1], c.c[2], c.h[0], c.h[1], c.h[2], c.ry); }
  s.at(0, 0, 0);
  for (const [sx, sz] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { if (!mdl) { ms.tube('r_galv', [leg(sx, sz, -0.3), leg(sx, sz, TH)], 0.07, 4); ms.box('r_concrete', sx * B, 0.1, sz * B, 0.6, 0.4, 0.6); } s.col(sx * B, 1, sz * B, 0.12, 1, 0.12); }
  if (!mdl) for (let h = 0.6; h < TH; h += 3.5) {
    const h2 = Math.min(TH, h + 3.5);
    for (const [a, b] of [[[-1, -1], [1, -1]], [[1, -1], [1, 1]], [[1, 1], [-1, 1]], [[-1, 1], [-1, -1]]] as [number, number][][]) {
      ms.tube('r_galv', [leg(a[0], a[1], h), leg(b[0], b[1], h)], 0.035, 3);
      ms.tube('r_galv', [leg(a[0], a[1], h), leg(b[0], b[1], h2)], 0.025, 3);
    }
  }
  if (!mdl) for (let k = 0; k < Math.ceil(TH / 2); k++) {
    const y0 = k * 2.0, sx = k % 2 ? 1 : -1;
    ms.box('r_deck', 0, y0 + 2.0, sx * 0.55, 1.4, 0.06, 0.8);
    for (let st = 0; st < 8; st++) ms.box('r_galv', -0.55 + (st / 8) * 1.1 * (k % 2 ? -1 : 1) + (k % 2 ? 1.1 : 0) - (k % 2 ? 0.55 : 0), y0 + st * 0.25, sx * 0.55, 0.14, 0.04, 0.7);
  }
  // the cab: 3 x 3 m, windows all round, a hip roof
  const CY = TH, CW = 3.2;
  if (!mdl) ms.box('r_deck', 0, CY, 0, CW + 0.4, 0.14, CW + 0.4);
  for (const [r, i] of [[0, 0], [Math.PI / 2, 1], [Math.PI, 2], [-Math.PI / 2, 3]] as [number, number][]) {
    const [wx, wz] = s.sub(0, 0, r, 0, CW / 2);
    s.at(wx, CY, wz, r);
    if (!mdl) {
      ms.wall('r_siding_green', -CW / 2, CW / 2, 0.07, 1.0, 0, []);
      ms.wall('r_siding_green', -CW / 2, CW / 2, 0.07, 1.0, -0.06, [], true);
      ms.box('r_white', 0, 1.0, 0.02, CW, 0.06, 0.08);
      ms.box('r_white', 0, 2.2, 0.02, CW, 0.08, 0.08);
      for (let k = 0; k <= 3; k++) ms.box('r_white', -CW / 2 + (k * CW) / 3, 1.6, 0.02, 0.06, 1.2, 0.06);
      ms.quad('r_glass', V(-CW / 2, 1.03, 0), V(CW / 2, 1.03, 0), V(CW / 2, 2.17, 0), V(-CW / 2, 2.17, 0), [0, 0], true);
      if (i === 2) ms.quad('r_glass', V(CW / 2, 1.03, -0.01), V(-CW / 2, 1.03, -0.01), V(-CW / 2, 2.17, -0.01), V(CW / 2, 2.17, -0.01), [0, 0], true);
      // the roof facet over this side
      s.at(0, CY, 0, r);
      ms.quadN('r_corr_grey', V(-CW / 2 - 0.4, 2.25, CW / 2 + 0.4), V(CW / 2 + 0.4, 2.25, CW / 2 + 0.4), V(0.001, 3.1, 0.001), V(-0.001, 3.1, 0.001), V(0, 1, 1));
    }
    const [cx, cz] = s.sub(0, 0, r, 0, CW / 2);
    s.col(cx, CY + 0.6, cz, CW / 2, 0.55, 0.05, r);
  }
  // the fire finder on its pedestal in the middle
  s.at(0, CY, 0);
  if (!mdl) { ms.box('r_planks', 0, 0.55, 0, 0.5, 1.0, 0.5); ms.box('r_brass', 0, 1.08, 0, 0.8, 0.04, 0.8); }
  const finder = part((m) => { m.box('r_brass', 0, 0.05, 0, 0.7, 0.04, 0.05); m.box('r_brass', -0.33, 0.14, 0, 0.03, 0.16, 0.03); m.box('r_brass', 0.33, 0.14, 0, 0.03, 0.16, 0.03); }, 'finder');
  s.put(finder, 0, CY + 1.1, 0);
  registerInteractable(finder, {
    kind: 'custom', reach: 2.4, label: () => 'Sight the fire finder',
    use: (ctx) => {
      audio.play('creak', { pos: ctx.point, vol: 0.4, rate: 1.6 });
      finder.rotation.y += 0.6;
      say(pick(['Azimuth 247: Lac des Brumes, flat as a plate, mist in the bays.', 'Azimuth 095: the old burn. No smoke today.', 'Azimuth 180: Grosnez, the church steeple, a truck on the highway.', 'Azimuth 300: a shape in the middle of the lake. Gone when I look again.']), 5);
      if (!g.flags.has('r11:tower')) g.flags.add('r11:tower');
    },
  });
  s.col(0, CY + 0.5, 0, 0.3, 0.5, 0.3);
  s.col(0, CY - 0.05, 0, CW / 2 + 0.2, 0.08, CW / 2 + 0.2);
  T.note(s, g, 0, CY + 0.72, -0.26, Math.PI, 'TOWER LOG', ['Sep 22 clear. Nil.', 'Sep 23 fog till 11.', 'Sep 24 SAW IT AGAIN', '(J.B., relief)'], { color: '#ece4cf', hand: true });
  T.pin(s, g, 0.2, CY + 1.05, 0.255, 0, 'tower');
  T.bell(s, -1.2, CY + 2.15, 1.2, 0, { label: 'Ring the alarm bell' });
  // the climb (a teleport up the stairs and down again)
  const foot = new THREE.Mesh(new THREE.BoxGeometry(1.4, 2.4, 1.4), new THREE.MeshBasicMaterial({ visible: false }));
  s.put(foot, 0, 1.2, 0);
  const hatch = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.3, 0.9), new THREE.MeshBasicMaterial({ visible: false }));
  if (mdl) s.put(hatch, 0.03, CY + 0.15, -0.45); else s.put(hatch, 1.0, CY + 0.15, -1.0); // r12-buildings: over the model's trap opening
  const climb = (up: boolean) => {
    const p = up ? s.w(0.8, CY + 0.1, 0.8) : s.w(0, 0, B + 1.8);
    audio.play('foot_land_wood', { pos: p, vol: 0.7 });
    g.player.teleport(p.x, up ? p.y : null, p.z, g.player.yaw);
    if (up && !g.flags.has('r11:tower_up')) { g.flags.add('r11:tower_up'); say('A hundred and twelve steps. The whole reserve laid out like a map, and the lake, white with mist.', 5); }
  };
  registerInteractable(foot, { kind: 'custom', reach: 3, label: () => 'Climb the fire tower', use: () => climb(true) });
  registerInteractable(hatch, { kind: 'custom', reach: 2.6, label: () => 'Climb down', use: () => climb(false) });
  return s;
}

// ================================================================================================ campground
function campground(g: G): Site[] {
  const out: Site[] = [];
  const C = RESERVE_SPOTS.comfort;
  const s = new Site('campground', C.x, C.z, 380).frame(C.x, H(C.x, C.z), C.z, C.rot);
  out.push(s);
  // the comfort station: concrete block, two doors, a pump and a bulletin board
  const cs = gable(s, { x: 0, z: 0, w: 6, d: 4, e: 2.6, pitch: 0.35, wall: 'r_concrete', trim: 'r_signbrown', roof: 'r_corr_iron', found: 0.2, foundMat: 'r_concrete', open: [{ side: 'f', x: -1.5, door: true }, { side: 'f', x: 1.5, door: true }, { side: 'l', x: 0, y0: 1.7, h: 0.4 }, { side: 'r', x: 0, y0: 1.7, h: 0.4 }], interior: 'empty', model: 'comfort' }); // r12-buildings: model
  const msgs = ['"OCCUPIED," says somebody inside. Then, quieter: "is it still out there?"', 'Locked. A paper on the door: OUT OF ORDER. USE THE OUTHOUSE. SORRY. — M.'];
  cs.doors.forEach((d, i) => T.door(s, d, { mat: 'r_signbrown', locked: () => true, lockedSay: () => msgs[i] }));
  T.pump(s, g, 4.5, 2.5, Math.PI);
  sign(s, { x: -4.6, z: 2.4, y: 1.5, w: 1.8, h: 1.2, posts: 2, roof: true, board: 'r_plywood', // r12-fonts: plain, papers and flyers
    prints: [{ key: 'fl_bingo', x: -0.75, y: 0, w: 0.24, rz: 0.03 }, { key: 'fl_dance', x: 0.75, y: 0.02, w: 0.24, rz: -0.025 }, { key: 'fl_derby', x: -0.25, y: -0.38, w: 0.24, rz: -0.02 },
      { key: 'fl_puppies', x: 0.25, y: -0.4, w: 0.22, rz: 0.04 }, { key: 'fl_card1', x: -0.2, y: 0.42, w: 0.12, rz: -0.05 }, { key: 'fl_card2', x: 0.35, y: 0.43, w: 0.12, rz: 0.04 }] });
  T.note(s, g, -5.1, 1.6, 2.47, 0, 'QUIET HOURS', ['11 PM to 7 AM.', 'This means YOU', 'site 6.'], { color: '#f0ebe0' });
  T.note(s, g, -4.6, 1.55, 2.47, 0, 'WHO TOOK', ['my green cooler', 'from site 2?', 'Not funny. — Doug'], { color: '#f4e9a8', hand: true });
  T.note(s, g, -4.1, 1.62, 2.47, 0, 'FISH FRY', ['Saturday, site 4.', 'Bring a plate.', 'Jojo is cooking', '(supervised)'], { color: '#e8f0e0', hand: true });
  T.woodpile(s, g, 0, -3.6, Math.PI, { honour: true });
  // a swing set behind it
  { const sx = -1, sz = -7.5; for (const k of [-1.4, 1.4]) { logAB(s, s.w(sx + k, 0, sz - 0.9).setY(H(...xz(s, sx + k, sz - 0.9))), s.w(sx + k, 2.4, sz), 0.06, 'r_galv'); logAB(s, s.w(sx + k, 0, sz + 0.9).setY(H(...xz(s, sx + k, sz + 0.9))), s.w(sx + k, 2.4, sz), 0.06, 'r_galv'); } logAB(s, s.w(sx - 1.5, 2.4, sz).setY(s.o.y + s.gy(sx, sz) + 2.4), s.w(sx + 1.5, 2.4, sz).setY(s.o.y + s.gy(sx, sz) + 2.4), 0.05, 'r_galv');
    T.swing(s, sx - 0.6, 2.4, sz, Math.PI / 2); T.swing(s, sx + 0.6, 2.4, sz, Math.PI / 2, true); }
  // the outhouse
  { const ox = 7.5, oz = -2.5;
    // r12-buildings: the model stands on the ground under it (the old shell stood on the frame's y = 0, half sunk on the slope)
    const oy = hasBuilding('outhouse') ? s.gy(ox, oz) : 0;
    const oh = gable(s, { x: ox, z: oz, ry: -Math.PI / 2, w: 1.3, d: 1.3, e: oy + 2.2, shed: true, wall: 'r_rough', trim: 'r_planks', roof: 'r_corr', found: oy + 0.1, open: [{ side: 'f', x: 0, door: true, w: 0.75, h: 1.85 }], noCol: true, model: 'outhouse', modelY: oy }); // r12-buildings: model
    T.door(s, oh.doors[0], { moon: true });
    // a walk-in outhouse: walls as colliders, a bench seat inside
    for (const [lx, lz, hx, hz] of [[0, -0.65, 0.65, 0.04], [-0.65, 0, 0.04, 0.65], [0.65, 0, 0.04, 0.65]] as number[][]) { const [cx, cz] = s.sub(ox, oz, -Math.PI / 2, lx, lz); s.col(cx, s.gy(ox, oz) + 1.1, cz, hx, 1.1, hz, -Math.PI / 2); }
    s.at(...xz0(s, ox, oz, -Math.PI / 2, 0, -0.35), -Math.PI / 2); s.ms.box('r_planks', 0, s.gy(ox, oz) + 0.45, 0, 1.2, 0.05, 0.55); s.ms.box('r_rough', 0, s.gy(ox, oz) + 0.22, 0.26, 1.2, 0.45, 0.03);
    s.ms.box('r_black', 0, s.gy(ox, oz) + 0.476, 0, 0.3, 0.004, 0.25);
    s.ms.wall('r_rough', -0.64, 0.64, s.gy(ox, oz) + 0.1, oy + 2.2, -0.29, [], false);
    s.room(ox, oz, -Math.PI / 2, 0.6, 0.6, oy + 2.3); // r12-buildings: oy
    const [nx, nz] = s.sub(ox, oz, -Math.PI / 2, 0.3, -0.27);
    T.note(s, g, nx, s.gy(ox, oz) + 1.5, nz, -Math.PI / 2, 'CARVED', ['N. WAS HERE 1987', 'NESSIE IS REAL', 'no she isnt', 'SHE IS'], { color: '#b89870', hand: true });
  }
  // the lane entrance: the campground sign and the self-registration post
  const lane = ROADS.find((r) => r.id === 'camp_lane')!;
  const l0 = lane.pts[3], l1 = lane.pts[7];
  {
    const rot = Math.atan2(l1.x - l0.x, l1.z - l0.z);
    const e = new Site('campsign', l0.x, l0.z, 300).frame(l0.x, l0.h, l0.z, rot);
    T.selfReg(e, g, 3.2, 1.5, -Math.PI / 2);
    out.push(e);
  }
  // the numbered sites
  CAMP_SITES.forEach((c, i) => {
    const st = new Site(`site${c.n}`, c.x, c.z, 260).frame(c.x, H(c.x, c.z), c.z, c.rot);
    out.push(st);
    // a gravel pad, the numbered post at the lane, a table, a fire ring
    const pad: [number, number][] = [];
    for (let k = 0; k < 10; k++) { const a = (k / 10) * Math.PI * 2; const [x, z] = [Math.cos(a) * 3.4, Math.sin(a) * 3.0]; const w = st.w(x, 0, z); pad.push([w.x, w.z]); }
    st.ms.groundPoly('r_gravel', pad, H, 0.035);
    sign(st, { x: 0.8, z: 4.6, y: 0.75, w: 0.36, h: 0.36, posts: 1, board: 'r_signbrown', ppm: 90, spec: { lines: [{ text: String(c.n), face: 'big', s: 2 }] } });
    picnicTable(st, -1.2, 0.4, 0.3 + i);
    if (i === 1 || i === 4) T.lightableFire(st, g, 1.6, -1.2); else fireRing(st, 1.6, -1.2);
    stump(st, 2.8, -0.2, 0.22, 0.42); stump(st, 0.6, -2.3, 0.24, 0.4);
    if (i % 3 === 0 && i !== 3) tent(st, -0.5, -2.2, 0.4 + i, ['r_canvas_orange', 'r_canvas_blue', 'r_canvas_green'][i % 3]); // r12-buildings: not through the trailer
    if (i === 3) trailer(st, g, -2.2, -2.2, 0.5);
    if (i % 2 === 0) T.cooler(st, g, -2.6, 1.4, 0.8 + i, i === 2 ? 'r_canvas_green' : 'r_red');
    if (i === 5) { T.clutter(st, g, 'kettle', 2.0, 0.3); T.clutter(st, g, 'jerry', -2.9, -1.0); }
    if (i === 6) { T.clutter(st, g, 'bucket', 0.3, 1.8); T.radio(st, -1.25, st.gy(-1.2, 0.4) + 0.79, 0.4, 0.3 + i); }
    if (i === 7) T.trailCam(st, g, 3.8, 2.8, -2.4, ['A raccoon in the cooler.', 'Doug in his underwear at 2 AM.', 'Fog. Fog. Fog. Something tall in the fog, by the water.', 'A moose, very close, very wet.']);
    if (i === 0) T.pin(st, g, 0.8, 1.09, 4.53, 0, 'brumes');
  });
  for (const o of out) if (o !== s) s.absorb(o); // one merged mesh for the whole campground
  return out;
}
const xz = (s: Site, lx: number, lz: number): [number, number] => { const p = s.w(lx, 0, lz); return [p.x, p.z]; };
const xz0 = (s: Site, ox: number, oz: number, ry: number, lx: number, lz: number): [number, number, number] => { const [x, z] = s.sub(ox, oz, ry, lx, lz); return [x, 0, z]; };

/** an A-frame canvas tent with a ridge pole (14 tris + poles) */
function tent(s: Site, x: number, z: number, ry: number, mat: string): void {
  const y = s.gy(x, z);
  s.at(x, y, z, ry);
  const W = 1.1, Hh = 1.3, D = 2.2;
  for (const sx of [-1, 1]) s.ms.quadN(mat, V(sx * W, 0.02, -D / 2), V(sx * W, 0.02, D / 2), V(0, Hh, D / 2), V(0, Hh, -D / 2), V(sx, 1, 0));
  s.ms.tri(mat, V(-W, 0.02, -D / 2), V(0, Hh, -D / 2), V(W, 0.02, -D / 2), [0, 0], [0.5, 1], [1, 0]);
  s.ms.tri(mat, V(-W, 0.02, D / 2), V(-0.25, 0.02, D / 2), V(0, Hh, D / 2), [0, 0], [0.3, 0], [0.5, 1]);
  s.ms.tri(mat, V(0.25, 0.02, D / 2), V(W, 0.02, D / 2), V(0, Hh, D / 2), [0.7, 0], [1, 0], [0.5, 1]);
  s.ms.tri('r_black', V(-0.25, 0.02, D / 2 - 0.02), V(0.25, 0.02, D / 2 - 0.02), V(0, Hh * 0.8, D / 2 - 0.02), [0, 0], [1, 0], [0.5, 1]);
  s.ms.tube('r_iron', [V(0, 0, D / 2 + 0.05), V(0, Hh + 0.08, D / 2 + 0.05)], 0.015, 3);
  const [cx, cz] = s.sub(x, z, ry, 0, 0);
  s.col(cx, y + 0.5, cz, W * 0.7, 0.5, D / 2, ry);
}

/** Doug and Jojo's little travel trailer (a boler-shaped box with a door that opens) */
function trailer(s: Site, g: G, x: number, z: number, ry: number): void {
  const y = s.gy(x, z) + 0.45;
  const t = gable(s, { x, z, ry, w: 2.2, d: 4.0, e: y + 1.9, pitch: 0.12, wall: 'r_whiteplanks', trim: 'r_red', roof: 'r_galv', found: y, foundMat: 'r_black', open: [{ side: 'r', x: 0.6, door: true, w: 0.7, h: 1.7 }, { side: 'f', x: 0, w: 1.4, h: 0.6, y0: 0.9 }, { side: 'l', x: 0, w: 1.6, h: 0.6, y0: 0.8 }], interior: 'house', seed: 5, model: 'trailer', modelY: y - 0.45 }); // r12-buildings: the canned-ham trailer model
  T.door(s, t.doors[0], { mat: 'r_whiteplanks', locked: () => true, lockedSay: () => pick(['"DAD! Someone\'s knocking!" — "Tell them we gave at the office!"', 'A kid\'s voice through the door: "Are you the lake monster? Say the password."']) });
  if (hasBuilding('trailer')) return; // r12-buildings: the model has its own wheels, tongue, jack and trim
  // wheels and the hitch
  for (const sx of [-1, 1]) { s.at(...xz0(s, x, z, ry, sx * 1.12, 0), ry); s.ms.box('rubber', 0, s.gy(x, z) + 0.3, 0, 0.18, 0.6, 0.6); }
  s.at(...xz0(s, x, z, ry, 0, 2.6), ry); s.ms.box('r_iron', 0, s.gy(x, z) + 0.45, 0, 0.1, 0.1, 1.4); s.ms.box('r_iron', 0, s.gy(x, z) + 0.25, 0.65, 0.06, 0.45, 0.06);
  s.at(...xz0(s, x, z, ry, 0, 0), ry); s.ms.box('r_red', 0, y + 0.9, 2.005, 2.2, 0.18, 0.02, { skip: 'k' });
}

// ================================================================================================ homes on the highway
interface Home { key: 'homeMarcel' | 'homeLucien' | 'homeHollis' | 'homeGagnon'; name: string; wall: string; trim: string; roof: string; knock: string[]; mail: string[] }
const HOMES: Home[] = [
  { key: 'homeMarcel', name: 'Marcel', wall: 'r_logwall', trim: 'r_signbrown', roof: 'r_corr', knock: ['Nobody. Marcel spends his days at the lake.', 'A dog barks once inside, then thinks better of it.'], mail: ['A pension cheque and a seed catalogue, 1994.', 'A postcard from Sudbury: "Your brother says hi. — Your brother."'] },
  { key: 'homeLucien', name: 'Lucien', wall: 'r_siding_yellow', trim: 'r_white', roof: 'shingles', knock: ['Bannock smell through the door. Nobody home: he\'s on Gérard\'s porch.', 'A cat in the window looks at me with contempt.'], mail: ['A recipe clipped from the Gazette: "Bannock for a crowd."', 'A letter from the Legion: "Re: the bingo incident."'] },
  { key: 'homeHollis', name: 'Hollis', wall: 'r_siding_blue', trim: 'r_white', roof: 'r_corr_iron', knock: ['No answer. Hollis is down at the lake, like always.', 'Someone has written FISHING on a paper plate and taped it to the door.'], mail: ['A bait-and-tackle flyer: "NIGHTCRAWLERS. FRESH."', 'A brown envelope: "FINAL NOTICE." Unopened, three times over.'] },
  { key: 'homeGagnon', name: 'Gagnon', wall: 'r_siding_red', trim: 'r_white', roof: 'shingles', knock: ['"Not today!" says somebody inside. It sounds like a television.', 'The curtain twitches. Nobody comes.'], mail: ['A hunting licence renewal for D. Gagnon.', 'The Grosnez Gazette: "MOTEL GUEST SWEARS SHE SAW IT." Page six.'] },
];
function homes(g: G): Site[] {
  return HOMES.map((h, i) => {
    const P = SPOTS[h.key], y = H(P.x, P.z);
    const n = nearestOn('highway', P.x, P.z);
    const rot = face(P.x, P.z, n.x, n.z);
    const s = new Site(h.key, P.x, P.z, 360).frame(P.x, y, P.z, rot);
    const b = gable(s, {
      x: 0, z: -1.5, w: 7, d: 6.5, e: 2.8, pitch: 0.7, wall: h.wall, trim: h.trim, roof: h.roof, found: 0.6, porch: 1.8, chimney: [-2.2, -2.5],
      open: [{ side: 'f', x: 1.2, door: true }, { side: 'f', x: -1.6, w: 1.3 }, { side: 'l', x: -1 }, { side: 'l', x: 1.4 }, { side: 'r', x: 0 }, { side: 'b', x: -1.5 }, { side: 'b', x: 1.6 }], interior: 'house', seed: i,
      model: 'home_' + h.key.slice(4).toLowerCase(), // r12-buildings: home_marcel, home_lucien, ...
    });
    T.door(s, b.doors[0], { mat: h.trim === 'r_white' ? 'door_wood' : 'r_planks', locked: () => true, lockedSay: () => pick(h.knock) });
    // the driveway out to the highway and the mailbox at its end
    const dw = [s.w(1.2, 0, 2), V(n.x, 0, n.z)];
    s.ms.ribbon('r_gravel', [[dw[0].x, dw[0].z], [(dw[0].x * 2 + dw[1].x) / 3, (dw[0].z * 2 + dw[1].z) / 3], [(dw[0].x + dw[1].x * 2) / 3, (dw[0].z + dw[1].z * 2) / 3], [dw[1].x, dw[1].z]], -1.4, 1.4, H, 0.04);
    const dist = Math.hypot(n.x - P.x, n.z - P.z);
    T.mailbox(s, g, 3.2, Math.max(6, dist - 4.5), 0, h.name, h.mail);
    T.woodpile(s, g, -4.8, -1.5, Math.PI / 2);
    picnicTable(s, 4.2, -3.5, 0.4 + i);
    if (i === 0) { stump(s, 4.5, 2.5, 0.35, 0.5); T.huntingStand(s, g, -9, -9, 0.6); T.windChime(s, -1.6, 2.35, 2.2); }
    if (i === 1) { T.birdFeeder(s, g, 4.8, 1.8); fence(s, [xz(s, 3, -6), xz(s, 7, -6), xz(s, 7, -9), xz(s, 3, -9), xz(s, 3, -6)], { mat: 'r_planks', rails: 2, h: 0.9 }); T.windChime(s, 2.6, 2.35, 2.25); }
    if (i === 2) { T.birdhouse(s, g, -4.2, s.gy(-4.2, 3) + 2.2, 3, 0, 'Tree swallows nested here. Hollis has written "1992-" on the roof and never filled in the rest.'); post(s, -4.2, 3, 2.3, 0.1); boatOnStands(s, 4.5, 1.5, 0.3); }
    if (i === 3) { T.clutter(s, g, 'jerry', 3.5, 0.2); T.trailCam(s, g, -6, -7, 0.8, ['A deer.', 'The same deer.', 'Mr. Gagnon in a bathrobe, waving at the camera.', 'Something on two legs at the treeline, 3:12 AM. Blurred.']); tyreSwing(s, g, -5, 3.5); }
    if (i === 1) T.pin(s, g, 3.2 + 0.112, s.gy(3.2, Math.max(6, dist - 4.5)) + 1.05, Math.max(6, dist - 4.5), Math.PI / 2, 'motel');
    return s;
  });
}
function boatOnStands(s: Site, x: number, z: number, ry: number): void {
  const y = s.gy(x, z) + 0.5;
  s.at(x, y, z, ry);
  for (const sz of [-1, 1]) { s.ms.box('r_planks', -0.5, -0.25, sz * 1.0, 0.1, 0.5, 0.1); s.ms.box('r_planks', 0.5, -0.25, sz * 1.0, 0.1, 0.5, 0.1); s.ms.box('r_planks', 0, 0, sz * 1.0, 1.2, 0.08, 0.12); }
  // an upturned aluminium hull
  for (const sx of [-1, 1]) s.ms.quadN('r_galv', V(sx * 0.65, 0.05, -1.8), V(sx * 0.65, 0.05, 1.6), V(sx * 0.3, 0.45, 1.4), V(sx * 0.3, 0.45, -1.7), V(sx, 0.5, 0));
  s.ms.quadN('r_galv', V(-0.3, 0.45, -1.7), V(0.3, 0.45, -1.7), V(0.3, 0.45, 1.4), V(-0.3, 0.45, 1.4), V(0, 1, 0));
  s.ms.quadN('r_galv', V(-0.65, 0.05, 1.6), V(0.65, 0.05, 1.6), V(0.3, 0.45, 1.4), V(-0.3, 0.45, 1.4), V(0, 0.3, 1));
  const [cx, cz] = s.sub(x, z, ry, 0, 0);
  s.col(cx, y, cz, 0.65, 0.45, 1.8, ry);
}
function tyreSwing(s: Site, g: G, x: number, z: number): void {
  const y = s.gy(x, z);
  // an old maple, its crown long gone: a tapering trunk, the swing branch, a few snapped stubs
  const at = (lx: number, ly: number, lz: number) => s.w(lx, 0, lz).setY(s.o.y + y + ly);
  logAB(s, at(x, -0.4, z - 0.6), at(x, 3.8, z - 0.6), 0.28, 'r_logs');
  logAB(s, at(x, 3.8, z - 0.6), at(x + 0.15, 6.4, z - 0.7), 0.19, 'r_logs');
  logAB(s, at(x, 3.5, z - 0.6), at(x, 3.95, z + 1.3), 0.11, 'r_logs');
  logAB(s, at(x, 4.9, z - 0.6), at(x - 1.1, 5.6, z - 0.9), 0.08, 'r_logs');
  logAB(s, at(x + 0.1, 5.6, z - 0.65), at(x + 0.9, 6.3, z - 0.2), 0.07, 'r_logs');
  const [cx, cz] = s.sub(0, 0, 0, x, z - 0.6);
  s.col(cx, y + 3, cz, 0.25, 3, 0.25);
  T.swing(s, x, 3.6, z + 0.7, 0, true);
  void g;
}

// ================================================================================================ Esko's trapper cabin
function esko(g: G): Site {
  const P = RESERVE_SPOTS.esko, y = H(P.x, P.z);
  const s = new Site('esko', P.x, P.z, 330).frame(P.x, y, P.z, P.rot);
  const b = gable(s, { x: 0, z: 0, w: 4.6, d: 4.0, e: 2.3, shed: true, wall: 'r_logwall', trim: 'r_rough', roof: 'r_shakes_grey', found: 0.35, open: [{ side: 'f', x: -0.9, door: true, w: 0.8, h: 1.8 }, { side: 'f', x: 1.1, w: 0.7, h: 0.6, y0: 1.0 }, { side: 'l', x: 0, w: 0.5, h: 0.5, y0: 1.1 }], interior: 'empty', chimney: [1.6, -1.4], model: 'esko' }); // r12-buildings: model
  T.door(s, b.doors[0], { mat: 'r_rough', locked: () => true, lockedSay: () => pick(['Nobody. A note nailed up: "ON THE LINE. DON\'T TOUCH THE SETS. — E."', 'A smell of smoked fish and wet wool. Nobody home.']) });
  // pelt stretchers on the wall, a drying rack, a canoe on sawhorses, the woodpile, a chopping block
  s.at(0, 0, 0);
  // r12-buildings: the stretchers stand clear of the round logs (x -2.36)
  for (let k = 0; k < 3; k++) { s.at(-2.36, 0, -0.9 + k * 0.7, -Math.PI / 2); s.ms.tri('r_planks', V(-0.22, 0.8, 0.02), V(0.22, 0.8, 0.02), V(0, 1.9, 0.02), [0, 0], [1, 0], [0.5, 1]); }
  for (const sx of [-1, 1]) logAB(s, s.w(3.6 + sx * 0.8, 0, 1.5).setY(s.o.y + s.gy(3.6 + sx * 0.8, 1.5) - 0.2), s.w(3.6 + sx * 0.8, 1.7, 1.5).setY(s.o.y + s.gy(3.6, 1.5) + 1.7), 0.05, 'r_bark');
  logAB(s, s.w(2.6, 1.6, 1.5).setY(s.o.y + s.gy(3.6, 1.5) + 1.6), s.w(4.6, 1.6, 1.5).setY(s.o.y + s.gy(3.6, 1.5) + 1.6), 0.04, 'r_bark');
  for (let k = 0; k < 4; k++) { s.at(3.0 + k * 0.4, s.gy(3.6, 1.5) + 1.25, 1.5); s.ms.box('r_red', 0, 0, 0, 0.06, 0.45, 0.14); }
  canoeOnHorses(s, -3.5, 3.0, 0.4);
  T.woodpile(s, g, 2.0, -3.2, 0);
  stump(s, 2.6, 2.6, 0.32, 0.5);
  T.trailCam(s, g, -4.0, -3.0, 2.2, ['A marten at the bait.', 'Esko, holding up a fish to the camera, unsmiling.', 'The lake at dawn. Something long breaks the surface, far out. Next frame: nothing.']);
  T.pin(s, g, -0.2, 1.3, 2.04, 0, 'esko');
  T.lightableFire(s, g, 0.5, 3.6);
  return s;
}
function canoeOnHorses(s: Site, x: number, z: number, ry: number): void {
  const y = s.gy(x, z) + 0.75;
  s.at(x, y, z, ry);
  for (const sz of [-1, 1]) for (const sx of [-1, 1]) s.ms.tube('r_planks', [V(sx * 0.4, -0.78, sz * 1.1), V(0, 0, sz * 1.1)], 0.04, 3);
  for (const sz of [-1, 1]) s.ms.box('r_planks', 0, 0, sz * 1.1, 0.9, 0.08, 0.1);
  // upturned canoe: a faceted hull, pointed ends
  const L = 2.4, Wd = 0.42;
  for (const sx of [-1, 1]) {
    s.ms.quadN('r_signgreen', V(sx * Wd, 0.06, -L * 0.7), V(sx * Wd, 0.06, L * 0.7), V(sx * Wd * 0.6, 0.34, L * 0.6), V(sx * Wd * 0.6, 0.34, -L * 0.6), V(sx, 0.4, 0));
    for (const sz of [-1, 1]) {
      s.ms.quadN('r_signgreen', V(sx * Wd, 0.06, sz * L * 0.7), V(0, 0.12, sz * L), V(0, 0.3, sz * L * 0.95), V(sx * Wd * 0.6, 0.34, sz * L * 0.6), V(sx, 0.3, sz));
    }
  }
  s.ms.quadN('r_signgreen', V(-Wd * 0.6, 0.34, -L * 0.6), V(Wd * 0.6, 0.34, -L * 0.6), V(Wd * 0.6, 0.34, L * 0.6), V(-Wd * 0.6, 0.34, L * 0.6), V(0, 1, 0));
  const [cx, cz] = s.sub(x, z, ry, 0, 0);
  s.col(cx, y - 0.2, cz, 0.45, 0.6, 1.4, ry);
}

// ================================================================================================ Motel du Huard
function motel(g: G): Site {
  const P = SPOTS.motel, y = H(P.x, P.z);
  const s = new Site('motel', P.x, P.z, 420).frame(P.x, y, P.z, P.rot ?? Math.PI);
  // the strip: six rooms and the office, a long low gable, a covered walk along the front
  const W = 26, D = 7, E = 2.9;
  const open: { side: 'f' | 'b' | 'l' | 'r'; x: number; door?: boolean; w?: number; y0?: number; h?: number }[] = [];
  for (let k = 0; k < 6; k++) { const x = -W / 2 + 2.2 + k * 3.4; open.push({ side: 'f', x, door: true }, { side: 'f', x: x + 1.4, w: 1.1, y0: 1.0, h: 1.0 }); }
  open.push({ side: 'f', x: W / 2 - 3.2, door: true }, { side: 'f', x: W / 2 - 1.4, w: 1.8, y0: 0.8, h: 1.3 }, { side: 'r', x: 0, w: 1.4 });
  const b = gable(s, { x: 0, z: -2, w: W, d: D, e: E, pitch: 0.28, wall: 'r_siding_brown', trim: 'r_white', roof: 'shingles', found: 0.3, porch: 2.0, open, interior: 'house', seed: 7, model: 'motel' }); // r12-buildings: model
  const ROOM = ['Nobody answers. A television laughs at something.', '"Housekeeping is TUESDAYS," says a woman\'s voice.', 'Snoring. Heavy, contented snoring.', 'A man\'s voice: "If you\'re the guy about the boat, it\'s not for sale."', 'Silence. The doorknob is cold and wet.', 'Room 6. Empty, and the door is locked anyway.'];
  b.doors.forEach((d, k) => {
    if (k < 6) T.door(s, d, { mat: k === 4 ? 'r_bluemetal' : 'r_signgreen', locked: () => true, lockedSay: () => ROOM[k] });
    else T.door(s, d, { mat: 'door_wood', locked: () => true, lockedSay: () => (g.hour > 7 && g.hour < 22 ? '"Ring the bell, honey, I\'m in the back," calls Thérèse.' : 'CLOSED. Ring for the night manager. (There is no night manager.)') });
  });
  for (let k = 0; k < 6; k++) {
    const x = -W / 2 + 2.2 + k * 3.4;
    sign(s, { x, z: 1.52, y: 2.55 + 0.3, w: 0.3, h: 0.3, posts: 0, board: 'r_brass', ppm: 100, spec: { ink: '#1a1410', lines: [{ text: String(k + 1), face: 'big', s: 1 }] } });
    // a chair by each door
    s.at(x + 1.0, 0.3, 2.6, 0.3 * (k % 2 ? 1 : -1)); s.ms.box('r_red', 0, 0.42, 0, 0.5, 0.05, 0.5); s.ms.box('r_red', 0, 0.75, -0.24, 0.5, 0.6, 0.04);
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) s.ms.box('r_chrome', sx * 0.22, 0.2, sz * 0.22, 0.03, 0.42, 0.03);
  }
  T.bell(s, W / 2 - 1.4, 0.3 + 1.05, 1.62, 0, { snd: 'bell_service', label: 'Ring the service bell', onRing: () => setTimeout(() => say(g.hour > 7 && g.hour < 22 ? '"Coming!" Nobody comes.' : 'Ding. The lake wind answers.'), 1200) });
  T.vending(s, g, W / 2 + 1.1, 1.0, Math.PI / 2, 'Buy a machine coffee ($1.25)', 1.25, 'coffee');
  T.vending(s, g, W / 2 + 1.1, -1.2, Math.PI / 2, 'Buy batteries ($2)', 2, 'batteries');
  T.payphone(s, g, -W / 2 - 1.2, 2.5, -Math.PI / 2);
  // the parking lot and the big roadside sign (lit at night)
  const hw = nearestOn('highway', P.x, P.z), lotZ = Math.max(13, Math.hypot(hw.x - P.x, hw.z - P.z) - 4.5); // out to the highway's shoulder
  const lot: [number, number][] = [[-W / 2 - 1, 3.2], [W / 2 + 2, 3.2], [W / 2 + 2, lotZ], [-W / 2 - 1, lotZ]].map(([x, z]) => { const p = s.w(x, 0, z); return [p.x, p.z] as [number, number]; });
  s.ms.groundPoly('r_gravel', lot, H, 0.04);
  for (let k = 0; k < 6; k++) { s.at(-W / 2 + 2.2 + k * 3.4, s.gy(-W / 2 + 2.2 + k * 3.4, 4.5), 4.5); s.ms.box('r_concrete', 0, 0.08, 0, 1.6, 0.16, 0.22); }
  const sx = -W / 2 + 1, sz = 16;
  const sy = s.gy(sx, sz);
  for (const px of [-1.4, 1.4]) { s.at(sx + px, sy, sz); s.ms.box('r_white', 0, 2.8, 0, 0.18, 5.6, 0.18, { skip: 'b' }); }
  s.col(sx, sy + 3, sz, 1.6, 3, 0.15);
  // r12-fonts: the motel's lit sign: a real picture (Audubon's loon, 1836, public domain) beside the name
  sign(s, { x: sx, z: sz, y: sy + 4.6 - s.gy(sx, sz) + s.gy(sx, sz), w: 3.4, h: 1.9, posts: 0, both: true, board: 'r_signgreen', ppm: 56, glow: 1.4, spec: {
    ink: '#f4e9a8', border: 2, image: { src: 'assets/textures/reserve/motel_loon.jpg', x: 8, y: 8, w: 68, h: 82, frame: '#f4e9a8' },
    lines: [fit('MOTEL', 'sign', 88, 2.6, { y: 22, x: 130 }), fit('du Huard', 'display', 88, 2.2, { y: 46, x: 130 }), fit('TÉLÉ COULEUR · CÂBLE', 'label', 88, 1.1, { y: 65, x: 130, color: '#f0ebe0' }), fit('COMPLET · NO VACANCY', 'sign', 88, 1, { y: 82, x: 130, color: '#ff6a4a' })],
  } });
  T.pin(s, g, W / 2 - 1.0, 0.3 + 1.5, 1.51, 0, 'motel');
  return s;
}

// ================================================================================================ the dump
function dump(g: G): Site {
  const P = SPOTS.dump, y = H(P.x, P.z);
  const n = nearestOn('dump_road', P.x, P.z + 30);
  const rot = face(P.x, P.z, n.x, n.z);
  const s = new Site('dump', P.x, P.z, 360).frame(P.x, y, P.z, rot);
  // chain-link fence round the yard (galvanised posts and a mesh), the gate open
  const R = 18;
  const ring: [number, number][] = [];
  for (let k = 0; k <= 14; k++) { const a = Math.PI / 2 + 0.35 + (k / 14) * (Math.PI * 2 - 0.7); ring.push(xz(s, Math.cos(a) * R, Math.sin(a) * R)); }
  fence(s, ring, { mat: 'r_galv', h: 2.0, rails: 2, gap: 3 });
  // junk mounds (faceted heaps of mixed materials), an old car, a fridge with a door, dumpsters with lids, tyres
  const heap = (hx: number, hz: number, r: number, h: number, mats: string[]) => {
    const yy = s.gy(hx, hz);
    s.at(hx, yy, hz, hx);
    const k = 7;
    for (let i = 0; i < k; i++) {
      const a0 = (i / k) * Math.PI * 2, a1 = ((i + 1) / k) * Math.PI * 2, r0 = r * (0.8 + ((i * 37) % 10) / 25), r1 = r * (0.8 + (((i + 1) * 37) % 10) / 25);
      s.ms.tri(mats[i % mats.length], V(Math.cos(a0) * r0, -0.1, Math.sin(a0) * r0), V(0, h, 0), V(Math.cos(a1) * r1, -0.1, Math.sin(a1) * r1), [0, 0], [1, 2], [2, 0]);
    }
    for (let i = 0; i < 5; i++) { const a = i * 1.7; s.ms.box(mats[(i + 1) % mats.length], Math.cos(a) * r * 0.6, h * 0.35, Math.sin(a) * r * 0.6, 0.5 + (i % 3) * 0.3, 0.3, 0.6, {}); }
    const [cx, cz] = s.sub(0, 0, 0, hx, hz);
    s.col(cx, yy + h * 0.35, cz, r * 0.6, h * 0.35, r * 0.6);
  };
  heap(-6, -4, 4, 2.2, ['r_mud', 'r_rustmetal', 'r_plywood', 'r_canvas_blue']);
  heap(5, -6, 3.5, 1.8, ['r_dirt', 'r_corr', 'r_planks', 'r_paintmetal']);
  heap(-2, -11, 5, 2.8, ['r_mud', 'r_red', 'r_galv', 'r_planks_grey', 'r_canvas_orange']);
  // a rusted-out car body
  { const cx = 8, cz = 4, cy = s.gy(cx, cz); s.at(cx, cy, cz, 0.7); s.ms.box('r_rustmetal', 0, 0.55, 0, 1.7, 0.7, 4.2); s.ms.box('r_rustmetal', 0, 1.15, -0.3, 1.5, 0.5, 2.0); s.ms.box('r_glass', 0, 1.15, 0.71, 1.4, 0.42, 0.02); for (const [wx, wz] of [[-0.85, 1.3], [0.85, 1.3], [-0.85, -1.3], [0.85, -1.3]]) s.ms.box('rubber', wx, 0.3, wz, 0.2, 0.5, 0.5); const [px, pz] = s.sub(0, 0, 0, cx, cz); s.col(px, cy + 0.7, pz, 0.85, 0.7, 2.1, 0.7); }
  // a fridge on its back, door you can open
  { const fx = -8, fz = 5, fy = s.gy(fx, fz); s.at(fx, fy, fz, 0.3); s.ms.box('r_white', 0, 0.35, 0, 0.75, 0.7, 1.7); const [px, pz] = s.sub(0, 0, 0, fx, fz); s.col(px, fy + 0.35, pz, 0.38, 0.35, 0.85, 0.3);
    const [lx, lz] = s.sub(fx, fz, 0.3, 0, -0.85);
    T.lid(s, lx, fy + 0.7, lz, 0.3, 0.75, 1.7, 'r_white', 'Open the old fridge', () => say(pick(['Empty. It smells like 1979.', 'A jar of pickles. Unopened. Very, very green.', 'Somebody has left a note inside: "NOT HERE EITHER."']))); }
  // two dumpsters (the bear's favourite)
  for (const [dx, dz, r] of [[2, 9, 0.1], [-2.5, 9.5, -0.15]] as number[][]) {
    const dy = s.gy(dx, dz);
    s.at(dx, dy, dz, r); s.ms.box('r_greenmetal', 0, 0.65, 0, 1.9, 1.2, 1.1); s.ms.box('r_white', 0, 0.8, 0.56, 1.0, 0.25, 0.01);
    const [px, pz] = s.sub(0, 0, 0, dx, dz); s.col(px, dy + 0.65, pz, 0.95, 0.65, 0.55, r);
    const [lx, lz] = s.sub(dx, dz, r, 0, -0.55);
    T.lid(s, lx, dy + 1.25, lz, r, 1.9, 1.1, 'r_greenmetal', 'Lift the dumpster lid', () => { audio.play('deer_snort', { pos: s.w(dx, dy, dz), vol: 0.5, rate: 0.6 }); say(pick(['Garbage bags, clawed open from the inside out.', 'Something in there grunts. I close it again.', 'Pizza boxes. A lot of pizza boxes. Who orders pizza out here?'])); });
  }
  for (let i = 0; i < 6; i++) { const tx = 10 + (i % 3) * 0.9, tz = -3 + Math.floor(i / 3) * 0.9, ty = s.gy(tx, tz); s.at(tx, ty + 0.1 + (i > 2 ? 0.2 : 0), tz, i); s.ms.box('rubber', 0, 0, 0, 0.7, 0.22, 0.7); }
  // scavenge pile
  const pile = new THREE.Mesh(new THREE.BoxGeometry(3, 1.5, 3), new THREE.MeshBasicMaterial({ visible: false }));
  s.put(pile, 5, s.gy(5, -6) + 0.8, -6);
  registerInteractable(pile, {
    kind: 'custom', reach: 3, label: () => (g.flags.has(`r11:scav:${g.day}`) ? 'Picked over' : 'Scavenge'),
    use: (ctx) => {
      if (g.flags.has(`r11:scav:${g.day}`)) { say('Nothing more worth having today.'); return; }
      g.flags.add(`r11:scav:${g.day}`);
      audio.play('metal_clank', { pos: ctx.point, vol: 0.8 });
      const it = pick(['rope', 'batteries', 'kindling', 'pot', '']);
      if (it) { g.give(it, 1); say(it === 'rope' ? 'A coil of good rope, barely used.' : it === 'batteries' ? 'A pack of D batteries. Some of them might even work.' : it === 'pot' ? 'A dented pot. It\'ll hold water.' : 'Dry kindling from a broken pallet.'); }
      else { g.inv.money = Math.round((g.inv.money + 2.35) * 100) / 100; audio.play('coins', { pos: ctx.point, vol: 0.6 }); say('$2.35 in loose change in a sofa cushion.'); }
    },
  });
  T.pin(s, g, -4 + 0.8, 1.1, R + 0.44, 0, 'dump');
  void WORLD;
  return s;
}

// ================================================================================================ Camp 7 ruins and the forest furniture
/** a ruined 1930s logging camp in the meadow: stone footings, a collapsed bunkhouse, a rusted stove */
function ruins(g: G): Site {
  const x = 118, z = -150, y = H(x, z);
  const s = new Site('ruins', x, z, 300).frame(x, y, z, 0.4);
  // footings and two walls standing, the rest fallen
  // r12-buildings: the modelled ruin (tools/blender/buildings/ruins.py: grey checked round logs, moss, a rotted gap,
  // fieldstone footings, the stove), each part set on the ground where it stands; the old boxes without it
  const mdl = hasBuilding('ruins');
  const part2 = (node: string, x: number, z: number, ry: number) => { const o = buildingPart('ruins', node); if (o) { o.userData.keepFar = true; s.put(o, x, s.gy(x, z), z, ry); } };
  for (let k = 0; k < 6; k++) for (const sx of [-1, 1]) { if (mdl) { part2('pier', sx * 3.5, -5 + k * 2, k * 1.3 + sx); continue; } s.at(sx * 3.5, s.gy(sx * 3.5, -5 + k * 2), -5 + k * 2); s.ms.box('r_fieldstone', 0, 0.15, 0, 0.6, 0.5, 0.6); }
  if (mdl) { part2('wall_b', 0, -5, 0); part2('wall_s', 3.5, -2, Math.PI / 2); } else {
  s.at(0, s.gy(0, -5), -5);
  for (let r = 0; r < 6; r++) s.ms.box('r_logs', 0, 0.35 + r * 0.32, 0, 7.4 - r * 0.6 * (r % 2), 0.3, 0.3);
  s.at(3.5, s.gy(3.5, -2), -2, Math.PI / 2);
  for (let r = 0; r < 4; r++) s.ms.box('r_logs', 0, 0.35 + r * 0.32, 0, 5.5 - r * 1.1, 0.3, 0.3);
  }
  { const [cx, cz] = s.sub(0, 0, 0, 0, -5); s.col(cx, s.gy(0, -5) + 1, cz, 3.7, 1, 0.2); }
  { const [cx, cz] = s.sub(0, 0, 0, 3.5, -2); s.col(cx, s.gy(3.5, -2) + 0.7, cz, 0.2, 0.7, 2.8); }
  for (const [ax, az, bx, bz] of [[-3, 1, 2, 4.5], [-2.5, -1, -3.2, 5], [1, -3, 3.4, 3]]) logAB(s, s.w(ax, 0, az).setY(H(...xz(s, ax, az)) + 0.15), s.w(bx, 0, bz).setY(H(...xz(s, bx, bz)) + 0.2), 0.15, 'r_logs');
  // the stove, rusted through, and its pipe
  if (mdl) part2('stove', -1, -2, 0.3); // r12-buildings
  else { s.at(-1, s.gy(-1, -2), -2, 0.3); s.ms.box('r_rustmetal', 0, 0.35, 0, 0.6, 0.6, 0.9); s.ms.tube('r_rustmetal', [V(0, 0.6, -0.3), V(0, 1.6, -0.3), V(0.5, 1.9, -0.5)], 0.08, 6); }
  T.note(s, g, 0.6, 1.2, -4.84, 0, 'CARVED IN A LOG', ['J.P.G. 1938', 'HE WALKS THE LAKE', 'AT NIGHT', 'DO NOT ANSWER'], { color: '#9a8060', hand: true });
  T.lightableFire(s, g, 0, 2);
  stump(s, 1.2, 3.0, 0.25, 0.42); stump(s, -1.1, 3.1, 0.25, 0.42);
  return s;
}

/** trail furniture: signposts at the junctions, a few hunting stands, trail cams and birdhouses in the bush */
function trails(g: G): Site[] {
  const out: Site[] = [];
  // r12-fonts: the junction signposts are gone (signs cut back to the few a place needs)
  // the bush: stands, cams and birdhouses (positions on dry, clear ground near trails and edges)
  const bush: [string, number, number][] = [['stand_a', 60, 230], ['stand_b', 330, -260], ['cam_a', 40, 255], ['cam_b', 140, 380], ['bh_a', -40, -60], ['bh_b', 250, 30], ['bh_c', -150, -330]];
  for (const [id, x, z] of bush) {
    const s = new Site(id, x, z, 200).frame(x, H(x, z), z, (x * 0.37) % 6);
    if (id.startsWith('stand')) T.huntingStand(s, g, 0, 0, 0);
    else if (id.startsWith('cam')) { s.at(0, 0, 0); s.ms.tube('r_bark', [V(0, -0.3, -0.2), V(0.1, 9, -0.2)], 0.2, 7); s.col(0, 3, -0.2, 0.2, 3, 0.2); T.trailCam(s, g, 0, 0.02, 0, id === 'cam_a' ? ['A doe and twins.', 'A black bear, sniffing the camera.', 'The Hunter, giving it the finger.', 'Nothing. Then a hand, very long, over the lens.'] : ['Fog.', 'A great horned owl, wings out.', 'Two eyes, high up, green in the infrared. Much too high up.']); }
    else { s.at(0, 0, 0); s.ms.tube('r_bark', [V(0, -0.3, -0.25), V(0.1, 9, -0.25)], 0.22, 7); s.col(0, 3, -0.25, 0.22, 3, 0.22); T.birdhouse(s, g, 0, 2.4, -0.02, 0, id === 'bh_a' ? 'Empty. A wad of moss and one blue feather.' : id === 'bh_b' ? 'A flying squirrel, asleep, very annoyed.' : 'Somebody has stuffed a note in: "RAY - MEET AT THE TOWER." Old, gone soft.'); }
    out.push(s);
  }
  return out;
}

export function buildSites(g: G): Site[] {
  return [gate(g), ranger(g), tower(g), ...campground(g), ...homes(g), esko(g), motel(g), dump(g), ruins(g), ...trails(g)];
}
void roadInfo; void bench; void fireRing;
