// The cab's 3D controls, used with the mouse from the driver's seat (look at a control: the dot and a word show
// it; click to use, hold and drag to move it, scroll to turn it). Everything is a real object on the dash:
//   * gauges with needles: speedometer, tachometer, fuel, coolant; warning lamps (indicators, high beam, battery,
//     oil, brake, fuel); a lit P R N D 2 1 strip; the cluster backlight comes on with the lamps
//   * the ignition key (OFF ACC ON START: the right hand turns it, the starter cranks, it catches or it doesn't)
//   * the column gear lever (drag or scroll through P R N D 2 1), the indicator stalk (drag up / down; it cancels
//     itself when the wheel comes back), the light knob (off, lamps, high beam), the light-bar and work-light rockers,
//     the hazard button, the handbrake handle, the horn in the wheel's centre pad
//   * the radio (./radio.ts): power / volume knob, tuning knob, a dial with a moving needle and an amber backlight
//   * the phone cradle (truck.mounts.phone) on the dash
// The driver's hands (./driverhands.ts) reach for whatever you use. Coordinates are the truck's frame (x left, y up,
// z forward), measured off the cab of pickup.glb (tools/blender/vehicle/build_vehicle.py).
import * as THREE from 'three';
import { input } from '../core/input';
import { audio } from '../audio/audio';
import { hud } from '../ui/hud';
import type { Truck } from './truck';
import type { TruckRadio } from './radio';
import type { DriverHands } from './driverhands';
import { fillType } from '../ui/typeset'; // r13-fonts: pixel type (src/ui/typeset.ts)
import { FONT } from '../ui/type'; // r13-fonts: the pixel font tokens

const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4();
const _ray = new THREE.Raycaster();
const _dir = new THREE.Vector3();

export type Gear = 'P' | 'R' | 'N' | 'D' | '2' | '1';
export const GEARS: Gear[] = ['P', 'R', 'N', 'D', '2', '1'];

/** something on the dash you can use */
interface Control {
  name: string;
  hit: THREE.Object3D;
  label: () => string;
  /** which hand reaches for it, and where (cab frame) */
  hand: 'L' | 'R';
  reachAt: THREE.Vector3;
  click?: () => void;
  /** mouse moved while held (px) */
  drag?: (dx: number, dy: number) => void;
  wheel?: (d: number) => void;
  /** holding the button (the horn) */
  hold?: (on: boolean) => void;
  /** materials that light up while you look at it */
  glow: THREE.MeshStandardMaterial[];
}

// ------------------------------------------------------------------------------------------------ geometry helpers
function roundRect(w: number, h: number, r: number): THREE.Shape {
  const s = new THREE.Shape();
  const x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r);
  s.quadraticCurveTo(x + w, y + h, x + w - r, y + h); s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}
/** a bevelled slab, front face at z = 0 facing +z, depth going back (-z) */
function slab(w: number, h: number, d: number, r: number, bevel = 0.004): THREE.BufferGeometry {
  const g = new THREE.ExtrudeGeometry(roundRect(w, h, r), { depth: d, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 1, curveSegments: 2 });
  g.translate(0, 0, -d);
  return g;
}
/** a knob: lathe profile (r, z) about +z, with grip ribs */
function knob(r: number, len: number, ribs = 18, rib = 0.08): THREE.BufferGeometry {
  const pts = [new THREE.Vector2(0.0001, 0), new THREE.Vector2(r * 0.92, 0), new THREE.Vector2(r, len * 0.12), new THREE.Vector2(r, len * 0.82), new THREE.Vector2(r * 0.86, len), new THREE.Vector2(0.0001, len)];
  const g = new THREE.LatheGeometry(pts, 16);
  g.rotateX(Math.PI / 2);   // lathe axis +y -> +z
  const p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const rr = Math.hypot(x, y);
    if (rr < r * 0.95 || z < len * 0.1 || z > len * 0.85) continue;
    const a = Math.atan2(y, x), k = 1 + rib * Math.max(0, Math.cos(a * ribs)) ** 3;
    p.setXY(i, x * k, y * k);
  }
  g.computeVertexNormals();
  return g;
}
/** a turned cylinder-ish part (r, z) profile about +z */
function turned(profile: [number, number][], seg = 12): THREE.BufferGeometry {
  const g = new THREE.LatheGeometry(profile.map(([r, z]) => new THREE.Vector2(Math.max(0.0001, r), z)), seg);
  g.rotateX(Math.PI / 2);
  return g;
}
/** a tapered rod along +x (stalks, levers) */
function rod(len: number, r0: number, r1: number, seg = 12): THREE.BufferGeometry {
  const g = turned([[0, 0], [r0, 0], [r0 * 0.9 + r1 * 0.1, len * 0.15], [r1, len * 0.85], [r1 * 1.25, len * 0.9], [r1 * 1.3, len], [0, len + r1 * 0.6]], seg);
  g.rotateY(Math.PI / 2);   // +z -> +x
  return g;
}

