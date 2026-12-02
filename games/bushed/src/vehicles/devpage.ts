// vehicle.html: the pickup alone on the real terrain (no forest, places or people), for fast checks of the driving
// model, the cab's controls, the hands and the mirrors. A stand-in game object carries what install.ts needs.
// Keys as in the game (W A S D, Space, E in/out, C camera); window.__dev = { game, truck, step(n, keys), shot() }.
import * as THREE from 'three';
import { physics, RAPIER, GROUP, groups } from '../physics/physics';
import { heightAt, SPOTS, WORLD } from '../world/layout';
import { input } from '../core/input';
import { Truck } from './truck';
import { installTruck } from './install';

const q = new URLSearchParams(location.search);
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(innerWidth, innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
document.body.appendChild(renderer.domElement);
input.attach(renderer.domElement);
const scene = new THREE.Scene();
const hour = Number(q.get('hour') ?? 14);
const night = hour > 20 || hour < 5;
scene.background = new THREE.Color(night ? 0x0b1018 : 0x9fb6c8);
scene.fog = new THREE.FogExp2(night ? 0x0b1018 : 0xa8bccb, night ? 0.02 : 0.006);
const camera = new THREE.PerspectiveCamera(68, innerWidth / innerHeight, 0.05, 600);
// a sky to reflect (the game uses the renderer's sky probe): a gradient dome with a bright sun patch, prefiltered
{
  const env = new THREE.Scene();
  const dome = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide,
    uniforms: { uNight: { value: night ? 1 : 0 } },
    vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform float uNight; varying vec3 vD; void main(){ float y = vD.y; vec3 sky = mix(vec3(0.75, 0.82, 0.9), vec3(0.32, 0.48, 0.75), smoothstep(0.0, 0.6, y)); vec3 gnd = vec3(0.16, 0.14, 0.1) * (0.6 + 0.4 * smoothstep(-0.3, 0.0, y)); vec3 c = y > 0.0 ? sky : gnd; c += vec3(6.0, 5.2, 4.2) * pow(max(dot(vD, normalize(vec3(0.5, 0.6, 0.4))), 0.0), 64.0); c *= mix(1.0, 0.03, uNight); gl_FragColor = vec4(c, 1.0); }',
  }));
  env.add(dome);
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(env, 0.02).texture;
  scene.environmentIntensity = 0.8;
}
scene.add(new THREE.HemisphereLight(night ? 0x26324a : 0xcfe0ef, night ? 0x0a0806 : 0x4a3d2a, night ? 0.25 : 1.4));
const sun = new THREE.DirectionalLight(night ? 0x6f86b8 : 0xffe2bd, night ? 0.15 : 2.8);
sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03;
Object.assign(sun.shadow.camera, { left: -25, right: 25, top: 25, bottom: -25, near: 1, far: 120 });
scene.add(sun, sun.target);

// ---- ground: a grid from heightAt, rebuilt round the truck as it goes
const groundMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 });
let ground: THREE.Mesh | null = null;
const gc = new THREE.Vector2(1e9, 1e9);
function buildGround(cx: number, cz: number): void {
  const N = 140, S = 2.2;
  const g = new THREE.PlaneGeometry(N * S, N * S, N, N).rotateX(-Math.PI / 2);
  const p = g.attributes.position as THREE.BufferAttribute, col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) + cx, z = p.getZ(i) + cz, h = heightAt(x, z);
    p.setXYZ(i, x, h, z);
    const n = (Math.sin(x * 0.7) * Math.sin(z * 0.53) + 1) * 0.04;
    const w = h < WORLD.waterY + 0.2;
    col.set(w ? [0.12, 0.16, 0.17] : [0.24 + n, 0.27 + n, 0.15], i * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.computeVertexNormals();
  if (ground) { ground.geometry.dispose(); scene.remove(ground); }
  ground = new THREE.Mesh(g, groundMat); ground.receiveShadow = true; scene.add(ground);
  gc.set(cx, cz);
}

// ---- a few trees to hit (static trunks)
function trees(cx: number, cz: number): void {
  const bark = new THREE.MeshStandardMaterial({ color: 0x4a3a2c, roughness: 0.9 });
  for (let i = 0; i < 12; i++) {
    const a = i * 2.39, r = 14 + (i % 4) * 7;
    const x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r, y = heightAt(x, z);
    const rad = 0.18 + (i % 3) * 0.06;
    const m = new THREE.Mesh(new THREE.CylinderGeometry(rad * 0.6, rad, 9, 10), bark);
    m.position.set(x, y + 4.5, z); m.castShadow = true; scene.add(m);
    const b = physics.world.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(x, y + 4.5, z));
    physics.world.createCollider(RAPIER.ColliderDesc.cylinder(4.5, rad).setCollisionGroups(groups(GROUP.STATIC, 0xffff)), b);
  }
}

