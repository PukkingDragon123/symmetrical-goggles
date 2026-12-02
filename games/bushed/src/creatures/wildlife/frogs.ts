// FROGS (round 7): green frogs and a few leopard frogs along the lake shore, at the water's edge.
//   on the shore   they sit on the wet margin facing the water, throats pumping (buccal breathing), and turn now and
//                  then with a little hop. Green frogs call their "gunk" (a loose banjo string) from the edge or from
//                  the water, mostly from dusk on and on warm nights, now and then by day; leopard frogs snore
//   flushed        walk the shore and they go off ahead of you one after another: a squeak (green frogs), one or two
//                  leaps and a plop into the shallows, rings spreading. Crouched and slow you get close; stand still
//                  and they forget you. Near you, or after you have tramped by, the chorus hushes
//   in the water   they stay under a while, then come up a few metres out and float with only the eyes and the top
//                  of the head above the surface, legs splayed; crowd them and they dive. Later they kick back to
//                  the edge and climb out
//   cold           below ~5 C they are gone (in the mud); a gunshot sends every frog near it under
// Bodies: one low-poly frog (744 tris: a deformed-sphere body, eye bulges, folded hind legs whose extended pose is a
// second vertex attribute, so the leap is a vertex-shader blend), two InstancedMeshes (green, leopard), pages painted
// in code from field-guide colours and multiplied by the photographed skin grain (detail_skin.png), crunched.
// No per-frame allocation; at most MAX frogs, only near the player.
//   const f = new Frogs(); scene.add(f.object); f.update(world); f.noise(pos, level)
import * as THREE from 'three';
import { crunchTexture } from '../../gfx/crunch';
import type { BeastWorld } from './beasts';

const TAU = Math.PI * 2;
const rnd = (a: number, b: number) => a + Math.random() * (b - a);
const MAX = 16;
type FrogSt = 'off' | 'sit' | 'hop' | 'under' | 'float' | 'swim';
interface Frog {
  sp: 0 | 1; st: FrogSt; t: number; next: number; s: number;
  x: number; y: number; z: number; heading: number; pitch: number; legs: number; throat: number;
  ex: number; ez: number; hx0: number; hy0: number; hz0: number; hx1: number; hy1: number; hz1: number; hdur: number; hh: number; hops: number; water: boolean;
  call: number; calls: number; seed: number; scared: boolean;
}

