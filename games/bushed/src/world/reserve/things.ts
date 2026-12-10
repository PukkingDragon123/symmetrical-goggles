// r11-world: the reserve's small interactive things. Each factory builds its moving part (low-poly, r_* scan
// materials) at a base-frame pose of a Site, registers it (registerInteractable: a label, a sound, its motion), and
// pushes its animation onto the site's updates (which only run while the site is in range).
import * as THREE from 'three';
import { registerInteractable, hingedDoor, type InteractCtx } from '../../game/interact';
import { makePhysical } from '../../game/physprops';
import { audio, type Voice } from '../../audio/audio';
import { hud } from '../../ui/hud';
import { heightAt, WORLD } from '../layout';
import { Site, part, V } from './kit';
import { signDecal, type SignSpec } from './mats';
import { typeFit } from '../../ui/typeset';

type G = any; // the game (loosely typed like the interaction contract)

const say = (t: string, d = 4) => hud.say(`<i>${t}</i>`, d);
let _seed = 1;
const rnd = () => { _seed = (_seed * 16807) % 2147483647; return (_seed - 1) / 2147483646; };
const pick = <T,>(a: T[]): T => a[Math.floor(Math.random() * a.length)];

/** the game's collectibles (pins, postcards): counted in flags */
export function collect(g: G, kind: string, id: string, total: number, name: string): void {
  const k = `r11:${kind}:${id}`;
  if (g.flags.has(k)) return;
  g.flags.add(k);
  const n = [...g.flags].filter((f: string) => f.startsWith(`r11:${kind}:`)).length;
  g.sound('pickup', undefined, 0.7);
  say(`${name}  (${n} of ${total})`, 4.5);
}

// ------------------------------------------------------------------------------------------------ doors
export interface DoorAt { x: number; y: number; z: number; ry: number; w: number; h: number; /** r12-buildings: the model's own leaf */ leaf?: THREE.Object3D | null }
/** a hinged door leaf in a doorway (opens outward); `mat` the slab */
export function door(s: Site, d: DoorAt, o: { mat?: string; locked?: () => boolean; lockedSay?: () => string; moon?: boolean; inward?: boolean } = {}): void {
  const leaf = d.leaf ?? part((ms) => { // r12-buildings: a building model brings its own leaf
    ms.box(o.mat ?? 'r_planks', d.w / 2, d.h / 2, 0.02, d.w - 0.02, d.h - 0.02, 0.045);
    ms.box('r_planks', d.w / 2, d.h * 0.25, 0.05, d.w - 0.1, 0.1, 0.025);
    ms.box('r_planks', d.w / 2, d.h * 0.75, 0.05, d.w - 0.1, 0.1, 0.025);
    ms.box('r_iron', d.w - 0.1, d.h * 0.48, 0.07, 0.03, 0.14, 0.04);
    if (o.moon) ms.box('r_black', d.w / 2, d.h * 0.86, 0.0, 0.16, 0.16, 0.06);
  }, 'reserve_door');
  s.put(leaf, d.x, d.y, d.z, d.ry);
  leaf.userData.keepFar = true; // a building keeps its doors at any distance (no hole in the wall)
  const dd = hingedDoor(leaf, {
    openAngle: o.inward ? -1.6 : 1.6,
    locked: o.locked,
    onSound: (open) => { audio.play(open ? 'door_creak_open' : 'door_creak_close', { pos: leaf.getWorldPosition(new THREE.Vector3()), vol: 0.7 }); },
  });
  if (o.locked) {
    const base = dd.label;
    dd.label = () => (o.locked!() ? 'Knock' : base(undefined as never));
    const use = dd.use;
    dd.use = (ctx: InteractCtx) => {
      if (o.locked!()) { audio.play('door_shut', { pos: ctx.point, vol: 0.35, rate: 1.6 }); setTimeout(() => audio.play('door_shut', { pos: ctx.point, vol: 0.3, rate: 1.7 }), 260); if (o.lockedSay) setTimeout(() => say(o.lockedSay!(), 4), 900); return; }
      use(ctx);
    };
  }
  s.ups.push((dt) => dd.update(dt));
}

// ------------------------------------------------------------------------------------------------ water pump
/** a cast-iron hand pump on a concrete pad: pump the handle and water comes after a few strokes */
export function pump(s: Site, g: G, x: number, z: number, ry = 0): void {
  const y = s.gy(x, z);
  s.at(x, y, z, ry);
  s.ms.box('r_concrete', 0, 0.05, 0, 1.1, 0.12, 1.1, { skip: 'b' });
  s.ms.box('r_greenmetal', 0, 0.55, 0, 0.16, 1.0, 0.16);
  s.ms.box('r_greenmetal', 0, 1.1, 0, 0.22, 0.14, 0.22);
  s.ms.box('r_greenmetal', 0, 0.86, 0.17, 0.07, 0.07, 0.3);
  s.ms.box('r_rustmetal', 0, 0.2, 0.42, 0.3, 0.3, 0.06); // a bucket hook plate
  const handle = part((ms) => { ms.box('r_greenmetal', 0, 0, -0.32, 0.05, 0.05, 0.7); ms.box('r_black', 0, 0, -0.7, 0.07, 0.07, 0.16); }, 'pump_handle');
  const [hx, hz] = s.sub(x, z, ry, 0, -0.08);
  s.put(handle, hx, y + 1.17, hz, ry);
  const water = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.035, 0.75, 6, 1, true), new THREE.MeshStandardMaterial({ color: 0x9fb8c0, roughness: 0.05, transparent: true, opacity: 0.7 }));
  const [wx, wz] = s.sub(x, z, ry, 0, 0.3);
  s.put(water, wx, y + 0.47, wz);
  water.visible = false;
  let a = 0, t = 0, strokes = 0, flow = 0;
  registerInteractable(handle, {
    kind: 'custom', label: () => (flow > 0 ? 'Keep pumping' : 'Work the pump'), reach: 2.4,
    use: (ctx) => {
      if (t > 0) return;
      t = 0.7; strokes++;
      audio.play('pump_stroke', { pos: ctx.point, vol: 0.8 });
      if (strokes >= 3) {
        flow = 2.2;
        if (strokes === 3) audio.play('water_splash', { pos: ctx.point, vol: 0.4, rate: 1.4 });
        if (strokes === 3 && !g.flags.has('r11:pump_tip')) { g.flags.add('r11:pump_tip'); say('Cold enough to hurt your teeth. Tastes of iron.'); }
      }
    },
  });
  s.ups.push((dt) => {
    if (t > 0) { t -= dt; a = Math.sin((1 - Math.max(0, t) / 0.7) * Math.PI) * 0.55; } else a *= 0.9;
    handle.rotation.x = -a;
    if (flow > 0) { flow -= dt; water.visible = true; water.scale.x = water.scale.z = 0.7 + 0.3 * Math.sin(flow * 40); } else { water.visible = false; strokes = Math.min(strokes, 2); if (t <= 0 && flow <= 0 && strokes > 0 && Math.random() < dt * 0.2) strokes = 0; }
  });
}

