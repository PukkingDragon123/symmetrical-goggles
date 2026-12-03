// r7-faces: a light test page for the people's heads (faces.html): the cast built with their real 3D heads, under
// Pruneau's store lamps or outdoor daylight, through the game's own renderer and sky, plus the dialogue camera
// (CloseUp) on a fake game. Playwright drives it:
//   await __setup({ scene: 'store' | 'out', hour })                       build once
//   await __face({ who, yaw, dist, mm, up })                              a portrait (yaw: degrees off the face)
//   await __talk({ who, line, tags })                                     a real CloseUp shot on someone
//   __expr(who, name) / __talking(who, on)                                expressions, the talking mouth
import * as THREE from 'three';
import { Renderer } from '../gfx/renderer';
import { Sky } from '../gfx/sky';
import { G } from '../gfx/globals';
import { loadTex } from '../gfx/tex';
import { heightAt, SPOTS } from '../world/layout';
import { buildHuman, makeLook, type HumanModel, type HumanLook, type LookId } from '../humans';
import { headsReady } from '../humans/head/data';
import { bodyReady } from '../humans/body/data';
import type { Place } from '../places/kit';
import type { Game } from '../game/game';

const q = new URLSearchParams(location.search);
const W = window as unknown as Record<string, unknown> & { __ready?: boolean; __errors: string[] };
W.__errors = [];
addEventListener('error', (e) => W.__errors.push(String(e.message)));
addEventListener('unhandledrejection', (e) => W.__errors.push(String((e as PromiseRejectionEvent).reason)));
const canvas = document.getElementById('game') as HTMLCanvasElement;
const R = new Renderer(canvas);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, 16 / 9, 0.03, 900);
const sky = new Sky(scene);
sky.shadowSize = 12;

// ---- the cast (the story's people as the game builds them)
function odile(): HumanLook {
  const b = makeLook('shopkeeper');
  return { ...b, name: 'Odile Pruneau', seed: 2031, age: 0.82, build: { ...b.build, fem: 0.92, belly: 0.3, s: 0.9, shoulders: 0.86, hunch: 0.25, mass: 0.98 },
    facial: 'none', hair: { style: 'ponytail', color: '#d4cfc6', grey: 1 }, outer: { kind: 'cardigan', color: '#6a3a48', color2: '#3a2028', open: true },
    shirt: { kind: 'henley', color: '#d8cdb8', sleeve: 'long', tucked: true }, extras: undefined };
}
function ray(): HumanLook {
  const b = makeLook('player');
  return { ...b, name: 'Ray Tremblay', seed: 1923, age: 0.93, build: { ...b.build, hunch: 0.35, belly: 0.4, mass: 1.05 },
    hair: { style: 'thin', color: '#e6e2da', grey: 1 }, facial: 'fullBeard', outer: { kind: 'chore', color: '#7a5a34', color2: '#3a2818', open: true } };
}
const CAST: Record<string, () => HumanLook> = {
  gerard: () => makeLook('shopkeeper'), odile, lucien: () => makeLook('camp_cook'), megan: () => makeLook('ranger'), ray,
  hollis: () => makeLook('old_timer'), esko: () => makeLook('trapper'), jojo: () => makeLook('kid'), doug: () => makeLook('campDad'),
  marcel: () => makeLook('oldLogger'), hunter: () => makeLook('hunter'), mechanic: () => makeLook('mechanic'), player: () => makeLook('player'),
};
const people: Record<string, HumanModel> = {};
let place: Place | null = null;
let stage = new THREE.Vector3(), stageYaw = 0;
let hour = 13;

