// Boogle Maps: the one app that works without a signal. The phone's GPS still knows where you are, and Boog's maps of
// the area were downloaded "for offline use, a long time ago". It draws the real roads from src/world/layout.ts over
// a painted relief of the land (lake, clearings, the hills shaded from the north-west), your position as a chevron, the
// route as a thick mustard line, the next turn and the distance left; Boog stands in the corner and talks.
//
//   const arrived = maps.setRoute([{ x, z }, ...], { name: "Pruneau's", arrive: 12 });   // resolves on arrival
//   maps.say('Turn the key, friend!', { pose: 'point' });                                  // the mascot speaks
import * as THREE from 'three';
import { ROADS, SPOTS, WORLD, heightAt, roadInfo, BIGWORLD, edgeDist, CREEK } from '../world/layout'; // r13-world: BIGWORLD, edgeDist, CREEK
import { boogSprite, paintBoogleWordmark, BOOG, type BoogPose } from './boog';
import { fillType, measureType, typeText } from '../ui/typeset'; // r13-fonts: pixel type (src/ui/typeset.ts)
import { FONT } from '../ui/type'; // r13-fonts: the pixel font tokens

export interface RouteOpts {
  /** the destination's name (the banner) */
  name?: string;
  /** arrival radius (m), default 14 */
  arrive?: number;
}
export interface MapHost {
  /** where you are and which way you face (yaw: 0 = +Z, radians, like the vehicles' heading) */
  pos(): THREE.Vector3;
  heading(): number;
  /** km/h for the ETA */
  speed(): number;
  driving(): boolean;
  /** the voice system's line for the mouth and the typewriter (null when silent) */
  speak(text: string): { revealed(): number; mouth(o: { open: number; round: number }): { open: number; round: number }; finished: boolean; done: Promise<void> } | null;
  subtitle?(text: string, dur: number): void;
}

type P2 = { x: number; z: number };
interface Maneuver { at: number; turn: 'left' | 'right' | 'slight left' | 'slight right' | 'arrive'; onto: string }

const ROAD_NAMES: Record<string, string> = {
  highway: 'Hwy 11', cabin_road: 'Rang 4 Road', main_street: 'Rue Principale', lake_trail: 'the skid trail', hollow_path: 'the footpath',
  trapline: 'the trapline', blind_path: 'the footpath', burn_path: 'the footpath', // r13-world
};
/** how each road is drawn: trails dashed, graded roads cased, the paved street grey */
const ROAD_STYLE: Record<string, { cas: string; fill: string; w: number; dash?: number[] }> = {
  highway: { cas: '#6a4a2a', fill: '#f3e3b6', w: 9 }, cabin_road: { cas: '#6a4a2a', fill: '#ead6a6', w: 6 },
  main_street: { cas: '#4a4642', fill: '#e2ddd2', w: 9 }, lake_trail: { cas: '', fill: '#7a5a3a', w: 2.2, dash: [5, 4] }, hollow_path: { cas: '', fill: '#7a5a3a', w: 1.8, dash: [3, 4] },
};
const NO_DASH: number[] = [];
/** how far (m) of the world the relief raster covers */
const RELIEF_N = 256;

export class MapsApp {
  route: { pts: P2[]; cum: number[]; total: number; man: Maneuver[]; opts: RouteOpts; resolve: () => void; along: number } | null = null;
  /** what Boog is saying (the bubble) and how */
  bubble: { text: string; pose: BoogPose; t: number; line: ReturnType<MapHost['speak']>; hold: number } | null = null;
  /** zoom on foot (px per metre) */
  zoom = 0.55;
  private relief: HTMLCanvasElement | null = null;
  private reliefRow = 0;
  private reliefData: ImageData | null = null;
  private reliefCtx: CanvasRenderingContext2D | null = null;
  private paper: HTMLCanvasElement | null = null;
  private blinkT = 2;
  private wrongT = 30;
  private t = 0;
  private readonly mouthO = { open: 0, round: 0 };
  /** the arrow's heading, smoothed */
  private hdg = 0;
  private lastPos = new THREE.Vector3();
  private moved = 0;

  constructor(private host: MapHost) {}