// ------------------------------------------------------------------------------------------------ bells and chimes
/** a bell on a post or a gallows frame: pull the rope */
export function bell(s: Site, x: number, y: number, z: number, ry = 0, o: { big?: boolean; snd?: string; label?: string; onRing?: () => void } = {}): THREE.Object3D {
  const r = o.big ? 0.32 : 0.14;
  const b = part((ms) => {
    const n = 8;
    for (let i = 0; i < n; i++) {
      const a0 = (i / n) * Math.PI * 2, a1 = ((i + 1) / n) * Math.PI * 2;
      const P = (a: number, yy: number, rr: number) => V(Math.cos(a) * rr, yy, Math.sin(a) * rr);
      ms.quadN('r_brass', P(a0, -r * 1.5, r), P(a1, -r * 1.5, r), P(a1, -r * 0.3, r * 0.6), P(a0, -r * 0.3, r * 0.6), P((a0 + a1) / 2, 0, 1));
      ms.quadN('r_brass', P(a0, -r * 0.3, r * 0.6), P(a1, -r * 0.3, r * 0.6), P(a1, 0, r * 0.25), P(a0, 0, r * 0.25), P((a0 + a1) / 2, 0.6, 1));
      ms.quadN('r_black', P(a0, -r * 1.5, r), P(a1, -r * 1.5, r), P(a1, -r * 1.5, r * 0.1), P(a0, -r * 1.5, r * 0.1), V(0, -1, 0));
    }
    ms.box('r_iron', 0, -r * 1.4, 0, r * 0.25, r * 0.25, r * 0.25);
    ms.tube('r_rope', [V(0, -r * 1.4, 0), V(0.02, -r * 1.4 - 0.9, 0.05)], 0.012, 4);
  }, 'bell');
  s.put(b, x, y, z, ry);
  let sw = 0, sv = 0;
  registerInteractable(b, {
    kind: 'custom', label: () => o.label ?? 'Ring the bell', reach: 2.6,
    use: (ctx) => { sv += 2.2; audio.play(o.snd ?? (o.big ? 'bell_big' : 'bell_dock'), { pos: ctx.point, vol: 1 }); o.onRing?.(); },
  });
  s.ups.push((dt) => { sv += -sw * 30 * dt - sv * 1.2 * dt; sw += sv * dt; b.rotation.z = sw * 0.6; });
  return b;
}

/** a wind chime under an eave: brush it */
export function windChime(s: Site, x: number, y: number, z: number): void {
  const c = part((ms) => {
    ms.box('r_planks', 0, 0, 0, 0.18, 0.02, 0.18);
    for (let i = 0; i < 5; i++) { const a = (i / 5) * Math.PI * 2; ms.box('r_chrome', Math.cos(a) * 0.07, -0.14 - (i % 3) * 0.05, Math.sin(a) * 0.07, 0.015, 0.22 + (i % 3) * 0.08, 0.015); }
  }, 'chime');
  s.put(c, x, y, z);
  let k = 0;
  registerInteractable(c, { kind: 'custom', label: () => 'Brush the chimes', reach: 2.4, use: (ctx) => { k = 1.5; audio.play('chime', { pos: ctx.point, vol: 0.8 }); } });
  s.ups.push((dt) => { k = Math.max(0, k - dt); const w = Math.sin(performance.now() * 0.004) * (0.05 + k * 0.2); c.rotation.z = w; c.rotation.x = w * 0.6; if (Math.random() < dt * 0.04) audio.play('chime', { pos: c.position, vol: 0.25 }); });
}

// ------------------------------------------------------------------------------------------------ swings
/** a plank swing (or a tyre) on two ropes from a frame or a branch: push it */
export function swing(s: Site, x: number, top: number, z: number, ry = 0, tyre = false): void {
  const L = top - 0.55;
  const sw = part((ms) => {
    for (const sx of [-0.22, 0.22]) ms.tube('r_rope', [V(tyre ? 0 : sx, 0, 0), V(tyre ? sx * 0.5 : sx, -L, 0)], 0.015, 4);
    if (tyre) {
      const n = 8, R = 0.32;
      for (let i = 0; i < n; i++) { const a0 = (i / n) * Math.PI * 2, a1 = ((i + 1) / n) * Math.PI * 2; ms.tube('rubber', [V(Math.cos(a0) * R, -L - 0.1, Math.sin(a0) * R * 0.3), V(Math.cos(a1) * R, -L - 0.1, Math.sin(a1) * R * 0.3)], 0.09, 5); }
    } else ms.box('r_planks', 0, -L, 0, 0.6, 0.04, 0.22);
  }, 'swing');
  s.put(sw, x, s.gy(x, z) + top, z, ry);
  let a = 0, v = 0;
  registerInteractable(sw, { kind: 'custom', label: () => 'Give it a push', reach: 2.6, use: (ctx) => { v += 1.6; audio.play('creak', { pos: ctx.point, vol: 0.6 }); } });
  let last = 0;
  s.ups.push((dt) => {
    v += (-9.8 / L) * Math.sin(a) * dt - v * 0.12 * dt; a += v * dt; sw.rotation.x = a;
    if (Math.abs(a) > 0.25 && Math.sign(v) !== last) { last = Math.sign(v); audio.play('creak', { pos: sw.position, vol: Math.min(0.5, Math.abs(a)), rate: 0.9 + Math.random() * 0.2 }); }
  });
}

// ------------------------------------------------------------------------------------------------ radio
const BULLETINS = [
  'CKLB Grosnez, 98.1. Fog advisory for the lakes overnight. Small craft should stay off Lac des Brumes after dark.',
  '...frost tonight, minus three in the low spots. Bring in your tomatoes and your dogs...',
  '...the fire hazard in the reserve is MODERATE. Campfires in the rings only, folks...',
  '...and a reminder from the Ministry: the reserve gate closes at ten. Tents, not hammocks, in bear country...',
  '...caller says she saw it again off the Brumes point. Long neck, she says, like a stovepipe. Okay Thérèse...',
  '...the Grosnez Legion bingo is cancelled on account of the bingo caller is fishing...',
  '...weather for the reserve: cloudy, clearing late, mist on the water by morning. It always is...',
];
/** a transistor / two-way radio: switch it on for static and the local station */
export function radio(s: Site, x: number, y: number, z: number, ry = 0): void {
  const r = part((ms) => {
    ms.box('r_black', 0, 0.09, 0, 0.32, 0.18, 0.1);
    ms.box('r_chrome', 0.07, 0.09, 0.052, 0.12, 0.1, 0.01);
    ms.box('r_brass', -0.08, 0.12, 0.055, 0.04, 0.04, 0.02);
    ms.tube('r_chrome', [V(0.13, 0.18, 0), V(0.2, 0.45, -0.05)], 0.004, 3);
  }, 'radio');
  s.put(r, x, y, z, ry);
  let on = false, v: Voice | null = null, t = 0;
  registerInteractable(r, {
    kind: 'switch', label: () => (on ? 'Turn the radio off' : 'Turn the radio on'), reach: 2.2,
    use: (ctx) => {
      on = !on;
      audio.play('radio_tune', { pos: ctx.point, vol: 0.6 });
      if (on) { v = audio.play('radio_static', { pos: r.getWorldPosition(new THREE.Vector3()), vol: 0.35, loop: true }); t = 1.2; } else { v?.stop(0.2); v = null; }
    },
  });
  s.ups.push((dt) => { if (!on) return; t -= dt; if (t <= 0) { t = 14 + Math.random() * 10; hud.say(`<i>(radio)</i> ${pick(BULLETINS)}`, 7); } });
}

