// r10-tourist round 2: the cryptid museum filled wall to wall, and the gift shop's big pieces.
// Everything here is placed in the annex's own frame (three: x right, y up from the ground under the annex, z toward
// the front door; the Blender frame's (x, y, z) is three's (x, z, -y)). The pieces come from museum2.glb and
// shop2.glb (tools/blender/tourist/museum2.py, shop2.py), the prints from the shared posters atlas (src/places/posters),
// the small antiques from the store's CC0 prop set (src/places/props).
import * as THREE from 'three';
import { registerInteractable } from '../../game/interact';
import { loadProp } from '../props';
import { posterMesh } from '../posters';
import { loadTourist, part } from './assets';
import type { Block } from '../../ui/paper';

const FL = 0.3;
const P = (text: string): Block => ({ t: 'p', text, hand: 'type' });
const S = (text: string): Block => ({ t: 'small', text, hand: 'type' });
const card = (title: string, fr: string, lines: string[]): Block[] => [
  { t: 'h', text: title, hand: 'type' }, S(fr), { t: 'line' }, ...lines.map(P), { t: 'gap', h: 8 }, S('Kettle Lake Cryptid Museum · Musée des cryptides'),
];
export const MUSEUM2: Record<string, { label: string; card: Block[] }> = {
  skeleton: { label: 'Sasquatch skeleton (cast)', card: card('SASQUATCH SKELETON (CAST)', 'Squelette de sasquatch (moulage)', [
    'Plaster cast after the bones the Grosnez Rod & Gun Club dug out of the Burned Hill gravel pit in August 1931. Standing height 2.35 m.',
    'The bones went to Ottawa in a cream can on the night train in 1932 and were never heard of again. The Club kept the moulds.',
    'Note the arms: they reach the knee. Note the feet: no arch at all. Note the iron stay: he leans when the door is open.']) },
  hodag: { label: 'Hodag (juvenile), mounted', card: card('HODAG (JUVENILE)', 'Hodag (jeune), naturalisé', [
    'Shot near Rhinelander, Wisconsin, in 1893, or so the dealer said. Bought at the Grosnez county fair in 1951 for eleven dollars and a canoe.',
    'Horns of a bull, the grin of a dog, a back of spines, and it smells of smoke when the weather turns.',
    'The warden says the ones on the reserve are bigger. The warden says a lot of things.']) },
  map: { label: 'Sightings map, 1885 to today', card: card('SIGHTINGS · OBSERVATIONS', 'Carte des observations, 1885 –', [
    'The 1939 fishing map of the Parc national des Laurentides. A pin for every sighting reported at this desk since the Hairy Man of 1885.',
    'The red yarn is Gérard\'s. He says it connects them. He will not say what to.',
    'If you have seen something, ask for a pin. Be honest. We can tell.']) },
  tv: { label: 'Sighting footage, 14 Oct. 1987 (VHS)', card: card('SIGHTING FOOTAGE, 14 OCT. 1987', 'Vidéo d\'une observation (VHS)', [
    'Twenty-four seconds, shot from a canoe off the north shore at a quarter to seven in the evening by a tourist from Trois-Rivières who would not leave his name.',
    'He left the tape. He left the canoe, too.', 'Watch the left arm. · Please do not adjust the tracking. · Ne touchez pas au tracking.']) },
  trapper: { label: "Ovila Gagnon's peg rail", card: card("OVILA GAGNON'S PEG RAIL", 'Le support d’Ovila Gagnon', [
    'From his cabin at Lac-aux-Sables: a beaver pelt laced in a willow hoop, his fur hat, his powder horn, his mitts and his bucksaw.',
    'He hung everything up the night he walked out of the bush in 1911 and never took any of it down again.']) },
  small: { label: 'Field kit: film, vials, the box camera', card: card('FIELD KIT', 'Le nécessaire de terrain', [
    'The Rod & Gun Club\'s 1950s expedition kit: a box camera with one exposure left, three reels of 8 mm film nobody has been able to develop, and sample vials.',
    'The vials are labelled HAIR, SCAT, BARK and, in a different hand, DO NOT.']) },
  skull: { label: 'Skull, plaster cast', card: card('SKULL (CAST)', 'Crâne (moulage)', [
    'Cast from the skull of the 1931 skeleton before it went to Ottawa. The crest on top is real. The grin, we are told, is also real.']) },
  jars: { label: 'Specimen jars', card: card('SPECIMEN JARS', 'Bocaux de spécimens', [
    'A squonk\'s tears (evaporated), an agropelter\'s branch, a gumberoo\'s tooth. Donated by a man from Bangor, Maine, 1966, in exchange for a coffee.']) },
};

