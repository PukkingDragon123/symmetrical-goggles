// A tiny typed emitter for the vehicle: truck.events.on('crash', (e) => ...).
//   'enter' / 'exit'      somebody got in / out (the driver's door)
//   'crash'               { speed (m/s into what was hit), point, normal, landing (a hard landing, not a hit) }
//   'stall'               the engine died (damage, water, no fuel, a stall)
//   'ignition'            { on } the key turned the engine on or off
//   'gear'                { gear } the lever moved (P R N D 2 1)
//   'flip' / 'righted'    it went over / was put back on its wheels
import type * as THREE from 'three';

export interface VehicleEventMap {
  enter: void;
  exit: void;
  crash: { speed: number; point: THREE.Vector3; normal: THREE.Vector3; landing: boolean };
  stall: { reason: string };
  ignition: { on: boolean };
  gear: { gear: string };
  flip: void;
  righted: void;
}
type Fn<T> = (e: T) => void;

export class VehicleEvents {
  private map = new Map<keyof VehicleEventMap, Set<Fn<never>>>();
  on<K extends keyof VehicleEventMap>(k: K, fn: Fn<VehicleEventMap[K]>): () => void {
    let s = this.map.get(k);
    if (!s) { s = new Set(); this.map.set(k, s); }
    s.add(fn as Fn<never>);
    return () => this.off(k, fn);
  }
  off<K extends keyof VehicleEventMap>(k: K, fn: Fn<VehicleEventMap[K]>): void { this.map.get(k)?.delete(fn as Fn<never>); }
  emit<K extends keyof VehicleEventMap>(k: K, e?: VehicleEventMap[K]): void {
    const s = this.map.get(k);
    if (!s) return;
    for (const fn of [...s]) { try { (fn as Fn<VehicleEventMap[K]>)(e as VehicleEventMap[K]); } catch (err) { console.warn('[vehicle event]', k, err); } }
  }
}
