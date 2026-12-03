// r8b-story: the diegetic UI. The words leave the glass and become things: a paper slip that slides up at the edge
// of the view with the objective in ink and tucks away again (thoughts and notes too, as scrawls on slips), and a
// small card tag on a string hung at what you can use (the prompt). The pause menu is the field notebook
// (./notebook.ts). Everything lives in the viewmodel scene (drawn over the world, never fogged or occluded), placed
// where the world point lands on screen, so it reads like paper held up in front of you.
//
//   installDiegetic(game)        once (idempotent): slips + tag into game.view, hooks objectiveUI and floatText
//   diegetic.slip(text, kind)    a slip by hand ('objective' | 'step' | 'done' | 'toast' | 'thought' | 'note')
//   ?flatui                      the old flat words instead (a test switch)
import * as THREE from 'three';
import { floatText } from '../float';
import { objectiveUI } from '../objective';
import { uiPrefs } from '../type';
import { input } from '../../core/input';
import { INK, INK_2, RED, Wob, face, paper, ink, inkWrap, hand } from './ink';

export type SlipKind = 'objective' | 'step' | 'done' | 'toast' | 'thought' | 'note';
const smooth = (t: number) => t * t * (3 - 2 * t);
const clamp01 = (t: number) => (t < 0 ? 0 : t > 1 ? 1 : t);

// ---------------------------------------------------------------------------------------------- slips
const SW = 0.13, SH = 0.055, CW = 720, CH = 304;
interface Slip { mesh: THREE.Mesh; c: HTMLCanvasElement; tex: THREE.CanvasTexture; t: number; dur: number; on: boolean; y: number; rot: number; seed: number; kind: SlipKind }

export class Slips {
  readonly group = new THREE.Group();
  private pool: Slip[] = [];
  private queue: { text: string; kind: SlipKind; kicker: string; dur: number }[] = [];
  private live: Slip[] = [];
  private seed = 1;

  constructor() {
    this.group.name = 'diegetic-slips';
    for (let i = 0; i < 4; i++) {
      const c = document.createElement('canvas'); c.width = CW; c.height = CH;
      const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4; tex.userData.keepSmooth = true;
      const m = new THREE.Mesh(new THREE.PlaneGeometry(SW, SH, 6, 1), new THREE.MeshStandardMaterial({ map: tex, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: 0.34, roughness: 0.95, transparent: true, alphaTest: 0.4, depthTest: false, depthWrite: false }));
      // a slight curl along its length
      const p = m.geometry.attributes.position as THREE.BufferAttribute;
      for (let k = 0; k < p.count; k++) { const x = p.getX(k) / (SW / 2); p.setZ(k, -0.0025 * x * x); }
      m.geometry.computeVertexNormals();
      m.renderOrder = 20; m.visible = false; m.frustumCulled = false;
      this.group.add(m);
      this.pool.push({ mesh: m, c, tex, t: 0, dur: 0, on: false, y: 0, rot: 0, seed: 0, kind: 'note' });
    }
  }

  push(text: string, kind: SlipKind, kicker = '', dur = 5): void {
    text = text.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
    if (!text) return;
    if (this.queue.some((q) => q.text === text) || this.live.some((s) => s.on && s.mesh.userData.text === text)) return;
    this.queue.push({ text, kind, kicker, dur });
    if (this.queue.length > 6) this.queue.shift();
  }