// ------------------------------------------------------------------------------------------------ campfire
/** a fire ring you can light with matches: flames, light, crackle and warmth until it burns down */
export function lightableFire(s: Site, g: G, x: number, z: number): void {
  const y = s.gy(x, z);
  const wood = part((ms) => {
    for (let i = 0; i < 5; i++) { const a = (i / 5) * Math.PI * 2; ms.tube('r_bark', [V(Math.cos(a) * 0.32, 0.05, Math.sin(a) * 0.32), V(Math.cos(a) * 0.04, 0.42, Math.sin(a) * 0.04)], 0.05, 5); }
  }, 'fire_wood');
  s.put(wood, x, y, z);
  const fmat = new THREE.MeshBasicMaterial({ color: 0xffa040, transparent: true, opacity: 0.85, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const flames = new THREE.Group();
  for (let i = 0; i < 3; i++) { const f = new THREE.Mesh(new THREE.ConeGeometry(0.2 - i * 0.04, 0.7 + i * 0.15, 5, 1, true), fmat); f.position.set((i - 1) * 0.08, 0.38 + i * 0.05, (i % 2) * 0.06); flames.add(f); }
  s.put(flames, x, y, z);
  flames.visible = false;
  const light = new THREE.PointLight(0xff9a50, 0, 12, 1.8);
  s.put(light, x, y + 0.8, z);
  light.visible = false;
  let level = 0, v: Voice | null = null;
  const pos = s.w(x, y, z);
  g.fires?.push({ pos, level: () => level });
  registerInteractable(wood, {
    kind: 'stove', reach: 2.4,
    label: () => (level > 0.05 ? 'Warm your hands' : g.owns('matches') ? 'Light the fire' : 'Light the fire (no matches)'),
    use: (ctx) => {
      if (level > 0.05) { say(pick(['Spruce pitch pops and spits. Smells like every fall of my life.', 'The kind of warm that gets right into your knuckles.', 'Somebody before me split this kindling thin. Bless them.'])); return; }
      if (!g.owns('matches')) { say('No matches. Gérard sells them at the store.'); return; }
      audio.play('match_strike', { pos: ctx.point, vol: 0.8 });
      setTimeout(() => audio.play('fire_ignite', { pos: ctx.point, vol: 0.8 }), 400);
      level = 0.01;
    },
  });
  s.ups.push((dt) => {
    if (level <= 0) return;
    level = level < 1 && level > 0.009 ? Math.min(1, level + dt * 0.25) : level;
    if (level >= 1) level = 0.999;
    // a fire burns about ten game-hours of wood (here: a few real minutes per hour)
    level -= dt * 0.0008;
    flames.visible = level > 0.05;
    const f = 0.8 + 0.2 * Math.sin(performance.now() * 0.02) * Math.sin(performance.now() * 0.013);
    flames.scale.set(level * f, level * (0.8 + 0.3 * f), level * f);
    flames.rotation.y += dt * 1.3;
    light.intensity = level * 6 * f;
    light.visible = level > 0.05;
    if (level > 0.05 && !v) v = audio.play('fire_camp', { pos: flames.getWorldPosition(new THREE.Vector3()), vol: 0.7, loop: true });
    if (level <= 0.05 && v) { v.stop(1); v = null; level = 0; light.visible = false; flames.visible = false; }
  });
}

// ------------------------------------------------------------------------------------------------ cooler
/** a camp cooler: lift the lid (a cold one inside, once a day) */
export function cooler(s: Site, g: G, x: number, z: number, ry = 0, color = 'r_red'): void {
  const y = s.gy(x, z);
  s.at(x, y, z, ry);
  s.ms.box(color, 0, 0.2, 0, 0.62, 0.36, 0.38);
  s.ms.box('r_white', 0, 0.04, 0, 0.64, 0.08, 0.4, { skip: 'b' });
  for (const sx of [-1, 1]) s.ms.box('r_white', sx * 0.33, 0.3, 0, 0.04, 0.04, 0.18);
  s.ms.box('r_glass', 0, 0.37, 0, 0.56, 0.01, 0.32);
  const lid = part((ms) => { ms.box('r_white', 0, 0.03, 0.19, 0.64, 0.06, 0.4); ms.box(color, 0, 0.065, 0.19, 0.5, 0.012, 0.3); }, 'cooler_lid');
  const [lx, lz] = s.sub(x, z, ry, 0, -0.2);
  s.put(lid, lx, y + 0.38, lz, ry);
  let open = false, a = 0;
  registerInteractable(lid, {
    kind: 'container', reach: 2.2, label: () => (open ? 'Close the cooler' : 'Open the cooler'),
    use: (ctx) => {
      open = !open;
      audio.play(open ? 'pot_lid' : 'drawer_close', { pos: ctx.point, vol: 0.6, rate: 0.8 });
      const k = `r11:cooler:${Math.round(x)}:${Math.round(z)}:${g.day}`;
      if (open && !g.flags.has(k)) {
        g.flags.add(k);
        const it = pick(['beer', 'beer', 'eggs', 'bacon', 'fish', '']);
        if (it) { g.give(it, 1); say(it === 'beer' ? 'A Labatt, floating in meltwater. Finders keepers.' : it === 'fish' ? 'A lake trout on ice, wrapped in the Grosnez Gazette.' : `Somebody\'s ${it}, still cold. They won\'t miss it. Probably.`); }
        else say('Meltwater and a soggy hot-dog bun.');
      }
    },
  });
  s.ups.push((dt) => { a += ((open ? -1.9 : 0) - a) * Math.min(1, dt * 8); lid.rotation.x = a; });
}

// ------------------------------------------------------------------------------------------------ mailbox
/** a rural mailbox on a post with the family name: open it (a letter, a flyer) */
export function mailbox(s: Site, g: G, x: number, z: number, ry: number, name: string, mail: string[]): void {
  const y = s.gy(x, z);
  s.at(x, y, z, ry);
  s.ms.box('r_logs', 0, 0.55, -0.1, 0.1, 1.3, 0.1, { skip: 'b' });
  s.ms.box('r_planks', 0, 1.12, 0, 0.25, 0.04, 0.55);
  s.ms.box('r_greenmetal', 0, 1.25, 0, 0.22, 0.2, 0.48);
  const spec: SignSpec = { w: 48, h: 14, lines: [{ text: name.toUpperCase(), face: 'label', color: '#f0ebe0' }] };
  const lbl = new THREE.Mesh(new THREE.PlaneGeometry(0.44, 0.13), signDecal(spec));
  const [px, pz] = s.sub(x, z, ry, 0.112, 0);
  s.put(lbl, px, y + 1.25, pz, ry + Math.PI / 2);
  const lbl2 = new THREE.Mesh(lbl.geometry, lbl.material);
  const [qx, qz] = s.sub(x, z, ry, -0.112, 0);
  s.put(lbl2, qx, y + 1.25, qz, ry - Math.PI / 2);
  const flag = part((ms) => { ms.box('r_red', 0, 0.12, 0, 0.015, 0.24, 0.03); ms.box('r_red', 0, 0.2, 0.06, 0.015, 0.08, 0.12); }, 'flag');
  const [fx, fz] = s.sub(x, z, ry, 0.12, -0.1);
  s.put(flag, fx, y + 1.18, fz, ry);
  const lid = part((ms) => ms.box('r_greenmetal', 0, 0.1, 0.01, 0.23, 0.21, 0.02), 'mail_door');
  const [dx, dz] = s.sub(x, z, ry, 0, 0.245);
  s.put(lid, dx, y + 1.15, dz, ry);
  let open = false, a = 0, read = 0;
  const hasMail = () => !g.flags.has(`r11:mail:${name}:${g.day}`);
  registerInteractable(lid, {
    kind: 'container', reach: 2.2, label: () => (open ? 'Close the mailbox' : `Open ${name}'s mailbox`),
    use: (ctx) => {
      open = !open;
      audio.play('metal_clank', { pos: ctx.point, vol: 0.35, rate: 1.5 });
      if (open && hasMail()) { g.flags.add(`r11:mail:${name}:${g.day}`); say(mail[read++ % mail.length], 6); }
      else if (open) say('Empty. Nosy.');
    },
  });
  s.ups.push((dt) => { a += ((open ? 1.5 : 0) - a) * Math.min(1, dt * 9); lid.rotation.x = a; flag.rotation.x = hasMail() ? -Math.PI / 2 : 0; });
}

// ------------------------------------------------------------------------------------------------ trail camera
export function trailCam(s: Site, g: G, x: number, z: number, ry: number, shots: string[]): void {
  const y = s.gy(x, z);
  const cam = part((ms) => { ms.box('r_canvas_green', 0, 0, 0, 0.14, 0.2, 0.09); ms.box('r_black', 0, 0.04, 0.046, 0.05, 0.05, 0.01); ms.box('r_glass', 0.03, -0.04, 0.046, 0.04, 0.04, 0.01); ms.box('r_black', 0, 0, -0.05, 0.2, 0.03, 0.01); }, 'trailcam');
  s.put(cam, x, y + 1.2, z, ry);
  let i = 0;
  registerInteractable(cam, {
    kind: 'custom', reach: 2.2, label: () => 'Check the trail camera',
    use: (ctx) => {
      audio.play('flashlight_click', { pos: ctx.point, vol: 0.6 });
      say(`Trail cam, ${shots.length} pictures. ${shots[i++ % shots.length]}`, 6.5);
      if (i === shots.length) g.flags.add(`r11:trailcam:${Math.round(x)}`);
    },
  });
}

// ------------------------------------------------------------------------------------------------ hunting stand
/** a ladder stand against a tree: climb up for the view, climb down again */
export function huntingStand(s: Site, g: G, x: number, z: number, ry: number): void {
  const y = s.gy(x, z), H = 4.2;
  s.at(x, y, z, ry);
  const ms = s.ms;
  for (const sx of [-0.3, 0.3]) ms.tube('r_greenmetal', [V(sx, 0, 1.6), V(sx, H, 0.2)], 0.03, 4);
  for (let k = 1; k < 12; k++) { const t = k / 12; ms.tube('r_greenmetal', [V(-0.3, H * t, 1.6 - 1.4 * t), V(0.3, H * t, 1.6 - 1.4 * t)], 0.015, 3); }
  ms.box('r_planks', 0, H, -0.2, 0.9, 0.06, 0.9);
  for (const sx of [-1, 1]) ms.box('r_greenmetal', sx * 0.45, H + 0.45, -0.2, 0.03, 0.9, 0.9);
  ms.box('r_greenmetal', 0, H + 0.9, -0.62, 0.9, 0.03, 0.03);
  ms.box('r_canvas_green', 0, H + 0.55, -0.66, 0.9, 0.7, 0.02);
  ms.box('r_canvas', 0, H + 0.42, -0.4, 0.5, 0.08, 0.4);
  // the tree it is strapped to
  ms.tube('r_bark', [V(0, -0.3, -0.85), V(0.05, H + 5, -0.85)], 0.24, 7);
  ms.tube('r_canvas_orange', [V(-0.25, H - 0.4, -0.62), V(0.25, H - 0.4, -0.62)], 0.02, 3);
  const [tx, tz] = s.sub(x, z, ry, 0, -0.85);
  s.col(tx, y + 4, tz, 0.25, 4, 0.25, ry);
  const [px, pz] = s.sub(x, z, ry, 0, -0.2);
  s.col(px, y + H - 0.05, pz, 0.45, 0.05, 0.45, ry);
  const ladder = new THREE.Object3D();
  const [lx, lz] = s.sub(x, z, ry, 0, 1.0);
  s.put(ladder, lx, y + 1.5, lz, ry);
  // an invisible pick target along the ladder
  const tgt = new THREE.Mesh(new THREE.BoxGeometry(0.7, 3.2, 0.3), new THREE.MeshBasicMaterial({ visible: false }));
  ladder.add(tgt);
  tgt.rotation.x = -0.32;
  registerInteractable(ladder, {
    kind: 'custom', reach: 2.6,
    label: () => (g.player.pos.y > y + s.o.y + 2 ? 'Climb down' : 'Climb the stand'),
    use: () => {
      const up = g.player.pos.y < y + s.o.y + 2;
      const [dx, dz] = s.sub(x, z, ry, 0, 2.3);
      const p = up ? s.w(px, y + H + 0.08, pz) : s.w(dx, 0, dz);
      audio.play('foot_land_wood', { pos: p, vol: 0.6 });
      g.player.teleport(p.x, up ? p.y : null, p.z, g.player.yaw);
      if (up && !g.flags.has('r11:stand')) { g.flags.add('r11:stand'); say('Somebody sat up here a lot of mornings. Cigarette butts, a thermos lid, initials: D.G. + M.G.'); }
    },
  });
}

// ------------------------------------------------------------------------------------------------ bird feeder / birdhouse
export function birdFeeder(s: Site, g: G, x: number, z: number): void {
  const y = s.gy(x, z);
  s.at(x, y, z, 0);
  s.ms.box('r_logs', 0, 0.8, 0, 0.08, 1.8, 0.08, { skip: 'b' });
  const f = part((ms) => {
    ms.box('r_planks', 0, 0, 0, 0.36, 0.03, 0.36);
    ms.box('r_glass', 0, 0.14, 0, 0.18, 0.24, 0.18);
    for (const sx of [-1, 1]) ms.quadN('r_shakes', V(sx * 0.26, 0.24, -0.22), V(sx * 0.26, 0.24, 0.22), V(0, 0.38, 0.22), V(0, 0.38, -0.22), V(sx, 1, 0));
  }, 'feeder');
  s.put(f, x, y + 1.62, z);
  let k = 0;
  registerInteractable(f, {
    kind: 'custom', reach: 2.4, label: () => 'Tap the feeder',
    use: (ctx) => { k = 1; audio.play('bird_songbird', { pos: ctx.point, vol: 0.7 }); if (!g.flags.has('r11:feeder')) { g.flags.add('r11:feeder'); say('Chickadees. Bold as anything. One lands on the axe handle.'); } },
  });
  s.ups.push((dt) => { k = Math.max(0, k - dt); f.rotation.z = Math.sin(performance.now() * 0.03) * k * 0.08; });
}

export function birdhouse(s: Site, g: G, x: number, y: number, z: number, ry: number, note: string): void {
  const b = part((ms) => {
    ms.box('r_siding_red', 0, 0, 0, 0.2, 0.26, 0.2);
    ms.box('r_black', 0, 0.04, 0.101, 0.06, 0.06, 0.005);
    for (const sx of [-1, 1]) ms.quadN('r_shakes_grey', V(sx * 0.15, 0.12, -0.13), V(sx * 0.15, 0.12, 0.13), V(0, 0.22, 0.13), V(0, 0.22, -0.13), V(sx, 1, 0));
    ms.box('r_logs', 0, -0.05, 0.13, 0.015, 0.015, 0.06);
  }, 'birdhouse');
  s.put(b, x, y, z, ry);
  registerInteractable(b, { kind: 'custom', reach: 2.6, label: () => 'Peek in the birdhouse', use: (ctx) => { audio.play('bird_songbird', { pos: ctx.point, vol: 0.5, rate: 1.3 }); say(note, 5); } });
}

// ------------------------------------------------------------------------------------------------ firewood
/** a stacked woodpile (or an honour-box firewood bundle stand): take a split piece */
export function woodpile(s: Site, g: G, x: number, z: number, ry: number, o: { honour?: boolean } = {}): void {
  const y = s.gy(x, z);
  s.at(x, y, z, ry);
  const ms = s.ms;
  for (let row = 0; row < 4; row++) for (let i = 0; i < 9 - row; i++) {
    const px = (i - (8 - row) / 2) * 0.2, py = 0.1 + row * 0.17;
    const n = 5, r = 0.085;
    for (let k = 0; k < n; k++) {
      const a0 = (k / n) * Math.PI * 2 + i, a1 = ((k + 1) / n) * Math.PI * 2 + i;
      ms.quadN('r_bark', V(px + Math.cos(a0) * r, py + Math.sin(a0) * r, -0.45), V(px + Math.cos(a1) * r, py + Math.sin(a1) * r, -0.45), V(px + Math.cos(a1) * r, py + Math.sin(a1) * r, 0.45), V(px + Math.cos(a0) * r, py + Math.sin(a0) * r, 0.45), V(Math.cos((a0 + a1) / 2), Math.sin((a0 + a1) / 2), 0));
      ms.tri('r_endgrain', V(px, py, 0.45), V(px + Math.cos(a0) * r, py + Math.sin(a0) * r, 0.45), V(px + Math.cos(a1) * r, py + Math.sin(a1) * r, 0.45), [0.5, 0.5], [0.5 + Math.cos(a0) * 0.5, 0.5 + Math.sin(a0) * 0.5], [0.5 + Math.cos(a1) * 0.5, 0.5 + Math.sin(a1) * 0.5]);
    }
  }
  ms.box('r_planks', 0, 0.02, 0, 2.0, 0.04, 1.0);
  const tgt = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.75, 0.95), new THREE.MeshBasicMaterial({ visible: false }));
  s.put(tgt, x, y + 0.4, z, ry);
  const [cx, cz] = s.sub(x, z, ry, 0, 0);
  s.col(cx, y + 0.35, cz, 0.9, 0.35, 0.45, ry);
  registerInteractable(tgt, {
    kind: 'custom', reach: 2.4,
    label: () => (o.honour ? 'Take a bundle ($5, honour box)' : 'Take a split'),
    use: (ctx) => {
      if (o.honour) {
        if (g.inv.money < 5) { say('Five dollars in the honour box. I have less than that.'); return; }
        g.inv.money = Math.round((g.inv.money - 5) * 100) / 100;
        audio.play('coins', { pos: ctx.point, vol: 0.7 });
        g.give('bundle', 1);
        say('Five bucks in the slot. Dry maple, tied with baler twine.');
        return;
      }
      audio.play('wood_stack', { pos: ctx.point, vol: 0.7 });
      g.give('firewood', 1);
    },
  });
}

