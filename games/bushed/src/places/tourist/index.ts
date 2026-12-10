// r10-tourist: the Kettle Lake Wildlife Reserve tourist centre beside Pruneau's. Three Blender-built pieces hooked
// into the store (store.ts calls dressTourist once, tagged // r10-tourist):
//   * the giant roadside Sasquatch (1967, fibreglass, 5 m on a fieldstone plinth, cast-bronze bilingual plaque) by
//     the lot, waving at the highway;
//   * the annex: a board-and-batten tourist centre with the gift shop in front (souvenir shelf, the till, postcard
//     spinner, keychain board, antler-hat tree, the BUSHED BOBBLERS blind-box counter) and, across the back, the
//     information counter with the curios round it (r11-toys: the mini museum room is gone; two wall cases, a bone
//     shelf, the hodag's ledge, the map and the moose behind the counter; every curio has a card to read);
//   * the gift-shop goods are real Rapier props (pick up, carry, knock over, throw) you pay for at the honour till.
// The blind boxes and bobbleheads live in src/game/blindbox, the counter's mystery in ./quest.ts.
// Store-local frame (the store's own: front +Z); the annex and statue keep their own frames inside it.
import * as THREE from 'three';
import type { DressStore } from '../store/dress_ext';
import { registerInteractable, hingedDoor, registerDropTarget } from '../../game/interact';
import { loadTourist, part, spots } from './assets';
import { loadProp } from '../props';
import { makePhysical, propsNear } from '../../game/physprops';
import { G } from '../../gfx/globals';
import { floatText } from '../../ui/float';
import type { Block } from '../../ui/paper';
import { BobbleShop, bobbleUpdate } from '../../game/blindbox';
import { installCritters } from '../../game/blindbox/critters'; // r12-toys2
import { installCastQuest, castHome, type PlinthHook } from './quest';
import { fillMuseum, fillShop } from './museum';

/** where things are, store-local */
export const TOURIST = {
  annex: { x: -9.6, z: -0.5 },
  statue: { x: -11.2, z: 14.2, ry: 0.22 },
};
const FL = 0.3;

// ---------------------------------------------------------------------------------------------- exhibit cards
const P = (text: string): Block => ({ t: 'p', text, hand: 'type' });
const S = (text: string): Block => ({ t: 'small', text, hand: 'type' });
const card = (title: string, fr: string, lines: string[], foot = 'Kettle Lake Tourist Centre · Centre d\'accueil du lac Kettle'): Block[] => [
  { t: 'h', text: title, hand: 'type' }, S(fr), { t: 'line' }, ...lines.map(P), { t: 'gap', h: 8 }, S(foot),
];
export const EXHIBITS: Record<string, { label: string; card: Block[] }> = {
  cast_left: { label: 'Plaster cast, left foot', card: card('PLASTER CAST, LEFT FOOT', 'Moulage en plâtre, pied gauche', [
    'Grosnez Creek, 11 October 1971. Cast by the Grosnez Rod & Gun Club the morning after the Thibodeau dogs would not leave the porch.',
    '38 cm long, 17 cm across the ball. Five toes, no claw marks. The mud was 9 cm deep under the heel: whatever made it was heavy.',
    'A bear walks on the outside of its foot. This did not.']) },
  cast_right: { label: 'Plaster cast, right foot', card: card('PLASTER CAST, RIGHT FOOT', 'Moulage, pied droit (« le boiteux »)', [
    'Kettle Lake shore, spring 1988. Part of a line of 31 prints: every right foot turned out, the fourth toe bent back, as if broken and healed.',
    'Locals call him "le boiteux", the limping man. Prints with the same bent toe were reported in 1996, 2004 and, the warden says, last year.']) },
  femur: { label: 'Femur, unidentified', card: card('FEMUR, UNIDENTIFIED', 'Fémur, non identifié', [
    'Found in the ash of the Burned Hill fire, 1954. 61 cm. A university in Ontario said "large ungulate", then asked for it back.',
    'We did not send it back.', 'The gnawing near the knee matches no animal on the reserve\'s list. It does match the teeth on the Gumberoo board in the shop.']) },
  jaw: { label: 'Jawbone "too big for a bear"', card: card('JAWBONE', 'Mâchoire « trop grosse pour un ours »', [
    'Turned up by Délima Pruneau in 1932, digging the root cellar under what is now this shop.',
    'The molars are flat and worn, like a man\'s. It is a third wider than a man\'s.', 'Délima kept it in the bread box for nineteen years.']) },
  relics: { label: "Ovila Gagnon's trapline kit", card: card("OVILA GAGNON'S TRAPLINE KIT", 'Le nécessaire de trappe d’Ovila Gagnon', [
    'Ovila ran the longest trapline north of the lake from 1898 until the winter of 1911, when he walked out of the bush in his socks and never went back in.',
    'His compass, his knife, his tobacco tin and one jump trap, sprung, with a tuft of reddish hair in the jaws.', 'He told the priest the trees had been walking with him. He told his wife nothing at all.']) },
  snowshoes: { label: "Ovila's snowshoes", card: card("OVILA'S SNOWSHOES", 'Les raquettes d’Ovila', [
    'Bear-paw pattern, white ash bent green, rawhide babiche. Found standing upright in a drift at the north end of Kettle Lake, April 1911.',
    'Ovila had already been home for three days.']) },
  hair: { label: 'Hair sample, in a jar', card: card('HAIR SAMPLE, IN A JAR', 'Échantillon de poils', [
    'Snagged on the barbed wire of the Concession 9 fence, 14 October 1979, two metres off the ground.',
    'Sent to a lab in Guelph. The result came back "inconclusive: possibly primate, possibly contaminated".', 'It smells, faintly, of wet dog and cedar. Do not open the jar.']) },
  photo: { label: 'The Kettle Lake Photograph', card: card('THE KETTLE LAKE PHOTOGRAPH', 'La photo du lac Kettle', [
    'Taken from a canoe on the morning of 2 June 1967 by Madeleine Thibodeau, with her father\'s Kodak.',
    'She said it stood at the edge of the trees for a full minute, looking back at her, and then "it waved". The roadside statue outside was put up that summer.',
    'Experts have called it a stump, a moose, a man in a suit and "the best one we\'ve got".']) },
  jackalope: { label: 'Jackalope', card: card('JACKALOPE', 'Lièvre cornu (Lepus antilocapra)', [
    'Gift of the Grosnez Legion, Branch 118, which won it in a card game in Wyoming in 1952.',
    'We know. We keep it because every child who comes in asks if it is real, and because the Legion would notice.']) },
  carving: { label: 'Whittled figure, cedar', card: card('WHITTLED FIGURE, CEDAR', 'Figurine sculptée, cèdre', [
    'Found on a shelf in the cookhouse of the Lac-aux-Sables logging camp when it was cleared out, about 1920. Carver unknown.',
    'Knife-cut from one piece of eastern white cedar. Camp cooks said a man in the bunkhouse carved them all winter, "so we\'d know it if we saw it".']) },
  grosnez: { label: 'THE GROSNEZ CAST (missing)', card: card('THE GROSNEZ CAST', 'Le moulage de Grosnez', [
    '43 cm. The largest track ever cast in Canada, poured on the Grosnez road in 1964 by Gérard Pruneau\'s father and two very nervous Mounties.',
    'TEMPORARILY REMOVED  ·  RETIRÉ TEMPORAIREMENT', '(The dust in the tray says: recently.)']) },
};

