// The barrel stove: a 45-gallon drum on cast-iron cradle legs with a cast door kit (spin draft), flue collar and
// stovepipe with a damper. Fire: an ember bed, flame cards inside the barrel, glow leaking through the door gap
// and draft holes, and a flickering shadow-casting light in front of the door. setFire(level 0..1).
// Frame: barrel axis along Z, door toward +Z, origin on the floor under the barrel centre.
import * as THREE from 'three';
import { Mesher, Rand, V, box, boxAt, lathe, tube, flicker, shadowy } from './kit';
import { flameCards } from './fixtures';
import { registerInteractable } from '../game/interact';

export interface Stove {
  group: THREE.Group;
  light: THREE.PointLight;
  setFire(level: number): void;
  update(dt: number): void;
  /** world-ish local anchors */
  door: THREE.Object3D;
  fire: THREE.Object3D;
  top: THREE.Object3D;
  level: number;
}

const R = 0.29, L = 0.86, AXIS_Y = 0.56;
export const STOVE = { R, L, AXIS_Y };

/**
 * Build the stove. `model` (the cabin, round 7): the drum, legs and pipe come from the cabin's Blender glb (body,
 * origin = this group's origin) with its cast door as a separate node whose origin is the hinge; only the fire
 * effects, the light and the anchors are made here. Without a model the whole stove is built procedurally (the store).
 */
