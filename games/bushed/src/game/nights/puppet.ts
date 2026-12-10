// r13-arc: the Hidebehind as the night director's actor. The cryptid itself (src/creatures/cryptids/hidebehind.ts)
// hunts the deep woods on its own rules; this is a second one held on a string: placed by a scare, posed with one of
// its clips (idle, peek, freeze, walk, vanish), lit only by what lights it (a lightning flash, the window, your torch).
// It is never on screen for long, and never where you're looking: `shy` hides it the moment it's in the middle of
// your view (it was there; now it isn't), with a snapped twig somewhere behind you.
import * as THREE from 'three';
import type { Game } from '../game';
import { heightAt } from '../../world/layout';
import { Hidebehind, hidebehindModelAsync } from '../../creatures/cryptids';
import type { CreatureCtx } from '../../creatures/types';

const _f = new THREE.Vector3();
const _d = new THREE.Vector3();

export class Puppet {
  h: Hidebehind | null = null;
  private loading: Promise<void> | null = null;
  private t = 0;
  /** a floor height to stand on instead of the terrain (the porch boards) */
  floorY: number | null = null;
  /** vanish when it comes within this angle (rad) of the middle of your view (0 = never) */
  shy = 0;
  /** called once when a shy puppet is looked at */
  onSeen: (() => void) | null = null;
  /** seconds it has been on show */
  shown = 0;
  private ctx: CreatureCtx;

  constructor(private g: Game) {
    this.ctx = {
      dt: 0, time: 0, hour: 0,
      player: { pos: new THREE.Vector3(), dir: new THREE.Vector3(0, 0, -1), held: 'none', crouch: false, noise: 0, light: false },
      heightAt: (x, z) => this.floorY ?? heightAt(x, z),
      emit: () => {},
    };
  }

  /** load the model (once) and make the actor (hidden) */
  ready(): Promise<void> {
    this.loading ??= hidebehindModelAsync().then(() => {
      const h = new Hidebehind({ pos: new THREE.Vector3(0, -50, 0) });
      h.deep = true;
      h.object.visible = false;
      h.object.name = 'NightHidebehind';
      h.object.userData.storyHidden = true;
      this.g.scene.add(h.object);
      this.h = h;
    }).catch((e) => { console.warn('[nights] hidebehind model', e); });
    return this.loading;
  }

  get visible(): boolean { return !!this.h?.object.visible && this.on; }
  private on = false;

  /** stand it at p facing `face` (a point or a yaw), posed with clip */
  /** the actor's height at scale 1 (m), measured once */
  private baseH = 0;
  height(): number {
    if (!this.h) return 0;
    if (!this.baseH) { const k = this.h.object.scale.y || 1; const b = new THREE.Box3().setFromObject(this.h.object); this.baseH = Math.max(0.5, (b.max.y - b.min.y) / k); }
    return this.baseH;
  }
  /** maxH: stooped to fit (a doorway, under a roof) */
  show(p: THREE.Vector3, face: THREE.Vector3 | number, clip = 'idle', o: { floorY?: number | null; shy?: number; maxH?: number } = {}): void {
    const h = this.h;
    if (!h) return;
    const H = this.height();
    h.object.scale.setScalar(o.maxH && H > o.maxH ? o.maxH / H : 1);
    this.floorY = o.floorY ?? null;
    this.shy = o.shy ?? 0;
    h.pos.set(p.x, this.floorY ?? heightAt(p.x, p.z), p.z);
    h.heading = typeof face === 'number' ? face : Math.atan2(face.x - p.x, face.z - p.z);
    h.play(clip);
    h.fade.value = 1;
    h.object.visible = true;
    this.on = true;
    this.shown = 0;
    this.step(0);
  }
  pose(clip: string): void { this.h?.play(clip); }
  /** where its head is now (the 'head' bone), while it's on show */
  headPos(out = new THREE.Vector3()): THREE.Vector3 | null {
    if (!this.h || !this.on) return null;
    const found: THREE.Object3D[] = [];
    this.h.object.traverse((o) => { if (!found.length && (o as THREE.Bone).isBone && o.name === 'head') found.push(o); });
    if (!found.length) return null;
    this.h.object.updateWorldMatrix(true, true);
    return found[0].getWorldPosition(out);
  }
  hide(): void {
    if (!this.h) return;
    this.on = false;
    this.h.object.visible = false;
    this.h.pos.set(0, -50, 0);
    this.h.object.position.copy(this.h.pos);
    this.onSeen = null;
    this.shy = 0;
  }

  /** the angle between the middle of the view and the actor's chest (rad) */
  viewAngle(): number {
    const h = this.h;
    if (!h) return Math.PI;
    const cam = this.g.camera;
    cam.getWorldDirection(_f);
    _d.copy(h.pos).setY(h.pos.y + 1.6).sub(cam.position).normalize();
    return Math.acos(Math.max(-1, Math.min(1, _f.dot(_d))));
  }

  update(dt: number): void {
    if (!this.on || !this.h) return;
    this.step(dt);
    if (this.shy > 0 && this.viewAngle() < this.shy && this.shown > 0.15) {
      const f = this.onSeen;
      this.hide();
      f?.();
    }
  }

  private step(dt: number): void {
    const h = this.h!, g = this.g, c = this.ctx;
    this.t += dt;
    this.shown += dt;
    c.dt = dt; c.time = this.t; c.hour = g.hour;
    c.player.pos.copy(g.player.pos);
    g.camera.getWorldDirection(c.player.dir);
    c.player.light = g.flashOn;
    try { h.update(c); } catch (e) { console.warn('[nights] puppet', e); this.hide(); }
    h.object.visible = this.on;
  }
}
