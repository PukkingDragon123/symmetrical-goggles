// Precipitation and air life around the camera, all GPU-animated instanced quads (no per-frame CPU work beyond a
// few uniforms):
//   rain     - long thin streaks falling fast, slanted by the wind, wrapping in a box around the camera
//   snow     - slow tumbling flakes with drift
//   motes    - dust specks that only show where the sun reaches them (they sample the sun's shadow map), so they
//              sparkle inside the god rays under the canopy; gnats and moths circling by dusk
//   pollen   - fine yellow grains drifting on warm afternoons
//   fluff    - cottonwood / fireweed seed fluff sailing on the breeze, catching the low sun
//   leaves   - yellow birch leaves torn loose by gusts
//   needles  - spruce and pine needles spinning down in the wind
//   fireflies- blinking green-gold lights low over the ground at dusk on calm dry nights (they bloom)
//   splash   - r13-night: rain crowns on the ground around the camera (each one hops to a new spot every cycle)
//   drip     - r13-night: drops running off the eaves of the roofs the night module registers (RAIN.eaves)
// Wind drift is integrated on the CPU (a wind offset uniform), so gusts never make the fields jump.
// Wet ground is driven from the game (G.uWet), not here.
// r13-night: at night nothing out here is lit by the sky: rain, splashes, drips and dust take their light from the
// flashlight cone, a few nearby lamps and the lightning (RAIN uniforms, written by src/world/power/night.ts), so the
// rain shows only where a light catches it. Roofs (RAIN.roofs) keep rain, splashes and drips off porches and floors.
import * as THREE from 'three';
import { G } from './globals';
import { currentQuality } from '../game/quality';

type Kind = 'rain' | 'snow' | 'mote' | 'leaf' | 'needle' | 'pollen' | 'fluff' | 'firefly' | 'splash' | 'drip';
const BOX = new THREE.Vector3(36, 22, 36);
const BOX_NEAR = new THREE.Vector3(24, 10, 24);
const BOX_SPLASH = new THREE.Vector3(22, 6, 22);
/** r13-night: ground heights around the camera for splashes and drips (GRID x GRID cells of CELL metres) */
const GRID = 16, CELL = 2;
const MAX_LAMPS = 6, MAX_ROOFS = 3, MAX_EAVES = 6;

/** r13-night: the lights rain catches at night, roofs that keep it off, eaves it drips from (written by the night
 *  module every frame; all optional: zero intensity / empty lists cost nothing) */
export const RAIN = {
  uTorchPos: { value: new THREE.Vector3() }, uTorchDir: { value: new THREE.Vector3(0, 0, -1) },
  /** cos of the cone's half angle; uTorchCol = colour x intensity (0 = off) */
  uTorchCos: { value: 0.93 }, uTorchCol: { value: new THREE.Color(0, 0, 0) },
  /** xyz + radius (0 = unused); colour x intensity */
  uLampPos: { value: Array.from({ length: MAX_LAMPS }, () => new THREE.Vector4(0, -999, 0, 0)) },
  uLampCol: { value: Array.from({ length: MAX_LAMPS }, () => new THREE.Color(0, 0, 0)) },
  /** lightning: 0..1 and its colour */
  uFlash: { value: 0 }, uFlashCol: { value: new THREE.Color(0.75, 0.82, 1.0) },
  /** roofs: A = (centre x, centre z, cos rot, sin rot), B = (half x, half z, ridge y, slope across x); B.x = 0 unused.
   *  Under the roof: inside the footprint and below ridge - slope * |local x| (a gable; slope 0 = flat) */
  uRoofA: { value: Array.from({ length: MAX_ROOFS }, () => new THREE.Vector4(0, 0, 1, 0)) },
  uRoofB: { value: Array.from({ length: MAX_ROOFS }, () => new THREE.Vector4(0, 0, 0, 0)) },
  /** eave lines the drips run off: A = start (xyz), B = end (xyz); w of A = 1 when used */
  uEaveA: { value: Array.from({ length: MAX_EAVES }, () => new THREE.Vector4(0, 0, 0, 0)) },
  uEaveB: { value: Array.from({ length: MAX_EAVES }, () => new THREE.Vector4(0, 0, 0, 0)) },
  uGround: { value: null as THREE.DataTexture | null },
  /** x0, z0 (min corner), cell size, cells */
  uGroundBox: { value: new THREE.Vector4(0, 0, CELL, GRID) },
  /** how much of the night light the fields show (0 by day: they keep their ambient look) */
  uNightLit: { value: 0 },
};

