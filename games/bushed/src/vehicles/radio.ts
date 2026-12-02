// The pickup's dash radio: a real little FM set. Turn it on with the left knob (scroll for volume), tune with the
// right one; between stations it's static, close to one the signal fades in through the hiss.
//   88.9  Radio Boréal      the Kettle Lake Waltz, the old-time version (src/audio/music, the score's own buffer)
//   92.7  (night only)      a numbers station: tones, then a woman counting in French. Nobody knows whose.
//   98.1  CKLK              Kettle Lake's community station: Rémi's road report by day, Odile's After Dark at night
//   101.5 Fiddle & Reel     the campfire tune
//   106.1 the forecast      a weather loop, read by somebody who has read it ten thousand times
// Everything plays through a small speaker chain (band-pass, a little drive) from the dash, so it sounds like a
// radio in a cab and the cab's walls muffle it outside. Talk lines are spoken (src/audio/voice) with subtitles.
import * as THREE from 'three';
import { audio } from '../audio/audio';
import { hud } from '../ui/hud';
import { music } from '../audio/music';
import { voice, type VoiceLine } from '../audio/voice';
import type { Truck } from './truck';

interface Station { f: number; name: string; kind: 'music' | 'talk' | 'numbers'; song?: 'theme' | 'campfire'; night?: boolean; lines?: (hour: number) => [string, string][] }

const CKLK_DAY: [string, string][] = [
  ['Rémi', 'CKLK ninety-eight point one, Kettle Lake. Road report: the 11 is graded as far as the Rang 6 turn-off. Washboard after that. Slow down at the culvert.'],
  ['Rémi', 'Pruneau\'s has bar oil, two-stroke and the good jerky. Gérard says the log scale is honest. Gérard says a lot of things.'],
  ['Rémi', 'Lost: one canoe paddle, green, near the narrows. Found: one canoe paddle, green, in Doug\'s truck. Doug.'],
  ['Rémi', 'Log trucks on the bush road all week. They do not brake for you. Pull right over and wave.'],
  ['Rémi', 'Weather: high of eleven, wind from the northwest, frost in the hollows tonight. Bring the dog in. Bring the cat in. Bring Doug in.'],
  ['Rémi', 'The record player is broken again, so here is me, humming.'],
];
const CKLK_NIGHT: [string, string][] = [
  ['Odile', 'After Dark, on CKLK. If you\'re driving the bush road tonight, keep your high beams on and your windows up.'],
  ['Odile', 'A caller says there\'s a tall man in a plaid coat walking the ditch by kilometre forty. Don\'t stop for him. He doesn\'t want a ride.'],
  ['Odile', 'If the engine dies by the swamp, stay in the truck. Honk twice. Something out there likes the horn. It leaves after.'],
  ['Odile', 'It\'s cold and it\'s late and the coffee is gone. The phones are open anyway. Go ahead, you\'re on.'],
];
const FORECAST: [string, string][] = [
  ['forecast', 'Kettle Lake and the north shore. Tonight: clear. Low minus two. Patchy fog in the low ground.'],
  ['forecast', 'Tomorrow: a mix of sun and cloud. High twelve. Wind northwest twenty kilometres an hour.'],
  ['forecast', 'Outlook: showers. Frost advisory for the bush roads after midnight. End of forecast. Repeating.'],
];

const STATIONS: Station[] = [
  { f: 88.9, name: 'Radio Boréal', kind: 'music', song: 'theme' },
  { f: 92.7, name: '', kind: 'numbers', night: true },
  { f: 98.1, name: 'CKLK', kind: 'talk', lines: (h) => (h >= 21 || h < 2 ? CKLK_NIGHT : CKLK_DAY) },
  { f: 101.5, name: 'Fiddle & Reel', kind: 'music', song: 'campfire' },
  { f: 106.1, name: 'the forecast', kind: 'talk', lines: () => FORECAST },
];
const WIDTH = 0.32;
const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);

