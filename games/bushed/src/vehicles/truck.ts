// The player's vehicle (round 7): a lifted mid-80s 4x4 pickup that hauls logs in its bed, on a real dynamic Rapier
// body (./vehiclesim.ts: ray-cast suspension, tyres, engine, gearbox). It keeps the Jeep's API (src/vehicles/jeep.ts
// re-exports this class as Jeep), so main.ts, game.ts, the cinematics, the ground cover and the hunting noises work
// unchanged: spawn, occupied, speed, running, onEnter, autopilot / driveRoute, cameraEnabled, mounts, loadLog.
// New: truck.events ('enter', 'exit', 'crash', 'stall', 'ignition', 'gear', 'flip', 'righted'), mounts.phone (the
// dash cradle the phone docks into), enterSeat / exitSeat (the door, the camera move, a free spot to step out to),
// recover() (winch it back onto its wheels after a roll), the cab's 3D controls (./cab.ts, installed by install.ts).
//
// Model: public/assets/vehicles/pickup.glb + pickup.json, built by tools/blender/vehicle/build_vehicle.py from
// "Lightbody Lifted '85" by DanielZhabotinsky (Sketchfab, CC BY 4.0). Full-resolution textures (no pixel filter), a
// painted-on weathering pass in the shader (mud thrown up by the tyres, dust on the flats, rust at the sills).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { physics, RAPIER, GROUP, groups } from '../physics/physics';
import { canvasTex } from '../gfx/tex';
import { crunchTexture, crunchMaterial } from '../gfx/crunch';
import { marks } from '../world/marks';
import { debris, puffs } from '../gfx/particles';
import { heightAt } from '../world/layout';
import { G } from '../gfx/globals';
import { registerInteractable } from '../game/interact';
import { audio } from '../audio/audio';
import { hud } from '../ui/hud';
import { VehicleSim, SPEC, type AutopilotSpec, type WheelDef } from './vehiclesim';
import { TruckAudio } from './truckaudio';
import { TruckDamage } from './truckdamage';
import { TruckCargo } from './truckcargo';
import { VehicleEvents } from './events';
import type { WoodPiece } from '../chop/wood';
import type { Cab } from './cab';
import type { TruckRadio } from './radio';
import type { DriverHands } from './driverhands';
import type { Mirrors } from './mirrors';
import { fillType } from '../ui/typeset'; // r13-fonts: pixel type (src/ui/typeset.ts)
import { FONT } from '../ui/type'; // r13-fonts: the pixel font tokens

export interface TruckMeta {
  wheelRadius: number; wheelWidth: number; wheelbase: number; track: number; axleFront: number; axleRear: number;
  size: [number, number, number];
  bed: { x: number; z0: number; z1: number; deckY: number; bunkY: number; bunks: number[]; stakeX: number; stakeTop: number; wallTop: number };
  anchors: Record<string, [number, number, number]> & {
    mirrorL?: { c: [number, number, number]; back: number; size: [number, number] };
    mirrorR?: { c: [number, number, number]; back: number; size: [number, number] };
  };
  pivots: Record<string, { pos: [number, number, number]; axis: [number, number, number]; radius?: number }>;
}
/** kept for code written against the Jeep */
export interface JeepMeta {
  wheels: { name: string; pos: [number, number, number]; radius: number; front: boolean; left: boolean }[];
  steeringWheel?: string;
  seat?: [number, number, number];
  size?: [number, number, number];
  doors?: string[];
}
export interface DriveInput { throttle: number; brake: number; steer: number; handbrake: boolean }

export type MountName = 'driver' | 'hood' | 'bumper' | 'wheel_fl' | 'wheel_rr' | 'side_l' | 'side_r' | 'bed' | 'rear' | 'chase' | 'front' | 'top' | 'low_front' | 'phone' | 'passenger';

const WHEELS = ['wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr'] as const;
/** far LOD: past this the merged low-poly truck stands in (no interior, no small parts) */
const FAR_LOD = 48;
const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));

const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4();
const _c = new THREE.Color(), _n = new THREE.Vector3(), _e = new THREE.Euler();
const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0);
const NONE: { x: number; z: number }[] = [];
const AHEAD: { x: number; z: number }[] = [{ x: 0, z: 0 }];

// ------------------------------------------------------------------------------------------------ weathering
/** shared by every truck material: the truck's inverse world matrix, how filthy it is, the photo layers */
export const TRUCK_U = {
  uTruckInv: { value: new THREE.Matrix4() },
  uMud: { value: 0.55 },
  uDust: { value: 0.6 },
  uRust: { value: 0.5 },
  tMud: { value: null as THREE.Texture | null },
  tDust: { value: null as THREE.Texture | null },
  tRust: { value: null as THREE.Texture | null },
  tGrain: { value: null as THREE.Texture | null },
};
/**
 * Mildly pixelated textures (art direction v3) through the shared helper (src/gfx/crunch.ts): nearest magnification,
 * trilinear mipmaps + anisotropy, downsampled to the level's texels-per-metre given the texture's density on the truck.
 */
export function crunch(t: THREE.Texture | null | undefined, pxPerMetre?: number): void {
  if (!t || t.userData.keepSmooth) return;
  crunchTexture(t, pxPerMetre);
}
/** the photo layers (CC0: Poly Haven brown_mud_02, dry_mud_field_001; ambientCG / Poly Haven rust; a dash plastic), 256 px a metre */
function loadLayers(): void {
  if (TRUCK_U.tMud.value) return;
  const L = new THREE.TextureLoader();
  const ld = (f: string, ppm: number) => {
    const t = L.load('assets/vehicles/' + f);
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
    crunch(t, ppm);   // 256 px tiles laid ~1 m across
    return t;
  };
  TRUCK_U.tMud.value = ld('mud.jpg', 205); TRUCK_U.tDust.value = ld('dust.jpg', 230); TRUCK_U.tRust.value = ld('rust.jpg', 256); TRUCK_U.tGrain.value = ld('dash_grain.jpg', 256);
}
const NOISE_GLSL = /* glsl */`
float tkH(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float tkN(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(tkH(i), tkH(i + vec3(1, 0, 0)), f.x), mix(tkH(i + vec3(0, 1, 0)), tkH(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(tkH(i + vec3(0, 0, 1)), tkH(i + vec3(1, 0, 1)), f.x), mix(tkH(i + vec3(0, 1, 1)), tkH(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
/* a photo texture laid on the truck from three sides (truck space, no seams across panels) */
vec3 tkTri(sampler2D t, vec3 p, vec3 n, float s) {
  vec3 w = pow(abs(n), vec3(4.0)); w /= (w.x + w.y + w.z + 1e-4);
  return texture2D(t, p.zy * s).rgb * w.x + texture2D(t, p.xz * s).rgb * w.y + texture2D(t, p.xy * s).rgb * w.z;
}
`;
/**
 * The bush on the truck, painted from photographs (truck space, the same across every panel): wet mud thrown up by
 * the tyres (heavy low down and in the arches, splatter higher), dry dust on the flats and in streaks, rust blooming
 * at the sills. Mud kills the clear coat and the shine. kind: 'paint' | 'trim' | 'tyre' | 'interior' (a plastic grain).
 */
