// r13-night: the home's weather, power and generator, as the story sees them. NIGHT implements these (install.ts);
// OPENING and ARC only call them. `home` is installed on game.home and is always safe to call: until the real
// systems are installed every call is a quiet no-op, and callbacks registered early are handed over at install.
//
//   game.home.weather.setRain(1, 8)          rain to full over 8 s (0 = dry)
//   game.home.weather.setWind(0.8)           0 calm .. 1 storm (gusts the trees, drives the rain sideways)
//   game.home.weather.lightning({ near })    a sky flash (hard shadows for a few frames, the treeline in silhouette);
//                                            thunder follows by itself with a distance delay (near: ~0.3 s, far: 2-6 s)
//   game.home.weather.thunder(2)             a thunder roll only, in 2 s
//   game.home.weather.setMist(0.6)           low ground mist / fog 0..1
//   game.home.weather.setNight(true)         forces the full night look (pitch black outdoors) whatever the hour
//
//   game.home.power.on / .source             'grid' | 'generator' | 'none'
//   game.home.power.cut('storm')             flicker, brown-out, the fridge hum dies, silence
//   game.home.power.restore()                back on the grid (lights the switches left on)
//   game.home.power.onChange(on => ...)      every change of on
//   game.home.power.onSwitch((id, on) => ..) the player flipped a switch (ids: SWITCH_IDS)
//
//   game.home.generator.fuel / .running / .pos
//   game.home.generator.onStart(() => ...)   each time it catches (the cabin's power comes back on it)
//   game.home.generator.onStop(() => ...)    each time it dies (out of fuel, sabotage, stopped)
//   game.home.generator.sabotage('fuel' | 'spark' | 'choke')   drained / spark plug pulled / choke jammed
//   game.home.generator.repair('spark')      put back what sabotage took (story items: the plug, a fuel can)
//   game.home.generator.obj / .shed          the generator model and its shed (cameras, drop targets)
//
//   game.home.breaker                        the breaker panel's Object3D (to aim a camera at)
//
//   game.home.torch.flicker(1.5)             the flashlight stutters (a loose contact) for 1.5 s
//   game.home.torch.die(3)                   it gives out for 3 s at the worst moment, then comes back
//   game.home.torch.battery                  0..1 (drains over an hour of use; below ~0.25 it stutters more)
import * as THREE from 'three';

/** the cabin's switched circuits (the breaker panel has one switch per circuit, plus the main) */
export const SWITCH_IDS = ['main', 'lights', 'kitchen', 'fridge', 'radio'] as const;
export type SwitchId = typeof SWITCH_IDS[number];
export type Sabotage = 'fuel' | 'spark' | 'choke';
export type PowerSource = 'grid' | 'generator' | 'none';

export interface Weather {
  setRain(i: number, fadeSec?: number): void;
  setWind(i: number): void;
  lightning(opts?: { near?: boolean; at?: THREE.Vector3; thunder?: boolean }): void;
  thunder(delaySec?: number): void;
  setMist(i: number): void;
  /** extras */
  setNight?(on: boolean | null): void;
  readonly rain?: number;
  readonly wind?: number;
}

export interface Power {
  on: boolean;
  source: PowerSource;
  cut(reason?: string): void;
  restore(): void;
  onChange(fn: (on: boolean) => void): void;
  /** extras */
  onSwitch?(fn: (id: SwitchId | string, on: boolean) => void): void;
  /** set a circuit switch (as if the player flipped it) */
  setSwitch?(id: SwitchId | string, on: boolean): void;
  switchOn?(id: SwitchId | string): boolean;
  /** a few seconds of flicker without losing power (a gust on the line, something on the generator) */
  flicker?(sec?: number): void;
}

export interface Generator {
  fuel: number;
  running: boolean;
  pos: THREE.Vector3;
  onStart(fn: () => void): void;
  sabotage(kind: Sabotage): void;
  /** extras */
  onStop?(fn: (why: string) => void): void;
  repair?(kind: Sabotage): void;
  stop?(why?: string): void;
  /** start at once (skips the pull-cord minigame; for cutscenes) */
  start?(): void;
  sabotaged?: ReadonlySet<Sabotage>;
  /** the generator model (to aim a camera at, or hang a drop target on) and the shed around it */
  readonly obj?: THREE.Object3D | null;
  readonly shed?: THREE.Object3D | null;
}

