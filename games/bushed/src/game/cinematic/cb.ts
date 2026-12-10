// r13-opening: the CB radio in the truck. With no town (owner, round 13), people reach you by radio, notes and the
// phone: Gérard calls on the CB on the drive in. A line is his voice (src/audio/voice, from the dash, under static)
// with a subtitle naming him; static and a squelch around each over.
//
//   await cb.open(game, truck.root)            the squelch, the hiss comes up (from the dash)
//   await cb.say(game, 'gerard', 'Gérard · CB', 'Ray\'s truck, this is Pruneau...')   resolves when the line is said
//   cb.close(game)                             the squelch tail; quiet
//   cb.cut(game)                               interference: a loud squelch, then the set is dead
import * as THREE from 'three';
import type { Game } from '../game';
import { cue, type Handle } from './sfx';
import { cineUI } from './overlay';
import { currentScene } from './scene';

type Line = { stop?(fade?: number): void; done?: Promise<unknown> };
type VoiceMod = { voice?: { say?(who: string, text: string, o?: { at?: THREE.Object3D | THREE.Vector3 | null; volume?: number; close?: boolean; maxDur?: number }): Line } };
let voiceMod: Promise<VoiceMod | null> | null = null;
let bed: Handle | null = null;
let src: THREE.Object3D | null = null;
let line: Line | null = null;
let gen = 0;

const wait = (s: number): Promise<void> => new Promise((r) => setTimeout(r, s * 1000));
/** where the set is: the cab's dash (or your head when there is no truck) */
function at(): THREE.Vector3 | null {
  if (!src) return null;
  src.updateWorldMatrix(true, false);
  return new THREE.Vector3(-0.25, 1.35, 0.9).applyMatrix4(src.matrixWorld);
}

export const cb = {
  /** the squelch and the hiss come up */
  async open(_g: Game, truck: THREE.Object3D | null): Promise<void> {
    src = truck;
    gen++;
    bed?.stop(0.1);
    bed = cue.static(at(), 0.7, true);
    cineUI.open();
    await wait(0.6);
  },
  /** one over: his voice from the set under the hiss, a subtitle naming him; resolves when he's said it */
  async say(_g: Game, who: string, label: string, text: string): Promise<void> {
    const my = gen;
    const secs = Math.max(2.6, text.split(/\s+/).length * 0.36 + 1.1);
    cineUI.open();
    cineUI.subtitle(text, label, secs + 0.4);
    bed?.set(0.55);
    try {
      voiceMod ??= import('../../audio/voice').then((m) => m as unknown as VoiceMod).catch(() => null);
      const m = await voiceMod;
      if (my === gen) line = m?.voice?.say?.(who, text, { at: at(), volume: 0.8, close: true, maxDur: secs }) ?? null;
    } catch (e) { console.warn('[cb] voice', e); }
    await wait(secs);
    if (my !== gen) return;
    bed?.set(1);
    // the squelch between overs
    const p = at();
    const tail = cue.static(p, 0.45, true); setTimeout(() => tail.stop(0.1), 180);
  },
  /** interference: the over breaks up into a loud squelch and the set goes dead */
  cut(_g: Game): void {
    gen++;
    line?.stop?.(0.05); line = null;
    const p = at();
    bed?.set(4, 0.08);
    const b = cue.static(p, 1.1, true);
    setTimeout(() => { b.stop(0.4); bed?.stop(0.6); bed = null; }, 650);
    cineUI.subtitle('—kkhhh—', 'Gérard · CB', 1.2);
    setTimeout(() => { if (!currentScene()) cineUI.close(); }, 1300);
  },
  /** the set goes quiet */
  close(_g: Game): void {
    gen++;
    line?.stop?.(0.2); line = null;
    bed?.stop(0.3); bed = null;
    if (!currentScene()) cineUI.close();
  },
};