const SOUVENIRS: Record<string, { name: string; price: number; mass: number; alt?: [string, string] }> = {
  sv_mug: { name: '"I survived Kettle Lake" mug', price: 9, mass: 0.35, alt: ['Read it', 'I SURVIVED KETTLE LAKE. Wildlife Reserve · Réserve faunique. Dishwasher safe, it says. Bigfoot safe, it doesn\'t.'] },
  sv_syrup: { name: 'maple-leaf syrup bottle', price: 14, mass: 0.6, alt: ['Hold it to the light', 'Pure maple syrup, grade A, in a glass maple leaf. The light comes through it like a stained-glass window in a church that serves pancakes.'] },
  sv_snowglobe: { name: 'Sasquatch-in-a-canoe snow globe', price: 12, mass: 0.5, alt: ['Shake it', 'Snow whirls round the little red canoe. He keeps paddling, unbothered, toward a shore that isn\'t there.'] },
  sv_antlerhat: { name: 'moose-antler plush hat', price: 18, mass: 0.25, alt: ['Try it on', 'You put it on. Nobody sees. You feel, briefly, magnificent. You take it off.'] },
  sv_keychain: { name: 'Sasquatch footprint keychain', price: 4, mass: 0.03 },
  sv_billy: { name: 'Big Foot Billy singing plaque', price: 25, mass: 1.1 },
  sv_postcard: { name: 'postcard', price: 1, mass: 0.01 },
  sv_plush: { name: 'plush Sasquatch', price: 15, mass: 0.35, alt: ['Squeeze it', 'It smells of new car and, faintly, wet dog. Something inside squeaks. You squeeze it again. Nothing. You put your ear to it.'] },
};

