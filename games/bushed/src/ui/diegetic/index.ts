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
import { PAL, Rnd, pxCanvas, pxTexture, pxText, pxLines, pxWidth, pxLine, pxRect, pxPaper, pxSmall, crisp } from './pixink'; // r9-story: pixel art

export type SlipKind = 'objective' | 'step' | 'done' | 'toast' | 'thought' | 'note';
const smooth = (t: number) => t * t * (3 - 2 * t);
const clamp01 = (t: number) => (t < 0 ? 0 : t > 1 ? 1 : t);

// ---------------------------------------------------------------------------------------------- r9-story: pixels
// The slips, the tag and the speech notes are pixel art: canvases at their texel size, nearest-filtered, square to
// the eye and placed on whole render pixels, at the size where one texel is one pixel of the render target the view
// scene is drawn into (VIEW.h: its height, set every frame from the renderer). Words in Alagard 16 px.
const VIEW = { h: 360 };
/** metres per render pixel at a view depth (the view camera's fov) */
const texelAt = (cam: THREE.PerspectiveCamera, depth: number) => (2 * Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2) * depth) / Math.max(120, VIEW.h);
const snap = (v: number, t: number) => Math.round(v / t) * t;
function pxMat(tex: THREE.Texture): THREE.MeshBasicMaterial {
  // depth written (the view's squashed depth): the look's ink-outline pass then sees paper here, not the world behind it
  return new THREE.MeshBasicMaterial({ map: tex, color: 0xe8e4dc, transparent: false, alphaTest: 0.5, depthTest: false, depthWrite: true });
}
/** a torn paper ground in rows y0..y1 of a texel canvas: ragged top and right edges, foxed, the palette paper */
function tornPaper(g: CanvasRenderingContext2D, w: number, y0: number, y1: number, seed: number, tint: string): void {
  pxPaper(g, 0, y0, w, y1 - y0, seed, { tint, edge: 0.8 });
  const R = new Rnd(seed);
  for (let x = 0; x < w; x++) { const d = R.r() < 0.3 ? 1 + R.i(2) : 0; if (d) g.clearRect(x, y0, 1, d); }
  for (let y = y0; y < y1; y++) { const d = R.r() < 0.35 ? 1 + R.i(2) : 0; if (d) g.clearRect(w - d, y, d, 1); }
  for (let x = 0; x < w; x++) { const d = R.r() < 0.25 ? 1 : 0; if (d) g.clearRect(x, y1 - 1, 1, 1); }
}

// ---------------------------------------------------------------------------------------------- slips
// r9-story: small. A kicker in Alagard over the words in Micro 5 on a 96-texel slip; at most one objective-kind slip
// (objective, step, done) and one aside (thought, toast, note) at a time, a newer one taking the older one's place.
// The objective reads in full for 4 s, then folds to one short line until it goes.
const SCW = 156, SCH = 72, SPW = 96, FOLD_AT = 4;
interface Slip { mesh: THREE.Mesh; c: HTMLCanvasElement; tex: THREE.CanvasTexture; t: number; dur: number; on: boolean; y: number; rot: number; seed: number; kind: SlipKind; h: number; text: string; kicker: string; folded: boolean }
const slotOf = (k: SlipKind) => (k === 'objective' || k === 'step' || k === 'done' ? 0 : 1);

export class Slips {
  readonly group = new THREE.Group();
  private pool: Slip[] = [];
  private queue: { text: string; kind: SlipKind; kicker: string; dur: number }[] = [];
  private live: Slip[] = [];
  private seed = 1;

  constructor() {
    this.group.name = 'diegetic-slips';
    for (let i = 0; i < 4; i++) {
      const c = pxCanvas(SCW, SCH);
      const tex = pxTexture(c);
      const geo = new THREE.PlaneGeometry(1, 1); geo.translate(0, 0.5, 0); // stands on its bottom edge
      const m = new THREE.Mesh(geo, pxMat(tex));
      m.renderOrder = 20; m.visible = false; m.frustumCulled = false;
      this.group.add(m);
      this.pool.push({ mesh: m, c, tex, t: 0, dur: 0, on: false, y: 0, rot: 0, seed: 0, kind: 'note', h: SCH, text: '', kicker: '', folded: false });
    }
  }

