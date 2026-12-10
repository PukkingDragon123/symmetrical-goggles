// r8b-story: the field notebook. Pause, and you take a worn leather notebook out of your coat: it rises into the
// hands (the arms' 'read' grip on an invisible box the size of it), falls open, and the settings are written on its
// pages in ink. Sliders are pencil lines with an inked notch you drag; choices are words you ring; switches are
// inked boxes you tick. Index tabs on the fore-edge (Notes, Settings, Keys, Leave) turn the leaf, which curls over.
// The Notes spread is the objective list in your own hand. Everything is a 3D object in the viewmodel scene; the
// mouse picks by raycasting the pages (uv -> the canvas regions the page painter laid out).
//
//   const nb = new FieldNotebook(host); view.add(nb.object);
//   nb.show('settings'); nb.hide(); nb.update(dt);            // every frame while nb.visible
//   nb.pointer('down' | 'move' | 'up', ndcX, ndcY, viewCam)    // -> { over, cursor }
//
// Notebook space: x across the spread (spine at 0), y up the page, +z toward the reader; metres.
import * as THREE from 'three';
import { crunchMaterial } from '../../gfx/crunch';
import { UI_FACES, uiPrefs } from '../type';
import { INK, INK_2, RED, PENCIL, Wob, inkWidth, paper, ink, inkWrap, hand, box, ring, pencilSlider, strike } from './ink'; // r13-fonts: inkWidth
import { typeText } from '../typeset'; // r13-fonts: pixel type (src/ui/typeset.ts)
import { INK_K, PAL, Rnd, pxCanvas, pxText, pxWrap, pxWidth, pxLine, pxRect, pxBox, pxRing, pxSlider, pxPaper, crisp, nearest } from './pixink'; // r9-story

export type NoteTab = 'notes' | 'settings' | 'keys' | 'leave';
export const NOTE_TABS: { id: NoteTab; label: string; col: string }[] = [
  { id: 'notes', label: 'Notes', col: '#d9ccab' },
  { id: 'settings', label: 'Settings', col: '#a2503c' },
  { id: 'keys', label: 'Keys', col: '#b48a46' },
  { id: 'leave', label: 'Leave', col: '#6e7a6a' },
];

export interface NoteObjective { kicker?: string; text: string; steps: { text: string; done?: boolean }[]; hint?: string }
/** what the notebook reads and writes (the pause menu provides it) */
export interface NoteHost {
  get(k: string): number | boolean | string;
  set(k: string, v: number | boolean | string): void;
  act(k: 'resume' | 'save' | 'quit'): void;
  objective(): NoteObjective | null;
  history(): string[];
  day(): number;
  /** a sound for a page, a tick, a pencil */
  sfx?(k: 'page' | 'tick' | 'pencil' | 'open' | 'close'): void;
}

type Region = { x: number; y: number; w: number; h: number; kind: 'slider' | 'pick' | 'box' | 'act'; key: string; value?: number | string | boolean; min?: number; max?: number; step?: number };

const PW = 0.13, PH = 0.19, SW = PW * 2;
const CW = 1280, CH = 936, HW = CW / 2;
const BLOCK = 0.011;        // page block thickness under the page surface
const HINGE = 0.0072;       // hinge height for the open/close fold and the turning leaf
const NX = 36;              // columns per page
const smooth = (t: number) => t * t * (3 - 2 * t);
const clamp01 = (t: number) => (t < 0 ? 0 : t > 1 ? 1 : t);
/** the open page surface: rises out of the gutter, flattens, droops a hair at the fore-edge */
const zs = (a: number) => 0.0062 * (1 - Math.exp(-a / 0.011)) - 0.0012 * smooth(clamp01((a - PW * 0.82) / (PW * 0.18)));