// ------------------------------------------------------------------------------------------------ notes and boards
/** a paper pinned on a board: read it */
export function note(s: Site, g: G, x: number, y: number, z: number, ry: number, title: string, body: string[], o: { w?: number; h?: number; color?: string; hand?: boolean } = {}): void {
  const w = o.w ?? 0.21, h = o.h ?? 0.28;
  // r13-fonts: the paper in 96 x 128 units, set in pixel type at 4x (the label face for the heading; the lines typed in
  // the small pixel face or written in the pixel hand), left-aligned like a real note
  const spec: SignSpec = { w: 96, h: 128, k: 4, bg: o.color ?? '#ece4cf', ink: '#2a2b33', lines: [{ text: title.toUpperCase(), face: 'label', s: typeFit(title.toUpperCase(), 'label', 84, 1.9), y: 15 }, ...body.slice(0, 5).map((t, i) => ({ text: t, face: o.hand ? 'hand' as const : 'small' as const, y: 35 + i * 15, s: o.hand ? 0.66 : 1.05, align: 'left' as const, x: 7, color: o.hand ? '#1f3a78' : undefined }))] };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), signDecal(spec));
  s.put(m, x, y, z, ry);
  m.rotation.z = (rnd() - 0.5) * 0.12;
  registerInteractable(m, {
    kind: 'paper', reach: 2.2, label: () => `Read: ${title}`,
    use: () => { g.readPaper([{ t: 'h', text: title }, ...body.map((t) => ({ t: 'p' as const, text: t, hand: o.hand ? 'caveat' as const : 'type' as const }))], Math.round(x * 7 + z)); },
  });
}