  push(text: string, kind: SlipKind, kicker = '', dur = 5): void {
    text = text.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
    if (!text) return;
    if (this.queue.some((q) => q.text === text) || this.live.some((s) => s.on && s.text === text)) return;
    // one waiting per slot: a newer line replaces a queued older one of its kind
    const slot = slotOf(kind), qi = this.queue.findIndex((q) => slotOf(q.kind) === slot && !(slot === 0 && q.kind === 'objective' && kind !== 'objective'));
    if (qi >= 0) this.queue.splice(qi, 1);
    this.queue.push({ text, kind, kicker, dur: kind === 'objective' ? Math.max(dur, FOLD_AT + 6) : dur });
    if (this.queue.length > 4) this.queue.shift();
  }

  private paint(s: Slip, fold: boolean): void {
    const g = s.c.getContext('2d', { willReadFrequently: true })!;
    g.clearRect(0, 0, SCW, SCH);
    const S = pxSmall(), kind = s.kind, x = 7;
    let pw = S.big ? SCW : SPW, lines: string[], kicker = s.kicker;
    if (fold) {
      // one short line: the words as far as they go on the widest slip
      kicker = '';
      const all = pxLines(g, s.text, SCW - 14, S.size);
      lines = [all.length > 1 ? all[0].replace(/[\s.,;:]*$/, '') + '...' : all[0]];
      pw = Math.min(SCW, Math.max(40, pxWidth(g, lines[0], S.size) + 14));
    } else {
      const maxW = pw - 14 - (kind === 'step' ? 10 : 0), all = pxLines(g, s.text, maxW, S.size);
      lines = all.slice(0, 3);
      if (all.length > 3) lines[2] = lines[2].replace(/[\s.,;:]*$/, '') + '...';
    }
    const h = Math.min(SCH, 4 + (kicker ? 16 : 0) + S.asc + (lines.length - 1) * S.lh + 5);
    const y0 = SCH - h;
    tornPaper(g, pw, y0, SCH, s.seed, kind === 'toast' ? '#e2d6b6' : kind === 'thought' ? PAL.white : PAL.paper);
    // a strip of old tape across the top of the objective slips
    if (slotOf(kind) === 0 && !fold) { pxRect(g, pw / 2 - 12, y0 - 1, 24, 4, PAL.paper2); pxRect(g, pw / 2 - 12, y0 - 1, 24, 1, PAL.bone); }
    if (fold) pxRect(g, 0, y0 + 2, 2, h - 4, PAL.red); // a red edge: the objective, folded
    let y = y0 + 4;
    if (kicker) { y += 12; const w = pxText(g, kicker, x, y, { color: PAL.red, max: pw - 14 }); pxLine(g, x, y + 2, x + Math.min(w, 32), y + 2, PAL.red); y += 4; }
    y += S.asc;
    lines.forEach((ln, i) => {
      const w = pxText(g, ln, x, y, { size: S.size, color: kind === 'done' || kind === 'thought' ? PAL.ink2 : PAL.ink });
      if (kind === 'done') pxLine(g, x - 1, y - Math.round(S.asc / 2) + 1, x + w + 1, y - Math.round(S.asc / 2), PAL.ink, { wob: true, seed: s.seed + i });
      y += S.lh;
    });
    if (kind === 'step') { for (const [a, b] of [[0, 3], [1, 4], [2, 5], [3, 4], [4, 3], [5, 2], [6, 1], [7, 0]]) pxRect(g, pw - 13 + a, SCH - 11 + b, 1, 2, PAL.red); }
    crisp(s.c);
    s.h = h; s.folded = fold;
    s.tex.needsUpdate = true;
    s.mesh.userData.text = s.text;
  }