/** the flashlight's battery and contact (the cone itself is game.flashlight; on/off is game.flashOn) */
export interface Torch { battery: number; flicker(sec?: number): void; die(sec?: number): void }
export interface Home { weather: Weather; power: Power; generator: Generator; breaker?: THREE.Object3D; torch?: Torch }

// ------------------------------------------------------------------ the facade (stubs until install)
type Impl = { weather: Weather; power: Power; generator: Generator; breaker?: THREE.Object3D; torch?: Torch };
let impl: Impl | null = null;
const early = { power: [] as ((on: boolean) => void)[], sw: [] as ((id: string, on: boolean) => void)[], start: [] as (() => void)[], stop: [] as ((why: string) => void)[] };
const noop = (..._a: unknown[]): void => { void _a; };

const weather: Weather = {
  setRain: (i, f) => (impl ? impl.weather.setRain(i, f) : noop()),
  setWind: (i) => (impl ? impl.weather.setWind(i) : noop()),
  lightning: (o) => (impl ? impl.weather.lightning(o) : noop()),
  thunder: (d) => (impl ? impl.weather.thunder(d) : noop()),
  setMist: (i) => (impl ? impl.weather.setMist(i) : noop()),
  setNight: (on) => impl?.weather.setNight?.(on),
  get rain() { return impl?.weather.rain ?? 0; },
  get wind() { return impl?.weather.wind ?? 0; },
};

const power: Power = {
  get on() { return impl ? impl.power.on : true; },
  set on(v: boolean) { if (impl) { if (v) impl.power.restore(); else impl.power.cut('set'); } },
  get source() { return impl ? impl.power.source : 'grid'; },
  set source(_v: PowerSource) { /* read-only through the facade */ },
  cut: (r) => (impl ? impl.power.cut(r) : noop()),
  restore: () => (impl ? impl.power.restore() : noop()),
  onChange: (fn) => (impl ? impl.power.onChange(fn) : early.power.push(fn)),
  onSwitch: (fn) => (impl ? impl.power.onSwitch?.(fn) : early.sw.push(fn)),
  setSwitch: (id, on) => impl?.power.setSwitch?.(id, on),
  switchOn: (id) => impl?.power.switchOn?.(id) ?? false,
  flicker: (s) => impl?.power.flicker?.(s),
};

const _pos = new THREE.Vector3();
const generator: Generator = {
  get fuel() { return impl ? impl.generator.fuel : 1; },
  set fuel(v: number) { if (impl) impl.generator.fuel = v; },
  get running() { return impl ? impl.generator.running : false; },
  set running(v: boolean) { if (impl) { if (v) impl.generator.start?.(); else impl.generator.stop?.('set'); } },
  get pos() { return impl ? impl.generator.pos : _pos; },
  set pos(_v: THREE.Vector3) { /* placed by the world */ },
  onStart: (fn) => (impl ? impl.generator.onStart(fn) : early.start.push(fn)),
  onStop: (fn) => (impl ? impl.generator.onStop?.(fn) : early.stop.push(fn)),
  sabotage: (k) => (impl ? impl.generator.sabotage(k) : noop()),
  repair: (k) => impl?.generator.repair?.(k),
  stop: (w) => impl?.generator.stop?.(w),
  start: () => impl?.generator.start?.(),
  get sabotaged() { return impl?.generator.sabotaged ?? new Set<Sabotage>(); },
  get obj() { return impl?.generator.obj ?? null; },
  get shed() { return impl?.generator.shed ?? null; },
};

/** what game.home points at: always callable */
export const home: Home = {
  weather, power, generator,
  get breaker() { return impl?.breaker; },
  set breaker(_v: THREE.Object3D | undefined) { /* set by install */ },
  torch: {
    get battery() { return impl?.torch?.battery ?? 1; },
    set battery(v: number) { if (impl?.torch) impl.torch.battery = Math.max(0, Math.min(1, v)); },
    flicker: (s) => impl?.torch?.flicker(s),
    die: (s) => impl?.torch?.die(s),
  },
};

/** NIGHT: hand the real systems to the facade (callbacks registered before this are moved over) */
export function installHomeImpl(i: Impl): void {
  impl = i;
  for (const f of early.power.splice(0)) i.power.onChange(f);
  for (const f of early.sw.splice(0)) i.power.onSwitch?.(f);
  for (const f of early.start.splice(0)) i.generator.onStart(f);
  for (const f of early.stop.splice(0)) i.generator.onStop?.(f);
}

export const homeInstalled = (): boolean => impl !== null;