// ------------------------------------------------------------------------------------------------ painted faces
type DialKind = 'speed' | 'rpm' | 'fuel' | 'temp';
function dialCanvas(kind: DialKind, glow: boolean): HTMLCanvasElement {
  const S = 512, c = document.createElement('canvas');
  c.width = c.height = S;
  const g = c.getContext('2d')!;
  const cx = S / 2, cy = S / 2, R = S * 0.46;
  if (!glow) {
    const grd = g.createRadialGradient(cx, cy * 0.8, 0, cx, cy, R * 1.1);
    grd.addColorStop(0, '#26272a'); grd.addColorStop(0.7, '#151618'); grd.addColorStop(1, '#0b0b0c');
    g.fillStyle = grd; g.fillRect(0, 0, S, S);
    // a little age: dust in the corners of the glass, a faded bezel ring
    g.strokeStyle = 'rgba(120,118,110,0.45)'; g.lineWidth = 6; g.beginPath(); g.arc(cx, cy, R * 1.03, 0, Math.PI * 2); g.stroke();
  } else { g.fillStyle = '#000'; g.fillRect(0, 0, S, S); }
  const ink = glow ? '#ffd9a0' : '#e9e2cf', red = glow ? '#ff6a3a' : '#d24a2a';
  const sweep = kind === 'speed' || kind === 'rpm' ? 240 : 90;
  const a0 = (kind === 'speed' || kind === 'rpm' ? 150 : 135) * Math.PI / 180;
  const ang = (t: number) => a0 + t * sweep * Math.PI / 180;
  const tick = (t: number, len: number, w: number, col: string) => {
    const a = ang(t);
    g.strokeStyle = col; g.lineWidth = w; g.beginPath();
    g.moveTo(cx + Math.cos(a) * R * 0.86, cy + Math.sin(a) * R * 0.86); g.lineTo(cx + Math.cos(a) * R * (0.86 - len), cy + Math.sin(a) * R * (0.86 - len)); g.stroke();
  };
  g.textAlign = 'center'; g.textBaseline = 'middle';
  if (kind === 'speed') {
    for (let v = 0; v <= 160; v += 5) tick(v / 160, v % 20 === 0 ? 0.13 : 0.06, v % 20 === 0 ? 7 : 3, ink);
    g.fillStyle = ink; g.font = `bold 44px ${FONT.big}`; // r13-fonts
    for (let v = 0; v <= 160; v += 20) { const a = ang(v / 160); fillType(g, String(v), cx + Math.cos(a) * R * 0.6, cy + Math.sin(a) * R * 0.6); }
    g.font = `30px ${FONT.ui}`; fillType(g, 'km/h', cx, cy + R * 0.42); // r13-fonts
    g.font = `22px ${FONT.ui}`; g.fillStyle = glow ? '#b08a60' : '#8d887b'; fillType(g, 'mph', cx, cy - R * 0.32); // r13-fonts
  } else if (kind === 'rpm') {
    for (let v = 0; v <= 70; v++) tick(v / 70, v % 10 === 0 ? 0.13 : 0.06, v % 10 === 0 ? 7 : 3, v >= 48 ? red : ink);
    g.strokeStyle = red; g.lineWidth = 16; g.beginPath(); g.arc(cx, cy, R * 0.9, ang(48 / 70), ang(1)); g.stroke();
    g.fillStyle = ink; g.font = `bold 48px ${FONT.big}`; // r13-fonts
    for (let v = 0; v <= 7; v++) { const a = ang(v / 7); g.fillStyle = v >= 5 ? red : ink; fillType(g, String(v), cx + Math.cos(a) * R * 0.6, cy + Math.sin(a) * R * 0.6); }
    g.fillStyle = ink; g.font = `26px ${FONT.ui}`; fillType(g, 'x1000 r/min', cx, cy + R * 0.42); // r13-fonts
  } else {
    for (let v = 0; v <= 8; v++) tick(v / 8, v % 4 === 0 ? 0.16 : 0.08, v % 4 === 0 ? 9 : 5, kind === 'fuel' && v === 0 ? red : kind === 'temp' && v === 8 ? red : ink);
    g.fillStyle = ink; g.font = `bold 64px ${FONT.big}`; // r13-fonts
    const lab = kind === 'fuel' ? ['E', 'F'] : ['C', 'H'];
    const aL = ang(0), aR = ang(1);
    g.fillStyle = kind === 'fuel' ? red : ink; fillType(g, lab[0], cx + Math.cos(aL) * R * 0.55, cy + Math.sin(aL) * R * 0.55);
    g.fillStyle = kind === 'temp' ? red : ink; fillType(g, lab[1], cx + Math.cos(aR) * R * 0.55, cy + Math.sin(aR) * R * 0.55);
    g.fillStyle = ink;
    if (kind === 'fuel') {
      // a pump icon
      g.fillRect(cx - 26, cy + R * 0.25, 40, 56); g.fillRect(cx + 14, cy + R * 0.25 + 10, 18, 8); g.fillRect(cx + 26, cy + R * 0.25 + 10, 8, 36);
      g.fillStyle = glow ? '#000' : '#151618'; g.fillRect(cx - 18, cy + R * 0.25 + 8, 24, 16);
    } else {
      // a thermometer in waves
      g.fillRect(cx - 6, cy + R * 0.2, 12, 50); g.beginPath(); g.arc(cx, cy + R * 0.2 + 56, 14, 0, Math.PI * 2); g.fill();
      g.lineWidth = 5; g.strokeStyle = ink;
      for (const dy of [0, 16]) { g.beginPath(); for (let x = -40; x <= 40; x += 4) g.lineTo(cx + x, cy + R * 0.2 + 82 + dy + Math.sin(x * 0.2) * 4); g.stroke(); }
    }
  }
  return c;
}

/** the glass over a dial: the bezel's shadow falling on the face (alpha), or a soft reflection of the windscreen (glare) */
function lensCanvas(kind: 'shadow' | 'glare'): HTMLCanvasElement {
  const S = 256, c = document.createElement('canvas');
  c.width = c.height = S;
  const g = c.getContext('2d')!;
  g.clearRect(0, 0, S, S);
  if (kind === 'shadow') {
    const r = g.createRadialGradient(S / 2, S / 2 - 18, S * 0.2, S / 2, S / 2, S / 2);
    r.addColorStop(0, 'rgba(0,0,0,0)'); r.addColorStop(0.72, 'rgba(0,0,0,0.12)'); r.addColorStop(1, 'rgba(0,0,0,0.75)');
    g.fillStyle = r; g.beginPath(); g.arc(S / 2, S / 2, S / 2, 0, Math.PI * 2); g.fill();
  } else {
    // the bright band of the windscreen caught in the curved glass, and a smaller second bounce
    g.save(); g.translate(S * 0.36, S * 0.3); g.rotate(-0.55);
    const r = g.createRadialGradient(0, 0, 0, 0, 0, S * 0.32);
    r.addColorStop(0, 'rgba(255,255,255,0.55)'); r.addColorStop(0.5, 'rgba(255,255,255,0.18)'); r.addColorStop(1, 'rgba(255,255,255,0)');
    g.scale(1, 0.28); g.fillStyle = r; g.beginPath(); g.arc(0, 0, S * 0.32, 0, Math.PI * 2); g.fill(); g.restore();
    g.strokeStyle = 'rgba(255,255,255,0.12)'; g.lineWidth = 5; g.beginPath(); g.arc(S / 2, S / 2, S * 0.44, 3.6, 4.5); g.stroke();
  }
  return c;
}
let LENS: { shadow: THREE.MeshBasicMaterial; glare: THREE.MeshBasicMaterial } | null = null;
function lensMats(): { shadow: THREE.MeshBasicMaterial; glare: THREE.MeshBasicMaterial } {
  if (LENS) return LENS;
  const st = smoothTex(lensCanvas('shadow')), gt = smoothTex(lensCanvas('glare'));
  st.colorSpace = gt.colorSpace = THREE.SRGBColorSpace;
  LENS = {
    shadow: new THREE.MeshBasicMaterial({ map: st, transparent: true, depthWrite: false, name: 'cab_glass_shadow' }),
    glare: new THREE.MeshBasicMaterial({ map: gt, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.5, name: 'cab_glass_glare' }),
  };
  LENS.shadow.userData.noMatte = true; LENS.glare.userData.noMatte = true;
  return LENS;
}

function lampCanvas(icons: string[], glow: boolean): HTMLCanvasElement {
  const W = 128 * icons.length, H = 128, c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d')!;
  g.fillStyle = glow ? '#000' : '#0c0c0d'; g.fillRect(0, 0, W, H);
  icons.forEach((ic, i) => {
    const x = i * 128 + 64, y = 64;
    const col = glow ? ({ L: '#3dff6a', R: '#3dff6a', HI: '#3d7dff', BAT: '#ff3a24', OIL: '#ff3a24', BRK: '#ff3a24', FUEL: '#ffb020' } as Record<string, string>)[ic] : '#2a2a2b';
    g.fillStyle = col; g.strokeStyle = col; g.lineWidth = 8; g.lineJoin = 'round';
    g.beginPath();
    if (ic === 'L' || ic === 'R') {
      const s = ic === 'L' ? -1 : 1;
      g.moveTo(x + s * 40, y); g.lineTo(x + s * 4, y - 34); g.lineTo(x + s * 4, y - 14); g.lineTo(x - s * 38, y - 14); g.lineTo(x - s * 38, y + 14); g.lineTo(x + s * 4, y + 14); g.lineTo(x + s * 4, y + 34); g.closePath(); g.fill();
    } else if (ic === 'HI') {
      g.arc(x - 6, y, 26, -Math.PI / 2, Math.PI / 2); g.closePath(); g.fill();
      for (let k = -2; k <= 2; k++) { g.fillRect(x + 26, y + k * 12 - 3, 28, 6); }
    } else if (ic === 'BAT') {
      g.strokeRect(x - 38, y - 22, 76, 50); g.fillRect(x - 28, y - 32, 14, 10); g.fillRect(x + 14, y - 32, 14, 10);
      g.fillRect(x - 28, y - 2, 18, 6); g.fillRect(x + 12, y - 2, 18, 6); g.fillRect(x + 18, y - 8, 6, 18);
    } else if (ic === 'OIL') {
      g.moveTo(x - 44, y + 10); g.lineTo(x - 10, y + 10); g.lineTo(x + 30, y - 12); g.lineTo(x + 44, y - 8); g.stroke();
      g.fillRect(x - 30, y - 18, 40, 28); g.beginPath(); g.arc(x + 46, y + 18, 7, 0, Math.PI * 2); g.fill();
    } else if (ic === 'BRK') {
      g.arc(x, y, 30, 0, Math.PI * 2); g.stroke(); g.font = `bold 40px ${FONT.ui}`; g.textAlign = 'center'; g.textBaseline = 'middle'; fillType(g, 'P', x, y + 2); // r13-fonts
      g.beginPath(); g.arc(x, y, 44, -0.6, 0.6); g.stroke(); g.beginPath(); g.arc(x, y, 44, Math.PI - 0.6, Math.PI + 0.6); g.stroke();
    } else if (ic === 'FUEL') {
      g.fillRect(x - 24, y - 30, 36, 60); g.fillRect(x + 14, y - 18, 16, 6); g.fillRect(x + 24, y - 18, 6, 36);
    }
  });
  return c;
}