  private paint(s: Slip, text: string, kind: SlipKind, kicker: string): void {
    const g = s.c.getContext('2d')!;
    g.clearRect(0, 0, CW, CH);
    const W = new Wob(s.seed);
    // torn paper: a ragged outline, the ground clipped into it
    g.save();
    g.beginPath();
    const top = 14, bot = CH - 14, l = 10, r = CW - 10;
    g.moveTo(l, top + W.n(4));
    for (let x = l; x <= r; x += 18) g.lineTo(x, top + W.n(3));
    for (let y = top; y <= bot; y += 14) g.lineTo(r + W.n(kind === 'thought' ? 7 : 3), y);
    for (let x = r; x >= l; x -= 12) g.lineTo(x, bot + W.n(6));
    for (let y = bot; y >= top; y -= 16) g.lineTo(l + W.n(2), y);
    g.closePath(); g.clip();
    paper(g, 0, 0, CW, CH, s.seed, { rule: kind === 'thought' ? 0 : 46, y0: 96, tint: kind === 'toast' ? '#e2d6b6' : kind === 'thought' ? '#e8e0c9' : '#e6dbc1' });
    g.restore();
    // a strip of old tape on objective slips
    if (kind === 'objective' || kind === 'done' || kind === 'step') { g.save(); g.translate(CW * 0.5, 16); g.rotate(W.n(0.06)); g.fillStyle = 'rgba(214,204,170,.75)'; g.fillRect(-70, -16, 140, 34); g.fillStyle = 'rgba(255,255,255,.12)'; g.fillRect(-70, -16, 140, 6); g.restore(); }
    const x = 44;
    // fit: shrink until it takes three lines at most; then the block sits in the middle of the slip
    let px = kind === 'thought' ? 54 : 52;
    const maxW = CW - 96;
    const lines = (p: number) => { g.font = face(p, kind === 'objective' ? 600 : 500, kind === 'thought'); let n = 1, w = 0; for (const word of text.split(' ')) { const ww = g.measureText(word + ' ').width; if (w + ww > maxW && w > 0) { n++; w = ww; } else w += ww; } return n; };
    while (px > 28 && lines(px) > 3) px -= 2;
    const lh = px * 1.1, n = Math.min(3, lines(px));
    let y = Math.max(26, (CH - ((kicker ? 44 : 0) + (n - 1) * lh + px * 0.78)) / 2 + 6);
    if (kicker) { ink(g, kicker.toUpperCase(), x, y + 20, 26, { color: RED, weight: 600, max: CW - 100 }); hand(g, x, y + 30, x + 80, y + 28, { color: RED, width: 2, seed: s.seed }); y += 44; }
    y += px * 0.78;
    const end = inkWrap(g, text, x, y, px, maxW, lh, { weight: kind === 'objective' ? 600 : 500, italic: kind === 'thought', color: kind === 'done' ? INK_2 : INK, maxLines: 3 });
    if (kind === 'done') { g.font = face(px, 500); hand(g, x - 4, y - px * 0.32, x + Math.min(maxW, g.measureText(text).width) + 6, y - px * 0.36, { color: 'rgba(36,25,19,.8)', width: 3, seed: s.seed + 2, wob: 2 }); }
    if (kind === 'step') { g.save(); g.strokeStyle = RED; g.lineWidth = 5; g.lineCap = 'round'; g.beginPath(); g.moveTo(CW - 90, end - 70); g.lineTo(CW - 72, end - 48); g.lineTo(CW - 38, end - 98); g.stroke(); g.restore(); }
    void INK;
    s.tex.needsUpdate = true;
    s.mesh.userData.text = text;
  }

