// The phone (game.phone) and its photos (game.photos). installPhone(game) once after the game exists; it adds the
// per-frame update and loads the camera roll. Tab is routed to it by game.ts (on foot and in the truck).
//
//   import { installPhone } from './phone';
//   installPhone(game);
import * as THREE from 'three';
import { Phone, type PhoneGame } from './phone';
import { floatText } from '../ui/float';
export { Phone } from './phone';
export type { AppId } from './phone';
export type { Photo } from './photos';
export { MapsApp } from './maps';
export { boogSprite, paintBoog, type BoogPose } from './boog';

export function installPhone(game: unknown): Phone {
  const g = game as PhoneGame & { phone?: Phone };
  if (g.phone) return g.phone;
  const phone = new Phone(g);
  g.phone = phone;
  g.updaters.push((dt) => phone.update(dt));
  void phone.primeVoice();
  // the phone's GPS knows the dash: dock it whenever you're driving (the truck's cradle, else a spot on the dash)
  phone.autoDock = () => { dockIn(g, phone); };
  // Boog's lines as captions: over the phone on the dash, or in the speech lane when it's in your hand
  g.events.on('boogle_line', (e: { text: string; dur: number }) => {
    const docked = phone.mesh.root.parent && phone.mesh.root.parent !== g.view;
    try { floatText.say(e.text, { kind: 'speech', who: 'Boog', at: docked ? phone.mesh.root : undefined, dur: e.dur, priority: 2, lift: 0.12 }); } catch { /* no captions */ }
  });
  return phone;
}

/** dock the phone in the vehicle (its mounts.phone, else a spot on the dash worked out from the driver's eye) */
export function dockIn(g: PhoneGame, phone: Phone): THREE.Object3D | null {
  const v = phone.vehicle() as unknown as { mounts?: Record<string, THREE.Object3D>; root: THREE.Object3D; seat?: THREE.Object3D; userData?: Record<string, unknown> } | null;
  if (!v) return null;
  let m = v.mounts?.phone ?? null;
  if (!m) {
    // an improvised cradle: on the dash, ahead of the driver and a little toward the middle of the cab
    const ud = v.root.userData as { phoneCradle?: THREE.Object3D };
    m = ud.phoneCradle ?? null;
    if (!m) {
      const seat = v.seat;
      const parent = seat?.parent ?? v.root;
      const o = new THREE.Object3D();
      o.name = 'phone_cradle';
      const sp = seat?.position;
      if (sp) o.position.set(sp.x - 0.3, sp.y - 0.3, sp.z + 0.62); else o.position.set(0.05, 1.45, 0.9);
      parent.add(o);
      ud.phoneCradle = o;
      m = o;
    }
  }
  phone.mountTo(m);
  return m;
}