function weather(m: THREE.MeshStandardMaterial, kind: 'paint' | 'trim' | 'tyre' | 'interior'): void {
  if (m.userData.tkWeather) return;
  loadLayers();
  m.userData.tkWeather = kind;
  if (kind !== 'interior') m.userData.keepGloss = true;
  const mudK = kind === 'tyre' ? 1.5 : kind === 'trim' ? 1.15 : kind === 'interior' ? 0.0 : 1;
  const dustK = kind === 'interior' ? 0.3 : kind === 'tyre' ? 0.6 : 1;
  const rustK = kind === 'paint' ? 1 : kind === 'trim' ? 0.6 : 0;
  const physical = (m as THREE.MeshPhysicalMaterial).isMeshPhysicalMaterial;
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => {
    prev.call(m, sh, r);
    sh.uniforms.uTruckInv = TRUCK_U.uTruckInv;
    sh.uniforms.uMud = TRUCK_U.uMud; sh.uniforms.uDust = TRUCK_U.uDust; sh.uniforms.uRust = TRUCK_U.uRust;
    sh.uniforms.tMud = TRUCK_U.tMud; sh.uniforms.tDust = TRUCK_U.tDust; sh.uniforms.tRust = TRUCK_U.tRust; sh.uniforms.tGrain = TRUCK_U.tGrain;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nuniform mat4 uTruckInv;\nvarying vec3 vTk;\nvarying vec3 vTkN;')
      .replace('#include <project_vertex>', `#include <project_vertex>
        vTk = (uTruckInv * modelMatrix * vec4(transformed, 1.0)).xyz;
        vTkN = normalize(mat3(uTruckInv) * mat3(modelMatrix) * objectNormal);`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform float uMud, uDust, uRust;\nuniform sampler2D tMud, tDust, tRust, tGrain;\nvarying vec3 vTk;\nvarying vec3 vTkN;\n${NOISE_GLSL}`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        float tkRough = 0.0;
        {
          vec3 p = vTk, n = normalize(vTkN);
          ${kind === 'interior' ? `
          // years of hands and boots: a moulded-plastic grain, a little dust on the flats
          float g = dot(tkTri(tGrain, p, n, 1.0), vec3(0.333));
          diffuseColor.rgb *= 0.72 + 0.6 * g;
          float dust = smoothstep(0.6, 0.95, n.y) * uDust * ${dustK.toFixed(2)} * (0.4 + 0.6 * tkN(p * 6.0));
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.42, 0.38, 0.32), dust * 0.35);
          tkRough = dust * 0.5;` : `
          vec3 mudT = tkTri(tMud, p, n, 0.8), dustT = tkTri(tDust, p, n, 0.9), rustT = tkTri(tRust, p, n, 1.0);
          float mudL = dot(mudT, vec3(0.333)), n1 = tkN(p * 2.7), n2 = tkN(p * 9.0 + 7.0), n3 = tkN(p * 41.0 + 3.0);
          // mud: low down and in the arches, the photo's own lumps breaking up its top edge
          float h = p.y + (n1 - 0.5) * 0.3 + (mudL - 0.35) * 0.5;
          float mud = smoothstep(0.95, 0.4, h) * (0.55 + 0.45 * smoothstep(0.3, 0.75, n2));
          float arch = smoothstep(0.62, 0.22, length(vec2(abs(p.z - 1.586), p.y - 0.42))) + smoothstep(0.62, 0.22, length(vec2(abs(p.z + 1.3145), p.y - 0.42)));
          mud = max(mud, arch * 0.9 * (0.6 + 0.4 * n3));
          float spl = smoothstep(0.74, 0.8, n3) * smoothstep(1.35, 0.55, p.y);
          mud = clamp(max(mud, spl * 0.8) * uMud * ${mudK.toFixed(2)}, 0.0, 0.96);
          float dryK = smoothstep(0.25, 0.6, mud) * (1.0 - smoothstep(0.6, 0.94, mud));
          vec3 mudC = mix(mudT * 0.62, dustT * 0.95, dryK * 0.7);
          // dust: on what faces the sky, and streaks running down the sides
          float dust = smoothstep(0.5, 0.95, n.y) * (0.3 + 0.5 * n1) * uDust * ${dustK.toFixed(2)};
          dust += smoothstep(0.4, 0.0, abs(n.y)) * smoothstep(0.55, 0.75, tkN(vec3(p.x * 30.0, p.y * 2.0, p.z * 30.0))) * 0.18 * uDust * ${dustK.toFixed(2)};
          // rust: blooms at the sills, the arch lips and the tailgate's lower edge
          float rz = smoothstep(0.66, 0.8, n2 * 0.55 + n1 * 0.45 + n3 * 0.15) * smoothstep(0.82, 0.48, p.y);
          rz += smoothstep(0.8, 0.86, n3 * 0.7 + n1 * 0.4) * 0.5;
          float rust = clamp(rz * uRust * ${rustK.toFixed(2)} * (0.6 + 0.8 * dot(rustT, vec3(0.333))), 0.0, 1.0);
          diffuseColor.rgb = mix(diffuseColor.rgb, rustT * 0.9, rust * 0.9);
          diffuseColor.rgb = mix(diffuseColor.rgb, dustT, clamp(dust, 0.0, 0.6));
          diffuseColor.rgb = mix(diffuseColor.rgb, mudC, mud);
          tkRough = max(mud, max(rust, dust * 0.7));`}
        }`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.97, tkRough);')
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor *= 1.0 - tkRough;');
    if (physical) sh.fragmentShader = sh.fragmentShader.replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n#ifdef USE_CLEARCOAT\nmaterial.clearcoat *= 1.0 - tkRough;\n#endif');
  };
  const key = m.customProgramCacheKey.bind(m);
  m.customProgramCacheKey = () => key() + '|tk' + kind;
  m.needsUpdate = true;
}

/**
 * The windows: dark-tinted glass that mirrors the sky from outside and stays clear from the seat; a film of road
 * dust, heavier at the edges, and on the windshield the two fans the wipers keep clean (truck space).
 */