function prndCanvas(sel: Gear | null, glow: boolean): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = 384; c.height = 64;
  const g = c.getContext('2d')!;
  g.fillStyle = glow ? '#000' : '#101011'; g.fillRect(0, 0, 384, 64);
  g.font = `bold 44px ${FONT.big}`; g.textAlign = 'center'; g.textBaseline = 'middle'; // r13-fonts
  GEARS.forEach((k, i) => {
    const on = k === sel;
    g.fillStyle = glow ? (on ? '#ffb347' : '#3a2a18') : on ? '#f2e8d0' : '#77746b';
    fillType(g, k, 32 + i * 64, 34);
  });
  return c;
}

function radioCanvas(glow: boolean): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = 1024; c.height = 192;
  const g = c.getContext('2d')!;
  if (!glow) {
    const grd = g.createLinearGradient(0, 0, 0, 192);
    grd.addColorStop(0, '#2b2a28'); grd.addColorStop(1, '#171615');
    g.fillStyle = grd; g.fillRect(0, 0, 1024, 192);
    // brushed trim strip
    g.fillStyle = '#8d8a82'; g.fillRect(0, 0, 1024, 10); g.fillRect(0, 182, 1024, 10);
  } else { g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 192); }
  // the dial window
  const x0 = 200, x1 = 824;
  g.fillStyle = glow ? '#3a2408' : '#d7cfb6'; g.fillRect(x0 - 16, 34, x1 - x0 + 32, 124);
  const ink = glow ? '#ffcf7a' : '#2a2620';
  g.strokeStyle = ink; g.fillStyle = ink; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.font = `bold 26px ${FONT.big}`; // r13-fonts
  fillType(g, 'FM', x0 - 2 + 0, 52); fillType(g, 'MHz', x1, 52);
  for (let f = 88; f <= 108; f += 0.5) {
    const x = x0 + ((f - 88) / 20) * (x1 - x0), big = Math.abs(f - Math.round(f / 2) * 2) < 0.01;
    g.lineWidth = big ? 4 : 2; g.beginPath(); g.moveTo(x, 70); g.lineTo(x, big ? 96 : 86); g.stroke();
    if (big && f > 88 && f < 108) fillType(g, String(f), x, 116);
  }
  g.font = `22px ${FONT.big}`; fillType(g, 'AM  54   60   70   80   100   120   140   160 x10 kHz', (x0 + x1) / 2, 146); // r13-fonts
  if (!glow) {
    g.font = `italic bold 28px ${FONT.ui}`; g.fillStyle = '#c9c2b0'; g.textAlign = 'left'; fillType(g, 'Northland', 40, 100); // r13-fonts
    g.font = `16px ${FONT.ui}`; fillType(g, 'VOL · PWR', 46, 160); g.textAlign = 'right'; fillType(g, 'TUNE', 984, 160); // r13-fonts
  }
  return c;
}

// ------------------------------------------------------------------------------------------------ the cab
export class Cab {
  readonly group = new THREE.Group();
  readonly controls: Control[] = [];
  hover: Control | null = null;
  captured: Control | null = null;
  private moved = 0;
  private pressedT = 0;
  /** key position: 0 off, 1 acc, 2 on, 3 start */
  keyPos = 0;
  private keyA = 0;
  private crankT = -1;
  private crankTries = 0;
  private needles: { o: THREE.Object3D; v: number; k: () => number; min: number; max: number }[] = [];
  private faceMats: THREE.MeshStandardMaterial[] = [];
  private lamps!: { mats: THREE.MeshStandardMaterial[]; on: boolean[] };
  private prnd!: { tex: THREE.CanvasTexture; glowTex: THREE.CanvasTexture; mat: THREE.MeshStandardMaterial; cur: Gear | null };
  private lever!: THREE.Object3D;
  private leverA = 0;
  private stalk!: THREE.Object3D;
  private stalkA = 0;
  private lightKnob!: THREE.Object3D;
  /** 0 off, 1 lamps, 2 high beam */
  lightPos = 0;
  private rockers: { o: THREE.Object3D; on: () => boolean }[] = [];
  private handbrakeH!: THREE.Object3D;
  private hbA = 0;
  private key!: THREE.Object3D;
  private hazardBtn!: THREE.Object3D;
  private radioKnobs!: { vol: THREE.Object3D; tune: THREE.Object3D; needle: THREE.Object3D; face: THREE.MeshStandardMaterial };
  private indicatorTurn = 0;
  private tickT = 0;
  private tickOn = false;
  private hornOn = false;
  private hornV: { stop?: () => void } | null = null;
  hands: DriverHands | null = null;
  radio: TruckRadio | null = null;
  /** the backlight level (0..1), follows the lamps and the dark */
  backlight = 0;
  wantGear: Gear | null = null;
  private wantGearT = 0;

  constructor(readonly t: Truck) {
    this.group.name = 'cab_controls';
    t.sprung.add(this.group);
    this.build();
  }