export function buildStove(o: { pipeTop: number; seed?: number; legs?: number; model?: StoveModel }): Stove {
  if (o.model) return modelStove(o.model, o.legs ?? AXIS_Y, o.pipeTop);
  const r = new Rand(o.seed ?? 9);
  const group = new THREE.Group();
  group.name = 'stove';
  const ms = new Mesher();
  const ay = o.legs ?? AXIS_Y;
  // ---- drum: lathe about Y rotated so lathe +Y = +Z (door end). Outer skin, inner skin (seen through the
  // open door), back end disc; the front end is the cast faceplate with the door opening.
  const dw = 0.3, dh = 0.25;
  const hz = L / 2;
  ms.push(new THREE.Matrix4().makeTranslation(0, ay, 0).multiply(new THREE.Matrix4().makeRotationX(Math.PI / 2)));
  {
    const ridge = (z: number) => [[R, z - 0.018], [R + 0.012, z - 0.006], [R + 0.012, z + 0.006], [R, z + 0.018]] as [number, number][];
    const prof: [number, number][] = [[0, -hz], [R - 0.02, -hz], [R + 0.008, -hz + 0.008], [R, -hz + 0.03]];
    prof.push(...ridge(-L / 6), ...ridge(L / 6));
    prof.push([R, hz - 0.02], [R + 0.01, hz - 0.006], [R + 0.01, hz]);
    lathe(ms, 'iron', prof, 20, { phase: r.range(0, 1) });
    // inner skin (normals inward): reversed profile, slightly smaller
    const ri = R - 0.008;
    lathe(ms, 'iron', [[ri, hz], [ri, -hz + 0.01], [0, -hz + 0.01]], 14);
  }
  ms.pop();
  // ---- cradle legs: two arched cast frames with splayed feet
  for (const z of [-L / 2 + 0.16, L / 2 - 0.16]) {
    const pts: THREE.Vector3[] = [];
    for (let k = 0; k <= 10; k++) {
      const a = Math.PI * (1.05 + 0.9 * k / 10);
      pts.push(V(Math.cos(a) * (R + 0.012), ay + Math.sin(a) * (R + 0.012), z));
    }
    tube(ms, 'iron', pts, 0.018, 6, { smooth: false });
    for (const s of [-1, 1]) {
      const top = V(s * (R * 0.82), ay - R * 0.55, z);
      const foot = V(s * (R + 0.05), 0.03, z + (z > 0 ? 0.03 : -0.03));
      tube(ms, 'iron', [top, V(s * (R * 0.98), ay * 0.4, z), foot], 0.022, 6);
      ms.pushT(foot.x, 0.012, foot.z);
      box(ms, 'iron', 0.08, 0.024, 0.07);
      ms.pop();
    }
    tube(ms, 'iron', [V(-R * 0.9, ay * 0.35, z), V(R * 0.9, ay * 0.35, z)], 0.012, 5);
  }
  // ---- door kit on the front (+Z) end: cast faceplate with the door opening, hinge pins
  const fz = hz + 0.004;
  ms.pushT(0, ay, hz);
  {
    const sh = new THREE.Shape();
    sh.absarc(0, 0, R + 0.008, 0, Math.PI * 2, false);
    const hole = new THREE.Path();
    hole.moveTo(-dw / 2, -dh / 2); hole.lineTo(-dw / 2, dh / 2); hole.lineTo(dw / 2, dh / 2); hole.lineTo(dw / 2, -dh / 2); hole.lineTo(-dw / 2, -dh / 2);
    sh.holes.push(hole);
    const g = new THREE.ExtrudeGeometry(sh, { depth: 0.014, bevelEnabled: false, curveSegments: 10 });
    ms.geom('soot', g);
    g.dispose();
    for (let k = 0; k < 8; k++) {
      const a = (k / 8) * Math.PI * 2 + 0.2;
      boxAt(ms, 'iron', Math.cos(a) * (R - 0.035), Math.sin(a) * (R - 0.035), 0.018, 0.018, 0.018, 0.012);
    }
    // raised lip around the opening
    boxAt(ms, 'iron', 0, dh / 2 + 0.02, 0.024, dw + 0.06, 0.035, 0.02);
    boxAt(ms, 'iron', 0, -dh / 2 - 0.02, 0.024, dw + 0.06, 0.035, 0.02);
    boxAt(ms, 'iron', -dw / 2 - 0.02, 0, 0.024, 0.035, dh + 0.04, 0.02);
    boxAt(ms, 'iron', dw / 2 + 0.02, 0, 0.024, 0.035, dh + 0.04, 0.02);
    // hinge pins on the left
    for (const y of [-0.07, 0.07]) {
      ms.pushT(-dw / 2 - 0.05, y, 0.03);
      lathe(ms, 'iron', [[0, -0.03], [0.012, -0.03], [0.012, 0.03], [0, 0.03]], 6);
      ms.pop();
    }
  }
  ms.pop();
  // ---- flue collar on top, toward the back
  const fx = 0, fzc = -L / 2 + 0.2;
  ms.pushT(fx, ay + R - 0.02, fzc);
  lathe(ms, 'iron', [[0.105, 0], [0.105, 0.02], [0.082, 0.03], [0.08, 0.1]], 14);
  ms.pop();
  // ---- stovepipe up to pipeTop with a damper and crimped joints every 0.6 m
  const pr = 0.075;
  const py0 = ay + R + 0.08, py1 = o.pipeTop;
  {
    const prof2: [number, number][] = [[pr, py0]];
    for (let y = py0 + 0.6; y < py1 - 0.1; y += 0.6) prof2.push([pr, y - 0.02], [pr + 0.006, y - 0.01], [pr + 0.006, y + 0.01], [pr, y + 0.02]);
    prof2.push([pr, py1]);
    ms.pushT(fx, 0, fzc);
    lathe(ms, 'iron', prof2, 12);
    // damper handle
    ms.pushT(0, py0 + 0.45, 0);
    boxAt(ms, 'iron', pr + 0.06, 0, 0, 0.12, 0.012, 0.012);
    tube(ms, 'iron', [V(pr + 0.11, 0, -0.03), V(pr + 0.13, 0, 0), V(pr + 0.11, 0, 0.03)], 0.007, 5);
    ms.pop();
    ms.pop();
  }
  // the stove does not cast shadows: its own fire light sits right in front of the door
  const body = ms.build({ name: 'stove_body', cast: false });
  group.add(body);

  // ---- door (separate: it can swing), with a spin-draft disc and holes
  const doorPivot = new THREE.Group();
  doorPivot.name = 'stove_door';
  doorPivot.position.set(-dw / 2 - 0.05, ay, fz + 0.03);
  const dms = new Mesher();
  {
    // door plate with a round draft opening (holes)
    const sh = new THREE.Shape();
    const x0 = 0.02, x1 = dw + 0.06;
    sh.moveTo(x0, -dh / 2 - 0.01); sh.lineTo(x1, -dh / 2 - 0.01); sh.lineTo(x1, dh / 2 + 0.01); sh.lineTo(x0, dh / 2 + 0.01); sh.lineTo(x0, -dh / 2 - 0.01);
    const cx = (x0 + x1) / 2 + 0.01;
    for (let k = 0; k < 5; k++) {
      const a = (k / 5) * Math.PI * 2;
      const hole = new THREE.Path();
      hole.absarc(cx + Math.cos(a) * 0.045, Math.sin(a) * 0.045, 0.014, 0, Math.PI * 2, true);
      sh.holes.push(hole);
    }
    const g = new THREE.ExtrudeGeometry(sh, { depth: 0.016, bevelEnabled: false, curveSegments: 6 });
    dms.geom('soot', g);
    g.dispose();
    // raised border ribs + a cast "sunburst" boss
    boxAt(dms, 'iron', (x0 + x1) / 2, dh / 2 - 0.01, 0.022, x1 - x0 - 0.02, 0.016, 0.012);
    boxAt(dms, 'iron', (x0 + x1) / 2, -dh / 2 + 0.01, 0.022, x1 - x0 - 0.02, 0.016, 0.012);
    // spin draft disc (partly covering the holes)
    dms.pushT(cx, 0, 0.026, 0, Math.PI / 2);
    lathe(dms, 'iron', [[0, 0], [0.072, 0], [0.072, 0.006], [0.02, 0.012], [0, 0.03]], 12);
    dms.pop();
    // handle: a coil spring grip
    const hx = x1 - 0.03;
    tube(dms, 'iron', [V(hx, 0.05, 0.02), V(hx + 0.01, 0.04, 0.06), V(hx + 0.01, -0.04, 0.06), V(hx, -0.05, 0.02)], 0.008, 6);
    // hinge straps
    boxAt(dms, 'iron', 0.04, 0.07, 0.008, 0.06, 0.02, 0.012);
    boxAt(dms, 'iron', 0.04, -0.07, 0.008, 0.06, 0.02, 0.012);
  }
  const doorMesh = dms.build({ name: 'stove_door_mesh', cast: false });
  doorPivot.add(doorMesh);
  group.add(doorPivot);
  return fireAndControls(group, body, doorPivot, ay, fz);
}

