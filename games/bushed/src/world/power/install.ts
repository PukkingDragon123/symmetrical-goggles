// r13-night: puts the home together and on game.home (src/world/power/api.ts): the storm (storm.ts), the night look
// and the flashlight (night.ts), the cabin's power and fixtures (power.ts), the generator shed (generator.ts).
//
// Dev URL flags (with ?play): night=1 (forced night look), rain=0..1, wind=0..1, mist=0..1, storm=1 (rain, wind and
// lightning), flash=1 (a near bolt two seconds in), power=0 (the line dies a second in), gen=1 (generator running),
// sabotage=fuel|spark|choke, torch=1 (flashlight on). window.__home has every part for the console.
import * as THREE from 'three';
import type { Game } from '../../game/game';
import type { Weather, Sabotage } from './api';
import { installHomeImpl, home } from './api';
import { Storm } from './storm';
import { NightLook, rainGlass } from './night';
import { PowerGrid } from './power';
import { GenShed } from './generator';
import { RAIN } from '../../gfx/weather';
import { heightAt } from '../layout';
import { G } from '../../gfx/globals';
import { AMBIENCES } from '../../audio/audio';

export async function installHome(game: Game): Promise<void> {
  const storm = new Storm(game);
  const night = new NightLook(game, storm);
  const power = new PowerGrid(game);
  const gen = new GenShed(game);
  // the rain window bed is heard inside, unmuffled (the outdoor beds are muffled indoors)
  AMBIENCES.amb_rain_window = { ids: ['amb_rain_window'], outdoor: false };
  game.wfx.heightAt = heightAt;
  await power.build();
  await gen.build();

  // ---- roofs (rain never falls under them), eaves (drips), windows (rain on the glass), lamps (rain caught in light)
  const cab = game.cabin;
  const roofs: { cx: number; cz: number; rot: number; hx: number; hz: number; top: number; slope: number }[] = [];
  const eaves: [THREE.Vector3, THREE.Vector3][] = [];
  if (cab) {
    const grp = cab.group;
    grp.updateMatrixWorld(true);
    const L = (x: number, y: number, z: number) => grp.localToWorld(new THREE.Vector3(x, y, z));
    const rot = grp.rotation.y, ZB = -3.92, ZF = 5.9, XE = 3.32, EAVE = 2.675, RIDGE = 5.165;
    const c = L(0, 0, (ZB + ZF) / 2);
    roofs.push({ cx: c.x, cz: c.z, rot, hx: XE, hz: (ZF - ZB) / 2, top: grp.position.y + RIDGE, slope: (RIDGE - EAVE) / XE });
    for (const x of [-XE, XE]) eaves.push([L(x, EAVE - 0.05, ZB + 0.1), L(x, EAVE - 0.05, ZF - 0.1)]);
    storm.gutterAt = L(XE - 0.1, 0.3, 3.45);
    // rain on the three windows (just outside the outer glass; double sided, so seen from the room too)
    const panes: [number, number, number, number, number, number][] = [
      [1.3, 1.955, 3.311, 0.89, 0.76, 0], [-2.711, 1.81, -0.3, 0.89, 0.76, -Math.PI / 2], [2.711, 1.81, 1.55, 0.75, 0.76, Math.PI / 2],
    ];
    panes.forEach(([x, y, z, w, h, ry], i) => {
      const m = rainGlass(w, h, i * 3.7 + 1);
      m.position.set(x, y, z); m.rotation.y = ry;
      grp.add(m);
      night.panes.push({ mesh: m, warm: () => Math.max(power.lamps(), game.stove.level * 0.3) });
    });
    // the windows' warm glass glows brighter against the black
    grp.traverse((o) => {
      const mm = (o as THREE.Mesh).material as THREE.Material | THREE.Material[] | undefined;
      for (const m of Array.isArray(mm) ? mm : mm ? [mm] : []) if (m.name === 'glass_out' && (m as THREE.MeshStandardMaterial).isMeshStandardMaterial && !night.glows.includes(m as THREE.MeshStandardMaterial)) night.glows.push(m as THREE.MeshStandardMaterial);
    });
    for (const [n, r, k] of [['cabin_win_front_spill', 3.2, 0.5], ['cabin_win_left_spill', 3.2, 0.5], ['cabin_win_right_spill', 3.2, 0.5], ['cabin_porch_lamp', 4.5, 0.35]] as [string, number, number][]) {
      const l = grp.getObjectByName(n) as THREE.Light | undefined;
      if (!l) continue;
      // the spill lights sit in the windows: the rain they catch is a metre out
      const p = l.getWorldPosition(new THREE.Vector3());
      const out = n.includes('spill') ? p.clone().sub(c).setY(0).normalize().multiplyScalar(0.9).add(p) : p;
      night.lamps.push({ light: l, at: out, radius: r, gain: k });
    }
    night.roomLight = () => Math.min(1, power.lamps() * 0.85 + game.stove.level * 0.35);
  }
  if (gen.place && gen.lamp) {
    const sg = gen.place.group;
    sg.updateMatrixWorld(true);
    const S = (x: number, y: number, z: number) => sg.localToWorld(new THREE.Vector3(x, y, z));
    const ya = 2.15 + 0.14, yb = 1.72 + 0.14, za = 0.95 + 0.45, zb = -0.95 - 0.35;
    const c = S(0, 0, (za + zb) / 2);
    roofs.push({ cx: c.x, cz: c.z, rot: sg.rotation.y, hx: 1.35 + 0.3, hz: (za - zb) / 2, top: sg.position.y + (ya + yb) / 2, slope: 0 });
    eaves.push([S(-1.6, ya - 0.04, za), S(1.6, ya - 0.04, za)]);
    night.lamps.push({ light: gen.lamp, radius: 4.5, gain: 0.5 });
  }
  roofs.forEach((r, i) => {
    if (i >= RAIN.uRoofA.value.length) return;
    // the shader's rotation turns world offsets into the roof's frame (x across the ridge)
    RAIN.uRoofA.value[i].set(r.cx, r.cz, Math.cos(r.rot), Math.sin(r.rot));
    RAIN.uRoofB.value[i].set(r.hx, r.hz, r.top, r.slope);
  });
  eaves.forEach(([a, b], i) => {
    if (i >= RAIN.uEaveA.value.length) return;
    RAIN.uEaveA.value[i].set(a.x, a.y, a.z, 1); RAIN.uEaveB.value[i].set(b.x, b.y, b.z, 1);
  });
  storm.eaves = eaves;
  storm.underRoof = (p) => roofs.some((r) => {
    const dx = p.x - r.cx, dz = p.z - r.cz, cs = Math.cos(r.rot), sn = Math.sin(r.rot);
    const lx = cs * dx - sn * dz, lz = sn * dx + cs * dz;
    return Math.abs(lx) < r.hx && Math.abs(lz) < r.hz && p.y < r.top - r.slope * Math.abs(lx);
  });

  // ---- per frame
  let wetT = 0, radioT = 0, radioHooked = false;
  const cpu = { ms: 0, late: 0 };
  game.updaters.push((dt) => {
    const t0 = performance.now();
    storm.update(dt);
    power.gen = gen.out;
    power.update(dt);
    cpu.ms = performance.now() - t0;
  });
  game.lateUpdaters.push((dt) => {
    const t0 = performance.now();
    storm.late(dt);
    night.late(dt);
    power.late(dt);
    // inside the cabin the rain keeps falling past the windows (its roof keeps it out of the room)
    const inCabin = game.indoors && !!cab && game.player.pos.distanceTo(cab.group.position) < 9;
    game.wfx.rainOverride = inCabin ? Math.max(storm.rain, game.weather.rain) : null;
    // the eaves drip once the roofs have shed for a while, and for a while after
    const r = Math.max(storm.rain, game.weather.rain);
    wetT = r > 0.15 ? Math.min(1, wetT + dt / 25) : Math.max(0, wetT - dt / 90);
    game.wfx.dripAmount = wetT * (0.35 + 0.65 * r);
    // Ray's valve radio arrives with the stories (later): put it on the radio circuit when it shows up
    if (!radioHooked && (radioT -= dt) <= 0) {
      radioT = 2;
      const desk = cab?.anchors?.journal_desk;
      desk?.traverse((o) => { if (!radioHooked && o.userData.propId === 'vintage_radio_transceiver' && o.userData.__interact) { power.hookRadio(o); radioHooked = true; } });
    }
    cpu.late = performance.now() - t0;
  });

  const weather: Weather = {
    setRain: (i, f) => storm.setRain(i, f),
    setWind: (i) => storm.setWind(i),
    lightning: (o) => storm.lightning(o),
    thunder: (d) => storm.thunder(d),
    setMist: (i) => storm.setMist(i),
    setNight: (on) => { night.force = on; },
    get rain() { return storm.rain; },
    get wind() { return storm.wind; },
  };
  installHomeImpl({ weather, power, generator: gen, breaker: power.breaker ?? undefined, torch: night.torch });

  // ---- dev flags
  const q = new URLSearchParams(location.search);
  const num = (k: string) => (q.has(k) ? Number(q.get(k) || 1) : null);
  if (num('night')) night.force = true;
  const rain = num('rain'), wind = num('wind'), mist = num('mist');
  if (num('storm')) { storm.setRain(1, 0); storm.setWind(0.9); storm.autoLightning = true; G_wet(); }
  if (rain !== null) { storm.setRain(rain, 0); if (rain > 0.3) G_wet(); }
  if (wind !== null) storm.setWind(wind);
  if (mist !== null) storm.setMist(mist);
  if (num('torch')) game.flashOn = true;
  if (num('flash')) setTimeout(() => storm.lightning({ near: true }), 2000);
  if (q.get('power') === '0') setTimeout(() => power.cut('storm'), 1000);
  const sab = q.get('sabotage') as Sabotage | null;
  if (sab) gen.sabotage(sab);
  if (num('gen')) { gen.fuel = Math.max(gen.fuel, 0.8); gen.warm = 1; gen.start(); }
  (window as unknown as { __home: unknown }).__home = { storm, night, power, gen, home, game, cpu };
}

/** a dev start in the rain: the ground is already soaked */
function G_wet(): void { G.uWet.value = 1; }