/** the shared GLSL for the night light (torch cone, lamps, lightning), roofs and ground heights */
const NIGHT_GLSL = /* glsl */`
  precision highp sampler2D;
  uniform vec3 uTorchPos; uniform vec3 uTorchDir; uniform float uTorchCos; uniform vec3 uTorchCol;
  uniform vec4 uLampPos[${MAX_LAMPS}]; uniform vec3 uLampCol[${MAX_LAMPS}];
  uniform float uFlash; uniform vec3 uFlashCol; uniform float uNightLit;
  uniform vec4 uRoofA[${MAX_ROOFS}]; uniform vec4 uRoofB[${MAX_ROOFS}];
  uniform vec4 uEaveA[${MAX_EAVES}]; uniform vec4 uEaveB[${MAX_EAVES}];
  uniform sampler2D uGround; uniform vec4 uGroundBox;
  vec3 nightLight(vec3 wp) {
    vec3 d = wp - uTorchPos; float dl = max(length(d), 0.05);
    float cs = dot(d / dl, uTorchDir);
    vec3 c = uTorchCol * smoothstep(uTorchCos, mix(uTorchCos, 1.0, 0.85), cs) / (1.0 + dl * dl * 0.05); // r13-night: soft rim, like the light
    for (int i = 0; i < ${MAX_LAMPS}; i++) {
      vec4 L = uLampPos[i];
      if (L.w <= 0.0) continue;
      float r = length(wp - L.xyz) / L.w;
      float k = max(0.0, 1.0 - r);
      c += uLampCol[i] * k * k;
    }
    return c + uFlashCol * uFlash;
  }
  float underRoof(vec3 wp) {
    for (int i = 0; i < ${MAX_ROOFS}; i++) {
      vec4 A = uRoofA[i], B = uRoofB[i];
      if (B.x <= 0.0) continue;
      vec2 q = wp.xz - A.xy;
      vec2 l = vec2(A.z * q.x - A.w * q.y, A.w * q.x + A.z * q.y);
      if (abs(l.x) < B.x && abs(l.y) < B.y && wp.y < B.z - B.w * abs(l.x)) return 1.0;
    }
    return 0.0;
  }
  float groundAt(vec2 xz, float fallback) {
    vec2 g = (xz - uGroundBox.xy) / uGroundBox.z - 0.5;
    float n = uGroundBox.w;
    if (g.x < 0.0 || g.y < 0.0 || g.x > n - 1.001 || g.y > n - 1.001) return fallback;
    ivec2 i = ivec2(floor(g)); vec2 f = fract(g);
    float a = texelFetch(uGround, i, 0).r, b = texelFetch(uGround, i + ivec2(1, 0), 0).r;
    float c = texelFetch(uGround, i + ivec2(0, 1), 0).r, e = texelFetch(uGround, i + ivec2(1, 1), 0).r;
    return mix(mix(a, b, f.x), mix(c, e, f.x), f.y);
  }
`;