// ---------------------------------------------------------------------------------------------- the hook
export function dressTourist(c: DressStore): void {
  const root = new THREE.Group();
  root.name = 'tourist';
  c.group.add(root);
  const { annex: A, statue: St } = TOURIST;
  const ag = c.ground(A.x, A.z);
  const annex = new THREE.Group();
  annex.name = 'tourist_annex';
  annex.position.set(A.x, ag, A.z);
  root.add(annex);
  const sg = Math.min(c.ground(St.x, St.z), c.ground(St.x + 1.4, St.z + 1.2), c.ground(St.x - 1.4, St.z - 1.2));
  const statue = new THREE.Group();
  statue.name = 'tourist_statue';
  statue.position.set(St.x, sg, St.z);
  statue.rotation.y = St.ry;
  root.add(statue);

  // ---- colliders (store-local), known from the layout (the GLBs arrive later)
  const box = (x: number, y: number, z: number, hx: number, hy: number, hz: number, ry = 0) => c.cols.box(A.x + x, ag + y, A.z + z, hx, hy, hz, ry);
  const WT = 3.3;
  box(-1.0, WT / 2, 3.925, 2.2, WT / 2, 0.075); box(2.7, WT / 2, 3.925, 0.5, WT / 2, 0.075); box(1.7, 2.85, 3.925, 0.5, 0.45, 0.075);
  box(0, WT / 2, -3.925, 3.2, WT / 2, 0.075); box(-3.125, WT / 2, 0, 0.075, WT / 2, 4); box(3.125, WT / 2, 0, 0.075, WT / 2, 4);
  box(0, FL / 2, 0, 3.2, FL / 2, 4);
  box(1.7, 0.1, 4.3, 0.8, 0.1, 0.25); box(1.7, 0.05, 4.55, 0.8, 0.05, 0.45);
  box(-1.95, 1.7, -0.2, 1.1, 1.4, 0.07); box(1.95, 1.7, -0.2, 1.1, 1.4, 0.07); box(0, 2.85, -0.2, 0.9, 0.3, 0.07);
  box(-2.65, FL + 0.7, -1.3, 0.32, 0.7, 0.75); box(-2.65, FL + 0.7, -3.05, 0.32, 0.7, 0.65); box(2.65, FL + 0.7, -1.4, 0.32, 0.7, 0.8);
  box(1.55, FL + 0.75, -3.15, 0.26, 0.75, 0.26); box(2.6, FL + 0.28, -3.4, 0.31, 0.28, 0.31); box(-0.3, FL + 0.48, -2.1, 0.4, 0.48, 0.4);
  for (const [sx, sz] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) box(-0.3 + sx * 0.75, FL + 0.48, -2.1 + sz * 0.75, 0.05, 0.48, 0.05);
  for (const y of [0.436, 0.916, 1.366, 1.816]) box(-2.83, y - 0.015, 1.9, 0.22, 0.015, 1.2);
  box(-2.83, (0.436 - 0.03 + FL) / 2, 1.9, 0.22, (0.436 - 0.03 - FL) / 2, 1.2); box(-3.03, FL + 1.05, 1.9, 0.02, 1.05, 1.2); box(-2.25, FL + 0.48, 3.05, 0.7, 0.48, 0.3); box(2.69, FL + 0.46, 1.0, 0.31, 0.46, 0.76);
  box(0.15, FL + 0.9, 2.2, 0.22, 0.9, 0.22); box(2.75, FL + 0.85, 3.3, 0.035, 0.85, 0.035); box(2.75, FL + 0.03, 3.3, 0.2, 0.03, 0.2);
  const sbox = (x: number, y: number, z: number, hx: number, hy: number, hz: number) => {
    const cs = Math.cos(St.ry), sn = Math.sin(St.ry);
    c.cols.box(St.x + cs * x + sn * z, sg + y, St.z - sn * x + cs * z, hx, hy, hz, St.ry);
  };
  sbox(0, 0.6, 0, 1.45, 0.6, 1.25); sbox(0, 3.2, 0.0, 0.85, 2.0, 0.55); sbox(0, 5.4, 0.2, 0.5, 0.5, 0.45);
  c.anchors.tourist_door = (() => { const o = new THREE.Object3D(); o.name = 'tourist_door'; o.position.set(A.x + 1.7, ag, A.z + 5.2); c.group.add(o); return o; })();
  c.anchors.tourist_statue = (() => { const o = new THREE.Object3D(); o.name = 'tourist_statue'; o.position.set(St.x, sg, St.z + 2.5); c.group.add(o); return o; })();

  // ---- lights: two warm pendants inside, the statue's floodlight at night
  const lamps: THREE.PointLight[] = [];
  for (const [x, z] of [[0, 2.0], [-1.2, -2.3]]) { // r11-toys: the second pendant over the information counter
    const l = new THREE.PointLight(0xffc68a, 0, 8, 2);
    l.position.set(x, 2.55, z);
    annex.add(l);
    lamps.push(l);
  }
  const flood = new THREE.SpotLight(0xffe0b0, 0, 16, 0.5, 0.6, 1.6);
  flood.position.set(0, 0.3, 4.2);
  flood.target.position.set(0, 4.0, 0);
  statue.add(flood, flood.target);
  const centre = new THREE.Vector3();
  let t = 0;
  c.updaters.push((dt) => {
    t += dt;
    annex.getWorldPosition(centre);
    const near = G.uCamPos.value.distanceToSquared(centre) < 40 * 40;
    const h = (root.userData.game as { hour?: number } | undefined)?.hour ?? 14;
    const night = h > 19.5 || h < 6 ? 1 : h > 18 ? (h - 18) / 1.5 : h < 7.5 ? (7.5 - h) / 1.5 : 0;
    // intensities only: toggling .visible changes the light count and recompiles every material in the scene
    for (const l of lamps) l.intensity = near ? 9 : 0;
    flood.intensity = 40 * night;
    bobbleUpdate(dt);
  });

  // ---- the statue
  void loadTourist('bigfoot_statue').then((g) => {
    for (const n of ['statue', 'plinth', 'plaque', 'eyes']) { const p = part(g, n, true); if (p) statue.add(p); }
    const plaque = statue.getObjectByName('plaque');
    const plaqueCard: Block[] = [
      { t: 'h', text: 'SASQUATCH · LE SASQUATCH', hand: 'type' }, S('Cast bronze, bolted to the plinth'), { t: 'line' },
      P('KETTLE LAKE WILDLIFE RESERVE · RÉSERVE FAUNIQUE DU LAC-KETTLE'), P('Erected 1967 by the Grosnez Chamber of Commerce.'), P('Érigé en 1967 par la Chambre de commerce de Grosnez.'),
      P('Height 5 m · Hauteur 5 m'), P('PLEASE DO NOT CLIMB · DÉFENSE DE GRIMPER'), { t: 'gap', h: 8 }, P('"He was here first." · « Il était là avant nous. »'),
    ];
    if (plaque) registerInteractable(plaque, { kind: 'custom', label: () => 'Read the plaque', use: (ctx) => ctx.game?.readPaper?.(plaqueCard, 1967), reach: 2.6 });
    const fig = statue.getObjectByName('statue');
    const looks = [
      'Five metres of fibreglass, waving at the highway since 1967. Somebody repaints him every spring. Somebody else keeps chipping it.',
      'The eyes are amber glass. From the porch they seem to follow the trucks.',
      'Bird droppings on the shoulders, a faded patch where the sun hits his head. The hand is bigger than your whole chest.',
      'Up close the fur is carved in long clumps, like it was combed by a river.',
    ];
    let k = 0;
    if (fig) registerInteractable(fig, { kind: 'custom', label: () => 'Look up at him', use: () => floatText.say(`<i>${looks[k++ % looks.length]}</i>`, { dur: 5 }), reach: 4 });
    // round 2: the roadside furniture round him, each piece set on the ground where it stands (statue frame: +Z = his front)
    const onGround = (lx: number, lz: number) => {
      const cs = Math.cos(St.ry), sn = Math.sin(St.ry);
      return new THREE.Vector3(lx, c.ground(St.x + cs * lx + sn * lz, St.z - sn * lx + cs * lz) - sg, lz);
    };
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const pay = (ctx: any, amt: number, ok: string, at: THREE.Object3D): boolean => {
      const gm = ctx?.game;
      if (!gm?.inv) { floatText.say(`<i>${ok}</i>`, { dur: 5 }); return true; }
      if (gm.inv.money < amt) { floatText.say(`<i>You need $${amt.toFixed(2)}. You have $${gm.inv.money.toFixed(2)}.</i>`, { dur: 4 }); return false; }
      gm.inv.money = Math.round((gm.inv.money - amt) * 100) / 100;
      gm.sound?.('coins', at.getWorldPosition(new THREE.Vector3()), 0.6);
      floatText.say(`<i>${ok}</i>`, { dur: 6 });
      return true;
    };
    const VIEW = [
      'Clunk. The shutter lifts on two minutes of his face, a metre wide: a fibreglass nostril, a chip of white gelcoat, an amber eye. You could swear the eye was looking at the road a moment ago.',
      'Clunk. You swing the viewer past him to the treeline across the highway. Spruce, spruce, fog, spruce. Something tall steps back behind a trunk. The shutter drops.',
      'Clunk. A crow sits on his raised hand, looking down the lens at you. Neither of you blinks. The shutter drops.',
    ];
    let vk = 0, dons = 0;
    const furn: [string, number, number, number][] = [['viewer', 2.3, 1.9, Math.PI + 0.3], ['donation', -1.85, 1.5, 0.12], ['photo_spot', 0.2, 3.4, 0.05], ['photo_spot', -3.15, 3.1, 0.2]];
    for (const [n, x, z, ry] of furn) {
      const o = part(g, n);
      if (!o) continue;
      o.position.copy(onGround(x, z));
      o.rotation.y = ry;
      statue.add(o);
      const gy = o.position.y;
      if (n === 'viewer') {
        sbox(x, gy + 0.8, z, 0.2, 0.8, 0.2);
        registerInteractable(o, { kind: 'custom', label: () => 'Look through the viewer  25¢', use: (ctx) => { pay(ctx, 0.25, VIEW[vk++ % VIEW.length], o); }, reach: 2.2 });
      } else if (n === 'donation') {
        sbox(x, gy + 0.65, z, 0.17, 0.65, 0.13);
        registerInteractable(o, { kind: 'custom', label: () => 'Put a dollar in for his paint job', use: (ctx) => { pay(ctx, 1, ++dons > 1 ? 'Another dollar rattles down. Merci! He will be a lovely brown again by 2031.' : 'The dollar rattles down onto what sounds like very few others. DONS · DONATIONS: to repaint the Sasquatch. Merci!', o); }, reach: 2.2 });
      } else {
        registerInteractable(o, { kind: 'custom', label: () => 'Photo spot', use: () => floatText.say('<i>PHOTO ICI · HERE: two yellow Sasquatch footprints, a long stride apart. You stand in them and smile at nobody.</i>', { dur: 5 }), reach: 2.0 });
      }
    }
    // the stand-in-and-smile board from the gift shop's set, beside the plinth
    void loadTourist('shop2').then((s2) => {
      const p = onGround(-3.0, 0.55);
      for (const n of ['s2_photoop', 's2_photoop_face', 's2_photoop_cap']) {
        const o = part(s2, n);
        if (!o) continue;
        o.position.copy(p);
        o.rotation.y = 0.22;
        statue.add(o);
        if (n === 's2_photoop') registerInteractable(o, { kind: 'custom', label: () => 'Put your face in the hole', use: () => floatText.say('<i>You put your face through the hole. The board smells of sun-warmed plywood. Out on the highway a trucker honks twice.</i>', { dur: 5 }), reach: 2.4 });
      }
      sbox(-3.0, p.y + 1.12, 0.75, 0.67, 1.12, 0.25); // r11-toys: the board cut from the faceted statue, 1.33 x 2.24 m
    }).catch(() => { /* optional */ });
  });

  // r12-toys2: FEARSOME CRITTERS (BUSHED BOBBLERS series 2) on their own display stand against the partition, straight
  // ahead as you come in, beside the series-1 counter (src/game/blindbox/critters.ts; the stand faces +Z)
  void loadTourist('critters').then((cc) => installCritters({
    root, annex, cc, updaters: c.updaters, at: new THREE.Vector3(1.6, FL, 0.08), ry: 0,
    collider: () => box(1.6, FL + 0.45, 0.1, 0.26, 0.45, 0.21),
  })).catch(() => { /* optional: the stand is not built */ });

  // ---- the annex shell, the museum, the gift shop
  void Promise.all([loadTourist('annex'), loadTourist('exhibits'), loadTourist('souvenirs'), loadTourist('bobble'), loadTourist('shop2')]).then(([an, ex, sv, bb, s2]) => {
    for (const n of ['annex_static', 'annex_glass', 'annex_signs', 'annex_labels']) { const p = part(an, n, true); if (p) annex.add(p); }
    // the case glass lets the interaction ray through (you read the exhibits through it)
    annex.getObjectByName('annex_glass')?.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.raycast = () => { /* see-through */ }; });
    const sp = spots(an);
    const at = (name: string, dx = 0, dy = 0, dz = 0) => (sp[name]?.position.clone() ?? new THREE.Vector3()).add(new THREE.Vector3(dx, dy, dz));
    // the door: a pivot on the hinge, the leaf a child at the origin
    const leafSrc = an.getObjectByName('annex_door');
    if (leafSrc) {
      const pivot = new THREE.Group();
      pivot.name = 'tourist_door_pivot';
      pivot.position.copy(leafSrc.position);
      const leaf = leafSrc.clone(true);
      leaf.position.set(0, 0, 0);
      pivot.add(leaf);
      annex.add(pivot);
      const door = hingedDoor(pivot, { openAngle: 1.5, onSound: (open) => (root.userData.game as { sound?: (id: string, p?: THREE.Vector3, v?: number) => void } | undefined)?.sound?.(open ? 'door_creak_open' : 'door_creak_close', pivot.getWorldPosition(new THREE.Vector3()), 0.7) });
      c.updaters.push((dt) => door.update(dt));
    }
    // ---- exhibits: each on its spot with its card
    const exhibit = (node: string, id: string, pos: THREE.Vector3, ry = 0, rx = 0): THREE.Object3D | null => {
      const o = part(ex, node);
      if (!o) return null;
      o.position.copy(pos);
      o.rotation.set(rx, ry, 0, 'YXZ');
      annex.add(o);
      const e = EXHIBITS[id];
      registerInteractable(o, { kind: 'custom', label: () => `Read: ${e.label}`, use: (ctx) => ctx.game?.readPaper?.(e.card, 4000 + id.length), reach: 2.4 });
      return o;
    };
    exhibit('ex_cast_left', 'cast_left', at('case_a', 0, 0, 0.36), Math.PI / 2 + 0.08);
    exhibit('ex_cast_right', 'cast_right', at('case_a', 0, 0, -0.36), Math.PI / 2 - 0.1);
    // r11-toys: the bones on the shelf over the counter's end (was case B in the museum room)
    exhibit('ex_femur', 'femur', at('bones', 0.0, 0.002, 0.075), Math.PI / 2 + 0.04);
    exhibit('ex_jaw', 'jaw', at('bones', 0.02, 0.012, 0.575), Math.PI / 2 + 0.5);
    exhibit('ex_trap', 'relics', at('case_c', 0.02, 0, -0.38), -Math.PI / 2 + 0.3);
    exhibit('ex_tin', 'relics', at('case_c', 0.08, 0, 0.12), -Math.PI / 2 - 0.2);
    for (const [s, dz, rz] of [[-1, 0.2, 0.08], [1, -0.22, -0.06]] as const) {
      const o = exhibit('ex_snowshoe', 'snowshoes', at('snowshoes', -0.04 - (s > 0 ? 0.02 : 0), -0.25, dz), -Math.PI / 2);
      if (o) o.rotation.z = rz;
    }
    exhibit('ex_hair_jar', 'hair', at('vitrine_d', 0, 0.005, 0), 0.4);
    exhibit('ex_photo', 'photo', at('photo', 0, 0, 0.0), Math.PI / 2);
    exhibit('ex_jackalope', 'jackalope', at('jackalope', 0, 0, 0.0), 0);
    exhibit('ex_carving', 'carving', at('carving'), 0.35);
    // Ovila's compass and knife from the store's prop set, in case C with the trap and the tin
    for (const [id, dx, dz, ry] of [['seadogs_compass', -0.1, -0.05, 0.4], ['fish_knife', 0.12, 0.48, 1.4]] as [string, number, number, number][]) {
      void loadProp(id).then((o) => {
        o.position.copy(at('case_c', dx, 0, dz));
        o.rotation.y = ry;
        annex.add(o);
        registerInteractable(o, { kind: 'custom', label: () => `Read: ${EXHIBITS.relics.label}`, use: (ctx) => ctx.game?.readPaper?.(EXHIBITS.relics.card, 4006), reach: 2.4 });
      }).catch(() => { /* optional */ });
    }
    // labels read the same cards
    for (const [name, o] of Object.entries(sp)) {
      if (!name.startsWith('label_')) continue;
      const id = name.slice(6);
      const e = EXHIBITS[id];
      if (!e) continue;
      const hit = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.16, 0.06), new THREE.MeshBasicMaterial({ visible: false }));
      hit.position.copy(o.position);
      annex.add(hit);
      registerInteractable(hit, { kind: 'custom', label: () => `Read: ${e.label}`, use: (ctx) => ctx.game?.readPaper?.(e.card, 4100 + id.length), reach: 2.2 });
    }
    // the Grosnez Cast's empty tray on the information counter: its card, and (./quest.ts) the cast goes back here
    const gpos = at('grosnez');
    const ghit = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.1, 0.44), new THREE.MeshBasicMaterial({ visible: false }));
    ghit.position.copy(gpos).add(new THREE.Vector3(0, 0.02, 0));
    annex.add(ghit);
    // one interactable for the tray: the quest (./quest.ts) has its say first (the note, the packed cast)
    let plinth: PlinthHook | null = null;
    registerInteractable(ghit, {
      kind: 'custom', reach: 2.6,
      label: () => plinth?.label() ?? (castHome(root.userData.game) ? 'Read: The Grosnez Cast' : 'Read: The Grosnez Cast (missing)'),
      use: (ctx) => { if (!plinth?.use()) ctx.game?.readPaper?.(EXHIBITS.grosnez.card, 4064); },
    });
    registerDropTarget(ghit, {
      accepts: (_id, obj) => !!obj?.userData.grosnezCast,
      label: () => 'Put the Grosnez Cast back',
      snap: () => ({ pos: annex.localToWorld(gpos.clone().add(new THREE.Vector3(0, 0.005, 0))), quat: new THREE.Quaternion().setFromEuler(new THREE.Euler(0, new THREE.Euler().setFromQuaternion(annex.getWorldQuaternion(new THREE.Quaternion()), 'YXZ').y, 0)) }),
      onDrop: (_id, obj, ctx) => { obj.userData.onCastHome?.(ctx?.game); return false; },
      sound: 'log_thud', reach: 2.6,
    });

    // ---- round 2: the curios filled wall to wall, the shop's big pieces (./museum.ts)
    const read = (cd: Block[], seed: number) => (root.userData.game as { readPaper?: (b: Block[], s: number) => void } | undefined)?.readPaper?.(cd, seed);
    const mus = fillMuseum({ annex, box, at, read });
    c.updaters.push(mus.update);
    fillShop({ annex, box, at, read }, s2);

    // ---- gift shop + blind boxes + the quest: they need the live game and the scene (physics props)
    const shop = { annex, sp, ex, sv, bb, at, s2 };
    let started = false;
    c.updaters.push(() => {
      if (started) return;
      const g = root.userData.game;
      let top: THREE.Object3D = root; while (top.parent) top = top.parent;
      if (!g || !(top as THREE.Scene).isScene) return;
      if (!g.hands && !g.scene) {
        // a viewer without the game (src/places/store/dev.html): the goods on display, nothing physical
        started = true;
        annex.updateWorldMatrix(true, true);
        giftShop(g, shop, false);
        new BobbleShop(g, annex, sp, bb);
        return;
      }
      if (!g.hands || !g.scene) return;
      started = true;
      annex.updateWorldMatrix(true, true);
      giftShop(g, shop);
      new BobbleShop(g, annex, sp, bb);
      plinth = installCastQuest(g, annex, gpos, ex);
      const box = new THREE.Box3(new THREE.Vector3(-3.1, FL - 0.1, -3.9), new THREE.Vector3(3.1, 3.2, 3.9));
      box.applyMatrix4(annex.matrixWorld);
      (g.store?.interior as THREE.Box3[] | undefined)?.push(box);
      (g.interiors as THREE.Box3[] | undefined)?.push(box);
    });
  });
}