  // ---------------------------------------------------------------------------------------------- the route
  /** route through the given points (world xz); resolves when you get within `arrive` of the last one */
  setRoute(points: P2[], opts: RouteOpts = {}): Promise<void> {
    this.route?.resolve();
    const pts = points.slice();
    const cum = [0];
    for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].z - pts[i - 1].z));
    const man = maneuvers(pts, cum);
    return new Promise<void>((resolve) => {
      this.route = { pts, cum, total: cum[cum.length - 1], man, opts, resolve, along: 0 };
    });
  }

  clearRoute(): void { const r = this.route; this.route = null; r?.resolve(); }

  /** metres left on the route */
  get remaining(): number { return this.route ? Math.max(0, this.route.total - this.route.along) : 0; }
  /** the next turn and how far to it */
  nextTurn(): { m: Maneuver; dist: number } | null {
    const r = this.route;
    if (!r) return null;
    for (const m of r.man) if (m.at > r.along - 2) return { m, dist: m.at - r.along };
    return null;
  }

  /** Boog says a line: the voice, the bubble on the map, the mouth moving with the words */
  say(text: string, o: { pose?: BoogPose; hold?: number } = {}): Promise<void> {
    const line = this.host.speak(text);
    this.bubble = { text, pose: o.pose ?? 'talk', t: 0, line, hold: o.hold ?? 2.2 };
    this.host.subtitle?.(text, Math.max(3, text.split(/\s+/).length * 0.38 + 1.4));
    const b = this.bubble;
    const est = Math.max(1.6, text.split(/\s+/).length * 0.36 + 0.6);
    const done = line ? Promise.race([line.done, new Promise<void>((r) => setTimeout(r, (est + 6) * 1000))]) : new Promise<void>((r) => setTimeout(r, est * 1000));
    return done.then(() => { if (this.bubble === b) b.t = Math.max(b.t, 0); });
  }

  update(dt: number): void {
    this.t += dt;
    if (this.bubble) {
      this.bubble.t += dt;
      const ln = this.bubble.line;
      const over = ln ? ln.finished : this.bubble.t > Math.max(1.6, this.bubble.text.split(/\s+/).length * 0.36 + 0.6);
      if (over) { this.bubble.hold -= dt; if (this.bubble.hold <= 0) this.bubble = null; }
    }
    const p = this.host.pos();
    this.moved += Math.hypot(p.x - this.lastPos.x, p.z - this.lastPos.z);
    this.lastPos.copy(p);
    // progress along the route: project onto the polyline near where we were (only forward, with a little slack)
    const r = this.route;
    if (r) {
      let best = Infinity, bestS = r.along;
      for (let i = 0; i < r.pts.length - 1; i++) {
        if (r.cum[i + 1] < r.along - 60 || r.cum[i] > r.along + 220) continue;
        const a = r.pts[i], b = r.pts[i + 1], sx = b.x - a.x, sz = b.z - a.z, L = Math.max(1e-6, Math.hypot(sx, sz));
        const f = Math.max(0, Math.min(1, ((p.x - a.x) * sx + (p.z - a.z) * sz) / (L * L)));
        const qx = a.x + sx * f, qz = a.z + sz * f, d = Math.hypot(p.x - qx, p.z - qz);
        if (d < best) { best = d; bestS = r.cum[i] + f * L; }
      }
      if (best < 40) r.along = Math.max(r.along - 5, bestS);
      const end = r.pts[r.pts.length - 1];
      if (Math.hypot(p.x - end.x, p.z - end.z) < (r.opts.arrive ?? 14)) { const res = r.resolve; this.route = null; res(); }
    }
    this.blinkT -= dt;
    if (this.blinkT < -0.14) this.blinkT = 2 + Math.random() * 3.5;
    this.wrongT -= dt;
    if (this.wrongT < -1.6) this.wrongT = 40 + Math.random() * 60;
    this.buildRelief(24);
  }

  // ---------------------------------------------------------------------------------------------- drawing
  /** the painted relief of the land, built a few rows per frame (water, clearings, hill shading, roads' verges) */
  private buildRelief(rows: number): void {
    if (!this.relief) {
      this.relief = document.createElement('canvas');
      this.relief.width = this.relief.height = RELIEF_N;
      this.reliefCtx = this.relief.getContext('2d')!;
      this.reliefData = this.reliefCtx.createImageData(RELIEF_N, RELIEF_N);
      this.reliefCtx.fillStyle = '#c9c4a2'; this.reliefCtx.fillRect(0, 0, RELIEF_N, RELIEF_N);
    }
    if (this.reliefRow >= RELIEF_N || !this.reliefData) return;
    const d = this.reliefData.data, half = WORLD.half, cell = (half * 2) / RELIEF_N;
    const end = Math.min(RELIEF_N, this.reliefRow + rows);
    for (let j = this.reliefRow; j < end; j++) {
      for (let i = 0; i < RELIEF_N; i++) {
        const x = -half + (i + 0.5) * cell, z = -half + (j + 0.5) * cell;
        const h = heightAt(x, z), hx = heightAt(x + cell, z), hz = heightAt(x, z + cell);
        // light from the north-west (map convention), height tint from low green to high ochre
        const shade = Math.max(-1, Math.min(1, ((h - hx) * 0.7 + (h - hz) * -0.7) / cell * 3));
        const k = (i + j * RELIEF_N) * 4;
        let r: number, gg: number, b: number;
        if (h < WORLD.waterY) {
          const deep = Math.min(1, (WORLD.waterY - h) / 6);
          r = 128 - deep * 40; gg = 160 - deep * 34; b = 168 - deep * 20;
        } else {
          const hi = Math.max(0, Math.min(1, (h - 10) / 40));
          r = 150 + hi * 40; gg = 164 + hi * 18; b = 118 + hi * 10;
          // mountains outside the play area turn grey-violet
          const edge = Math.max(Math.abs(x), Math.abs(z));
          if (BIGWORLD && edge > WORLD.playHalf) { const e = Math.min(1, (edge - WORLD.playHalf) / 120); r += (170 - r) * e; gg += (166 - gg) * e; b += (170 - b) * e; }
          // r13-world: past the edge of the small map the bush goes dark and unmapped
          const ed = BIGWORLD ? -1 : edgeDist(x, z);
          if (ed > -8) { const e = Math.min(0.85, (ed + 8) / 50); r += (92 - r) * e; gg += (100 - gg) * e; b += (88 - b) * e; }
          r += shade * 26; gg += shade * 24; b += shade * 18;
        }
        d[k] = r; d[k + 1] = gg; d[k + 2] = b; d[k + 3] = 255;
      }
    }
    this.reliefRow = end;
    this.reliefCtx!.putImageData(this.reliefData, 0, 0);
  }

  private paperTex(): HTMLCanvasElement {
    if (this.paper) return this.paper;
    const c = document.createElement('canvas');
    c.width = c.height = 256;
    const g = c.getContext('2d')!;
    let s = 3;
    const R = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
    for (let i = 0; i < 1400; i++) {
      g.strokeStyle = R() < 0.5 ? 'rgba(255,248,226,0.07)' : 'rgba(60,40,20,0.06)';
      g.lineWidth = 1 + R() * 3; g.lineCap = 'round';
      const x = R() * 256, y = R() * 256, a = R() * 6.28, l = 4 + R() * 14;
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
    }
    this.paper = c;
    return c;
  }

  /**
   * draw the app into g (w x h px). Driving: heading up, close in, the arrow low on the screen. On foot: north up,
   * the whole area at `zoom`, centred on you.
   */
  draw(g: CanvasRenderingContext2D, w: number, h: number, top: number): void {
    const p = this.host.pos();
    const driving = this.host.driving();
    const want = this.host.heading();
    let dh = want - this.hdg;
    while (dh > Math.PI) dh -= Math.PI * 2;
    while (dh < -Math.PI) dh += Math.PI * 2;
    this.hdg += dh * 0.25;
    const scale = driving ? 1.35 + Math.min(0.6, 25 / Math.max(10, this.host.speed())) * 0.6 : this.zoom;
    // map rotation: heading up while driving (the travel direction (sin h, cos h) turned to screen up), north up on foot
    const rot = driving ? Math.PI + this.hdg : 0;
    const cx = w / 2, cy = driving ? top + (h - top) * 0.68 : top + (h - top) * 0.5;
    g.save();
    g.beginPath(); g.rect(0, top, w, h - top); g.clip();
    // world -> screen: translate to the player, rotate so the heading points up (screen -y), scale
    g.translate(cx, cy);
    g.scale(scale, scale);
    g.rotate(rot);
    g.translate(-p.x, -p.z);
    // relief
    if (this.relief) {
      g.imageSmoothingEnabled = true;
      g.drawImage(this.relief, -WORLD.half, -WORLD.half, WORLD.half * 2, WORLD.half * 2);
    }
    // clearings and the town: pale meadow, the town's blocks
    g.fillStyle = 'rgba(226,214,168,0.75)';
    for (const s of BIGWORLD ? [SPOTS.cabin, SPOTS.store, SPOTS.campsite] : [SPOTS.cabin, SPOTS.landing, SPOTS.kettle, SPOTS.meadow]) { g.beginPath(); g.arc(s.x, s.z, s.r * 0.9, 0, Math.PI * 2); g.fill(); } // r13-world
    if (BIGWORLD) { // r13-world: the town only on the big map
      const T = SPOTS.town;
      g.fillStyle = 'rgba(222,206,170,0.9)';
      g.beginPath(); g.ellipse(T.x, T.z, 34, 62, 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = 'rgba(150,108,82,0.55)';
      for (const [x, z, ww, dd] of [[-679, -621.5, 12, 15], [-679, -637.5, 14, 13], [-677, -652, 10, 10], [-679, -669, 14, 18], [-650, -637, 12, 12], [-651, -651.5, 10, 10], [-642.5, -617, 10, 7]]) g.fillRect(x - ww / 2, z - dd / 2, ww, dd);
    } else if (CREEK.length) { // r13-world: the creek
      g.beginPath(); CREEK.forEach((c, i) => (i ? g.lineTo(c.x, c.z) : g.moveTo(c.x, c.z)));
      g.strokeStyle = 'rgba(96,136,150,0.9)'; g.lineWidth = Math.max(3.5, 2.6 / Math.max(0.3, scale)); g.lineCap = 'round'; g.stroke();
    }
    // roads: trails dashed, graded roads cased, the paved bits grey
    const style = ROAD_STYLE;
    g.lineCap = 'round'; g.lineJoin = 'round';
    for (const pass of [0, 1]) for (const road of ROADS) {
      const st = style[road.id] ?? style.lake_trail;
      if (pass === 0 && !st.cas) continue;
      g.beginPath();
      road.pts.forEach((q, i) => (i ? g.lineTo(q.x, q.z) : g.moveTo(q.x, q.z)));
      g.strokeStyle = pass === 0 ? st.cas : st.fill;
      g.lineWidth = (pass === 0 ? st.w + 3 : st.w) / Math.max(0.7, scale) * 1.4;
      g.setLineDash(pass === 1 && st.dash ? st.dash.map((v) => v / scale * 1.4) : NO_DASH);
      g.stroke();
    }
    g.setLineDash(NO_DASH);
    // the route: what's left of it, thick mustard with a dark edge
    const r = this.route;
    if (r) {
      g.beginPath();
      let started = false;
      for (let i = 0; i < r.pts.length; i++) {
        if (r.cum[i] < r.along - 1 && i < r.pts.length - 1 && r.cum[i + 1] < r.along) continue;
        if (!started) { g.moveTo(p.x, p.z); started = true; }
        g.lineTo(r.pts[i].x, r.pts[i].z);
      }
      g.strokeStyle = 'rgba(58,36,20,0.85)'; g.lineWidth = 14 / scale; g.stroke();
      g.strokeStyle = '#f0b532'; g.lineWidth = 9 / scale; g.stroke();
      g.setLineDash([6 / scale, 10 / scale]); g.strokeStyle = 'rgba(255,248,220,0.8)'; g.lineWidth = 2.2 / scale; g.stroke(); g.setLineDash([]);
      // the destination: a flag on a little post (never a pin)
      const e = r.pts[r.pts.length - 1];
      g.save(); g.translate(e.x, e.z); g.rotate(-rot); g.scale(1 / scale, 1 / scale);
      g.strokeStyle = BOOG.ink; g.lineWidth = 3; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, -34); g.stroke();
      g.fillStyle = BOOG.booger; g.beginPath(); g.moveTo(0, -34); g.quadraticCurveTo(14, -32, 24, -26); g.quadraticCurveTo(12, -22, 0, -20); g.fill(); g.stroke();
      g.fillStyle = BOOG.ink; g.beginPath(); g.ellipse(0, 0, 5, 2.5, 0, 0, Math.PI * 2); g.fill();
      g.restore();
    }
    // labels (upright on screen)
    const label = (x: number, z: number, text: string, o: { size?: number; color?: string; italic?: boolean; dy?: number } = {}) => {
      // r13-fonts: pixel type (water features in a pixel italic) with a cream halo, set in screen pixels
      g.save(); g.translate(x, z); const m = g.getTransform(); g.setTransform(1, 0, 0, 1, 0, 0);
      const sz = o.size ?? 26;
      typeText(g, text, m.e, m.f + (o.dy ?? 0), { face: 'ui', italic: o.italic, bold: !o.italic, s: (sz * 0.62) / 10, align: 'center', baseline: 'middle', color: o.color ?? BOOG.ink, outline: { n: 2.2, color: 'rgba(246,236,210,0.92)' } });
      g.restore();
    };
    if (!BIGWORLD) { // r13-world: the small map's names
      label(SPOTS.pond.x, SPOTS.pond.z, 'Kettle Pond', { size: 26, color: '#3a5a6a', italic: true });
      label(SPOTS.kettle.x - 6, SPOTS.kettle.z - 26, 'Camp Kettle', { size: 20, color: '#5a3a20' });
      label(SPOTS.landing.x, SPOTS.landing.z + 22, 'log landing', { size: 18, color: '#5a3a20' });
      label(SPOTS.cabin.x, SPOTS.cabin.z + 30, 'Lot 14 · Rang 4', { size: 22, color: '#5a3a20' });
      label(SPOTS.river.x - 40, SPOTS.river.z + 4, 'Rivière Noire', { size: 22, color: '#3a5a6a', italic: true });
      label(SPOTS.cedar.x, SPOTS.cedar.z + 16, '(pas de données)', { size: 18, color: 'rgba(60,50,40,0.45)', italic: true });
      if (!driving) label(SPOTS.introStart.x + 40, SPOTS.introStart.z - 10, 'Hwy 11 · 40 km', { size: 18, color: '#6a4a2a' });
    } else {
    label(SPOTS.lake.x, SPOTS.lake.z, 'Kettle Lake', { size: 30, color: '#3a5a6a', italic: true });
    // r11-world: Lac des Brumes, the park's facilities, the motel and the dump
    label(SPOTS.brumes.x, SPOTS.brumes.z, 'Lac des Brumes', { size: 30, color: '#3a5a6a', italic: true });
    label(SPOTS.ranger.x + 30, SPOTS.ranger.z, 'poste d\'accueil', { size: 18, color: '#5a3a20' });
    label(SPOTS.tower.x - 20, SPOTS.tower.z - 14, 'tour à feu', { size: 18, color: '#5a3a20' });
    label(SPOTS.motel.x, SPOTS.motel.z + 22, 'Motel du Huard', { size: 20, color: '#5a3a20' });
    label(SPOTS.dump.x, SPOTS.dump.z + 26, 'dépotoir', { size: 18, color: '#5a3a20' });
    label(SPOTS.town.x - 30, SPOTS.town.z - 70, 'GROSNEZ', { size: 30 });
    label(SPOTS.store.x + 10, SPOTS.store.z + 24, 'Pruneau\'s · général', { size: 22 });
    label(SPOTS.cabin.x, SPOTS.cabin.z + 30, 'Lot 14 · Rang 4', { size: 22, color: '#5a3a20' });
    label(SPOTS.campsite.x, SPOTS.campsite.z + 22, 'camping', { size: 20, color: '#5a3a20' });
    label(SPOTS.hollow.x, SPOTS.hollow.z, '(pas de données)', { size: 18, color: 'rgba(60,50,40,0.45)', italic: true });
    if (!driving) label(-520, -605, 'Hwy 11', { size: 20, color: '#6a4a2a' });
    } // r13-world
    // paper and brushwork over the map, in screen space
    g.restore();
    g.save();
    g.beginPath(); g.rect(0, top, w, h - top); g.clip();
    g.globalAlpha = 0.55;
    const pt = this.paperTex();
    for (let y = top; y < h; y += 256) for (let x = 0; x < w; x += 256) g.drawImage(pt, x, y);
    g.globalAlpha = 1;
    // you: a teal chevron in a soft GPS halo
    g.translate(cx, cy);
    g.rotate(driving ? 0 : Math.PI - this.host.heading());
    const pulse = 0.5 + 0.5 * Math.sin(this.t * 3);
    g.fillStyle = `rgba(63,111,105,${0.12 + 0.08 * pulse})`; g.beginPath(); g.arc(0, 0, 34 + pulse * 6, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.moveTo(0, -24); g.lineTo(17, 18); g.lineTo(0, 9); g.lineTo(-17, 18); g.closePath();
    g.fillStyle = '#f6ecd2'; g.strokeStyle = '#f6ecd2'; g.lineWidth = 9; g.lineJoin = 'round'; g.stroke();
    g.fillStyle = BOOG.cloth; g.fill();
    g.strokeStyle = BOOG.clothShade; g.lineWidth = 2; g.stroke();
    g.restore();
    if (!driving) {
      // a north arrow and a scale bar
      g.save(); g.translate(w - 46, top + 46);
      g.fillStyle = 'rgba(246,236,210,0.85)'; g.beginPath(); g.arc(0, 0, 26, 0, Math.PI * 2); g.fill();
      g.fillStyle = BOOG.ink; g.beginPath(); g.moveTo(0, -18); g.lineTo(8, 6); g.lineTo(0, 1); g.lineTo(-8, 6); g.closePath(); g.fill();
      g.font = `600 16px ${FONT.ui}`; g.textAlign = 'center'; fillType(g, 'N', 0, 20); // r13-fonts
      g.restore();
      const m = 100, px = m * scale;
      g.fillStyle = BOOG.ink; g.fillRect(24, h - 210, px, 5); g.font = `600 20px ${FONT.ui}`; fillType(g, `${m} m`, 24, h - 218); // r13-fonts
    }
  }

  /** the turn banner over the map (driving with a route) */
  drawBanner(g: CanvasRenderingContext2D, w: number, y: number): number {
    const r = this.route;
    if (!r) return y;
    const nt = this.nextTurn();
    const H = 150;
    g.save();
    g.fillStyle = '#3a5a52'; g.beginPath(); g.roundRect(14, y + 10, w - 28, H, 22); g.fill();
    g.fillStyle = 'rgba(255,255,255,0.06)'; g.fillRect(14, y + 10, w - 28, 40);
    // the turn glyph
    g.translate(80, y + 10 + H / 2);
    g.strokeStyle = '#f6ecd2'; g.lineWidth = 12; g.lineCap = 'round'; g.lineJoin = 'round';
    const turn = nt?.m.turn ?? 'arrive';
    g.beginPath();
    if (turn === 'arrive') { g.arc(0, 0, 22, 0, Math.PI * 2); }
    else {
      const s = turn.includes('left') ? -1 : 1, slight = turn.startsWith('slight');
      g.moveTo(0, 40); g.lineTo(0, slight ? 0 : 6);
      if (slight) g.lineTo(s * 20, -26); else g.quadraticCurveTo(0, -18, s * 30, -18);
    }
    g.stroke();
    if (turn !== 'arrive') {
      const s = turn.includes('left') ? -1 : 1, slight = turn.startsWith('slight');
      g.fillStyle = '#f6ecd2'; g.beginPath();
      if (slight) { g.moveTo(s * 30, -40); g.lineTo(s * 30, -14); g.lineTo(s * 6, -30); }
      else { g.moveTo(s * 46, -18); g.lineTo(s * 26, -36); g.lineTo(s * 26, 0); }
      g.closePath(); g.fill();
    }
    g.restore();
    const dist = nt ? nt.dist : this.remaining;
    g.fillStyle = '#f6ecd2'; g.font = `600 46px ${FONT.ui}`; g.textBaseline = 'alphabetic'; // r13-fonts
    fillType(g, fmtDist(dist), 150, y + 72);
    g.font = `500 28px ${FONT.ui}`; g.fillStyle = '#e8dcbc'; // r13-fonts
    const what = !nt || nt.m.turn === 'arrive' ? `${r.opts.name ?? 'Destination'}` : `${cap(nt.m.turn)} onto ${nt.m.onto}`;
    fillType(g, fit(g, what, w - 180), 150, y + 116);
    return y + H + 16;
  }

  /** the bottom bar: time and distance left */
  drawBottom(g: CanvasRenderingContext2D, w: number, h: number): void {
    const r = this.route;
    if (!r) return;
    const left = this.remaining, kmh = Math.max(25, this.host.speed());
    const min = Math.max(1, Math.round((left / 1000) / kmh * 60));
    g.fillStyle = 'rgba(246,236,210,0.96)'; g.beginPath(); g.roundRect(14, h - 112, w - 28, 92, 22); g.fill();
    g.fillStyle = '#3a6a3a'; g.font = `600 40px ${FONT.ui}`; fillType(g, `${min} min`, 40, h - 54); // r13-fonts
    g.fillStyle = BOOG.ink; g.font = `500 28px ${FONT.ui}`; fillType(g, `${fmtDist(left)} · ${r.opts.name ?? ''}`, 40, h - 24); // r13-fonts
  }

  /** Boog in the corner, and his bubble */
  drawBoog(g: CanvasRenderingContext2D, w: number, h: number, size: number, bottom: number): void {
    const b = this.bubble;
    let mouth = 0;
    if (b?.line) { const m = b.line.mouth(this.mouthO); mouth = Math.min(2, Math.round(m.open * 2.6)); }
    else if (b && b.t < Math.max(1.6, b.text.split(/\s+/).length * 0.36 + 0.6)) mouth = Math.round((Math.sin(b.t * 18) * 0.5 + 0.5) * 2);
    const wrong = this.wrongT < 0;
    const pose: BoogPose = b ? b.pose : 'idle';
    const phase = pose === 'cheer' || pose === 'wipe' ? (Math.sin(this.t * 6) > 0 ? 1 : 0) : pose === 'talk' ? (Math.sin(this.t * 4) > 0 ? 1 : 0) : 0;
    const spr = boogSprite({ pose, mouth, blink: wrong ? 0 : this.blinkT < 0 ? 1 : 0, phase, wrong: wrong ? 1 : 0 });
    const bob = Math.sin(this.t * 2.2) * 3 + (pose === 'cheer' ? -Math.abs(Math.sin(this.t * 6)) * 10 : 0);
    const x = 6, y = bottom - size + bob;
    g.drawImage(spr, x, y, size, size);
    if (!b) return;
    // the bubble: cream, a brown ink edge, the tail toward Boog's mouth; the words type out with the voice
    const shown = b.line ? b.text.slice(0, Math.max(1, b.line.revealed())) : b.text.slice(0, Math.floor(b.t * 32));
    g.save();
    g.font = `500 30px ${FONT.ui}`; // r13-fonts
    const maxW = w - size - 20;
    const lines = wrap(g, b.text, maxW - 36);
    const bh = lines.length * 36 + 26, bx = Math.max(10, x + size * 0.72), by = Math.max(150, y + size * 0.22 - bh);
    const bw = Math.min(w - bx - 10, Math.max(...lines.map((l) => measureType(g, l))) + 36);
    g.fillStyle = 'rgba(246,236,210,0.97)'; g.strokeStyle = BOOG.ink; g.lineWidth = 4;
    g.beginPath(); g.roundRect(bx, by, bw, bh, 20); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(bx + 22, by + bh - 2); g.lineTo(x + size * 0.62, y + size * 0.46); g.lineTo(bx + 52, by + bh - 2); g.closePath();
    g.fill(); g.stroke();
    g.fillStyle = 'rgba(246,236,210,0.97)'; g.fillRect(bx + 24, by + bh - 6, 26, 6);
    g.fillStyle = BOOG.ink; g.textBaseline = 'top';
    let n = shown.length;
    lines.forEach((l, i) => { const s = l.slice(0, Math.max(0, n)); n -= l.length + 1; fillType(g, s, bx + 18, by + 14 + i * 36); });
    g.restore();
  }

  /** the app header: the word mark and the offline chip */
  drawHeader(g: CanvasRenderingContext2D, w: number, y: number): number {
    const H = 84;
    const grd = g.createLinearGradient(0, y, 0, y + H);
    grd.addColorStop(0, '#f3c85a'); grd.addColorStop(1, '#d9a23a');
    g.fillStyle = grd; g.fillRect(0, y, w, H);
    g.fillStyle = 'rgba(58,36,20,0.25)'; g.fillRect(0, y + H - 3, w, 3);
    paintBoogleWordmark(g, 22, y + 58, 50);
    g.font = `600 28px ${FONT.ui}`; g.fillStyle = BOOG.ink; fillType(g, 'Maps', 200, y + 56); // r13-fonts
    g.fillStyle = 'rgba(58,36,20,0.82)'; g.beginPath(); g.roundRect(w - 190, y + 22, 172, 42, 21); g.fill();
    g.fillStyle = '#f6ecd2'; g.font = `500 22px ${FONT.ui}`; fillType(g, 'hors ligne · GPS', w - 176, y + 51); // r13-fonts
    return y + H;
  }
}