function field(n: number, kind: Kind): THREE.Mesh {
  const base = new THREE.PlaneGeometry(1, 1);
  const g = new THREE.InstancedBufferGeometry();
  g.index = base.index;
  g.setAttribute('position', base.getAttribute('position'));
  g.setAttribute('uv', base.getAttribute('uv'));
  const seed = new Float32Array(n * 4);
  // sorted by w (the amount threshold): the first amount x n instances are exactly the live ones, so the draw
  // stops there (see WeatherFx.update) instead of running the vertex shader on thousands of hidden drops
  const ws = Array.from({ length: n }, () => Math.random()).sort((a, b) => a - b);
  for (let i = 0; i < n; i++) { seed[i * 4] = Math.random(); seed[i * 4 + 1] = Math.random(); seed[i * 4 + 2] = Math.random(); seed[i * 4 + 3] = ws[i]; }
  g.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seed, 4));
  g.instanceCount = n;
  g.userData.n = n;
  g.userData.ws = ws;
  const near = kind === 'firefly' || kind === 'mote' || kind === 'pollen';
  const uniforms = {
    ...RAIN, // r13-night
    uTime: G.uTime, uWindDir: G.uWindDir, uWind: G.uWindStrength, uCam: { value: new THREE.Vector3() }, uBox: { value: kind === 'splash' ? BOX_SPLASH : near ? BOX_NEAR : BOX },
    uAmount: { value: 0 }, uColor: { value: new THREE.Color(1, 1, 1) }, uLight: { value: new THREE.Color(1, 1, 1) },
    uWindOff: { value: new THREE.Vector2() },
    tShadow: G.uShadowMap, uShadowMatrix: G.uShadowMatrix, uShadowOn: G.uShadowOn, uSunDir: G.uSunDir, uSunCol: G.uSunCol,
  };
  const vs = /* glsl */`
    precision highp sampler2DShadow;
    attribute vec4 aSeed; uniform float uTime; uniform vec2 uWindDir; uniform float uWind; uniform vec3 uCam; uniform vec3 uBox; uniform float uAmount;
    uniform vec2 uWindOff; uniform sampler2DShadow tShadow; uniform mat4 uShadowMatrix; uniform float uShadowOn; uniform vec3 uSunDir; uniform vec3 uSunCol;
    varying vec2 vUv; varying float vA; varying float vSeed; varying vec3 vLit;
    ${NIGHT_GLSL}
    float wh(float n) { return fract(sin(n * 91.345) * 47453.21); }
    float sunLit(vec3 p) {
      if (uShadowOn < 0.5) return 1.0;
      vec4 sc = uShadowMatrix * vec4(p, 1.0);
      sc.xyz /= sc.w;
      if (sc.x < 0.001 || sc.y < 0.001 || sc.x > 0.999 || sc.y > 0.999 || sc.z > 1.0) return 1.0;
      return texture(tShadow, vec3(sc.xy, sc.z - 0.002));
    }
    void main() {
      vUv = uv; vSeed = aSeed.w; vLit = vec3(1.0);
      float on = step(aSeed.w, uAmount);
      ${kind === 'splash' ? `{
      // r13-night: a crown of water: each instance lives a short cycle, then hops to a new random spot
      float per = 0.35 + aSeed.y * 0.45;
      float cyc = uTime / per + aSeed.z * 13.0;
      float k = floor(cyc), ph = fract(cyc);
      vec2 j = vec2(wh(k + aSeed.x * 311.0), wh(k * 1.7 + aSeed.y * 173.0));
      vec2 rxz = mod(j * uBox.xz - uCam.xz + uBox.xz * 0.5, uBox.xz) - uBox.xz * 0.5;
      vec3 wp = vec3(uCam.x + rxz.x, 0.0, uCam.z + rxz.y);
      wp.y = groundAt(wp.xz, -999.0) + 0.012;
      float life = smoothstep(0.0, 0.03, ph) * (1.0 - smoothstep(0.1, 0.2, ph));
      vec3 r = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
      float s = (0.05 + 0.05 * ph * 5.0) * (0.7 + 0.6 * aSeed.x);
      wp += r * position.x * s + vec3(0.0, (position.y + 0.5) * s * 0.7, 0.0);
      float d = length(rxz);
      vA = on * life * smoothstep(11.0, 4.0, d) * (1.0 - underRoof(wp + vec3(0.0, 0.1, 0.0))) * step(-900.0, wp.y);
      vSeed = ph;
      vLit = mix(vec3(1.0), nightLight(wp) * 2.5, uNightLit);
      gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
      return; }` : kind === 'drip' ? `{
      // r13-night: drops gather on an eave, let go and fall to the ground
      int si = int(floor(aSeed.x * ${MAX_EAVES}.0));
      vec4 A = uEaveA[0], B = uEaveB[0];
      for (int i = 0; i < ${MAX_EAVES}; i++) if (i == si) { A = uEaveA[i]; B = uEaveB[i]; }
      vec3 top = mix(A.xyz, B.xyz, aSeed.y);
      float per = 0.9 + aSeed.z * 1.6;
      float ph = fract(uTime / per + aSeed.w * 17.0) * per;
      float gy = groundAt(top.xz, top.y - 2.6);
      float fall = sqrt(2.0 * max(0.3, top.y - gy) / 9.8);
      float t = max(0.0, ph - (per - fall));
      vec3 wp = top - vec3(0.0, 4.9 * t * t, 0.0);
      vec3 fallDir = vec3(0.0, -1.0, 0.0);
      vec3 toCam = normalize(uCam - wp);
      vec3 side = normalize(cross(fallDir, toCam));
      float len = 0.03 + min(0.22, 9.8 * t * 0.05);
      wp += side * (position.x * 0.016) + fallDir * (position.y * len);
      float d = length(wp - uCam);
      vA = on * A.w * smoothstep(30.0, 10.0, d) * step(0.001, t);
      vLit = mix(vec3(1.0), nightLight(wp) * 1.6, uNightLit);
      gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
      return; }` : ''}
      vec3 p = (aSeed.xyz - 0.5) * uBox;
      ${kind === 'rain' ? `
        p.y -= uTime * (9.0 + aSeed.w * 3.0);
        p.xz += uWindOff * 4.0;` : kind === 'snow' ? `
        p.y -= uTime * (0.8 + aSeed.w * 0.6);
        p.xz += uWindOff * 1.5 + vec2(sin(uTime * 0.7 + aSeed.x * 40.0), cos(uTime * 0.5 + aSeed.z * 40.0)) * 0.6;` : kind === 'mote' || kind === 'pollen' ? `
        p += vec3(sin(uTime * 0.31 + aSeed.x * 50.0), sin(uTime * 0.23 + aSeed.y * 40.0) * 0.5, cos(uTime * 0.27 + aSeed.z * 30.0)) * 1.6;
        p.xz += uWindOff * ${kind === 'pollen' ? '0.9' : '0.5'};` : kind === 'fluff' ? `
        p.y += sin(uTime * 0.4 + aSeed.x * 20.0) * 0.8 + uTime * 0.06;
        p += vec3(sin(uTime * 0.21 + aSeed.y * 30.0), 0.0, cos(uTime * 0.17 + aSeed.z * 30.0)) * 1.2;
        p.xz += uWindOff * 1.8;` : kind === 'firefly' ? `
        p += vec3(sin(uTime * 0.37 + aSeed.x * 50.0), sin(uTime * 0.53 + aSeed.y * 40.0) * 0.35, cos(uTime * 0.29 + aSeed.z * 30.0)) * 1.3;` : `
        p.y -= uTime * (${kind === 'needle' ? '1.6' : '0.9'} + aSeed.w * 0.5);
        p.xz += uWindOff * 3.0 + uTime * 0.4 * uWindDir + vec2(sin(uTime * 1.7 + aSeed.x * 30.0), cos(uTime * 1.3 + aSeed.y * 30.0)) * 0.8;`}
      // wrap into the box around the camera
      vec3 rel = mod(p - uCam + uBox * 0.5, uBox) - uBox * 0.5;
      ${kind === 'firefly' ? 'rel.y = mod(p.y, 2.2) - 1.3 + 0.2 * sin(uTime * 0.8 + aSeed.x * 9.0);' : ''}
      vec3 wp = uCam + rel;
      ${kind === 'rain' ? `
        vec3 fallDir = normalize(vec3(uWindDir.x * uWind * 4.0, -10.0, uWindDir.y * uWind * 4.0));
        vec3 toCam = normalize(uCam - wp);
        vec3 side = normalize(cross(fallDir, toCam));
        wp += side * (position.x * 0.012) + fallDir * (position.y * 0.55);` : kind === 'leaf' || kind === 'needle' ? `
        float a = uTime * (2.0 + aSeed.y * 3.0) * ${kind === 'needle' ? '2.2' : '1.0'} + aSeed.x * 20.0;
        vec3 ax = vec3(cos(a), sin(a * 0.7) * 0.6, sin(a));
        vec3 ay = normalize(cross(ax, vec3(0.3, 1.0, 0.2)));
        wp += ${kind === 'needle' ? '(ax * position.x * 0.035 + ay * position.y * 0.004)' : '(ax * position.x + ay * position.y) * 0.05'};` : `
        vec3 r = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
        vec3 u = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
        float s = ${kind === 'snow' ? '0.03' : kind === 'fluff' ? '0.045' : kind === 'firefly' ? '0.03' : kind === 'pollen' ? '0.008' : '0.011'} * (0.6 + aSeed.y);
        wp += (r * position.x + u * position.y) * s;`}
      float d = length(rel);
      vA = on * smoothstep(${near ? '11.0, 3.0' : '18.0, 6.0'}, d) * smoothstep(0.4, 1.4, d);
      ${kind === 'rain' ? `
        // r13-night: no rain under the roofs; at night a streak is only seen where a light catches it
        vA *= 1.0 - underRoof(wp);
        vA *= mix(1.0, smoothstep(0.9, 2.6, d), uNightLit); // a streak an arm's length off, lit by the torch, is a glaring rod
        vLit = mix(vec3(1.0), nightLight(wp) * 2.0, uNightLit);` : ''}
      ${kind === 'mote' || kind === 'fluff' || kind === 'pollen' ? `
        // in the sun: bright, and brightest looking toward it (forward scatter); in shade: barely there
        float lit = vA > 0.01 ? sunLit(wp) : 0.0;
        float fw = pow(max(dot(normalize(wp - uCam), uSunDir), 0.0), 4.0);
        vLit = uSunCol * lit * (0.35 + 2.2 * fw) + vec3(${kind === 'fluff' ? '0.3' : '0.06'});
        vLit += nightLight(wp) * ${kind === 'mote' ? '3.0' : '1.0'} * uNightLit; // r13-night: dust in the flashlight beam` : kind === 'firefly' ? `
        float blink = smoothstep(0.55, 0.95, sin(uTime * (1.3 + aSeed.y * 1.4) + aSeed.z * 60.0)) * step(0.35, fract(aSeed.x * 7.0 + floor(uTime * 0.11 + aSeed.y * 5.0) * 0.37));
        vLit = vec3(blink);` : ''}
      gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
    }`;
  const shape = kind === 'rain' ? 'float a = 0.35 * vA * (1.0 - abs(vUv.x - 0.5) * 2.0);'
    : kind === 'drip' ? 'float a = 0.75 * vA * step(abs(vUv.x - 0.5), 0.34);'
    : kind === 'splash' ? 'vec2 q = floor((vUv - 0.5) * 8.0) + 0.5; float rim = step(q.y, -2.0) * step(-3.0, q.y) * step(abs(q.x), 2.6); float prong = step(abs(abs(q.x) - 2.5), 0.1) * step(q.y, -0.5) * step(-3.0, q.y); float drop = step(length(q - vec2(-1.5, -0.5 + vSeed * 12.0)), 0.6) + step(length(q - vec2(1.5, -1.5 + vSeed * 10.0)), 0.6); float a = clamp(rim + prong + drop, 0.0, 1.0) * vA * 0.7;'
    : kind === 'leaf' ? 'vec2 q = vUv - 0.5; float a = step(dot(q * vec2(1.0, 1.6), q * vec2(1.0, 1.6)), 0.2) * vA; if (a < 0.5) discard;'
    : kind === 'needle' ? 'float a = vA; if (a < 0.5) discard;'
    : kind === 'fluff' ? 'vec2 q = vUv - 0.5; float r = length(q); float a = (step(r, 0.12) + step(r, 0.42) * step(0.75, fract(atan(q.y, q.x) * 1.9 + vSeed * 7.0)) * 0.55) * vA * 0.85;'
    : kind === 'firefly' ? 'vec2 q = vUv - 0.5; float r = dot(q, q); float a = (step(r, 0.04) + step(r, 0.2) * 0.25) * vA;'
    : 'vec2 q = vUv - 0.5; float a = step(dot(q, q), 0.2) * vA;';
  const colour = kind === 'leaf' ? 'uColor * uLight * (0.7 + 0.4 * vSeed)'
    : kind === 'needle' ? 'uColor * uLight * (0.6 + 0.6 * vSeed)'
    : kind === 'mote' || kind === 'pollen' || kind === 'fluff' ? 'uColor * mix(uLight, vLit, 0.85)'
    : kind === 'firefly' ? 'uColor * vLit * 6.0'
    : kind === 'rain' || kind === 'splash' || kind === 'drip' ? 'uColor * mix(uLight, vLit, uNightLit)' // r13-night
    : 'uColor * uLight';
  const fs = /* glsl */`
    uniform vec3 uColor; uniform vec3 uLight; uniform float uNightLit; varying vec2 vUv; varying float vA; varying float vSeed; varying vec3 vLit;
    void main() {
      if (vA < 0.01) discard;
      ${shape}
      vec3 c = ${colour};
      ${kind === 'mote' || kind === 'pollen' ? 'a *= clamp(0.2 + dot(vLit, vec3(0.3, 0.5, 0.2)), 0.0, 1.0);' : ''}
      gl_FragColor = vec4(c, ${kind === 'leaf' || kind === 'needle' ? '1.0' : 'a'});
    }`;
  const solid = kind === 'leaf' || kind === 'needle';
  const mat = new THREE.ShaderMaterial({
    uniforms, vertexShader: vs, fragmentShader: fs, transparent: !solid, depthWrite: solid, side: THREE.DoubleSide,
    blending: kind === 'firefly' ? THREE.AdditiveBlending : THREE.NormalBlending,
  });
  const m = new THREE.Mesh(g, mat);
  m.frustumCulled = false;
  m.renderOrder = 4;
  return m;
}