/** wall frames in the annex: where a wall's surface is and which way its face looks */
const WALL = {
  left: (z: number, y: number) => ({ p: new THREE.Vector3(-3.04, FL + y, z), ry: Math.PI / 2 }),
  right: (z: number, y: number) => ({ p: new THREE.Vector3(3.04, FL + y, z), ry: -Math.PI / 2 }),
  back: (x: number, y: number) => ({ p: new THREE.Vector3(x, FL + y, -3.84), ry: 0 }),
  partM: (x: number, y: number) => ({ p: new THREE.Vector3(x, FL + y, -0.285), ry: Math.PI }),
  partS: (x: number, y: number) => ({ p: new THREE.Vector3(x, FL + y, -0.115), ry: 0 }),
  front: (x: number, y: number) => ({ p: new THREE.Vector3(x, FL + y, 3.84), ry: Math.PI }),
};
type Wall = keyof typeof WALL;
// framed public-domain prints, wall to wall: [key, wall, along, height above the floor, print width]
const PRINTS: [string, Wall, number, number, number][] = [
  ['ph_bear_1916', 'left', -0.78, 1.95, 0.36], ['clip_wildman_1907', 'left', -2.3, 1.95, 0.15], ['pr_moose_wolves', 'left', -3.0, 2.0, 0.62],
  ['clip_hairyman_1885', 'left', -3.62, 1.95, 0.13],
  ['wpa_dontkill', 'back', -2.6, 2.0, 0.4], ['pr_loon_stereo', 'back', -1.75, 1.6, 0.34], ['wpa_protect', 'back', -0.95, 1.92, 0.38],
  ['fl_moose', 'back', 0.95, 2.25, 0.28], ['forge_cal', 'back', 0.95, 1.62, 0.24],
  ['pr_brook_trout', 'right', -0.72, 1.95, 0.5], ['wpa_gamecrop', 'right', -3.3, 1.72, 0.4],
  ['st_map', 'partM', 1.45, 2.08, 0.72], ['st_poster_a', 'partM', 2.5, 1.8, 0.42],
  ['kettle_cal', 'partS', -1.15, 1.75, 0.27], ['fl_fireposter', 'front', 2.68, 1.6, 0.3], ['fl_faded', 'right', 0.55, 1.9, 0.26],
];

interface Ctx {
  annex: THREE.Group;
  box: (x: number, y: number, z: number, hx: number, hy: number, hz: number, ry?: number) => void;
  at: (n: string, dx?: number, dy?: number, dz?: number) => THREE.Vector3;
  read: (card: Block[], seed: number) => void;
}

/** place one of a GLB's pieces (and its baked companions) at an annex-frame position */
function put(root: THREE.Object3D, names: string[], parent: THREE.Object3D, p: THREE.Vector3, ry: number): THREE.Object3D[] {
  const out: THREE.Object3D[] = [];
  for (const n of names) {
    const o = part(root, n);
    if (!o) continue;
    o.position.copy(p);
    o.rotation.set(0, ry, 0);
    parent.add(o);
    out.push(o);
  }
  return out;
}

const seeThrough = (o: THREE.Object3D) => o.traverse((m) => { if ((m as THREE.Mesh).isMesh) m.raycast = () => { /* the ray reads through glass */ }; });