/** a modelled stove: the body and the door (its origin the hinge); r10-shop: and optionally the stovepipe lengths
 *  (store: tools/blender/store/hero.py, a 0.6 m length and the 0.3 m damper length, origins at their crimped bottoms) */
export interface StoveModel { body: THREE.Object3D; door: THREE.Object3D; pipe?: { length: THREE.Object3D; damper: THREE.Object3D } }

/** the stove from the cabin glb (or the store's, r10-shop): body + door node (hinge origin), parented into a stove
 *  group at the body's origin; with pipe lengths, the stovepipe stacked from the flue collar up to pipeTop */
function modelStove(model: StoveModel, ay: number, pipeTop = 0): Stove {
  const group = new THREE.Group();
  group.name = 'stove';
  const body = model.body, door = model.door;
  const rel = door.position.clone().sub(body.position);
  body.position.set(0, 0, 0);
  group.add(body);
  door.position.copy(rel);
  group.add(door);
  body.traverse((m) => { if ((m as THREE.Mesh).isMesh) { m.castShadow = false; m.receiveShadow = true; } });
  door.traverse((m) => { if ((m as THREE.Mesh).isMesh) { m.castShadow = false; m.receiveShadow = true; } });
  // r10-shop: the stovepipe, length on length (each crimped end 5 cm into the one below), the damper's length first;
  // the last length is cut to reach pipeTop
  if (model.pipe && pipeTop > 0) {
    const CRIMP = 0.05, fzc = -L / 2 + 0.2;
    let y = ay + R - 0.024 + 0.08 - CRIMP;
    const stack = (src: THREE.Object3D, len: number): void => {
      const left = pipeTop - y;
      if (left <= 0.02) return;
      const c = src.clone();
      c.position.set(0, y, fzc);
      c.rotation.set(0, (y * 7.3) % (Math.PI * 2), 0); // the seams wander round, as they do
      if (left < len) c.scale.set(1, left / len, 1);
      c.traverse((m) => { if ((m as THREE.Mesh).isMesh) { m.castShadow = false; m.receiveShadow = true; } });
      body.add(c);
      y += Math.min(left, len) - CRIMP;
    };
    stack(model.pipe.damper, 0.3);
    for (let i = 0; i < 12 && y < pipeTop - 0.02; i++) stack(model.pipe.length, 0.6);
  }
  // the cabin turns raycasts off on its detailed meshes: invisible boxes take the interaction ray instead
  const hitMat = new THREE.MeshBasicMaterial({ visible: false });
  const bodyHit = new THREE.Mesh(new THREE.BoxGeometry(R * 2 + 0.06, ay + R + 0.04, L + 0.04), hitMat);
  bodyHit.position.set(0, (ay + R) / 2, 0); bodyHit.name = 'stove_hit';
  body.add(bodyHit);
  const doorHit = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.3, 0.06), hitMat);
  doorHit.position.set(0.19, 0, 0.02); doorHit.name = 'stove_door_hit';
  door.add(doorHit);
  return fireAndControls(group, body, door, ay, L / 2 + 0.004);
}