function groundPatch(cx: number, cz: number, half: number, step: number): THREE.Mesh {
  const n = Math.round((half * 2) / step);
  const g = new THREE.PlaneGeometry(half * 2, half * 2, n, n);
  g.rotateX(-Math.PI / 2);
  const p = g.attributes.position as THREE.BufferAttribute, uv = g.attributes.uv as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i) + cx, z = p.getZ(i) + cz; p.setXYZ(i, x, heightAt(x, z) - 0.02, z); uv.setXY(i, x / 2, z / 2); }
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ roughness: 0.95, map: loadTex('terrain/forest_floor_albedo.png', { repeat: true }) }));
  m.receiveShadow = true;
  return m;
}

function step(dt: number, draw = true): void {
  G.uTime.value += dt;
  G.uCamPos.value.copy(camera.position);
  place?.update(dt);
  for (const p of Object.values(people)) if (p.root.visible) p.anim.update(dt);
  sky.update(hour, camera.position, { cloud: 0.35, rain: 0, fog: 0.04, storm: 0 }, R.grade, G.uTime.value);
  R.sunDir.copy(sky.sunDir); R.sunColor.copy(sky.sun.color); R.fogColor.copy(sky.fogColor);
  cu?.update(dt);
  if (draw) R.render(scene, camera);
}

let cu: import('../game/talk/closeup').CloseUp | null = null;
let fake: Record<string, unknown> | null = null;

W.__setup = async (o: { scene: 'store' | 'out'; hour?: number; who?: string[] }) => {
  hour = o.hour ?? (o.scene === 'store' ? 20 : 14);
  await Promise.all([headsReady, bodyReady, import('../humans/gg/photo').then((m) => m.photosReady)]); // r9-humans: photo detail in
  if (o.scene === 'store') {
    const { buildStore } = await import('../places/store');
    place = await buildStore();
    scene.add(place.group);
    place.group.traverse((ob) => { ob.userData.game = { hour }; });
    scene.add(groundPatch(SPOTS.store.x, SPOTS.store.z, 30, 1));
    const spot = place.anchors.shopkeeper_spot;
    place.group.updateMatrixWorld(true);
    spot.getWorldPosition(stage);
    stageYaw = new THREE.Euler().setFromQuaternion(spot.getWorldQuaternion(new THREE.Quaternion()), 'YXZ').y;
  } else {
    const c = SPOTS.campsite;
    stage.set(c.x + 6, heightAt(c.x + 6, c.z + 6), c.z + 6);
    stageYaw = 2.3;
    scene.add(groundPatch(stage.x, stage.z, 40, 0.8));
  }
  for (const k of o.who ?? Object.keys(CAST)) {
    const m = buildHuman(CAST[k](), { lazy: false });
    m.root.visible = false;
    scene.add(m.root);
    people[k] = m;
  }
  for (let i = 0; i < 6; i++) step(1 / 30);
  await new Promise((r) => setTimeout(r, 500));
  // the dialogue camera on a fake game: you stand 1.3 m in front of whoever is on stage
  const { CloseUp } = await import('../game/talk/closeup');
  const fwd = new THREE.Vector3(Math.sin(stageYaw), 0, Math.cos(stageYaw)), side = new THREE.Vector3(fwd.z, 0, -fwd.x);
  const you = stage.clone().addScaledVector(fwd, Number(q.get('youd') ?? 1.3)).addScaledVector(side, Number(q.get('yous') ?? 0));
  fake = { mode: 'walk', camera, scene, player: { pos: you }, R, store: o.scene === 'store' ? place : null, cabin: null, arms: null, flashlight: null, sky, hands: null, toolModel: () => null };
  cu = new CloseUp(fake as unknown as Game);
  if (q.has('nodof')) cu.dofEnabled = false;
  if (q.has('nomb')) { const { motionBlur } = await import('../game/quality'); motionBlur.on = false; }
  return { tris: R.gl.info.render.triangles };
};

function show(who: string): HumanModel {
  for (const [k, p] of Object.entries(people)) p.root.visible = k === who;
  const m = people[who];
  m.root.position.copy(stage);
  m.root.rotation.y = stageYaw;
  m.anim.play(place ? 'idle' : 'idle');
  return m;
}

