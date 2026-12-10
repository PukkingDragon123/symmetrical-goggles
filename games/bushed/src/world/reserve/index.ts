// r11-world: the reserve. installReserve(game) builds Lac des Brumes (its water, its shore, the launch and the
// lookout), the park's facilities and the village's homes (sites.ts), the rowboat and the Nessie, and hands each place
// to the game as a Place (colliders, distance-culled group, updates). One later-boot task (src/main.ts).
import * as THREE from 'three';
import { SPOTS, WORLD, heightAt } from '../layout';
import { loadFaces } from '../../ui/typeset';
import { hud } from '../../ui/hud';
import { registerReserveMats } from './mats';
import { registerReserveSounds } from './sfx';
import { buildSites } from './sites';
import { preloadBuildings } from './buildings'; // r12-buildings
import { Rings, brumesWater, launch, lookout, Scope } from './lake';
import { Rowboat } from './boat';
import { Nessie } from './nessie';

type G = any;

export async function installReserve(g: G): Promise<void> {
  const models = preloadBuildings(); // r12-buildings: the realistic building models (a failed load keeps the old kit)
  await loadFaces();
  registerReserveMats();
  registerReserveSounds();
  const rings = new Rings();
  g.scene.add(rings.group, brumesWater());
  await models;
  const sites = buildSites(g);
  const la = launch(g, rings);
  const scope = new Scope(g);
  const lo = lookout(g, (eye, yaw) => scope.enter(eye, yaw));
  for (const s of [...sites, la.site, lo.site]) g.addPlace(s.place(g.camera));
  const boat = new Rowboat(g, la.mooring, la.mooringRot, rings, la.dockEnd);
  const nessie = new Nessie(g, rings, () => ({ pos: boat.root.position, aboard: boat.aboard, rock: (p: THREE.Vector3, k: number) => boat.rock(p, k) }));
  // walking into the deep: the lake is cold and the bottom drops away; the bank pushes you back
  let warned = false;
  const wade = (dt: number) => {
    if (g.mode !== 'walk') return;
    const p = g.player.pos as THREE.Vector3, B = SPOTS.brumes;
    if (Math.hypot(p.x - B.x, p.z - B.z) > B.r * 2) return;
    const h = heightAt(p.x, p.z);
    // only feet in the water count: on the dock, the lookout or a deck the bed below is deep but you are not in it
    if (h > WORLD.waterY - 1.1 || p.y > WORLD.waterY - 0.4) return;
    const e = 1.5, gx = heightAt(p.x + e, p.z) - heightAt(p.x - e, p.z), gz = heightAt(p.x, p.z + e) - heightAt(p.x, p.z - e), l = Math.hypot(gx, gz) || 1;
    g.player.teleport(p.x + (gx / l) * 3 * dt, null, p.z + (gz / l) * 3 * dt);
    if (!warned) { warned = true; hud.say('<i>Too deep, too cold. The bottom drops away like a cliff. Not without a boat.</i>', 4); setTimeout(() => { warned = false; }, 20000); }
  };
  g.updaters.push((dt: number) => { rings.update(dt); boat.update(dt); nessie.update(dt); wade(dt); });
  g.lateUpdaters.push((dt: number) => { boat.late(); scope.late(dt); });
  (window as unknown as { __reserve: unknown }).__reserve = { sites, boat, nessie, scope, lookout: lo, launch: la, rings };
}