// ------------------------------------------------------------------------------------------------ collectibles
export const PINS: { id: string; name: string }[] = [
  { id: 'gate', name: 'Kettle Lake Reserve pin' }, { id: 'tower', name: 'Fire tower pin' }, { id: 'brumes', name: 'Lac des Brumes pin' },
  { id: 'camp', name: 'Campground pin' }, { id: 'motel', name: 'Motel du Huard pin' }, { id: 'dump', name: '"I survived the Grosnez dump" pin' },
  { id: 'esko', name: 'Trapline pin' }, { id: 'nessie', name: 'Nessie pin (glow in the dark)' },
];
/** an enamel park pin stuck in a post or a board: take it */
export function pin(s: Site, g: G, x: number, y: number, z: number, ry: number, id: string): void {
  const k = `r11:pin:${id}`;
  if (g.flags.has(k)) return;
  const p = part((ms) => { ms.box('r_brass', 0, 0, 0, 0.05, 0.05, 0.01); ms.box('r_red', 0, 0, 0.006, 0.034, 0.034, 0.004); }, 'pin');
  s.put(p, x, y, z, ry);
  const def = PINS.find((q) => q.id === id)!;
  registerInteractable(p, {
    kind: 'pickup', reach: 2, label: () => `Take the ${def.name.toLowerCase()}`,
    use: () => { collect(g, 'pin', id, PINS.length, def.name); p.removeFromParent(); },
  });
  s.ups.push(() => { p.rotation.z = Math.sin(performance.now() * 0.002) * 0.05; });
}