// ---------------------------------------------------------------------------------------------- the gift shop
interface Shop { annex: THREE.Group; sp: Record<string, THREE.Object3D>; ex: THREE.Object3D; sv: THREE.Object3D; bb: THREE.Object3D; at: (n: string, dx?: number, dy?: number, dz?: number) => THREE.Vector3; s2: THREE.Object3D }

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function giftShop(g: any, s: Shop, live = true): void {
  const { annex, sv, at } = s;
  const world = (p: THREE.Vector3) => annex.localToWorld(p.clone());
  const yaw = (ry: number) => new THREE.Quaternion().setFromEuler(new THREE.Euler(0, ry + new THREE.Euler().setFromQuaternion(annex.getWorldQuaternion(new THREE.Quaternion()), 'YXZ').y, 0));
  const scene: THREE.Object3D = g.scene;
  const goods: THREE.Object3D[] = [];
  const spawn = (node: string, id: string, p: THREE.Vector3, ry: number, asleep = true): THREE.Object3D | null => {
    const src = part(sv, node) ?? part(s.s2, node);
    if (!src) return null;
    const o = new THREE.Group();
    o.name = `souvenir_${id}`;
    o.add(src);
    if (id === 'sv_billy') {
      // the plaque stands on its bottom edge; the bust's head turns on its own node
      src.position.y = 0.125;
      const h = part(sv, 'sv_billy_head', true);
      if (h) { h.position.y += 0.125; h.name = 'billy_head'; o.add(h); }
    }
    if (!live) { o.position.copy(p); o.rotation.y = ry; annex.add(o); return o; }
    o.position.copy(world(p));
    o.quaternion.copy(yaw(ry));
    scene.add(o);
    const d = SOUVENIRS[id];
    const prop = makePhysical(o, { mass: d.mass, asleep, label: d.name });
    void prop;
    o.userData.souvenir = id;
    o.userData.unpaid = true;
    const it = o.userData.__interact as { label: (c: unknown) => string; use: (c: unknown) => void; alt?: (c: unknown) => void; altLabel?: (c: unknown) => string };
    const base = it.label;
    it.label = (ctx) => { const l = base(ctx); return l && o.userData.unpaid ? `${l}  $${d.price}${d.alt || id === 'sv_billy' ? `  ·  RMB ${id === 'sv_billy' ? 'press the button' : d.alt![0].toLowerCase()}` : ''}` : l; };
    // only what you have picked up counts at the till (the shelf stock stands within reach of it)
    const take = it.use;
    it.use = (c) => { o.userData.taken = true; take(c); };
    if (id === 'sv_billy') it.alt = () => billySings(g, o);
    else if (d.alt) it.alt = () => { floatText.say(`<i>${d.alt![1]}</i>`, { dur: 5 }); if (id === 'sv_snowglobe') g.sound('bottle_clink', o.position, 0.4); };
    goods.push(o);
    return o;
  };
  // the souvenir shelf (left wall): four shelves, the goods face into the room
  // two rows deep (an even count per row keeps the middle clear of the shelf's centre upright)
  const shelf = (i: number, node: string, id: string, front: number, back: number) => {
    const len = 2.2;
    for (const [n, dx] of [[front, 0.08], [back, -0.08]] as const) {
      for (let k = 0; k < n; k++) {
        const z = -len / 2 + (k + 0.5) * (len / n);
        spawn(node, id, at(`shelf_${i}`, dx, 0.002, z), Math.PI / 2 + Math.sin(k * 3.7 + dx * 40) * 0.18);
      }
    }
  };
  shelf(0, 'sv_mug', 'sv_mug', 8, 6);
  shelf(1, 'sv_syrup', 'sv_syrup', 8, 6);
  shelf(2, 'sv_snowglobe', 'sv_snowglobe', 8, 6);
  shelf(3, 'sv_billy', 'sv_billy', 4, 0);
  // keychains on the pegs, antler hats on the tree: they hang (no body) until taken, then they are props in the hand
  const hanging = (node: string, id: string, p: THREE.Vector3, ry: number, rx = 0, rz = 0) => {
    if (!live) { const o = spawn(node, id, p, ry); o?.children[0]?.rotation.set(rx, 0, rz); return; }
    const src = part(sv, node) ?? part(s.s2, node);
    if (!src) return;
    src.position.copy(p);
    src.rotation.set(rx, ry, rz, 'YXZ');
    annex.add(src);
    const d = SOUVENIRS[id];
    registerInteractable(src, {
      kind: 'custom', reach: 2.3,
      label: () => (g.hands?.busy ? '' : `Pick up ${d.name}  $${d.price}`),
      use: () => {
        if (g.hands?.busy || !src.parent) return;
        src.parent.remove(src);
        const o = spawn(node, id, p.clone(), ry, false);
        (o?.userData.__interact as { use: (x: unknown) => void } | undefined)?.use({ game: g, held: '', point: o!.position });
      },
    });
  };
  // r11-toys: the keychain board is on the left wall now (they face the room, +x), the hat tree by the right wall
  for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) hanging('sv_keychain', 'sv_keychain', at(`key_${i}_${j}`, 0.004, -0.08, 0), Math.PI / 2);
  const tree = at('hat_tree');
  for (let k = 0; k < 3; k++) {
    const h = at(`hat_${k}`), out = new THREE.Vector3(h.x - tree.x, 0, h.z - tree.z).normalize().multiplyScalar(0.12);
    hanging('sv_antlerhat', 'sv_antlerhat', h.add(out).add(new THREE.Vector3(0, -0.06, 0)), Math.atan2(out.x, out.z));
  }
  // the plush bin: a heap of Sasquatches in the half-barrel, still until one is taken
  {
    const pile: [number, number, number, number, number, number][] = [
      [0.0, 0.0, 0.0, 0.3, 0, 0], [0.13, 0.03, 0.08, 2.2, 0.3, 0.2], [-0.12, 0.02, -0.06, -1.9, -0.25, -0.3], [0.05, 0.02, -0.15, 3.0, 0.2, 0.5],
      [-0.06, 0.1, 0.1, 1.2, 1.25, 0], [0.12, 0.12, -0.08, -0.6, -1.3, 0.2], [-0.02, 0.16, 0.0, 0.9, 0.1, 1.5],
    ];
    for (const [dx, dy, dz, ry, rx, rz] of pile) hanging('s2_plush', 'sv_plush', new THREE.Vector3(-1.6 + dx, FL + 0.32 + dy, 1.3 + dz), ry, rx, rz);
  }
  // the postcard spinner: cards in its wire pockets; take one (it goes in the hands) for $1 at the till
  {
    const base = at('postcards');
    for (let k = 0; k < 4; k++) for (let j = 0; j < 3; j++) {
      const a = Math.PI / 4 + k * Math.PI / 2;
      const src = part(sv, `sv_postcard_${(k + j) % 4}`);
      if (!src) continue;
      src.position.copy(base).add(new THREE.Vector3(Math.cos(a) * 0.16, 0.3 + j * 0.42, Math.sin(a) * -0.16));
      src.rotation.set(-0.12, Math.PI / 2 - a, 0, 'YXZ');
      annex.add(src);
      registerInteractable(src, {
        kind: 'custom', label: () => 'Take a postcard  $1', reach: 2.2,
        use: () => {
          if (g.hands?.busy) return;
          const c = spawn(`sv_postcard_${(k + j) % 4}`, 'sv_postcard', src.position.clone(), 0, false);
          if (c) { const pp = c.userData.physProp; if (pp?.body) { (c.userData.__interact as { use: (x: unknown) => void }).use({ game: g, held: '', point: c.position }); } }
        },
      });
    }
  }
  // the honour till: a cash box and a hand-lettered card
  const till = at('till');
  const tillHit = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.2, 0.4), new THREE.MeshBasicMaterial({ visible: false }));
  tillHit.position.copy(till).add(new THREE.Vector3(0, 0.1, 0));
  annex.add(tillHit);
  void loadProp('ammo_box').then((o) => { o.position.copy(till); o.rotation.y = Math.PI / 2; o.scale.setScalar(0.9); annex.add(o); }).catch(() => { /* optional */ });
  registerInteractable(tillHit, {
    kind: 'register', reach: 2.4,
    label: () => { const n = unpaid().length; return n ? `Pay for ${n} souvenir${n > 1 ? 's' : ''}  $${total(unpaid()).toFixed(2)} (honour box)` : 'Honour box: "Pay here, merci! — G.P."'; },
    use: () => {
      const list = unpaid();
      if (!list.length) { floatText.say('<i>A cash box with a slot and a card: PAY HERE · PAYEZ ICI. The honour system. Gérard trusts the tourists more than the locals.</i>', { dur: 5 }); return; }
      const sum = total(list);
      if (g.inv.money < sum) { floatText.say(`<i>$${sum.toFixed(2)}. You have $${g.inv.money.toFixed(2)}. Put something back.</i>`, { dur: 4 }); return; }
      g.inv.money = Math.round((g.inv.money - sum) * 100) / 100;
      for (const o of list) o.userData.unpaid = false;
      g.sound('coins', tillHit.getWorldPosition(new THREE.Vector3()), 0.8);
      g.readPaper([
        { t: 'h', text: 'KETTLE LAKE TOURIST CENTRE', hand: 'type' }, { t: 'small', text: 'Centre d\'accueil · Réserve faunique', hand: 'type' }, { t: 'line' },
        ...list.map((o): Block => ({ t: 'p', text: `${SOUVENIRS[o.userData.souvenir as string].name}  $${SOUVENIRS[o.userData.souvenir as string].price.toFixed(2)}`, hand: 'type' })),
        { t: 'line' }, { t: 'p', text: `Total  $${sum.toFixed(2)}`, hand: 'type' }, { t: 'gap', h: 10 }, { t: 'small', text: 'Merci! Watch for him on the way home.', hand: 'type' },
      ], 770 + list.length);
    },
  });
  function unpaid(): THREE.Object3D[] {
    const here = tillHit.getWorldPosition(new THREE.Vector3());
    const list = propsNear(here, 3.2).map((p) => p.obj).filter((o) => o.userData.souvenir && o.userData.unpaid && o.userData.taken);
    const h = g.hands?.held;
    if (h?.kind === 'carry' && h.obj?.userData?.souvenir && h.obj.userData.unpaid && !list.includes(h.obj)) list.push(h.obj);
    return list;
  }
  function total(list: THREE.Object3D[]): number { return Math.round(list.reduce((s, o) => s + SOUVENIRS[o.userData.souvenir as string].price, 0) * 100) / 100; }
}