/** the museum: pedestals, skeleton, the hodag diorama, the TV, the map, the trapper's wall, the cases filled */
export function fillMuseum(c: Ctx): { update: (dt: number) => void } {
  const { annex, box, at, read } = c;
  // colliders for the new floor pieces
  box(2.5, FL + 1.2, -2.6, 0.45, 1.2, 0.375);
  box(-1.6, FL + 0.71, -0.645, 0.725, 0.71, 0.375);
  box(1.45, FL + 0.65, -0.56, 0.3, 0.65, 0.24);
  const ex = (o: THREE.Object3D | undefined, id: string, reach = 2.6) => {
    if (!o) return;
    const e = MUSEUM2[id];
    registerInteractable(o, { kind: 'custom', label: () => `Read: ${e.label}`, use: () => read(e.card, 5000 + id.length * 7), reach });
  };
  let screen: THREE.MeshBasicMaterial | null = null;
  void loadTourist('museum2').then((m) => {
    const B = (x: number, y: number, z = 0) => new THREE.Vector3(x, FL + z, -y); // Blender plan -> annex frame
    put(m, ['m2_pedestal_c'], annex, B(-0.3, 2.1), 0);
    put(m, ['m2_pedestal_v'], annex, B(1.55, 3.15), 0);
    put(m, ['m2_pedestal_k'], annex, B(2.6, 3.4), 0);
    const [sk] = put(m, ['m2_skeleton', 'm2_skeleton_lab'], annex, B(2.5, 2.6), 0);
    ex(sk, 'skeleton', 3);
    const dio = put(m, ['m2_diorama', 'm2_diorama_back', 'm2_hodag', 'm2_diorama_glass', 'm2_diorama_lab'], annex, B(-1.6, 0.645), Math.PI);
    for (const o of dio) if (o.name === 'm2_diorama_glass') seeThrough(o);
    for (const o of dio) if (o.name !== 'm2_diorama_glass') ex(o, 'hodag');
    for (const o of put(m, ['m2_map', 'm2_map_print', 'm2_map_lab'], annex, new THREE.Vector3(-1.6, FL + 2.05, -0.285), Math.PI)) ex(o, 'map');
    const tv = put(m, ['m2_tv', 'm2_tv_screen', 'm2_tv_lab'], annex, B(1.45, 0.56), Math.PI);
    for (const o of tv) ex(o, 'tv');
    for (const o of put(m, ['m2_trapper'], annex, new THREE.Vector3(2.0, FL, -3.84), 0)) ex(o, 'trapper');
    // the VHS loop on the screen: 24 frames, 6 x 4, a little over 8 fps, the deck's own flicker
    const scr = tv.find((o) => o.name === 'm2_tv_screen');
    if (scr) {
      const tex = new THREE.TextureLoader().load('assets/models/tourist/footage.jpg');
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.flipY = false; // glTF UVs: v runs down the screen, so row 0 of the sheet is the top
      tex.repeat.set(1 / 6, 1 / 4);
      tex.userData.keepSmooth = true;
      screen = new THREE.MeshBasicMaterial({ name: 'tourist_tv', map: tex, toneMapped: false, color: 0xd8d8d8 });
      scr.traverse((o) => { if ((o as THREE.Mesh).isMesh) (o as THREE.Mesh).material = screen!; });
    }
    // the cases, full: the field kit with the casts, the skull and the jars with the bones
    const small = (name: string, id: string, p: THREE.Vector3, ry: number) => { const [o] = put(m, [name], annex, p, ry); ex(o, id, 2.4); };
    small('m2_camera', 'small', at('case_a', 0.02, 0, 0.62), Math.PI / 2 + 0.3);
    small('m2_reels', 'small', at('case_a', 0.0, 0, -0.64), Math.PI / 2);
    small('m2_vials', 'small', at('case_a', 0.06, 0, 0.0), Math.PI / 2);
    small('m2_skull', 'skull', at('case_b', 0.03, 0, 0.5), Math.PI / 2 - 0.35);
    small('m2_jars', 'jars', at('case_b', 0.05, 0, -0.58), Math.PI / 2);
  });
  // the CC0 antiques that fill the rest: a tape measure by the casts, binoculars with Ovila's kit, a suitcase by the TV
  for (const [id, p, ry, rx] of [
    ['measuring_tape_01', at('case_a', -0.1, 0, 0.0), 0.5, 0], ['binoculars', at('case_c', 0.0, 0, 0.7), 1.1, 0],
    ['vintage_suitcase', new THREE.Vector3(2.15, FL + 0.12, -0.55), 0.3, -Math.PI / 2],
  ] as [string, THREE.Vector3, number, number][]) {
    void loadProp(id).then((o) => { o.position.copy(p); o.rotation.set(rx, ry, 0, 'YXZ'); annex.add(o); }).catch(() => { /* optional */ });
  }
  // the prints
  for (const [key, w, along, y, width] of PRINTS) {
    const f = WALL[w](along, y);
    try {
      const g = posterMesh(key, { framed: true, w: width });
      g.position.copy(f.p);
      g.rotation.y = f.ry;
      annex.add(g);
    } catch { /* a print the atlas lacks */ }
  }
  let t = 0, k = 0;
  return {
    update: (dt: number) => {
      if (!screen?.map) return;
      t += dt;
      if (t < 0.12) return;
      t = 0;
      k = (k + 1) % 30; // 24 frames and a short hold on the last
      const f = Math.min(k, 23);
      screen.map.offset.set((f % 6) / 6, Math.floor(f / 6) / 4);
      screen.color.setScalar(0.8 + Math.random() * 0.08);
    },
  };
}

