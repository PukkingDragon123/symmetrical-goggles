// r13-night: the night itself. After the sky has set up the hour's light (game.lateUpdaters run after Sky.update),
// this takes the fill away so that outdoors at night is truly black beyond the light sources:
//   - the sky's hemisphere fill goes to ~nothing, the moon hides behind cloud and rain, the fog and the sky go black
//     (a faint cold edge is kept on the sky so a treeline can just be told from it), the grade's lifted blacks drop
//   - the flashlight becomes the light that matters: a narrow warm cone with a battery that stutters, and it is the
//     light the rain, dust and splashes are seen by (RAIN uniforms in gfx/weather.ts)
//   - the cabin's windows glow warmer and the lamps' light falls on the rain near them
//   - the hands in view are lit by what lights you (torch, lamps, stove), not by a sky that is not there
// It changes intensities and colours the sky wrote this frame (standard three lights and materials), nothing else.
import * as THREE from 'three';
import type { Game } from '../../game/game';
import { G } from '../../gfx/globals';
import { SKY_UNIFORMS } from '../../gfx/sky';
import { RAIN } from '../../gfx/weather';
import { audio } from '../../audio/audio';
import type { Storm } from './storm';

const smooth = THREE.MathUtils.smoothstep;
const WARM = new THREE.Color(1.0, 0.74, 0.46);

export class Torch {
  /** 0..1 charge. Drains slowly while on; below ~0.25 it stutters more */
  battery = 1;
  private stutterT = 30;
  private stutter = 0;
  private forced = 0;
  private dieT = 0;
  /** this frame's light 0..1 (after the flicker) */
  level = 0;
  private baseAngle = 0.42;
  constructor(private g: Game) {
    const f = g.flashlight;
    // a warm incandescent cone (was a wide cold-white disc that blew out what it touched). r13 QA: no hard cut-out
    // circle: penumbra 1 makes the whole cone one falloff from a hot centre to nothing at the rim, and decay 2 lets
    // the lit ground taper off with distance instead of a flat pool of light ending in black
    f.color.setRGB(1.0, 0.76, 0.5);
    f.angle = this.baseAngle;
    f.penumbra = 1;
    f.decay = 2;
    f.distance = 34;
    // the visible beam matches the cone
    const beam = g.camera.getObjectByName('flash_beam') as THREE.Mesh | undefined;
    if (beam) { const k = Math.tan(this.baseAngle * 0.8) / (2.4 / 14); beam.scale.set(k, k, 1); }
  }

  /** the beam stutters for sec seconds (the story's "the flashlight dies at the worst moment": die(3)) */
  flicker(sec = 1.5): void { this.forced = Math.max(this.forced, sec); }
  die(sec = 4): void { this.dieT = Math.max(this.dieT, sec); }

  late(dt: number, night: number): void {
    const g = this.g, on = g.flashOn;
    if (on) this.battery = Math.max(0.05, this.battery - dt / (60 * 60));
    // natural stutters: a loose contact, more often on a low battery and in the cold
    this.stutterT -= dt * (on ? 1 : 0) * (this.battery < 0.25 ? 3 : 1);
    if (this.stutterT <= 0) { this.stutterT = 25 + Math.random() * 50; this.stutter = 0.25 + Math.random() * 0.5; }
    this.stutter = Math.max(0, this.stutter - dt);
    this.forced = Math.max(0, this.forced - dt);
    this.dieT = Math.max(0, this.dieT - dt);
    const t = G.uTime.value;
    let k = 1;
    if (this.stutter > 0 || this.forced > 0) {
      const n = Math.sin(t * 61) * Math.sin(t * 23.7 + 1.1);
      k = n > 0.15 ? 1 : n > -0.4 ? 0.35 : 0.05;
    }
    if (this.dieT > 0) k = this.dieT < 0.6 ? Math.random() * 0.6 : 0.02;
    k *= 0.75 + 0.25 * Math.min(1, this.battery * 3);
    this.level = on ? k : 0;
    // a touch brighter at night (the eye has adapted to the dark); it stays an incandescent bulb
    g.flashlight.intensity = on ? (26 + 16 * night) * k : 0; // r13-night: soft enough that a post at arm's length doesn't blow out
    const beam = g.camera.getObjectByName('flash_beam') as THREE.Mesh | undefined;
    const bu = (beam?.material as THREE.ShaderMaterial | undefined)?.uniforms?.uI;
    if (bu) bu.value *= k * (0.3 + 0.25 * night); // a faint haze: the rain and dust in it do the talking
  }
}

/** rain trickling down a window pane, seen from either side (a pixel-art glass overlay, unlit, catches the warm room
 *  light from inside and the lightning) */