function canvas(w: number, h: number): HTMLCanvasElement { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
// r9-story: pixel art. The spread is painted at its texel size (TB design px per texel: 426 x 312), shown nearest, and
// the book is held at the distance where one texel covers a whole number of render pixels (screenH: the height of
// the target the view scene is drawn into, set by the pause menu), square to the eye (no tilt, no sway).
const TB = 3, TW = 426, TH = 312, THW = TW / 2;
const TEXEL = PH / TH; // metres per texel on the page
const TAB_W = 72, TAB_H = 22; // r9-story: index tab texels

export class FieldNotebook {
  readonly object = new THREE.Group();
  /** the invisible box the hands hold (arms.setHeld('read', grip, { own: false })) */
  readonly grip: THREE.Mesh;
  tab: NoteTab = 'notes';
  visible = false;
  private book = new THREE.Group();
  private halfL = new THREE.Group();   // the left half's hinge (at HINGE above the gutter)
  private innerL = new THREE.Group();
  private halfR = new THREE.Group();
  private pageL!: THREE.Mesh;
  private pageR!: THREE.Mesh;
  // r13-fonts: the texel spread (paintPx) at INK_K canvas px per texel: pixel type one font pixel per texel, smooth pen
  private base = canvas(TW * INK_K, TH * INK_K);
  private old = canvas(TW * INK_K, TH * INK_K);
  private next = canvas(TW * INK_K, TH * INK_K);
  /** r9-story: the render target's height the view scene is drawn into, and the view camera's fov (pause.ts) */
  screenH = 360;
  fov = 58;
  private baseTex: THREE.CanvasTexture;
  private oldTex: THREE.CanvasTexture;
  private nextTex: THREE.CanvasTexture;
  private leaf: THREE.Mesh;
  private leafBack: THREE.Mesh;
  private leafGeo: THREE.PlaneGeometry;
  private leafT = -1;
  private leafDir = 1;
  private tabs: THREE.Mesh[] = [];
  private tabOut = [0, 0, 0, 0];
  private regions: Region[] = [];
  private hover: Region | null = null;
  private drag: Region | null = null;
  private s = 0;           // 0 down in the coat .. 1 up and open
  private want = 0;
  private t = 0;
  private ray = new THREE.Raycaster();
  private ndc = new THREE.Vector2();
  private hits: THREE.Intersection[] = [];
  private pickables: THREE.Object3D[] = [];
  /** called once it is all the way down again (the hands can let go) */
  onPutAway: (() => void) | null = null;

  constructor(private host: NoteHost) {
    this.object.name = 'field-notebook';
    this.object.add(this.book);
    this.book.add(this.halfL, this.halfR);
    this.halfL.add(this.innerL); this.halfL.position.z = HINGE; this.innerL.position.z = -HINGE;
    this.baseTex = this.tex(this.base); this.oldTex = this.tex(this.old); this.nextTex = this.tex(this.next);
    // ---- leather, page edges, the pages
    const leather = new THREE.MeshStandardMaterial({ map: leatherTex(), roughness: 0.78, metalness: 0.02, color: 0xffffff });
    crunchMaterial(leather, 900, 'face'); // r9-story: 64 px/m, the look worker's face rate
    const edgeM = new THREE.MeshStandardMaterial({ map: edgeTex(), roughness: 0.95 });
    // paper takes the light it is held in (a whisper of self-light so it reads in a dark cabin, never enough to bloom)
    const pageM = new THREE.MeshBasicMaterial({ map: this.baseTex, color: 0xe4e0d8 }); // r9-story: flat, the palette holds
    for (const side of [-1, 1] as const) {
      const half = side < 0 ? this.innerL : this.halfR;
      const page = new THREE.Mesh(pageGeo(side), pageM);
      page.userData.page = side;
      half.add(page);
      half.add(new THREE.Mesh(wallGeo(side), edgeM));
      // the boards stand proud of the block all round (the leather shows round the pages)
      const cover = new THREE.Mesh(new THREE.BoxGeometry(PW + 0.013, PH + 0.017, 0.0036), leather);
      cover.position.set(side * (PW / 2 + 0.0045), 0, -BLOCK - 0.0019);
      half.add(cover);
      if (side < 0) this.pageL = page; else this.pageR = page;
    }
    // the spine, a round of leather behind the gutter
    const spine = new THREE.Mesh(new THREE.CylinderGeometry(0.0075, 0.0075, PH + 0.017, 10, 1, true, Math.PI * 0.5, Math.PI), leather);
    spine.position.set(0, 0, -BLOCK - 0.001);
    spine.rotation.set(0, 0, 0);
    this.book.add(spine);
    // a ribbon out of the gutter at the tail, and a pencil-stub tucked in the band
    const ribbon = new THREE.Mesh(new THREE.PlaneGeometry(0.0045, 0.06, 1, 6), new THREE.MeshStandardMaterial({ color: 0x6e1a14, roughness: 0.45, side: THREE.DoubleSide }));
    { const p = ribbon.geometry.attributes.position as THREE.BufferAttribute; for (let i = 0; i < p.count; i++) { const y = p.getY(i); const k = (0.03 - y) / 0.06; p.setZ(i, -0.006 * k * k); p.setX(i, p.getX(i) + 0.004 * k * k); } ribbon.geometry.computeVertexNormals(); }
    ribbon.position.set(0.006, -PH / 2 - 0.026, 0.003);
    this.halfR.add(ribbon);
    // ---- the index tabs on the right fore-edge
    NOTE_TABS.forEach((tb, i) => {
      // r9-story: pixel tabs, TAB_W x TAB_H texels, flat
      const m = new THREE.Mesh(new THREE.PlaneGeometry(TAB_W * TEXEL, TAB_H * TEXEL), new THREE.MeshBasicMaterial({ map: tabTex(tb.label, tb.col), color: 0xe4e0d8, side: THREE.DoubleSide, transparent: true, alphaTest: 0.5 }));
      m.position.set(PW + 0.004, PH / 2 - 0.026 - i * (TAB_H + 5) * TEXEL, zs(PW) - 0.0035 - i * 0.0006);
      m.userData.tab = tb.id;
      this.halfR.add(m);
      this.tabs.push(m);
    });
    // ---- the turning leaf (front: the page it was; back: the page it will be)
    this.leafGeo = new THREE.PlaneGeometry(PW, PH, 24, 1);
    this.leafGeo.translate(PW / 2, 0, 0);
    const fm = new THREE.MeshBasicMaterial({ map: this.oldTex, color: 0xe4e0d8, side: THREE.FrontSide }); // r9-story: flat
    const bm = new THREE.MeshBasicMaterial({ map: this.nextTex, color: 0xd6d2ca, side: THREE.BackSide });
    this.leaf = new THREE.Mesh(this.leafGeo, fm);
    this.leafBack = new THREE.Mesh(this.leafGeo, bm);
    this.leaf.visible = this.leafBack.visible = false;
    this.leaf.frustumCulled = this.leafBack.frustumCulled = false;
    this.book.add(this.leaf, this.leafBack);
    // ---- the grip box (hands): a little wider and taller than the spread so the thumbs sit on the page margins
    this.grip = new THREE.Mesh(new THREE.BoxGeometry(SW + 0.012, 0.3, 0.02), new THREE.MeshBasicMaterial());
    this.grip.visible = false;
    this.book.add(this.grip);
    this.pickables = [this.pageL, this.pageR, ...this.tabs];
    askFaces(() => { if (this.visible) this.repaint(); });
    this.object.visible = false;
    this.object.traverse((o) => { o.renderOrder = 2; });
    uiPrefs.onChange(() => {
      // the face changed (or came in): the tabs' labels and the open spread are written again
      this.tabs.forEach((m, i) => { const mat = m.material as THREE.MeshBasicMaterial; mat.map?.dispose(); mat.map = tabTex(NOTE_TABS[i].label, NOTE_TABS[i].col); mat.needsUpdate = true; });
      if (this.visible) this.repaint();
    });
    this.pose();
  }

  private tex(c: HTMLCanvasElement): THREE.CanvasTexture {
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.magFilter = THREE.NearestFilter; // r13-fonts: mipmapped, nearest up close
    return t;
  }

  /** shader warm-up (the pause menu compiles it once the game is up, so the first Esc does not stall): every part
   *  drawable for the one compile call, then back as it was */
  warmParts(on: boolean): void {
    if (on) { this.wasVis = [this.object.visible, this.leaf.visible, this.leafBack.visible]; this.object.visible = this.leaf.visible = this.leafBack.visible = true; }
    else if (this.wasVis) { this.object.visible = this.wasVis[0]; this.leaf.visible = this.wasVis[1]; this.leafBack.visible = this.wasVis[2]; this.wasVis = null; }
  }
  private wasVis: boolean[] | null = null;

  /** take it out and open it at a tab */
  show(tab: NoteTab = this.tab): void {
    if (!this.visible) { this.tab = tab; this.paint(this.base, tab); this.baseTex.needsUpdate = true; this.host.sfx?.('open'); }
    else if (tab !== this.tab) this.turnTo(tab);
    this.visible = true; this.object.visible = true; this.want = 1;
  }
  /** close it and put it away */
  hide(): void { if (this.want !== 0 && this.visible) this.host.sfx?.('close'); this.want = 0; this.drag = null; this.hover = null; }
  get up(): number { return this.s; }
  /** the turning leaf's progress 0..1, or -1 (tests) */
  get turning(): number { return this.leafT; }

  /** repaint the open spread (a value changed) */
  repaint(): void { if (this.leafT >= 0) { this.stale = true; return; } this.stale = false; this.paint(this.base, this.tab); this.baseTex.needsUpdate = true; }
  private stale = false;

  update(dt: number): void {
    if (!this.visible) return;
    this.t += dt;
    const sp = this.want > this.s ? 1.6 : 2.2;
    this.s = this.want > this.s ? Math.min(this.want, this.s + dt * sp) : Math.max(this.want, this.s - dt * sp);
    // the leaf
    if (this.leafT >= 0) {
      this.leafT += dt / 0.62;
      if (this.leafT >= 1) {
        this.leafT = -1; this.leaf.visible = this.leafBack.visible = false;
        const g = this.base.getContext('2d')!; g.drawImage(this.next, 0, 0); this.baseTex.needsUpdate = true;
        this.landed();
      } else this.bendLeaf(this.leafT);
    }
    // the tabs: the open one stands proud
    this.tabs.forEach((m, i) => {
      const want = NOTE_TABS[i].id === this.tab ? 1 : this.hoverTab === i ? 0.5 : 0;
      this.tabOut[i] += (want - this.tabOut[i]) * Math.min(1, dt * 10);
      m.position.x = PW + (TAB_W / 2 - 7) * TEXEL + this.tabOut[i] * 6 * TEXEL; // r9-story: the label clear of the page
    });
    this.pose();
    if (this.s <= 0 && this.want === 0) {
      this.visible = false; this.object.visible = false; this.leafT = -1; this.leaf.visible = this.leafBack.visible = false;
      this.onPutAway?.();
    }
  }
  private hoverTab = -1;
  private pending: Region[] | null = null;

  /** rise and open: out of the coat (low, tipped away, turned) to up in both hands, then the boards fall open */
  private pose(): void {
    const s = this.s, rise = smooth(clamp01(s / 0.75)), open = smooth(clamp01((s - 0.45) / 0.55));
    // r9-story: up and open it sits square to the eye, at the distance where a texel is k whole render pixels (the
    // largest k that keeps the boards inside 92 % of the height); no bob or sway once it is up (pixels would swim)
    const tanH = Math.tan(THREE.MathUtils.degToRad(this.fov) / 2), H = Math.max(120, this.screenH);
    const k = Math.max(1, Math.floor((H * 0.92) / (TH + 22)));
    let dist = (TEXEL * H) / (2 * tanH * k);
    dist = Math.max(dist, ((PH + 0.02) / 0.94) / (2 * tanH)); // never bigger than the frame
    const still = rise > 0.999 ? 0 : 1 - rise;
    const bob = Math.sin(this.t * 1.3) * 0.0012 * still, sway = Math.sin(this.t * 0.7) * 0.004 * still;
    this.object.position.set(THREE.MathUtils.lerp(0.06, -0.012, rise), THREE.MathUtils.lerp(-0.34, 0, rise) + bob, THREE.MathUtils.lerp(-0.24, -dist, rise));
    this.object.rotation.set(THREE.MathUtils.lerp(-1.3, 0, rise) + sway * 0.4, THREE.MathUtils.lerp(-0.4, 0, rise) + sway, THREE.MathUtils.lerp(0.35, 0, rise));
    // closed: the left half folded over the right about a hinge just above the pages; it opens as it arrives
    this.halfL.rotation.y = Math.PI * (1 - open) * 0.995;
    // closed, the whole book sits centred on its right half
    this.book.position.x = THREE.MathUtils.lerp(-PW / 2, 0, open);
  }

  // ------------------------------------------------------------------------------------------------ page turns
  private turnTo(tab: NoteTab): void {
    const from = NOTE_TABS.findIndex((t) => t.id === this.tab), to = NOTE_TABS.findIndex((t) => t.id === tab);
    if (this.leafT >= 0) { const g = this.base.getContext('2d')!; g.drawImage(this.next, 0, 0); this.landed(); }
    this.tab = tab;
    this.leafDir = to >= from ? 1 : -1;
    const go = this.old.getContext('2d')!; go.drawImage(this.base, 0, 0);
    this.paint(this.next, tab);
    const gb = this.base.getContext('2d')!;
    // under the leaf: the facing page stays as it was until the leaf lands on it
    const hw = this.base.width / 2, hh = this.base.height; // r12-fonts: the spread's own size
    if (this.leafDir > 0) { gb.drawImage(this.old, 0, 0, hw, hh, 0, 0, hw, hh); gb.drawImage(this.next, hw, 0, hw, hh, hw, 0, hw, hh); }
    else { gb.drawImage(this.next, 0, 0, hw, hh, 0, 0, hw, hh); gb.drawImage(this.old, hw, 0, hw, hh, hw, 0, hw, hh); }
    this.baseTex.needsUpdate = true; this.oldTex.needsUpdate = true; this.nextTex.needsUpdate = true;
    // forward: the leaf is the old right page (front) carrying the new left page (back); backward, the mirror
    const fm = this.leaf.material as THREE.MeshBasicMaterial, bm = this.leafBack.material as THREE.MeshBasicMaterial;
    const front = this.leafDir > 0 ? this.oldTex : this.nextTex, back = this.leafDir > 0 ? this.nextTex : this.oldTex;
    fm.map = front; bm.map = back;
    front.offset.set(0.5, 0); front.repeat.set(0.5, 1);
    back.offset.set(0.5, 0); back.repeat.set(-0.5, 1);
    front.wrapS = back.wrapS = THREE.ClampToEdgeWrapping;
    fm.needsUpdate = bm.needsUpdate = true;
    this.leafT = 0; this.leaf.visible = this.leafBack.visible = true;
    this.bendLeaf(0);
    this.host.sfx?.('page');
  }

  /** the leaf at t: lifts from its page, curls (the free edge lags), lays over onto the other side */
  private bendLeaf(t: number): void {
    const e = smooth(t), turn = this.leafDir > 0 ? e : 1 - e;
    const p = this.leafGeo.attributes.position as THREE.BufferAttribute;
    const cols = 25, lag = Math.sin(Math.PI * e) * 0.9;
    for (let i = 0; i < cols; i++) {
      // integrate along the leaf from the hinge
      let x = 0, z = 0;
      const steps = i;
      for (let k = 0; k < steps; k++) {
        const u = (k + 0.5) / (cols - 1);
        const phi = Math.PI * turn - this.leafDir * lag * u * u * 0.9 + 0.02;
        x += Math.cos(phi) * (PW / (cols - 1)); z += Math.sin(phi) * (PW / (cols - 1));
      }
      const zz = HINGE + z * 0.98;
      p.setXYZ(i, x, PH / 2, zz); p.setXYZ(i + cols, x, -PH / 2, zz);
    }
    p.needsUpdate = true;
    this.leafGeo.computeVertexNormals();
    this.leafGeo.computeBoundingSphere();
  }

  // ------------------------------------------------------------------------------------------------ the mouse
  /** a pointer event in NDC; returns whether it is over the book and what cursor to show */
  pointer(kind: 'down' | 'move' | 'up', x: number, y: number, cam: THREE.Camera): { over: boolean; cursor: string } {
    if (!this.visible || this.s < 0.95) return { over: false, cursor: 'default' };
    if (kind === 'up') { if (this.drag) this.host.sfx?.('pencil'); this.drag = null; return { over: true, cursor: 'default' }; }
    this.object.updateMatrixWorld(true);
    this.ndc.set(x, y);
    this.ray.setFromCamera(this.ndc, cam);
    this.hits.length = 0;
    this.ray.intersectObjects(this.pickables, false, this.hits);
    const h = this.hits[0];
    // dragging a pencil notch: follow the pointer across the page, even past its ends
    if (this.drag && kind === 'move') {
      const r = this.drag;
      let px: number | null = null;
      if (h?.uv && (h.object === this.pageL || h.object === this.pageR)) px = h.uv.x * CW;
      else {
        // off the page: project onto the page plane
        const pl = new THREE.Plane().setFromNormalAndCoplanarPoint(new THREE.Vector3(0, 0, 1).transformDirection(this.halfR.matrixWorld), new THREE.Vector3().setFromMatrixPosition(this.halfR.matrixWorld));
        const at = this.ray.ray.intersectPlane(pl, new THREE.Vector3());
        if (at) { this.halfR.worldToLocal(at); px = (at.x / SW + 0.5) * CW; }
      }
      if (px !== null) this.setSlider(r, (px - r.x) / r.w);
      return { over: true, cursor: 'grabbing' };
    }
    if (!h) {
      if (this.hover || this.hoverTab >= 0) { this.hover = null; this.hoverTab = -1; this.repaint(); }
      if (kind === 'down' && this.s >= 1) this.host.act('resume');
      return { over: false, cursor: 'default' };
    }
    const tabId = h.object.userData.tab as NoteTab | undefined;
    if (tabId) {
      this.hoverTab = NOTE_TABS.findIndex((t) => t.id === tabId);
      if (kind === 'down' && tabId !== this.tab) this.show(tabId);
      return { over: true, cursor: 'pointer' };
    }
    this.hoverTab = -1;
    if (!h.uv) return { over: true, cursor: 'default' };
    const cx = h.uv.x * CW, cy = (1 - h.uv.y) * CH;
    const r = this.regions.find((q) => cx >= q.x - 8 && cx <= q.x + q.w + 8 && cy >= q.y - 8 && cy <= q.y + q.h + 8) ?? null;
    if (r !== this.hover) { this.hover = r; this.repaint(); }
    if (kind === 'down' && r) this.press(r, cx);
    return { over: true, cursor: r ? (r.kind === 'slider' ? 'ew-resize' : 'pointer') : 'default' };
  }

  private press(r: Region, cx: number): void {
    if (r.kind === 'slider') { this.drag = r; this.setSlider(r, (cx - r.x) / r.w); this.host.sfx?.('pencil'); return; }
    if (r.kind === 'box') { this.host.set(r.key, !this.host.get(r.key)); this.host.sfx?.('tick'); this.repaint(); return; }
    if (r.kind === 'pick') { this.host.set(r.key, r.value!); this.host.sfx?.('tick'); this.repaint(); return; }
    if (r.kind === 'act') { this.host.sfx?.('tick'); this.host.act(r.key as 'resume' | 'save' | 'quit'); }
  }
  private setSlider(r: Region, t: number): void {
    const min = r.min ?? 0, max = r.max ?? 1, st = r.step ?? 0.01;
    const v = Math.round((min + clamp01(t) * (max - min)) / st) * st;
    if (v !== this.host.get(r.key)) { this.host.set(r.key, Number(v.toFixed(3))); this.repaint(); }
  }

  /** test hook: the regions of the open spread (canvas px) and where a region sits in NDC */
  regionsNow(): readonly Region[] { return this.regions; }
  ndcOf(key: string, value?: number | string | boolean, cam?: THREE.Camera, along = 0.5): THREE.Vector2 | null {
    const r = this.regions.find((q) => q.key === key && (value === undefined || q.value === value));
    if (!r || !cam) return null;
    const u = (r.x + r.w * along) / CW, v = (r.y + r.h / 2) / CH;
    const page = u < 0.5 ? this.pageL : this.pageR;
    // find the surface point by its uv (the page is a regular grid)
    const xL = (u - 0.5) * SW, yL = (0.5 - v) * PH;
    const p = new THREE.Vector3(xL, yL, zs(Math.abs(xL)));
    page.updateMatrixWorld(true);
    p.applyMatrix4(page.matrixWorld).project(cam);
    return new THREE.Vector2(p.x, p.y);
  }
  tabNdc(tab: NoteTab, cam: THREE.Camera): THREE.Vector2 {
    const m = this.tabs[NOTE_TABS.findIndex((t) => t.id === tab)];
    m.updateMatrixWorld(true);
    const p = new THREE.Vector3(0.006, 0, 0).applyMatrix4(m.matrixWorld).project(cam);
    return new THREE.Vector2(p.x, p.y);
  }

  // ------------------------------------------------------------------------------------------------ the pages
  private paint(c: HTMLCanvasElement, tab: NoteTab): void {
    if (c.width === TW * INK_K) { this.paintPx(c, tab); return; } // r9-story; r13-fonts: at INK_K
    const g = c.getContext('2d')!;
    const regions: Region[] = [];
    paper(g, 0, 0, HW, CH, 11 + tab.length, { rule: 40, y0: 150, margin: 74 });
    paper(g, HW, 0, HW, CH, 29 + tab.length, { rule: 40, y0: 150 });
    // the gutter's shade
    const gs = g.createLinearGradient(HW - 110, 0, HW + 110, 0);
    gs.addColorStop(0, 'rgba(60,40,20,0)'); gs.addColorStop(0.36, 'rgba(60,40,20,.14)'); gs.addColorStop(0.47, 'rgba(50,32,16,.36)'); gs.addColorStop(0.5, 'rgba(30,18,8,.58)'); gs.addColorStop(0.53, 'rgba(50,32,16,.36)'); gs.addColorStop(0.64, 'rgba(60,40,20,.14)'); gs.addColorStop(1, 'rgba(60,40,20,0)');
    g.fillStyle = gs; g.fillRect(HW - 110, 0, 220, CH);
    // page heads: the tab's name, a red rule; the page numbers
    const pageNo = 12 + NOTE_TABS.findIndex((t) => t.id === tab) * 2;
    ink(g, String(pageNo), 40, CH - 34, 24, { color: INK_2 }); ink(g, String(pageNo + 1), CW - 40, CH - 34, 24, { color: INK_2, align: 'right' });
    const H = (x: number, t: string, sub?: string) => {
      ink(g, t, x, 104, 66, { weight: 600, seed: t.length });
      if (sub) ink(g, sub, x, 142, 25, { color: INK_2, italic: true });
      hand(g, x, 118, x + Math.min(260, 30 + t.length * 26), 115, { color: RED, width: 2.2, seed: t.length + 3 });
    };
    const P = this.hover;
    const isHover = (key: string, value?: unknown) => !!P && P.key === key && (value === undefined || P.value === value);
    const row = (x: number, y: number, label: string) => ink(g, label, x, y, 36, { weight: 500 });
    const slider = (x: number, y: number, label: string, key: string, min: number, max: number, step: number, fmt: (v: number) => string) => {
      row(x, y, label);
      const v = Number(this.host.get(key)), sx = x + 205, sw = 225;
      pencilSlider(g, sx, y - 10, sw, (v - min) / (max - min), key.length);
      ink(g, fmt(v), sx + sw + 20, y, 28, { color: INK_2, italic: true });
      if (isHover(key)) hand(g, sx, y + 12, sx + sw, y + 13, { color: 'rgba(126,38,24,.35)', width: 1.4, seed: 3 });
      regions.push({ x: sx, y: y - 30, w: sw, h: 40, kind: 'slider', key, min, max, step });
    };
    const picks = (x: number, y: number, label: string, key: string, opts: [string | number, string][], px = 27, gap = 26) => {
      if (label) row(x, y, label);
      let cx = x + (label ? 205 : 0);
      const cur = this.host.get(key);
      for (const [v, t] of opts) {
        const w = inkWidth(t, px, { weight: v === cur ? 600 : 500 }); // r13-fonts
        ink(g, t, cx, y, px, { color: v === cur ? INK : INK_2, weight: v === cur ? 600 : 500 });
        if (v === cur) ring(g, cx + w / 2, y - px * 0.33, w / 2 + 9, px * 0.6, String(v).length * 7 + 1);
        else if (isHover(key, v)) hand(g, cx, y + 7, cx + w, y + 8, { color: 'rgba(126,38,24,.45)', width: 1.6, seed: 9 });
        regions.push({ x: cx - 6, y: y - px, w: w + 12, h: px + 12, kind: 'pick', key, value: v });
        cx += w + gap;
      }
    };
    const check = (x: number, y: number, label: string, key: string) => {
      const on = !!this.host.get(key);
      box(g, x, y - 27, 29, on, key.length * 5);
      const w = ink(g, label, x + 50, y, 35, { color: on ? INK : INK_2 });
      if (isHover(key)) hand(g, x + 50, y + 8, x + 50 + w, y + 9, { color: 'rgba(126,38,24,.4)', width: 1.4, seed: 4 });
      regions.push({ x: x - 6, y: y - 34, w: w + 64, h: 46, kind: 'box', key });
    };
    const act = (x: number, y: number, label: string, key: string, px = 40) => {
      const w = ink(g, label, x, y, px, { weight: 600, italic: true });
      hand(g, x, y + 10, x + (isHover(key) ? w : w * 0.35), y + 9, { color: RED, width: 2.4, seed: key.length });
      regions.push({ x: x - 8, y: y - px, w: w + 16, h: px + 16, kind: 'act', key });
      return w;
    };

    if (tab === 'notes') {
      const day = this.host.day();
      H(110, 'Notes', `Septembre · jour ${day + 1}`);
      const o = this.host.objective();
      let y = 230;
      if (!o) { ink(g, 'Nothing pressing.', 110, y, 42, { italic: true, color: INK_2 }); y += 58; ink(g, 'Keep the stove fed.', 110, y, 36, { color: INK_2 }); }
      else {
        if (o.kicker) { ink(g, o.kicker.toUpperCase(), 110, y - 38, 23, { color: RED, weight: 600, max: HW - 170 }); }
        y = inkWrap(g, o.text, 110, y + 12, 46, HW - 160, 52, { weight: 600 }) + 24;
        o.steps.forEach((st, i) => {
          box(g, 112, y - 27, 27, !!st.done, i * 11 + 3);
          const yy = y;
          const end = inkWrap(g, st.text, 158, y, 34, HW - 200, 42, { color: st.done ? INK_2 : INK });
          if (st.done) strike(g, 158, yy - 10, Math.min(HW - 200, inkWidth(st.text, 34)), i + 5); // r13-fonts
          y = end + 8;
        });
        if (o.hint) { y += 10; inkWrap(g, '— ' + o.hint, 120, y, 31, HW - 180, 38, { color: PENCIL, italic: true, maxLines: 3 }); }
      }
      // the facing page: what is done, struck through, and a doodle of the treeline
      H(HW + 70, 'Done');
      const hist = this.host.history().slice(-8).reverse();
      let hy = 222;
      if (!hist.length) ink(g, 'Not yet.', HW + 74, hy, 36, { italic: true, color: INK_2 });
      for (const t of hist) { const w = Math.min(HW - 150, inkWidth(t, 31)); // r13-fonts
        ink(g, t, HW + 74, hy, 31, { color: INK_2, max: HW - 150 }); strike(g, HW + 74, hy - 9, w, t.length); hy += 46; }
      doodle(g, HW + 90, CH - 190, HW - 200, 120, 7);
      ink(g, 'Kettle Lake, from the dock', HW + 96, CH - 56, 26, { italic: true, color: INK_2 });
    } else if (tab === 'settings') {
      H(110, 'Settings', 'in pencil, so it can change');
      let y = 244;
      slider(110, y, 'Mouse', 'sensitivity', 0.3, 2.5, 0.05, (v) => v.toFixed(1) + '×'); y += 78;
      slider(110, y, 'Volume', 'volume', 0, 1, 0.02, (v) => `${Math.round(v * 100)}`); y += 84;
      picks(110, y, 'Quality', 'quality', [['low', 'Low'], ['medium', 'Med'], ['high', 'High'], ['ultra', 'Ultra']], 28, 27); y += 80;
      picks(110, y, 'Texture', 'crunch', [['off', 'off'], ['subtle', 'subtle'], ['strong', 'strong']], 28, 30); y += 84;
      check(112, y, 'Shadows', 'shadows'); check(412, y, 'Painted', 'paintLook'); y += 66; // r13-look
      check(112, y, 'Motion blur', 'motionBlur'); y += 78;
      slider(110, y, 'Blur', 'blurStrength', 0, 2, 0.1, (v) => v.toFixed(1));
      // the facing page: the words
      H(HW + 70, 'The words');
      let ry = 244;
      picks(HW + 70, ry, 'Text size', 'uiScale', [[0.9, 'S'], [1, 'M'], [1.2, 'L'], [1.4, 'XL']], 32, 32); ry += 74;
      check(HW + 72, ry, 'High contrast', 'contrast'); ry += 58;
      check(HW + 72, ry, 'Objective marker', 'marker'); ry += 58;
      check(HW + 72, ry, 'Name the speakers', 'captions'); ry += 76;
      row(HW + 70, ry, 'Font'); ry += 50;
      const cur = this.host.get('face');
      UI_FACES.forEach((f, i) => {
        const col = i % 2, x = HW + 80 + col * 262, y2 = ry + Math.floor(i / 2) * 52;
        const w = typeText(g, f.name, x, y2, { face: f.pix, size: 31, color: f.id === cur ? INK : INK_2, maxW: 232 }).w; // r13-fonts (the pre-r9 painter; unused)
        if (f.id === cur) ring(g, x + w / 2, y2 - 10, w / 2 + 12, 22, i + 2);
        else if (isHover('face', f.id)) hand(g, x, y2 + 8, x + w, y2 + 9, { color: 'rgba(126,38,24,.45)', width: 1.6, seed: i });
        regions.push({ x: x - 6, y: y2 - 30, w: w + 12, h: 42, kind: 'pick', key: 'face', value: f.id });
      });
    } else if (tab === 'keys') {
      H(110, 'Keys', 'what the hands know');
      const L: [string, string][] = [['W A S D', 'walk'], ['Shift', 'run'], ['Ctrl', 'crouch'], ['E', 'use, take, talk'], ['Left click', 'swing, place'], ['Right click', 'look closer'], ['Q', 'set it down'], ['R', 'turn it'], ['B', 'pocket it']];
      const R: [string, string][] = [['1 – 5', 'the belt'], ['F', 'flashlight'], ['Tab', 'the phone'], ['J', 'the Book'], ['I', 'the pack'], ['Space', 'jump, hold to skip'], ['Esc', 'this notebook']];
      let y = 230;
      for (const [k, v] of L) { ink(g, k, 110, y, 33, { weight: 600 }); ink(g, v, 318, y, 33, { color: INK_2, max: HW - 350 }); y += 70; }
      H(HW + 70, 'More');
      y = 230;
      for (const [k, v] of R) { ink(g, k, HW + 70, y, 33, { weight: 600 }); ink(g, v, HW + 240, y, 33, { color: INK_2, max: HW - 290 }); y += 70; }
    } else {
      H(110, 'Leave', 'or don’t');
      let y = 280;
      act(110, y, 'Back to the bush', 'resume', 44); y += 110;
      act(110, y, 'Write the day down', 'save', 40); ink(g, 'saves the game', 116, y + 44, 27, { color: INK_2, italic: true }); y += 130;
      act(110, y, 'Go back to the start', 'quit', 40); ink(g, 'to the title (unsaved days are lost)', 116, y + 44, 27, { color: INK_2, italic: true, max: HW - 160 });
      inkWrap(g, 'The bush waits. It is good at waiting.', HW + 80, 330, 46, HW - 160, 58, { italic: true, color: INK_2 });
      ink(g, '— R.T.', HW + 90, 490, 34, { color: RED, italic: true });
      ink(g, 'A click off the page', HW + 80, CH - 126, 27, { color: INK_2, italic: true });
      ink(g, 'puts it back in the coat.', HW + 80, CH - 92, 27, { color: INK_2, italic: true });
    }
    if (tab === 'settings') askFaces(() => { if (this.visible) this.repaint(); });
    if (c === this.base) this.regions = regions;
    else this.pending = regions;
  }

  // ------------------------------------------------------------------------------------------------ r9-story: pixel pages
  /** the spread in pixel art: texel coordinates (left page 0..212, right 213..425), regions back in design px */
  private paintPx(c: HTMLCanvasElement, tab: NoteTab): void {
    const g = c.getContext('2d')!;
    g.setTransform(INK_K, 0, 0, INK_K, 0, 0); g.imageSmoothingEnabled = true; // r13-fonts: texel units on a K-times canvas
    g.clearRect(0, 0, TW, TH);
    const regions: Region[] = [];
    const reg = (x: number, y: number, w: number, h: number, r: Omit<Region, 'x' | 'y' | 'w' | 'h'>) => regions.push({ x: x * TB, y: y * TB, w: w * TB, h: h * TB, ...r } as Region);
    const ti = NOTE_TABS.findIndex((t) => t.id === tab);
    pxPaper(g, 0, 0, THW, TH, 11 + ti, { rule: 18, y0: 62, margin: 17 });
    pxPaper(g, THW, 0, TW - THW, TH, 29 + ti, { rule: 18, y0: 62 });
    // the gutter: darker toward the fold (crisp dithers it)
    const gs = g.createLinearGradient(THW - 26, 0, THW + 26, 0);
    gs.addColorStop(0, 'rgba(60,40,20,0)'); gs.addColorStop(0.4, 'rgba(60,40,20,.2)'); gs.addColorStop(0.5, 'rgba(30,18,8,.62)'); gs.addColorStop(0.6, 'rgba(60,40,20,.2)'); gs.addColorStop(1, 'rgba(60,40,20,0)');
    g.fillStyle = gs; g.fillRect(THW - 26, 0, 52, TH);
    const pageNo = 12 + ti * 2;
    pxText(g, String(pageNo), 10, TH - 7, { color: PAL.ink2 }); pxText(g, String(pageNo + 1), TW - 10, TH - 7, { color: PAL.ink2, align: 'right' });
    const H = (x: number, t: string, sub?: string) => {
      const w = pxText(g, t, x, 38, { size: 32 });
      pxLine(g, x, 42, x + w + 4, 42, PAL.red, { wob: true, seed: t.length });
      if (sub) pxText(g, sub, x, 56, { color: PAL.ink2, max: (x < THW ? THW : TW) - x - 14 }); // r9-story: never over the gutter
    };
    const P = this.hover;
    const isHover = (key: string, value?: unknown) => !!P && P.key === key && (value === undefined || P.value === value);
    const L0 = 24, R0 = THW + 18, PWX = THW - L0 - 14; // left margin, right margin, text width
    const slider = (x: number, y: number, label: string, key: string, min: number, max: number, step: number, fmt: (v: number) => string) => {
      pxText(g, label, x, y);
      const v = Number(this.host.get(key)), sx = x + 80, sw = 58;
      pxSlider(g, sx, y - 4, sw, (v - min) / (max - min));
      pxText(g, fmt(v), sx + sw + 7, y, { color: PAL.ink2 });
      if (isHover(key)) pxLine(g, sx, y + 3, sx + sw, y + 3, PAL.red2);
      reg(sx - 2, y - 12, sw + 4, 16, { kind: 'slider', key, min, max, step });
    };
    const picks = (x: number, y: number, key: string, opts: [string | number, string][], gap = 9) => {
      let cx = x;
      const cur = this.host.get(key);
      for (const [v, t] of opts) {
        const on = v === cur;
        const w = pxText(g, t, cx, y, { color: on ? PAL.ink : PAL.ink2 });
        if (on) pxRing(g, cx + w / 2, y - 5, w / 2 + 4, 8, PAL.red, String(v).length * 7 + 1);
        else if (isHover(key, v)) pxLine(g, cx, y + 3, cx + w, y + 3, PAL.red2);
        reg(cx - 3, y - 13, w + 6, 17, { kind: 'pick', key, value: v });
        cx += w + gap;
      }
    };
    const check = (x: number, y: number, label: string, key: string) => {
      const on = !!this.host.get(key);
      pxBox(g, x, y - 9, on);
      const w = pxText(g, label, x + 15, y, { color: on ? PAL.ink : PAL.ink2 });
      if (isHover(key)) pxLine(g, x + 15, y + 3, x + 15 + w, y + 3, PAL.red2);
      reg(x - 2, y - 12, w + 19, 16, { kind: 'box', key });
    };
    const act = (x: number, y: number, label: string, key: string, note?: string) => {
      const w = pxText(g, label, x, y, { size: 16 });
      pxLine(g, x, y + 3, x + (isHover(key) ? w : Math.round(w * 0.35)), y + 3, PAL.red, { wob: true, seed: key.length });
      if (note) pxText(g, note, x + 2, y + 16, { color: PAL.ink2, max: PWX });
      reg(x - 3, y - 13, w + 6, 18, { kind: 'act', key });
    };

    if (tab === 'notes') {
      H(L0, 'Notes', `Septembre - jour ${this.host.day() + 1}`);
      const o = this.host.objective();
      let y = 80;
      if (!o) { pxText(g, 'Nothing pressing.', L0, y, { color: PAL.ink2 }); y += 18; pxText(g, 'Keep the stove fed.', L0, y, { color: PAL.ink2 }); }
      else {
        // r9-story: no chapter framing: a place kicker stays ('Lot 14, Rang 4'), 'Chapter One · ...' and acts do not
        const kick = o.kicker && !/\b(chapter|act|epilogue|prologue)\b/i.test(o.kicker) ? o.kicker : '';
        if (kick) { pxText(g, kick, L0, y, { color: PAL.red, max: PWX }); y += 18; }
        y = pxWrap(g, o.text, L0, y, PWX, { lh: 18 }) + 6;
        o.steps.forEach((st, i) => {
          pxBox(g, L0, y - 9, !!st.done);
          const yy = y;
          const lines = pxWrap(g, st.text, L0 + 14, y, PWX - 14, { lh: 18, color: st.done ? PAL.ink2 : PAL.ink, maxLines: 3 });
          if (st.done) pxLine(g, L0 + 13, yy - 5, L0 + 14 + Math.min(PWX - 14, pxWidth(g, st.text)), yy - 6, PAL.ink, { wob: true, seed: i + 5 });
          y = lines + 2;
        });
        if (o.hint && y < TH - 50) pxWrap(g, '- ' + o.hint, L0 + 4, y + 6, PWX - 4, { lh: 18, color: PAL.pencil, maxLines: 2 });
      }
      H(R0, 'Done');
      const hist = this.host.history().slice(-7).reverse();
      let hy = 80;
      if (!hist.length) pxText(g, 'Not yet.', R0, hy, { color: PAL.ink2 });
      for (const t of hist) { const w = pxText(g, t, R0, hy, { color: PAL.ink2, max: PWX }); pxLine(g, R0 - 1, hy - 5, R0 + w + 1, hy - 6, PAL.ink, { wob: true, seed: t.length }); hy += 18; }
      pxDoodle(g, R0 + 2, TH - 92, PWX - 6, 54, 7);
      pxText(g, 'Kettle Lake, from the dock', R0 + 4, TH - 24, { color: PAL.ink2, max: PWX });
    } else if (tab === 'settings') {
      H(L0, 'Settings', 'in pencil, it can change');
      let y = 82;
      slider(L0, y, 'Mouse', 'sensitivity', 0.3, 2.5, 0.05, (v) => v.toFixed(1) + 'x'); y += 22;
      slider(L0, y, 'Volume', 'volume', 0, 1, 0.02, (v) => `${Math.round(v * 100)}`); y += 22;
      y += 2; // r10-look: the Pixel size slider is gone (full native resolution)
      pxText(g, 'Quality', L0, y); y += 18;
      picks(L0 + 10, y, 'quality', [['low', 'Low'], ['medium', 'Med'], ['high', 'High'], ['ultra', 'Ultra']]); y += 24;
      pxText(g, 'Texture', L0, y); y += 18;
      picks(L0 + 10, y, 'crunch', [['off', 'off'], ['subtle', 'subtle'], ['strong', 'strong']]); y += 24;
      check(L0, y, 'Shadows', 'shadows'); check(L0 + 92, y, 'Painted', 'paintLook'); y += 20; // r13-look
      check(L0, y, 'Motion blur', 'motionBlur'); y += 22;
      slider(L0, y, 'Blur', 'blurStrength', 0, 2, 0.1, (v) => v.toFixed(1));
      H(R0, 'The words');
      let ry = 82;
      pxText(g, 'Text size', R0, ry); picks(R0 + 78, ry, 'uiScale', [[0.9, 'S'], [1, 'M'], [1.2, 'L'], [1.4, 'XL']], 8); ry += 22;
      check(R0, ry, 'High contrast', 'contrast'); ry += 20;
      check(R0, ry, 'Objective marker', 'marker'); ry += 20;
      check(R0, ry, 'Name the speakers', 'captions'); ry += 26;
      pxText(g, 'Font', R0, ry); ry += 18;
      const cur = this.host.get('face');
      UI_FACES.forEach((f, i) => {
        const col = i % 2, x = R0 + 4 + col * 92, y2 = ry + Math.floor(i / 2) * 18;
        let w: number;
        w = typeText(g, f.name, x, y2, { face: f.pix, s: f.em < 12 ? 2 : 1, color: f.id === cur ? PAL.ink : PAL.ink2, maxW: 84 }).w; // r12-fonts: each name in its own face
        if (f.id === cur) pxRing(g, x + w / 2, y2 - 5, w / 2 + 4, 8, PAL.red, i + 2);
        else if (isHover('face', f.id)) pxLine(g, x, y2 + 3, x + w, y2 + 3, PAL.red2);
        reg(x - 3, y2 - 13, w + 6, 17, { kind: 'pick', key: 'face', value: f.id });
      });
    } else if (tab === 'keys') {
      H(L0, 'Keys', 'what the hands know');
      const Lk: [string, string][] = [['W A S D', 'walk'], ['Shift', 'run'], ['Ctrl', 'crouch'], ['E', 'use, take, talk'], ['Left click', 'swing, place'], ['Right click', 'look closer'], ['Q', 'set it down'], ['R', 'turn it'], ['B', 'pocket it']];
      const Rk: [string, string][] = [['1 - 5', 'the belt'], ['F', 'flashlight'], ['Tab', 'the phone'], ['J', 'the Book'], ['I', 'the pack'], ['Space', 'jump, hold to skip'], ['Esc', 'this notebook']];
      let y = 84;
      for (const [k, v] of Lk) { pxText(g, k, L0, y); pxText(g, v, L0 + 80, y, { color: PAL.ink2, max: PWX - 80 }); y += 22; }
      H(R0, 'More');
      y = 84;
      for (const [k, v] of Rk) { pxText(g, k, R0, y); pxText(g, v, R0 + 50, y, { color: PAL.ink2, max: PWX - 50 }); y += 22; }
    } else {
      H(L0, 'Leave', 'or don’t');
      let y = 96;
      act(L0, y, 'Back to the bush', 'resume'); y += 40;
      act(L0, y, 'Write the day down', 'save', 'saves the game'); y += 44;
      act(L0, y, 'Go back to the start', 'quit', 'to the title (unsaved');
      pxText(g, 'days are lost)', L0 + 2, y + 32, { color: PAL.ink2 });
      pxWrap(g, 'The bush waits. It is good at waiting.', R0, 110, PWX, { lh: 20 });
      pxText(g, '- R.T.', R0 + 6, 160, { color: PAL.red });
      pxText(g, 'A click off the page', R0, TH - 42, { color: PAL.ink2 });
      pxText(g, 'puts it back in the coat.', R0, TH - 24, { color: PAL.ink2, max: PWX });
    }
    crisp(c);
    if (tab === 'settings') askFaces(() => { if (this.visible) this.repaint(); });
    if (c === this.base) this.regions = regions;
    else this.pending = regions;
  }
  /** after a turn lands, the regions of the new spread are live */
  private landed(): void { if (this.pending) { this.regions = this.pending; this.pending = null; } if (this.stale) this.repaint(); }
}

// ---------------------------------------------------------------------------------------------- geometry
/** one page surface (side -1 left, +1 right), uv across the whole spread canvas */
function pageGeo(side: -1 | 1): THREE.BufferGeometry {
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  for (let j = 0; j <= 1; j++) for (let i = 0; i <= NX; i++) {
    const a = (i / NX) * PW, x = side * a, y = PH / 2 - j * PH;
    pos.push(x, y, zs(a));
    uv.push(x / SW + 0.5, 1 - j);
  }
  for (let i = 0; i < NX; i++) {
    const a = i, b = i + 1, c = i + NX + 1, d = i + NX + 2;
    if (side > 0) idx.push(a, c, b, b, c, d); else idx.push(a, b, c, b, d, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); g.computeVertexNormals();
  return g;
}
/** the page block's edges: head, tail and fore-edge walls from the surface down to the board */
function wallGeo(side: -1 | 1): THREE.BufferGeometry {
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const quad = (a: number[], b: number[], c: number[], d: number[], u0: number, u1: number) => {
    const o = pos.length / 3;
    pos.push(...a, ...b, ...c, ...d); uv.push(u0, 1, u1, 1, u0, 0, u1, 0);
    idx.push(o, o + 2, o + 1, o + 1, o + 2, o + 3, o, o + 1, o + 2, o + 1, o + 3, o + 2);
  };
  const bot = -BLOCK;
  for (const y of [PH / 2, -PH / 2]) for (let i = 0; i < 12; i++) {
    const a0 = (i / 12) * PW, a1 = ((i + 1) / 12) * PW;
    quad([side * a0, y, zs(a0)], [side * a1, y, zs(a1)], [side * a0, y, bot], [side * a1, y, bot], i / 12, (i + 1) / 12);
  }
  quad([side * PW, PH / 2, zs(PW)], [side * PW, -PH / 2, zs(PW)], [side * PW, PH / 2, bot], [side * PW, -PH / 2, bot], 0, 1);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); g.computeVertexNormals();
  return g;
}

// ---------------------------------------------------------------------------------------------- textures
let leatherCache: THREE.CanvasTexture | null = null;
/** dark oxblood-brown leather: grain, a lighter worn patch where the thumb goes, scuffs, a blind-tooled border */
export function leatherTex(): THREE.CanvasTexture {
  if (leatherCache) return leatherCache;
  const c = canvas(256, 256), g = c.getContext('2d')!, W = new Wob(5);
  g.fillStyle = '#3a2219'; g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 2600; i++) { const x = W.r() * 256, y = W.r() * 256, l = W.r(); g.fillStyle = l < 0.5 ? `rgba(20,10,6,${0.15 + W.r() * 0.2})` : `rgba(120,80,56,${0.06 + W.r() * 0.08})`; g.fillRect(x, y, 1 + W.r() * 2, 1 + W.r() * 1.5); }
  for (let i = 0; i < 14; i++) { const x = W.r() * 256, y = W.r() * 256; g.strokeStyle = `rgba(150,108,78,${0.12 + W.r() * 0.15})`; g.lineWidth = 1; g.beginPath(); g.moveTo(x, y); g.lineTo(x + W.n(30), y + W.n(10)); g.stroke(); }
  const wp = g.createRadialGradient(200, 150, 4, 200, 150, 70); wp.addColorStop(0, 'rgba(140,96,66,.28)'); wp.addColorStop(1, 'rgba(140,96,66,0)'); g.fillStyle = wp; g.fillRect(0, 0, 256, 256);
  g.strokeStyle = 'rgba(16,8,4,.5)'; g.lineWidth = 1.5; g.strokeRect(10.5, 10.5, 235, 235);
  g.strokeStyle = 'rgba(130,90,60,.22)'; g.strokeRect(12.5, 12.5, 231, 231);
  leatherCache = new THREE.CanvasTexture(c); leatherCache.colorSpace = THREE.SRGBColorSpace;
  return leatherCache;
}
function edgeTex(): THREE.CanvasTexture {
  const c = canvas(64, 32), g = c.getContext('2d')!, W = new Wob(3);
  g.fillStyle = '#d8cba9'; g.fillRect(0, 0, 64, 32);
  for (let y = 0; y < 32; y += 1) { g.fillStyle = `rgba(110,90,60,${0.08 + W.r() * 0.14})`; g.fillRect(0, y, 64, 0.6); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
/** every face in the Font list, so each name is written in its own face (once; the page repaints when they are in) */
let facesAsked = false;
function askFaces(then: () => void): void {
  if (facesAsked || typeof document === 'undefined' || !document.fonts) return;
  facesAsked = true;
  try { void Promise.all(UI_FACES.map((f) => document.fonts.load(`31px '${f.id}'`))).then(then, then); } catch { /* fine */ }
}
/** an index tab: a paper tongue in the tab's colour, rounded at the fore-edge (drawn at 4x the tab's texel size); the
 *  label in pixel type (r13-fonts) */
function tabTex(label: string, col: string): THREE.CanvasTexture {
  const K = 4, w = TAB_W * K, h = TAB_H * K;
  const c = canvas(w, h), g = c.getContext('2d')!;
  g.beginPath(); g.roundRect(0, 2, w - 2, h - 4, [0, 18, 18, 0]); g.fillStyle = col; g.fill();
  paper(g, 0, 2, w - 2, h - 4, label.length, { tint: col });
  g.globalCompositeOperation = 'destination-in'; g.beginPath(); g.roundRect(0, 2, w - 2, h - 4, [0, 18, 18, 0]); g.fill();
  g.globalCompositeOperation = 'source-over';
  g.strokeStyle = 'rgba(30,20,12,.4)'; g.lineWidth = 2; g.beginPath(); g.roundRect(1, 3, w - 4, h - 6, [0, 17, 17, 0]); g.stroke();
  const light = col === '#6e7a6a' || col === '#a2503c';
  // r13-fonts: the label in Pixel Operator Bold, one font pixel per tab texel (K canvas px), nearest when magnified
  typeText(g, label, 34, h / 2 + 2, { face: 'ui', px: { pf: 'po', k: K }, bold: true, baseline: 'middle', color: light ? '#f6ecd2' : '#1f1510', maxW: w - 60 });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.magFilter = THREE.NearestFilter;
  return t;
}
/** the smooth tab (unused since r9) */
export function tabTexSmooth(label: string, col: string): THREE.CanvasTexture {
  const c = canvas(192, 166), g = c.getContext('2d')!;
  g.fillStyle = col; g.beginPath(); g.roundRect(0, 4, 186, 158, [0, 26, 26, 0]); g.fill();
  paper(g, 0, 4, 186, 158, label.length, { tint: col });
  g.globalCompositeOperation = 'destination-in'; g.beginPath(); g.roundRect(0, 4, 186, 158, [0, 26, 26, 0]); g.fill();
  g.globalCompositeOperation = 'source-over';
  g.strokeStyle = 'rgba(30,20,12,.35)'; g.lineWidth = 2; g.beginPath(); g.roundRect(1, 5, 184, 156, [0, 25, 25, 0]); g.stroke();
  typeText(g, label, 122, 86, { face: 'ui', size: label.length > 6 ? 32 : 40, bold: true, align: 'center', baseline: 'middle', color: '#1f1510', maxW: 126 }); // r13-fonts
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}
/** r9-story: the treeline across the lake in pixels: spruce spires, the waterline, broken reflections, the moon */
function pxDoodle(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, seed: number): void {
  const R = new Rnd(seed), water = Math.round(y + h * 0.62);
  pxLine(g, x, water, x + w, water, PAL.ink);
  for (let i = 0; i < 22; i++) {
    const tx = Math.round(x + 2 + (i / 21) * (w - 4) + (R.r() - 0.5) * 3), th = Math.round(h * (0.22 + R.r() * 0.36));
    pxLine(g, tx, water - 1, tx, water - th, PAL.ink);
    for (let k = 1; k < th - 2; k += 2) { const sp = Math.max(0, Math.round((k / th) * 3.2)); if (sp) pxLine(g, tx - sp, water - th + k + 1, tx + sp, water - th + k + 1, PAL.ink); }
    for (let k = 2; k < th * 0.5; k += 2) g.fillRect(tx, water + k, 1, 1);
  }
  pxRing(g, x + Math.round(w * 0.8), y + 6, 4, 4, PAL.ink, 3);
}
/** a quick ink doodle: the treeline across the lake and its reflection */
function doodle(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, seed: number): void {
  const W = new Wob(seed);
  const water = y + h * 0.62;
  hand(g, x, water, x + w, water + 2, { width: 1.8, seed: seed + 1 });
  for (let i = 0; i < 26; i++) {
    const tx = x + (i / 25) * w + W.n(6), th = h * (0.25 + W.r() * 0.35);
    hand(g, tx, water - 2, tx, water - th, { width: 1.6, seed: i + 30, wob: 0.6 });
    for (let k = 0; k < 4; k++) { const yy = water - th + (k + 1) * th * 0.2, sp = (k + 1) * th * 0.09; hand(g, tx - sp, yy, tx + sp, yy - 1, { width: 1.3, seed: i * 7 + k, wob: 0.8 }); }
    hand(g, tx, water + 6, tx + W.n(2), water + th * 0.45, { width: 1, color: 'rgba(36,25,19,.35)', seed: i + 60 });
  }
  g.save(); g.strokeStyle = 'rgba(36,25,19,.5)'; g.lineWidth = 1.4; g.beginPath(); g.arc(x + w * 0.78, y + h * 0.12, 12, 0, Math.PI * 2); g.stroke(); g.restore();
}