/** a postcard rack: take one of each (a set to collect) */
export const POSTCARDS = ['Greetings from Kettle Lake!', 'Lac des Brumes at dawn', 'The Grosnez fire tower, 1958', 'Moose crossing, Route 117', 'Main Street, Grosnez', 'Motel du Huard: colour TV!', 'Nessie of Lac des Brumes (artist\'s impression)', 'The big loon of Grosnez'];
export function postcardRack(s: Site, g: G, x: number, z: number, ry: number, at?: number): void {
  const y = at ?? s.gy(x, z); // r12-buildings: `at` = a floor height (a porch deck)
  s.at(x, y, z, ry);
  s.ms.box('r_chrome', 0, 0.75, 0, 0.04, 1.5, 0.04);
  const cards = part((ms) => {
    for (let i = 0; i < 4; i++) for (const sx of [-1, 1]) ms.box(['r_siding_blue', 'r_yellow', 'r_signgreen', 'r_white'][(i + (sx > 0 ? 1 : 0)) % 4], sx * 0.09, 0.3 + i * 0.26, 0.04, 0.15, 0.1, 0.005);
  }, 'cards');
  s.put(cards, x, y + 0.2, z, ry);
  let spin = 0;
  registerInteractable(cards, {
    kind: 'pickup', reach: 2.2, label: () => 'Take a postcard (25¢)',
    use: (ctx) => {
      const left = POSTCARDS.filter((p, i) => !g.flags.has(`r11:card:${i}`));
      if (!left.length) { say('I have the whole set. Nobody to send them to.'); return; }
      if (g.inv.money < 0.25) { say('Twenty-five cents. I don\'t have it.'); return; }
      g.inv.money = Math.round((g.inv.money - 0.25) * 100) / 100;
      audio.play('coin_slot', { pos: ctx.point, vol: 0.6 });
      spin = 1.2;
      const c = left[0];
      collect(g, 'card', String(POSTCARDS.indexOf(c)), POSTCARDS.length, `Postcard: "${c}"`);
    },
  });
  s.ups.push((dt) => { if (spin > 0) { spin -= dt; cards.rotation.y += dt * spin * 4; } });
}

// ------------------------------------------------------------------------------------------------ rock skipping / fishing
const _v = new THREE.Vector3();
/** a shingle beach: pick up a flat stone and skip it out over the water */
export function skipStones(s: Site, g: G, x: number, z: number, ry: number, rings: (x: number, z: number, s: number) => void): void {
  const y = s.gy(x, z);
  const pile = part((ms) => { for (let i = 0; i < 7; i++) ms.box('r_stone', (i % 3) * 0.15 - 0.15, 0.03, Math.floor(i / 3) * 0.14 - 0.1, 0.13, 0.04, 0.1); }, 'stones');
  s.put(pile, x, y, z, ry);
  const stone = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.045, 0.015, 7), new THREE.MeshStandardMaterial({ color: 0x77736c, roughness: 0.8 }));
  stone.visible = false;
  s.group.add(stone);
  let fly: { p: THREE.Vector3; v: THREE.Vector3; hops: number } | null = null;
  let best = 0;
  registerInteractable(pile, {
    kind: 'custom', reach: 2.4, label: () => 'Skip a stone',
    use: () => {
      if (fly) return;
      const cam = g.camera as THREE.Camera;
      cam.getWorldDirection(_v); _v.y = 0; _v.normalize();
      const p = cam.position.clone().addScaledVector(_v, 0.5); p.y -= 0.5;
      fly = { p, v: _v.clone().multiplyScalar(13 + Math.random() * 4).setY(1.2), hops: 0 };
      audio.play('axe_whoosh', { pos: p, vol: 0.4, rate: 1.6 });
      stone.visible = true;
    },
  });
  s.ups.push((dt) => {
    if (!fly) return;
    fly.v.y -= 9.8 * dt;
    fly.p.addScaledVector(fly.v, dt);
    stone.position.copy(fly.p); stone.rotation.y += dt * 30;
    const ground = heightAt(fly.p.x, fly.p.z);
    if (fly.p.y <= WORLD.waterY) {
      if (ground > WORLD.waterY - 0.1) { stone.visible = false; fly = null; return; }
      const sp = Math.hypot(fly.v.x, fly.v.z);
      rings(fly.p.x, fly.p.z, 0.4);
      if (sp > 4 && fly.hops < 12) {
        fly.hops++;
        audio.play('water_plop', { pos: fly.p, vol: 0.6, rate: 1.2 + fly.hops * 0.05 });
        fly.p.y = WORLD.waterY + 0.01; fly.v.y = Math.abs(fly.v.y) * 0.55 + 0.8; fly.v.x *= 0.78; fly.v.z *= 0.78;
      } else {
        audio.play('water_plop', { pos: fly.p, vol: 0.7, rate: 0.8 });
        const n = fly.hops;
        best = Math.max(best, n);
        say(n === 0 ? 'Plunk. Straight down.' : n < 4 ? `${n} skip${n > 1 ? 's' : ''}.` : n < 8 ? `${n} skips! Not bad.` : `${n} SKIPS. Marcel will never believe it.`, 3);
        if (n >= 8) g.flags.add('r11:skip8');
        stone.visible = false; fly = null;
      }
    }
  });
}

