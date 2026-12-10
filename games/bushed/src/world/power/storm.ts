// r13-night: the storm. Rain, wind and mist the story (or ?rain=1) can set, lightning that lights the whole scene for a
// few frames with hard shadows (the moon light is borrowed and swung to the bolt), the sky and fog flaring so the
// treeline stands black against it, and thunder after the light by the distance (343 m/s).
//
// While nobody has set the weather, the day's own weather plays as before (game.weather drifts on its own) and this
// only adds the sound beds and turns the game's own storm flashes into real lightning.
import * as THREE from 'three';
import type { Game } from '../../game/game';
import type { Weather } from './api';
import { G } from '../../gfx/globals';
import { SKY_UNIFORMS } from '../../gfx/sky';
import { RAIN } from '../../gfx/weather';
import { audio, type Voice } from '../../audio/audio';
import { SOUNDS } from '../../audio/bank';

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const has = (id: string) => !!SOUNDS[id];

interface Bolt { t: number; keys: [number, number][]; dir: THREE.Vector3; near: boolean; peak: number }

export class Storm implements Weather {
  /** the story or a dev flag took over the weather (until then the day's weather plays) */
  controlled = false;
  rain = 0;
  private rainT = 0;
  private rainRate = 1;
  wind = 0.3;
  private windT: number | null = null;
  mist = 0;
  private mistT: number | null = null;
  /** automatic lightning: null = while it storms (heavy rain and wind), true/false = forced */
  autoLightning: boolean | null = null;
  private nextBolt = 14;
  private bolts: Bolt[] = [];
  /** this frame's lightning 0..1 (night.ts reads it) and where it came from (toward the bolt, normalised) */
  flash = 0;
  readonly flashDir = new THREE.Vector3(0.3, 1, 0.2).normalize();
  /** callbacks for each bolt (the story's lightning reveals hang off this) */
  readonly onBolt: ((near: boolean, dir: THREE.Vector3) => void)[] = [];
  private lastFx = 0;
  private gustT = 0;
  private gutter: Voice | null = null;
  private dripT = 0;
  /** eave lines (world) for the drip sounds (night.ts fills them from the roofs) */
  eaves: [THREE.Vector3, THREE.Vector3][] = [];
  /** roof boxes for "am I under a roof" (porch: you hear the roof, not the rain on you) */
  underRoof: (p: THREE.Vector3) => boolean = () => false;
  gutterAt: THREE.Vector3 | null = null;
  private tmp = new THREE.Vector3();
  private sunPos = new THREE.Vector3();

  constructor(private g: Game) {}

  // ------------------------------------------------------------------ the API
  setRain(i: number, fadeSec = 4): void {
    this.controlled = true;
    this.rainT = clamp01(i);
    this.rainRate = fadeSec > 0.01 ? Math.max(0.02, Math.abs(this.rainT - this.rain) / fadeSec) : 99;
  }
  setWind(i: number): void { this.controlled = true; this.windT = clamp01(i); }
  setMist(i: number): void { this.controlled = true; this.mistT = clamp01(i); }

  lightning(o: { near?: boolean; at?: THREE.Vector3; thunder?: boolean } = {}): void {
    const near = !!o.near;
    const cam = this.g.camera.position;
    const dir = new THREE.Vector3();
    if (o.at) dir.copy(o.at).sub(cam).setY(0);
    if (dir.lengthSq() < 1e-4) { const a = Math.random() * Math.PI * 2; dir.set(Math.cos(a), 0, Math.sin(a)); }
    dir.normalize();
    // the light comes from high over the bolt: a near one nearly overhead, a far one low over the treeline
    dir.y = near ? 1.6 : 0.55 + Math.random() * 0.4;
    dir.normalize();
    // stroke pattern: a leader flicker, the main stroke, one or two re-strikes, then the afterglow
    const keys: [number, number][] = near
      ? [[0, 0], [0.02, 0.55], [0.06, 0.1], [0.1, 1], [0.17, 0.25], [0.23, 0.85], [0.3, 0.3], [0.38, 0.7], [0.6, 0.12], [0.95, 0]]
      : [[0, 0], [0.03, 0.45], [0.09, 0.08], [0.14, 0.75], [0.24, 0.2], [0.31, 0.5], [0.5, 0.1], [0.8, 0]];
    this.bolts.push({ t: 0, keys, dir, near, peak: near ? 1 : 0.6 + Math.random() * 0.25 });
    for (const f of this.onBolt) f(near, dir);
    if (o.thunder !== false) {
      // distance: near 120-320 m, far 0.8-2.5 km -> the delay is the distance at the speed of sound
      const d = near ? 120 + Math.random() * 200 : 800 + Math.random() * 1700;
      this.thunder(d / 343, near, dir, d);
    }
  }