export class TruckRadio {
  on = false;
  freq = 98.1;
  volume = 0.55;
  /** the station you're on (signal > 0.5), '' between */
  stationName = '';
  private ctx: AudioContext | null = null;
  private out: GainNode | null = null;
  private pan: PannerNode | null = null;
  private stat: GainNode | null = null;
  private songs = new Map<string, { src: AudioBufferSourceNode; g: GainNode }>();
  private beep: { osc: OscillatorNode; g: GainNode } | null = null;
  private line: VoiceLine | null = null;
  private lineIdx = new Map<number, number>();
  private nextLine = 0;
  private numT = 0;
  private wasOn = false;
  readonly at = new THREE.Object3D();
  hour = 12;

  constructor(private t: Truck) {
    this.at.position.set(0, 0.99, 0.82);
    t.sprung.add(this.at);
  }

  toggle(): void { this.on = !this.on; if (this.on) this.nextLine = 0.8; else this.stopLine(); }
  nudgeVolume(d: number): void { this.volume = clamp(this.volume + d, 0, 1); }
  tune(d: number): void { this.freq = clamp(Math.round((this.freq + d) * 100) / 100, 88, 108); }

  private init(): boolean {
    if (this.ctx) return true;
    const ctx = audio.ctx, bus = audio.buses.sfx;
    if (!ctx || !bus) return false;
    this.ctx = ctx;
    // the speaker: a band-pass, a soft clip, the volume, then out of the dash
    const hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 260;
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 4200;
    const sh = ctx.createWaveShaper();
    const curve = new Float32Array(256);
    for (let i = 0; i < 256; i++) { const x = (i / 255) * 2 - 1; curve[i] = Math.tanh(x * 1.8) / Math.tanh(1.8); }
    sh.curve = curve;
    this.out = ctx.createGain(); this.out.gain.value = 0;
    this.pan = ctx.createPanner();
    this.pan.panningModel = 'HRTF'; this.pan.distanceModel = 'inverse'; this.pan.refDistance = 0.8; this.pan.rolloffFactor = 1.6;
    hp.connect(lp).connect(sh).connect(this.out).connect(this.pan).connect(bus);
    this.input = hp;
    // static: a looped crackling hiss
    const len = ctx.sampleRate * 2, buf = ctx.createBuffer(1, len, ctx.sampleRate), d = buf.getChannelData(0);
    let b = 0;
    for (let i = 0; i < len; i++) { const w = Math.random() * 2 - 1; b = 0.9 * b + 0.1 * w; d[i] = w * 0.35 + b * 1.4 + (Math.random() < 0.0008 ? (Math.random() - 0.5) * 3 : 0); }
    const src = ctx.createBufferSource(); src.buffer = buf; src.loop = true;
    this.stat = ctx.createGain(); this.stat.gain.value = 0;
    src.connect(this.stat).connect(hp);
    src.start();
    return true;
  }
  private input: AudioNode | null = null;

  /** signal strength of a station at the dial's frequency */
  private signal(s: Station): number {
    if (s.night && !(this.hour >= 22 || this.hour < 4)) return 0;
    const d = Math.abs(this.freq - s.f) / WIDTH;
    return d >= 1 ? 0 : (1 - d) * (1 - d) * (3 - 2 * (1 - d)) / 1;
  }

  private song(name: 'theme' | 'campfire', gain: number): void {
    const ctx = this.ctx!;
    let s = this.songs.get(name);
    if (!s && gain > 0.01) {
      const g = ctx.createGain(); g.gain.value = 0; g.connect(this.input!);
      const entry = { src: null as unknown as AudioBufferSourceNode, g };
      this.songs.set(name, entry);
      void music.prepare(name).then((buf) => {
        if (!buf || this.songs.get(name) !== entry) return;
        const src = ctx.createBufferSource(); src.buffer = buf; src.loop = true;
        src.connect(g); src.start(ctx.currentTime + 0.02, Math.random() * buf.duration * 0.8);
        entry.src = src;
      });
      s = entry;
    }
    if (s) s.g.gain.setTargetAtTime(gain * 0.9, ctx.currentTime, 0.08);
  }

  private stopLine(): void { this.line?.stop(0.2); this.line = null; }