  update(dt: number, cam: THREE.PerspectiveCamera, show: boolean): void {
    if (show && this.queue.length) {
      for (let qi = 0; qi < this.queue.length; qi++) {
        const q = this.queue[qi], slot = slotOf(q.kind);
        const cur = this.live.find((s) => s.on && slotOf(s.kind) === slot);
        // the slot's slip makes way once it has been read a moment
        if (cur) { if (cur.t > Math.min(cur.dur, 2.4)) { cur.on = false; cur.t = Math.max(cur.t, cur.dur); } continue; }
        if (this.live.some((s) => !s.on && slotOf(s.kind) === slot && s.mesh.visible)) continue; // still tucking away
        const s = this.pool.find((p) => !p.mesh.visible);
        if (!s) break;
        this.queue.splice(qi, 1); qi--;
        s.seed = ++this.seed * 7; s.kind = q.kind; s.t = 0; s.dur = q.dur; s.on = true; s.rot = 0; s.text = q.text; s.kicker = q.kicker;
        this.paint(s, false);
        s.mesh.visible = true;
        this.live.push(s);
      }
    }
    // the view's bottom-left corner at the slips' depth, in whole render pixels
    const depth = 0.3, tx = texelAt(cam, depth), halfH = (tx * VIEW.h) / 2, halfW = halfH * cam.aspect;
    let acc = 0;
    for (let i = this.live.length - 1; i >= 0; i--) {
      const s = this.live[i];
      s.t += dt;
      if (s.on && (s.t >= s.dur || !show)) { s.on = false; s.t = Math.max(s.t, s.dur); }
      if (s.on && s.kind === 'objective' && !s.folded && s.t >= FOLD_AT) this.paint(s, true);
      const rise = smooth(clamp01(s.t / 0.45)), out = s.on ? 0 : smooth(clamp01((s.t - s.dur) / 0.5));
      // the canvas is SCH tall with the paper at its bottom h rows: the stack counts the paper only
      const targetY = -halfH + 6 * tx - (SCH - s.h) * tx + acc;
      s.y += (targetY - s.y) * Math.min(1, dt * 10);
      const yy = THREE.MathUtils.lerp(-halfH - SCH * tx, s.y, rise) - out * (SCH * tx * 1.2);
      s.mesh.scale.set(SCW * tx, SCH * tx, 1);
      s.mesh.position.set(snap(-halfW + 6 * tx + (SCW * tx) / 2, tx), snap(yy, tx), -depth);
      s.mesh.rotation.set(0, 0, 0);
      if (s.on) acc += (s.h + 3) * tx;
      if (!s.on && out >= 1) { s.mesh.visible = false; this.live.splice(i, 1); }
    }
  }
  /** shader warm-up: the idle slips drawable for one compile call */
  warmParts(on: boolean): void { for (const p of this.pool) if (!this.live.includes(p)) p.mesh.visible = on; }
  /** what is up (tests) */
  get showing(): string[] { return this.live.filter((s) => s.on).map((s) => s.text); }
}

// ---------------------------------------------------------------------------------------------- the prompt tag
const TCW = 168, TCH = 42; // r9-story: the canvas; the tag itself is cut to its words
export class Tag {
  readonly group = new THREE.Group();
  private card: THREE.Mesh;
  private c = pxCanvas(TCW, TCH);
  private tex: THREE.CanvasTexture;
  private text = '';
  private shown = '';
  private used = TCW;
  private at = new THREE.Vector3();
  private has = false;
  private a = 0;
  private v = new THREE.Vector3();
  private v2 = new THREE.Vector3();

  constructor() {
    this.tex = pxTexture(this.c);
    const geo = new THREE.PlaneGeometry(1, 1); geo.translate(0.5, -0.5, 0); // hangs from its top-left corner (the string)
    this.card = new THREE.Mesh(geo, pxMat(this.tex));
    this.card.renderOrder = 21;
    this.group.add(this.card);
    this.group.visible = false;
    this.group.name = 'diegetic-tag';
  }

  set(text: string, at: THREE.Vector3 | null): void {
    this.text = text && at ? text : '';
    if (at) { this.at.copy(at); this.has = true; } else this.has = false;
  }