/** the gift shop's big pieces: the T-shirt wall, the patch board, the moose, the candy jar, the plush bin */
export function fillShop(c: Ctx, s2: THREE.Object3D): void {
  const { annex, box } = c;
  // the T-shirt wall on the partition beside the museum door (clear of the door post and the blind-box counter),
  // the patch board between the front door and the display window
  box(1.86, FL + 1.25, 0.06, 0.74, 0.9, 0.18);
  box(-1.6, FL + 0.27, 1.3, 0.31, 0.27, 0.31);
  for (const o of put(s2, ['s2_rack', 's2_rack_prints'], annex, new THREE.Vector3(1.86, FL, -0.115), 0)) o.scale.setScalar(0.92);
  put(s2, ['s2_patches', 's2_patch_faces'], annex, new THREE.Vector3(0.42, FL + 0.95, 3.84), Math.PI);
  put(s2, ['s2_moose', 's2_moose_mount'], annex, new THREE.Vector3(3.04, FL + 2.02, 2.75), -Math.PI / 2);
  put(s2, ['s2_candy', 's2_candy_label'], annex, new THREE.Vector3(-1.72, FL + 0.962, 3.0), Math.PI);
  put(s2, ['s2_bin', 's2_bin_card'], annex, new THREE.Vector3(-1.6, FL, 1.3), Math.PI - 0.5);
  const read = (lines: string) => () => c.read([{ t: 'p', text: lines, hand: 'type' }], 811);
  const moose = annex.getObjectByName('s2_moose');
  if (moose) registerInteractable(moose, { kind: 'custom', label: () => 'Look at the moose', use: read('A bull moose, shoulder mount, 1958. The brass plate says ALCES ALCES · LAC KETTLE. Somebody has hung a price tag from the left antler: NOT FOR SALE · PAS À VENDRE.'), reach: 3 });
  const jar = annex.getObjectByName('s2_candy');
  if (jar) registerInteractable(jar, { kind: 'custom', label: () => 'Maple sugar candy, 25¢', use: read('Maple sugar candy in the shape of maple leaves, 25¢ each, honour system. Three are already out on the saucer. Nobody knows who takes them out.'), reach: 2.2 });
}