function grime(m: THREE.MeshStandardMaterial): void {
  if (m.userData.tkWeather) return;
  m.userData.tkWeather = 'glass';
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => {
    prev.call(m, sh, r);
    sh.uniforms.uTruckInv = TRUCK_U.uTruckInv;
    sh.uniforms.uDust = TRUCK_U.uDust;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nuniform mat4 uTruckInv;\nvarying vec3 vTk;')
      .replace('#include <project_vertex>', '#include <project_vertex>\n        vTk = (uTruckInv * modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform float uDust;\nvarying vec3 vTk;\n${NOISE_GLSL}
        float tkArc(vec2 w, vec2 p) {
          vec2 d = w - p; float r = length(d); float a = atan(d.y, -d.x);
          return smoothstep(0.07, 0.1, r) * (1.0 - smoothstep(0.43, 0.47, r)) * smoothstep(-0.08, 0.02, a) * (1.0 - smoothstep(2.55, 2.7, a));
        }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        float tkDust = 0.0;
        {
          float wsd = step(0.62, vTk.z) * step(1.18, vTk.y);
          vec2 w = vec2(vTk.x, vTk.y + (vTk.z - 0.9) * 0.6);
          float clean = wsd * max(tkArc(w, vec2(0.36, 1.2)), tkArc(w, vec2(-0.2, 1.2)));
          float n = tkN(vTk * 38.0) * 0.6 + tkN(vTk * 7.0) * 0.4;
          float edge = smoothstep(0.52, 0.7, abs(vTk.x)) * wsd + smoothstep(1.5, 1.62, vTk.y) + smoothstep(0.75, 0.62, vTk.z) * 0.35;
          tkDust = clamp(((0.15 + 0.6 * n) * (1.0 - clean * 0.9) + edge * 0.7) * uDust, 0.0, 1.0);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.5, 0.46, 0.4), tkDust * 0.45);
        }`)
      .replace('#include <opaque_fragment>', `
        // seen from inside (the back faces) the glass all but disappears; outside it's tinted and mirrors the sky
        float tkA = gl_FrontFacing ? diffuseColor.a : diffuseColor.a * 0.18;
        tkA = clamp(tkA + tkDust * 0.075, 0.0, 0.6);
        diffuseColor.a = tkA;
        #include <opaque_fragment>
        gl_FragColor.a = tkA;`);
  };
  const key = m.customProgramCacheKey.bind(m);
  m.customProgramCacheKey = () => key() + '|tkglass';
  m.needsUpdate = true;
}

/** sky reflections for the paint, chrome and glass: the renderer's sky probe, prefiltered every few seconds */
export class TruckEnv {
  private pm: THREE.PMREMGenerator | null = null;
  private rt: THREE.WebGLRenderTarget | null = null;
  private t = 0;
  readonly mats = new Set<THREE.MeshStandardMaterial>();
  constructor(public gl: THREE.WebGLRenderer | null) {}
  update(dt: number, probe: THREE.Texture | null, scene: THREE.Scene | null): void {
    // the renderer lights the whole world with the sky (scene.environment): then the truck just uses that
    if (scene?.environment) {
      if (this.own) { this.own = false; for (const m of this.mats) { m.envMap = null; m.needsUpdate = true; } }
      return;
    }
    if (!this.gl || !probe) return;
    this.t -= dt;
    if (this.t > 0 && this.rt && this.own) return;
    this.t = 2.5;
    this.pm ??= new THREE.PMREMGenerator(this.gl);
    const prev = this.gl.getRenderTarget();
    this.rt = this.pm.fromEquirectangular(probe, (this.rt ?? undefined) as never) as THREE.WebGLRenderTarget;
    this.gl.setRenderTarget(prev);
    if (!this.own) { this.own = true; for (const m of this.mats) { m.envMap = this.rt.texture; m.needsUpdate = true; } }
  }
  private own = false;
}

function beamMesh(len: number, rTop: number, rBot: number): THREE.Mesh {
  const g = new THREE.CylinderGeometry(rTop, rBot, len, 16, 1, true);
  g.translate(0, -len / 2, 0);
  g.rotateX(-Math.PI / 2);
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { uI: { value: 0 }, uLen: { value: len } },
    vertexShader: 'uniform float uLen; varying float vZ; varying vec3 vN; varying vec3 vV; void main(){ vZ = position.z / uLen; vec4 mv = modelViewMatrix * vec4(position,1.0); vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform float uI; varying float vZ; varying vec3 vN; varying vec3 vV; void main(){ float face = abs(dot(vN, vV)); float soft = smoothstep(0.2, 0.9, face) * smoothstep(0.0, 0.12, vZ) * (1.0 - vZ) * (1.0 - vZ); gl_FragColor = vec4(vec3(1.0,0.93,0.78) * uI * soft * 0.008, 1.0); }',
  });
  const mesh = new THREE.Mesh(g, m);
  mesh.frustumCulled = false;
  return mesh;
}

function plateTexture(): THREE.Texture {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 256;
  const g = c.getContext('2d')!;
  const grd = g.createLinearGradient(0, 0, 0, 256);
  grd.addColorStop(0, '#e9e4d2'); grd.addColorStop(1, '#cfc8b2');
  g.fillStyle = grd; g.fillRect(0, 0, 512, 256);
  g.strokeStyle = '#26365c'; g.lineWidth = 10; g.strokeRect(10, 10, 492, 236);
  g.fillStyle = '#26365c'; g.textAlign = 'center';
  g.font = `bold 38px ${FONT.ui}`; fillType(g, 'KETTLE LAKE', 256, 64); // r13-fonts
  g.font = `bold 120px ${FONT.big}`; fillType(g, 'BKT 471', 256, 182); // r13-fonts
  g.font = `italic 28px ${FONT.ui}`; fillType(g, 'bush country', 256, 228); // r13-fonts
  // grime from the road and rust bleeding from the bolts
  for (let i = 0; i < 1400; i++) { g.fillStyle = `rgba(${70 + Math.random() * 40},${52 + Math.random() * 20},30,${Math.random() * 0.18})`; g.fillRect(Math.random() * 512, 130 + Math.random() * 126, 3, 3); }
  for (const x of [52, 460]) { const rg = g.createLinearGradient(0, 30, 0, 120); rg.addColorStop(0, 'rgba(120,62,24,0.6)'); rg.addColorStop(1, 'rgba(120,62,24,0)'); g.fillStyle = rg; g.fillRect(x - 6, 30, 12, 90); g.fillStyle = '#7a7a72'; g.beginPath(); g.arc(x, 36, 9, 0, 7); g.fill(); }
  const t = canvasTex(c);
  t.userData.keepSmooth = true;   // lettering stays smooth
  return t;
}

export class Truck {
  readonly root = new THREE.Group();
  /** the body (everything but the wheels); kept from the leaf-sprung truck: the seat, the mounts and the cab live here */
  readonly sprung = new THREE.Group();
  model: THREE.Object3D | null = null;
  tmeta!: TruckMeta;
  meta!: JeepMeta;
  phys!: VehicleSim;
  readonly sound = new TruckAudio();
  readonly events = new VehicleEvents();
  /** sky reflections (install.ts gives it the renderer) */
  env = new TruckEnv(null);
  private sceneRef: THREE.Scene | null = null;
  damage!: TruckDamage;
  cargo!: TruckCargo;
  readonly nodes: Record<string, THREE.Object3D> = {};
  readonly seat = new THREE.Object3D();
  readonly mounts = {} as Record<MountName, THREE.Object3D>;
  readonly hitch = new THREE.Vector3(0, 0.55, -2.55);
  readonly lights: THREE.SpotLight[] = [];
  // state (Jeep API)
  speed = 0;
  steer = 0;
  headlights = false;
  highBeam = false;
  lightBar = false;
  workLights = false;
  /** -1 left, 0 off, 1 right (the stalk) */
  indicator = 0;
  /** quality preset 'low': no volumetric beams, fewer particles (set before load(); src/game/quality.ts) */
  lowQuality = false;
  /** the drive camera (install.ts) follows the seat; turn it off for authored shots while driving */
  cameraEnabled = true;
  onEnter: () => void = () => {};
  onCollision: ((c: { point: THREE.Vector3; speed: number; normal: THREE.Vector3 }) => void) | null = null;
  /** a transition (getting in or out) owns the camera: 0..1, or -1 when none */
  transition = -1;
  /** the cab UI (install.ts sets it): true while a control holds the mouse */
  uiCaptured = false;
  /** installed by install.ts: the dash controls, the radio, the driver's hands, the mirrors */
  cab: Cab | null = null;
  radio: TruckRadio | null = null;
  hands: DriverHands | null = null;
  mirrors: Mirrors | null = null;
  /** the drive camera: the driver's seat or the chase camera (C) */
  camMode: 'cab' | 'chase' = 'cab';
  private wheelNodes: { o: THREE.Object3D; base: THREE.Vector3; front: boolean }[] = [];
  private steerWheel: THREE.Object3D | null = null;
  private steerAxis = new THREE.Vector3(0, 0.42, -0.91);
  private steerBase = new THREE.Quaternion();
  private headSpot!: THREE.SpotLight;
  private auxSpot!: THREE.SpotLight;
  private beams: THREE.Mesh[] = [];
  private lens: Record<string, THREE.MeshStandardMaterial[]> = {};
  private pools: { tail: THREE.Mesh; head: THREE.Mesh } | null = null;
  private inp = { thr: 0, brk: 0, steer: 0, rev: 0, fwd: 0, shift: 0 };
  private headLevel = 0;
  private trackT = 0;
  private fxT = 0;
  private hitCool = 0;
  private autoResolve: (() => void) | null = null;
  private doorAnim = { a: 0, t: 0, hold: 0 };
  private tailAnim = { a: 0, t: 0 };
  private lastHandbrake = true;
  private splashT = 0;
  private aHood = new THREE.Vector3(0, 1.1, 1.6);
  private aExhaust: THREE.Vector3 | null = null;
  private nearOnly: THREE.Object3D[] = [];
  private bodyNode: THREE.Object3D | null = null;
  private far: THREE.Object3D | null = null;
  private farLod = false;
  private cabMats: THREE.MeshStandardMaterial[] = [];
  private cabFill = 0;
  // interpolation between physics steps (the camera rides in the cab: no 60 Hz judder at high refresh rates)
  private prevPos = new THREE.Vector3();
  private curPos = new THREE.Vector3();
  private prevQ = new THREE.Quaternion();
  private curQ = new THREE.Quaternion();
  private flipT = 0;
  private flipped = false;
  private recovering: { t: number; from: THREE.Vector3; fq: THREE.Quaternion; to: THREE.Vector3; tq: THREE.Quaternion } | null = null;
  private occ = false;

  constructor() {
    this.root.name = 'truck_root';
    this.root.add(this.sprung);
  }

  get occupied(): boolean { return this.occ; }
  set occupied(v: boolean) { this.occ = v; if (this.phys) this.phys.occupied = v; if (v) this.phys?.body?.wakeUp(); }
  get body(): RAPIER.RigidBody { return this.phys?.body as RAPIER.RigidBody; }
  get rpm(): number { return this.phys.rpm; }
  get gear(): number { return this.phys.gear === 'R' ? 0 : this.phys.autoGear; }
  get running(): boolean { return this.phys.engineOn; }
  set running(v: boolean) {
    if (v === this.phys.engineOn) return;
    if (v && this.phys.fuel <= 0) return;
    this.phys.engineOn = v;
    if (v) this.phys.rpm = Math.max(this.phys.rpm, SPEC.idle);
    this.sound.setOn(v, { instant: !this.occupied });
    this.events.emit('ignition', { on: v });
  }
  get forward(): THREE.Vector3 { return new THREE.Vector3(0, 0, 1).applyQuaternion(this.root.quaternion); }
  get mass(): number { return this.phys.mass; }
  get loaded(): number { return this.phys.cargoKg; }
  /** cinematics: is the autopilot driving */
  get autopiloting(): boolean { return !!this.phys.auto && !this.phys.auto.done; }

  /** put a bucked log (a WoodPiece) in the bed: winched aboard if there is room, false when the bed is full */
  loadLog(piece: WoodPiece): boolean { return this.cargo?.loadLog(piece) ?? false; }

  async load(): Promise<void> {
    const meta = (this.tmeta = (await (await fetch('assets/vehicles/pickup.json')).json()) as TruckMeta);
    const S = meta.size;
    this.meta = {
      wheels: WHEELS.map((n) => ({ name: n, pos: meta.pivots[n].pos, radius: meta.wheelRadius, front: n.includes('_f'), left: n.endsWith('l') })),
      size: [S[0], S[1], -2 * this.hitch.z - 0.24], seat: meta.anchors.driverEye, steeringWheel: 'steering_wheel', doors: ['door_l'],
    };
    const defs: WheelDef[] = WHEELS.map((n) => ({ name: n, pos: new THREE.Vector3(...meta.pivots[n].pos), front: n.includes('_f'), left: n.endsWith('l') }));
    this.phys = new VehicleSim(defs, meta.wheelRadius, meta.wheelWidth);
    this.phys.occupied = this.occ;
    const gltf = await new GLTFLoader().loadAsync('assets/vehicles/pickup.glb');
    const m = gltf.scene;
    m.traverse((o) => { if (o.name) this.nodes[o.name] = o; });
    const plate = plateTexture();
    const seen = new Map<THREE.Material, THREE.Material>();
    m.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.castShadow = true; mesh.receiveShadow = true;
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      const out = mats.map((mt) => {
        const sm = mt as THREE.MeshStandardMaterial;
        // every map of the model: the shared crunch, at each atlas's density on the truck (texels per metre)
        const ppm = /^light_|lens/.test(o.name) || sm.name === 'lens' || sm.name === 'glass' ? 700 : sm.name === 'interior' ? 360 : sm.name === 'tyre' ? 360 : sm.name === 'trim' ? 170 : sm.name === 'paint' ? 120 : 200;
        crunchMaterial(sm, ppm);
        if (/^light_/.test(o.name)) {
          // every lamp gets its own glowing copy of the painted lens
          const c = sm.clone();
          c.emissive = new THREE.Color(/tail/.test(o.name) ? 0xff2008 : /ind/.test(o.name) ? 0xff8a10 : /reverse/.test(o.name) ? 0xfff4e8 : 0xfff1d6);
          c.emissiveIntensity = 0;
          c.userData.keepGloss = true; c.envMapIntensity = 1.2;
          (this.lens[o.name] ??= []).push(c);
          this.env.mats.add(c);
          return c;
        }
        const hit = seen.get(sm);
        if (hit) return hit;
        let res: THREE.Material = sm;
        if (sm.name === 'glass') {
          // laminated glass: dark-tinted from outside (it mirrors the sky), near-clear from the seat (see grime())
          sm.transparent = true; sm.opacity = 0.34; sm.depthWrite = false; sm.roughness = 0.03; sm.metalness = 0;
          sm.color.setRGB(0.035, 0.045, 0.045); sm.side = THREE.DoubleSide; sm.envMapIntensity = 1.8;
          grime(sm); this.env.mats.add(sm);
        } else if (sm.name === 'paint') {
          // a deep, sun-faded forest-green metallic under a tired clear coat (mud and dust kill the coat: weather())
          const pm = new THREE.MeshPhysicalMaterial({
            name: 'paint', map: sm.map, normalMap: sm.normalMap, roughnessMap: sm.roughnessMap, metalnessMap: sm.metalnessMap,
            color: new THREE.Color().setRGB(0.06, 0.1, 0.066), roughness: 0.42, metalness: 0.35,
            clearcoat: 0.7, clearcoatRoughness: 0.28, envMapIntensity: 1.1,
          });
          if (sm.normalMap) pm.normalScale.copy(sm.normalScale);
          weather(pm, 'paint'); this.env.mats.add(pm);
          res = pm;
        } else if (sm.name === 'trim' || sm.name === 'steel' || sm.name === 'cable' || sm.name === 'hook_red') {
          // the chrome bullbar, roll bar and steps, black plastics, the frame (the metal map says which)
          sm.envMapIntensity = sm.name === 'trim' ? 1.2 : 0.7;
          if (sm.name === 'steel') { sm.roughness = 0.45; sm.metalness = 0.8; }
          weather(sm, 'trim'); this.env.mats.add(sm);
        } else if (sm.name === 'tyre') { sm.roughness = Math.max(sm.roughness, 0.82); sm.metalness = 0; weather(sm, 'tyre'); }
        else if (sm.name === 'interior') { weather(sm, 'interior'); }
        else if (sm.name === 'lens') { sm.envMapIntensity = 1.2; sm.roughness = Math.min(sm.roughness, 0.2); this.env.mats.add(sm); }
        else if (sm.name === 'plate') { const p = sm.clone(); p.map = plate; p.color.setRGB(1, 1, 1); p.roughness = 0.75; res = p; }
        seen.set(sm, res);
        return res;
      });
      mesh.material = Array.isArray(mesh.material) ? out : out[0];
    });
    this.model = m;
    // hierarchy: root (the body's pose) > sprung (the body parts, seat, mounts, lights) + the wheels
    const bodyG = this.nodes.bodygroup;
    this.bodyNode = bodyG;
    this.sprung.add(bodyG);
    for (const n of WHEELS) {
      const o = this.nodes[n];
      if (!o) continue;
      this.root.add(o);
      this.wheelNodes.push({ o, base: o.position.clone(), front: n.includes('_f') });
    }
    const far = this.nodes.lod_far;
    if (far) { this.sprung.add(far); far.visible = false; far.traverse((o) => { if ((o as THREE.Mesh).isMesh) { o.castShadow = true; o.receiveShadow = false; } }); this.far = far; }
    this.steerWheel = this.nodes.steering_wheel ?? null;
    if (this.steerWheel) this.steerBase.copy(this.steerWheel.quaternion);
    const sa = meta.pivots.steering_wheel?.axis;
    if (sa) this.steerAxis.set(sa[0], sa[1], sa[2]).normalize();
    for (const n of ['interior', 'steering_wheel', 'winch_drum', 'door_card']) if (this.nodes[n]) this.nearOnly.push(this.nodes[n]);
    // the cab at night: a faint self-light on the dash and seats while you sit in it (eyes adjust; no lamp)
    const cabSeen = new Set<THREE.Material>();
    for (const n of ['interior', 'steering_wheel']) this.nodes[n]?.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      for (const mt of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
        const sm = mt as THREE.MeshStandardMaterial;
        if (cabSeen.has(sm) || !sm.map) continue;
        cabSeen.add(sm);
        sm.emissiveMap = sm.map; sm.emissive = new THREE.Color(0, 0, 0);
        this.cabMats.push(sm);
      }
    });
    // the hands' focus ray tests every triangle under it: keep it off the cab interior and the running gear
    const noRay = () => {};
    for (const n of ['interior', 'chassis', 'winch_drum', 'steering_wheel', 'glass_windshield', 'glass_rear', 'glass_door_r', 'lod_far', 'rack']) this.nodes[n]?.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.raycast = noRay; });
    // the driver's eye and the camera mounts ride on the body
    const a = meta.anchors;
    if (a.hood) this.aHood.set(...a.hood);
    if (a.exhaust) this.aExhaust = new THREE.Vector3(...a.exhaust);
    this.seat.position.set(...a.driverEye);
    this.sprung.add(this.seat);
    this.makeMounts();
    this.makeLights();
    this.damage = new TruckDamage(this);
    this.cargo = new TruckCargo(this);
    this.registerUse();
    this.root.traverse((o) => { o.userData.truck = this; });
    const g = (globalThis as unknown as { __game?: { truck?: unknown } }).__game;
    if (g && !g.truck) g.truck = this;
  }

  /** interactions: get in at the driver's door, the bed loads, damaged parts repair (labels decide at look time) */
  private registerUse(): void {
    const body = this.nodes.body;
    const door = this.nodes.door_l;
    const getIn = (ctx: { game: any }): string => {
      if (this.occupied || this.damage.working || this.recovering) return '';
      if (this.flipped) return '';
      const p = ctx.game?.player?.pos as THREE.Vector3 | undefined;
      if (p && this.doorWorld(_v).distanceTo(_w.copy(p).setY(_v.y)) > 2.6) return '';
      return 'Get in';
    };
    const flipLabel = () => (this.flipped && !this.occupied && !this.recovering ? 'Winch it back onto its wheels' : '');
    for (const o of [body, door].filter(Boolean)) {
      registerInteractable(o, {
        kind: 'vehicle', reach: 3.2,
        label: (ctx) => flipLabel() || (this.damage.working ? this.damage.label(o, ctx) : getIn(ctx)),
        use: (ctx) => { if (flipLabel()) { this.recover(); return; } if (!this.damage.working && getIn(ctx)) this.onEnter(); },
        altLabel: (ctx) => this.damage.label(body, ctx),
        alt: (ctx) => { this.damage.use(body, ctx); },
      });
    }
    for (const n of ['hood', 'bumper_front', 'glass_windshield', 'light_head_l', 'light_head_r', ...WHEELS]) {
      const o = this.nodes[n];
      if (!o) continue;
      registerInteractable(o, {
        kind: 'vehicle', reach: 3,
        label: (ctx) => this.damage.label(o, ctx) || flipLabel(),
        use: (ctx) => { if (!this.damage.use(o, ctx) && flipLabel()) this.recover(); },
        altLabel: (ctx) => this.damage.label(body, ctx),
        alt: (ctx) => { this.damage.use(body, ctx); },
      });
    }
    for (const n of ['logkit', 'tailgate', 'winch']) {
      const o = this.nodes[n];
      if (!o) continue;
      registerInteractable(o, {
        kind: 'vehicle', reach: 3.5,
        label: (ctx) => this.cargo.label(ctx),
        use: (ctx) => { this.cargo.use(ctx); },
        alt: (ctx) => this.cargo.alt(ctx), altLabel: (ctx) => this.cargo.altLabel(ctx),
      });
    }
  }

  private makeMounts(): void {
    const eye = new THREE.Vector3(...this.tmeta.anchors.driverEye);
    const defs: Record<Exclude<MountName, 'phone'>, [number[], number[]]> = {
      driver: [eye.toArray(), [eye.x * 0.6, eye.y - 0.25, 20]],
      passenger: [[-0.36, eye.y - 0.02, eye.z - 0.05], [0.25, eye.y - 0.2, 12]],
      hood: [[0.2, 1.38, 1.6], [eye.x, eye.y - 0.05, eye.z]],
      bumper: [[1.2, 0.45, 2.85], [0.5, 1.0, -2.5]],
      low_front: [[0.0, 0.35, 3.5], [0, 1.1, 0]],
      wheel_fl: [[2.3, 0.55, 3.3], [0.5, 0.85, -2.2]],
      wheel_rr: [[-1.45, 0.45, -2.7], [-0.8, 0.8, 2.5]],
      side_l: [[1.55, 1.55, 0.9], [eye.x, eye.y, eye.z]],
      side_r: [[-1.6, 1.6, 0.6], [eye.x, eye.y - 0.1, eye.z]],
      bed: [[0.35, 2.15, -1.0], [0.2, 1.4, 12]],
      rear: [[0.6, 2.6, -6.5], [0, 1.2, 2]],
      chase: [[0.0, 2.9, -9.0], [0, 1.3, 3]],
      front: [[1.2, 1.7, 9.0], [0, 1.0, 0]],
      top: [[3.5, 7.5, -1.0], [0, 0.8, 0.5]],
    };
    for (const [k, [p, t]] of Object.entries(defs) as [MountName, [number[], number[]]][]) {
      const o = new THREE.Object3D();
      o.name = 'mount_' + k;
      const pos = new THREE.Vector3(p[0], p[1], p[2]), tgt = new THREE.Vector3(t[0], t[1], t[2]);
      o.position.copy(pos);
      o.quaternion.setFromRotationMatrix(_m.lookAt(pos, tgt, Y));
      this.sprung.add(o);
      this.mounts[k] = o;
    }
    // the phone cradle on the dash, right of the cluster: the phone's screen faces the driver (its local +Z)
    const ph = new THREE.Object3D();
    ph.name = 'mount_phone';
    this.sprung.add(ph);
    this.mounts.phone = ph;
  }

  /** world pose of a camera mount (a camera placed there looks where the shot is framed) */
  mountPose(name: MountName, pos: THREE.Vector3, quat: THREE.Quaternion): void {
    const o = this.mounts[name] ?? this.mounts.chase;
    o.updateWorldMatrix(true, false);
    o.matrixWorld.decompose(pos, quat, _v);
  }

  private makeLights(): void {
    const a = this.tmeta.anchors;
    const hl = new THREE.Vector3(...a.headlightL), hr = new THREE.Vector3(...a.headlightR);
    const mid = hl.clone().add(hr).multiplyScalar(0.5);
    const spot = new THREE.SpotLight(0xfff0d0, 0, 80, 0.5, 0.55, 1.4);
    spot.position.copy(mid).add(new THREE.Vector3(0, 0.02, 0.15));
    spot.target.position.copy(spot.position).add(new THREE.Vector3(0, -0.9, 16));
    spot.castShadow = true; spot.userData.wantsShadow = true;
    spot.shadow.mapSize.set(1024, 1024); spot.shadow.bias = -0.0005; spot.shadow.camera.near = 0.5; spot.shadow.camera.far = 50;
    this.sprung.add(spot, spot.target);
    const aux = new THREE.SpotLight(0xfff6e4, 0, 70, 0.75, 0.6, 1.5);
    aux.castShadow = false; aux.userData.wantsShadow = false;
    this.sprung.add(aux, aux.target);
    this.headSpot = spot; this.auxSpot = aux;
    this.lights.push(spot, aux);
    for (const p of [hl, hr]) {
      if (this.lowQuality) break;
      const b = beamMesh(16, 0.07, 2.6);
      b.position.copy(p).add(new THREE.Vector3(0, 0, 0.06));
      b.rotation.x = 0.06;
      b.visible = false;
      this.sprung.add(b);
      this.beams.push(b);
    }
    // the light bar's lamps glow (emissive discs on the five pods)
    const lb = a.lightBar;
    if (lb) {
      const disc = new THREE.CircleGeometry(0.052, 20);
      const mat = new THREE.MeshStandardMaterial({ color: 0x222222, emissive: 0xfff3dc, emissiveIntensity: 0, roughness: 0.2, name: 'lens_bar' });
      mat.userData.keepGloss = true;
      (this.lens.light_bar ??= []).push(mat);
      for (let i = -2; i <= 2; i++) {
        const d = new THREE.Mesh(disc, mat);
        d.position.set(i * 0.19, lb[1] + 0.005, lb[2] + 0.07);
        this.sprung.add(d);
      }
    }
    // soft glow pools on the ground: red behind the tail lamps, warm in front of the lamps
    const poolTex = (() => {
      const c = document.createElement('canvas'); c.width = c.height = 64;
      const g = c.getContext('2d')!, grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      grd.addColorStop(0, 'rgba(255,255,255,1)'); grd.addColorStop(0.45, 'rgba(255,255,255,0.3)'); grd.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
      const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
    })();
    const pool = (col: number, w: number, l: number, z: number) => {
      const mm = new THREE.Mesh(new THREE.PlaneGeometry(w, l).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: poolTex, color: col, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
      mm.position.set(0, 0.04, z); mm.renderOrder = 2;
      this.sprung.add(mm);
      return mm;
    };
    this.pools = { tail: pool(0xff2010, 2.2, 1.6, -3.0), head: pool(0xffd8a0, 3.6, 6, 5.4) };
  }

  // ------------------------------------------------------------------------------------------------ the body
  spawn(x: number, z: number, heading: number): void {
    const P = this.phys;
    if (!P.body) {
      const B = this.tmeta.bed;
      const bedFront = B.z1 + 0.36;                       // the bed's front wall (z1 is where the logs start, behind the winch)
      const zc = (B.z0 + bedFront) / 2, hz = (bedFront - B.z0) / 2;
      const cols: { half: [number, number, number]; at: [number, number, number]; fr?: number; round?: number; tag?: string }[] = [
        { half: [0.86, 0.15, 2.25], at: [0, 0.57, 0.02], round: 0.06 },                // the floor pan and frame, end to end
        { half: [0.84, 0.21, 0.6], at: [0, 1.0, 1.7], round: 0.06 },                   // engine bay and hood
        { half: [0.8, 0.46, 0.86], at: [0, 1.25, 0.27], round: 0.08 },                 // the cab
        { half: [0.88, 0.25, 0.14], at: [0, 0.72, 2.32], round: 0.05, fr: 0.4 },      // bullbar
        { half: [0.06, 0.27, hz], at: [0.84, 0.99, zc], fr: 0.6 },                    // bed sides
        { half: [0.06, 0.27, hz], at: [-0.84, 0.99, zc], fr: 0.6 },
        { half: [0.8, 0.27, 0.05], at: [0, 0.99, -0.64], fr: 0.6 },                    // bed front wall
        { half: [0.8, 0.26, 0.04], at: [0, 1.0, B.z0 + 0.02], fr: 0.6, tag: 'tailgate' },
        { half: [0.8, 0.04, hz], at: [0, B.deckY - 0.03, zc], fr: 0.9 },               // the bed floor
        { half: [0.03, 0.27, 0.03], at: [B.stakeX + 0.03, 1.5, -0.82], fr: 0.6 },     // stakes
        { half: [0.03, 0.27, 0.03], at: [-B.stakeX - 0.03, 1.5, -0.82], fr: 0.6 },
        { half: [0.03, 0.27, 0.03], at: [B.stakeX + 0.03, 1.5, -2.18], fr: 0.6 },
        { half: [0.03, 0.27, 0.03], at: [-B.stakeX - 0.03, 1.5, -2.18], fr: 0.6 },
        { half: [0.62, 0.05, 0.08], at: [0, 1.86, -0.6], fr: 0.5 },                    // the roll bar's top
      ];
      P.build(cols, P.wheels.map((w) => w.def.pos));
      for (const c of P.cols) physics.owner.set(c.handle, this);
      P.onImpact = (speed, point, normal, landing) => this.onImpact(speed, point, normal, landing);
      P.onShift = (g) => { if (this.occupied) audio.play('truck_shift', { pos: this.root.position, vol: 0.32 }); void g; };
    }
    P.place(x, z, heading);
    P.gear = 'P'; P.handbrake = true;
    this.curPos.copy(P.pos); this.prevPos.copy(P.pos);
    const r = P.body!.rotation();
    this.curQ.set(r.x, r.y, r.z, r.w); this.prevQ.copy(this.curQ);
    this.root.position.copy(this.curPos); this.root.quaternion.copy(this.curQ);
    this.root.updateMatrixWorld(true);
    this.recovering = null; this.flipped = false; this.flipT = 0;
    this.cargo?.settleAll();
  }

  /** world position of the driver's eyes */
  eye(out = new THREE.Vector3()): THREE.Vector3 { return this.seat.getWorldPosition(out); }
  /** standing spot just outside the driver's door (world) */
  doorWorld(out = new THREE.Vector3()): THREE.Vector3 {
    const d = this.tmeta.anchors.doorL;
    return this.sprung.localToWorld(out.set(d[0], d[1], d[2]));
  }
  /** where the ground must be ready next (game.ts streams terrain colliders there): two seconds ahead at speed */
  streamAhead(): { x: number; z: number }[] {
    const b = this.phys?.body;
    if (!b || this.phys.sleeping) return NONE;
    const v = b.linvel();
    if (v.x * v.x + v.z * v.z < 25) return NONE;
    AHEAD[0].x = this.root.position.x + v.x * 2; AHEAD[0].z = this.root.position.z + v.z * 2;
    return AHEAD;
  }
  /** suspension bump strength (camera shake, creaks) */
  bump(): number { return this.phys.bump; }

  // ------------------------------------------------------------------------------------------------ scripted driving
  /** drive along a road on the autopilot (the player's inputs are ignored); resolves at the stop */
  autopilot(spec: AutopilotSpec): Promise<void> {
    this.autoResolve?.();
    this.running = true;
    this.phys.handbrake = false;
    if (this.phys.gear === 'P' || this.phys.gear === 'N') this.shift('D');
    this.phys.setAutopilot(spec);
    return new Promise((res) => { this.autoResolve = res; });
  }
  /** several legs in a row, e.g. [{ road: 'highway', from: 540, to: 738, through: true }, { road: 'cabin_road', from: 2, to: 640 }] */
  async driveRoute(legs: AutopilotSpec[]): Promise<void> {
    for (const leg of legs) {
      if (!this.autoAlive && leg !== legs[0]) return;
      this.autoAlive = true;
      await this.autopilot(leg);
    }
  }
  private autoAlive = true;
  stopAutopilot(): void {
    if (this.phys.auto && !this.phys.auto.done) this.autoAlive = false;
    this.phys.setAutopilot(null);
    const r = this.autoResolve; this.autoResolve = null; r?.();
  }

  // ------------------------------------------------------------------------------------------------ controls
  /** move the lever (the cab UI animates it); a shift into gear wakes the truck */
  shift(g: 'P' | 'R' | 'N' | 'D' | '2' | '1'): void {
    const P = this.phys;
    if (P.gear === g) return;
    // the pawl won't go in while it's rolling
    if (g === 'P' && Math.abs(P.v) > 1.2) return;
    P.gear = g;
    P.body?.wakeUp();
    this.sound.gear = g === 'R' ? 0 : 1;
    audio.play('truck_shift', { pos: this.root.position, vol: 0.25, rate: 1.2 });
    this.events.emit('gear', { gear: g });
  }

  /** turn the key: crank (a hurt or drowned engine may refuse) or switch off */
  ignition(on: boolean): boolean {
    if (!on) { if (this.running) { this.running = false; } return true; }
    if (this.running) return true;
    if (this.phys.fuel <= 0) { audio.play('veh_crank_fail', { pos: this.root.position, vol: 0.8 }); hud.say('<i>The needle\'s on E.</i>', 2); return false; }
    if (this.damage.tryStart()) { this.phys.body?.wakeUp(); return true; }
    return false;
  }

  // ------------------------------------------------------------------------------------------------ per physics step
  update(dt: number, inp: DriveInput): void {
    const P = this.phys;
    if (!P?.body) return;
    if (this.recovering) { this.recoverStep(dt); return; }
    if (P.auto) {
      if (P.auto.done) {
        const through = !!P.auto.through;
        if (!through) P.handbrake = true;
        P.setAutopilot(null);
        const r = this.autoResolve; this.autoResolve = null; r?.();
      }
    } else this.driverInput(dt, inp);
    if (this.damage.stalled(dt)) { this.sound.setOn(false, { stall: true }); this.events.emit('stall', { reason: P.inWater > 0.75 ? 'water' : 'damage' }); }
    const wasOn = P.engineOn;
    P.step(dt);
    if (wasOn && !P.engineOn) { this.sound.setOn(false, { stall: true }); this.events.emit('stall', { reason: P.fuel <= 0 ? 'fuel' : 'stall' }); }
    // the pose for this step (frame() interpolates between the last two for drawing)
    this.prevPos.copy(this.curPos); this.prevQ.copy(this.curQ);
    const t = P.body.translation(), r = P.body.rotation();
    this.curPos.set(t.x, t.y, t.z); this.curQ.set(r.x, r.y, r.z, r.w);
    this.root.position.copy(this.curPos); this.root.quaternion.copy(this.curQ);
    this.root.updateMatrixWorld();
    this.speed = P.v;
    this.steer = P.wheelAngle;
    this.hitCool = Math.max(0, this.hitCool - dt);
    // the tailgate drops while logs ride long or the winch is running
    this.tailAnim.t = this.cargo.tailgateDown ? 1 : 0;
    if (P.tailgateCol) P.tailgateCol.setEnabled(this.tailAnim.a < 0.5);
    this.flipCheck(dt);
    this.cargo.update(dt);
    this.damage.update(dt);
    this.stepFx(dt);
  }

  /** pedals and wheel, smoothed: keys ramp in; hold the brake at a stop for reverse; the lever follows */
  private driverInput(dt: number, raw: DriveInput): void {
    const P = this.phys, I = this.inp;
    const stopped = Math.abs(P.v) < 0.4;
    let thr = raw.throttle, brk = raw.brake;
    if (!this.occupied) { thr = 0; brk = Math.max(brk, 0.2); }
    else {
      // the engine is off and you press on: turn the key first (the cab hand does it)
      if (!this.running && thr > 0.3 && this.transition < 0) { I.shift += dt; if (I.shift > 0.25) { I.shift = 0; this.onWantStart?.(); } }
      if (this.running && this.transition < 0) {
        if (P.gear === 'P' || P.gear === 'N') {
          if (thr > 0.3) { I.shift += dt; if (I.shift > 0.15) { I.shift = 0; this.requestShift('D'); P.handbrake = false; } }
          else if (brk > 0.4 && stopped) { I.rev += dt; if (I.rev > 0.5) { I.rev = 0; this.requestShift('R'); P.handbrake = false; } }
        } else if (P.gear !== 'R') {
          I.rev = stopped && brk > 0.4 && thr < 0.05 ? I.rev + dt : 0;
          if (I.rev > 0.45) { this.requestShift('R'); I.rev = 0; }
        } else {
          const t = thr; thr = brk; brk = t;
          I.fwd = stopped && raw.throttle > 0.4 && raw.brake < 0.05 ? I.fwd + dt : 0;
          if (I.fwd > 0.15) { this.requestShift('D'); I.fwd = 0; }
        }
      }
      if (P.gear === 'R' && !(this.running && this.transition < 0)) { const t = thr; thr = brk; brk = t; }
      if (this.transition >= 0) { thr = 0; brk = 1; }
    }
    const step = (cur: number, to: number, up: number, down: number) => cur + clamp(to - cur, -down * dt, up * dt);
    I.thr = step(I.thr, thr, 2.0, 5);
    I.brk = step(I.brk, brk, 3.2, 7);
    const back = Math.abs(raw.steer) < Math.abs(I.steer) || Math.sign(raw.steer) !== Math.sign(I.steer);
    const sr = (back ? 3.4 : 2.1) / (1 + this.cargo.kg / 3000);
    I.steer = step(I.steer, this.occupied ? raw.steer : 0, sr, sr);
    P.input.throttle = Math.pow(I.thr, 1.3);
    P.input.brake = Math.pow(I.brk, 1.15);
    P.input.steer = clamp(I.steer * (0.6 + 0.4 * Math.abs(I.steer)), -1, 1);
    if (this.occupied) {
      if (raw.handbrake !== this.lastHandbrake) audio.play(raw.handbrake ? 'veh_handbrake_on' : 'veh_handbrake_off', { pos: this.root.position, vol: 0.55 });
      this.lastHandbrake = raw.handbrake;
      // the handbrake: Space pulls it; driving off releases it (the old habit of forgetting it is spared you)
      if (raw.handbrake) P.handbrake = true;
      else if (P.handbrake && thr > 0.2 && P.gear !== 'P' && P.gear !== 'N') P.handbrake = false;
    } else if (stopped) P.handbrake = true;
  }
  /** the cab (install.ts) animates the hand to the key / lever; without it these act at once */
  onWantStart: (() => void) | null = null;
  onWantShift: ((g: 'P' | 'R' | 'N' | 'D' | '2' | '1') => void) | null = null;
  private requestShift(g: 'P' | 'R' | 'N' | 'D' | '2' | '1'): void {
    if (this.cab?.wantGear) return;   // the hand is already on the lever
    if (this.onWantShift) this.onWantShift(g); else this.shift(g);
  }

  /** a hard contact from the sim: dents, sounds, the load, the camera */
  private onImpact(speed: number, point: THREE.Vector3, normal: THREE.Vector3, landing: boolean): void {
    if (this.hitCool > 0 && speed < 6) return;
    this.hitCool = 0.35;
    const hp = point.clone(), hn = normal.clone();
    if (landing) {
      // a hard landing: the springs bottom out, the load jumps
      if (speed > 3) { this.sound.impact(hp, speed * 0.5); this.cargo.jolt(speed * 0.6, hn); }
      if (speed > 8) this.damage.hit({ point: hp, speed: speed * 0.4, normal: hn });
    } else {
      this.damage.hit({ point: hp, speed, normal: hn });
      this.sound.impact(hp, speed);
      this.cargo.jolt(speed, hn);
    }
    this.onCollision?.({ point: hp, speed: landing ? speed * 0.4 : speed, normal: hn });
    this.events.emit('crash', { speed, point: hp, normal: hn, landing });
    this.root.userData.lastHit = performance.now();
  }

  // ------------------------------------------------------------------------------------------------ rollover
  private flipCheck(dt: number): void {
    const P = this.phys;
    const over = P.upright < 0.35;
    this.flipT = over && Math.abs(P.v) < 2 ? this.flipT + dt : 0;
    if (!this.flipped && this.flipT > 1.5) {
      this.flipped = true;
      this.events.emit('flip');
      if (this.running) { this.running = false; this.events.emit('stall', { reason: 'flip' }); }
      if (this.occupied) hud.say('<i>Over she goes. Hold <b>R</b> to winch her back onto her wheels.</i>', 4);
    }
    if (this.flipped && P.upright > 0.8) { this.flipped = false; this.events.emit('righted'); }
  }
  get isFlipped(): boolean { return this.flipped; }

  /** put it back on its wheels where it lies (a winch line round a tree, a lot of swearing): 1.6 s */
  recover(): void {
    const P = this.phys, b = P.body;
    if (!b || this.recovering) return;
    const t = b.translation(), r = b.rotation();
    const fq = new THREE.Quaternion(r.x, r.y, r.z, r.w);
    const fw = new THREE.Vector3(0, 0, 1).applyQuaternion(fq);
    let yaw = Math.atan2(fw.x, fw.z);
    if (Math.hypot(fw.x, fw.z) < 0.2) { const up = new THREE.Vector3(0, 1, 0).applyQuaternion(fq); yaw = Math.atan2(-up.x, -up.z); }
    const to = new THREE.Vector3(t.x, 0, t.z);
    // a clear spot: step off whatever it's lying against
    to.y = heightAt(to.x, to.z);
    this.recovering = { t: 0, from: new THREE.Vector3(t.x, t.y, t.z), fq, to, tq: new THREE.Quaternion().setFromAxisAngle(Y, yaw) };
    b.setBodyType(RAPIER.RigidBodyType.KinematicPositionBased, true);
    this.cargo.dump();
    audio.play('veh_handbrake_off', { pos: this.root.position, vol: 0.8, rate: 0.6 });
    audio.play('log_drag', { pos: this.root.position, vol: 0.7 });
  }
  private recoverStep(dt: number): void {
    const R = this.recovering!, P = this.phys, b = P.body!;
    R.t += dt / 1.6;
    const k = clamp(R.t, 0, 1), e = k * k * (3 - 2 * k);
    _v.lerpVectors(R.from, R.to, e);
    _v.y = THREE.MathUtils.lerp(R.from.y, R.to.y + 0.25, e) + Math.sin(k * Math.PI) * 0.9;
    _q.copy(R.fq).slerp(R.tq, e);
    b.setNextKinematicTranslation(_v);
    b.setNextKinematicRotation(_q);
    this.prevPos.copy(this.curPos); this.prevQ.copy(this.curQ);
    this.curPos.copy(_v); this.curQ.copy(_q);
    this.root.position.copy(_v); this.root.quaternion.copy(_q);
    this.root.updateMatrixWorld();
    if (R.t >= 1) {
      this.recovering = null;
      b.setBodyType(RAPIER.RigidBodyType.Dynamic, true);
      P.place(R.to.x, R.to.z, Math.atan2(2 * (_q.w * _q.y + _q.x * _q.z), 1 - 2 * (_q.y * _q.y + _q.z * _q.z)));
      this.flipped = false; this.flipT = 0;
      this.events.emit('righted');
      audio.play('log_thud', { pos: this.root.position, vol: 0.9 });
    }
  }
  get recoveringNow(): boolean { return !!this.recovering; }

  // ------------------------------------------------------------------------------------------------ getting in / out
  /** swing the driver's door open and shut (getting in or out) */
  swingDoor(hold = 0.5): void { this.doorAnim.t = 1; this.doorAnim.hold = hold; audio.play('veh_door_open', { pos: this.doorWorld(_v), vol: 0.7 }); }

  /**
   * A free standing spot to step out to: beside the driver's door first, then along that side, the other side, behind,
   * in front; tested against everything solid (including this truck) with the player's capsule. Heading-only frame,
   * so a truck on its side still lets you out sideways or over the top.
   */
  exitSpot(out = new THREE.Vector3()): THREE.Vector3 {
    const yaw = this.phys.yaw, c = Math.cos(yaw), s = Math.sin(yaw);
    const base = this.root.position;
    const cand: [number, number][] = [[1.5, 0.55], [1.55, -0.3], [1.55, 1.35], [1.9, 0.55], [-1.55, 0.55], [-1.55, -0.3], [0, -3.4], [0, 3.4], [2.6, 0.5], [-2.6, 0.5], [0, -4.6], [3.2, -2.5], [-3.2, 2.5]];
    const cap = new RAPIER.Capsule(0.62, 0.32);
    const rot = { x: 0, y: 0, z: 0, w: 1 };
    for (const [lx, lz] of cand) {
      const x = base.x + lx * c + lz * s, z = base.z - lx * s + lz * c;
      const gy = heightAt(x, z);
      if (gy < 2.2 - 0.6 && Math.abs(gy - base.y) > 3) continue;
      let blocked = false;
      physics.world.intersectionsWithShape({ x, y: gy + 0.32 + 0.62 + 0.06, z }, rot, cap, () => { blocked = true; return false; }, undefined,
        groups(0xffff, GROUP.STATIC | GROUP.DYNAMIC | GROUP.VEHICLE | GROUP.CREATURE));
      if (!blocked && Math.abs(gy - (base.y + 0.0)) < 2.5) return out.set(x, gy, z);
    }
    // nothing free round it: on the roof of the cab
    return out.set(base.x, base.y + 2.1, base.z);
  }

  /** get in: the door swings, the camera ducks into the seat, the controls are yours (game.enterVehicle calls this) */
  enterSeat(game: any): void {
    if (this.occupied) return;
    const pl = game.player;
    this.enterFrom.copy(game.camera.position);
    this.enterQ.copy(game.camera.quaternion);
    this.transition = 0; this.transDir = 1;
    game.mode = 'drive';
    pl.yaw = 0; pl.pitch = -0.1;
    this.occupied = true;
    pl.enabled = false;
    if (game.arms) game.arms.object.visible = false;
    game.hands?.equip?.(null);
    this.swingDoor(0.55);
    this.phys.body?.wakeUp();
    this.events.emit('enter');
  }

  /** get out: stop first; a free spot beside the door (or wherever there is room); the door swings */
  exitSeat(game: any): boolean {
    if (!this.occupied || this.transition >= 0) return false;
    if (Math.abs(this.phys.v) > 2.2) { hud.say('<i>Stop first.</i>', 1.2); return false; }
    const p = this.exitSpot(new THREE.Vector3());
    if (this.phys.gear !== 'P' && Math.abs(this.phys.v) < 0.6) this.shift('P');
    this.phys.handbrake = true;
    this.exitTo.copy(p);
    this.enterFrom.copy(game.camera.position);
    this.enterQ.copy(game.camera.quaternion);
    this.transition = 0; this.transDir = -1;
    this.swingDoor(0.6);
    // the player stands there now (the camera catches up over the transition)
    const face = Math.atan2(p.x - this.root.position.x, p.z - this.root.position.z);
    // face away from the truck, turned toward its nose (you step out and look down the road)
    const fx = Math.sin(face) + Math.sin(this.phys.yaw) * 0.8, fz = Math.cos(face) + Math.cos(this.phys.yaw) * 0.8;
    game.player.teleport(p.x, p.y, p.z, Math.atan2(-fx, -fz));
    game.player.pitch = -0.05;
    game.player.enabled = true;
    this.occupied = false;
    game.mode = 'walk';
    if (game.arms) game.arms.object.visible = true;
    this.events.emit('exit');
    audio.play('veh_door_close', { pos: p, vol: 0.8, delay: 0.55 });
    return true;
  }
  readonly enterFrom = new THREE.Vector3();
  readonly enterQ = new THREE.Quaternion();
  readonly exitTo = new THREE.Vector3();
  transDir = 1;

  // ------------------------------------------------------------------------------------------------ effects (per step)
  private stepFx(dt: number): void {
    const P = this.phys;
    const sp = Math.abs(P.v);
    // dust, mud, splashes, tyre marks (only near the camera: game.camera via __game)
    this.fxT += dt;
    if (this.fxT > (this.lowQuality ? 0.12 : 0.05)) {
      const ft = this.fxT; this.fxT = 0;
      for (let i = 0; i < 4; i++) {
        const w = P.wheels[i];
        if (!w.grounded) continue;
        const surf = w.surface, slide = w.slide;
        _v.copy(w.contact);
        if (surf === 'water' && sp > 1.5 && Math.random() < ft * 8) puffs.emit(_v, _w.set((Math.random() - 0.5) * 2, 1.6 + sp * 0.15, (Math.random() - 0.5) * 2), { size: 0.3, grow: 1.5, life: 0.8, color: _c.setRGB(0.75, 0.8, 0.82), alpha: 0.4, n: 2, spread: 0.3 });
        else if ((surf === 'gravel' || surf === 'dirt') && (sp > 5 || slide > 1.5) && (i >= 2 || slide > 1.5) && Math.random() < ft * (6 + slide * 3)) puffs.emit(_v, _w.set(0, 0.5, 0), { size: 0.7, grow: 3.4, life: 2.4, color: _c.setRGB(0.55, 0.49, 0.4), alpha: Math.min(0.35, 0.18 * Math.min(1, sp / 14) + slide * 0.04), rise: 0.2 });
        if ((surf === 'dirt' || surf === 'grass' || surf === 'mud' || surf === 'bush') && (sp > 3 || slide > 2) && Math.random() < ft * (3 + slide * 2)) debris.emit('sawdust', _v, P.forward(_w).clone().multiplyScalar(-1.4 - slide * 0.3).add(_n.set(0, 1.1, 0)), 2, { color: surf === 'grass' ? _c.setRGB(0.22, 0.26, 0.12) : _c.setRGB(0.25, 0.2, 0.14), size: 1.4 });
      }
      if (P.surface === 'water' && sp > 2 && (this.splashT -= ft) <= 0) { this.splashT = 0.7; audio.play('truck_splash', { pos: this.root.position, vol: 0.4 + Math.min(0.5, sp / 12) }); }
      // exhaust: a blue-grey cough on start and under load, black when the engine is hurt
      if (this.running && this.aExhaust) {
        const ex = this.sprung.localToWorld(_v.copy(this.aExhaust));
        const k = 0.3 + P.engineLoad * 1.2 + (1 - P.damage.engine) * 1.5;
        if (Math.random() < ft * 4 * k) {
          const h = P.damage.engine;
          puffs.emit(ex, _w.set(-0.3, 0.2, -1.0).applyQuaternion(this.root.quaternion), { size: 0.12, grow: 2.4, life: 1.6, color: _c.setRGB(0.4 * h + 0.12, 0.42 * h + 0.12, 0.45 * h + 0.13), alpha: 0.2 + P.engineLoad * 0.15, rise: 0.4 });
        }
      }
    }
    this.trackT += sp * dt;
    if (this.trackT > 0.45) {
      this.trackT = 0;
      for (let i = 0; i < 4; i++) {
        const w = P.wheels[i];
        if (!w.grounded || w.surface === 'asphalt' || w.hitBody) continue;
        marks.stamp(1, w.contact.x, w.contact.z, 0.2, 0.34, P.yaw, (w.surface === 'grass' || w.surface === 'bush' ? 0.08 : 0.06) + Math.min(0.06, w.slide * 0.01));
      }
    }
    // the truck gets dirtier off-road, the rain rinses it a little
    if (P.surface !== 'gravel' && sp > 3) TRUCK_U.uMud.value = Math.min(1.0, TRUCK_U.uMud.value + dt * 0.0015 * sp);
  }

  // ------------------------------------------------------------------------------------------------ per frame
  /** drawing: the interpolated pose, wheels, the steering wheel, doors, lights, LOD, sound (install.ts calls it) */
  frame(dt: number, cam?: THREE.Camera): void {
    const P = this.phys;
    if (!P?.body) return;
    const alpha = this.recovering ? 1 : clamp((physics as unknown as { acc: number }).acc / physics.step, 0, 1);
    this.root.position.lerpVectors(this.prevPos, this.curPos, alpha);
    this.root.quaternion.slerpQuaternions(this.prevQ, this.curQ, alpha);
    // wheels: travel along the body's up, the steer, the spin; a flat sits low and squashed
    for (let i = 0; i < this.wheelNodes.length; i++) {
      const w = this.wheelNodes[i];
      const flat = P.damage.flat === i ? -0.06 : 0;
      w.o.position.set(w.base.x, w.base.y + P.wheelDrop[i] + flat, w.base.z);
      _q.setFromAxisAngle(X, P.wheelSpin[i]);
      if (w.front) w.o.quaternion.setFromAxisAngle(Y, P.wheelAngle).multiply(_q);
      else w.o.quaternion.copy(_q);
      w.o.scale.set(1, flat ? 0.92 : 1, 1);
    }
    if (this.steerWheel) this.steerWheel.quaternion.copy(this.steerBase).premultiply(_q.setFromAxisAngle(this.steerAxis, this.steeringWheelAngle()));
    // the driver's door
    const D = this.doorAnim;
    if (D.t > 0) { D.hold -= dt; if (D.hold <= 0 && D.a > 0.9) { D.t = 0; audio.play('veh_door_close', { pos: this.doorWorld(_v), vol: 0.7 }); } }
    D.a = damp(D.a, D.t, D.t > 0 ? 7 : 9, dt);
    const dl = this.nodes.door_l;
    if (dl) dl.quaternion.setFromAxisAngle(Y, -1.05 * D.a);
    const T = this.tailAnim;
    T.a = damp(T.a, T.t, 3, dt);
    const tg = this.nodes.tailgate;
    if (tg) tg.quaternion.setFromAxisAngle(X, -1.55 * T.a);
    this.root.updateMatrixWorld();
    TRUCK_U.uTruckInv.value.copy(this.root.matrixWorld).invert();
    if (cam && cam.position.distanceToSquared(this.root.position) < 90 * 90) {
      if (!this.sceneRef) { let o: THREE.Object3D = this.root; while (o.parent) o = o.parent; this.sceneRef = (o as THREE.Scene).isScene ? (o as THREE.Scene) : null; }
      this.env.update(dt, G.uSkyProbe.value, this.sceneRef);
    }
    this.lightsFrame(dt);
    this.sound.update(dt);
    // sound state
    const snd = this.sound;
    this.sprung.localToWorld(snd.pos.copy(this.aHood));
    snd.bodyPos.copy(this.root.position).y += 0.6;
    snd.rpm = P.rpm; snd.load = P.engineLoad; snd.gear = P.gear === 'R' ? 0 : P.autoGear; snd.speed = Math.abs(P.v);
    snd.surface = P.surface === 'grass' || P.surface === 'bush' || P.surface === 'mud' ? 'bush' : P.surface;
    snd.scraping = P.surface === 'bush' ? clamp(Math.abs(P.v) / 7, 0, 1) * 0.6 : 0;
    snd.inside = this.occupied;
    snd.steam = this.damage.steamLevel();
    snd.winch = this.cargo.winching;
    if (cam && this.model) {
      const d = cam.position.distanceTo(this.root.position);
      const near = d < 22 || this.occupied;
      for (const n of this.nearOnly) n.visible = near;
      const far = d > FAR_LOD && !this.occupied;
      if (far !== this.farLod && this.far && this.bodyNode) {
        this.farLod = far;
        this.bodyNode.visible = !far;
        this.far.visible = far;
        for (const w of this.wheelNodes) w.o.visible = !far;
      }
    }
    const fill = this.occupied ? 0.16 : 0;
    if (Math.abs(fill - this.cabFill) > 0.002) {
      this.cabFill += (fill - this.cabFill) * Math.min(1, dt * 3);
      for (const m of this.cabMats) m.emissive.setScalar(this.cabFill);
    }
  }

  /** steering wheel rotation (rad) for the road wheels' angle: about 300 degrees each way */
  steeringWheelAngle(): number { return this.phys.wheelAngle * 9; }

  private lightsFrame(dt: number): void {
    const P = this.phys;
    const dmg = this.damage.headlights();
    const elec = this.running ? 1 : 0.55;
    const target = this.headlights ? elec * dmg : 0;
    this.headLevel = damp(this.headLevel, target, 14, dt);
    const hb = this.highBeam ? 1.6 : 1;
    this.headSpot.intensity = this.headLevel * 110 * hb;
    this.headSpot.distance = this.highBeam ? 120 : 80;
    this.headSpot.target.position.set(this.headSpot.position.x, this.headSpot.position.y - (this.highBeam ? 0.3 : 0.9), this.headSpot.position.z + 16);
    for (const b of this.beams) { b.visible = !this.lowQuality && this.headLevel > 0.02; (b.material as THREE.ShaderMaterial).uniforms.uI.value = this.headLevel * hb; }
    const lensI = this.lensI;
    lensI('light_head_l', this.headLevel * 1.4 * hb * this.damage.lampLevel('l'));
    lensI('light_head_r', this.headLevel * 1.4 * hb * this.damage.lampLevel('r'));
    const braking = P.input.brake > 0.05 && this.running;
    const tail = (this.headlights ? 0.8 : 0) + (braking ? 2.6 : 0);
    lensI('light_tail_l', tail); lensI('light_tail_r', tail);
    lensI('light_reverse', P.gear === 'R' && this.running ? 2 : 0);
    const blinkOn = Math.floor(performance.now() / 380) % 2 === 0;
    const hz = this.damage.hazards;
    const L = (hz || this.indicator < 0) && blinkOn ? 3 : 0, R = (hz || this.indicator > 0) && blinkOn ? 3 : 0;
    lensI('light_ind_fl', L); lensI('light_ind_rl', L); lensI('light_ind_fr', R); lensI('light_ind_rr', R);
    lensI('light_bar', this.lightBar && this.running ? 2.4 : 0);
    if (this.pools) {
      (this.pools.tail.material as THREE.MeshBasicMaterial).opacity = clamp(tail * 0.03, 0, 0.12);
      (this.pools.head.material as THREE.MeshBasicMaterial).opacity = this.headLevel * 0.045;
    }
    const aux = this.auxSpot;
    const lb = this.tmeta.anchors.lightBar;
    if (this.lightBar && this.running && lb) {
      // the bar sits behind the cab; its light is cast from over the windscreen so the cab (which would shadow it)
      // stays dark inside: no lamp in the driver's lap
      aux.intensity = 120; aux.angle = 0.62; aux.distance = 90;
      aux.position.set(0, lb[1] - 0.1, 1.05); aux.target.position.set(0, 0.2, 25);
    } else if (this.workLights && lb) {
      aux.intensity = 70; aux.angle = 0.95; aux.distance = 14;
      aux.position.set(0, lb[1] + 0.05, lb[2] - 0.1); aux.target.position.set(0, 0.6, -3.4);
    } else aux.intensity = 0;
  }

  private lensI = (k: string, v: number): void => { const l = this.lens[k]; if (l) for (const m of l) m.emissiveIntensity = v; };
}
void _e;
