// r7-faces: what a head wears, fitted to that head: wire-framed glasses (thin tube rims, real lenses, temples to the
// ears, a chain behind the neck for readers on a chain) and hats built from the skull's own shape (a knit toque with
// a folded cuff and an optional pom-pom, a ball cap with a curved visor, a hunting cap with ear flaps). Everything
// is rigid on the head bone (coordinates relative to the head joint) and shares materials per colour.
import * as THREE from 'three';
import type { Glasses, Hat, Props } from '../gg/types';
import { crunchTexture } from '../../gfx/crunch';

const V3 = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);

/** the height of a hat's band (body space): a toque sits lower on the forehead than a cap */
export function hatLine(browY: number, hu: number, kind: string): number {
  return browY + (kind === 'toque' ? 0.085 : 0.165) * hu;
}

// ------------------------------------------------------------------------------------------------ materials
const mats = new Map<string, THREE.Material>();
function shared<M extends THREE.Material>(key: string, make: () => M): M {
  let m = mats.get(key) as M | undefined;
  if (!m) { m = make(); mats.set(key, m); }
  return m;
}
const css = (c: number[]) => new THREE.Color().setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace);

let knitTex: THREE.Texture | null = null;
/** a rib-knit pattern: columns of V-shaped stitches with yarn shading (grey: the material colour tints it) */
function knit(): THREE.Texture {
  if (knitTex) return knitTex;
  const W = 128, H = 128, c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d')!;
  const im = g.createImageData(W, H), d = im.data;
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const noise = new Float32Array(W * H).map(() => rnd());
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    // 16 stitch columns (8 knit ribs + 8 purl channels), 16 stitch rows
    const cw = W / 16, ch = H / 16;
    const col = Math.floor(x / cw), fx = (x % cw) / cw, fy = (y % ch) / ch;
    const rib = col % 2 === 0;
    let v: number;
    if (rib) {
      // a V: two slanted loops meeting at the bottom of the stitch
      const side = fx < 0.5 ? fx * 2 : (1 - fx) * 2;            // 0 at the edge, 1 at the middle
      const loop = Math.abs((fy * 0.9 + (1 - side) * 0.55) % 1 - 0.5) * 2;
      v = 0.62 + 0.38 * (1 - loop) * (0.55 + 0.45 * Math.sin(side * Math.PI * 0.5));
      v *= 0.82 + 0.18 * Math.sin(fx * Math.PI);
    } else {
      // the purl channel between ribs: recessed, bumpy
      v = 0.34 + 0.16 * Math.sin(fy * Math.PI * 2) * Math.sin(fx * Math.PI);
    }
    v *= 0.88 + 0.24 * noise[y * W + x];
    const i = (y * W + x) * 4;
    d[i] = d[i + 1] = d[i + 2] = clamp(v * 255, 0, 255); d[i + 3] = 255;
  }
  g.putImageData(im, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
  knitTex = crunchTexture(t);
  return knitTex;
}
let twillTex: THREE.Texture | null = null;
/** cotton twill (caps): fine diagonal weave and wear */
function twill(): THREE.Texture {
  if (twillTex) return twillTex;
  const W = 128, c = document.createElement('canvas'); c.width = W; c.height = W;
  const g = c.getContext('2d')!, im = g.createImageData(W, W), d = im.data;
  let seed = 3;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
    const diag = ((x + y) % 4) < 2 ? 1 : 0.86;
    const v = (0.8 + 0.14 * diag + 0.1 * (rnd() - 0.5)) * 255;
    const i = (y * W + x) * 4; d[i] = d[i + 1] = d[i + 2] = v; d[i + 3] = 255;
  }
  g.putImageData(im, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
  twillTex = crunchTexture(t);
  return twillTex;
}

// ------------------------------------------------------------------------------------------------ glasses
export interface GlassesFit { eyeL: THREE.Vector3; eyeR: THREE.Vector3; earL: THREE.Vector3; earR: THREE.Vector3; noseTip: THREE.Vector3; browMid: THREE.Vector3; occiput: THREE.Vector3; eyeR0: number }