/** fire inside the drum (ember bed, flame cards, glow behind the door), the firelight, anchors and the interactions */
function fireAndControls(group: THREE.Group, body: THREE.Object3D, doorPivot: THREE.Object3D, ay: number, fz: number): Stove {
  const dw = 0.3, dh = 0.25;

  // ---- fire: glow plane behind the door (leaks through gaps/holes), embers, flames
  const glowMat = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: new THREE.Color(1.0, 0.42, 0.12), emissiveIntensity: 0, roughness: 1 });
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(dw + 0.04, dh + 0.04), glowMat);
  glow.position.set(0, ay, fz + 0.012);
  group.add(glow);
  const emberMat = new THREE.MeshStandardMaterial({ color: 0x1a0d08, emissive: new THREE.Color(1.0, 0.35, 0.08), emissiveIntensity: 0, roughness: 1 });
  const ember = new THREE.Mesh(new THREE.BoxGeometry(R * 1.3, 0.06, L * 0.8), emberMat);
  ember.position.set(0, ay - R + 0.08, 0);
  group.add(ember);
  const flames = new THREE.Group();
  const fl1 = flameCards(0.22, 0.3, 1), fl2 = flameCards(0.18, 0.26, 2), fl3 = flameCards(0.2, 0.22, 3);
  fl1.position.set(0, ay - R + 0.1, 0.18);
  fl2.position.set(-0.08, ay - R + 0.1, 0.05);
  fl3.position.set(0.07, ay - R + 0.1, -0.1);
  flames.add(fl1, fl2, fl3);
  group.add(flames);

  const light = new THREE.PointLight(0xff8a3c, 0, 9, 1.8);
  light.position.set(0, ay - 0.36, fz + 0.5);
  shadowy(light, 512, -0.004);
  light.shadow.camera.far = 9;
  group.add(light);

  const door = new THREE.Object3D(); door.name = 'stove_door_anchor'; door.position.set(0, ay, fz + 0.1); group.add(door);
  const fire = new THREE.Object3D(); fire.name = 'stove_fire'; fire.position.set(0, ay - 0.1, 0.05); group.add(fire);
  const top = new THREE.Object3D(); top.name = 'stove_top'; top.position.set(0, ay + R, 0.1); group.add(top);

  let t = 0;
  let doorOpen = 0, doorTarget = 0;
  // r8-qa: the game's stove state, for the cabin's stove only (CabinPlay tags the cabin's objects with the game; the
  // store's are tagged too, but its stove is not the one the game burns)
  const gameStove = (): { doorOpen: boolean } | null => {
    const g = doorPivot.userData.game as { stove?: { doorOpen: boolean }; cabin?: { group: THREE.Object3D } } | undefined;
    if (!g?.stove || !g.cabin) return null;
    for (let p = doorPivot.parent; p; p = p.parent) if (p === g.cabin.group) return g.stove;
    return null;
  };
  const st: Stove = {
    group, light, door, fire, top, level: 0.7,
    setFire(level: number) { st.level = Math.max(0, Math.min(1, level)); },
    update(dt: number) {
      t += dt;
      const f = flicker(t, 3.1);
      const lv = st.level;
      glowMat.emissiveIntensity = lv * 3.2 * f;
      glow.visible = doorOpen < 0.25;
      emberMat.emissiveIntensity = (0.25 + lv * 1.6) * (0.9 + 0.1 * Math.sin(t * 2.3));
      fl1.userData.tick(dt, lv); fl2.userData.tick(dt, lv * 0.9); fl3.userData.tick(dt, lv * 0.8);
      light.intensity = (0.4 + 5.5 * lv) * f * (1 + doorOpen * 0.8);
      // r8-qa: in the cabin the game's stove is the one source of truth for the door (CabinPlay opens it when you feed
      // the fire, the cooking station and E toggle it): the leaf follows it instead of keeping its own state
      const gs = gameStove();
      if (gs) doorTarget = gs.doorOpen ? 1 : 0;
      doorOpen += (doorTarget - doorOpen) * Math.min(1, dt * 6);
      doorPivot.rotation.y = -doorOpen * 1.9;
    },
  };
  registerInteractable(doorPivot, {
    kind: 'stove',
    label: () => ((gameStove()?.doorOpen ?? doorTarget > 0) ? 'Close the stove' : 'Open the stove'),
    // r8-qa: the cabin's stove: the game toggles the door and the leaf follows (update); any other stove keeps its own
    use: (ctx) => { if (!gameStove()) doorTarget = doorTarget > 0 ? 0 : 1; ctx.game?.placeAction?.('stove_door', ctx); },
    alt: (ctx) => ctx.game?.placeAction?.('stove_feed', ctx),
    altLabel: () => 'Feed the fire',
  });
  registerInteractable(body, {
    kind: 'stove',
    label: () => 'Feed the fire',
    use: (ctx) => ctx.game?.placeAction?.('stove_feed', ctx),
  });
  st.setFire(0.7);
  return st;
}