export function rainGlass(w: number, h: number, seed: number): THREE.Mesh {
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false,
    uniforms: { uTime: G.uTime, uRain: { value: 0 }, uWarm: { value: new THREE.Color(0, 0, 0) }, uAmb: { value: new THREE.Color(0.2, 0.24, 0.3) }, uFlash: RAIN.uFlash, uSeed: { value: seed }, uSize: { value: new THREE.Vector2(w, h) } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */`
      uniform float uTime; uniform float uRain; uniform vec3 uWarm; uniform vec3 uAmb; uniform float uFlash; uniform float uSeed; uniform vec2 uSize;
      varying vec2 vUv;
      float h1(float n) { return fract(sin(n * 127.1 + uSeed * 13.7) * 43758.5); }
      void main() {
        // 48 texels a metre: chunky drops
        vec2 px = floor(vUv * uSize * 48.0);
        float cols = floor(uSize.x * 48.0 / 3.0);
        float col = floor(px.x / 3.0);
        float a = 0.0, glint = 0.0;
        // runnels: a drop slides down its column now and then, leaving a wet trail
        float sp = 0.12 + 0.25 * h1(col);
        float y = uSize.y * 48.0 * (1.0 - fract(uTime * sp * (0.4 + uRain) + h1(col + 7.0)));
        float inCol = step(abs(px.x - col * 3.0 - 1.0), 0.6) * step(0.35, h1(col + 3.0));
        float head = inCol * step(abs(px.y - y), 1.0);
        float trail = inCol * step(y, px.y) * step(px.y, y + 10.0 + 30.0 * h1(col + 5.0)) * 0.35;
        a = max(head, trail);
        glint = head;
        // beads: still drops that blink in and out as new rain lands
        vec2 cell = floor(px / 4.0);
        float hb = fract(sin(dot(cell, vec2(12.9898, 78.233)) + uSeed) * 43758.5);
        float life = fract(uTime * (0.15 + 0.3 * hb) + hb * 9.0);
        vec2 off = mod(px, 4.0);
        float bead = step(hb, 0.32 * uRain) * step(off.x, 1.0) * step(off.y, 1.0) * step(life, 0.85);
        a = max(a, bead * 0.6);
        glint = max(glint, bead * step(off.x, 0.5) * step(off.y, 0.5));
        a *= uRain;
        vec3 c = uAmb + uWarm * (0.6 + 1.2 * glint) + vec3(0.7, 0.75, 0.95) * uFlash * (0.5 + glint);
        gl_FragColor = vec4(c, a * (0.35 + 0.4 * glint));
      }`,
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
  m.name = 'rain_glass';
  m.renderOrder = 3;
  m.raycast = () => {};
  return m;
}

interface LampSrc { light: THREE.Light; at?: THREE.Vector3; radius: number; gain: number }

export class NightLook {
  /** true: night whatever the hour; false: never; null: by the sky */
  force: boolean | null = null;
  /** this frame's darkness 0..1 */
  night = 0;
  readonly torch: Torch;
  /** lights that rain near them shows up in (cabin windows, porch, shed lamp...) */
  readonly lamps: LampSrc[] = [];
  /** glass overlays that streak with rain; warm: the light behind them 0..1 */
  readonly panes: { mesh: THREE.Mesh; warm: () => number }[] = [];
  /** emissive window materials that glow brighter in the dark */
  readonly glows: THREE.MeshStandardMaterial[] = [];
  private viewHemi: THREE.HemisphereLight | null = null;
  private viewHemiBase = 0.9;
  private breath: THREE.Object3D | null = null;
  /** the room light where you stand 0..1 (lamps on, stove), set by the power module */
  roomLight: () => number = () => 0;
  private tmp = new THREE.Vector3();
  private cands: { d: number; l: LampSrc }[] = [];

  constructor(private g: Game, private storm: Storm) {
    this.torch = new Torch(g);
    g.view.traverse((o) => { if ((o as THREE.HemisphereLight).isHemisphereLight) this.viewHemi = o as THREE.HemisphereLight; });
    if (this.viewHemi) this.viewHemiBase = this.viewHemi.intensity;
  }

  late(dt: number): void {
    const g = this.g, sky = g.sky;
    const N = this.force === true ? 1 : this.force === false ? 0 : smooth(sky.darkness, 0.45, 0.9);
    this.night = N;
    const cl = Math.max(g.weather.cloud, g.weather.rain, this.storm.rain);
    if (N > 0.001) {
      // the sky's fill goes; the moon only where the sky is clear
      sky.hemi.intensity *= 1 - 0.975 * N;
      sky.sun.intensity *= 1 - N * (0.5 + 0.5 * smooth(cl, 0.3, 0.8));
      G.uSunCol.value.copy(sky.sun.color).multiplyScalar(sky.sun.intensity);
      // black fog and sky (a faint cold edge on the sky so the treeline can just be told from it)
      const fk = 1 - 0.95 * N;
      sky.fog.color.multiplyScalar(fk);
      g.R.fogColor.copy(sky.fog.color);
      G.uFogCol.value.copy(sky.fog.color);
      const sk = 1 - 0.94 * N; // the night beyond the clearing is endless: only a breath of cold on the sky
      const u = SKY_UNIFORMS;
      for (const c of [u.uZen, u.uMid, u.uHor, u.uGlow, u.uFog, u.uCloudLit, u.uCloudDark]) c.value.multiplyScalar(sk);
      u.uStars.value *= 1 - smooth(cl, 0.2, 0.7);
      G.uSkyZen.value.multiplyScalar(sk); G.uSkyHor.value.multiplyScalar(sk);
      g.R.grade.lift.multiplyScalar(1 - N);
      g.R.grade.mie *= 1 - 0.8 * N;
    }
    this.torch.late(dt, N);
    // what the rain, splashes and dust are seen by
    RAIN.uNightLit.value = Math.max(N, smooth(this.storm.flash, 0, 0.3));
    const f = g.flashlight;
    f.getWorldPosition(RAIN.uTorchPos.value);
    RAIN.uTorchDir.value.copy(f.target.getWorldPosition(this.tmp)).sub(RAIN.uTorchPos.value).normalize();
    RAIN.uTorchCos.value = Math.cos(f.angle);
    RAIN.uTorchCol.value.copy(WARM).multiplyScalar(1.6 * this.torch.level);
    this.pickLamps();
    // windows: warmer and brighter against the black
    for (const m of this.glows) m.emissiveIntensity *= 1 + 3 * N;
    const rain = this.storm.rain;
    for (const p of this.panes) {
      const u = (p.mesh.material as THREE.ShaderMaterial).uniforms;
      u.uRain.value = rain;
      u.uWarm.value.copy(WARM).multiplyScalar(0.55 * p.warm());
      u.uAmb.value.setRGB(0.2, 0.24, 0.3).multiplyScalar(1 - 0.93 * N); // the drops only catch what light there is
      p.mesh.visible = rain > 0.02;
    }
    // the hands: lit by what lights you
    if (this.viewHemi) {
      const room = g.indoors ? this.roomLight() : 0;
      const lit = Math.max(this.torch.level * 0.5, room, this.storm.flash);
      this.viewHemi.intensity = this.viewHemiBase * (1 - N + N * Math.min(1, 0.04 + lit));
      // your breath is an unlit puff (src/player/breath.ts): in the dark it only shows where a light catches it
      this.breath ??= g.view.getObjectByName('breath') ?? null;
      // (the eye's night gain would turn even a faint puff into a grey ball in front of the face)
      // r13 QA: the 'grey disc under the beam' was this puff: the torch is in your right hand and its cone misses your
      // mouth, so it barely lights the breath
      const k = 1 - N * (1 - Math.min(1, 0.015 + 0.35 * room + this.storm.flash));
      for (const o of this.breath?.children ?? []) {
        const m = (o as THREE.Sprite).material;
        if (!m?.color) continue;
        const base = (m.userData.nightBase ??= m.color.clone()) as THREE.Color;
        m.color.copy(base).multiplyScalar(k);
      }
    }
    void audio;
  }

  /** the nearest lit lamps go to the rain shader */
  private pickLamps(): void {
    const cam = this.g.camera.position, c = this.cands;
    c.length = 0;
    for (const l of this.lamps) {
      if (l.light.intensity <= 0.01) continue;
      const p = l.at ?? l.light.getWorldPosition(this.tmp);
      const d = p.distanceTo(cam);
      if (d < 45) c.push({ d, l });
    }
    c.sort((a, b) => a.d - b.d);
    const P = RAIN.uLampPos.value, C = RAIN.uLampCol.value;
    for (let i = 0; i < P.length; i++) {
      const e = c[i];
      if (!e) { P[i].set(0, -999, 0, 0); C[i].setRGB(0, 0, 0); continue; }
      const p = e.l.at ?? e.l.light.getWorldPosition(this.tmp);
      P[i].set(p.x, p.y, p.z, e.l.radius);
      C[i].copy(e.l.light.color).multiplyScalar(Math.min(4, e.l.light.intensity) * e.l.gain);
    }
  }
}