  thunder(delaySec = 2, near = false, dir?: THREE.Vector3, dist?: number): void {
    if (!has('weather_thunder')) return;
    const cam = this.g.camera.position;
    const d = dist ?? Math.max(150, delaySec * 343);
    const h = dir ? this.tmp.copy(dir).setY(0).normalize() : this.tmp.set(Math.random() - 0.5, 0, Math.random() - 0.5).normalize();
    const pos = cam.clone().addScaledVector(h, Math.min(d, 2500)).add(new THREE.Vector3(0, near ? 200 : 500, 0));
    const vol = near ? 1.25 : THREE.MathUtils.clamp(1.4 - d / 3000, 0.45, 1);
    audio.play('weather_thunder', { pos, vol, delay: Math.max(0, delaySec), rate: near ? 1 : 0.82 + Math.random() * 0.1 });
    // a near strike also cracks right overhead (the same roll, high and fast, on top)
    if (near) audio.play('weather_thunder', { vol: 0.8, delay: Math.max(0, delaySec - 0.08), rate: 1.35 });
  }

  // ------------------------------------------------------------------ before the sky (game.updaters)
  update(dt: number): void {
    const g = this.g;
    const step = this.rainRate * dt;
    this.rain += THREE.MathUtils.clamp(this.rainT - this.rain, -step, step);
    if (this.windT !== null) this.wind += (this.windT - this.wind) * Math.min(1, dt * 0.6);
    if (this.mistT !== null) this.mist += (this.mistT - this.mist) * Math.min(1, dt * 0.4);
    if (this.controlled) {
      const w = g.weather;
      w.rain = this.rain;
      w.cloud = Math.max(0.55 + 0.45 * this.rain, this.mist * 0.8);
      w.fog = Math.max(0.15 + 0.35 * this.rain, this.mist);
      // (kept under 0.5: the game's own flash-and-thunder only starts above it; ours is below)
      w.storm = Math.min(0.45, this.wind * this.rain);
    } else {
      this.rain = this.rainT = g.weather.rain;
      this.wind = G.uWindStrength.value;
    }
  }

  // ------------------------------------------------------------------ after the sky (game.lateUpdaters)
  late(dt: number): void {
    const g = this.g;
    // the game's own storm flash (weather.storm > 0.5 on a stormy day) becomes a real bolt; it plays its own thunder
    if (g.R.fx.flash > this.lastFx + 0.4) this.lightning({ thunder: false });
    // wind: gusts on top of the set strength (trees, rain slant, grass all read G.uWindStrength)
    this.gustT += dt;
    if (this.windT !== null) {
      const t = this.gustT;
      const gust = 0.5 + 0.5 * Math.sin(t * 0.37) * Math.sin(t * 0.83 + 1.3) + 0.25 * Math.max(0, Math.sin(t * 0.19 + 2.0)) ** 6;
      G.uWindStrength.value = this.wind * (0.7 + 0.6 * gust);
    }
    if (this.mistT !== null) G.uMist.value = Math.max(G.uMist.value, this.mist * 0.9);
    // wet: soaks through in ~20 s of heavy rain when the story makes it rain (the day's rain wets slowly, as before)
    if (this.controlled && this.rain > 0.2) G.uWet.value = Math.min(1, G.uWet.value + dt * 0.05 * this.rain);
    // automatic lightning in a real storm
    const stormy = this.autoLightning ?? (this.controlled && this.rain > 0.65 && this.wind > 0.5);
    if (stormy) {
      this.nextBolt -= dt;
      if (this.nextBolt <= 0) { this.nextBolt = 14 + Math.random() * 30; this.lightning({ near: Math.random() < 0.2 }); }
    }
    // this frame's light from the bolts in flight
    let f = 0;
    for (let i = this.bolts.length - 1; i >= 0; i--) {
      const b = this.bolts[i];
      b.t += dt;
      const k = b.keys;
      if (b.t >= k[k.length - 1][0]) { this.bolts.splice(i, 1); continue; }
      let j = 0;
      while (j < k.length - 2 && k[j + 1][0] <= b.t) j++;
      const u = (b.t - k[j][0]) / Math.max(1e-4, k[j + 1][0] - k[j][0]);
      const v = (k[j][1] + (k[j + 1][1] - k[j][1]) * u) * b.peak;
      if (v > f) { f = v; this.flashDir.copy(b.dir); }
    }
    this.flash = f;
    this.applyFlash(f);
    // (a whisper of the full-screen flash only: a flat white add over a dark-adapted eye washed the bolt's own light and
    // shadows out to grey fog)
    this.lastFx = g.R.fx.flash = Math.max(g.R.fx.flash * 0.3, f * 0.012);
    // the eye is adapted to the dark: hold its gain back while the bolt lasts, so the flash shows shapes, not a white-out
    if (f > 0.01) { this.adaptBase ??= g.R.adapt; g.R.adapt = this.adaptBase * (1 - Math.min(1, f * 1.5)); }
    else if (this.adaptBase !== null) { g.R.adapt = this.adaptBase; this.adaptBase = null; }
    this.sound(dt);
  }