export class WeatherFx {
  readonly group = new THREE.Group();
  private rain = field(9000, 'rain');
  private snow = field(5000, 'snow');
  private motes = field(700, 'mote');
  private pollen = field(400, 'pollen');
  private fluff = field(160, 'fluff');
  private leaves = field(260, 'leaf');
  private needles = field(420, 'needle');
  private fireflies = field(140, 'firefly');
  private splashes = field(1600, 'splash'); // r13-night
  private drips = field(220, 'drip'); // r13-night
  private all: THREE.Mesh[];
  /** r13-night: when set, the rain amount drawn whatever the game passes (the night module keeps rain falling outside
   *  the windows while you are indoors: the roofs keep it out of the room) */
  rainOverride: number | null = null;
  /** r13-night: drips off the eaves 0..1 (the night module sets it from the rain and how long it has rained) */
  dripAmount = 0;
  /** r13-night: CPU time of the last update (ms), for the budget report */
  cpuMs = 0;
  private groundData = new Float32Array(GRID * GRID);
  private groundTex = new THREE.DataTexture(this.groundData, GRID, GRID, THREE.RedFormat, THREE.FloatType);
  private groundAt = new THREE.Vector2(1e9, 1e9);
  /** r13-night: ground height function (the night module passes the terrain's heightAt) */
  heightAt: ((x: number, z: number) => number) | null = null;
  private windOff = new THREE.Vector2();
  private lastT = -1;