export function buildGlasses(spec: Glasses, f: GlassesFit, headJ: THREE.Vector3): THREE.Group {
  const grp = new THREE.Group();
  grp.name = 'glasses';
  const reading = !!spec.chain || spec.kind === 'round';
  const frameMat = shared('glasses:frame:' + spec.col.join(','), () => new THREE.MeshStandardMaterial({ color: css(spec.col), metalness: 1, roughness: 0.32 }));
  const lensMat = shared('glasses:lens', () => new THREE.MeshStandardMaterial({ color: 0xdfe8ea, metalness: 0.0, roughness: 0.03, transparent: true, opacity: 0.16, depthWrite: false, envMapIntensity: 2.2 }));
  // lenses: small ovals in front of the eyes (readers sit low, down the nose)
  const w = reading ? 0.0205 : 0.023, h = reading ? 0.0135 : 0.017;
  const drop = reading ? 0.0075 : 0.002;
  const zFront = Math.max(f.eyeL.z, f.eyeR.z) + f.eyeR0 * 1.08 + (reading ? 0.017 : 0.012);
  const pts: THREE.Vector3[][] = [];
  const centres: THREE.Vector3[] = [];
  for (const e of [f.eyeL, f.eyeR]) {
    const sx = Math.sign(e.x) || 1;
    const c = V3(e.x + sx * 0.0015, e.y - drop, zFront - Math.abs(e.x) * 0.06);
    centres.push(c);
    const ring: THREE.Vector3[] = [];
    for (let i = 0; i < 28; i++) {
      const a = (i / 28) * Math.PI * 2;
      // a soft rounded rectangle (superellipse), flatter on top for readers
      const ca = Math.cos(a), sa = Math.sin(a);
      const px = Math.sign(ca) * Math.pow(Math.abs(ca), 0.75) * w, py = Math.sign(sa) * Math.pow(Math.abs(sa), reading && sa > 0 ? 0.55 : 0.8) * h;
      ring.push(V3(c.x + px, c.y + py, c.z - (px * sx) * 0.12));
    }
    pts.push(ring);
  }
  const tube = (p: THREE.Vector3[], r: number, closed: boolean, seg = 5) => {
    const curve = new THREE.CatmullRomCurve3(p.map((v) => v.clone().sub(headJ)), closed, 'centripetal');
    const g = new THREE.TubeGeometry(curve, Math.max(8, p.length * 2), r, seg, closed);
    const m = new THREE.Mesh(g, frameMat);
    m.castShadow = false;
    grp.add(m);
  };
  for (const ring of pts) tube(ring, 0.0007, true);
  for (let k = 0; k < 2; k++) {
    // the lens: a flat fan inside the rim
    const ring = pts[k], c = centres[k];
    const pos: number[] = [c.x - headJ.x, c.y - headJ.y, c.z - headJ.z];
    for (const p of ring) pos.push(p.x - headJ.x, p.y - headJ.y, p.z - headJ.z);
    const idx: number[] = [];
    for (let i = 0; i < ring.length; i++) idx.push(0, 1 + i, 1 + ((i + 1) % ring.length));
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
    const lm = new THREE.Mesh(g, lensMat); lm.renderOrder = 2;
    grp.add(lm);
  }
  // the bridge: an arch between the inner tops of the rims
  const inL = pts[0].reduce((a, p) => (p.x < a.x ? p : a)), inR = pts[1].reduce((a, p) => (p.x > a.x ? p : a));
  const top = (inL.y + inR.y) / 2 + h * 0.35;
  tube([V3(inL.x, top - h * 0.25, inL.z), V3(0, top + 0.0015, inL.z + 0.001), V3(inR.x, top - h * 0.25, inR.z)], 0.0007, false, 4);
  // temples: from the outer edge of each rim back over the ear, then a bend down behind it
  const ends: THREE.Vector3[] = [];
  for (let k = 0; k < 2; k++) {
    const ring = pts[k], sx = k === 0 ? 1 : -1;
    const out = ring.reduce((a, p) => (p.x * sx > a.x * sx ? p : a));
    const ear = k === 0 ? f.earL : f.earR;
    const hx = Math.abs(ear.x) * 0.93;
    const a0 = V3(out.x + sx * 0.002, out.y + h * 0.3, out.z - 0.002);
    const a1 = V3(sx * hx, a0.y - 0.001, a0.z - 0.03);
    const a2 = V3(sx * hx * 1.0, ear.y + 0.012, ear.z + 0.004);
    const a3 = V3(sx * hx * 0.96, ear.y - 0.006, ear.z - 0.016);
    tube([a0, a1, a2, a3], 0.0008, false, 4);
    ends.push(a3);
  }
  if (spec.chain) {
    // a fine chain looping from the temple ends down behind the neck
    const back = V3(0, f.occiput.y - 0.105, f.occiput.z + 0.02);
    const pL = ends[0], pR = ends[1];
    const chain: THREE.Vector3[] = [];
    for (let i = 0; i <= 16; i++) {
      const t = i / 16, side = t < 0.5 ? pL : pR, u = t < 0.5 ? t * 2 : (1 - t) * 2;
      // a catenary-ish sag from each end to the nape
      const p = side.clone().lerp(back, u);
      p.y -= Math.sin(u * Math.PI) * 0.018;
      p.x *= 1 + Math.sin(u * Math.PI) * 0.15;
      chain.push(p);
    }
    tube(chain, 0.00045, false, 3);
  }
  return grp;
}

