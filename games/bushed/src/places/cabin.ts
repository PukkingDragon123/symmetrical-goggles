// The trapper's cabin at SPOTS.cabin (round 7): modelled in Blender by tools/blender/cabin/ (build.py) from CC0 Poly
// Haven textures and props, and loaded here from assets/models/cabin/cabin.glb + cabin.json.
//
// The glb holds one node per part (the shell, the interior, the outbuildings, and the moving pieces: the door leaf,
// drawers, the stove's door), one primitive per material; every static surface carries a baked sky-light map on
// UV1 (the glTF occlusion map, so rooms are dim where the sky can't reach) and vertex colours that tint each log,
// board and shake. cabin.json carries what the game needs besides the look: colliders (boxes and convex hulls),
// anchors, interactable hit volumes, lamp positions, and which nodes sit on the terrain (outbuildings).
//
// Local frame: the door wall faces +Z, origin at the centre of the footprint on the ground (y = 0 at grade).
// Anchors used by gameplay: door (on the door leaf: Pépère's note pins to it), stove / stove_fire / stove_top
// (the cooking station builds around the stove), woodbox, table, drawer_0 (the table drawer: the matches),
// journal_desk (the radio stands on it), bed, porch, porch_chair, woodshed_stack, chopping_block, sawbuck, firepit,
// jeep_park, outhouse_door, thermometer.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { SPOTS, heightAt } from '../world/layout';
import { Place, Cols, interiorBoxes, flicker, lightCuller, shadowy } from './kit';
import { buildStove, STOVE } from './stove';
import { registerInteractable, type InteractCtx } from '../game/interact';
import { physics, RAPIER, GROUP, groups } from '../physics/physics';
import { flameCards } from './fixtures';
import { G } from '../gfx/globals';
import { crunchTexture } from '../gfx/crunch';
import { CABIN, IN, RIDGE } from './cabinplan';
export { CABIN };
export { rock, halfLog } from './cabin/legacy';

const URL = 'assets/models/cabin/';
type V3 = [number, number, number];
interface Meta {
  colliders: ({ node: string; kind: 'box'; c: V3; h: V3; ry: number; tag?: string } | { node: string; kind: 'hull'; pts: number[] })[];
  anchors: Record<string, { node: string; p: V3; ry: number }>;
  lights: { name: string; kind: 'point' | 'spot'; p: V3; color: number[]; intensity: number; dist: number; decay: number; shadow: boolean; node: string; target?: V3; role?: string }[];
  hits: { name: string; node: string; c: V3; h: V3; ry: number; action?: string; kind?: string; label?: string; say?: string; reach?: number }[];
  nodes: Record<string, { origin: V3; snap?: boolean; parent_snap?: string; w?: number; h?: number; t?: number; axis?: V3; travel?: number; yaw?: number; out?: boolean }>;
}

/** texels per metre of each material's textures as laid out by tools/blender/cabin (for the texture crunch) */
const PPM: Record<string, number> = {
  wood: 256, shakes: 256, floor: 256, chink: 320, stone: 183, metal: 213, bark: 213, chips: 128, mossrock: 170, endgrain: 360,
  cloth: 256, props: 256,
};
/** the cabin's photo wood (set when the cabin loads), for furniture other modules build in the room */
let woodSrc: THREE.MeshStandardMaterial | null = null;
const woodVariants = new Map<string, THREE.MeshStandardMaterial>();
const FURNITURE_TINT: Record<string, [number, number, number]> = {
  // darker than the logs' vertex tints: these meshes have no baked sky-light map, so they take the full ambient
  board_warm: [0.36, 0.24, 0.14], board_grey: [0.3, 0.27, 0.23], board_dark: [0.2, 0.14, 0.09], planks_grey: [0.32, 0.29, 0.26], wood_fresh: [0.44, 0.32, 0.2],
};
/**
 * Give furniture built from the places kit (Mesher meshes named after their material: board_warm, board_grey,
 * board_dark...) the cabin's own photo wood, tinted to match the room. The cooking station calls it on its stove-
 * corner furniture. UVs are metres in both, so the grain scale matches the logs and boards.
 */
export function restyleCabinFurniture(root: THREE.Object3D): void {
  if (!woodSrc) return;
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const tint = FURNITURE_TINT[m.name];
    if (!tint) return;
    let mat = woodVariants.get(m.name);
    if (!mat) {
      mat = woodSrc!.clone();
      mat.name = `cabin_wood_${m.name}`;
      mat.vertexColors = false; mat.aoMap = null;   // kit meshes have no vertex colours or lightmap UVs
      mat.color.setRGB(tint[0], tint[1], tint[2]);
      woodVariants.set(m.name, mat);
    }
    m.material = mat;
  });
}