/** a fishing spot (an old rod holder at the end of the dock): sit a while and something bites */
export function fishingSpot(s: Site, g: G, x: number, y: number, z: number, ry: number): void {
  const rod = part((ms) => {
    ms.box('r_planks', 0, 0, 0, 0.2, 0.3, 0.06);
    ms.tube('r_black', [V(0, 0.1, 0.05), V(0, 1.2, 1.4), V(0, 1.5, 2.2)], 0.012, 3);
    ms.box('r_chrome', 0, 0.25, 0.12, 0.08, 0.08, 0.06);
  }, 'rod');
  s.put(rod, x, y, z, ry);
  let t = 0, waiting = false;
  registerInteractable(rod, {
    kind: 'custom', reach: 2.4, label: () => (waiting ? 'Reel in' : 'Cast a line'),
    use: (ctx) => {
      if (!waiting) { waiting = true; t = 6 + Math.random() * 10; audio.play('axe_whoosh', { pos: ctx.point, vol: 0.5, rate: 1.2 }); setTimeout(() => audio.play('water_plop', { pos: ctx.point, vol: 0.5 }), 500); say('Line\'s in. Wait for it.', 2.5); return; }
      waiting = false;
      if (t > 1.5) { say('Too soon. Bare hook.'); return; }
      audio.play('water_splash', { pos: ctx.point, vol: 0.6, rate: 1.3 });
      if (Math.random() < 0.7) { g.give('fish', 1); say(pick(['A lake trout! Cold and fighting.', 'A fat yellow perch. That\'s supper.', 'A trout, a small one. It counts.'])); }
      else say(pick(['A boot. Size eleven. No foot in it, thank God.', 'Weed. A whole lake\'s worth.', 'Something big took the hook and the leader with it. Something very big.']));
    },
  });
  s.ups.push((dt) => {
    if (!waiting) { rod.rotation.x = 0; return; }
    t -= dt;
    rod.rotation.x = t < 1.5 && t > -2 ? Math.sin(performance.now() * 0.03) * 0.05 : 0;
    if (t < 1.5 && t + dt >= 1.5) { audio.play('water_plop', { pos: rod.position, vol: 0.5, rate: 1.4 }); say('A bite!', 1.5); }
    if (t < -3) { waiting = false; say('It got away.', 2); }
  });
}

// ------------------------------------------------------------------------------------------------ misc
/** a self-registration post at the campground: fill in the envelope */
export function selfReg(s: Site, g: G, x: number, z: number, ry: number): void {
  const y = s.gy(x, z);
  const box = part((ms) => { ms.box('r_bluemetal', 0, 0, 0, 0.3, 0.36, 0.2); ms.box('r_black', 0, 0.12, 0.101, 0.2, 0.02, 0.005); }, 'regbox');
  s.at(x, y, z, ry);
  s.ms.box('r_logs', 0, 0.6, -0.12, 0.12, 1.3, 0.12, { skip: 'b' });
  s.put(box, x, y + 1.1, z, ry);
  registerInteractable(box, {
    kind: 'custom', reach: 2.2, label: () => (g.flags.has(`r11:reg:${g.day}`) ? 'Registered for tonight' : 'Register a site ($12)'),
    use: (ctx) => {
      if (g.flags.has(`r11:reg:${g.day}`)) return;
      if (g.inv.money < 12) { say('Twelve dollars a night. I\'m short. Megan won\'t check. Probably.'); return; }
      g.inv.money = Math.round((g.inv.money - 12) * 100) / 100;
      g.flags.add(`r11:reg:${g.day}`);
      audio.play('paper_rustle', { pos: ctx.point, vol: 0.7 });
      say('Name, plate, nights. Twelve dollars in the envelope, the stub on the post. Very official.');
    },
  });
}

/** a payphone: lift the handset (a quarter gets you a voice) */
export function payphone(s: Site, g: G, x: number, z: number, ry: number): void {
  const y = s.gy(x, z);
  s.at(x, y, z, ry);
  s.ms.box('r_chrome', 0, 0.9, -0.1, 0.1, 1.8, 0.1, { skip: 'b' });
  s.ms.box('r_bluemetal', 0, 1.5, 0, 0.5, 0.8, 0.3);
  s.ms.box('r_chrome', 0, 1.45, 0.16, 0.32, 0.5, 0.03);
  s.ms.box('r_black', 0, 1.5, 0.18, 0.12, 0.18, 0.02);
  const hs = part((ms) => { ms.box('r_black', 0, 0, 0, 0.06, 0.24, 0.06); ms.box('r_black', 0, 0.12, 0.03, 0.07, 0.06, 0.07); ms.box('r_black', 0, -0.12, 0.03, 0.07, 0.06, 0.07); }, 'handset');
  const [hx, hz] = s.sub(x, z, ry, -0.2, 0.2);
  s.put(hs, hx, y + 1.5, hz, ry);
  const calls = ['"...Ray? Ray, is that you? You owe me forty dollars." Click.', 'A recording: "The number you have dialled is not in service in the reserve."', '"Grosnez taxi. We don\'t go past the dump after dark. Nobody does." Click.', 'Breathing. Slow, wet breathing, and water lapping. Then the dial tone.', '"Motel du Huard, Thérèse speaking. Room six is free. Don\'t take room seven."'];
  let i = 0;
  registerInteractable(hs, {
    kind: 'custom', reach: 2.2, label: () => 'Make a call (25¢)',
    use: (ctx) => {
      if (g.inv.money < 0.25) { audio.play('radio_static', { pos: ctx.point, vol: 0.2 }); say('Dial tone. I need a quarter.'); return; }
      g.inv.money = Math.round((g.inv.money - 0.25) * 100) / 100;
      audio.play('coin_slot', { pos: ctx.point, vol: 0.7 });
      setTimeout(() => say(calls[i++ % calls.length], 6), 900);
    },
  });
}