  update(dt: number, cam: THREE.PerspectiveCamera, show: boolean): void {
    // the next slip comes up when there is room (two at a time)
    let onCount = 0;
    for (const s of this.live) if (s.on) onCount++;
    if (show && this.queue.length && onCount < 2) {
      const s = this.pool.find((p) => !p.mesh.visible);
      if (s) {
        const q = this.queue.shift()!;
        s.seed = ++this.seed * 7; s.kind = q.kind; s.t = 0; s.dur = q.dur; s.on = true; s.rot = new Wob(s.seed).n(0.06);
        this.paint(s, q.text, q.kind, q.kicker);
        s.mesh.visible = true;
        this.live.push(s);
      }
    }
    // the view's left edge at the slips' depth
    const z = -0.3, halfH = Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2) * -z, halfW = halfH * cam.aspect;
    let slot = 0;
    for (let i = this.live.length - 1; i >= 0; i--) {
      const s = this.live[i];
      s.t += dt;
      if (s.on && (s.t >= s.dur || !show)) { s.on = false; s.t = Math.max(s.t, s.dur); }
      const rise = smooth(clamp01(s.t / 0.55)), out = s.on ? 0 : smooth(clamp01((s.t - s.dur) / 0.6));
      const targetY = -halfH + SH * 0.74 + slot * (SH * 1.02);
      s.y += (targetY - s.y) * Math.min(1, dt * 8);
      const yy = THREE.MathUtils.lerp(-halfH - SH, s.y, rise) - out * (SH * 1.6 + slot * SH);
      const xx = -halfW + SW * 0.58 + Math.sin(s.seed) * 0.004;
      s.mesh.position.set(xx, yy, z);
      s.mesh.rotation.set(-0.12 * (1 - rise) + 0.04, 0.12, s.rot - 0.25 * (1 - rise) + out * 0.2);
      (s.mesh.material as THREE.MeshStandardMaterial).opacity = 1;
      if (s.on) slot++;
      if (!s.on && out >= 1) { s.mesh.visible = false; this.live.splice(i, 1); }
    }
  }
  /** shader warm-up: the idle slips drawable for one compile call */
  warmParts(on: boolean): void { for (const p of this.pool) if (!this.live.includes(p)) p.mesh.visible = on; }
  /** what is up (tests) */
  get showing(): string[] { return this.live.filter((s) => s.on).map((s) => s.mesh.userData.text as string); }
}

// ---------------------------------------------------------------------------------------------- the prompt tag
const TW = 0.1, TH = 0.0456, TCW = 640, TCH = 292;
export class Tag {
  readonly group = new THREE.Group();
  private card: THREE.Mesh;
  private string: THREE.Line;
  private c = document.createElement('canvas');
  private tex: THREE.CanvasTexture;
  private text = '';
  private shown = '';
  private at = new THREE.Vector3();
  private has = false;
  private a = 0;
  private swing = 0; private swingV = 0;
  private lastX = 0; private first = true;
  private v = new THREE.Vector3();
  private v2 = new THREE.Vector3();