/** the lamps' cube shadow maps only draw the shell, the furniture and the stove (layer 4), not the yard clutter */
const LAMP_LAYER = 4;
const loader = new GLTFLoader();

export async function buildCabin(): Promise<Place> {
  const sp = SPOTS.cabin;
  const rot = sp.rot ?? 0;
  const gy = heightAt(sp.x, sp.z);
  const group = new THREE.Group();
  group.name = 'cabin';
  group.position.set(sp.x, gy, sp.z);
  group.rotation.y = rot;
  group.updateMatrixWorld(true);
  const cs = Math.cos(rot), sn = Math.sin(rot);
  const toWorldXZ = (x: number, z: number): [number, number] => [sp.x + cs * x + sn * z, sp.z - sn * x + cs * z];
  const groundAt = (x: number, z: number) => { const [wx, wz] = toWorldXZ(x, z); return heightAt(wx, wz) - gy; };

  const [gltf, meta] = await Promise.all([
    loader.loadAsync(URL + 'cabin.glb'),
    fetch(URL + 'cabin.json').then((r) => r.json() as Promise<Meta>),
  ]);

  // ---- nodes: the shell and interior at the origin, outbuildings settled on the ground, moving parts on pivots
  const nodes = new Map<string, THREE.Object3D>();
  const dy = new Map<string, number>();
  for (const [name, nm] of Object.entries(meta.nodes)) if (nm.snap) dy.set(name, groundAt(nm.origin[0], nm.origin[2]));
  for (const [name, nm] of Object.entries(meta.nodes)) if (nm.parent_snap) dy.set(name, dy.get(nm.parent_snap) ?? 0);
  for (const o of [...gltf.scene.children]) {
    nodes.set(o.name, o);
    group.add(o);
    o.position.y += dy.get(o.name) ?? 0;
  }
  const nodeDy = (n: string) => dy.get(n) ?? 0;
  // the woodyard's chip litter lies on the terrain itself (the terrain's heightfield is what dropped wood rests on)
  nodes.get('yard_block')?.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || (m.material as THREE.Material).name !== 'chips') return;
    const node = nodes.get('yard_block')!;
    const p = m.geometry.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const lx = node.position.x + p.getX(i), lz = node.position.z + p.getZ(i);
      p.setY(i, groundAt(lx, lz) - node.position.y + 0.006);
    }
    p.needsUpdate = true;
    m.geometry.computeVertexNormals(); m.geometry.computeBoundingSphere(); m.geometry.computeBoundingBox();
  });
  const anchors: Record<string, THREE.Object3D> = {};
  const lights: THREE.Light[] = [];
  const updaters: ((dt: number) => void)[] = [];
  const glowMats: THREE.MeshStandardMaterial[] = [];
  let glassOut: THREE.MeshStandardMaterial | null = null;

  // ---- materials: the shared look (aniso is applied by the renderer's matte pass), shadows, raycasts off
  const seen = new Set<THREE.Material>();
  group.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const mat = m.material as THREE.MeshStandardMaterial;
    const name = mat.name || '';
    m.raycast = () => {};            // the ray proxies below stand in for the detailed meshes
    const glass = name.startsWith('glass');
    m.castShadow = !glass && name !== 'glow';
    m.receiveShadow = !glass;
    if (!seen.has(mat)) {
      seen.add(mat);
      // the baked sky-light map stays smooth; every photo texture gets the shared texture crunch at its density
      if (mat.aoMap) { mat.aoMap.channel = 1; mat.aoMapIntensity = 1; mat.aoMap.userData.keepSmooth = true; }
      if (name === 'wood' && !woodSrc) woodSrc = mat;
      const ppm = PPM[name];
      if (ppm) for (const t of [mat.map, mat.normalMap, mat.roughnessMap, mat.metalnessMap]) if (t && t !== mat.aoMap) crunchTexture(t, ppm);
      if (glass) {
        mat.transparent = true; mat.depthWrite = false;
        mat.color.set(name === 'glass_out' ? 0x6f7f78 : 0x48524c);
        mat.roughness = 0.12; mat.metalness = 0; mat.envMapIntensity = 0.8;
        mat.userData.keepGloss = true;
        if (name === 'glass_out') { glassOut = mat; mat.emissive.set(0xffa04a); mat.emissiveIntensity = 0; mat.opacity = 0.26; }
        else { mat.opacity = 0.34; mat.color.set(0x2c3330); }
      } else if (name === 'glow') {
        mat.emissive.set(0xffb060); mat.emissiveIntensity = 1; mat.color.set(0x332211); mat.toneMapped = true;
        glowMats.push(mat);
      } else if (name === 'cloth' || name === 'props') {
        mat.side = THREE.FrontSide;
      }
    }
    // static shell / interior / stove cast into the lamps' cube shadows
    if (o.parent && /^(cabin_shell|cabin_interior|stove_body|door_leaf)/.test(o.parent.name)) o.layers.enable(LAMP_LAYER);
    if (/^(cabin_shell|cabin_interior|stove_body|door_leaf)/.test(o.name)) o.layers.enable(LAMP_LAYER);
  });

  // ---- colliders (cabin-local -> world)
  const cols = new Cols();
  // player-only walls (tag 'player': thin fences round low things like boots, so the autostep doesn't walk the player
  // up onto them): their own filter, so dropped wood and everything else ignore them. Made here once physics is up
  const playerOnly = new Cols();
  for (const c of meta.colliders) {
    const d = nodeDy(c.node);
    if (c.kind === 'box') (c.tag === 'player' ? playerOnly : cols).box(c.c[0], c.c[1] + d, c.c[2], c.h[0], c.h[1], c.h[2], c.ry);
    else { const p = c.pts.slice(); for (let i = 1; i < p.length; i += 3) p[i] += d; cols.hull(p); }
  }
  {
    let made = false;
    updaters.push(() => {
      if (made || !physics.world) return;
      made = true;
      for (const c of playerOnly.toWorld(sp.x, gy, sp.z, rot)) {
        if (c.kind !== 'box') continue;
        try {
          const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), c.rotY);
          const body = physics.world.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(c.pos[0], c.pos[1], c.pos[2]).setRotation({ x: q.x, y: q.y, z: q.z, w: q.w }));
          physics.world.createCollider(RAPIER.ColliderDesc.cuboid(c.half[0], c.half[1], c.half[2]).setCollisionGroups(groups(GROUP.STATIC, GROUP.PLAYER)), body);
        } catch { /* no physics yet */ }
      }
    });
  }

  // ---- the interaction ray's stand-ins: one invisible mesh of every collider box (walls stop the ray, tables and
  // shelves give it a surface to put things down on), far cheaper than raycasting the detailed meshes
  {
    const geos: THREE.BufferGeometry[] = [];
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
    for (const c of meta.colliders) {
      if (c.kind !== 'box') continue;
      if (c.node !== 'cabin_shell' && c.node !== 'cabin_interior' && !meta.nodes[c.node]) continue;
      if (c.tag === 'noray' || c.tag === 'player') continue;   // the cooking station's furniture: its own meshes and drop targets take the ray
      const b = new THREE.BoxGeometry(c.h[0] * 2, c.h[1] * 2, c.h[2] * 2);
      m4.compose(new THREE.Vector3(c.c[0], c.c[1] + nodeDy(c.node), c.c[2]), q.setFromAxisAngle(up, c.ry), new THREE.Vector3(1, 1, 1));
      b.applyMatrix4(m4);
      geos.push(b);
    }
    const merged = mergeBoxes(geos);
    const proxy = new THREE.Mesh(merged, new THREE.MeshBasicMaterial({ visible: false }));
    proxy.name = 'cabin_rayproxy';
    proxy.castShadow = false; proxy.receiveShadow = false;
    proxy.frustumCulled = false;
    group.add(proxy);
  }

  // ---- anchors
  for (const [name, a] of Object.entries(meta.anchors)) {
    const o = new THREE.Object3D();
    o.name = name === 'door' ? 'door_note' : name;  // the terrain's footpaths look for a fixed 'door' (below)
    const parent = nodes.get(a.node);
    const moving = parent && meta.nodes[a.node] && !meta.nodes[a.node].snap && !meta.nodes[a.node].parent_snap;
    if (moving) {
      const org = meta.nodes[a.node].origin;
      o.position.set(a.p[0] - org[0], a.p[1] - org[1], a.p[2] - org[2]);
      parent!.add(o);
    } else {
      o.position.set(a.p[0], a.p[1] + nodeDy(a.node), a.p[2]);
      group.add(o);
    }
    o.rotation.y = a.ry;
    anchors[name] = o;
  }
  {
    // a fixed marker on the porch in front of the door for the footpaths (the door anchor itself swings)
    const d = anchors.door;
    const o = new THREE.Object3D(); o.name = 'door';
    o.position.set(-1.05, CABIN.FLOOR, CABIN.D / 2 + 0.55);
    group.add(o);
    void d;
  }

  // ---- interactable hit volumes (invisible, a little larger than the furniture so the ray finds them first)
  const hitMat = new THREE.MeshBasicMaterial({ visible: false });
  for (const h of meta.hits) {
    const box = new THREE.Mesh(new THREE.BoxGeometry(h.h[0] * 2, h.h[1] * 2, h.h[2] * 2), hitMat);
    box.name = `hit_${h.name}`;
    box.position.set(h.c[0], h.c[1] + nodeDy(h.node), h.c[2]);
    box.rotation.y = h.ry;
    box.castShadow = false;
    group.add(box);
    const action = h.action ?? h.name;
    const say = h.say;
    registerInteractable(box, {
      kind: (h.kind ?? 'custom') as never,
      reach: h.reach,
      label: () => h.label ?? '',
      use: (ctx: InteractCtx) => {
        if (say) ctx.game?.placeAction?.('look', { ...ctx, text: say } as InteractCtx);
        else ctx.game?.placeAction?.(action, ctx);
      },
    });
  }

  // ---- the door: a swinging leaf with a real collider that stops against you instead of passing through
  for (const name of ['door_leaf', 'outhouse_door']) {
    const leaf = nodes.get(name);
    const info = meta.nodes[name];
    if (!leaf || !info) continue;
    const door = cabinDoor(group, leaf, info.w ?? 0.9, info.h ?? 2.05, info.t ?? 0.045, info.yaw ?? 0, info.out ? -1 : 1, info.out ? 1.9 : 1.72);
    updaters.push((dt) => door.update(dt));
    if (name === 'door_leaf' && anchors.door) anchors.door.userData.interactable = door;
  }

  group.updateMatrixWorld(true);
  // ---- drawers (table drawer_0 holds the matches; desk drawer_1)
  for (const name of ['drawer_0', 'drawer_1']) {
    const n = nodes.get(name);
    const info = meta.nodes[name];
    if (!n || !info) continue;
    // the matches (flow.ts) are parented to the drawer itself at (0.05, 0.03, 0.05): the drawer node's origin is
    // the inside bottom of the drawer box
    anchors[name] = n;
    const axis = new THREE.Vector3(...(info.axis ?? [1, 0, 0]));
    const travel = info.travel ?? 0.3;
    const base = n.position.clone();
    let open = false, k = 0;
    // the interaction ray hits the drawer front (an invisible slab on the face that slides out), so with the drawer
    // open you can still reach in and take what's inside
    {
      const bb = localBox(n);
      const size = bb.getSize(new THREE.Vector3()), c = bb.getCenter(new THREE.Vector3());
      const front = new THREE.Vector3().copy(c).addScaledVector(axis, (Math.abs(axis.x) * size.x + Math.abs(axis.z) * size.z) / 2);
      const dims = new THREE.Vector3(axis.x ? 0.03 : size.x, size.y, axis.z ? 0.03 : size.z);
      const slab = new THREE.Mesh(new THREE.BoxGeometry(dims.x, dims.y, dims.z), hitMat);
      slab.position.copy(front); slab.name = `${name}_hit`;
      n.add(slab);
    }
    registerInteractable(n, {
      kind: 'drawer',
      label: () => (open ? 'Close the drawer' : 'Open the drawer'),
      use: (ctx) => { open = !open; ctx.game?.sound?.(open ? 'drawer_open' : 'drawer_close', n.getWorldPosition(new THREE.Vector3()), 0.6); },
    });
    updaters.push((dt) => {
      const t = open ? 1 : 0;
      if (Math.abs(k - t) < 1e-4) return;
      k += (t - k) * Math.min(1, dt * 9);
      n.position.copy(base).addScaledVector(axis, k * travel);
    });
  }

  // ---- stove: the Blender body and door, the fire effects from stove.ts
  const body = nodes.get('stove_body'), sdoor = nodes.get('stove_door');
  const stoveOrigin = meta.nodes.stove_body?.origin ?? [1.74, CABIN.FLOOR + 0.1, -2.35];
  const stove = buildStove({ pipeTop: 0, seed: 9, model: body && sdoor ? { body, door: sdoor } : undefined });
  stove.group.position.set(stoveOrigin[0], stoveOrigin[1], stoveOrigin[2]);
  group.add(stove.group);
  stove.group.traverse((o) => o.layers.enable(LAMP_LAYER));
  lights.push(stove.light);
  stove.light.shadow.camera.layers.set(LAMP_LAYER);
  updaters.push((dt) => stove.update(dt));
  anchors.stove = stove.door;
  anchors.stove_fire = stove.fire;
  anchors.stove_top = stove.top;

  // ---- lamps from the plan
  const lamps: { l: THREE.PointLight | THREE.SpotLight; base: number; role: string; seed: number }[] = [];
  for (const L of meta.lights) {
    const col = new THREE.Color().setRGB(L.color[0], L.color[1], L.color[2]);
    let l: THREE.PointLight | THREE.SpotLight;
    if (L.kind === 'spot') {
      const s = new THREE.SpotLight(col, 0, L.dist, 0.6, 0.85, L.decay);
      const t = L.target ?? [L.p[0], 0, L.p[2] + 3];
      s.target.position.set(t[0], t[1], t[2]);
      group.add(s.target);
      l = s;
    } else l = new THREE.PointLight(col, 0, L.dist, L.decay);
    l.name = `cabin_${L.name}`;
    l.position.set(L.p[0], L.p[1] + nodeDy(L.node), L.p[2]);
    if (L.shadow) { shadowy(l, 512, -0.003); l.shadow.camera.far = L.dist; l.userData.wantsShadow = true; l.shadow.camera.layers.set(LAMP_LAYER); }
    else { l.castShadow = false; l.userData.wantsShadow = false; }
    group.add(l);
    lights.push(l);
    lamps.push({ l, base: L.intensity, role: L.role ?? 'lamp', seed: lamps.length * 1.7 + 0.3 });
  }
  // the porch lantern's flame and the table lantern's flame (little flame cards inside the glass)
  for (const name of ['lantern_flame', 'porch_flame', 'desk_flame']) {
    const a = anchors[name];
    if (!a) continue;
    const f = flameCards(0.035, 0.06, 3);
    a.add(f);
    updaters.push((dt) => f.userData.tick(dt, lampLevel > 0.05 && !group.userData.lampPower ? 0.7 : 0)); // r13-night: electric lamps have no flame
  }

  // ---- the firepit (off until the game lights it)
  if (anchors.firepit) {
    const pit = anchors.firepit;
    const fire = flameCards(0.5, 0.7, 7);
    fire.position.set(0, 0.04, 0);
    pit.add(fire);
    const fl = new THREE.PointLight(0xff8840, 0, 12, 1.6);
    fl.position.set(0, 0.5, 0);
    pit.add(fl);
    lights.push(fl);
    let level = 0, t = 0;
    pit.userData.setFire = (l: number) => { level = l; };
    updaters.push((dt) => { t += dt; fire.userData.tick(dt, level); fl.intensity = level * 9 * flicker(t, 5.3); });
  }

  // ---- the thermometer by the door: the red column follows setThermometer
  const thermo = nodes.get('thermo_col');
  const thermoInfo = meta.nodes.thermo_col;

  // ---- the floor's daylight bounce: a wide, shadowless spot low in the middle of the room aimed at the roof (so
  // the roof boards and upper logs read in daylight without a hot spot on the floor); it fades out with the sun
  const bounce = new THREE.SpotLight(0xf2e2c8, 0, 9, 1.3, 1.0, 0.8);
  bounce.name = 'cabin_bounce';
  bounce.position.set(0.1, CABIN.FLOOR + 0.15, 0.2);
  bounce.target.position.set(0.1, CABIN.FLOOR + 4, 0.2);
  bounce.castShadow = false; bounce.userData.wantsShadow = false;
  group.add(bounce, bounce.target);
  lights.push(bounce);

  // ---- lamp level: lit from dusk to dawn unless the game sets it
  let lampLevel = 0, lampOverride: number | null = null, t = 0;
  updaters.push((dt) => {
    t += dt;
    const g = group.userData.game as { hour?: number } | undefined;
    const hour = g?.hour ?? 20;
    const auto = hour > 19.2 || hour < 5.6 ? 1 : hour > 18.2 ? (hour - 18.2) : hour < 6.6 ? (6.6 - hour) : 0;
    const want = lampOverride ?? Math.max(0, Math.min(1, auto));
    lampLevel += (want - lampLevel) * Math.min(1, dt * 1.5);
    // r13-night: on the wire (src/world/power) the lamps follow the power at once (flicker, brown-out) and burn steady
    const pw = group.userData.lampPower as (() => number) | undefined;
    if (pw) lampLevel = pw();
    const f = pw ? 1 : flicker(t, 1.7);
    for (const L of lamps) {
      const fl = pw ? 1 : flicker(t, L.seed);
      if (L.role === 'spill') L.l.intensity = L.base * Math.max(lampLevel, stove.level * 0.35) * (0.9 + 0.1 * fl);
      else L.l.intensity = L.base * lampLevel * (0.92 + 0.08 * fl);
    }
    for (const m of glowMats) m.emissiveIntensity = (pw ? 0 : 0.15) + 2.2 * lampLevel * f; // r13-night: a dead bulb is dark
    if (glassOut) glassOut.emissiveIntensity = 0.22 * Math.max(lampLevel, stove.level * 0.25) * (0.94 + 0.06 * f);
    // daylight bounce: the sunlit floor lights the roof boards and the upper logs (the baked map only has the sky)
    const sun = (group.userData.game as { sky?: { sun?: THREE.DirectionalLight } } | undefined)?.sky?.sun?.intensity ?? 0;
    bounce.intensity = 3.2 * Math.min(1, sun / 3);
  });

  // distant lights go dark and stop rendering shadows (after every other updater)
  const cull = lightCuller(new THREE.Vector3(sp.x, gy + 1.5, sp.z), lights, 80);
  updaters.push(() => { const k = cull(); if (k < 1) for (const l of lights) l.intensity *= k; });
  // ---- distance culling (visibility only: colliders, anchors, hit volumes and lights stay as they are)
  //   < 60 m   everything
  //   > 60 m   the interior, the stove, drawers and the small yard pieces hide
  //   > 150 m  the shell, the woodshed and the outhouse swap to the one-draw-call far LOD
  //   > fog    nothing at all (past the distance where the fog is opaque)
  const built = new Set<THREE.Object3D>();   // the cabin's own children (filled at the end of the build)
  {
    const near = ['cabin_interior', 'stove_door', 'drawer_0', 'drawer_1', 'thermo_col', 'yard_block', 'yard_sawbuck', 'firepit']
      .map((n) => nodes.get(n)).filter((o): o is THREE.Object3D => !!o);
    // the stove's meshes and flames, not its light (a light that comes and goes changes every lit shader's light
    // count: lights stay, the culler dims them). They go in one sub-group because the stove's own update toggles
    // the glow card's visibility every frame; its anchors stay where they are (the cooking station hangs off them)
    const stoveVis = new THREE.Group();
    stoveVis.name = 'stove_vis';
    for (const ch of [...stove.group.children]) {
      let mesh = false;
      ch.traverse((q) => { if ((q as THREE.Mesh).isMesh) mesh = true; });
      if (mesh && !(ch as THREE.Light).isLight) stoveVis.add(ch);
    }
    stove.group.add(stoveVis);
    near.push(stoveVis);
    const mid = ['cabin_shell', 'door_leaf', 'woodshed', 'outhouse', 'outhouse_door'].map((n) => nodes.get(n)).filter((o): o is THREE.Object3D => !!o);
    const far = nodes.get('cabin_far');
    if (far) far.visible = false;
    // the far LOD's woodshed and outhouse stand where their real nodes settled on the terrain (found by footprint)
    far?.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const pos = m.geometry.attributes.position as THREE.BufferAttribute;
      const ws = meta.nodes.woodshed?.origin, oh = meta.nodes.outhouse?.origin;
      for (let i = 0; i < pos.count; i++) {
        const x = pos.getX(i) + m.position.x, z = pos.getZ(i) + m.position.z;
        if (ws && Math.abs(x - ws[0]) < 1.6 && Math.abs(z - ws[2]) < 2.4) pos.setY(i, pos.getY(i) + nodeDy('woodshed'));
        else if (oh && Math.hypot(x - oh[0], z - oh[2]) < 1.8) pos.setY(i, pos.getY(i) + nodeDy('outhouse'));
      }
      pos.needsUpdate = true;
      m.geometry.computeBoundingBox();
      m.geometry.computeBoundingSphere();
    });
    const c = new THREE.Vector3(sp.x, gy + 1.5, sp.z);
    let tt = 0, state = -1;
    updaters.push((dt) => {
      if ((tt -= dt) > 0) return;
      tt = 0.25;
      const d = G.uCamPos.value.distanceTo(c);
      let root: THREE.Object3D = group;
      while (root.parent) root = root.parent;
      const fog = (root as THREE.Scene).fog as THREE.FogExp2 | THREE.Fog | null | undefined;
      // exp2 fog is opaque (99%) at ~2.15 / density; linear fog at its far plane
      const fogFar = fog ? ((fog as THREE.FogExp2).isFogExp2 ? 2.2 / Math.max(1e-4, (fog as THREE.FogExp2).density) : (fog as THREE.Fog).far) : Infinity;
      const s = d > fogFar ? 3 : d > 150 ? 2 : d > 60 ? 1 : 0;
      // what other systems hang in the cabin after it's built (the stash crate, the cooking station) is small stuff
      // too; only what this hid comes back, and nothing holding a light is touched
      for (const o of group.children) {
        if (built.has(o) || (o as THREE.Light).isLight) continue;
        if (s > 0 && o.visible) {
          let lit = false;
          o.traverse((q) => { if ((q as THREE.Light).isLight) lit = true; });
          if (!lit) { o.visible = false; o.userData.cabinCulled = true; }
        } else if (s === 0 && o.userData.cabinCulled) { o.visible = true; delete o.userData.cabinCulled; }
      }
      if (s === state) return;
      state = s;
      for (const o of near) o.visible = s === 0;
      for (const o of mid) o.visible = s <= 1;
      if (far) far.visible = s === 2;
    });
  }

  // ---- interior volume (rain, warmth, reverb, mist)
  const interior = interiorBoxes(sp.x, gy, sp.z, rot, IN.x0, IN.x1, IN.z0, IN.z1, CABIN.FLOOR - 0.1, RIDGE);
  for (const o of group.children) built.add(o);

  return {
    group,
    colliders: cols.toWorld(sp.x, gy, sp.z, rot),
    anchors,
    lights,
    stove: { setFire: (l: number) => stove.setFire(l) },
    update: (dt: number) => { for (const u of updaters) u(dt); },
    interior,
    setThermometer: (cel: number) => {
      if (!thermo || !thermoInfo) return;
      // column scale: -40..+50 C over the tube
      thermo.scale.y = Math.max(0.03, Math.min(1, (cel + 40) / 90));
    },
    setLamps: (l: number) => { lampOverride = Math.max(0, Math.min(1, l)); },
  };
}