  /** the bolt lights the world: the key light swings to it, the sky and fog flare (the treeline in silhouette) */
  private applyFlash(f: number): void {
    RAIN.uFlash.value = f * 1.4;
    if (f < 0.01) return;
    const g = this.g, sky = g.sky, sun = sky.sun;
    const focus = g.player.pos;
    this.sunPos.copy(focus).addScaledVector(this.flashDir, 180);
    sun.position.copy(this.sunPos);
    sun.target.position.copy(focus);
    sun.target.updateMatrixWorld();
    sun.color.setRGB(0.78, 0.84, 1.0);
    sun.intensity = Math.max(sun.intensity, 5 * f);
    G.uSunDir.value.copy(this.flashDir);
    G.uSunCol.value.copy(sun.color).multiplyScalar(sun.intensity);
    // the flash must cast: re-render the shadow maps while it lasts (a few frames)
    g.R.gl.shadowMap.needsUpdate = true;
    // sky and fog: a cold grey-violet flare behind the clouds
    const u = SKY_UNIFORMS;
    const add = (c: THREE.Color, r: number, gg: number, b: number, k = 1) => c.lerp(this.tc.setRGB(r, gg, b), Math.min(1, f) * k);
    add(u.uZen.value, 0.32, 0.34, 0.46); add(u.uMid.value, 0.42, 0.44, 0.56); add(u.uHor.value, 0.55, 0.57, 0.68);
    add(u.uCloudLit.value, 0.75, 0.78, 0.92); add(u.uCloudDark.value, 0.3, 0.32, 0.42); add(u.uFog.value, 0.36, 0.38, 0.48, 0.5);
    const fog = sky.fog.color;
    add(fog, 0.3, 0.32, 0.42, 0.25); // only a little: the air between you and the treeline must stay dark for the silhouettes
    g.R.fogColor.copy(fog); G.uFogCol.value.copy(fog);
    // the cabin's lamps are not lit by it: the hemisphere carries a little cold fill so the near side of things reads
    sky.hemi.color.setRGB(0.6, 0.66, 0.85); sky.hemi.groundColor.setRGB(0.12, 0.12, 0.16);
    sky.hemi.intensity = Math.max(sky.hemi.intensity, 0.45 * f);
  }
  private tc = new THREE.Color();
  /** the renderer's eye-adaptation amount while a bolt holds it back (null: not held) */
  private adaptBase: number | null = null;

  /** rain on you, on the roof, on the glass; the gutter; drips off the eaves; storm wind */
  private sound(dt: number): void {
    const g = this.g, r = this.rain, inside = g.indoors;
    const head = g.camera.position;
    const roofed = !inside && this.underRoof(head);
    audio.ambience('rain', r * (inside ? 0.55 : roofed ? 0.7 : 1));
    if (has('amb_rain_roof')) audio.ambience('rain_roof', r * (inside ? 1 : roofed ? 0.75 : 0));
    if (has('amb_rain_window')) audio.ambience('amb_rain_window', inside ? r * 0.7 : 0);
    if (has('amb_wind_storm')) audio.ambience('amb_wind_storm', clamp01((G.uWindStrength.value - 0.45) * 1.8) * (inside ? 0.45 : 1));
    // the downpipe at the cabin's corner: runs once the roof has shed for a while
    if (has('rain_gutter') && this.gutterAt) {
      const want = r > 0.2 ? clamp01(G.uWet.value * 1.5) * r : 0;
      if (want > 0.01 && !this.gutter) this.gutter = audio.play('rain_gutter', { pos: this.gutterAt, loop: true, vol: 0.0001, fadeIn: 2 });
      if (this.gutter) {
        this.gutter.setVol(want * 0.9, 0.5);
        if (want <= 0.01) { this.gutter.stop(1.5); this.gutter = null; }
      }
    }
    // drips: near an eave, drops land around you
    this.dripT -= dt;
    if (this.dripT <= 0 && r > 0.15 && has('rain_drip') && this.eaves.length) {
      this.dripT = 0.18 + Math.random() * 0.5 / (0.3 + r);
      let best: THREE.Vector3 | null = null, bd = 6;
      for (const [a, b] of this.eaves) {
        const ab = this.tmp.copy(b).sub(a);
        const t = THREE.MathUtils.clamp(head.clone().sub(a).dot(ab) / ab.lengthSq(), 0, 1);
        const p = a.clone().addScaledVector(ab, THREE.MathUtils.clamp(t + (Math.random() - 0.5) * 0.25, 0, 1));
        const d = Math.hypot(p.x - head.x, p.z - head.z);
        if (d < bd) { bd = d; best = p; }
      }
      if (best) {
        best.y -= 2.4;
        audio.play('rain_drip', { pos: best, vol: 0.35 + 0.4 * r });
      }
    }
  }
}