// Big Foot Billy: press the button and the bust turns to you and sings (a bar of something nobody has the rights to)
const SONGS = [
  '♪ Oh I\'m a big ol\' fella from the Kettle Lake shore, I\'ve got nine-foot shoulders and a one-room store ♪',
  '♪ Don\'t look for me, honey, I\'m behind the tree, the one that\'s breathing, yeah, that\'s me ♪',
  '♪ Hair on my back and moss on my toes, where I\'m going, nobody knows ♪',
];
let song = 0;
// eslint-disable-next-line @typescript-eslint/no-explicit-any
function billySings(g: any, o: THREE.Object3D): void {
  const head = o.getObjectByName('billy_head');
  g.sound('bigfoot_whoop', o.getWorldPosition(new THREE.Vector3()), 0.25, 1.6);
  floatText.say(`<i>${SONGS[song++ % SONGS.length]}</i>`, { dur: 5 });
  if (!head) return;
  const r0 = head.rotation.y;
  let t = 0;
  const step = (dt: number) => {
    t += dt;
    head.rotation.y = r0 + Math.sin(Math.min(1, t * 2) * Math.PI / 2) * 0.7 * (t < 3.6 ? 1 : Math.max(0, 1 - (t - 3.6) * 2));
    head.rotation.x = Math.sin(t * 14) * 0.08 * (t < 3.6 ? 1 : 0);
    if (t > 4.2) { head.rotation.set(0, r0, 0); t = -1e9; queueMicrotask(() => { const i = g.updaters.indexOf(step); if (i >= 0) g.updaters.splice(i, 1); }); }
  };
  g.updaters.push(step);
}
