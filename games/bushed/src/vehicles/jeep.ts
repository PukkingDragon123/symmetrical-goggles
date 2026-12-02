// The player's vehicle: the pickup (./truck.ts, round 7: a dynamic Rapier body on ray-cast wheels, a 3D cab) keeps
// the Jeep's API, so main.ts, game.ts, flow.ts, the cinematics, the ground cover and the hunting noises keep working
// through this alias. vehicle.html (src/vehicles/devpage.ts) shows it alone for quick checks.
export { Truck as Jeep } from './truck';
export type { DriveInput, JeepMeta, TruckMeta, MountName } from './truck';
export type { AutopilotSpec } from './vehiclesim';
export { installTruck } from './install';