  constructor() {
    this.all = [this.rain, this.snow, this.motes, this.pollen, this.fluff, this.leaves, this.needles, this.fireflies, this.splashes, this.drips];
    this.group.add(...this.all);
    this.groundTex.minFilter = this.groundTex.magFilter = THREE.NearestFilter;
    this.groundTex.needsUpdate = true;
    RAIN.uGround.value = this.groundTex;
    const col = (m: THREE.Mesh, r: number, g: number, b: number) => (m.material as THREE.ShaderMaterial).uniforms.uColor.value.setRGB(r, g, b);
    col(this.rain, 0.75, 0.8, 0.9);
    col(this.splashes, 0.8, 0.85, 0.92);
    col(this.drips, 0.85, 0.9, 1.0);
    col(this.leaves, 0.78, 0.66, 0.2);
    col(this.needles, 0.42, 0.36, 0.2);
    col(this.pollen, 1.0, 0.86, 0.45);
    col(this.fluff, 1.0, 0.98, 0.94);
    col(this.fireflies, 0.75, 1.0, 0.35);
  }

  /** amounts 0..1. light = ambient light colour/intensity at the camera (so particles dim at night) */
  update(cam: THREE.Vector3, rain: number, snow: number, motes: number, leaves: number, light: THREE.Color, dusk: number): void {
    const t0 = performance.now();
    if (this.rainOverride !== null) rain = this.rainOverride;
    const t = G.uTime.value;
    const dt = this.lastT < 0 ? 0 : Math.max(0, Math.min(0.1, t - this.lastT));
    this.lastT = t;
    this.windOff.addScaledVector(G.uWindDir.value, G.uWindStrength.value * dt);
    // keep the offset small (the fields wrap anyway)
    if (Math.abs(this.windOff.x) > 1e4 || Math.abs(this.windOff.y) > 1e4) this.windOff.set(0, 0);
    const outdoors = leaves > 0.01 ? 1 : 0;
    const day = 1 - G.uDarkness.value;
    const calm = Math.max(0, 1 - G.uWindStrength.value * 1.4);
    const qs = currentQuality().name === 'low' ? 0.5 : 1;
    const set = (m: THREE.Mesh, a: number) => {
      const u = (m.material as THREE.ShaderMaterial).uniforms;
      u.uCam.value.copy(cam); u.uAmount.value = a; u.uLight.value.copy(light); u.uWindOff.value.copy(this.windOff);
      m.visible = a > 0.001;
      // draw only the live instances (seeds are sorted by their threshold); the low preset draws half of them
      const g = m.geometry as THREE.InstancedBufferGeometry, ws = g.userData.ws as number[], n = g.userData.n as number;
      let k = 0, hi = n;
      while (k < hi) { const mid = (k + hi) >> 1; if (ws[mid] <= a) k = mid + 1; else hi = mid; }
      g.instanceCount = Math.max(1, Math.ceil(k * qs));
    };
    set(this.rain, rain); set(this.snow, snow);
    // r13-night: splashes follow the rain (once the ground is wet), drips follow the night module
    set(this.splashes, Math.min(1, rain * 1.2) * Math.min(1, G.uWet.value * 3));
    set(this.drips, Math.min(1, this.dripAmount));
    if ((rain > 0.01 || this.dripAmount > 0.01) && this.heightAt) this.refreshGround(cam);
    set(this.motes, motes * (0.5 + 0.5 * day));
    set(this.pollen, outdoors * motes * day * (1 - rain) * 0.7);
    set(this.fluff, outdoors * day * (1 - rain) * (0.25 + 0.5 * G.uWindStrength.value) * 0.8);
    set(this.leaves, leaves);
    set(this.needles, Math.min(1, leaves * 1.3));
    set(this.fireflies, outdoors * dusk * (1 - rain) * calm * (1 - G.uSnow.value));
    // dusk turns the motes into dark gnats
    (this.motes.material as THREE.ShaderMaterial).uniforms.uColor.value.setRGB(1 - dusk * 0.85, 0.95 - dusk * 0.82, 0.8 - dusk * 0.72);
    this.cpuMs = performance.now() - t0;
  }

  /** r13-night: the ground heights under the splash box, re-sampled when the camera has moved a few metres */
  private refreshGround(cam: THREE.Vector3): void {
    if (Math.abs(cam.x - this.groundAt.x) < 3 && Math.abs(cam.z - this.groundAt.y) < 3) return;
    const x0 = Math.floor(cam.x / CELL) * CELL - (GRID / 2) * CELL, z0 = Math.floor(cam.z / CELL) * CELL - (GRID / 2) * CELL;
    this.groundAt.set(cam.x, cam.z);
    const h = this.heightAt!;
    for (let j = 0; j < GRID; j++) for (let i = 0; i < GRID; i++) this.groundData[j * GRID + i] = h(x0 + (i + 0.5) * CELL, z0 + (j + 0.5) * CELL);
    this.groundTex.needsUpdate = true;
    RAIN.uGroundBox.value.set(x0, z0, CELL, GRID);
  }
}