  constructor() {
    this.c.width = TCW; this.c.height = TCH;
    this.tex = new THREE.CanvasTexture(this.c); this.tex.colorSpace = THREE.SRGBColorSpace; this.tex.anisotropy = 4; this.tex.userData.keepSmooth = true;
    const geo = new THREE.PlaneGeometry(TW, TH, 4, 1); geo.translate(0, -TH / 2, 0);
    this.card = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: this.tex, emissive: 0xffffff, emissiveMap: this.tex, emissiveIntensity: 0.42, roughness: 0.95, transparent: true, alphaTest: 0.4, depthTest: false, depthWrite: false, side: THREE.DoubleSide }));
    this.card.renderOrder = 21;
    const sg = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, -0.01, 0)]);
    this.string = new THREE.Line(sg, new THREE.LineBasicMaterial({ color: 0xd8ccb0, transparent: true, opacity: 0.85, depthTest: false }));
    this.string.renderOrder = 21;
    this.group.add(this.card, this.string);
    this.group.visible = false;
    this.group.name = 'diegetic-tag';
  }

  set(text: string, at: THREE.Vector3 | null): void {
    this.text = text && at ? text : '';
    if (at) { this.at.copy(at); this.has = true; } else this.has = false;
  }

  private paint(text: string): void {
    const g = this.c.getContext('2d')!;
    g.clearRect(0, 0, TCW, TCH);
    const W = new Wob(text.length * 13 + 5);
    // a manila card with a clipped corner and a reinforced hole
    g.save();
    g.beginPath(); g.moveTo(70, 10); g.lineTo(TCW - 14, 10); g.lineTo(TCW - 14, TCH - 12); g.lineTo(70, TCH - 12); g.lineTo(12, TCH / 2 + 60); g.lineTo(12, TCH / 2 - 60); g.closePath(); g.clip();
    paper(g, 0, 0, TCW, TCH, text.length + 3, { tint: '#dccb9e' });
    g.restore();
    g.strokeStyle = 'rgba(70,50,26,.45)'; g.lineWidth = 3; g.beginPath(); g.moveTo(70, 10); g.lineTo(TCW - 14, 10); g.lineTo(TCW - 14, TCH - 12); g.lineTo(70, TCH - 12); g.lineTo(12, TCH / 2 + 60); g.lineTo(12, TCH / 2 - 60); g.closePath(); g.stroke();
    g.fillStyle = '#b9a877'; g.beginPath(); g.arc(50, TCH / 2, 24, 0, Math.PI * 2); g.fill();
    g.globalCompositeOperation = 'destination-out'; g.beginPath(); g.arc(50, TCH / 2, 10, 0, Math.PI * 2); g.fill(); g.globalCompositeOperation = 'source-over';
    // the words: the key in an inked ring, then the deed; a second line for the other button
    const parts = text.split(/\s+·\s+/);
    const keyed = (s: string, def: string): [string, string] => {
      const m = /^(LMB|RMB|E|F|Q|R|Tab|Space|Hold E|Click)\s+(.*)$/i.exec(s);
      const k = m ? m[1].toUpperCase().replace('HOLD E', 'Hold E') : def;
      const rest = m ? m[2] : s;
      return [k, rest.charAt(0).toUpperCase() + rest.slice(1)];
    };
    let y = parts.length > 1 ? 132 : 172;
    parts.slice(0, 2).forEach((p, i) => {
      const [k, rest] = keyed(p, i ? 'RMB' : 'E');
      const kx = 112, px = i ? 44 : 58;
      g.font = face(px * 0.62, 700); const kw = Math.max(40, g.measureText(k).width + 22);
      g.strokeStyle = i ? 'rgba(36,25,19,.55)' : RED; g.lineWidth = 3.4;
      g.beginPath(); g.ellipse(kx + kw / 2, y - px * 0.34, kw / 2 + 2, px * 0.5, W.n(0.08), 0, Math.PI * 2); g.stroke();
      ink(g, k, kx + kw / 2, y - px * 0.13, px * 0.62, { weight: 700, align: 'center', color: i ? INK_2 : INK });
      ink(g, rest, kx + kw + 22, y, px, { weight: i ? 500 : 600, color: i ? INK_2 : INK, max: TCW - (kx + kw + 22) - 34 });
      y += 86;
    });
    this.tex.needsUpdate = true;
  }

  update(dt: number, world: THREE.Camera, cam: THREE.PerspectiveCamera, show: boolean): void {
    const want = show && !!this.text && this.has ? 1 : 0;
    if (want && this.text !== this.shown) { if (this.a < 0.05 || !this.shown) { this.paint(this.text); this.shown = this.text; } }
    this.a += ((want && this.text === this.shown ? 1 : 0) - this.a) * Math.min(1, dt * (want ? 12 : 16));
    if (!want && this.a < 0.04 && this.shown) this.shown = '';
    this.group.visible = this.a > 0.02;
    if (!this.group.visible) { this.first = true; return; }
    // where the thing is on screen -> a point at hand depth in the view scene
    this.v.copy(this.at).project(world);
    const ok = this.v.z < 1;
    const nx = THREE.MathUtils.clamp(this.v.x, -0.85, 0.85), ny = THREE.MathUtils.clamp(this.v.y, -0.6, 0.7);
    const d = world.position.distanceTo(this.at);
    const depth = 0.34;
    this.v2.set(nx, ny, 0.5).unproject(cam).normalize();
    this.v2.multiplyScalar(depth / Math.max(0.2, -this.v2.z));
    // the string hangs from just right of the point; the card swings on it as you turn
    const sx = this.v2.x + 0.008, sy = this.v2.y + 0.004;
    const vx = this.first ? 0 : (sx - this.lastX) / Math.max(dt, 1e-3);
    this.first = false; this.lastX = sx;
    this.swingV += (-this.swing * 60 - this.swingV * 4.5 - vx * 30) * dt;
    this.swing = THREE.MathUtils.clamp(this.swing + this.swingV * dt, -0.6, 0.6);
    const k = THREE.MathUtils.clamp(1.8 / Math.max(0.5, d), 0.75, 1.1) * (0.9 + 0.1 * this.a);
    this.group.position.set(sx, sy, -depth);
    this.group.scale.setScalar(k);
    const len = 0.012;
    this.card.position.set(Math.sin(this.swing) * len + 0.001, -Math.cos(this.swing) * len, 0);
    this.card.rotation.set(0, -0.18, this.swing * 0.7 + 0.04 + (1 - this.a) * 0.3);
    const p = this.string.geometry.attributes.position as THREE.BufferAttribute;
    p.setXYZ(1, this.card.position.x, this.card.position.y, 0); p.needsUpdate = true;
    // its left end (the hole) hangs from the string: shift the card so the hole is at the string's end
    this.card.position.x += TW * 0.42 * Math.cos(this.card.rotation.z) - TW * 0.05;
    this.card.position.y += TW * 0.42 * Math.sin(this.card.rotation.z) + TH / 2 - TH * 0.02;
    (this.card.material as THREE.MeshStandardMaterial).opacity = this.a;
    (this.string.material as THREE.LineBasicMaterial).opacity = 0.85 * this.a;
    this.group.visible = ok || this.a > 0.02;
  }
}