// ---------------------------------------------------------------------------------------------- helpers
function maneuvers(pts: P2[], cum: number[]): Maneuver[] {
  const out: Maneuver[] = [];
  const dirAt = (s: number, span: number) => {
    const a = pointAt(pts, cum, s - span), b = pointAt(pts, cum, s + span);
    return Math.atan2(b.x - a.x, b.z - a.z);
  };
  const total = cum[cum.length - 1];
  let lastAt = -1e9;
  for (let s = 22; s < total - 12; s += 4) {
    let d = dirAt(s + 10, 8) - dirAt(s - 10, 8);
    while (d > Math.PI) d -= Math.PI * 2;
    while (d < -Math.PI) d += Math.PI * 2;
    if (Math.abs(d) > 0.5 && s - lastAt > 30) {
      const q = pointAt(pts, cum, s + 14);
      const ri = roadInfo(q.x, q.z);
      // heading is atan2(x, z): a positive change turns toward +x of the travel frame... east of south: left
      const left = d > 0;
      out.push({ at: s, turn: `${Math.abs(d) < 0.9 ? 'slight ' : ''}${left ? 'left' : 'right'}` as Maneuver['turn'], onto: ri.road >= 0 && ri.d < 12 ? ROAD_NAMES[ri.id] ?? 'the road' : 'the track' });
      lastAt = s;
    }
  }
  out.push({ at: total, turn: 'arrive', onto: '' });
  return out;
}