// ---- the body (frog space: +Z forward, Y up, the ground under the belly at y = 0; a 9 cm green frog)
let EYE_TOP = 0;
function frogGeometry(): THREE.BufferGeometry {
  const P: number[] = [], X: number[] = [], U: number[] = [], T: number[] = [], I: number[] = [];
  const TW = 128, TH = 64;
  const tilt = -0.3, piv = new THREE.Vector3(0, 0.0, -0.03), q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), tilt);
  const tv = new THREE.Vector3();
  const put = (p: THREE.Vector3, e: THREE.Vector3, u: number, v: number, th: number) => { P.push(p.x, p.y, p.z); X.push(e.x, e.y, e.z); U.push(u, v); T.push(th); return P.length / 3 - 1; };
  // body: rings from the rump (j = 0) to the snout (j = NV), seam on the belly
  const NU = 16, NV = 12, L = 0.047;
  // a blunt snout, the widest just behind the head, tapering to a narrow rump (the hip bones' angle)
  const prof = (t: number) => (t < 0 ? Math.pow(Math.max(0, 1 - t * t), 0.55) : Math.pow(Math.max(0, 1 - Math.pow(t, 1.7)), 0.5));
  const base = P.length / 3;
  for (let j = 0; j <= NV; j++) {
    const t = -1 + 2 * j / NV, pr = prof(t);
    const w = 0.0245 * pr * (1 + 0.06 * Math.exp(-(((t - 0.3) / 0.25) ** 2))) * (t < 0 ? 1 + 0.2 * t : 1), h = 0.0125 * pr;
    const hump = 0.0045 * Math.exp(-(((t + 0.35) / 0.28) ** 2));
    for (let i = 0; i <= NU; i++) {
      const a = i / NU * TAU, sx = Math.sin(a), sy = -Math.cos(a);
      const ex = Math.sign(sx) * Math.pow(Math.abs(sx), 0.78);
      const y = sy < 0 ? sy * h * 0.72 : sy * (h + hump) - Math.max(0, t - 0.45) * 0.009 * sy;
      tv.set(ex * w, y + 0.012, t * L).sub(piv).applyQuaternion(q).add(piv);
      // the throat (the chin's underside) swells when it calls and pumps when it breathes
      const th = sy < -0.2 && t > 0.35 && t < 0.92 ? Math.min(1, (-sy - 0.2) * 1.6) * Math.sin(Math.PI * (t - 0.35) / 0.57) : 0;
      put(tv, tv, (i / NU) * 96 / TW, (j / NV), th);
    }
  }
  for (let j = 0; j < NV; j++) for (let i = 0; i < NU; i++) {
    const a = base + j * (NU + 1) + i, b = a + 1, c = a + NU + 1, d = c + 1;
    I.push(a, b, c, b, d, c);
  }
  let minY = 1;
  for (let k = base; k < P.length / 3; k++) minY = Math.min(minY, P[k * 3 + 1]);
  const lift = 0.003 - minY;
  for (let k = base; k < P.length / 3; k++) { P[k * 3 + 1] += lift; X[k * 3 + 1] += lift; }
  // the eyes: bulges on the top of the head, looking out and up (the iris page is an 8 px disc at the page's corner)
  const headT = 0.5, hp = prof(headT), hw = 0.0245 * hp, hh = 0.0125 * hp + 0.012;
  const er = 0.0062;
  for (const s of [1, -1]) {
    const c = new THREE.Vector3(s * hw * 0.62, hh - 0.0005 - Math.max(0, headT - 0.45) * 0.009, headT * L).sub(piv).applyQuaternion(q).add(piv);
    c.y += lift;
    const look = new THREE.Vector3(s * 0.8, 0.45, 0.4).normalize(), e1 = new THREE.Vector3().crossVectors(look, new THREE.Vector3(0, 1, 0)).normalize(), e2 = new THREE.Vector3().crossVectors(e1, look);
    const NE = 8, ME = 6, b0 = P.length / 3;
    for (let j = 0; j <= ME; j++) for (let i = 0; i <= NE; i++) {
      const th = j / ME * Math.PI, ph = i / NE * TAU;
      const d = new THREE.Vector3(Math.sin(th) * Math.cos(ph), Math.cos(th), Math.sin(th) * Math.sin(ph));
      const p = c.clone().addScaledVector(d, er * (d.y < -0.2 ? 0.7 : 1));
      const along = d.dot(look), r = Math.acos(THREE.MathUtils.clamp(along, -1, 1)) / Math.PI;
      const px = d.dot(e1), py = d.dot(e2), pl = Math.hypot(px, py) || 1;
      // the front of the bulge is the eye (iris and pupil, out to r 0.42), the rest of it the head's skin
      if (r < 0.42) put(p, p, (124 - s * (px / pl) * (r / 0.42) * 3.4) / TW, (4 + (py / pl) * (r / 0.42) * 3.4) / TH, 0);
      else put(p, p, (0.42 * 95 + 0.5) / TW, 0.64, 0);
      EYE_TOP = Math.max(EYE_TOP, p.y);
    }
    for (let j = 0; j < ME; j++) for (let i = 0; i < NE; i++) {
      const a = b0 + j * (NE + 1) + i, b = a + 1, cc = a + NE + 1, d = cc + 1;
      I.push(a, b, cc, b, d, cc);
    }
  }
  // the legs: tubes through the folded joints, with the leaping pose in the second attribute
  const tube = (fold0: number[][], ext0: number[][], rad: number[], flat: number[], s: number, uv0: number) => {
    const NR = 6, b0 = P.length / 3, n = fold0.length;
    // mirrored joints first, so each ring is square to its own (mirrored) bone
    const fold = fold0.map((p) => [p[0] * s, p[1], p[2]]), ext = ext0.map((p) => [p[0] * s, p[1], p[2]]);
    const frame = (pts: number[][], k: number) => {
      const a = pts[Math.max(0, k - 1)], b = pts[Math.min(n - 1, k + 1)];
      const tg = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normalize();
      const side = new THREE.Vector3().crossVectors(tg, new THREE.Vector3(0, 1, 0));
      if (side.lengthSq() < 1e-6) side.set(1, 0, 0);
      side.normalize();
      const up = new THREE.Vector3().crossVectors(side, tg).normalize();
      return { side, up };
    };
    let len = 0;
    for (let k = 0; k < n; k++) {
      if (k) len += Math.hypot(fold[k][0] - fold[k - 1][0], fold[k][1] - fold[k - 1][1], fold[k][2] - fold[k - 1][2]);
      const fa = frame(fold, k), fb = frame(ext, k);
      for (let i = 0; i <= NR; i++) {
        const a = i / NR * TAU, cs = Math.cos(a), sn = Math.sin(a);
        const p = new THREE.Vector3(fold[k][0], fold[k][1], fold[k][2]).addScaledVector(fa.side, cs * rad[k] * flat[k]).addScaledVector(fa.up, sn * rad[k]);
        const e = new THREE.Vector3(ext[k][0], ext[k][1], ext[k][2]).addScaledVector(fb.side, cs * rad[k] * flat[k]).addScaledVector(fb.up, sn * rad[k]);
        put(p, e, (96 + (uv0 + (i / NR) * 0.5) * 24) / TW, Math.min(1, len / 0.11), 0);
      }
    }
    for (let k = 0; k < n - 1; k++) for (let i = 0; i < NR; i++) {
      const a = b0 + k * (NR + 1) + i, b = a + 1, c = a + NR + 1, d = c + 1;
      I.push(a, c, b, b, c, d);
    }
  };
  const ly = lift - 0.003;
  // sitting: the thigh forward and out to the knee beside the belly, the shin back to the heel by the hip, the foot
  // forward flat on the ground; leaping: all of it trailing straight out behind
  const hindF = [[0.014, 0.012 + ly, -0.032], [0.04, 0.012 + ly, -0.01], [0.03, 0.006 + ly, -0.04], [0.038, 0.0028, -0.02], [0.049, 0.0015, 0.004]];
  const hindE = [[0.016, 0.013 + ly, -0.034], [0.026, 0.008 + ly, -0.068], [0.029, 0.003 + ly, -0.11], [0.031, 0.0, -0.132], [0.033, -0.002, -0.158]];
  const hindR = [0.0085, 0.0058, 0.0034, 0.0026, 0.0016], hindW = [1, 1, 1, 1.7, 2.6];
  const foreF = [[0.013, 0.012 + ly, 0.016], [0.019, 0.006 + ly, 0.023], [0.018, 0.0015, 0.033], [0.023, 0.001, 0.042]];
  const foreE = [[0.013, 0.012 + ly, 0.016], [0.018, 0.007 + ly, 0.036], [0.018, 0.004, 0.052], [0.019, 0.003, 0.062]];
  const foreR = [0.0042, 0.0032, 0.0022, 0.0012], foreW = [1, 1, 1.5, 2.4];
  for (const s of [1, -1]) { tube(hindF, hindE, hindR, hindW, s, 0); tube(foreF, foreE, foreR, foreW, s, 0.5); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('aExt', new THREE.Float32BufferAttribute(X, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
  g.setAttribute('aThroat', new THREE.Float32BufferAttribute(T, 1));
  g.setIndex(I);
  g.computeVertexNormals();
  return g;
}

// ---- the pages (128 x 64: body 0-96 round the body (belly at the edges, back in the middle) x rump to snout;
// legs 96-120; the eye at (124, 4)); colours from field-guide photographs, times the photographed skin grain
type RGB = [number, number, number];
function paintFrog(sp: 0 | 1, grain: Uint8ClampedArray | null): THREE.DataTexture {
  const W = 128, H = 64, d = new Uint8Array(W * H * 4);
  let rs = 977 + sp * 31;
  const r1 = () => { rs = (rs * 16807) % 2147483647; return rs / 2147483647; };
  const mix = (a: RGB, b: RGB, k: number): RGB => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
  const sm = (a: number, b: number, x: number) => { const t = THREE.MathUtils.clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const G = sp === 0
    ? { back: [88, 92, 52] as RGB, side: [104, 96, 58] as RGB, head: [86, 122, 50] as RGB, belly: [214, 206, 178] as RGB, throat: [205, 190, 98] as RGB, ridge: [126, 122, 76] as RGB, spot: [48, 46, 28] as RGB, leg: [92, 92, 54] as RGB, band: [52, 50, 30] as RGB }
    : { back: [96, 124, 66] as RGB, side: [118, 124, 76] as RGB, head: [100, 128, 66] as RGB, belly: [226, 224, 210] as RGB, throat: [222, 220, 204] as RGB, ridge: [200, 192, 140] as RGB, spot: [40, 50, 28] as RGB, leg: [106, 122, 70] as RGB, band: [44, 54, 30] as RGB };
  // spots: green frogs a few small dark blotches; leopard frogs rows of big round ones, pale-rimmed
  const spots: [number, number, number][] = [];
  const n = sp === 0 ? 16 : 22;
  for (let i = 0; i < n; i++) {
    const u = sp === 0 ? 0.25 + r1() * 0.5 : [0.3, 0.42, 0.5, 0.58, 0.7][i % 5] + (r1() - 0.5) * 0.06;
    spots.push([u * 96, (0.08 + r1() * 0.62) * H, sp === 0 ? 1.2 + r1() * 1.6 : 2.4 + r1() * 1.6]);
  }
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let c: RGB;
    const v = y / (H - 1);
    if (x < 96) {
      const u = x / 95, up = 1 - Math.abs(u - 0.5) * 2; // 1 on the back, 0 on the belly
      c = mix(G.belly, G.side, sm(0.22, 0.42, up));
      c = mix(c, G.back, sm(0.5, 0.72, up));
      // the head and the upper lip green toward the snout (green frogs), the male's yellow throat below
      c = mix(c, G.head, sm(0.62, 0.86, v) * sm(0.3, 0.55, up));
      if (up < 0.25) c = mix(c, G.throat, sm(0.66, 0.85, v) * sm(0.25, 0.05, up) * (sp === 0 ? 0.8 : 0.3));
      // the dorsolateral ridges (pale folds down each side of the back)
      const rd = Math.min(Math.abs(u - 0.36), Math.abs(u - 0.64));
      if (rd < 0.025 && v > (sp === 0 ? 0.3 : 0.1) && v < 0.78) c = mix(c, G.ridge, (1 - rd / 0.025) * (sp === 0 ? 0.55 : 0.85));
      // spots (rimmed pale on leopard frogs), and fine mottling on the sides
      for (const [sx, sy, sr] of spots) {
        const dd = Math.hypot((x - sx) * 0.85, y - sy) / sr;
        if (dd < 1) c = mix(c, G.spot, 0.85 * sm(1, 0.55, dd));
        else if (sp === 1 && dd < 1.35) c = mix(c, G.ridge, 0.35 * sm(1.35, 1.05, dd));
      }
      // soft mottling (not per-texel noise): a few octaves of smooth waves
      const mo = Math.sin(x * 0.55 + Math.sin(y * 0.31) * 2.1) * Math.sin(y * 0.47 + Math.cos(x * 0.23) * 1.7) + 0.5 * Math.sin(x * 1.3 + y * 0.9);
      if (up > 0.15 && up < 0.7 && mo > 0.55) c = mix(c, G.spot, 0.3 * Math.min(1, (mo - 0.55) * 3));
      // the tympanum behind the eye (a round eardrum, the green frog's big), and the lip line
      for (const tu of [0.33, 0.67]) {
        const dt = Math.hypot((u - tu) * 96, (v - 0.7) * H);
        if (dt < 3.4) c = mix(c, sp === 0 ? [96, 76, 44] : [104, 104, 68], sm(3.4, 2.4, dt));
        if (dt < 1.2) c = mix(c, [128, 104, 62], 0.5);
      }
      const lip = Math.min(Math.abs(u - 0.21), Math.abs(u - 0.79));
      if (v > 0.74 && lip < 0.012) c = mix(c, sp === 0 ? [60, 70, 36] : [214, 210, 180], 0.7);
    } else if (x < 120) {
      // legs: the upper side the coat with dark crossbars, the underside pale
      const lu = ((x - 96) / 24) % 0.5 / 0.5, below = Math.abs(lu - 0.75) < 0.2 ? 1 : 0;
      c = mix(G.leg, G.belly, below * 0.75);
      const bar = Math.sin(v * 46 + (x > 108 ? 1.3 : 0));
      if (bar > 0.45 && !below) c = mix(c, G.band, 0.8);
      if (v > 0.86) c = mix(c, [130, 118, 78], 0.4);
    } else {
      // the eye: a gold-bronze iris flecked dark, a black horizontal pupil, dark round the rim
      const ex = x - 123.5, ey = y - 3.5, er = Math.hypot(ex, ey);
      c = y < 8 ? (er < 1.6 && Math.abs(ey) < 1.1 ? [10, 9, 8] : er < 3.3 ? mix([170, 128, 52], [96, 70, 30], r1() * 0.6) : [36, 32, 20]) : G.back;
    }
    // the photographed skin grain (high-passed luminance, 128 = none) and a wet speckle
    let k = 1 + (r1() - 0.5) * 0.03;
    if (grain && x < 120) k *= 1 + (grain[((y * 2) % 256) * 256 + ((x * 2) % 256)] - 128) / 128 * 0.4;
    const o = (y * W + x) * 4;
    d[o] = THREE.MathUtils.clamp(c[0] * k, 0, 255); d[o + 1] = THREE.MathUtils.clamp(c[1] * k, 0, 255); d[o + 2] = THREE.MathUtils.clamp(c[2] * k, 0, 255); d[o + 3] = 255;
  }
  const t = new THREE.DataTexture(d, W, H, THREE.RGBAFormat);
  t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
  t.needsUpdate = true;
  return crunchTexture(t);
}

let grainP: Promise<Uint8ClampedArray | null> | null = null;
function skinGrain(): Promise<Uint8ClampedArray | null> {
  grainP ??= fetch(new URL('assets/textures/creatures/detail_skin.png', document.baseURI).href)
    .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status))))).then((b) => createImageBitmap(b))
    .then((im) => {
      const c = document.createElement('canvas'); c.width = 256; c.height = 256;
      const x = c.getContext('2d')!; x.drawImage(im, 0, 0, 256, 256);
      const px = x.getImageData(0, 0, 256, 256).data, g = new Uint8ClampedArray(256 * 256);
      for (let i = 0; i < g.length; i++) g[i] = px[i * 4];
      return g;
    }).catch(() => null);
  return grainP;
}