// ---------------------------------------------------------------------------------------------- speech notes
// What people say in the world: a small torn note of paper by the speaker, their name in red capitals and the words
// in ink (no text on a dark blur). One note per speaker (a new line replaces the old); two speakers' notes never
// overlap: they stack, the lower one under the higher.
const NW = 0.118, NH = 0.067, NCW = 720, NCH = 410;
type SpeechAt = THREE.Object3D | THREE.Vector3 | null;
interface Note { mesh: THREE.Mesh; c: HTMLCanvasElement; tex: THREE.CanvasTexture; at: SpeechAt; lift: number; t: number; dur: number; on: boolean; a: number; used: number; seed: number; rot: number; nx: number; ny: number; ok: boolean }
const byHeight = (p: Note, q: Note) => q.ny - p.ny;
export class SpeechNotes {
  readonly group = new THREE.Group();
  private pool: Note[] = [];
  private seed = 3;
  private readonly v = new THREE.Vector3();
  private readonly order: Note[] = [];
  constructor() {
    this.group.name = 'diegetic-speech';
    for (let i = 0; i < 4; i++) {
      const c = document.createElement('canvas'); c.width = NCW; c.height = NCH;
      const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4; tex.userData.keepSmooth = true;
      const geo = new THREE.PlaneGeometry(NW, NH); geo.translate(0, -NH / 2, 0); // hangs from its top edge
      const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: tex, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: 0.4, roughness: 0.95, transparent: true, alphaTest: 0.4, depthTest: false, depthWrite: false }));
      m.renderOrder = 20; m.visible = false; m.frustumCulled = false;
      this.group.add(m);
      this.pool.push({ mesh: m, c, tex, at: null, lift: 0.42, t: 0, dur: 0, on: false, a: 0, used: 1, seed: 0, rot: 0, nx: 0, ny: 0, ok: false });
    }
  }
  say(text: string, who: string, at: SpeechAt, dur: number, lift: number): void {
    let n: Note | undefined;
    for (const p of this.pool) if (p.on && p.at === at) n = p;
    if (!n) for (const p of this.pool) if (!p.mesh.visible) { n = p; break; }
    if (!n) { n = this.pool[0]; for (const p of this.pool) if (p.t > n.t) n = p; }
    n.seed = ++this.seed * 11; n.rot = new Wob(n.seed).n(0.04); n.at = at; n.lift = lift; n.t = 0; n.dur = dur; n.on = true; n.mesh.visible = true;
    this.paint(n, text, who);
  }
  private paint(n: Note, text: string, who: string): void {
    const g = n.c.getContext('2d')!;
    g.clearRect(0, 0, NCW, NCH);
    const x = 38, maxW = NCW - 80;
    let px = 50;
    const lines = (p: number) => { g.font = face(p, 600); let k = 1, w = 0; for (const word of text.split(' ')) { const ww = g.measureText(word + ' ').width; if (w + ww > maxW && w > 0) { k++; w = ww; } else w += ww; } return k; };
    while (px > 28 && lines(px) > 4) px -= 2;
    const k = Math.min(4, lines(px)), lh = px * 1.12;
    const top = 16, head = who ? 50 : 10;
    const h = Math.min(NCH - 18, top + head + 18 + k * lh + 12);
    n.used = (h + 18) / NCH;
    const W = new Wob(n.seed);
    g.save(); g.beginPath();
    const l = 10, r = NCW - 10, b = h;
    g.moveTo(l, top + W.n(3));
    for (let xx = l; xx <= r; xx += 18) g.lineTo(xx, top + W.n(3));
    for (let yy = top; yy <= b; yy += 14) g.lineTo(r + W.n(3), yy);
    for (let xx = r; xx >= l; xx -= 12) g.lineTo(xx, b + W.n(6));
    for (let yy = b; yy >= top; yy -= 16) g.lineTo(l + W.n(2), yy);
    g.closePath(); g.clip();
    paper(g, 0, 0, NCW, NCH, n.seed, { tint: '#e4d8bc' });
    g.restore();
    let y = top + 10;
    if (who) { ink(g, who.toUpperCase(), x, y + 32, 34, { color: RED, weight: 700, max: maxW }); hand(g, x, y + 42, x + 90, y + 40, { color: RED, width: 2, seed: n.seed }); y += head; }
    inkWrap(g, text, x, y + px * 0.95, px, maxW, lh, { weight: 600, maxLines: 4 });
    n.tex.needsUpdate = true;
  }
  update(dt: number, world: THREE.Camera, cam: THREE.PerspectiveCamera, show: boolean): void {
    const depth = 0.36;
    const halfH = Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2) * depth, halfW = halfH * cam.aspect;
    // where each speaker is on screen (ndc), then stacked so no two notes overlap
    this.order.length = 0;
    for (const n of this.pool) {
      if (!n.mesh.visible) continue;
      n.t += dt;
      if (n.on && n.t >= n.dur) n.on = false;
      n.a += ((n.on && show ? 1 : 0) - n.a) * Math.min(1, dt * (n.on && show ? 10 : 7));
      if (!n.on && n.a < 0.02) { n.mesh.visible = false; continue; }
      if (n.at instanceof THREE.Vector3) this.v.copy(n.at); else if (n.at) n.at.getWorldPosition(this.v); else this.v.set(0, 0, 0);
      this.v.y += n.lift;
      this.v.applyMatrix4(world.matrixWorldInverse);
      // a speaker behind you: the note waits at the edge on their side, not mirrored into the middle of the view
      n.ok = this.v.z < -0.2;
      if (!n.ok) { n.nx = this.v.x >= 0 ? 0.82 : -0.82; n.ny = 0.3; }
      else {
        this.v.applyMatrix4(world.projectionMatrix);
        n.nx = THREE.MathUtils.clamp(this.v.x, -0.82, 0.82); n.ny = THREE.MathUtils.clamp(this.v.y, -0.5, 0.86);
      }
      this.order.push(n);
    }
    this.order.sort(byHeight);
    const wN = (NW / halfW) * 1.04;
    for (let i = 0; i < this.order.length; i++) {
      const n = this.order[i];
      for (let j = 0; j < i; j++) {
        const m = this.order[j];
        const hM = ((NH * m.used) / halfH) * 1.06;
        if (Math.abs(n.nx - m.nx) < wN && n.ny > m.ny - hM) n.ny = m.ny - hM;
      }
      // the note hangs from its top edge: the top at the speaker's point
      n.mesh.position.set(n.nx * halfW, n.ny * halfH, -depth);
      n.mesh.rotation.set(0, 0, n.rot);
      (n.mesh.material as THREE.MeshStandardMaterial).opacity = n.a;
      n.mesh.visible = n.a > 0.02;
      n.mesh.scale.setScalar(0.96 + 0.04 * n.a);
    }
  }
}