/** bounding box of an object's meshes in its own frame (not the world AABB, which a rotated cabin inflates) */
function localBox(n: THREE.Object3D): THREE.Box3 {
  const bb = new THREE.Box3(), tmp = new THREE.Box3();
  const visit = (o: THREE.Object3D, m: THREE.Matrix4) => {
    const mm = o === n ? new THREE.Matrix4() : m.clone().multiply(o.matrix);
    const g = (o as THREE.Mesh).geometry as THREE.BufferGeometry | undefined;
    if ((o as THREE.Mesh).isMesh && g) {
      if (!g.boundingBox) g.computeBoundingBox();
      tmp.copy(g.boundingBox!).applyMatrix4(mm);
      bb.union(tmp);
    }
    for (const c of o.children) visit(c, mm);
  };
  visit(n, new THREE.Matrix4());
  return bb;
}

/** merge box geometries (position only) into one */
function mergeBoxes(geos: THREE.BufferGeometry[]): THREE.BufferGeometry {
  let n = 0, ni = 0;
  for (const g of geos) { n += g.attributes.position.count; ni += g.index!.count; }
  const pos = new Float32Array(n * 3), idx = new Uint32Array(ni);
  let o = 0, oi = 0;
  for (const g of geos) {
    pos.set(g.attributes.position.array as Float32Array, o * 3);
    const ix = g.index!.array;
    for (let i = 0; i < ix.length; i++) idx[oi + i] = ix[i] + o;
    o += g.attributes.position.count; oi += ix.length;
    g.dispose();
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setIndex(new THREE.BufferAttribute(idx, 1));
  out.computeBoundingSphere(); out.computeBoundingBox();
  return out;
}

// ---------------------------------------------------------------------------------------------- the door
/**
 * The plank door. Swings on its hinge (the leaf node's origin) with a soft spring, inward up to ~100 degrees; a
 * kinematic Rapier box follows the leaf so you, the hound and loose wood can't pass through a closed door, and the
 * swing stops when the leaf would hit you (it never sweeps through the player). E / click toggles it.
 */
function cabinDoor(group: THREE.Group, leaf: THREE.Object3D, w: number, h: number, t: number, yaw0 = 0, dir = 1, OPEN = 1.72) {
  let a = 0, v = 0, target = 0;
  let body: RAPIER.RigidBody | null = null;
  let coll: RAPIER.Collider | null = null;
  let ghost = false;
  const tmpW = new THREE.Vector3(), tmpQ = new THREE.Quaternion(), inv = new THREE.Matrix4(), pl = new THREE.Vector3();
  const qYaw = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw0);
  // the leaf's centre in node space (the leaf runs along yaw0 from the hinge)
  const centre = new THREE.Vector3(Math.cos(yaw0) * w / 2 + Math.sin(yaw0) * t / 2, h / 2, -Math.sin(yaw0) * w / 2 + Math.cos(yaw0) * t / 2);
  const ctl = {
    kind: 'door' as const,
    open: false,
    reach: 2.4,
    label: () => (ctl.open ? 'Close the door' : 'Open the door'),
    use: () => {
      ctl.open = !ctl.open;
      target = ctl.open ? OPEN : 0;
      const g = group.userData.game as { sound?: (id: string, p?: THREE.Vector3, v?: number) => void } | undefined;
      g?.sound?.(ctl.open ? 'door_open' : 'door_close', leaf.getWorldPosition(tmpW), 0.8);
    },
    /** distance from the player's axis to the leaf at angle `ang` (leaf-parent local, 2D); Infinity when the player
     *  is above or below the leaf */
    dist(ang: number, p: THREE.Vector3): number {
      const ox = leaf.position.x, oz = leaf.position.z, oy = leaf.position.y;
      if (p.y > oy + h || p.y + 1.8 < oy) return Infinity;
      const wa = yaw0 + dir * ang;
      const dx = Math.cos(wa), dz = -Math.sin(wa);
      const rx = p.x - ox, rz = p.z - oz;
      const s = Math.max(0, Math.min(w, rx * dx + rz * dz));
      return Math.hypot(p.x - (ox + dx * s), p.z - (oz + dz * s));
    },
    /** the leaf stops this far from the player's axis: capsule radius + half the leaf + a margin wider than the
     *  character controller's contact distance, so the kinematic leaf never gets to shove you (measured: the capsule
     *  starts to give way with the leaf ~0.14 m short of touching) */
    stopAt: 0.3 + t / 2 + 0.22,
    hits(ang: number, p: THREE.Vector3): boolean { return ctl.dist(ang, p) < ctl.stopAt; },
    update(dt: number) {
      // the player in the door's parent frame
      const g = group.userData.game as { player?: { pos: THREE.Vector3 } } | undefined;
      const src = g?.player?.pos ?? G.uCamPos.value;
      leaf.parent!.updateMatrixWorld();
      inv.copy(leaf.parent!.matrixWorld).invert();
      pl.copy(src).applyMatrix4(inv);
      if (!g?.player) pl.y -= 1.66;
      const k = 26, c = 9;
      const step = Math.min(dt, 1 / 30);
      v += ((target - a) * k - v * c) * step;
      let next = a + v * step;
      next = Math.max(-0.02, Math.min(OPEN + 0.04, next));
      // closing, the swing stops against you (it never sweeps you out of the doorway); opening, the leaf nudges you
      // back like a real door would (the character controller gives way), so it opens even when you stand at it
      const closing = target < a;
      if (closing && Math.abs(next - a) > 1e-5) {
        const dn = ctl.dist(next, pl);
        if (dn < ctl.stopAt && dn < ctl.dist(a, pl) - 1e-5) { next = a; v = 0; }
      }
      a = next;
      leaf.rotation.y = dir * a;
      // the collider follows the leaf
      if (!body && physics.world) {
        try {
          body = physics.world.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased());
          const cd = RAPIER.ColliderDesc.cuboid(w / 2, h / 2, t / 2 + 0.005).setCollisionGroups(groups(GROUP.STATIC, 0xffff)).setFriction(0.6);
          coll = physics.world.createCollider(cd, body);
        } catch { body = null; }
      }
      // never trap anyone: if a teleport (or anything) leaves the player inside the leaf, it stops being solid until
      // they are clear of it
      // (a sensor would still stop the character controller, which queries sensors too: drop its filter instead)
      if (coll) {
        const inside = ctl.dist(a, pl) < 0.3 + t / 2 - 0.01;
        if (inside !== ghost) { ghost = inside; coll.setCollisionGroups(groups(GROUP.STATIC, inside ? 0 : 0xffff)); }
      }
      if (body) {
        leaf.updateMatrixWorld();
        tmpW.copy(centre).applyMatrix4(leaf.matrixWorld);
        leaf.getWorldQuaternion(tmpQ).multiply(qYaw);
        body.setNextKinematicTranslation({ x: tmpW.x, y: tmpW.y, z: tmpW.z });
        body.setNextKinematicRotation({ x: tmpQ.x, y: tmpQ.y, z: tmpQ.z, w: tmpQ.w });
      }
    },
  };
  registerInteractable(leaf, ctl);
  // the leaf mesh is not raycast (see above): an invisible hit slab on the leaf takes the interaction ray
  const hit = new THREE.Mesh(new THREE.BoxGeometry(w, h, t + 0.04), new THREE.MeshBasicMaterial({ visible: false }));
  hit.position.copy(centre);
  hit.rotation.y = yaw0;
  hit.name = 'door_hit';
  leaf.add(hit);
  void STOVE;
  return ctl;
}
