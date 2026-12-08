// Look-development page (look.html): the outdoor world without the game: the real Renderer + post chain, Sky, Terrain,
// lake, Forest and GroundCover, nothing else (no places, creatures or UI), so the grade, the sky, the water and the
// ground can be tuned in a fraction of the game's boot time.
// URL: ?x=&z=&tx=&tz=&pitch=&hour=&cloud=&fog=&quality=high|medium|low|ultra (&pixelart for the old look; r10-look: the
// full-resolution GG-realism look is the default; &pixel=N (N >= 2) opts into round 9's pixel presentation, with
// &pixstyle=a|b|r for its post variant and &ink for outlines; &msaa=N overrides the preset's MSAA)
// window.__look = { ready, view({ x, z, tx, tz, pitch, hour, cloud, fog }), frame(n), info() }
import * as THREE from 'three';
import { Renderer } from './renderer';
import { Sky } from './sky';
import { G } from './globals';
import { Terrain } from '../world/terrain';
import { makeLake } from '../world/water';
import { Forest } from '../world/forest';
import { GroundCover } from '../world/groundcover';
import { heightAt } from '../world/layout';
import { QUALITY, applyRuntime, type QualityName } from '../game/quality';

const Q = new URLSearchParams(location.search);
const num = (k: string, d: number) => (Q.has(k) ? parseFloat(Q.get(k)!) : d);
const quality = QUALITY[(Q.get('quality') as QualityName) ?? 'high'] ?? QUALITY.high;
(globalThis as unknown as { __game: { quality: typeof quality } }).__game = { quality };

const canvas = document.getElementById('game') as HTMLCanvasElement;
const R = new Renderer(canvas);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(70, 16 / 9, 0.1, 1500);
scene.add(camera);
const sky = new Sky(scene);
const terrain = new Terrain();
scene.add(terrain.group, makeLake());
const weather = { cloud: num('cloud', 0.3), rain: 0, fog: num('fog', 0.1), storm: 0 };
let hour = num('hour', 12);

function place(v: { x: number; z: number; tx: number; tz: number; pitch?: number }): void {
  const y = heightAt(v.x, v.z) + 1.65;
  camera.position.set(v.x, y, v.z);
  const yaw = Math.atan2(-(v.tx - v.x), -(v.tz - v.z));
  camera.rotation.set(v.pitch ?? 0, yaw, 0, 'YXZ');
  camera.updateMatrixWorld();
}

R.adaptSpeed = 1e4; // captures: settle at once
function resize(): void {
  R.resize();
  const [w, h] = R.internalSize;
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}

let forest: Forest | null = null;
let ground: GroundCover | null = null;
let t = 0;
function frame(dt = 1 / 30, draw = true): void {
  t += dt;
  G.uTime.value = t;
  G.uWindStrength.value = 0.3 + 0.25 * Math.sin(t * 0.05);
  G.uGust.value += dt * (0.5 + G.uWindStrength.value);
  G.uCamPos.value.copy(camera.position);
  terrain.update(camera.position, 4);
  forest?.update(dt);
  ground?.update(camera);
  sky.update(hour, camera.position, weather, R.grade, t, 0);
  R.sunDir.copy(sky.sunDir); R.sunColor.copy(sky.sun.color); R.fogColor.copy(sky.fogColor);
  if (!draw) return;
  R.gl.shadowMap.autoUpdate = false; R.gl.shadowMap.needsUpdate = true;
  R.render(scene, camera);
}

async function boot(): Promise<void> {
  resize();
  window.addEventListener('resize', resize);
  place({ x: num('x', 139), z: num('z', -45), tx: num('tx', 205), tz: num('tz', -32), pitch: num('pitch', 0) });
  terrain.prime(camera.position);
  await terrain.loadDefault();
  forest = new Forest(scene, camera, R.gl, { lod0: quality.forest.lod0, lod1: quality.forest.lod1, far: quality.forest.far, shadow: quality.forest.shadow, density: quality.forest.density });
  forest.prewarm(camera.position.x, camera.position.z, 140);
  ground = new GroundCover(scene, camera, { forest, density: quality.ground });
  sky.sun.shadow.camera.layers.enable(1);
  applyRuntime(quality, R.gl, scene, sky.sun);
  for (let i = 0; i < 6; i++) frame();
  look.ready = true;
}

const look = {
  ready: false,
  view(v: { x: number; z: number; tx: number; tz: number; pitch?: number; hour?: number; cloud?: number; fog?: number }, frames = 8): void {
    if (v.hour !== undefined) hour = v.hour;
    if (v.cloud !== undefined) weather.cloud = v.cloud;
    if (v.fog !== undefined) weather.fog = v.fog;
    place(v);
    terrain.prime(camera.position);
    // stream and settle without drawing; draw the last two (the second one has last frame's motion history). The
    // impostors only rebuild every 10 frames: force one before drawing (a headless capture runs few frames)
    for (let i = 0; i < frames; i++) {
      if (i === frames - 2 && forest) { const f = forest as unknown as { dirtyFar: boolean; farAt: number }; f.dirtyFar = true; f.farAt = -1e9; }
      frame(1 / 30, i >= frames - 2);
    }
  },
  frame,
  info(): { calls: number; tris: number; lum: number; exp: number } {
    const gl = R.gl;
    gl.info.autoReset = false; gl.info.reset();
    R.fixedDt = 1 / 30;
    frame(0.0001);
    const r = { calls: gl.info.render.calls, tris: gl.info.render.triangles, lum: +R.debugLum().toFixed(4), exp: +R.grade.exposure.toFixed(3) };
    gl.info.autoReset = true;
    return r;
  },
  R, sky, scene, camera, terrain,
  get forest() { return forest; },
  get ground() { return ground; },
};
(window as unknown as { __look: typeof look }).__look = look;
void boot();