function frogMaterial(map: THREE.Texture): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ map, roughness: 0.36, metalness: 0 });
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec3 aExt;\nattribute float aThroat;\nattribute vec2 iP;')
      .replace('#include <begin_vertex>', 'vec3 transformed = mix(position, aExt, iP.x) + objectNormal * (aThroat * iP.y * 0.0075);');
  };
  m.customProgramCacheKey = () => 'frog-r7';
  return m;
}

export class Frogs {
  readonly object = new THREE.Group();
  /** test pages: a fixed number of frogs (null = by place, season and quality); calm = never flushed */
  forced: number | null = null;
  calm = false;
  onEvent: ((ev: string, d: { pos: THREE.Vector3 }) => void) | null = null;
  readonly frogs: Frog[] = [];
  private meshes: THREE.InstancedMesh[] = [];
  private iP: THREE.InstancedBufferAttribute[] = [];
  private rings: { m: THREE.Mesh; t: number; size: number }[] = [];
  private ringN = 0;
  private hush = 0;
  private cnt = [0, 0];
  private time = 0;
  private _m = new THREE.Matrix4(); private _q = new THREE.Quaternion(); private _e = new THREE.Euler(0, 0, 0, 'YXZ');
  private _p = new THREE.Vector3(); private _s = new THREE.Vector3(); private _v = new THREE.Vector3();