  private paint(text: string): void {
    const g = this.c.getContext('2d', { willReadFrequently: true })!;
    g.clearRect(0, 0, TCW, TCH);
    const parts = text.split(/\s+·\s+/).slice(0, 2);
    const keyed = (s: string, def: string): [string, string] => {
      const m = /^(LMB|RMB|E|F|Q|R|Tab|Space|Hold E|Click)\s+(.*)$/i.exec(s);
      const k = m ? m[1].toUpperCase().replace('HOLD E', 'Hold E') : def;
      const rest = m ? m[2] : s;
      return [k, rest.charAt(0).toUpperCase() + rest.slice(1)];
    };
    const rows = parts.map((p, i) => keyed(p, i ? 'RMB' : 'E'));
    // width to fit the words (a manila tag: a clipped left end with a reinforced hole, the string out of it)
    // r9-story: small print (Micro 5) unless the Text size asks for more; the key in an ink box
    const S = pxSmall(), sz = S.size, rh = S.big ? 16 : 11, kh = S.big ? 14 : 9;
    let w = 0;
    for (const [k, r] of rows) w = Math.max(w, 14 + pxWidth(g, k, sz) + 4 + 5 + pxWidth(g, r, sz) + 5);
    w = Math.min(TCW, Math.max(44, w));
    const h = 5 + rows.length * rh;
    const cut = S.big ? 5 : 4;
    pxPaper(g, 0, 0, w, h, text.length + 3, { tint: '#dccb9e', edge: 0.7 });
    // clip the left corners into a point, ink the edge
    for (let y = 0; y < cut; y++) { g.clearRect(0, y, cut - y, 1); g.clearRect(0, h - 1 - y, cut - y, 1); }
    g.fillStyle = PAL.paper4;
    for (let y = 0; y < cut; y++) { g.fillRect(cut - y, y, 1, 1); g.fillRect(cut - y, h - 1 - y, 1, 1); }
    pxRect(g, cut, 0, w - cut, 1, PAL.paper4); pxRect(g, cut, h - 1, w - cut, 1, PAL.paper4); pxRect(g, w - 1, 0, 1, h, PAL.paper4); pxRect(g, 0, cut, 1, h - 2 * cut, PAL.paper4);
    // the hole: a ring of reinforcement, the dark through it
    const hy = Math.round(h / 2);
    pxRect(g, 4, hy - 2, 5, 5, PAL.paper2); pxRect(g, 5, hy - 1, 3, 3, PAL.black);
    let y = 3 + (S.big ? 12 : 8);
    rows.forEach(([k, r], i) => {
      const kw = pxWidth(g, k, sz) + 4;
      pxRect(g, 12, y - kh + 2, kw, kh, i ? PAL.paper2 : PAL.ink);
      pxText(g, k, 14, y, { size: sz, color: i ? PAL.ink : PAL.white });
      pxText(g, r, 12 + kw + 5, y, { size: sz, color: i ? PAL.ink2 : PAL.ink, max: TCW - (12 + kw + 5) - 4 });
      y += rh;
    });
    crisp(this.c);
    this.used = w;
    this.tex.needsUpdate = true;
  }

  update(dt: number, world: THREE.Camera, cam: THREE.PerspectiveCamera, show: boolean): void {
    const want = show && !!this.text && this.has ? 1 : 0;
    if (want && this.text !== this.shown) { if (this.a < 0.05 || !this.shown) { this.paint(this.text); this.shown = this.text; } }
    this.a += ((want && this.text === this.shown ? 1 : 0) - this.a) * Math.min(1, dt * (want ? 12 : 16));
    if (!want && this.a < 0.04 && this.shown) this.shown = '';
    this.group.visible = this.a > 0.5;
    if (!this.group.visible) return;
    // where the thing is on screen -> a point at tag depth in the view scene, on whole render pixels
    this.v.copy(this.at).project(world);
    const nx = THREE.MathUtils.clamp(this.v.x, -0.85, 0.6), ny = THREE.MathUtils.clamp(this.v.y, -0.6, 0.7);
    const depth = 0.34, tx = texelAt(cam, depth);
    this.v2.set(nx, ny, 0.5).unproject(cam).normalize();
    this.v2.multiplyScalar(depth / Math.max(0.2, -this.v2.z));
    this.card.scale.set(TCW * tx, TCH * tx, 1);
    this.group.position.set(snap(this.v2.x + 6 * tx, tx), snap(this.v2.y + 4 * tx, tx), -depth);
    this.group.visible = this.v.z < 1;
    void this.used;
  }
}