  // ---------------------------------------------------------------------------------------------- build
  private mat(color: number, rough = 0.7, metal = 0, name = 'cab_plastic'): THREE.MeshStandardMaterial {
    const m = new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, name });
    if (metal > 0.5 || rough < 0.35) m.userData.keepGloss = true;
    return m;
  }
  private add(geo: THREE.BufferGeometry, mat: THREE.Material, parent: THREE.Object3D = this.group, pos?: THREE.Vector3, rot?: THREE.Euler): THREE.Mesh {
    const m = new THREE.Mesh(geo, mat);
    if (pos) m.position.copy(pos);
    if (rot) m.rotation.copy(rot);
    m.castShadow = false; m.receiveShadow = true;
    parent.add(m);
    return m;
  }
  private hitBox(parent: THREE.Object3D, w: number, h: number, d: number, at = new THREE.Vector3()): THREE.Mesh {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), HIT_MAT);
    m.position.copy(at); m.visible = false;
    parent.add(m);
    return m;
  }
  private ctl(c: Omit<Control, 'glow'> & { glow?: THREE.MeshStandardMaterial[] }): Control {
    const cc = { glow: [], ...c } as Control;
    cc.hit.userData.cabControl = cc;
    this.controls.push(cc);
    return cc;
  }

  private build(): void {
    const T = this.t;
    const dark = this.mat(0x161616, 0.62), black = this.mat(0x0b0b0b, 0.5), chrome = this.mat(0xc9c6bf, 0.28, 0.85, 'cab_chrome');
    const satin = this.mat(0x6d6a64, 0.42, 0.6, 'cab_steel');
    // ---- the cluster: a dark panel over the painted one, four dials, lamps, the PRND strip --------------------
    const cl = new THREE.Group();
    cl.position.set(0.364, 1.118, 0.792);
    cl.rotation.set(0.2, Math.PI, 0);      // facing the driver (local +z toward the seat, +x the driver's right), tipped up
    this.group.add(cl);
    const panelMat = this.mat(0x0e0e0f, 0.75);
    this.add(slab(0.39, 0.185, 0.012, 0.03, 0.003), panelMat, cl, new THREE.Vector3(0, 0, -0.004));
    const dial = (kind: DialKind, x: number, y: number, r: number, k: () => number, sweepDeg: number, startDeg: number) => {
      const face = smoothTex(dialCanvas(kind, false)); face.colorSpace = THREE.SRGBColorSpace; face.anisotropy = 8;
      const glow = smoothTex(dialCanvas(kind, true)); glow.colorSpace = THREE.SRGBColorSpace;
      const fm = new THREE.MeshStandardMaterial({ map: face, emissiveMap: glow, emissive: 0xffffff, emissiveIntensity: 0, roughness: 0.55, name: 'cab_dial' });
      this.faceMats.push(fm);
      const g = new THREE.Group(); g.position.set(x, y, 0.002); cl.add(g);
      this.add(new THREE.CircleGeometry(r, 28), fm, g);
      // a turned bezel and the needle's hub
      this.add(turned([[r * 0.995, 0.0], [r * 1.08, 0.0], [r * 1.1, 0.006], [r * 1.0, 0.009]], 28), chrome, g);
      this.add(turned([[0, 0.0], [r * 0.11, 0.0], [r * 0.12, 0.004], [r * 0.09, 0.008], [0, 0.009]], 12), black, g);
      // the needle: a tapered blade, its pivot at the hub (points along +y at zero)
      const ng = new THREE.BufferGeometry();
      const L = r * 0.88, w0 = r * 0.045, w1 = r * 0.012, tail = r * 0.22;
      ng.setAttribute('position', new THREE.Float32BufferAttribute([-w0, -tail, 0, w0, -tail, 0, w1, L, 0, -w0, -tail, 0, w1, L, 0, -w1, L, 0], 3));
      ng.computeVertexNormals();
      const nm = new THREE.MeshStandardMaterial({ color: 0xff5a1e, emissive: 0xff4a12, emissiveIntensity: 0.15, roughness: 0.4, side: THREE.DoubleSide, name: 'cab_needle' });
      this.faceMats.push(nm);
      const piv = new THREE.Group(); piv.position.z = 0.005; g.add(piv);
      this.add(ng, nm, piv);
      // canvas angle: 0 = +x, clockwise (y down); needle rest along +y = canvas -90 deg
      const a0 = -((startDeg + 90) * Math.PI) / 180, sw = (sweepDeg * Math.PI) / 180;
      this.needles.push({ o: piv, v: 0, k, min: a0, max: a0 - sw });
      // behind glass: the bezel's shadow on the face, then the glass catching the windscreen
      const LM = lensMats();
      const sh = this.add(new THREE.CircleGeometry(r * 1.0, 24), LM.shadow, g, new THREE.Vector3(0, 0, 0.0075)); sh.renderOrder = 3;
      const gl = this.add(new THREE.CircleGeometry(r * 1.0, 24), LM.glare, g, new THREE.Vector3(0, 0, 0.0095)); gl.renderOrder = 4;
    };
    const P = T.phys;
    dial('rpm', 0.085, 0.006, 0.055, () => clamp(P.rpm / 7000, 0, 1), 240, 150);
    dial('speed', -0.045, 0.006, 0.06, () => clamp(Math.abs(P.v) * 3.6 / 160, 0, 1), 240, 150);
    dial('fuel', -0.15, 0.036, 0.032, () => clamp(P.fuel, 0, 1), 90, 135);
    dial('temp', -0.15, -0.036, 0.032, () => clamp((P.coolant - 40) / 90, 0, 1), 90, 135);
    // warning lamps (a row under the dials)
    const icons = ['L', 'HI', 'BAT', 'OIL', 'BRK', 'FUEL', 'R'];
    const lampMats: THREE.MeshStandardMaterial[] = [];
    icons.forEach((ic, i) => {
      const tex = smoothTex(lampCanvas([ic], false)); tex.colorSpace = THREE.SRGBColorSpace;
      const glow = smoothTex(lampCanvas([ic], true)); glow.colorSpace = THREE.SRGBColorSpace;
      const m = new THREE.MeshStandardMaterial({ map: tex, emissiveMap: glow, emissive: 0xffffff, emissiveIntensity: 0, roughness: 0.5, name: 'cab_lamp' });
      lampMats.push(m);
      this.add(new THREE.PlaneGeometry(0.016, 0.016), m, cl, new THREE.Vector3(0.105 - i * 0.026 - 0.04, -0.077, 0.003));
    });
    this.lamps = { mats: lampMats, on: icons.map(() => false) };
    // P R N D 2 1
    const pt = smoothTex(prndCanvas(null, false)); pt.colorSpace = THREE.SRGBColorSpace;
    const pg = smoothTex(prndCanvas(null, true)); pg.colorSpace = THREE.SRGBColorSpace;
    const pm = new THREE.MeshStandardMaterial({ map: pt, emissiveMap: pg, emissive: 0xffffff, emissiveIntensity: 0.6, roughness: 0.5, name: 'cab_prnd' });
    this.add(new THREE.PlaneGeometry(0.084, 0.014), pm, cl, new THREE.Vector3(0.02, -0.058, 0.003));
    this.prnd = { tex: pt, glowTex: pg, mat: pm, cur: null };

    // ---- the steering column: key barrel (right), gear lever (right), indicator stalk (left) -------------------
    const hub = new THREE.Vector3(...T.tmeta.pivots.steering_wheel.pos);
    const ax = new THREE.Vector3(...T.tmeta.pivots.steering_wheel.axis).normalize();    // toward the driver
    const col = ax.clone().negate();                                                    // down the column
    const colQ = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, -1), col);
    const colAt = (d: number, x: number, y: number) => hub.clone().addScaledVector(col, d).add(new THREE.Vector3(x, y, 0).applyQuaternion(colQ));
    // the shroud the stalks come out of (a turned cowl round the column)
    const shroud = this.add(turned([[0.0, 0], [0.034, 0], [0.046, 0.02], [0.05, 0.11], [0.06, 0.16], [0.0, 0.17]], 12), dark, this.group, hub.clone().addScaledVector(col, 0.055));
    shroud.quaternion.copy(colQ).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI));
    // ignition: a chrome barrel on the shroud's right flank, facing the driver's right hand
    const keyBase = new THREE.Group();
    keyBase.position.copy(colAt(0.14, -0.058, -0.01));
    keyBase.quaternion.setFromRotationMatrix(_m.lookAt(keyBase.position, new THREE.Vector3(-0.1, 1.25, 0.15), new THREE.Vector3(0, 1, 0)));
    keyBase.rotateY(Math.PI);   // +z out of the barrel toward the hand
    this.group.add(keyBase);
    this.add(turned([[0.0, -0.01], [0.016, -0.01], [0.017, 0.004], [0.013, 0.009], [0.0, 0.009]], 12), chrome, keyBase);
    const key = new THREE.Group(); keyBase.add(key); key.position.z = 0.008;
    const keyMat = this.mat(0xb59a5a, 0.35, 0.8, 'cab_brass_key');
    this.add(new THREE.BoxGeometry(0.003, 0.007, 0.028).translate(0, 0, 0.006), satin, key);
    const head = new THREE.Shape(); head.absarc(0, 0, 0.011, 0, Math.PI * 2, false);
    const hole = new THREE.Path(); hole.absarc(0, 0.005, 0.0025, 0, Math.PI * 2, true); head.holes.push(hole);
    const hg = new THREE.ExtrudeGeometry(head, { depth: 0.003, bevelEnabled: true, bevelThickness: 0.0008, bevelSize: 0.0008, bevelSegments: 1, curveSegments: 6 });
    hg.rotateY(Math.PI / 2); hg.translate(-0.0015, 0.0, 0.03);
    this.add(hg, keyMat, key);
    // the fob: a leather tag on a ring, swinging a little
    const fob = new THREE.Group(); fob.position.set(0, 0.006, 0.03); key.add(fob);
    this.add(new THREE.TorusGeometry(0.008, 0.0012, 4, 10).rotateY(Math.PI / 2), satin, fob, new THREE.Vector3(0, -0.006, 0));
    this.add(slab(0.022, 0.04, 0.003, 0.006, 0.001).rotateY(Math.PI / 2).translate(0, -0.035, 0), this.mat(0x4a2c18, 0.8, 0, 'cab_leather'), fob);
    this.key = key;
    const keyHit = this.hitBox(keyBase, 0.05, 0.05, 0.06, new THREE.Vector3(0, 0, 0.02));
    this.ctl({
      name: 'key', hit: keyHit, hand: 'R', reachAt: keyBase.position.clone().add(new THREE.Vector3(-0.01, 0, -0.03)), glow: [keyMat],
      label: () => (this.crankT >= 0 ? 'Cranking…' : T.running ? 'Switch off' : 'Turn the key'),
      click: () => this.turnKey(),
    });
    // the column shifter: a chrome rod out of the shroud to the right, a black knob
    const lever = new THREE.Group();
    lever.position.copy(colAt(0.1, -0.04, 0.018));
    lever.quaternion.copy(colQ);
    this.group.add(lever);
    const leverArm = new THREE.Group(); lever.add(leverArm);
    const lr = this.add(rod(0.2, 0.007, 0.0055), chrome, leverArm);
    lr.rotation.set(0, Math.PI, 0.16);    // out to the right (-x), a little up
    lr.rotateZ(0);
    const knobM = this.mat(0x101010, 0.38, 0, 'cab_knob');
    const kn = this.add(turned([[0.0, -0.012], [0.012, -0.01], [0.014, 0.0], [0.013, 0.02], [0.0, 0.026]], 12), knobM, leverArm, new THREE.Vector3(-0.2, 0.032, 0));
    kn.rotation.y = -Math.PI / 2;
    this.lever = leverArm;
    const leverHit = this.hitBox(leverArm, 0.1, 0.045, 0.045, new THREE.Vector3(-0.17, 0.028, 0));
    this.ctl({
      name: 'lever', hit: leverHit, hand: 'R', reachAt: lever.position.clone().add(new THREE.Vector3(-0.19, 0.03, 0.0).applyQuaternion(colQ)), glow: [knobM],
      label: () => `Gear: ${T.phys.gear}  (drag / scroll)`,
      drag: (_dx, dy) => { this.leverDrag += dy; if (Math.abs(this.leverDrag) > 26) { this.stepGear(Math.sign(this.leverDrag)); this.leverDrag = 0; } },
      wheel: (d) => this.stepGear(d > 0 ? 1 : -1),
      click: () => { /* a click alone does nothing: it's a lever */ },
    });
    // indicator stalk on the left
    const stalk = new THREE.Group();
    stalk.position.copy(colAt(0.1, 0.045, 0.012));
    stalk.quaternion.copy(colQ);
    this.group.add(stalk);
    const stalkArm = new THREE.Group(); stalk.add(stalkArm);
    const stalkM = this.mat(0x121212, 0.5, 0, 'cab_stalk');
    this.add(rod(0.15, 0.007, 0.0065), stalkM, stalkArm).rotation.z = 0.08;
    this.stalk = stalkArm;
    const stalkHit = this.hitBox(stalkArm, 0.15, 0.04, 0.04, new THREE.Vector3(0.09, 0.008, 0));
    this.ctl({
      name: 'stalk', hit: stalkHit, hand: 'L', reachAt: stalk.position.clone().add(new THREE.Vector3(0.12, 0.012, 0).applyQuaternion(colQ)), glow: [stalkM],
      label: () => (T.indicator < 0 ? 'Indicating left (drag to cancel)' : T.indicator > 0 ? 'Indicating right (drag to cancel)' : 'Indicate (drag up / down)'),
      drag: (_dx, dy) => { this.stalkDrag += dy; if (Math.abs(this.stalkDrag) > 18) { this.setIndicator(this.stalkDrag < 0 ? (T.indicator < 0 ? 0 : 1) : (T.indicator > 0 ? 0 : -1)); this.stalkDrag = 0; } },
      wheel: (d) => this.setIndicator(d < 0 ? (T.indicator < 0 ? 0 : 1) : (T.indicator > 0 ? 0 : -1)),
      click: () => this.setIndicator(T.indicator ? 0 : -1),
    });
    // the horn: the wheel's centre pad
    const hornHit = new THREE.Mesh(new THREE.SphereGeometry(0.05, 10, 8), HIT_MAT);
    hornHit.position.copy(hub).addScaledVector(ax, 0.03); hornHit.visible = false; this.group.add(hornHit);
    this.ctl({ name: 'horn', hit: hornHit, hand: 'R', reachAt: hub.clone().addScaledVector(ax, 0.05), label: () => 'Horn', hold: (on) => this.horn(on) });

    // ---- left of the cluster: the light knob and two rockers ------------------------------------------------
    const lk = new THREE.Group();
    lk.position.set(0.615, 1.06, 0.812);
    lk.rotation.set(0.12, Math.PI, 0);
    this.group.add(lk);
    this.add(turned([[0.0, -0.004], [0.022, -0.004], [0.024, 0.0], [0.02, 0.003], [0.0, 0.003]], 12), chrome, lk);
    const lknob = new THREE.Group(); lk.add(lknob);
    const lkm = this.mat(0x131313, 0.45, 0, 'cab_knob');
    this.add(knob(0.016, 0.02, 14, 0.12), lkm, lknob);
    this.add(new THREE.BoxGeometry(0.003, 0.018, 0.003), this.mat(0xe8e0c8, 0.6), lknob, new THREE.Vector3(0, 0.005, 0.0205));
    this.lightKnob = lknob;
    // the markings round it (painted on the dash)
    const lt = document.createElement('canvas'); lt.width = lt.height = 256;
    { const g = lt.getContext('2d')!; g.clearRect(0, 0, 256, 256); g.fillStyle = '#d8d0bb'; g.font = `bold 34px ${FONT.ui}`; g.textAlign = 'center'; fillType(g, 'O', 128 - 70, 60); fillType(g, '☼', 128, 34); fillType(g, '≡D', 128 + 70, 60); } // r13-fonts
    const ltt = smoothTex(lt); ltt.colorSpace = THREE.SRGBColorSpace;
    this.add(new THREE.PlaneGeometry(0.07, 0.07), new THREE.MeshStandardMaterial({ map: ltt, transparent: true, roughness: 0.8, name: 'cab_decal' }), lk, new THREE.Vector3(0, 0.0, -0.0035));
    const lkHit = this.hitBox(lk, 0.05, 0.05, 0.05, new THREE.Vector3(0, 0, 0.012));
    this.ctl({
      name: 'lights', hit: lkHit, hand: 'L', reachAt: lk.position.clone().add(new THREE.Vector3(0, 0, -0.03)), glow: [lkm],
      label: () => ['Lights: off', 'Lights: on', 'Lights: high beam'][this.lightPos] + '  (click / scroll)',
      click: () => this.setLights((this.lightPos + 1) % 3),
      wheel: (d) => this.setLights(clamp(this.lightPos + (d > 0 ? -1 : 1), 0, 2)),
    });
    const rocker = (x: number, y: number, label: string, on: () => boolean, flip: () => void) => {
      const r = new THREE.Group(); r.position.set(x, y, 0.81); r.rotation.set(0.12, Math.PI, 0); this.group.add(r);
      this.add(slab(0.022, 0.034, 0.006, 0.004, 0.001), black, r);
      const pad = new THREE.Group(); r.add(pad);
      const pm2 = this.mat(0x1e1e1e, 0.5, 0, 'cab_rocker');
      this.add(slab(0.016, 0.026, 0.006, 0.003, 0.0015), pm2, pad, new THREE.Vector3(0, 0, 0.006));
      const dot = new THREE.MeshStandardMaterial({ color: 0x331100, emissive: 0xff8a20, emissiveIntensity: 0, roughness: 0.4, name: 'cab_lamp' });
      this.add(new THREE.PlaneGeometry(0.006, 0.004), dot, pad, new THREE.Vector3(0, 0.007, 0.0075));
      this.rockers.push({ o: pad, on });
      (pad.userData as { dot?: THREE.MeshStandardMaterial }).dot = dot;
      const hit = this.hitBox(r, 0.03, 0.04, 0.03, new THREE.Vector3(0, 0, 0.005));
      this.ctl({ name: label, hit, hand: 'L', reachAt: r.position.clone().add(new THREE.Vector3(0, 0, -0.025)), glow: [pm2], label: () => `${label}: ${on() ? 'on' : 'off'}`, click: () => { flip(); audio.play('flashlight_click', { vol: 0.45, rate: 0.8 }); } });
    };
    rocker(0.585, 0.995, 'Light bar', () => T.lightBar, () => { T.lightBar = !T.lightBar; });
    rocker(0.645, 0.995, 'Work lights', () => T.workLights, () => { T.workLights = !T.workLights; });
    // the hazard button on top of the dash's centre
    const hz = new THREE.Group(); hz.position.set(0.16, 1.215, 0.86); hz.rotation.set(1.2, Math.PI, 0); this.group.add(hz);
    this.add(slab(0.03, 0.022, 0.008, 0.004, 0.001), black, hz);
    const hzm = new THREE.MeshStandardMaterial({ color: 0xa01810, emissive: 0xff3010, emissiveIntensity: 0, roughness: 0.45, name: 'cab_hazard' });
    const tri = new THREE.Shape(); tri.moveTo(-0.007, -0.005); tri.lineTo(0.007, -0.005); tri.lineTo(0, 0.007); tri.closePath();
    this.add(new THREE.ShapeGeometry(tri), hzm, hz, new THREE.Vector3(0, 0, 0.0055));
    this.hazardBtn = hz;
    this.ctl({ name: 'hazards', hit: this.hitBox(hz, 0.04, 0.035, 0.03), hand: 'R', reachAt: hz.position.clone().add(new THREE.Vector3(0, 0.02, -0.02)), glow: [],
      label: () => (T.damage.hazards ? 'Hazards: on' : 'Hazards'), click: () => { T.damage.hazards = !T.damage.hazards; audio.play('flashlight_click', { vol: 0.5, rate: 1.2 }); } });
    // the handbrake: a T handle under the dash, left of the column (it slides out when pulled)
    const hbB = new THREE.Group(); hbB.position.set(0.6, 0.86, 0.73); hbB.rotation.set(0.25, Math.PI, 0); this.group.add(hbB);
    this.add(slab(0.05, 0.03, 0.02, 0.006, 0.002), dark, hbB);
    const hbH = new THREE.Group(); hbB.add(hbH);
    this.add(rod(0.09, 0.005, 0.005).rotateY(-Math.PI / 2), satin, hbH, new THREE.Vector3(0, 0, -0.03));
    const tH = this.add(turned([[0.0, -0.045], [0.01, -0.045], [0.012, -0.04], [0.012, 0.04], [0.01, 0.045], [0.0, 0.045]], 12), knobM, hbH, new THREE.Vector3(0, 0, 0.065));
    tH.rotation.y = Math.PI / 2;
    this.handbrakeH = hbH;
    this.ctl({ name: 'handbrake', hit: this.hitBox(hbH, 0.1, 0.04, 0.12, new THREE.Vector3(0, 0, 0.05)), hand: 'L', reachAt: hbB.position.clone().add(new THREE.Vector3(0, 0, -0.1)), glow: [knobM],
      label: () => (T.phys.handbrake ? 'Release the handbrake' : 'Pull the handbrake'),
      click: () => { T.phys.handbrake = !T.phys.handbrake; audio.play(T.phys.handbrake ? 'veh_handbrake_on' : 'veh_handbrake_off', { pos: T.root.position, vol: 0.6 }); } });

    // ---- the radio in the centre stack ------------------------------------------------------------------------
    const rd = new THREE.Group(); rd.position.set(0.0, 0.985, 0.818); rd.rotation.set(0.08, Math.PI, 0); this.group.add(rd);
    this.add(slab(0.186, 0.056, 0.03, 0.004, 0.002), this.mat(0x1c1b1a, 0.55, 0.2, 'cab_radio'), rd);
    const rf = smoothTex(radioCanvas(false)); rf.colorSpace = THREE.SRGBColorSpace; rf.anisotropy = 8;
    const rg = smoothTex(radioCanvas(true)); rg.colorSpace = THREE.SRGBColorSpace;
    const rfm = new THREE.MeshStandardMaterial({ map: rf, emissiveMap: rg, emissive: 0xffffff, emissiveIntensity: 0, roughness: 0.5, name: 'cab_radio_face' });
    this.add(new THREE.PlaneGeometry(0.18, 0.0338), rfm, rd, new THREE.Vector3(0, 0, 0.0025));
    // the dial needle (red), slides along the window
    const needle = new THREE.Mesh(new THREE.PlaneGeometry(0.0012, 0.016), new THREE.MeshStandardMaterial({ color: 0xff2a10, emissive: 0xff2a10, emissiveIntensity: 0.3, roughness: 0.4, name: 'cab_needle' }));
    needle.position.set(0, 0.003, 0.0032); rd.add(needle);
    const vol = new THREE.Group(); vol.position.set(-0.068, 0, 0.003); rd.add(vol);
    const tune = new THREE.Group(); tune.position.set(0.068, 0, 0.003); rd.add(tune);
    const rkm = this.mat(0x9a968d, 0.35, 0.75, 'cab_knob_steel'), rkm2 = this.mat(0x9a968d, 0.35, 0.75, 'cab_knob_steel');
    this.add(knob(0.011, 0.014, 20, 0.1), rkm, vol);
    this.add(knob(0.011, 0.014, 20, 0.1), rkm2, tune);
    for (const k2 of [vol, tune]) this.add(new THREE.BoxGeometry(0.0016, 0.007, 0.002), this.mat(0x222222, 0.6), k2, new THREE.Vector3(0, 0.006, 0.0145));
    this.radioKnobs = { vol, tune, needle, face: rfm };
    this.faceMats.push(needle.material as THREE.MeshStandardMaterial);
    this.ctl({ name: 'radio_power', hit: this.hitBox(vol, 0.03, 0.03, 0.03, new THREE.Vector3(0, 0, 0.008)), hand: 'R', reachAt: rd.position.clone().add(new THREE.Vector3(0.068, 0, -0.03)), glow: [rkm],
      label: () => (this.radio?.on ? `Radio off · volume ${Math.round((this.radio?.volume ?? 0) * 10)} (scroll)` : 'Radio on'),
      click: () => { this.radio?.toggle(); audio.play('flashlight_click', { vol: 0.4, rate: 0.7 }); },
      wheel: (d) => this.radio?.nudgeVolume(d > 0 ? -0.1 : 0.1),
      drag: (dx, dy) => this.radio?.nudgeVolume((dx - dy) * 0.004),
    });
    this.ctl({ name: 'radio_tune', hit: this.hitBox(tune, 0.03, 0.03, 0.03, new THREE.Vector3(0, 0, 0.008)), hand: 'R', reachAt: rd.position.clone().add(new THREE.Vector3(-0.068, 0, -0.03)), glow: [rkm2],
      label: () => (this.radio ? `${this.radio.freq.toFixed(1)} MHz${this.radio.stationName ? ' · ' + this.radio.stationName : ''}  (drag / scroll)` : 'Tune'),
      wheel: (d) => this.radio?.tune(d > 0 ? -0.2 : 0.2),
      drag: (dx, dy) => this.radio?.tune((dx - dy) * 0.012),
      click: () => { if (!this.radio?.on) this.radio?.toggle(); },
    });

    // ---- the phone cradle: a clamp on a short arm on the dash top, right of the cluster --------------------------
    const pc = new THREE.Group();
    const at = new THREE.Vector3(0.1, 1.205, 0.79);
    pc.position.copy(at);
    const eye = new THREE.Vector3(...T.tmeta.anchors.driverEye);
    pc.quaternion.setFromRotationMatrix(_m.lookAt(eye, at, new THREE.Vector3(0, 1, 0)));  // local +z toward the eye
    this.group.add(pc);
    const cm = this.mat(0x161616, 0.55, 0, 'cab_cradle');
    // the clip on the vent louvres behind it and a short ball-joint stem (in the truck frame)
    this.add(slab(0.04, 0.016, 0.03, 0.004, 0.002), cm, this.group, new THREE.Vector3(at.x, at.y - 0.01, 0.84));
    const stem = this.add(new THREE.CylinderGeometry(0.006, 0.007, 0.05, 10), cm, this.group, new THREE.Vector3(at.x, at.y - 0.005, 0.815));
    stem.rotation.x = Math.PI / 2;
    // the holder: a back plate and two spring jaws (sized for a 75 x 155 mm phone, portrait)
    this.add(slab(0.07, 0.12, 0.006, 0.01, 0.002), cm, pc, new THREE.Vector3(0, 0, -0.008));
    for (const s of [1, -1]) {
      const jaw = this.add(slab(0.012, 0.05, 0.016, 0.004, 0.002), cm, pc, new THREE.Vector3(s * 0.043, 0, 0.004));
      jaw.rotation.y = s * 0.0;
    }
    this.add(slab(0.05, 0.008, 0.014, 0.003, 0.0015), cm, pc, new THREE.Vector3(0, -0.081, 0.003));
    T.mounts.phone.position.copy(at).addScaledVector(_v.set(0, 0, 1).applyQuaternion(pc.quaternion), 0.004);
    T.mounts.phone.quaternion.copy(pc.quaternion);

    // ---- a rear-view mirror needs a glass (mirrors.ts paints it) ----------------------------------------------
    for (const o of this.group.children) o.traverse((c) => { (c as THREE.Mesh).castShadow = false; });
  }
  private leverDrag = 0;
  private stalkDrag = 0;

  // ---------------------------------------------------------------------------------------------- actions
  /** turn the key: the hand goes to it; off -> crank -> (catches) on; on -> off */
  turnKey(): void {
    const T = this.t;
    if (this.crankT >= 0) return;
    this.hands?.reach('R', this.controls.find((c) => c.name === 'key')!.reachAt, 0.9);
    if (T.running) { this.keyPos = 0; setTimeout(() => { T.ignition(false); }, 180); return; }
    this.keyPos = 3;
    this.crankT = 0;
    this.crankTries = 0;
    audio.play('veh_crank_fail', { pos: T.root.position, vol: 0.8 });
  }

  /** shift one detent along P R N D 2 1 (+1 = toward 1) */
  stepGear(d: number): void {
    const T = this.t;
    const i = GEARS.indexOf((this.wantGear ?? T.phys.gear) as Gear);
    const n = clamp(i + d, 0, GEARS.length - 1);
    if (n === i) return;
    this.shiftTo(GEARS[n]);
  }
  /** the hand moves the lever, then the box engages */
  shiftTo(g: Gear): void {
    const T = this.t;
    if ((this.wantGear ?? T.phys.gear) === g) return;
    if (g === 'P' && Math.abs(T.phys.v) > 1.2) { hud.say('<i>Not while it\'s rolling.</i>', 1.2); return; }
    this.hands?.reach('R', this.controls.find((c) => c.name === 'lever')!.reachAt, 0.55);
    this.wantGear = g; this.wantGearT = 0.18;
  }

  setIndicator(d: number): void {
    const T = this.t;
    if (T.indicator === d) return;
    T.indicator = d;
    this.indicatorTurn = 0;
    this.hands?.reach('L', this.controls.find((c) => c.name === 'stalk')!.reachAt, 0.35);
    audio.play('flashlight_click', { vol: 0.35, rate: 1.4 });
  }

  setLights(p: number): void {
    const T = this.t;
    this.lightPos = p;
    T.headlights = p > 0;
    T.highBeam = p === 2;
    this.hands?.reach('L', this.controls.find((c) => c.name === 'lights')!.reachAt, 0.45);
    audio.play('flashlight_click', { vol: 0.5, rate: 0.9 });
  }

  private horn(on: boolean): void {
    this.hornOn = on;
    if (on) this.hornT = 0;
  }
  private hornT = 0;

  /** who touches what: the lights and lever follow the truck when something else changes them (keys, scripts) */
  private sync(): void {
    const T = this.t;
    const want = T.headlights ? (T.highBeam ? 2 : 1) : 0;
    if (want !== this.lightPos) this.lightPos = want;
  }

  // ---------------------------------------------------------------------------------------------- per frame
  update(dt: number, cam: THREE.Camera, seated: boolean, dark: number): void {
    const T = this.t, P = T.phys;
    this.sync();
    // ---- looking at a control
    let hover: Control | null = null;
    if (seated && T.transition < 0) {
      _ray.setFromCamera(CENTER, cam as THREE.PerspectiveCamera);
      _ray.far = 1.4;
      let best = 1e9;
      for (const c of this.controls) {
        c.hit.visible = true;
        const h = _ray.intersectObject(c.hit, false)[0];
        c.hit.visible = false;
        if (h && h.distance < best) { best = h.distance; hover = c; }
      }
    }
    if (this.captured) hover = this.captured;
    if (hover !== this.hover) {
      for (const m of this.hover?.glow ?? []) { m.emissive?.setHex(0x000000); m.emissiveIntensity = 1; }
      this.hover = hover;
    }
    for (const m of this.hover?.glow ?? []) { m.emissive.setRGB(0.12, 0.1, 0.07); m.emissiveIntensity = 0.6 + 0.4 * Math.sin(performance.now() * 0.008); }
    // ---- the mouse on it
    if (seated) {
      if (input.pressed('Mouse0') && this.hover) {
        this.captured = this.hover; this.moved = 0; this.pressedT = 0;
        this.captured.hold?.(true);
        if (this.captured.drag) this.hands?.reach(this.captured.hand, this.captured.reachAt, 99);
      }
      if (this.captured) {
        this.pressedT += dt;
        if (input.held('Mouse0')) {
          const dx = input.mouseDX, dy = input.mouseDY;
          this.moved += Math.abs(dx) + Math.abs(dy);
          if (this.captured.drag && (dx || dy)) this.captured.drag(dx, dy);
        } else {
          const c = this.captured;
          this.captured = null;
          c.hold?.(false);
          if (c.drag) this.hands?.release(c.hand);
          if (this.moved < 6 && c.click) c.click();
          this.leverDrag = 0; this.stalkDrag = 0;
        }
      }
      if (input.wheel && this.hover?.wheel) { this.hover.wheel(input.wheel); if (!this.captured) this.hands?.reach(this.hover.hand, this.hover.reachAt, 0.4); }
    } else if (this.captured) { this.captured.hold?.(false); this.captured = null; }
    T.uiCaptured = !!this.captured?.drag;
    // ---- the key: cranking until it catches (or the battery gives up)
    if (this.crankT >= 0) {
      this.crankT += dt;
      if (this.crankT > 0.75) {
        this.crankTries++;
        if (T.ignition(true)) { this.crankT = -1; this.keyPos = 2; }
        else if (this.crankTries >= 2) { this.crankT = -1; this.keyPos = 2; hud.say('<i>The starter grinds. Nothing.</i>', 1.8); }
        else { this.crankT = 0.2; audio.play('veh_crank_fail', { pos: T.root.position, vol: 0.7 }); }
      }
    } else if (T.running) this.keyPos = 2;
    else if (this.keyPos === 3) this.keyPos = 2;
    const keyTarget = [0, 0.5, 1.0, 1.45][this.keyPos];
    this.keyA = damp(this.keyA, keyTarget, 18, dt);
    this.key.rotation.z = -this.keyA;
    this.key.children[2]?.rotation.set(Math.sin(performance.now() * 0.003) * 0.15 * Math.min(1, Math.abs(P.v) / 5 + T.bump()), 0, 0);
    // ---- the gear lever (P at the top, 1 at the bottom; the box follows a beat after the hand)
    if (this.wantGear) {
      this.wantGearT -= dt;
      if (this.wantGearT <= 0) { T.shift(this.wantGear); this.wantGear = null; }
    }
    const gi = GEARS.indexOf((this.wantGear ?? P.gear) as Gear);
    this.leverA = damp(this.leverA, -gi * 0.1 - 0.12, 16, dt);
    this.lever.rotation.z = this.leverA;
    if (this.prnd.cur !== P.gear) {
      this.prnd.cur = P.gear as Gear;
      const g1 = (this.prnd.tex.image as HTMLCanvasElement).getContext('2d')!, g2 = (this.prnd.glowTex.image as HTMLCanvasElement).getContext('2d')!;
      g1.drawImage(prndCanvas(this.prnd.cur, false), 0, 0); g2.drawImage(prndCanvas(this.prnd.cur, true), 0, 0);
      this.prnd.tex.needsUpdate = true; this.prnd.glowTex.needsUpdate = true;
    }
    // ---- the indicator: ticks, cancels itself after the turn
    this.stalkA = damp(this.stalkA, -T.indicator * 0.18, 18, dt);
    this.stalk.rotation.z = this.stalkA;
    if (T.indicator) {
      const w = P.wheelAngle * T.indicator;    // + while turning the way you signalled (left = +angle)
      const turned = -w;                       // left signal (-1) with a left turn (+angle) -> positive
      if (turned > 0.25) this.indicatorTurn = 1;
      if (this.indicatorTurn && Math.abs(P.wheelAngle) < 0.05) { T.indicator = 0; audio.play('flashlight_click', { vol: 0.3, rate: 1.5 }); }
    }
    const blink = T.indicator !== 0 || T.damage.hazards;
    const on = blink && Math.floor(performance.now() / 380) % 2 === 0;
    if (on !== this.tickOn && blink && seated) audio.play('flashlight_click', { vol: 0.16, rate: on ? 2.1 : 1.7 });
    this.tickOn = on;
    // ---- the knobs, rockers, the handbrake handle, the hazard light
    this.lightKnob.rotation.z = -[0.9, 0, -0.9][this.lightPos] * 0.8;
    for (const r of this.rockers) {
      const o = r.on();
      r.o.rotation.x = damp(r.o.rotation.x, o ? -0.22 : 0.22, 20, dt);
      ((r.o.userData as { dot?: THREE.MeshStandardMaterial }).dot!).emissiveIntensity = o ? 2.2 : 0;
    }
    this.hbA = damp(this.hbA, P.handbrake ? 1 : 0, 14, dt);
    this.handbrakeH.position.z = this.hbA * 0.06;
    const hzM = (this.hazardBtn.children[1] as THREE.Mesh).material as THREE.MeshStandardMaterial;
    hzM.emissiveIntensity = T.damage.hazards && on ? 2.5 : this.hover?.name === 'hazards' ? hzM.emissiveIntensity : 0;
    // ---- gauges: needles with a little lag and bounce, the backlight
    const ign = this.keyPos >= 2 || T.running;
    for (const n of this.needles) {
      const target = ign ? n.k() : 0;
      n.v += (target - n.v) * Math.min(1, dt * 7);
      n.o.rotation.z = n.min + (n.max - n.min) * n.v + (ign ? Math.sin(performance.now() * 0.03) * 0.002 * T.bump() : 0);
    }
    const blT = ign ? clamp((T.headlights ? 0.85 : 0) + dark * 0.6, 0, 1) : 0;
    this.backlight = damp(this.backlight, blT, 6, dt);
    for (const m of this.faceMats) m.emissiveIntensity = m.name === 'cab_needle' ? 0.12 + this.backlight * 1.1 : this.backlight * 0.9;
    this.prnd.mat.emissiveIntensity = ign ? 0.3 + this.backlight * 0.8 : 0;
    // the glass shows the bright day outside, not the dark night
    lensMats().glare.opacity = 0.08 + (1 - dark) * 0.32;
    // warning lamps: L HI BAT OIL BRK FUEL R
    const lit = [T.indicator < 0 && on || T.damage.hazards && on, T.highBeam && T.headlights, ign && !T.running, ign && (!T.running || P.damage.engine < 0.35), ign && P.handbrake, ign && P.fuel < 0.12, T.indicator > 0 && on || T.damage.hazards && on];
    lit.forEach((l, i) => { this.lamps.mats[i].emissiveIntensity = l ? 1.8 : 0; });
    // the radio's face
    if (this.radio) {
      const R = this.radio;
      this.radioKnobs.needle.position.x = -0.0548 + ((R.freq - 88) / 20) * 0.1096;
      this.radioKnobs.tune.rotation.z = -R.freq * 0.9;
      this.radioKnobs.vol.rotation.z = -R.volume * 4;
      this.radioKnobs.face.emissiveIntensity = R.on ? 0.55 + this.backlight * 0.3 : 0;
    }
    // the horn
    if (this.hornOn) {
      this.hornT -= dt;
      if (this.hornT <= 0) { this.hornT = 0.5; audio.play('veh_horn', { pos: T.root.position, vol: 0.9 }); (globalThis as any).__game?.events?.emit?.('horn', T.root.position); }
    }
    void this.hornV;
  }

  /** the label and the dot while seated (game.lateUpdaters: after the game's HUD block) */
  hud(seated: boolean): void {
    if (!seated || this.t.transition >= 0 || !this.t.cameraEnabled) return;
    const c = this.hover;
    if (c) { hud.labelAt = c.hit.getWorldPosition(_w); hud.setLabel(c.label()); }
    hud.showDot(true);
  }
}

const HIT_MAT = new THREE.MeshBasicMaterial({ visible: false });
/** instrument faces, lamps, the dial: painted canvases that stay smooth (the crunch pass leaves them alone) */
function smoothTex(c: HTMLCanvasElement): THREE.CanvasTexture { const t = new THREE.CanvasTexture(c); t.userData.keepSmooth = true; t.anisotropy = 8; return t; }
const CENTER = new THREE.Vector2(0, 0);
void _q; void _dir;