// ---------------------------------------------------------------------------------------------- install
class Diegetic {
  readonly slips = new Slips();
  readonly tag = new Tag();
  readonly speech = new SpeechNotes(); // r8b-story
  /** shader warm-up (pause.ts): the slips and the tag drawable for one compile call, then hidden again */
  warmParts(on: boolean): void {
    this.slips.warmParts(on);
    for (const c of this.speech.group.children) c.visible = on ? true : false;
    if (on) { this.tagWas = this.tag.group.visible; this.tag.group.visible = true; } else this.tag.group.visible = this.tagWas;
  }
  private tagWas = false;
  get parts(): THREE.Object3D[] { return [this.slips.group, this.tag.group, this.speech.group]; }
  installed = false;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  private g: any = null;
  slip(text: string, kind: SlipKind = 'note', kicker = '', dur = 4.5): void { this.slips.push(text, kind, kicker, dur); }
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  install(g: any): void {
    if (this.installed || !g?.view) return;
    try { if (new URLSearchParams(location.search).has('flatui')) return; } catch { /* fine */ }
    this.installed = true; this.g = g;
    g.view.add(this.slips.group, this.tag.group, this.speech.group);
    // the objective: a slip comes up with it in ink when it changes; a ticked step and a finished one get theirs
    objectiveUI.onShow.push((o, what, step) => {
      if (what === 'new') this.slips.push(o.text, 'objective', o.kicker ?? 'New', 6.5);
      else if (what === 'tick' && step) this.slips.push(step, 'step', 'Done', 3.6);
      else if (what === 'done') this.slips.push(o.text, 'done', 'Finished', 3.6);
    });
    document.body.classList.add('ui-diegetic');
    const st = document.createElement('style'); st.id = 'diegetic-css';
    // the flat objective words go (the marker stays); they are kept in the DOM for the readers that look there
    st.textContent = 'body.ui-diegetic .bobj { visibility: hidden !important; }';
    document.head.appendChild(st);
    floatText.diegetic = {
      thought: (text, dur) => { this.slips.push(text, 'thought', '', Math.min(7, dur + 0.6)); return true; },
      toast: (text, _icon, dur) => { this.slips.push(text, 'toast', 'Noted', Math.min(6, dur + 0.5)); return true; },
      label: (text, at) => { this.tag.set(text, at); return true; },
      speech: (text, who, at, dur, lift) => { if (!at) return false; this.speech.say(text, who, at, dur, lift); return true; },
    };
    const up = (dt: number) => this.update(dt);
    g.updaters?.push(up);
    void uiPrefs;
  }
  private jT = 0;
  private peeking = false;
  private peekIn = -1;
  private update(dt: number): void {
    const g = this.g;
    if (!g) return;
    // hold J: the notebook at the notes (a tap still opens the Book; holding it puts the Book back and takes this out)
    const P = (globalThis as { __pause?: { peek(on: boolean): void; open: boolean } }).__pause;
    if (P && g.mode === 'walk' && input.held('KeyJ')) {
      this.jT += dt;
      // the Book the tap opened snaps shut first, then the notebook comes out of the coat
      if (this.jT > 0.42 && !this.peeking) { this.peeking = true; this.peekIn = g.journal?.open ? 0.35 : 0; if (g.journal?.open) g.journal.toggle(); }
      if (this.peeking && this.peekIn >= 0) { this.peekIn -= dt; if (this.peekIn < 0) P.peek(true); }
    } else {
      this.jT = 0;
      if (this.peeking) { this.peeking = false; P?.peek(false); }
    }
    const walk = g.mode === 'walk' || g.mode === 'drive';
    const cine = !!document.querySelector('.cine.is-box') || !!g.cutscene;
    // a conversation's close-up has its own subtitles: the notes, slips and the tag stand down
    const talk = document.body.classList.contains('talk-closeup');
    this.slips.update(dt, g.viewCam, walk && !cine && !talk);
    this.tag.update(dt, g.camera, g.viewCam, walk && !cine && !talk);
    this.speech.update(dt, g.camera, g.viewCam, walk && !cine && !talk);
  }
}
export const diegetic = new Diegetic();
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function installDiegetic(game: any): void { diegetic.install(game); }