  constructor() {
    this.object.name = 'frogs';
    const geo = frogGeometry();
    for (let s = 0; s < 2; s++) {
      const g = geo.clone();
      const a = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 2), 2); a.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute('iP', a); this.iP.push(a);
      const tex = paintFrog(s as 0 | 1, null);
      const m = new THREE.InstancedMesh(g, frogMaterial(tex), MAX);
      m.count = 0; m.frustumCulled = false; m.castShadow = true; m.receiveShadow = true; m.name = s ? 'frogs:leopard' : 'frogs:green';
      // too small to aim at: never in the way of the interaction ray or a bullet
      m.raycast = () => undefined;
      this.meshes.push(m); this.object.add(m);
      void skinGrain().then((gr) => { if (!gr) return; const t2 = paintFrog(s as 0 | 1, gr); (m.material as THREE.MeshStandardMaterial).map = t2; tex.dispose(); });
    }
    const rg = new THREE.RingGeometry(0.93, 1, 32).rotateX(-Math.PI / 2);
    for (let i = 0; i < 8; i++) {
      // lit (a ring catches the sky's light: bright by day, faint at night)
      const m = new THREE.Mesh(rg, new THREE.MeshStandardMaterial({ color: 0xb8c6cc, roughness: 0.2, metalness: 0, transparent: true, opacity: 0, depthWrite: false }));
      m.visible = false; m.renderOrder = 2; m.name = 'frogs:ring'; this.object.add(m);
      this.rings.push({ m, t: 9, size: 1 });
    }
    for (let i = 0; i < MAX; i++) this.frogs.push({ sp: 0, st: 'off', t: 0, next: 0, s: 1, x: 0, y: 0, z: 0, heading: 0, pitch: 0, legs: 0, throat: 0, ex: 0, ez: 0, hx0: 0, hy0: 0, hz0: 0, hx1: 0, hy1: 0, hz1: 0, hdur: 0.3, hh: 0.1, hops: 0, water: false, call: 0, calls: 0, seed: Math.random(), scared: false });
  }

  get active(): number { let n = 0; for (const f of this.frogs) if (f.st !== 'off') n++; return n; }

  /** a loud noise (a gunshot, a tree coming down): every frog near it goes under */
  noise(pos: THREE.Vector3, level: number): void {
    const R = 10 + 30 * level;
    for (const f of this.frogs) {
      if (f.st === 'off' || f.st === 'under' || f.st === 'hop') continue;
      if (Math.hypot(f.x - pos.x, f.z - pos.z) <= R) f.scared = true;
    }
    this.hush = Math.max(this.hush, 40 * level);
  }

  /** the water's edge on the shore line through angle a (from the lake's centre), or false: found walking in a
   *  metre at a time, then halved down to 2 cm; remembered per half degree (the shore does not move) */
  private edges = new Float32Array(720).fill(-1);
  private edge(w: BeastWorld, a: number): boolean {
    const L = w.lake, k = ((Math.round(a / TAU * 720) % 720) + 720) % 720, aa = k / 720 * TAU, sx = Math.sin(aa), sz = Math.cos(aa);
    let r = this.edges[k];
    if (r < 0) {
      const wet = (rr: number) => w.heightAt(L.x + sx * rr, L.z + sz * rr) <= w.waterY + 0.02;
      r = 0;
      for (let ro = L.r * 1.7; ro > 1; ro -= 1) {
        if (!wet(ro)) continue;
        let lo = ro, hi = ro + 1;
        for (let i = 0; i < 6; i++) { const m = (lo + hi) / 2; if (wet(m)) lo = m; else hi = m; }
        r = lo; break;
      }
      this.edges[k] = r;
    }
    if (r <= 0) return false;
    this._v.set(L.x + sx * r, 0, L.z + sz * r);
    return true;
  }
  /** the ground as drawn (where the world says; the smooth height otherwise) */
  private ground(w: BeastWorld, x: number, z: number): number { return (w.groundAt ? w.groundAt(x, z) : w.heightAt(x, z)) + 0.002; }

  /** put a frog at (x, z) now (test pages): on the shore it sits, in the water it floats */
  place(x: number, z: number, w: BeastWorld, sp: 0 | 1 = 0, heading = rnd(0, TAU)): Frog | null {
    const f = this.frogs.find((g) => g.st === 'off'); if (!f) return null;
    f.sp = sp; f.s = rnd(0.9, 1.15); f.x = x; f.z = z; f.heading = heading; f.t = 0; f.next = rnd(2, 6); f.scared = false; f.call = 0; f.calls = 0;
    const L = w.lake; f.ex = L.x; f.ez = L.z;
    if (this.edge(w, Math.atan2(x - L.x, z - L.z))) { f.ex = this._v.x; f.ez = this._v.z; }
    const gy = w.heightAt(x, z);
    if (gy < w.waterY - 0.02) this.float(f, w); else { f.st = 'sit'; f.y = this.ground(w, x, z); f.pitch = 0; }
    return f;
  }

  private spawn(w: BeastWorld): boolean {
    const L = w.lake, P = w.player.pos;
    const pa = Math.atan2(P.x - L.x, P.z - L.z), span = Math.min(Math.PI, 60 / Math.max(5, L.r));
    for (let i = 0; i < 3; i++) {
      const a = pa + rnd(-span, span);
      if (!this.edge(w, a)) continue;
      const ex = this._v.x, ez = this._v.z;
      // back up the shore a little: the wet margin right at the water, in front of the sedges
      const ox = Math.sin(a), oz = Math.cos(a), back = rnd(0.03, 0.28);
      const x = ex + ox * back, z = ez + oz * back, gy = w.heightAt(x, z);
      if (gy < w.waterY || gy > w.waterY + 0.35) continue;
      const d = Math.hypot(x - P.x, z - P.z);
      if (d < 9 || d > 75) continue;
      const f = this.frogs.find((g) => g.st === 'off'); if (!f) return false;
      f.sp = Math.random() < 0.3 ? 1 : 0; f.s = rnd(0.85, 1.2) * (f.sp ? 0.92 : 1);
      f.x = x; f.y = this.ground(w, x, z); f.z = z; f.ex = ex; f.ez = ez; f.pitch = 0; f.legs = 0;
      // facing the water mostly, some along the shore
      f.heading = Math.atan2(ex - x, ez - z) + rnd(-0.9, 0.9);
      f.st = 'sit'; f.t = 0; f.next = rnd(3, 12); f.call = 0; f.calls = 0; f.seed = Math.random(); f.scared = false;
      if (Math.random() < 0.35 && w.heightAt(ex - ox * 1.5, ez - oz * 1.5) < w.waterY - 0.05) { f.x = ex - ox * rnd(0.8, 2.5); f.z = ez - oz * rnd(0.8, 2.5); this.float(f, w); }
      return true;
    }
    return false;
  }

  private hop(f: Frog, w: BeastWorld, dx: number, dz: number, dist: number, hops: number): void {
    const l = Math.hypot(dx, dz) || 1; dx /= l; dz /= l;
    f.hx0 = f.x; f.hy0 = f.y; f.hz0 = f.z;
    f.hx1 = f.x + dx * dist; f.hz1 = f.z + dz * dist;
    const gy = w.heightAt(f.hx1, f.hz1);
    f.water = gy < w.waterY - 0.01;
    f.hy1 = f.water ? w.waterY - 0.05 : this.ground(w, f.hx1, f.hz1);
    f.heading = Math.atan2(dx, dz); f.hdur = 0.22 + dist * 0.14; f.hh = 0.06 + dist * 0.12; f.hops = hops;
    f.st = 'hop'; f.t = 0;
  }

  /** startled on the shore: a squeak, one or two leaps toward the water */
  private flush(f: Frog, w: BeastWorld): void {
    f.scared = false;
    const dx = f.ex - f.x, dz = f.ez - f.z, d = Math.hypot(dx, dz);
    if (f.sp === 0 && Math.random() < 0.6) w.sound('syn_eep', this._p.set(f.x, f.y + 0.05, f.z), 0.8, rnd(0.9, 1.15));
    const leap = rnd(0.55, 0.9);
    this.hop(f, w, dx + rnd(-0.25, 0.25) * d, dz + rnd(-0.25, 0.25) * d, Math.max(leap, Math.min(1.1, d + 0.4)), d + 0.4 > 1.1 ? 1 : 0);
  }

  private float(f: Frog, w: BeastWorld): void {
    f.st = 'float'; f.t = 0; f.next = rnd(25, 90); f.pitch = -0.12; f.legs = 0.5;
    f.y = w.waterY - (EYE_TOP - 0.005) * f.s;
  }

  private dive(f: Frog, w: BeastWorld): void {
    f.scared = false;
    w.sound('syn_plop', this._p.set(f.x, w.waterY, f.z), 0.5, rnd(1.1, 1.4)); this.ring(f.x, f.z, w.waterY, 0.35);
    f.st = 'under'; f.t = 0; f.next = rnd(12, 40);
  }

  private ring(x: number, z: number, y: number, size: number): void {
    const r = this.rings[this.ringN++ % this.rings.length];
    r.t = 0; r.size = size; r.m.position.set(x, y + 0.004, z); r.m.visible = true;
  }

  update(w: BeastWorld): void {
    const dt = Math.min(w.dt, 0.1); this.time += dt;
    const P = w.player.pos, L = w.lake;
    const fromShore = Math.abs(Math.hypot(P.x - L.x, P.z - L.z) - L.r);
    const warm = w.warmth;
    // how many: by quality, the season (none in the cold), and only near the lake
    const want = this.forced ?? (warm < 0.12 || fromShore > 90 ? 0 : Math.round(10 * w.density * Math.min(1, warm * 2)));
    let n = this.active;
    if (this.forced === null && n < want && Math.random() < dt * 2) { if (this.spawn(w)) n++; }
    // the player as the frogs see them: how close before they go
    const pl = w.player, mov = pl.speed;
    const alarmR = mov > 3 ? 7 : pl.crouch && mov < 1.2 ? 2.2 : pl.still > 2.5 ? 1.3 : 4.5;
    if (mov > 0.6 && fromShore < 14) this.hush = Math.max(this.hush, 18);
    this.hush = Math.max(0, this.hush - dt);
    const night = w.hour >= 19.5 || w.hour < 5, dusk = w.hour >= 17.5 && w.hour < 19.5;
    const callRate = warm < 0.35 ? 0 : night ? 1 / 7 : dusk ? 1 / 14 : 1 / 70;
    for (const f of this.frogs) {
      if (f.st === 'off') continue;
      f.t += dt;
      const dP = Math.hypot(f.x - P.x, f.z - P.z);
      if (this.forced === null && (dP > 95 || (want === 0 && dP > 20))) { f.st = 'off'; continue; }
      if (this.forced !== null && n > this.forced) { f.st = 'off'; n--; continue; }
      // calls: green frogs' "gunk" (sometimes two or three), leopard frogs' snore; the throat swells with each
      f.call = Math.max(0, f.call - dt);
      if ((f.st === 'sit' || f.st === 'float') && callRate > 0 && this.hush <= 0 && dP > 6 && Math.random() < dt * callRate * (f.sp ? 0.35 : 1)) {
        f.call = f.sp ? 1.3 : 0.22; f.calls = f.sp ? 0 : Math.random() < 0.4 ? 1 + Math.floor(Math.random() * 2) : 0;
        w.sound(f.sp ? 'syn_snore' : 'syn_gunk', this._p.set(f.x, f.y + 0.03, f.z), 1, rnd(0.92, 1.08) / f.s);
      }
      if (f.calls > 0 && f.call <= 0 && f.st !== 'hop' && f.st !== 'under') { f.calls--; f.call = 0.22; w.sound('syn_gunk', this._p.set(f.x, f.y + 0.03, f.z), 0.9, rnd(0.95, 1.05) / f.s); }
      const breath = 0.18 + 0.14 * Math.sin(this.time * 7.5 + f.seed * 20);
      const dur = f.sp ? 1.3 : 0.22;
      const calling = f.call > 0 ? Math.min(1, Math.sin((1 - f.call / dur) * Math.PI) * 1.3 + (f.sp ? 0.3 * Math.abs(Math.sin(this.time * 60)) : 0)) : 0;
      switch (f.st) {
        case 'sit': {
          f.throat = Math.max(breath, calling); f.legs = 0; f.pitch = 0;
          if (f.scared || (!this.calm && dP < alarmR)) { this.flush(f, w); break; }
          f.next -= dt;
          if (f.next <= 0) {
            f.next = rnd(4, 15);
            // a little turn or a short hop along the margin
            if (Math.random() < 0.6) f.heading += rnd(-0.8, 0.8);
            else {
              const a = f.heading + rnd(-1.2, 1.2), tx = f.x + Math.sin(a) * 0.35, tz = f.z + Math.cos(a) * 0.35, gy = w.heightAt(tx, tz);
              if (gy > w.waterY + 0.02 && gy < w.waterY + 0.4) this.hop(f, w, Math.sin(a), Math.cos(a), 0.35, 0);
            }
          }
          break;
        }
        case 'hop': {
          const p = Math.min(1, f.t / f.hdur);
          f.x = f.hx0 + (f.hx1 - f.hx0) * p; f.z = f.hz0 + (f.hz1 - f.hz0) * p;
          f.y = f.hy0 + (f.hy1 - f.hy0) * p + 4 * f.hh * p * (1 - p);
          f.pitch = -0.5 + 0.85 * p;
          f.legs = p < 0.14 ? p / 0.14 : f.water ? 1 : p > 0.78 ? (1 - p) / 0.22 : 1;
          f.throat = 0;
          if (p >= 1) {
            if (f.water) {
              w.sound('syn_plop', this._p.set(f.x, w.waterY, f.z), 1, rnd(0.85, 1.15));
              this.ring(f.x, f.z, w.waterY, 0.6);
              this.onEvent?.('plop', { pos: this._p });
              f.st = 'under'; f.t = 0; f.next = rnd(12, 40);
            } else if (f.hops > 0) {
              const dx = f.ex - f.x, dz = f.ez - f.z;
              f.y = f.hy1; this.hop(f, w, dx, dz, rnd(0.6, 0.9), f.hops - 1);
            } else { f.st = 'sit'; f.y = f.hy1; f.t = 0; f.next = rnd(3, 10); f.pitch = 0; f.legs = 0; }
          }
          break;
        }
        case 'under': {
          f.next -= dt;
          if (f.next <= 0) {
            // up again a few metres out (in water deep enough to float), eyes and head first
            const a = Math.atan2(f.ex - L.x, f.ez - L.z) + rnd(-0.06, 0.06), out = rnd(0.8, 3.5);
            const x = f.ex - Math.sin(a) * out, z = f.ez - Math.cos(a) * out;
            if (w.heightAt(x, z) < w.waterY - 0.04 && Math.hypot(x - P.x, z - P.z) > alarmR * 1.5) {
              f.x = x; f.z = z; f.heading = Math.atan2(f.ex - x, f.ez - z) + rnd(-1.5, 1.5);
              this.float(f, w); this.ring(x, z, w.waterY, 0.18);
            } else f.next = rnd(4, 10);
          }
          break;
        }
        case 'float': {
          f.y = w.waterY - (EYE_TOP - 0.005) * f.s + 0.0015 * Math.sin(this.time * 1.3 + f.seed * 9);
          f.legs = 0.5; f.pitch = -0.12; f.throat = Math.max(breath * 0.6, calling);
          if (f.scared || (!this.calm && dP < alarmR * 0.8)) { this.dive(f, w); break; }
          f.next -= dt;
          if (f.next <= 0) { f.st = 'swim'; f.t = 0; f.heading = Math.atan2(f.ex - f.x, f.ez - f.z); }
          break;
        }
        case 'swim': {
          // kicks to the edge (a frog's breaststroke: a kick, a glide), then climbs out
          const kick = Math.max(0, Math.sin(f.t * 5.5));
          const sp = 0.05 + 0.32 * kick;
          f.legs = 0.5 + 0.5 * kick; f.pitch = -0.08;
          const dx = f.ex - f.x, dz = f.ez - f.z, d = Math.hypot(dx, dz) || 1;
          f.x += dx / d * sp * dt; f.z += dz / d * sp * dt;
          f.y = w.waterY - (EYE_TOP - 0.005) * f.s;
          if (f.scared || (!this.calm && dP < alarmR * 0.8)) { this.dive(f, w); break; }
          if (d < 0.15 || w.heightAt(f.x, f.z) > w.waterY - 0.02) {
            const a = Math.atan2(dx, dz), back = rnd(0.05, 0.28);
            const tx = f.ex + Math.sin(a) * back, tz = f.ez + Math.cos(a) * back;
            this.hop(f, w, tx - f.x, tz - f.z, Math.max(0.2, Math.hypot(tx - f.x, tz - f.z)), 0);
            f.hy0 = w.waterY - 0.01;
          }
          break;
        }
      }
    }
    // ripples
    for (const r of this.rings) {
      if (!r.m.visible) continue;
      r.t += dt;
      const k = r.t / 1.7;
      if (k >= 1) { r.m.visible = false; continue; }
      const s = 0.04 + r.size * Math.sqrt(k);
      r.m.scale.set(s, 1, s);
      (r.m.material as THREE.MeshStandardMaterial).opacity = 0.4 * (1 - k) * (1 - k);
    }
    // the instances (near ones only)
    const cnt = this.cnt; cnt[0] = cnt[1] = 0;
    for (const f of this.frogs) {
      if (f.st === 'off' || f.st === 'under') continue;
      if (Math.hypot(f.x - P.x, f.z - P.z) > 60) continue;
      const k = cnt[f.sp]++;
      this._e.set(f.pitch, f.heading, 0); this._q.setFromEuler(this._e);
      this._m.compose(this._p.set(f.x, f.y, f.z), this._q, this._s.setScalar(f.s));
      this.meshes[f.sp].setMatrixAt(k, this._m);
      const a = this.iP[f.sp].array as Float32Array; a[k * 2] = f.legs; a[k * 2 + 1] = f.throat;
    }
    for (let s = 0; s < 2; s++) {
      const m = this.meshes[s];
      m.count = cnt[s];
      if (cnt[s]) { m.instanceMatrix.needsUpdate = true; this.iP[s].needsUpdate = true; }
    }
  }

  dispose(): void {
    for (const m of this.meshes) { m.geometry.dispose(); const mt = m.material as THREE.MeshStandardMaterial; mt.map?.dispose(); mt.dispose(); }
    this.rings[0]?.m.geometry.dispose();
    for (const r of this.rings) (r.m.material as THREE.Material).dispose();
    this.object.removeFromParent();
  }
}