  update(dt: number, hour: number, listenerInside: boolean): void {
    this.hour = hour;
    // which station the dial sits on (the cab shows it even before the audio is unlocked)
    let best: Station | null = null, bs = 0;
    for (const s of STATIONS) { const k = this.signal(s); if (k > bs) { bs = k; best = s; } }
    const powered = this.on && (this.t.running || this.t.cab?.keyPos !== 0);
    this.stationName = powered && bs > 0.5 && best ? (best.name || '?') : '';
    if (!this.init()) return;
    const ctx = this.ctx!;
    this.at.getWorldPosition(_p);
    this.pan!.positionX.value = _p.x; this.pan!.positionY.value = _p.y; this.pan!.positionZ.value = _p.z;
    const on = this.on && (this.t.running || this.t.cab?.keyPos !== 0);
    const muffle = listenerInside ? 1 : 0.35;
    this.out!.gain.setTargetAtTime(on ? this.volume * 0.5 * muffle : 0, ctx.currentTime, 0.06);
    if (!on) {
      if (this.wasOn) { for (const s of this.songs.values()) { try { s.src?.stop(); } catch { /* */ } s.g.disconnect(); } this.songs.clear(); this.stopLine(); this.beepOff(); }
      this.wasOn = false;
      return;
    }
    this.wasOn = true;
    // static fills the gaps, a whisper of it under a strong station
    this.stat!.gain.setTargetAtTime(0.05 + (1 - bs) * 0.5, ctx.currentTime, 0.05);
    for (const s of STATIONS) if (s.kind === 'music') this.song(s.song!, this.signal(s));
    // the numbers: tones and counting
    const num = STATIONS[1], ns = this.signal(num);
    if (ns > 0.1) {
      this.numT -= dt;
      if (this.numT <= 0) {
        this.numT = 3.2;
        this.tone(880, 0.25 * ns); setTimeout(() => this.tone(660, 0.25 * ns), 400);
        if (ns > 0.6) {
          const words = ['un', 'deux', 'trois', 'quatre', 'cinq', 'six', 'sept', 'huit', 'neuf'];
          const n = `${words[(Math.random() * 9) | 0]}... ${words[(Math.random() * 9) | 0]}... ${words[(Math.random() * 9) | 0]}...`;
          this.stopLine();
          this.line = voice.say('numbers', n, { at: this.at, volume: 0.55 * this.volume });
          hud.say(`<i>92.7: "${n}"</i>`, 3);
        }
      }
    } else this.beepOff();
    // talk: the next line when the last is done, only while the signal holds
    const talk = best && best.kind === 'talk' && bs > 0.55 ? best : null;
    if (!talk) { if (this.line && !(best?.kind === 'numbers')) this.stopLine(); this.nextLine = Math.min(this.nextLine, 0.6); return; }
    this.nextLine -= dt;
    if (this.nextLine <= 0 && (!this.line || !this.line.speaking)) {
      const lines = talk.lines!(hour);
      const i = this.lineIdx.get(talk.f) ?? 0;
      this.lineIdx.set(talk.f, i + 1);
      const [who, text] = lines[i % lines.length];
      this.line = voice.say(who === 'forecast' ? 'forecast' : who.toLowerCase(), text, { at: this.at, volume: 0.6 * this.volume, maxDur: 9 });
      hud.say(`<b>${talk.f} ${talk.name}:</b> ${text}`, Math.min(9, 2.6 + text.split(/\s+/).length * 0.3));
      this.nextLine = 2.5 + Math.min(9, 2.6 + text.split(/\s+/).length * 0.3);
    }
  }

  private tone(f: number, g: number): void {
    const ctx = this.ctx!;
    const osc = ctx.createOscillator(); osc.type = 'sine'; osc.frequency.value = f;
    const gg = ctx.createGain(); gg.gain.value = 0;
    gg.gain.setTargetAtTime(g, ctx.currentTime, 0.01); gg.gain.setTargetAtTime(0, ctx.currentTime + 0.3, 0.03);
    osc.connect(gg).connect(this.input!); osc.start(); osc.stop(ctx.currentTime + 0.5);
    osc.onended = () => { osc.disconnect(); gg.disconnect(); };
  }
  private beepOff(): void { void this.beep; }
}
const _p = new THREE.Vector3();