// ------------------------------------------------------------------------------------------------ hats
export interface HatFit { P: Props; rows: Float32Array; ND: number; browY: number; zc: number; earL: THREE.Vector3; earR: THREE.Vector3; hair: boolean }

/** ring stitching: rings[k] are closed loops of the same length; uv per point */
function lathe(rings: THREE.Vector3[][], uvs: [number, number][][], closeTop: THREE.Vector3 | null, topUV: [number, number] = [0.5, 1]): THREE.BufferGeometry {
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const n = rings[0].length;
  for (let k = 0; k < rings.length; k++) for (let i = 0; i <= n; i++) {
    const p = rings[k][i % n]; pos.push(p.x, p.y, p.z);
    const u = uvs[k][i % n]; uv.push(i === n ? u[0] + (uvs[k][1][0] - uvs[k][0][0]) * n : u[0], u[1]);
  }
  const W = n + 1;
  for (let k = 0; k + 1 < rings.length; k++) for (let i = 0; i < n; i++) {
    const a = k * W + i, b = a + 1, c = a + W, d = c + 1;
    idx.push(a, b, d, a, d, c);
  }
  if (closeTop) {
    const t = pos.length / 3; pos.push(closeTop.x, closeTop.y, closeTop.z); uv.push(topUV[0], topUV[1]);
    const k = rings.length - 1;
    for (let i = 0; i < n; i++) idx.push(k * W + i, k * W + i + 1, t);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/** the skull as seen from its axis: per azimuth, the largest radius of the head's vertices in a height band */
function skullRadius(f: HatFit, y0: number, y1: number, bins: number, withEars = false): number[] {
  const r = new Array(bins).fill(0);
  const R = f.rows;
  for (let i = 0; i < f.ND; i++) {
    const x = R[i * 3], y = R[i * 3 + 1], z = R[i * 3 + 2];
    if (y < y0 || y > y1) continue;
    if (!withEars && Math.abs(x) > Math.abs(f.earL.x) * 0.86 && Math.abs(z - f.earL.z) < 0.035 && y < f.earL.y + 0.035) continue;
    const th = Math.atan2(x, z - f.zc), rr = Math.hypot(x, z - f.zc);
    const b = ((Math.round((th / (Math.PI * 2)) * bins) % bins) + bins) % bins;
    for (const o of [-1, 0, 1]) { const bb = (b + o + bins) % bins; if (rr > r[bb]) r[bb] = rr; }
  }
  // fill gaps from the neighbours
  for (let pass = 0; pass < 4; pass++) for (let i = 0; i < bins; i++) if (!r[i]) r[i] = Math.max(r[(i + 1) % bins], r[(i + bins - 1) % bins]);
  return r;
}

export function buildHat(spec: Hat, f: HatFit, headJ: THREE.Vector3): THREE.Group | null {
  const grp = new THREE.Group();
  grp.name = 'hat';
  const P = f.P, hu = P.hu;
  const kind = spec.kind === 'trapper' ? 'trapper' : spec.kind === 'cap' ? 'cap' : 'toque';
  const y0 = hatLine(f.browY, hu, kind);
  const N = 40;
  const band = skullRadius(f, y0 - 0.006, y0 + 0.012, N);
  // the crown: the highest point of the skull, and a dome that clears every vertex above the band
  let crownY = -Infinity;
  for (let i = 0; i < f.ND; i++) crownY = Math.max(crownY, f.rows[i * 3 + 1]);
  const clr = 0.0045 + (kind === 'toque' ? 0.003 : 0.002);
  const H = crownY - y0 + clr + (kind === 'toque' ? 0.014 : 0.006);
  const pw = kind === 'toque' ? 2.5 : 2.2;
  /** radius factor up the dome (t: 0 at the band, 1 at the top): a superellipse, near-vertical sides, a round top */
  const prof = (t: number) => Math.pow(Math.max(0, 1 - Math.pow(clamp(t, 0, 1), pw)), 1 / pw);
  // inflate so no vertex above the band pokes through
  let inflate = 1;
  for (let i = 0; i < f.ND; i++) {
    const x = f.rows[i * 3], y = f.rows[i * 3 + 1], z = f.rows[i * 3 + 2];
    if (y < y0) continue;
    const th = Math.atan2(x, z - f.zc), b = ((Math.round((th / (Math.PI * 2)) * N) % N) + N) % N;
    const want = Math.hypot(x, z - f.zc) + clr;
    const have = (band[b] + clr) * prof((y - y0) / H);
    if (have > 1e-4) inflate = Math.max(inflate, want / have);
  }
  inflate = Math.min(inflate, 1.35);
  const ring = (y: number, rr: (th: number, b: number) => number, dz = 0): THREE.Vector3[] => {
    const out: THREE.Vector3[] = [];
    for (let i = 0; i < N; i++) { const th = (i / N) * Math.PI * 2; const r = rr(th, i); out.push(V3(Math.sin(th) * r - headJ.x, y - headJ.y, f.zc + Math.cos(th) * r + dz - headJ.z)); }
    return out;
  };
  const uvRow = (v: number, rep: number): [number, number][] => Array.from({ length: N }, (_, i) => [(i / N) * rep, v] as [number, number]);
  const col = spec.col, col2 = spec.col2 || spec.col;
  if (kind === 'toque') {
    const mat = shared('hat:knit:' + col.join(','), () => new THREE.MeshStandardMaterial({ map: knit(), color: css(col), roughness: 0.96 }));
    const mat2 = shared('hat:knit:' + col2.join(','), () => new THREE.MeshStandardMaterial({ map: knit(), color: css(col2), roughness: 0.96 }));
    const rep = 9;
    // the dome: from under the cuff up over the crown, gathered and slouching back a little at the top
    const rings: THREE.Vector3[][] = [], uvs: [number, number][][] = [];
    const K = 12;
    const dR = (b: number, t: number) => (band[b] + clr) * inflate * prof(t);
    for (let k = 0; k <= K; k++) {
      const t = 0.03 + 0.95 * Math.sin((k / K) * Math.PI / 2);
      const y = y0 + H * t;
      const slouch = -0.011 * t * t;
      rings.push(ring(y, (th, b) => dR(b, t) * (1 + 0.035 * Math.sin(t * Math.PI) * (0.6 - 0.4 * Math.cos(th))), slouch));
      uvs.push(uvRow(t * 3.2, rep));
    }
    const top = V3(0 - headJ.x, y0 + H + 0.002 - headJ.y, f.zc - 0.012 - headJ.z);
    const dome = new THREE.Mesh(lathe(rings, uvs, top, [0, 3.3]), mat);
    dome.castShadow = true; grp.add(dome);
    // the folded cuff: a double layer hugging the dome, its bottom edge rolled
    const cr: THREE.Vector3[][] = [], cu: [number, number][][] = [];
    const cuffProf: [number, number][] = [[-0.0045, 0.0012], [-0.004, 0.0052], [-0.0008, 0.0072], [0.008, 0.0078], [0.038, 0.0072], [0.048, 0.0056], [0.053, 0.0022]];
    cuffProf.forEach(([dy, dr], k) => { const t = clamp(dy / H, 0, 1); cr.push(ring(y0 + dy, (_, b) => dR(b, t) + dr)); cu.push(uvRow(k * 0.16, rep)); });
    const cuff = new THREE.Mesh(lathe(cr, cu, null), mat2);
    cuff.castShadow = true; grp.add(cuff);
    if (spec.pom) {
      const g = new THREE.IcosahedronGeometry(0.032, 2);
      const p = g.attributes.position as THREE.BufferAttribute;
      let s = 11;
      for (let i = 0; i < p.count; i++) { s = (s * 16807) % 2147483647; const k = 0.86 + 0.22 * (s / 2147483647); p.setXYZ(i, p.getX(i) * k, p.getY(i) * k * 0.92, p.getZ(i) * k); }
      g.computeVertexNormals();
      const pom = new THREE.Mesh(g, mat2);
      pom.position.copy(top).add(V3(0, 0.022, 0));
      pom.castShadow = true; grp.add(pom);
    }
  } else {
    // ball cap / hunting cap: a six-panel crown, a curved visor, (hunting cap) ear flaps
    const mat = shared('hat:twill:' + col.join(','), () => new THREE.MeshStandardMaterial({ map: twill(), color: css(col), roughness: 0.88 }));
    const mat2 = shared('hat:twill:' + col2.join(','), () => new THREE.MeshStandardMaterial({ map: twill(), color: css(col2), roughness: 0.92 }));
    const puff = kind === 'trapper' ? 0.006 : 0.002;
    const rings: THREE.Vector3[][] = [], uvs: [number, number][][] = [];
    const K = 8;
    for (let k = 0; k <= K; k++) {
      const t = 0.98 * Math.sin((k / K) * Math.PI / 2);
      const y = y0 - 0.004 + (H + 0.004) * t;
      rings.push(ring(y, (th, b) => ((band[b] + clr) * inflate + puff) * prof(t) * (1 + (kind === 'cap' ? 0.03 : 0.05) * Math.sin(t * Math.PI) * (0.6 + 0.4 * Math.cos(th)))));
      uvs.push(uvRow(t * 1.6, 6));
    }
    const top = V3(-headJ.x, y0 + H + 0.003 - headJ.y, f.zc - 0.004 - headJ.z);
    const crown = new THREE.Mesh(lathe(rings, uvs, top, [0, 1.7]), mat);
    crown.castShadow = true; grp.add(crown);
    // the button on top
    const btn = new THREE.Mesh(new THREE.SphereGeometry(0.006, 8, 5, 0, Math.PI * 2, 0, Math.PI / 2), mat);
    btn.position.copy(top).add(V3(0, -0.001, 0)); grp.add(btn);
    // the visor: a curved plate out from the band at the front
    const reach = kind === 'trapper' ? 0.05 : 0.068, span = 1.15;
    const vp: number[] = [], vuv: number[] = [], vi: number[] = [];
    const S = 16, T = 5;
    const bandR = (th: number) => { const b = ((Math.round((th / (Math.PI * 2)) * N) % N) + N) % N; return (band[b] + clr) * inflate + puff; };
    for (let layer = 0; layer < 2; layer++) {
      for (let i = 0; i <= S; i++) {
        const th = -span + (2 * span * i) / S;
        for (let j = 0; j <= T; j++) {
          const t = j / T;
          const r0 = bandR(th) - 0.002;
          const out = reach * Math.sqrt(Math.max(0, 1 - Math.pow(th / span, 2))) * t;
          const r = r0 + out;
          const curl = 0.012 * Math.pow(Math.abs(th / span), 2) * t;   // the sides bent down
          const y = y0 - 0.002 - out * 0.16 - curl - layer * 0.0035;
          vp.push(Math.sin(th) * r - headJ.x, y - headJ.y, f.zc + Math.cos(th) * r - headJ.z);
          vuv.push(i / S * 2, t);
        }
      }
    }
    const L = (S + 1) * (T + 1);
    for (let i = 0; i < S; i++) for (let j = 0; j < T; j++) {
      const a = i * (T + 1) + j, b = a + 1, c = a + T + 1, d = c + 1;
      vi.push(a, c, d, a, d, b);                 // top
      vi.push(L + a, L + d, L + c, L + a, L + b, L + d);   // underside
    }
    // the rim at the outer edge
    for (let i = 0; i < S; i++) { const a = i * (T + 1) + T, c = (i + 1) * (T + 1) + T; vi.push(a, L + a, L + c, a, L + c, c); }
    const vg = new THREE.BufferGeometry();
    vg.setAttribute('position', new THREE.Float32BufferAttribute(vp, 3)); vg.setAttribute('uv', new THREE.Float32BufferAttribute(vuv, 2));
    vg.setIndex(vi); vg.computeVertexNormals();
    const visor = new THREE.Mesh(vg, kind === 'cap' ? mat : mat2);
    visor.castShadow = true; grp.add(visor);
    if (kind === 'cap' && spec.col2) {
      // a trucker's front panel in the second colour: a thin shell over the front of the crown
      const fr: THREE.Vector3[][] = [], fu: [number, number][][] = [];
      for (let k = 0; k <= 6; k++) {
        const t = k / 6 * 0.72;
        const y = y0 - 0.003 + (H + 0.004) * t;
        const pts: THREE.Vector3[] = [], uu: [number, number][] = [];
        for (let i = 0; i <= 10; i++) {
          const th = -0.95 + 1.9 * i / 10, b = ((Math.round((th / (Math.PI * 2)) * N) % N) + N) % N;
          const r = (((band[b] + clr) * inflate + puff) * prof(t) * (1 + 0.03 * Math.sin(t * Math.PI) * (0.6 + 0.4 * Math.cos(th))) + 0.0012);
          pts.push(V3(Math.sin(th) * r - headJ.x, y - headJ.y, f.zc + Math.cos(th) * r - headJ.z)); uu.push([i / 10, t]);
        }
        fr.push(pts); fu.push(uu);
      }
      const pos: number[] = [], uv: number[] = [], idx: number[] = [];
      for (let k = 0; k < fr.length; k++) for (let i = 0; i < fr[k].length; i++) { const p = fr[k][i]; pos.push(p.x, p.y, p.z); uv.push(fu[k][i][0], fu[k][i][1]); }
      const W = 11;
      for (let k = 0; k + 1 < fr.length; k++) for (let i = 0; i < 10; i++) { const a = k * W + i, b = a + 1, c = a + W, d = c + 1; idx.push(a, b, d, a, d, c); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
      grp.add(new THREE.Mesh(g, mat2));
    }
    if (kind === 'trapper') {
      // ear flaps: quilted panels down over the ears, lined with fur at the edge
      const earR = skullRadius(f, f.earL.y - 0.03, f.earL.y + 0.03, N, true);
      const yb = f.earL.y - 0.038;
      for (const sx of [1, -1]) {
        const fr: THREE.Vector3[][] = [], fu: [number, number][][] = [];
        const th0 = sx * 0.95, th1 = sx * 2.25;
        for (let k = 0; k <= 6; k++) {
          const t = k / 6, y = y0 + 0.004 + (yb - y0 - 0.004) * t;
          const pts: THREE.Vector3[] = [], uu: [number, number][] = [];
          for (let i = 0; i <= 8; i++) {
            const u = i / 8, th = th0 + (th1 - th0) * u;
            const b = ((Math.round((th / (Math.PI * 2)) * N) % N) + N) % N;
            const round = Math.sin(u * Math.PI);
            const r = Math.max(band[b] * inflate, earR[b]) + 0.01 + puff + 0.004 * round + 0.006 * t;
            const yy = y - (t > 0.8 ? (1 - round) * 0.02 * (t - 0.8) / 0.2 : 0);
            pts.push(V3(Math.sin(th) * r - headJ.x, yy - headJ.y, f.zc + Math.cos(th) * r - headJ.z)); uu.push([u, t]);
          }
          fr.push(pts); fu.push(uu);
        }
        const pos: number[] = [], uv: number[] = [], idx: number[] = [];
        for (const side of [0, 1]) for (let k = 0; k < fr.length; k++) for (let i = 0; i < 9; i++) {
          const p = fr[k][i];
          const inset = side ? 0.006 : 0;
          const th = th0 + (th1 - th0) * (i / 8);
          pos.push(p.x - Math.sin(th) * inset, p.y, p.z - Math.cos(th) * inset); uv.push(fu[k][i][0], fu[k][i][1]);
        }
        const W = 9, O = fr.length * W;
        for (let k = 0; k + 1 < fr.length; k++) for (let i = 0; i < 8; i++) {
          const a = k * W + i, b = a + 1, c = a + W, d = c + 1;
          if (sx > 0) { idx.push(a, c, d, a, d, b); idx.push(O + a, O + d, O + c, O + a, O + b, O + d); }
          else { idx.push(a, d, c, a, b, d); idx.push(O + a, O + c, O + d, O + a, O + d, O + b); }
        }
        // the bottom edge (fur)
        const k = fr.length - 1;
        for (let i = 0; i < 8; i++) { const a = k * W + i, b = a + 1; idx.push(a, O + a, O + b, a, O + b, b); }
        const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
        const flap = new THREE.Mesh(g, mat);
        flap.castShadow = true; grp.add(flap);
        // fur lining peeking out along the bottom
        const fur = shared('hat:fur:' + col2.join(','), () => new THREE.MeshStandardMaterial({ map: knit(), color: css(col2.map((v) => Math.min(255, v * 1.6 + 40))), roughness: 1 }));
        const fp: THREE.Vector3[] = [];
        for (let i = 0; i <= 8; i++) fp.push(fr[k][i].clone().add(headJ));
        const curve = new THREE.CatmullRomCurve3(fp.map((v) => v.clone().sub(headJ)));
        const tg = new THREE.TubeGeometry(curve, 16, 0.0055, 6, false);
        grp.add(new THREE.Mesh(tg, fur));
      }
    }
  }
  return grp;
}