// ---------------------------------------------------------------------------------------------- speech notes
// What people say in the world: a small torn note of paper by the speaker, their name in red and the words in ink
// (no text on a dark blur). One note per speaker (a new line replaces the old); two speakers' notes never overlap:
// they stack, the lower one under the higher. A speaker behind you: the note waits at the edge on their side.
// r9-story: small (a 92-texel note, Micro 5), two at most (a third speaker takes the oldest), each gone 1.5 s after
// its line has had time to be read, and never over the middle third of the view (it moves out to the speaker's side).
const NCW = 148, NCH = 72, NPW = 92;
const CENTRE = 1 / 3;
type SpeechAt = THREE.Object3D | THREE.Vector3 | null;
interface Note { mesh: THREE.Mesh; c: HTMLCanvasElement; tex: THREE.CanvasTexture; at: SpeechAt; lift: number; t: number; dur: number; on: boolean; a: number; used: number; pw: number; seed: number; rot: number; nx: number; ny: number; ok: boolean }
const byHeight = (p: Note, q: Note) => q.ny - p.ny;
export class SpeechNotes {
  readonly group = new THREE.Group();
  private pool: Note[] = [];
  private seed = 3;
  private readonly v = new THREE.Vector3();
  private readonly order: Note[] = [];
  constructor() {
    this.group.name = 'diegetic-speech';
    for (let i = 0; i < 2; i++) {
      const c = pxCanvas(NCW, NCH);
      const tex = pxTexture(c);
      const geo = new THREE.PlaneGeometry(1, 1); geo.translate(0.5, -0.5, 0); // hangs from its top-left corner
      const m = new THREE.Mesh(geo, pxMat(tex));
      m.renderOrder = 20; m.visible = false; m.frustumCulled = false;
      this.group.add(m);
      this.pool.push({ mesh: m, c, tex, at: null, lift: 0.42, t: 0, dur: 0, on: false, a: 0, used: 1, pw: NPW, seed: 0, rot: 0, nx: 0, ny: 0, ok: false });
    }
  }
  say(text: string, who: string, at: SpeechAt, dur: number, lift: number): void {
    let n: Note | undefined;
    for (const p of this.pool) if (p.on && p.at === at) n = p;
    if (!n) for (const p of this.pool) if (!p.mesh.visible) { n = p; break; }
    if (!n) { n = this.pool[0]; for (const p of this.pool) if (p.t > n.t) n = p; }
    // the line's own time (about 15 characters a second, a beat to start) and 1.5 s after it
    const read = 0.8 + text.length / 15;
    n.seed = ++this.seed * 11; n.rot = 0; n.at = at; n.lift = lift; n.t = 0; n.dur = Math.min(dur, read) + 1.5; n.on = true; n.mesh.visible = true;
    this.paint(n, text, who);
  }
  private paint(n: Note, text: string, who: string): void {
    const g = n.c.getContext('2d', { willReadFrequently: true })!;
    g.clearRect(0, 0, NCW, NCH);
    const S = pxSmall(), pw = S.big ? NCW : NPW, x = 6, maxW = pw - 12;
    const all = pxLines(g, text, maxW, S.size), lines = all.slice(0, S.big ? 3 : 4);
    if (all.length > lines.length) lines[lines.length - 1] = lines[lines.length - 1].replace(/[\s.,;:]*$/, '') + '...';
    // as wide as the longest line needs (a short line is a short note)
    let tw = who ? pxWidth(g, who) : 0;
    for (const ln of lines) tw = Math.max(tw, pxWidth(g, ln, S.size));
    const w = Math.min(pw, Math.max(36, tw + 12));
    const h = Math.min(NCH, 4 + (who ? 16 : 0) + S.asc + (lines.length - 1) * S.lh + 5);
    n.used = h / NCH; n.pw = w;
    tornPaper(g, w, 0, h, n.seed, PAL.paper);
    let y = 4;
    if (who) { y += 12; const ww = pxText(g, who, x, y, { color: PAL.red, max: maxW }); pxLine(g, x, y + 2, x + Math.min(ww, 30), y + 2, PAL.red); y += 4; }
    y += S.asc;
    for (const ln of lines) { pxText(g, ln, x, y, { size: S.size }); y += S.lh; }
    crisp(n.c);
    n.tex.needsUpdate = true;
  }
  update(dt: number, world: THREE.Camera, cam: THREE.PerspectiveCamera, show: boolean): void {
    const depth = 0.36, tx = texelAt(cam, depth);
    const halfH = (tx * VIEW.h) / 2, halfW = halfH * cam.aspect;
    const nw = NCW * tx, nh = NCH * tx;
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
      n.ok = this.v.z < -0.2;
      if (!n.ok) { n.nx = this.v.x >= 0 ? 0.82 : -0.82; n.ny = 0.3; }
      else {
        this.v.applyMatrix4(world.projectionMatrix);
        n.nx = THREE.MathUtils.clamp(this.v.x, -0.92, 0.92); n.ny = THREE.MathUtils.clamp(this.v.y, -0.5, 0.86);
      }
      this.order.push(n);
    }
    this.order.sort(byHeight);
    const gap = (4 * tx) / halfH, edge = (6 * tx) / halfW;
    for (let i = 0; i < this.order.length; i++) {
      const n = this.order[i];
      const wN = (n.pw * tx) / halfW, hN = (nh * n.used) / halfH;
      // the note's left edge in ndc: centred on the speaker
      let left = n.nx - wN / 2;
      for (let j = 0; j < i; j++) {
        const m = this.order[j], mw = (m.pw * tx) / halfW, mh = (nh * m.used) / halfH, ml = m.nx - mw / 2;
        if (left < ml + mw && ml < left + wN && n.ny > m.ny - mh - gap) n.ny = m.ny - mh - gap;
      }
      // out of the middle third: to the speaker's side (both ways if it would overlap the box)
      if (left < CENTRE && left + wN > -CENTRE && n.ny - hN < CENTRE && n.ny > -CENTRE) left = n.nx >= 0 ? CENTRE + edge : -CENTRE - edge - wN;
      left = THREE.MathUtils.clamp(left, -1 + edge, 1 - edge - wN);
      n.nx = left + wN / 2;
      n.mesh.scale.set(nw, nh, 1);
      n.mesh.position.set(snap(left * halfW, tx), snap(n.ny * halfH, tx), -depth);
      n.mesh.rotation.set(0, 0, 0);
      n.mesh.visible = n.a > 0.5;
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
  /** r9-story: one parent for the slips, tag and notes, so the notebook can stand them down while it is up */
  readonly root = new THREE.Group();
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  private g: any = null;
  slip(text: string, kind: SlipKind = 'note', kicker = '', dur = 4.5): void { this.slips.push(text, kind, kicker, dur); }
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  install(g: any): void {
    if (this.installed || !g?.view) return;
    try { if (new URLSearchParams(location.search).has('flatui')) return; } catch { /* fine */ }
    this.installed = true; this.g = g;
    this.root.add(this.slips.group, this.tag.group, this.speech.group); g.view.add(this.root); // r9-story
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
    if (g.R?.h) VIEW.h = g.R.h; // r9-story: one texel, one render pixel
    this.slips.update(dt, g.viewCam, walk && !cine && !talk);
    this.tag.update(dt, g.camera, g.viewCam, walk && !cine && !talk);
    this.speech.update(dt, g.camera, g.viewCam, walk && !cine && !talk);
  }
}
export const diegetic = new Diegetic();
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function installDiegetic(game: any): void { diegetic.install(game); }