function pointAt(pts: P2[], cum: number[], s: number): P2 {
  s = Math.max(0, Math.min(cum[cum.length - 1], s));
  let i = 1;
  while (i < cum.length - 1 && cum[i] < s) i++;
  const f = (s - cum[i - 1]) / Math.max(1e-6, cum[i] - cum[i - 1]);
  return { x: pts[i - 1].x + (pts[i].x - pts[i - 1].x) * f, z: pts[i - 1].z + (pts[i].z - pts[i - 1].z) * f };
}

/** r13-world: the GPS place name on the small map (phone.ts placeName asks this first; null on ?bigworld=1) */
export function smallPlaceName(x: number, z: number): string | null {
  if (BIGWORLD) return null;
  const near = (s: { x: number; z: number; r: number }, k = 1.6) => Math.hypot(x - s.x, z - s.z) < s.r * k;
  if (near(SPOTS.cabin, 2.5)) return 'Lot 14';
  if (near(SPOTS.landing, 2)) return 'the landing';
  if (near(SPOTS.kettle, 1.5)) return 'Camp Kettle';
  if (near(SPOTS.pond, 1.4)) return 'Kettle Pond';
  if (near(SPOTS.cedar, 5)) return '?';
  if (edgeDist(x, z) > -20) return 'no signal';
  return roadInfo(x, z).id === 'cabin_road' ? 'Rang 4 Road' : 'Rang 4';
}

export function fmtDist(m: number): string {
  if (m >= 950) return `${(m / 1000).toFixed(1)} km`;
  if (m >= 100) return `${Math.round(m / 10) * 10} m`;
  return `${Math.max(0, Math.round(m / 5) * 5)} m`;
}
const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
function fit(g: CanvasRenderingContext2D, s: string, w: number): string {
  if (measureType(g, s) <= w) return s;
  while (s.length > 3 && measureType(g, s + '…') > w) s = s.slice(0, -1);
  return s + '…';
}
export function wrap(g: CanvasRenderingContext2D, text: string, w: number): string[] {
  const out: string[] = [];
  let cur = '';
  for (const word of text.split(/\s+/)) {
    const t = cur ? cur + ' ' + word : word;
    if (measureType(g, t) > w && cur) { out.push(cur); cur = word; } else cur = t;
  }
  if (cur) out.push(cur);
  return out;
}