/** a vending / ice machine: a quarter (or a few) for a drink */
export function vending(s: Site, g: G, x: number, z: number, ry: number, label = 'Buy a pop ($1.25)', price = 1.25, item = 'coffee'): void {
  const y = s.gy(x, z);
  s.at(x, y, z, ry);
  s.ms.box('r_red', 0, 0.95, 0, 0.9, 1.9, 0.75);
  s.ms.box('r_glass', -0.15, 1.15, 0.38, 0.5, 1.2, 0.01);
  s.ms.box('r_chrome', 0.3, 1.1, 0.38, 0.16, 0.4, 0.02);
  s.ms.box('r_black', 0, 0.3, 0.38, 0.5, 0.18, 0.02);
  const [cx, cz] = s.sub(x, z, ry, 0, 0);
  s.col(cx, y + 0.95, cz, 0.45, 0.95, 0.38, ry);
  const tgt = new THREE.Mesh(new THREE.BoxGeometry(0.92, 1.9, 0.1), new THREE.MeshBasicMaterial({ visible: false }));
  const [tx, tz] = s.sub(x, z, ry, 0, 0.36);
  s.put(tgt, tx, y + 0.95, tz, ry);
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 1.2), new THREE.MeshBasicMaterial({ color: 0xfff4d8, transparent: true, opacity: 0.35 }));
  const [px, pz] = s.sub(x, z, ry, -0.15, 0.392);
  s.put(pane, px, y + 1.15, pz, ry);
  registerInteractable(tgt, {
    kind: 'custom', reach: 2.2, label: () => label,
    use: (ctx) => {
      if (g.inv.money < price) { say('Not enough change.'); return; }
      g.inv.money = Math.round((g.inv.money - price) * 100) / 100;
      audio.play('coin_slot', { pos: ctx.point, vol: 0.7 });
      setTimeout(() => { audio.play('vend', { pos: ctx.point, vol: 0.8 }); g.give(item, 1); }, 500);
    },
  });
}

/** a heavy lid (dumpster, bear-proof bin) that slams */
export function lid(s: Site, x: number, y: number, z: number, ry: number, w: number, d: number, mat = 'r_greenmetal', label = 'Lift the lid', onOpen?: () => void): void {
  const l = part((ms) => ms.box(mat, 0, 0.02, d / 2, w, 0.04, d), 'lid');
  s.put(l, x, y, z, ry);
  let open = false, a = 0;
  registerInteractable(l, {
    kind: 'container', reach: 2.4, label: () => (open ? 'Drop the lid' : label),
    use: (ctx) => { open = !open; audio.play('metal_clank', { pos: ctx.point, vol: open ? 0.5 : 0.9, rate: open ? 1.2 : 0.8 }); if (open) onOpen?.(); },
  });
  s.ups.push((dt) => { a += ((open ? -1.75 : 0) - a) * Math.min(1, dt * (open ? 5 : 14)); l.rotation.x = a; });
}

/** a fire-danger sign with a turnable arrow */
export function fireDanger(s: Site, x: number, z: number, ry: number): void {
  const levels = ['LOW', 'MODERATE', 'HIGH', 'EXTREME'];
  const y = s.gy(x, z);
  const arrow = part((ms) => { ms.box('r_black', 0, 0.22, 0.0, 0.05, 0.44, 0.02); ms.tri('r_black', V(-0.08, 0.42, 0), V(0.08, 0.42, 0), V(0, 0.55, 0), [0, 0], [1, 0], [0.5, 1]); }, 'arrow');
  const [ax, az] = s.sub(x, z, ry, 0, 0.06);
  s.put(arrow, ax, y + 1.55, az, ry);
  let lvl = 1, a = 0;
  const it = {
    kind: 'custom' as const, reach: 2.6, label: () => `Fire danger: ${levels[lvl]}. Turn the arrow`,
    use: (ctx: InteractCtx) => { lvl = (lvl + 1) % 4; audio.play('creak', { pos: ctx.point, vol: 0.4, rate: 1.5 }); },
  };
  registerInteractable(arrow, it);
  // the whole dial face takes the hand, not just the thin arrow (an invisible stand-in over the board)
  const tgt = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 0.95), new THREE.MeshBasicMaterial({ visible: false }));
  s.put(tgt, ax, y + 1.3, az, ry);
  registerInteractable(tgt, it);
  s.ups.push((dt) => { a += ((-1.1 + lvl * 0.73) - a) * Math.min(1, dt * 6); arrow.rotation.z = -a; });
}

/** a boom gate arm that lifts */
export function boomGate(s: Site, x: number, z: number, ry: number, L = 6): void {
  const y = s.gy(x, z);
  s.at(x, y, z, ry);
  s.ms.box('r_concrete', 0, 0.5, 0, 0.45, 1.0, 0.45, { skip: 'b' });
  s.ms.box('r_yellow', 0, 0.95, 0, 0.36, 0.25, 0.36);
  const arm = part((ms) => {
    for (let i = 0; i < 6; i++) ms.box(i % 2 ? 'r_white' : 'r_red', 0.2 + (i + 0.5) * (L / 6), 0, 0, L / 6, 0.1, 0.08);
    ms.box('r_concrete', -0.35, 0, 0, 0.5, 0.18, 0.16);
  }, 'boom');
  s.put(arm, x, y + 1.05, z, ry);
  let up = false, a = 0;
  registerInteractable(arm, {
    kind: 'switch', reach: 2.6, label: () => (up ? 'Lower the gate' : 'Lift the gate'),
    use: (ctx) => { up = !up; audio.play('rope_pulley', { pos: ctx.point, vol: 0.6 }); },
  });
  s.ups.push((dt) => { a += ((up ? 1.45 : 0) - a) * Math.min(1, dt * 2.5); arm.rotation.z = a; });
}

/** small physical camp clutter: cans, a bucket, a jerrycan (low-poly boxes with real masses) */
export function clutter(s: Site, g: G, kind: 'can' | 'bucket' | 'jerry' | 'kettle', x: number, z: number, ry = 0): void {
  const y = s.gy(x, z);
  const o = part((ms) => {
    if (kind === 'can') { ms.box('r_red', 0, 0.06, 0, 0.065, 0.12, 0.065); }
    else if (kind === 'bucket') { ms.box('r_galv', 0, 0.15, 0, 0.28, 0.3, 0.28); ms.tube('r_iron', [V(-0.14, 0.3, 0), V(0, 0.42, 0), V(0.14, 0.3, 0)], 0.006, 3); }
    else if (kind === 'jerry') { ms.box('r_red', 0, 0.22, 0, 0.17, 0.44, 0.34); ms.box('r_black', 0, 0.48, 0.1, 0.05, 0.06, 0.05); }
    else { ms.box('r_bluemetal', 0, 0.09, 0, 0.2, 0.17, 0.2); ms.box('r_bluemetal', 0, 0.12, 0.13, 0.04, 0.04, 0.1); }
  }, `clutter_${kind}`);
  o.position.copy(s.w(x, y + 0.01, z)); o.rotation.y = s.rot + ry;
  g.scene.add(o);
  makePhysical(o, { mass: kind === 'can' ? 0.3 : kind === 'bucket' ? 1.2 : kind === 'jerry' ? 4 : 0.9, label: { can: 'Tin can', bucket: 'Bucket', jerry: 'Jerrycan', kettle: 'Camp kettle' }[kind] });
}