W.__face = async (o: { who: string; yaw?: number; dist?: number; mm?: number; up?: number; frames?: number; look?: boolean }) => {
  const m = show(o.who);
  const yaw = THREE.MathUtils.degToRad(o.yaw ?? 0), dist = o.dist ?? 0.95;
  m.root.updateMatrixWorld(true);
  const eye = new THREE.Vector3();
  const a = stageYaw + yaw;
  // frame where the eyes will be, let the head turn to the lens, then frame again
  const frame = () => {
    m.bones.head.getWorldPosition(eye); eye.y += 0.08 * m.height / 1.75;
    camera.position.set(eye.x + Math.sin(a) * dist, eye.y + (o.up ?? 0.02), eye.z + Math.cos(a) * dist);
    camera.lookAt(eye.x, eye.y - 0.035, eye.z);
  };
  step(1 / 30, false); frame();
  for (let i = 0; i < (o.frames ?? 24); i++) { if (o.look !== false) m.anim.lookAt(camera.position); step(1 / 30, false); }
  frame();
  camera.fov = (2 * Math.atan(12 / (o.mm ?? 68)) * 180) / Math.PI;
  camera.updateProjectionMatrix();
  for (let i = 0; i < 4; i++) { if (o.look !== false) m.anim.lookAt(camera.position); step(1 / 30, i >= 2); }
  return true;
};
W.__talk = async (o: { who: string; line?: string; tags?: string[]; frames?: number }) => {
  const m = show(o.who);
  for (let i = 0; i < 10; i++) step(1 / 30, false);
  (fake as { mode: string }).mode = 'walk';
  if (cu!.active) { cu!.release(); for (let i = 0; i < 40 && cu!.active; i++) step(1 / 20); }
  cu!.person(m, { first: false });
  cu!.line('npc', o.line ?? 'I am sorry. I was not there for the funeral.', new Set(o.tags ?? ['close']));
  m.anim.talking = true;
  cu!.snap();
  // as npcs.ts does: the person looks at your stand-in while you talk
  const eyes = new THREE.Vector3();
  for (let i = 0; i < (o.frames ?? 24); i++) {
    const y = cu!.you;
    if (y?.root.visible) m.anim.lookAt(y.bones.head.getWorldPosition(eyes).setY(eyes.y + 0.08));
    step(1 / 30, i >= (o.frames ?? 24) - 3);
  }
  return cu!.shotKind;
};
W.__body = async (o: { who: string; yaw?: number; dist?: number; mm?: number; anim?: string; frames?: number; y?: number }) => {
  const m = show(o.who);
  if (o.anim) m.anim.play(o.anim as Parameters<typeof m.anim.play>[0], { restart: true });
  const a = stageYaw + THREE.MathUtils.degToRad(o.yaw ?? 0), dist = o.dist ?? 3.2;
  const cy = stage.y + (o.y ?? m.height * 0.55);
  camera.position.set(stage.x + Math.sin(a) * dist, cy, stage.z + Math.cos(a) * dist);
  camera.lookAt(stage.x, cy - 0.02, stage.z);
  camera.fov = (2 * Math.atan(12 / (o.mm ?? 35)) * 180) / Math.PI;
  camera.updateProjectionMatrix();
  for (let i = 0; i < (o.frames ?? 30); i++) { m.anim.lookAt(camera.position); step(1 / 30, i >= (o.frames ?? 30) - 2); }
  return true;
};
// r9-humans: the first-person arms (src/humans/fprig.ts) as the player sees them, on the stage, beside the
// painted stand-in's hands: do they match?
let fpRig: import('../humans/fprig').FPRig | null = null;
W.__fp = async (o: { glove?: boolean; frames?: number }) => {
  const m = show('player');
  const { FPRig } = await import('../humans/fprig');
  if (!fpRig) { fpRig = new FPRig(makeLook('player')); scene.add(fpRig.mesh); }
  fpRig.setGloves(!!o.glove);
  // stand a metre behind the stand-in, facing the same way, hands held out in front
  const fwd = new THREE.Vector3(Math.sin(stageYaw), 0, Math.cos(stageYaw));
  fpRig.mesh.position.copy(stage).addScaledVector(fwd, -0.95);
  fpRig.mesh.rotation.set(0, stageYaw, 0);
  m.root.rotation.y = stageYaw + Math.PI; // the stand-in faces you, hands at its sides
  m.anim.play('idle');
  const d = fpRig.dims, e = d.eye, q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2.4);
  for (const [sd, k] of [['L', 1], ['R', -1]] as const) fpRig.armIK(sd, new THREE.Vector3(k * 0.15, e[1] - 0.3, e[2] + 0.36), q);
  fpRig.mesh.updateMatrixWorld(true);
  await new Promise((r) => setTimeout(r, 800)); // the scan's textures
  const eye = new THREE.Vector3(e[0], e[1], e[2] - 0.02).applyMatrix4(fpRig.mesh.matrixWorld);
  camera.position.copy(eye);
  const look = new THREE.Vector3(0, e[1] - 0.42, e[2] + 0.75).applyMatrix4(fpRig.mesh.matrixWorld);
  camera.lookAt(look);
  camera.fov = 62; camera.updateProjectionMatrix();
  for (let i = 0; i < (o.frames ?? 10); i++) step(1 / 30, i >= (o.frames ?? 10) - 2);
  return true;
};
W.__expr = (who: string, name: string) => { people[who]?.anim.expression(name, 0); };
W.__talking = (who: string, on: boolean) => { if (people[who]) people[who].anim.talking = on; };
W.__step = (n = 1) => { for (let i = 0; i < n; i++) step(1 / 30); };
W.__people = people;
/** debug: what a ray from someone's eyes toward a point hits in the place */
W.__probe = (who: string, dx: number, dy: number, dz: number) => {
  const m = people[who]; const e = new THREE.Vector3(); m.bones.head.getWorldPosition(e); e.y += 0.08;
  const dir = new THREE.Vector3(dx, dy, dz).normalize();
  const rc = new THREE.Raycaster(e, dir, 0.05, 1.2);
  const hits = place ? rc.intersectObject(place.group, true) : [];
  return hits.slice(0, 6).map((h) => { const o = h.object as THREE.Mesh; o.geometry.computeBoundingSphere(); const sp = o.geometry.boundingSphere!.clone().applyMatrix4(o.matrixWorld); return `${o.name || o.type}|${(o.parent?.name) || ''} d=${h.distance.toFixed(2)} r=${sp.radius.toFixed(2)} inst=${!!(o as THREE.InstancedMesh).isInstancedMesh} vis=${o.visible}`; });
};
W.__stage = () => ({ yaw: stageYaw, x: stage.x, z: stage.z });
/** debug: the head in plain grey clay (shape), or its texture without lighting */
W.__plain = (who: string, mode: 'clay' | 'tex' | 'off') => {
  const rig = people[who]?.human.faceRig as unknown as { mesh: THREE.SkinnedMesh } | null;
  if (!rig) return;
  const mats = rig.mesh.material as THREE.Material[];
  const sk = mats[0] as THREE.MeshStandardMaterial;
  const u = sk.userData as { map?: THREE.Texture | null };
  if (u.map === undefined) u.map = sk.map;
  sk.map = mode === 'clay' ? null : u.map!; sk.color.set(mode === 'clay' ? 0xb0aaa4 : 0xffffff);
  sk.emissive.set(mode === 'tex' ? 0xffffff : 0x000000); sk.emissiveMap = mode === 'tex' ? u.map! : null;
  sk.needsUpdate = true;
};

function onResize(): void { R.resize(); const [w, h] = R.internalSize; camera.aspect = w / h; camera.updateProjectionMatrix(); }
addEventListener('resize', onResize);
onResize();
W.__ready = true;
void q; void ({} as LookId);