const player = {
  yaw: 0, pitch: 0, enabled: true, pos: new THREE.Vector3(),
  teleport(x: number, y: number | null, z: number, yaw?: number) { this.pos.set(x, y ?? heightAt(x, z), z); if (yaw !== undefined) this.yaw = yaw; },
  addShake() {},
};
const game: any = {
  scene, camera, player, mode: 'walk', hour, quality: { name: q.get('q') ?? 'high' }, R: { gl: renderer, fx: {} },
  sky: { darkness: night ? 1 : 0 }, updaters: [] as ((dt: number) => void)[], lateUpdaters: [] as (() => void)[],
  events: { emit() {}, on() {} }, hands: { equip() {} }, arms: null, flags: new Set(),
  enterVehicle() { truck.enterSeat(game); }, exitVehicle() { truck.exitSeat(game); },
};
(window as any).__game = game;
let truck: Truck;

async function main(): Promise<void> {
  await physics.init();
  const x0 = Number(q.get('x') ?? SPOTS.cabin.x - 4), z0 = Number(q.get('z') ?? SPOTS.cabin.z - 6);
  buildGround(x0, z0);
  physics.ensureGround(x0, z0);
  trees(x0, z0);
  truck = new Truck();
  await truck.load();
  game.jeep = truck; game.truck = truck;
  scene.add(truck.root);
  truck.onEnter = () => game.enterVehicle();
  truck.spawn(x0, z0, Number(q.get('yaw') ?? 0));
  installTruck(game);
  if (night) { truck.headlights = true; }
  player.teleport(x0 + 3, null, z0 - 2, 0);
  camera.position.set(x0 + 5, heightAt(x0, z0) + 2, z0 + 6); camera.lookAt(x0, heightAt(x0, z0) + 1, z0);
  let last = performance.now();
  const step = (dt: number) => {
    const t = truck.root.position;
    if (Math.hypot(t.x - gc.x, t.z - gc.y) > 60) buildGround(t.x, t.z);
    if (game.mode === 'drive') {
      if (input.locked && !truck.uiCaptured) { player.yaw -= input.mouseDX * input.sensitivity; player.pitch = THREE.MathUtils.clamp(player.pitch - input.mouseDY * input.sensitivity, -1.0, 0.8); }
      player.yaw = THREE.MathUtils.clamp(player.yaw, -1.9, 1.9);
      if (input.pressed('KeyE') && Math.abs(truck.speed) < 1.5) game.exitVehicle();
      if (input.pressed('KeyH')) truck.headlights = !truck.headlights;
    } else if (input.pressed('KeyE')) game.enterVehicle();
    physics.streamTerrain([{ x: t.x, z: t.z }, ...truck.streamAhead()]);
    const inp = game.mode === 'drive' ? { throttle: input.held('KeyW') ? 1 : 0, brake: input.held('KeyS') ? 1 : 0, steer: input.axis('KeyD', 'KeyA'), handbrake: input.held('Space') } : { throttle: 0, brake: 0.2, steer: 0, handbrake: true };
    physics.update(dt, (h) => truck.update(h, inp));
    for (const u of game.updaters) u(dt);
    sun.position.copy(t).add(new THREE.Vector3(30, 50, 20)); sun.target.position.copy(t);
  };
  (window as any).__dev = {
    game, truck,
    step(n: number, keys: string[] = []) { const I = input as any; for (let i = 0; i < n; i++) { for (const k of keys) I.down.add(k); step(1 / 60); input.endFrame(); } for (const k of keys) I.down.delete(k); },
    shot() { renderer.render(scene, camera); return renderer.domElement.toDataURL('image/png'); },
    paused: q.has('paused'),
  };
  const frame = (now: number) => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (!(window as any).__dev.paused) { step(dt); renderer.render(scene, camera); input.endFrame(); }
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
  renderer.domElement.addEventListener('click', () => input.lock());
  (window as any).__ready = true;
}
void main().catch((e) => { console.error(e); (window as any).__err = String(e); });
